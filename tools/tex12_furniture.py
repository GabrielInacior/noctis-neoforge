"""Round twelve furniture faces (19/12/2026): the wooden furniture textures the metric failed, redrawn on vanilla's plank craft.

Bases are boards from tools/tex12_planks.py (same engine as the planks); the shapes drawn over them (drawers, panels, vials, press window, cross) follow
vanilla's furniture faces: one pixel of lit edge above and left, one of shade below and right, a calm body, one sparse accent.

    python tools/tex12_furniture.py [--out DIR] [name ...]

Run after density.py, decor.py, crypt.py, alchemy.py and estate.py (they write the same names) and after tex12_planks.py (nothing here depends on it at run time).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex12_planks as W
import tex12_kit as K

BLOCK = W.BLOCK
GOLD = {"hi": "#f6dc84", "lit": "#e8bd52", "mid": "#c28c2c", "dim": "#87591c", "dk": "#4a2c08"}


def hx(h):
    return W.hexc(h)


def base(spec_name, **kw):
    """Boards of a registered spec, as a (16, 16, 4) array (a copy)."""
    return W.wood(spec_name).copy()


def put(img, x, y, c):
    if 0 <= x < 16 and 0 <= y < 16:
        img[y, x, :3] = hx(c) if isinstance(c, str) else c


def rect(img, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(img, x, y, c)


def bevel(img, x0, y0, x1, y1, lit, shade, sunk=False):
    """A one pixel edge: lit above and left, shaded below and right (swapped when `sunk`, a recess)."""
    a, b = (shade, lit) if sunk else (lit, shade)
    for x in range(x0, x1 + 1):
        put(img, x, y0, a)
        put(img, x, y1, b)
    for y in range(y0, y1 + 1):
        put(img, x0, y, a)
        put(img, x1, y, b)
    put(img, x1, y0, a if sunk else b)
    put(img, x0, y1, a if sunk else b)


def tone(img, x, y, d):
    """Shift the pixel's brightness by d tone steps of about 7 percent."""
    c = img[y, x, :3].astype(float) * (1 + .07 * d)
    img[y, x, :3] = np.clip(c, 0, 255)


# register the bases
W.SPEC["fu_walnut"] = dict(base=(104, 70, 44), cool=1.3, warm=.8, k=1.0, ends=[[4], [11], [7], [1]], bo=[0, 1, -1, 0], motif=W.plain, seed=61)
W.SPEC["fu_walnut_dark"] = dict(base=(84, 56, 38), cool=1.3, warm=.8, k=1.0, ends=[[9], [3], [13], [6]], bo=[1, 0, -1, 0], motif=W.plain, seed=62)
W.SPEC["fu_mahogany_top"] = dict(base=(120, 52, 40), cool=1.2, warm=.9, k=.9, ends=[[5], [12], [2], [9]], bo=[0, 1, 0, -1], motif=W.plain, seed=63)
W.SPEC["fu_rime_split"] = dict(base=(118, 138, 160), cool=1.0, warm=.5, k=1.0, hs=[16], ends=[[]], bo=[0], motif=W.plain, seed=64, mix=[0, 0, 1, -1], bodylen=(3, 9), echo=.5, top=[5])
W.SPEC["fu_bench_top"] = dict(base=(138, 92, 54), cool=1.2, warm=.9, k=1.2, ends=[[4], [11], [7], [1]], bo=[0, 1, -1, 0], motif=W.plain, seed=66, mix=[0, 0, 0, 1, -1], bodylen=(2, 5))
W.SPEC["fu_board_top"] = dict(base=(116, 78, 50), cool=1.2, warm=.9, k=1.3, hs=[5, 5, 6], ends=[[3], [10], [6]], bo=[0, 1, -1], motif=W.plain, seed=67, mix=[0, 0, 0, 1, -1], bodylen=(2, 5), softend=True)
W.SPEC["fu_oak_stile"] = dict(base=(148, 100, 54), cool=1.0, warm=1.0, k=1.0, hs=[4, 4, 4, 4], kind="v", ends=[[6], [12], [3], [9]], bo=[0, 1, -1, 0], motif=W.plain, seed=65)


def rp_of(name):
    return W.ramp7(W.SPEC[name])


# ------------------------------------------------------------------------------------------------------------------------ the textures
def alchemists_bench_side():
    img = base("fu_walnut_dark")
    rp = rp_of("fu_walnut_dark")
    # the drawer: a sunk frame, a panel one tone lighter, a brass knob
    rect(img, 2, 3, 13, 10, rp[2])
    for y in range(4, 10):
        for x in range(3, 13):
            img[y, x, :3] = rp[4] if (x + y * 2) % 7 else rp[5]
    bevel(img, 2, 3, 13, 10, rp[1], rp[6], sunk=True)
    for (x, y, c) in ((7, 6, GOLD["lit"]), (8, 6, GOLD["hi"]), (7, 7, GOLD["dim"]), (8, 7, GOLD["mid"])):
        put(img, x, y, c)
    for x in range(2, 14):  # the shadow the drawer throws on the plinth
        put(img, x, 11, rp[1])
    rect(img, 0, 14, 15, 15, rp[0])
    for x in range(16):
        put(img, x, 13, rp[2])
    return img


