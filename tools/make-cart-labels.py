#!/usr/bin/env python3
"""Regenerate card/System/<list>-labels.txt from the LaunchBox Games Database.

Adapted from Slot. for the TrimUI Brick (brick/make-cart-labels.py, GPL-3.0,
https://github.com/LordNordyx/slot-brick), with the PSP's UMD and the Sega carts added.

Each list keeps, for one console's cart (or disc), the LaunchBox pictures of that cart's front
with the game's name and region, so the console never downloads the 100 MB metadata itself:
"Cart - Front" photos the label is cut out of (crates/slot/src/art/cart_photos.rs), or the
"Disc" pictures of the PlayStation's discs and the PSP's UMDs, kept whole. Each list keeps the
regions whose cart had that shape: the NES cart of the US and Europe, the Famicom of Japan, and
so on.

The download is untrusted input: it is parsed with the standard library's expat (2.4+ guards
against entity expansion), and only names without control characters and file names of plain
characters make it into a list, which slot checks again before any request.

Usage: python3 tools/make-cart-labels.py [--out DIR] [--metadata Metadata.zip] LIST...
       (LIST: nes famicom snes snes-pal ps1 psp md md-jp sms sms-jp gg, or "all")
"""
import argparse, pathlib, sys, tempfile, urllib.request, zipfile
import xml.etree.ElementTree as ET

URL = 'https://gamesdb.launchbox-app.com/Metadata.zip'
# LaunchBox regions as the No-Intro tags slot's name matching scores.
AMERICAS = {'North America': 'USA', 'United States': 'USA', 'Canada': 'Canada', 'World': 'World',
            'Brazil': 'Brazil', '': ''}
EUROPE = {'Europe': 'Europe', 'United Kingdom': 'UK', 'Germany': 'Germany', 'France': 'France',
          'Spain': 'Spain', 'Italy': 'Italy', 'Australia': 'Australia', 'Sweden': 'Sweden',
          'Netherlands': 'Netherlands'}
JAPAN = {'Japan': 'Japan'}
NES = 'Nintendo Entertainment System'
SNES = 'Super Nintendo Entertainment System'
MD = 'Sega Genesis'
LISTS = {
    # list: (LaunchBox platform, regions, picture type, kind)
    'nes': (NES, {**AMERICAS, **EUROPE}, 'Cart - Front', 'cart'),
    'famicom': (NES, JAPAN, 'Cart - Front', 'cart'),
    'snes': (SNES, AMERICAS, 'Cart - Front', 'cart'),
    'snes-pal': (SNES, {**JAPAN, **EUROPE}, 'Cart - Front', 'cart'),
    'ps1': ('Sony Playstation', {**JAPAN, **AMERICAS, **EUROPE}, 'Disc', 'disc'),
    'psp': ('Sony PSP', {**JAPAN, **AMERICAS, **EUROPE, 'Asia': 'Asia', 'Korea': 'Korea'}, 'Disc', 'disc'),
    # The Mega Drive / Genesis cart was the same outside Japan; Japan's was rounder.
    'md': (MD, {**AMERICAS, **EUROPE}, 'Cart - Front', 'cart'),
    'md-jp': (MD, JAPAN, 'Cart - Front', 'cart'),
    # So was the Master System's; the Mark III's (Japan) was taller.
    'sms': ('Sega Master System', {**AMERICAS, **EUROPE}, 'Cart - Front', 'cart'),
    'sms-jp': ('Sega Master System', JAPAN, 'Cart - Front', 'cart'),
    'gg': ('Sega Game Gear', {**JAPAN, **AMERICAS, **EUROPE}, 'Cart - Front', 'cart'),
}
SAFE = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.')


def metadata(path):
    if path:
        return zipfile.ZipFile(path)
    tmp = tempfile.NamedTemporaryFile(suffix='.zip', delete=False)
    request = urllib.request.Request(URL, headers={'User-Agent': 'slot-enhanced make-cart-labels'})
    with urllib.request.urlopen(request, timeout=600) as r:
        while chunk := r.read(1 << 20):
            tmp.write(chunk)
    tmp.close()
    return zipfile.ZipFile(tmp.name)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default=str(pathlib.Path(__file__).resolve().parent.parent / 'card/System'))
    ap.add_argument('--metadata')
    ap.add_argument('lists', nargs='+')
    args = ap.parse_args()
    wanted = list(LISTS) if args.lists == ['all'] else args.lists
    if any(w not in LISTS for w in wanted):
        sys.exit(__doc__)
    platforms = {LISTS[w][0] for w in wanted}
    images = {LISTS[w][2] for w in wanted}

    games, names, pictures = {}, {}, {}
    with metadata(args.metadata).open('Metadata.xml') as f:
        for _, el in ET.iterparse(f):
            if el.tag == 'Game':
                if el.findtext('Platform') in platforms:
                    games[el.findtext('DatabaseID')] = (el.findtext('Platform'), el.findtext('Name'))
                el.clear()
            elif el.tag == 'GameAlternateName':
                names.setdefault(el.findtext('DatabaseID'), []).append(
                    (el.findtext('AlternateName') or '', el.findtext('Region') or ''))
                el.clear()
            elif el.tag == 'GameImage':
                if el.findtext('Type') in images:
                    pictures.setdefault(el.findtext('DatabaseID'), []).append(
                        (el.findtext('Type'), el.findtext('FileName') or '', el.findtext('Region') or ''))
                el.clear()

    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for w in wanted:
        platform, regions, image, kind = LISTS[w]
        lines, found = set(), set()
        for gid, (game_platform, name) in games.items():
            if game_platform != platform:
                continue
            for typ, file, region in pictures.get(gid, []):
                if typ != image or region not in regions or not file.endswith('.png'):
                    continue
                if not set(file) <= SAFE or len(file) > 64:
                    continue
                tag = regions[region]
                for title, alt_region in [(name, '')] + names.get(gid, []):
                    # The game's main (English) name too, so a ROM named for its US release
                    # finds its Japanese picture.
                    if (alt_region in regions or not alt_region) and title and not any(ord(c) < 32 for c in title):
                        lines.add(f'{title} ({tag})\t{file}' if tag else f'{title}\t{file}')
                        found.add(gid)
        path = out / f'{w}-{kind}-labels.txt'
        header = f'# {platform} {kind} pictures from the LaunchBox Games Database ({URL}): name (region), file\n'
        path.write_text(header + '\n'.join(sorted(lines)) + '\n')
        print(f'{w}: {len(lines)} names for {len(found)} games; wrote {path}', file=sys.stderr)


if __name__ == '__main__':
    main()
