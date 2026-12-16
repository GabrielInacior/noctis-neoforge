"""Art props of the wild bloodlines: Bloodmaw Ravagers (raw red flesh, bone, soot), Thornhide Circle (leaf, bark, amber, petal)
and Bjornheim Hold (oak, iron, rune-blue, ice, fur). 21 rigs, registered with art_fx_lib.prop(); built by tools/art_fx.py.
Everything is deterministic (hsh / blot, no random)."""
import math

import numpy as np

from art_fx_lib import (FACE_LV, Mat, Mk, Spr, blot, blur, chain, clampi, combo, dist_in, erode, fixed, hsh, ramp, prop, spin, sway)


# ------------------------------------------------------------------------------------------------------------------ helpers
def shade(mask, rp, **kw):
    s = Spr(mask.shape[1], mask.shape[0])
    s.layer(mask, rp, **kw)
    return s


def reuse(r, bone, u, v, x, up, z, w, h, d):
    """Another instance of an already allocated cuboid texture (same size)."""
    r.add(bone, u, v, x, up, z, w, h, d)


def ribbon(pts, widths, rag=0., seed=0):
    """A polygon around a centre line (list of (x, y)) with a width per point; rag nicks the edges deterministically."""
    left, right = [], []
    n = len(pts)
    for i, ((x, y), w) in enumerate(zip(pts, widths)):
        x0, y0 = pts[max(0, i - 1)]
        x1, y1 = pts[min(n - 1, i + 1)]
        dx, dy = x1 - x0, y1 - y0
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        a = w / 2 * (1 + rag * (hsh(i, 1, seed) - .5) * 2)
        b = w / 2 * (1 + rag * (hsh(i, 2, seed) - .5) * 2)
        left.append((x + nx * a, y + ny * a))
        right.append((x - nx * b, y - ny * b))
    return left + right[::-1]


def bez(p0, p1, p2, n=14):
    out = []
    for k in range(n):
        t = k / (n - 1)
        out.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    return out


def clear_faces(r, u, v, w, h, d, which=('top', 'bottom')):
    faces = {'top': (u + d, v, w, d), 'bottom': (u + d + w, v, w, d)}
    for name in which:
        x, y, fw, fh = faces[name]
        r.t.img[y:y + fh, x:x + fw] = 0
        r.t.glow[y:y + fh, x:x + fw] = 0


def lay(r, name, parent, at, rot=(0, 0, 0)):
    b = r.bone(name, parent, at)
    r.motion(b, base=rot)
    return b


def ground_disc(spr_fn, d):
    return spr_fn


# ================================================================================================================ BLOODMAW
RAW = ramp('1c0608', '4a0e12', '8a1c1c', 'c43224', 'ee5a3a', 'ffb48a')
BONE = ramp('2a2218', '5c4e3c', '968466', 'c8b890', 'e8dcb8', 'fbf4dc')
SOOT = ramp('0a0808', '1c1818', '342c2c', '52484a', '7a6e6c', 'a09494')
IRON = ramp('0e0e10', '24242a', '44444e', '6e6e7a', '9a9aa8', 'c8c8d4')
EMBER = (255, 138, 40)
BLOOD = ramp('1a0406', '420a10', '7a1218', 'a81c22', 'd42a2e')
ROCK = ramp('1e1a18', '3c342e', '5e5248', '86796a', 'aa9c88')


@prop('bloodmaw', 'claw', 'sweep')
def claw(r):
    """Three heavy ragged claw rakes fanned like an arch: a thick shoulder, a long taper, nicked edges, a hot core."""
    W, H = 50, 33
    r.bone('fx', 'root', (0, 0, 0))
    spr = Spr(W, H)
    specs = [((9, 3), (0, 13), (5, 31), 10.5, 3), ((25, 0), (27, 12), (24, 32), 12, 5), ((41, 3), (50, 13), (45, 31), 10.5, 7)]
    for (p0, p1, p2, wmax, seed) in specs:
        pts = bez(p0, p1, p2, 24)
        ws = []
        for i in range(len(pts)):
            t = i / (len(pts) - 1)
            ws.append(wmax * min(1, .5 + t * 3.6) * (1 - t) ** .66)
        poly = ribbon(pts, ws, rag=.34, seed=seed)
        m = Mk(W, H, 8).poly(poly).mask()
        spr.layer(m, RAW, R=3, bias=.9, lo=.3, hi=.95, ol=SOOT[1], vgrad=.5)
        core = Mk(W, H).line(pts[3:-5], 1.6).mask() & m
        spr.paint(list(zip(*np.nonzero(core)[::-1])), RAW[5], 1.)
        mid = Mk(W, H).line(pts[3:-5], 3.4).mask() & m & ~core
        spr.paint(list(zip(*np.nonzero(mid)[::-1])), EMBER, .8)
        hl = Mk(W, H).line([(x - 3.2, y) for x, y in pts[2:-7]], .9).mask() & m & ~core & ~mid
        spr.paint(list(zip(*np.nonzero(hl)[::-1])), RAW[4], .3)
    r.slab('fx', spr, 0, 0, 0, n=3, inset=1)
    drop = Mat(RAW, mid=3, face={f: 0 for f in FACE_LV}, glow=.7, bevel=False)
    for (x, up, z, s) in [(-19, 2, -2, 2), (-3, -1, 2, 1), (21, 5, -2, 2), (11, 1, 3, 1)]:
        b = r.bone(f'drop{x}', 'fx', (x, up, z))
        r.motion(b, 2.6, sway(25, 2, (x % 7) * .1))
        r.box(b, x - s / 2, up, z - s / 2, s, s + 1, s, drop)
    return r


