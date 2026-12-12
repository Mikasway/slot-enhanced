# -*- coding: utf-8 -*-
"""Generate original pixel-art wallpapers and boot screens for Floppy.

Every image is drawn on a 240x160 logical canvas with a small hand-picked
palette, ordered (Bayer 4x4) dithering for transitions, then upscaled x3 with
NEAREST to 720x480.  Run:  python make_art.py
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

W, H = 240, 160
SCALE = 3
ROOT = os.path.dirname(os.path.abspath(__file__))

B4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def bayer(x, y):
    return (B4[y & 3][x & 3] + 0.5) / 16.0


def hx(s):
    s = s.lstrip('#')
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def P(*names):
    return [None if n is None else hx(n) for n in names]


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


class Canvas:
    def __init__(self, fill='#000000'):
        f = hx(fill) if isinstance(fill, str) else fill
        self.p = [[f] * W for _ in range(H)]

    def set(self, x, y, c):
        if c is not None and 0 <= x < W and 0 <= y < H:
            self.p[y][x] = c

    def get(self, x, y):
        if 0 <= x < W and 0 <= y < H:
            return self.p[y][x]
        return None

    def brighten(self, x, y, c):
        old = self.get(x, y)
        if c is not None and old is not None and lum(c) > lum(old):
            self.p[y][x] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(max(0, y0), min(H, y1)):
            for x in range(max(0, x0), min(W, x1)):
                self.p[y][x] = c

    def small(self):
        img = Image.new('RGB', (W, H))
        img.putdata([c for row in self.p for c in row])
        return img

    def image(self):
        return self.small().resize((W * SCALE, H * SCALE), Image.NEAREST)


# ---------------------------------------------------------------- dithering
def dpick(colors, t, x, y, soft=0.5):
    """Pick a colour along a list: solid bands, Bayer-dithered transitions.
    `soft` = fraction of each band used by the dither ramp (0 = hard edge).
    Ramps are quantised to 25% steps so the patterns stay clean."""
    n = len(colors)
    if n == 1:
        return colors[0]
    t = min(max(t, 0.0), 1.0) * (n - 1)
    i = int(t)
    if i >= n - 1:
        return colors[-1]
    f = t - i
    if soft <= 0:
        f2 = 1.0 if f >= 0.5 else 0.0
    else:
        f2 = min(max((f - (1 - soft) / 2) / soft, 0.0), 1.0)
    f2 = round(f2 * 4) / 4
    return colors[i + 1] if f2 > bayer(x, y) else colors[i]


def vgrad(c, y0, y1, colors, soft=0.5, x0=0, x1=W, cond=None):
    span = max(1, y1 - y0 - 1)
    for y in range(max(0, y0), min(H, y1)):
        t = (y - y0) / span
        for x in range(x0, x1):
            if cond and not cond(x, y):
                continue
            c.set(x, y, dpick(colors, t, x, y, soft))


def glow(c, cx, cy, rx, colors, ry=None, soft=0.6, brighten=True, cond=None):
    ry = ry or rx
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            d = math.hypot((x - cx) / rx, (y - cy) / ry)
            if d > 1 or (cond and not cond(x, y)):
                continue
            col = dpick(colors, d, x, y, soft)
            if brighten:
                c.brighten(x, y, col)
            else:
                c.set(x, y, col)


def disc(c, cx, cy, r, col, cond=None):
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + r * 0.6:
                if not cond or cond(x, y):
                    c.set(x, y, col)


def in_disc(x, y, cx, cy, r):
    return (x - cx) ** 2 + (y - cy) ** 2 <= r * r + r * 0.6


def sphere(c, cx, cy, r, colors, light=(-0.6, -0.5, 0.6), soft=0.5, band=None, cond=None):
    ln = math.sqrt(sum(v * v for v in light))
    lx, ly, lz = (v / ln for v in light)
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if not in_disc(x, y, cx, cy, r) or (cond and not cond(x, y)):
                continue
            nx, ny = (x - cx) / (r + 0.5), (y - cy) / (r + 0.5)
            nz = math.sqrt(max(0.0, 1 - nx * nx - ny * ny))
            t = max(0.0, nx * lx + ny * ly + nz * lz)
            cols = colors
            if band and band(y):
                cols = [colors[0]] + colors[:-1]
            c.set(x, y, dpick(cols, t, x, y, soft))


# -------------------------------------------------------------------- noise
class Noise:
    def __init__(self, rng, cell, octaves=3, persistence=0.5):
        self.layers = []
        for o in range(octaves):
            cs = cell / (2 ** o)
            gw, gh = int(W / cs) + 3, int(H / cs) + 3
            grid = [[rng.random() for _ in range(gw)] for _ in range(gh)]
            self.layers.append((cs, grid, gw, gh, persistence ** o))
        self.norm = sum(l[4] for l in self.layers)

    def __call__(self, x, y):
        s = 0.0
        for cs, g, gw, gh, a in self.layers:
            u, v = x / cs, y / cs
            i, j = int(math.floor(u)), int(math.floor(v))
            fu, fv = u - i, v - j
            fu = fu * fu * (3 - 2 * fu)
            fv = fv * fv * (3 - 2 * fv)
            i0, i1, j0, j1 = i % gw, (i + 1) % gw, j % gh, (j + 1) % gh
            top = g[j0][i0] * (1 - fu) + g[j0][i1] * fu
            bot = g[j1][i0] * (1 - fu) + g[j1][i1] * fu
            s += a * (top * (1 - fv) + bot * fv)
        return s / self.norm


# ------------------------------------------------------------------ shapes
def mdp(rng, n, amp, rough=0.55):
    size = 1
    while size < n:
        size *= 2
    a = [0.0] * (size + 1)
    a[0], a[size] = rng.uniform(-1, 1) * amp, rng.uniform(-1, 1) * amp
    step, scale = size, amp
    while step > 1:
        half = step // 2
        for i in range(half, size, step):
            a[i] = (a[i - half] + a[i + half]) / 2 + rng.uniform(-1, 1) * scale
        scale *= rough
        step = half
    return a[:n]


def sines(x, comps):
    return sum(a * math.sin(x * f + p) for a, f, p in comps)


def find_peaks(ridge, win):
    peaks = []
    for x in range(len(ridge)):
        lo, hi = max(0, x - win), min(len(ridge), x + win + 1)
        if ridge[x] == min(ridge[lo:hi]) and (not peaks or x - peaks[-1] > win):
            peaks.append(x)
    return peaks or [len(ridge) // 2]


def peak_ridge(rng, peaks, jitter=2.0, rough=0.6, floor=None):
    """Ridge built from explicit peaks (px, py, left_slope, right_slope[, power]).
    Returns the ridge and, for each column, the index of the owning peak."""
    j = mdp(rng, W, jitter, rough) if jitter else [0.0] * W
    ridge, owner = [], []
    for x in range(W):
        best = None
        for i, pk in enumerate(peaks):
            px, py, sl, sr = pk[:4]
            pw = pk[4] if len(pk) > 4 else 1.0
            dx = x - px
            y = py + (sl if dx < 0 else sr) * (abs(dx) ** pw)
            if best is None or y < best[0]:
                best = (y, i)
        y = best[0] + j[x]
        if floor is not None:
            y = min(y, floor + j[x] * 0.5)
        ridge.append(int(round(y)))
        owner.append(best[1])
    return ridge, owner


def faceted(c, rng, ridge, owner, peaks, y_bottom, shadow, lit, light_right=True,
            slopes=(-0.35, 0.35), curve=0.0, wobble=1.0, snow=None):
    """Silhouette whose faces are split into lit / shadow sides along a
    slanted spine line that drops from each peak (mountains, dunes)."""
    spines = [(rng.uniform(*slopes), rng.uniform(0, 6.28)) for _ in peaks]
    for x in range(W):
        px, py = peaks[owner[x]][:2]
        k, wob = spines[owner[x]]
        for y in range(max(0, ridge[x]), y_bottom):
            d = y - py
            sx = px + d * k + curve * d * d + math.sin(y * 0.4 + wob) * wobble
            is_lit = (x > sx) if light_right else (x < sx)
            col = lit if is_lit else shadow
            if snow and y < ridge[x] + snow['depth'][x]:
                col = snow['lit'] if is_lit else snow['shadow']
            c.set(x, y, col)


def snow_depth(rng, ridge, line, scale=0.7):
    """Snow thickness per column: thicker on high peaks, ragged lower edge
    with a few streaks running down gullies."""
    out = []
    for x in range(W):
        d = max(0.0, (line - ridge[x]) * scale)
        if d > 0:
            d += rng.choice((0, 0, 1, 1, 2)) + (rng.randint(1, 3) if rng.random() < 0.06 else 0)
        out.append(int(d))
    return out


def fill_ridge(c, ridge, y_bottom, col):
    for x in range(W):
        for y in range(max(0, ridge[x]), y_bottom):
            c.set(x, y, col)


def conifer(c, x, base, h, col, wr=0.42):
    top = base - h
    tier = max(3, h // 4)
    for y in range(top, base + 1):
        r = y - top
        hw = int(r * wr * 0.55 + (r % tier) * wr * 0.6)
        for xx in range(x - hw, x + hw + 1):
            c.set(xx, y, col)
    for y in range(base, base + 3):
        c.set(x, y, col)


def puff_cloud(c, puffs, cols, light=(-0.5, -0.8, 0.5), base_y=None, soft=0.5, cond=None):
    ln = math.sqrt(sum(v * v for v in light))
    lx, ly, lz = (v / ln for v in light)
    for p in sorted(puffs, key=lambda q: q[1]):
        cx, cy, rx = p[0], p[1], p[2]
        ry = p[3] if len(p) > 3 else rx
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            if base_y is not None and y > base_y:
                continue
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                dx, dy = (x - cx) / (rx + 0.4), (y - cy) / (ry + 0.4)
                d2 = dx * dx + dy * dy
                if d2 > 1 or (cond and not cond(x, y)):
                    continue
                nz = math.sqrt(1 - d2)
                t = (dx * lx + dy * ly + nz * lz + 0.25) / 1.25
                col = dpick(cols, t, x, y, soft)
                if base_y is not None and y >= base_y:
                    col = cols[0]
                c.set(x, y, col)


def star(c, x, y, core, arm=None, arm2=None):
    c.set(x, y, core)
    if arm:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            c.set(x + dx, y + dy, arm)
    if arm2:
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            c.set(x + dx, y + dy, arm2)


def starfield(c, rng, n, y0, y1, cols, power=1.0, cond=None):
    """Random single-pixel stars, biased toward the top with `power`>1."""
    for _ in range(n):
        x = rng.randrange(W)
        y = y0 + int((y1 - y0) * (rng.random() ** power))
        if cond and not cond(x, y):
            continue
        c.set(x, y, rng.choice(cols))


def crescent(c, cx, cy, r, col, ox, oy, rim=None):
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if in_disc(x, y, cx, cy, r) and not in_disc(x, y, cx + ox, cy + oy, r - 0.5):
                c.set(x, y, col)


def write_png(img, name, folder='wallpapers'):
    d = os.path.join(ROOT, folder)
    os.makedirs(d, exist_ok=True)
    img.save(os.path.join(d, name + '.png'))


def palette_size(c):
    return len({px for row in c.p for px in row})


# =============================================================== WALLPAPERS
# Layout reminder (logical px): Floppy draws white text over the top band
# (y ~7..37) and menus down to ~87, carts sit in y 40..120 and a dark bar
# covers y 140..160.  So: everything mid-to-dark, small glowing accents,
# calm flat silhouettes in the middle.

def wp_crepuscule():
    rng = random.Random(11)
    c = Canvas()
    HZ = 92
    sky = P('#0f0a22', '#170f30', '#22123c', '#311545', '#46194c', '#5e1f4e',
            '#7a284c', '#963446', '#b0453e')
    vgrad(c, 0, HZ, sky, soft=0.6)
    # low warm glow around the setting sun
    glow(c, 150, HZ, 70, P('#c8603c', '#b0453e', '#963446', None), ry=26)
    # faint stars high up
    starfield(c, rng, 40, 0, 34, P('#3a2a5e', '#4a3870', '#6a5890'), power=1.4)
    star(c, 34, 9, hx('#a898d0'), hx('#3a2a5e'))
    star(c, 205, 17, hx('#a898d0'), hx('#3a2a5e'))
    # long streak clouds lit from below by the sun (low contrast)
    ccols = P('#22123c', '#311545', '#5e1f4e', '#963446')
    for (x0, x1, y, th) in ((6, 92, 48, 3), (120, 230, 58, 3), (40, 140, 68, 2),
                            (160, 236, 76, 2), (-10, 60, 80, 2)):
        x = x0
        puffs = []
        while x < x1:
            rx = rng.randint(7, 15)
            puffs.append((x + rx, y + rng.randint(-1, 1), rx, th + rng.randint(0, 1)))
            x += rx + rng.randint(2, 8)
        puff_cloud(c, puffs, ccols, light=(0.0, 0.9, 0.35))
    # sun: small, sitting on the horizon
    disc(c, 150, HZ - 1, 6, hx('#e8803c'), cond=lambda x, y: y < HZ)
    disc(c, 150, HZ - 1, 5, hx('#f8a848'), cond=lambda x, y: y < HZ)
    disc(c, 149, HZ - 2, 3, hx('#ffd27a'), cond=lambda x, y: y < HZ)
    # headland on the left, islet on the right
    land = hx('#1a0e2a')
    head = [int(HZ - max(0, 22 - x * 0.28) - sines(x, [(2.5, 0.31, 1), (1.2, 0.8, 2)])) for x in range(W)]
    for x in range(0, 84):
        for y in range(min(head[x], HZ), HZ):
            c.set(x, y, land)
    for x in range(196, 228):
        top = HZ - int(4 * math.sin((x - 196) / 32 * math.pi) + 0.5 * math.sin(x))
        for y in range(top, HZ):
            c.set(x, y, land)
    # sea
    sea = P('#3e1a48', '#2c1640', '#1f1236', '#160e2c', '#0f0a22', '#0b081a')
    vgrad(c, HZ, H, sea, soft=0.6)
    # wave glints: short near horizon, longer and sparser closer
    for y in range(HZ + 1, 140):
        d = y - HZ
        n = max(1, int(10 - d * 0.12))
        for _ in range(n):
            if rng.random() < 0.55:
                ln = 1 + int(d * 0.12) + rng.randint(0, 2)
                x = rng.randrange(W)
                col = hx('#5e1f4e') if d < 10 else (hx('#46194c') if d < 26 else hx('#2c1640'))
                for i in range(ln):
                    c.set(x + i, y, col)
    # sun reflection column, fading and breaking up
    refl = P('#ffd27a', '#f8a848', '#e8803c', '#b0453e', '#7a284c', '#5e1f4e')
    for y in range(HZ, HZ + 44):
        d = y - HZ
        t = d / 44
        w = 7 + d * 0.25
        x = int(150 - w)
        while x < 150 + w:
            seg = rng.randint(1, 4)
            if rng.random() < 0.75 - t * 0.45:
                col = dpick(refl, t + rng.uniform(-0.08, 0.08), x, y, 0.7)
                for i in range(seg):
                    if abs(x + i - 150) < w:
                        c.set(x + i, y, col)
            x += seg + rng.randint(1, 3)
    # horizon line sparkle
    for x in range(84, 196):
        if c.get(x, HZ) and rng.random() < 0.3:
            c.set(x, HZ, hx('#963446'))
    return c


def wp_montagnes():
    rng = random.Random(7)
    c = Canvas()
    sky = P('#050818', '#080d22', '#0c132e', '#11193a', '#172146', '#1e2b54')
    vgrad(c, 0, 100, sky, soft=0.6)
    # moon + halo (small)
    glow(c, 190, 26, 24, P('#1e2b54', '#172146', None))
    disc(c, 190, 26, 6, hx('#c4c8b4'))
    for (x, y) in ((188, 24), (189, 24), (192, 28), (186, 28), (193, 23)):
        c.set(x, y, hx('#9aa094'))
    for (x, y) in ((192, 31), (194, 30), (195, 29), (195, 28)):
        c.set(x, y, hx('#9aa094'))
    # stars, denser high up, dim
    moon = lambda x, y: (x - 190) ** 2 + (y - 26) ** 2 > 150
    starfield(c, rng, 170, 0, 78, P('#2a3866', '#34457a', '#3e5288', '#56689a'), power=1.5, cond=moon)
    for _ in range(9):
        x, y = rng.randrange(8, 232), rng.randrange(4, 50)
        if moon(x, y):
            star(c, x, y, hx('#b8c4e4'), hx('#34457a'))
    # far range with snow caps (moonlight from the right)
    fpk = [(-6, 66, 0.8, 0.8), (30, 54, 0.9, 0.7), (74, 46, 0.75, 0.95), (112, 58, 0.8, 0.8),
           (150, 42, 0.85, 0.7), (198, 52, 0.7, 0.9), (246, 60, 0.8, 0.8)]
    far, own = peak_ridge(rng, fpk, jitter=3.0, rough=0.62, floor=82)
    faceted(c, rng, far, own, fpk, 120, hx('#17234a'), hx('#26385f'), slopes=(-0.15, 0.45),
            snow=dict(depth=snow_depth(rng, far, 64), lit=hx('#7486b0'), shadow=hx('#3e5080')))
    vgrad(c, 76, 98, P(None, '#1e2b54'), soft=1.0)
    # middle range
    mpk = [(10, 84, 0.6, 0.7), (58, 76, 0.7, 0.6), (104, 88, 0.6, 0.6), (140, 78, 0.6, 0.7),
           (186, 84, 0.7, 0.5), (232, 74, 0.6, 0.7)]
    mid, own = peak_ridge(rng, mpk, jitter=2.0, rough=0.65, floor=100)
    faceted(c, rng, mid, own, mpk, 130, hx('#0f1734'), hx('#18244a'), slopes=(-0.1, 0.5))
    vgrad(c, 104, 118, P(None, '#11193a'), soft=1.0)
    # near hills with pines
    near = [int(116 + sines(x, [(4, 0.035, 1.0), (2, 0.11, 2.0), (1, 0.3, 0.5)])) for x in range(W)]
    dark = hx('#080c1c')
    fill_ridge(c, near, H, dark)
    x = 0
    while x < W:
        conifer(c, x, near[min(x, W - 1)] + 2, rng.randint(7, 17), dark)
        x += rng.randint(3, 8)
    # shooting star
    for i, col in enumerate(P('#b8c4e4', '#56689a', '#3e5288', '#2a3866', '#2a3866')):
        c.set(60 + i * 2, 16 + i, col)
        c.set(61 + i * 2, 16 + i, col)
    return c


def wp_ville():
    rng = random.Random(23)
    c = Canvas()
    sky = P('#0a0717', '#100b22', '#170f2e', '#20123a', '#2c1644', '#3a1a4c', '#4a1e52', '#5c2456')
    vgrad(c, 0, 92, sky, soft=0.6)
    c.rect(0, 92, W, H, hx('#5c2456'))
    starfield(c, rng, 45, 0, 44, P('#2a2048', '#382a58', '#4a3a6a'), power=1.3)
    # crescent moon
    glow(c, 42, 22, 18, P('#2c1644', '#20123a', None))
    crescent(c, 42, 22, 7, hx('#e8d2a8'), 3, -2)
    # thin clouds lit by the city from below
    for (x0, x1, y) in ((70, 170, 40), (150, 236, 52), (0, 80, 58)):
        x, puffs = x0, []
        while x < x1:
            rx = rng.randint(8, 16)
            puffs.append((x + rx, y + rng.randint(-1, 1), rx, rng.randint(2, 4)))
            x += rx + rng.randint(-2, 5)
        puff_cloud(c, puffs, P('#170f2e', '#20123a', '#3a1a4c'), light=(0, 0.9, 0.3))

    def skyline(y_lo, y_hi, wmin, wmax, col, win_cols, style_w, gap=(0, 2), spires=0.0):
        x = -rng.randint(0, 6)
        tallest = None
        while x < W:
            w = rng.randint(wmin, wmax)
            top = rng.randint(y_lo, y_hi)
            for xx in range(x, x + w):
                for yy in range(top, H):
                    c.set(xx, yy, col)
            # rooftop details
            r = rng.random()
            if r < spires:
                mx = x + w // 2
                for yy in range(top - rng.randint(4, 9), top):
                    c.set(mx, yy, col)
            elif r < spires + 0.25 and w > 6:
                c.rect(x + 1, top - 2, x + w - 1, top, col)
                c.rect(x + 2, top - 4, x + w - 2, top - 2, col)
            if 40 < x + w // 2 < 200 and (tallest is None or top < tallest[1]):
                tallest = (x + w // 2, top)
            # windows
            if win_cols:
                mode = rng.choices(['none', 'floors', 'scatter', 'column'], style_w)[0]
                lit_rows = {yy for yy in range(top + 3, H, 3) if rng.random() < 0.25}
                colx = x + 2 + 2 * rng.randrange(max(1, (w - 3) // 2))
                for yy in range(top + 3, H - 2, 3):
                    for xx in range(x + 2, x + w - 2, 2):
                        on = (mode == 'floors' and yy in lit_rows and rng.random() < 0.8) or \
                             (mode == 'scatter' and rng.random() < 0.10) or \
                             (mode == 'column' and xx == colx and rng.random() < 0.85)
                        if on:
                            c.set(xx, yy, rng.choice(win_cols))
            x += w + rng.randint(*gap)
        return tallest

    # horizon haze behind the skyline
    skyline(38, 70, 6, 14, hx('#2a1a42'), P('#4a3256', '#5c3a58'), [5, 1, 3, 1], spires=0.2)
    vgrad(c, 66, 100, P(None, '#3a1a4c'), soft=1.0, cond=lambda x, y: c.get(x, y) == hx('#2a1a42'))
    t = skyline(66, 92, 8, 18, hx('#160f28'), P('#c88a48', '#9a6a40', '#7a5a7a'), [4, 3, 2, 2], gap=(1, 4), spires=0.2)
    # radio mast with a red light on the tallest mid building
    mx, top = t
    for yy in range(top - 12, top):
        c.set(mx, yy, hx('#160f28'))
    c.set(mx, top - 13, hx('#ff4a5a'))
    for dx, dy in ((1, 0), (-1, 0), (0, -1)):
        c.set(mx + dx, top - 13 + dy, hx('#6a2040'))
    skyline(98, 118, 10, 22, hx('#0b0816'), P('#a8703c', '#5ab0c0'), [6, 2, 2, 1], gap=(0, 1))
    return c


def wp_cosmos():
    rng = random.Random(5)
    c = Canvas('#06051a')
    vgrad(c, 0, H, P('#07061c', '#06051a', '#05040f'), soft=0.6)
    n = Noise(rng, 44, 4)
    neb = P(None, '#0f0f30', '#1a1646', '#2c1a5a', '#4a1f6c', '#6e2678', '#963280')
    for y in range(H):
        for x in range(W):
            line = 22 + 0.16 * (x - 120) + 9 * math.sin(x * 0.028)
            f = n(x, y * 1.3) - abs(y - line) / 34 * 0.55
            t = (f - 0.20) / 0.45
            if t > 0:
                c.set(x, y, dpick(neb, t, x, y, 0.7))
    # stars: plenty up top, sparse and dim in the middle
    starfield(c, rng, 220, 0, 60, P('#2a2a5a', '#3a3a70', '#55558a', '#7a7aa8'), power=1.2)
    starfield(c, rng, 60, 60, 125, P('#1e1e46', '#2a2a5a', '#3a3a70'))
    for _ in range(8):
        star(c, rng.randrange(6, 234), rng.randrange(3, 46), hx('#d8dcf8'), hx('#3a3a70'))
    star(c, 98, 14, hx('#ffffff'), hx('#7a7aa8'), hx('#3a3a70'))
    # small teal planet
    sphere(c, 46, 30, 8, P('#08142a', '#0f2a4c', '#1c4c70', '#3a7c96'), light=(0.7, -0.45, 0.5))
    # ringed planet
    pcx, pcy, pr = 180, 40, 15
    ang = -0.32
    ca, sa = math.cos(ang), math.sin(ang)
    ring_hi, ring_lo = hx('#a89490'), hx('#6a5a74')

    def ring(front):
        for y in range(pcy - 20, pcy + 21):
            for x in range(pcx - 36, pcx + 37):
                dx, dy = x - pcx, y - pcy
                u = dx * ca + dy * sa
                v = -dx * sa + dy * ca
                rr = math.hypot(u / 33, v / 7.5)
                if 0.66 <= rr <= 1.0 and not 0.82 <= rr <= 0.86:
                    if (v >= 0) == front:
                        c.set(x, y, ring_hi if rr > 0.86 else ring_lo)
    ring(False)
    sphere(c, pcx, pcy, pr, P('#1a0e26', '#3e1e3a', '#6e3a48', '#a85e54', '#d08e68'),
           light=(-0.65, -0.5, 0.55), band=lambda y: (y // 3) % 3 == 0)
    ring(True)
    c.set(150, 18, hx('#7a7aa8'))
    c.set(151, 18, hx('#55558a'))
    # big dark planet rising at the bottom, with a thin blue atmosphere
    bcx, bcy, br = 120, 482, 364
    for y in range(100, H):
        for x in range(W):
            d = math.hypot(x - bcx, y - bcy)
            if d <= br:
                t = (br - d) / 14
                c.set(x, y, dpick(P('#3a5aa8', '#1c2a64', '#0e1234', '#07061a'), t, x, y, 0.6))
            elif d <= br + 7:
                c.brighten(x, y, dpick(P('#2a3a88', '#182260', '#0f1338', None), (d - br) / 7, x, y, 0.8))
    return c


def wp_foret():
    rng = random.Random(31)
    c = Canvas()
    sky = P('#0e0c22', '#141030', '#1c163c', '#281c48', '#3a2250', '#522a56', '#6e3458', '#8a4258')
    vgrad(c, 0, 84, sky, soft=0.6)
    starfield(c, rng, 60, 0, 44, P('#2c2850', '#3c3462', '#4c4274'), power=1.4)
    crescent(c, 176, 18, 6, hx('#e8cca0'), -3, -1)
    glow(c, 176, 18, 14, P('#281c48', '#1c163c', None))
    # far conifer ridge (hazy)
    farc = hx('#2e1e46')
    base = [int(80 + sines(x, [(3, 0.04, 0.3), (1.5, 0.13, 1.1)])) for x in range(W)]
    fill_ridge(c, base, H, farc)
    x = 0
    while x < W:
        conifer(c, x, base[x] + 2, rng.randint(10, 22), farc, wr=0.36)
        x += rng.randint(3, 6)
    vgrad(c, 78, 96, P(None, '#3a2250'), soft=1.0)
    # mid conifer ridge
    midc = hx('#1a1230')
    base2 = [int(100 + sines(x, [(4, 0.03, 2.0), (2, 0.09, 0.4)])) for x in range(W)]
    fill_ridge(c, base2, H, midc)
    x = 0
    while x < W:
        conifer(c, x, base2[x] + 2, rng.randint(14, 30), midc, wr=0.4)
        x += rng.randint(4, 8)
    vgrad(c, 104, 118, P(None, '#1c163c'), soft=1.0)
    # near framing trees and undergrowth
    near = hx('#0a0816')
    base3 = [int(126 + sines(x, [(3, 0.06, 0.7), (1.5, 0.2, 1.9)])) for x in range(W)]
    fill_ridge(c, base3, H, near)
    for x in range(0, W, 2):
        if rng.random() < 0.5:
            for y in range(base3[x] - rng.randint(1, 4), base3[x]):
                c.set(x, y, near)
    for tx, tw in ((24, 8), (216, 7)):
        for y in range(0, H):
            sway = int(1.5 * math.sin(y * 0.05 + tx))
            flare = max(0, (y - 118) // 5)
            for xx in range(tx - tw // 2 + sway - flare, tx + tw // 2 + sway + flare):
                c.set(xx, y, near)
    # canopy masses in top corners: irregular leaf blobs
    for (cx0, side) in ((0, 1), (W, -1)):
        for _ in range(55):
            dxp = rng.randint(0, 50)
            px = cx0 + side * dxp
            py = rng.randint(-4, max(-2, 30 - dxp // 2))
            r = rng.randint(3, 8)
            disc(c, px, py, r, near)
        for _ in range(60):  # ragged leaf edge
            px = cx0 + side * rng.randint(20, 56)
            py = rng.randint(0, 30)
            if any(c.get(px + dx, py + dy) == near for dx, dy in ((2, 0), (-2, 0), (0, -2), (0, 2))):
                c.set(px, py, near)
                c.set(px + side, py + 1, near)
    # a few branches reaching in
    for (x0, y0, dx) in ((28, 44, 1), (212, 58, -1)):
        x, y = x0, y0
        for i in range(22):
            c.set(x, y, near)
            c.set(x, y + 1, near)
            x += dx
            if i % 4 == 3:
                y -= 1

    # fireflies
    def firefly(x, y, big):
        if big:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                c.brighten(x + dx, y + dy, hx('#4a6a34'))
            for dx, dy in ((1, 1), (-1, -1), (1, -1), (-1, 1), (2, 0), (-2, 0), (0, 2), (0, -2)):
                if (x + y + dx) % 2 == 0:
                    c.brighten(x + dx, y + dy, hx('#26362a'))
        c.set(x, y, hx('#e8f48a') if big else hx('#a8c45a'))
    for _ in range(26):
        firefly(rng.randrange(8, 232), rng.randrange(118, 142), rng.random() < 0.5)
    for _ in range(7):
        firefly(rng.randrange(20, 220), rng.randrange(60, 118), rng.random() < 0.3)
    for (x, y) in ((40, 22), (196, 34), (30, 52), (214, 14)):
        firefly(x, y, True)
    return c


def wp_desert():
    rng = random.Random(3)
    c = Canvas()
    # blue hour: deep sky, warm afterglow low on the horizon
    sky = P('#0b0d26', '#10142f', '#161b3c', '#1e2248', '#2a2852', '#3c2e58', '#563658', '#744254', '#8c4e4e')
    HZ = 84
    vgrad(c, 0, HZ, sky, soft=0.6)
    starfield(c, rng, 110, 0, 56, P('#262a52', '#323866', '#424878', '#5a608c'), power=1.5)
    for _ in range(6):
        star(c, rng.randrange(6, 234), rng.randrange(3, 40), hx('#c0c4e4'), hx('#323866'))
    # long thin clouds, underlit by the afterglow
    ccols = P('#161b3c', '#1e2248', '#3c2e58', '#744254')
    for (x0, x1, y, th) in ((10, 110, 46, 3), (130, 236, 56, 2), (60, 170, 64, 2), (180, 250, 70, 2)):
        x, puffs = x0, []
        while x < x1:
            rx = rng.randint(8, 16)
            puffs.append((x + rx, y + rng.randint(-1, 1), rx, th + rng.randint(0, 1)))
            x += rx + rng.randint(-2, 6)
        puff_cloud(c, puffs, ccols, light=(0.3, 0.9, 0.35))
    # crescent moon
    crescent(c, 112, 14, 5, hx('#e8d8b0'), -2, -2)
    # afterglow behind horizon on the right
    glow(c, 186, HZ, 80, P('#a05a4c', '#8c4e4e', '#744254', None), ry=22)
    # distant mesas
    mesa = hx('#3a2648')
    for (x0, x1, top) in ((18, 52, HZ - 7), (26, 44, HZ - 10), (140, 170, HZ - 5), (196, 206, HZ - 8)):
        for x in range(x0, x1):
            slope = min(x - x0, x1 - 1 - x)
            yt = top + max(0, 3 - slope)
            for y in range(yt, HZ + 4):
                c.set(x, y, mesa)
    # dunes: light from the right (afterglow)
    c.rect(0, HZ, W, H, hx('#3c2444'))

    def dune(cx, cy, h, wl, wr, shadow, lit, crest=None, k=-1.1, curve=0.03):
        """One crescent dune: sharp crest, long windward slope to the right
        (lit by the afterglow), lee side on the left in a curling shadow."""
        for x in range(cx - wl - 60, cx + wr + 61):
            dx = x - cx
            if dx < -wl:
                top = int(cy + h + (-dx - wl) * 0.3)
            elif dx > wr:
                top = int(cy + h + (dx - wr) * 0.3)
            elif dx < 0:
                top = int(round(cy + h * (min(1.0, -dx / wl) ** 1.3)))
            else:
                u = min(1.0, dx / wr)
                top = int(round(cy + h * (1 - math.cos(math.pi * u)) / 2 * 0.6 + h * 0.4 * u))
            for y in range(top, H):
                d = y - cy
                sx = cx + k * d + curve * d * d
                is_lit = x > sx
                col = lit if is_lit else shadow
                if crest and y == top and is_lit and dx >= 0:
                    col = crest
                c.set(x, y, col)

    L1 = (hx('#2a1a3c'), hx('#5c3448'), hx('#8c4e4e'))
    L2 = (hx('#1e1230'), hx('#4a2a40'), hx('#744254'))
    L3 = (hx('#120b22'), hx('#341e32'), hx('#4a2a40'))
    for (cx, cy, h, wl, wr) in ((24, 80, 8, 30, 46), (92, 78, 10, 34, 56), (160, 81, 8, 28, 44),
                                (226, 78, 10, 32, 50)):
        dune(cx, cy, h, wl, wr, *L1, k=-2.0, curve=0.12)
    for (cx, cy, h, wl, wr) in ((-6, 92, 18, 50, 90), (118, 89, 20, 56, 96), (226, 94, 16, 48, 80)):
        dune(cx, cy, h, wl, wr, *L2, k=-2.2, curve=0.06)
    for (cx, cy, h, wl, wr) in ((56, 114, 26, 70, 130), (204, 120, 22, 64, 110)):
        dune(cx, cy, h, wl, wr, *L3, k=-2.3, curve=0.045)
    # wind ripples on the near dunes (sparse, low contrast)
    for _ in range(22):
        x, y = rng.randrange(W), rng.randrange(128, 150)
        for i in range(rng.randint(3, 6)):
            if c.get(x + i, y - i // 3) == L3[1]:
                c.set(x + i, y - i // 3, hx('#24142c'))
    return c


def floppy_disk(c, x0, y0, s, body, dark, lite):
    """A 3.5-inch disk, s pixels square: shutter on top, label below, notch top right."""
    cut = max(2, s // 7)
    for y in range(s):
        for x in range(s):
            if (s - 1 - x) + y < cut:
                continue
            col = body
            if x == 0 or y == 0:
                col = lite
            elif x == s - 1 or y == s - 1 or (s - 1 - x) + y == cut:
                col = dark
            c.set(x0 + x, y0 + y, col)
    # metal shutter with its window
    sx0, sx1, sy1 = round(s * 0.28), round(s * 0.78), round(s * 0.36)
    for y in range(0, sy1):
        for x in range(sx0, sx1):
            c.set(x0 + x, y0 + y, hx('#7c8496') if y < sy1 - 1 else hx('#4a5062'))
    for y in range(1, sy1 - 2):
        for x in range(sx1 - round(s * 0.2), sx1 - round(s * 0.08)):
            c.set(x0 + x, y0 + y, hx('#2a2e3a'))
    # paper label with two ruled lines
    lx0, lx1, ly0 = round(s * 0.14), round(s * 0.86), round(s * 0.5)
    for y in range(ly0, s - 1):
        for x in range(lx0, lx1):
            c.set(x0 + x, y0 + y, hx('#a6a3a8'))
    for k in (2, 4):
        if ly0 + k < s - 2:
            for x in range(lx0 + 2, lx1 - 2):
                c.set(x0 + x, y0 + ly0 + k, hx('#7c8298'))


def wp_floppy():
    rng = random.Random(1987)
    c = Canvas('#0b0e1a')
    vgrad(c, 0, H, P('#151a34', '#10142a', '#0c0f20', '#090b18'), soft=0.6)
    glow(c, 120, 64, 120, P('#1a2042', '#151a34', None), ry=60)
    starfield(c, rng, 90, 0, 40, P('#252c50', '#323a64', '#46507c'), power=1.3)
    starfield(c, rng, 40, 40, 136, P('#1c2240', '#252c50'))
    for _ in range(6):
        star(c, rng.randrange(8, 232), rng.randrange(4, 36), hx('#c8d0ec'), hx('#323a64'))
    # disks drifting round the edges, dim so the carts stay in front
    disks = [
        (10, 44, 22, ('#3a4c8a', '#26315c', '#5568a8')),
        (206, 58, 20, ('#8a3a4a', '#5c2634', '#a85566')),
        (34, 104, 16, ('#3a7a6a', '#264f46', '#55a08e')),
        (188, 106, 18, ('#8a7a3a', '#5c5026', '#a89655')),
        (64, 8, 12, ('#5a3a8a', '#3b265c', '#7855a8')),
        (164, 12, 13, ('#3a6a8a', '#26465c', '#558aa8')),
    ]
    for x, y, s, (b, d, l) in disks:
        glow(c, x + s // 2, y + s // 2, s, P('#1e2548', None), soft=0.8)
        floppy_disk(c, x, y, s, hx(b), hx(d), hx(l))
    # a low desk edge under the bottom bar
    for y in range(132, H):
        for x in range(W):
            c.set(x, y, dpick(P('#141832', '#0e1124', '#0a0c1a'), (y - 132) / 28, x, y, 0.6))
    for x in range(W):
        c.set(x, 131, hx('#262c52'))
    return c


# ============================================================ BOOT SCREENS
# Original lowercase glyphs for the word "floppy" (5 wide, x-height rows 2..6,
# rows 7..8 hold the descenders of p and y; "#" = ink).
GLYPHS = {
    's': ['.....',
          '.....',
          '#####',
          '#....',
          '#####',
          '....#',
          '#####'],
    'l': ['#.',
          '#.',
          '#.',
          '#.',
          '#.',
          '#.',
          '##'],
    'o': ['.....',
          '.....',
          '#####',
          '#...#',
          '#...#',
          '#...#',
          '#####'],
    't': ['.#..',
          '.#..',
          '####',
          '.#..',
          '.#..',
          '.#..',
          '.###'],
    'f': ['..##',
          '.#..',
          '####',
          '.#..',
          '.#..',
          '.#..',
          '.#..'],
    'p': ['.....',
          '.....',
          '#####',
          '#...#',
          '#...#',
          '#...#',
          '#####',
          '#....',
          '#....'],
    'y': ['.....',
          '.....',
          '#...#',
          '#...#',
          '#...#',
          '#...#',
          '#####',
          '....#',
          '#####'],
}
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = N4 + ((1, 1), (-1, -1), (1, -1), (-1, 1))


def text_mask(word, cell, chamfer=2):
    cells, cx = set(), 0
    for ch in word:
        g = GLYPHS[ch]
        for r, row in enumerate(g):
            for col, v in enumerate(row):
                if v == '#':
                    cells.add((cx + col, r))
        cx += len(g[0]) + 1
    pts = set()
    for gx, gy in cells:
        for py in range(cell):
            for px in range(cell):
                cut = False
                for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                    if (gx + sx, gy) in cells or (gx, gy + sy) in cells:
                        continue
                    cxp = 0 if sx < 0 else cell - 1
                    cyp = 0 if sy < 0 else cell - 1
                    if abs(px - cxp) + abs(py - cyp) < chamfer:
                        cut = True
                if not cut:
                    pts.add((gx * cell + px, gy * cell + py))
    return pts, (cx - 1) * cell, 7 * cell


def dilate(pts, n=1):
    cur = set(pts)
    for i in range(n):
        nb = N8 if i % 2 == 0 else N4
        cur = cur | {(x + dx, y + dy) for (x, y) in cur for dx, dy in nb}
    return cur


def draw_title(c, cx, cy, cell, fill, outline=None, owidth=1, shadow=None, sdepth=0,
               glow_cols=None, glow_r=0, hi=None, lo=None, soft=0.5, word='floppy'):
    pts, w, h = text_mask(word, cell)
    ox, oy = cx - w // 2, cy - h // 2
    pts = {(x + ox, y + oy) for x, y in pts}
    outer = dilate(pts, owidth) if outline else set(pts)
    if glow_cols:
        cur = outer
        for i in range(1, glow_r + 1):
            nxt = dilate(cur, 1) if i % 2 else cur | {(x + dx, y + dy) for (x, y) in cur for dx, dy in N4}
            for (x, y) in nxt - cur:
                c.brighten(x, y, dpick(glow_cols, i / (glow_r + 1), x, y, 0.9))
            cur = nxt
    if shadow:
        for k in range(sdepth, 0, -1):
            for (x, y) in outer:
                c.set(x + k, y + k, shadow)
    if outline:
        for (x, y) in outer - pts:
            c.set(x, y, outline)
    ys = [y for _, y in pts]
    y0, y1 = min(ys), max(ys)
    for (x, y) in pts:
        col = dpick(fill, (y - y0) / max(1, y1 - y0), x, y, soft)
        if hi and (x, y - 1) not in pts:
            col = hi
        elif lo and (x, y + 1) not in pts:
            col = lo
        c.set(x, y, col)
    xs = [x for x, _ in outer]
    return min(xs), max(xs) + sdepth


def bs_aube():
    rng = random.Random(41)
    c = Canvas()
    sky = P('#1c1e4a', '#2a2a5e', '#423070', '#64387a', '#8c447e', '#b4547a', '#d87070', '#ee9a72', '#f8c286')
    vgrad(c, 0, 128, sky, soft=0.6)
    c.rect(0, 128, W, H, hx('#f8c286'))
    glow(c, 120, 126, 110, P('#ffe0a0', '#f8c286', '#ee9a72', '#d87070', None), ry=52)
    starfield(c, rng, 30, 0, 22, P('#3a3a72', '#4c4a86'), power=1.3)
    disc(c, 120, 124, 13, hx('#ffe9b8'))
    disc(c, 120, 124, 11, hx('#fff6dc'))
    ccols = P('#64387a', '#8c447e', '#d87070', '#f8c286')
    for (x0, x1, y) in ((20, 90, 30), (150, 220, 24), (60, 120, 108), (150, 214, 104)):
        x, puffs = x0, []
        while x < x1:
            rx = rng.randint(6, 12)
            puffs.append((x + rx, y + rng.randint(-1, 1), rx, 3))
            x += rx + rng.randint(2, 6)
        puff_cloud(c, puffs, ccols, light=(0, 0.9, 0.4))
    h1 = [int(126 + sines(x, [(4, 0.035, 0.2), (2, 0.1, 1.3)])) for x in range(W)]
    fill_ridge(c, h1, H, hx('#6a3a78'))
    h2 = [int(136 + sines(x, [(5, 0.028, 2.4), (2, 0.08, 0.1)])) for x in range(W)]
    fill_ridge(c, h2, H, hx('#3e2a62'))
    h3 = [int(147 + sines(x, [(4, 0.04, 4.0), (1.5, 0.13, 0.7)])) for x in range(W)]
    fill_ridge(c, h3, H, hx('#22183e'))
    draw_title(c, 120, 70, 6, P('#ffffff', '#fff0d8'), outline=hx('#22183e'), owidth=1,
               shadow=hx('#423070'), sdepth=3, hi=None, lo=hx('#f8c286'))
    return c


def bs_nuit():
    rng = random.Random(77)
    c = Canvas()
    sky = P('#050818', '#080d22', '#0c132e', '#11193a', '#172146', '#1e2b54')
    vgrad(c, 0, 130, sky, soft=0.6)
    c.rect(0, 130, W, H, hx('#1e2b54'))
    starfield(c, rng, 200, 0, 120, P('#2a3866', '#34457a', '#3e5288', '#56689a'), power=1.3)
    for _ in range(12):
        star(c, rng.randrange(20, 220), rng.randrange(4, 110), hx('#b8c4e4'), hx('#34457a'))
    glow(c, 196, 24, 22, P('#1e2b54', '#172146', None))
    crescent(c, 196, 24, 8, hx('#e4e6d4'), -4, -2)
    fpk = [(0, 124, 0.8, 0.8), (40, 112, 0.9, 0.7), (86, 120, 0.8, 0.9), (128, 106, 0.85, 0.7),
           (176, 118, 0.7, 0.9), (220, 110, 0.8, 0.8)]
    far, own = peak_ridge(rng, fpk, jitter=2.5, rough=0.62, floor=136)
    faceted(c, rng, far, own, fpk, H, hx('#18244a'), hx('#283a66'), slopes=(-0.15, 0.45),
            snow=dict(depth=snow_depth(rng, far, 122), lit=hx('#8ea2c8'), shadow=hx('#4c6090')))
    near = [int(146 + sines(x, [(3, 0.04, 1), (1.5, 0.13, 2)])) for x in range(W)]
    fill_ridge(c, near, H, hx('#080c1c'))
    x = 0
    while x < W:
        conifer(c, x, near[x] + 2, rng.randint(6, 13), hx('#080c1c'))
        x += rng.randint(3, 7)
    draw_title(c, 120, 72, 6, P('#ffffff', '#dce6ff', '#a8bce8'), outline=hx('#060a1a'),
               glow_cols=P('#34457a', '#283a66', '#1e2b54', None), glow_r=7, soft=0.6)
    return c


def bs_cosmos():
    rng = random.Random(91)
    c = Canvas('#06051a')
    n = Noise(rng, 40, 4)
    neb = P(None, '#100f32', '#1c1748', '#311c5e', '#521f70', '#7a287c', '#a63684')
    for y in range(H):
        for x in range(W):
            line = 80 - 0.35 * (x - 120) + 10 * math.sin(x * 0.03)
            f = n(x, y * 1.2) - abs(y - line) / 40 * 0.5
            t = (f - 0.18) / 0.45
            if t > 0:
                c.set(x, y, dpick(neb, t, x, y, 0.7))
    starfield(c, rng, 260, 0, H, P('#2a2a5a', '#3a3a70', '#55558a', '#8a8ab8'))
    for _ in range(10):
        star(c, rng.randrange(20, 220), rng.randrange(4, 156), hx('#e0e4ff'), hx('#3a3a70'))
    sphere(c, 196, 126, 22, P('#140a22', '#341a40', '#62304c', '#9a5458', '#cc8a68'),
           light=(-0.6, -0.6, 0.5), band=lambda y: (y // 4) % 3 == 0)
    sphere(c, 48, 28, 7, P('#08142a', '#0f2a4c', '#1c4c70', '#3a7c96'), light=(-0.5, -0.4, 0.6))
    draw_title(c, 120, 74, 6, P('#fff2a8', '#ffc25a', '#ff8a5a', '#e8547a'), outline=hx('#12061e'),
               shadow=hx('#3a1452'), sdepth=3, hi=hx('#fffbe0'), soft=0.6)
    return c


def bs_retro():
    rng = random.Random(1)
    c = Canvas('#0c0c14')
    # radial vignette with ordered dither + scanlines
    for y in range(H):
        for x in range(W):
            d = math.hypot((x - 120) / 130, (y - 80) / 95)
            col = dpick(P('#1c1a30', '#151424', '#0c0c14'), d, x, y, 0.8)
            if y % 3 == 2:
                col = hx('#08080e')
            c.set(x, y, col)
    # frame corners inside the 640-safe zone (logical x 14..226)
    fc = hx('#3a3456')
    for (x, y, sx, sy) in ((20, 18, 1, 1), (219, 18, -1, 1), (20, 141, 1, -1), (219, 141, -1, -1)):
        for i in range(12):
            c.set(x + sx * i, y, fc)
            c.set(x, y + sy * i, fc)
    x0, x1 = draw_title(c, 120, 70, 6, P('#ffe25a', '#ffa83a', '#f45a48', '#c43a62'),
                        outline=hx('#0a0610'), owidth=2, shadow=hx('#3e1636'), sdepth=4,
                        hi=hx('#fff6b8'), soft=0.0)
    # stripe set under the word
    for i, col in enumerate(P('#ffa83a', '#f45a48', '#c43a62', '#6a2c7a')):
        y = 112 + i * 3
        for x in range(70 + i * 4, 170 - i * 4):
            c.set(x, y, col)
            c.set(x, y + 1, col)
    return c


def save_bmp(c, name):
    d = os.path.join(ROOT, 'bootscreens')
    os.makedirs(d, exist_ok=True)
    c.image().convert('RGB').save(os.path.join(d, name + '.bmp'), 'BMP')


# =================================================================== sheets
def font(size):
    for f in ('C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/arial.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def contact_sheet(items, path, cols=4, div=3):
    tw, th, lab = 720 // div, 480 // div, 22
    pad = 10
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (tw + pad) + pad, rows * (th + lab + pad) + pad), (24, 24, 28))
    dr = ImageDraw.Draw(sheet)
    f = font(14)
    for i, (label, img) in enumerate(items):
        x = pad + (i % cols) * (tw + pad)
        y = pad + (i // cols) * (th + lab + pad)
        t = img.resize((round(img.width / div), round(img.height / div)), Image.NEAREST)
        sheet.paste(t, (x + (tw - t.width) // 2, y))
        dr.text((x, y + th + 3), label, fill=(220, 220, 220), font=f)
    sheet.save(path)


def ui_preview(items, path):
    """Mock of Floppy's UI over each wallpaper: white titles/menu, carts, bottom bar."""
    out = []
    f_big, f_small = font(34), font(20)
    for name, img in items:
        im = img.copy().convert('RGBA')
        ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov)
        dr.text((30, 22), 'MES JEUX', fill=(255, 255, 255, 255), font=f_big)
        dr.text((30, 66), 'ETAGERE 1  -  12 CARTOUCHES', fill=(255, 255, 255, 255), font=f_small)
        dr.text((560, 24), '12:00  87%', fill=(255, 255, 255, 255), font=f_small)
        for i, x in enumerate((90, 290, 490)):
            colr = (200, 60, 70, 255) if i == 1 else (70, 110, 170, 255)
            dr.rounded_rectangle((x, 140 if i == 1 else 150, x + 140, 350 if i == 1 else 340), 10,
                                 fill=colr, outline=(240, 240, 240, 255), width=4 if i == 1 else 2)
        dr.rectangle((0, 420, 720, 480), fill=(0, 0, 0, 210))
        dr.text((30, 436), 'A  JOUER     B  RETOUR', fill=(255, 255, 255, 255), font=f_small)
        out.append((name, Image.alpha_composite(im, ov).convert('RGB')))
    contact_sheet(out, path, cols=3, div=2)


