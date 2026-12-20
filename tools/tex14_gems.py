"""Round fourteen, gem and lamp blocks that join (20/12/2026): bloodstone_block, sunstone_block, vesper_lamp.

The old gem blocks were four bevelled tiles in a dark frame (edge ring luminance 0.4 of the face), the lamp two rails; a wall of them was a grid of frames.
Vanilla's frameless gem faces (amethyst, redstone block, glowstone) run their pattern across the edge.  Here

    bloodstone_block  big diagonal facets 4 px wide (a lit ridge, a lit, a mid and a shaded facet), glints and dark inclusions on the facets
    sunstone_block    ripples: concentric diamonds round the tile centre, white-gold core to burnt amber, gentle enough that the corner stays warm
    vesper_lamp       vertical gilt slats with a lit ember between each pair; the rails that framed it are gone: the slats run on in both directions

    python tools/tex14_gems.py [--out DIR] [name ...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def hx(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)


def img(a):
    return Image.fromarray(np.asarray(a, np.uint8), "RGB").convert("RGBA")


def bloodstone():
    """A cut stone: 8 px pyramids (four triangular facets each: top lit, left light, right mid, bottom shaded, a tip glint), so the facets run on
    across the block edge.  Two of the four pyramids in a tile are cut a step darker, and one carries a dark inclusion."""
    T = [hx(c) for c in ("#5e1228", "#931c36", "#b3283f", "#c62f48", "#d93651", "#ee6068", "#ffb8a6", "#510e22")]
    a = np.zeros((16, 16, 3), np.uint8)
    for y in range(16):
        for x in range(16):
            dx, dy = (x % 8) - 3.5, (y % 8) - 3.5
            drop = ((x // 8) + (y // 8)) % 2
            if abs(dx) < abs(dy):
                t = 5 if dy < 0 else 1       # top / bottom facet
            else:
                t = 4 if dx < 0 else 2       # left / right facet
            if abs(abs(dx) - abs(dy)) < .1:
                t = 3                        # the hip between two facets
            t = max(0, t - drop)
            a[y, x] = T[t]
    for (x, y) in ((3, 3), (4, 4), (11, 11), (12, 12)):
        a[y, x] = T[6] if (x, y) in ((3, 3), (11, 11)) else T[5]
    a[2, 13] = T[7]
    a[3, 13] = T[7]
    return img(a)


def sunstone():
    T = {k: hx(c) for k, c in dict(w="#fff5b4", g="#f9c84c", o="#ee972a", a="#e08d25", d="#d28320", b="#ad5916", r="#7f3c13").items()}
    a = np.zeros((16, 16, 3), np.uint8)
    for y in range(16):
        for x in range(16):
            l1 = abs(x - 7.5) + abs(y - 7.5)
            if l1 <= 1:
                t = "w"
            elif l1 <= 2:
                t = "g"
            elif l1 <= 3:
                t = "w" if False else "g"
            elif l1 <= 5:
                t = "o"
            elif l1 <= 6:
                t = "g"
            elif l1 <= 9:
                t = "a"
            elif l1 <= 10:
                t = "o"
            elif l1 <= 13:
                t = "d"
            else:
                t = "b"
            a[y, x] = T[t]
    # the ring of the next diamond starts at the edge: a lit hairline on the upper left of each ripple step
    for y in range(16):
        for x in range(16):
            l1 = abs(x - 7.5) + abs(y - 7.5)
            if l1 in (6.0, 10.0) and (x - 7.5) + (y - 7.5) < 0:
                a[y, x] = T["w"] if l1 == 6.0 else T["g"]
    return img(a)


def lamp():
    """Vertical ember slats (dark, crimson, orange, a pale core, orange, crimson, dark, dark: period 8 across) crossed by gilt rungs every 8 rows
    (lit row over a shaded row).  Nothing at the block edge: the slats and rungs run on."""
    D, D2 = hx("#181320"), hx("#120e18")
    C, O, Y = hx("#c22350"), hx("#ff803c"), hx("#fff1ab")
    G, G2 = hx("#af6f4f"), hx("#764343")
    col = [D, C, O, Y, O, C, D, D2]
    a = np.zeros((16, 16, 3), np.uint8)
    for y in range(16):
        for x in range(16):
            c = col[x % 8]
            if (y % 8) in (0, 7) and c is not D and c is not D2:
                c = tone(c, .78)             # the ember dims where it meets a rung
            if (y % 8) == 3:
                c = G
            elif (y % 8) == 4:
                c = G2
            a[y, x] = c
    return img(a)


def tone(c, k):
    return np.clip(np.asarray(c, float) * k, 0, 255).astype(np.uint8)


def altar():
    """A gem lattice: gilt ridges on dark obsidian make a diamond with its corners on the edge midpoints, a cut blue gem in it, and a small
    cyan stud in the diamond made by the four tile corners.  The lattice is the same on every face, so altars side by side read as one slab."""
    obs = [hx(c) for c in ("#0b0814", "#130f20", "#1b162c", "#231c38")]
    gold, gold_l, gold_d = hx("#eebc6b"), hx("#ffe0a0"), hx("#9a6a2c")
    cy_l, cy, cy_m, cy_d = hx("#cffaff"), hx("#93eeff"), hx("#5a9fcb"), hx("#41799d")
    a = np.zeros((16, 16, 3), np.uint8)
    for y in range(16):
        for x in range(16):
            a[y, x] = obs[(x * 3 + y * 5 + (x * y) % 3) % 7 // 2 % 4 if False else ((x * 7 + y * 13) % 11 > 8) + ((x + 2 * y) % 5 == 0)]
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            l1 = abs(dx) + abs(dy)
            if l1 == 8:
                a[y, x] = gold_l if dx + dy < -.1 else gold_d if dx + dy > .1 else gold
            elif l1 == 9 and dx + dy > 0:
                a[y, x] = obs[0]
            elif l1 <= 4:
                a[y, x] = cy_l if (dx + dy < -2.5) else cy if l1 <= 2.5 and dx + dy < 0 else cy_m if dx + dy < 1.5 else cy_d
    for (x, y) in ((0, 0), (15, 0), (0, 15), (15, 15)):       # the stud where four tiles meet
        a[y, x] = cy
    for (x, y) in ((1, 0), (0, 1), (14, 15), (15, 14), (1, 15), (15, 1), (0, 14), (14, 0)):
        a[y, x] = tone(cy_d, .8)
    return img(a)


def press():
    """Dark boards 4 px high (lit top row, two body rows, a seam; butt joints staggered), two iron straps with rivets, and one blood-red window
    in a plain iron rim in the middle of the tile: nothing on the tile edge, the boards run on."""
    wood = [hx(c) for c in ("#291d17", "#4a3121", "#513624", "#593a26", "#6a4630")]
    fe = [hx(c) for c in ("#3a3a46", "#5c5c6c", "#8a8a9a", "#1b1a22")]
    red = [hx(c) for c in ("#7a1630", "#a91f3d", "#e0385a", "#ffb0b8")]
    a = np.zeros((16, 16, 3), np.uint8)
    joints = (11, 4, 14, 7)
    for y in range(16):
        b, r = y // 4, y % 4
        for x in range(16):
            c = wood[4] if r == 0 else wood[1 + (x * 3 + b) % 3 % 2 + (1 if r == 2 and (x + b) % 5 == 0 else 0)] if r in (1, 2) else wood[0]
            if x == joints[b] and r != 3:
                c = wood[0]
            a[y, x] = c
    for sx in (2, 12):
        for y in range(16):
            a[y, sx], a[y, sx + 1] = fe[2], fe[0]
            if y % 8 in (1, 5):
                a[y, sx], a[y, sx + 1] = fe[3], fe[3]
    for y in range(5, 11):
        for x in range(5, 11):
            edge = y in (5, 10) or x in (5, 10)
            a[y, x] = (fe[2] if (y == 5 or x == 5) else fe[0]) if edge else red[1]
    a[6, 6], a[6, 7], a[7, 6] = red[3], red[2], red[2]
    for x in range(6, 10):
        a[9, x] = red[0]
    a[8, 9] = red[0]
    return img(a)


def forge(kind):
    """Violet-black stone with a calm grain (no joints: they made the tile edge the only line left) and a rune laid in the middle of the tile:
    a ringed orb for the top, a crossed rune for the sides."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from finish_lib import levels, mix as nmix, rng_for
    st = [hx(c) for c in ("#1f1733", "#31254c", "#392c57", "#4a3a6b", "#6f5a94")]
    vi = [hx(c) for c in ("#431a78", "#6c2fb4", "#9a4fe4", "#c88bff")]
    lv = levels(nmix(rng_for("runeforge_" + kind, "14"), [(.5, 1.6, 1.6), (.5, .8, .8)]), (.18, .42, .30, .10))
    a = np.zeros((16, 16, 3), np.uint8)
    for y in range(16):
        for x in range(16):
            a[y, x] = st[lv[y, x] if kind == "top" else max(lv[y, x], 1) - 0 if lv[y, x] < 3 else 3]
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            r = (dx * dx + dy * dy) ** .5
            if kind == "top":
                if 3.6 <= r < 5.0:
                    a[y, x] = vi[3] if dx + dy < -4 else vi[2] if dx + dy < 2 else vi[1]
                elif r < 2.4:
                    a[y, x] = vi[3] if dx + dy < -.5 else vi[2]
                elif r < 3.6:
                    a[y, x] = vi[0]
                elif abs(dx) < .6 or abs(dy) < .6:
                    if 5.0 <= r < 6.6:
                        a[y, x] = vi[1]
            else:
                on = abs(abs(dx) - abs(dy)) < .6 and r < 6.2 and r > 2.0
                if on:
                    a[y, x] = vi[2] if dx + dy < 0 else vi[1]
                elif r < 2.2:
                    a[y, x] = vi[3] if dx + dy < 0 else vi[2]
                elif (abs(dx) < .6 and r < 5.4) or (abs(dy) < .6 and r < 5.4):
                    a[y, x] = vi[0]
    return img(a)


