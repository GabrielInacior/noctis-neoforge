"""Silhouette pass over the HUD icons, run after tools/ui_lines.py (see tools/generate.py).

  python tools/icons_pass.py            rewrite sigils_<line>.png (the 15 innate power sigils, columns 20..24)
                                        and post-process arts.png, then write docs/gallery/hud-icons-0.3.png

The sigils reuse the role system of ui_lines.ROLES, so every bloodline still paints the same drawing with
its own materials.  Each cell below is hand toned: the role letter picks the material and the tone is
lifted when a bloodline's ramp would sink into the dark quick-cast socket, so the silhouette survives in
all thirteen colours.  Nothing here edits the generators others touch; it patches ui_lines.SIGIL in memory.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ui_lines as U  # noqa: E402
from atelier import ROOT  # noqa: E402
from ui import Glyph, _set, R, rgb  # noqa: E402
from PIL import Image  # noqa: E402

LUM_FLOOR = {1: 24, 2: 52, 3: 82, 4: 112, 5: 140}
LUM_CEIL = {1: 70, 2: 110, 3: 150, 4: 190, 5: 256}
LEG = {'1': ('P', 1), '2': ('P', 2), '3': ('P', 3), '4': ('P', 4), '5': ('P', 5),
       'a': ('M', 5), 'b': ('M', 4), 'c': ('M', 3), 'd': ('M', 2),
       'e': ('S', 5), 'f': ('S', 4), 'g': ('S', 3), 'h': ('S', 2),
       'q': ('F', 5), 'r': ('F', 4), 's': ('F', 3), 't': ('F', 2),
       'x': ('X', 5), 'y': ('X', 4), 'z': ('X', 3),
       'w': ('W', 5), 'v': ('W', 4), 'u': ('W', 3),
       'o': ('O', 5), 'p': ('O', 3), 'k': ('D', 3), 'j': ('D', 2), 'l': ('L', 4), 'm': ('L', 3), 'n': ('L', 2)}


def lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


# global role letters -> keyof() keys of ui_lines (P M S F X W D I L B O)


class Canvas:
    """16x16 cells of (role, tone, region, bevel).  Shapes are rasterised from continuous coordinates
    (pixel centres at +.5), later shapes paint over earlier ones, and a bevel pass lights the top-left
    edge of every region and shades its bottom-right edge, the way the vanilla sprites are lit."""

    def __init__(self):
        self.c = [[None] * 16 for _ in range(16)]
        self.n = 0

    # ---- masks
    @staticmethod
    def poly(pts):
        out = set()
        for y in range(16):
            for x in range(16):
                px, py, inside, j = x + .5, y + .5, False, len(pts) - 1
                for i in range(len(pts)):
                    xi, yi = pts[i]
                    xj, yj = pts[j]
                    if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi) + xi:
                        inside = not inside
                    j = i
                if inside:
                    out.add((x, y))
        return out

    @staticmethod
    def disc(cx, cy, r, ry=None):
        ry = ry or r
        return {(x, y) for y in range(16) for x in range(16)
                if ((x + .5 - cx) / r) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1}

    @staticmethod
    def seg(x0, y0, x1, y1, w=1.0):
        out = set()
        dx, dy = x1 - x0, y1 - y0
        ll = dx * dx + dy * dy or 1
        for y in range(16):
            for x in range(16):
                t = max(0, min(1, ((x + .5 - x0) * dx + (y + .5 - y0) * dy) / ll))
                if math.hypot(x + .5 - x0 - t * dx, y + .5 - y0 - t * dy) <= w / 2:
                    out.add((x, y))
        return out

    @staticmethod
    def rect(x0, y0, x1, y1):
        return {(x, y) for y in range(16) for x in range(16) if x0 <= x < x1 and y0 <= y < y1}

    # ---- painting
    def put(self, mask, role, tone, bevel=True):
        self.n += 1
        for x, y in mask:
            self.c[y][x] = [role, tone, self.n, bevel]
        return mask

    def px(self, x, y, role, tone):
        self.n += 1
        self.c[y][x] = [role, tone, self.n, False]

    def erase(self, mask):
        for x, y in mask:
            self.c[y][x] = None

    def finish(self, g, k):
        key = U.keyof(k)
        out = {}
        for y in range(16):
            for x in range(16):
                v = self.c[y][x]
                if not v:
                    continue
                role, tone, rid, bevel = v
                if bevel:
                    def other(i, j):
                        u = self.c[y + j][x + i] if 0 <= x + i < 16 and 0 <= y + j < 16 else None
                        return not u or u[2] != rid
                    lit = other(0, -1) or other(-1, 0)
                    dark = other(0, 1) or other(1, 0)
                    tone = tone + 1 if lit and not dark else tone - 1 if dark and not lit else tone
                out[x, y] = (role, max(1, min(5, tone)))
        for (x, y), (role, tone) in out.items():
            mat = key[role]
            ramp = R[mat]
            t, floor = tone, LUM_FLOOR[tone]
            while t > 1 and lum(rgb(ramp[t])) > LUM_CEIL[tone]:
                t -= 1
            while t < 5 and lum(rgb(ramp[t])) < floor:
                t += 1
            _set(g, x, y, mat, t, 'c%d_%d' % (x, y))


def arc(cx, cy, r0, r1, a0, a1, taper=None, step=1.0):
    """Cells of an arc band (degrees, y down).  taper(t) -> (inner, outer) override, t runs 0..1."""
    out = set()
    n = max(2, int(abs(a1 - a0) / step))
    for i in range(n + 1):
        t = i / n
        a = math.radians(a0 + (a1 - a0) * t)
        ri, ro = taper(t) if taper else (r0, r1)
        r = ri
        while r <= ro + 1e-6:
            x, y = int(math.floor(cx + math.cos(a) * r)), int(math.floor(cy + math.sin(a) * r))
            if 0 <= x < 16 and 0 <= y < 16:
                out.add((x, y))
            r += .25
    return out


def rot(pts, deg, cx=0.0, cy=0.0, ox=0.0, oy=0.0):
    a = math.radians(deg)
    return [(ox + cx + (x - cx) * math.cos(a) - (y - cy) * math.sin(a), oy + cy + (x - cx) * math.sin(a) + (y - cy) * math.cos(a))
            for x, y in pts]




def mir(pts):
    return [(16 - x, y) for x, y in pts]


SIG = {}


def sig(pact, i):
    def reg(f):
        SIG[(pact, i)] = f
        return f
    return reg


def ascii_put(c, rows, ox=0, oy=0):
    """Paint rows in the legend of tools/icons_pass.LEG onto the canvas (no bevel, hand toned)."""
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                role, tone = LEG[ch]
                c.px(x + ox, y + oy, role, tone)


# ================================================================ vampires
@sig(1, 20)
def blood_tide(c):
    """Blood Tide: a wave curling over a hollow, foam on the lip, droplets flung ahead."""
    wave = [(1, 14.8), (1, 11.8), (3.8, 11), (6.6, 10.2), (7.8, 8.4), (7.2, 6.6), (6, 5.6), (4.6, 5.4), (3.2, 6), (1.8, 6.8),
            (1, 5), (1.6, 3.2), (3.4, 1.8), (6, 1.2), (9, 1.8), (12, 4), (14.4, 7.4), (15, 10.5), (15, 14.8)]
    c.put(c.poly(wave), 'P', 3)
    c.put(c.poly([(8.6, 6), (11, 6.4), (13.4, 8.6), (14.4, 10.6), (11, 9.6), (9, 8)]), 'P', 4, False)
    c.put(c.rect(1, 12.6, 15, 14.8), 'P', 2, False)
    for x0, x1, y in ((3, 6, 12), (8, 11, 11), (12, 14, 13)):
        c.put(c.rect(x0, y, x1, y + 1), 'P', 5, False)
    for x, y in ((6, 1), (7, 1), (8, 1), (9, 2), (10, 2), (11, 3), (12, 4), (4, 2), (3, 2), (2, 3), (1, 5), (2, 6),
                 (7, 2), (13, 5), (4, 5), (3, 6)):
        c.px(x, y, 'O', 5)
    for x, y in ((5, 8), (3, 9), (4, 7)):
        c.px(x, y, 'O', 4)


@sig(1, 21)
def night_rush(c):
    """Night Rush: a bat flying right with its wings swept back, three speed streaks behind it."""
    wing = [(8.6, 4.8), (6.6, 3.2), (4, 2.8), (4.3, 7.4), (5.6, 6.0), (6.2, 8.8), (7.6, 7.0), (8.4, 9)]
    c.put(c.poly(wing), 'S', 3)
    c.put(c.poly([(19 - x, y) for x, y in wing]), 'S', 3)
    c.put(c.poly([(8.6, 5), (10.4, 5), (10.7, 8), (9.5, 10.2), (8.3, 8)]), 'S', 4)
    c.put(c.disc(9.5, 4.3, 1.6), 'S', 4)
    c.put(c.poly([(8, 3.4), (8.3, 1.1), (9.1, 3)]), 'S', 4)
    c.put(c.poly([(19 - x, y) for x, y in [(8, 3.4), (8.3, 1.1), (9.1, 3)]]), 'S', 4)
    c.px(8, 4, 'P', 5)
    c.px(10, 4, 'P', 5)
    for y, x0, x1 in ((5, 0, 3), (8, 1, 3), (11, 0, 4)):
        for x in range(x0, x1):
            c.px(x, y, 'P', 5 if x == x1 - 1 else 4)


@sig(1, 22)
def gloom(c):
    """Gloom: a crescent moon veiled by three drifting strands of mist."""
    c.put(c.disc(6, 6, 5.8) - c.disc(8.6, 5.2, 4.2), 'M', 4)
    for k, (y0, x0, x1, ph) in enumerate(((9.6, 3, 15, 0.3), (12.2, 1, 13, 2.0), (14.4, 4, 15, 4.0))):
        m = set()
        for x in range(x0, x1):
            y = y0 + .6 * math.sin(x * .9 + ph)
            m |= c.disc(x + .5, y, .85, .8)
        c.put(m, 'S', 4 if k != 1 else 3)


@sig(1, 23)
def crimson_ward(c):
    """Crimson Ward: a kite shield, the blood drop dead centre on its axis."""
    shield = c.poly([(2, 1.2), (14, 1.2), (14, 8), (12.6, 10.4), (8, 14.8), (3.4, 10.4), (2, 8)])
    c.put(shield, 'M', 4)
    face = c.poly([(3, 2.2), (13, 2.2), (13, 8), (11.8, 9.8), (8, 13.4), (4.2, 9.8), (3, 8)])
    c.put(face, 'P', 3)
    drop = c.poly([(8, 3), (10.6, 7), (10.6, 8.4), (9.6, 9.6), (6.4, 9.6), (5.4, 8.4), (5.4, 7)]) | c.disc(8, 7.9, 2.6)
    c.put(drop, 'O', 5)
    c.px(7, 7, 'P', 4)


@sig(1, 24)
def soul_harvest(c):
    """Soul Harvest: a long scythe, a wisp of soul rising beside its blade."""
    c.put(c.seg(2.5, 14.4, 10.2, 4.4, 1.7), 'L', 4)
    blade = c.poly([(8.6, 4.6), (10.4, 2.2), (13, 1.2), (15, 3.4), (15, 7), (13.4, 10.6), (13.2, 6.8), (12, 4.8), (10.4, 5.2)])
    c.put(blade, 'M', 4)
    c.put(c.rect(8, 4, 10, 6), 'M', 3)
    wisp = c.disc(11, 12, 1.7) | c.poly([(11.8, 10.6), (14.6, 14.8), (10.6, 13.6)])
    c.put(wisp, 'X', 5, False)
    c.px(10, 11, 'O', 5)
    c.px(4, 6, 'X', 4)
    c.px(2, 9, 'X', 3)


# ================================================================ werewolves
@sig(2, 20)
def rending_howl(c):
    """Rending Howl: a wolf head raised in a howl, sound arcs rolling off the muzzle."""
    c.put(c.seg(3.2, 11, 2.2, 15, 4.8), 'F', 3)
    c.put(c.poly([(1.2, 8.4), (1.5, 1.6), (5.7, 5.6)]), 'F', 4)
    c.put(c.disc(4.8, 8.8, 3.3), 'F', 4)
    c.put(c.seg(5.4, 8.2, 10.2, 3.2, 2.8), 'F', 4)
    c.put(c.seg(6.4, 11.6, 11.2, 8.2, 1.8), 'F', 3)
    for x, y in ((8, 6), (7, 7)):
        c.px(x, y, 'W', 5)
    c.px(9, 8, 'W', 5)
    c.px(4, 7, 'X', 5)
    c.px(10, 3, 'D', 2)
    for r in (3.0, 5.2):
        c.put(arc(10.4, 6.4, r, r + 1.0, -80, -8), 'P', 5 if r < 4 else 4, False)


@sig(2, 21)
def pounce(c):
    """Pounce: a paw print with three claw gashes raking away from it."""
    c.put(c.poly([(3, 10), (8, 10), (8.8, 12.6), (7.2, 14.8), (3.8, 14.8), (2.2, 12.6)]), 'F', 4)
    for cx, cy in ((1.7, 8.2), (3.7, 6.4), (6.7, 6.4), (8.9, 8.2)):
        c.put(c.disc(cx, cy, 1.25, 1.6), 'F', 4)
    for i in range(3):
        c.put(c.seg(15 - 2.4 * i, .8, 11.6 - 2.4 * i, 8.4, 1.15), 'P', 5, False)
        c.px(int(14.4 - 2.4 * i), 1, 'O', 5)


@sig(2, 22)
def frost_roar(c):
    """Frost Roar: a wolf head roaring at the viewer, the maw wide, frost breath pouring out."""
    ascii_put(c, """
