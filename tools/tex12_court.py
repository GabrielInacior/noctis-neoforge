"""Round twelve, court inlays (19/12/2026): the 13 *_court_inlay mosaic tiles, the 3 weak *_court_metal faces and bjorn_court_wood.

The round nine inlays were one frame (edge line, bevel ring, background ring) around a faction motif, laid on a two-tone diamond lattice.  The lattice
read as a checkerboard next to vanilla's glazed terracotta, and every motif was filled with flat tones.  Round twelve keeps the shared frame (the
twelve floors are one set) and draws the tile the way vanilla draws a bevelled tile:

  * a 1 px dark edge, a 2-tone bevel ring (lit top and left, shaded bottom and right), a calm recessed field of ONE tone with an inner shadow under
    the lit frame and a faint lit row under the unlit frame: no lattice, no speckle;
  * the motif is drawn as a MASK (hand-drawn ASCII, 12 by 12) and shaded by one rule: a body pixel whose upper or left neighbour is field is lit, whose
    lower or right neighbour is field is dark, otherwise mid; thin strokes go lit-to-dark along the diagonal; every motif casts a 1 px shadow to the
    lower right, so it stands proud of the field like the glaze lines of a glazed terracotta;
  * mask letters: x body, y second material, j jewel (lit top-left, dark bottom-right), c carved cut (dark, with a lit lip below);

each society has its own motif.  Bjornheim's tile is a plank floor with a rope braid, drawn separately.

    python tools/tex12_court.py [--out DIR] [name ...]

Run it after court.py, salon.py, tex9_inlays.py, finish_lamps.py and density.py (it overwrites their output for these names).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex12_kit as K

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def hx(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def mix(a, b, t):
    return np.clip(a * (1 - t) + b * t, 0, 255)


# per society: field, frame (edge, dark, light), body ramp (d m l h), second ramp (d m l h), jewel
SOC = {}


def soc(name, field, edge, fd, fl, body, second, jewel, **kw):
    SOC[name] = dict(field=hx(field), edge=hx(edge), fd=hx(fd), fl=hx(fl), body=[hx(c) for c in body],
                     second=[hx(c) for c in second] if second else None, jewel=hx(jewel), **kw)


MASKS = {}


def mask(name, rows):
    assert len(rows) == 12 and all(len(r) == 12 for r in rows), name
    MASKS[name] = rows


def fmask(name, fn):
    """A mask from a function of the pixel centre (u, v) relative to the middle of the 12 by 12 grid; returns a letter or None."""
    rows = []
    for y in range(12):
        rows.append("".join(fn(x + .5 - 6, y + .5 - 6) or "." for x in range(12)))
    mask(name, rows)


def shade_motif(t, rows, S):
    """Paint the mask `rows` (12 x 12 at 2,2) onto the 16 x 16 tile t using the society S."""
    M = {}
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != ".":
                M[(x + 2, y + 2)] = ch
    solid = "xyj"
    for (x, y), ch in M.items():
        def ex(dx, dy):
            return M.get((x + dx, y + dy), ".") not in solid
        up, lf, dn, rt = ex(0, -1), ex(-1, 0), ex(0, 1), ex(1, 0)
        if ch in "xy":
            d, m, l, h = S["body"] if ch == "x" else (S["second"] or S["body"])
            if (up or lf) and (dn or rt):        # a thin stroke: lit to dark along the diagonal
                s = x + y
                t[y, x] = l if s < 12 else m if s < 15 else d
            elif up and lf:
                t[y, x] = h
            elif up or lf:
                t[y, x] = l
            elif dn or rt:
                t[y, x] = d
            else:
                t[y, x] = m
        elif ch == "j":
            j = S["jewel"]
            lo = j * .5
            hi = mix(j, np.array([255, 255, 255.]), .65)
            if up and lf:
                t[y, x] = hi
            elif dn and rt:
                t[y, x] = lo
            elif up or lf:
                t[y, x] = mix(j, hi, .5)
            elif dn or rt:
                t[y, x] = mix(j, lo, .5)
            else:
                t[y, x] = j
    # cuts: dark with a lit lip below and right
    for (x, y), ch in M.items():
        if ch == "c":
            t[y, x] = S["fieldd"] * .55
    # the shadow of the relief on the field (lower right), then the lit lip of the cuts
    for (x, y), ch in list(M.items()):
        if ch in "xyj":
            p = (x + 1, y + 1)              # a drop shadow: the whole motif copied one pixel to the lower right
            if p not in M and 2 <= p[0] <= 13 and 2 <= p[1] <= 13:
                t[p[1], p[0]] = S["fieldd"] * .8
        if ch == "c":
            for dx, dy in ((1, 0), (0, 1)):
                p = (x + dx, y + dy)
                if p not in M and 2 <= p[0] <= 13 and 2 <= p[1] <= 13:
                    t[p[1], p[0]] = S["fieldl"]


def frame(S):
    t = np.zeros((16, 16, 3))
    f = S["field"]
    S["fieldd"] = f * .74
    S["fieldl"] = mix(f, np.array([255, 255, 255.]), .16)
    for y in range(16):
        for x in range(16):
            ring = min(x, y, 15 - x, 15 - y)
            if ring == 0:
                c = S["edge"]
            elif ring == 1:
                if x == 1 and y == 1:
                    c = mix(S["fl"], np.array([255, 255, 255.]), .35)
                elif (y == 1 and x < 14) or (x == 1 and y < 14):
                    c = S["fl"]
                elif (x == 14 and y == 1) or (y == 14 and x == 1):
                    c = mix(S["fl"], S["fd"], .5)
                else:
                    c = S["fd"]
            elif ring == 2:
                c = S["fieldd"] if (y == 2 and x < 14) or (x == 2 and y < 14) else S["fieldl"] if (y == 13 and x > 2) or (x == 13 and y > 2) else f
            else:
                c = f
            t[y, x] = c
    return t


def tile(name):
    S = SOC[name]
    t = frame(S)
    shade_motif(t, MASKS[name], S)
    return t


def png(t):
    return Image.fromarray(np.clip(np.rint(t), 0, 255).astype(np.uint8), "RGB").convert("RGBA")


# ---- societies ---------------------------------------------------------------------------------------------------------------------------
# colours follow the round nine tiles (the faction's own metal and jewel), the field is one calm tone.
soc("vesper", "#2a1424", "#0a0508", "#4a2c3a", "#b0884a", ["#6a4a24", "#a87830", "#d8a24a", "#f2cf7a"], None, "#ff3048")
soc("strigoi", "#2c2c30", "#0c0c0e", "#46464a", "#9a9a8c", ["#6e6c5a", "#a29c84", "#cfc8aa", "#ece4c4"], None, "#9cff5a")
soc("thornhide", "#2e2418", "#100b07", "#4a3a22", "#9a7c46", ["#4a6a28", "#6e9a36", "#98c84c", "#c4ee78"], ["#6a9a38", "#9ccc58", "#c8ee88", "#eeffc0"], "#ff4a3a")
soc("dawn", "#6c6862", "#2e2a26", "#8a7448", "#e6d2a0", ["#a8741e", "#d49a30", "#f2c85a", "#fff0a0"], ["#8a8478", "#b4ae9e", "#d8d2c0", "#f2ecdc"], "#ffe27a")
soc("frost", "#1c2638", "#0a0e1a", "#3a4a64", "#a8bcd2", ["#5a7090", "#8aa4c0", "#c0d6ea", "#f0faff"], ["#3a5a8a", "#5a8ac0", "#8ac4ec", "#c8f0ff"], "#7fe0ff")
soc("gunwarden", "#2a1e1c", "#100a0a", "#4a3c34", "#a09074", ["#8a4a20", "#c0702c", "#e8a050", "#ffd08a"], ["#4a4036", "#706452", "#a29678", "#d2c8a8"], "#ffc040")
soc("lilin", "#160f28", "#08040f", "#34305a", "#8e92bc", ["#4a4670", "#7472a0", "#a8acd2", "#dde4f8"], None, "#b878ff")
soc("moonhowl", "#222640", "#0c0e1c", "#3c4264", "#9ea2c4", ["#9a9ec4", "#c8cce4", "#eceefa", "#ffffff"], ["#1a1e3a", "#2a3056", "#3c4470", "#5a6498"], "#bcd0ff")
soc("nightblade", "#120e1c", "#06040c", "#3a1822", "#c04050", ["#6a1020", "#a41830", "#d0304c", "#ff6a80"], ["#4a4a66", "#767a9a", "#a8aec8", "#e4e8f8"], "#7a6cff")
soc("draugr", "#14121c", "#06050a", "#2c2c38", "#7c8090", ["#4a4c5a", "#7c808e", "#a8aebc", "#dce2f0"], ["#22242e", "#34384a", "#4a5068", "#666e8a"], "#ff7a3a")
soc("bloodmaw", "#1c1212", "#0a0606", "#3c2a22", "#9a7c62", ["#7a644c", "#a89478", "#d2c0a0", "#f0e4c8"], None, "#d8281c")
soc("arcanum", "#625c52", "#2a261f", "#8a6a2c", "#e0c47c", ["#8a6020", "#b88a30", "#dcb458", "#fae8a8"], ["#4a4036", "#74685a", "#a09484", "#d0c6b4"], "#4affe8")

# ---- motifs (12 x 12) -------------------------------------------------------------------------------------------------------------------
import math


def pol(u, v):
    return math.hypot(u, v), math.atan2(v, u)


def near(a, targets, tol):
    return any(abs((a - t + math.pi) % (2 * math.pi) - math.pi) < tol for t in targets)


CARD = [0, math.pi / 2, math.pi, -math.pi / 2]
DIAG = [math.pi / 4, 3 * math.pi / 4, -math.pi / 4, -3 * math.pi / 4]

mask("vesper", [
    ".....xx.....",
    "....xxxx....",
    "....xxxx....",
    "...xxxxxx...",
    "..xxxxxxxx..",
    "..xxxxxxxx..",
    ".xxxxjjxxxx.",
    ".xxxxjjxxxx.",
    ".xxxxxxxxxx.",
    "..xxxxxxxx..",
    "...xxxxxx...",
    "............",
])
mask("strigoi", [
    "............",
    "....x..x....",
    ".x..xxxx..x.",
    ".xx.xxxx.xx.",
    ".xxxjxxjxxx.",
    ".xxxxxxxxxx.",
    ".xxxxxxxxxx.",
    ".xx.xxxx.xx.",
    ".x...xx...x.",
    "............",
    "............",
    "............",
])


def thornhide(u, v):
    r, a = pol(u, v)
    if r < 1.2:
        return "j"
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        t = (u * sx + v * sy) / math.sqrt(2)
        p = (u * sx - v * sy) / math.sqrt(2)
        if 1.1 <= t <= 6.4:
            w = 1.7 * math.sin(math.pi * (t - 1.1) / 5.3) + .25
            if abs(p) < .45 and 2.0 < t < 5.0:
                return "y"
            if abs(p) < w:
                return "x"
    return None


fmask("thornhide", thornhide)
mask("dawn", [
    "............",
    ".....xx.....",
    ".x...xx...x.",
    "..x.xxxx.x..",
    "...xxxxxx...",
    ".xxxxjjxxxx.",
    ".xxxxjjxxxx.",
    "...xxxxxx...",
    "..x.xxxx.x..",
    ".x...xx...x.",
    ".....xx.....",
    "............",
])
mask("frost", [
    "............",
    ".....xx.....",
    "....xxxx....",
    "..x..xx..x..",
    "...x.xx.x...",
    ".xxxxjjxxxx.",
    ".xxxxjjxxxx.",
    "...x.xx.x...",
    "..x..xx..x..",
    "....xxxx....",
    ".....xx.....",
    "............",
])


def gunwarden(u, v):
    r, a = pol(u, v)
    if r < 1.6:
        return "j"
    if r < 2.7:
        return "c"
    if r < 4.3:
        return "x"
    if r < 5.7 and near(a, CARD + DIAG, .27):
        return "x"
    return None


fmask("gunwarden", gunwarden)


def lilin(u, v):
    if math.hypot(u + .9, v) < 5.2 and math.hypot(u - 1.4, v + .2) >= 4.3:
        return "x"
    return None


fmask("lilin", lilin)
LILIN_STAR = [(9, 3), (9, 4), (7, 5), (8, 5), (9, 5), (10, 5), (11, 5), (9, 6), (9, 7)]
for (sx, sy) in LILIN_STAR:
    r = MASKS["lilin"][sy - 0]
    MASKS["lilin"][sy] = r[:sx] + "j" + r[sx + 1:]


def moonhowl(u, v):
    """A night-blue moon disc with a silver wolf paw print on it (four toes and a pad): the wolf is only heard here, never seen."""
    r, a = pol(u, v)
    if r > 5.5:
        return None
    return "y"


fmask("moonhowl", moonhowl)
PAW = [
    "............",
    "............",
    "...cc..cc...",
    "...cc..cc...",
    ".cc......cc.",
    ".cc......cc.",
    "............",
    "....cccc....",
    "...cccccc...",
    "...cccccc...",
    "....cccc....",
    "............",
]
for y, row in enumerate(PAW):
    r = list(MASKS["moonhowl"][y])
    for x, ch in enumerate(row):
        if ch != ".":
            r[x] = "x"
    MASKS["moonhowl"][y] = "".join(r)


def nightblade(u, v):
    """Two daggers crossed, points up: steel blades crossing high, crimson guards and grips below, a violet stone in each pommel."""
    best = None
    for s in (1, -1):
        t = (u * s + v) / math.sqrt(2)          # along the dagger, the point at negative t
        p = (u * s - v) / math.sqrt(2)
        if -5.8 <= t < 2.5 and abs(p) < .3 + .62 * (t + 5.8) / 8.3:
            best = "y"
        elif 2.5 <= t < 3.5 and abs(p) < 2.1:
            best = "x"
        elif 3.5 <= t < 5.0 and abs(p) < .6:
            best = "x"
        elif 5.0 <= t < 6.0 and abs(p) < .95:
            best = "j"
    return best


fmask("nightblade", nightblade)


def draugr(u, v):
    """A round shield: iron rim, dark boards with two joints, an iron boss with an ember."""
    r, a = pol(u, v)
    if r > 5.7:
        return None
    if r < 1.5:
        return "j"
    if r < 2.7:
        return "x"
    if r >= 4.4:
        return "x"
    if 2.2 <= abs(u) < 2.9:
        return "c"
    return "y"


fmask("draugr", draugr)


def bloodmaw(u, v):
    """Three claw slashes from the upper left to the lower right, each tapering at both ends; blood runs from the middle one."""
    s = (u + v) / math.sqrt(2)
    p = (u - v) / math.sqrt(2)
    for k, off in enumerate((-3.4, 0.0, 3.4)):
        q = p - off
        L = 6.2 - abs(off) * .35
        if abs(s) < L:
            w = .1 + .85 * math.cos(math.pi / 2 * s / L)
            if abs(q) < w:
                return "x"
    for dx, dy in ((4.5, 3.9), (1.2, 4.6), (-2.1, 5.1)):
        if abs(u - dx) < .6 and abs(v - dy) < .6:
            return "j"
    return None


fmask("bloodmaw", bloodmaw)
mask("arcanum", [
    # an octagram drawn in line (a square over a diamond) around a rune stone: the light, thin counterpart of dawn's solid sun
    ".....xx.....",
    "....x..x....",
    "..xxxxxxxx..",
    "..x.y..y.x..",
    ".xx......xx.",
    "x.x..jj..x.x",
    "x.x..jj..x.x",
    ".xx......xx.",
    "..x.y..y.x..",
    "..xxxxxxxx..",
    "....x..x....",
    ".....xx.....",
])

# ---- Bjornheim's floor: planks laid with a rope runner --------------------------------------------------------------------------------------
def bjorn_inlay():
    """Planks (lit top row, two body rows, a dark seam), a dark trim line, and a six row two-strand rope (blue and gold) in diagonal twists."""
    pal = K.ramp("#5e3c24", "#1a0e08", "#b48a5a", .95)
    t = np.zeros((16, 16, 3))
    blue = [hx(c) for c in ("#1c3a78", "#2f62b8", "#5a96e0", "#a8d2ff")]
    gold = [hx(c) for c in ("#7a5418", "#b88a2c", "#e4b84c", "#fff0a0")]
    seam = hx("#0e0704")
    for y0, joint in ((0, 4), (12, 11)):
        for dy in range(4):
            y = y0 + dy
            for x in range(16):
                c = pal[5] if dy == 0 else pal[3] if dy in (1, 2) else pal[1]
                if dy in (1, 2) and (x * 7 + y * 3) % 11 == 0:
                    c = pal[2]                       # one grain fleck now and then
                if x == joint:
                    c = pal[0]
                elif x == (joint + 1) % 16 and dy < 3:
                    c = pal[5] if dy == 0 else pal[4]
                t[y, x] = c
    # trim lines
    for y in (4, 11):
        t[y, :] = seam
    # rope rows 5..10: stripe index runs along the diagonal, so it twists; blue three wide, gold three wide, a dark gap between
    for y in range(5, 11):
        for x in range(16):
            q = (x - (y - 5)) % 8
            if q in (3, 7):
                t[y, x] = seam * 1.6
                continue
            ramp_ = blue if q < 3 else gold
            c = ramp_[1]
            if y == 5:
                c = ramp_[2]
            elif y == 10:
                c = ramp_[0]
            elif q in (0, 4):
                c = ramp_[2]
            elif q in (2, 6):
                c = ramp_[0]
            t[y, x] = c
    return png(t)


# ---- court fittings: plates, flutes and staves, drawn with the round twelve brick engine --------------------------------------------------------
METAL = {}
WOOD = {}


def metal(name, **kw):
    METAL[name] = kw


metal("frost_court_metal", base="#a6bcd6", shade="#2a3858", light="#f6fcff", seed=31, mort=0, hl=2, k=1.15, grain=0, var=0, hnoise=0, mnoise=0,
      courses=[(8, 0, [16]), (8, 0, [8, 8])],
      # hoarfrost: a rime band under the lit top edge with a fringe hanging from it, a hairline crack across the lower plates
      stamps=[(1, 1, ["55565556555655", "..44....4...44", "..4.........4."], {}),
              (3, 10, ["2"], {}), (4, 11, ["2"], {}), (5, 11, ["1"], {}), (5, 12, ["2"], {}), (6, 13, ["1"], {}),
              (10, 11, ["2"], {}), (11, 12, ["1"], {}), (11, 13, ["2"], {})])
CRESCENT = [".66.", "6...", "6...", "6...", ".55."]
metal("lilin_court_metal", base="#5e4e8a", shade="#140c2c", light="#d4c8f4", seed=32, mort=0, hl=2, k=1.2, grain=0, var=0, hnoise=0, mnoise=0,
      courses=[(8, 0, [16]), (8, 0, [8, 8])],
      stamps=[(3, 1, CRESCENT, {}), (10, 1, CRESCENT, {}), (2, 9, CRESCENT, {}), (10, 9, CRESCENT, {})])
METAL_FLUTED = dict(base="#9ea4c0", shade="#2a2e4c", light="#f4f6ff", seed=33, mort=0, hl=2, k=1.0, grain=0, var=0, hnoise=0, mnoise=0, courses=[(4, 0, [16])] * 4)
WOOD_BJORN = dict(base="#5e3c24", shade="#1a0e08", light="#b48a5a", seed=34, mort=0, hl=2, k=1.0, grain=1.3,
                  courses=[(5, 0, [10, 6]), (5, 5, [8, 8]), (6, 0, [6, 10])])


def fittings():
    out = {}
    for n, sp in METAL.items():
        out[n] = png(K.wall(sp).astype(float))
    # moonhowl: fluted columns between two riveted straps
    a = K.wall(METAL_FLUTED).astype(float).transpose(1, 0, 2).copy()
    pal = K.ramp(METAL_FLUTED["base"], METAL_FLUTED["shade"], METAL_FLUTED["light"], 1.0 * K.KB)
    for y in (0, 1, 2, 13, 14, 15):
        for x in range(16):
            a[y, x] = pal[1] if y in (2, 15) else pal[3] if y in (1, 14) else pal[4]
    for y in (0, 13):
        a[y, :] = pal[5]
    for y in (2, 15):
        a[y, :] = pal[0]
    for y in (1, 14):
        for x in (2, 6, 10, 14):
            a[y, x] = pal[6]
            a[y + 1, x] = pal[0]
    out["moonhowl_court_metal"] = png(a)
    w = K.wall(WOOD_BJORN).astype(float).transpose(1, 0, 2).copy()
    wp = K.ramp(WOOD_BJORN["base"], WOOD_BJORN["shade"], WOOD_BJORN["light"], 1.0 * K.KB)
    for (x, y, n, tone) in ((2, 2, 4, 2), (3, 8, 3, 4), (7, 1, 3, 4), (8, 8, 4, 2), (12, 3, 4, 2), (13, 9, 3, 4), (4, 12, 3, 2), (11, 13, 2, 4)):
        for i in range(n):
            if tuple(w[(y + i) % 16, x]) == tuple(wp[3]):
                w[(y + i) % 16, x] = wp[tone]
    out["bjorn_court_wood"] = png(w)
    return out


def build_all():
    out = build()
    out["bjorn_court_inlay"] = bjorn_inlay()
    out.update(fittings())
    return out


NAMES = [f"{n}_court_inlay" for n in SOC]


def build():
    out = {}
    for n in SOC:
        out[f"{n}_court_inlay"] = png(tile(n))
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else BLOCK
    out.mkdir(parents=True, exist_ok=True)
    want = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--out")]
    for n, im in build_all().items():
        if want and n not in want:
            continue
        im.save(out / f"{n}.png")
