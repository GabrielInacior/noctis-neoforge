"""Author the 39 player transformation rigs (form_<line>_<stage>) as Blockbench projects.

    python tools/forms.py                 writes blockbench/form_*.bbmodel, exports them (same code as
                                          blockbench/export.py, restricted to form_*) and writes the glow maps
    python tools/forms.py vesper_1 ...    only those rigs
    python tools/forms.py --render DIR    review sheets of every exported form (all clips, true size vs a player)
    python tools/forms.py --gallery [DIR] docs/gallery/forms-0.3.png and forms-clips-0.3.png (or in DIR)

Reuses the material painter, spring solver and renderer of tools/bosses.py (imported, not modified):
box UV on 256x256, rotation-only bones, dense linear keys. Every rig has a root bone 'base' so the
swim and fly clips can lay the whole body down (PactModel does not rotate rigs that own those clips).

Clip contract (PactModel.setupAnim):
  idle   loop, carries the base pose; walk adds on top (weight = walk speed)
  fly    loop, REPLACES idle+walk, so it carries the base pose itself (flyers beat wings, others leap)
  swim   loop, REPLACES idle+walk, carries the base pose and lays the body horizontal
  strike, mine  one-shot over attackTime, added on top of whichever loop plays
  awaken one-shot 0.7 s, added on top
"""
import base64, json, math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bosses as BS
from bosses import Mat, lit, mirror, sides, merge, shake, W, pos, wave, chainwave, punch, SIDES, rgb, shade, hermite
from palette import LINES

ROOT = Path(__file__).resolve().parents[1]
BB = ROOT / 'blockbench'
ASSETS = ROOT / 'src/main/resources/assets/noctis'
VAMP, WOLF, HUNT = ['vesper', 'strigoi', 'lilin', 'draugr'], ['frost', 'moonhowl', 'bloodmaw', 'thornhide'], ['dawn', 'gunwarden', 'arcanum', 'nightblade']
ALL = VAMP + WOLF + HUNT + ['bjorn']   # appended: the index seeds every rig and must not shift the older lines
CLIPS = ['idle', 'walk', 'strike', 'mine', 'fly', 'swim', 'awaken']
# Scale the Java side renders each stage at, used for the true-size review.
SCALE = {1: dict(v=.45, w=1., h=1., b=1.05), 2: dict(v=1., w=1.05, h=1., b=1.3), 3: dict(v=1.15, w=1.25, h=1.15, b=1.55)}


def fam(line): return 'v' if line in VAMP else 'w' if line in WOLF else 'b' if line == 'bjorn' else 'h'


def P(line, k): return LINES[line][k].lstrip('#')


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return '%02x%02x%02x' % tuple(int(round(a[k] + (b[k] - a[k]) * t)) for k in range(3))


# Werewolf height pass (0.3.2): the four wolf lines are authored at their original proportions and stretched
# vertically here, so one number per rig tunes how tall it stands. Heads, jaws, ears and antlers keep their size
# (only their position rises), so faces and fur texture are never squashed.
STRETCH = {}
NOSTRETCH = {'head', 'jaw', 'earL', 'earR', 'antlerL', 'antlerR'}
STRETCH.update({f'form_{l}_{st}': k for l in ('frost', 'moonhowl', 'bloodmaw', 'thornhide') for st, k in ((1, 1.1), (2, 1.2), (3, 1.3))})
STRETCH['form_moonhowl_3'] = 1.25


class FRig(BS.Rig):
    """A Rig whose fly and swim clips also carry the base pose (they replace idle in game), and whose
    clip helpers silently skip bones a variant does not have. STRETCH[name] stretches the rig vertically."""

    def __init__(self, name, seed):
        super().__init__(name, seed)
        self.ys, self.pv = STRETCH.get(name, 1.), {}

    def bone(self, n, pivot, parent=None):
        self.pv[n] = pivot[1]
        super().bone(n, (pivot[0], pivot[1] * self.ys, pivot[2]), parent)

    def keep(self, p): return {b: v for b, v in p.items() if b in self.bones}

    def clip(self, name, length, keys, loop=False, layer=None):
        keys = [(t, self.keep(p)) for t, p in keys]
        lay = (lambda t: self.keep(layer(t))) if layer else None
        if name in ('fly', 'swim'):
            base, inner = dict(self.base), lay
            lay = lambda t: merge(base, inner(t) if inner else {})
        super().clip(name, length, keys, loop, lay)

    def box(self, bone, mat, x, y, z, w, h, d, deco=None):
        deco = {k: v for k, v in deco.items() if v} if deco else None
        if self.ys != 1:
            p, k = self.pv[bone], 1. if bone in NOSTRETCH else self.ys
            cy = p * self.ys + (y + h / 2 - p) * k
            h = max(1, int(round(h * k)))
            y = cy - h / 2
        super().box(bone, mat, x, y, z, max(1, int(round(w))), max(1, int(round(h))), max(1, int(round(d))), deco)


def loop(r, name, length, layer): r.clip(name, length, [(0, {}), (1, {})], True, layer)


def once(r, name, length, keys, hit=None, layer=None): r.clip(name, length, punch(keys, hit) if hit else keys, False, layer)


def flapf(t):
    """Wing beat shape: +1 wings high at 0, a fast downstroke to -1 at .38, a slower recovery."""
    u = t % 1
    return math.cos(math.pi * u / .38) if u < .38 else -math.cos(math.pi * (u - .38) / .62)


def ring(r, bone, mat, cx, cy, cz, rad, plane='xy', step=None, size=1, gap=None):
    """A pixel ring of 1px boxes (halos, armillary rings, rune circles)."""
    n = step or max(8, int(2 * math.pi * rad / 1.15))
    seen = set()
    for k in range(n):
        if gap and k % gap == gap - 1: continue
        a = 2 * math.pi * k / n
        u, v = round(math.cos(a) * rad * 2) / 2, round(math.sin(a) * rad * 2) / 2
        if (u, v) in seen: continue
        seen.add((u, v))
        if plane == 'xy': r.box(bone, mat, cx + u, cy + v - size / 2, cz, size, size, size)
        elif plane == 'xz': r.box(bone, mat, cx + u, cy - size / 2, cz + v, size, size, size)
        else: r.box(bone, mat, cx, cy + v - size / 2, cz + u, size, size, size)


_MC = {}


def M(c, pat='skin', **o):
    """A cached throwaway material, so decos can use (M(hex), level) for a shaded colour."""
    k = (c, pat, tuple(sorted(o.items())))
    if k not in _MC: _MC[k] = Mat('m' + c, c, pat, **o)
    return _MC[k]


def solid(c):
    return lambda F: F.rect(0, 0, F.w, F.h, c)


def eyes2(F, j, eye, i0=1, gap=None, sock=None):
    """Two glowing eyes on row j with a darker socket pixel outside each."""
    i1 = F.w - 1 - i0 if gap is None else i0 + gap + 1
    for i in (i0, i1): F.px(i, j, eye)
    if sock is not None:
        F.px(i0 - 1, j, sock); F.px(i1 + 1, j, sock)


# ================================================================ sprite panels (wings, ribbons, halos)
# A panel is a one pixel thick box whose sides are transparent and whose front and back carry a cutout
# silhouette (entityCutout alpha-tests it), like vanilla's flat wing planes but with box UV.


