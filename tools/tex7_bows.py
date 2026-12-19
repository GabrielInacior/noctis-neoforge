"""Bows and crossbows, round seven (19/12/2026): 16 bow icons and 13 crossbow icons drawn on vanilla's layout, one silhouette per weapon.

Vanilla's bow is a quarter arc bulging to the upper left with the string on the diagonal between its tips; the string and the arrow move in the three
pulling frames.  The old Noctis frames used near-black outlines, one-pixel white highlights and hard steps (neighbour contrast 63 against vanilla's 34,
outline 58 darker than the fill against 13).  Here each limb is a curve with four layers (dark outer edge, lit face, mid, inner shade), the outline is
the dark step of the material, fittings are a single accent tone and the string is a mid grey like vanilla's.

    python tools/tex7_bows.py [--out DIR] [--sheet FILE]

Writes textures/item and the socket overlays (cells that are opaque in every frame).  Deterministic.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
A, B = (14, 2), (2, 14)  # the two tips of a vanilla bow
PULL = ((9, 9), (10, 10), (12, 12))  # the nock moves from the chord towards the archer, down and to the right; the arrow flies up and to the left


def paint(canvas, cells, pal, wraps=None, tag=None):
    """cells: {(x,y): (layer, t)}.  pal maps o l m d to colours.  wraps: list of (t0, t1, colour or {layer: colour}) bands across the limb."""
    for (x, y), (ly, t) in cells.items():
        c = pal[ly]
        if ly in "lm" and int(t * 31) % 2 == 0:  # grain: the lit and mid faces alternate between two close tones along the limb
            c = D.shade(c, 0.9 if ly == "m" else 0.93)
        for t0, t1, wc in wraps or []:
            if t0 <= t <= t1:
                c = wc[ly] if isinstance(wc, dict) else wc
        canvas[(x, y)] = D.shade(c, 1.12 - 0.3 * abs(2 * t - 1))  # brightest where the limb bends at the upper left, darker towards the tips


def string(canvas, p, tips, col, shadow=None):
    for a, b in ((tips[0], p), (p, tips[1])):
        for c in D.line(a, b):
            if c not in canvas:
                canvas[c] = col


def arrow(canvas, nock, head, shaft, tip, feather):
    """From the nock to the head at the upper left, which is where a vanilla bow's belly points; fletching behind the nock."""
    pts = D.line(nock, head)
    for c in pts:
        canvas[c] = shaft
    hx, hy = pts[-1]
    for c in ((hx, hy), (hx + 1, hy), (hx, hy + 1)):
        canvas[c] = tip
    nx, ny = pts[0]
    for c in ((nx, ny), (nx + 1, ny + 1)):
        canvas[c] = feather


# ------------------------------------------------------------------------------------------------------ the four bows
def yew_longbow(state):
    w = D.ramp("#a87238", 5, .45, 1.4)
    pal = dict(o=D.shade(w[0], .85), d=w[1], m=w[2], l=w[3])
    grip = {"o": (60, 34, 30), "l": (126, 62, 50), "m": (98, 46, 40), "d": (70, 34, 30)}
    brass = {"o": (84, 58, 24), "l": (196, 150, 66), "m": (160, 118, 52), "d": (114, 80, 38)}
    pts = D.curve_points(15.4, 15.4, 13.4, 13.4, 2.25, 90, 180)
    c = {}
    paint(c, D.limb(pts, 1.75, .38), pal, [(0.43, 0.57, grip), (0, .045, brass), (.955, 1, brass)])
    string_col = (104, 96, 84)
    return finish(c, state, A, B, string_col, (200, 190, 160), (150, 108, 62), (170, 170, 178), (226, 226, 232), PULL)


def bone_recurve(state):
    w = D.ramp("#d8cca6", 5, .5, 1.12)
    pal = dict(o=(92, 76, 62), d=w[1], m=w[2], l=w[3])
    sinew = {"o": (58, 20, 26), "l": (150, 52, 52), "m": (118, 38, 44), "d": (80, 28, 34)}
    pts = D.curve_points(15.8, 15.8, 12.6, 12.6, 2.7, 94, 176, flick=2.2)
    c = {}
    paint(c, D.limb(pts, 1.8, .3), pal, [(0.37, 0.4, sinew), (0.6, 0.63, sinew), (.46, .54, sinew)])
    return finish(c, state, (14, 2), (2, 14), (124, 62, 58), (178, 150, 138), (158, 132, 92), (110, 100, 96), (226, 214, 180), PULL)


