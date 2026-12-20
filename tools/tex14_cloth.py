"""Round fourteen, carpets and hall runners that join (20/12/2026).

Owner feedback: vanilla blocks have no frame; side by side they join into one surface.  The eight salon carpets and four hall runners were one
bordered rug per block (a thread line one pixel inside the edge), so a floor of them was a grid of frames.  Here each is a repeating woven pattern
whose period divides 16, so it runs on across the block edge, and each keeps its own motif and weave field (finish_cloth.field, the same calm
three-tone woven ground):

    salon_vesper_carpet     diamond lattice of gold thread with a dot in every diamond   salon_dawn_carpet    amber crosses in rows on cream
    salon_thorn_carpet      one big crimson X lattice (period 16)                        salon_frost_carpet   half-drop snowflakes
    salon_ashen_carpet      square rings with a dark core                                salon_cinder_carpet  two ember waves
    salon_penitent_carpet   cross stitches on sackcloth                                  salon_pale_carpet    pearls laid on the diagonal
    vesper_hall_rug         diamond in diamond (period 16)         bjorn_hall_rug   wolf-tooth zigzag     dawn_hall_rug   eight-point star
    frost_hall_rug          a snow crystal with corner studs

    python tools/tex14_cloth.py [--out DIR] [name ...]
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from finish_cloth import field
from finish_lib import S, hexrgb, rng_for, to_u8

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
YS, XS = np.mgrid[0:S, 0:S]


def tone(c, k):
    c = np.asarray(c, float)
    return np.clip(c * k if k <= 1 else c + (255 - c) * (k - 1), 0, 255)


class Cloth:
    """A woven ground and a thread to lay on it: lit = upper left, dark = lower right (light comes from the upper left, as everywhere else)."""

    def __init__(self, name, base, thread, k=.05):
        self.img, _ = field(rng_for(name), base, k)
        self.img = self.img.astype(float)
        self.th = hexrgb(thread).astype(float)
        self.lit, self.dk = tone(self.th, 1.28), tone(self.th, .76)
        self.bd = tone(hexrgb(base).astype(float), .62)       # a dark of the ground, for sunken accents

    def put(self, mask, c):
        self.img[mask] = c

    def out(self):
        return to_u8(self.img)


def cell(n):
    """Local coordinates of the n px cell round its centre: (dx, dy) of the pixel centre."""
    return (XS % n) + .5 - n / 2, (YS % n) + .5 - n / 2


def bevel_line(c, mask_lit, mask_mid, mask_dk):
    c.put(mask_dk, c.dk)
    c.put(mask_mid, c.th)
    c.put(mask_lit, c.lit)


def vesper_carpet():
    c = Cloth("salon_vesper_carpet", "#7e1a2c", "#e0b44a")
    dx, dy = cell(8)
    l1 = abs(dx) + abs(dy)
    ring = l1 == 4
    bevel_line(c, ring & (dx + dy < -.1), ring & (abs(dx + dy) < .1), ring & (dx + dy > .1))
    c.put(l1 <= 1, c.th)
    c.put((l1 <= 1) & (dx + dy < 0) & (dx < 0) & (dy < 0), c.lit)
    return c.out()


def dawn_carpet():
    c = Cloth("salon_dawn_carpet", "#d8caa0", "#c68331")
    dx, dy = cell(8)
    v = (abs(dx) < 1) & (abs(dy) < 3)
    h = (abs(dy) < 1) & (abs(dx) < 3)
    m = v | h
    c.put(m, c.th)
    c.put(v & (dx < 0) & (abs(dy) > 1) | h & (dy < 0) & (abs(dx) > 1), c.lit)
    c.put(v & (dx > 0) & (dy > 1) | h & (dy > 0) & (dx > 1), c.dk)
    c.put((abs(dx) < 1) & (abs(dy) < 1), c.th)
    c.put((dx < 0) & (dy < 0) & (abs(dx) < 1) & (abs(dy) < 1), c.lit)
    return c.out()


def thorn_carpet():
    c = Cloth("salon_thorn_carpet", "#5e1a2a", "#dc2c54")
    a = (XS - YS) % 16
    b = (XS + YS) % 16
    d1 = (a == 0) | (a == 1)
    d2 = (b == 15) | (b == 0)
    c.put(d1 & (a == 0), c.lit)
    c.put(d1 & (a == 1), c.th)
    c.put(d2 & (b == 15), c.th)
    c.put(d2 & (b == 0), c.dk)
    both = d1 & d2
    c.put(both, c.lit)
    # a dark thorn bead in the middle of every big diamond
    c.put(((XS == 7) | (XS == 8)) & ((YS == 7) | (YS == 8)), c.bd)
    c.put((XS == 7) & (YS == 7), tone(c.dk, .9))
    return c.out()


def frost_carpet():
    c = Cloth("salon_frost_carpet", "#445c79", "#cfe0f0")
    centres = [(4, 4), (12, 4), (0, 12), (8, 12)]
    for cx, cy in centres:
        for ddx in (-16, 0, 16):
            for ddy in (-16, 0, 16):
                px, py = cx + ddx, cy + ddy
                dx, dy = XS - px, YS - py
                arm = ((dy == 0) & (abs(dx) <= 2)) | ((dx == 0) & (abs(dy) <= 2)) | ((abs(dx) == 1) & (abs(dy) == 1))
                c.put(arm, c.th)
                c.put(arm & (dx <= 0) & (dy <= 0) & (abs(dx) + abs(dy) > 0), c.lit)
                c.put(arm & (dx >= 0) & (dy >= 0) & (abs(dx) + abs(dy) > 1), c.dk)
                c.put((dx == 0) & (dy == 0), c.lit)
    return c.out()


def ashen_carpet():
    c = Cloth("salon_ashen_carpet", "#45403a", "#cfc5a6")
    dx, dy = cell(8)
    d = np.maximum(abs(dx), abs(dy))
    ring = d == 3.5
    ring = (d >= 2.5) & (d < 3.0) | ((d == 2.5)) if False else (np.maximum(abs(dx), abs(dy)) == 2.5)
    bevel_line(c, ring & ((dx < 0) | (dy < 0)) & ~((dx > 0) | (dy > 0)), ring & ((dx < 0) & (dy > 0) | (dx > 0) & (dy < 0)), ring & (dx > 0) & (dy > 0) | ring & ((dx > 0) ^ (dy > 0)) & False)
    c.put((d <= .5), c.bd)
    c.put(ring & (dx < 0) & (dy < 0), c.lit)
    return c.out()


def cinder_carpet():
    c = Cloth("salon_cinder_carpet", "#2c2c32", "#f47a1c")
    k = XS % 8
    wave = np.array([0, 1, 2, 2, 2, 1, 0, 0])
    for y0 in (2, 10):
        for x in range(16):
            y = y0 + wave[x % 8]
            c.img[y % 16, x] = c.th
            c.img[(y + 1) % 16, x] = c.dk
        c.img[(y0 + wave[3]) % 16, 3] = c.lit
        c.img[(y0 + wave[11 % 8]) % 16, 11] = c.lit
    return c.out()


def penitent_carpet():
    c = Cloth("salon_penitent_carpet", "#b88a20", "#7a4c0a")
    for cx, cy in ((4, 4), (12, 4), (4, 12), (12, 12)):
        for (ox, oy) in ((-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)):
            c.img[(cy + oy) % 16, (cx + ox) % 16] = c.th
    return c.out()


def pale_carpet():
    c = Cloth("salon_pale_carpet", "#96acf1", "#e0e8ff")
    for cx, cy in ((2, 2), (6, 6), (10, 2), (14, 6), (2, 10), (6, 14), (10, 10), (14, 14)):
        for ox, oy, k in ((0, 0, tone(c.th, 1.2)), (1, 0, c.th), (0, 1, c.th), (1, 1, tone(c.th, .9))):
            c.img[(cy + oy) % 16, (cx + ox) % 16] = k
    return c.out()


def vesper_rug():
    c = Cloth("vesper_hall_rug", "#7a2a30", "#ecac5b")
    dx, dy = XS - 7.5, YS - 7.5
    l1 = abs(dx) + abs(dy)
    for r, w in ((8, 1), (4, 1)):
        ring = l1 == r
        bevel_line(c, ring & (dx + dy < -.1), ring & (abs(dx + dy) < .1), ring & (dx + dy > .1))
    c.put(l1 <= 1, c.th)
    c.put((l1 <= 1) & (dx < 0) & (dy < 0), c.lit)
    # a dot of thread in the four corner diamonds
    for cx, cy in ((0, 0), (15, 0), (0, 15), (15, 15)):
        c.img[cy, cx] = c.th
    return c.out()


def bjorn_rug():
    c = Cloth("bjorn_hall_rug", "#3a4c64", "#cca764")
    for y0 in (2, 10):
        for x in range(16):
            ph = x % 8
            off = ph if ph < 4 else 7 - ph      # a tooth 4 px wide and 3 high, point up
            y = y0 + 3 - min(off, 3)
            c.img[y, x] = c.lit if ph < 4 else c.th
            c.img[y + 1, x] = c.th if ph < 4 else c.dk
            c.img[y + 2, x] = c.dk
    return c.out()


def dawn_rug():
    c = Cloth("dawn_hall_rug", "#a47a3c", "#fadf9d")
    dx, dy = XS - 7.5, YS - 7.5
    filled = (np.maximum(abs(dx), abs(dy)) <= 4.5) | (abs(dx) + abs(dy) <= 7)
    edge = filled & ~(np.roll(filled, 1, 0) & np.roll(filled, -1, 0) & np.roll(filled, 1, 1) & np.roll(filled, -1, 1))
    c.put(filled, tone(c.img[0, 0] * 0 + hexrgb("#a47a3c"), .78))
    c.put(edge, c.th)
    c.put(edge & (dx + dy < -.5), c.lit)
    c.put(edge & (dx + dy > .5), c.dk)
    disc = (abs(dx) + abs(dy) <= 3)
    c.put(disc, c.th)
    c.put(disc & (dx + dy < -.5), c.lit)
    c.put((abs(dx) + abs(dy) <= 1), tone(c.th, 1.1))
    return c.out()


def frost_rug():
    c = Cloth("frost_hall_rug", "#667a82", "#d8caaf")
    dx, dy = XS - 7.5, YS - 7.5
    v = (abs(dx) < 1) & (abs(dy) < 7)
    h = (abs(dy) < 1) & (abs(dx) < 7)
    dg = (abs(abs(dx) - abs(dy)) < .1) & (abs(dx) > 1.5) & (abs(dx) < 5)
    c.put(v | h | dg, c.th)
    c.put(v & (dx < 0) | h & (dy < 0), c.lit)
    c.put(v & (dx > 0) & (dy > 0) | h & (dy > 0) & (dx > 0), c.dk)
    c.put(dg & (dx < 0) & (dy < 0), c.lit)
    c.put((abs(dx) < 1) & (abs(dy) < 1), c.lit)
    for cx, cy in ((0, 0), (15, 0), (0, 15), (15, 15)):
        c.img[cy, cx] = c.th
    return c.out()


GEN = {"salon_vesper_carpet": vesper_carpet, "salon_dawn_carpet": dawn_carpet, "salon_thorn_carpet": thorn_carpet, "salon_frost_carpet": frost_carpet,
       "salon_ashen_carpet": ashen_carpet, "salon_cinder_carpet": cinder_carpet, "salon_penitent_carpet": penitent_carpet, "salon_pale_carpet": pale_carpet,
       "vesper_hall_rug": vesper_rug, "bjorn_hall_rug": bjorn_rug, "dawn_hall_rug": dawn_rug, "frost_hall_rug": frost_rug}

if __name__ == "__main__":
    from PIL import Image
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else BLOCK
    out.mkdir(parents=True, exist_ok=True)
    want = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--out")]
    for n, fn in GEN.items():
        if want and n not in want:
            continue
        Image.fromarray(fn(), "RGB").convert("RGBA").save(out / f"{n}.png")