@prop('bloodmaw', 'blood_fang', 'stand')
def blood_fang(r):
    """One enormous gore-soaked fang bursting from a ring of torn ground: a broad fluted bone tusk, soaked red at the root in
    clean bands with drips, rope-thick sinew and slabs of broken earth thrown up around it."""
    r.bone('fx', 'root', (0, 0, 0))
    earth = Mat(ROCK, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 4) * .6, face={**FACE_LV, 'top': .8})
    for (x, z, w, d, h) in [(-14, -11, 28, 22, 2), (-11, -8, 20, 16, 3)]:
        r.box('fx', x, 0, z, w, h, d, earth)
    for k, (a, rad, w, h) in enumerate([(20, 13, 7, 9), (75, 14, 8, 6), (140, 13, 7, 10), (205, 14, 8, 7), (265, 13, 7, 11), (325, 14, 7, 6)]):
        x, z = math.sin(math.radians(a)) * rad, -math.cos(math.radians(a)) * rad
        b = r.bone(f'slab{k}', 'fx', (x, 2, z))
        r.motion(b, base=(-24, a, 0))
        r.box(b, x - w / 2, 2, z - 2, w, h, 4, earth)
    n = 12

    def fang_mat(k):
        def detail(f, i, j, W, H):
            c = (W - 1) / 2.
            d = 0.
            if f in ('front', 'back'): d += ((c - i) / max(1., c)) * (.9 if f == 'front' else -.6)
            elif f == 'left': d += .5
            elif f == 'right': d -= .5
            if W >= 6 and f in ('front', 'back') and int(abs(i - c) * 2 + .5) % 4 == 3: d -= .7
            tone = 2 + d
            if k <= 2:      # soaked: clean blood bands, shaded like the bone above it
                return BLOOD[max(0, min(4, int(round(tone + (1 if k == 2 else 0)))))], 0.
            if k == 3:      # drips running down from the bone into the blood
                if (i + j // 2) % 3 != 0 or j > H - 2: return BLOOD[max(1, min(4, int(round(tone))))], 0.
            return d
        return Mat(BONE, mid=3, detail=detail, vgrad=0, bevel=False, face={f: 0 for f in FACE_LV} | {'top': .8, 'bottom': -1})
    segs = [(max(1, round(12 * (1 - t / n) ** .8 + .4)), 3) for t in range(n)]
    segs[-1] = (1, 3)
    chain(r, 'fx', 'main', (1, 3, 0), 0, segs, [-6 + 1.8 * k for k in range(n)], fang_mat, plane='z', anim=lambda k, m: (6.0, sway(.9 + k * .15, 2, 0)))
    chain(r, 'fx', 'small', (-10, 3, 5), 150, [(max(1, 7 - t), 3) for t in range(6)], [-8 + 4 * k for k in range(6)], fang_mat, plane='z', anim=lambda k, m: (5.0, sway(1, 2, .3)))
    sin = Mat(RAW, mid=2, detail=lambda f, i, j, W, H: (1 if f in ('front', 'left') else 0) + (-.6 if j % 4 == 0 else 0), vgrad=.5, bevel=False)
    for k, (x, z, bend) in enumerate([(-6, -6, 28), (7, 5, -28)]):
        chain(r, 'fx', f'sin{k}', (x, 3, z), k * 180, [(3, 3), (3, 3), (2, 3), (2, 3)], [bend, bend * .6, -bend * .4, -bend], sin, plane='x', anim=lambda kk, m, k=k: (2.4 + k * .3, sway(5, 0, k * .2 + kk * .1)))
    return r


@prop('bloodmaw', 'shockwave', 'ground')
def shockwave(r):
    """A ring of upthrust rubble slabs (brown rock, red light between them) with bone fragments, on a cracked glowing disc."""
    r.bone('fx', 'root', (0, 0, 0))
    D = 40
    spr = Spr(D, D)
    yy, xx = np.mgrid[0:D, 0:D]
    cx = (D - 1) / 2
    rr = np.hypot(xx - cx, yy - cx)
    ring = (rr >= 10.5) & (rr <= 19.6)
    spr.layer(ring, ROCK, flat=True, bias=1.2, outline=False)
    spr.layer((rr > 10.5) & (rr <= 13.5), RAW, flat=True, bias=2.3, outline=False, glow=(rr > 10.5) & (rr <= 13.5))
    for k in range(12):
        a = k * math.tau / 12 + hsh(k, 3, 1) * .3
        rad = 13.5
        while rad < 19.6:
            x, y = cx + math.cos(a) * rad, cx + math.sin(a) * rad
            for dx in (0, 1):
                xi, yi = int(round(x)) + dx, int(round(y))
                if 0 <= xi < D and 0 <= yi < D and ring[yi, xi]:
                    spr.rgb[yi, xi] = RAW[5] if dx == 0 else RAW[4]
                    spr.g[yi, xi] = 1.
            rad += 1.0
            a += (hsh(int(rad * 3), k, 5) - .5) * .4
    r.flatplate('fx', spr, 0, 0, 0)
    rock = Mat(ROCK, mid=3, detail=lambda f, i, j, W, H: (1.2 if f == 'top' else 0) + (.5 if f in ('front', 'left') and i == 1 else 0), glow_fn=lambda f, i, j, W, H: .9 if j == H - 1 and f in ('front', 'left', 'right') and i % 2 == 0 else 0)
    u, v = r.t.solid(8, 10, 4, rock)
    u2, v2 = r.t.solid(6, 6, 4, rock)
    bone = Mat(BONE, mid=3, detail=lambda f, i, j, W, H: (-.8 if j % 3 == 0 else .2))
    u3, v3 = r.t.solid(2, 7, 2, bone)
    n = 14
    for k in range(n):
        a = k * 360 / n + (k % 2) * 6
        rad = 17 + (k % 3 - 1) * 1.4
        x, z = math.sin(math.radians(a)) * rad, -math.cos(math.radians(a)) * rad
        big = k % 2 == 0
        w, h = (8, 10) if big else (6, 6)
        b = r.bone(f'slab{k}', 'fx', (x, 0, z))
        r.motion(b, base=(-(24 + 8 * (k % 3)), a, (k % 3 - 1) * 6))
        reuse(r, b, u if big else u2, v if big else v2, x - w / 2, 0, z - 2, w, h, 4)
        if k % 2 == 1:
            b2 = r.bone(f'bone{k}', 'fx', (x * .8, 0, z * .8))
            r.motion(b2, base=(-(35 + 10 * (k % 3)), a + 20, 0))
            reuse(r, b2, u3, v3, x * .8 - 1, 0, z * .8 - 1, 2, 7, 2)
    return r


def skull_mat(light=0):
    def detail(f, i, j, W, H):
        d = light
        if f == 'front': d += ((W - 1) / 2. - i) / max(1., (W - 1) / 2.) * .5
        if f in ('front', 'left', 'right') and (i * 7 + j * 3) % 11 == 0: d -= .8
        if f != 'bottom' and (i + 2 * j) % 13 == 0: d -= .5
        return d
    return Mat(BONE, mid=3, detail=detail, vgrad=.5)


@prop('bloodmaw', 'skull', 'fly')
def skull(r):
    """A horned trophy skull facing its flight (-z): domed cranium, heavy brow, tusk fangs, a hanging cracked jaw, ember
    sockets, thick horns that sweep out, up and forward, and a tail of embers behind."""
    r.bone('fx', 'root', (0, 0, 0))
    sk = skull_mat()
    r.box('fx', -7, 5, -3, 14, 11, 15, sk)                      # cranium (long toward the back)
    r.box('fx', -6, 10, -4, 12, 3, 3, skull_mat(.3))            # brow ridge
    r.box('fx', -5, 3, -4, 10, 4, 2, sk)                        # cheek plates
    def socket(f, i, j, W, H):
        if f == 'front' and ((1 <= i <= 2) or (W - 3 <= i <= W - 2)) and 1 <= j <= 3:
            return (EMBER if j < 3 else RAW[4]), 1.
        return sk(f, i, j, W, H)
    u, v = r.t.solid(12, 8, 4, socket)
    r.add('fx', u, v, -6, 5, -7, 12, 8, 4)                      # the face with its sockets
    r.box('fx', -3, 4, -9, 6, 4, 2, Mat(BONE, mid=2, detail=lambda f, i, j, W, H: -1.3 if f == 'front' and (i in (1, 4)) and j < 2 else 0))   # snout
    for x in (-5, 4):                                         # tusks
        r.box('fx', x, 0, -8, 2, 6, 2, Mat(BONE, mid=4, detail=lambda f, i, j, W, H: .6 if j < 3 else 0, vgrad=.3))
    jaw = r.bone('jaw', 'fx', (0, 4, -3))
    r.motion(jaw, 1.4, sway(7, 0, 0), (16, 0, 0))
    r.box(jaw, -4, 1, -9, 8, 3, 11, skull_mat(-.45))
    for x in (-3, -1, 1, 2):
        r.box(jaw, x, 4, -9, 1, 2, 1, Mat(BONE, mid=5, vgrad=0, bevel=False))
    for sgn in (-1, 1):
        mat = Mat(BONE, mid=3, detail=lambda f, i, j, W, H: (-.6 if j % 3 == 0 else .1) + (.4 if f in ('front', 'left') else 0), vgrad=.4)
        chain(r, 'fx', f'horn{sgn}', (sgn * 7, 11, 1), 90 * sgn, [(5, 3), (5, 3), (4, 3), (4, 3), (3, 3), (2, 3), (1, 2)], [-72, -30, -8, 10, 22, 30, 30], mat, plane='x', anim=lambda k, n: (3.0, sway(1.2, 2, 0)))
    em = Mat(RAW, mid=4, face={f: 0 for f in FACE_LV}, glow=1., bevel=False)
    for k, (x, up, z, s, d) in enumerate([(-2, 7, 17, 3, 1.8), (4, 9, 21, 2, 2.2), (-4, 11, 25, 2, 2.6), (1, 5, 28, 1, 3.0)]):
        b = r.bone(f'ember{k}', 'fx', (x, up, z))
        r.motion(b, d, sway(30, 0, k * .2))
        r.box(b, x - s / 2, up, z - s / 2, s, s, s, em)
    return r


@prop('bloodmaw', 'war_chain', 'fly')
def war_chain(r):
    """A heavy iron chain of five interlocking links (alternately flat and upright) trailing behind a barbed gaff hook at the
    front (-z); rust in the seams, blood on the hook."""
    r.bone('fx', 'root', (0, 0, 0))

    def iron(rust):
        def d(f, i, j, W, H):
            x = 0
            if f in ('top', 'front', 'left') and (i == 0 or j == 0): x += .6
            if (i * 3 + j * 5) % 11 == 0: x -= .7
            return x
        return Mat(IRON, mid=2 + rust, detail=d, vgrad=.4)
    m0, m1 = iron(0), iron(1)
    L, Wd = 10, 9
    long_u = r.t.solid(3, 3, L, m0)
    end_h = r.t.solid(Wd, 3, 3, m0)
    end_v = r.t.solid(3, Wd, 3, m0)
    long_u1 = r.t.solid(3, 3, L, m1)
    end_h1 = r.t.solid(Wd, 3, 3, m1)
    end_v1 = r.t.solid(3, Wd, 3, m1)
    for k in range(4):
        zc = 6 + k * 7
        vert = k % 2 == 1
        lu, eh, ev = (long_u, end_h, end_v) if k % 2 == 0 else (long_u1, end_h1, end_v1)
        b = r.bone(f'link{k}', 'fx', (0, 6, zc))
        r.motion(b, 3.0 + k * .4, sway(2.5, 2, k * .17))
        if not vert:
            for x in (-Wd / 2, Wd / 2 - 3): r.add(b, *lu, x, 4.5, zc - L / 2, 3, 3, L)
            r.add(b, *eh, -Wd / 2, 4.5, zc - L / 2, Wd, 3, 3)
            r.add(b, *eh, -Wd / 2, 4.5, zc + L / 2 - 3, Wd, 3, 3)
        else:
            for y in (6 - Wd / 2, 6 + Wd / 2 - 3): r.add(b, *lu, -1.5, y, zc - L / 2, 3, 3, L)
            r.add(b, *ev, -1.5, 6 - Wd / 2, zc - L / 2, 3, Wd, 3)
            r.add(b, *ev, -1.5, 6 - Wd / 2, zc + L / 2 - 3, 3, Wd, 3)
    # the gaff hook: a shank pointing forward that curls up into a barb, blood on the point
    def hook_mat(k):
        def d(f, i, j, W, H):
            x = (.6 if f in ('front', 'left') else -.4 if f == 'right' else 0)
            if k >= 4 and f != 'top': return BLOOD[2 + (1 if f in ('front', 'left') else 0)], 0.
            return x
        return Mat(IRON, mid=3, detail=d, vgrad=.3)
    g = r.bone('hookg', 'fx', (0, 6, -2))
    r.motion(g, base=(90, 0, 0))
    r.bone('hookp', 'hookg', (0, 6, -2))
    # in the group's frame +up is the flight direction (-z)
    segs = [(7, 3), (7, 3), (6, 3), (5, 3), (4, 3), (2, 2)]
    prev = 'hookg'
    upv = 6
    for k, ((w, h), bend) in enumerate(zip(segs, [0, -8, -28, -38, -38, -26])):
        bn = r.bone(f'hook{k}', prev, (0, upv, -2))
        r.motion(bn, base=(bend, 0, 0))
        r.column(bn, 0, upv, -2, w, h, hook_mat(k))
        prev = bn
        upv += h
    # a barb sticking out of the shank
    r.box('hookg', -1.5, 6 + 6, -2 + 2, 3, 3, 4, hook_mat(0))
    return r


WOODB = ramp('140c08', '2a1a10', '46301c', '684828', '8a6438', 'b08a54')


def skull_block(r, bone, cx, up, cz, w=9, h=7, d=8, glow=True):
    """A small trophy skull facing -z: cranium, face with ember sockets, tusk teeth, a jaw."""
    sk = skull_mat()
    r.box(bone, cx - w / 2, up + 2, cz - d / 2 + 1, w, h - 2, d - 1, sk)

    def face(f, i, j, W, H):
        if f == 'front' and ((1 <= i <= 2) or (W - 3 <= i <= W - 2)) and 1 <= j <= 2:
            return EMBER, 1.
        return sk(f, i, j, W, H)
    u, v = r.t.solid(w, h - 3, 2, face)
    r.add(bone, u, v, cx - w / 2, up + 3, cz - d / 2 - 1, w, h - 3, 2)
    r.box(bone, cx - w / 2 + 1, up, cz - d / 2 - 1, w - 2, 3, 3, skull_mat(-.4))
    r.box(bone, cx - w / 2 + 1, up + 1, cz - d / 2 - 2, 1, 2, 1, Mat(BONE, mid=5, vgrad=0, bevel=False))
    r.box(bone, cx + w / 2 - 2, up + 1, cz - d / 2 - 2, 1, 2, 1, Mat(BONE, mid=5, vgrad=0, bevel=False))


@prop('bloodmaw', 'totem', 'stand')
def totem(r):
    """A bone totem pole planted in a cairn: two trophy skulls facing different ways, rope-wrapped pole, a boar-jaw crown with
    curling tusks, a crossbar hung with teeth and a torn red war banner."""
    r.bone('fx', 'root', (0, 0, 0))
    stone = Mat(ROCK, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 8) * .6, face={**FACE_LV, 'top': .8})
    for (x, z, w, d, h) in [(-10, -9, 20, 18, 2), (-8, -7, 16, 14, 3), (-5, -5, 10, 10, 4)]:
        r.box('fx', x, 0, z, w, h, d, stone)
    wood = Mat(WOODB, mid=2, detail=lambda f, i, j, W, H: (-.7 if (i * 3 + j) % 7 == 0 else 0) + (.5 if i == 1 and f == 'front' else 0), vgrad=.2)
    r.column('fx', 0, 4, 0, 6, 28, wood)
    rope = Mat(BONE, mid=2, detail=lambda f, i, j, W, H: .7 if (i + j) % 2 == 0 else -.4, vgrad=0, bevel=False)
    for up in (11, 19):
        r.column('fx', 0, up, 0, 7, 1, rope)
    for k, (up, yaw) in enumerate([(4, 0), (13, 40)]):
        b = lay(r, f'sk{k}', 'fx', (0, up, 0), (0, yaw, 0))
        skull_block(r, b, 0, up, 0, 10 - k, 8, 9)
    # crossbar with hanging teeth
    r.box('fx', -13, 22, -1, 26, 2, 2, wood)
    for k, x in enumerate((-11, -6, 6, 11)):
        b = r.bone(f'tooth{k}', 'fx', (x, 22, 0))
        r.motion(b, 2.4 + k * .3, sway(8, 2, k * .21))
        for n in range(4):
            r.box(b, x - .5, 21 - n * 2, -.5, 1, 2, 1, Mat(BONE, mid=4 - (n % 2), vgrad=0, bevel=False))
    # banner torn from the bar's right end
    W, H = 11, 17
    m = Mk(W, H).poly([(0, 0), (W, 0), (W, H * .8), (W * .78, H * .7), (W * .66, H), (W * .45, H * .78), (W * .3, H * .95), (W * .12, H * .7), (0, H * .85)]).mask()
    cl = shade(m, RAW, R=2, bias=.7, lo=.3, hi=1., vgrad=.4, ol=RAW[0])
    sk = [(5, 4), (4, 5), (5, 5), (6, 5), (4, 4), (6, 4), (5, 6), (4, 7)]
    cl.paint([(5 + i - 2, 3 + j) for i in range(5) for j in range(4) if (i, j) not in ((0, 0), (4, 0), (0, 3), (4, 3))], BONE[4], 0)
    cl.paint([(4, 4), (6, 4)], RAW[0], 0)
    cl.paint([(4, 7), (5, 7), (6, 7)], BONE[3], 0)
    bn = r.bone('banner', 'fx', (11, 22, 0))
    r.motion(bn, 2.8, sway(7, 2, .3))
    r.plate(bn, cl, 11, 22 - H, 0, 1)
    # the crown: a boar skull with swept tusks
    sk2 = skull_mat(.1)
    r.box('fx', -7, 27, -4, 14, 7, 8, sk2)
    r.box('fx', -6, 26, -7, 12, 5, 4, skull_mat(-.2))
    u, v = r.t.solid(12, 4, 2, lambda f, i, j, W, H: (EMBER, 1.) if f == 'front' and i in (1, 2, W - 3, W - 2) and 1 <= j <= 2 else sk2(f, i, j, W, H))
    r.add('fx', u, v, -6, 29, -9, 12, 4, 2)
    r.box('fx', -3, 26, -9, 6, 2, 2, skull_mat(-.3))
    for sgn in (-1, 1):
        mat = Mat(BONE, mid=4, detail=lambda f, i, j, W, H: (-.5 if j % 3 == 0 else .2), vgrad=.4)
        chain(r, 'fx', f'tusk{sgn}', (sgn * 6, 32, -1), 90 * sgn, [(4, 3), (4, 3), (3, 3), (3, 3), (2, 3), (1, 2)], [-58, 8, 18, 24, 26, 20], mat, plane='x', anim=lambda k, n: (3.2, sway(1, 2, 0)))
    return r


