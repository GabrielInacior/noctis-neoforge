"""Rune icons, pass 6 (epic 3, 17/12/2026): one silhouette per rune.

The 132 rune icons (33 runes x plain, cracked, flawless, radiant) were one rounded square tablet with a glyph, in two stones (grey ash for the
universal runes, violet obsidian for the pact and clan runes). Same silhouette 33 times is the recolour the owner rejects. Here each rune is
cut in its own shape (a blood drop for Vitae, a shield for Aegis, a flame for Ember, a hexagon for Rime, a tooth for Fang, a chevron for
Haste, a cut gem for Sanguis, a cog for Sigil ...), shaded on the vanilla rule (dark outline, lit rim on the upper left, shade on the lower
right), with the glyph of the old icon placed in the middle. The colour meaning is unchanged (each glyph keeps its colour, the stone keeps
its pact: ash or obsidian).

    python tools/runes6.py [kind ...] [--out DIR] [--sheet FILE]

The glyphs are read once from the pre-pass-6 icons and kept in tools/icon_sources/rune_glyphs.json (so the script is idempotent after it
has overwritten the icons). Qualities follow the old rules on the new mask: Cracked dulls the glyph, draws a dark fracture and chips a corner;
Flawless brightens the bevel and the glyph and adds a glint; Radiant puts a gold frame on the outline, a white-hot glyph and four sparkles.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
SRC = ROOT / "tools/icon_sources/rune_glyphs.json"

ASH = [(38, 34, 39), (38, 34, 39), (64, 58, 65), (95, 87, 96), (133, 124, 134), (180, 171, 180)]
OBS = [(18, 13, 31), (18, 13, 31), (31, 23, 51), (49, 37, 76), (74, 58, 107), (111, 90, 148)]
PACT = {"sanguis", "lupus", "sol", "claret", "miasma", "hex", "barrow", "hoarfrost", "lunar", "frenzy", "briar", "aurora", "powder", "sigil", "shade"}
KINDS = ["vitae", "fang", "aegis", "gale", "leech", "ember", "rime", "thorn", "umbra", "haste", "ward", "fortune", "sanguis", "lupus", "sol", "venom",
         "stag", "tide", "feather", "gloam", "brand", "claret", "miasma", "hex", "barrow", "hoarfrost", "lunar", "frenzy", "briar", "aurora", "powder",
         "sigil", "shade"]


# ------------------------------------------------------------------------------------------------------------------ shapes
def poly(pts):
    def f(x, y):
        inside = False
        j = len(pts) - 1
        for i in range(len(pts)):
            xi, yi = pts[i]
            xj, yj = pts[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
                inside = not inside
            j = i
        return inside
    return f


def union(*fs):
    return lambda x, y: any(f(x, y) for f in fs)


def minus(a, b):
    return lambda x, y: a(x, y) and not b(x, y)


def flipy(f):
    return lambda x, y: f(x, -y)


def flipx(f):
    return lambda x, y: f(-x, y)


def circ(cx, cy, r):
    return lambda x, y: (x - cx) ** 2 + (y - cy) ** 2 <= r * r


def ell(rx, ry, cx=0.0, cy=0.0):
    return lambda x, y: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0


drop_up = union(poly([(0.2, -7.2), (-4.6, 0.8), (4.6, 0.8)]), circ(0, 2.2, 5.0))
gem = poly([(-3.4, -6), (3.4, -6), (6.6, -1.6), (0, 6.8), (-6.6, -1.6)])
flame = union(poly([(1.0, -7.4), (3.2, -3.6), (5.4, -0.2), (5.6, 3.0), (3.8, 6.0), (0, 7.0), (-3.8, 6.0), (-5.8, 3.0), (-5.4, -0.6), (-3.4, -2.6), (-2.6, -5.4)]),
              circ(0, 2.6, 4.8))
SHAPES = {
    "disc": circ(0, 0, 6.3),
    "hexp": poly([(0, -7.0), (5.9, -3.5), (5.9, 3.5), (0, 7.0), (-5.9, 3.5), (-5.9, -3.5)]),
    "hexf": poly([(-3.6, -6.0), (3.6, -6.0), (6.8, 0), (3.6, 6.0), (-3.6, 6.0), (-6.8, 0)]),
    "diamond": lambda x, y: abs(x) / 6.6 + abs(y) / 6.8 <= 1.0,
    "diamond_t": lambda x, y: abs(x) / 5.4 + abs(y) / 7.4 <= 1.0,
    "shield": poly([(-5.8, -6.2), (5.8, -6.2), (5.8, 1.0), (3.6, 4.6), (0, 7.2), (-3.6, 4.6), (-5.8, 1.0)]),
    "house": poly([(0, -7.2), (6.0, -1.6), (6.0, 6.0), (-6.0, 6.0), (-6.0, -1.6)]),
    "house_inv": poly([(0, 7.2), (6.0, 1.6), (6.0, -6.0), (-6.0, -6.0), (-6.0, 1.6)]),
    "arch": union(lambda x, y: abs(x) <= 5.3 and -1.6 <= y <= 6.6, circ(0, -1.6, 5.3)),
    "drop_up": drop_up,
    "drop_down": flipy(drop_up),
    "tri_up": poly([(0, -7.0), (7.2, 6.4), (-7.2, 6.4)]),
    "tri_down": poly([(0, 7.0), (7.2, -6.4), (-7.2, -6.4)]),
    "octagon": lambda x, y: abs(x) <= 6.0 and abs(y) <= 6.0 and abs(x) + abs(y) <= 8.6,
    "oval_h": ell(6.8, 4.9),
    "oval_v": ell(4.9, 6.9),
    "vesica_h": lambda x, y: abs(y) <= 5.0 * (1 - (x / 7.3) ** 2) if abs(x) <= 7.2 else False,
    "vesica_v": lambda x, y: abs(x) <= 5.2 * (1 - (y / 7.3) ** 2) if abs(y) <= 7.2 else False,
    "leaf_a": lambda x, y: abs((x - y) / 1.414) <= 4.6 * (1 - ((x + y) / 1.414 / 8.2) ** 2) if abs((x + y) / 1.414) <= 8.1 else False,
    "leaf_b": lambda x, y: abs((x + y) / 1.414) <= 4.6 * (1 - ((x - y) / 1.414 / 8.2) ** 2) if abs((x - y) / 1.414) <= 8.1 else False,
    "bitten": minus(circ(0, 0, 6.4), circ(6.0, -5.0, 3.4)),
    "plus": lambda x, y: (abs(x) <= 3.7 and abs(y) <= 6.6) or (abs(y) <= 3.7 and abs(x) <= 6.6) or (abs(x) <= 5.0 and abs(y) <= 5.0),
    "castle": lambda x, y: (abs(x) <= 5.9 and -4.6 <= y <= 6.2) or (-6.8 <= y <= -4.6 and (abs(x) <= 1.7 or 3.3 <= abs(x) <= 5.9)),
    "trap_top": poly([(-6.6, -6.0), (6.6, -6.0), (4.0, 6.6), (-4.0, 6.6)]),
    "trap_bottom": poly([(-4.0, -6.6), (4.0, -6.6), (6.6, 6.0), (-6.6, 6.0)]),
    "chev_r": poly([(-6.4, -5.8), (1.4, -5.8), (6.8, 0), (1.4, 5.8), (-6.4, 5.8)]),
    "chev_l": poly([(6.4, -5.8), (-1.4, -5.8), (-6.8, 0), (-1.4, 5.8), (6.4, 5.8)]),
    "astroid": lambda x, y: abs(x) ** 0.8 + abs(y) ** 0.8 <= 6.9 ** 0.8,
    "gem": gem,
    "cog": lambda x, y: math.hypot(x, y) <= 5.0 + 1.9 * (max(0.0, math.cos(8 * math.atan2(y, x))) > 0.3),
    "flame": flame,
    "bell": union(circ(0, -3.2, 3.4), poly([(-3.4, -3.2), (3.4, -3.2), (6.4, 6.4), (-6.4, 6.4)])),
    "slant": poly([(-6.4, -5.6), (3.4, -5.6), (6.4, 5.6), (-3.4, 5.6)]),
    "squircle": lambda x, y: abs(x) ** 3 + abs(y) ** 3 <= 6.3 ** 3 and not (abs(x) > 4.6 and abs(y) > 4.6),
    "barrel": lambda x, y: abs(y) <= 6.9 and abs(x) <= 4.4 + 0.9 * (1 - (y / 6.9) ** 2),
}

RUNE_SHAPE = {
    "vitae": "drop_up", "fang": "tri_down", "aegis": "shield", "gale": "leaf_a", "leech": "vesica_h", "ember": "flame", "rime": "hexf", "thorn": "tri_up",
    "umbra": "bitten", "haste": "chev_r", "ward": "arch", "fortune": "plus", "sanguis": "gem", "lupus": "trap_top", "sol": "octagon", "venom": "drop_down",
    "stag": "diamond", "tide": "slant", "feather": "leaf_b", "gloam": "hexp", "brand": "castle", "claret": "trap_bottom", "miasma": "squircle",
    "hex": "house_inv", "barrow": "bell", "hoarfrost": "astroid", "lunar": "vesica_v", "frenzy": "chev_l", "briar": "house", "aurora": "diamond_t",
    "powder": "barrel", "sigil": "cog", "shade": "oval_h",
}


def mask_of(shape):
    f = SHAPES[shape]
    return {(x, y) for y in range(16) for x in range(16) if f(x + 0.5 - 8, y + 0.5 - 8)}


# ------------------------------------------------------------------------------------------------------------------ glyphs
def tablet_ref(obsidian):
    sys.path.insert(0, str(ROOT / "tools"))
    import gaps_art as art
    return art.draw(art.TABLET, "obsid" if obsidian else "ash")


def load_glyphs():
    if SRC.exists():
        return {k: [(x, y, tuple(c)) for x, y, c in v] for k, v in json.loads(SRC.read_text()).items()}
    out = {}
    for k in KINDS:
        base = Image.open(ITEM / f"rune_{k}.png").convert("RGBA")
        ref = tablet_ref(k in PACT)
        px = []
        for y in range(16):
            for x in range(16):
                p = base.getpixel((x, y))
                if p[3] and p != ref.getpixel((x, y)):
                    px.append((x, y, list(p[:3])))
        out[k] = px
    SRC.parent.mkdir(parents=True, exist_ok=True)
    SRC.write_text(json.dumps(out))
    return {k: [(x, y, tuple(c)) for x, y, c in v] for k, v in out.items()}


# ------------------------------------------------------------------------------------------------------------------ rendering
def nbrs(c):
    x, y = c
    return ((x, y - 1), (x - 1, y), (x, y + 1), (x + 1, y))


def body(mask, ramp):
    """Tone index 0..5 per cell: outline 0, lit rim 5 (upper left), shade rim 2 to 3 (lower right), interior 3 or 4 by a diagonal."""
    outline = {c for c in mask if any(n not in mask for n in nbrs(c))}
    inner = mask - outline
    xs = [x for x, _ in inner] or [8]
    ys = [y for _, y in inner] or [8]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    tone = {}
    for c in mask:
        x, y = c
        if c in outline:
            tone[c] = 0
            continue
        up, left, down, right = (x, y - 1) in outline, (x - 1, y) in outline, (x, y + 1) in outline, (x + 1, y) in outline
        if down or right:
            t = 2 if (down and right) else 3
        elif up or left:
            t = 5 if (up and left) or (x + y) < (cx + cy - 2) else 4
        else:
            d = (x - cx) + (y - cy)
            t = 5 if d < -4.5 else (4 if d < 1.5 else 3)
        tone[c] = t
    return tone, outline, inner


def place_glyph(glyph, inner):
    if not glyph:
        return []
    gx0 = min(x for x, _, _ in glyph)
    gx1 = max(x for x, _, _ in glyph)
    gy0 = min(y for _, y, _ in glyph)
    gy1 = max(y for _, y, _ in glyph)
    ix = [x for x, _ in inner]
    iy = [y for _, y in inner]
    sx = round(((min(ix) + max(ix)) - (gx0 + gx1)) / 2)
    sy = round(((min(iy) + max(iy)) - (gy0 + gy1)) / 2)
    best, bs = None, -1
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            n = sum(1 for x, y, _ in glyph if (x + sx + dx, y + sy + dy) in inner)
            score = n * 10 - abs(dx) - abs(dy)
            if score > bs:
                bs, best = score, (sx + dx, sy + dy)
    return [(x + best[0], y + best[1], c) for x, y, c in glyph if (x + best[0], y + best[1]) in inner]


def draw(kind, quality, glyphs):
    mask = mask_of(RUNE_SHAPE[kind])
    ramp = OBS if kind in PACT else ASH
    tone, outline, inner = body(mask, ramp)
    img = np.zeros((16, 16, 4), np.uint8)
    for (x, y), t in tone.items():
        img[y, x] = (*ramp[t], 255)
    gl = place_glyph(glyphs[kind], inner)
    gset = {(x, y) for x, y, _ in gl}
    for x, y, c in gl:
        img[y, x] = (*c, 255)

    def add(x, y, d):
        r, g, b, a = (int(v) for v in img[y, x])
        img[y, x] = (min(255, max(0, r + d[0])), min(255, max(0, g + d[1])), min(255, max(0, b + d[2])), a)

    if quality == "cracked":
        for x, y in gset:
            r, g, b, a = (int(v) for v in img[y, x])
            img[y, x] = (int(r * 0.55), int(g * 0.55), int(b * 0.6), a)
        ys = sorted(y for _, y in inner)
        top, bot = ys[0], ys[-1]
        xs_top = [x for x, y in inner if y == top]
        x = (min(xs_top) + max(xs_top)) // 2 + 1
        crack = []
        for y in range(top, bot + 1):
            crack.append((x, y))
            if y % 2 == 0:
                x -= 1
            if (x, y + 1) not in inner:
                break
        for c in crack:
            if c in inner:
                img[c[1], c[0]] = (14, 10, 18, 255)
                for n in ((c[0] + 1, c[1]),):
                    if n in inner and n not in crack and n not in gset:
                        r, g, b, a = (int(v) for v in img[n[1], n[0]])
                        img[n[1], n[0]] = (int(r * 0.7), int(g * 0.7), int(b * 0.72), a)
        # chip the lower right corner of the silhouette: the outline cell furthest to the lower right goes, and a dark notch appears inside
        far = max(outline, key=lambda c: c[0] + c[1] * 1.01)
        img[far[1], far[0]] = (0, 0, 0, 0)
        for n in nbrs(far):
            if n in outline:
                img[n[1], n[0]] = (14, 10, 18, 255)
    elif quality == "flawless":
        for c in inner:
            x, y = c
            if c in gset:
                add(x, y, (34, 34, 34))
            else:
                add(x, y, (18 + (14 if (x + y) < 15 else 0), 18 + (14 if (x + y) < 15 else 0), 22 + (14 if (x + y) < 15 else 0)))
        lit = sorted(inner, key=lambda c: c[0] + c[1])[:4]
        for c in (lit[0], lit[1], lit[2]):
            img[c[1], c[0]] = (240, 250, 255, 255)
    elif quality == "radiant":
        for c in outline:
            img[c[1], c[0]] = (214, 160, 38, 255) if (c[0] + c[1]) < 16 else (150, 98, 22, 255)
        for c in inner:
            x, y = c
            if c in gset:
                add(x, y, (70, 70, 60))
            else:
                add(x, y, (26, 20, 6))
        xs = [x for x, _ in mask]
        ys = [y for _, y in mask]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        for (sx, sy, col) in ((x0 - 1, y0 - 1, (255, 244, 170)), (x1 + 1, y0 - 1, (255, 244, 170)), (x0 - 1, y1 + 1, (255, 244, 170)), (x1 + 1, y1 + 1, (255, 214, 90))):
            if 0 <= sx < 16 and 0 <= sy < 16 and img[sy, sx, 3] == 0:
                img[sy, sx] = (*col, 255)
    return img


def write(kinds, out):
    glyphs = load_glyphs()
    out.mkdir(parents=True, exist_ok=True)
    for k in kinds:
        for q, suffix in (("plain", ""), ("cracked", "_cracked"), ("flawless", "_flawless"), ("radiant", "_radiant")):
            Image.fromarray(draw(k, q, glyphs)).save(out / f"rune_{k}{suffix}.png")


if __name__ == "__main__":
    args = sys.argv[1:]
    out = ITEM
    sheet = None
    if "--out" in args:
        out = Path(args[args.index("--out") + 1])
    if "--sheet" in args:
        sheet = Path(args[args.index("--sheet") + 1])
    kinds = [a for a in args if a in KINDS] or KINDS
    write(kinds, out)
    masks = {k: frozenset(mask_of(RUNE_SHAPE[k])) for k in KINDS}
    assert len(set(masks.values())) == len(KINDS), "two runes share a silhouette"
    print(f"runes6: {len(kinds) * 4} icons, {len(set(masks.values()))} distinct silhouettes of {len(KINDS)} runes")