def gehenite_warbow(state):
    w = D.ramp("#54407a", 5, .45, 1.6)
    pal = dict(o=D.shade(w[0], .95), d=w[1], m=w[2], l=w[3])
    glow = {"o": (40, 20, 70), "l": (196, 130, 255), "m": (150, 88, 224), "d": (84, 44, 150)}
    pts = D.curve_points(15.6, 15.6, 13, 13, 3.1, 90, 180)
    c = {}
    cells = D.limb(pts, 2.15, .45)
    paint(c, cells, pal, [(.42, .58, glow)])
    for (x, y), (ly, t) in cells.items():  # ichor veins: every third cell of the mid face along the limb
        if ly == "m" and int(t * 40) % 3 == 0 and not (.42 <= t <= .58):
            c[(x, y)] = (110, 64, 190)
    for p in ((15, 0), (14, 1), (0, 15), (1, 14)):
        c[p] = (178, 120, 240) if p in ((15, 0), (0, 15)) else pal["o"]
    return finish(c, state, (14, 1), (1, 14), (130, 84, 190), (170, 130, 220), (110, 82, 140), (170, 140, 220), (232, 214, 250), PULL)


def starfall_bow(state):
    w = D.ramp("#a4b6d0", 5, .42, 1.12)
    pal = dict(o=(78, 92, 130), d=w[1], m=w[2], l=w[3])
    star = {"o": (56, 40, 20), "l": (255, 246, 190), "m": (255, 214, 96), "d": (200, 140, 40)}
    pts = D.curve_points(15.4, 15.4, 13.4, 13.4, 2.0, 90, 180)
    c = {}
    paint(c, D.limb(pts, 1.6, .35), pal, [(.45, .55, star)])
    return finish(c, state, A, B, (92, 176, 226), (176, 232, 255), (150, 176, 204), (140, 190, 230), (240, 248, 255), PULL)


def finish(c, state, ta, tb, scol, sdark, shaft, head, feather, pull):
    """state 'standby' or 0..2: the string drawn straight or pulled to pull[state], with an arrow from the nock for the pulling frames."""
    if state == "standby":
        for p in D.line(ta, tb):
            if p not in c:
                c[p] = scol
        return D.to_image(c)
    p = tuple(int(round(v)) for v in pull[state])
    string(c, p, (ta, tb), scol)
    arrow(c, p, (1, 1), shaft, head, feather)
    return D.to_image(c)


