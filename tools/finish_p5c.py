"""Block pass 5, part 3: soils, woods and metals (see finish_p5.py for the method).

Metals are the point of this file. The court metals of the thirteen factions and the decor metals were one vertical fluting (or one
diagonal hatching) in thirteen colours; that is a recolour. Each now has its own *construction*: plated and riveted, hammered, scaled,
pitted, patinated, rimed, inlaid, scored, strapped, as listed in COURT. The colour only follows the faction.
"""
import numpy as np

from finish_lib import S, hexrgb, meander, ramp, rng_for, to_u8
from finish_p5 import EMBER, R, bark5, bricks5, dark_cells, ember_px, ember_spots, farthest, planks5, tidy
from finish_p5b import cobbles, mottle, rstep, stones

SPECS = {}


def reg(name, fn):  # noqa: F811 (this module registers into its own table)
    SPECS[name] = fn


# ------------------------------------------------------------------------------------------------------------------ soils
def sod_side(name, cap, soil, cap_rows=(4, 3, 5, 3, 4, 2, 4, 3, 5, 3, 4, 3, 4, 2, 3, 4), step=6.0):
    """Turf side: a cap whose lower edge drips to a different depth in every column (unequal, runs of 1 to 3), over mottled soil."""
    rng = rng_for(name)
    capp = rstep(cap, step)
    soilp = rstep(soil, step)
    ground = mottle(name + "_g", soil, step, n_stones=2)
    img = np.array(ground, float)
    depth = np.array(cap_rows)
    depth = np.convolve(np.r_[depth[-1], depth, depth[0]], [1, 2, 1], "valid") / 4.0
    depth = np.round(depth).astype(int)
    for x in range(S):
        for y in range(depth[x]):
            v = 3
            if y == 0:
                v = 4
            elif y == depth[x] - 1:
                v = 2
            img[y, x] = capp[v + (1 if x % 5 == 0 else 0) - (1 if x % 7 == 3 and 0 < y < depth[x] - 1 else 0)]
    return to_u8(img)


# glow variants return (img, emit)
reg("silver_loam", lambda: mottle("silver_loam", "#5a6274", 6.0, n_stones=3))
reg("char_loam", lambda: mottle("char_loam", "#34302e", 9.0, n_stones=3, embers=EMBER, ember_n=1))
reg("blood_mud", lambda: mottle("blood_mud", "#5a1c1e", 5.5, sizes=((0.4, 1.0, 1.0), (0.6, 1.8, 1.5)), n_stones=3, warm=0.3))
reg("gore_ash", lambda: mottle("gore_ash", "#4a4646", 5.0, n_stones=3, stone_dark=-1))
reg("gore_blood", lambda: mottle("gore_blood", "#8c121e", 4.5, sizes=((0.4, 1.0, 1.0), (0.6, 1.5, 2.2)), n_stones=2, warm=0.3))
reg("pale_loam", lambda: mottle("pale_loam", "#7b7468", 6.0, n_stones=4))
reg("cinder_sod", lambda: mottle("cinder_sod", "#4a3a34", 10.0, n_stones=3, embers=EMBER, ember_n=1))
reg("ember_gravel", lambda: mottle("ember_gravel", "#2e2826", 10.0, n_stones=6, size=(3, 5), embers=EMBER, ember_n=2))
reg("pale_sod_side", lambda: sod_side("pale_sod_side", "#aaaabc", "#645e56"))


# ------------------------------------------------------------------------------------------------------------------ woods
def with_embers(name, img, n=2, length=4):
    rng = rng_for(name, "emb")
    img = np.array(img, float)
    emit = ember_px(img, ember_spots(rng, dark_cells(img), min(n, 2)), EMBER)
    return to_u8(img), emit