def sym(half, W):
    """Mirror the left half of an outline ((x, y) with x < W/2, top to bottom) into a closed polygon."""
    return half + [(W - x, y) for x, y in half[::-1]]


@prop('bloodmaw', 'rage_mask', 'stand')
def rage_mask(r):
    """A huge snarling boar-demon face hovering over an ember pool: swept ears, a heavy brow, slit eyes, flared snout, a
    gaping mouth with upturned tusks, and flames licking up behind it. Flat, thick, readable from the front."""
    from boss_props import flame_sprite
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 30, 32
    half = [(15, 0), (11, 1), (8, 0), (3, 0), (4, 5), (1, 8), (1, 15), (3, 21), (6, 26), (9, 30), (12, 31), (15, 31)]
    m = Mk(W, H, 8).poly(sym(half, W) if False else half + [(W - x, y) for x, y in half[::-1]]).mask()
    spr = Spr(W, H)
    spr.layer(m, RAW, R=5, bias=.6, lo=.25, hi=.95, vgrad=.7, ol=SOOT[0], light=(-.45, -.6, .65))
    yy, xx = np.mgrid[0:H, 0:W]
    mir = lambda pts: pts + [(W - 1 - x, y) for x, y in pts]
    # a furrowed forehead instead of a lit lid
    fh = (yy < 8) & m
    spr.paint(list(zip(*np.nonzero(fh & (yy >= 2))[::-1])), RAW[3], 0)
    spr.paint(list(zip(*np.nonzero(fh & (yy == 1))[::-1])), RAW[2], 0)
    for (x, y) in [(x, 3) for x in range(6, 24) if x % 5 != 0] + [(x, 5) for x in range(9, 21) if x % 4 != 1] + [(15, y) for y in range(2, 8)]:
        spr.paint([(x, y)], RAW[2], 0)
    # heavy brow, a dark band over the eyes
    brow = Mk(W, H).poly([(4, 9), (13, 11), (15, 12), (17, 11), (26, 9), (26, 12), (16, 15), (14, 15), (4, 12)]).mask() & m
    spr.paint(list(zip(*np.nonzero(brow)[::-1])), RAW[1], 0)
    for (x, y) in line_pts([(4, 9), (13, 11), (15, 12)]) + line_pts([(26, 9), (17, 11), (15, 12)]):
        spr.paint([(x, y - 1)], RAW[4], 0)
    # eyes: slanted slits of fire
    for (x0, y0) in ((7, 14), (17, 14)):
        spr.paint_any([(x0 + i, y0 + (1 if (x0 < 15) == (i < 3) else 0)) for i in range(6)], EMBER, 1.)
        spr.paint_any([(x0 + i, y0 + 1 + (1 if (x0 < 15) == (i < 3) else 0)) for i in range(1, 5)], RAW[5], 1.)
    # snout and nostrils
    spr.paint([(x, y) for x in range(11, 19) for y in range(17, 21)], RAW[3], 0)
    spr.paint([(11, 17), (12, 17), (17, 17), (18, 17)], RAW[4], 0)
    spr.paint([(11, 20), (12, 20), (17, 20), (18, 20), (12, 19), (17, 19)], RAW[1], 0)
    spr.paint([(13, 18), (13, 19), (16, 18), (16, 19)], SOOT[0], 0)
    # gaping mouth full of teeth, tusks curving up from the corners
    mouth = Mk(W, H).poly([(7, 23), (23, 23), (21, 28), (15, 29), (9, 28)]).mask() & m
    spr.paint(list(zip(*np.nonzero(mouth)[::-1])), SOOT[0], 0)
    for x in range(8, 23, 2):
        spr.paint([(x, 23), (x, 24)], BONE[5], 0)
        spr.paint([(x + 1, 27 if x > 9 else 26)], BONE[4], 0)
    spr.paint([(15, 27), (14, 27), (16, 27)], RAW[3], 0)
    for sgn, x0 in ((1, 4), (-1, 25)):
        spr.paint_any([(x0, 24), (x0, 23), (x0, 22), (x0 + sgn, 21), (x0 + sgn, 20), (x0 + sgn * 2, 19), (x0 - sgn, 24), (x0 - sgn, 23)], BONE[4], 0)
        spr.paint_any([(x0 + sgn, 22), (x0 + sgn * 2, 20), (x0 + sgn * 2, 19)], BONE[5], 0)
    # ears: swept horns on top
    for (x0, sg) in ((4, 1), (25, -1)):
        spr.paint_any([(x0 - sg * i, 2 - i // 2) for i in range(5)], BONE[3], 0)
    r.slab('fx', spr, 0, 5, 0, n=3, inset=2)
    # an ember pool below it, with soot rubble
    D = 26
    pool = Spr(D, D)
    yy2, xx2 = np.mgrid[0:D, 0:D]
    rr = np.hypot(xx2 - 12.5, yy2 - 12.5)
    pool.layer(rr <= 12, SOOT, flat=True, bias=1.5, outline=False)
    ring = (rr > 6.5) & (rr <= 10.5)
    pool.layer(ring, RAW, flat=True, bias=3.2, outline=False, glow=ring)
    pool.layer(rr <= 6.5, RAW, flat=True, bias=1.8, outline=False, glow=(rr <= 6.5) & ((xx2 + yy2) % 3 == 0))
    r.flatplate('fx', pool, 0, 0, 0)
    rock = Mat(SOOT, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 2, 3) * .7 + (.8 if f == 'top' else 0))
    for k, (x, z, w, h) in enumerate([(-10, 4, 4, 5), (9, 3, 4, 4), (-3, 10, 5, 3), (4, -10, 4, 4)]):
        r.box('fx', x, 0, z, w, h, w, rock)
    # fire behind: five tongues, crossed
    for k, (x, up, h, lean, yaw) in enumerate([(-11, 20, 11, -2, 15), (-6, 28, 12, -1, -10), (0, 34, 13, 0, 0), (6, 28, 12, 1, 10), (11, 20, 11, 2, -15)]):
        fl = flame_sprite(7, h, seed=k * 2.3, lean=lean)
        b = lay(r, f'fire{k}', 'fx', (x, up, 3), (0, yaw, 0))
        rr_ = r.bone(f'flick{k}', b, (x, up, 3))
        r.motion(rr_, 1.0 + k * .13, sway(4, 2, k * .2))
        r.plate(rr_, fl, x, up, 3, 1)
    return r


def line_pts(pts):
    from boss_props import line_px
    out = []
    for (a, b) in zip(pts, pts[1:]):
        out += line_px(a[0], a[1], b[0], b[1])
    return out


# ================================================================================================================ THORNHIDE
LEAF = ramp('0a2010', '1c4a1c', '2e7a2a', '4ea03c', '86c850', 'c8ec84')
BARK = ramp('1a0e08', '3a2212', '5e3c1e', '86582c', 'b0803e', 'd4a45e')
AMBER = ramp('4a2204', '8a4a0a', 'd08a18', 'f4c040', 'ffe58a', 'fff6cc')
PETAL = ramp('4a1230', '8a2a56', 'c4527e', 'e88aa8', 'ffc6d4', 'fff0f4')
CANE = ramp('241a0c', '4c3a1c', '78622c', '9c8a3c', 'c0b058', 'e4d888')
SEEDH = ramp('142410', '2e4a1c', '4c6e2a', '74923c', '9cb858', 'c4d884')
PAPER = ramp('3a3414', '6a5e26', '968a40', 'c0b468', 'e0d68c', 'f6f0bc')
SOIL = ramp('120a08', '2a1a12', '4a3020', '6a4a30')


def leaf_spr(kind, w, h, rp=LEAF, seed=0, rib=True):
    """A leaf lying on its stalk: row 0 is the far tip. kinds: ovate, serrate, oak, maple, willow, ginkgo."""
    m = np.zeros((h, w), bool)
    cx = (w - 1) / 2.
    for y in range(h):
        t = (y + .5) / h                      # 0 tip .. 1 stalk
        if kind == 'ovate': hw = (w / 2.) * math.sin(math.pi * min(1, (1 - t) * .95 + .05)) ** .8
        elif kind == 'serrate': hw = (w / 2.) * math.sin(math.pi * (1 - t) * .95 + .1) ** .75 * (1 + .12 * (1 if (y % 3) == 0 else -1))
        elif kind == 'oak': hw = (w / 2.) * math.sin(math.pi * (1 - t) * .96 + .06) ** .7 * (1 + .34 * math.cos(5.5 * math.pi * (1 - t)))
        elif kind == 'willow': hw = (w / 2.) * math.sin(math.pi * (1 - t) * .9 + .1) ** .55 * .55
        elif kind == 'ginkgo': hw = (w / 2.) * (min(1, (1 - t) * 1.35 + .18) ** .6 if t < .8 else (1 - t) * 3.3 + .2) * (1 if t > .08 else .85)
        else:   # maple: five pointed lobes
            ang = abs(math.acos(max(-1, min(1, 1 - 2 * (1 - t))))) if False else 0
            hw = (w / 2.) * min(1, (1 - t) * 1.5 + .05) * (1 + .3 * math.cos(7 * math.pi * (1 - t)) if t < .85 else (1 - t) * 6)
        hw = max(0, min(w / 2. - .2, hw))
        for x in range(w):
            if abs(x - cx) <= hw: m[y, x] = True
    if kind == 'maple':
        # points of the maple: widen at three heights
        for (yy, ww) in ((int(h * .28), w // 2 - 1), (int(h * .5), w // 2), (int(h * .12), 2)):
            for x in range(w):
                if abs(x - cx) <= ww and 0 <= yy < h: m[yy, x] = True
    sp = Spr(w, h)
    sp.layer(m, rp, R=2, bias=1.2, lo=.2, hi=.9, vgrad=.4, ol=rp[1])
    if rib:
        ci = int(round(cx))
        for y in range(1, h):
            if m[y, ci]: sp.rgb[y, ci] = rp[4]
        for k in range(2, h - 2, 3):
            for d in range(1, max(2, w // 2 - 1)):
                for sg in (-1, 1):
                    x, y = ci + sg * d, k + d
                    if 0 <= x < w and y < h and m[y, x] and d < w // 2 - 1: sp.rgb[y, x] = rp[2] if d % 2 else sp.rgb[y, x]
    return sp


def cane_mat(rp=CANE, k=0):
    def d(f, i, j, W, H):
        x = 0
        if f in ('front', 'left') and i == 1 and W > 2: x += .8
        if f in ('front', 'right', 'back') and W >= 3 and (j + k) % 4 == 0: x -= .7
        return x
    return Mat(rp, mid=2, detail=d, vgrad=.3)


def vine_stub(r, bone, x, up, w, side=1, mat=None, n=3, h=1):
    """A little thorn sticking out of a segment (absolute rig coordinates, local to its bone)."""
    r.box(bone, x + (w / 2 - .5 if side > 0 else -w / 2 - n + .5), up, -.5, n, h, 1, mat)


@prop('thornhide', 'vine', 'stand')
def vine(r):
    """A thick vine writhing up out of the soil in an S and ending in a fiddlehead curl; ridged green skin, thorns, three leaves."""
    r.bone('fx', 'root', (0, 0, 0))
    soil = Mat(SOIL, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 5) * .6, face={**FACE_LV, 'top': .8})
    for (x, z, w, d, h) in [(-10, -9, 20, 18, 2), (-7, -6, 14, 12, 3), (-4, -3, 8, 7, 4)]:
        r.box('fx', x, 0, z, w, h, d, soil)
    for (x, z, h, k) in [(-8, 5, 5, 0), (8, 3, 4, 1), (4, 8, 6, 2), (-5, -8, 4, 3)]:
        chain(r, 'fx', f'grass{k}', (x, 3, z), k * 70, [(1, 3), (1, max(1, h - 3))], [-8 + 3 * k, 14], cane_mat(LEAF, k), plane='x')
    widths = [7, 7, 6, 6, 5, 5, 4, 4, 3, 3, 2, 2]
    hs = [3] * 12
    bends = [4, 10, 10, -6, -14, -14, -4, 10, 22, 30, 34, 36]
    mat = lambda k: cane_mat(LEAF, k)
    names = chain(r, 'fx', 'main', (0, 4, 0), 0, list(zip(widths, hs)), bends, mat, plane='x', anim=lambda k, n: (5.0, sway(1.6 + k * .45, 0, k * .09)))
    thorn = Mat(BARK, mid=3, detail=lambda f, i, j, W, H: .5 if f == 'top' else (-.3 if f == 'bottom' else 0), vgrad=.2)
    up = 4
    leaf_sp = [leaf_spr('ovate', 10, 14, LEAF, 1), leaf_spr('serrate', 9, 12, LEAF, 2), leaf_spr('ovate', 8, 10, LEAF, 3)]
    li = 0
    for k, (w, h) in enumerate(zip(widths, hs)):
        if k in (1, 3, 5, 7, 9, 10):
            vine_stub(r, names[k], 0, up + 1, w, 1 if k % 4 == 1 else -1, thorn, 3)
        if k in (2, 5, 7):
            lf = leaf_sp[li]
            li += 1
            sg = 1 if k != 5 else -1
            b = lay(r, f'lf{k}', names[k], (sg * (w / 2 - 1), up + 1, 0), (0, 0, -sg * 55))
            r.motion(r.bone(f'lfs{k}', b, (sg * (w / 2 - 1), up + 1, 0)), 2.4 + k * .2, sway(10, 2, k * .13), (0, 0, -sg * 55))
            # leaf plane flat (xz) extending along x from the stem: stalk at the stem side
            r.flatplate(f'lfs{k}', lf, sg * (w / 2 - 1 + lf.h / 2), up + 1, 0) if False else None
            r.slab(f'lfs{k}', lf, sg * (w / 2 + lf.w / 2 - 1), up + 1, 0, n=1)
        up += h
    return r


@prop('thornhide', 'briar', 'stand')
def briar(r):
    """A fan of curved briar canes bursting from one root knot, each studded with amber-tipped thorns and a few small leaves,
    arching outward and drooping at the tips: a thicket, not a flower."""
    r.bone('fx', 'root', (0, 0, 0))
    knot = Mat(BARK, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 2) * .7, face={**FACE_LV, 'top': .8})
    for (x, z, w, d, h) in [(-9, -8, 18, 16, 2), (-6, -5, 12, 10, 4), (-3, -3, 6, 6, 6)]:
        r.box('fx', x, 0, z, w, h, d, knot)
    thorn = Mat(AMBER, mid=2, detail=lambda f, i, j, W, H: (1.2 if f == 'front' and i == W - 1 else 0), vgrad=.2, bevel=False)
    tu, tv = r.t.solid(3, 1, 1, thorn)
    tu2, tv2 = r.t.solid(1, 1, 3, thorn)
    canes = [  # yaw, n, bends
        (0, 7, [38, 18, 6, -8, -22, -30, -34]), (51, 6, [52, 18, 2, -16, -30, -36]), (103, 7, [40, 16, 4, -10, -22, -32, -36]), (154, 6, [56, 18, 0, -18, -32, -36]),
        (206, 7, [36, 18, 8, -4, -18, -30, -36]), (257, 6, [50, 16, 2, -14, -30, -38]), (309, 7, [42, 16, 2, -12, -26, -34, -38])]
    widths = [5, 4, 4, 3, 3, 2, 1]
    leafs = [leaf_spr('ovate', 6, 8, LEAF, 5), leaf_spr('serrate', 5, 7, LEAF, 6)]
    for ci, (yaw, n, bends) in enumerate(canes):
        mat = lambda k, ci=ci: cane_mat(CANE, k + ci)
        names = chain(r, 'fx', f'cane{ci}', (0, 5, 0), yaw, [(widths[k], 5) for k in range(n)], bends, mat, plane='x', tilt=(0, 0),
                      anim=lambda k, m, ci=ci: (4.0 + ci * .3, sway(1.4 + k * .5, 0, ci * .13 + k * .1)))
        for k in range(1, n - 1, 2):
            up = 5 + 5 * k
            if (k + ci) % 2 == 0: r.add(names[k], tu, tv, widths[k] / 2 - .5, up + 1, -.5, 3, 1, 1)
            else: r.add(names[k], tu, tv, -widths[k] / 2 - 2.5, up + 2, -.5, 3, 1, 1)
        if ci % 2 == 0:
            lf = leafs[ci // 2 % 2]
            k = 2
            b = lay(r, f'blf{ci}', names[k], (widths[k] / 2, 5 + 5 * k + 2, 0), (0, 0, -50))
            r.slab(b, lf, widths[k] / 2 + lf.w / 2, 5 + 5 * k + 2, 0, n=1)
    return r


ANTLER = ramp('2a1a10', '5a4028', '8c6a42', 'b89462', 'dcc08a', 'f4e4b4')
MOSS = ramp('0e2410', '1e4a1e', '34782c', '58a040', '92cc5c')


@prop('thornhide', 'antler', 'stand')
def antler(r):
    """A pair of great stag antlers rising from a moss-grown skull-cap: ridged brown beams with three branching tines each,
    the tine tips burning amber."""
    r.bone('fx', 'root', (0, 0, 0))
    bone = Mat(BONE, mid=3, detail=lambda f, i, j, W, H: (-.6 if (i * 5 + j * 3) % 9 == 0 else 0) + (.4 if f == 'top' else 0), vgrad=.4)
    r.box('fx', -8, 0, -6, 16, 3, 13, bone)
    r.box('fx', -7, 3, -5, 14, 3, 11, bone)
    r.box('fx', -5, 6, -4, 10, 2, 8, bone)
    mossm = Mat(MOSS, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 2, 8) * .8, face={**FACE_LV, 'top': .8}, bevel=False)
    for (x, up, z, w, d, h) in [(-8, 5, -3, 5, 6, 2), (2, 6, -5, 6, 5, 2), (-4, 8, 0, 8, 4, 1), (3, 3, 4, 5, 4, 2)]:
        r.box('fx', x, up, z, w, h, d, mossm)

    def beam(rp_k, last):
        def d(f, i, j, W, H):
            x = (.6 if f in ('front', 'left') else -.5 if f == 'right' else 0)
            if W >= 3 and f in ('front', 'back') and int(abs(i - (W - 1) / 2.) * 2 + .5) % 3 == 2: x -= .6
            if (j + rp_k) % 4 == 0: x -= .4
            return x
        return d

    def tine_mat(k, n, glow_from):
        base = beam(k, False)
        def f(face, i, j, W, H):
            if k >= glow_from: return (AMBER[min(5, 2 + (k - glow_from) + 1)] if face != 'bottom' else AMBER[2]), 1.
            return Mat(ANTLER, mid=3, detail=base, vgrad=.3, bevel=False)(face, i, j, W, H)
        return f
    for sgn in (-1, 1):
        n = 8
        widths = [4, 4, 4, 3, 3, 3, 2, 1]
        mat = lambda k: Mat(ANTLER, mid=3, detail=beam(k, False), vgrad=.3, bevel=False)
        names = chain(r, 'fx', f'beam{sgn}', (sgn * 5, 7, 0), 90 * sgn, [(widths[k], 4) for k in range(n)], [-48, 8, 12, 14, 12, 8, 4, 6], mat, plane='x',
                      anim=lambda k, m: (4.0, sway(.8 + k * .2, 2, 0)))
        for (k, bends, tl, yaw_) in [(2, [-52, 18, 26], (0, 0, 0), 0), (4, [-44, 18, 22], (0, 0, 0), 0), (6, [-38, 22], (0, 0, 0), 0)]:
            up = 7 + 4 * k + 1
            segs = [(2, 3), (2, 3), (1, 3)][: len(bends)]
            nn = len(segs)
            chain(r, names[k], f'tine{sgn}_{k}', (sgn * 5, up + 1, 0), 0, segs, bends[:nn], lambda kk, nn=nn: tine_mat(kk, nn, nn - 2), plane='x',
                  anim=lambda kk, m: (3.0, sway(1.2, 0, kk * .2)))
    # brow-forward tines (the brow antlers)
    return r


@prop('thornhide', 'seed', 'fly')
def seed(r):
    """A spiky seed pod in flight (-z first): a plump husk split by a burning amber seam, ringed with curved spines and a long
    front spike, and two big papery samara wings held in a V at the tail."""
    r.bone('fx', 'root', (0, 0, 0))
    prof = [(4, 0), (7, 2), (9, 4), (10, 6), (10, 8), (10, 10), (9, 12), (7, 14), (5, 16)]
    z0 = -9
    for k, (w, dz) in enumerate(prof):
        def husk(f, i, j, W, H, k=k):
            x = (.8 if f in ('front', 'left', 'top') else -.5)
            if f in ('left', 'right', 'front', 'back') and j == H - 1: x -= .7
            if f == 'top' and i in (W // 2, (W - 1) // 2): x += .7
            if k % 3 == 1: x -= .35
            return x
        h = max(2, (w + 1) // 2 - 1)
        r.box('fx', -w / 2, 6 + 1, z0 + dz, w, h, 2, Mat(SEEDH, mid=3, detail=husk, vgrad=.2))
        r.box('fx', -w / 2, 6 - 1 - h, z0 + dz, w, h, 2, Mat(SEEDH, mid=2, detail=husk, vgrad=.2))
    r.box('fx', -3, 5, z0 + 2, 6, 2, 14, lambda f, i, j, W, H: (AMBER[5 if f == 'front' or j == 0 else 4], 1.))
    sp = Mat(AMBER, mid=3, detail=lambda f, i, j, W, H: (.8 if f in ('front', 'left') else -.3), vgrad=.2, bevel=False)
    sx = r.t.solid(3, 1, 1, sp)
    sy = r.t.solid(1, 3, 1, sp)
    sz = r.t.solid(1, 1, 5, sp)
    for z in (z0 + 4, z0 + 9):
        for sgn in (-1, 1):
            r.add('fx', *sx, sgn * 5 - (0 if sgn > 0 else 2) + (0 if sgn > 0 else 0) - (0 if sgn > 0 else 0) if False else (5 - 1 if sgn > 0 else -5 - 2), 6, z, 3, 1, 1)
            r.add('fx', *sy, -.5, 6 + 5 - 1 if sgn > 0 else 6 - 5 - 2, z, 1, 3, 1)
    r.add('fx', *sz, -.5, 6, z0 - 4, 1, 1, 5)
    for (x, up, z) in [(-4, 10, z0 + 7), (3, 10, z0 + 12), (-4, 2, z0 + 11), (3, 2, z0 + 6)]:
        r.add('fx', *sy, x, up, z, 1, 3, 1)
    for sg in (-1, 1):
        w = shade(Mk(15, 15).poly([(0, 12), (2, 4), (8, 0), (13, 2), (15, 8), (12, 14), (6, 15), (2, 15)]).mask(), PAPER, R=3, bias=1.1, vgrad=.5, ol=PAPER[1])
        for y in range(3, 14, 3):
            for x in range(1, 14):
                if w.a[y, x] and (x + y) % 2 == 0: w.paint([(x, y)], PAPER[2], 0)
        w.paint([(x, 8 - x // 3) for x in range(1, 13) if w.a[max(0, 8 - x // 3), x]], PAPER[5], 0)
        if sg < 0: w.rgb, w.a, w.g = w.rgb[:, ::-1].copy(), w.a[:, ::-1].copy(), w.g[:, ::-1].copy()
        b = r.bone(f'wing{sg}', 'fx', (sg * 3, 7, z0 + 14))
        r.motion(b, .8, sway(12, 2, 0 if sg > 0 else .5), (0, 0, sg * 38))
        r.flatplate(b, w, sg * (3 + 7), 7, z0 + 14 + 6)
    return r


@prop('thornhide', 'leaves', 'stand')
def leaves(r):
    """Five different leaves (oak, maple, serrate, willow, ginkgo) spiralling up a slender stem, with small leaves whirling
    in a ring around it."""
    r.bone('fx', 'root', (0, 0, 0))
    stem = Mat(BARK, mid=3, detail=lambda f, i, j, W, H: (-.6 if (i * 3 + j) % 7 == 0 else 0) + (.5 if i == 0 and f == 'front' else 0), vgrad=.2)
    r.column('fx', 0, 0, 0, 3, 30, stem)
    r.box('fx', -4, 0, -4, 8, 2, 8, Mat(SOIL, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 2, 1) * .6))
    kinds = [('oak', 20, 20), ('maple', 20, 19), ('serrate', 16, 20), ('willow', 10, 22), ('ginkgo', 18, 16)]
    spin_b = r.bone('whirl', 'fx', (0, 0, 0))
    r.motion(spin_b, 8.0, spin(1, 1, 1))
    for k, (kind, w, h) in enumerate(kinds):
        up = 4 + k * 5
        sp_ = leaf_spr(kind, w, h, LEAF if k % 2 == 0 else ramp('1a3a10', '38601c', '5a8a2c', '84b040', 'b4d868', 'e4f4a4'), k)
        b = lay(r, f'leaf{k}', spin_b, (0, up, 0), (-30, k * 72, 0))
        fl = r.bone(f'leafs{k}', b, (0, up, 0))
        r.motion(fl, 2.2 + k * .25, sway(6, 0, k * .17), (0, 0, 0))
        r.flatplate(fl, sp_, 0, up, -(h / 2 + 1))
    # a bud of three small leaves at the top
    for k in range(3):
        sp_ = leaf_spr('ovate', 6, 8, LEAF, k)
        b = lay(r, f'bud{k}', spin_b, (0, 30, 0), (-42, k * 120, 0))
        r.flatplate(b, sp_, 0, 30, -5)
    # whirling small leaves
    for k in range(6):
        sp_ = leaf_spr(('ovate', 'maple', 'ginkgo')[k % 3], 8, 9, LEAF, k)
        g = r.bone(f'orbit{k}', 'fx', (0, 8 + k * 4, 0))
        r.motion(g, 3.0 + (k % 3), spin(1, 1, 1 if k % 2 else -1), (0, k * 60, 0))
        fl = r.bone(f'orbl{k}', g, (0, 8 + k * 4, -15))
        r.motion(fl, 1.7 + k * .1, sway(25, 0, k * .2), (0, 0, 0))
        r.flatplate(fl, sp_, 0, 8 + k * 4, -15)
    return r


def petal_spr(w, h, rp=PETAL, seed=0, tip=None):
    pts = [(w * .5, 0), (w * .82, h * .12), (w, h * .42), (w * .86, h * .8), (w * .62, h), (w * .38, h), (w * .14, h * .8), (0, h * .42), (w * .18, h * .12)]
    m = Mk(w, h, 8).poly(pts).mask()
    sp = Spr(w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    adj = np.zeros((h, w))
    adj[(xx == w // 2) & (yy > h * .2)] -= .7
    adj[((xx - w // 2) * 3 + yy) % 7 == 0] -= .3
    adj[((w // 2 - xx) * 3 + yy) % 7 == 0] -= .3
    sp.layer(m, rp, R=2, bias=1.6, lo=.25, hi=.9, vgrad=-.9, adj=adj, ol=rp[1])
    return sp


@prop('thornhide', 'bloom', 'stand')
def bloom(r):
    """A giant flower on a leafy stem: three rings of pink petals opening from tight inner to wide outer, a golden seed disc
    ringed with glowing stamens, pollen drifting up."""
    r.bone('fx', 'root', (0, 0, 0))
    soil = Mat(SOIL, mid=2, detail=lambda f, i, j, W, H: blot(i, j, 3, 5) * .6, face={**FACE_LV, 'top': .8})
    for (x, z, w, d, h) in [(-9, -8, 18, 16, 2), (-6, -5, 12, 10, 3)]:
        r.box('fx', x, 0, z, w, h, d, soil)
    names = chain(r, 'fx', 'stem', (0, 3, 0), 0, [(4, 4), (4, 4), (3, 4), (3, 4), (3, 4)], [3, -4, 5, -3, 2], lambda k: cane_mat(LEAF, k), plane='x', anim=lambda k, n: (5.0, sway(1.5 + k * .4, 0, k * .1)))
    for k, (sg, kind) in enumerate([(1, 'ovate'), (-1, 'serrate')]):
        lf = leaf_spr(kind, 11, 16, LEAF, k + 3)
        up = 3 + 4 * (1 + 2 * k)
        b = lay(r, f'lf{k}', names[1 + 2 * k], (0, up, 0), (0, 90 + 180 * (k == 1), 0))
        t = r.bone(f'lft{k}', b, (0, up, 0))
        r.motion(t, 2.8 + k, sway(5, 0, k * .3), (-18, 0, 0))
        r.flatplate(t, lf, 0, up, -(lf.h / 2 + 1))
    top = 3 + 20
    head = names[-1]
    rings = [(8, 7, 10, 13, 70), (6, 5, 9, 11, 44), (5, 3, 7, 9, 20)]   # petals, count, w, h, tilt
    for ring, (n, _, w, h, tilt) in enumerate([(8, 0, 11, 14, 72), (6, 0, 9, 12, 46), (5, 0, 7, 9, 20)]):
        spr = petal_spr(w, h, PETAL, ring)
        u, v = r.t.plate(spr, 1)
        for k in range(n):
            yaw = k * 360 / n + ring * 25
            b = lay(r, f'p{ring}_{k}', head, (0, top, 0), (tilt, yaw, 0))
            f = r.bone(f'pf{ring}_{k}', b, (0, top, 0))
            r.motion(f, 3.0 + ring + k * .1, sway(2.5, 0, k * .13 + ring * .1), (0, 0, 0))
            r.add(f, u, v, -w / 2, top, -.5, w, h, 1)
    disc = Mat(AMBER, mid=3, detail=lambda f, i, j, W, H: ((-.9 if (i + j) % 3 == 0 else .4) if f == 'top' else 0), vgrad=.2)
    r.box(head, -3, top - 1, -3, 6, 3, 6, lambda f, i, j, W, H: (lambda c: (c[0], 1. if f == 'top' and (i + j) % 3 else 0.))(disc(f, i, j, W, H)))
    stam = lambda f, i, j, W, H: ((AMBER[5], 1.) if j == 0 else (AMBER[3], .4))
    for k in range(7):
        b = lay(r, f'st{k}', head, (0, top + 2, 0), (14 + (k % 2) * 8, k * 51, 0))
        r.box(b, -.5, top + 2, -.5, 1, 6 + (k % 2), 1, stam)
    mote = Mat(AMBER, mid=5, face={f: 0 for f in FACE_LV}, glow=1., bevel=False)
    for k in range(5):
        g = r.bone(f'pol{k}', 'fx', (0, top + 6, 0))
        r.motion(g, 4.0 + k * .8, spin(1, 1, 1 if k % 2 else -1), (0, k * 70, 0))
        m_ = r.bone(f'polm{k}', g, (6 + k, top + 6, 0))
        r.motion(m_, 2.5 + k * .3, sway(30, 0, k * .2))
        r.box(m_, 6 + k - .5, top + 6 + k * 3, -.5, 1, 1, 1, mote)
    return r


THORNG = ramp('0c1408', '22301a', '3c4a2a', '5c6c3a', '88984e', 'bccc78')


@prop('thornhide', 'thorn_dart', 'fly')
def thorn_dart(r):
    """A long barbed thorn in flight, point first (-z): a slim grey-green shaft with ridges and three pairs of backswept barbs,
    a venom-green glowing tip, and three leaf fletchings streaming from the tail."""
    r.bone('fx', 'root', (0, 0, 0))
    prof = [(1, 0), (1, 2), (1, 4), (2, 6), (2, 8), (2, 10), (2, 12), (2, 14), (3, 16), (3, 18), (3, 20), (2, 22)]
    z0 = -13
    for k, (w, dz) in enumerate(prof):
        def sh(f, i, j, W, H, k=k):
            if k <= 2: return (LEAF[5 if k == 0 else 4], 1.)
            x = (.8 if f in ('front', 'left', 'top') else -.6)
            if k % 4 == 1: x -= .9
            return x
        r.box('fx', -w / 2, 6 - w / 2, z0 + dz, w, w, 2, sh if k <= 2 else Mat(THORNG, mid=3, detail=sh, vgrad=.2, bevel=False))
    bar = Mat(THORNG, mid=4, detail=lambda f, i, j, W, H: (.6 if f in ('front', 'top') else 0) + (1.3 if (f == 'front' and False) else 0), bevel=False)
    bu, bv = r.t.solid(1, 1, 5, bar)
    for k, (z, sg) in enumerate([(-8, 1), (-8, -1), (-3, 1), (-3, -1), (2, 1), (2, -1)]):
        b = r.bone(f'barb{k}', 'fx', (sg * 1, 6, z))
        r.motion(b, base=(0, sg * 34, 0))
        r.add(b, bu, bv, sg * 1 - .5, 5.5, z, 1, 1, 5)
    for k in range(3):
        lf = leaf_spr('willow', 5, 12, LEAF, k)
        b = lay(r, f'fl{k}', 'fx', (0, 6, z0 + 20), (0, 0, k * 120))
        r.motion(r.bone(f'fls{k}', b, (0, 6, z0 + 20)), 1.1 + k * .2, sway(6, 2, k * .3), (0, 0, 0))
        r.flatplate(f'fls{k}', lf, 3, 6, z0 + 20 + 7)
    return r


# ================================================================================================================ BJORN
WOOD = ramp('1a1008', '3a2410', '5c3a1a', '8a5e2c', 'b4864a', 'd8b070')
IRONB = ramp('0e1014', '262c36', '4a5464', '7a8696', 'aeb8c6', 'dce4ee')
STONE = ramp('141820', '2c3440', '4a5666', '72808e', '9aa8b4', 'c4d0d8')
ICEB = ramp('10243a', '24507c', '4a8cc0', '88c4ec', 'c4e8fa', 'f4ffff')
GHOST = ramp('08183a', '14306a', '2a5ca8', '4a8ce0', '8cc8ff', 'e0f4ff')
LEATHER = ramp('1c1008', '3c2412', '5e3c1e', '82582c', 'a87c44')
FROZEN = ramp('1c1814', '3a322a', '5c5044', '827564', 'a8a090', 'd0c8b8')
RUNE = (118, 204, 255)
RUNEL = (196, 238, 255)


def axe_head_spr():
    """A bearded throwing-axe head in profile, blade to the RIGHT (the flight direction after the bone turns): socket at
    the left, a horn above, a hooked beard below, a bevelled bright edge, a glowing rune on the dark cheek."""
    W, H = 20, 22
    pts = [(0, 7), (5, 7), (8, 3), (13, 0), (16, 1), (18, 4), (20, 9), (20, 13), (17, 18), (13, 22), (12, 18), (8, 16), (0, 16)]
    m = Mk(W, H, 8).poly(pts).mask()
    sp = Spr(W, H)
    sp.layer(m, IRONB, R=4, bias=2.3, lo=.3, hi=.95, vgrad=.4, ol=IRONB[1], light=(-.4, -.7, .55))
    yy, xx = np.mgrid[0:H, 0:W]
    d_edge = np.full((H, W), 99.)
    bnd = [(x, y) for y, x in zip(*np.nonzero(m & ~erode(m))) if x >= 12 and y > 1]
    for (bx, by) in bnd: d_edge = np.minimum(d_edge, np.hypot(xx - bx, yy - by))
    bevel = m & (d_edge <= 1.4) & (xx >= 12)
    sp.paint(list(zip(*np.nonzero(bevel)[::-1])), IRONB[5], 0)
    cheek = m & (xx >= 6) & (xx <= 12) & (yy >= 6) & (yy <= 16)
    sp.paint(list(zip(*np.nonzero(cheek & (d_edge > 3.0))[::-1])), IRONB[2], 0)
    sp.paint([(9, 9), (9, 10), (9, 11), (9, 12), (8, 10), (10, 10), (8, 13), (10, 13)], RUNE, 1.)                    # a glowing rune
    sp.paint([(1, 8), (1, 15), (3, 8), (3, 15)], IRONB[5], 0)                       # rivets on the socket
    sp.paint([(2, 11), (2, 12)], IRONB[0], 0)
    return sp


@prop('bjorn', 'axe', 'fly')
def axe(r):
    """A bearded throwing axe, blade first (-z): oak haft with a leather-wrapped grip and an iron butt cap and thong, the
    iron head turned to its profile with a bright bevelled edge and a rune."""
    r.bone('fx', 'root', (0, 0, 0))
    head = axe_head_spr()
    zc = -7
    hb = lay(r, 'head', 'fx', (0, 6, zc), (0, 90, 0))
    r.plate(hb, head, 0, 6 - head.h / 2 - 2, zc, 4)
    # (the plate's x runs along -z after the turn: its blade is the front)
    def grain(f, i, j, W, H):
        d = (.5 if f in ('front', 'top') else -.4)
        if (i + (j if f in ('top', 'bottom') else 0)) % 4 == 0 and f in ('top', 'bottom', 'left', 'right'): d -= .6
        return d
    haft = Mat(WOOD, mid=3, detail=grain, vgrad=.2, bevel=False)
    r.box('fx', -1, 5, -5, 2, 2, 27, haft)
    wrap = Mat(LEATHER, mid=3, detail=lambda f, i, j, W, H: (.7 if (i + j) % 3 == 0 else -.4), vgrad=.2, bevel=False)
    r.box('fx', -1.5, 4.5, 6, 3, 3, 9, wrap)
    ironm = Mat(IRONB, mid=3, vgrad=.4)
    r.box('fx', -1.5, 4.5, 15, 3, 3, 2, ironm)
    r.box('fx', -1.5, 4.5, 20, 3, 3, 2, ironm)
    r.box('fx', -1.5, 4.5, 22, 3, 3, 3, ironm)
    r.box('fx', -1, 4, 25, 2, 1, 1, ironm)
    th = r.bone('thong', 'fx', (0, 5, 22))
    r.motion(th, 1.6, sway(18, 0, 0))
    r.box(th, -.5, 1, 22, 1, 4, 1, wrap)
    r.box(th, -1, 0, 22, 2, 1, 1, Mat(BONE, mid=4, bevel=False))
    return r


def rune_glyphs():
    return [['..X..', '.XXX.', 'X.X.X', '..X..', '.XXX.', 'X...X'],
            ['X...X', 'XX.XX', 'X.X.X', 'X...X', 'X...X', 'X...X'],
            ['.XXX.', 'X.X.X', '.XXX.', '..X..', '..X..', '.XXX.'],
            ['X.X.X', '.XXX.', '..X..', '.XXX.', 'X.X.X', '..X..'],
            ['XXXX.', 'X...X', 'XXXX.', 'X..X.', 'X...X', 'X...X']]


@prop('bjorn', 'rune_stone', 'stand')
def rune_stone(r):
    """A standing rune stone: a tapering chipped slab leaning a little, five columns of glowing carved runes, moss and
    frost at its foot and three rune lights orbiting slowly."""
    r.bone('fx', 'root', (0, 0, 0))
    W, H = 20, 36
    pts = [(2, 36), (0, 24), (2, 12), (5, 5), (9, 1), (13, 0), (17, 6), (19, 16), (20, 28), (18, 36)]
    m = Mk(W, H, 8).poly(pts).mask()
    sp = Spr(W, H)
    yy, xx = np.mgrid[0:H, 0:W]
    adj = np.zeros((H, W))
    adj[((xx * 3 + yy * 5) % 13 == 0)] -= .5
    sp.layer(m, STONE, R=4, bias=.8, lo=.25, hi=.95, vgrad=.5, adj=adj, ol=STONE[0], light=(-.5, -.5, .6))
    for yy_ in range(H):
        for xx_ in (0, W - 1):
            if m[yy_, xx_]: sp.rgb[yy_, xx_] = STONE[4]
    # chips and cracks
    for (x, y) in [(5, 6), (6, 7), (6, 8), (7, 9), (15, 12), (14, 13), (14, 14), (13, 15), (4, 22), (5, 23), (5, 24)]:
        sp.paint([(x, y)], STONE[1], 0)
    # runes: carved columns, glowing
    gl = rune_glyphs()
    for k, g in enumerate(gl):
        gx, gy = 7 + (k % 2) * 4 - 1, 4 + k * 6
        for j, row in enumerate(g):
            for i, c in enumerate(row):
                if c == 'X':
                    x, y = gx + i, gy + j
                    if 0 <= x < W and 0 <= y < H and m[y, x]:
                        sp.rgb[y, x] = RUNEL if (i + j) % 3 == 0 else RUNE
                        sp.g[y, x] = 1.
                        for (dx, dy) in ((1, 1),):
                            if m[min(H - 1, y + dy), min(W - 1, x + dx)] and sp.g[y + dy, x + dx] == 0: sp.rgb[y + dy, x + dx] = STONE[0]
    # moss up from the foot, in clean clusters
    for (x0, y0, w, h) in [(1, 30, 7, 6), (11, 32, 8, 4), (3, 26, 3, 4), (15, 28, 4, 4)]:
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                if 0 <= x < W and 0 <= y < H and m[y, x] and sp.g[y, x] == 0:
                    sp.rgb[y, x] = MOSS[3 if (x + y) % 4 == 0 else 2 if y > y0 else 4]
    t = r.bone('lean', 'fx', (0, 3, 0))
    r.motion(t, base=(0, 0, 3))
    r.plate(t, sp, 0, 3, 0, 6)
    ground = Mat(FROZEN, mid=3, detail=lambda f, i, j, W_, H_: blot(i, j, 3, 7) * .6, face={**FACE_LV, 'top': .8})
    for (x, z, w, d, h) in [(-12, -9, 24, 18, 2), (-8, -6, 16, 12, 3)]:
        r.box('fx', x, 0, z, w, h, d, ground)
    snow = Mat(ICEB, mid=4, detail=lambda f, i, j, W_, H_: .3 if f == 'top' else 0, face={**FACE_LV, 'top': .8}, bevel=False)
    for (x, z, w, d) in [(-9, 4, 6, 4), (5, -7, 5, 4), (7, 3, 4, 4)]:
        r.box('fx', x, 2, z, w, 1, d, snow)
    stones = Mat(STONE, mid=3, detail=lambda f, i, j, W_, H_: (.8 if f == 'top' else 0) + blot(i, j, 2, 4) * .4)
    for (x, z, w, h, a) in [(-10, -4, 4, 4, 20), (8, 5, 4, 3, -30), (-4, 8, 3, 3, 10)]:
        b = lay(r, f'pb{x}', 'fx', (x, 2, z), (a // 4, a, a // 3))
        r.box(b, x - w / 2, 2, z - w / 2, w, h, w, stones)
    mote = Mat(ICEB, mid=5, face={f: 0 for f in FACE_LV}, glow=1., bevel=False)
    for k in range(3):
        g = r.bone(f'orb{k}', 'fx', (0, 10 + k * 8, 0))
        r.motion(g, 6.0 + k, spin(1, 1, 1 if k % 2 else -1), (0, k * 120, 0))
        mb = r.bone(f'orbb{k}', g, (11, 10 + k * 8, 0))
        r.motion(mb, 2.2 + k * .4, sway(25, 0, k * .3))
        r.box(mb, 10, 10 + k * 8, -1, 2, 2, 2, mote)
    return r


def paw_spr(W, H, pad, toes, claw_len):
    """A bear paw print as a mask (heel pad, five toe pads, claw gouges)."""
    mk = Mk(W, H, 8)
    mk.ellipse(*pad)
    for (cx, cy, rx, ry) in toes:
        mk.ellipse(cx, cy, rx, ry)
    return mk


@prop('bjorn', 'bear_paw', 'ground')
def bear_paw(r):
    """A colossal bear paw stamped into cracked frozen earth: heel pad, five toe pads and five long claw gouges, all sunk and
    glowing rune-blue, ringed with thrown-up frozen clods."""
    r.bone('fx', 'root', (0, 0, 0))
    D = 48
    spr = Spr(D, D)
    yy, xx = np.mgrid[0:D, 0:D]
    c = (D - 1) / 2
    rr = np.hypot(xx - c, yy - c)
    disc = rr <= 23.2
    spr.layer(disc, FROZEN, flat=True, bias=2.0, outline=False)
    # frost on the rim of the disc, in clean blotches
    for k in range(14):
        a = k * math.tau / 14 + .2
        for t in np.linspace(0, 1, 5):
            x = c + math.cos(a) * (20 + t * 2.6)
            y = c + math.sin(a) * (20 + t * 2.6)
            for dx in range(-1, 2):
                xi, yi = int(round(x)) + dx, int(round(y))
                if 0 <= xi < D and 0 <= yi < D and disc[yi, xi]: spr.rgb[yi, xi] = ICEB[4 if (k % 2) else 3]
    # the print
    toes = [(7, 24, 3.6, 4.6), (14, 16, 3.6, 4.8), (24, 13, 4, 5.2), (34, 16, 3.6, 4.8), (41, 24, 3.6, 4.6)]
    pad = (24, 34, 11, 8.2)
    pm = paw_spr(D, D, pad, toes, 7).mask()
    # claws: thin gouges above each toe, fanning outward
    claws = Mk(D, D, 8)
    for (cx, cy, rx, ry) in toes:
        ang = math.atan2(cy - 26, cx - 24)
        bx, by = cx + math.cos(ang) * (ry + .5) * .9, cy - ry * .8
        claws.poly([(cx - .9, cy - ry + 1.5), (cx + .9, cy - ry + 1.5), (cx + math.cos(ang) * 2.0, cy - ry - 7)])
    cm = claws.mask() & disc
    inner = erode(pm)
    spr.layer(pm, ICEB, R=3, bias=-.4, lo=.2, hi=.8, outline=True, ol=FROZEN[0], vgrad=-.5)
    glow = erode(pm, 2)
    spr.paint(list(zip(*np.nonzero(glow)[::-1])), RUNE, 1.)
    spr.paint(list(zip(*np.nonzero(cm & ~pm)[::-1])), FROZEN[0], 0)
    core = erode(pm, 5)
    spr.paint(list(zip(*np.nonzero(core)[::-1])), RUNEL, 1.)
    rim = pm & ~erode(pm)
    spr.paint(list(zip(*np.nonzero(rim)[::-1])), ICEB[2], 0.)
    # cracks radiating from the heel
    for k in range(9):
        a = k * math.tau / 9 + .5
        rad = 19
        px, py = c + math.cos(a) * rad, c + math.sin(a) * rad
        while rad < 23.5:
            xi, yi = int(round(c + math.cos(a) * rad)), int(round(c + math.sin(a) * rad))
            if 0 <= xi < D and 0 <= yi < D and disc[yi, xi] and not pm[yi, xi] and not cm[yi, xi]: spr.rgb[yi, xi] = FROZEN[0]
            rad += .9
            a += (hsh(int(rad * 4), k, 9) - .5) * .35
    r.flatplate('fx', spr, 0, 0, 0)
    clod = Mat(FROZEN, mid=3, detail=lambda f, i, j, W_, H_: (1.2 if f == 'top' else 0) + (blot(i, j, 2, 2) * .5), glow_fn=lambda f, i, j, W_, H_: .0)
    capm = Mat(ICEB, mid=4, bevel=False)
    u1 = r.t.solid(6, 6, 4, clod)
    u2 = r.t.solid(5, 4, 4, clod)
    for k in range(10):
        a = k * 36 + 8
        rad = 21.5
        x, z = math.sin(math.radians(a)) * rad, -math.cos(math.radians(a)) * rad
        big = k % 2 == 0
        w, h = (6, 6) if big else (5, 4)
        b = lay(r, f'clod{k}', 'fx', (x, 0, z), (-(22 + 6 * (k % 3)), a, 0))
        r.add(b, *(u1 if big else u2), x - w / 2, 0, z - 2, w, h, 4)
    return r


def wave_spr(k):
    """The profile of an ice-sea wave (crest curling toward +x, the flight direction after the bone turns)."""
    base = [(0, 28), (0, 20), (5, 15), (10, 9), (15, 5), (20, 2), (25, 0), (30, 1), (33, 4), (34, 8), (33, 11), (30, 11), (27, 9), (24, 10), (23, 14), (25, 19), (29, 23), (33, 26), (34, 28)]
    W, H = int(round(34 * k)) + 1, int(round(28 * k)) + 1
    pts = [(x * k, y * k) for x, y in base]
    m = Mk(W, H, 8).poly(pts).mask()
    sp = Spr(W, H)
    sp.layer(m, ICEB, R=5, bias=1.0, lo=.2, hi=.9, vgrad=.9, ol=ICEB[1], light=(-.3, -.8, .5))
    # long light streaks following the swell
    for off in (4, 8, 12):
        line = [(x * k, (y + off) * k) for x, y in [(1, 22), (5, 17), (10, 11), (15, 7), (20, 4), (25, 2), (29, 3)]]
        lm = Mk(W, H).line(line, .9).mask() & m
        sp.paint(list(zip(*np.nonzero(lm)[::-1])), ICEB[3 if off == 4 else 4], 0)
    # foam teeth along the lip and a foam band at the base
    for (x, y) in [(31, 0), (33, 2), (34, 5), (34, 7), (33, 9), (30, 10), (27, 8), (22, 1), (18, 1), (13, 4), (9, 8), (29, 2), (31, 4)]:
        xi, yi = int(round(x * k)), int(round(y * k))
        if 0 <= xi < W and 0 <= yi < H and m[yi, xi]:
            sp.rgb[yi, xi] = ICEB[5]
            if yi + 1 < H and m[yi + 1, xi]: sp.rgb[yi + 1, xi] = ICEB[4]
    for x in range(0, W):
        for y in range(H - 3, H):
            if m[y, x]:
                top = H - 3 - (1 if x % 5 in (0, 1) else 0) - (1 if x % 7 == 3 else 0)
                sp.rgb[y, x] = ICEB[5] if y >= top else ICEB[4]
    return sp


@prop('bjorn', 'ice_wave', 'stand')
def ice_wave(r):
    """A curling wave of the ice sea frozen mid-crash: three thick swells (tall in the middle) with glassy streaks, foam teeth
    along the lip and ice shards thrown up around, chunks bobbing in front."""
    r.bone('fx', 'root', (0, 0, 0))
    for k, (x, sc) in enumerate([(-14, .72), (0, 1.0), (14, .84)]):
        sp = wave_spr(sc)
        b = lay(r, f'w{k}', 'fx', (x, 0, 2 - 3 * (k == 1)), (0, 90, 0))
        r.motion(r.bone(f'ws{k}', b, (x, 0, 2 - 3 * (k == 1))), 3.0 + k * .5, sway(1.4, 0, k * .3), (0, 0, 0))
        u, v = r.t.plate(sp, 14)
        r.add(f'ws{k}', u, v, x - sp.w / 2, 0, (2 - 3 * (k == 1)) - 7, sp.w, sp.h, 14)
        clear_faces(r, u, v, sp.w, sp.h, 14)
    shard = Mat(ICEB, mid=3, detail=lambda f, i, j, W, H: (.9 if f in ('front', 'left') else -.4 if f == 'right' else 0) + (1.2 if j == 0 else 0), vgrad=.5)
    su = r.t.solid(3, 8, 3, shard)
    su2 = r.t.solid(2, 5, 2, shard)
    for k, (x, z, a, tz, big) in enumerate([(-15, -4, 20, -25, 1), (-6, -14, 90, 20, 0), (7, -13, 160, -18, 1), (16, -3, 200, 22, 0), (-3, 14, 250, -28, 1), (12, 11, 310, 16, 0)]):
        b = lay(r, f'sh{k}', 'fx', (x, 0, z), (tz * .5, a, tz))
        reuse(r, b, *(su if big else su2), x - (1.5 if big else 1), 0, z - (1.5 if big else 1), 3 if big else 2, 8 if big else 5, 3 if big else 2)
    chunk = Mat(ICEB, mid=4, detail=lambda f, i, j, W, H: (.5 if f == 'top' else -.3 if f == 'bottom' else 0), vgrad=.3)
    cu = r.t.solid(3, 3, 3, chunk)
    for k, (x, up, z, d) in enumerate([(-8, 3, -18, 2.4), (2, 2, -21, 2.9), (11, 4, -17, 2.6), (-14, 5, -10, 3.2)]):
        b = r.bone(f'ch{k}', 'fx', (x, up, z))
        r.motion(b, d, sway(12, 0, k * .25), (0, k * 40, 0))
        r.add(b, *cu, x - 1.5, up, z - 1.5, 3, 3, 3)
    return r


@prop('bjorn', 'ghost_bear', 'stand')
def ghost_bear(r):
    """A roaring spectral bear rising from the floor: a wisp of a body that thickens into broad shoulders and a hump, raised
    forepaws with bright claws, a snarling muzzle with a swinging jaw and long fangs, ear tufts, a ridge of fur spikes and
    runes burning along its flanks. Rune-blue and mostly luminous."""
    r.bone('fx', 'root', (0, 0, 0))

    def fur(rim):
        def d(f, i, j, W, H):
            x = 0
            if f in ('front', 'back', 'left', 'right'):
                if (i + (j // 2)) % 4 == 0: x -= .8
                if j % 5 == 0: x += .5
            if f == 'top': x += .8
            if f == 'bottom': x -= .8
            return x
        return Mat(GHOST, mid=3, detail=d, vgrad=.5, glow=.12, glow_fn=lambda f, i, j, W, H: rim if (i == 0 or j == 0 or i == W - 1 or j == H - 1) else .1, bevel=False)
    body = fur(.4)
    # the wisp of the lower body, flowing
    chain(r, 'fx', 'wisp', (0, 0, 3), 0, [(3, 3), (5, 3), (7, 3), (9, 3), (12, 3), (14, 2)], [0, 0, 0, 0, 0, 0], lambda k: fur(.35), plane='x', anim=lambda k, n: (3.0 + k * .4, sway(3 + k * 2.2, 2, k * .17)))
    r.box('fx', -11, 16, -6, 22, 12, 15, body)                # shoulders
    r.box('fx', -8, 28, -2, 16, 5, 11, fur(.4))               # hump
    def runes(f, i, j, W, H):
        base = body(f, i, j, W, H)
        if f in ('left', 'right'):
            gl = ['..X..', '.XXX.', 'X.X.X', '..X..', '.XXX.']
            ox, oy = W // 2 - 2, 3
            if 0 <= i - ox < 5 and 0 <= j - oy < 5 and gl[j - oy][i - ox] == 'X': return GHOST[5], 1.
        return base
    u, v = r.t.solid(22, 12, 15, runes)
    r.add('fx', u, v, -11, 16, -6, 22, 12, 15) if False else None
    # head
    r.box('fx', -7, 24, -18, 14, 11, 12, fur(.45))
    r.box('fx', -6, 33, -20, 12, 2, 3, fur(.5))               # brow
    r.box('fx', -4, 25, -28, 8, 5, 10, fur(.45))                # muzzle
    r.box('fx', -2, 28, -30, 4, 3, 2, Mat(GHOST, mid=1, vgrad=0, bevel=False))   # nose
    eye = Mat(GHOST, mid=5, face={f: 0 for f in FACE_LV}, glow=1., bevel=False)
    for sgn in (-1, 1):
        r.box('fx', sgn * 4.5 - 1, 30, -19, 2, 2, 1, eye)
        r.box('fx', sgn * 6 - 1.5, 35, -12, 3, 3, 2, fur(.45))     # ears
        r.box('fx', sgn * 3 - .5, 22, -27, 1, 4, 1, Mat(GHOST, mid=5, face={f: 0 for f in FACE_LV}, glow=.9, bevel=False))   # upper fangs
    jaw = r.bone('jaw', 'fx', (0, 26, -18))
    r.motion(jaw, 1.8, sway(9, 0, 0), (22, 0, 0))
    r.box(jaw, -3, 22, -27, 6, 3, 10, fur(.4))
    for sgn in (-1, 1):
        r.box(jaw, sgn * 2.5 - .5, 25, -27, 1, 3, 1, Mat(GHOST, mid=5, face={f: 0 for f in FACE_LV}, glow=.9, bevel=False))
    # forepaws raised
    claw = Mat(GHOST, mid=5, face={f: 0 for f in FACE_LV}, glow=1., bevel=False)
    for sgn in (-1, 1):
        a = r.bone(f'arm{sgn}', 'fx', (sgn * 14, 26, -3))
        r.motion(a, 2.2, sway(6, 0, .2 if sgn > 0 else .6), (-48, 0, sgn * 14))
        r.box(a, sgn * 14 - 3, 13, -6, 6, 13, 6, fur(.4))
        for k in (-1, 0, 1):
            r.box(a, sgn * 14 + k * 2 - .5, 9, -6, 1, 4, 1, claw)
    # spikes of fur along the back
    for k, z in enumerate((-6, -1, 4, 9)):
        b = lay(r, f'rid{k}', 'fx', (0, 31, z), (30 + k * 4, 0, 0))
        r.box(b, -1, 31, z - 1, 2, 5, 2, fur(.5))
    return r


SHB = ramp('0c1c3a', '1c3a78', '2e5ca8', '4a82d0', '7ab0ee', 'b8d8ff')


@prop('bjorn', 'shield', 'stand')
def shield(r):
    """A round viking shield planted on its spike: vertical oak planks painted deep blue, an iron rim studded with rivets, a
    domed iron boss and a bone-white bear-paw emblem, braced from behind."""
    r.bone('fx', 'root', (0, 0, 0))
    D = 26
    c = (D - 1) / 2
    yy, xx = np.mgrid[0:D, 0:D]
    rr = np.hypot(xx - c, yy - c)
    disc = rr <= 12.9
    sp = Spr(D, D)
    adj = np.zeros((D, D))
    adj[(xx % 6 == 0)] -= .9                       # plank seams
    adj[(xx % 6 == 1)] += .3
    sp.layer(disc, SHB, R=5, bias=.5, lo=.25, hi=.95, vgrad=.4, adj=adj, ol=SHB[0], light=(-.4, -.6, .65))
    rim = disc & (rr > 10.4)
    sp.layer(rim, IRONB, R=2, bias=1.4, lo=.3, hi=.95, vgrad=.5, ol=IRONB[0])
    for k in range(12):
        a = k * math.tau / 12
        x, y = int(round(c + math.cos(a) * 11.6)), int(round(c + math.sin(a) * 11.6))
        sp.paint([(x, y)], IRONB[5], 0)
    # emblem: a bear paw, bone white
    for (cx, cy, rx, ry) in [(c, c + 3.5, 4.3, 3.2)]:
        pm = Mk(D, D, 8).ellipse(cx, cy, rx, ry)
        for (tx, ty) in [(-5.6, -1.4), (-2.2, -4.4), (2.2, -4.4), (5.6, -1.4)]:
            pm.ellipse(cx + tx, cy + ty, 1.7, 2.1)
        mm = pm.mask() & (rr < 10.4)
        sp.layer(mm, BONE, flat=True, bias=3.4, outline=False)
        sp.paint(list(zip(*np.nonzero(mm & ~erode(mm))[::-1])), BONE[2], 0)
    # centre boss painted as a ring (the 3D dome sits over it)
    boss = rr <= 3.8
    sp.layer(boss, IRONB, R=3, bias=1.5, lo=.3, hi=.95, ol=IRONB[1])
    r.slab('fx', sp, 0, 3, 0, n=3, inset=1)
    ironm = Mat(IRONB, mid=3, detail=lambda f, i, j, W, H: (.8 if f in ('top', 'front') and (i == 0 or j == 0) else 0), vgrad=.4)
    r.box('fx', -3, 13 - 3 + 3, -3.5, 6, 6, 2, ironm)
    r.box('fx', -2, 13 - 2 + 3, -4.5, 4, 4, 1, Mat(IRONB, mid=4, vgrad=.3))
    r.box('fx', -1, 2, -.5, 2, 5, 2, Mat(IRONB, mid=3, vgrad=.4))
    wood = Mat(WOOD, mid=3, detail=lambda f, i, j, W, H: (-.6 if (i + j) % 5 == 0 else 0), vgrad=.2, bevel=False)
    for sgn in (-1, 1):
        b = lay(r, f'brace{sgn}', 'fx', (sgn * 4, 14, 3), (-28, 0, sgn * 10))
        r.box(b, sgn * 4 - .5, 0, 3, 2, 16, 2, wood)
    return r


@prop('bjorn', 'spear', 'fly')
def spear(r):
    """A runic spear, point first (-z): a broad leaf-shaped steel head with a raised midrib, an iron socket, an oak shaft carved
    with glowing gold runes, a pale wolf-fur tassel and an iron butt cap."""
    r.bone('fx', 'root', (0, 0, 0))
    steel = lambda k: Mat(IRONB, mid=4, detail=lambda f, i, j, W, H: (.8 if f in ('front', 'top', 'left') else -.3) + (.6 if k < 3 else 0), vgrad=.3, bevel=False)
    prof = [(1, 0), (3, 2), (6, 4), (8, 6), (10, 8), (11, 10), (11, 12), (10, 14), (8, 16), (5, 18)]
    z0 = -22
    for k, (w, dz) in enumerate(prof):
        r.box('fx', -w / 2, 5.5, z0 + dz, w, 1, 2, steel(k))
        r.box('fx', -.5, 5, z0 + dz, 1, 2, 2, Mat(IRONB, mid=5, detail=lambda f, i, j, W, H: .5 if f == 'top' else 0, bevel=False))
    iron = Mat(IRONB, mid=3, vgrad=.4)
    r.box('fx', -2, 4.5, z0 + 19, 4, 3, 3, iron)
    r.box('fx', -2.5, 4, z0 + 22, 5, 4, 1, iron)

    def rune(f, i, j, W, H):
        base = (.5 if f in ('top', 'left') else -.4) + (-.7 if (i * 3 + j) % 7 == 0 else 0)
        if f in ('top', 'left', 'right') and (i % 4 == 1 or i % 4 == 2) and j == H // 2 and 3 <= i < W - 3: return AMBER[5], 1.
        return Mat(WOOD, mid=3, detail=lambda *_: base, vgrad=0, bevel=False)(f, i, j, W, H)
    r.box('fx', -1, 5, z0 + 23, 2, 2, 20, rune)
    fur = Mat(ramp('3a3640', '5a5662', '807c8a', 'aaa6b2', 'd0ccd6', 'f0eef4'), mid=3, detail=lambda f, i, j, W, H: (.6 if j % 2 == 0 else -.3), vgrad=.4, bevel=False)
    for k, (x, n, d) in enumerate([(-2, 7, 1.4), (0, 9, 1.7), (2, 7, 1.5)]):
        b = r.bone(f'fur{k}', 'fx', (x, 6, z0 + 23))
        r.motion(b, d, sway(16, 0, k * .2))
        r.box(b, x - .5, 6 - n, z0 + 23, 1, n, 2, fur)
    r.box('fx', -1.5, 4.5, z0 + 43, 3, 3, 2, iron)
    r.box('fx', -.5, 5.5, z0 + 45, 1, 1, 2, iron)
    return r