def inside(pt, poly):
    x, y = pt
    c = False
    for k in range(len(poly)):
        (x1, y1), (x2, y2) = poly[k], poly[k - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c


def segd(p, a, b):
    (px, py), (ax, ay), (bx, by) = p, a, b
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / max(1e-9, dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy), t


def bez(a, c, b, n=8):
    return [((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1])
            for t in (k / n for k in range(n + 1))]


def scallop(a, b, toward, sag=.3):
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    c = (m[0] + (toward[0] - m[0]) * sag, m[1] + (toward[1] - m[1]) * sag)
    return bez(a, c, b)


class Shape:
    """A painted cutout: poly (outline), bones (segments with a thickness), veins and holes, all in
    panel pixels with u outward from the root and v downward. fn(u, v, kind, level) may restyle."""

    def __init__(self, w, h, poly, bones=(), veins=(), holes=(), mat=None, bone=None, edge=None, rim=None, fn=None, grad=(.7, -.9)):
        self.w, self.h, self.poly, self.bones, self.veins, self.holes = w, h, poly, bones, veins, holes
        self.mat, self.bone, self.edge, self.rim, self.fn, self.grad = mat, bone, edge, rim, fn, grad

    def at(self, u, v):
        p = (u + .5, v + .5)
        for a, b, th in self.bones:
            d, t = segd(p, a, b)
            if d <= th: return ('bone', 1.0 if d < th * .45 and v + .5 <= a[1] + (b[1] - a[1]) * t else -.2)
        if not inside(p, self.poly): return None
        for (hx, hy, hr) in self.holes:
            dd = math.hypot(p[0] - hx, p[1] - hy)
            if dd < hr: return None
            if dd < hr + 1: return ('rim', 0)
        lvl = self.grad[0] + (self.grad[1] - self.grad[0]) * v / max(1, self.h - 1)
        for a, b in self.veins:
            if segd(p, a, b)[0] < .55: lvl -= .8; break
        # outline: a membrane pixel next to empty space is the trailing edge
        near = any(not inside((u + .5 + du, v + .5 + dv), self.poly) for du, dv in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if near: return ('edge', lvl - .9)
        return ('memb', lvl)

    def paint(self, F, out_i):
        for j in range(F.h):
            for i in range(F.w):
                u = i if out_i else F.w - 1 - i
                k = self.at(u, j)
                if k is None: F.px(i, j, None); continue
                kind, lvl = k
                if self.fn:
                    c = self.fn(u, j, kind, lvl)
                    if c is not False: F.px(i, j, c); continue
                if kind == 'bone': F.px(i, j, (self.bone, lvl))
                elif kind == 'rim': F.px(i, j, self.rim or (self.mat, -1.6))
                elif kind == 'edge': F.px(i, j, self.edge if self.edge is not None else (self.mat, lvl))
                else: F.px(i, j, (self.mat, lvl))


def panel(r, bone, mat, x0, y_top, z, shape, s, glowmat=None):
    """Place a Shape as a panel whose root edge is at x0 (outward for side s) and top at y_top."""
    w, h = shape.w, shape.h
    deco = {f: (lambda F: F.rect(0, 0, F.w, F.h, None)) for f in ('left', 'right', 'top', 'bottom')}
    deco['front'] = lambda F: shape.paint(F, s < 0)
    deco['back'] = lambda F: shape.paint(F, s > 0)
    r.box(bone, mat, x0 + s * w / 2, y_top - h, z, w, h, 1, deco=deco)


def batwing(w, h, wa, ha, inner_h, mat, bonem, holes=(), fn=None, sag=.32, edge=None, rim=None):
    """(arm panel, hand panel) of a bat wing. Hand panel: wrist at the top-inner corner, three fingers
    fanning to the leading tip, the middle and the trailing tip, scallops between them."""
    wr = (0, .5)
    t1, t2, t3, ib = (w - .5, 1.5), (w * .74, h * .56), (w * .34, h - .5), (0, inner_h)
    poly = [wr, t1] + scallop(t1, t2, wr, sag)[1:] + scallop(t2, t3, wr, sag)[1:] + scallop(t3, ib, wr, sag * .8)[1:]
    veins = [(wr, ((t1[0] + t2[0]) / 2 * .8, (t1[1] + t2[1]) / 2 * .8)), (wr, ((t2[0] + t3[0]) / 2 * .75, (t2[1] + t3[1]) / 2 * .75))]
    bones = [(wr, t1, 1.25), ((0, 1), t2, .95), ((0, 1), t3, .9)]
    hand = Shape(w, h, poly, bones, veins, holes, mat, bonem, edge=edge, rim=rim, fn=fn)
    ap = [(0, 0), (wa, 0), (wa, inner_h)] + scallop((wa, inner_h), (0, ha), (wa * .2, 0), sag * .7)[1:]
    arm = Shape(wa, ha, ap, [((0, .5), (wa, .5), .9)], [((wa * .5, 1), (wa * .35, ha * .8))], (), mat, bonem, edge=edge, rim=rim, fn=fn)
    return arm, hand


def seg_shape(w, h_in, h_out, mat, bonem, holes=(), fn=None, sag=.25, rim=None):
    """An arm or forearm membrane: bone along the top, a shallow scallop from the outer to the inner edge."""
    poly = [(0, 0), (w, 0), (w, h_out)] + scallop((w, h_out), (0, h_in), (w * .5, 0), sag)[1:]
    return Shape(w, h_in, poly, [((0, .5), (w, .5), .8)], [((w * .5, 1), (w * .3, h_in * .8))], holes, mat, bonem, rim=rim, fn=fn)


# ================================================================ STAGE 1 VAMPIRES: the clan bats

BAT = dict(
    vesper=dict(fur='5a1c26', furd='2e0c14', furl='9a4250', memb='9a1c30', vein='e04050', bone='1e0a10', face='7a4048', eye='ff3048',
                ear=7, extra='ruff'),
    strigoi=dict(fur='5e6a3e', furd='343c22', furl='94a06a', memb='70803e', vein='9cff5a', bone='26281a', face='a8b484', eye='9cff5a',
                 ear=10, extra='mange'),
    lilin=dict(fur='54387e', furd='2e1e4a', furl='dcd6f0', memb='6c42b4', vein='b76bff', bone='24163a', face='7a5a9a', eye='e0a8ff',
               ear=6, extra='moth'),
    draugr=dict(fur='6e6a72', furd='3e3c44', furl='a09ca4', memb='5a2a20', vein='ff6a2a', bone='d8ccb0', face='8a8488', eye='ff6a2a',
                ear=7, extra='bone'),
)


def bat(line):
    """Stage 1 of every vampire clan: a big fuzzy bat (rendered at 0.45), its head and face sized so the
    eyes, ears and fangs still read at the size of a parrot."""
    c = BAT[line]
    r = FRig(f'form_{line}_1', 4100 + ALL.index(line))
    fur = Mat('fur', c['fur'], 'fur', grain=.9)
    furd = Mat('furd', c['furd'], 'fur', grain=.9, shag=True)
    furl = Mat('furl', c['furl'], 'fur', grain=.8)
    memb = Mat('memb', c['memb'], 'membrane', grain=.45)
    bone = Mat('bone', c['bone'], 'bone', ring=2)
    face = Mat('face', c['face'], 'skin', grain=.7)
    eye = Mat('eye', c['eye'], 'glow')
    tooth = Mat('tooth', 'f4efe2', 'bone', grain=.4)
    vein = lit(c['vein']) if line in ('lilin', 'draugr') else c['vein']
    fang, mouth = 'f4efe2', '22060a'
    r.bone('base', (0, 9.5, 4.5))
    r.bone('hover', (0, 16, 40), 'base')
    r.bone('body', (0, 16, 1), 'hover')

    def belly(F):
        cx = F.w // 2
        for j in range(F.h):
            k = 3 - (j > F.h - 3)
            for i in range(cx - k, cx + k): F.px(i, j, (furl, .3 - .35 * (j > F.h - 4) + .5 * ((i + 2 * j) % 4 == 0) - .5 * ((i + 2 * j) % 4 == 2)))
        if line == 'strigoi':
            for i, j in ((cx - 2, 3), (cx + 1, 5), (cx, 2), (cx + 2, 6)): F.px(i, j, (face, -.4))
    r.box('body', fur, 0, 8, 1, 8, 9, 7, deco={'front': belly, 'back': lambda F: [F.px(F.w // 2 - (j % 2), j, (furd, 0)) for j in range(F.h)]})
    r.box('body', furd, 0, 14.5, 1.2, 10, 4, 8)
    if c['extra'] == 'ruff':
        gold = Mat('gold', 'e3b04b', 'gold')
        lace = Mat('lace', 'e6dccf', 'lace', grain=.5)

        def ruff(F):
            for i in range(F.w):
                F.px(i, F.h - 1, (lace, -1.4) if i % 2 else (lace, .2))
                F.px(i, 0, (lace, .9 - .8 * (i % 3 == 0)))
        r.box('body', lace, 0, 17.5, .8, 12, 2, 10, deco={sd: ruff for sd in SIDES})
        r.box('body', lace, 0, 14.5, -3.2, 4, 3, 1, deco={'front': lambda F: (F.px(1, 0, (lace, -1)), F.px(2, 1, (lace, -1)), F.px(1, 2, (lace, -1)))})
        r.box('body', gold, 0, 16, -3.9, 2, 2, 1, deco={'front': lambda F: (F.px(0, 0, lit('ff3048')), F.px(1, 1, (gold, -1)), F.px(1, 0, (gold, .8)))})
    if c['extra'] == 'mange':
        sk = Mat('sk', 'a8b484', 'skin', stain='4a3a2a', grain=.7)
        r.box('body', sk, 2, 10, -2.6, 3, 3, 1)
        r.box('body', sk, -4.2, 12, 2, 1, 3, 3)
        r.box('body', furd, 0, 18, 3, 5, 2, 3)
    if c['extra'] == 'moth':
        fluff = Mat('fluff', 'dcd6f0', 'fur', shag=True, grain=.6)
        r.box('body', fluff, 0, 14.5, .4, 11, 4, 9)
        r.box('body', fluff, 0, 11, -2.8, 5, 3, 1)
    if c['extra'] == 'bone':
        rib = Mat('rib', 'd8ccb0', 'bone', ring=2)
        rust = Mat('rust', P('draugr', 'dominant'), 'tatter', rag=2)
        for k in range(3): r.box('body', rib, 0, 9.5 + 2 * k, -2.8, 6 - (k == 0) * 2, 1, 1)
        r.box('body', rib, 0, 9, -2.8, 2, 7, 1)
        r.box('body', Mat('emb', 'ff6a2a', 'glow'), 1.5, 12.5, -2.7, 1, 1, 1)
        r.box('body', rust, 0, 15, 1.2, 11, 3, 9)
    # head: 8 wide, big glowing eyes, a nose-leaf snout and two real fangs
    r.bone('head', (0, 17.5, .5), 'body')
    hk = dict(f=fur, F=(fur, .8), d=(furd, -.5), D=(furd, -1.4), e=eye, E=(eye, -1.3), K='120608', s=face, S=(face, .8), t=(face, -1))
    rows = {'vesper': ['dfFffFfd', 'dDffffDd', 'fKEKKEKf', 'fKeKKeKf', 'fsffffsf', 'fsssssf.', 'ffssssff'],
            'strigoi': ['ssSssSss', 'tDssssDt', 'sKEKKEKs', 'sKeKKeKs', 'tsSttSst', 'ssttttss', 'tssssst.'],
            'lilin': ['FfFffFfF', 'dDffffDd', 'fKEKKEKf', 'fKeKKeKf', 'fffSSfff', 'fsssssf.', 'ffssssff'],
            'draugr': ['dSSSSSSd', 'SKKSSKKS', 'SKeSSeKS', 'SKKSSKKS', 'SSStSSSS', 'dStttSSd', 'ddSSSSdd']}[line]
    if line == 'draugr': hk.update(S=(M('d8ccb0', 'bone'), .4), t=(M('d8ccb0', 'bone'), -1.2))
    r.box('head', fur, 0, 17, 0, 8, 7, 7, deco={'front': lambda F: pix(F, rows, hk), 'top': lambda F: [F.px(F.w // 2 - (j % 2), j, (furd, 0)) for j in range(F.h)]})

    def snout(F):
        F.rect(0, 0, F.w, F.h, face)
        F.px(1, 0, (face, 1)); F.px(2, 0, (face, 1)); F.px(1, 1, (face, -2.4)); F.px(2, 1, (face, -2.4))
        F.rect(0, F.h - 1, F.w, 1, mouth)
    r.box('head', face, 0, 17, -4.5, 4, 3, 2, deco={'front': snout, 'top': lambda F: [F.px(i, F.h - 1, (face, .8)) for i in range(F.w)]})
    r.box('head', face, 0, 20, -4, 2, 2, 1, deco={'front': lambda F: (F.px(0, 0, (face, 1)), F.px(1, 0, (face, .4)), F.px(0, 1, (face, -.4)))})
    for sd in (-1, 1): r.box('head', tooth, sd * 1.5, 15.5, -4.8, 1, 2, 1, deco={'front': lambda F: (F.px(0, 0, (tooth, .6)), F.px(0, 1, (tooth, -.6)))})
    if line == 'vesper':
        for sd in (-1, 1): r.box('head', furd, sd * 2.5, 24, 1, 3, 1, 4)
    if line == 'lilin':
        ant = Mat('ant', 'dcd6f0', 'fur', grain=.5)
        for sd in (-1, 1):
            k = 'L' if sd > 0 else 'R'
            r.bone('ant' + k, (sd * 1.5, 24, -1.5), 'head')
            r.box('ant' + k, ant, sd * 1.5, 24, -1.5, 1, 5, 1)
            r.box('ant' + k, ant, sd * 2, 28, -1.5, 2, 1, 1)
            r.box('ant' + k, Mat('sig', 'e0a8ff', 'glow'), sd * 3, 28.5, -1.5, 1, 1, 1)
    if line == 'draugr':
        horn = Mat('horn', 'd8ccb0', 'bone', ring=2)
        for sd in (-1, 1):
            r.box('head', horn, sd * 4.5, 21, 1, 1, 3, 2)
            r.box('head', horn, sd * 5, 24, 1.5, 1, 2, 1)
    r.bone('jaw', (0, 17.5, -2), 'head')
    r.box('jaw', face, 0, 16, -3.4, 4, 1, 3, deco={'top': lambda F: (F.rect(0, 0, F.w, F.h, mouth), F.px(0, 0, fang), F.px(F.w - 1, 0, fang))})
    eh = c['ear']
    for sd, k in ((-1, 'R'), (1, 'L')):
        r.bone('ear' + k, (sd * 2.5, 23.5, .5), 'head')

        def inner(F, sd=sd):
            F.rect(1, 1, 1, F.h - 2, (face, -.4)); F.rect(0 if sd < 0 else 2, 2, 1, F.h - 3, (face, -1.2))
            if line == 'strigoi': F.px(2 if sd > 0 else 0, F.h - 3, None)
        r.box('ear' + k, fur, sd * 3, 23.5, .5, 3, eh, 1, deco={'front': inner})
        r.box('ear' + k, furd, sd * 3 + sd * .5, 23.5 + eh, .5, 2, 1, 1)
        r.box('ear' + k, furd, sd * 3 + sd * 1, 24.5 + eh, .5, 1, 1, 1)
    # wings: upper arm, forearm and hand, each a cutout membrane panel under a bone strut
    moth = line == 'lilin'
    holes = {'strigoi': [(5, 6, 1.3), (9, 10, 1.0)], 'draugr': [(6, 7, 1.2)]}.get(line, ())
    rim = lit('ff6a2a') if line == 'draugr' else (memb, -1.8)
    claw = Mat('claw', 'e6dcc4' if line == 'draugr' else '1a1014', 'bone', ring=2)
    fbone = Mat('fbone', 'cdbf9e', 'bone') if line == 'draugr' else bone

    def veined(u, v, kind, lvl):
        if kind == 'memb' and line == 'vesper' and (u * 3 + v * 5) % 23 == 0: return (memb, lvl + 1.2)
        if kind == 'memb' and line == 'draugr' and (u * 7 + v * 3) % 29 == 0: return lit('ff6a2a')
        return False
    for s, k in ((-1, 'R'), (1, 'L')):
        a, b, h = 'wing' + k, 'wing' + k + '2', 'wing' + k + '3'
        r.bone(a, (s * 4, 16.5, 1), 'body')
        r.box(a, bone, s * 7.5, 15.5, 1, 7, 2, 2)
        panel(r, a, memb, s * 4, 16, 1, seg_shape(7, 10, 9, memb, fbone, fn=veined), s)
        r.bone(b, (s * 11, 16.5, 1), a)
        r.box(b, bone, s * 16, 15.5, 1, 10, 2, 2)
        r.box(b, bone, s * 11, 15, 1, 3, 3, 3)
        panel(r, b, memb, s * 11, 16, 1.1, seg_shape(10, 9, 8, memb, fbone, holes=[(4, 5, 1.1)] if line == 'strigoi' else (), fn=veined, rim=rim), s)
        r.bone(h, (s * 21, 16.5, 1), b)
        r.box(h, claw, s * 21, 17, .5, 1, 2 + (line == 'draugr'), 1)
        if line == 'draugr':
            r.box(h, claw, s * 21.5, 19, .5, 2, 1, 1)
            r.box(b, claw, s * 11.5, 17.5, .5, 1, 2, 1)
        if moth:
            pale = Mat('pale', 'cfc6ec', 'membrane')
            fore = Shape(15, 14, [(0, .5), (7, 0), (12, 1), (14.5, 3.5), (14.5, 6.5), (12.5, 10), (8, 13.5), (3, 12.5), (0, 8)],
                         [((0, .5), (13, 2), .9)], [((0, 1), (11, 9)), ((0, 2), (6, 12)), ((0, 1), (14, 5))], (), memb, fbone, edge=(pale, .4),
                         fn=lambda u, v, kind, lvl: (lit('ffffff') if math.hypot(u + .5 - 9, v + .5 - 6.5) < 1.1 else lit('b76bff')
                                                     if math.hypot(u + .5 - 9, v + .5 - 6.5) < 2.6 and kind != 'bone' else
                                                     (memb, lvl + 1.4) if kind == 'memb' and (u + v) % 6 == 0 else False))
            panel(r, h, memb, s * 21, 17.5, 1.2, fore, s)
            r.bone(a + '4', (s * 5, 9, 1), a)
            hind = Shape(11, 9, [(0, .5), (6, 0), (10.5, 2), (10.5, 5), (7, 8.5), (3, 8.5), (0, 6)], (), [((0, 1), (9, 5)), ((0, 2), (5, 8))], (),
                         memb, fbone, edge=(pale, .2),
                         fn=lambda u, v, kind, lvl: lit('d79bff') if math.hypot(u + .5 - 6, v + .5 - 4) < 1.4 else False)
            panel(r, a + '4', memb, s * 5, 9.5, 1.3, hind, s)
            continue
        arm_, hand = batwing(12, 15, 1, 1, 8, memb, fbone, holes=holes, fn=veined, rim=rim)
        panel(r, h, memb, s * 21, 17, 1.2, hand, s)
        if line == 'draugr':
            for (u, v) in ((12, 1.5), (8.9, 8.4), (4.1, 14.5)): r.box(h, claw, s * (21 + u), 16.5 - v, 1.2, 1, 1, 1)
    # feet and the tail membrane
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('foot' + k, (s * 2, 8.5, 2), 'body')
        r.box('foot' + k, furd, s * 2, 5, 2, 2, 4, 2)
        for dx in (-.5, .5): r.box('foot' + k, Mat('toe', '1a1014' if line != 'draugr' else 'd8ccb0', 'bone', ring=2), s * 2 + dx, 4, 1.2, 1, 1, 2)
    r.bone('tail', (0, 8.5, 4), 'body')
    r.box('tail', memb, 0, 3, 4.2, 6, 5, 1)
    B = r.base
    B.update({'body': (12, 0, 0), 'head': (-12, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['wing' + k] = mirror(s, (0, -12, 4)); B['wing' + k + '2'] = mirror(s, (0, 18, 4)); B['ear' + k] = mirror(s, (-8, 0, -22 if line != 'strigoi' else -34))
        B['foot' + k] = (10, 0, 0); B['wing' + k + '3'] = mirror(s, (0, -10, -8))
        if moth: B['wing' + k + '4'] = mirror(s, (0, 10, -12))
    r.spring([n for n in r.bones if n.startswith('wing') and n[-1] in '34'], 4, .3, (0, 1, 1), 18)
    r.spring(['tail', 'footL', 'footR', 'earL', 'earR'] + [n for n in ('antL', 'antR') if n in r.bones], 3.2, .3, (1, 0, 1), 26)

    def beat(t, amp=1., sweep=1., body=1.):
        f = flapf(t)
        p = {'hover': (-2.6 * f * body, 0, 0), 'body': (2.5 * f * body, 0, 0), 'head': (-2 * f * body, 0, 0), 'jaw': (0, 0, 0)}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['wing' + k] = mirror(s, (0, 10 * f * sweep * amp, 46 * f * amp))
            p['wing' + k + '2'] = mirror(s, (0, -16 * min(0, f) * amp - 18 * max(0, -wave(t, 1, .1)) * amp, 22 * f * amp))
        return p
    loop(r, 'idle', .6, lambda t: merge(beat(t, .62), {'head': (0, W(t, 6, 1, .2), W(t, 3, 1, .4))}, sides('ear', (W(t, 4, 1, .3), 0, 0))))
    loop(r, 'walk', .8, lambda t: {'body': (18, 0, W(t, 4)), 'head': (-14, W(t, -5), 0), 'footL': (20, 0, 0), 'footR': (20, 0, 0), 'tail': (14, 0, 0)})
    loop(r, 'fly', .5, lambda t: merge(beat(t, 1.15, 1.3, 1.4), {'base': (62, 0, 0), 'head': (-56, 0, 0), 'footL': (40, 0, 0), 'footR': (40, 0, 0), 'tail': (30, 0, 0)}))
    loop(r, 'swim', 1.2, lambda t: merge(beat(t, .45, 2.2, .5), {'base': (78, 0, 0), 'head': (-64, 0, 0), 'footL': (30 + W(t, 20, 2), 0, 0),
                                                                  'footR': (30 - W(t, 20, 2), 0, 0)}))
    lunge = merge({'body': (-26, 0, 0), 'head': (12, 0, 0), 'jaw': (26, 0, 0)}, sides('wing', (0, -34, 30)), sides('foot', (-70, 0, 0)))
    bite = merge({'body': (34, 0, 0), 'head': (-30, 0, 0), 'jaw': (-6, 0, 0)}, sides('wing', (0, 30, -36)), sides('foot', (-40, 0, 0)), {'hover': (6, 0, 0)})
    once(r, 'strike', .5, [(0, {}), (.3, lunge), (.55, bite), (.75, bite), (1, {})], .55)
    peck = merge({'body': (44, 0, 0), 'head': (-10, 0, 0), 'jaw': (20, 0, 0)}, sides('wing', (0, 0, -20)), sides('foot', (-80, 0, 0)), {'hover': (5, 0, 0)})
    scrape = merge({'body': (58, 0, 0), 'head': (8, 0, 0), 'jaw': (0, 0, 0)}, sides('wing', (0, 10, -34)), sides('foot', (-20, 0, 0)), {'hover': (7, 0, 0)})
    once(r, 'mine', .5, [(0, {}), (.3, peck), (.55, scrape), (.75, scrape), (1, {})], .55)
    wrap = merge({'body': (-6, 0, 0), 'head': (16, 0, 0)}, sides('wing', (0, -70, -40)), {'wingL2': (0, -110, 0), 'wingR2': (0, 110, 0)})
    burst = merge({'body': (-18, 0, 0), 'head': (-24, 0, 0), 'jaw': (34, 0, 0)}, sides('wing', (0, 14, 58)), sides('ear', (-20, 0, 10)))
    once(r, 'awaken', .7, [(0, wrap), (.32, shake(wrap, 6, 1)), (.56, burst), (.74, shake(burst, -5, 2)), (1, {})])
    return r


# ================================================================ humanoid toolkit


def pix(F, rows, key, x0=0, y0=0, flip=False):
    """Paint a small pixel map: each char is looked up in key ('.' or a missing char keeps the pixel)."""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == '.' or ch not in key: continue
            F.px((F.w - 1 - (x0 + i)) if flip else x0 + i, y0 + j, key[ch])


def legs2(r, x, top, l1, m1, m2, w=2, d=2, foot=None, parent='base', claws=None, toe=0):
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * x, top, 0), parent)
        r.box('leg' + k, m1, s * x, top - l1, 0, w, l1, d)
        r.bone('shin' + k, (s * x, top - l1 + .5, 0), 'leg' + k)
        r.box('shin' + k, m2, s * x, 0, 0, w, top - l1, d)
        if foot: r.box('shin' + k, foot, s * x, 0, -.5 - toe / 2, w + (w < 3), 2, d + 1 + toe)
        if claws:
            for dx in ([-.5, .5] if w <= 2 else [-1, 0, 1]): r.box('shin' + k, claws, s * x + dx, 0, -d / 2 - 1.5 - toe, 1, 1, 2)


def digilegs(r, x, top, m1, m2, m3, claw, w=4, d=5, parent='base', s3=3):
    """Digitigrade legs: thigh, a backward hock and a long foot standing on the toes."""
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * x, top, 1), parent)
        r.box('leg' + k, m1, s * x, top - 7, .5, w, 7, d)
        r.bone('shin' + k, (s * x, top - 6.5, 2), 'leg' + k)
        r.box('shin' + k, m2, s * x, top - 12, 2.5, w - 1, 6, s3)
        r.bone('foot' + k, (s * x, top - 11.5, 3), 'shin' + k)
        r.box('foot' + k, m3, s * x, 1, 2, w - 1, top - 12.5, 2)
        r.box('foot' + k, m3, s * x, 0, .2, w, 1.5, w + 0)
        for dx in ([-1, 0, 1] if w >= 4 else [-.5, .5]): r.box('foot' + k, claw, s * x + dx, 0, -2.3, 1, 1, 1)


def arms2(r, x, y, m1, m2, mh, w=2, l1=6, l2=6, d=None, claws=None, parent='chest', hand=2):
    d = d or w
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('arm' + k, (s * x, y, 0), parent)
        r.box('arm' + k, m1, s * x, y - l1, 0, w, l1, d)
        r.bone('fore' + k, (s * x, y - l1 + .5, 0), 'arm' + k)
        r.box('fore' + k, m2, s * x, y - l1 - l2, 0, w, l2, d)
        r.bone('hand' + k, (s * x, y - l1 - l2 + .5, 0), 'fore' + k)
        r.box('hand' + k, mh, s * x, y - l1 - l2 - hand, 0, w, hand, d)
        if claws:
            m, ln = claws
            xs = [-.5, .5] if w <= 2 else [-1, 0, 1] if w == 3 else [-1.5, -.5, .5, 1.5]
            for q, dx in enumerate(xs): r.box('hand' + k, m, s * x + dx, y - l1 - l2 - hand - ln + (q in (0, len(xs) - 1)), -.5, 1, ln, 1)


def backwings(r, parent, x, y, z, segs, hand, mat, bonem, strut, fn=None, holes=(), rim=None, kind='bat', zstep=.15):
    """A pair of wings growing from the back: segs [(width, h_in, h_out)] then a hand panel
    (w, h, inner_h). Bones wingK, wingK2.. one per segment, the hand last."""
    for s, k in ((-1, 'R'), (1, 'L')):
        prev, x0 = parent, x
        for q, (w, hi, ho) in enumerate(segs):
            n = 'wing' + k + ('' if q == 0 else str(q + 1))
            r.bone(n, (s * x0, y, z), prev)
            r.box(n, strut, s * (x0 + w / 2), y - .5, z, w, 1, 2)
            panel(r, n, mat, s * x0, y, z + zstep * q, seg_shape(w, hi, ho, mat, bonem, fn=fn, rim=rim), s)
            prev, x0 = n, x0 + w
        n = 'wing' + k + str(len(segs) + 1)
        r.bone(n, (s * x0, y, z), prev)
        r.box(n, strut, s * x0, y - 1, z, 2, 2, 2)
        if kind == 'bat':
            hw, hh, ih = hand
            _, sh = batwing(hw, hh, 1, 1, ih, mat, bonem, holes=holes, fn=fn, rim=rim)
        else:
            sh = hand
        panel(r, n, mat, s * x0, y + .5, z + zstep * len(segs), sh, s)


def featherwing(w, h, mat, bonem, fn=None, rows=3):
    """A feathered wing panel: a curved leading edge, rows of feather tips along the trailing edge."""
    poly = [(0, 0), (w * .45, 0), (w * .8, 1.5), (w - .5, 3.5)]
    n = 7
    for q in range(n + 1):
        t = q / n
        ex, ey = (w - .5) * (1 - t) + 0 * t, 3.5 + (h - .5 - 3.5) * math.sin(t * math.pi / 2)
        poly.append((ex - 1.2, ey - 1.6) if q % 2 else (ex, ey))
    poly.append((0, h * .55))
    veins = [((w * .1 * q, 1), (w * (.15 + .12 * q), h * (.5 + .07 * q))) for q in range(1, 7)]
    return Shape(w, h, poly, [((0, .5), (w * .8, 1.5), 1.0)], veins, (), mat, bonem, fn=fn, grad=(1.0, -.5))


def handed(pose):
    """Mirror a pose across the body: L and R bones swap and every y and z rotation flips."""
    import re
    out = {}
    for b, v in pose.items():
        n = re.sub(r'(?<=.)([LR])(\d*)$', lambda m: ('R' if m.group(1) == 'L' else 'L') + m.group(2), b)
        out[n] = (v[0], -v[1], -v[2])
    return out


def life2(amp=1., look=6.):
    return BS.life(amp, look)


def biped_anims(r, o=None):
    """Seven clips for a humanoid form. Options: heavy (amplitude), flyer (wings beat in fly), floats
    (no stride, a hover bone bobs), claws (raking strike), tail / cape / hair lists, wings (bool),
    quad_walk (knuckle walking), hunch (lean added in fly/swim)."""
    o = o or {}
    A = o.get('heavy', 1.)
    tail, cape, hair = o.get('tail', []), o.get('cape', []), o.get('hair', [])
    ww = [n for n in r.bones if n.startswith('wing')]
    wings = bool(ww)
    nseg = max([int(n[5:]) if n[5:] else 1 for n in ww], default=0)
    flyer, floats = o.get('flyer', wings), o.get('floats', False)
    extra = o.get('extra', lambda t, c: {})

    def wingpose(z=0, y=0, z2=0, y2=0, z3=0, y3=0):
        p = {}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['wing' + k] = mirror(s, (0, y, z)); p['wing' + k + '2'] = mirror(s, (0, y2, z2)); p['wing' + k + '3'] = mirror(s, (0, y3, z3))
        return p

    def drift(t, a=1.):
        out = chainwave(tail, t, 8 * a, 1, .14) if tail else {}
        for q, n in enumerate(cape): out[n] = (W(t, 3 * a, 1, .1 * q), 0, W(t, 2 * a, 1, .2 + .1 * q))
        for q, n in enumerate(hair): out[n] = (W(t, 4 * a, 1, .15 * q), 0, W(t, 3 * a, 1, .3))
        return out
    hov = {'hover': None} if 'hover' in r.bones else {}

    def idle(t):
        p = merge(BS.life(o.get('breath', 1.) * A, o.get('look', 6))(t), drift(t), extra(t, 'idle'))
        if wings: p = merge(p, wingpose(W(t, 3, 1, .2), W(t, 2, 1, .3), W(t, 4, 1, .1)))
        if hov: p['hover'] = (W(t, 2.2), 0, 0)
        return p
    loop(r, 'idle', o.get('idle_len', 2.6), idle)

    def walk(t):
        if floats:
            p = {'body': (6, W(t, -4), W(t, 3, 1, .25)), 'chest': (W(t, 2, 2), W(t, 4), 0), 'head': (0, W(t, -4), 0)}
            p.update(sides('arm', (W(t, 8), 0, 0)))
            p['armL'], p['armR'] = (W(t, 10), 0, 0), (W(t, -10), 0, 0)
        elif o.get('quad_walk'):
            p = merge(BS.stride(t, 24 * A, 0, 30, 5), {'armL': (W(t, -34), 0, 0), 'armR': (W(t, 34), 0, 0), 'foreL': (pos(t, -24, 1, .25), 0, 0),
                                                       'foreR': (pos(t, -24, 1, .75), 0, 0)})
        else:
            p = BS.stride(t, 28 * A, o.get('armswing', .6), 30, 4 * A)
            if 'footL' in r.bones: p = merge(p, {'footL': (pos(t, -20, 1, .3), 0, 0), 'footR': (pos(t, -20, 1, .8), 0, 0)})
        p = merge(p, drift(t, 1.6), {n: (14 + W(t, 6, 2, .1 * q), 0, 0) for q, n in enumerate(cape)}, extra(t, 'walk'))
        if wings: p = merge(p, wingpose(W(t, 4, 2), W(t, 3, 2, .1)))
        return p
    loop(r, 'walk', o.get('walk_len', 1.0), walk)

    def fly(t):
        if flyer:
            f = flapf(t)
            p = {'base': (o.get('fly_lean', 48), 0, 0), 'head': (-38 + 3 * f, 0, 0), 'chest': (-4 * f, 0, 0)}
            p.update(sides('leg', (22, 0, 4))); p['legL'] = (22 + W(t, 6, 1, .3), 0, 0); p['legR'] = (28 + W(t, 6, 1, .8), 0, 0)
            p.update(sides('shin', (18, 0, 0)))
            p.update(sides('arm', (26, 0, 16)))
            p = merge(p, wingpose(44 * f * o.get('beat', 1.), 12 * f, 22 * f, -14 * min(0, f), 10 * f, 0))
            if hov: p['hover'] = (-2 * f, 0, 0)
        elif floats:
            p = {'base': (16, 0, 0), 'head': (-14, 0, 0), 'chest': (-4 + W(t, 3), 0, 0)}
            p.update(sides('arm', (W(t, 6, 1, .2) + 10, 0, 24 + W(t, 6))))
            p.update(sides('fore', (-20, 0, 0)))
            if hov: p['hover'] = (W(t, 3), 0, 0)
        else:
            p = {'legL': (-50 + W(t, 6), 0, 0), 'shinL': (72, 0, 0), 'legR': (12 + W(t, 6, 1, .5), 0, 0), 'shinR': (34, 0, 0),
                 'chest': (-8, 0, 0), 'head': (-12, 0, 0), 'body': (-6, 0, 0)}
            p.update(sides('arm', (-36 + W(t, 10, 2), 0, 50 + W(t, 8, 2, .2))))
            p.update(sides('fore', (-24, 0, 0)))
            if 'footL' in r.bones: p.update(sides('foot', (-20, 0, 0)))
        p = merge(p, {n: (-34 + W(t, 8, 2, .1 * q), 0, W(t, 6, 1, .2 * q)) for q, n in enumerate(cape)},
                  chainwave(tail, t, 10, 1, .14) if tail else {}, {n: (-30, 0, 0) for n in tail[:1]}, {n: (-20, 0, 0) for n in hair}, extra(t, 'fly'))
        return p
    loop(r, 'fly', o.get('fly_len', .7 if flyer else 1.0), fly)

    def swim(t):
        u = t % 1
        # breaststroke: reach (0) -> sweep out (.35) -> tuck (.65) -> reach
        reach, sweep, tuck = (-168, 0, 10), (-96, 0, 78), (-24, 0, 26)
        ks = [(0, reach), (.35, sweep), (.65, tuck), (1, reach)]
        arm = [hermite([k[0] for k in ks], [k[1][ax] for k in ks], True)(u) for ax in range(3)]
        p = {'base': (80, 0, 0), 'head': (-70, 0, 0), 'chest': (W(t, 4), 0, 0)}
        for s, k in ((-1, 'R'), (1, 'L')):
            p['arm' + k] = mirror(s, tuple(arm))
            p['fore' + k] = (-60 * max(0, wave(t, 1, .4)), 0, 0)
        p['legL'], p['legR'] = (W(t, 20, 2), 0, 0), (W(t, -20, 2), 0, 0)
        p.update(sides('shin', (14, 0, 0)))
        if wings: p = merge(p, wingpose(-20, 50, 0, 50, 0, 20))
        p = merge(p, {n: (-60, 0, W(t, 6, 1, .2 * q)) for q, n in enumerate(cape)}, chainwave(tail, t, 12, 1, .14) if tail else {},
                  {n: (-60, 0, 0) for n in hair}, extra(t, 'swim'))
        return p
    loop(r, 'swim', o.get('swim_len', 1.4), swim)
    # strike: a raking blow with the right hand, the chest winding and unwinding
    wind = merge({'armR': (-150 * A, -10, -28), 'foreR': (-34, 0, 0), 'handR': (24, 0, 0), 'chest': (-8, -26, 0), 'head': (0, 16, 0), 'armL': (-20, 0, 16)},
                 extra(0, 'wind'))
    hit = merge({'armR': (-36, 0, 36), 'foreR': (-14, 0, 0), 'handR': (-30, 0, 0), 'chest': (14, 28, 0), 'head': (-8, -16, 0), 'armL': (10, 0, 10),
                 'legL': (-16, 0, 0)}, extra(0, 'hit'))
    if wings:
        wind, hit = merge(wind, wingpose(26, -18, 10)), merge(hit, wingpose(-10, 26, -8))
    wind, hit = handed(wind), handed(hit)
    once(r, 'strike', .5, [(0, {}), (.32, wind), (.56, hit), (.76, hit), (1, {})], .56)
    raise_ = {'armR': (-172, 0, -8), 'foreR': (-22, 0, 0), 'chest': (-10, -8, 0), 'head': (-8, 0, 0)}
    chop = {'armR': (-46, 0, 8), 'foreR': (-34, 0, 0), 'handR': (-44, 0, 0), 'chest': (24, 6, 0), 'head': (20, 0, 0), 'armL': (-24, 0, 6)}
    if floats or o.get('two_hand_mine'):
        raise_ = merge(raise_, {'armL': (-172, 0, 8), 'foreL': (-22, 0, 0)}); chop = merge(chop, {'armL': (-46, 0, -8), 'foreL': (-34, 0, 0)})
    raise_, chop = handed(raise_), handed(chop)
    once(r, 'mine', .5, [(0, {}), (.34, raise_), (.58, chop), (.78, shake(chop, -8)), (1, {})], .58)
    crouch = merge({'chest': (30, 0, 0), 'head': (30, 0, 0), 'body': (8, 0, 0)}, sides('arm', (24, 0, -18)), sides('fore', (-60, 0, 0)),
                   sides('leg', (-36, 0, 0)), sides('shin', (52, 0, 0)), extra(0, 'crouch'))
    burst = merge({'chest': (-22, 0, 0), 'head': (-34, 0, 0), 'jaw': (34, 0, 0)}, sides('arm', (-34, 0, 72)), sides('fore', (-24, 0, 0)), sides('hand', (-30, 0, 0)),
                  extra(0, 'burst'))
    if wings:
        crouch, burst = merge(crouch, wingpose(-24, -50, -10, -60)), merge(burst, wingpose(34, 10, 24, -10, 14))
    once(r, 'awaken', .7, [(0, crouch), (.28, shake(crouch, 5, 1)), (.56, burst), (.76, shake(burst, -5, 2)), (1, {})])


# ================================================================ STAGE 2 VAMPIRES: the half-turned

def skin_m(c, **o): return Mat('skin', c, 'skin', **o)


def body8(r, parent, leg, shin, boot, pelvis, torso, head, arm, fore, hand, torso_deco=None, head_deco=None, claws=None, legs=True,
          tw=8, td=5, lx=2, ax=6, top=12, chest_h=11, hw=8, hh=8, aw=4, l1=6, l2=4, legw=4):
    """A solid humanoid at vanilla player proportions: 4x4 legs and arms, an 8 wide torso, an 8x8x8 head.
    The head pivot sits at the top of the torso; arms hang from the shoulders to the hips."""
    if legs: legs2(r, lx, top, top / 2, leg, shin, w=legw, d=legw, foot=boot, parent=parent)
    r.bone('body', (0, top, 0), parent)
    r.box('body', pelvis, 0, top - 1.5, 0, tw, 3, td)
    r.bone('chest', (0, top + 1, 0), 'body')
    r.box('chest', torso, 0, top + 1, 0, tw, chest_h, td, deco=torso_deco)
    hy = top + 1 + chest_h
    r.bone('head', (0, hy, 0), 'chest')
    r.box('head', head, 0, hy, 0, hw, hh, hw, deco=head_deco)
    arms2(r, ax, hy, arm, fore, hand, aw, l1, l2, d=aw, claws=claws)
    return hy


def vamp2(line):
    """Stage 2: the half-turned vampire, a solid player-sized body with claws, fangs, torn clan dress
    and small wings."""
    r = FRig(f'form_{line}_2', 4200 + ALL.index(line))
    dom, sec, acc, light = (P(line, k) for k in ('dominant', 'second', 'accent', 'light'))
    eyeL = Mat('eye', light, 'glow')
    claw = Mat('claw', '1a1014' if line != 'draugr' else 'd8ccb0', 'bone', ring=2)
    fang, mouth, blood = 'f4efe2', '2a060c', '9a1424'
    r.bone('base', (0, 9.5, 4.5))
    top = 'base'
    if line == 'lilin':
        r.bone('hover', (0, 12, 40), 'base'); top = 'hover'
    if line == 'vesper':
        skin = skin_m('dcd0d6', grain=.8); coat = Mat('coat', '7a1628', 'tatter', rag=3, stain='2a0610'); lap = Mat('lap', '221016', 'cloth')
        vest = Mat('vest', 'c8203a', 'cloth', stitch=acc); trou = Mat('trou', '2c1c26', 'cloth'); hair = Mat('hair', '1c1018', 'hair')
        gold = Mat('gold', acc, 'gold'); shirt = Mat('shirt', 'eee6da', 'lace', grain=.5); boot = Mat('boot', '1a0e12', 'leather')
        memb = Mat('memb', '9a1c30', 'membrane', grain=.45); strut = Mat('strut', '1e0a10', 'bone', ring=2)

        def torso(F):
            c = F.w // 2
            F.rect(0, 0, 2, F.h, (lap, 0)); F.rect(F.w - 2, 0, 2, F.h, (lap, 0))
            F.rect(2, 0, F.w - 4, F.h, (vest, 0))
            for j in range(4, F.h - 1, 2): F.px(2, j, (gold, .5)); F.px(F.w - 3, j, (gold, -.3))
            F.rect(c - 1, 0, 2, 5, (shirt, .4)); F.px(c - 1, 4, (shirt, -1)); F.px(c, 3, (shirt, -.8))
            F.px(c - 1, 2, lit('ff3048')); F.px(c, 2, (gold, .6))
            F.rect(c, 7, 2, 2, (skin, 0)); F.px(c + 1, 8, (skin, -1)); F.px(c, 9, (vest, -1.5))
        key = dict(H=hair, h=(hair, .8), s=skin, b=(skin, .7), d=(skin, -1), D=(skin, -2.4), e=eyeL, E=(eyeL, -1.2), n=(skin, -1.6), m=mouth, f=fang, r=blood)
        face = ['HHHHHHHH', 'HhHHHHhH', 'HssHHssH', 'sDDssDDs', 'deEbbEed', 'dssnnssd', 'smfmmfms', 'dssrsssd']
        hy = body8(r, top, trou, trou, boot, trou, coat, skin, coat, coat, skin, torso_deco={'front': torso}, claws=(claw, 3),
                   head_deco={'front': lambda F: pix(F, face, key), 'left': lambda F: (F.rect(0, 0, F.w, 2, hair), F.rect(F.w - 4, 0, 4, F.h - 2, hair)),
                              'right': lambda F: (F.rect(0, 0, F.w, 2, hair), F.rect(0, 0, 4, F.h - 2, hair)), 'back': solid(hair)})
        r.box('body', Mat('belt', '1a1014', 'leather'), 0, 12, 0, 9, 1, 6, deco={'front': lambda F: (F.rect(F.w // 2 - 1, 0, 2, 1, gold))})
        for s, k in ((-1, 'R'), (1, 'L')):
            r.bone('tail' + k, (s * 2.2, 13, 2.8), 'body')
            r.box('tail' + k, coat, s * 2.2, 2, 3, 4, 11, 1, deco={'front': lambda F: F.rect(0, 0, F.w, F.h - 2, (lap, 0), keep=True)})
        r.box('chest', coat, 0, 22, .5, 10, 2, 6, deco={'top': lambda F: F.rect(1, 1, F.w - 2, F.h - 2, (lap, 0))})
        for s in (-1, 1): r.box('chest', coat, s * 3.5, 23.5, 3, 3, 4, 1, deco={'front': solid((lap, .3)), 'back': lambda F: F.rect(0, 0, F.w, 1, (gold, 0))})
        r.box('head', hair, 0, hy + 8, .5, 8, 1, 8)
        r.box('head', hair, 0, hy + 9, 1.5, 6, 1, 5)
        r.box('head', hair, 0, hy + 3, 4.3, 8, 5, 1)
        for s in (-1, 1): r.box('head', skin, s * 4.5, hy + 4, .5, 1, 3, 2, deco={'front': lambda F: (F.px(0, 0, (skin, .6)), F.px(0, 2, (skin, -1)))})
        for s, k in ((-1, 'R'), (1, 'L')):
            r.box('fore' + k, shirt, s * 6, 14, 0, 5, 2, 5, deco={sd: (lambda F: [F.px(i, F.h - 1, (shirt, -1.2)) for i in range(0, F.w, 2)]) for sd in SIDES})
            r.box('arm' + k, coat, s * 6.2, 21.5, 0, 5, 3, 5, deco={'top': lambda F: F.rect(0, F.h - 1, F.w, 1, (gold, 0))})
        r.box('foreR', skin, -6, 16, -2.1, 2, 2, 1)
        backwings(r, 'chest', 2, 22, 3.2, [(5, 8, 7)], (10, 12, 7), memb, strut, strut)
        B = r.base
        B.update({'chest': (6, 0, 0), 'head': (-6, 0, 0)})
        for s, k in ((-1, 'R'), (1, 'L')):
            B['arm' + k] = mirror(s, (-6, 0, 6)); B['fore' + k] = (-12, 0, 0); B['hand' + k] = (-16, 0, 0)
            B['wing' + k] = mirror(s, (0, 24, 38)); B['wing' + k + '2'] = mirror(s, (0, 26, -32))
        r.spring(['tailL', 'tailR'], 1.8, .32, (1, 0, 1), 35)
        r.spring(['wingL2', 'wingR2'], 3.2, .3, (0, 1, 1), 20)
        biped_anims(r, dict(cape=['tailL', 'tailR'], beat=.9))
    if line == 'strigoi':
        skin = skin_m('a2ae84', stain='3a3a22', grain=.8); skind = skin_m('7c8862', grain=.8); robe = Mat('robe', '4e5636', 'tatter', rag=4, stain='1a1a10')
        trim = Mat('trim', dom, 'cloth'); bone = Mat('bone', acc, 'bone', ring=2); memb = Mat('memb', '7a8a4a', 'membrane', grain=.45)
        nail = Mat('nail', '22200e', 'bone', ring=2)

        def ribs(F):
            c = F.w // 2
            F.rect(0, 0, 2, F.h, (robe, 0)); F.rect(F.w - 2, 0, 2, F.h, (robe, 0))
            for j in range(1, F.h - 3, 2):
                for i in range(2, F.w - 2):
                    if i not in (c - 1, c): F.px(i, j, (skin, -1.2))
            for j in range(F.h - 3): F.px(c - 1, j, (skin, .7 - (j % 2)))
            F.rect(2, F.h - 3, F.w - 4, 3, (robe, -.3))
            F.rect(2, 0, 1, F.h, (trim, 0)); F.rect(F.w - 3, 0, 1, F.h, (trim, 0))
        key = dict(s=skin, S=(skin, .8), v=(M('6a7a8a'), 0), d=(skin, -1), D=(skin, -2.4), e=eyeL, n=(skin, -2.6), m=mouth, f=fang, t=(skind, -.6))
        face = ['sSsSSsSs', 'svssssvs', 'SSSSSSSS', 'DeeDDeeD', 'dDDssDDd', 'ssnDDnss', 'mmmffmmm', 'tdmffmdt']
        hy = body8(r, top, robe, skind, None, robe, skin, skin, skin, skind, skind, torso_deco={'front': ribs}, claws=(nail, 5), chest_h=10, l2=5,
                   head_deco={'front': lambda F: pix(F, face, key), 'top': lambda F: [F.px(i, j, (skin, .5)) for i in range(F.w) for j in range(F.h) if (i * j) % 5 == 1]})
        for s, k in ((-1, 'R'), (1, 'L')):
            r.box('shin' + k, skind, s * 2, 0, -.8, 4, 1, 6)
            for dx in (-1, 0, 1): r.box('shin' + k, nail, s * 2 + dx, 0, -4.3, 1, 1, 1)
            r.box('arm' + k, robe, s * 6.2, 20, 0, 5, 4, 5)
        for n, z in (('robeF', -2.8), ('robeB', 3)):
            r.bone(n, (0, 12.5, z), 'body')
            r.box(n, robe, 0, 2, z, 7, 10, 1, deco={'front' if z < 0 else 'back': lambda F: F.rect(0, 0, 1, F.h - 2, (trim, 0))})
        r.box('chest', robe, 0, 19, 3, 10, 4, 3, deco={'top': lambda F: F.rect(1, 0, F.w - 2, F.h - 1, (robe, -1))})
        for s, k in ((-1, 'R'), (1, 'L')):
            r.bone('ear' + k, (s * 4, hy + 5, 0), 'head')
            r.box('ear' + k, skin, s * 4.5, hy + 3, .5, 1, 4, 4, deco={'left' if s < 0 else 'right': lambda F: F.rect(0, 1, F.w - 1, F.h - 1, (skind, -1.2))})
            r.box('ear' + k, skin, s * 4.5, hy + 7, 2, 1, 3, 2)
            r.box('ear' + k, skind, s * 4.5, hy + 10, 3, 1, 2, 1)
        backwings(r, 'chest', 2, 21, 3.4, [(4, 7, 6)], (9, 10, 6), memb, Mat('mb', '3a3e26', 'bone', ring=2), Mat('st', '3a3e26', 'bone', ring=2),
                  holes=[(3, 4, 1.1), (6, 7, .9)])
        B = r.base
        B.update({'chest': (30, 0, 0), 'head': (-38, 0, 0), 'body': (8, 0, 0), 'robeF': (-8, 0, 0)})
        for s, k in ((-1, 'R'), (1, 'L')):
            B['arm' + k] = mirror(s, (-30, 0, 10)); B['fore' + k] = (-40, 0, 0); B['hand' + k] = (30, 0, 0)
            B['leg' + k] = (-16, 0, 0); B['shin' + k] = (22, 0, 0); B['ear' + k] = mirror(s, (-20, 30, -24))
            B['wing' + k] = mirror(s, (0, 28, 26)); B['wing' + k + '2'] = mirror(s, (0, 28, -36))
        r.spring(['robeF', 'robeB'], 1.8, .3, (1, 0, 1), 30)
        r.spring(['earL', 'earR'], 3.4, .25, (1, 0, 1), 20)
        r.spring(['handL', 'handR', 'wingL2', 'wingR2'], 2.8, .3, (1, 1, 1), 20)
        biped_anims(r, dict(cape=['robeF', 'robeB'], breath=1.4, look=9, armswing=.3))
    if line == 'lilin':
        skin = skin_m('e2d6ec', grain=.7); dress = Mat('dress', '3a2060', 'scallop', period=5); dressl = Mat('dressl', '7a3ccc', 'cloth', stitch='c9d2e6')
        silver = Mat('silver', 'd0d8ea', 'metal'); hair = Mat('hair', '2e1a44', 'hair'); hat = Mat('hat', '24163c', 'cloth')
        sig = Mat('sig', light, 'glow'); smoke = Mat('smoke', '4a2e74', 'void'); nail = Mat('nail', '2a1040', 'bone', ring=2)
        memb = Mat('memb', '6c42b4', 'membrane', grain=.45)

        def bodice(F):
            c = F.w // 2
            for j in range(F.h): F.px(c - 1 + (j % 2), j, (silver, .4))
            F.rect(c - 2, 0, 4, 3, (skin, 0)); F.px(c - 1, 2, (skin, -1)); F.px(c, 2, (skin, -1))
            F.rect(0, 0, 1, F.h, (dress, 0)); F.rect(F.w - 1, 0, 1, F.h, (dress, 0))
            F.px(1, 5, sig); F.px(F.w - 2, 5, sig)
        key = dict(H=hair, h=(hair, .9), s=skin, d=(skin, -1), D=(skin, -2.2), b=(skin, .6), e=eyeL, E=(eyeL, -1.2), m=(M('8a1a5a'), 0), g=lit(light), l=(skin, -.6))
        face = ['HHHHHHHH', 'HHhbgbhH', 'HsbbbbsH', 'HDDssDDH', 'HeEssEeH', 'hsbllbsh', 'hssmmssh', 'h.ssss.h']
        hy = body8(r, top, dress, dress, None, dressl, dressl, skin, dressl, skin, skin, legs=False, torso_deco={'front': bodice}, claws=(nail, 3),
                   head_deco={'front': lambda F: pix(F, face, key), 'left': solid(hair), 'right': solid(hair), 'back': solid(hair)})
        prev = 'body'
        for q, (y, h, w, d) in enumerate([(6.5, 4, 10, 7), (2.5, 4, 12, 9)]):
            n = 'skirt%d' % (q + 1)
            r.bone(n, (0, y + h, .2), prev)

            def hem(F, q=q):
                for i in range(F.w):
                    F.px(i, F.h - 1, (dressl, .3) if q == 0 else (silver, 0), keep=True)
                    if q == 1 and i % 3 == 1: F.px(i, F.h - 2, sig, keep=True)
                for i in range(1, F.w - 1, 3): F.px(i, 0, (dressl, -.4), keep=True)
            r.box(n, dress, 0, y, .2, w, h, d, deco={sd: hem for sd in SIDES})
            prev = n
        for q, (x, z) in enumerate([(-3.5, -3.5), (3.5, -3.5), (-2.5, 4), (3, 4), (0, 4.5)]):
            par = 'skirt2'
            for t in range(3):
                n = 'smoke%d%s' % (q, 'abc'[t])
                r.bone(n, (x, 3 - 2 * t, z), par)
                r.box(n, smoke if t < 2 else sig, x, 1 - 2 * t, z, 2 if t == 0 else 1, 2, 2 if t == 0 else 1)
                par = n
        r.box('chest', dress, 0, 22, .6, 10, 2, 6)
        r.bone('hair', (0, hy + 6, 4), 'head')
        r.box('hair', hair, 0, 12, 4.4, 8, 14, 1, deco={'back': lambda F: [F.px(i, j, (hair, .9)) for i in range(0, F.w, 2) for j in range(3, F.h)],
                                                       'front': solid((hair, -1.5))})
        r.box('head', hat, 0, hy + 8, .2, 14, 1, 14, deco={'top': lambda F: [F.px(i, j, (hat, -1)) for i in range(4, F.w - 4) for j in range(4, F.h - 4)],
                                                          'bottom': solid((hat, -1.5))})
        r.box('head', hat, 0, hy + 9, .5, 8, 3, 8, deco={sd: (lambda F: [F.px(i, F.h - 1, lit(light) if i % 3 == 1 else (dressl, 0)) for i in range(F.w)]) for sd in SIDES})
        r.bone('hat', (0, hy + 12, .8), 'head')
        r.box('hat', hat, 0, hy + 12, .8, 6, 3, 6)
        r.box('hat', hat, 0, hy + 15, 1.3, 4, 3, 4)
        r.bone('hat2', (0, hy + 18, 1.3), 'hat')
        r.box('hat2', hat, 0, hy + 18, 1.8, 2, 3, 2)
        r.box('hat2', sig, 0, hy + 21, 2.2, 1, 1, 1)
        for s, k in ((-1, 'R'), (1, 'L')):
            r.bone('sleeve' + k, (s * 6, 20, 0), 'arm' + k)
            r.box('sleeve' + k, dress, s * 6, 14, .5, 6, 6, 6, deco={sd: (lambda F: F.rect(0, F.h - 1, F.w, 1, (silver, 0))) for sd in SIDES})
        fore = Shape(12, 11, [(0, .5), (5, 0), (10, 1), (11.5, 3), (11.5, 6), (9.5, 9), (5.5, 10.5), (2, 10), (0, 6)], [((0, .5), (10, 1.5), 1.0)],
                     [((0, 1), (9, 8)), ((0, 2), (4, 10))], (), memb, Mat('mb', '24163a', 'bone'), edge=(M('dcd6f0', 'cloth'), .3),
                     fn=lambda u, v, kind, lvl: (lit('ffffff') if math.hypot(u + .5 - 7, v + .5 - 5) < 1 else lit(light)
                                                 if math.hypot(u + .5 - 7, v + .5 - 5) < 2.2 and kind != 'bone' else False))
        backwings(r, 'chest', 2, 22, 3.2, [(3, 5, 4)], fore, memb, Mat('mb2', '24163a', 'bone'), Mat('st2', '24163a', 'bone'), kind='moth')
        B = r.base
        B.update({'head': (-4, 0, 0), 'hat': (-14, 0, 6), 'hat2': (-26, 0, 10), 'hair': (10, 0, 0)})
        for s, k in ((-1, 'R'), (1, 'L')):
            B['arm' + k] = mirror(s, (-22, 0, 14)); B['fore' + k] = (-40, 0, 0); B['hand' + k] = (-20, 0, 6 * s)
            B['wing' + k] = mirror(s, (0, 30, 30)); B['wing' + k + '2'] = mirror(s, (0, 24, 6)); B['sleeve' + k] = (24, 0, 0)
        smokes = [n for n in r.bones if n.startswith('smoke')]
        for n in smokes: B[n] = (18 if n.endswith('a') else 14, 0, 0)
        r.spring(['skirt1', 'skirt2', 'hair', 'hat', 'hat2', 'sleeveL', 'sleeveR'], 1.8, .32, (1, 0, 1), 30)
        r.spring(smokes, 1.4, .25, (1, 0, 1), 40)

        def wisp(t, c):
            out = {}
            lift = 26 if c in ('fly', 'swim') else 0
            for q in range(5):
                for i, x in enumerate('abc'):
                    out['smoke%d%s' % (q, x)] = (W(t, 10 + 6 * i, 1, .13 * i + .2 * q) + lift * (i + 1) / 2, 0, W(t, 12 + 4 * i, 1, .1 * i + .3 * q))
            return out if c in ('idle', 'walk', 'fly', 'swim') else {}
        biped_anims(r, dict(floats=True, hair=['hair'], cape=['skirt1', 'skirt2'], extra=wisp, breath=.9, look=7))
    if line == 'draugr':
        iron = Mat('iron', '7a7682', 'metal', stain='7a3a1e'); irond = Mat('irond', '4a4650', 'metal'); rust = Mat('rust', '8a3a22', 'metal')
        chain = Mat('chain', '86848e', 'chain'); flesh = skin_m('7a8494'); bone = Mat('bone', 'e0d4b8', 'bone', ring=2)
        tab = Mat('tab', dom, 'tatter', rag=3, stain='3a0c06'); boot = Mat('boot', '2e282c', 'metal'); ember = Mat('ember', light, 'glow')
        memb = Mat('memb', '5a2a20', 'membrane', grain=.5)

        def plate(F):
            c = F.w // 2
            F.rect(c - 2, 0, 4, F.h, (tab, 0))
            for j in range(F.h): F.px(c - 2, j, (tab, -1.2)); F.px(c + 1, j, (tab, -.6))
            F.rect(0, 0, F.w, 2, (iron, .6)); F.px(1, 1, (iron, 1.6)); F.px(F.w - 2, 1, (iron, 1.6))
            F.px(1, 6, (flesh, 0)); F.px(1, 7, (bone, .4)); F.px(c, 3, ember)
        key = dict(I=iron, i=(iron, -1.2), J=(iron, 1), k=(irond, -2), K='0c0606', e=ember, E=(ember, -1.3), b=(bone, 0), B=(bone, -1))
        face = ['JJJJJJJJ', 'IiIIIIiI', 'iKKIIKKi', 'KeEKKEeK', 'iKKIIKKi', 'IIiIIiII', 'IkbBBbkI', 'iIkkkkIi']
        hy = body8(r, top, Mat('trou', '3a3238', 'cloth'), iron, boot, irond, iron, iron, iron, irond, irond, torso_deco={'front': plate}, claws=(bone, 3),
                   head_deco={'front': lambda F: pix(F, face, key)})
        for n, z in (('mailF', -2.8), ('mailB', 2.8)):
            r.bone(n, (0, 12, z), 'body')
            r.box(n, tab if n == 'mailF' else chain, 0, 3, z, 5 if n == 'mailF' else 8, 9, 1,
                  deco={'front': lambda F: F.rect(0, F.h - 1, F.w, 1, (rust, 0))} if n == 'mailB' else None)
        for s, k in ((-1, 'R'), (1, 'L')):
            r.box('arm' + k, iron, s * 6.5, 20, 0, 6, 4, 6, deco={'top': lambda F: [F.px(i, F.h // 2, (rust, 0)) for i in range(F.w)],
                                                                 'front': lambda F: (F.px(1, 1, (iron, 1.6)), F.px(F.w - 2, 1, (iron, 1.6)))})
            r.box('arm' + k, bone, s * 7.5, 24, .5, 1, 2, 1)
            r.box('arm' + k, bone, s * 8, 26, .8, 1, 1, 1)
            r.box('leg' + k, irond, s * 2, 10, -.4, 5, 2, 5)
            r.bone('cape' + k, (s * 2.6, 24, 3.2), 'chest')
            r.box('cape' + k, tab, s * 2.6, 3, 3.4, 5, 21, 1)
        r.box('head', irond, 0, hy + 8, 0, 9, 1, 9)
        r.box('head', iron, 0, hy + 9, .5, 2, 1, 6)
        for s in (-1, 1):
            r.box('head', bone, s * 4.8, hy + 5, -.5, 1, 2, 2)
            r.box('head', bone, s * 5.3, hy + 7, 0, 1, 3, 1)
            r.box('head', bone, s * 5.3, hy + 10, .8, 1, 1, 1)
        backwings(r, 'chest', 2, 22, 3.6, [(4, 6, 5)], (9, 10, 6), memb, bone, bone, holes=[(4, 5, 1.2)], rim=lit(light))
        B = r.base
        B.update({'chest': (6, 0, 0), 'head': (-6, 0, 0)})
        for s, k in ((-1, 'R'), (1, 'L')):
            B['arm' + k] = mirror(s, (-6, 0, 6)); B['fore' + k] = (-12, 0, 0); B['hand' + k] = (-10, 0, 0)
            B['cape' + k] = mirror(s, (6, 0, 4)); B['wing' + k] = mirror(s, (0, 30, 32)); B['wing' + k + '2'] = mirror(s, (0, 26, -26))
        r.spring(['capeL', 'capeR', 'mailF', 'mailB'], 1.6, .32, (1, 0, 1), 35)
        biped_anims(r, dict(cape=['capeL', 'capeR'], heavy=1.1, breath=1.1, beat=.8))
    return r


# ================================================================ STAGE 3 VAMPIRES: the clan monsters

def vamp3(line):
    """Stage 3: the full clan monster, clearly heavier than a player: 5-6 px limbs, broad chests and
    shoulders, big heads and jaws."""
    r = FRig(f'form_{line}_3', 4300 + ALL.index(line))
    dom, sec, acc, light = (P(line, k) for k in ('dominant', 'second', 'accent', 'light'))
    eyeL = Mat('eye', light, 'glow')
    fang, mouth, blood = 'f4efe2', '2a060c', '9a1424'
    r.bone('base', (0, 9.5, 4.5))
    if line == 'vesper':
        skin = skin_m('d2c6d0', grain=.8); coat = Mat('coat', '6e1426', 'scallop', period=5); lap = Mat('lap', '1e0c14', 'cloth')
        vest = Mat('vest', 'c8203a', 'cloth', stitch=acc); gold = Mat('gold', acc, 'gold'); hair = Mat('hair', '1a0e16', 'hair')
        trou = Mat('trou', '2a1822', 'cloth'); boot = Mat('boot', '160a0e', 'leather'); lace = Mat('lace', 'e6dccf', 'lace', grain=.5)
        memb = Mat('memb', '9a1c30', 'membrane', grain=.45); strut = Mat('strut', '1e0a10', 'bone', ring=2); claw = Mat('claw', '160a0e', 'bone', ring=2)
        ruby = Mat('ruby', light, 'glow')

        def torso(F):
            c = F.w // 2
            F.rect(0, 0, 3, F.h, (lap, 0)); F.rect(F.w - 3, 0, 3, F.h, (lap, 0))
            F.rect(3, 0, F.w - 6, F.h, (vest, 0))
            for j in range(5, F.h - 1, 2): F.px(3, j, (gold, .6)); F.px(F.w - 4, j, (gold, -.2))
            F.rect(c - 2, 0, 4, 6, (lace, .3)); F.px(c - 1, 5, (lace, -1)); F.px(c, 4, (lace, -.8))
            F.rect(c - 1, 2, 2, 2, ruby); F.px(c - 1, 2, lit('ffd0d8'))
            F.rect(2, 0, 1, F.h, (gold, -.4)); F.rect(F.w - 3, 0, 1, F.h, (gold, -.4))
        key = dict(H=hair, h=(hair, .9), s=skin, b=(skin, .7), d=(skin, -1), D=(skin, -2.4), e=eyeL, E=(eyeL, -1.2), n=(skin, -1.8), m=mouth, f=fang,
                   r=blood, l=(skin, -.6))
        face = ['HHHHHHHH', 'HHhHHhHH', 'HsHHHHsH', 'sDDbbDDs', 'deEbbEed', 'dsbnnbsd', 'lmffffml', 'dlfmmfld', 'sdsrssds']
        hy = body8(r, 'base', trou, trou, boot, trou, coat, skin, coat, coat, skin, torso_deco={'front': torso}, claws=(claw, 5),
                   top=15, tw=12, td=6, lx=3, ax=8.5, chest_h=12, hh=9, aw=5, l1=7, l2=6, legw=5,
                   head_deco={'front': lambda F: pix(F, face, key), 'left': lambda F: (F.rect(0, 0, F.w, 3, hair), F.rect(F.w - 4, 0, 4, F.h - 2, hair)),
                              'right': lambda F: (F.rect(0, 0, F.w, 3, hair), F.rect(0, 0, 4, F.h - 2, hair)), 'back': solid(hair)})
        r.box('body', Mat('belt', '160a0e', 'leather'), 0, 15, 0, 13, 1, 7, deco={'front': lambda F: (F.rect(F.w // 2 - 1, 0, 2, 1, gold), F.px(F.w // 2, 0, ruby))})
        for n, x, z, w, d in (('coatB', 0, 3.6, 11, 1), ('coatL', 5.6, .5, 1, 6), ('coatR', -5.6, .5, 1, 6)):
            r.bone(n, (x, 15.5, z), 'body')
            r.box(n, coat, x, 2, z, w, 13, d, deco={'front' if n == 'coatB' else ('right' if x > 0 else 'left'): lambda F: F.rect(0, 0, F.w, F.h - 1, (lap, 0), keep=True)})
        for s in (-1, 1):
            r.box('chest', coat, s * 6.5, 26, 0, 4, 3, 7, deco={'top': lambda F: (F.rect(0, 0, F.w, 1, gold), F.rect(0, F.h - 1, F.w, 1, gold))})
            for q in range(3): r.box('chest', gold, s * (5 + q), 26.5, -3.7, 1, 1, 1)
        for s, k in ((-1, 'R'), (1, 'L')):
            r.bone('collar' + k, (s * 3, hy - .5, 2.4), 'chest')
            r.box('collar' + k, coat, s * 3.6, hy - .5, 3, 5, 11, 1, deco={'front': lambda F, s=s: (F.rect(0, 0, F.w, F.h, (vest, -.6)), F.rect(0, 0, F.w, 1, gold),
                                                                                                 F.rect(0 if s > 0 else F.w - 1, 0, 1, F.h, (gold, -.2)))})
            r.box('collar' + k, gold, s * 5.8, hy + 10.5, 3, 1, 1, 1)
            r.bone('ear' + k, (s * 4, hy + 5, .5), 'head')
            r.box('ear' + k, skin, s * 4.5, hy + 3, .5, 1, 4, 4, deco={'left' if s < 0 else 'right': lambda F: F.rect(0, 1, F.w - 1, F.h - 1, (skin, -1.2))})
            r.box('ear' + k, skin, s * 4.5, hy + 7, 1.5, 1, 3, 2)
            r.box('fore' + k, lace, s * 8.5, 15, 0, 6, 2, 6, deco={sd: (lambda F: [F.px(i, F.h - 1, (lace, -1.2)) for i in range(0, F.w, 2)]) for sd in SIDES})
        r.box('head', hair, 0, hy + 9, .8, 8, 1, 8)
        for q, (x, h, z) in enumerate([(-2.5, 3, 2.2), (0, 4, 2.8), (2.5, 3, 2.2)]): r.box('head', hair, x, hy + 10, z, 2, h, 3)
        r.box('head', hair, 0, hy + 3, 4.3, 8, 6, 1)
        backwings(r, 'chest', 3, 26, 3.8, [(8, 13, 12), (11, 12, 10)], (20, 24, 10), memb, strut, strut,
                  fn=lambda u, v, kind, lvl: (memb, lvl + 1.1) if kind == 'memb' and (u * 3 + v * 5) % 29 == 0 else False)
        B = r.base
        B.update({'chest': (4, 0, 0), 'head': (-4, 0, 0)})
        for s, k in ((-1, 'R'), (1, 'L')):
            B['arm' + k] = mirror(s, (-6, 0, 8)); B['fore' + k] = (-12, 0, 0); B['hand' + k] = (-16, 0, 0)
            B['collar' + k] = mirror(s, (-8, 18, -12)); B['ear' + k] = mirror(s, (-10, 20, -14))
            B['wing' + k] = mirror(s, (0, 22, 56)); B['wing' + k + '2'] = mirror(s, (0, 18, -46)); B['wing' + k + '3'] = mirror(s, (0, 16, -40))
            B['coat' + k] = mirror(s, (4, 0, 4))
        r.spring(['coatB', 'coatL', 'coatR'], 1.6, .32, (1, 0, 1), 35)
        r.spring(['wingL3', 'wingR3', 'wingL2', 'wingR2'], 2.6, .3, (0, 1, 1), 18)
        biped_anims(r, dict(cape=['coatB', 'coatL', 'coatR'], heavy=1.15, look=5, fly_lean=52))
    if line == 'strigoi':
        skin = skin_m('98a47a', stain='3a3a22', grain=.8); skind = skin_m('76825a', grain=.8); hide = Mat('hide', '6a7a4a', 'hide')
        bone = Mat('bone', acc, 'bone', ring=2); memb = Mat('memb', '74843e', 'membrane', grain=.5); strut = Mat('strut', '2e3220', 'bone', ring=2)
        nail = Mat('nail', '1e2014', 'bone', ring=2); rag = Mat('rag', '4a5232', 'tatter', rag=4); trim = Mat('trim', dom, 'cloth')
        digilegs(r, 3.5, 15, hide, skind, skind, nail, w=5, d=6, parent='base', s3=4)
        r.bone('body', (0, 15, 1), 'base')
        r.box('body', skin, 0, 11.5, 1, 9, 5, 7)
        r.bone('loin', (0, 13, -2.6), 'body')
        r.box('loin', rag, 0, 5, -2.6, 7, 8, 1, deco={'front': lambda F: F.rect(0, 0, F.w, 1, (trim, 0))})
        r.bone('chest', (0, 16, 1), 'body')

        def ribs(F):
            c = F.w // 2
            for j in range(1, F.h - 3, 2):
                for i in range(1, F.w - 1):
                    if abs(i - c + .5) > 1: F.px(i, j, (skin, -1.3))
            for j in range(0, F.h - 3): F.px(c, j, (skin, .8 - (j % 2)))
            F.rect(1, F.h - 3, F.w - 2, 3, (skind, -.5))
        r.box('chest', skin, 0, 16, 1, 12, 11, 8, deco={'front': ribs})
        for q in range(5): r.box('chest', bone, 0, 18 + 2 * q, 5.5, 1, 1 + (q % 2), 3)
        r.box('chest', hide, 0, 25, 1.5, 14, 4, 9, deco={'top': lambda F: [F.px(i, F.h // 2, (trim, -.3)) for i in range(F.w)]})
        r.bone('head', (0, 26, -3), 'chest')
        key = dict(s=skin, S=(skin, .8), d=(skin, -1), D=(skin, -2.4), e=eyeL, E=(eyeL, -1.3), n=(skin, -2.6), m=mouth, f=fang, h=(hide, 0))
        r.box('head', skin, 0, 25, -4, 9, 7, 7, deco={'front': lambda F: pix(F, ['hhSSSShh'[:8] + 'h', 'SDDSSSDDS', 'DeEDSDEeD', 'DDDSnSDDD', 'dSSnnnSSd', 'dsSSSSSsd',
                                                                                     'ddssssssd'], key)})
        r.box('head', skin, 0, 25, -9, 6, 5, 4, deco={'front': lambda F: pix(F, ['SnSSnS', 'ssssss', 'fmmmmf', 'fmmmmf', 'dfmmfd'], key)})
        r.box('head', skin, 0, 30, -8.8, 3, 2, 2, deco={'front': lambda F: (F.px(1, 0, (skin, 1)), F.px(0, 1, (skin, -1.4)), F.px(2, 1, (skin, -1.4)))})
        r.bone('jaw', (0, 25.5, -5), 'head')
        r.box('jaw', skind, 0, 23, -8.5, 6, 2, 5, deco={'front': lambda F: (F.px(0, 0, fang), F.px(F.w - 1, 0, fang), F.px(1, 0, fang), F.px(F.w - 2, 0, fang)),
                                                        'top': lambda F: (F.rect(0, 0, F.w, F.h, mouth), [F.px(i, F.h - 1, fang) for i in range(0, F.w, 2)])})
        for s, k in ((-1, 'R'), (1, 'L')):
            r.bone('ear' + k, (s * 4, 31.5, -1.5), 'head')
            r.box('ear' + k, skin, s * 4.5, 31.5, -1.5, 2, 6, 5, deco={'left' if s < 0 else 'right': lambda F: F.rect(0, 1, F.w - 1, F.h - 1, (skind, -1.3))})
            r.box('ear' + k, skin, s * 4.5, 37.5, -.5, 2, 3, 3)
            r.box('ear' + k, skind, s * 4.5, 40.5, .5, 1, 2, 1)
        arms2(r, 8, 26, skin, skind, skind, 5, 10, 9, claws=(nail, 6))
        for s, k in ((-1, 'R'), (1, 'L')): r.box('arm' + k, hide, s * 8, 22, 0, 6, 4, 6)
        backwings(r, 'chest', 3, 25, 4.6, [(8, 12, 11), (11, 11, 10)], (18, 22, 10), memb, strut, strut, holes=[(6, 7, 1.4), (11, 12, 1.2), (4, 14, 1)],
                  fn=lambda u, v, kind, lvl: (skind, lvl) if kind == 'memb' and (u + 2 * v) % 13 == 0 else False)
        B = r.base
        B.update({'chest': (36, 0, 0), 'head': (-42, 0, 0), 'body': (8, 0, 0), 'jaw': (8, 0, 0)})
        for s, k in ((-1, 'R'), (1, 'L')):
            B['arm' + k] = mirror(s, (-36, 0, 14)); B['fore' + k] = (-34, 0, 0); B['hand' + k] = (30, 0, 0)
            B['leg' + k] = (-24, 0, 0); B['shin' + k] = (44, 0, 0); B['foot' + k] = (-22, 0, 0); B['ear' + k] = mirror(s, (-10, 20, -26))
            B['wing' + k] = mirror(s, (0, 24, 50)); B['wing' + k + '2'] = mirror(s, (0, 20, -40)); B['wing' + k + '3'] = mirror(s, (0, 20, -36))
        r.spring(['earL', 'earR', 'jaw', 'loin'], 3, .28, (1, 0, 1), 24)
        r.spring(['wingL3', 'wingR3', 'wingL2', 'wingR2', 'handL', 'handR'], 2.6, .3, (1, 1, 1), 20)
        biped_anims(r, dict(heavy=1.2, breath=1.5, look=9, armswing=.3, fly_lean=40))
    if line == 'lilin':
        skin = skin_m('e4d8ee', grain=.7); gown = Mat('gown', '341c58', 'scallop', period=7); gownl = Mat('gownl', '8040d8', 'cloth', stitch='d0d8ea')
        silver = Mat('silver', 'd0d8ea', 'metal'); hair = Mat('hair', '2e1a44', 'hair'); crown = Mat('crown', 'c8b0f0', 'gold')
        sig = Mat('sig', light, 'glow'); blood = Mat('blood', 'a8102a', 'membrane', grain=.45); bloodl = Mat('bloodl', 'ff3a5a', 'glow')
        nail = Mat('nail', '2a0a1a', 'bone', ring=2)
        r.bone('hover', (0, 14, 40), 'base')

        def bodice(F):
            c = F.w // 2
            for j in range(F.h): F.px(c - 1 + (j % 2), j, (silver, .4))
            F.rect(c - 2, 0, 4, 3, skin); F.rect(c - 1, 3, 2, 2, bloodl); F.px(c - 1, 3, lit('ffd0e0'))
            F.rect(0, 0, 1, F.h, (gown, 0)); F.rect(F.w - 1, 0, 1, F.h, (gown, 0))
            for i, j in ((2, 6), (F.w - 3, 6), (2, 9), (F.w - 3, 9)): F.px(i, j, sig)
        key = dict(H=hair, h=(hair, .9), s=skin, d=(skin, -1), D=(skin, -2.2), b=(skin, .6), e=eyeL, E=(eyeL, -1.3), m=(M('9a1040'), 0), g=lit(light),
                   l=(skin, -.6), r=(bloodl, -1))
        face = ['HHHHHHHH', 'HHbbgbbH', 'HsbbbbsH', 'HDDssDDH', 'HeEssEeH', 'hsbllbsh', 'hssmmssh', 'hr.ss.rh']
        hy = body8(r, 'hover', gown, gown, None, gownl, gownl, skin, gownl, skin, skin, legs=False, torso_deco={'front': bodice}, claws=(nail, 4),
                   top=15, tw=9, td=6, chest_h=11, ax=7, aw=4, l1=7, l2=6,
                   head_deco={'front': lambda F: pix(F, face, key), 'left': solid(hair), 'right': solid(hair), 'back': solid(hair)})
        prev = 'body'
        for q, (y, h, w, d) in enumerate([(9, 4, 11, 8), (5, 4, 14, 11), (1, 4, 17, 14)]):
            n = 'skirt%d' % (q + 1)
            r.bone(n, (0, y + h, .3), prev)

            def hem(F, q=q):
                for i in range(F.w):
                    F.px(i, F.h - 1, (silver, 0) if q == 2 else (gownl, .2), keep=True)
                    if q == 2 and i % 3 == 1: F.px(i, F.h - 2, sig, keep=True)
                for i in range(1, F.w - 1, 4): F.px(i, 1, (gownl, -.2), keep=True)
            r.box(n, gown, 0, y, .3, w, h, d, deco={sd: hem for sd in SIDES})
            prev = n
        r.bone('train', (0, 10, 5), 'skirt1')
        r.box('train', gown, 0, 0, 7.5, 11, 10, 1)
        for s in (-1, 1):
            r.box('chest', gown, s * 5, 24, .3, 4, 3, 6, deco={'top': lambda F: F.rect(0, F.h - 1, F.w, 1, (silver, 0))})
            r.box('chest', silver, s * 6, 27, .3, 1, 2, 1)
        r.bone('hair', (0, hy + 6, 4.3), 'head')
        r.box('hair', hair, 0, 13, 4.6, 9, 19, 1, deco={'back': lambda F: [F.px(i, j, (hair, .9)) for i in range(0, F.w, 2) for j in range(4, F.h)]})
        for q, (x, h) in enumerate([(-3.5, 2), (-2, 3), (0, 6), (2, 3), (3.5, 2)]):
            r.box('head', crown, x, hy + 9, -3.4 + abs(x) * .3, 1, h, 1)
        r.box('head', crown, 0, hy + 8, .3, 9, 1, 9)
        r.box('head', bloodl, 0, hy + 15, -3.4, 1, 1, 1)
        r.bone('halo', (0, hy + 6, 6), 'head')
        ring(r, 'halo', crown, 0, hy + 6, 6, 8.5, 'xy', gap=6)
        for q in range(6):
            a = 2 * math.pi * (q + .5) / 6
            r.box('halo', Mat('rune', 'e2c8ff', 'glow'), round(math.cos(a) * 8.5 * 2) / 2, hy + 5 + round(math.sin(a) * 8.5 * 2) / 2, 6, 2, 2, 1,
                  deco={'front': lambda F: (F.px(0, 0, lit('ffffff')), F.px(1, 1, (sig, -1))), 'back': lambda F: F.px(1, 1, lit('ffffff'))})
        for s, k in ((-1, 'R'), (1, 'L')):
            r.bone('sleeve' + k, (s * 7, 20, 0), 'arm' + k)
            r.box('sleeve' + k, gown, s * 7, 12, .5, 6, 8, 6, deco={sd: (lambda F: F.rect(0, F.h - 1, F.w, 1, (silver, 0))) for sd in SIDES})
        ribs_ = []
        for q, (x, y, z, ang) in enumerate([(-3.5, 16, 3.5, -50), (3.5, 16, 3.5, 50), (-4.5, 24, 3.5, -70), (4.5, 24, 3.5, 70), (-2, 13, 4.5, -25), (2, 13, 4.5, 25)]):
            par = 'chest' if y > 16 else 'body'
            for t in range(4):
                n = 'rib%d%s' % (q, 'abcd'[t])
                r.bone(n, (x, y - 4 * t, z + .3 * t), par)
                r.box(n, blood if t < 3 else bloodl, x, y - 4 * t - 4, z + .3 * t, 3 if t < 2 else 2, 4, 1,
                      deco={'front': lambda F, t=t: [F.px(F.w // 2, j, (bloodl if (j + t) % 3 == 0 else (blood, .8))) for j in range(F.h)]})
                ribs_.append(n)
                par = n
            r.base['rib%da' % q] = (30, 0, ang * .45); r.base['rib%db' % q] = (18, 0, ang * .25)
            r.base['rib%dc' % q] = (14, 0, -ang * .2); r.base['rib%dd' % q] = (16, 0, -ang * .3)
        B = r.base
        B.update({'head': (-4, 0, 0), 'hair': (8, 0, 0), 'train': (30, 0, 0)})
        for s, k in ((-1, 'R'), (1, 'L')):
            B['arm' + k] = mirror(s, (-20, 0, 22)); B['fore' + k] = (-34, 0, 0); B['hand' + k] = (-24, 0, 0); B['sleeve' + k] = (30, 0, 0)
        r.spring(['skirt1', 'skirt2', 'skirt3', 'hair', 'train', 'sleeveL', 'sleeveR'], 1.7, .32, (1, 0, 1), 30)
        r.spring(ribs_, 1.5, .25, (1, 0, 1), 40)

        def ribbons(t, c):
            out = {}
            if c in ('idle', 'walk', 'fly', 'swim'):
                for q in range(6):
                    for i, x in enumerate('abcd'):
                        out['rib%d%s' % (q, x)] = (W(t, 12 + 4 * i, 1, .12 * i + .17 * q) + (20 if c in ('fly', 'swim') else 0), 0, W(t, 10 + 5 * i, 1, .1 * i + .23 * q))
                out['halo'] = (0, 0, W(t, 10))
            if c == 'burst': out = {'rib%d%s' % (q, x): (-40, 0, (40 if q % 2 else -40)) for q in range(6) for x in 'ab'}
            if c == 'hit': out = {'rib%da' % q: (-50, 0, 0) for q in range(6)}
            return out
        biped_anims(r, dict(floats=True, hair=['hair'], cape=['skirt1', 'skirt2', 'skirt3', 'train'], extra=ribbons, breath=.9, look=6, idle_len=3))
    if line == 'draugr':
        iron = Mat('iron', '726e7a', 'metal', stain='7a3a1e'); irond = Mat('irond', '46424c', 'metal'); rust = Mat('rust', '8a3a22', 'metal')
        chain = Mat('chain', '7e7c86', 'chain'); flesh = skin_m('6e7888'); bone = Mat('bone', 'e0d4b8', 'bone', ring=2)
        horn = Mat('horn', 'c8b890', 'bone', ring=2); cape = Mat('cape', dom, 'tatter', rag=5, stain='2a0604'); flame = Mat('flame', light, 'flame')
        ember = Mat('ember', light, 'glow'); boot = Mat('boot', '2e2830', 'metal'); tab = Mat('tab', '8a2a18', 'tatter', rag=3)

        def fused(F):
            c = F.w // 2
            F.rect(c - 2, 2, 4, F.h - 2, (tab, 0))
            for j in range(2, F.h): F.px(c - 2, j, (tab, -1.2))
            F.rect(0, 0, F.w, 2, (iron, .7))
            for i in range(1, F.w - 1, 3): F.px(i, 0, (iron, 1.8))
            for j in range(3, 9):
                for i in range(1, 4): F.px(i, j, (flesh, -.5 + .4 * (j % 2)))
            for j in (4, 6, 8): F.rect(1, j, 3, 1, (bone, .3))
            F.px(2, 5, ember); F.px(c + 3, 4, (rust, 0)); F.px(c + 4, 8, (rust, -.6))
        key = dict(I=iron, i=(iron, -1.2), J=(iron, 1), k=(irond, -2), K='080404', e=ember, E=(ember, -1.3), b=(bone, .3), B=(bone, -1))
        face = ['JJJJJJJJJ', 'IiIIIIIiI', 'KeEKIKEeK', 'iKKKIKKKi', 'IKIIIIIKI', 'IIiIIIiII', 'IkbBbBbkI', 'IkBbBbBkI', 'IIkkkkkII']
        hy = body8(r, 'base', chain, iron, boot, irond, iron, iron, iron, irond, irond, torso_deco={'front': fused}, claws=(bone, 5),
                   top=15, tw=14, td=8, lx=3.5, ax=10.5, chest_h=12, hw=9, hh=9, aw=6, l1=7, l2=6, legw=6,
                   head_deco={'front': lambda F: pix(F, face, key)})
        for s, k in ((-1, 'R'), (1, 'L')):
            r.box('leg' + k, iron, s * 3.5, 11, -.6, 7, 4, 4, deco={'front': lambda F: (F.px(1, 1, (iron, 1.8)), F.px(F.w - 2, 1, (iron, 1.8)), F.px(F.w // 2, 2, (rust, 0)))})
            r.box('shin' + k, bone, s * 3.5, 5, -3.4, 2, 3, 1)
        for n, z in (('mailF', -4.2), ('mailB', 4.2)):
            r.bone(n, (0, 15, z), 'body')
            r.box(n, tab if n == 'mailF' else chain, 0, 5, z, 7 if n == 'mailF' else 12, 10, 1,
                  deco={'front': lambda F: (F.rect(0, F.h - 1, F.w, 1, (rust, 0)), F.px(2, F.h - 2, None), F.px(5, F.h - 1, None))})
        r.box('chest', irond, 0, 26, .5, 16, 3, 9)
        for s, k in ((-1, 'R'), (1, 'L')):
            r.box('chest', iron, s * 9.5, 25.5, 0, 7, 5, 9, deco={'top': lambda F: [F.px(i, F.h // 2, (rust, 0)) for i in range(F.w)],
                                                                 'front': lambda F: [F.px(i, 1, (iron, 1.8)) for i in range(1, F.w, 2)]})
            for q, (dx, h) in enumerate([(-1, 3), (.5, 4), (2, 3)]): r.box('chest', horn, s * (9.5 + dx * .8), 30.5, -2 + q * 2, 1, h, 1)
            r.box('chest', flame, s * 10, 30.5, 3.5, 2, 2, 2)
            r.bone('cape' + k, (s * 4, 28, 4.8), 'chest')
            r.box('cape' + k, cape, s * 4, 3, 5.2, 8, 25, 1)
            r.box('fore' + k, iron, s * 10.5, 15.5, 0, 7, 4, 7, deco={'front': lambda F: (F.px(F.w // 2, 1, ember), F.px(1, 1, (iron, 1.8)))})
            r.box('arm' + k, bone, s * 13.8, 23, 0, 1, 3, 1)
        r.box('head', irond, 0, hy + 9, 0, 10, 1, 10)
        for q, (x, z, h, lean) in enumerate([(-4, -4, 3, 1), (-1.5, -4.5, 4, 0), (1.5, -4.5, 4, 0), (4, -4, 3, 1), (-4.5, 0, 5, 2), (4.5, 0, 5, 2), (-3.5, 3.5, 3, 1), (3.5, 3.5, 3, 1)]):
            n = 'horn%d' % q
            r.bone(n, (x, hy + 10, z), 'head')
            r.box(n, horn, x, hy + 10, z, 2 if q in (4, 5) else 1, h, 2 if q in (4, 5) else 1)
            r.box(n, horn, x + (lean > 0) * (1 if x > 0 else -1) * .5, hy + 10 + h, z, 1, 2, 1)
            r.base[n] = (-8 if z < 0 else 8, 0, (-12 if x > 0 else 12) * (1 + lean * .5))
        r.bone('flame', (0, hy + 10, 0), 'head')
        r.box('flame', flame, 0, hy + 10, 0, 6, 3, 6)
        r.box('flame', flame, 0, hy + 13, 0, 4, 2, 4)
        r.box('flame', flame, .5, hy + 15, -.5, 2, 2, 2)
        B = r.base
        B.update({'chest': (8, 0, 0), 'head': (-8, 0, 0)})
        for s, k in ((-1, 'R'), (1, 'L')):
            B['arm' + k] = mirror(s, (-6, 0, 8)); B['fore' + k] = (-14, 0, 0); B['hand' + k] = (-8, 0, 0); B['cape' + k] = mirror(s, (5, 0, 4))
        r.spring(['capeL', 'capeR', 'mailF', 'mailB'], 1.4, .32, (1, 0, 1), 35)
        r.spring(['flame'], 3.4, .25, (1, 0, 1), 30)
        biped_anims(r, dict(cape=['capeL', 'capeR'], heavy=1.3, breath=1.3, look=4, two_hand_mine=True, walk_len=1.25,
                            extra=lambda t, c: {'flame': (W(t, 8, 4), 0, W(t, 7, 3, .2))} if c in ('idle', 'walk', 'fly', 'swim') else {}))
    return r


# ================================================================ WEREWOLVES

WOLFC = dict(
    frost=dict(fur='c9d6e4', furd='7e98b4', furl='eef4fc', nose='1e2a38', eye='7fe0ff', gum='5a2a3a'),
    moonhowl=dict(fur='9aa0b4', furd='585e74', furl='d6daea', nose='1c1e28', eye='dfe6ff', gum='4a2a3a'),
    bloodmaw=dict(fur='8a3c22', furd='4a2014', furl='c27a4a', nose='1e1010', eye='ff8a2a', gum='6a1418'),
    thornhide=dict(fur='6a6238', furd='3c3822', furl='9c8e5c', nose='1a1810', eye='7dff4a', gum='4a2a1a'),
)


def wolf_mats(line):
    c = WOLFC[line]
    g = .75 if line in ('frost', 'moonhowl') else 1.0
    return (Mat('fur', c['fur'], 'fur', grain=g), Mat('furd', c['furd'], 'fur', shag=True, grain=g), Mat('furl', c['furl'], 'fur', grain=g * .8),
            Mat('nose', c['nose'], 'leather'), Mat('eye', c['eye'], 'glow'), Mat('claw', '2a2420' if line != 'frost' else 'dfe8f0', 'bone', ring=2))


def wolf(line, stage):
    """Stage 1 of every pack (a wolf on four legs, about twice a vanilla wolf) and the Moonhowl dire wolf."""
    f = 1.0 if stage == 1 else 1.3
    r = FRig(f'form_{line}_{stage}', 5100 + 10 * stage + ALL.index(line))
    fur, furd, furl, nose, eye, claw = wolf_mats(line)
    c = WOLFC[line]
    tooth, gum = 'efe8d4', c['gum']
    light = P(line, 'light')

    def bn(n, p, par): r.bone(n, (p[0] * f, p[1] * f, p[2] * f), par)

    def bx(b, m, x, y, z, w, h, d, deco=None): r.box(b, m, x * f, y * f, z * f, w * f, h * f, d * f, deco)
    bn('base', (0, 9.5, 4.5), None)
    bn('body', (0, 12, 3), 'base')

    def flank(F):
        for i in range(F.w):
            for j in range(F.h - 2, F.h): F.px(i, j, (furl, -.3 - .3 * (j == F.h - 1)))
    bx('body', fur, 0, 9, 4, 6, 6, 8, {'left': flank, 'right': flank, 'top': lambda F: [F.px(F.w // 2, j, (furd, 0)) for j in range(F.h)]})
    bn('chest', (0, 12.5, 0), 'body')

    def chestf(F):
        cx = F.w // 2
        for j in range(F.h):
            k = max(1, 3 - j // 3)
            for i in range(cx - k, cx + k): F.px(i, j, (furl, .2 - .25 * (j > F.h - 3)))
        if line == 'moonhowl':
            for i, j in ((cx - 1, 2), (cx - 2, 3), (cx - 2, 4), (cx - 1, 5), (cx, 5)): F.px(i, j, lit(light))
    bx('chest', fur, 0, 8, -3, 8, 8, 8, {'front': chestf, 'top': lambda F: [F.px(F.w // 2, j, (furd, 0)) for j in range(F.h)]})
    bx('chest', furd, 0, 14, -2.5, 9, 4, 7 if stage == 1 else 9)
    bx('chest', furd, 0, 9, -6.8, 6, 5, 1)
    bn('head', (0, 15, -6), 'chest')
    key = dict(f=fur, d=(furd, -.4), D=(furd, -1.4), l=(furl, 0), L=(furl, .6), e=eye, E=(eye, -1.2), n=(nose, 0), K='120e0e', w=lit(light))
    brow = {'frost': ['dLffLd', 'KeLLeK', 'fflLff'], 'moonhowl': ['dfwwfd', 'KeffeK', 'ffLLff'], 'bloodmaw': ['ddffdd', 'KeffeK', 'fLflff'],
            'thornhide': ['dDffDd', 'KeffeK', 'fflfff']}[line]
    bx('head', fur, 0, 13, -9, 6, 6, 6, {'front': lambda F: pix(F, brow, key), 'top': lambda F: [F.px(i, F.h - 1, (furd, -.5)) for i in range(F.w)]})

    def snout(F):
        pix(F, ['dnnd', 'llll', 'Lmml'], dict(key, m=(M(tooth, 'bone'), 0)))
    bx('head', furl, 0, 13, -14.5, 4, 3, 5, {'front': snout, 'top': lambda F: [F.px(F.w // 2 - (j % 2 == 0), j, (fur, -.5)) for j in range(F.h)],
                                            'left': lambda F: F.rect(0, F.h - 1, F.w, 1, (nose, 0)), 'right': lambda F: F.rect(0, F.h - 1, F.w, 1, (nose, 0))})
    bx('head', nose, 0, 15.5, -17.3, 2, 1, 1)
    for s in (-1, 1): bx('head', furd, s * 3.4, 12.5, -8.5, 1, 4, 4)
    bn('jaw', (0, 13.5, -11.5), 'head')
    bx('jaw', furl, 0, 12, -14, 4, 1, 5, {'top': lambda F: (F.rect(0, 0, F.w, F.h, gum), [F.px(i, F.h - 1, tooth) for i in range(F.w)],
                                                            F.px(0, F.h - 2, tooth), F.px(F.w - 1, F.h - 2, tooth))})
    for s, k in ((-1, 'R'), (1, 'L')):
        bn('ear' + k, (s * 2, 19, -8.5), 'head')
        torn = line == 'bloodmaw' and s < 0
        bx('ear' + k, furd, s * 2.2, 19, -8.5, 2, 2 if torn else 3, 1, {'front': lambda F: F.rect(0 if s > 0 else F.w - 1, 1, 1, F.h - 1, (M(gum), .3))})
        if not torn: bx('ear' + k, furd, s * 2.2 + s * .5, 22, -8.5, 1, 1, 1)
    # legs: front pair under the chest, hind pair under the hips with a backward hock
    for s, k in ((-1, 'R'), (1, 'L')):
        bn('legF' + k, (s * 2.6, 11, -4), 'chest')
        bx('legF' + k, fur, s * 2.6, 5, -4, 3, 6, 3)
        bn('shinF' + k, (s * 2.6, 5.5, -4), 'legF' + k)
        bx('shinF' + k, furd, s * 2.6, .5, -4, 2, 5, 2)
        bx('shinF' + k, furd, s * 2.6, 0, -4.6, 3, 1, 3)
        for dx in (-1, 0, 1): bx('shinF' + k, claw, s * 2.6 + dx, 0, -6.4, 1, 1, 1)
        bn('legB' + k, (s * 2.6, 13, 5), 'body')
        bx('legB' + k, fur, s * 2.7, 7, 5.5, 3, 7, 4)
        bn('shinB' + k, (s * 2.7, 7.5, 7), 'legB' + k)
        bx('shinB' + k, furd, s * 2.7, 3, 7, 2, 5, 2)
        bn('pawB' + k, (s * 2.7, 3.5, 7), 'shinB' + k)
        bx('pawB' + k, furd, s * 2.7, .5, 7, 2, 3, 2)
        bx('pawB' + k, furd, s * 2.7, 0, 6.4, 3, 1, 3)
        for dx in (-1, 0, 1): bx('pawB' + k, claw, s * 2.7 + dx, 0, 4.6, 1, 1, 1)
    prev = 'body'
    for q, (n, w, d) in enumerate([('tail', 3, 5), ('tail2', 3, 5), ('tail3', 2, 4)]):
        z = 8 + 5 * q
        bn(n, (0, 14, z), prev)
        bx(n, furl if q == 2 else fur, 0, 14 - w / 2, z + d / 2, w, w, d, {'top': lambda F: [F.px(F.w // 2, j, (furd, -.3)) for j in range(F.h)]} if q < 2 else None)
        prev = n
    # clan marks
    if line == 'frost':
        ice = Mat('ice', 'bfe8ff', 'ice')
        for (x, y, z, h) in ((-1.5, 16, -2, 2), (1, 16, 0, 3), (-.5, 15, 3, 2), (1.5, 15, 5, 2)): bx('chest' if z < 1 else 'body', ice, x, y, z, 1, h, 1)
        bx('head', ice, 0, 19, -7, 1, 1, 1)
    if line == 'bloodmaw':
        scar = Mat('scar', 'c88a7a', 'skin')
        for (x, y, z) in ((3.1, 11, 1), (3.1, 12, 2), (3.1, 13, 3)): bx('body', scar, x, y, z, 1, 1, 1)
        bx('head', scar, -2.5, 17, -12.1, 1, 1, 1)
        bx('chest', Mat('strap', '3a2418', 'leather'), 0, 13, -3, 9, 1, 9)
        for x in (-2, 0, 2): bx('chest', Mat('tooth', 'e6d6b4', 'bone'), x, 11.5, -7.6, 1, 1.5, 1)
    if line == 'thornhide':
        bark, moss = Mat('bark', '5a3a1e', 'wood'), Mat('moss', '4f9a2e', 'fur', grain=.8)
        bx('body', bark, 0, 15, 4, 4, 1, 5)
        bx('chest', bark, -2.5, 16, -3, 3, 1, 4)
        bx('chest', moss, 2, 16, -1.5, 3, 1, 3)
        bx('body', moss, -1, 15.5, 6.5, 2, 1, 2)
        for s in (-1, 1): bx('head', Mat('twig', '6a4a2a', 'wood'), s * 1.5, 19, -6.5, 1, 2, 1)
    if line == 'moonhowl':
        moon = Mat('moon', light, 'glow')
        if stage == 1:
            bx('head', moon, 0, 18, -12.1, 2, 1, 1)
        else:
            # the dire wolf: a crescent blazing on the brow, a silver mane and a spirit-lit spine
            bx('chest', Mat('mane', 'e6eaf6', 'fur', shag=True), 0, 13, -4.5, 10, 6, 8)
            bx('head', moon, -1, 18.5, -12.1, 1, 1, 1); bx('head', moon, 0, 19, -12.1, 1, 1, 1); bx('head', moon, 1, 18.5, -12.1, 1, 1, 1)
            for z in (-1, 2, 5): bx('chest' if z < 1 else 'body', moon, 0, 15.6 if z < 1 else 15, z, 1, 1, 2)
            bx('tail3', moon, 0, 13, 18.5, 1, 1, 2)
            for s in (-1, 1): bx('chest', Mat('silver', 'c8d0e8', 'metal'), s * 4.6, 12, -3, 1, 2, 4)
    B = r.base
    B.update({'head': (-4, 0, 0), 'tail': (-34, 0, 0), 'tail2': (10, 0, 0), 'tail3': (6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['shinB' + k] = (28, 0, 0); B['pawB' + k] = (-28, 0, 0); B['legB' + k] = (0, 0, 0); B['ear' + k] = mirror(s, (-6, 0, -8))
    r.spring(['tail', 'tail2', 'tail3'], 1.8, .3, (1, 1, 0), 35)
    r.spring(['earL', 'earR', 'jaw'], 3.4, .28, (1, 0, 1), 22)
    quad_anims(r, A=1.0 if stage == 1 else 1.15)
    return r


def quad_anims(r, A=1.):
    tail = [n for n in ('tail', 'tail2', 'tail3') if n in r.bones]

    def legs(t, a, knee, ph=0.):
        p = {}
        for k, o in (('L', 0), ('R', .5)):
            p['legF' + k] = (W(t, -a, 1, o + ph), 0, 0)
            p['shinF' + k] = (pos(t, knee, 1, o + ph + .25), 0, 0)
            p['legB' + k] = (W(t, -a, 1, o + .5 + ph), 0, 0)
            p['shinB' + k] = (-pos(t, knee * .8, 1, o + .75 + ph), 0, 0)
        return p
    loop(r, 'idle', 2.4, lambda t: merge({'chest': (1.6 * A * wave(t), 0, 0), 'body': (0, 0, W(t, .8, 1, .25)), 'head': (W(t, 2, 1, .1), W(t, 9, 1, .35), W(t, 2, 1, .6)),
                                          'jaw': (pos(t, 8, 2, .1), 0, 0)}, chainwave(tail, t, 9, 1, .14),
                                         sides('ear', (W(t, 10, 1, .7) * (wave(t, 1, .7) > .6), 0, 0))))
    loop(r, 'walk', .8, lambda t: merge(legs(t, 26 * A, 34), {'body': (W(t, 2, 2), W(t, 3), 0), 'chest': (W(t, -2, 2, .1), W(t, -4), 0),
                                                              'head': (W(t, 3, 2, .2), W(t, 4), 0), 'jaw': (10, 0, 0)}, chainwave(tail, t, 10, 1, .14), {'tail': (14, 0, 0)}))
    loop(r, 'fly', 1.0, lambda t: merge({'legFL': (-70 + W(t, 6), 0, 0), 'legFR': (-62 + W(t, 6, 1, .3), 0, 0), 'shinFL': (-12, 0, 0), 'shinFR': (-18, 0, 0),
                                         'legBL': (58 + W(t, 6, 1, .5), 0, 0), 'legBR': (64 + W(t, 6, 1, .8), 0, 0), 'shinBL': (-20, 0, 0), 'shinBR': (-14, 0, 0),
                                         'body': (-6, 0, 0), 'chest': (4, 0, 0), 'head': (8, 0, 0), 'jaw': (14 + W(t, 6, 2), 0, 0), 'tail': (44, 0, 0), 'tail2': (10, 0, 0)},
                                        chainwave(tail, t, 8, 1, .16), sides('ear', (-30, 0, 0))))

    def paddle(t):
        p = {'base': (-14, 0, 0), 'head': (-22, 0, 0), 'chest': (W(t, 3, 2), 0, 0), 'jaw': (6, 0, 0)}
        for k, o in (('L', 0), ('R', .5)):
            p['legF' + k] = (-30 + W(t, 34, 1, o), 0, 0); p['shinF' + k] = (pos(t, 50, 1, o + .25), 0, 0)
            p['legB' + k] = (20 + W(t, 26, 1, o + .25), 0, 0); p['shinB' + k] = (-pos(t, 30, 1, o + .5), 0, 0)
        return merge(p, chainwave(tail, t, 14, 1, .14), {'tail': (30, 0, 0)}, sides('ear', (-20, 0, 0)))
    loop(r, 'swim', 1.1, paddle)
    coil = merge({'chest': (14, 0, 0), 'head': (16, 0, 0), 'jaw': (40, 0, 0), 'legFR': (-60, 0, 10), 'shinFR': (40, 0, 0), 'legBL': (-14, 0, 0), 'legBR': (-14, 0, 0)},
                 sides('ear', (-30, 0, 0)))
    snap = merge({'chest': (-8, 0, 0), 'head': (-14, 0, 0), 'jaw': (-4, 0, 0), 'legFR': (-20, 0, -14), 'legFL': (-30, 0, 0), 'legBL': (16, 0, 0), 'legBR': (16, 0, 0)},
                 sides('ear', (-24, 0, 0)))
    coil, snap = handed(coil), handed(snap)
    once(r, 'strike', .5, [(0, {}), (.3, coil), (.55, snap), (.75, snap), (1, {})], .55)
    dig1 = {'chest': (18, 0, 0), 'head': (26, 0, 0), 'legFL': (-56, 0, 0), 'shinFL': (50, 0, 0), 'legFR': (24, 0, 0), 'legBL': (-10, 0, 0), 'legBR': (-10, 0, 0), 'tail': (20, 0, 0)}
    dig2 = {'chest': (18, 0, 0), 'head': (22, 0, 0), 'legFR': (-56, 0, 0), 'shinFR': (50, 0, 0), 'legFL': (24, 0, 0), 'legBL': (-10, 0, 0), 'legBR': (-10, 0, 0), 'tail': (26, 0, 0)}
    once(r, 'mine', .5, [(0, {}), (.25, dig1), (.5, dig2), (.75, dig1), (1, {})])
    low = merge({'chest': (16, 0, 0), 'head': (24, 0, 0), 'legBL': (-30, 0, 0), 'legBR': (-30, 0, 0), 'shinBL': (40, 0, 0), 'shinBR': (40, 0, 0)}, sides('ear', (-34, 0, 0)))
    howl = merge({'body': (-34, 0, 0), 'chest': (-6, 0, 0), 'head': (-48, 0, 0), 'jaw': (44, 0, 0), 'legBL': (40, 0, 0), 'legBR': (40, 0, 0), 'shinBL': (30, 0, 0),
                  'shinBR': (30, 0, 0), 'legFL': (24, 0, 0), 'legFR': (24, 0, 0), 'tail': (40, 0, 0)}, sides('ear', (-30, 0, 0)))
    once(r, 'awaken', .7, [(0, low), (.26, shake(low, 4, 1)), (.55, howl), (.8, shake(howl, 3, 1)), (1, {})])


def were(line, stage):
    """Stage 2 (the half-wolf) and the bipedal stage 3 apexes of Frostfang, Bloodmaw and Thornhide."""
    r = FRig(f'form_{line}_{stage}', 5200 + 10 * stage + ALL.index(line))
    fur, furd, furl, nose, eye, claw = wolf_mats(line)
    c = WOLFC[line]
    tooth, gum = 'efe8d4', c['gum']
    light, acc = P(line, 'light'), P(line, 'accent')
    big = stage == 3
    g = 1.18 if big else 1.0
    r.bone('base', (0, 9.5, 4.5))
    digilegs(r, 3.2 * g, 15, fur, furd, furd, claw, w=4 + big, d=5 + big, s3=3 + big)
    r.bone('body', (0, 15, 1), 'base')
    r.box('body', fur, 0, 12.5, 1, 7 + 2 * big, 4, 6 + big)
    prev = 'body'
    for q, (n, w, d) in enumerate([('tail', 3 + big, 5), ('tail2', 3 + big, 5), ('tail3', 2 + big, 4)]):
        z = 4.5 + 5 * q
        r.bone(n, (0, 14, z), prev)
        r.box(n, furl if q == 2 else fur, 0, 14 - w / 2, z + d / 2, w, w, d)
        prev = n
    r.bone('chest', (0, 16.5, 1), 'body')

    def belly(F):
        cx = F.w // 2
        for j in range(1, F.h):
            k = max(1, 3 - j // 3) + big
            for i in range(cx - k, cx + k): F.px(i, j, (furl, -.3 * (j > 5)))
        for j in range(2, F.h - 1, 2): F.px(cx - 3, j, (fur, -1)); F.px(cx + 2, j, (fur, -1))
        if line == 'moonhowl':
            for i, j in ((cx - 1, 1), (cx - 2, 2), (cx - 2, 3), (cx - 1, 4), (cx, 4)): F.px(i, j, lit(light))
        if line == 'bloodmaw':
            for t in range(4): F.px(cx - 3 + t, 2 + t, (M('c88a7a'), .2))
    CW, CH, CD = (10, 9, 8) if not big else (13, 11, 9)
    r.box('chest', fur, 0, 16.5, 0, CW, CH, CD, deco={'front': belly})
    r.box('chest', furd, 0, 16.5 + CH - 2, .5, CW + 2, 4 + big, CD + 1)
    r.box('chest', furd, 0, 16.5 + CH + 1.5, 2, CW - 2, 2, CD - 2)
    hy = 16.5 + CH - 1
    r.bone('head', (0, hy, -4), 'chest')
    key = dict(f=fur, d=(furd, -.4), D=(furd, -1.4), l=(furl, 0), L=(furl, .6), e=eye, K='120e0e', w=lit(light))
    hw = 6 + big
    r.box('head', fur, 0, hy - 2, -6.5, hw, 6, 6, deco={'front': lambda F: pix(F, ['d' * F.w, 'K' + 'e' + 'f' * (F.w - 4) + 'e' + 'K', 'f' * F.w], key)})
    r.box('head', furl, 0, hy - 1.5, -11.5, 4 + big, 3, 4 + big, deco={'top': lambda F: [F.px(F.w // 2, j, -1) for j in range(F.h)],
                                                                       'front': lambda F: (F.rect(0, F.h - 1, F.w, 1, tooth), F.px(1, F.h - 1, gum), F.px(F.w - 2, F.h - 1, gum))})
    r.box('head', nose, 0, hy + 1, -13.8 - big * .5, 2, 1, 1)
    for s in (-1, 1): r.box('head', fur, s * (hw / 2 + .4), hy - 2.5, -6, 1, 4, 4)
    r.bone('jaw', (0, hy - 1.5, -8.5), 'head')
    r.box('jaw', furl, 0, hy - 3, -11.3, 4 + big, 2, 4 + big, deco={'top': lambda F: (F.rect(0, 0, F.w, F.h, gum), [F.px(i, F.h - 1, tooth) for i in range(F.w)],
                                                                                    [F.px(0, j, tooth) for j in range(0, F.h, 2)], [F.px(F.w - 1, j, tooth) for j in range(0, F.h, 2)])})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('ear' + k, (s * 2, hy + 4, -5), 'head')
        torn = line == 'bloodmaw' and s < 0
        r.box('ear' + k, furd, s * 2.2, hy + 4, -5, 2, 2 if torn else 4, 1, deco={'front': lambda F: F.rect(0, 1, F.w, F.h - 1, (M(gum), .5))})
    aw = 4 + big
    arms2(r, CW / 2 + 1.5 + big, 16.5 + CH - 1, fur, furd, furd, aw, 8 + big, 9 + big, d=aw, claws=(claw, 3 + big))
    # clan details
    if line == 'frost':
        ice, frostg = Mat('ice', 'bfe8ff', 'ice'), Mat('frostg', light, 'glow')
        for s, k in ((-1, 'R'), (1, 'L')):
            r.box('fore' + k, ice, s * (CW / 2 + 1.5 + big), 16.5 + CH - 12 - 2 * big, 0, aw + 1, 3, aw + 1)
            for q in range(2 + big): r.box('chest', ice, s * (2 + 2 * q), 16.5 + CH + 2 + q * .5, 1 + q, 1, 2 + q + 2 * big, 1)
        if big:
            # icicle spines down the back and an ice crown on the brow
            for q, (y, h) in enumerate([(24, 5), (21, 6), (18, 4)]): r.box('chest', ice, 0, y, CD / 2 + .5, 1, h, 2)
            for q, (z, h) in enumerate([(3, 3), (6, 2)]): r.box('body', ice, 0, 15, z, 1, h, 1)
            for s in (-1, 1): r.box('head', ice, s * 2, hy + 4, -3.5, 1, 4, 1); r.box('chest', frostg, s * 3, 16.5 + CH - 3, -CD / 2 - .2, 1, 1, 1)
            r.box('head', ice, 0, hy + 4, -6, 1, 2, 1)
    if line == 'moonhowl':
        mane = Mat('mane', 'e8ecf8', 'fur', shag=True)
        r.box('chest', mane, 0, 16.5 + CH - 4, -1.5, CW - 2, 6, CD - 2)
        r.box('head', Mat('moon', light, 'glow'), 0, hy + 2.8, -9.6, 2, 1, 1)
        for q in range(5): r.box('chest', Mat('bead', 'c8d0e8', 'metal'), -3 + 1.5 * q, 16.5 + CH - 5 - abs(q - 2) * .8, -CD / 2 - .6, 1, 1, 1)
    if line == 'bloodmaw':
        strap, bone = Mat('strap', '3a2418', 'leather'), Mat('bone', acc, 'bone', ring=2)
        r.box('chest', strap, 0, 16.5 + CH - 5, 0, CW + 1, 2, CD + 1)
        r.box('body', strap, 0, 14, 1, 8 + 2 * big, 1, 7 + big)
        for x in (-2, 0, 2): r.box('body', bone, x, 12, -2.5 - big * .5, 1, 2, 1)
        r.box('chest', Mat('paint', 'b0141a', 'cloth'), 0, 16.5 + CH - 1, -CD / 2 - .2, 2, 1, 1)
        if big:
            chain = Mat('chain', '6a6870', 'chain')
            for s, k in ((-1, 'R'), (1, 'L')):
                for q in range(3): r.box('chest', bone, s * (CW / 2 + 1), 16.5 + CH + 1 + q, -1 + 2 * q, 1, 3 - (q == 2), 1)
                r.box('fore' + k, chain, s * (CW / 2 + 2.5), 16.5 + CH - 14, 0, aw + 1, 1, aw + 1)
                r.box('fore' + k, chain, s * (CW / 2 + 2.5), 16.5 + CH - 12, 0, aw + 1, 1, aw + 1)
                r.bone('chain' + k, (s * (CW / 2 + 2.5), 16.5 + CH - 14, 0), 'fore' + k)
                for q in range(4): r.box('chain' + k, chain, s * (CW / 2 + 2.5) + s * (q % 2) * .5, 16.5 + CH - 16 - 2 * q, 0, 1, 2, 1)
            for q in range(4): r.box('chest', bone, 0, 16.5 + CH - 1 - 2.5 * q, CD / 2 + .5, 1, 2, 2)
            r.box('jaw', bone, 1.5, hy - 4, -12, 1, 2, 1)
    if line == 'thornhide':
        bark, moss, vine = Mat('bark', '5a3a1e', 'wood'), Mat('moss', '4f9a2e', 'fur', grain=.8), Mat('vine', '3a6a22', 'wood')
        for s, k in ((-1, 'R'), (1, 'L')):
            r.box('arm' + k, bark, s * (CW / 2 + 1.5 + big), 16.5 + CH - 4, 0, aw + 1, 3, aw + 1)
            r.box('fore' + k, bark, s * (CW / 2 + 1.5 + big), 16.5 + CH - 15, 0, aw + 1, 3, aw + 1)
        r.box('chest', bark, 3, 16.5 + CH - 1, -1, 4, 2, CD)
        r.box('chest', moss, -3, 16.5 + CH, 0, 3, 2, CD - 2)
        r.bone('antlerL', (2, hy + 4, -5.5), 'head'); r.bone('antlerR', (-2, hy + 4, -5.5), 'head')
        ant = Mat('antler', 'c3a35a' if big else '8a6a3a', 'bone', ring=2)
        for s, k in ((-1, 'R'), (1, 'L')):
            a = 'antler' + k
            if not big:
                r.box(a, ant, s * 2.5, hy + 4, -5.5, 1, 2, 1); r.box(a, ant, s * 3, hy + 6, -5.5, 1, 1, 1)
            else:
                # great branching antlers, hung with a flowering vine
                r.box(a, ant, s * 2.5, hy + 4, -5.5, 1, 4, 1)
                r.box(a, ant, s * 4, hy + 7, -5.5, 3, 1, 1)
                r.box(a, ant, s * 5.5, hy + 8, -5.5, 1, 4, 1)
                r.box(a, ant, s * 3, hy + 8, -5.5, 1, 3, 1)
                r.box(a, ant, s * 7, hy + 10, -5.5, 2, 1, 1)
                r.box(a, ant, s * 5.5, hy + 12, -4.5, 1, 2, 1)
                r.box(a, Mat('flower', 'f0a8c8', 'cloth'), s * 4, hy + 6, -5.9, 1, 1, 1)
                r.box(a, Mat('leaf', '4f9a2e', 'cloth'), s * 6.5, hy + 9, -5.9, 1, 1, 1)
        if big:
            for (x, y, z) in ((-3, 24, -4.6), (2, 21, -4.6), (4, 26, -4.6), (-1, 19, -4.6)):
                r.box('chest', Mat('flower', 'f0a8c8', 'cloth'), x, y, z, 1, 1, 1)
                r.box('chest', Mat('glowbud', light, 'glow'), x + 1, y - 1, z, 1, 1, 1)
            for q in range(5): r.box('chest', vine, -4 + 2 * q, 18 + (q % 2) * 2 + q, -4.6, 2, 1, 1)
            for s, k in ((-1, 'R'), (1, 'L')): r.box('leg' + k, bark, s * 3.2 * g, 10, .5, 5 + big, 3, 6 + big)
            r.box('chest', bark, 0, 16.5 + CH + 2, 1, CW - 1, 2, CD - 1)
    B = r.base
    hunch = 7 if big else 12     # 0.3.2: a more upright stance (was 12 / 18)
    B.update({'chest': (hunch, 0, 0), 'head': (-hunch - 4, 0, 0), 'tail': (-26, 0, 0), 'tail2': (-10, 0, 0), 'jaw': (8, 0, 0), 'body': (2, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = (-16, 0, 0); B['shin' + k] = (34, 0, 0); B['foot' + k] = (-18, 0, 0)
        B['arm' + k] = mirror(s, (-10, 0, 14)); B['fore' + k] = (-22, 0, 0); B['hand' + k] = (-10, 0, 0); B['ear' + k] = mirror(s, (-10, 0, -14))
        if 'antler' + k in r.bones: B['antler' + k] = mirror(s, (-10, 0, -10))
    r.spring(['tail', 'tail2', 'tail3'], 1.8, .3, (1, 1, 0), 35)
    r.spring(['earL', 'earR', 'jaw'], 3.4, .28, (1, 0, 1), 22)
    r.spring(['handL', 'handR'] + [n for n in ('chainL', 'chainR') if n in r.bones], 2.6, .35, (1, 0, 1), 20)
    biped_anims(r, dict(tail=['tail', 'tail2', 'tail3'], heavy=1.15 if big else 1.05, breath=2 if big else 1.7, look=7, armswing=.7,
                        extra=lambda t, cl: {'jaw': (pos(t, 12, 2, .1), 0, 0)} if cl == 'idle' else {}))
    return r


# ================================================================ HUNTERS: they do not turn, they ascend


def pat_astral(m, f, i, j, A, C, s):
    """Night-sky cloth for the Arcanum: deep folds, a fixed lattice of teal and white stars."""
    r = BS.pat_tatter(m, f, i, j, A, C, s) if m.o.get('rag') else BS.pat_cloth(m, f, i, j, A, C, s)
    if r is None: return None
    if (i * 7 + j * 11 + s * 5) % 23 == 0: return 0, lit('e8fffc')
    if (i * 5 + j * 3 + s) % 29 == 0: return 0, lit(m.o.get('star', '4affe8'))
    return r


BS.PATS['astral'] = pat_astral


def human(r, parent, leg, shin, boot, pelvis, torso, head, sleeve, fore, glove, torso_deco=None, head_deco=None, hy=22, arm_w=3):
    """A human hunter body at player proportions: legs 12, torso 9, head 7, arms 6+6+2."""
    legs2(r, 2, 12, 6, leg, shin, w=4, d=4, foot=boot, parent=parent)
    r.bone('body', (0, 12, 0), parent)
    r.box('body', pelvis, 0, 10.5, 0, 8, 3, 5)
    r.bone('chest', (0, 13, 0), 'body')
    r.box('chest', torso, 0, 13, 0, 9, 9, 5, deco=torso_deco)
    r.bone('head', (0, hy, 0), 'chest')
    r.box('head', head, 0, hy, 0, 7, 7, 7, deco=head_deco)
    arms2(r, 6.5, 21.5, sleeve, fore, glove, 4, 6, 6, d=4)


def face7(F, key, rows):
    pix(F, rows, key)


def hunter(line, stage):
    r = FRig(f'form_{line}_{stage}', 6000 + 10 * stage + ALL.index(line))
    dom, sec, acc, light = (P(line, k) for k in ('dominant', 'second', 'accent', 'light'))
    glowm = Mat('aura', light, 'glow')
    skin = skin_m('d6a888')
    r.bone('base', (0, 9.5, 4.5))
    top = 'base'
    opts = {}
    if line == 'dawn':
        plate = Mat('plate', 'c8ccd6' if stage < 3 else 'e4e0d6', 'metal'); plated = Mat('plated', '9aa0ac' if stage < 3 else 'c9a64a', 'metal' if stage < 3 else 'gold')
        gold = Mat('gold', dom, 'gold')
        tabard = Mat('tabard', sec, 'cloth', stitch=dom); hair = Mat('hair', 'c89a4a', 'hair'); boot = Mat('boot', '6a4a2a', 'leather')
        cape = Mat('cape', 'efe4cc', 'scallop', period=5); lightw = Mat('lightw', 'efe2c0', 'plain', kind='bone', grain=.5)
        tip = lit('ffe07a'); core = lit('fff6d8')

        def radiant(u, v, kind, lvl):
            if kind == 'edge': return tip
            if kind == 'bone': return core
            if kind == 'memb' and lvl < -.2 and (u + v) % 4 == 0: return (gold, .6)
            return False

        def sun(F):
            cx = F.w // 2
            F.rect(0, 0, F.w, F.h, (tabard, 0), keep=True)
            F.rect(cx - 1, 2, 2, 2, (gold, .6)); F.px(cx - 1, 2, glowm)
            for i, j in ((cx - 2, 1), (cx + 1, 1), (cx - 2, 4), (cx + 1, 4), (cx, 0), (cx - 1, 5), (cx - 3, 3), (cx + 2, 2)): F.px(i, j, (gold, -.3))
            F.rect(0, 0, 1, F.h, (gold, -.5)); F.rect(F.w - 1, 0, 1, F.h, (gold, -.5))
        key = dict(H=hair, h=(hair, -1), s=skin, d=(skin, -1), b=(skin, .6), W='f4f0e8', I=lit(light), B=(hair, -1.5), m=(M('9a5a4a'), 0), n=(skin, -1.6),
                   P=plate, p=(plate, -1.2), K='14100c', G=gold, g=(gold, -1))
        if stage == 1:
            face = ['HHHHHHH', 'HhssshH', 'sBBsBBs', 'sWIsIWs', 'ssdndss', 'sdmmmds', 'dsssssd']
        else:
            face = ['PPPGPPP', 'PpPGPpP', 'pKKGKKp', 'pIKGKIp', 'PpPGPpP', 'PKpgpKP', 'pPKKKPp']
        human(r, top, plated if stage > 1 else Mat('mail', '8a8e96', 'chain'), plate, boot if stage == 1 else plated, plated, plate,
              skin if stage == 1 else plate, plate, plated, plated if stage > 1 else Mat('glove', '6a4a2a', 'leather'),
              torso_deco={'front': lambda F: sun(F) if False else None},
              head_deco={'front': lambda F: pix(F, face, key), 'left': (lambda F: F.rect(0, 0, F.w, 2 if stage == 1 else 0, hair)) if stage == 1 else None,
                         'right': (lambda F: F.rect(0, 0, F.w, 2, hair)) if stage == 1 else None, 'back': (lambda F: F.rect(0, 0, F.w, 4, hair)) if stage == 1 else None})
        if stage == 1: r.box('head', hair, 0, 29, .5, 7, 1, 7)
        # tabard front and back panels with the sun
        for n, z in (('tabF', -2.9), ('tabB', 2.9)):
            r.bone(n, (0, 13, z), 'body')
            r.box(n, tabard, 0, 3 + (stage == 3) * -1, z, 6, 10 - (stage == 3) * -1, 1, deco={'front': sun} if z < 0 else {'back': sun})
        r.box('chest', tabard, 0, 13.5, 0, 7, 8, 6, deco={'front': sun})
        r.box('body', Mat('belt', '5a3a1e', 'leather'), 0, 12, 0, 9, 1, 6, deco={'front': lambda F: (F.px(F.w // 2, 0, gold), F.px(F.w // 2 - 1, 0, gold))})
        for s, k in ((-1, 'R'), (1, 'L')):
            if stage > 1 or s > 0:
                r.box('arm' + k, plate if stage > 1 else gold, s * 6.8, 19.5, 0, 6, 3, 6, deco={'top': lambda F: F.rect(0, F.h - 1, F.w, 1, (gold, 0))})
            r.bone('cape' + k, (s * 2.4, 21.5, 2.9), 'chest')
            r.box('cape' + k, cape, s * 2.4, 5 - (stage == 3) * 2, 3.1, 5, 16 + (stage == 3) * 2, 1,
                  deco={'back': lambda F, s=s: F.rect(0 if s > 0 else F.w - 1, 0, 1, F.h - 2, (gold, -.4), keep=True)})
        # the sun halo: a ring of rays behind the head
        r.bone('halo', (0, 26, 4.6), 'head')
        rad = 5 if stage == 1 else 6 if stage == 2 else 7.5
        ring(r, 'halo', glowm, 0, 26, 4.6, rad, 'xy', gap=0 if stage == 1 else 5)
        for q in range(8 if stage < 3 else 12):
            a = 2 * math.pi * q / (8 if stage < 3 else 12)
            rr = rad + 1.5
            r.box('halo', Mat('ray', 'fff6c8', 'glow'), round(math.cos(a) * rr * 2) / 2, 26 + round(math.sin(a) * rr * 2) / 2 - .5, 4.6, 1, 1, 1)
        if stage >= 2:
            # the winged helm
            for s, k in ((-1, 'R'), (1, 'L')):
                hw = featherwing(5, 4, lightw, gold, fn=radiant)
                panel(r, 'head', lightw, s * 3.6, 28.5, 0, hw, s)
            r.box('head', gold, 0, 29, 0, 1, 2, 6)
            fw = featherwing(15 if stage == 2 else 18, 13 if stage == 2 else 16, lightw, gold, fn=radiant)
            backwings(r, 'chest', 1.5, 20.5, 3.4, [(4, 7, 7)], fw, lightw, gold, gold, kind='feather')
            if stage == 3:
                fw2 = featherwing(12, 10, lightw, gold, fn=radiant)
                for s, k in ((-1, 'R'), (1, 'L')):
                    n = 'lwing' + k
                    r.bone(n, (s * 1.5, 16, 3.4), 'chest')
                    r.box(n, gold, s * 3, 15.5, 3.4, 3, 1, 2)
                    panel(r, n, lightw, s * 1.5, 16.5, 3.8, Shape(4, 6, [(0, 0), (4, 0), (4, 5), (0, 6)], (), (), (), lightw, gold, grad=(1, -.4)), s)
                    r.bone(n + '2', (s * 5.5, 16, 3.4), n)
                    panel(r, n + '2', lightw, s * 5.5, 16.5, 4.0, fw2, s)
                    r.base[n] = mirror(s, (0, 18, -42)); r.base[n + '2'] = mirror(s, (0, 8, -4))
                r.box('head', gold, 0, 30.5, 0, 1, 3, 1)
                for q in range(4): r.box('head', Mat('plume', 'fff2c8', 'plain', kind='bone'), 0, 31 + q * .5, 1 + q * 1.2, 1, 2, 1)
                r.box('head', Mat('crown', light, 'glow'), 0, 33.5, 0, 1, 1, 1)
                for s in (-1, 1): r.box('chest', gold, s * 6.8, 22.5, 0, 3, 1, 5)
        B = r.base
        for s, k in ((-1, 'R'), (1, 'L')):
            B['arm' + k] = mirror(s, (-4, 0, 6)); B['fore' + k] = (-10, 0, 0); B['cape' + k] = mirror(s, (5, 0, 4))
            if stage == 2: B['wing' + k] = mirror(s, (0, 18, 44)); B['wing' + k + '2'] = mirror(s, (0, 14, -24))
            if stage == 3: B['wing' + k] = mirror(s, (0, 12, 60)); B['wing' + k + '2'] = mirror(s, (0, 10, -34))
        r.spring(['tabF', 'tabB', 'capeL', 'capeR'], 1.8, .35, (1, 0, 1), 30)
        if stage >= 2: r.spring(['wingL2', 'wingR2'], 2.6, .3, (0, 1, 1), 18)
        if stage == 3: r.spring(['lwingL2', 'lwingR2'], 2.4, .3, (0, 1, 1), 18)

        def lower(t, c):
            out = {'halo': (0, 0, W(t, 6))} if c in ('idle', 'walk', 'fly') else {}
            if stage == 3 and c == 'fly':
                f = flapf(t + .15)
                out.update({'lwingL': (0, 8 * f, 30 * f), 'lwingR': (0, -8 * f, -30 * f), 'lwingL2': (0, 0, 14 * f), 'lwingR2': (0, 0, -14 * f)})
            if stage == 3 and c == 'burst': out.update({'lwingL': (0, -20, 40), 'lwingR': (0, 20, -40)})
            return out
        opts = dict(cape=['capeL', 'capeR', 'tabF', 'tabB'], extra=lower, flyer=stage >= 2, beat=.9, look=5)
    if line == 'gunwarden':
        leather = Mat('leather', '6a4224', 'leather'); coat = Mat('coat', '8a5a2e', 'tatter', rag=2); dark = Mat('dark', '3e2c20', 'leather')
        brass = Mat('brass', dom, 'gold'); shirt = Mat('shirt', acc, 'cloth'); hat = Mat('hat', '2e2118', 'leather'); boot = Mat('boot', '2a1a10', 'leather')
        iron = Mat('iron', '4a4a50', 'metal'); lens = Mat('lens', light, 'glow'); hair = Mat('hair', '3a2418', 'hair')
        if stage < 3:
            key = dict(H=hair, s=skin, d=(skin, -1), b=(skin, .6), W='f4f0e8', I='3a2a1a', B=(hair, -.5), m=(M('7a4a3a'), 0), n=(skin, -1.6),
                       L=lens, l=(lens, -1), R=brass, r=(brass, -1), S=(M('8a5a3a', 'cloth'), 0), t=(M('8a5a3a', 'cloth'), -1))
            face = ['HHHHHHH', 'HsssssH', 'sBBsBBs', 'sWIsIWs', 'ssdnsds', 'SSSSSSS', 'StStStS'] if stage == 1 else \
                   ['HHHHHHH', 'HrrsrrH', 'rLLRLLr', 'rlLRLlr', 'ssdnsds', 'SSSSSSS', 'StStStS']
            human(r, top, dark, leather, boot, dark, shirt, skin, coat, coat, Mat('glove', '3a2418', 'leather'),
                  head_deco={'front': lambda F: pix(F, face, key), 'left': lambda F: F.rect(0, 0, F.w, 3, hair), 'right': lambda F: F.rect(0, 0, F.w, 3, hair),
                             'back': lambda F: F.rect(0, 0, F.w, 5, hair)})
            # the duster: coat over the torso, long tails
            r.box('chest', coat, 0, 13, 0, 10, 9, 6, deco={'front': lambda F: F.rect(3, 0, F.w - 6, F.h, (shirt, 0), keep=True)})
            for s, k in ((-1, 'R'), (1, 'L')):
                r.bone('coat' + k, (s * 2.4, 12.5, 1), 'body')
                r.box('coat' + k, coat, s * 2.8, 3, 1, 5, 10, 6, deco={'front': lambda F: F.rect(0, 0, F.w, F.h, None) if False else None})
            # bandolier from the left shoulder to the right hip, brass rounds
            for q in range(7): r.box('chest', brass, 3.4 - q * 1.2, 21 - q * 1.2, -3.4, 1, 1, 1)
            for q in range(7): r.box('chest', leather, 3.8 - q * 1.2, 20.5 - q * 1.2, -3.2, 2, 1, 1)
            r.box('body', leather, 0, 12, 0, 9, 1, 6, deco={'front': lambda F: (F.px(F.w // 2, 0, brass), F.px(F.w // 2 - 1, 0, (brass, -1)))})
            r.box('body', dark, 4.6, 9, -.5, 2, 3, 3)
            r.box('body', Mat('grip', '6a4a2a', 'wood'), 4.6, 12, -1, 1, 2, 1)
            # the hat with goggles on the band
            r.box('head', hat, 0, 28.5, 0, 12, 1, 12, deco={'top': lambda F: [F.px(i, j, (hat, -1)) for i in range(3, F.w - 3) for j in range(3, F.h - 3)]})
            r.box('head', hat, 0, 29.5, .3, 7, 3, 7, deco={s_: (lambda F: F.rect(0, F.h - 1, F.w, 1, (brass, -.5))) for s_ in SIDES})
            if stage == 1:
                r.box('head', brass, 0, 29.5, -3.6, 5, 2, 1, deco={'front': lambda F: (F.rect(0, 0, 2, 2, lens), F.rect(3, 0, 2, 2, lens), F.px(2, 0, (brass, 0)))})
            r.box('head', Mat('scarf', '8a5a3a', 'cloth'), 0, 21.5, -.3, 8, 2, 8)
            if stage == 2:
                # the clockwork exo-frame: brass braces and pistons on every limb, geared joints, a boiler
                # with twin exhausts on the back and a brass shoulder yoke
                piston = Mat('piston', '9aa0a8', 'metal')
                for s, k in ((-1, 'R'), (1, 'L')):
                    r.box('leg' + k, brass, s * 4.5, 6.5, 0, 1, 6, 2); r.box('shin' + k, brass, s * 4.5, .5, 0, 1, 6, 2)
                    r.box('shin' + k, iron, s * 4.7, 5, 0, 2, 3, 3, deco={'right' if s > 0 else 'left': lambda F: (F.px(1, 1, lens), F.px(0, 0, (brass, 1)))})
                    r.box('leg' + k, piston, s * 2, 7, -2.6, 1, 4, 1)
                    r.box('arm' + k, brass, s * 9, 15, 0, 1, 6, 2); r.box('fore' + k, brass, s * 9, 9, 0, 1, 6, 2)
                    r.box('fore' + k, iron, s * 9.2, 14, 0, 2, 3, 3, deco={'right' if s > 0 else 'left': lambda F: F.px(1, 1, lens)})
                    r.box('fore' + k, piston, s * 6.5, 10, -2.6, 1, 4, 1)
                    r.box('chest', brass, s * 6.6, 21.5, 0, 5, 2, 6, deco={'top': lambda F: [F.px(i, 1, (iron, 0)) for i in range(0, F.w, 2)]})
                    r.box('chest', iron, s * 2.2, 20, 5.8, 1, 9, 1)
                    r.box('chest', brass, s * 2.2, 29, 5.8, 2, 1, 2)
                    r.box('chest', Mat('steam', '6a6a70', 'void'), s * 2.2, 30, 5.8, 1, 1, 1)
                r.box('chest', iron, 0, 13.5, 4.8, 6, 8, 3, deco={'back': lambda F: (F.rect(1, 1, 4, 2, lens), F.px(2, 4, (brass, 1)), F.px(3, 5, (brass, 0)),
                                                                                    F.rect(0, F.h - 1, F.w, 1, (brass, 0)), F.rect(0, 0, F.w, 1, (brass, 0)))})
                r.box('foreL', brass, 6.5, 8.5, 0, 6, 5, 6, deco={'front': lambda F: (F.rect(0, F.h - 1, F.w, 1, (iron, 0)), F.px(1, 2, lens), F.px(3, 2, lens))})
                r.box('handL', Mat('fist', '6a5a4a', 'metal'), 6.5, 5.5, -.5, 5, 3, 5, deco={'front': lambda F: [F.px(i, 0, (brass, 1)) for i in range(0, F.w, 2)]})
                r.box('foreL', iron, 6.5, 13.5, 3, 1, 4, 1)
                r.bone('gear', (0, 18.5, 6.9), 'chest')
                ring(r, 'gear', brass, 0, 18.5, 6.9, 4, 'xy', step=14)
                r.box('gear', iron, 0, 18, 6.9, 2, 1, 1); r.box('gear', iron, 0, 17.5, 6.9, 1, 2, 1)
            B = r.base
            for s, k in ((-1, 'R'), (1, 'L')):
                B['arm' + k] = mirror(s, (-4, 0, 6)); B['fore' + k] = (-12, 0, 0); B['coat' + k] = mirror(s, (6, 0, 4))
            r.spring(['coatL', 'coatR'], 1.8, .35, (1, 0, 1), 30)
            opts = dict(cape=['coatL', 'coatR'], look=6, extra=lambda t, c: {'gear': (0, 0, t * 360)} if 'gear' in r.bones and c in ('idle', 'walk', 'fly', 'swim') else {})
        else:
            # the brass titan: a walking boiler with a cannon arm
            brassd = Mat('brassd', '8a5a22', 'gold'); plate = Mat('plate', 'b07a34', 'metal'); grille = Mat('grille', '2a1a10', 'cage')
            legs2(r, 3, 15, 7, iron, plate, w=5, d=5, foot=Mat('foot', '5a4a3a', 'metal'))
            for s, k in ((-1, 'R'), (1, 'L')):
                r.box('leg' + k, plate, s * 3, 11, -.3, 6, 3, 6, deco={'front': lambda F: (F.px(1, 1, (brass, 1)), F.px(F.w - 2, 1, (brass, 1)))})
                r.box('shin' + k, brass, s * 3, 7, -2.8, 3, 3, 1, deco={'front': lambda F: F.px(1, 1, lens)})
            r.bone('body', (0, 15, 0), 'base')
            r.box('body', iron, 0, 13, 0, 9, 3, 7)
            r.bone('chest', (0, 16, 0), 'body')

            def boiler(F):
                cx = F.w // 2
                F.rect(cx - 3, 3, 6, 4, (grille, 0)); F.rect(cx - 2, 4, 4, 2, lens); F.px(cx - 1, 4, lit('fff0c0'))
                for i in range(1, F.w - 1, 3): F.px(i, 0, (brass, 1)); F.px(i, F.h - 1, (brass, 1))
                F.rect(cx - 1, 8, 2, 2, (brass, 1)); F.px(cx, 9, '2a1a10')
            r.box('chest', plate, 0, 16, 0, 14, 12, 9, deco={'front': boiler})
            r.box('chest', brassd, 0, 27.5, .5, 12, 2, 8)
            for s, k in ((-1, 'R'), (1, 'L')):
                r.box('chest', plate, s * 8.5, 24, 0, 6, 5, 9, deco={'top': lambda F: [F.px(i, F.h // 2, (brass, 1)) for i in range(F.w)]})
                r.box('chest', iron, s * 3.5, 26, 5.5, 2, 8, 2)
                r.box('chest', brassd, s * 3.5, 34, 5.5, 3, 1, 3)
                r.box('chest', Mat('smoke', '3a3a3a', 'void'), s * 3.5, 35, 5.5, 2, 1, 2)
            r.bone('head', (0, 29, -1), 'chest')
            r.box('head', plate, 0, 28, -1, 7, 6, 7, deco={'front': lambda F: (F.rect(1, 2, F.w - 2, 2, (grille, 0)), F.rect(1, 2, F.w - 2, 1, lens),
                                                                             F.px(F.w // 2, 0, (brass, 1)))})
            r.box('head', brass, 0, 34, -1, 5, 1, 5)
            r.box('head', iron, 0, 35, -1, 1, 2, 1)
            r.box('head', lens, 0, 37, -1, 1, 1, 1)
            arms2(r, 9.5, 27, plate, iron, Mat('claw', '5a4a3a', 'metal'), 5, 7, 8, d=5, hand=3)
            r.box('foreL', brass, 9.5, 12, -2, 6, 6, 6)
            r.box('foreL', iron, 9.5, 13.5, -7, 4, 4, 6, deco={'front': lambda F: (F.rect(1, 1, 2, 2, '0a0806'), F.px(0, 0, (brass, 1)))})
            r.box('foreL', lens, 9.5, 15, -3, 1, 1, 1)
            for dx in (-1.5, 0, 1.5): r.box('handR', brassd, -9.5 + dx, 6, -1, 1, 3, 1)
            r.bone('gear', (0, 21, 5), 'chest')
            ring(r, 'gear', brass, 0, 21, 5, 4, 'xy', step=14)
            B = r.base
            for s, k in ((-1, 'R'), (1, 'L')): B['arm' + k] = mirror(s, (-6, 0, 6)); B['fore' + k] = (-14, 0, 0)
            B['foreL'] = (-40, 0, 0); B['armL'] = (-20, 0, 6)
            opts = dict(heavy=1.35, breath=1.2, look=4, walk_len=1.3, two_hand_mine=True,
                        extra=lambda t, c: {'gear': (0, 0, t * 360)} if c in ('idle', 'walk', 'fly', 'swim') else {})
    biped_anims(r, opts)
    return r


def pat_starcloth(m, f, i, j, A, C, s):
    """Embroidered night cloth: folds, a sparse lattice of gold stars (thread, not light)."""
    r = BS.pat_tatter(m, f, i, j, A, C, s) if m.o.get('rag') else BS.pat_cloth(m, f, i, j, A, C, s)
    if r is None: return None
    if (i * 7 + j * 11 + s * 5) % 23 == 0: return 0, rgb('f0d890')
    if (i * 5 + j * 3 + s) % 31 == 0: return 0, rgb('c8963a')
    return r


BS.PATS['starcloth'] = pat_starcloth


def node_ring(r, bone, metal, node, cx, cy, cz, rad, plane, nodes=4, gap=None, phase=0.):
    """A brass ring with a few glowing rune nodes: the metal stays lit by the world, only the nodes glow."""
    ring(r, bone, metal, cx, cy, cz, rad, plane, gap=gap)
    for q in range(nodes):
        a = 2 * math.pi * (q / nodes + phase)
        u, v = round(math.cos(a) * rad * 2) / 2, round(math.sin(a) * rad * 2) / 2
        if plane == 'xy': r.box(bone, node, cx + u, cy + v - 1, cz, 2, 2, 2)
        elif plane == 'xz': r.box(bone, node, cx + u, cy - 1, cz + v, 2, 2, 2)
        else: r.box(bone, node, cx, cy + v - 1, cz + u, 2, 2, 2)


def arcanum(stage):
    """Arcanum: a scholar in a parchment robe with brass instruments (I), an astral adept in a starry
    robe with two orbiting rings (II), a bearded armillary magus floating in three rings (III).
    Glow is kept to runes, ring nodes, eyes and a few sigils."""
    r = FRig(f'form_arcanum_{stage}', 6000 + 10 * stage + ALL.index('arcanum'))
    dom, sec, acc, light = (P('arcanum', k) for k in ('dominant', 'second', 'accent', 'light'))
    skin = skin_m('d8aa88', grain=.8); parch = Mat('parch', sec, 'cloth', stitch=acc); parchd = Mat('parchd', 'c4b48e', 'cloth')
    teal = Mat('teal', '1a9a8e', 'cloth', stitch='e8dcbc'); brass = Mat('brass', 'c8963a', 'gold'); brassd = Mat('brassd', '8a6022', 'gold')
    night = Mat('night', '1e3462', 'starcloth', kind='cloth'); nightr = Mat('nightr', '1a2c54', 'starcloth', kind='cloth', rag=3)
    rune = Mat('rune', light, 'glow'); leather = Mat('leather', '5a3a22', 'leather'); boot = Mat('boot', '4a3020', 'leather')
    hair = Mat('hair', '5a3a22' if stage < 3 else 'e8e4dc', 'hair'); eye = Mat('eye', light, 'glow')
    r.bone('base', (0, 9.5, 4.5))
    top = 'base'
    if stage > 1:
        r.bone('hover', (0, 12, 40), 'base'); top = 'hover'
    robe = parch if stage == 1 else night
    key = dict(H=hair, h=(hair, .8), s=skin, b=(skin, .6), d=(skin, -1), D=(skin, -2.2), B=(hair, -1.2), W='f2eee4', I=(M('1a7a72'), 0), i=eye,
               G=brass, g=(brass, -1), n=(skin, -1.6), m=(M('8a4a3a'), 0), T=(teal, 0), t=(teal, -1.4), K='14202a', w=(hair, .4))
    face = {1: ['HHHHHHHH', 'HhHHHHhH', 'HssssssH', 'sBBssBBs', 'GWIGGIWG', 'sggnnggs', 'sssmmsss', 'dssssssd'],
            2: ['TTTTTTTT', 'TtttttttT'[:8], 'TKssssKT', 'TBBssBBT', 'TWisiWsT'[:8], 'TssnnssT', 'TsdmmdsT', 'TtssssstT'[:8]],
            3: ['TTTTTTTT', 'TwwwwwwT', 'TBBssBBT', 'TWisiWsT'[:8], 'TssnnssT', 'HwwmmwwH', 'HwwwwwwH', 'HhwwwwhH']}[stage]
    if stage == 2: face[4] = 'TWiTTiWT'
    if stage == 3: face[3] = 'TWiTTiWT'

    def torso(F):
        c = F.w // 2
        F.rect(c - 1, 0, 2, F.h, (parchd if stage == 1 else parch, .2))
        F.rect(1, 0, 2, F.h, (teal, 0)); F.rect(F.w - 3, 0, 2, F.h, (teal, 0))
        for j in range(1, F.h, 3): F.px(1, j, (teal, .8)); F.px(F.w - 2, j, (teal, -.8))
        F.rect(c - 1, 1, 2, 2, (brass, .4)); F.px(c - 1, 1, (brass, 1.4))
        if stage > 1: F.px(c, 2, rune)
        F.rect(0, F.h - 2, F.w, 1, (leather, 0)); F.px(c - 1, F.h - 2, (brass, 1)); F.px(c, F.h - 2, (brass, 0))
    side = {'left': lambda F: F.rect(0, 0, F.w, 3, hair) if stage == 1 else None, 'right': lambda F: F.rect(0, 0, F.w, 3, hair) if stage == 1 else None}
    hy = body8(r, top, Mat('trou', '2a3a4a', 'cloth'), Mat('trou2', '2a3a4a', 'cloth'), boot, robe, robe, skin, robe, robe, skin,
               legs=stage == 1, torso_deco={'front': torso}, head_deco=dict(side, front=lambda F: pix(F, face, key),
                                                                            back=(lambda F: F.rect(0, 0, F.w, F.h - 2, hair)) if stage == 1 else None),
               top=12 if stage < 3 else 14)
    if stage == 1:
        r.box('head', hair, 0, hy + 8, .3, 8, 1, 8)
        # the hood lies down as a teal cowl on the shoulders
        r.box('chest', teal, 0, hy - 2, .8, 10, 2, 7, deco={'top': lambda F: F.rect(1, 1, F.w - 2, F.h - 2, (teal, -1.5))})
        r.box('chest', teal, 0, hy - 4, 3, 8, 3, 2)
        for s, k in ((-1, 'R'), (1, 'L')):
            r.bone('robe' + k, (s * 2.2, 12.5, 0), 'body')
            r.box('robe' + k, parch, s * 2.3, 2, .2, 5, 10, 6, deco={'front': lambda F: (F.rect(0, F.h - 2, F.w, 2, (teal, 0)), F.rect(0, F.h - 3, F.w, 1, (brass, 0))),
                                                                       'back': lambda F: F.rect(0, F.h - 2, F.w, 2, (teal, 0))})
        r.box('body', Mat('book', '6a3a22', 'leather'), 4.6, 8, -1, 2, 4, 4, deco={'right': lambda F: (F.rect(0, 0, F.w, 1, (brass, 0)), F.px(1, 2, rune),
                                                                                                F.rect(0, F.h - 1, F.w, 1, (brass, 0)))})
        r.box('chest', leather, 0, 15, 3.2, 3, 9, 3, deco={'back': lambda F: (F.rect(0, 0, F.w, 1, (brass, 1)), F.rect(0, F.h - 1, F.w, 1, (brass, 1)))})
        r.box('chest', brass, 0, 24, 3.2, 2, 1, 2)
        r.box('body', brass, -4.6, 9.5, 0, 1, 2, 2, deco={'left': lambda F: F.px(0, 0, rune)})
    else:
        # the long robe of the floating adept, with a parchment front panel
        prev = 'body'
        for q, (y, h, w, d) in enumerate([(6.5, 4, 10, 7), (2.5 + (stage == 3), 4 - (stage == 3), 11, 8)] + ([(0, 2, 12, 9)] if stage == 3 else [])):
            n = 'robe%d' % (q + 1)
            r.bone(n, (0, y + h, 0), prev)
            r.box(n, night if q < 2 else nightr, 0, y, 0, w, h, d, deco={'front': lambda F: (F.rect(F.w // 2 - 1, 0, 2, F.h, (parch, 0)), F.rect(0, F.h - 1, F.w, 1, (teal, 0))),
                                                                         'back': lambda F: F.rect(0, F.h - 1, F.w, 1, (teal, 0)),
                                                                         'left': lambda F: F.rect(0, F.h - 1, F.w, 1, (teal, 0)),
                                                                         'right': lambda F: F.rect(0, F.h - 1, F.w, 1, (teal, 0))})
            prev = n
        # hood up, a cowl framing the face; the magus wears a brass crown and a high collar instead
        if stage == 2:
            r.box('head', teal, 0, hy + 8, .5, 9, 2, 9, deco={'top': lambda F: [F.px(i, F.h // 2, (teal, .8)) for i in range(F.w)]})
            r.box('head', teal, 0, hy + 10, 2, 5, 2, 5)
            r.box('head', teal, 0, hy + 1, 4.4, 9, 7, 1)
            for s in (-1, 1): r.box('head', teal, s * 4.4, hy, .5, 1, 8, 9)
        else:
            r.box('head', hair, 0, hy + 8, .5, 8, 1, 8)
            r.box('head', brass, 0, hy + 9, .5, 9, 1, 9, deco={sd: (lambda F: [F.px(i, 0, rune if i % 4 == 2 else (brass, 1)) for i in range(F.w)]) for sd in SIDES})
            for x in (-3, 0, 3): r.box('head', brass, x, hy + 10, -4, 1, 2 + (x == 0) * 2, 1)
            r.box('head', Mat('star', 'fff4c8', 'glow'), 0, hy + 14, -4, 1, 1, 1)
            r.bone('beard', (0, hy + 1, -4), 'head')
            r.box('beard', hair, 0, hy - 5, -4.2, 6, 6, 2, deco={'front': lambda F: [F.px(i, j, (hair, -1)) for i in range(F.w) for j in range(F.h) if (i + j) % 3 == 0]})
            r.box('beard', hair, 0, hy - 8, -4.4, 4, 3, 1)
            for s, k in ((-1, 'R'), (1, 'L')):
                r.bone('collar' + k, (s * 3, hy - .5, 2.5), 'chest')
                r.box('collar' + k, teal, s * 3.6, hy - .5, 3, 5, 8, 1, deco={'front': lambda F: (F.rect(0, 0, F.w, F.h, (night, 0)), F.rect(0, 0, F.w, 1, (brass, 0)))})
                r.base['collar' + k] = mirror(s, (-10, 16, -10))
        r.box('chest', teal, 0, hy - 2, .5, 11, 2, 7)
        for s, k in ((-1, 'R'), (1, 'L')):
            r.box('fore' + k, brass, s * 6, 15.5 + 2 * (stage == 3), 0, 5, 2, 5, deco={sd: (lambda F: F.px(F.w // 2, 0, rune)) for sd in ('front', 'back')})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('sleeve' + k, (s * 6, 20 + 2 * (stage == 3), 0), 'arm' + k)
        r.box('sleeve' + k, robe, s * 6, 13 + 2 * (stage == 3), .3, 6, 6, 6, deco={sd: (lambda F: (F.rect(0, F.h - 1, F.w, 1, (teal, 0)), F.rect(0, F.h - 2, F.w, 1, (brass, -.3))))
                                                                                    for sd in SIDES})
    # orbiting glyph tiles: brass frames, one glowing rune each
    r.bone('orbit', (0, 18, 0), 'chest' if stage == 1 else 'body')
    n_g = 3 if stage == 1 else 5
    for q in range(n_g):
        a = 2 * math.pi * q / n_g
        rr = 10 if stage == 1 else 11
        r.box('orbit', brassd, round(math.cos(a) * rr * 2) / 2, 17.5 + (q % 2), round(math.sin(a) * rr * 2) / 2, 3, 3, 1,
              deco={sd: (lambda F: (F.rect(0, 0, F.w, F.h, (M('1a2c3a'), 0)), F.rect(0, 0, F.w, 1, (brass, .5)), F.rect(0, F.h - 1, F.w, 1, (brass, -.5)),
                                    F.px(1, 1, rune))) for sd in ('front', 'back')})
    if stage >= 2:
        r.bone('ringA', (0, 17, 0), top)
        node_ring(r, 'ringA', brass, rune, 0, 17, 0, 11 if stage == 2 else 13, 'xz', nodes=4)
        r.bone('ringB', (0, 19, 0), top)
        node_ring(r, 'ringB', brassd, rune, 0, 19, 0, 12 if stage == 2 else 14.5, 'yz', nodes=3, gap=5, phase=.1)
        if stage == 3:
            r.bone('ringC', (0, 18, 0), top)
            node_ring(r, 'ringC', brass, Mat('star2', 'fff4c8', 'glow'), 0, 18, 0, 16, 'xy', nodes=4, gap=7, phase=.125)
            r.base['ringA'] = (18, 0, 10); r.base['ringB'] = (0, 30, 0)
        else:
            r.base['ringA'] = (14, 0, -10); r.base['ringB'] = (0, -20, 0)
    B = r.base
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-10, 0, 10 if stage == 1 else 20)); B['fore' + k] = (-24 if stage == 1 else -40, 0, 0); B['sleeve' + k] = (18, 0, 0)
        if stage == 1: B['robe' + k] = mirror(s, (4, 0, 3))
    capes = [n for n in ('robeL', 'robeR', 'robe1', 'robe2', 'robe3') if n in r.bones]
    r.spring(['sleeveL', 'sleeveR'] + capes + (['beard'] if 'beard' in r.bones else []), 1.8, .35, (1, 0, 1), 30)

    def spin(t, c):
        if c not in ('idle', 'walk', 'fly', 'swim'): return {}
        out = {'orbit': (0, t * 360, 0)}
        if stage >= 2: out.update({'ringA': (0, t * 360, 0), 'ringB': (t * -360, 0, 0)})
        if stage == 3: out['ringC'] = (0, 0, t * 360)
        return out
    biped_anims(r, dict(cape=capes, floats=stage >= 2, extra=spin, look=6, idle_len=4, fly_len=4, swim_len=2, walk_len=1.0 if stage == 1 else 2))
    return r


def nightblade(stage):
    """Nightblades, a Victorian shadow assassin.
    I   a lean hunter in a high-collared coat with tattered tails, a porcelain plague-beak half-mask with
        glowing slits, an X harness of throwing knives, wrist blades, a kukri in each hand, a crimson scarf
    II  shadow-stepping: the coat hem dissolves into smoke tendrils, the mask cracks with indigo light,
        spectral afterimage blades orbit behind the back, the edges of the steel glow
    III Night's Edge: a tall hooded reaper, a halo of floating blades fanned behind the head, a long
        jagged smoke-cloak, two great curved blades, runes burning on the mask and chest
    Glow only on eyes, runes and blade edges. Clips are fast: a crouched idle, a double slash, a blink."""
    r = FRig(f'form_nightblade_{stage}', 6000 + 10 * stage + ALL.index('nightblade'))
    light = P('nightblade', 'light')
    coat = Mat('coat', '34306e', 'tatter', rag=3 + stage, stain='14122a'); coatl = Mat('coatl', '5a54b0', 'cloth')
    lining = Mat('lining', 'a0142a', 'cloth'); suit = Mat('suit', '26243e', 'cloth'); leather = Mat('leather', '5e3a28', 'leather')
    boot = Mat('boot', '1c1a26', 'leather'); steel = Mat('steel', 'dfe3ee', 'metal'); steeld = Mat('steeld', '8a90a0', 'metal')
    porc = Mat('porc', 'ece6dc', 'porcelain', grain=.5); scarf = Mat('scarf', 'c81c32', 'cloth'); grip = Mat('grip', '2a1a14', 'leather')
    eye = Mat('eye', 'a89cff', 'glow'); rune = Mat('rune', light, 'glow'); smoke = Mat('smoke', '2e2a5e', 'void'); hood = Mat('hood', '2c2860', 'tatter', rag=2)
    skin = skin_m('c09078', grain=.7)
    white, glowedge = rgb('ffffff'), lit('c8c0ff')
    big = stage == 3
    r.bone('base', (0, 9.5, 4.5))
    top, ch, ax, aw, l1, l2, legw = (15, 12, 7.5, 5, 7, 6, 5) if big else (12, 11, 6, 4, 6, 4, 4)

    def coatfront(F):
        """Open coat over the suit: lit lapels, a crossed harness with a steel buckle and knives."""
        c = F.w // 2
        F.rect(2, 0, F.w - 4, F.h, (suit, 0))
        F.rect(0, 0, 2, F.h, (coat, .2)); F.rect(F.w - 2, 0, 2, F.h, (coat, .2))
        F.rect(1, 0, 1, F.h, (coatl, .6)); F.rect(F.w - 2, 0, 1, F.h, (coatl, -.2))
        n = F.h - 3
        for j in range(n):
            a = 2 + round(j * (F.w - 5) / max(1, n - 1)); b = F.w - 3 - round(j * (F.w - 5) / max(1, n - 1))
            F.px(a, j, (leather, .5)); F.px(b, j, (leather, -.1))
        F.rect(c - 1, n // 2 - 1, 2, 2, (steel, 1.2))
        F.rect(2, F.h - 3, F.w - 4, 2, (leather, 0)); F.px(c, F.h - 3, (steel, 1.4)); F.px(c - 1, F.h - 3, (steel, .6))
        if stage >= 2:
            for i, j in ((c - 1, 2), (c, 3), (c - 1, 4), (c + 1, 4)): F.px(i, j, rune)
    key = dict(h=(hood, 1.5), H=hood, P=porc, p=(porc, -1.4), E=eye, e=(eye, -1.2), C=rune, R=scarf, r=(scarf, -1.2), K='0c0a18', u=rune, s=skin)
    face = {1: ['hhhhhhhh', 'HPPPPPPH', 'HPpPPpPH', 'HPEEPEEH', 'HPPppPPH', 'HRRRRRRH', 'HRrRRrRH', 'HRRRRRRH'],
            2: ['hhhhhhhh', 'HPPCPPPH', 'HPpCPpPH', 'HPEECEEH', 'HPPpCPPH', 'HRRRCRRH', 'HRrRRrRH', 'HRRRRRRH'],
            3: ['hhhhhhhh', 'HKKKKKKH', 'HPPPKKKH', 'HPEEKEEH', 'HPuPKKKH', 'HPPPKKKH', 'HPuKKKKH', 'HKKKKKKH']}[stage]

    def rim(F):
        F.rect(0, 0, F.w, 1, (hood, 1.6)); F.rect(0, 0, 1, F.h, (hood, 1))
    hy = body8(r, 'base', suit, suit, boot, leather, suit, hood, coat, coat, Mat('glove', '1c1a26', 'leather'),
               torso_deco={'front': coatfront}, head_deco={'front': lambda F: pix(F, face, key), 'top': rim, 'left': rim, 'right': rim, 'back': rim},
               top=top, chest_h=ch, ax=ax, aw=aw, l1=l1, l2=l2, legw=legw, tw=9 if big else 8, td=6 if big else 5, lx=2.5 if big else 2)
    # coat over the torso and shoulders, high collar
    r.box('chest', coat, 0, top + 1, 0, (10 if big else 9), ch, (7 if big else 6), deco={'front': coatfront, 'back': lambda F: (F.rect(0, 0, F.w, 1, (coatl, 1)),
                                                                                                                     F.rect(F.w // 2, 0, 1, F.h, (coat, -1.4)))})
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('chest', coat, s * (ax + .3), hy - 3, 0, aw + 2, 3, aw + 2, deco={'top': lambda F: (F.rect(0, 0, F.w, F.h, (coatl, .4)), F.rect(0, 0, F.w, 1, (coatl, 1.4))),
                                                                              'front': lambda F: F.rect(0, 0, F.w, 1, (coatl, 1.2))})
        r.bone('collar' + k, (s * 3, hy - 1, 1.5), 'chest')
        r.box('collar' + k, coat, s * 3.6, hy - 1, 2, 4, 7 + 2 * big, 1, deco={'front': lambda F: (F.rect(0, 0, F.w, F.h, (lining, 0)), F.rect(0, 0, F.w, 1, (coatl, 1.4))),
                                                                              'back': lambda F: F.rect(0, 0, F.w, 1, (coatl, 1.4))})
        r.base['collar' + k] = mirror(s, (-6, 26, -14))
    # the hood and its peak
    r.box('head', hood, 0, hy + 8, .8, 9, 1 + big, 9, deco={'top': lambda F: F.rect(0, 0, F.w, 1, (hood, 1.5))})
    r.box('head', hood, 0, hy + 9 + big, 2.8, 4, 2 + big, 4)
    r.box('head', hood, 0, hy + 1, 4.6, 9, 7, 1)
    for s in (-1, 1): r.box('head', hood, s * 4.6, hy, .3, 1, 8, 8, deco={'front': lambda F: F.rect(0, 0, F.w, F.h, (hood, 1.2))})
    if stage < 3:
        # the plague beak of the porcelain mask
        r.box('head', porc, 0, hy + 2.5, -4.6, 2, 2, 2, deco={'top': lambda F: F.rect(0, 0, F.w, F.h, (porc, .8)), 'front': lambda F: F.px(0, 1, (porc, -1.4))})
        r.box('head', porc, 0, hy + 2.5, -6.1, 1, 1, 1)
        # the crimson scarf trailing from the neck
        prev = 'chest'
        for q in range(3):
            n = 'scarf%d' % (q + 1)
            r.bone(n, (1.5, hy - 1 - 4 * q, 3.4 + .3 * q), prev)
            r.box(n, scarf, 1.5, hy - 5 - 4 * q, 3.4 + .3 * q, 3 - (q == 2), 4, 1, deco={'back': lambda F: (F.rect(0, 0, 1, F.h, (scarf, .9)), F.px(F.w - 1, F.h - 1, (scarf, -1.4)))})
            r.base[n] = (24 if q == 0 else 12, 0, -10)
            prev = n
    # throwing knives on the harness
    for q, x in enumerate((-2.5, -1, 1, 2.5)):
        r.box('chest', steel, x, hy - 6 - abs(x) * .4, -(3.6 if big else 3.1), 1, 2, 1, deco={'front': lambda F: (F.px(0, 0, white), F.px(0, 1, (steel, -.6)))})
    # the coat below the waist: tattered tails (I), smoke tendrils (II), a jagged cloak to the ground (III)
    tails = []
    if stage == 1:
        for n, x, z in (('tailFL', 2.6, -3.1), ('tailFR', -2.6, -3.1), ('tailBL', 2.4, 3.1), ('tailBR', -2.4, 3.1)):
            r.bone(n, (x, top + .5, z), 'body')
            r.box(n, coat, x, 2, z, 4, top - 1.5, 1, deco={'front': lambda F: (F.rect(0, 0, F.w, 1, (coatl, 1)), F.rect(0, 0, 1, F.h, (coatl, .5))),
                                                           'back': lambda F: F.rect(0, 0, F.w, F.h, (lining, -.3), keep=True)})
            tails.append(n)
            r.base[n] = (-6 if z < 0 else 8, 0, 4 if x > 0 else -4)
    elif stage == 2:
        for q, (x, z) in enumerate(((2.6, -3.1), (-2.6, -3.1), (2.4, 3.1), (-2.4, 3.1), (0, 3.4))):
            prev = 'body'
            for t in range(3):
                n = 'tend%d%s' % (q, 'abc'[t])
                y = top + .5 - 4 * t
                r.bone(n, (x, y, z), prev)
                w = 4 - t
                r.box(n, coat if t == 0 else smoke, x, y - 4, z + .2 * t, w, 4, 1, deco={'front': lambda F, t=t: (F.rect(0, 0, F.w, 1, (coatl, 1.2)),
                                                                                                                [F.px(i, F.h - 1, rune) for i in range(F.w) if (i + t) % 3 == 0 and t == 2])})
                tails.append(n); prev = n
            r.base['tend%da' % q] = (-8 if z < 0 else 12, 0, 6 if x > 0 else -6 if x < 0 else 0)
    else:
        for n, x, z, w in (('cloakL', 3, 3.8, 6), ('cloakR', -3, 3.8, 6), ('cloakFL', 3.6, -3.6, 4), ('cloakFR', -3.6, -3.6, 4)):
            par = 'chest' if z > 0 else 'body'
            y0 = hy - 1 if z > 0 else top + .5
            r.bone(n, (x, y0, z), par)
            r.box(n, Mat('rag' + n, '26224e', 'tatter', rag=6), x, 0, z, w, y0, 1, deco={'front': lambda F: (F.rect(0, 0, F.w, 1, (coatl, 1.2)), F.rect(0, 0, 1, F.h, (coatl, .6), keep=True)),
                                                                                      'back': lambda F: F.rect(0, 0, F.w, 1, (coatl, 1.2))})
            tails.append(n)
            r.base[n] = (8 if z > 0 else -6, 0, 5 if x > 0 else -5)
    # wrist blades and a curved blade in each hand
    hb = hy - l1 - l2 - 2
    blades = []
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('fore' + k, steeld, s * (ax + aw / 2 + .5), hb + 2, 0, 1, l2, 2)
        r.box('fore' + k, steel, s * (ax + aw / 2 + .5), hb, -1.5, 1, 4, 1, deco={sd: (lambda F: (F.px(0, F.h - 1, white), F.rect(0, 0, 1, F.h - 1, (steel, 1)))) for sd in SIDES})
        r.box('fore' + k, leather, s * ax, hb + 4, 0, aw + 1, 1, aw + 1)
        n = 'blade' + k
        L1, L2, W2 = (8, 7, 2) if big else (4, 4, 1)
        r.bone(n, (s * ax, hb + .5, -.5), 'hand' + k)
        r.box(n, grip, s * ax, hb - 2.5, -.5, 1, 3, 1, deco={sd: (lambda F: F.px(0, 0, (steel, 1))) for sd in SIDES})
        r.box(n, steeld, s * ax, hb - 3.5, -.5, 2, 1, 2)
        edge = lambda F: (F.rect(0, 0, F.w, F.h, (steel, .4)), F.rect(0, 0, 1, F.h, white if stage == 1 else glowedge))
        r.box(n, steel, s * ax, hb - 3.5 - L1, -1, W2, L1, 3, deco={'front': edge, 'back': edge, 'left': edge, 'right': edge})
        r.bone(n + '2', (s * ax, hb - 3.5 - L1 + .5, -1), n)
        r.box(n + '2', steel, s * ax, hb - 3.5 - L1 - L2 + .5, -1.5, W2, L2, 2, deco={'front': edge, 'back': edge, 'left': edge, 'right': edge})
        r.box(n + '2', steel, s * ax, hb - 3.5 - L1 - L2 - .5, -2, 1, 1, 1, deco={sd: solid(white if stage == 1 else glowedge) for sd in SIDES})
        r.base[n] = (34, 0, 0); r.base[n + '2'] = (-38, 0, 0)
        blades += [n, n + '2']
    # spectral afterimage blades orbiting the back (II) and the halo of floating blades (III)
    spect = Mat('spect', '3c3488', 'void'); edgeg = Mat('edgeg', 'a89cff', 'glow')
    ring_bones = []
    if stage == 2:
        r.bone('orbit', (0, hy - 5, 6.5), 'chest')
        for q in range(6):
            n = 'ghost%d' % q
            r.bone(n, (0, hy - 5, 6.5), 'orbit')
            r.box(n, spect, 0, hy - 2, 6.5, 2, 7, 1, deco={'front': lambda F: (F.rect(0, 0, 1, F.h, edgeg), F.px(1, F.h - 1, edgeg)),
                                                         'back': lambda F: F.rect(F.w - 1, 0, 1, F.h, edgeg)})
            r.box(n, edgeg, 0, hy + 5, 6.5, 1, 1, 1)
            r.base[n] = (0, 0, 60 * q)
            ring_bones.append(n)
    if stage == 3:
        r.bone('crown', (0, hy + 4, 5.5), 'head')
        for q in range(9):
            n = 'halo%d' % q
            r.bone(n, (0, hy + 4, 5.5), 'crown')
            ln = 9 if q == 4 else 8 if q in (3, 5) else 7
            r.box(n, steel, 0, hy + 9, 5.5 + .1 * q, 2, ln, 1, deco={'front': lambda F: (F.rect(0, 0, F.w, F.h, (steel, .3)), F.rect(0, 0, 1, F.h, edgeg), F.px(1, 0, edgeg)),
                                                                    'back': lambda F: (F.rect(0, 0, F.w, F.h, (steeld, 0)), F.rect(F.w - 1, 0, 1, F.h, edgeg))})
            r.box(n, grip, 0, hy + 8, 5.5 + .1 * q, 2, 1, 1)
            r.base[n] = (0, 0, -80 + 20 * q)
            ring_bones.append(n)
        for s in (-1, 1):
            r.box('chest', rune, s * 2.5, hy - 5, -3.6, 1, 2, 1)
        r.box('chest', rune, 0, hy - 3, -3.6, 1, 1, 1)
    B = r.base
    B.update({'chest': (6, 0, 0), 'head': (-6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-16, 0, 10)); B['fore' + k] = (-36, 0, 0); B['hand' + k] = (-8, 0, 0)
    r.spring(tails, 1.7, .3, (1, 0, 1), 40)
    r.spring([n for n in r.bones if n.startswith('scarf')], 1.9, .25, (1, 0, 1), 40)
    r.spring([n for n in r.bones if n.startswith('collar')], 3, .35, (1, 0, 1), 12)

    def extra(t, c):
        out = {}
        if c in ('idle', 'walk', 'fly', 'swim'):
            if stage == 2:
                out.update({n: (W(t, 9 + 3 * ('abc'.index(n[-1])), 1, .12 * 'abc'.index(n[-1]) + .2 * int(n[4])) + (26 if c != 'idle' else 0), 0,
                                W(t, 8, 1, .3 * int(n[4]))) for n in tails})
                out['orbit'] = (0, 0, t * 360)
            if stage == 3:
                out['crown'] = (W(t, 3), 0, W(t, 4, 1, .25))
                out.update({n: (W(t, 3, 1, .1 * q), 0, 0) for q, n in enumerate(ring_bones)})
            out.update({n: (W(t, 4, 1, .2 * q), 0, W(t, 3, 1, .3 * q)) for q, n in enumerate(r.bones) if n.startswith('scarf')})
        if c == 'burst' and stage == 3: out.update({n: (0, 0, (-80 + 20 * q) * .3) for q, n in enumerate(ring_bones)})
        return out
    biped_anims(r, dict(cape=[t for t in tails if not t.startswith('tend') or t.endswith('a')], extra=extra, look=10, breath=.8, armswing=.7, walk_len=.75, idle_len=2.2))
    # assassin clips replace the generic idle, strike and awaken: a low guard, a double slash, a blink
    r.anims = [a for a in r.anims if a['name'] not in ('idle', 'strike', 'awaken')]
    life = BS.life(.8, 10)

    def guard(t):
        p = merge(life(t), extra(t, 'idle'), {'body': (6, 0, 0), 'chest': (14 + W(t, 2), W(t, 4, 1, .3), 0), 'head': (-14, W(t, 10, 1, .4), 0),
                                              'legL': (-34, 0, 0), 'legR': (-12, 0, 0), 'shinL': (48, 0, 0), 'shinR': (30, 0, 0),
                                              'armL': (-26 + W(t, 3, 1, .2), 0, 6), 'armR': (-10 + W(t, 3, 1, .7), 0, -14), 'foreL': (-30, 0, 0), 'foreR': (-40, 0, 0)})
        return p
    loop(r, 'idle', 2.2, guard)
    ready = {'chest': (6, 30, 0), 'head': (0, -24, 0), 'armL': (-130, -20, 30), 'foreL': (-40, 0, 0), 'armR': (-30, 0, -10), 'legL': (-18, 0, 0)}
    cut1 = {'chest': (14, -34, 0), 'head': (-6, 24, 0), 'armL': (-40, 30, -40), 'foreL': (-10, 0, 0), 'handL': (-20, 0, 0), 'armR': (-120, 20, -30),
            'foreR': (-40, 0, 0), 'legL': (-26, 0, 0), 'legR': (10, 0, 0)}
    cut2 = {'chest': (16, 30, 0), 'head': (-8, -22, 0), 'armL': (-20, 0, -10), 'armR': (-40, -30, 40), 'foreR': (-10, 0, 0), 'handR': (-20, 0, 0),
            'legL': (-30, 0, 0), 'legR': (12, 0, 0)}
    once(r, 'strike', .5, [(0, {}), (.14, ready), (.3, cut1), (.42, shake(cut1, 4, 1)), (.6, cut2), (.78, cut2), (1, {})], .6)
    coil = merge({'body': (10, 0, 0), 'chest': (40, 0, 0), 'head': (30, 0, 0), 'legL': (-60, 0, 0), 'legR': (-60, 0, 0), 'shinL': (90, 0, 0), 'shinR': (90, 0, 0),
                  'armL': (30, 0, -40), 'armR': (30, 0, 40), 'foreL': (-90, 0, 0), 'foreR': (-90, 0, 0)}, {n: (40, 0, 0) for n in tails})
    flourish = merge({'chest': (-10, 0, 0), 'head': (-20, 0, 0), 'armL': (-40, 0, 80), 'armR': (-40, 0, -80), 'foreL': (-10, 0, 0), 'foreR': (-10, 0, 0),
                      'legL': (-30, 0, 0), 'shinL': (30, 0, 0)}, {n: (-30, 0, 0) for n in tails}, extra(0, 'burst'))
    once(r, 'awaken', .7, [(0, coil), (.16, shake(coil, 3, 1)), (.24, flourish), (.34, shake(flourish, -4, 2)), (.5, flourish), (1, {})])
    return r


# ================================================================ BJORNHEIM HOLD: the bear forms

BEARC = dict(fur='7b5a3a', furd='56402a', furl='ac8a60', belly='c8a574', nose='1a1210', gum='5a2a2a', claw='d2c29a', woad='2f6bb8', bronze='d9b36a',
             eye='ffa94a', rune='4f95ff')
GLYPH = dict(algiz=['#.#', '#.#', '###', '.#.', '.#.'], thurs=['#..', '###', '#.#', '###', '#..'], tiwaz=['.#.', '###', '.#.', '.#.', '.#.'],
             othala=['.#.', '#.#', '.#.', '#.#', '#.#'], laguz=['#..', '#.#', '#..', '#..', '#..'], ingwaz=['.#.', '#.#', '.#.'],
             fehu=['#..', '###', '#..', '##.', '#.#'], uruz=['#.#', '#.#', '#.#', '#.#', '.##'])


def glyph(F, name, x, y, c, k=1):
    for j, row in enumerate(GLYPH[name]):
        for i, ch in enumerate(row):
            if ch != '#': continue
            for a in range(k):
                for b in range(k): F.px(x + i * k + a, y + j * k + b, c)


def bear_mats():
    import types
    c = BEARC
    return types.SimpleNamespace(
        fur=Mat('bfur', c['fur'], 'fur', grain=.85), furd=Mat('bfurd', c['furd'], 'fur', shag=True, grain=.85), furl=Mat('bfurl', c['furl'], 'fur', grain=.7),
        pelt=Mat('bpelt', c['furd'], 'fur', grain=.85), belly=Mat('bbelly', c['belly'], 'fur', grain=.7), nose=Mat('bnose', c['nose'], 'leather'),
        eye=Mat('beye', c['eye'], 'glow'), claw=Mat('bclaw', c['claw'], 'bone', ring=2), tooth=Mat('btooth', 'efe6d0', 'bone'), gum=Mat('bgum', BEARC['gum'], 'cloth'),
        woad=Mat('bwoad', c['woad'], 'cloth'), woadd=Mat('bwoadd', '21508f', 'cloth'), plate=Mat('bplate', 'a26b32', 'metal'),
        gold=Mat('bgold', c['bronze'], 'gold'), leather=Mat('bleath', '4a3524', 'leather'), leatherd=Mat('bleathd', '2c1e14', 'leather'),
        trou=Mat('btrou', '5a4430', 'cloth'), skin=Mat('bskin', 'e0ac8c', 'skin', grain=.7), hair=Mat('bhair', '93673a', 'hair'),
        hairl=Mat('bhairl', 'b58a4c', 'hair'), rune=Mat('brune', c['rune'], 'glow'))


BLUE = lit(BEARC['rune'])


def bear_ear(r, m, bone, s, x, y, z, big=3, parent='head'):
    n = big
    r.bone(bone, (x, y, z), parent)

    def ear(F):
        F.px(0, 0, None); F.px(F.w - 1, 0, None)
        for j in range(1, F.h - 1):
            for i in range(1, F.w - 1): F.px(i, j, (m.belly, -.6 + .2 * j))
    r.box(bone, m.pelt, x, y, z, n, n, 2, {'front': ear, 'back': lambda F: (F.px(0, 0, None), F.px(F.w - 1, 0, None))})


def bear_head(r, m, hy, cw, ch, cd, mw, mh, md, ear, big, bone='head', jaw=True):
    """The bear's head: a cranium, a broad tan muzzle with a nose pad, amber eyes, round ears and a hinged jaw."""
    w2 = cw // 2

    def cran(F):
        w, h = F.w, F.h
        ey = h - 4 if big else h - 3
        for i in range(w): F.px(i, ey - 1, (m.furd, -.4))
        for i in (1, w - 3) if big else (1, w - 2):
            F.px(i, ey, m.eye)
            if big: F.px(i + 1, ey, m.eye)
        for i in range(w): F.px(i, ey + 1, (m.furd, -.5)) if i not in (w // 2 - 1, w // 2) else None
        for i in (0, w - 1): F.px(i, ey, (m.furd, -1.4))
        F.px(w // 2, 0, (m.furd, -.8)); F.px(w // 2, 1, (m.furd, -.8))
        if big:
            for i in (1, 2, w - 3, w - 2): F.px(i, ey + 1, m.eye)
        if big:
            F.px(w // 2 - 2, 1, (m.fur, 1)); F.px(w // 2 + 1, 1, (m.fur, 1))

    def muz(F):
        w, h = F.w, F.h
        F.rect(w // 2 - 1 - (w > 6), 0, 3 + (w > 6), 2 if big else 1, m.nose)
        F.px(w // 2 - 1, 0, (m.nose, 1.4))
        F.rect(0, h - 1, w, 1, (m.furd, -.6))
        F.px(w // 2, 2 if big else 1, (m.furd, -1.2))

    r.bone(bone, (0, hy, -1), 'chest')
    r.box(bone, m.fur, 0, hy - 1, -cd / 2 - 1, cw, ch, cd, {'front': cran, 'top': lambda F: [F.px(F.w // 2, j, (m.furd, -.4)) for j in range(F.h)]})
    r.box(bone, m.furl, 0, hy - 1, -cd - 1 - md / 2 + .5, mw, mh, md, {'front': muz, 'top': lambda F: [F.px(F.w // 2, j, (m.fur, -.3)) for j in range(F.h)]})
    r.box(bone, m.fur, 0, hy - 1 + mh, -cd - 1 - md / 2 + .5, mw + 1, 1, md - 1)
    for s in (-1, 1): r.box(bone, m.furd, s * (w2 + .5), hy - 1 + 1, -cd / 2 - 1, 1, ch - 2, cd - 1)
    jx = 'jaw'
    if jaw:
        r.bone(jx, (0, hy - 1, -cd - 1 + 1), bone)
        r.box(jx, m.furl, 0, hy - 3, -cd - 1 - md / 2 + .5 + .3, mw - 1, 2, md, {'top': lambda F: (F.rect(0, 0, F.w, F.h, (m.gum, 0)), [F.px(i, F.h - 1, m.tooth) for i in range(F.w)],
                                                                                            [F.px(0, j, m.tooth) for j in range(0, F.h, 2)], [F.px(F.w - 1, j, m.tooth) for j in range(0, F.h, 2)])})
        for s in (-1, 1): r.box(jx, m.tooth, s * (mw / 2 - .5), hy - 1.5, -cd - 1 - md + 1, 1, 2, 1)
    for s in (-1, 1): r.box(bone, m.tooth, s * (mw / 2 - .5), hy - 2.5 + (0 if jaw else 1), -cd - 1 - md + 1, 1, 2, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        bear_ear(r, m, 'ear' + k, s, s * (w2 - 1.2), hy - 1 + ch - 2, -cd / 2 - 1, ear, bone)


def bjorn1(r, m):
    """I, the berserker: a burly man in a bear-pelt cloak whose head is his hood, a braided beard, woad war-paint,
    bronze arm rings and clawed hands."""
    top, ch = 11, 11
    hy = top + 1 + ch
    r.bone('base', (0, 9.5, 4.5))
    legs2(r, 2.6, top, 5, m.trou, m.trou, w=5, d=5, foot=m.leatherd, parent='base')
    for s, k in ((-1, 'R'), (1, 'L')):
        r.box('shin' + k, m.furd, s * 2.6, 2, 0, 6, 3, 6)
        r.box('leg' + k, m.furd, s * 2.6, 5, -3, 4, 5, 1)
    r.bone('body', (0, top, 0), 'base')

    def belt(F):
        F.rect(4, 0, 2, 3, (m.gold, .6)); F.rect(4, 1, 2, 1, (m.leatherd, 0))
        for i in (0, 1, 8, 9): F.px(i, 1, (m.gold, 0))
    r.box('body', m.leather, 0, top - 1.5, 0, 10, 3, 6, {'front': belt})
    r.bone('chest', (0, top + 1, 0), 'body')

    def tunic(F):
        for j, (a, b) in enumerate(((3, 7), (4, 6), (4, 6))): F.rect(a, j, b - a, 1, (m.skin, 0))
        n = F.h - 2
        for j in range(1, n): F.px(max(1, min(F.w - 2, 8 - j)), j, (m.leather, .4)); F.px(max(1, min(F.w - 2, 9 - j)), j, (m.leather, -.4))
        F.rect(F.w // 2 - 1, 4, 2, 2, (m.gold, 1))
        for i in range(0, F.w, 2): F.px(i, F.h - 2, (m.gold, -.3))
    r.box('chest', m.woad, 0, top + 1, 0, 10, ch, 6, {'front': tunic})
    # the pelt: mantle, hanging forepaws with claws, a back cloak in two halves
    r.box('chest', m.furd, 0, hy - 3, 0, 16, 4, 8, {'top': lambda F: F.rect(0, 0, F.w, F.h, (m.fur, .3))})
    r.box('chest', m.furl, 0, hy + .5, 0, 11, 2, 7)
    for s in (-1, 1):
        r.box('chest', m.pelt, s * 4.2, hy - 9, -3.7, 3, 6, 2)
        for dx in (-1, 0, 1): r.box('chest', m.claw, s * 4.2 + dx, hy - 11, -4.2, 1, 2, 1)
    r.box('chest', m.gold, 0, hy - 5.5, -3.6, 2, 2, 1)
    r.box('chest', m.leatherd, 0, hy - 5, -3.5, 5, 1, 1)
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('cape' + k, (s * 3, hy - 1, 3.3), 'chest')
        gl = ['algiz', 'thurs'][s > 0]
        r.box('cape' + k, m.furd, s * 3, 4, 4.3, 6, hy - 1 - 4, 2, {'back': lambda F, gl=gl: (glyph(F, gl, 1, 4, (m.woad, 1)), F.rect(0, 0, F.w, 1, (m.furl, .4)))})
    # head
    face = ['ffffffff', 'ffffffff', 'sbbssbbs', 'sEEssEEs', 'WWsssdWW', 'sWsnnsWs', 'ssssssss', 'ssssssss']
    key = dict(f=m.fur, s=(m.skin, 0), b=(m.hair, -1.2), E=m.eye, W=(m.woad, .6), n=(m.skin, -.8), d=(m.skin, -.5))
    r.bone('head', (0, hy, 0), 'chest')
    r.box('head', m.skin, 0, hy, 0, 8, 8, 8, {'front': lambda F: pix(F, face, key)})
    r.box('head', m.fur, 0, hy + 7, 0, 9, 3, 9, {'top': lambda F: F.rect(0, 0, F.w, F.h, (m.furd, .2))})
    for s in (-1, 1): r.box('head', m.furd, s * 4.5, hy + 2, 0, 1, 5, 8)
    r.box('head', m.furd, 0, hy - 1, 4.8, 9, 10, 1)
    # the bear's head worn as a hood: a skull with round ears, a muzzle jutting over the brow, fangs
    r.box('head', m.fur, 0, hy + 10, -1, 8, 3, 7, {'front': lambda F: (F.px(1, 1, (m.nose, 0)), F.px(F.w - 2, 1, (m.nose, 0))), 'top': lambda F: F.rect(F.w // 2, 0, 1, F.h, (m.furd, -.5))})
    r.box('head', m.furl, 0, hy + 8, -7.5, 4, 3, 6, {'front': lambda F: (F.rect(1, 0, F.w - 2, 1, m.nose), F.rect(0, F.h - 1, F.w, 1, (m.furd, -.8)))})
    for s in (-1, 1): r.box('head', m.tooth, s * 1.5, hy + 6, -10, 1, 2, 1)
    for s, k in ((-1, 'R'), (1, 'L')): bear_ear(r, m, 'ear' + k, s, s * 3.2, hy + 11.5, -1.5, 3)
    # the braided beard and two braids with bronze beads
    def beard(F):
        w, h = F.w, F.h
        F.rect(0, 0, w, 1, (m.hairl, .3)); F.rect(w // 2 - 1, 1, 2, 1, (m.leatherd, -1))
        F.px(0, h - 1, None); F.px(w - 1, h - 1, None); F.px(0, h - 2, (m.hair, -1.2)); F.px(w - 1, h - 2, (m.hair, -1.2))
    r.box('head', m.hair, 0, hy - 2, -4.9, 8, 4, 2, {'front': beard})

    def braid(F):
        for j in range(F.h):
            for i in range(F.w): F.px(i, j, (m.hair, .6 if (i + j) % 2 else -.6))
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('braid' + k, (s * 1.6, hy - 2, -5.2), 'head')
        r.box('braid' + k, m.hair, s * 1.6, hy - 9, -5.2, 2, 7, 2, {'front': braid, 'back': braid, 'left': braid, 'right': braid})
        r.box('braid' + k, m.gold, s * 1.6, hy - 9.5, -5.2, 3, 1, 3)
    arms2(r, 7.5, hy, m.skin, m.skin, m.skin, 5, 6, 5, d=5, claws=(m.claw, 2), hand=2)
    for s, k in ((-1, 'R'), (1, 'L')):
        def arm(F, s=s):
            glyph(F, 'tiwaz', 1, 2, (m.woad, .8))
        r.box('arm' + k, m.skin, s * 7.5, hy - 5, 0, 5, 3, 5, {'front': arm, 'left': lambda F: None})
        r.box('arm' + k, m.gold, s * 7.5, hy - 4.5, 0, 6, 1, 6)
        r.box('fore' + k, m.leather, s * 7.5, hy - 10.5, 0, 6, 3, 6)
        r.box('fore' + k, m.gold, s * 7.5, hy - 7.5, 0, 6, 1, 6)
    B = r.base
    B.update({'chest': (6, 0, 0), 'head': (-6, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['arm' + k] = mirror(s, (-5, 0, 8)); B['fore' + k] = (-14, 0, 0); B['hand' + k] = (-6, 0, 0)
        B['cape' + k] = mirror(s, (8, 0, 5)); B['ear' + k] = mirror(s, (0, 0, 6))
    r.spring(['capeL', 'capeR'], 1.7, .3, (1, 0, 1), 35)
    r.spring(['braidL', 'braidR'], 2.2, .25, (1, 0, 1), 30)
    r.spring(['earL', 'earR'], 3.4, .28, (1, 0, 1), 22)
    biped_anims(r, dict(cape=['capeL', 'capeR'], hair=['braidL', 'braidR'], heavy=1.25, breath=1.5, look=5, armswing=.8, walk_len=1.1, idle_len=2.8))


def bear_were(r, m, stage):
    """II the hunched half-bear and III the towering war-bear: plantigrade legs, a huge shoulder hump, a bear head,
    long clawed arms. II wears a woad rune sash and bronze arm rings; III is armoured in bronze and scarred with glowing runes."""
    big = stage == 3
    D = dict(top=17, l1=8, lw=6, pw=12, ph=4, pd=8, cw=15, ch=15, cd=9, ax=10.5, aw=6, a1=11, a2=10, hand=3, claw=3, hump=(13, 5, 8), head=(10, 9, 9), muz=(6, 5, 6), ear=3, hunch=19, mane=(12, 5, 8))
    if big: D.update(top=23, l1=11, lw=7, pw=14, ph=5, pd=10, cw=19, ch=17, cd=11, ax=13.5, aw=8, a1=13, a2=12, hand=4, claw=4, hump=(15, 6, 10), head=(12, 10, 10), muz=(7, 5, 7), ear=4, hunch=20, mane=(14, 7, 10))
    top, cw, ch, cd = D['top'], D['cw'], D['ch'], D['cd']
    lw = D['lw']
    r.bone('base', (0, 9.5, 4.5))
    x = lw / 2 + .8
    for s, k in ((-1, 'R'), (1, 'L')):
        r.bone('leg' + k, (s * x, top, 0), 'base')
        r.box('leg' + k, m.fur, s * x, top - D['l1'], 0, lw, D['l1'], D['pd'] - 1)
        r.bone('shin' + k, (s * x, top - D['l1'] + .5, 0), 'leg' + k)
        r.box('shin' + k, m.pelt, s * x, 2, 0, lw - 1, top - D['l1'] - 2, D['pd'] - 2)
        r.bone('foot' + k, (s * x, 2.5, 0), 'shin' + k)
        r.box('foot' + k, m.pelt, s * x, 0, -2, lw, 2, D['pd'] + 1)
        nc = 4 if big else 3
        for q in range(nc): r.box('foot' + k, m.claw, s * x + (q - (nc - 1) / 2) * (lw / nc + .3), 0, -D['pd'] / 2 - 3.5, 1, 1, 2)
    r.bone('body', (0, top, 0), 'base')
    r.box('body', m.fur, 0, top - 1.5, 0, D['pw'], D['ph'], D['pd'])
    r.bone('tail', (0, top, D['pd'] / 2), 'body')
    r.box('tail', m.fur, 0, top - 1, D['pd'] / 2 + 1.5, 3, 3, 3)
    r.bone('chest', (0, top + 2, 0), 'body')

    def belly(F):
        c = F.w // 2
        for j in range(1, F.h):
            k = max(2, 5 - j // 4)
            for i in range(c - k, c + k): F.px(i, j, (m.belly, -.3 * (j > F.h - 4)))
        if stage == 2:
            n = F.h
            for j in range(0, n):
                i0 = 1 + round(j * (F.w - 6) / max(1, n - 1))
                for t in range(3): F.px(i0 + t, j, (m.woad, .5 - .6 * (t == 2)))
            for j in range(2, n - 2, 4): F.px(1 + round(j * (F.w - 6) / max(1, n - 1)) + 1, j, (m.gold, .8))
    sides = {}
    if big:
        def flank(F, g):
            glyph(F, g, 2, 3, BLUE, 2)
            for j in range(F.h - 5, F.h): F.px(F.w - 2 - (j - F.h + 5) // 2, j, BLUE)
            for j in range(0, 6): F.px(1 + j // 2, 11 + j, BLUE)
        def back(F):
            glyph(F, 'algiz', F.w // 2 - 3, 2, BLUE, 2)
            for t in range(7): F.px(2 + t, F.h - 4 + (t % 2), BLUE)
        sides = {'left': lambda F: flank(F, 'algiz'), 'right': lambda F: flank(F, 'thurs'), 'back': back}
        belly0 = belly
        belly = lambda F: (belly0(F), [F.px(2 + q, 2 + q % 2 * 0, BLUE) for q in range(0)])
    r.box('chest', m.fur, 0, top + 2, 0, cw, ch, cd, dict({'front': belly}, **sides))
    hy = top + 2 + ch
    hb = D['hump']
    r.box('chest', m.furd, 0, hy - 1, 1.5, *hb, deco={'top': lambda F: [F.px(i, j, (m.fur, .6)) for i in range(0, F.w, 3) for j in range(F.h)]})
    mw_, mh_, md_ = D['mane']
    r.box('chest', m.furd, 0, hy - 4, -2, mw_, mh_, md_)
    hw, hh, hd = D['head']
    bear_head(r, m, hy - 2, hw, hh, hd, *D['muz'], D['ear'], big)
    arms2(r, D['ax'], hy - 1, m.fur, m.pelt, m.pelt, D['aw'], D['a1'], D['a2'], d=D['aw'], claws=(m.claw, D['claw']), hand=D['hand'])
    aw = D['aw']
    for s, k in ((-1, 'R'), (1, 'L')):
        ax = s * D['ax']
        r.box('arm' + k, m.gold, ax, hy - 1 - D['a1'] + 3, 0, aw + 1, 1, aw + 1)
        r.box('fore' + k, m.leatherd, ax, hy - 1 - D['a1'] - D['a2'] + 1, 0, aw + 1, 2, aw + 1)
    belt = Mat('bbelt', '4a3524', 'leather')
    r.box('body', belt, 0, top + 1.5, 0, D['pw'] + 1, 2, D['pd'] + 1, {'front': lambda F: (F.rect(F.w // 2 - 1, 0, 2, 2, (m.gold, 1)))})
    if stage == 2:
        for s, k in ((-1, 'R'), (1, 'L')):
            r.bone('sash' + k, (s * 3, top + 1.5, -D['pd'] / 2), 'body')
            r.box('sash' + k, m.woad, s * 3, top - 5, -D['pd'] / 2 - .5, 3, 6, 1)
        r.spring(['sashL', 'sashR'], 1.9, .3, (1, 0, 1), 30)
        r.box('chest', m.gold, 3, top + 2 + ch - 4, -cd / 2 - .5, 2, 2, 1)
    else:
        # bronze plates strapped on: pauldrons, breastplate, spine ridge, bracers, tassets
        for s, k in ((-1, 'R'), (1, 'L')):
            ax = s * D['ax']
            for q, (w, h, yo) in enumerate(((aw + 3, 2, -2.5), (aw + 1, 1, -.5))):
                r.box('chest', m.plate, ax * .92, hy - 1 + yo, 0, w, h, w)
            r.box('fore' + k, m.plate, ax, hy - 1 - D['a1'] - D['a2'] + 3, 0, aw + 2, 5, aw + 2, {'front': lambda F: glyph(F, 'ingwaz', 2, 1, BLUE)})
            r.box('arm' + k, m.pelt, ax, hy - 1 - D['a1'] + 1, 0, aw + 1, 4, aw + 1, {'front': lambda F: glyph(F, 'fehu', 2, 0, BLUE), 'back': lambda F: glyph(F, 'uruz', 2, 0, BLUE), 'left': lambda F: [F.px(1 + j // 2, j, BLUE) for j in range(F.h)], 'right': lambda F: [F.px(F.w - 2 - j // 2, j, BLUE) for j in range(F.h)]})
        r.box('chest', m.plate, 0, top + 2 + 2, -cd / 2 - .5, 10, 7, 1, {'front': lambda F: (glyph(F, 'othala', F.w // 2 - 1, 2, BLUE), [F.px(i, j, (m.plate, 1.6)) for i, j in ((0, 0), (F.w - 1, 0), (0, F.h - 1), (F.w - 1, F.h - 1))])})
        r.box('chest', m.leatherd, 0, top + 2 + 11, 0, cw + 1, 1, cd + 1)
        r.box('chest', m.leatherd, 0, top + 2 + 1, 0, cw + 1, 1, cd + 1)
        for q in range(3): r.box('chest', m.plate, 0, hy + 3, 1 + q * 3 - 1, 5 - q, 1, 3)
        r.box('body', m.plate, 0, top - 2.5, -D['pd'] / 2 - .5, 6, 4, 1)
        # the brow band and a rune on the forehead
        r.box('head', m.plate, 0, hy - 2 + hh - 4, -hd / 2 - 1, hw + 1, 1, hd + 1, {'front': lambda F: glyph(F, 'tiwaz', F.w // 2 - 1, 0, BLUE) if F.h >= 5 else None})
    B = r.base
    hunch = D['hunch']
    B.update({'chest': (hunch, 0, 0), 'head': (-hunch * .75, 0, 0), 'tail': (-26, 0, 0), 'jaw': (8, 0, 0), 'body': (2, 0, 0)})
    for s, k in ((-1, 'R'), (1, 'L')):
        B['leg' + k] = (-10, 0, 0); B['shin' + k] = (20, 0, 0); B['foot' + k] = (-10, 0, 0)
        B['arm' + k] = mirror(s, (-8, 0, 10)); B['fore' + k] = (-18, 0, 0); B['hand' + k] = (-10, 0, 0); B['ear' + k] = mirror(s, (-6, 0, 8))
    r.spring(['earL', 'earR', 'jaw'], 3.4, .28, (1, 0, 1), 22)
    r.spring(['handL', 'handR'], 2.6, .35, (1, 0, 1), 20)
    biped_anims(r, dict(tail=['tail'], heavy=1.25 if big else 1.15, breath=2.2 if big else 1.8, look=6, armswing=.5, walk_len=1.2 if big else 1.1, idle_len=3.0,
                        extra=lambda t, cl: {'jaw': (pos(t, 10, 2, .1), 0, 0)} if cl == 'idle' else {}))


def bjorn(stage):
    r = FRig(f'form_bjorn_{stage}', 5300 + 10 * stage + ALL.index('bjorn'))
    m = bear_mats()
    if stage == 1: bjorn1(r, m)
    else: bear_were(r, m, stage)
    return r


# ================================================================ export, review and gallery


def export(names):
    """blockbench/export.py, restricted to the form rigs (identical output)."""
    for name in names:
        d = json.loads((BB / (name + '.bbmodel')).read_text(encoding='utf8'))
        t = d['textures'][0]
        p = ASSETS / 'textures/entity' / f'{name}.png'
        p.write_bytes(base64.b64decode(t['source'].split(',')[1]))
        cubes = {c['uuid']: c for c in d['elements']}
        groups = {c['uuid']: c for c in d.get('groups', [])}
        parts, clips = [], []

        def add(node, parent, origin):
            g = groups.get(node['uuid'], node); x, y, z = g['origin']; boxes = []
            parts.append(dict(name=g['name'], parent=parent, pivot=[origin[0] - x, origin[1] - y, z - origin[2]], boxes=boxes))
            for child in node['children']:
                if isinstance(child, dict): add(child, g['name'], [x, y, z]); continue
                c = cubes[child]; a, b, e = c['from']; X, Y, Z = c['to']
                boxes.append([*c['uv_offset'], x - X, y - Y, e - z, X - a, Y - b, Z - e])
        for g in d['outliner']: add(g, 'root', [0, 24, 0])
        for a in d['animations']:
            for k, track in a['animators'].items():
                keys = sorted([[v['time']] + [float(v['data_points'][0][axis]) for axis in 'xyz'] for v in track['keyframes'] if v['channel'] == 'rotation'])
                if keys: clips.append(dict(bone=track['name'], clip=a['name'], duration=a['length'], keys=keys))
        (ASSETS / 'rigs' / f'{name}.json').write_text(json.dumps(dict(parts=parts, tracks=clips)))


def load(name):
    rig = json.loads((ASSETS / 'rigs' / (name + '.json')).read_text())
    tex = Image.open(ASSETS / 'textures/entity' / (name + '.png')).convert('RGBA')
    gp = ASSETS / 'textures/entity' / (name + '_glow.png')
    return rig, tex, (Image.open(gp).convert('RGBA') if gp.exists() else None)


def dur(rig, clip):
    return next((t['duration'] for t in rig['tracks'] if t['clip'] == clip), 1.)


def pose(rig, clip=None, u=0.):
    """Bone rotations as PactModel plays them: idle (and walk) or a replacing fly/swim loop, plus a one-shot."""
    rot = {}
    loopc = clip if clip in ('fly', 'swim') else 'idle'
    secs = u * dur(rig, clip) if clip else u * dur(rig, 'idle')
    for t in rig['tracks']:
        c = t['clip']
        if c == loopc: uu = (secs / t['duration']) % 1
        elif c == clip: uu = min(.999, u)
        else: continue
        time, keys = uu * t['duration'], t['keys']
        for i in range(1, len(keys)):
            a, b = keys[i - 1], keys[i]
            if time > b[0]: continue
            k = (time - a[0]) / max(1e-4, b[0] - a[0])
            v = rot.setdefault(t['bone'], [0, 0, 0])
            for ax in range(3): v[ax] += a[1 + ax] + (b[1 + ax] - a[1 + ax]) * k
            break
    return rot


def render(rig, tex, rot, yaw=-32., pitch=12., S=4, glow=None, night=1., k=1., size=(100, 80), ground=70):
    """bosses.render with a model scale (about the feet, as PactModel scales) and a larger canvas."""
    import numpy as np
    T = np.asarray(tex)
    G = np.asarray(glow).astype(float) if glow is not None else None

    def R(x, y, z):
        x, y, z = map(math.radians, (x, y, z))
        cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
        return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
                @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))
    V = R(pitch, 0, 0) @ R(0, yaw, 0)
    world = {'root': (np.eye(3), np.zeros(3))}
    faces = []
    Ld = np.array([-.45, -1., -.6]); Ld /= np.linalg.norm(Ld)
    feet = np.array([0, 24., 0])
    for p in rig['parts']:
        PR, PT = world[p['parent']]
        M = PR @ R(*rot.get(p['name'], (0, 0, 0)))
        Tt = PT + PR @ np.array(p['pivot'], float)
        world[p['name']] = (M, Tt)
        for (u, v, x, y, z, w, h, d) in p['boxes']:
            X0, Y0, Z0, X1, Y1, Z1 = x, y, z, x + w, y + h, z + d
            w, h, d = int(w), int(h), int(d)
            spec = [((X0, Y0, Z0), (X1, Y0, Z0), (X0, Y1, Z0), (u + d, v + d, w, h), (0, 0, -1)),
                    ((X1, Y0, Z1), (X0, Y0, Z1), (X1, Y1, Z1), (u + 2 * d + w, v + d, w, h), (0, 0, 1)),
                    ((X0, Y0, Z1), (X0, Y0, Z0), (X0, Y1, Z1), (u, v + d, d, h), (-1, 0, 0)),
                    ((X1, Y0, Z0), (X1, Y0, Z1), (X1, Y1, Z0), (u + d + w, v + d, d, h), (1, 0, 0)),
                    ((X0, Y0, Z1), (X1, Y0, Z1), (X0, Y0, Z0), (u + d, v, w, d), (0, -1, 0)),
                    ((X0, Y1, Z1), (X1, Y1, Z1), (X0, Y1, Z0), (u + d + w, v, w, d), (0, 1, 0))]
            for P0, P1, P2, rect, n in spec:
                pts = [V @ (feet + k * (Tt + M @ np.array(q, float) - feet)) for q in (P0, P1, P2)]
                nw = M @ np.array(n, float)
                if (V @ nw)[2] >= -1e-6: continue
                b = min(1., .5 + .55 * max(0., float(nw @ Ld)) + .12 * max(0., -float(nw[1])))
                faces.append((pts, rect, b))
    Wd, Hd = size[0] * S, size[1] * S
    ox, oy = Wd / 2, ground * S - 24 * S * math.cos(math.radians(pitch))
    img = np.zeros((Hd, Wd, 4), np.uint8)
    zb = np.full((Hd, Wd), np.inf)
    for pts, (tu, tv, tw, th), b in faces:
        p0, p1, p2 = [np.array([q[0] * S + ox, q[1] * S + oy, q[2]]) for q in pts]
        e1, e2 = p1 - p0, p2 - p0
        det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-9: continue
        cs = [p0, p1, p2, p1 + e2]
        x0 = max(0, int(math.floor(min(c[0] for c in cs)))); x1 = min(Wd, int(math.ceil(max(c[0] for c in cs))))
        y0 = max(0, int(math.floor(min(c[1] for c in cs)))); y1 = min(Hd, int(math.ceil(max(c[1] for c in cs))))
        if x0 >= x1 or y0 >= y1: continue
        ys, xs = np.mgrid[y0:y1, x0:x1]
        dx, dy = xs + .5 - p0[0], ys + .5 - p0[1]
        a = (dx * e2[1] - dy * e2[0]) / det
        c = (e1[0] * dy - e1[1] * dx) / det
        m = (a >= 0) & (a < 1) & (c >= 0) & (c < 1)
        if not m.any(): continue
        tx = np.clip((tu + np.floor(a * tw)).astype(int), 0, 255)
        ty = np.clip((tv + np.floor(c * th)).astype(int), 0, 255)
        col = T[ty, tx]
        m &= col[..., 3] > 25
        dep = p0[2] + a * e1[2] + c * e2[2]
        m &= dep < zb[y0:y1, x0:x1]
        zb[y0:y1, x0:x1][m] = dep[m]
        sh = col[..., :3] * b * night
        if G is not None:
            g = G[ty, tx]
            sh = sh + g[..., :3] * (g[..., 3:4] / 255) * .85
        sh = np.clip(sh, 0, 255).astype(np.uint8)
        img[y0:y1, x0:x1][m] = np.concatenate([sh, np.full(sh.shape[:2] + (1,), 255, np.uint8)], -1)[m]
    return Image.fromarray(img, 'RGBA')


# A vanilla player for scale: head 8, body 12, arms and legs 12, rendered at the vanilla 0.9375 / 0.91.
STEVE = dict(parts=[dict(name='s', parent='root', pivot=[0, 0, 0], boxes=[[0, 0, -4, -8, -4, 8, 8, 8], [0, 0, -4, 0, -2, 8, 12, 4],
                                                                         [0, 0, -8, 0, -2, 4, 12, 4], [0, 0, 4, 0, -2, 4, 12, 4],
                                                                         [0, 0, -4, 12, -2, 4, 12, 4], [0, 0, 0, 12, -2, 4, 12, 4]])])
STEVE_TEX = Image.new('RGBA', (256, 256), (92, 96, 110, 255))


def label(img, text, sub=None, bg=(26, 20, 32, 255)):
    out = Image.new('RGBA', (img.width, img.height + 16), bg)
    out.alpha_composite(img, (0, 0))
    d = ImageDraw.Draw(out)
    d.text((4, img.height + 1), text, fill=(226, 214, 190, 255), font=ImageFont.load_default(size=12))
    return out


def framed(imgs, gap=4, bg=(26, 20, 32, 255)):
    """Side by side, bottoms aligned (renders share one ground line), cropped to their horizontal extent."""
    crops = []
    for im in imgs:
        bb = im.getbbox() or (0, 0, 8, 8)
        crops.append(im.crop((max(0, bb[0] - 2), 0, min(im.width, bb[2] + 2), im.height)))
    top = min((c.getbbox() or (0, 0, 0, 0))[1] for c in crops)
    crops = [c.crop((0, max(0, top - 4), c.width, c.height)) for c in crops]
    out = Image.new('RGBA', (sum(c.width for c in crops) + gap * (len(crops) + 1), max(c.height for c in crops)), bg)
    x = gap
    for c in crops:
        out.alpha_composite(c, (x, 0)); x += c.width + gap
    return out


def grid(rows, gap=6, bg=(16, 12, 20, 255)):
    Wd = max(sum(t.width for t in r) + gap * (len(r) + 1) for r in rows)
    Hd = sum(max(t.height for t in r) for r in rows) + gap * (len(rows) + 1)
    out = Image.new('RGBA', (Wd, Hd), bg)
    y = gap
    for r in rows:
        x = gap
        rh = max(t.height for t in r)
        for t in r:
            out.alpha_composite(t, (x, y + rh - t.height)); x += t.width + gap
        y += rh + gap
    return out


def bgfill(img, S):
    out = BS.backdrop(img.width, img.height, S)
    out.alpha_composite(img)
    return out


def stage_of(name): return int(name[-1])


def line_of(name): return name[5:-2]


def review(out, names):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name in names:
        rig, tex, glow = load(name)
        k = SCALE[stage_of(name)][fam(line_of(name))]
        S = 4
        views = [render(rig, tex, pose(rig), y, p, S) for y, p in ((0, 8), (-35, 14), (90, 5), (180, 10))]
        views.append(render(rig, tex, pose(rig), -35, 14, S, glow=glow, night=.3))
        small = framed([render(STEVE, STEVE_TEX, {}, -35, 14, 2, k=.9375 / .91), render(rig, tex, pose(rig), -35, 14, 2, k=k, glow=glow)])
        rows = [[label(bgfill(v, S), t) for v, t in zip(views, ['front', '3/4', 'side', 'back', 'night'])] + [label(small, 'true size')]]
        for c in CLIPS:
            n = 8
            fr = []
            for q in range(n):
                u = q / n if c in ('idle', 'walk', 'fly', 'swim') else q / (n - 1)
                rot = pose(rig, None if c == 'idle' else c, u)
                if c == 'walk':
                    rot = pose(rig, None, 0)
                    w = pose_walk(rig, u)
                    for b, v in w.items(): rot[b] = [rot.get(b, [0, 0, 0])[a] + v[a] for a in range(3)]
                fr.append(render(rig, tex, rot, -35 if c != 'swim' else -70, 14, 3))
            rows.append([label(bgfill(framed(fr), 3), c)])
        grid(rows).convert('RGB').save(out / (name + '.png'))
        tex.resize((512, 512), Image.NEAREST).save(out / (name + '_tex.png'))
        print('rendered', name)


def pose_walk(rig, u):
    rot = {}
    for t in rig['tracks']:
        if t['clip'] != 'walk': continue
        time, keys = u * t['duration'], t['keys']
        for i in range(1, len(keys)):
            a, b = keys[i - 1], keys[i]
            if time > b[0]: continue
            kk = (time - a[0]) / max(1e-4, b[0] - a[0])
            rot[t['bone']] = [a[1 + ax] + (b[1 + ax] - a[1 + ax]) * kk for ax in range(3)]
            break
    return rot


def pose_at(rig, clip, u):
    """The pose PactModel shows for a clip at fraction u: walk runs over idle at full speed."""
    if clip == 'walk':
        rot = pose(rig, None, u * dur(rig, 'walk') / dur(rig, 'idle'))
        for b, v in pose_walk(rig, u).items(): rot[b] = [rot.get(b, [0, 0, 0])[a] + v[a] for a in range(3)]
        return rot
    return pose(rig, None if clip == 'idle' else clip, u)


NAMES = dict(vesper='House Vesper', strigoi='Strigoi Brood', lilin='Lilin Coven', draugr='Draugr Host', frost='Frostfang', moonhowl='Moonhowl Pack',
             bloodmaw='Bloodmaw Ravagers', thornhide='Thornhide Circle', dawn='Dawn Order', gunwarden='Gunwardens', arcanum='Arcanum', nightblade='Nightblades', bjorn='Bjornheim Hold')
PEAKS = dict(idle=.3, walk=.25, strike=.56, mine=.58, fly=.15, swim=.3, awaken=.58)


def gallery(out=None):
    out = Path(out) if out else ROOT / 'docs/gallery'
    out.mkdir(parents=True, exist_ok=True)
    S = 3
    font = ImageFont.load_default(size=13)
    steve = render(STEVE, STEVE_TEX, {}, -32, 12, S, k=.9375 / .91, size=(130, 66), ground=60)
    rows = []
    for line in ALL:
        ims = [steve]
        for st in (1, 2, 3):
            rig, tex, glow = load(f'form_{line}_{st}')
            ims.append(render(rig, tex, pose(rig, None, .3), -32, 12, S, glow=glow, night=.75, k=SCALE[st][fam(line)], size=(130, 66), ground=60))
        band = bgfill(framed(ims, gap=10), S)
        lab = Image.new('RGBA', (150, band.height), (26, 20, 32, 255))
        d = ImageDraw.Draw(lab)
        d.text((8, band.height // 2 - 16), NAMES[line], fill=(236, 222, 196, 255), font=font)
        d.text((8, band.height // 2 + 2), 'I  >  II  >  III', fill=(150, 140, 160, 255), font=font)
        row = Image.new('RGBA', (lab.width + band.width, band.height))
        row.alpha_composite(lab, (0, 0)); row.alpha_composite(band, (lab.width, 0))
        rows.append([row])
    grid(rows, 4).convert('RGB').save(out / 'forms-0.3.png')
    rows = []
    for name in ('vesper_1', 'vesper_3', 'lilin_3', 'moonhowl_1', 'bloodmaw_3', 'thornhide_3', 'bjorn_1', 'bjorn_2', 'bjorn_3', 'dawn_3', 'gunwarden_3', 'arcanum_3', 'nightblade_3'):
        rig, tex, glow = load('form_' + name)
        st = stage_of('form_' + name)
        tiles = []
        for c in CLIPS:
            im = render(rig, tex, pose_at(rig, c, PEAKS[c]), -38 if c != 'swim' else -70, 14, S, glow=glow, night=.8, size=(110, 72), ground=62)
            tiles.append(label(bgfill(framed([im]), S), c))
        head = Image.new('RGBA', (120, tiles[0].height), (26, 20, 32, 255))
        ImageDraw.Draw(head).text((6, 8), NAMES[line_of('form_' + name)] + '\nstage ' + 'I' * st, fill=(236, 222, 196, 255), font=font)
        rows.append([head] + tiles)
    grid(rows, 4).convert('RGB').save(out / 'forms-clips-0.3.png')
    print('gallery written')


BUILDERS = {}
V2 = VAMP


def builder(line, stage):
    if fam(line) == 'v' and stage == 1: return lambda: bat(line)
    if fam(line) == 'v' and stage == 2 and line in V2: return lambda: vamp2(line)
    if fam(line) == 'v' and stage == 3: return lambda: vamp3(line)
    if fam(line) == 'w' and (stage == 1 or (stage == 3 and line == 'moonhowl')): return lambda: wolf(line, stage)
    if fam(line) == 'w': return lambda: were(line, stage)
    if line == 'arcanum': return lambda: arcanum(stage)
    if line == 'nightblade': return lambda: nightblade(stage)
    if line == 'bjorn': return lambda: bjorn(stage)
    if fam(line) == 'h': return lambda: hunter(line, stage)
    return BUILDERS.get((line, stage)) or BUILDERS.get((fam(line), stage))


def names_all(): return [f'form_{l}_{s}' for l in ALL for s in (1, 2, 3)]


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--render' in args:
        k = args.index('--render')
        review(args[k + 1], [('form_' + a if not a.startswith('form_') else a) for a in args[k + 2:]] or names_all())
    elif '--look' in args:
        # --look OUT name clip:u[,clip:u...] [yaw pitch S]: one enlarged view per pose, side by side
        k = args.index('--look')
        out, name, spec = args[k + 1], args[k + 2], args[k + 3]
        yaw, pitch, S = (float(args[k + 4]), float(args[k + 5]), int(args[k + 6])) if len(args) > k + 6 else (-32, 12, 6)
        rig, tex, glow = load('form_' + name)
        ims = []
        for cu in spec.split(','):
            c, u = cu.split(':')
            ims.append(render(rig, tex, pose(rig, None if c == 'idle' else c, float(u)), yaw, pitch, S, glow=glow))
        bgfill(framed(ims), S).convert('RGB').save(out)
    elif '--gallery' in args:
        k = args.index('--gallery')
        gallery(args[k + 1] if len(args) > k + 1 else None)
    else:
        done = []
        for n in names_all():
            line, st = line_of(n), stage_of(n)
            if [a for a in args if a != '--thaw'] and not any(n.endswith(a) or n == a for a in args): continue
            # The user approved every werewolf form as it is (0.3 review): they are frozen, rebuilt only when
            # missing or when asked for by name with --thaw, so shared helper changes never touch them.
            if fam(line) == 'w' and (BB / (n + '.bbmodel')).exists() and '--thaw' not in args: continue
            b = builder(line, st)
            if b is None: continue
            rig = b()
            for c in CLIPS: assert any(a['name'] == c for a in rig.anims), (n, c)
            rig.save()
            done.append(n)
        export(done)
