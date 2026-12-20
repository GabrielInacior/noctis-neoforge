"""Mobs 17 mark vocabulary: wounds, scars, stitches, brands, cracks, claw and bite marks, bands, rivets, patches, tallies.

Every function paints on a mob17_paint.FineFace with FRACTIONAL coordinates (u, v in 0..1 across the face; sizes in logical model
pixels, so the same call works on a 6 px head and on a 12 px chest, and at SS 1 or 2).  Colours: hex string, (r, g, b), a Mat, a level
number (a shade of the face's own material) or Lit(...) / lit('hex') for the glow layer.  Positions are written by hand per creature in
tools/mob17_marks*.py: nothing here is random except the exact wobble of an edge, which hashes from the face so reruns are identical.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosses import lit, rgb, shade, Lit, Mat
import mob17_paint as P

h2 = P.h2


def at(F, u, v): return int(u * F.fw), int(v * F.fh)


def _w(F, i, j, c, keep=True): F.fpx(i, j, c, keep)


def dot(F, u, v, c): F.fpx(*at(F, u, v), c)


def blob(F, u, v, r, c, edge=None, hi=None, wob=.35, tag=0):
    """A filled irregular disc of radius r logical pixels; optional darker edge ring and a highlight texel up-left."""
    ci, cj = at(F, u, v)
    R = r * F.ss
    pts = {}
    for i in range(int(ci - R - 2), int(ci + R + 3)):
        for j in range(int(cj - R - 2), int(cj + R + 3)):
            a = math.atan2(j - cj, i - ci)
            rr = R * (1 + wob * (h2(int(a * 3 + 9), tag, F.salt) - .5))
            d = math.hypot(i - ci, j - cj)
            if d <= rr: pts[(i, j)] = d >= rr - F.ss * .8
    for (i, j), rim in pts.items(): F.fpx(i, j, edge if (rim and edge is not None) else c, True)
    if hi is not None and pts:
        i, j = min(pts, key=lambda p: p[0] + p[1])
        F.fpx(i + 1, j + 1, hi, True)


def line(F, a, b, c, w=1, keep=True):
    (u0, v0), (u1, v1) = a, b
    p0, p1 = at(F, u0, v0), at(F, u1, v1)
    n = max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1]), 1)
    for t in range(n + 1):
        i = round(p0[0] + (p1[0] - p0[0]) * t / n)
        j = round(p0[1] + (p1[1] - p0[1]) * t / n)
        for dx in range(w):
            for dy in range(w): F.fpx(i + dx, j + dy, c, keep)


def wobbly(F, a, b, c, amp=.6, w=1, tag=0, keep=True, steps=None):
    """A hand-drawn line: the path jitters sideways by up to amp logical pixels."""
    (u0, v0), (u1, v1) = a, b
    p0, p1 = at(F, u0, v0), at(F, u1, v1)
    n = steps or max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1]), 1)
    nx, ny = -(p1[1] - p0[1]), (p1[0] - p0[0])
    ln = math.hypot(nx, ny) or 1
    nx, ny = nx / ln, ny / ln
    last = None
    for t in range(n + 1):
        k = t / n
        off = (h2(t // max(1, F.ss), tag, F.salt + 3) - .5) * 2 * amp * F.ss * math.sin(math.pi * k)
        i = round(p0[0] + (p1[0] - p0[0]) * k + nx * off)
        j = round(p0[1] + (p1[1] - p0[1]) * k + ny * off)
        if last and (abs(i - last[0]) > 1 or abs(j - last[1]) > 1): line(F, (last[0] / F.fw, last[1] / F.fh), (i / F.fw, j / F.fh), c, w, keep)
        for dx in range(w):
            for dy in range(w): F.fpx(i + dx, j + dy, c, keep)
        last = (i, j)


def stitches(F, a, b, c='1a0e10', gap=2, tick=1.2):
    """A seam: the line with perpendicular ticks every `gap` logical pixels."""
    (u0, v0), (u1, v1) = a, b
    p0, p1 = at(F, u0, v0), at(F, u1, v1)
    ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    if ln < 1: return
    ux, uy = (p1[0] - p0[0]) / ln, (p1[1] - p0[1]) / ln
    n = int(ln / (gap * F.ss))
    for k in range(n + 1):
        x, y = p0[0] + ux * k * gap * F.ss, p0[1] + uy * k * gap * F.ss
        for t in range(-int(tick * F.ss), int(tick * F.ss) + 1):
            F.fpx(round(x - uy * t), round(y + ux * t), c, True)
    line(F, a, b, c, 1)


def scar(F, a, b, c='c09a92', edge='5a2a30', stitch=None, amp=.5, tag=1):
    """A healed cut: pale ridge with a dark shadow beside it, optionally stitched."""
    (u0, v0), (u1, v1) = a, b
    sh = (u0 + .9 / max(1, F.w), v0 + .9 / max(1, F.h)), (u1 + .9 / max(1, F.w), v1 + .9 / max(1, F.h))
    wobbly(F, sh[0], sh[1], edge, amp, 1, tag)
    wobbly(F, a, b, c, amp, 1, tag)
    if stitch: stitches(F, a, b, stitch, 2, 1)


def wound(F, u, v, r=1.6, kind='gash', col='7a0f1a', edge='2a0408', hi='d4505a', drip=0, tag=0):
    """kind: gash (dark rim, red core, wet highlight), burn (charred rim, ember core), rot (green-black pit), puncture (two dark pits)."""
    if kind == 'burn':
        blob(F, u, v, r, '2a1a14', edge=None, tag=tag)
        blob(F, u, v, r * .55, '6a2a14', hi='c8601e', tag=tag + 1)
    elif kind == 'rot':
        blob(F, u, v, r, '3a4a28', edge='1a2210', hi='8a9a50', tag=tag)
        blob(F, u + .02, v + .02, r * .45, '120a0c', tag=tag + 1)
    elif kind == 'puncture':
        for du in (-.6, .6):
            blob(F, u + du * r / max(1, F.w) * 1.2, v, r * .35, edge, tag=tag + int(du * 5))
    else:
        blob(F, u, v, r, col, edge=edge, hi=hi, tag=tag)
    if drip:
        ci, cj = at(F, u, v)
        for k in range(int(drip * F.ss)):
            F.fpx(ci + (h2(k, tag, F.salt) > .6) - (h2(k, tag, F.salt) < .2), cj + int(r * F.ss) + k, col if k < drip * F.ss - 1 else edge, True)


def crack(F, u, v, n=9, c='120a10', glow=None, tag=0, drift=(0, 1), branch=True, width=1):
    """A crack that wanders from (u, v); glow = colour spec of a glowing seam (Lit) painted under the dark edge."""
    ci, cj = at(F, u, v)
    x, y = float(ci), float(cj)
    dx, dy = drift
    for k in range(n * F.ss):
        a = (h2(k, tag, F.salt + 9) - .5) * 1.4
        ca, sa = math.cos(a), math.sin(a)
        ddx, ddy = dx * ca - dy * sa, dx * sa + dy * ca
        x += ddx
        y += ddy
        if glow is not None: F.fpx(round(x), round(y), glow, True)
        else: F.fpx(round(x), round(y), c, True)
        if width > 1: F.fpx(round(x) + 1, round(y), c, True)
        if branch and k and k % (3 * F.ss) == 0 and h2(k, tag, F.salt + 2) > .45:
            bx, by = x, y
            for t in range(int(2.5 * F.ss)):
                bx += ddy * (1 if (k // F.ss) % 2 else -1) * .9 + ddx * .3
                by += -ddx * (1 if (k // F.ss) % 2 else -1) * .9 + ddy * .3
                F.fpx(round(bx), round(by), glow if glow is not None else c, True)


def claws(F, u, v, n=3, ln=4, c='5a1018', gap=.9, slant=.5, tag=0):
    """n parallel slashes (claw rakes) starting at (u, v), running down and to the right."""
    for k in range(n):
        uo = u + k * gap / max(1, F.w)
        wobbly(F, (uo, v), (uo + slant * ln / max(1, F.w), v + ln / max(1, F.h)), c, .35, 1, tag + k)


def bite(F, u, v, c='4a0c14', r=2.2):
    """Two arcs of tooth marks: a bite."""
    ci, cj = at(F, u, v)
    R = r * F.ss
    for k in range(-4, 5):
        a = k * .33
        F.fpx(round(ci + math.sin(a) * R), round(cj - math.cos(a) * R * .7), c, True)
        F.fpx(round(ci + math.sin(a) * R), round(cj + math.cos(a) * R * .7), c, True)


def band(F, axis, pos, thick, c, edge=None, hi=None):
    """A full-width band (axis 'h' across, 'v' down) at fractional position, thickness in logical px; edge darkens the lower/right row."""
    if axis == 'h':
        j0 = int(pos * F.fh)
        for t in range(int(thick * F.ss)):
            cc = hi if (hi is not None and t == 0) else edge if (edge is not None and t == int(thick * F.ss) - 1) else c
            for i in range(F.fw): F.fpx(i, j0 + t, cc, True)
    else:
        i0 = int(pos * F.fw)
        for t in range(int(thick * F.ss)):
            cc = hi if (hi is not None and t == 0) else edge if (edge is not None and t == int(thick * F.ss) - 1) else c
            for j in range(F.fh): F.fpx(i0 + t, j, cc, True)


def rect(F, u, v, w, h, c, edge=None, hi=None):
    """A filled rectangle (logical size w x h), edge on the bottom and right, hi on the top and left."""
    i0, j0 = at(F, u, v)
    W, H = int(w * F.ss), int(h * F.ss)
    for i in range(W):
        for j in range(H):
            cc = c
            if edge is not None and (i >= W - F.ss or j >= H - F.ss): cc = edge
            elif hi is not None and (i < max(1, F.ss // 2) or j < max(1, F.ss // 2)): cc = hi
            F.fpx(i0 + i, j0 + j, cc, True)


def rivets(F, v, step=3, c='f0e0b0', shade_c='2a2018', margin=1, count=None):
    """A row of rivets (bright texel with a shadow texel down-right) along row v."""
    j = int(v * F.fh)
    n = count or max(1, (F.w - 2 * margin) // step + 1)
    for k in range(n):
        i = int((margin + k * step + .5) * F.ss) if count is None else int((k + .5) / n * F.fw)
        F.fpx(i, j, c, True)
        F.fpx(i + 1, j + 1, shade_c, True)


def patch(F, u, v, w, h, c, stitch='2a1c14', wear=True):
    """A cloth patch with stitched corners."""
    rect(F, u, v, w, h, c, edge=None)
    i0, j0 = at(F, u, v)
    W, H = int(w * F.ss), int(h * F.ss)
    for k in range(0, W, 2): F.fpx(i0 + k, j0, stitch, True); F.fpx(i0 + k, j0 + H - 1, stitch, True)
    for k in range(0, H, 2): F.fpx(i0, j0 + k, stitch, True); F.fpx(i0 + W - 1, j0 + k, stitch, True)


# 7x7 glyphs: '#' is painted.  Used for brands, runes, heraldry; scale = fine texels per glyph pixel (default F.ss)
GLYPH = {
    'cross': ['...#...', '...#...', '.#####.', '...#...', '...#...', '...#...', '...#...'],
    'sun': ['#..#..#', '.#.#.#.', '..###..', '#######', '..###..', '.#.#.#.', '#..#..#'],
    'ring': ['..###..', '.#...#.', '#.....#', '#.....#', '#.....#', '.#...#.', '..###..'],
    'eye': ['.......', '..###..', '.#.#.#.', '#..#..#', '.#.#.#.', '..###..', '.......'],
    'crescent': ['..###..', '.#.....', '#......', '#......', '#......', '.#.....', '..###..'],
    'fang': ['#.....#', '##...##', '.#...#.', '.##.##.', '..###..', '..###..', '...#...'],
    'rune_a': ['..#....', '..##...', '..#.#..', '..#..#.', '..#.#..', '..##...', '..#....'],
    'rune_b': ['#.....#', '.#...#.', '..#.#..', '...#...', '..#.#..', '.#...#.', '#.....#'],
    'rune_c': ['...#...', '..##...', '.#.#...', '#..###.', '...#...', '...#...', '...#...'],
    'rune_d': ['.#####.', '#..#..#', '#..#..#', '.##.##.', '#..#..#', '#..#..#', '.#####.'],
    'skull': ['.#####.', '#######', '##.#.##', '#######', '.#####.', '.#.#.#.', '.#.#.#.'],
    'star': ['...#...', '...#...', '#######', '.#####.', '..###..', '.##.##.', '##...##'],
    'paw': ['.#.#.#.', '#######', '.#####.', '..###..', '.#####.', '.#####.', '..###..'],
    'gate': ['.#####.', '#.....#', '#..#..#', '#.###.#', '#.###.#', '#.###.#', '#######'],
    'drop': ['...#...', '...#...', '..###..', '.#####.', '.#####.', '.#####.', '..###..'],
    'wing': ['#.....#', '##...##', '###.###', '#######', '.#####.', '..###..', '...#...'],
    'tree': ['...#...', '..###..', '.#####.', '...#...', '.#####.', '#######', '...#...'],
    'hammer': ['..###..', '..###..', '...#...', '...#...', '...#...', '...#...', '...#...'],
    'diamond': ['...#...', '..###..', '.#####.', '#######', '.#####.', '..###..', '...#...'],
    'x': ['#.....#', '.#...#.', '..#.#..', '...#...', '..#.#..', '.#...#.', '#.....#'],
    'bar': ['.......', '.......', '.......', '#######', '.......', '.......', '.......'],
}


def glyph(F, name, u, v, c, scale=None, edge=None, anchor='c'):
    """Paint a 7x7 glyph centred on (u, v); scale = fine texels per glyph pixel."""
    g = GLYPH[name]
    s = scale or F.ss
    ci, cj = at(F, u, v)
    i0, j0 = ci - 7 * s // 2, cj - 7 * s // 2
    if edge is not None:
        for y, row in enumerate(g):
            for x, ch in enumerate(row):
                if ch == '#':
                    for a in range(s):
                        for b in range(s): F.fpx(i0 + x * s + a + 1, j0 + y * s + b + 1, edge, True)
    for y, row in enumerate(g):
        for x, ch in enumerate(row):
            if ch == '#':
                for a in range(s):
                    for b in range(s): F.fpx(i0 + x * s + a, j0 + y * s + b, c, True)


def tally(F, u, v, n, c='d8c8a8', stride=1.4, h=3, gate=5):
    """Tally strokes grouped in fives (a debt ledger, a kill count)."""
    ci, cj = at(F, u, v)
    x = ci
    for k in range(n):
        if k % gate == gate - 1:
            line(F, ((x - gate * stride * F.ss + F.ss) / F.fw, (cj + h * F.ss * .8) / F.fh), ((x) / F.fw, (cj + h * F.ss * .15) / F.fh), c, 1)
            x += int(stride * F.ss)
            continue
        for t in range(int(h * F.ss)): F.fpx(x, cj + t, c, True)
        x += int(stride * F.ss)


def brocade(F, v0, v1, c, step=4, kind='diamond', amp=.5):
    """A faint repeating diamond or scale motif in rows v0..v1 (fractions), for gowns and tapestry cloth."""
    j0, j1 = int(v0 * F.fh), int(v1 * F.fh)
    s = int(step * F.ss)
    for j in range(j0, j1):
        for i in range(F.fw):
            if kind == 'diamond':
                a, b = (i % s) - s / 2, (j % s) - s / 2
                if abs(abs(a) + abs(b) - s / 2.4) < .6: F.fpx(i, j, c, True)
            elif kind == 'scale':
                a, b = (i + (j // s % 2) * s // 2) % s - s / 2, j % s
                if abs(math.hypot(a, b - s * .5) - s * .46) < .6 and b < s * .55: F.fpx(i, j, c, True)
            elif kind == 'stripe':
                if i % s == 0: F.fpx(i, j, c, True)


def hem(F, rows, c, c2=None, step=3, kind='zig'):
    """Trim along the bottom `rows` logical px: zigzag, dots or a plain band."""
    H = int(rows * F.ss)
    for k in range(H):
        j = F.fh - 1 - k
        for i in range(F.fw):
            on = True
            if kind == 'zig': on = ((i + k) // F.ss) % step < step - 1
            elif kind == 'dots': on = (i // F.ss) % 2 == 0 and k == H // 2
            F.fpx(i, j, c if on else (c2 if c2 is not None else c), True)


def drips(F, v, c, n=3, ln=3, tag=0):
    """Hanging drips from row v (wax, blood, sap)."""
    for k in range(n):
        i = int((k + .5 + (h2(k, tag, F.salt) - .5) * .5) / n * F.fw)
        j = int(v * F.fh)
        L = int(ln * F.ss * (.6 + h2(k, tag + 1, F.salt)))
        for t in range(L): F.fpx(i, j + t, c, True)
        F.fpx(i, j + L, shade(c if not isinstance(c, (int, float)) else '5a1018', -.8), True)


def freckles(F, c, n=10, region=(0, 0, 1, 1), tag=0):
    u0, v0, u1, v1 = region
    for k in range(n):
        F.fpx(int((u0 + (u1 - u0) * h2(k, tag, F.salt)) * F.fw), int((v0 + (v1 - v0) * h2(k, tag + 5, F.salt)) * F.fh), c, True)


def spatter(F, c, n=14, region=(0, 0, 1, 1), size=1, tag=0):
    u0, v0, u1, v1 = region
    for k in range(n):
        i = int((u0 + (u1 - u0) * h2(k, tag, F.salt)) * F.fw)
        j = int((v0 + (v1 - v0) * h2(k, tag + 7, F.salt)) * F.fh)
        for a in range(size):
            for b in range(size): F.fpx(i + a, j + b, c, True)


# ---------------------------------------------------------------- faces


def eyes(F, ul, ur, v, c='f0e8d0', pupil='1a0a10', iris=None, w=2, h=1.4, glow=False, brow=None, lid=None, tag=0):
    """Two eyes: white, optional iris, pupil, brow above and lid shadow.  c may be Lit for glowing eyes."""
    for u in (ul, ur):
        i0, j0 = at(F, u, v)
        W, H = max(2, int(w * F.ss)), max(2, int(h * F.ss))
        for i in range(W):
            for j in range(H): F.fpx(i0 + i - W // 2, j0 + j - H // 2, c, True)
        if iris is not None:
            for i in range(W // 2):
                for j in range(H): F.fpx(i0 + i - W // 4 + (1 if u > .5 else 0) * 0, j0 + j - H // 2, iris, True)
        if pupil is not None:
            F.fpx(i0 + (1 if u > .5 else -1) * 0, j0 - H // 2 + H // 2, pupil, True)
            if F.ss > 1: F.fpx(i0 + 1, j0, pupil, True)
        if lid is not None:
            for i in range(W): F.fpx(i0 + i - W // 2, j0 - H // 2 - 1, lid, True)
        if brow is not None:
            for i in range(W + 1): F.fpx(i0 + i - W // 2 - (1 if u < .5 else 0), j0 - H // 2 - 1 - (F.ss), brow, True)


def mouth(F, u, v, w, c='2a0a10', teeth='e8e0c8', fang=False, grin=False, tag=0, open_=1.2):
    """A mouth: dark slit, a tooth row above, optional canines."""
    i0, j0 = at(F, u, v)
    W = int(w * F.ss)
    H = max(1, int(open_ * F.ss))
    for i in range(W):
        for j in range(H): F.fpx(i0 - W // 2 + i, j0 + j, c, True)
        if teeth is not None and (i // max(1, F.ss // 1)) % 2 == 0: F.fpx(i0 - W // 2 + i, j0 - 0, teeth, True)
    if fang:
        for du in (-W // 2 + F.ss, W // 2 - F.ss - 1):
            for t in range(int(1.6 * F.ss)): F.fpx(i0 + du, j0 + H + t - 1 - 0, teeth, True)


def brow_scar(F, u, v, ln=3, c='b89890'):
    scar(F, (u, v), (u + ln / F.w * .5, v + ln / F.h), c=c, edge='5a2a30', amp=.2)


def shadeband(F, axis, pos, thick, d):
    """Darken (d<0) or lighten (d>0) a band of existing pixels: a crease, a sash shadow, a dirt line."""
    if axis == 'h':
        j0 = int(pos * F.fh)
        for t in range(int(thick * F.ss)):
            for i in range(F.fw): F.flvl(i, j0 + t, d)
    else:
        i0 = int(pos * F.fw)
        for t in range(int(thick * F.ss)):
            for j in range(F.fh): F.flvl(i0 + t, j, d)


def crease(F, v, d=-1.1, hi=True):
    """A fabric or flesh crease across the face at v: a dark line with a light line above it."""
    shadeband(F, 'h', v, 1, d)
    if hi: shadeband(F, 'h', v - 1.0 / max(1, F.h), 1, .6)


def face(F, eye_v=.42, gap=.5, eye_w=2.0, eye_h=1.4, white='f2ead8', iris='5a1020', pupil='140608', lids=True, brow='1a0e12', brow_v=None,
         nose=True, nose_v=.62, lips='8a3040', lips_v=.78, lip_w=.36, fangs=False, cheek=-.5, jaw=-.6, glowing=False, lash=None, tint=None, tag=0):
    """A real face on the front of a head: brow shadow, eyes with white, iris and pupil (or glowing), nose shadow, lips, cheek and jaw shading.
    All positions are fractions of the face; the face adapts to 5 to 8 logical pixels wide, at SS 1 or 2."""
    w, h = F.fw, F.fh
    s = F.ss
    # form shading first, so the features sit on top
    shadeband(F, 'h', 0, .7, -.7)                     # hair / brow line
    shadeband(F, 'v', 0, .45, cheek * .6)
    shadeband(F, 'v', 1 - .45 / max(1, F.w), .45, cheek)
    shadeband(F, 'h', 1 - .7 / max(1, F.h), .7, jaw)
    ci = w // 2
    ew, eh = max(2, int(eye_w * s)), max(1, int(eye_h * s))
    for sgn in (-1, 1):
        cx = int(w * (.5 + sgn * gap / 2))
        x0 = cx - ew // 2
        y0 = int(h * eye_v) - eh // 2
        if glowing:
            for i in range(ew):
                for j in range(eh): F.fpx(x0 + i, y0 + j, white, True)
            continue
        for i in range(ew):
            for j in range(eh): F.fpx(x0 + i, y0 + j, white, True)
        for j in range(eh):                                 # iris: the inner two thirds, towards the nose
            ix = x0 + (ew // 3 if sgn < 0 else 0)
            for i in range(max(1, ew * 2 // 3)): F.fpx(ix + i, y0 + j, iris, True)
        F.fpx(x0 + (ew * 2 // 3 if sgn < 0 else ew // 3 - 0), y0 + eh // 2, pupil, True)
        if lids:
            for i in range(ew): F.fpx(x0 + i, y0 - 1, shade('6a5050', -.5) if tint is None else tint, True)
        if lash is not None:
            F.fpx(x0 - (1 if sgn < 0 else -ew), y0 - 1, lash, True)
        bv = (brow_v if brow_v is not None else eye_v - .16)
        for i in range(ew + 1): F.fpx(x0 - 0 + i - (1 if sgn < 0 else 0), int(h * bv), brow, True)
    if nose:
        nj = int(h * nose_v)
        F.fpx(ci, nj, shade('5a3030', -.6), True)
        F.fpx(ci - 1, nj, shade('5a3030', -.2), True)
        for j in range(int(h * (eye_v + .12)), nj): F.fpx(ci, j, 1.0, True) if not glowing else None
    lw = max(2, int(w * lip_w))
    lj = int(h * lips_v)
    for i in range(lw): F.fpx(ci - lw // 2 + i, lj, lips, True)
    F.fpx(ci - lw // 2, lj, shade(lips, -.6) if not isinstance(lips, (int, float)) else lips, True)
    F.fpx(ci + lw // 2 - 1, lj, shade(lips, -.6) if not isinstance(lips, (int, float)) else lips, True)
    if fangs:
        for du in (-lw // 2 + 1, lw // 2 - 2):
            for t in range(max(2, int(1.2 * s))): F.fpx(ci + du, lj + 1 + t, 'f2ead8', True)