# ------------------------------------------------------------------------------------------------------ crossbows
def stock(cells_axis, width, pal, extra=None):
    """A thick diagonal bar from the front of the stock to the butt: narrow at the front (3 cells), the full `width` from the fourth cell on.  The left
    face is lit, the right face shaded; the outline is applied by the caller."""
    (x0, y0), (x1, y1) = cells_axis
    out = {}
    line = D.line((x0, y0), (x1, y1))
    for i, (x, y) in enumerate(line):
        w = 5 if i < 2 else width
        if width >= 7:  # round nine: a stock that grows towards the butt (3, 5, then 7 cells), like vanilla's
            w = 3 if i < len(line) // 3 else 5 if i < 2 * len(line) // 3 else 7
        for dx in range(-(w // 2), w // 2 + 1):
            out[(x + dx, y)] = "l" if dx < 0 else "d" if dx == w // 2 and w > 3 else "m" if dx <= 1 else "d"
    for k, v in (extra or {}).items():
        out[k] = v
    return out


def crossbow(style, state, bolt=None):
    """state 'standby' or 0..2 (string pulled towards the stock); bolt None, 'arrow' or 'firework'."""
    if style == "hunter":
        steel = D.ramp("#8d9bb0", 5, .45, 1.3)
        wood = D.ramp("#7a4c26", 5, .45, 1.45)
        dwood = D.ramp("#4e3320", 5, .42, 1.5)
        prod = D.ramp("#a8703a", 5, .45, 1.4)
        lp = dict(o=D.shade(prod[0], .8), d=prod[1], m=prod[2], l=prod[3])
        sp = dict(o=D.shade(dwood[0], .8), d=dwood[1], m=dwood[2], l=dwood[3])
        pts = D.curve_points(10.8, 10.8, 9.6, 9.6, 2.3, 90, 180)
        limbc = D.limb(pts, 1.5, .35, (0, 15))  # round nine: a thin prod and a stock that starts at the grip, so it no longer reads as a pick
        axis, wid = ((5, 5), (14, 14)), 7
        extra = {}
        iron = {"o": (44, 48, 60), "l": (118, 126, 142), "m": (88, 96, 112), "d": (62, 68, 82)}
        acc = dict(wraps=[(0.0, 0.09, iron), (0.91, 1.0, iron), (0.46, 0.54, {"o": (60, 48, 40), "l": (206, 200, 186), "m": (170, 164, 150), "d": (120, 112, 100)})])
        scol, bolt_col = (206, 200, 186), ((120, 84, 50), (180, 186, 196), (224, 220, 200))
    elif style == "arbalest":
        obs = D.ramp("#5a4478", 5, .42, 1.6)
        dark = D.ramp("#6a4a3a", 5, .42, 1.55)
        lp = dict(o=D.shade(obs[0], .9), d=obs[1], m=obs[2], l=obs[3])
        sp = dict(o=D.shade(dark[0], .85), d=dark[1], m=dark[2], l=dark[3])
        pts = D.curve_points(10.4, 10.4, 9.9, 9.9, 3.1, 90, 180, flick=1.4)
        limbc = D.limb(pts, 1.8, .35, (0, 15))
        axis, wid = ((5, 5), (14, 14)), 7
        extra = {}
        acc = dict(wraps=[(0.42, 0.58, {"o": (50, 24, 80), "l": (206, 140, 255), "m": (156, 96, 226), "d": (96, 54, 160)})])
        scol, bolt_col = (170, 130, 220), ((112, 84, 140), (200, 160, 255), (236, 220, 255))
    else:  # repeater
        brass = D.ramp("#c89a3c", 5, .42, 1.32)
        wood = D.ramp("#7a4c26", 5, .45, 1.45)
        lp = dict(o=D.shade(brass[0], .75), d=brass[1], m=brass[2], l=brass[3])
        sp = dict(o=D.shade(wood[0], .8), d=wood[1], m=wood[2], l=wood[3])
        pts = D.curve_points(10.8, 10.8, 9.4, 9.4, 2.2, 90, 180)
        limbc = D.limb(pts, 2.0, .3, (0, 15))
        axis, wid = ((3, 3), (14, 14)), 4
        extra = {}
        for yy in range(5, 9):  # the magazine: a box above the stock, a brass strap across it
            for xx in range(10, 14):
                extra[(xx, yy)] = "l" if xx == 10 else "d" if xx == 13 else "m"
        acc = dict(wraps=[])
        scol, bolt_col = (206, 190, 150), ((120, 84, 50), (200, 180, 120), (226, 210, 170))
    c = {}
    st = stock(axis, wid, sp, extra)
    shape = set(st) | set(limbc)
    for (x, y), ly in st.items():
        if (x, y) in limbc:
            continue
        c[(x, y)] = sp["o"] if (x, y) in D.outline_of(shape) else sp[ly]
    if style == "repeater":
        for (x, y) in list(extra):
            if y == 7 and (x, y) not in D.outline_of(shape):
                c[(x, y)] = lp["m"]
    paint(c, limbc, lp, acc["wraps"])
    ta, tb = (int(round(pts[0][0])), int(round(pts[0][1]))), (int(round(pts[-1][0])), int(round(pts[-1][1])))
    if state == "standby":
        for q in D.line(ta, tb):
            if q not in c:
                c[q] = scol
    else:
        nock = ((8, 8), (9, 9), (10, 10))[state]
        string(c, nock, (ta, tb), scol)
    if bolt and state != "standby":
        nock = ((8, 8), (9, 9), (10, 10))[state]
        arrow(c, nock, (2, 2), bolt_col[0], bolt_col[1] if bolt == "arrow" else (210, 70, 60), bolt_col[2] if bolt == "arrow" else (255, 214, 96))
    elif bolt and state == "standby":
        pass
    return D.to_image(c)


def crossbow_images():
    import tex10_crossbows  # round ten: the crossbows are drawn there (stock, trigger, stirrup, magazine), see its docstring
    return tex10_crossbows.images()


def crossbow_images_round7():
    out = {}
    for n, style in (("hunters_crossbow", "hunter"), ("gehenite_arbalest", "arbalest")):
        out[n + "_standby"] = crossbow(style, "standby")
        for i in range(3):
            out[f"{n}_pulling_{i}"] = crossbow(style, i, bolt="arrow" if i else None)
        out[n + "_arrow"] = crossbow(style, 2, bolt="arrow")
        out[n + "_firework"] = crossbow(style, 2, bolt="firework")
    out["repeating_crossbow"] = crossbow("repeater", "standby")
    return out


BOWS = {"yew_longbow": yew_longbow, "bone_recurve": bone_recurve, "gehenite_warbow": gehenite_warbow, "starfall_bow": starfall_bow}


def bow_images():
    out = {}
    for n, f in BOWS.items():
        out[n] = f("standby")
        for i in range(3):
            out[f"{n}_pulling_{i}"] = f(i)
    return out


def save_all(imgs, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for n, a in imgs.items():
        Image.fromarray(a, "RGBA").save(out / f"{n}.png")


if __name__ == "__main__":
    args = sys.argv[1:]
    out = Path(args[args.index("--out") + 1]) if "--out" in args else ITEM
    imgs = bow_images()
    imgs.update(crossbow_images())
    save_all(imgs, out)
    import weapons  # socket overlays: cells that stay opaque in every frame of the weapon
    for n in ("yew_longbow", "bone_recurve", "gehenite_warbow", "starfall_bow", "hunters_crossbow", "gehenite_arbalest", "repeating_crossbow"):
        frames = [Image.fromarray(a, "RGBA") for k, a in imgs.items() if k == n or k.startswith(n + "_")]
        weapons.write_sockets(n, frames, out)
    print(len(imgs), "icons ->", out)
