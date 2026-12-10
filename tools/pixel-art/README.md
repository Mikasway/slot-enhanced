# Pixel art

`make_art.py` draws slot's pixel-art wallpapers and boot screens from scratch
(Pillow only): each on a 240 x 160 canvas, upscaled x3 to 720 x 480.

    python tools/pixel-art/make_art.py

It writes next to itself: `wallpapers/` (720 x 480 PNG) and `bootscreens/`
(720 x 480 BMP). What the card ships:

- `card/Wallpapers/*.png`: the wallpapers as drawn.
- `card/System/Bootscreens/*.bmp`: the boot screens shrunk back to 240 x 160
  (nearest neighbour, exact). slot blows them up by whole pixels to the panel.