def alchemists_bench_top():
    img = base("fu_bench_top")
    rp = rp_of("fu_bench_top")
    # a flask stood here and leaked: a ring stain (a green tint on the boards, lit lip on its lower right) and one splash with a lit pixel
    cx, cy = 5, 8
    ring = [(-2, -1), (-2, 0), (-2, 1), (-1, -2), (-1, 2), (0, -2), (0, 2), (1, -2), (1, 2), (2, -1), (2, 0), (2, 1)]
    for dx, dy in ring:
        x, y = cx + dx, cy + dy
        c = img[y, x, :3].astype(float)
        img[y, x, :3] = np.clip(c * .55 + np.array(hx("#3f8a4c")) * .45, 0, 255)
    for dx, dy in ((2, 1), (1, 2), (0, 2)):
        tone(img, cx + dx, cy + dy, 2)
    for (x, y, c) in ((10, 10, "#8cf09a"), (11, 10, "#4ea85a"), (10, 11, "#4ea85a"), (11, 11, "#2f7a40"), (12, 12, "#4ea85a")):
        put(img, x, y, c)
    return img


def alchemists_bench_stone():
    out, _ = K.wall(dict(base="#8b93a1", shade="#3c4352", light="#cdd5e4", k=.9, courses=[(16, 0, [16])], mort=1, hl=2, inner=1, body=3, var=0, grain=1.4, seed=71,
                         px=[(7, 6, 1), (8, 7, 1), (8, 8, 1), (9, 9, 1)]), with_ramp=True)
    return np.dstack([out, np.full((16, 16), 255, np.uint8)])


def alchemists_bench_copper():
    out, pal = K.wall(dict(base="#b8693a", shade="#4a2012", light="#f2b080", k=.9, courses=[(8, 0, [16]), (8, 0, [16])], mort=1, hl=2, inner=1, body=3, var=1, grain=1.2, seed=72,
                           px=[(2, 2, 6), (13, 2, 6), (2, 10, 6), (13, 10, 6), (3, 3, 0), (14, 3, 0), (3, 11, 0), (14, 11, 0),
                               (10, 5, "#5fae8f"), (11, 5, "#478a73"), (10, 6, "#478a73")]), with_ramp=True)
    return np.dstack([out, np.full((16, 16), 255, np.uint8)])


def alchemists_bench_glass():
    """A glass-fronted tank in a frame: a pale 1 px frame (lit top and left, shaded bottom and right) like vanilla's glass, a dark blue pane, a teal liquid under a bright meniscus
    with three bubbles, and vanilla's two diagonal glints in the corners."""
    img = np.zeros((16, 16, 4), np.uint8)
    img[..., 3] = 255
    for y in range(16):
        for x in range(16):
            put(img, x, y, "#1c2a3c" if (x + y * 2) % 9 else "#22344a")
    for y in range(8, 15):
        for x in range(1, 15):
            put(img, x, y, ("#2fc4b4" if y < 11 else "#23a4a4" if y < 13 else "#1a8090"))
    for x in range(1, 15):
        put(img, x, 8, "#9cf4e2" if x % 5 else "#d4fff4")
    for (x, y) in ((4, 11), (9, 10), (11, 13)):
        put(img, x, y, "#8cf0dc")
    for x in range(16):
        put(img, x, 0, "#d8eef2")
        put(img, x, 15, "#7fa8b6")
    for y in range(16):
        put(img, 0, y, "#d8eef2" if y < 15 else "#7fa8b6")
        put(img, 15, y, "#a8ccd8" if y < 15 else "#7fa8b6")
    put(img, 1, 1, "#f4ffff")
    put(img, 15, 0, "#a8ccd8")
    for (x, y) in ((3, 3), (4, 2), (5, 1)):
        put(img, x, y, "#e8fbff")
    for (x, y) in ((11, 6), (12, 5)):
        put(img, x, y, "#9ccce0")
    return img


