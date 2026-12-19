"""Firearms, round seven (19/12/2026): eight guns that look like guns.

The old icons (flintlock, silver flintlock, ember pistol, pepperbox, blunderbuss, double barrel, dragonmouth, eclipse hand cannon) were diagonal blades with
a hilt: at 16 pixels they read as swords.  A gun in an inventory slot needs its own outline: barrel and muzzle running to the upper right like a vanilla
tool, a lock or drum, a grip or stock bent away to the lower left, a trigger guard.  Every gun has a different outline (a pepperbox's bundle of barrels, a
blunderbuss's bell, a double barrel's twin tubes and long stock, a dragonmouth's open jaws, a hand cannon's fat tube), light from the upper left on every
part, the outline the dark step of the part it encloses (never black).  Sizes stay inside vanilla's tool footprint (60 to 90 pixels).

    python tools/tex7_guns.py [--out DIR] [names ...]
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"

IRON = D.ramp("#8a93a6", 5, .4, 1.3)
STEEL = D.ramp("#a4aebf", 5, .4, 1.25)
BRASS = D.ramp("#c89a3c", 5, .42, 1.3)
WOOD = D.ramp("#7a4c26", 5, .42, 1.4)
DARKWOOD = D.ramp("#4c3020", 5, .45, 1.5)
SILVER = D.ramp("#d2dae6", 5, .38, 1.1)
EMBER = D.ramp("#e8782a", 5, .4, 1.3)
OBS = D.ramp("#584478", 5, .4, 1.5)
SCALE = D.ramp("#8a3a2a", 5, .42, 1.35)


def bar(a, b, w, ramp, taper=0.0):
    """A thick segment from a to b: {(x, y): colour}; the upper-left side is lit, the lower-right side shaded."""
    (x0, y0), (x1, y1) = a, b
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    nx, ny = uy, -ux  # normal
    if nx + ny > 0:
        nx, ny = -nx, -ny  # make n point up and left
    out = {}
    for y in range(16):
        for x in range(16):
            px, py = x + .5 - x0, y + .5 - y0
            t = (px * ux + py * uy)
            if t < -.2 or t > L + .2:
                continue
            s = px * nx + py * ny
            hw = w / 2 * (1 - taper * (t / L))
            if abs(s) <= hw:
                f = s / max(hw, .01)
                out[(x, y)] = ramp[3] if f > .3 else ramp[2] if f > -.4 else ramp[1]
    return out


def disc(cx, cy, r, ramp):
    out = {}
    for y in range(16):
        for x in range(16):
            d = math.hypot(x + .5 - cx, y + .5 - cy)
            if d <= r:
                f = ((x + .5 - cx) + (y + .5 - cy)) / (2 * r)
                out[(x, y)] = ramp[3] if f < -.3 else ramp[2] if f < .25 else ramp[1]
    return out


def cells(pts, col):
    return {p: col for p in pts}


def compose(*parts, glow=()):
    """Paint parts in order (later parts cover earlier ones), add the outline as the dark step of each border cell, then the glow cells."""
    c = {}
    for p in parts:
        c.update(p)
    shape = set(c)
    edge = D.outline_of(shape)
    out = {}
    for (x, y), col in c.items():
        out[(x, y)] = D.shade(col, .45) if (x, y) in edge else col
    # outline cells that are just outside the shape would make it bigger: keep the silhouette as drawn, the border cells carry the dark step
    for (x, y, col) in glow:
        out[(x, y)] = col
    return D.to_image(out)


def grip(top, bottom, ramp, w=3.4):
    """The pistol grip hangs from the frame towards the lower right, at a right angle to the barrel: this is what makes a gun read as a gun."""
    return bar(top, bottom, w, ramp)


def guard(cells_):
    return cells(cells_, IRON[1])


def flintlock():
    return compose(
        bar((4, 11), (14, 2), 2.4, IRON), bar((3, 12), (7, 9), 3.2, WOOD), grip((6, 10), (9, 14), WOOD),
        disc(7.2, 8.6, 1.5, BRASS), cells([(6, 6), (7, 6), (6, 7)], IRON[0]), guard([(10, 11), (10, 12), (9, 12)]),
        glow=[(7, 6, (232, 226, 210)), (13, 3, STEEL[4]), (7, 8, BRASS[4])])


def silver_flintlock():
    return compose(
        bar((3, 12), (15, 1), 2.2, SILVER), bar((9, 7), (10, 6), 3.0, BRASS), bar((12, 4), (13, 3), 3.0, BRASS),
        bar((3, 12), (7, 9), 3.2, DARKWOOD), grip((6, 10), (9, 14), DARKWOOD), disc(9.6, 14.2, 1.3, SILVER),
        disc(7.2, 8.6, 1.5, SILVER), cells([(6, 6), (7, 6), (6, 7)], STEEL[1]), guard([(10, 11), (10, 12), (9, 12)]),
        glow=[(7, 6, (255, 255, 255)), (7, 8, BRASS[4]), (5, 10, BRASS[3])])


def ember_pistol():
    return compose(
        bar((5, 10), (12, 3), 3.6, IRON), bar((4, 11), (7, 9), 3.4, DARKWOOD), grip((6, 10), (9, 14), DARKWOOD),
        disc(12.4, 2.6, 2.0, EMBER), disc(7.2, 8.2, 1.7, EMBER), guard([(10, 11), (10, 12), (9, 12)]),
        glow=[(13, 2, (255, 236, 160)), (12, 3, (255, 200, 90)), (7, 8, (255, 220, 120)), (14, 1, (255, 150, 60))])


def pepperbox():
    parts = [bar((6, 9), (12, 4), 1.6, IRON), bar((7, 10), (13, 5), 1.6, IRON), bar((5, 8), (11, 3), 1.6, STEEL)]
    return compose(*parts,
        disc(6.6, 8.6, 3.0, IRON), grip((6, 10), (9, 14), WOOD),
        cells([(3, 7), (4, 6), (3, 6)], IRON[0]), guard([(10, 11), (10, 12), (9, 12)]),
        glow=[(6, 8, STEEL[4]), (7, 9, IRON[1]), (12, 3, STEEL[4]), (13, 5, STEEL[4])])


def blunderbuss():
    flare = {}
    for (x, y) in [(12, 5), (13, 4), (14, 3), (14, 2), (13, 2), (12, 3), (13, 3), (15, 2), (14, 4), (13, 5), (12, 4)]:
        flare[(x, y)] = BRASS[3] if x + y < 17 else BRASS[2] if x + y < 18 else BRASS[1]
    return compose(
        bar((3, 12), (8, 9), 3.4, WOOD), bar((1, 11), (2, 15), 3.0, DARKWOOD), bar((7, 10), (12, 5), 2.4, BRASS), flare,
        cells([(8, 9), (9, 9), (8, 10)], IRON[1]), cells([(6, 11), (7, 12)], BRASS[1]), guard([(8, 12), (9, 12), (9, 11)]),
        glow=[(14, 3, (40, 28, 20)), (13, 4, BRASS[4]), (9, 8, BRASS[4])])


def double_barrel():
    return compose(
        bar((5, 10), (13, 3), 1.9, IRON), bar((6, 11), (14, 4), 1.9, IRON),
        bar((2, 13), (8, 9), 3.6, WOOD), bar((1, 11), (2, 15), 3.0, DARKWOOD),
        bar((6, 10), (9, 8), 3.4, BRASS), guard([(8, 12), (9, 12), (9, 11)]),
        glow=[(13, 3, STEEL[4]), (14, 4, STEEL[4]), (7, 9, BRASS[4])])


def dragonmouth():
    jaw_up = bar((10, 5), (15, 2), 2.2, SCALE)
    jaw_lo = bar((10, 7), (15, 6), 2.0, SCALE)
    return compose(
        bar((5, 10), (11, 6), 3.0, IRON), jaw_up, jaw_lo, bar((4, 11), (7, 9), 3.4, DARKWOOD), grip((6, 10), (9, 14), DARKWOOD),
        disc(8, 8.6, 1.6, EMBER), cells([(14, 4), (15, 4), (13, 5)], EMBER[2]), guard([(10, 11), (10, 12), (9, 12)]),
        glow=[(14, 4, (255, 226, 150)), (13, 5, (255, 170, 70)), (14, 3, (250, 244, 232)), (14, 6, (250, 244, 232)), (8, 8, (255, 220, 120))])


def handcannon():
    return compose(
        bar((4, 11), (12, 4), 4.4, OBS), bar((3, 12), (6, 10), 4.4, IRON), grip((7, 11), (10, 15), DARKWOOD, 3.6),
        disc(12.6, 3.4, 2.4, OBS), guard([(11, 12), (11, 13)]),
        glow=[(12, 3, (214, 190, 255)), (13, 3, (150, 110, 230)), (12, 4, (150, 110, 230)), (13, 2, (214, 190, 255)), (8, 8, (170, 130, 240)), (9, 7, (214, 190, 255)), (5, 11, (214, 190, 255))])


def samum():
    """The samum bomb: it was a 138 pixel black ball, twice vanilla's bottle; now a 9 pixel round bomb with a lit upper left, a rope fuse and a spark."""
    iron = D.ramp("#4a4650", 5, .4, 1.7)
    return compose(disc(7.6, 9.2, 4.6, iron), cells([(11, 4), (11, 5), (12, 3), (12, 4)], WOOD[2]),
                   bar((9, 5), (12, 3), 1.3, WOOD),
                   glow=[(13, 2, (255, 214, 96)), (14, 1, (255, 150, 60)), (13, 1, (255, 236, 170)), (5, 7, (150, 146, 160)), (6, 6, (180, 176, 190)), (5, 8, (110, 106, 120))])


GUNS = {"flintlock_pistol": flintlock, "silver_flintlock": silver_flintlock, "ember_pistol": ember_pistol, "pepperbox_revolver": pepperbox,
        "blunderbuss": blunderbuss, "double_barrel": double_barrel, "dragonmouth": dragonmouth, "eclipse_handcannon": handcannon}


def build():
    d = {n: f() for n, f in GUNS.items()}
    d["samum"] = samum()
    return d


if __name__ == "__main__":
    a = sys.argv[1:]
    outd = Path(a[a.index("--out") + 1]) if "--out" in a else ITEM
    outd.mkdir(parents=True, exist_ok=True)
    names = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--out")]
    imgs = build()
    for n, im in imgs.items():
        if not names or n in names:
            Image.fromarray(im, "RGBA").save(outd / f"{n}.png")
    import weapons
    for n, im in imgs.items():
        if not names or n in names:
            weapons.write_sockets(n, [Image.fromarray(im, "RGBA")], outd)