def log_side(name, base, widths, step=6.0, embers=0, **kw):
    pal = rstep(base, step)
    rng = rng_for(name)
    from finish_p5 import bark5 as _b5  # noqa: F401
    # bark5 builds on the percentage ramp; here the additive ramp is used so dark barks stay readable
    L = np.zeros((S, S), int)
    x = int(rng.integers(S))
    cols = []
    prev = None
    for w in widths:
        t = int(rng.choice([-1, 0, 1, 2], p=[0.25, 0.35, 0.28, 0.12]))
        if t == prev:
            t = (t + 2) % 4 - 1
        prev = t
        cols.append((x, w, t))
        x += w
    for (x0, w, t) in cols:
        for i in range(w):
            for y in range(S):
                v = 3 + t
                if i == 0 and w >= 3:
                    v += 1
                if i == w - 1 and w >= 2:
                    v = 3 + t - 2
                L[y, (x0 + i) % S] = int(np.clip(v, 0, 6))
    for _ in range(4):  # a ridge breaks for 3 to 6 rows
        c = cols[int(rng.integers(len(cols)))]
        y0 = int(rng.integers(0, S))
        for y in range(y0, y0 + int(rng.integers(3, 7))):
            for i in range(max(1, c[1] - 1)):
                xx = (c[0] + i) % S
                L[y % S, xx] = int(np.clip(L[y % S, xx] + (-1 if c[2] > 0 else 1), 0, 6))
    L = tidy(L, np.ones((S, S), bool))
    img = pal[np.clip(L, 0, 6)]
    return with_embers(name, img, embers) if embers else to_u8(img)


reg("cinderwood_log", lambda: log_side("cinderwood_log", "#3a3036", (3, 2, 4, 2, 3, 2), 10.0, embers=2))
reg("glasswillow_log", lambda: log_side("glasswillow_log", "#778390", (2, 3, 2, 4, 3, 2), 5.0))
reg("rimewood_planks", lambda: to_u8(planks5("rimewood_planks", "#6f7a87", (4, 4, 4, 4), (3, 11, 6, 13), grain=4, k=0.07)))
reg("dunecypress_planks", lambda: to_u8(planks5("dunecypress_planks", "#b28a46", (5, 3, 4, 4), (9, 2, 12, 5), grain=4, k=0.07, warm=0.6)))
reg("decor_oak_boards", lambda: to_u8(planks5("decor_oak_boards", "#7b4d29", (3, 5, 4, 4), (4, 10, 1, 8), grain=3, k=0.075)))
reg("decor_mahogany_boards", lambda: to_u8(planks5("decor_mahogany_boards", "#5a2a1e", (4, 3, 5, 4), (12, 5, 9, 2), grain=3, k=0.09)))
reg("dining_table_top", lambda: to_u8(planks5("dining_table_top", "#6a3322", (5, 5, 6), (7, 13, 3), grain=3, k=0.08, knots=1)))
reg("velvet_throne_dais", lambda: to_u8(planks5("velvet_throne_dais", "#5a2c1e", (6, 5, 5), (11, 4, 8), grain=3, k=0.08)))


def vplanks(name, base, widths, joints, k=0.075, warm=0.0):
    """Vertical boards (the court wood): planks5 turned on its side, boards of unequal width."""
    img = planks5(name, base, widths, joints, grain=3, k=k, warm=warm)
    return to_u8(np.rot90(img, 1).copy())


reg("bjorn_court_wood", lambda: vplanks("bjorn_court_wood", "#5a361d", (4, 3, 5, 4), (5, 12, 2, 9)))


# ------------------------------------------------------------------------------------------------------------------ metal tools
def metal(name, base, courses, step=7.0, mortar_gap=22.0, dark=1, chips=0, rivets=(), brush=0, k=None, warm=0.0, bevel=1):
    """Plates (bricks5 with big bricks and a narrow tone gap), then rivets (x, y), then `brush` long streaks."""
    b = hexrgb(base) if isinstance(base, str) else np.asarray(base, float)
    kk = k if k is not None else max(0.04, step / max(float(b @ [0.299, 0.587, 0.114]), 14.0))
    mortar = b * 0.62
    img = bricks5(name, base, mortar, courses, dark=dark, chips=chips, k=kk, mortar_gap=mortar_gap, warm=warm, bevel=bevel)
    img = np.array(img[0] if isinstance(img, tuple) else img, float)
    pal = R(b, kk, warm=warm)
    rng = rng_for(name, "m")
    for (x, y) in rivets:
        img[y % S, x % S] = pal[5]
        img[(y + 1) % S, (x + 1) % S] = pal[1]
    for _ in range(brush):
        y, x0 = int(rng.integers(S)), int(rng.integers(S))
        for i in range(int(rng.integers(5, 9))):
            c = img[y, (x0 + i) % S]
            img[y, (x0 + i) % S] = c * (1.07 if _ % 2 else 0.93)
    return img


