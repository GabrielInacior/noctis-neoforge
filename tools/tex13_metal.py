"""Round thirteen metal and mineral blocks (20/12/2026): the faces of the metal family that read weaker than vanilla's iron, gold and copper blocks, the
cauldron and the anvil.

Vanilla's metal blocks are calm: a one pixel lit edge at the upper left, a one pixel shade at the lower right, two or three body tones and one or two accents
(iron block: brushed lines, copper block: a diagonal sheen and four rivets).  The old Noctis metal faces were camouflage noise (draugr, strigoi, dawn,
decor_gold), blurry brick lumps (silver, moonsteel, vermilion) or mush (decor_iron, decor_bronze).  Every face below has its OWN structure, drawn on a
tone grid (0 darkest .. 7 lightest, light from the upper left), painted with a ramp that keeps the faction's metal colour:

    draugr_court_metal   clinker strakes: four overlapping iron strakes with a lit lap edge, a shadow line, offset butt seams, paired rivets, one verdigris drip
    strigoi_court_metal  wine-copper tracery: two lancet (pointed gothic) arches cut into a bevelled plate (second pass, after the critic: the first pass was round scales)
    dawn_court_metal     gilt sunburst plate: bevelled frame, engraved inner groove, a sun disc with four ray points
    silver_block         four polished plates (2 x 2) with a seam, bevel, one cross glint on the upper left plate
    moonsteel_block      deep blue plate with a groove frame and an inlaid crescent moon with one star
    vermilion_block      cut cinnabar: a 10 x 10 table in four 2 px bevel facets with a diagonal sheen (second pass; the first pass was domed pills)
    blood_cauldron_top   iron rim ring, lit and shaded lips, rivets, four crimson inlays, no gilt (only the 2 px frame is sampled by the cauldron model)
    blood_cauldron_side  cast iron wall: lit lip, two hoops with rivets, a crimson blood drop; the leg rows 13 to 15 are dark iron blocks
    blood_cauldron_inner dark iron bowl: a soft vignette in three tones and one welded seam with rivets
    blood_cauldron_bottom the four legs (vanilla's cut-out footprint, the model depends on it) as bevelled iron feet with a rivet
    blood_cauldron_content  thick blood: slow wave bands in four reds with a bright crest line
    sanguine_anvil_body  blackened iron: a lit top edge, a crimson inlay line, rivets, a shaded lower edge per section of the anvil
    sanguine_anvil_top   the striking face: forged vertical grain, bevelled rim, one crimson blood channel

Second pass (critic review of 858dd052, thirteen faces): strigoi_court_metal, vermilion_block, raw_silver_block (rounded nuggets), blood_cauldron_top,
sanguine_anvil_top, decor_brass (bossed plate), decor_bronze (chevron plate), gore_iron (wide diagonal cage), vein_crystal (crossed fangs) and the crystal blocks
rime (glacier fissure), void (shard mosaic), vein (mottled ruby with one vessel), ember (amber in cinder).  Helpers: cells() weighted periodic Voronoi, cloud()
smooth periodic noise, quant(), despeckle().

    python tools/tex13_metal.py [--out DIR] [name ...]

Order: after tex_crystal.py, density.py, decor.py and tex5_metal.py (they write some of the same names) and before finish_landmarks.py is not needed
(it does not touch these).  Deterministic (no randomness).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ramp(*anchors, n=8):
    """n tones through the anchor colours (hex), evenly spaced."""
    pts = [np.array(hexc(a), float) for a in anchors]
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(pts) - 1)
        k = min(int(t), len(pts) - 2)
        c = pts[k] + (pts[k + 1] - pts[k]) * (t - k)
        out.append("%02x%02x%02x" % tuple(int(round(v)) for v in c))
    return out


def paint(g, rmp, special=None):
    """g: int array, -1 = transparent; codes >= 100 look up special."""
    a = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        for x in range(16):
            v = int(g[y, x])
            if v < 0:
                continue
            a[y, x] = (*(hexc(special[v]) if special and v in special else hexc(rmp[v])), 255)
    return a


def new(t=0):
    return np.full((16, 16), t, int)


def fill(g, x0, y0, x1, y1, t):
    g[y0:y1 + 1, x0:x1 + 1] = t


def bevel(g, x0, y0, x1, y1, lit, body, shade, corner=None):
    """A plate: lit top row and left column, shade bottom row and right column, body inside; the two corners where the edges meet take `corner`."""
    fill(g, x0, y0, x1, y1, body)
    g[y0, x0:x1 + 1] = lit
    g[y0:y1 + 1, x0] = lit
    g[y1, x0 + 1:x1 + 1] = shade
    g[y0 + 1:y1 + 1, x1] = shade
    c = body if corner is None else corner
    g[y0, x1] = c
    g[y1, x0] = c


def put(g, pts, t):
    for x, y in pts:
        g[y % 16, x % 16] = t


def rows(rs, legend=None):
    """16 strings of 16 digits (or legend chars; '.' = transparent)."""
    assert len(rs) == 16, len(rs)
    g = np.zeros((16, 16), int)
    for y, r in enumerate(rs):
        assert len(r) == 16, (y, r)
        for x, ch in enumerate(r):
            g[y, x] = -1 if ch == "." else (legend[ch] if legend and ch in legend else int(ch))
    return g


# ------------------------------------------------------------------ ramps
IRONV = ramp("1d2724", "5d6e65", "d2dfcd")          # draugr: grey iron with a green cast
COPPER = ramp("3e2012", "a06a43", "f0b27c")
GOLD = ramp("5a3d0c", "d6a73a", "fff4b0")
SILVER = ramp("2c3446", "8e9bb1", "f4f8ff")
MOON = ramp("0d1d3e", "3f7db5", "bfeaff")
CINNA = ramp("4a0f06", "c9441c", "ffc9a0")
CAULD = ramp("0b0a0e", "34313b", "8c8795")
ANVIL = ramp("0a090c", "2f2c36", "8d8898")


# ------------------------------------------------------------------ faces
def draugr_court_metal():
    """Four iron strakes laid like a longship's clinker planking: each is lit on its lap edge (6), flat in the middle (5, 4) and shadowed where the strake
    above overlaps it (2).  Butt seams and rivet pairs are staggered strake by strake; one rivet has wept a verdigris drip."""
    g = new()
    seams = [6, 10, 14, 2]
    rivets = [(2, 10), (6, 14), (2, 10), (6, 14)]
    for s in range(4):
        y = s * 4
        g[y, :] = 6
        g[y + 1, :] = 5
        g[y + 2, :] = 4
        g[y + 3, :] = 2
        x = seams[s]
        g[y:y + 3, x] = 1
        g[y + 1, (x + 1) % 16] = 6
        for rx in rivets[s]:
            g[y + 1, rx] = 7
            g[y + 2, rx] = 3
    for dy, t in ((2, 101), (3, 101)):                     # the drip under the rivet at (10, 1)
        g[dy, 10] = 100 if dy == 2 else t
    g[3, 10] = 101
    return paint(g, IRONV, {100: "5fa07f", 101: "3e7a5d"})


def dawn_court_metal():
    """A gilt sunburst plate: bevelled frame, a field one tone darker inside an engraved groove (dark on the upper left, lit on the lower right, the reverse
    of the bevel) and a sun: a 2 x 2 lit core, a ring of eight and four ray points on the axes."""
    g = new(4)
    bevel(g, 0, 0, 15, 15, 6, 4, 2)
    fill(g, 3, 3, 12, 12, 3)
    g[2, 2:13] = 1
    g[2:13, 2] = 1
    g[13, 3:14] = 6
    g[3:14, 13] = 6
    g[2, 13] = 4
    g[13, 2] = 4
    sun = ["...66...",
           "..5775..",
           ".575565.",
           "67566456",
           "65566456",
           ".565544.",
           "..5555..",
           "...55..."]
    sun = ["..66..",
           ".5775.",
           "657765",
           "655555",
           ".5555.",
           "..55.."]
    # a symmetric 6 x 6 sun centred on the 16 x 16 tile (x, y 5..10), rays on the axes
    for dy, r in enumerate(sun):
        for dx, ch in enumerate(r):
            if ch != ".":
                g[5 + dy, 5 + dx] = int(ch)
    for x, y in ((7, 3), (8, 3), (3, 7), (3, 8), (12, 7), (12, 8), (7, 12), (8, 12)):
        g[y, x] = 5
    g[3, 7] = 6
    g[7, 3] = 6
    return paint(g, GOLD)


def silver_block():
    """Four polished plates in a 2 x 2 bond: a lit row and column, a shaded row and column, a calm body, and one diagonal sheen of three bright pixels on
    the upper left plate (vanilla's copper block has the same kind of single sheen)."""
    g = new(4)
    for px in (0, 8):
        for py in (0, 8):
            bevel(g, px, py, px + 7, py + 7, 6, 4, 2, corner=3)
    put(g, [(2, 4), (3, 3), (4, 2)], 7)
    put(g, [(2, 5), (3, 4), (4, 3), (5, 2)], 5)
    g[3, 3] = 7
    g[4, 2] = 6
    g[2, 4] = 6
    return paint(g, SILVER)


def moonsteel_block():
    """Deep blue steel: bevelled plate, a groove frame, a crescent moon inlaid in pale blue (the outer disc minus a disc pushed to the upper right) and one star."""
    g = new(3)
    bevel(g, 0, 0, 15, 15, 5, 3, 1, corner=2)
    g[2, 2:14] = 1
    g[2:14, 2] = 1
    g[13, 3:14] = 5
    g[3:14, 13] = 5
    for y in range(3, 13):
        for x in range(3, 13):
            d1 = np.hypot(x + .5 - 7.0, y + .5 - 8.3)
            d2 = np.hypot(x + .5 - 9.1, y + .5 - 7.0)
            if d1 <= 4.3 and d2 > 3.7:
                lit = (x + y) < 15
                g[y, x] = 7 if (d1 > 3.2 and lit) else (6 if lit else 5)
    put(g, [(10, 10)], 7)
    return paint(g, MOON)


def blood_cauldron_side():
    """Rows 0 to 12 are the wall (rows 13 to 15 under x 0..3 and 12..15 are the feet).  A lit lip, two riveted hoops, a crimson blood drop between them;
    the wall darkens toward the base."""
    g = new(3)
    g[0, :] = 5
    g[1, :] = 4
    g[2, :] = 2
    for hy in (4, 9):
        g[hy, :] = 5
        g[hy + 1, :] = 4
        g[hy + 2, :] = 1
        for x in (2, 6, 10, 14):
            g[hy, x] = 7
            g[hy + 1, x] = 3
    g[11, :] = 2
    g[12, :] = 1
    drop = ["..77..", ".7887.", "788887", "788887", ".7887.", "..77.."]
    # crimson drop 4 wide, 5 tall, between the hoops
    for dy, r in enumerate([".11.", "1221", "1221", "1231", ".11."]):
        for dx, ch in enumerate(r):
            if ch != ".":
                g[6 + dy - 0, 6 + dx] = {"1": 100, "2": 101, "3": 102}[ch]
    g[13:16, :] = 3
    for x0 in (0, 12):
        bevel(g, x0, 13, x0 + 3, 15, 5, 3, 1, corner=2)
    g[13:16, 4:12] = 2
    return paint(g, CAULD, {100: "7d1020", 101: "b8303a", 102: "e5707a"})


def blood_cauldron_inner():
    """The bowl seen from inside: three tones in a soft vignette (lighter lip, darker belly) and one welded vertical seam with a rivet pair."""
    g = new(2)
    yy, xx = np.mgrid[0:16, 0:16]
    for y in range(16):
        for x in range(16):
            e = min(x, y, 15 - x, 15 - y)
            g[y, x] = 3 if e == 0 else (2 if e < 3 else (1 if e < 6 else 0))
    g[1:15, 8] = 1
    for y in (4, 11):
        g[y, 8] = 3
        g[y, 9] = 0
    return paint(g, CAULD)


def blood_cauldron_bottom():
    """The cauldron's four feet.  The cut-out footprint is vanilla's (the model sizes its leg faces from it); inside it every foot is a bevelled iron block:
    lit edge on the upper left, shaded edge on the lower right, a rivet near the outer corner."""
    shape = rows([
        "11111......11111",
        "11111......11111",
        "11111......11111",
        "111..........111",
        "111..........111",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "111..........111",
        "111..........111",
        "11111......11111",
        "11111......11111",
        "11111......11111",
    ])
    on = shape >= 0
    g = new(-1)
    for y in range(16):
        for x in range(16):
            if not on[y, x]:
                continue
            up = y > 0 and on[y - 1, x]
            lf = x > 0 and on[y, x - 1]
            dn = y < 15 and on[y + 1, x]
            rt = x < 15 and on[y, x + 1]
            g[y, x] = 5 if (not up or not lf) else (1 if (not dn or not rt) else 3)
    for x, y in ((2, 1), (13, 1), (2, 14), (13, 14)):
        g[y, x] = 6
    return paint(g, CAULD)


def blood_cauldron_content():
    """Thick blood: slow horizontal wave bands in four reds with a bright crest line; the pattern wraps in both directions."""
    g = new(1)
    for y in range(16):
        for x in range(16):
            w = np.sin(2 * np.pi * (y / 8.0 + .12 * np.sin(2 * np.pi * x / 16.0) + .1))
            g[y, x] = 3 if w > .8 else (2 if w > -.1 else 1)
    for y in range(16):
        for x in range(16):
            if g[y, x] == 3 and g[(y - 1) % 16, x] != 3:
                g[y, x] = 4
    return paint(g, ["4e0711", "7d0f1b", "a41a26", "c42a34", "df464d"])


def sanguine_anvil_body():
    """Blackened iron in sections that follow the template_anvil UVs: rows 0 to 5 (the top block's sides), 6 to 10 (the pillar), 11 (the waist), 12 to 15 (the
    base).  Each section has a lit top edge, a shaded bottom edge, rivets at both ends and a crimson inlay line across the top block."""
    g = new(3)
    g[0, :] = 5
    g[1, :] = 4
    g[5, :] = 1
    g[4, :] = 2
    g[6, :] = 4
    g[7:10, :] = 3
    g[10, :] = 2
    g[11, :] = 5
    g[12, :] = 4
    g[13:15, :] = 3
    g[15, :] = 1
    g[3, :] = 100
    g[3, 0:2] = 3
    g[3, 14:16] = 3
    g[2, 3] = 6
    g[2, 12] = 6
    g[14, 3] = 6
    g[14, 12] = 6
    g[3, 3] = 101
    g[3, 12] = 101
    return paint(g, ANVIL, {100: "8f1822", 101: "e0525a"})


def arcanum_court_metal():
    """Two stacked brass plates (16 x 8, bevelled), each with an engraved ring rune (a 5 x 5 circle, dark on the upper left and lit on the lower right
    like a cut groove, with a lit dot in the middle) and a rivet at both ends; the old face was a muddy low-contrast band with a blurred arch."""
    g = new(4)
    ring = [".666.", "6...5", "6.7.5", "6...5", ".555."]
    ring = [".111.", "1...6", "1.7.6", "1...6", ".666."]
    for py in (0, 8):
        bevel(g, 0, py, 15, py + 7, 6, 4, 2, corner=3)
        for dy, r in enumerate(ring):
            for dx, ch in enumerate(r):
                if ch != ".":
                    g[py + 1 + dy, 5 + dx] = int(ch)
        for rx in (2, 13):
            g[py + 3, rx] = 7
            g[py + 4, rx] = 2
    return paint(g, ramp("2b1d08", "a8873a", "fff0b0"))


def decor_gold():
    """A framed gilt panel: bevelled plate, an engraved groove, a plain field with one diagonal sheen; it was blotchy camouflage."""
    g = new(5)
    bevel(g, 0, 0, 15, 15, 7, 5, 3, corner=4)
    g[2, 2:14] = 3
    g[2:14, 2] = 3
    g[13, 3:14] = 7
    g[3:14, 13] = 7
    fill(g, 3, 3, 12, 12, 4)
    put(g, [(4, 8), (5, 7), (6, 6), (7, 5), (8, 4)], 6)
    put(g, [(5, 8), (6, 7), (7, 6), (8, 5)], 5)
    return paint(g, ramp("5a3d0c", "e0a02a", "fff6b8"))


def decor_iron():
    """Strap iron: a plain dark plate with two riveted vertical straps (3 px: lit left, body, shade right); it was an unstructured grey mush."""
    g = new(2)
    g[0, :] = 3
    g[15, :] = 1
    for x0 in (2, 10):
        g[:, x0] = 5
        g[:, x0 + 1] = 4
        g[:, x0 + 2] = 3
        g[:, x0 + 3] = 1
        for y in (2, 7, 12):
            g[y, x0 + 1] = 6
            g[y + 1, x0 + 1] = 2
    return paint(g, ramp("15141a", "5c5864", "c4c0cc"))


def shard(g, xc, ytip, ybot, w, tones, lean=0.0, tip=3, tipt=7):
    """A pointed prism: the tip grows to width w over `tip` rows; the columns take `tones` from lit (left) to shade (right); the tip pixel is the highlight."""
    for y in range(ytip, ybot + 1):
        t = y - ytip
        width = w if t >= tip else max(1, int(round(w * (t + 1) / (tip + 1))))
        c = xc + lean * t
        x0 = int(round(c - width / 2.0 + .5))
        for i in range(width):
            tone = tones[min(len(tones) - 1, int(i * len(tones) / width))]
            if 0 <= x0 + i < 16 and 0 <= y < 16:
                g[y, x0 + i] = tone
        if t == 0 and 0 <= x0 < 16:
            g[y, x0] = tipt


def pale_crystal():
    """Quartz points: one tall six-sided column with a pyramid tip and two shorter points leaning out, lit left face, bright centre ridge, shaded right face."""
    g = new(-1)
    shard(g, 3, 6, 15, 4, [5, 6, 4, 3], lean=-.1, tip=3)
    shard(g, 12, 4, 15, 4, [5, 6, 4, 3], lean=.1, tip=3)
    shard(g, 7, 1, 15, 5, [5, 7, 6, 4, 3], tip=3)
    g[15, :] = np.where(g[15, :] >= 0, 2, -1)
    return g


def rime_crystal():
    """Frost icicle fan: five thin dagger shards radiating from one root (a fan of widths 2 and 3, each lit on its left edge, with a white tip)."""
    g = new(-1)
    for xc, yt, yb, w, lean in ((2, 5, 15, 2, .35), (5, 2, 15, 3, .1), (8, 0, 15, 3, 0.0), (11, 3, 15, 3, -.1), (14, 6, 15, 2, -.35)):
        shard(g, xc, yt, yb, w, [6, 4, 3] if w == 3 else [5, 3], lean=lean, tip=4, tipt=7)
    g[14:16, 5:11] = np.where(g[14:16, 5:11] >= 0, 2, 2)
    g[14:16, 3:13] = 2
    g[15, 3:13] = 1
    return g


def void_crystal():
    """Void shards: three tall dark prisms with long sharp tips and a violet edge light on their left face (heights 14, 9 and 6, leaning apart) and one
    detached diamond fragment floating above the gap; tones run from near black to the violet light."""
    g = new(-1)
    shard(g, 3, 8, 15, 3, [5, 3, 2], lean=-.12, tip=4, tipt=6)
    shard(g, 12, 5, 15, 4, [5, 3, 2, 1], lean=.1, tip=5, tipt=6)
    shard(g, 7, 1, 15, 5, [5, 6, 3, 2, 1], lean=0.0, tip=6, tipt=7)
    for x, y, t in ((13, 1, 6), (12, 2, 5), (13, 2, 3), (14, 2, 2), (13, 3, 2)):
        g[y, x] = t
    g[15, :] = np.where(g[15, :] >= 0, 1, -1)
    return g


def ember_crystal():
    """Cinder cluster: a low mound of dark scorched rock with three short amber crystals standing in it, each with a bright core stripe."""
    g = new(-1)
    mound = ["................",
             "................",
             "................",
             "................",
             "................",
             "................",
             "................",
             "................",
             "................",
             "....2...........",
             "..23332....22...",
             ".2333332..23332.",
             "2333433332333332",
             "2344334333334332",
             "1233333333333321",
             "1112222222222111"]
    shard(g, 4, 3, 11, 4, [5, 6, 4, 3], tip=2)
    shard(g, 8, 0, 11, 4, [5, 7, 6, 4], tip=3)
    shard(g, 12, 4, 11, 4, [5, 6, 4, 3], tip=2)
    for y, r in enumerate(mound):
        for x, ch in enumerate(r):
            if ch != ".":
                g[y, x] = 100 + int(ch)
    return g


ROCK = {100: "0e0807", 101: "1c1210", 102: "2e201b", 103: "45322a", 104: "5e463a"}


# ---- round 13 second pass (critic review of 858dd052): new painters ----------------------------------------------------------------------------------
def cells(sites, metric="round", gap=0.0):
    """Weighted periodic Voronoi.  sites: (x, y, r).  Returns label (-1 where the pixel is in a gap or outside every cell), the offset (dx, dy) from the cell
    centre and the cell radius.  A pixel belongs to the cell with the smallest d - r; it is a gap pixel when the runner up is within `gap` of it."""
    n = len(sites)
    sc = np.zeros((n, 16, 16))
    off = np.zeros((n, 2, 16, 16))
    yy, xx = np.mgrid[0:16, 0:16]
    for i, (sx, sy, r) in enumerate(sites):
        dx = (xx + .5 - sx - .5 + 8) % 16 - 8
        dy = (yy + .5 - sy - .5 + 8) % 16 - 8
        d = np.hypot(dx, dy) if metric == "round" else np.maximum(np.abs(dx) * .87 + np.abs(dy) * .5, np.abs(dy))
        sc[i] = d - r
        off[i, 0], off[i, 1] = dx, dy
    order = np.argsort(sc, axis=0)
    best = order[0]
    lab = np.zeros((16, 16), int)
    dxy = np.zeros((16, 16, 2))
    for y in range(16):
        for x in range(16):
            i = best[y, x]
            lab[y, x] = i
            dxy[y, x] = off[i, 0, y, x], off[i, 1, y, x]
            s1, s2 = sc[order[0, y, x], y, x], sc[order[1, y, x], y, x]
            if gap and (s2 - s1 < gap or s1 > 0):
                lab[y, x] = -1
    return lab, dxy


def cloud(seed, terms=5, maxk=3):
    """Smooth periodic noise (a sum of cosines with fixed phases): the soft mottling of a gem mass."""
    rs = np.random.RandomState(seed)
    yy, xx = np.mgrid[0:16, 0:16]
    v = np.zeros((16, 16))
    for _ in range(terms):
        kx, ky = rs.randint(-maxk, maxk + 1), rs.randint(0, maxk + 1)
        if kx == 0 and ky == 0:
            kx = 1
        v += np.cos(2 * np.pi * (kx * xx + ky * yy) / 16 + rs.uniform(0, 6.28)) * rs.uniform(.6, 1.0)
    return v


def quant(v, shares, tones):
    """Split v into len(tones) bands whose pixel counts follow `shares` (darkest band first)."""
    order = np.sort(v.ravel())
    g = np.zeros(v.shape, int)
    acc = 0.0
    edges = []
    for s in shares[:-1]:
        acc += s
        edges.append(order[int(len(order) * acc)])
    for y in range(16):
        for x in range(16):
            b = sum(1 for e in edges if v[y, x] >= e)
            g[y, x] = tones[b]
    return g


def despeckle(g, passes=2):
    """A pixel with no 4-neighbour of its own tone takes the commonest neighbour tone: no lone speckles."""
    for _ in range(passes):
        h = g.copy()
        for y in range(16):
            for x in range(16):
                nb = [g[(y - 1) % 16, x], g[(y + 1) % 16, x], g[y, (x - 1) % 16], g[y, (x + 1) % 16]]
                if g[y, x] not in nb:
                    h[y, x] = max(set(nb), key=nb.count)
        g = h
    return g


OXB = ramp("260a0d", "8a2f26", "e08f6c")


def strigoi_court_metal():
    """Wine-copper tracery plate: two lancet (pointed gothic) arches cut into the plate, each recess dark on its upper left walls and lit on its lower right
    walls (the groove reads as cut, not raised), a calm floor and a lit sill; the rails above and below are bevelled and the pillar between the arches is two
    pixels wide so the wall of tiles reads as a gothic arcade.  The old face was rounded scale lumps that read as cobble."""
    g = new(4)
    g[0, :] = 6
    g[1, :] = 5
    g[14, :] = 3
    g[15, :] = 2
    arch = ["...16...",
            "..1336..",
            ".133336.",
            ".133336.",
            ".133336.",
            ".133336.",
            ".133336.",
            ".133336.",
            ".133336.",
            ".133336.",
            ".133336.",
            ".166666."]
    for ox in (0, 8):
        for dy, r in enumerate(arch):
            for dx, ch in enumerate(r):
                if ch != ".":
                    g[2 + dy, ox + dx] = int(ch)
    for ox in (0, 8):
        g[3:6, ox + 3:ox + 5] = np.where(g[3:6, ox + 3:ox + 5] == 3, 4, g[3:6, ox + 3:ox + 5])   # a lighter crown in the point of the arch
    g[2:14, 7] = 5
    g[2:14, 15] = 3
    g[2:14, 0] = 5
    g[2:14, 8] = 4
    return paint(g, OXB)


def vermilion_block():
    """Cut cinnabar: a flat 10 x 10 table surrounded by four 2 px bevel facets like a gem seen from above (top lit 6, left 5, right 3, bottom 2), a thin
    dark joint around the tile and one glint on the table; vanilla's copper block is a flat plate with a diagonal sheen, this is a faceted slab and needs no rivets."""
    g = new(1)
    for y in range(1, 15):
        for x in range(1, 15):
            u, v = x - 7.5, y - 7.5
            if max(abs(u), abs(v)) <= 4.5:
                t = 4
                if abs(u) >= 4.5 or abs(v) >= 4.5:
                    t = 5 if (u < 0 or v < 0) else 3
            elif abs(v) > abs(u):
                t = 6 if v < 0 else 2
            elif abs(v) == abs(u):
                t = 4
            else:
                t = 5 if u < 0 else 3
            g[y, x] = t
    g[0, :] = 2
    g[:, 0] = 2
    for x, y in ((4, 7), (5, 6), (6, 5), (7, 4)):                    # one diagonal sheen across the table, like vanilla copper's
        g[y, x] = 6
    for x, y in ((5, 7), (6, 6), (7, 5), (6, 7), (7, 6), (7, 7)):
        g[y, x] = 5
    g[5, 5] = 7
    return paint(g, CINNA)


def raw_silver_block():
    """Raw silver ore: ten rounded nuggets of dull blue-grey rock of different sizes (domes lit on the upper left, shaded on the lower right, a dark seam
    where two meet) and two short bright silver veins cut across the lit nuggets.  Vanilla's raw iron block is the same kind of lumpy mass; the old face was
    angular facets with white diagonal lines, which read as cracked glass."""
    sites = [(2, 3, 3.4), (9, 1, 3.0), (13, 5, 3.0), (6, 7, 3.6), (11, 11, 3.6), (2, 11, 3.2), (7, 14, 2.6), (14, 14, 2.2), (0, 7, 2.2), (5, 0, 2.0)]
    lab, d = cells(sites)
    g = new(3)
    for y in range(16):
        for x in range(16):
            r = sites[lab[y, x]][2]
            dx, dy = d[y, x]
            s = -(dx * .6 + dy * .8) / r
            t = 6 if s > .5 else (5 if s > .0 else (4 if s > -.5 else 3))
            if lab[(y - 1) % 16, x] != lab[y, x] or lab[y, (x - 1) % 16] != lab[y, x]:
                t = 2
            elif lab[(y + 1) % 16, x] != lab[y, x] or lab[y, (x + 1) % 16] != lab[y, x]:
                t = min(t, 3)
            g[y, x] = t
    for x, y in ((4, 2), (5, 1), (6, 7), (7, 6), (8, 5)):
        g[y, x] = 7 if (x, y) in ((5, 1), (7, 6)) else 6
    return paint(g, ramp("1c2335", "7a87a2", "f2f6ff"))


def blood_cauldron_top():
    """The model samples only the 2 px frame (x 0..1, 14..15, y 0..1, 14..15): cast iron like the wall and the bowl, a lit outer lip at the upper left, a
    shaded one at the lower right, one rivet at each corner and four small crimson inlays (one at the middle of each side) as the only accent.  No gilt: the old gold rim fought the
    iron of the rest of the cauldron.  The 12 x 12 middle stays clear like vanilla's."""
    g = new(-1)
    fill(g, 0, 0, 15, 15, 3)
    fill(g, 3, 3, 12, 12, -1)
    g[0, 0:15] = 5
    g[0:15, 0] = 5
    g[1, 1:15] = 4
    g[1:15, 1] = 4
    g[15, 1:16] = 1
    g[1:16, 15] = 1
    g[14, 2:15] = 2
    g[2:15, 14] = 2
    g[2, 2:14] = 3
    g[2:14, 2] = 3
    g[13, 2:14] = 2
    g[2:14, 13] = 2
    for x, y in ((7, 1), (8, 1), (7, 14), (8, 14), (1, 7), (1, 8), (14, 7), (14, 8)):      # four small inlays of blood, one at the middle of each side
        g[y, x] = 100 if (x + y) % 2 else 101
    for x, y in ((1, 1), (14, 1), (1, 14), (14, 14)):
        g[y, x] = 6
    g[0, 15] = 3
    g[15, 0] = 3
    return paint(g, CAULD, {100: "8f1822", 101: "6a0f19"})


def sanguine_anvil_top():
    """The striking face (the model samples x 3 to 12 over the full length): forged iron with vertical hammer grain in three tones, like vanilla's anvil
    top, a bevelled rim and one thin crimson blood channel down the middle with a bright pair at each end."""
    g = new(-1)
    for c in range(3, 13):
        for y in range(16):
            g[y, c] = 3 + ((c * 7 + (y + c * 5) // 5 * 3) % 3)
    g[0, 3:13] = 5
    g[1, 4:12] = np.where(g[1, 4:12] > 4, 4, g[1, 4:12])
    g[0:15, 3] = 6
    g[1:15, 4] = np.where(g[1:15, 4] < 5, 4, g[1:15, 4])
    g[0:15, 12] = 2
    g[1:15, 11] = np.where(g[1:15, 11] > 3, 3, g[1:15, 11])
    g[15, 3:13] = 1
    g[14, 4:12] = np.where(g[14, 4:12] > 3, 3, g[14, 4:12])
    g[0, 3] = 6
    g[15, 3], g[15, 12] = 1, 1
    g[3:13, 7] = 100
    g[3:13, 8] = np.where(g[3:13, 8] > 3, 3, g[3:13, 8])
    g[3, 7], g[12, 7] = 102, 102
    g[4, 7], g[11, 7] = 101, 101
    return paint(g, ANVIL, {100: "6a0f19", 101: "b8303a", 102: "e0525a"})


def decor_brass():
    """Bossed brass: a bevelled plate with a big domed boss in the middle (lit cap, a shadow cast to the lower right) and a rivet in each corner; the old face
    was two rivet strips, a near copy of arcanum_court_metal without the rune."""
    g = new(4)
    bevel(g, 0, 0, 15, 15, 6, 4, 2, corner=3)
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            d = np.hypot(dx, dy)
            if d <= 4.2:
                s = -(dx * .6 + dy * .8) / 4.2
                g[y, x] = 7 if s > .78 else (6 if s > .3 else (5 if s > -.15 else (4 if s > -.55 else 3)))
                if d > 3.4 and s < -.1:
                    g[y, x] = 2
            elif d <= 5.2 and dx + dy > 0.8:
                g[y, x] = 2
    for rx, ry in ((2, 2), (13, 2), (2, 13), (13, 13)):
        g[ry, rx] = 7 if rx < 8 else 6
        g[ry + 1, rx + 1] = 2 if rx < 8 else g[ry + 1, rx + 1]
    return paint(g, ramp("2c1a08", "b6842a", "fff0a6"))


def decor_bronze():
    """Chevron bronze: a bevelled plate with two stacked V ridges (3 px: lit upper edge, body, shade lower edge, pointing down) like a sergeant's stripes cast
    in the metal; the old face was four lumpy studs.  Nothing else on the plate."""
    g = new(3)
    bevel(g, 0, 0, 15, 15, 5, 3, 1, corner=2)
    for band in (1, 9):
        for x in range(1, 15):
            k = int(abs(x - 7.5) - .5) // 1
            k = min(k, 6)
            y0 = band + k // 1
            for i, t in enumerate((6, 5, 2)):
                y = y0 + i
                if 1 <= y <= 14:
                    g[y, x] = t
    return paint(g, ramp("2a1608", "a8702c", "ffe8a8"))


def gore_iron():
    """Gibbet cage iron: a dark riveted plate crossed by two diagonal straps (3 px: lit, body, shade) from corner to corner, so the wall of tiles shows a wide
    diamond lattice instead of a dense mesh; a rivet at each crossing, a black shadow on the plate under the straps and a blood stain weeping from the middle
    rivet.  The old face was a close chain-link."""
    g = new(2)
    st = np.zeros((16, 16), bool)
    for y in range(16):
        for x in range(16):
            a = (x - y) % 16
            b = (x + y) % 16
            ina = a in (15, 0, 1)
            inb = b in (15, 0, 1)
            if inb:
                g[y, x] = {15: 5, 0: 4, 1: 3}[b]
                st[y, x] = True
            if ina:
                g[y, x] = {15: 3, 0: 4, 1: 5}[a]
                st[y, x] = True
    for y in range(16):
        for x in range(16):
            if not st[y, x] and (st[y, (x - 1) % 16] or st[(y - 1) % 16, x]):
                g[y, x] = 1
    for x, y in ((0, 0), (8, 8)):
        g[y, x] = 7
        for dx, dy in ((1, 0), (0, 1), (1, 1)):
            g[(y + dy) % 16, (x + dx) % 16] = 2
    for i, y in enumerate((9, 10, 11, 12)):
        g[y, 8] = 100 + min(i, 2)
    g[9, 9] = 100
    return paint(g, ramp("0b0a0d", "4c4854", "c4c0cc"), {100: "8f1822", 101: "6a0f19", 102: "3a0a10"})


# ---- vein_crystal cluster: crossed fangs ----------------------------------------------------------------------------------------------------------------
def vein_crystal(pulse=0.0):
    """Blood fangs: two long curved shards crossing like a pair of fangs (one from the lower left leaning right, one from the lower right leaning left), a short
    upright shard in the fork and a low stub on each side; nothing like pale quartz's tall centre column, and the pair of fangs is the vampire sign."""
    g = new(-1)
    shard(g, 12, 0, 15, 5, [5, 6, 4, 3, 2], lean=-.66, tip=4, tipt=7)
    shard(g, 3, 2, 15, 5, [5, 6, 4, 3, 2], lean=.6, tip=4, tipt=7)
    shard(g, 8, 8, 15, 4, [6, 7, 4, 3], lean=0.0, tip=3, tipt=7)
    shard(g, 1, 10, 15, 3, [5, 4, 3], lean=-.1, tip=3, tipt=6)
    shard(g, 14, 11, 15, 3, [5, 4, 3], lean=.1, tip=3, tipt=6)
    g[15, :] = np.where(g[15, :] >= 0, 1, -1)
    return g


# ---- crystal blocks ---------------------------------------------------------------------------------------------------------------------------------------
def rime_crystal_block():
    """Glacier ice: a soft mass in three frost blues (vanilla's packed ice is the same calm cloud) cut by one long slanting fissure (a dark line with a lit lip
    on its lower right) and a short branch, the lips flashing white at three points.  No repeating teeth: the old face was a row of icicles that tiled like a zigzag print."""
    v = cloud(11, 4, 2)
    g = despeckle(quant(v, [.34, .46, .20], [2, 3, 4]))
    main = [(14, 0), (13, 1), (13, 2), (12, 3), (11, 3), (11, 4), (10, 5), (9, 6), (9, 7), (8, 8), (7, 9), (6, 9), (6, 10), (5, 11), (4, 12), (4, 13), (3, 14), (2, 15)]
    branch = [(11, 4), (12, 5), (13, 5), (14, 6), (15, 7)]
    for x, y in main + branch:
        g[y, x] = 1
    for x, y in main + branch:
        if g[y, (x + 1) % 16] != 1:
            g[y, (x + 1) % 16] = 6
    for x, y in ((12, 3), (8, 8), (4, 12)):
        g[y, (x + 1) % 16] = 7
    return g


def void_crystal_block():
    """Void shard mosaic: nine tight, irregular shards of near black violet with no seam lines (neighbours differ by one tone), two shards catching a violet
    light and one bright pin point; vanilla's amethyst block is also an unseamed crystal mass.  The old face was a grid of identical pyramids (studded leather)."""
    sites = [(2, 2, 0), (8, 1, 0), (13, 3, 0), (5, 7, 0), (11, 8, 0), (1, 11, 0), (7, 12, 0), (13, 13, 0), (4, 15, 0)]
    lab, d = cells(sites)
    tones = [3, 2, 4, 2, 3, 4, 2, 5, 3]
    g = new(2)
    for y in range(16):
        for x in range(16):
            g[y, x] = tones[lab[y, x]]
    g[3, 3], g[3, 2], g[2, 3] = 6, 5, 5
    g[8, 12] = 7
    g[9, 12], g[8, 11] = 5, 5
    return g


def vein_crystal_block():
    """Blood ruby: a dark ruby mass mottled in four tones like a gem seen into (the soft cloud of vanilla's amethyst block), one bright vessel running slowly
    across the tile and wrapping the edges (no branches, so the wall shows calm parallel veins instead of a net); the old face was pink cracks on flat red that read as cracked clay."""
    v = cloud(5, 5, 3)
    g = despeckle(quant(v, [.34, .40, .22, .04], [1, 2, 3, 4]), 3)
    H = [5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 9, 8, 7, 6]
    for x, y in enumerate(H):
        g[y, x] = 6
    g[7, 5] = 7
    g[8, 6] = 7
    return g


def ember_crystal_block():
    """Amber in cinder: six irregular hexagonal amber crystals of different sizes set in a dark cinder matrix (each cut by a diagonal, lit upper left and shaded
    lower right, with a molten pale core), so it reads as gems in slag instead of the old regular honeycomb of orange bubbles."""
    sites = [(3, 3, 3.6), (11, 2, 3.0), (8, 8, 3.6), (14, 9, 2.6), (2, 12, 3.2), (9, 14, 2.6)]
    lab, d = cells(sites, metric="hex", gap=0.9)
    rock = despeckle(quant(cloud(3, 3, 2), [.62, .38], [100, 101]))
    g = new(100)
    for y in range(16):
        for x in range(16):
            if lab[y, x] < 0:
                g[y, x] = rock[y, x]
                continue
            r = sites[lab[y, x]][2]
            dx, dy = d[y, x]
            s = dx * .5 + dy * .5
            t = 5 if s < -.9 else (4 if s < .9 else 3)
            if np.hypot(dx, dy) < .8:
                t = 6
            g[y, x] = t
    for cx, cy, r in sites:
        g[cy % 16, cx % 16] = 7
    return g


EMBER_BLOCK = ramp("3a0e06", "c0480c", "ffe29a")


RAMPS = {
    "pale_crystal": ramp("2a3560", "8ea6dc", "ffffff"), "rime_crystal": ramp("0e2f46", "3a9cc4", "f2ffff"),
    "vein_crystal": ramp("260208", "a01428", "ff6a64"), "void_crystal": ramp("0b0418", "5a2a96", "e2c4ff"),
    "ember_crystal": ramp("4a1604", "e0701a", "fff0a8"),
}
CLUSTERS = {"pale_crystal": pale_crystal, "rime_crystal": rime_crystal, "vein_crystal": vein_crystal, "void_crystal": void_crystal, "ember_crystal": ember_crystal}


def cluster_rgba(name, lift=0.0):
    g = CLUSTERS[name]()
    r = RAMPS[name]
    if lift:
        r = ["%02x%02x%02x" % tuple(int(min(255, v + (255 - v) * lift)) for v in hexc(h)) for h in r]
    return g, paint(g, r, ROCK if name == "ember_crystal" else None)


def cluster_emission(g):
    """alpha 254 on tones 4 and up, 150 on the darker body, clear where the sprite is clear; smoothness 235 as the old companions."""
    s = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        for x in range(16):
            v = int(g[y, x])
            if v < 0 or v >= 100:
                continue
            s[y, x] = (235, 10, 0, 254 if v >= 4 else 150)
    return s


TEX = {
    "draugr_court_metal": draugr_court_metal, "strigoi_court_metal": strigoi_court_metal, "dawn_court_metal": dawn_court_metal,
    "silver_block": silver_block, "moonsteel_block": moonsteel_block, "vermilion_block": vermilion_block,
    "blood_cauldron_top": blood_cauldron_top, "blood_cauldron_side": blood_cauldron_side, "blood_cauldron_inner": blood_cauldron_inner,
    "blood_cauldron_bottom": blood_cauldron_bottom, "blood_cauldron_content": blood_cauldron_content,
    "sanguine_anvil_body": sanguine_anvil_body, "sanguine_anvil_top": sanguine_anvil_top,
    "arcanum_court_metal": arcanum_court_metal, "raw_silver_block": raw_silver_block, "decor_brass": decor_brass, "decor_bronze": decor_bronze,
    "decor_gold": decor_gold, "decor_iron": decor_iron, "gore_iron": gore_iron,
}
for _n in CLUSTERS:
    TEX[_n] = (lambda n=_n: cluster_rgba(n)[1])


# ------------------------------------------------------------------ crystal blocks: each its own structure
def pale_crystal_block():
    """Quartz columns: four 4 px prisms (lit left face, bright ridge, body, shaded right face) standing side by side, each with a growth step (a dark line and a
    lit lip under it) at its own height, so the columns never line up."""
    g = new(0)
    cols = [5, 6, 4, 3]
    steps = [2, 9, 5, 12]
    for c in range(4):
        for i, t in enumerate(cols):
            g[:, c * 4 + i] = t
        y = steps[c]
        g[y, c * 4:c * 4 + 4] = 3
    return g


CRYSTAL_BLOCKS = {
    "pale_crystal_block": (pale_crystal_block, ramp("2a3560", "8ea6dc", "ffffff"), .26),
    "rime_crystal_block": (rime_crystal_block, ramp("0e2f46", "3a9cc4", "f2ffff"), .26),
    "void_crystal_block": (void_crystal_block, ramp("0b0418", "5a2a96", "e2c4ff"), .26),
    "vein_crystal_block": (vein_crystal_block, ramp("2a0309", "c4243a", "ffc0b8"), .24),
    "ember_crystal_block": (ember_crystal_block, ramp("3a0e06", "c0480c", "ffe29a"), .27),
}


def block_companions(name, rgb, out):
    """The emission files of a crystal block, from the new tones as tex_crystal.py did: the brightest `share` of the pixels is the full bright overlay (the
    _glow texture and its _glow_s, 254), the next 36 percent emit at 190, the rest at 110 (ember: only the overlay glows)."""
    share = CRYSTAL_BLOCKS[name][2]
    L = rgb[..., 0] * .299 + rgb[..., 1] * .587 + rgb[..., 2] * .114
    order = np.sort(L.ravel())
    top = order[int(len(order) * (1 - share))]
    mid = order[int(len(order) * (1 - share - .36))]
    ember = name == "ember_crystal_block"
    s = np.zeros((16, 16, 4), np.uint8)
    gl = np.zeros((16, 16, 4), np.uint8)
    gs = np.zeros((16, 16, 4), np.uint8)
    s[..., 0], s[..., 1] = (120 if ember else 235), 10
    for y in range(16):
        for x in range(16):
            if L[y, x] >= top:
                s[y, x, 3] = 254 if not ember else (254 if L[y, x] >= order[int(len(order) * .96)] else 190)
                gl[y, x] = (*rgb[y, x, :3], 255)
                gs[y, x] = (120, 10, 0, s[y, x, 3])
            elif not ember:
                s[y, x, 3] = 190 if L[y, x] >= mid else 110
    Image.fromarray(s).save(out / f"{name}_s.png")
    Image.fromarray(gl).save(out / f"{name}_glow.png")
    Image.fromarray(gs).save(out / f"{name}_glow_s.png")


BLOCK_SPECIAL = {"ember_crystal_block": {100: "120a08", 101: "251612"}}
for _n, (_f, _r, _sh) in CRYSTAL_BLOCKS.items():
    TEX[_n] = (lambda f=_f, r=_r, n=_n: paint(f(), r, BLOCK_SPECIAL.get(n)))


def write_vein(out):
    """The ruby cluster is animated (ten frames, 3 ticks each, interpolated, vein_crystal.png.mcmeta): the same shards, the lit tones breathing."""
    frames, emis = [], []
    for k in range(10):
        lift = .2 * (.5 - .5 * np.cos(2 * np.pi * k / 10))
        g, a = cluster_rgba("vein_crystal", lift)
        frames.append(a)
        emis.append(cluster_emission(g))
    Image.fromarray(np.concatenate(frames, 0), "RGBA").save(out / "vein_crystal.png")
    Image.fromarray(np.concatenate(emis, 0), "RGBA").save(out / "vein_crystal_s.png")
    print("wrote vein_crystal (10 frames)")


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    names = a or list(TEX)
    for n in names:
        if n == "vein_crystal":
            write_vein(out)
            continue
        arr = TEX[n]()
        Image.fromarray(arr, "RGBA").save(out / f"{n}.png")
        if n in CRYSTAL_BLOCKS:
            block_companions(n, arr, out)
        if n in CLUSTERS:
            Image.fromarray(cluster_emission(CLUSTERS[n]()), "RGBA").save(out / f"{n}_s.png")
        print("wrote", n)


if __name__ == "__main__":
    main()
