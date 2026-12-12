"""Draws the boards the core picker opens a game on, past the GBA's and the Game Boy's.

    python tools/boards/make_boards.py

Writes, 360 x 212 like assets/board.png, drawn at x2 and shrunk, Pillow only, from scratch:
- assets/ps1_board.png, assets/psp_board.png: the console's mainboard, for a disc or a UMD;
- assets/{nes,snes,md,sms,gg}_board.png: the cart's own board, its edge fingers at the bottom;
- assets/{ps1,psp,nes,snes,md,sms,gg}_interior.png: what the board lies in, shown round it as the
  GBA's back shell is: the console's open housing for a disc or a UMD, the cart's back shell
  (neutral grey, slot blends the cart's colour into it) for a cart.

Places stay as the GBA board has them, because slot draws over them:
- the title chip at x 61..132, y 48..138 (board::ROM_*): dark, the game's name is inked on it;
- the core sockets at y 89..135: one emulator between x 203..267, two at 149..213 and 257..321.
"""

import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT / "crates/slot-ui/assets/label.ttf"
W, H = 360, 212
S = 2

ROM = (61, 48, 132, 138)
SOCKET = (196, 82, 274, 142)
SOCKETS = (142, 82, 328, 142)


def sc(box):
    return tuple(int(round(v * S)) for v in box)


