"""Lamps, raw metal, bone and carved stone (texture round four, 19/12/2026): the blocks round three looked at and left.

    raw_silver_block          rough lumps of ore in six steel tones with a blue shadow and white glints (the old face was a 37 contrast cobble)
    spirit_lamp               a teal lamp: bulbous glass-white cells in a dark frame, emission from the brightest cells
    lantern_fungus            gill stripes: wide horizontal caps one over the other (a shelf fungus), not round lumps
    thornglow_bulb            round bulbs with a dark thorn pixel and a pale tip each, three sizes
    gehenite_block            a bevelled violet plate with a recessed panel and four rivets, sampled body
    vertebra_block(_top)      two staggered discs of bone with a dark neural canal and red cartilage between them; the top is a ring with a canal
    howl_stone_side / _top    the old art's carving (the blue glyph) kept, the stone body resampled in four close greys and a bevel
    glasswillow_leaves        the leaf-cell builder of tex_leaves (strands), translucent, three sparkle frames (animated 16 x 48, mcmeta kept)

Every body is the sampler (tex_paint.paint_fast) around hand placed structure; the brightest tones of a lamp emit.  Seeds are fixed in the recipes.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P
import tex_stone as S

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
hx = P.hexrgb


def paint_lamp(k, pal, tiers=(254, 215, 150)):
    """Emission by tone: the top level at tiers[0], the next at tiers[1], the third at tiers[2]."""
    n = len(pal)
    em = []
    for y in range(16):
        for x in range(16):
            v = int(k[y, x])
            for t, e in zip((n - 1, n - 2, n - 3), tiers):
                if v == t:
                    em.append((x, y, pal[v], e))
                    break
    return em


# ------------------------------------------------------------------------------------------------------------------------ raw silver
def raw_silver(sd=21):
    pts = [(3, 2), (9, 1), (14, 4), (5, 7), (11, 8), (1, 11), (7, 13), (13, 14)]
    k = S.cobble(6, sd, pts, mortar=(0,), base=3.0, jh=.6, jv=.6, temp=1.2, light=1.6, tone_jitter=.9)
    pl = S.pal([42, 86, 120, 150, 186, 232], "#1c2433", "#8794ac", "#f6faff", sat=1.05)
    rgb = P.colour(k, pl)
    for (x, y) in [(3, 3), (9, 2), (5, 8), (11, 9), (8, 14), (14, 13)]:
        rgb[y, x] = hx("#ffffff")
    return rgb


# ------------------------------------------------------------------------------------------------------------------------ lamps
def spirit_lamp(sd=13):
    """Frame of one dark pixel row and column on two sides (lit top and left would wash out), four columns of bulbous cells."""
    pts = [(2, 3), (8, 1), (13, 4), (5, 8), (11, 9), (1, 12), (7, 14), (14, 14), (15, 8)]
    k = S.cobble(6, sd, pts, mortar=(0, 0, 1), base=3.7, jh=.4, jv=.4, temp=1.2, light=1.5, tone_jitter=.5)
    pl = S.pal([48, 96, 144, 186, 222, 250], "#0c2c32", "#58c8c4", "#f8ffff", sat=.95)
    rgb = P.colour(k, pl)
    return rgb, paint_lamp(k, pl, (254, 235, 200))


def lantern_fungus(sd=5):
    """Shelf caps: staggered wide cells (jh high) so they read as brackets stacked on a trunk, a dark under-lip on each."""
    pts = [(3, 1), (12, 1), (7, 5), (0, 5), (13, 6), (3, 9), (10, 10), (6, 13), (14, 14), (1, 14)]
    ids, dist = S.cells(pts)
    k = S.cobble(6, sd, pts, mortar=(0, 0, 1), base=3.8, jh=1.5, jv=.25, temp=1.4, light=1.1, tone_jitter=.6, sides="rd")
    pl = S.pal([44, 88, 128, 166, 204, 240], "#05201e", "#27a090", "#d8fff2", sat=.95)
    rgb = P.colour(k, pl)
    return rgb, paint_lamp(k, pl, (254, 215, 150))


def thornglow_bulb(sd=9):
    pts = [(3, 3), (11, 2), (7, 8), (14, 8), (2, 12), (10, 13)]
    k = S.cobble(6, sd, pts, mortar=(0,), base=3.6, jh=.4, jv=.4, temp=1.2, light=1.5, tone_jitter=.5)
    pl = S.pal([30, 66, 104, 142, 182, 228], "#2a0410", "#c41e3c", "#ffd0c4", sat=1.05)
    rgb = P.colour(k, pl)
    ids, _ = S.cells(pts)
    for i, (px, py) in enumerate(pts):  # one thorn: a dark pixel, a pale tip above it
        rgb[(py + 1) % 16, (px + 1) % 16] = pl[0]
        rgb[py % 16, px % 16] = pl[5]
    return rgb, paint_lamp(k, pl, (254, 215, 150))


# ------------------------------------------------------------------------------------------------------------------------ gehenite
def gehenite(sd=31):
    pl = S.pal([30, 50, 66, 80, 96, 118, 150], "#1c0f24", "#5a3c72", "#c8aee0", sat=1.0)
    n = len(pl)
    tgt = np.full((16, 16), 3.0)
    fx = {}
    for y in range(16):
        for x in range(16):
            b = min(x, y, 15 - x, 15 - y)
            lit = (x <= y)  # upper-left half of the ring
            if b == 0:
                fx[(x, y)] = 1 if (x > 13 or y > 13) else 1
            elif b == 1:
                fx[(x, y)] = 5 if (x < 14 and y < 14 and (x == 1 or y == 1)) else 2
            elif b == 3 or b == 4 and False:
                pass
    # recessed panel: dark top and left rim, lit bottom and right rim (it is cut in)
    for y in range(4, 12):
        for x in range(4, 12):
            if y == 4 or x == 4:
                fx[(x, y)] = 1
            elif y == 11 or x == 11:
                fx[(x, y)] = 4
            else:
                tgt[y, x] = 2.2
    for (x, y) in [(2, 2), (13, 2), (2, 13), (13, 13)]:
        fx[(x, y)] = 6
    k = P.paint_fast(n, 1.5, 1.2, sd, temp=1.15, bias=P.target_bias(tgt, 1.0, n), fixed=fx)
    return P.colour(k, pl)


# ------------------------------------------------------------------------------------------------------------------------ vertebra
BONE = ("#7a6446", "#c6b690", "#fbf4dc")


def vertebra_side(sd=4):
    pl = S.pal([70, 118, 150, 172, 192, 212, 240], *BONE, sat=.9)
    red = S.pal([58, 88, 124, 150], "#3a0c14", "#a43038", "#dc7068", sat=1.0)
    n = len(pl)
    rows = np.zeros((16, 16), int)
    out = np.zeros((16, 16, 3), np.uint8)
    for disc, (y0, off) in enumerate(((0, 0), (8, 5))):
        tgt = np.full((16, 16), 3.4)
        fx = {}
        for t in range(5):  # five bone rows
            for x in range(16):
                tgt[y0 + t, x] = 4.6 if t == 0 else 4.0 if t == 1 else 3.4 if t < 4 else 2.2
        # neural canal: a dark notch with a lit lower lip, different width and place per disc
        w = 3 if disc == 0 else 4
        for x in range(off, off + w):
            fx[(x % 16, y0 + 1)] = 0
            fx[(x % 16, y0 + 2)] = 0 if disc == 0 or x in (off, off + w - 1) else 1
            fx[(x % 16, y0 + 3)] = 5
        for x in range(16):
            fx.setdefault((x, y0 + 5), 1)
        # (the three following rows are cartilage; painted below)
        k = P.paint_fast(n, 1.8, .35, sd + disc * 7, temp=1.4, bias=P.target_bias(tgt, 1.6, n), fixed={q: v for q, v in fx.items() if q[1] < y0 + 5})
        for y in range(y0, y0 + 5):
            for x in range(16):
                out[y, x] = pl[int(k[y, x])]
        for x in range(16):
            out[y0 + 5, x] = pl[1]
        for x in range(16):
            out[y0 + 6, x] = red[2 if (x + disc * 3) % 5 else 3]
            out[y0 + 7, x] = red[0 if (x + disc) % 7 else 1]
    return out


def vertebra_top(sd=6):
    pl = S.pal([70, 118, 150, 172, 192, 212, 240], *BONE, sat=.9)
    k = S.rings(7, sd, spacing=2.3, amp=1.0, rim=.4)
    rgb = P.colour(np.clip(k, 0, 6), pl)
    for (x, y) in [(6, 6), (7, 6), (8, 6), (9, 6), (6, 7), (9, 7), (6, 8), (9, 8), (7, 9), (8, 9)]:
        rgb[y + 0, x] = pl[0] if (x, y) not in ((7, 9), (8, 9)) else pl[5]
    for (x, y) in [(7, 7), (8, 7), (7, 8), (8, 8)]:
        rgb[y, x] = hx("#2a1c12")
    return rgb


# ------------------------------------------------------------------------------------------------------------------------ howl stone
GLYPH = {  # the carving of the round-three art, glyph tone 0 (dark) to 4 (lit), read once from the old faces
    "howl_stone_side": ["................", "................", "............3...", "...........333..", "..........3333..", "..........333...", ".........31.....", "....3...32......",
                        "....33.322......", "....31.111.3....", "....31111131....", ".....322211.....", ".....3211.......", "....311113......", "................", "................"],
    "howl_stone_top": ["................", "................", "................", ".....333333.....", "....33....31....", "...33......11...", "...3........1...", "...3...33...1...",
                       "...3...33...1...", "...3........1...", "...33......11...", "....11....11....", ".....111111.....", "................", "................", "................"],
}


def _carved(name, sd, lums_, keys):
    glyph_rows = GLYPH[name]
    pl = S.pal(lums_, *keys, sat=.9)
    n = len(pl)
    tgt = np.full((16, 16), 2.6)
    fx = {}
    for y in range(16):
        for x in range(16):
            if x == 0 or y == 0:
                fx[(x, y)] = 4 if not (x == 15 or y == 15) else 3
            elif x == 15 or y == 15:
                fx[(x, y)] = 0
    k = P.paint_fast(n, 1.6, .9, sd, temp=1.5, bias=P.target_bias(tgt, 1.0, n), fixed=fx)
    rgb = P.colour(k, pl)
    glyph = [hx("#1d4e82"), hx("#2f6aa8"), hx("#4c96cc"), hx("#8ad4f4"), hx("#e0f8ff")]
    for y in range(16):
        for x in range(16):
            c = glyph_rows[y][x]
            if c != ".":
                rgb[y, x] = glyph[int(c)]
    return rgb


def howl_side(sd=4):
    return _carved("howl_stone_side", sd, [48, 66, 80, 94, 108, 124], ("#222a34", "#56626f", "#a4b0bc"))


def howl_top(sd=7):
    return _carved("howl_stone_top", sd, [48, 66, 80, 94, 108, 124], ("#222a34", "#56626f", "#a4b0bc"))


# ------------------------------------------------------------------------------------------------------------------------ glasswillow
def glasswillow():
    import tex_leaves as L
    L.LEAVES["glasswillow_leaves"] = ("#9cc0ec", "strand", 15, .30)
    L.SO.emit_from_files = lambda n: []
    rgba, _ = L.build("glasswillow_leaves", 17)
    rgba[..., 3] = np.where(rgba[..., 3] > 0, 215, 0)
    frames = []
    spark = [[(3, 2), (11, 6), (6, 11)], [(4, 8), (12, 3), (8, 13)], [(2, 11), (9, 4), (13, 10)]]
    sm = np.zeros((48, 16, 4), np.uint8)
    for f in range(3):
        fr = rgba.copy()
        for (x, y) in spark[f]:
            if fr[y, x, 3]:
                fr[y, x, :3] = (255, 255, 255)
                sm[f * 16 + y, x] = (120, 10, 0, 110)
            else:  # a spark that falls on a hole moves one pixel to the nearest leaf
                for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    xx, yy = (x + dx) % 16, (y + dy) % 16
                    if fr[yy, xx, 3]:
                        fr[yy, xx, :3] = (255, 255, 255)
                        sm[f * 16 + yy, xx] = (120, 10, 0, 110)
                        break
        frames.append(fr)
    Image.fromarray(sm).save(BLOCK / "glasswillow_leaves_s.png")
    return np.concatenate(frames, 0), None


SPECS = {
    "raw_silver_block": raw_silver, "spirit_lamp": spirit_lamp, "lantern_fungus": lantern_fungus, "thornglow_bulb": thornglow_bulb,
    "gehenite_block": gehenite, "vertebra_block": vertebra_side, "vertebra_block_top": vertebra_top,
    "howl_stone_side": howl_side, "howl_stone_top": howl_top, "glasswillow_leaves": glasswillow,
}