def alchemists_bench_vials():
    img = base("fu_walnut_dark")
    rp = rp_of("fu_walnut_dark")
    # two shelves of bottles: each bottle is a cork, a two pixel neck, a four pixel body with a lit left pixel and a dark right pixel
    bottles = [
        [("#d23d58", "#8a1f3a"), ("#58b8f0", "#2a6aa8"), ("#e8a838", "#a56a18")],
        [("#58c868", "#2a8a44"), ("#b078e8", "#6a3ca8"), ("#d23d58", "#8a1f3a")],
    ]
    for s in range(2):
        y0 = s * 8
        for i, (lit, dk) in enumerate(bottles[s]):
            x0 = 1 + i * 5 + (s * 2) % 3
            put(img, x0 + 1, y0, "#8a6234")
            put(img, x0 + 2, y0, "#6a4a26")
            put(img, x0 + 1, y0 + 1, "#cfe0ee")
            put(img, x0 + 2, y0 + 1, "#a8c0d4")
            for yy in range(2, 6):
                put(img, x0, y0 + yy, "#e6f2fb" if yy == 2 else lit)
                put(img, x0 + 1, y0 + yy, lit)
                put(img, x0 + 2, y0 + yy, lit if yy == 2 else dk)
                put(img, x0 + 3, y0 + yy, dk)
            put(img, x0, y0 + 6, dk)
            put(img, x0 + 1, y0 + 6, dk)
            put(img, x0 + 2, y0 + 6, dk)
            put(img, x0 + 3, y0 + 6, rp[0])
        for x in range(16):  # the shelf board
            put(img, x, y0 + 7, hx("#b07c48") if x % 5 else hx("#c4905a"))
        if s == 0:
            pass
    for x in range(16):
        put(img, x, 15, rp[0])
    return img


def blood_press():
    img = base("fu_walnut_dark")
    rp = rp_of("fu_walnut_dark")
    iron = ["#1b1a22", "#3a3a46", "#5c5c6c", "#8a8a9a"]
    # iron frame band around the face, two pixels, lit on the top and left
    for y in range(16):
        for x in range(16):
            e = min(x, y, 15 - x, 15 - y)
            if e == 0:
                put(img, x, y, iron[0])
            elif e == 1:
                put(img, x, y, iron[3] if (x <= y and x < 8 and y < 8) or (y == 1 and x < 8) else iron[2])
    for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
        put(img, x, y, iron[0])
    # the window: a sunk glass pane with blood behind it, a bright meniscus and a specular streak
    rect(img, 4, 4, 11, 11, "#4a0f1e")
    for y in range(5, 11):
        for x in range(5, 11):
            put(img, x, y, "#a91f3d" if y > 6 else "#7a1630")
    for x in range(5, 11):
        put(img, x, 6, "#e0385a")
    put(img, 6, 8, "#d62752")
    put(img, 9, 9, "#d62752")
    bevel(img, 4, 4, 11, 11, iron[1], iron[3], sunk=True)
    for y in (7, 8, 9):
        put(img, 6, y, "#ffd4dc" if y == 7 else "#f08aa0")
    put(img, 5, 5, iron[1])
    return img


def chapel_pew_end():
    img = base("fu_oak_stile")
    rp = rp_of("fu_oak_stile")
    # a framed panel: the frame is the board, the panel sits one step lower with a bevel; a gold cross is inlaid
    rect(img, 3, 2, 12, 13, rp[2])
    for y in range(3, 13):
        for x in range(4, 12):
            img[y, x, :3] = rp[3] if (x * 3 + y) % 5 else rp[4]
    bevel(img, 3, 2, 12, 13, rp[1], rp[6], sunk=True)
    for y in range(4, 12):
        put(img, 7, y, GOLD["lit"])
        put(img, 8, y, GOLD["mid"])
    for x in range(5, 11):
        put(img, x, 6, GOLD["hi"] if x < 8 else GOLD["lit"])
        put(img, x, 7, GOLD["mid"] if x < 8 else GOLD["dim"])
    put(img, 7, 6, GOLD["hi"])
    for y in range(4, 12):
        put(img, 9, y if y > 7 else y + 0, rp[1]) if y > 7 else None
    return img


def log_bench_top():
    """Split logs lying side by side (planks engine, `_log_bench`): grey driftwood, one dark groove, lit bark shoulder, cracked body and shaded belly per log."""
    return W.wood("_log_bench")


def dining_table_top():
    img = base("fu_mahogany_top")
    rp = rp_of("fu_mahogany_top")
    return img


def bounty_board_top():
    """Three wide boards (5, 5, 6 rows) under the pinned papers: darker than the bench, but with a lit edge and a clear joint on every board."""
    return base("fu_board_top")


def hemomancy_table_top():
    img = np.asarray(Image.open(BLOCK / "hemomancy_table_top.png").convert("RGBA")).copy()
    b = base("fu_mahogany_top")
    rp = rp_of("fu_mahogany_top")
    # wood body (the five brown tones) replaced by boards; frame gold and the crimson runner stay
    keep = {"#f7d257", "#c28c2c", "#a86c1a", "#931c36", "#c62f48"}
    for y in range(16):
        for x in range(16):
            h = "#%02x%02x%02x" % tuple(img[y, x, :3])
            if h not in keep:
                img[y, x, :3] = b[y, x, :3]
    return img


MAKERS = {f.__name__: f for f in (alchemists_bench_side, alchemists_bench_top, alchemists_bench_stone, alchemists_bench_copper, alchemists_bench_glass, alchemists_bench_vials,
                                  blood_press, chapel_pew_end, log_bench_top, dining_table_top, bounty_board_top, hemomancy_table_top)}


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n in a or list(MAKERS):
        Image.fromarray(MAKERS[n]()).save(out / f"{n}.png")
        print("wrote", n)


if __name__ == "__main__":
    main()