def main():
    walls = [('Crépuscule', wp_crepuscule), ('Montagnes', wp_montagnes), ('Ville la nuit', wp_ville),
             ('Cosmos', wp_cosmos), ('Forêt', wp_foret), ('Désert', wp_desert),
             ('Floppy', wp_floppy)]
    boots = [('Pixel Aube', bs_aube), ('Pixel Nuit', bs_nuit), ('Pixel Cosmos', bs_cosmos),
             ('Pixel Rétro', bs_retro)]
    sheet, wimgs = [], []
    for name, fn in walls:
        c = fn()
        img = c.image()
        write_png(img, name)
        crop = img.crop((40, 0, 680, 480))
        write_png(crop, name, 'wallpapers-640')
        sheet.append((name, img))
        wimgs.append((name, img))
        print(f'wallpaper {name}: {palette_size(c)} colours')
    sheet += [(n + ' (640)', i.crop((40, 0, 680, 480))) for n, i in wimgs]
    for name, fn in boots:
        c = fn()
        save_bmp(c, name)
        sheet.append((name + '.bmp', c.image()))
        print(f'boot {name}: {palette_size(c)} colours')
    contact_sheet(sheet, os.path.join(ROOT, 'contact.png'))
    ui_preview(wimgs, os.path.join(ROOT, 'contact-ui.png'))


if __name__ == '__main__':
    main()