class Board:
    def __init__(self, seed, base, dark, trace, silk):
        self.rng = random.Random(seed)
        self.im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.base, self.dark, self.trace, self.silk = base, dark, trace, silk
        self.keep = [ROM, SOCKET]

    def free(self, box, pad=2):
        x0, y0, x1, y1 = box
        for k in self.keep:
            if x0 < k[2] + pad and x1 > k[0] - pad and y0 < k[3] + pad and y1 > k[1] - pad:
                return False
        return True

    # The board itself: its outline, a mottled solder mask, mounting holes.
    def outline(self, shape):
        mask = Image.new("L", self.im.size, 0)
        md = ImageDraw.Draw(mask)
        shape(md)
        fill = Image.new("RGBA", self.im.size, self.base + (255,))
        noise = Image.effect_noise(self.im.size, 40).filter(ImageFilter.GaussianBlur(5))
        blot = Image.new("RGBA", self.im.size, self.dark + (255,))
        fill = Image.composite(blot, fill, noise.point(lambda v: min(255, max(0, v - 112) * 3)))
        grain = Image.effect_noise(self.im.size, 18).point(lambda v: abs(v - 128))
        speck = Image.new("RGBA", self.im.size, (0, 0, 0, 255))
        fill = Image.composite(speck, fill, grain.point(lambda v: min(60, v)))
        self.im.paste(fill, (0, 0), mask)
        edge = mask.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
        rim = Image.new("RGBA", self.im.size, tuple(max(0, c - 25) for c in self.dark) + (255,))
        self.im.paste(rim, (0, 0), Image.composite(edge, Image.new("L", self.im.size, 0), mask))
        self.mask = mask

    def hole(self, x, y, r=4):
        d = self.d
        d.ellipse(sc((x - r - 2, y - r - 2, x + r + 2, y + r + 2)), fill=(205, 170, 80, 255))
        d.ellipse(sc((x - r, y - r, x + r, y + r)), fill=(0, 0, 0, 0))

    # Copper under the mask: slightly lighter runs, with a via at each end.
    def run(self, pts, width=1.2, via=True):
        p = [(x * S, y * S) for x, y in pts]
        self.d.line(p, fill=self.trace + (255,), width=int(width * S), joint="curve")
        if via:
            for x, y in (pts[0], pts[-1]):
                self.via(x, y)

    def via(self, x, y, r=1.6):
        self.d.ellipse(sc((x - r, y - r, x + r, y + r)), fill=(214, 180, 86, 255))
        self.d.ellipse(sc((x - 0.6, y - 0.6, x + 0.6, y + 0.6)), fill=(60, 50, 30, 255))

    def bus(self, x0, y0, x1, y1, n, gap=3.0, horizontal=True):
        for i in range(n):
            o = i * gap
            if horizontal:
                mid = (x0 + x1) / 2 + o * 0.6
                self.run([(x0, y0 + o), (mid, y0 + o), (mid + (y1 - y0), y1 + o), (x1, y1 + o)], 1.0, False)
            else:
                mid = (y0 + y1) / 2 + o * 0.6
                self.run([(x0 + o, y0), (x0 + o, mid), (x1 + o, mid + (x1 - x0)), (x1 + o, y1)], 1.0, False)

    def text(self, x, y, s, size, fill=None, anchor="la"):
        f = ImageFont.truetype(str(FONT), int(size * S))
        self.d.text((x * S, y * S), s, font=f, fill=(fill or self.silk) + (255,), anchor=anchor)

    def silk_box(self, box, label=None):
        x0, y0, x1, y1 = box
        self.d.rectangle(sc(box), outline=self.silk + (255,), width=S // 2 or 1)
        if label:
            self.text(x0, y0 - 6, label, 5)

    # Parts.
    def qfp(self, box, body=(22, 24, 30), pins=True, dot=True):
        x0, y0, x1, y1 = box
        if pins:
            pin = (196, 196, 190, 255)
            n_h = int((x1 - x0 - 6) / 2.2)
            n_v = int((y1 - y0 - 6) / 2.2)
            for i in range(n_h):
                x = x0 + 3 + i * (x1 - x0 - 6) / max(1, n_h - 1)
                self.d.rectangle(sc((x - 0.5, y0 - 3, x + 0.5, y0)), fill=pin)
                self.d.rectangle(sc((x - 0.5, y1, x + 0.5, y1 + 3)), fill=pin)
            for i in range(n_v):
                y = y0 + 3 + i * (y1 - y0 - 6) / max(1, n_v - 1)
                self.d.rectangle(sc((x0 - 3, y - 0.5, x0, y + 0.5)), fill=pin)
                self.d.rectangle(sc((x1, y - 0.5, x1 + 3, y + 0.5)), fill=pin)
        self.d.rectangle(sc((x0 + 1, y0 + 1, x1 + 1, y1 + 1)), fill=(0, 0, 0, 120))
        self.d.rectangle(sc(box), fill=body + (255,))
        hi = tuple(min(255, c + 22) for c in body) + (255,)
        self.d.line(sc((x0, y0, x1, y0)), fill=hi, width=S)
        self.d.line(sc((x0, y0, x0, y1)), fill=hi, width=S)
        if dot:
            self.d.ellipse(sc((x0 + 3, y1 - 6, x0 + 5.5, y1 - 3.5)), fill=tuple(c + 12 for c in body) + (255,))

    def tsop(self, box, body=(26, 26, 30)):
        x0, y0, x1, y1 = box
        pin = (196, 196, 190, 255)
        n = int((x1 - x0 - 4) / 2.0)
        for i in range(n):
            x = x0 + 2 + i * (x1 - x0 - 4) / max(1, n - 1)
            self.d.rectangle(sc((x - 0.45, y0 - 2.5, x + 0.45, y0)), fill=pin)
            self.d.rectangle(sc((x - 0.45, y1, x + 0.45, y1 + 2.5)), fill=pin)
        self.qfp(box, body, pins=False)

    def bga(self, box, body=(34, 36, 40), die=None):
        x0, y0, x1, y1 = box
        self.d.rectangle(sc((x0 - 1.5, y0 - 1.5, x1 + 1.5, y1 + 1.5)), fill=(40, 70, 60, 255))
        self.qfp(box, body, pins=False)
        if die:
            dx0, dy0 = x0 + (x1 - x0) * 0.22, y0 + (y1 - y0) * 0.22
            dx1, dy1 = x1 - (x1 - x0) * 0.22, y1 - (y1 - y0) * 0.22
            self.d.rectangle(sc((dx0, dy0, dx1, dy1)), fill=die + (255,))
            self.d.line(sc((dx0, dy0, dx1, dy0)), fill=tuple(min(255, c + 40) for c in die) + (255,), width=S)

    def smd(self, x, y, vertical=False, kind=None):
        kind = kind or self.rng.choice(["r", "c", "c"])
        body = (24, 24, 24) if kind == "r" else (172, 140, 96)
        w, h = (2.2, 4.4) if vertical else (4.4, 2.2)
        box = (x, y, x + w, y + h)
        if not self.free(box, 1):
            return
        self.d.rectangle(sc(box), fill=body + (255,))
        cap = (208, 208, 204, 255)
        if vertical:
            self.d.rectangle(sc((x, y, x + w, y + 1)), fill=cap)
            self.d.rectangle(sc((x, y + h - 1, x + w, y + h)), fill=cap)
        else:
            self.d.rectangle(sc((x, y, x + 1, y + h)), fill=cap)
            self.d.rectangle(sc((x + w - 1, y, x + w, y + h)), fill=cap)

    def sprinkle(self, box, n):
        x0, y0, x1, y1 = box
        for _ in range(n):
            self.smd(self.rng.uniform(x0, x1), self.rng.uniform(y0, y1), self.rng.random() < 0.4)

    def can(self, x, y, r, body=(28, 46, 110)):
        self.d.ellipse(sc((x - r + 1, y - r + 1, x + r + 1, y + r + 1)), fill=(0, 0, 0, 110))
        self.d.ellipse(sc((x - r, y - r, x + r, y + r)), fill=body + (255,))
        self.d.ellipse(sc((x - r * 0.72, y - r * 0.72, x + r * 0.72, y + r * 0.72)), fill=(176, 178, 184, 255))
        self.d.line(sc((x - r * 0.5, y, x + r * 0.5, y)), fill=(120, 122, 128, 255), width=S)
        self.d.line(sc((x, y - r * 0.5, x, y + r * 0.5)), fill=(120, 122, 128, 255), width=S)
        self.d.pieslice(sc((x - r, y - r, x + r, y + r)), 110, 160, fill=(200, 200, 205, 255))

    def crystal(self, x, y, w=12, h=5):
        self.d.rounded_rectangle(sc((x, y, x + w, y + h)), radius=h * S / 2, fill=(196, 198, 202, 255),
                                 outline=(120, 122, 126, 255), width=1)
        self.d.line(sc((x + 2, y + 1.2, x + w - 2, y + 1.2)), fill=(236, 236, 240, 255), width=1)

    def header(self, box, pins, body=(18, 18, 20)):
        x0, y0, x1, y1 = box
        self.d.rectangle(sc((x0 + 1, y0 + 1, x1 + 1, y1 + 1)), fill=(0, 0, 0, 120))
        self.d.rectangle(sc(box), fill=body + (255,))
        for i in range(pins):
            x = x0 + 3 + i * (x1 - x0 - 6) / max(1, pins - 1)
            self.d.rectangle(sc((x - 1, (y0 + y1) / 2 - 1, x + 1, (y0 + y1) / 2 + 1)), fill=(220, 190, 90, 255))

    def shield(self, box, label=None):
        x0, y0, x1, y1 = box
        self.d.rectangle(sc((x0 + 1.5, y0 + 1.5, x1 + 1.5, y1 + 1.5)), fill=(0, 0, 0, 120))
        self.d.rectangle(sc(box), fill=(178, 182, 188, 255), outline=(124, 128, 134, 255), width=S)
        self.d.line(sc((x0 + 1, y0 + 1, x1 - 1, y0 + 1)), fill=(226, 228, 232, 255), width=S)
        for yy in range(int(y0 + 5), int(y1 - 3), 5):
            for xx in range(int(x0 + 5), int(x1 - 3), 5):
                self.d.ellipse(sc((xx - 0.7, yy - 0.7, xx + 0.7, yy + 0.7)), fill=(140, 144, 150, 255))
        if label:
            self.text((x0 + x1) / 2, (y0 + y1) / 2, label, 6, (90, 94, 100), "mm")

    def zif(self, box, vertical=False):
        x0, y0, x1, y1 = box
        self.d.rectangle(sc((x0 + 1, y0 + 1, x1 + 1, y1 + 1)), fill=(0, 0, 0, 110))
        self.d.rectangle(sc(box), fill=(226, 214, 186, 255), outline=(170, 156, 126, 255), width=1)
        if vertical:
            self.d.rectangle(sc((x0 + 2, y0 + 2, x0 + 4, y1 - 2)), fill=(60, 52, 40, 255))
        else:
            self.d.rectangle(sc((x0 + 2, y0 + 2, x1 - 2, y0 + 4)), fill=(60, 52, 40, 255))

    def finish(self, path):
        self.im.putalpha(Image.composite(self.im.getchannel("A"), Image.new("L", self.im.size, 0), self.mask))
        out = self.im.resize((W, H), Image.LANCZOS)
        out.save(path)
        print(path)


def silk_logo(b):
    # As the GBA board has it, bottom right of the title chip.
    b.text(206, 160, "2026", 11, anchor="ls")
    b.text(238, 161, "Slot.", 17, anchor="ls")


# What the board sits in, drawn under it as gba_interior.png is under the GBA's: a cart's back
# shell, or the console's own housing.

def erode(mask, px):
    for _ in range(int(px * S / 2)):
        mask = mask.filter(ImageFilter.MinFilter(5))
    return mask


def shade(rgb, by):
    return tuple(max(0, min(255, c + by)) for c in rgb) + (255,)


def housing(path, outer, base, board_shape, wall=9, inner=None, bosses=(), ridges=(), extra=None):
    """The housing: its outline, a raised wall all round, the floor inside, the board's shadow on
    it, screw bosses (they show through the board's holes) and grip ridges on the wall."""
    size = (W * S, H * S)
    om = Image.new("L", size, 0)
    outer(ImageDraw.Draw(om))
    if inner:
        im_ = Image.new("L", size, 0)
        inner(ImageDraw.Draw(im_))
    else:
        im_ = erode(om, wall)
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    noise = Image.effect_noise(size, 10).filter(ImageFilter.GaussianBlur(1))
    lit = Image.new("RGBA", size, shade(base, 18))
    lit2 = Image.new("RGBA", size, shade(base, 10))
    im.paste(Image.composite(lit, lit2, noise.point(lambda v: 255 if v > 128 else 0)), (0, 0), om)
    floor = Image.new("RGBA", size, shade(base, -8))
    im.paste(floor, (0, 0), im_)

    # The wall's lip catches the light, its inner face falls into shadow.
    lip = om.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    im.paste(Image.new("RGBA", size, shade(base, -46)), (0, 0), Image.composite(lip, Image.new("L", size, 0), om))
    inner_edge = im_.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5))
    im.paste(Image.new("RGBA", size, shade(base, -28)), (0, 0), Image.composite(inner_edge, Image.new("L", size, 0), im_))
    glow = ImageChops.subtract(erode(om, 1.5), erode(om, 3))
    im.paste(Image.new("RGBA", size, shade(base, 34)), (0, 0), glow)

    d = ImageDraw.Draw(im)
    for x0, y0, x1, y1 in ridges:
        d.line(sc((x0, y0, x1, y1)), fill=shade(base, -36), width=S)
        d.line(sc((x0, y0 + 1, x1, y1 + 1)), fill=shade(base, 30), width=S // 2 or 1)
    for x, y in bosses:
        d.ellipse(sc((x - 7, y - 7, x + 8, y + 8)), fill=shade(base, -40))
        d.ellipse(sc((x - 7, y - 7, x + 7, y + 7)), fill=shade(base, 22))
        d.ellipse(sc((x - 4.5, y - 4.5, x + 4.5, y + 4.5)), fill=shade(base, -6))
        d.ellipse(sc((x - 2.2, y - 2.2, x + 2.2, y + 2.2)), fill=shade(base, -80))
    if extra:
        extra(d, base)

    # The board's shadow, down and to the right of where it lies.
    bm = Image.new("L", size, 0)
    board_shape(ImageDraw.Draw(bm))
    bm = ImageChops.offset(bm, int(2 * S), int(3 * S)).filter(ImageFilter.GaussianBlur(3 * S))
    dark = Image.new("RGBA", size, shade(base, -70))
    shadow = Image.composite(bm.point(lambda v: v * 3 // 4), Image.new("L", size, 0), om)
    im.paste(dark, (0, 0), shadow)

    im.putalpha(om)
    im.resize((W, H), Image.LANCZOS).save(path)
    print(path)


# A cart's back shell is drawn in neutral grey: slot blends the cart's own colour into it as it
# does a GBA's, so a black Mega Drive cart opens on black plastic and a grey NES cart on grey.
NEUTRAL = (128, 128, 128)


def ps1():
    b = Board(1994, (26, 84, 52), (14, 52, 32), (40, 108, 66), (226, 230, 214))

    def shape(md):
        md.rounded_rectangle(sc((14, 12, 346, 184)), radius=6 * S, fill=255)
        md.rectangle(sc((150, 12, 210, 18)), fill=0)

    b.outline(shape)
    holes = ((24, 22), (336, 22), (24, 150), (336, 150))
    for x, y in holes:
        b.hole(x, y)

    # Copper first, parts on top.
    b.bus(132, 56, 196, 40, 6)
    b.bus(132, 120, 200, 150, 5)
    b.bus(280, 54, 274, 96, 5, horizontal=False)
    b.bus(40, 130, 60, 150, 5, horizontal=False)
    b.bus(150, 22, 186, 44, 4, horizontal=False)
    for y in range(24, 74, 7):
        b.run([(282, y), (276, y), (270, y + 6), (230, y + 6)])
    b.run([(24, 34), (24, 120), (40, 136)])
    b.run([(52, 30), (52, 40), (58, 50)])
    b.run([(140, 70), (190, 70), (196, 76)])
    b.run([(140, 100), (186, 100), (192, 106)])

    # The title chip: the main CPU, a big QFP.
    b.qfp(ROM, (20, 22, 28))
    b.silk_box((ROM[0] - 6, ROM[1] - 6, ROM[2] + 6, ROM[3] + 6))
    b.text(ROM[0] - 6, ROM[1] - 14, "IC103", 5)

    # GPU, video RAM, main RAM, sound, CD controller.
    b.qfp((214, 22, 266, 68), (24, 26, 30))
    b.text(214, 76, "IC203", 5)
    b.tsop((286, 24, 336, 38))
    b.tsop((286, 48, 336, 62))
    b.text(286, 72, "IC106  IC107", 5)
    b.qfp((290, 92, 334, 132), (26, 26, 30))
    b.text(290, 140, "IC305", 5)
    b.qfp((24, 40, 48, 64), (28, 28, 32))
    b.text(22, 74, "IC732", 5)
    b.crystal(148, 116)
    b.text(148, 128, "X101", 5)
    b.can(30, 98, 8)
    b.can(30, 118, 6, (24, 24, 26))
    b.can(176, 30, 6)
    b.can(280, 104, 5, (24, 24, 26))

    # The edge, toward the front ports: pad and memory card, AV out, power.
    b.header((22, 164, 118, 178), 14)
    b.text(22, 160, "CN1  PAD / CARD", 5, anchor="ls")
    b.d.rectangle(sc((136, 164, 192, 180)), fill=(150, 152, 158, 255), outline=(96, 98, 104, 255), width=S)
    b.d.rectangle(sc((142, 168, 186, 176)), fill=(32, 32, 36, 255))
    b.text(136, 160, "AV", 5, anchor="ls")
    b.header((298, 164, 336, 178), 4, (232, 228, 214))
    b.text(298, 160, "PWR", 5, anchor="ls")

    b.sprinkle((140, 22, 206, 66), 12)
    b.sprinkle((300, 142, 340, 158), 6)
    b.sprinkle((18, 84, 56, 150), 12)
    b.sprinkle((196, 164, 290, 180), 8)
    b.sprinkle((140, 132, 196, 158), 8)
    silk_logo(b)
    b.finish(ROOT / "assets/ps1_board.png")

    # The console's own housing, open: grey plastic, the front with its pad and card ports.
    def outer(md):
        md.rounded_rectangle(sc((1, 1, 359, 211)), radius=16 * S, fill=255)

    def inner(md):
        md.rounded_rectangle(sc((9, 8, 351, 189)), radius=10 * S, fill=255)

    def front(d, base):
        for x0 in (26, 214):
            # The memory card slot, then the pad port beside it.
            d.rounded_rectangle(sc((x0, 194, x0 + 40, 200)), radius=2 * S, fill=shade(base, -120))
            d.line(sc((x0, 201, x0 + 40, 201)), fill=shade(base, 30), width=S // 2 or 1)
            d.rounded_rectangle(sc((x0 + 50, 192, x0 + 112, 205)), radius=5 * S, fill=shade(base, -110))
            d.rounded_rectangle(sc((x0 + 54, 195, x0 + 108, 202)), radius=3 * S, fill=shade(base, -60))
        d.ellipse(sc((172, 196, 180, 204)), fill=shade(base, -60))
        d.ellipse(sc((173.5, 197.5, 178.5, 202.5)), fill=(70, 150, 90, 255))

    housing(ROOT / "assets/ps1_interior.png", outer, (196, 193, 186), shape, inner=inner,
            bosses=holes + ((20, 176), (340, 176)), extra=front)


def psp():
    b = Board(2004, (22, 58, 74), (12, 36, 48), (34, 80, 98), (214, 222, 226))

    def shape(md):
        md.rounded_rectangle(sc((20, 30, 340, 182)), radius=76 * S, fill=255)

    b.outline(shape)
    holes = ((104, 38), (256, 38), (104, 174), (256, 174))
    for x, y in holes:
        b.hole(x, y, 3.5)

    b.bus(132, 66, 146, 52, 4)
    b.bus(132, 118, 198, 132, 5)
    b.bus(48, 142, 60, 158, 5, horizontal=False)
    b.run([(30, 96), (30, 124), (40, 134)])
    b.run([(150, 152), (196, 152), (200, 148)])
    b.run([(262, 64), (268, 70), (268, 78)])

    # The title chip: the system chip, a BGA with no legs.
    b.bga(ROM, (30, 32, 36))
    b.text(ROM[0], ROM[1] - 8, "IC1001", 5)

    # Memory beside it, the shield over the radio, flex connectors.
    b.bga((146, 36, 182, 64), (36, 38, 42))
    b.text(146, 70, "IC2001", 5)
    b.shield((200, 34, 262, 74), "WLAN")
    b.bga((66, 148, 96, 170), (34, 36, 40))
    b.bga((28, 94, 46, 118), (36, 38, 42))
    b.zif((270, 50, 312, 60))
    b.text(270, 46, "CN3", 5, anchor="ls")
    b.zif((130, 166, 190, 176))
    b.text(130, 162, "CN1  LCD", 5, anchor="ls")
    b.zif((210, 168, 250, 176))
    b.crystal(186, 72, 10, 4)

    b.sprinkle((100, 144, 200, 180), 14)
    b.sprinkle((28, 70, 56, 140), 12)
    b.sprinkle((200, 164, 260, 180), 6)
    b.sprinkle((186, 36, 198, 66), 4)
    silk_logo(b)
    b.finish(ROOT / "assets/psp_board.png")

    # The handheld's own outline: the long rounded body, the shoulder buttons over its corners.
    def outer(md):
        md.rounded_rectangle(sc((2, 12, 358, 200)), radius=94 * S, fill=255)
        md.rounded_rectangle(sc((46, 4, 120, 30)), radius=8 * S, fill=255)
        md.rounded_rectangle(sc((240, 4, 314, 30)), radius=8 * S, fill=255)

    def inner(md):
        md.rounded_rectangle(sc((12, 22, 348, 190)), radius=84 * S, fill=255)

    def trim(d, base):
        # The shoulder buttons are grey, set apart from the body by a seam.
        for x0, x1 in ((46, 120), (240, 314)):
            d.rounded_rectangle(sc((x0, 4, x1, 16)), radius=6 * S, fill=(92, 94, 100, 255))
            d.line(sc((x0 + 6, 6, x1 - 6, 6)), fill=(150, 152, 158, 255), width=S // 2 or 1)
        d.rounded_rectangle(sc((2, 12, 358, 200)), radius=94 * S, outline=(110, 112, 118, 255), width=S)

    housing(ROOT / "assets/psp_interior.png", outer, (30, 30, 34), shape, inner=inner,
            bosses=holes, extra=trim)


def fingers(b, y0, y1, n, x0=30, x1=330, gold=(201, 150, 62)):
    """The edge connector: a row of gold fingers along the bottom, each with its trace."""
    pitch = (x1 - x0) / n
    for i in range(n):
        x = x0 + i * pitch + pitch * 0.18
        w = pitch * 0.64
        b.run([(x + w / 2, y0 - 9), (x + w / 2, y0)], 1.0, False)
        b.via(x + w / 2, y0 - 9, 1.3)
        b.d.rectangle(sc((x, y0, x + w, y1)), fill=gold + (255,))
        b.d.rectangle(sc((x, y0, x + w * 0.35, y1)), fill=tuple(min(255, c + 30) for c in gold) + (255,))


def dip(b, box, body=(24, 24, 28), notch=True):
    """A through-hole chip: legs down both long sides, a notch at the top."""
    x0, y0, x1, y1 = box
    legs = int((y1 - y0 - 4) / 5)
    for i in range(legs):
        y = y0 + 4 + i * (y1 - y0 - 8) / max(1, legs - 1)
        for x in (x0 - 3, x1):
            b.d.rectangle(sc((x, y - 1, x + 3, y + 1)), fill=(190, 192, 196, 255))
    b.qfp(box, body, pins=False, dot=False)
    if notch:
        cx = (x0 + x1) / 2
        b.d.pieslice(sc((cx - 3, y0 - 3, cx + 3, y0 + 3)), 0, 180, fill=tuple(c + 14 for c in body) + (255,))


def sop(b, box, body=(24, 24, 28)):
    """A surface-mount chip: short legs down both long sides."""
    x0, y0, x1, y1 = box
    legs = int((y1 - y0 - 4) / 2.6)
    for i in range(legs):
        y = y0 + 3 + i * (y1 - y0 - 6) / max(1, legs - 1)
        b.d.rectangle(sc((x0 - 3, y - 0.6, x0, y + 0.6)), fill=(196, 196, 190, 255))
        b.d.rectangle(sc((x1, y - 0.6, x1 + 3, y + 0.6)), fill=(196, 196, 190, 255))
    b.qfp(box, body, pins=False)


def coin(b, x, y, r=17):
    """A coin cell held by its tab: a save battery."""
    b.d.ellipse(sc((x - r + 1.5, y - r + 1.5, x + r + 1.5, y + r + 1.5)), fill=(0, 0, 0, 110))
    b.d.ellipse(sc((x - r, y - r, x + r, y + r)), fill=(170, 174, 180, 255), outline=(110, 114, 120, 255), width=S)
    b.d.ellipse(sc((x - r * 0.8, y - r * 0.8, x + r * 0.8, y + r * 0.8)), outline=(200, 204, 210, 255), width=S)
    b.d.rectangle(sc((x - 4, y - r - 4, x + 4, y - r + 6)), fill=(186, 190, 196, 255))
    b.text(x, y, "CR2032", 4.5, (104, 108, 114), "mm")


def cart_board(name, seed, colours, shape, edge, parts, holes, outer, ridges=(), logo=(206, 160)):
    b = Board(seed, *colours)
    b.keep = [ROM, SOCKETS]
    b.outline(shape)
    for x, y in holes:
        b.hole(x, y, 4)
    parts(b)
    fingers(b, *edge)
    b.text(logo[0], logo[1], "2026", 11, anchor="ls")
    b.text(logo[0] + 32, logo[1] + 1, "Slot.", 17, anchor="ls")
    b.finish(ROOT / f"assets/{name}_board.png")
    housing(ROOT / f"assets/{name}_interior.png", outer, NEUTRAL, shape, bosses=holes, ridges=ridges)


def edge_shape(top, side, edge_x, edge_y, r=6):
    """A board with an edge connector tab: the body down to edge_y, the tab below it."""
    def shape(md):
        md.rounded_rectangle(sc((side, top, W - side, edge_y)), radius=r * S, fill=255)
        md.rectangle(sc((edge_x, edge_y - 8, W - edge_x, 204)), fill=255)
    return shape


def side_ridges(x0, x1, y0, y1, step):
    """Grip ridges on both sides of a shell, mirrored."""
    out = []
    for y in range(y0, y1, step):
        out.append((x0, y, x1, y))
        out.append((W - x1, y, W - x0, y))
    return tuple(out)


def nes():
    def parts(b):
        dip(b, ROM, (26, 26, 30))
        b.text(ROM[0], ROM[1] - 8, "PRG", 5)
        dip(b, (150, 22, 196, 70), (26, 26, 30))
        b.text(150, 76, "CHR", 5)
        dip(b, (226, 26, 254, 66), (30, 30, 34))
        b.text(226, 72, "CIC", 5)
        b.bus(132, 60, 150, 50, 5)
        b.bus(196, 40, 226, 46, 4)
        for x in range(266, 322, 9):
            b.run([(x, 40), (x, 70), (x - 6, 76)])
        b.can(300, 110, 7)
        b.sprinkle((276, 86, 330, 150), 10)
        b.sprinkle((30, 40, 56, 146), 10)
        b.text(28, 154, "NES-ROM-01", 5)

    # The NES shell: square, its grip grooved down both sides.
    def outer(md):
        md.rounded_rectangle(sc((2, 2, 358, 230)), radius=5 * S, fill=255)

    cart_board("nes", 1985, ((30, 92, 56), (16, 58, 34), (44, 116, 70), (226, 230, 214)),
               edge_shape(14, 24, 30, 168, 4), (170, 200, 36, 36, 324), parts,
               ((36, 30), (324, 30)), outer, side_ridges(4, 10, 40, 160, 7))


def snes():
    def parts(b):
        sop(b, ROM, (24, 24, 28))
        b.text(ROM[0], ROM[1] - 8, "U1 MASK ROM", 5)
        sop(b, (150, 24, 188, 64), (26, 26, 30))
        b.text(150, 70, "U2 SRAM", 5)
        dip(b, (214, 28, 238, 64), (30, 30, 34))
        b.text(214, 70, "U3 CIC", 5)
        coin(b, 290, 46)
        b.bus(132, 56, 150, 40, 5)
        b.bus(188, 44, 214, 46, 4)
        b.sprinkle((32, 70, 56, 156), 10)
        b.sprinkle((250, 70, 330, 80), 6)
        b.sprinkle((318, 90, 332, 156), 4)
        b.text(32, 44, "SHVC-1A3B", 5)

    # The Super Famicom shell: round top corners, a grip scooped from each side.
    def outer(md):
        md.rounded_rectangle(sc((2, 2, 358, 230)), radius=26 * S, fill=255)
        md.ellipse(sc((-8, 64, 12, 150)), fill=0)
        md.ellipse(sc((348, 64, 368, 150)), fill=0)

    cart_board("snes", 1990, ((28, 88, 54), (15, 55, 33), (42, 112, 68), (226, 230, 214)),
               edge_shape(14, 26, 40, 168, 8), (170, 200, 31, 48, 312), parts,
               ((40, 26), (320, 26)), outer, side_ridges(14, 20, 80, 136, 6))


def md():
    def parts(b):
        sop(b, ROM, (22, 22, 26))
        b.text(ROM[0], ROM[1] - 8, "IC1 ROM", 5)
        sop(b, (160, 26, 190, 60), (26, 26, 30))
        b.text(160, 66, "IC2", 5)
        b.bus(132, 50, 160, 40, 5)
        b.bus(132, 112, 142, 150, 4)
        for x in range(214, 322, 8):
            b.run([(x, 30), (x, 60), (x + 5, 66)], 1.0)
        b.can(300, 112, 6)
        b.sprinkle((30, 60, 56, 156), 10)
        b.sprinkle((200, 20, 330, 26), 4)
        b.text(32, 44, "171-5703", 5)

    # The Mega Drive shell: rounded, its top ribbed across.
    def outer(md):
        md.rounded_rectangle(sc((2, 2, 358, 230)), radius=16 * S, fill=255)

    top_ribs = tuple((x, 3, x, 9) for x in range(110, 252, 6))
    cart_board("md", 1988, ((24, 82, 62), (12, 50, 38), (38, 106, 80), (226, 230, 214)),
               edge_shape(14, 24, 34, 166, 6), (168, 200, 32, 44, 316), parts,
               ((36, 28), (324, 28)), outer, top_ribs + side_ridges(4, 10, 120, 170, 6))


def sms():
    def parts(b):
        dip(b, ROM, (24, 24, 28))
        b.text(ROM[0], ROM[1] - 8, "IC1 ROM", 5)
        dip(b, (166, 26, 190, 62), (30, 30, 34))
        b.text(166, 68, "IC2 MAPPER", 5)
        b.bus(132, 56, 166, 40, 4)
        for y in range(30, 70, 8):
            b.run([(200, y), (290, y), (296, y + 6)])
        b.can(316, 104, 6)
        b.sprinkle((32, 60, 56, 156), 8)
        b.sprinkle((290, 120, 330, 156), 6)
        b.text(32, 44, "171-5519", 5)

    # The Master System shell: wide and square, a step along its top.
    def outer(md):
        md.rounded_rectangle(sc((2, 2, 358, 230)), radius=4 * S, fill=255)

    step = ((14, 12, 346, 12),)
    cart_board("sms", 1986, ((34, 96, 60), (18, 60, 36), (48, 120, 74), (226, 230, 214)),
               edge_shape(18, 26, 60, 168, 6), (170, 200, 25, 70, 290), parts,
               ((38, 30), (322, 30)), outer, step + side_ridges(4, 10, 60, 150, 8))


def gg():
    def parts(b):
        sop(b, ROM, (24, 26, 30))
        b.text(ROM[0], ROM[1] - 8, "IC1 ROM", 5)
        sop(b, (162, 28, 186, 58), (28, 30, 34))
        b.text(162, 64, "IC2", 5)
        b.bus(132, 56, 162, 42, 4)
        for x in range(206, 316, 9):
            b.run([(x, 32), (x, 64), (x - 5, 70)])
        b.sprinkle((34, 60, 56, 156), 8)
        b.sprinkle((290, 100, 328, 156), 6)
        b.text(34, 48, "171-5642", 5)

    # The Game Gear shell: round all over, the bottom corners cut in toward the edge.
    def outer(md):
        md.rounded_rectangle(sc((2, 2, 358, 230)), radius=30 * S, fill=255)
        md.polygon([sc((0, 190)), sc((22, 212)), sc((0, 212))], fill=0)
        md.polygon([sc((360, 190)), sc((338, 212)), sc((360, 212))], fill=0)

    cart_board("gg", 1991, ((20, 74, 70), (10, 44, 44), (34, 98, 92), (220, 228, 226)),
               edge_shape(20, 28, 74, 168, 10), (170, 200, 23, 84, 276), parts,
               ((40, 34), (320, 34)), outer, side_ridges(5, 11, 70, 140, 7))


if __name__ == "__main__":
    ps1()
    psp()
    nes()
    snes()
    md()
    sms()
    gg()