................
.rr..........rr.
.rrr........rrr.
.rrrrrrrrrrrrrr.
..rrrrrrrrrrrr..
.rrxxrrrrrrxxrr.
.rrrrrrrrrrrrrr.
.rrwjjjjjjjjwrr.
.rrjwjwjjwjwjrr.
..rjjjjjjjjjjr..
..rrwjj44jjwrr..
...rrwjjjjwrr...
....rrrrrrrr....
..5..5.55.5..5..
.5.55.5..5.55.5.
................""".strip('\n').split('\n'))


@sig(2, 23)
def iron_hide(c):
    """Iron Hide: a studded round hide shield, three claw scars torn across its face."""
    c.put(c.disc(8, 8, 7), 'M', 4)
    c.put(c.disc(8, 8, 5.6), 'F', 3)
    for i in (-1, 0, 1):
        o = i * 2.6
        c.put(c.seg(3.8 + o, 3.2, 8.6 + o, 12.6, .9), 'D', 1, False)
    for i in (-1, 0, 1):
        o = i * 2.6
        for y in (4, 7, 10):
            x = int(3.8 + o + (y - 3.2) * .51) + 1
            c.px(x, y, 'F', 5)
    for x, y in ((8, 1), (8, 14), (1, 8), (14, 8), (3, 3), (12, 3), (3, 12), (12, 12)):
        c.px(x, y, 'M', 5)
    c.put(c.disc(8, 8, 1.6), 'M', 4)


@sig(2, 24)
def moonquake(c):
    """Moonquake: a crescent hanging over a slab of ground split by a glowing fault."""
    c.put(c.disc(6, 5.2, 5.2) - c.disc(9.2, 3.8, 4.4), 'M', 4)
    c.put(c.poly([(1, 11.4), (4, 11), (7, 11.4), (7.6, 15), (1, 15)]), 'F', 3)
    c.put(c.poly([(8.6, 10.4), (12, 10), (15, 10.6), (15, 15), (8.4, 15)]), 'F', 4)
    c.put(c.poly([(7, 11.4), (8.6, 10.4), (8.4, 15), (7.6, 15), (7.8, 13.2)]), 'P', 5, False)
    c.put(c.poly([(7.2, 15), (8.6, 15), (8, 12), (7.4, 11.6)]), 'P', 4, False)
    for x, y in ((6, 8), (10, 7), (12, 5), (13, 8)):
        c.put(c.rect(x, y, x + 2, y + 1) if x in (10, 12) else c.rect(x, y, x + 1, y + 1), 'F', 4)


# ================================================================ hunters
@sig(3, 20)
def sunburst(c):
    """Sunburst: a small bright sun with long sharp rays, longest at the cardinals."""
    for a in range(0, 360, 45):
        r = 7.9 if a % 90 == 0 else 6.7
        t = math.radians(a)
        tip = (8 + math.cos(t) * r, 8 + math.sin(t) * r)
        b0 = (8 + math.cos(t - .30) * 3.0, 8 + math.sin(t - .30) * 3.0)
        b1 = (8 + math.cos(t + .30) * 3.0, 8 + math.sin(t + .30) * 3.0)
        c.put(c.poly([b0, tip, b1]), 'P', 5 if a % 90 == 0 else 4, False)
    c.put(c.disc(8, 8, 3.4), 'P', 4)
    c.put(c.disc(7.6, 7.6, 1.6), 'O', 5, False)


@sig(3, 21)
def wind_step(c):
    """Wind Step: a boot with a feathered wing at its ankle."""
    c.put(c.poly([(8, 5), (12, 5), (12, 9.6), (15, 10.8), (15, 14), (7, 14), (7, 10)]), 'L', 4)
    c.put(c.rect(8, 5, 12, 6.6), 'M', 4)
    c.put(c.rect(7, 13, 15, 14.8), 'D', 3)
    c.put(c.seg(8.4, 8, 11.4, 8, .8), 'M', 3, False)
    c.put(c.poly([(7.4, 6), (3.2, 2.2), (.6, 1.2), (2, 3.8), (.2, 4.6), (2.4, 6.4), (.8, 8.2), (3.6, 8.8), (7.4, 9.6)]), 'O', 4)
    for tx, ty in ((1.2, 1.8), (.8, 4.8), (1.4, 8.0)):
        c.put(c.seg(7, 7.8, tx + 1.4, ty + .4, .7), 'W', 3, False)


@sig(3, 22)
def inquest(c):
    """Inquest: a magnifying glass held over an eye."""
    c.put(c.seg(9.8, 9.8, 14.2, 14.2, 2.0), 'L', 4)
    c.put(c.seg(9.6, 9.6, 11, 11, 2.6), 'M', 3)
    c.put(c.disc(6.4, 6.4, 6.0), 'M', 4)
    c.put(c.disc(6.4, 6.4, 4.4), 'P', 1, False)
    eye = c.poly([(1.8, 6.4), (4, 4.2), (6.4, 3.6), (8.8, 4.2), (11, 6.4), (8.8, 8.6), (6.4, 9.2), (4, 8.6)])
    c.put(eye, 'O', 5, False)
    c.put(c.disc(6.4, 6.4, 1.9), 'P', 4, False)
    c.put(c.disc(6.4, 6.4, 0.9), 'D', 1, False)
    c.px(5, 5, 'O', 5)


@sig(3, 23)
def sanctuary(c):
    """Sanctuary: a cross standing in its halo, the long arms breaking out of the ring."""
    c.put(c.disc(8, 8, 5.0), 'P', 2)
    c.put(c.disc(8, 8, 3.6), 'P', 1, False)
    c.put(arc(8, 8, 3.6, 5.0, 0, 360, step=.5), 'M', 4, False)
    c.put(c.rect(6.6, .6, 9.4, 15.4), 'P', 5)
    c.put(c.rect(.6, 5.6, 15.4, 8.4), 'P', 5)
    c.put(c.rect(7, 6, 9, 8), 'O', 5, False)


@sig(3, 24)
def judgment(c):
    """Judgment: a sword driven point-down, a burst of light flaring around the point."""
    c.put(c.poly([(6.4, 4.8), (9.6, 4.8), (9.6, 10.6), (8, 14.4), (6.4, 10.6)]), 'I', 4)
    c.put(c.rect(7.7, 5.6, 8.6, 11.4), 'I', 5, False)
    c.put(c.rect(3.6, 3.4, 12.4, 5.0), 'M', 4)
    c.put(c.rect(7, 1.4, 9, 3.4), 'L', 3)
    c.put(c.disc(8, 1.2, 1.2), 'M', 5)
    for ex, ey in ((1.2, 9), (3.4, 12.4), (12.6, 12.4), (14.8, 9), (2, 15), (14, 15)):
        c.put(c.seg(8 + (ex - 8) * .45, 12 + (ey - 12) * .45, ex, ey, .9), 'P', 5, False)
    c.px(8, 15, 'P', 5)
    c.put(c.rect(4, 14, 12, 15), 'P', 4, False)


def paint(fn):
    def draw(g, k):
        c = Canvas()
        fn(c)
        c.finish(g, k)
    return draw


def install():
    """Register the drawings in ui_lines.SIGIL (same signature as grid_icon)."""
    for key, fn in SIG.items():
        U.SIGIL[key] = paint(fn)


# ================================================================ arts.png contrast pass
def parse_arts():
    """ui.parse_arts, tolerant of the T.n("...") wrapper Spellcraft puts around the archetype name."""
    import re
    import ui
    arts = []
    src = (ui.JAVA / 'Arts.java').read_text(encoding='utf8')
    for m in re.finditer(r'^\s*a\((\d), "(\w+)", "([^"]+)", Kind\.(\w+),', src, re.M):
        arts.append(dict(pact=int(m.group(1)), id=m.group(2), name=m.group(3), kind=m.group(4), line=-1, shape=None))
    spell = (ui.JAVA / 'Spellcraft.java').read_text(encoding='utf8')
    line = None
    pat = r'L = (\d+);|int L = (\d+)|^\s*s\(L, "(\w+)", "([^"]+)", (?:T\.n\()?"([^"]+)"\)?, Shape\.(\w+), ([\d.]+)f?,'
    for m in re.finditer(pat, spell, re.M):
        if m.group(1) or m.group(2):
            line = int(m.group(1) or m.group(2))
            continue
        shape, dmg = m.group(6), float(m.group(7))
        kind = {'SUMMON': 'SUMMON', 'TRAP': 'TRAP', 'ZONE': 'TRAP', 'FORM': 'FORM', 'SELF': 'BUFF'}.get(
            shape, ('ATTACK' if dmg > 0 else 'CONTROL') if shape == 'TARGET' else 'ATTACK')
        arts.append(dict(pact=ui.LINE_PACT[ui.LINE_KEYS[line]], id=m.group(3), name=m.group(4), kind=kind, line=line, shape=shape))
    assert len(arts) == 36 + 12 * len(ui.LINE_KEYS), len(arts)
    return arts


def _lum_arr(a):
    return .3 * a[..., 0] + .59 * a[..., 1] + .11 * a[..., 2]


def lift_arts(sheet, arts, ring_cap=34):
    """Keep every frame and glyph; lift glyph bodies whose lower tones sink into the dark tile so the
    silhouette reads at 1x, and pull the 1px outline down to a fixed darkness.  Idempotent."""
    import numpy as np
    import ui
    out = sheet.copy()
    changed = []
    for i, a in enumerate(arts):
        hue = ui.PACT_HUE[a['pact']] if a['line'] < 0 else ui.LINES[ui.LINE_KEYS[a['line']]]['dominant']
        plate = np.array(ui.plate(hue, a['kind'])).astype(int)
        x0, y0 = (i % 16) * 16, (i // 16) * 16
        t = sheet[y0:y0 + 16, x0:x0 + 16].astype(int)
        mask = np.abs(plate - t).sum(2) > 0
        pad = np.pad(mask, 1)
        edge = (~pad[:-2, 1:-1]) | (~pad[2:, 1:-1]) | (~pad[1:-1, :-2]) | (~pad[1:-1, 2:])
        ring, body = mask & edge, mask & ~edge
        if body.sum() < 6:
            continue
        L = _lum_arr(t)
        res = t.copy()
        lifted = False
        for _ in range(5):          # to a fixed point, so a second run finds nothing left to do
            Lb = _lum_arr(res)[body]
            g = min(2.2, max(72 / max(np.percentile(Lb, 30), 20), 96 / max(Lb.mean(), 30)))
            if g <= 1.04:
                break
            for y, x in zip(*np.where(body)):
                c = res[y, x, :3].astype(float) * g
                over = np.maximum(c - 255, 0).sum()
                res[y, x, :3] = np.clip(np.minimum(c, 255) + over * .25, 0, 255)
            lifted = True
        if lifted:
            changed.append(a['id'])
        for y, x in zip(*np.where(ring)):
            l = L[y, x]
            if l > ring_cap:
                res[y, x, :3] = np.clip(t[y, x, :3] * (ring_cap / l), 0, 255)
        out[y0:y0 + 16, x0:x0 + 16] = res.astype(np.uint8)
    return out, changed


# ================================================================ writing
SIG_COLS = range(20, 25)


def write_sigils():
    install()
    for key in U.KEYS:
        path = U.GUI / f'sigils_{key}.png'
        sheet = Image.open(path).convert('RGBA')
        for i in SIG_COLS:
            sheet.paste(Image.new('RGBA', (16, 16)), (i * 16, 0))
            sheet.alpha_composite(U.sigil_icon(key, i), (i * 16, 0))
        assert sheet.size == (400, 16)
        sheet.save(path)


def write_arts():
    import numpy as np
    import ui
    path = U.GUI / 'arts.png'
    arts = parse_arts()
    sheet = np.array(Image.open(path).convert('RGBA'))
    out, changed = lift_arts(sheet, arts)
    Image.fromarray(out).save(path)
    return changed


# ================================================================ gallery
def _silhouette(im, col=(0, 0, 0, 255)):
    o = Image.new('RGBA', im.size)
    for y in range(im.height):
        for x in range(im.width):
            if im.getpixel((x, y))[3]:
                o.putpixel((x, y), col)
    return o


def _vanilla(kind, name):
    import zipfile
    from io import BytesIO
    jar = ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.0.19-beta-merged.jar'
    with zipfile.ZipFile(jar) as z:
        return Image.open(BytesIO(z.read(f'assets/minecraft/textures/{kind}/{name}.png'))).convert('RGBA')


def _git_arts_before():
    import subprocess
    from io import BytesIO
    try:
        raw = subprocess.run(['git', 'show', 'HEAD:src/main/resources/assets/noctis/textures/gui/arts.png'],
                             cwd=ROOT, capture_output=True, check=True).stdout
        return Image.open(BytesIO(raw)).convert('RGBA')
    except Exception:
        return None


def gallery(changed):
    import ui
    font = ui.Font()
    SOCKET, LIGHT = (14, 9, 20, 255), (206, 204, 214, 255)
    pick = ['vesper', 'frost', 'dawn']
    van_fx = ['speed', 'strength', 'resistance', 'regeneration', 'night_vision', 'invisibility', 'jump_boost', 'absorption',
              'haste', 'fire_resistance', 'slow_falling', 'luck']
    van_it = ['golden_sword', 'fire_charge', 'feather', 'spyglass', 'iron_sword', 'ender_eye', 'blaze_powder', 'nether_star']
    CW = 92
    W = max(CW * 5, 20 * (len(van_fx) + len(van_it))) + 8
    arts = parse_arts()
    now = Image.open(U.GUI / 'arts.png').convert('RGBA')
    before = _git_arts_before() or now
    differs = [i for i in range(len(arts)) if before.crop(((i % 16) * 16, (i // 16) * 16, (i % 16) * 16 + 16, (i // 16) * 16 + 16)).tobytes()
               != now.crop(((i % 16) * 16, (i // 16) * 16, (i % 16) * 16 + 16, (i // 16) * 16 + 16)).tobytes()]
    changed = [arts[i]['id'] for i in differs] or changed
    sample = differs[::max(1, len(differs) // 24)][:24]
    sample = sample or list(range(24))
    H = 12 + 20 + len(pick) * 2 * 40 + 12 + 20 + 4 * 28 * 2 + 30
    sheet = Image.new('RGBA', (max(W, 12 * 42 + 8), H + 70), (22, 17, 30, 255))
    y = 4
    font.draw(sheet, 4, y, 'Vanilla HUD icons for scale (mob effects and items, 18px and 16px)', '#d3c1bf', False)
    y += 12
    x = 4
    for n in van_fx:
        v = _vanilla('mob_effect', n)
        sheet.alpha_composite(v, (x, y))
        x += 20
    for n in van_it:
        try:
            v = _vanilla('item', n)
        except KeyError:
            continue
        sheet.alpha_composite(v, (x, y + 1))
        x += 20
    y += 24
    font.draw(sheet, 4, y, 'Innate power sigils, columns 20-24 of sigils_<line>.png: colour above, mask below', '#d3c1bf', False)
    y += 12
    for key in pick:
        font.draw(sheet, 4, y, U.LINES[key]['name'], U.LINES[key]['dominant'], False)
        y += 10
        for n, i in enumerate(SIG_COLS):
            ic = U.sigil_icon(key, i)
            cx = 4 + n * CW
            sock = Image.new('RGBA', (18, 18), SOCKET)
            sock.alpha_composite(ic, (1, 1))
            sheet.alpha_composite(sock, (cx + 20, y))
            m = Image.new('RGBA', (18, 18), LIGHT)
            m.alpha_composite(_silhouette(ic), (1, 1))
            sheet.alpha_composite(m, (cx + 20, y + 19))
            font.draw(sheet, cx + 1, y + 38, font.fit(U.sigil_name(U.PACT_OF[key], i), CW - 4) if hasattr(font, 'fit') else '', '#d3c1bf', False)
        y += 50
    y += 4
    font.draw(sheet, 4, y, 'Arts (textures/gui/arts.png) with the biggest contrast lift: before, after, mask of after', '#d3c1bf', False)
    y += 12
    for part in (sample[:12], sample[12:24]):
        for row, src in (('before', before), ('after', now), ('mask', now)):
            for n, i in enumerate(part):
                tile = src.crop(((i % 16) * 16, (i // 16) * 16, (i % 16) * 16 + 16, (i // 16) * 16 + 16))
                if row == 'mask':
                    base = Image.new('RGBA', (16, 16), LIGHT)
                    g = tile.copy()
                    import numpy as np
                    import ui as _u
                    a = arts[i]
                    hue = _u.PACT_HUE[a['pact']] if a['line'] < 0 else _u.LINES[_u.LINE_KEYS[a['line']]]['dominant']
                    pl = _u.plate(hue, a['kind'])
                    for yy in range(16):
                        for xx in range(16):
                            if g.getpixel((xx, yy)) != pl.getpixel((xx, yy)):
                                base.putpixel((xx, yy), (0, 0, 0, 255))
                    tile = base
                bg = Image.new('RGBA', (18, 18), SOCKET)
                bg.alpha_composite(tile, (1, 1))
                sheet.alpha_composite(bg, (4 + n * 42 + 10, y))
            y += 19
        for n, i in enumerate(part):
            font.draw(sheet, 4 + n * 42, y, font.fit(arts[i]['name'], 40) if hasattr(font, 'fit') else '', '#a89aa4', False)
        y += 14
    sheet = sheet.crop((0, 0, sheet.width, y + 4))
    out = ROOT / 'docs/gallery/hud-icons-0.3.png'
    ui.up(sheet, 5).save(out)
    return out


def main():
    write_sigils()
    changed = write_arts()
    out = gallery(changed)
    print(f'15 sigils x {len(U.KEYS)} lines, {len(changed)} arts lifted, gallery {out.name}')


if __name__ == '__main__':
    main()