def hammered(name, base, step=7.0, dimples=6, warm=0.0, border=True):
    """Beaten sheet: broad mottle, round dimples (dark upper left rim, lit lower right) far apart, a bevelled border."""
    rng = rng_for(name)
    pal = rstep(base, step, warm)
    L = np.full((S, S), 3, int)
    from finish_lib import fnoise, levels
    u = fnoise(rng, 2.6, 2.6)
    L = levels(u, (0.2, 0.3, 0.3, 0.2)) + 2
    L = tidy(L, np.ones((S, S), bool))
    pts = [(int(rng.integers(1, 15)), int(rng.integers(1, 15))) for _ in range(120)]
    for j in farthest(rng, pts, dimples):
        x, y = pts[j]
        for (dx, dy, v) in ((0, 0, -2), (1, 0, -1), (0, 1, -1), (1, 1, 1), (2, 1, 2), (1, 2, 2), (2, 2, 1)):
            L[(y + dy) % S, (x + dx) % S] = int(np.clip(L[(y + dy) % S, (x + dx) % S] + v, 0, 6))
    img = pal[np.clip(L, 0, 6)]
    if border:
        for i in range(S):
            img[0, i], img[i, 0] = pal[5], pal[5]
            img[S - 1, i], img[i, S - 1] = pal[0], pal[0]
            img[1, i] = pal[4] if i not in (0, S - 1) else img[1, i]
            img[i, 1] = pal[4] if i not in (0, S - 1) else img[i, 1]
    return to_u8(img)


def scales(name, base, step=7.0, rows=(5, 5, 6), widths=(6, 6, 4), off=(0, 3, 1)):
    """Overlapping scales: rows of rounded plates, each its own tone, a lit rim at the top, a shadow under the lower curve."""
    rng = rng_for(name)
    pal = rstep(base, step)
    L = np.zeros((S, S), int)
    y = 0
    prev = {}
    for r, h in enumerate(rows):
        # widths for this row: unequal, summing to 16
        ws = [6, 5, 5] if r % 2 == 0 else [5, 6, 5]
        x = off[r % len(off)]
        for w in ws:
            t = int(rng.choice([1, 2, 3, 3, 4]))
            while prev.get((r - 1, x % S)) == t:
                t = int(rng.choice([1, 2, 3, 3, 4]))
            prev[(r, x % S)] = t
            for j in range(h):
                for i in range(w):
                    drop = int(round(((abs(i - (w - 1) / 2) / (w / 2)) ** 2) * (h - 2)))
                    if j >= h - drop:
                        continue
                    v = t + (1 if j == 0 else 0) - (1 if j == h - drop - 1 and j > 0 else 0)
                    L[(y + j) % S, (x + i) % S] = int(np.clip(v, 0, 6))
            x += w
        y += h
    L = tidy(L, np.ones((S, S), bool))
    img = pal[np.clip(L, 0, 6)]
    return to_u8(img)


def paint_pts(img, pts, col):
    img = np.array(img, float)
    for (x, y) in pts:
        img[y % S, x % S] = col
    return img


