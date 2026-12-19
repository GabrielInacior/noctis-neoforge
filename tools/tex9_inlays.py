"""Faction court inlays, round nine (19/12/2026): twelve mosaic tiles with twelve different motifs.

Round eight left the inlays of twelve factions as one mandala in twelve palettes (only Bjornheim's braid was its own): colour swaps, which the owner's rule
forbids.  The tiles keep the shared frame (an edge line, a bevel ring and a background ring: they are one set of floors) but the 11 by 11 centre is a motif
of the faction, drawn from distance and angle functions on the pixel centres, then painted in the faction's own tones:

    vesper     rose of four petals            strigoi   a maw ring with four fangs          thornhide  four veined leaves
    dawn       sun, long and short rays       frost     eight-arm snowflake with ticks      gunwarden  a gear with a primer hole
    lilin      a crescent moon and a star     moonhowl  a full moon with craters           nightblade crossed daggers
    draugr     a round shield with rivets     bloodmaw  three claw slashes with drips       arcanum    an octagram in a ring

    python tools/tex9_inlays.py [--out DIR] [--sheet FILE]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"

# bg, edge, dm (dark body), md (mid), lt (light), hi (highlight), jewel: sampled from the round eight tiles
PAL = {
    "arcanum": [(109, 102, 94), (74, 68, 62), (182, 138, 58), (194, 158, 90), (217, 195, 149), (240, 225, 180), (74, 255, 232)],
    "bloodmaw": [(31, 20, 20), (18, 10, 10), (110, 89, 71), (144, 125, 102), (196, 178, 149), (230, 214, 180), (255, 138, 42)],
    "dawn": [(113, 109, 107), (80, 76, 74), (176, 122, 42), (192, 150, 86), (222, 200, 164), (255, 224, 122), (255, 214, 90)],
    "draugr": [(18, 16, 25), (8, 7, 12), (63, 63, 70), (111, 114, 123), (138, 143, 153), (190, 196, 208), (255, 106, 42)],
    "frost": [(24, 31, 48), (14, 18, 30), (102, 116, 136), (141, 154, 170), (190, 200, 212), (238, 246, 255), (127, 224, 255)],
    "gunwarden": [(25, 18, 20), (12, 8, 10), (97, 86, 74), (132, 122, 108), (183, 175, 158), (217, 210, 192), (255, 179, 90)],
    "lilin": [(18, 12, 31), (10, 6, 18), (81, 77, 103), (116, 115, 139), (167, 172, 194), (201, 210, 230), (183, 107, 255)],
    "moonhowl": [(30, 32, 51), (16, 18, 30), (113, 116, 141), (150, 152, 174), (196, 196, 214), (232, 232, 246), (176, 190, 240)],
    "nightblade": [(14, 13, 22), (6, 5, 12), (99, 23, 35), (138, 24, 38), (176, 24, 42), (214, 60, 80), (106, 92, 255)],
    "strigoi": [(23, 23, 26), (12, 12, 14), (94, 92, 79), (129, 125, 107), (172, 166, 142), (216, 207, 176), (156, 255, 90)],
    "thornhide": [(30, 22, 21), (16, 11, 10), (99, 78, 45), (126, 102, 58), (168, 139, 77), (195, 163, 90), (125, 255, 74)],
    "vesper": [(16, 9, 17), (8, 4, 9), (86, 62, 35), (126, 94, 46), (177, 135, 61), (227, 176, 75), (255, 48, 72)],
}
ROLE = {"b": 0, "e": 1, "d": 2, "m": 3, "l": 4, "h": 5, "j": 6}


def pol(u, v):
    return math.hypot(u, v), math.atan2(v, u)


def ang_near(a, targets, tol):
    return any(abs((a - t + math.pi) % (2 * math.pi) - math.pi) < tol for t in targets)


CARD = [0, math.pi / 2, math.pi, -math.pi / 2]
DIAG = [math.pi / 4, 3 * math.pi / 4, -math.pi / 4, -3 * math.pi / 4]


def vesper(u, v):
    """A drop of blood with a gem in its belly."""
    r = math.hypot(u, v - 1.1)
    if math.hypot(u, v - 1.3) < 1.5:
        return "j"
    inside = r < 3.7 or (-5.4 < v < 0 and abs(u) < (v + 5.4) * .5)
    if inside:
        edge = r > 2.9 and v > 0 or (v < 0 and abs(u) > (v + 5.4) * .5 - .9)
        if u + v * .6 < -1.2:
            return "h" if edge else "l"
        return "d" if edge and u + v > 1.0 else "m"
    return None


def strigoi(u, v):
    """A maw: a ring with a long fang from the top and one from the bottom pointing at the green gem."""
    r, a = pol(u, v)
    if r < 1.3:
        return "j"
    if 4.2 <= r < 5.4:
        return "l" if u + v < 0 else "m"
    for s in (1, -1):           # round ten: two long fangs with a wide base (round nine's were a one pixel scratch), and a short tooth either side of the gem
        t = s * v
        if 1.7 <= t < 4.4 and abs(u) < (t - 1.7) * .62 + .5:
            return "h" if u < 0 else "l"
        t = s * u
        if 2.0 <= t < 3.8 and abs(v) < (t - 2.0) * .35 + .3:
            return "m"
    return None


def thornhide(u, v):
    r, a = pol(u, v)
    if r < 1.3:
        return "j"
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        t = (u * sx + v * sy) / math.sqrt(2)
        p = (u * sx - v * sy) / math.sqrt(2)
        if 1.2 <= t <= 6.2:
            w = 1.45 * math.sin(math.pi * (t - 1.2) / 5.0)
            if abs(p) < .5:
                return "h" if t < 5.6 else "l"
            if abs(p) < w:
                return "l" if p * sx * sy < 0 else "m"
    return None


def dawn(u, v):
    r, a = pol(u, v)
    if r < 1.3:
        return "j"
    if r < 2.5:
        return "h" if u + v < 0 else "l"
    if 3.3 < r < 5.7 and ang_near(a, CARD, .24):
        return "l"
    if 3.3 < r < 4.7 and ang_near(a, DIAG, .24):
        return "m"
    return None


def frost(u, v):
    r, a = pol(u, v)
    if r < 1.3:
        return "j"
    for t in (3.0, 4.6):
        for ax, ay in ((1, 0), (0, 1)):
            pu, pv = abs(u * ax + v * ay), abs(-u * ay + v * ax)
            if abs(pu - t) < .55 and pv < 1.2 + (t > 4 and .0):
                return "l"
    if min(abs(u), abs(v)) < .65 and r < 5.6:
        return "h"
    if abs(abs(u) - abs(v)) < .65 and r < 4.3:
        return "l"
    return None


def gunwarden(u, v):
    r, a = pol(u, v)
    if r < 1.7:
        return "j"
    if 2.6 <= r < 4.2:
        return "l" if u + v < 0 else "m"
    if 4.2 <= r < 5.5 and ang_near(a, CARD + DIAG, .30):
        return "d" if u + v > 0 else "m"
    return None


def lilin(u, v):
    r, a = pol(u, v)
    if math.hypot(u + .4, v) < 4.9 and math.hypot(u - 1.6, v + .5) >= 4.0:
        return "h" if r > 3.6 and u + v < 0 else "l" if u < -1.5 else "m"
    s = (abs(u - 2.8) + abs(v + .3) < 1.9 and (abs(u - 2.8) < .6 or abs(v + .3) < .6))
    if s or (abs(u - 2.8) < .6 and abs(v + .3) < .6):
        return "j"
    return None


def moonhowl(u, v):
    r, a = pol(u, v)
    if r < 3.9:
        for cx, cy, cr in ((-1.2, -1.6, .9), (1.6, .8, 1.1), (-.6, 2.1, .7)):
            if math.hypot(u - cx, v - cy) < cr:
                return "d"
        return "h" if (u + v) < -1.8 else "l" if (u + v) < 2.2 else "m"
    if 4.4 <= r < 5.3:
        return "m" if not ang_near(a, DIAG, .22) else "j"
    return None


def nightblade(u, v):
    r, a = pol(u, v)
    if r < 1.5:
        return "j"
    for s in (1, -1):
        t = (u + s * v) / math.sqrt(2)  # along the dagger
        p = (u * s - v) / math.sqrt(2) * -1 if s > 0 else (u + v) / math.sqrt(2)
        p = (u - s * v) / math.sqrt(2)
        if abs(t) < 5.8 and abs(p) < (.65 if t > -2.2 else .5):
            return "h" if p < 0 else "l"
        if abs(t + 2.6) < .6 and abs(p) < 2.2:
            return "m"
        if t < -4.3 and abs(p) < .7:
            return "d"
    return None


def draugr(u, v):
    r, a = pol(u, v)
    if r < 1.3:
        return "j"
    if r < 2.5:
        return "h" if u + v < 0 else "l"
    if 2.7 <= r < 3.3:
        return "d"
    if 3.3 <= r < 4.2 and ang_near(a, CARD, .22):
        return "m"
    if 4.2 <= r < 5.4:
        if ang_near(a, DIAG + CARD, .16) and r < 5.0:
            return "h"
        return "m"
    return None


def bloodmaw(u, v):
    """Three claw slashes from the upper left to the lower right, each tapering at both ends, with a drip at the end of the middle one."""
    for k, off in enumerate((-3.1, 0.0, 3.1)):
        t = (u - v) / math.sqrt(2)
        p = (u + v) / math.sqrt(2) - off
        L = 5.4 - abs(off) * .4
        if abs(t) < L:
            w = .2 + .62 * math.cos(math.pi / 2 * t / L)
            if abs(p) < w:
                return "h" if p < 0 else "l"
        if k == 1 and abs(t - L) < .9 and abs(p) < .5:
            return "j"
    if abs(u - 4.6) < .55 and abs(v - 3.8) < .55:
        return "j"
    if abs(u + 4.6) < .55 and abs(v + 3.4) < .55:
        return "j"
    return None


def arcanum(u, v):
    r, a = pol(u, v)
    if r < 1.5:
        return "j"
    if 2.3 <= r < 3.0:
        return "l" if u + v < 0 else "m"
    sq = max(abs(u), abs(v))
    dm = abs(u) + abs(v)
    if abs(sq - 3.9) < .6 and r > 3.0:
        return "h" if u + v < 0 else "m"
    if abs(dm - 5.6) < .7 and r > 3.0:
        return "l" if u + v < 0 else "m"
    return None


MOTIFS = dict(vesper=vesper, strigoi=strigoi, thornhide=thornhide, dawn=dawn, frost=frost, gunwarden=gunwarden, lilin=lilin, moonhowl=moonhowl,
              nightblade=nightblade, draugr=draugr, bloodmaw=bloodmaw, arcanum=arcanum)


def tile(line):
    pal = PAL[line]
    a = np.zeros((16, 16, 3), np.uint8)
    for y in range(16):
        for x in range(16):
            ring = min(x, y, 15 - x, 15 - y)
            if ring == 0:
                c = pal[1]
            elif ring == 1:  # bevel: lit top and left, shaded bottom and right
                c = pal[4] if (y == 1 or x == 1) and not (x == 14 or y == 14) else pal[2]
            else:
                c = pal[0]
                # a diamond lattice of two close tones behind the motif, so the tile has the density of a glazed terracotta (vanilla's has 8 or more tones)
                lat = ((x + y) % 4 == 0) + ((x - y) % 4 == 0)
                if lat == 1:
                    c = tuple(int(v * .78 + w * .22) for v, w in zip(pal[0], pal[2]))
                elif lat == 2:
                    c = tuple(int(v * .55 + w * .45) for v, w in zip(pal[0], pal[2]))
            a[y, x] = c
    fn = MOTIFS[line]
    for y in range(2, 14):
        for x in range(2, 14):
            k = fn(x + .5 - 8, y + .5 - 8)
            if k:
                a[y, x] = pal[ROLE[k]]
    return Image.fromarray(a, "RGB")


def sheet(path, imgs, scale=8):
    from PIL import ImageDraw
    cols = 6
    rows = (len(imgs) + cols - 1) // cols
    sh = Image.new("RGB", (cols * (16 * scale + 6) + 6, rows * (16 * scale + 18) + 6), (40, 40, 44))
    d = ImageDraw.Draw(sh)
    for i, (n, im) in enumerate(imgs.items()):
        x, y = 6 + (i % cols) * (16 * scale + 6), 6 + (i // cols) * (16 * scale + 18)
        sh.paste(im.resize((16 * scale, 16 * scale), Image.NEAREST), (x, y))
        d.text((x, y + 16 * scale + 2), n, fill=(255, 255, 255))
    sh.save(path)


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else BLOCK
    out.mkdir(parents=True, exist_ok=True)
    imgs = {f"{n}_court_inlay": tile(n) for n in MOTIFS}
    for n, im in imgs.items():
        im.save(out / f"{n}.png")
    if "--sheet" in a:
        sheet(a[a.index("--sheet") + 1], imgs)
