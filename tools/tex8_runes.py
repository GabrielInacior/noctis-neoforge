"""Runes, round eight (19/12/2026): the 33 rune tablets (plain, cracked, flawless, radiant) redone one by one.

Round seven never looked at the runes: all 129 failed against a pool of 45 sherds and templates and were written off as a wrong yardstick.  Round eight
splits the family by object (13 cut stones against vanilla's small gems, the other 20 tablets and blank_rune against the pottery sherds and smithing
templates, see compare_roles.py) and redraws the stone: tablets 6 percent bigger (sherds are 157 px, the runes 118), a grained body in clustered neighbouring
tones (vanilla's sherds are a mottle, the runes were two flat tones), an outline that is the dark step of the stone instead of near black (rim -63 against
vanilla's -20), a lighter outline on the lit upper left, a drop shadow under every glyph pixel so the glyph stands off the stone at 1:1, and the
qualities built on top (cracked: dull glyph, fracture and chip; flawless: lifted bevel and glints; radiant: gold frame and sparkles).  Shapes and
glyphs are runes6.py's (one silhouette per rune, the glyph pixels in tools/icon_sources/rune_glyphs.json).

    python tools/tex8_runes.py [kind ...] [--out DIR]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runes6 as R
import tex_paint as P

ITEM = R.ITEM
SCALE = 1.06
# tones: 0 outline, 1 lit-side outline, 2 shade, 3 mid-dark, 4 mid, 5 light
ASH = [(54, 49, 56), (88, 81, 90), (84, 77, 86), (112, 104, 114), (140, 131, 142), (180, 171, 182)]
OBS = [(30, 23, 48), (58, 46, 88), (48, 37, 74), (68, 54, 100), (88, 72, 124), (122, 100, 160)]


def mask_of(shape):
    f = R.SHAPES[shape]
    return {(x, y) for y in range(16) for x in range(16) if f((x + .5 - 8) / SCALE, (y + .5 - 8) / SCALE)}


def body(mask, kind):
    outline = {c for c in mask if any(n not in mask for n in R.nbrs(c))}
    inner = mask - outline
    tone, _, _ = R.body(mask, None)
    f = P.paint_fast([.28, .44, .28], 1.0, .8, abs(hash(kind)) % 1000 + 7, temp=1.4)
    for c in mask:
        x, y = c
        if c in outline:
            lit_side = (x + 1, y) in mask or (x, y + 1) in mask
            tone[c] = 1 if (lit_side and not ((x - 1, y) in mask or (x, y - 1) in mask)) else 0
            continue
        if tone[c] in (3, 4):
            tone[c] = max(3, min(5, tone[c] + (f[y, x] - 1)))
    return tone, outline, inner


def draw(kind, quality, glyphs):
    R.mask_of = mask_of
    mask = mask_of(R.RUNE_SHAPE[kind])
    ramp = OBS if kind in R.PACT else ASH
    tone, outline, inner = body(mask, kind)
    gl = R.place_glyph(glyphs[kind], inner)
    gset = {(x, y) for x, y, _ in gl}
    for (x, y) in gset:  # the glyph throws a short shadow to the lower right onto the stone
        for n in ((x + 1, y + 1), (x + 1, y)):
            if n in inner and n not in gset:
                tone[n] = 2
    img = np.zeros((16, 16, 4), np.uint8)
    for (x, y), t in tone.items():
        img[y, x] = (*ramp[t], 255)
    for x, y, c in gl:
        img[y, x] = (*c, 255)
    # qualities: reuse runes6's recipes on this base by calling its post stage
    return R_quality(img, mask, outline, inner, gset, quality)


def R_quality(img, mask, outline, inner, gset, quality):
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
                n = (c[0] + 1, c[1])
                if n in inner and n not in crack and n not in gset:
                    r, g, b, a = (int(v) for v in img[n[1], n[0]])
                    img[n[1], n[0]] = (int(r * 0.7), int(g * 0.7), int(b * 0.72), a)
        far = max(outline, key=lambda c: c[0] + c[1] * 1.01)
        img[far[1], far[0]] = (0, 0, 0, 0)
        for n in R.nbrs(far):
            if n in outline:
                img[n[1], n[0]] = (14, 10, 18, 255)
    elif quality == "flawless":
        for c in inner:
            x, y = c
            if c in gset:
                add(x, y, (34, 34, 34))
            else:
                d = 14 if (x + y) < 15 else 0
                add(x, y, (18 + d, 18 + d, 22 + d))
        lit = sorted(inner, key=lambda c: c[0] + c[1])[:4]
        for c in (lit[0], lit[1], lit[2]):
            img[c[1], c[0]] = (240, 250, 255, 255)
    elif quality == "radiant":
        for c in outline:
            img[c[1], c[0]] = (214, 160, 38, 255) if (c[0] + c[1]) < 16 else (150, 98, 22, 255)
        for c in inner:
            x, y = c
            add(x, y, (70, 70, 60) if c in gset else (26, 20, 6))
        xs = [x for x, _ in mask]
        ys = [y for _, y in mask]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        for (sx, sy, col) in ((x0 - 1, y0 - 1, (255, 244, 170)), (x1 + 1, y0 - 1, (255, 244, 170)), (x0 - 1, y1 + 1, (255, 244, 170)), (x1 + 1, y1 + 1, (255, 214, 90))):
            if 0 <= sx < 16 and 0 <= sy < 16 and img[sy, sx, 3] == 0:
                img[sy, sx] = (*col, 255)
    return img


def art(rows, key):
    return [(x, y, key[ch]) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch != "."]


# four runes whose old glyph blended into the stone at 1:1 (aegis, gloam, shade, feather) get a bolder one, drawn here
OVERRIDE = {
    "aegis": art([".bbbbb.", "bBBBBBb", "bBBwBBb", "bBwwwBb", "bBBwBBb", ".bBBBb.", "..bBb.."], {"b": (46, 78, 140), "B": (112, 164, 224), "w": (236, 246, 255)}),
    "ward": art(["b..B..b", "bB.B.Bb", ".bBBBb.", "..bBb..", "..bBb..", "..bBb..", "..bBb.."], {"b": (46, 78, 150), "B": (120, 176, 238)}),
    "tide": art([".LL..LL.", "d..dd..d", "........", ".LL..LL.", "d..dd..d"], {"L": (150, 214, 252), "d": (40, 100, 196)}),
    "gloam": art(["..vvv.", ".vVVv.", "vVVv..", "vVv...", "vVv...", "vVVv..", ".vVVv.", "..vvv."], {"v": (78, 58, 140), "V": (176, 150, 238)}),
    "shade": art(["..bbbb..", ".bDDDDb.", "bDDeeDDb", "bDeEEeDb", ".bDeeDb.", "..bbbb.."], {"b": (20, 12, 40), "D": (66, 48, 120), "e": (150, 120, 230), "E": (250, 240, 255)}),
    "feather": art(["......ww", ".....wWb", "....wWb.", "...wWb..", "..wWb...", ".wWb....", "wWb.....", "b......."], {"b": (60, 110, 170), "W": (130, 196, 244), "w": (240, 250, 255)}),
}


LIFT = ("hex", "barrow", "powder", "sigil")


def write(kinds, out):
    glyphs = R.load_glyphs()
    glyphs.update(OVERRIDE)
    for k in LIFT:  # glyphs that sank into the dark violet stone at 1:1: brighten them
        glyphs[k] = [(x, y, tuple(min(255, int(c * 1.45) + 36) for c in col)) for x, y, col in glyphs[k]]
    out.mkdir(parents=True, exist_ok=True)
    for k in kinds:
        for q, suffix in (("plain", ""), ("cracked", "_cracked"), ("flawless", "_flawless"), ("radiant", "_radiant")):
            Image.fromarray(draw(k, q, glyphs)).save(out / f"rune_{k}{suffix}.png")
    if not kinds or set(kinds) == set(R.KINDS):
        blank(out)


def blank(out):
    """The unmarked tablet: a squared slab with the same grain and bevel as the carved ones, no glyph, a faint chisel guide."""
    R.SHAPES["slab"] = lambda x, y: abs(x) <= 6.2 and abs(y) <= 5.6 and abs(x) + abs(y) <= 10.2
    mask = {(x, y) for y in range(16) for x in range(16) if R.SHAPES["slab"]((x + .5 - 8) / SCALE, (y + .5 - 8) / SCALE)}
    tone, outline, inner = body(mask, "blank")
    img = np.zeros((16, 16, 4), np.uint8)
    for (x, y), t in tone.items():
        img[y, x] = (*ASH[t], 255)
    for x in range(5, 11):  # two chisel ticks, the cut guide of a rune not yet carved
        for y in (8,):
            if (x, y) in inner and x in (5, 6, 9, 10):
                img[y, x] = (*ASH[2], 255)
    Image.fromarray(img).save(out / "blank_rune.png")


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else ITEM
    kinds = [x for x in a if x in R.KINDS] or R.KINDS
    write(kinds, out)
    print(len(kinds) * 4, "rune icons ->", out)