# ------------------------------------------------------------------------------------------------------------------ court metals: one construction each
def court(f):
    n = f + "_court_metal"
    if f == "arcanum":  # brass plates with an engraved ring and four studs
        img = metal(n, "#8a7436", [(8, [2]), (8, [9])], 6.0, rivets=[(4, 2), (13, 2), (8, 10)])
        pal = rstep("#8a7436", 6.0)
        ring = [(6, 4), (7, 3), (8, 3), (9, 4), (10, 5), (10, 6), (9, 7), (8, 8), (7, 8), (6, 7), (5, 6), (5, 5)]
        return to_u8(paint_pts(img, [(x, y + 1) for x, y in ring], pal[0]))
    if f == "bjorn":  # wrought-iron straps nailed over dark wood
        img = vplanks(n + "_w", "#4a3a2c", (5, 5, 6), (4, 11, 7), k=0.09)
        img = np.array(img, float)
        pal = rstep("#6a6660", 6.0)
        for x0, w in ((3, 3), (11, 3)):
            for y in range(S):
                for i in range(w):
                    img[y, (x0 + i) % S] = pal[4 if i == 0 else (2 if i == w - 1 else 3)]
            for y in (2, 7, 12):
                img[y, x0 + 1] = pal[5]
        return to_u8(img)
    if f == "bloodmaw":  # rust-red riveted plate with blood runs
        img = metal(n, "#7a5a4e", [(5, [0, 8]), (6, [4, 12]), (5, [1, 9])], 6.0, rivets=[(3, 1), (11, 6), (5, 12)])
        pal = rstep("#5a1018", 6.0)
        runs = [(2, 6, 4), (9, 1, 6), (13, 8, 5)]
        img = np.array(img, float)
        for (x, y0, ln) in runs:
            for i in range(ln):
                img[(y0 + i) % S, x] = pal[2 if i < ln - 1 else 4]
        return to_u8(img)
    if f == "dawn":  # beaten gold sheet
        return hammered(n, "#d3a843", 8.0, 7, warm=0.8)
    if f == "draugr":  # grey iron with patches of verdigris
        img = mottle(n, "#6a7068", 6.0, n_stones=2, stone_dark=-1)
        L2 = np.array(img, float)
        pal = rstep("#4f7a64", 6.0)
        rng = rng_for(n, "pat")
        pts = [(int(rng.integers(S)), int(rng.integers(S))) for _ in range(80)]
        for j in farthest(rng, pts, 3):
            from finish_p5b import blob_cells
            for (dy, dx) in blob_cells(rng, 6):
                L2[(pts[j][1] + dy) % S, (pts[j][0] + dx) % S] = pal[3 if (dy + dx) % 2 == 0 else 2]
        return to_u8(L2)
    if f == "frost":  # rimed steel: plates with a crust of rime along the top edge of each
        img = np.array(metal(n, "#9fb0c0", [(8, [0]), (8, [6])], 7.0, rivets=[(3, 3), (10, 11)], brush=2), float)
        pal = rstep("#e6f0f8", 5.0)
        for y0 in (0, 8):
            depth = [2, 1, 3, 1, 2, 2, 1, 3, 2, 1, 1, 2, 3, 1, 2, 1]
            for x in range(S):
                for d in range(depth[x] if y0 == 0 else depth[(x + 5) % S]):
                    img[(y0 + d) % S, x] = pal[5 if d == 0 else 3]
        return to_u8(img)
    if f == "gunwarden":  # gun-metal plate, a diagonal strap and bolts
        img = np.array(metal(n, "#6a6e76", [(6, [3]), (10, [9])], 7.0, rivets=[(2, 2), (12, 2), (6, 9), (13, 13)], brush=2), float)
        pal = rstep("#3a3c42", 6.0)
        for i in range(16):
            img[i, (i + 3) % S] = pal[2]
            img[i, (i + 4) % S] = pal[4] if i % 5 else pal[5]
        return to_u8(img)
    if f == "lilin":  # lacquered scales
        return scales(n, "#6b5a9a", 7.0)
    if f == "moonhowl":  # silver fluting of unequal ribs with one carved crescent
        img = np.array(log_side(n + "_f", "#aeb1c4", (2, 3, 4, 2, 3, 2), 8.0), float)
        pal = rstep("#aeb1c4", 8.0)
        cres = [(7, 4), (6, 5), (6, 6), (6, 7), (7, 8), (8, 8), (8, 4)]
        for (x, y) in [(7, 4), (6, 5), (6, 6), (6, 7), (7, 8)]:
            img[y, x] = pal[0]
        img[5, 7] = pal[5]
        return to_u8(img)
    if f == "nightblade":  # blue-black plates scored by two blade cuts
        img = np.array(metal(n, "#3a3c52", [(7, [5]), (9, [11])], 8.0, rivets=[(2, 2), (9, 1)]), float)
        pal = rstep("#5a6288", 8.0)
        for i in range(8):
            img[2 + i, 3 + i] = pal[1]
            img[2 + i, 4 + i] = pal[3]
        for i in range(6):
            img[8 + i, 11 - i // 2 + (i > 3)] = pal[2]
        return to_u8(img)
    if f == "strigoi":  # pitted rust
        base = mottle(n, "#8a5a38", 7.0, n_stones=4, size=(2, 4), warm=0.3)
        return base
    if f == "thornhide":  # bronze plate with a vine climbing it
        img = np.array(metal(n, "#7c6a3a", [(8, [4]), (8, [11])], 6.0, rivets=[(2, 3), (11, 12)]), float)
        pal = rstep("#4f6a34", 6.0)
        rng = rng_for(n, "vine")
        for (px, py) in meander(rng, (1, 14), 22, (1, -1) if False else (0, -1), 0.5):
            img[py, px] = pal[3]
            img[py, (px + 1) % S] = pal[1] if rng.random() < 0.3 else img[py, (px + 1) % S]
        return to_u8(img)
    if f == "vesper":  # gilt brass with a single lozenge inlay
        img = np.array(metal(n, "#a07e3c", [(8, [3]), (8, [10])], 7.0, rivets=[(1, 1), (14, 8)], brush=2), float)
        pal = rstep("#7a4a2c", 7.0)
        for (x, y) in [(8, 3), (7, 4), (9, 4), (6, 5), (10, 5), (7, 6), (9, 6), (8, 7)]:
            img[y, x] = pal[2]
        for (x, y) in [(8, 4), (8, 5), (7, 5), (9, 5), (8, 6)]:
            img[y, x] = pal[4]
        return to_u8(img)
    raise KeyError(f)


for _f in "arcanum bjorn bloodmaw dawn draugr frost gunwarden lilin moonhowl nightblade strigoi thornhide vesper".split():
    reg(f"{_f}_court_metal", (lambda f=_f: court(f)))

# ------------------------------------------------------------------------------------------------------------------ decor metals
reg("decor_silver", lambda: to_u8(metal("decor_silver", "#8f9cb1", [(8, [2]), (8, [9])], 9.0, rivets=[(4, 2), (13, 10)], brush=3)))
reg("decor_gold", lambda: hammered("decor_gold", "#dd9d2a", 9.0, 6, warm=0.8))
reg("decor_steel", lambda: to_u8(metal("decor_steel", "#557394", [(5, [4]), (6, [10]), (5, [1])], 8.0, rivets=[(2, 1), (13, 1), (6, 12)])))
reg("decor_ash", lambda: cobbles("decor_ash", "#5f5760", 7.0, n=7, gap=3.2, spread=(2, 3, 3, 4)))
reg("decor_teal", lambda: mottle("decor_teal", "#1f6f70", 7.0, n_stones=3, size=(4, 7), warm=-0.5))
reg("decor_violet", lambda: to_u8(metal("decor_violet", "#5e2f8c", [(7, [4]), (9, [11])], 9.0, rivets=[(2, 1), (13, 10)], brush=0)))
reg("decor_brass", lambda: log_side("decor_brass", "#b6842a", (2, 3, 2, 4, 3, 2), 9.0))
reg("salon_copper", lambda: hammered("salon_copper", "#b05a2a", 9.0, 7, warm=0.5))
reg("crypt_gold", lambda: to_u8(metal("crypt_gold", "#e8b83c", [(7, [0, 9]), (9, [4])], 9.0, rivets=[(3, 3), (12, 10)], warm=0.8)))


# ------------------------------------------------------------------------------------------------------------------ shingles, marble, sandstone, organs
def shingle5(name, body, mortar, courses, **kw):
    return bricks5(name, body, mortar, courses, dark=2, chips=1, k=kw.pop("k", 0.09), mortar_gap=kw.pop("gap", 30.0), **kw)


reg("draugr_shingle", lambda: shingle5("draugr_shingle", "#5c564c", "#25221d", [(5, [0, 9]), (6, [4, 12]), (5, [2, 10])], k=0.12))
reg("draugr_shingle_top", lambda: shingle5("draugr_shingle_top", "#5c564c", "#25221d", [(8, [0, 10]), (8, [5])], k=0.12))
reg("draugr_shingle_butt", lambda: shingle5("draugr_shingle_butt", "#5c564c", "#25221d", [(4, [0, 8]), (6, [3, 11]), (6, [6])], k=0.12))
reg("bloodmaw_shingle_top", lambda: shingle5("bloodmaw_shingle_top", "#a05632", "#42200f", [(5, [0, 6, 12]), (6, [3, 9]), (5, [1, 8, 13])]))
reg("bjorn_shingle_top", lambda: shingle5("bjorn_shingle_top", "#7e4e2c", "#331e10", [(6, [2, 8, 13]), (5, [0, 6, 11]), (5, [4, 10])]))
reg("decor_marble", lambda: to_u8(metal("decor_marble", "#cdc7b8", [(8, [3]), (8, [11])], 7.0, mortar_gap=24.0, dark=1, warm=0.5)))
reg("dunesandstone", lambda: mottle("dunesandstone", "#c49a4a", 8.0, sizes=((0.35, 1.0, 1.0), (0.65, 2.6, 0.8)), n_stones=2, warm=0.6))
reg("flesh_block", lambda: mottle("flesh_block", "#9a2636", 9.0, n_stones=5, size=(4, 7), warm=0.3))
reg("sinew_block", lambda: mottle("sinew_block", "#961e2c", 8.0, sizes=((0.3, 1.0, 1.0), (0.7, 0.8, 2.4)), n_stones=2, size=(3, 5), warm=0.3))
