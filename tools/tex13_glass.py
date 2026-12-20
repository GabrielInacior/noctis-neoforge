"""Round thirteen glass (20/12/2026): faction stained glass, salon lamp glass, lantern glass and the mirrors, each drawn on its own structure.

Vanilla stained glass is one flat dye: RGB flat, a one pixel frame at alpha 163, a field at alpha 102, a five pixel gleam at alpha 155.  The craft is the
alpha plane and a clean frame; the only thing a faction adds is its emblem.  Round four cut the emblem from the old illustration with a percentile:
six factions came out as the same bevelled square, the tint of three of them was one amber and of three more one blue-violet, and the emblem was a 20
luminance step at alpha 150 that vanished on a wall.  Now:

    <faction>_stained_glass      field F (a flat, vanilla-saturated tint, alpha 104), a one pixel frame in F (alpha 163, lit top and left, shaded bottom and
                                 right), vanilla's gleam (upper left and lower right, a lighter F), and an emblem of the faction in a second colour E drawn
                                 on a 12 by 12 grid (alpha 190, lit upper left edge, shaded lower right edge, an accent colour A for the core), the emblem
                                 being the court inlay's motif (see tex9_inlays.py) redrawn as a window: vesper rose, strigoi maw, thornhide leaves,
                                 dawn sun, frost snowflake, gunwarden gear, lilin crescent and star, moonhowl full moon, nightblade crossed daggers,
                                 draugr skull, bloodmaw claw slashes, arcanum octagram, bjorn bear paw, grave quarry lattice
    <faction>_stained_glass_pane_top   vanilla's pane edge: two columns of F at alpha 230 with the four near tones of a hand-blown edge
    <faction>_stained_glass_s    the emission map follows the emblem (alpha 120 body, 190 core)

    salon_<house>_glass / _off   the lit lamp pane: lead lines of the house's own pattern (frost shards, dawn rays, thorn petals, pale quatrefoil, cinder
                                 cracks, ashen flutes, penitent cross, vesper lancet) around a radial glow of five calm bands; the dark pane is the smoke of
                                 the lit one (tex9_glass.smoke), as before
    <faction>_lantern_glass      a calm pane: the glass tone, four steps of halo around the flame the faction burns (finish_glass.SHAPES), a one pixel
                                 bevelled frame; emission map unchanged
    mirror_glass, mirror_glass_pane_top, salon_mirror   a silver pane in three clean diagonal bands (no dither), a bevel and two glint streaks

Limits (tools/check.py): at least 40 percent of a stained face stays at alpha 60 to 135 and no pixel above 200.

    python tools/tex13_glass.py [--out DIR] [--sheet FILE] [name ...]

Order: after finish_blocks.py (tex_glass.py), salon.py, tex9_glass.py, finish_lamps.py and finish_cloth.py; it rewrites the same names.  Deterministic.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"

A_FIELD, A_FRAME, A_GLEAM, A_EMBLEM, A_EDGE = 104, 163, 155, 190, 230


def hx(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def lighter(c, t):
    return c + (255 - c) * t


def darker(c, t):
    return c * (1 - t)


def u8(c):
    return tuple(int(round(min(255, max(0, v)))) for v in c)


# ================================================================================================================ emblems (12 x 12)
N = 12
CEN = (N - 1) / 2.0


def grid():
    return [["."] * N for _ in range(N)]


def each(fn):
    """fn(u, v) -> char or None for every pixel centre, u right, v down, origin at the middle of the grid."""
    g = grid()
    for y in range(N):
        for x in range(N):
            ch = fn(x - CEN, y - CEN)
            if ch:
                g[y][x] = ch
    return g


def ang_near(a, targets, tol):
    return any(abs((a - t + math.pi) % (2 * math.pi) - math.pi) < tol for t in targets)


CARD = [0, math.pi / 2, math.pi, -math.pi / 2]
DIAG = [math.pi / 4, 3 * math.pi / 4, -math.pi / 4, -3 * math.pi / 4]


def m_arcanum(u, v):
    r = math.hypot(u, v)
    if r < 1.0:
        return "o"
    if 4.5 <= r < 5.6:
        return "#"
    if r < 3.7 and (abs(u) < 2.1 and abs(v) < 2.1 or abs(u) + abs(v) < 3.9):
        return "#"
    return None


BJORN = [  # a bear paw: two pairs of toes, the outer toes lower, a broad pad
    "............",
    "...#....#...",
    "..###..###..",
    "..###..###..",
    "##........##",
    "##...##...##",
    "....####....",
    "...######...",
    "..########..",
    "..########..",
    "...######...",
    "....####....",
]


def m_bloodmaw(u, v):
    """Three claw slashes, upper left to lower right, tapering at both ends, a drip under the middle one."""
    t, p = (u + v) / math.sqrt(2), (u - v) / math.sqrt(2)
    for off in (-3.7, 0.0, 3.7):
        s = (t + 5.6) / 11.2
        if 0 < s < 1:
            w = 0.95 * math.sin(math.pi * s) ** .5
            if abs(p - off) < w:
                return "#"
    return None


def m_dawn(u, v):
    r, a = math.hypot(u, v), math.atan2(v, u)
    if r < 1.2:
        return "o"
    if r < 2.6:
        return "#"
    if 3.3 < r < 5.8 and ang_near(a, CARD, .22):
        return "#"
    if 3.3 < r < 5.0 and ang_near(a, DIAG, .24):
        return "#"
    return None


def m_draugr(u, v):
    """A skull: a domed cranium, two ember sockets, a nose notch, a jaw with a tooth row."""
    if v < 1.5:
        inside = (u / 4.6) ** 2 + ((v + 0.6) / 4.9) ** 2 < 1.0
    else:
        inside = abs(u) < 3.0 and v < 5.6
    if not inside:
        return None
    if 0.2 <= v < 2.2 and 0.8 < abs(u) < 3.5:
        return "o"
    if 1.8 <= v < 3.0 and abs(u) < 0.9:
        return "x"
    return "#"


def m_frost(u, v):
    r = math.hypot(u, v)
    if r < 1.0:
        return "o"
    if min(abs(u), abs(v)) < 0.9 and r < 5.8:
        return "#"
    for t in (3.2, 4.6):
        for ax, ay in ((1, 0), (0, 1)):
            pu, pv = abs(u * ax + v * ay), abs(-u * ay + v * ax)
            if abs(pu - t) < .6 and pv < 2.1 - (t - 3.2) * .5:
                return "#"
    if abs(abs(u) - abs(v)) < 0.7 and r < 4.6:
        return "#"
    return None


def m_gunwarden(u, v):
    r, a = math.hypot(u, v), math.atan2(v, u)
    if r < 1.5:
        return "o"
    if 2.5 <= r < 4.1:
        return "#"
    if 4.1 <= r < 5.7 and ang_near(a, CARD + DIAG, .36):
        return "#"
    return None


def m_lilin(u, v):
    if math.hypot(u + .5, v) < 5.2 and math.hypot(u - 1.7, v + .4) >= 4.2:
        return "#"
    if abs(u - 3.4) + abs(v + .3) < 2.3 and (abs(u - 3.4) < .6 or abs(v + .3) < .6):
        return "o"
    return None


MOONHOWL = [  # a wolf's head, front on, ears up, in front of a full moon (the moon is the accent 'o', flat, no craters; the eyes are moon coloured)
    "............",
    "....oooo....",
    "..#oooooo#..",
    ".o##oooo##o.",
    ".o###oo###o.",
    ".o########o.",
    ".o#o####o#o.",
    ".oo######oo.",
    ".ooo#xx#ooo.",
    "..ooo##ooo..",
    "....o##o....",
    "............",
]


NIGHTBLADE = [  # two daggers crossed, tips up: a two pixel blade, a crossguard bar and a jewelled pommel each
    "#..........#",
    "##........##",
    ".##......##.",
    "..##....##..",
    "...##..##...",
    "....####....",
    "....####....",
    "...##..##...",
    ".####..####.",
    "..##....##..",
    ".#........#.",
    "o..........o",
]


def m_strigoi(u, v):
    """A maw: a ring with two fangs from the top and two from the bottom, a blood gem at the centre."""
    r = math.hypot(u, v)
    if r < 1.0:
        return "o"
    if 4.5 <= r < 5.6:
        return "#"
    for s in (1, -1):
        t = s * v
        for fx in (-1.9, 1.9):
            if 1.6 <= t < 4.5 and abs(u - fx) < (t - 1.5) * .36 + .15:
                return "#"
    return None


def m_thornhide(u, v):
    r = math.hypot(u, v)
    if r < 1.0:
        return "o"
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        t = (u * sx + v * sy) / math.sqrt(2)
        p = (u * sx - v * sy) / math.sqrt(2)
        if 1.0 <= t <= 6.3:
            w = 1.9 * math.sin(math.pi * (t - 1.0) / 5.3)
            if abs(p) < .45:
                return "x"
            if abs(p) < w:
                return "#"
    return None


def m_vesper(u, v):
    """A rose of four petals round a gold heart."""
    r = math.hypot(u, v)
    if r < 1.3:
        return "o"
    for cx, cy in ((0, -3.0), (0, 3.0), (-3.0, 0), (3.0, 0)):
        if math.hypot(u - cx, v - cy) < 2.15:
            return "#"
    return None


def m_grave(u, v):
    """A quarry lattice: a diamond outline, a diamond inside it and the crossing in the middle."""
    d = abs(u) + abs(v)
    if d < 1.4:
        return "o"
    if 4.6 <= d < 5.8:
        return "#"
    if 2.1 <= d < 3.1:
        return "#"
    return None


MOTIF = dict(arcanum=m_arcanum, bjorn=BJORN, bloodmaw=m_bloodmaw, dawn=m_dawn, draugr=m_draugr, frost=m_frost, gunwarden=m_gunwarden, lilin=m_lilin,
             moonhowl=MOONHOWL, nightblade=NIGHTBLADE, strigoi=m_strigoi, thornhide=m_thornhide, vesper=m_vesper, grave=m_grave)

# field F, emblem E, accent A
PAL = dict(
    arcanum=("#24948f", "#e8bc50", "#fff4be"),
    bjorn=("#325cac", "#e2dabe", "#ffffff"),
    bloodmaw=("#cc5420", "#f0d8b0", "#961014"),
    dawn=("#e4be3c", "#fa8c24", "#fff4b4"),
    draugr=("#586a7c", "#d6d6cc", "#ff7a30"),
    frost=("#62acdc", "#f6fcff", "#aae6ff"),
    gunwarden=("#7a5634", "#d6ba80", "#f08028"),
    lilin=("#9442d6", "#ecdcff", "#ffe896"),
    moonhowl=("#908cc2", "#2a2858", "#fff6cc"),
    nightblade=("#403696", "#ced4e6", "#d62840"),
    strigoi=("#8a963a", "#eae4c0", "#be1e28"),
    thornhide=("#2c803c", "#a8e254", "#ecfaaa"),
    vesper=("#ac2240", "#ff96b0", "#ffd66e"),
    grave=("#7442a6", "#8ac878", "#e0f0aa"),
)


def emblem_grid(f):
    g = [list(r) for r in MOTIF[f]] if isinstance(MOTIF[f], list) else each(MOTIF[f])
    if f == "bloodmaw":  # blood: a drip below the end of the middle slash and one under the right one
        for (x, y) in ((8, 9), (8, 10), (4, 10)):
            if g[y][x] == ".":
                g[y][x] = "o"
    if f == "draugr":  # a tooth row: dark gaps in the lowest rows of the jaw
        for x in (4, 6):
            for y in (9, 10):
                if g[y][x] == "#":
                    g[y][x] = "x"
    return g


def bevel(g):
    """'#' pixels whose upper or left neighbour is empty are lit ('h'), whose lower or right neighbour is empty and are not lit are shaded ('s')."""
    out = [row[:] for row in g]
    for y in range(N):
        for x in range(N):
            if g[y][x] != "#":
                continue
            up = g[y - 1][x] if y else "."
            lf = g[y][x - 1] if x else "."
            dn = g[y + 1][x] if y < N - 1 else "."
            rt = g[y][x + 1] if x < N - 1 else "."
            if up == "." or lf == ".":
                out[y][x] = "h"
            elif dn == "." or rt == ".":
                out[y][x] = "s"
    return out


def stained(name):
    F, E, A = (hx(c) for c in PAL[name])
    g = bevel(emblem_grid(name))
    a = np.zeros((16, 16, 4), np.uint8)
    a[..., :3] = u8(F)
    a[..., 3] = A_FIELD
    lit, shade = lighter(F, .18), darker(F, .22)
    for i in range(16):  # a one pixel frame: lit top and left, shaded bottom and right, the alpha of vanilla's frame
        for (x, y, c) in ((i, 0, lit), (0, i, lit), (i, 15, shade), (15, i, shade)):
            a[y, x, :3] = u8(c)
            a[y, x, 3] = A_FRAME
    a[0, 15, :3] = a[15, 0, :3] = u8(F)
    gl = lighter(F, .42)
    for (x, y) in ((4, 2), (3, 3), (2, 4), (13, 12), (12, 13)):  # vanilla's gleam, in the same places
        a[y, x, :3] = u8(gl)
        a[y, x, 3] = A_GLEAM
    cols = dict(h=lighter(E, .32), s=darker(E, .30), o=A, x=darker(E, .55), c=darker(E, .26))
    cols["#"] = E
    for y in range(N):
        for x in range(N):
            ch = g[y][x]
            if ch != ".":
                a[y + 2, x + 2, :3] = u8(cols[ch])
                a[y + 2, x + 2, 3] = A_EMBLEM
    n_field = int(((a[..., 3] >= 60) & (a[..., 3] <= 135)).sum())
    assert n_field >= 103 and a[..., 3].max() <= 200, (name, n_field)
    return a


def stained_map(name):
    g = emblem_grid(name)
    s = np.zeros((16, 16, 4), np.uint8)
    s[..., 0], s[..., 1] = 120, 10
    for y in range(N):
        for x in range(N):
            if g[y][x] != ".":
                s[y + 2, x + 2, 3] = 190 if g[y][x] == "o" else 120
    return s


def pane_top(name):
    F = hx(PAL[name][0])
    tones = [lighter(F, .06), F, darker(F, .05), lighter(F, .02)]
    a = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        for k, x in enumerate((7, 8)):
            a[y, x, :3] = u8(tones[(y * 3 + k * 5 + (y // 5)) % 4])
            a[y, x, 3] = A_EDGE
    return a


# ================================================================================================================ salon lamp glass (16 x 16)
HOUSE = dict(  # g1 .. g5 as the lit panes carried them (salon_kit.glass): the frame, the dim glass, the lamp colour, two glow steps
    ashen=("#5e6d85", "#89abcb", "#a8d8ff", "#cde5f2", "#eef0e6"),
    cinder=("#88471f", "#cd6e25", "#ff8a2a", "#ffb776", "#ffe0bc"),
    dawn=("#887145", "#cdb164", "#ffe07a", "#ffe9a5", "#fff2cc"),
    frost=("#4a7185", "#69b1cb", "#7fe0ff", "#b5e9f2", "#e5f2e6"),
    pale=("#717185", "#a7b1cb", "#cfe0ff", "#e3e9f2", "#f5f2e6"),
    penitent=("#88692e", "#cda43e", "#ffd04a", "#ffe089", "#ffeec2"),
    thorn=("#882945", "#cd3c64", "#ff4a7a", "#ff92a5", "#ffd4cc"),
    vesper=("#a67a34", "#8a2640", "#ffb43c", "#ffd27a", "#fff0c4"),
)
C = 7.5


def line(pts):
    out = set()
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for k in range(n + 1):
            out.add((round(x0 + (x1 - x0) * k / max(n, 1)), round(y0 + (y1 - y0) * k / max(n, 1))))
    return out


def salon_pattern(h, x, y, d, th):
    """-> tone index 0 (lead) .. 5, or None to keep the radial glow of five calm bands."""
    base = 5 if d < 2.6 else 4 if d < 5.0 else 3 if d < 7.0 else 2
    if h == "frost":      # shards: six irregular sectors, the odd ones a step dimmer, a dim crack between them
        bounds = [-170, -112, -42, 18, 78, 138]
        deg = math.degrees(th)
        if d >= 2.0:
            for b in bounds:
                dd = abs((deg - b + 180) % 360 - 180)
                if math.sin(math.radians(dd)) * d < 0.62 and dd < 90:
                    return 1
        sec = int(((deg + 170) % 360) // 60) % 2
        return max(2, base - 1) if (d >= 2.0 and sec) else base
    if h == "dawn":       # a sunrise: a half sun on a lead horizon, a fan of six rays (bright and dim wedges split by lead), dim glass below
        hy = 10
        if y == hy:
            return 0
        if y > hy:
            return 3 if 6 <= x <= 9 and y <= hy + 2 else 2   # the sun's reflection
        dx, dy = x - C, hy - y
        r = math.hypot(dx, dy)
        if r < 3.4:
            return 5
        if r < 4.3:
            return 0
        deg = math.degrees(math.atan2(dy, dx))              # 0 .. 180
        for edge in (30, 60, 90, 120, 150):
            if abs(deg - edge) * math.pi / 180 * r < 0.62:
                return 0
        wedge = int(deg // 30)
        return 4 if wedge % 2 == 0 else 3
    if h == "thorn":      # a crown of thorns: a lead ring with eight spikes pointing out to the frame
        if abs(d - 4.2) < 0.62:
            return 0
        if 4.2 < d < 7.1:
            for k in range(8):
                dd = abs((math.degrees(th) - 45 * k + 180) % 360 - 180)
                if math.sin(math.radians(dd)) * d < 0.5 and dd < 60 and d < 6.4 + (k % 2) * 0.6:
                    return 0
        return base
    if h == "pale":       # a quatrefoil: four lobes outlined in lead
        for cx, cy in ((C - 3.3, C - 3.3), (C + 3.3, C - 3.3), (C - 3.3, C + 3.3), (C + 3.3, C + 3.3)):
            if abs(math.hypot(x - cx, y - cy) - 3.3) < 0.62 and d > 1.4:
                return 0
        return base
    if h == "cinder":     # three jagged cracks from the rim towards the core
        cracks = [[(0, 3), (2, 5), (3, 7), (5, 7)], [(15, 10), (12, 9), (11, 12), (9, 12), (8, 15)], [(10, 0), (9, 3), (11, 5)], [(2, 15), (3, 12)]]
        for c in cracks:
            if (x, y) in line(c) and d > 2.2:
                return 0
        return base
    if h == "ashen":      # flutes: two lead ribs, the three panes between them stepping down from the middle
        if x in (5, 10):
            return 0
        if x in (6, 9) and d > 2.6:
            return min(5, base + 1)
        return base if 5 < x < 10 else max(2, base - 1)
    if h == "penitent":   # a Latin cross in lead
        if (x in (7, 8) and 2 <= y <= 13) or (y in (5, 6) and 4 <= x <= 11):
            return 0
        return base
    if h == "vesper":     # a lancet: a pointed arch outlined in lead, the wall of the window a step dimmer
        def inside(px, py):
            if py > 9:
                return abs(px - C) <= 3.7 and py <= 14
            return math.hypot(px - (C - 3.2), py - 9) <= 7.0 and math.hypot(px - (C + 3.2), py - 9) <= 7.0
        if inside(x, y):
            edge = any(not inside(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            return 0 if edge else base
        return max(2, base - 2) if d > 3 else base
    return base


def salon(h, lit=True):
    ramp = [hx(c) for c in HOUSE[h]]
    g = [darker(ramp[0], .42)] + ramp  # g0 is the lead
    a = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - C, y - C)
            i = salon_pattern(h, x, y, d, math.atan2(y - C, x - C))
            if x in (0, 15) or y in (0, 15):
                i = 1 if (x == 0 or y == 0) else 0   # the frame: lit top and left, lead bottom and right
            a[y, x] = (*u8(g[i]), 255)
    a[0, 15] = a[15, 0] = (*u8(g[0]), 255)
    return a


def salon_off(h):
    from tex9_glass import smoke
    return np.asarray(smoke(Image.fromarray(salon(h, True), "RGBA")))


# ================================================================================================================ lantern glass (16 x 16)
# Two lanterns whose flame was too small or too close to a sibling to read (round 13b): a new flame shape and tones, written with their own _s emission map
# (the emission is exactly the halo, light and core pixels of the shape: alpha 150, 210, 254, as finish_p6b.lantern6 wrote them).
OWN = dict(
    draugr=(   # a grave candle: a tall flame over a bed of embers, on a charcoal glass (the old pane was the same red-orange as bloodmaw's)
        ["....h.....",
         "...h#h....",
         "...h#h..h.",
         "..h###h.#h",
         "..h#o#hh#h",
         ".h#ooo#h#h",
         ".h##o###h.",
         "h##o###o#h",
         ".hhhhhhhh.",
         ".........."],
        ("#4a4038", "#c25a1c", "#ffa24a", "#ffe8b0")),
    thornhide=(   # a glowing briar bud: a lit bloom on a thorned stem with two leaves
        ["....hh....",
         "...h##h...",
         "..h#oo#h..",
         "..h#oo#h..",
         "...h##h...",
         ".hh..hh.h.",
         "h##h.h.h#h",
         ".h#h##h#h.",
         "..hh.hhh..",
         "....hh...."],
        ("#2c6a28", "#5ab43c", "#aaf070", "#f0ffd8")),
)


def lantern_spec(f):
    from finish_p6b import SHAPES, PAL as LP
    if f in OWN:
        return OWN[f]
    return SHAPES[f], LP[f]


def lantern(f):
    """The pane of a faction lantern: calm glass, four steps of halo hugging the flame it burns, a bevelled frame.  The flame pixels (halo, light, core)
    are exactly the emission map the lantern already has, so the _s companion is not touched (except for the two flames in OWN, see lantern_map)."""
    shape, pal = lantern_spec(f)
    glass, halo, light, core = (hx(c) for c in pal)
    flame = [(rx + 3, ry + 3) for ry, row in enumerate(shape) for rx, ch in enumerate(row) if ch != "."]
    a = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        for x in range(16):
            d = min(math.hypot(x - fx, y - fy) for fx, fy in flame)
            k = 4 if d < 1.6 else 3 if d < 2.8 else 2 if d < 4.0 else 1 if d < 5.2 else 0
            w = (0.0, 0.16, 0.32, 0.5, 0.68)[k]
            c = glass * (1 - w) + halo * w
            a[y, x] = (*u8(c), 255)
    lit, shade = lighter(glass, .3), darker(glass, .42)
    for i in range(16):
        for (x, y, c) in ((i, 0, lit), (0, i, lit), (i, 15, shade), (15, i, shade)):
            a[y, x, :3] = u8(c)
    a[0, 15, :3] = a[15, 0, :3] = u8(glass * .8)
    for ry, row in enumerate(shape):
        for rx, ch in enumerate(row):
            if ch == "h":
                a[ry + 3, rx + 3, :3] = u8(halo)
            elif ch == "#":
                a[ry + 3, rx + 3, :3] = u8(light)
            elif ch == "o":
                a[ry + 3, rx + 3, :3] = u8(core)
    return a


def lantern_map(f):
    shape, _ = lantern_spec(f)
    s = np.zeros((16, 16, 4), np.uint8)
    s[..., 0], s[..., 1] = 120, 10
    for ry, row in enumerate(shape):
        for rx, ch in enumerate(row):
            if ch != ".":
                s[ry + 3, rx + 3, 3] = {"h": 150, "#": 210, "o": 254}[ch]
    return s


LANTERNS = "arcanum bjorn bloodmaw dawn draugr frost gunwarden lilin moonhowl nightblade strigoi thornhide vesper".split()


# ================================================================================================================ mirrors (16 x 16)
SILVER = [(232, 239, 248), (204, 215, 232), (174, 187, 208)]   # three clean diagonal bands, light at the upper left
FR_LIT, FR_SHADE = (238, 244, 252), (98, 110, 132)


def silver_field(alpha):
    a = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        for x in range(16):
            k = 0 if x + y <= 11 else 1 if x + y <= 20 else 2
            a[y, x] = (*SILVER[k], alpha)
    for (x, y) in ((3, 10), (4, 9), (5, 8), (6, 7), (7, 6), (8, 5)):  # the long streak, a pale pixel under it
        a[y, x] = (255, 255, 255, 255)
        a[y + 1, x] = (246, 250, 255, 255) if (x, y + 1) not in ((4, 9), (5, 8), (6, 7), (7, 6), (8, 5)) else a[y + 1, x]
    for (x, y) in ((10, 7), (11, 6), (12, 5)):                         # the short one
        a[y, x] = (255, 255, 255, 255)
    return a


def mirror_glass():
    a = silver_field(170)
    for i in range(16):
        for (x, y, c) in ((i, 0, FR_LIT), (0, i, FR_LIT), (i, 15, FR_SHADE), (15, i, FR_SHADE)):
            a[y, x] = (*c, 235)
    a[0, 15] = a[15, 0] = (*[(l + sh) // 2 for l, sh in zip(FR_LIT, FR_SHADE)], 235)
    return a


def salon_mirror():
    a = silver_field(255)
    bronze = [(214, 168, 76), (176, 132, 56), (140, 98, 40), (112, 78, 32)]
    for i in range(16):  # a bronze frame of two rings: lit outside at the upper left, shaded at the lower right
        for (x, y, c) in ((i, 0, bronze[0]), (0, i, bronze[0]), (i, 15, bronze[3]), (15, i, bronze[3])):
            a[y, x] = (*c, 255)
    for i in range(1, 15):
        for (x, y, c) in ((i, 1, bronze[1]), (1, i, bronze[1]), (i, 14, bronze[2]), (14, i, bronze[2])):
            a[y, x] = (*c, 255)
    a[0, 15] = a[15, 0] = (*bronze[1], 255)
    a[1, 14] = a[14, 1] = (*bronze[1], 255)
    return a


def mirror_pane_top():
    a = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        a[y, 7] = (*([(238, 244, 252), (224, 232, 244)][(y // 2) % 2]), 255)
        a[y, 8] = (*([(168, 180, 202), (152, 164, 188)][(y // 2) % 2]), 255)
    return a


# ================================================================================================================ build
def specs():
    out = {}
    for f in MOTIF:
        out[f"{f}_stained_glass"] = (lambda f=f: stained(f))
        out[f"{f}_stained_glass_s"] = (lambda f=f: stained_map(f))
        out[f"{f}_stained_glass_pane_top"] = (lambda f=f: pane_top(f))
    out["mirror_glass"] = mirror_glass
    out["salon_mirror"] = salon_mirror
    out["mirror_glass_pane_top"] = mirror_pane_top
    for f in LANTERNS:
        out[f"{f}_lantern_glass"] = (lambda f=f: lantern(f))
    for f in OWN:
        out[f"{f}_lantern_glass_s"] = (lambda f=f: lantern_map(f))
    for h in HOUSE:
        out[f"salon_{h}_glass"] = (lambda h=h: salon(h))
        out[f"salon_{h}_glass_off"] = (lambda h=h: salon_off(h))
    return out


def build(names=None):
    out = {}
    for n, fn in specs().items():
        if names and n not in names:
            continue
        out[n] = fn()
    return out


def write(out=None, names=None):
    out = Path(out) if out else BLOCK
    out.mkdir(parents=True, exist_ok=True)
    res = build(names)
    for n, a in res.items():
        Image.fromarray(np.asarray(a, np.uint8), "RGBA").save(out / f"{n}.png")
    return len(res)


if __name__ == "__main__":
    args = sys.argv[1:]
    out = args[args.index("--out") + 1] if "--out" in args else None
    names = {a for a in args if not a.startswith("--") and a != out}
    print(f"tex13_glass: {write(out, names or None)} faces written")