def tracery():
    """Stone tracery: diamond openings with a red eye, set so that their points nearly meet on the tile edge midpoints, the stone web between them
    carrying a boss where four tiles meet.  The old tile was one boxed opening in a frame."""
    st = [hx(c) for c in ("#221827", "#33263a", "#46364d", "#5b4963", "#77637f")]
    dk, d2 = hx("#140c17"), hx("#221827")
    r0, r1, r2 = hx("#5c1220"), hx("#a8283c"), hx("#d0505a")
    a = np.zeros((16, 16, 3), np.uint8)
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            l1 = abs(dx) + abs(dy)
            lc = min(x + .5, 16 - (x + .5)) + min(y + .5, 16 - (y + .5))
            if l1 <= 5:
                c = d2
                if l1 <= 1:
                    c = r2 if dx + dy < 0 else r1
                elif l1 <= 2:
                    c = r0 if dx + dy > 0 else r1
                elif l1 <= 3 and dx + dy > 0:
                    c = tone(r0, .5)
            elif l1 <= 6:
                c = dk if dx + dy < 0 else st[3]               # the sunk edge of the opening: shaded above and left, lit below and right
            elif l1 <= 7:
                c = st[4] if dx + dy < 0 else st[1]            # the chamfer of the stone round it
            else:
                c = st[2] if (x + y) % 5 else st[1]
                if lc <= 1.5:
                    c = r2 if (x + y) % 15 == 0 and False else r1 if lc <= 1.0 else r0
                elif lc <= 2.5:
                    c = st[4] if (x + .5 < 8) == (y + .5 < 8) and ((x + .5 < 8) != ((x + y) % 2 == 0)) and False else st[3]
            a[y, x] = c
    return img(a)


GEN = {"bloodstone_block": bloodstone, "sunstone_block": sunstone, "vesper_lamp": lamp, "pact_altar": altar, "blood_press": press, "vesper_tracery": tracery,
       "runeforge_top": lambda: forge("top"), "runeforge_side": lambda: forge("side")}

if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else BLOCK
    out.mkdir(parents=True, exist_ok=True)
    want = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--out")]
    for n, fn in GEN.items():
        if want and n not in want:
            continue
        fn().save(out / f"{n}.png")
