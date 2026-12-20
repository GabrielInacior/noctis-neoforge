"""Mobs 17: the creature painter.  Patches tools/bosses.py's Rig.paint / Rig.save so that creatures

  * can be painted on a finer atlas (SS = 2 gives a 512x512 skin; PactModel normalises UVs by 256, so the same boxes then carry 2x2 texels
    per model unit and a boss scaled 1.5 no longer stretches every texel to 1.5/16 of a block),
  * get a second layer of detail on top of the old per-material grain (mid-scale blotches, folds, veins, plate seams, cracks, stains, thread),
  * can carry hand-placed MARKS (wounds, brands, stitches, banners, battle damage) that live in tools/mob17_marks*.py.

Nothing here changes a rig: boxes, UV offsets, bones and clips are exactly what the original generators authored.  The old generators still
run first (generate.py); tools/mob17_build.py then rebuilds the same rigs through this painter and rewrites bbmodel + PNG + glow PNG.

    import mob17_paint as P; P.install(); ... r = B.boss_fn(); r.save()
"""
import base64, io, json, math, sys, zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bosses as B
from bosses import Mat, Lit, Face, rgb, shade, blend, lum, hsh, q, FACE_LVL, SIDES, PATS, KIND, DIRTY, Image

SS = {}          # rig name -> supersampling (1 or 2)
MARKS = {}       # rig name -> [(bone, nth, faces, fn)]
CUR = ['']   # name of the rig being painted
AUTO = []    # functions (rig name, spec, face, FineFace) -> None: family marks (each one checks the rig name itself)
STRENGTH = 1.9   # global scale of the extra layer (review knob)


def ss_of(name): return SS.get(name, 1)


# ------------------------------------------------------------------ noise kit (deterministic, no numpy)

def h2(x, y, s):
    n = (int(x) * 374761393 + int(y) * 668265263 + int(s) * 2147483647) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65536.


def vn(x, y, s):
    """Smooth value noise in [0, 1)."""
    xi, yi = math.floor(x), math.floor(y)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = h2(xi, yi, s), h2(xi + 1, yi, s)
    c, d = h2(xi, yi + 1, s), h2(xi + 1, yi + 1, s)
    return (a + (b - a) * fx) + ((c + (d - c) * fx) - (a + (b - a) * fx)) * fy


def fbm(x, y, s):
    return vn(x, y, s) * .62 + vn(x * 2.1 + 5, y * 2.1 + 3, s + 1) * .38


def ridge(x, y, s):
    """Distance-like value that is small along a wandering line."""
    return abs(vn(x, y, s) - .5)


# ------------------------------------------------------------------ the extra layer

def extra(m, k, f, i, j, A, C, ss, s, salt):
    """(level delta, tint or None) from the fine texel (i, j) of a face whose logical size is A x C."""
    U, V = (i + .5) / ss, (j + .5) / ss
    side = f in SIDES
    big = A * C >= 30
    S = s + salt
    g = m.o.get('grain', 1.0) * (1.7 if lum(m.base) < 50 else 1.35 if lum(m.base) < 85 else 1.)
    d, tint = 0., None
    fine = h2(i, j, S + 11)
    r = V / max(1, C)
    low = vn(U * .42, V * .42, S)
    mid = vn(U * 1.05 + 9, V * 1.05, S + 4)
    if k in ('skin', 'flesh', 'hide'):
        d += (low - .5) * 1.5 + (mid - .5) * .55
        if big and ridge(U * .65 + 3, V * .65, S + 9) < .022:
            tint = (m.o.get('vein', '5a3a72') if k != 'flesh' else '7a1a2a', .5)
        elif low > .74: tint = (m.o.get('bruise', '4a3a6a'), .28)
        elif low < .22 and k == 'skin': tint = ('9a9a58', .2)
        if fine > .965: d -= .9
        elif fine < .02: d += .7
        if k == 'hide' and side and (V * 1.6 + vn(U * .5, 1, S) * 2.4) % 3 < .3: d -= .8
    elif k in ('cloth',):
        if side and A >= 3:
            ph = U * .43 + (vn(V * .27, 1.7, S) - .5) * 1.25
            d += math.sin(ph * 6.2832) * .75
        if ss > 1: d += (((i + j) & 1) * .2 - .1)
        else: d += (((i + j) & 1) * .12 - .06)
        if low > .72: d += .5
        elif low < .24: d -= .45
        if side and r > .55 and mid > .6: tint = (m.o.get('dirt', '3b2c22'), .12 + .3 * (r - .55))
        if side and A >= 7 and abs(U - A / 2 + .5) < .6 / ss * 1.1 and C >= 5:
            d -= .7 if (int(V * ss) // max(1, ss)) % 2 == 0 else -.2
        if f == 'front' and side and C >= 8 and abs(V - C * .55) < .5 / ss + .08 and h2(int(U * 2), 4, S) > .4: d -= .6
    elif k in ('fur', 'hair'):
        d += (vn(U * .9, V * .3, S) - .5) * 1.1
        st = h2(i // max(1, ss * 1), j // (2 * ss), S + 3)
        if st < .22: d -= .55
        elif st > .88: d += .5
        if low > .78: tint = (m.o.get('patch', 'd8cfc0'), .16)
        elif low < .18: tint = ('1a1228', .2)
    elif k == 'leather':
        if big and B.vgap(i, j, S, int(5 * ss)) < .5 * ss: d -= .9
        if h2(i, j // 2, S + 2) > .955: d += .8
        d += (low - .5) * .9
        if side and A >= 5 and C >= 5 and (V < 1.3 or V > C - 1.3) and int(U * 2) % 2 == 0 and 1 <= U <= A - 1: d += .7
    elif k in ('metal',):
        if side and C >= 6:
            pr = 4 + (S % 2)
            row = V % pr
            if row < .5 / ss + .25: d += .7
            elif row > pr - .5 / ss - .25: d -= 1.0
            if A >= 5 and ((int(V // pr) + S) % 2) == 0 and (U < 1.0 or U > A - 1.0) and abs(row - pr / 2) < .55: d += 1.3
        d += (h2(0, j, S + 7) - .5) * .5
        if (i * 3 + j * 5 + S) % (11 * ss) == 0 and h2(i, j, S + 3) > .5: d += .9
        if r > .5 and mid > .6 and lum(m.base) < 170: tint = ('8a4a2a', .26 + .25 * (r - .5))
        if low > .8: d += .4
    elif k == 'gold':
        d += (low - .5) * .8
        if h2(i, j, S + 1) > .96: d += .9
        elif h2(i, j, S + 2) < .04: d -= .8
    elif k == 'bone':
        d += (low - .5) * .9
        if h2(i, j // 3, S + 5) < .1: d -= .5
        if big and B.vgap(i, j, S + 3, int(6 * ss)) < .38 * ss: d -= 1.3
        if mid > .7: tint = ('8a7050', .24)
        if fine > .97: d -= .9
        if side and (V < .7 or V > C - .7): tint = ('9a7e58', .22)
    elif k == 'stone':
        d += (low - .5) * 1.1 + (mid - .5) * .5
        if f in SIDES and C >= 6 and (V * .5 + vn(U * .2, 1, S) * 1.2) % 2 < .22: d -= .6
        if big and B.vgap(i, j, S + 1, int(6 * ss)) < .4 * ss: d -= 1.3
        if mid > .72: tint = (m.o.get('moss', '3a4a2a') if m.o.get('moss') else '2a2226', .22)
    elif k in ('glass', 'porcelain'):
        d += (low - .5) * .8
        if fine > .975: d += 1.0
        if k == 'glass' and ridge(U * .5 + (V * .3), V * .5, S + 2) < .02: d += .9
    elif k == 'membrane':
        d += (low - .5) * .8
        if big and ridge(U * .55, V * .55 + U * .1, S + 6) < .03: tint = (m.o.get('vein', '3a0612'), .5)
        if fine > .975: d += .5
    elif k == 'wood':
        d += ((vn(U * 1.6, V * .22, S) - .5) * 1.1)
        if fine > .97: d -= .9
    else:
        d += (low - .5) * .7 + (mid - .5) * .3
    return d * g * STRENGTH, tint


# ------------------------------------------------------------------ the painter

def edge_level(f, i, j, FA, FC, ss, A, C):
    """Rim light, shade and form gradient for one fine texel (replaces the 1x rules of Rig.paint)."""
    lvl = FACE_LVL[f]
    if f in SIDES:
        if C >= 3:
            if j < ss: lvl += .9
            elif j >= FC - ss: lvl += -.8
            if C >= 6: lvl += .5 - 1.0 * j / max(1, FC - 1)
        if A >= 4 and f in ('front', 'back'):
            if i < ss: lvl += .4
            elif i >= FA - ss: lvl += -.4
    elif A >= 3 and C >= 3:
        if i < ss or j < ss: lvl += .5
        elif i >= FA - ss or j >= FC - ss: lvl += -.4
    return lvl


class FineFace(Face):
    """A Face whose logical pixels are ss x ss texels.  Decos written for 1x keep working (w and h stay logical); marks may also
    paint single texels with fpx / fline (fine coordinates, F.fw x F.fh).  protect: never cover a glowing texel unless the paint glows too."""
    protect = False


    def __init__(self, img, x0, y0, w, h, mat, glow, f, seed, ss, salt):
        super().__init__(img, x0 * ss, y0 * ss, w, h, mat, glow, f, seed)
        self.ss, self.salt = ss, salt
        self.fw, self.fh = w * ss, h * ss
        self.kind = mat.o.get('kind') or KIND.get(mat.pat, 'skin')

    def _tex(self, m, lvl, fi, fj):
        k = m.o.get('kind') or KIND.get(m.pat, 'skin')
        if m.emit: return shade(m.base, q(lvl)), None
        d, tint = extra(m, k, self.f, fi, fj, self.w, self.h, self.ss, self.seed, self.salt)
        if CUR[0].startswith('npc_') and k in ('skin', 'hair'): d, tint = d * .3, None
        o, t2 = B.micro(m, self.f, fi // self.ss, fj // self.ss, self.w, self.h, self.seed, True)
        c = shade(m.base, q(lvl + d * .8 + o * (.8 if self.ss > 1 else 1)))
        t = tint or t2
        return (blend(c, *t) if t else c), None

    def col_at(self, c, fi, fj):
        if isinstance(c, (int, float)): return self._tex(self.mat, c, fi, fj)[0]
        if isinstance(c, Mat): return self._tex(c, 0, fi, fj)[0]
        if isinstance(c, tuple) and len(c) == 2 and isinstance(c[0], Mat): return self._tex(c[0], c[1], fi, fj)[0]
        return rgb(c)

    def fpx(self, fi, fj, c, keep=False):
        if fi < 0: fi += self.fw
        if fj < 0: fj += self.fh
        if not (0 <= fi < self.fw and 0 <= fj < self.fh): return
        p = (self.x0 + fi, self.y0 + fj)
        if keep and self.img.getpixel(p)[3] == 0: return
        if self.protect and self.glow is not None and self.glow.getpixel(p)[3] and not (c is not None and self.emits(c)): return   # family marks never cover a lit texel
        col = (0, 0, 0, 0) if c is None else self.col_at(c, fi, fj) + (255,)
        self.img.putpixel(p, col)
        if self.glow is not None: self.glow.putpixel(p, col if c is not None and self.emits(c) else (0, 0, 0, 0))

    def px(self, i, j, c, keep=False):
        if i < 0: i += self.w
        if j < 0: j += self.h
        if not (0 <= i < self.w and 0 <= j < self.h): return
        for a in range(self.ss):
            for b in range(self.ss): self.fpx(i * self.ss + a, j * self.ss + b, c, keep)

    def rect(self, i, j, w, h, c, keep=False):
        for a in range(w):
            for b in range(h): self.px(i + a, j + b, c, keep)

    def frect(self, fi, fj, w, h, c, keep=False):
        for a in range(w):
            for b in range(h): self.fpx(fi + a, fj + b, c, keep)

    def fline(self, a, b, c, keep=False):
        (x0, y0), (x1, y1) = a, b
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for t in range(n + 1): self.fpx(round(x0 + (x1 - x0) * t / n), round(y0 + (y1 - y0) * t / n), c, keep)

    def lvl(self, i, j, d):
        for a in range(self.ss):
            for b in range(self.ss): self.flvl(i * self.ss + a, j * self.ss + b, d)

    def flvl(self, fi, fj, d):
        if not (0 <= fi < self.fw and 0 <= fj < self.fh): return
        p = (self.x0 + fi, self.y0 + fj)
        r, g, b, a = self.img.getpixel(p)
        if a:
            c = shade((r, g, b), d) + (255,)
            self.img.putpixel(p, c)
            if self.glow is not None and self.glow.getpixel(p)[3]: self.glow.putpixel(p, c)


def paint17(self, tex, regions, sp):
    CUR[0] = self.name
    ss = ss_of(self.name)
    salt = zlib.crc32(self.name.encode()) & 0xffff
    m, (w, h, d) = sp['mat'], sp['size']
    seed = int(sp['frm'][0] * 3 + sp['frm'][1] * 7 + sp['frm'][2] * 5) & 7
    kind = m.o.get('kind') or KIND.get(m.pat, 'skin')
    for f, (X, Y, A, C) in regions.items():
        cache = {}
        for fi in range(A * ss):
            for fj in range(C * ss):
                li, lj = fi // ss, fj // ss
                if (li, lj) not in cache: cache[(li, lj)] = PATS[m.pat](m, f, li, lj, A, C, seed)
                r = cache[(li, lj)]
                if r is None: continue
                dl, col = r[:2]
                if col: c = rgb(col)
                else:
                    lvl = edge_level(f, fi, fj, A * ss, C * ss, ss, A, C)
                    md, tint = B.micro(m, f, li, lj, A, C, seed)
                    ex, t2 = (0., None) if m.emit else extra(m, kind, f, fi, fj, A, C, ss, seed, salt)
                    if self.name.startswith('npc_') and kind in ('skin', 'hair'): ex, t2 = ex * .3, None     # faces of the townsfolk are drawn by hand
                    c = shade(m.base, q(lvl + dl + md * (.8 if ss > 1 else 1) + ex))
                    tint = tint or t2
                    if tint: c = blend(c, *tint)
                P = (X * ss + fi, Y * ss + fj)
                tex.putpixel(P, c + (255,))
                if m.emit or isinstance(col, Lit) or (len(r) > 2 and r[2]): self.glow.putpixel(P, c + (255,))
    if sp['deco']:
        for f, fn in sp['deco'].items():
            X, Y, A, C = regions[f]
            fn(FineFace(tex, X, Y, A, C, m, self.glow, f, seed, ss, salt))
    for fn in AUTO:
        for f, (X, Y, A, C) in regions.items():
            FF = FineFace(tex, X, Y, A, C, m, self.glow, f, seed, ss, salt)
            FF.protect = True
            fn(self.name, sp, f, FF)
    for (bone, nth, faces, fn) in MARKS.get(self.name, []):
        if bone == sp['bone'] and nth == sp.get('nth'):
            for f in (faces or regions):
                X, Y, A, C = regions[f]
                fn(FineFace(tex, X, Y, A, C, m, self.glow, f, seed, ss, salt), f)


def save17(self, write=True):
    """Rig.save with a supersampled atlas.  Same layout, same cubes, same bbmodel; the texture is 256*SS wide."""
    assert 'head' in self.bones and 'body' in self.bones
    ss = ss_of(self.name)
    N = 256 * ss
    tex = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    self.glow = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    marked = {(b, n) for (b, n, _, _) in MARKS.get(self.name, [])}
    count = {}
    for sp in self.specs:
        sp['nth'] = count.get(sp['bone'], 0)
        count[sp['bone']] = sp['nth'] + 1
    uvs, order = {}, []
    for k, sp in enumerate(self.specs):
        w, h, d = sp['size']
        uniq = sp['deco'] is not None or (sp['bone'], sp['nth']) in marked
        key = (sp['mat'].name, w, h, d) if not uniq else ('deco', k)
        sp['key'] = key
        if key not in uvs: uvs[key] = None; order.append((key, sp))
    order.sort(key=lambda e: (-(e[1]['size'][1] + e[1]['size'][2]), -2 * (e[1]['size'][0] + e[1]['size'][2])))
    x = y = rowh = 0
    used = [[False] * 256 for _ in range(256)]
    for key, sp in order:
        w, h, d = sp['size']
        W, H = 2 * (w + d), h + d
        if x + W > 256: x, y, rowh = 0, y + rowh + 1, 0
        assert y + H <= 256 and W <= 256, (self.name, 'texture full')
        uvs[key] = (x, y)
        u, v = x, y
        regions = {'top': (u + d, v, w, d), 'bottom': (u + d + w, v, w, d), 'left': (u, v + d, d, h),
                   'front': (u + d, v + d, w, h), 'right': (u + d + w, v + d, d, h), 'back': (u + 2 * d + w, v + d, w, h)}
        for X, Y, A, C in regions.values():
            for i in range(A):
                for j in range(C):
                    assert not used[Y + j][X + i], (self.name, 'uv overlap', key)
                    used[Y + j][X + i] = True
        self.paint(tex, regions, sp)
        x += W + 1
        rowh = max(rowh, H)
    el = []
    for k, sp in enumerate(self.specs):
        w, h, d = sp['size']
        u, v = uvs[sp['key']]
        faces = {a: {'uv': b, 'texture': 0} for a, b in zip(
            ['north', 'east', 'south', 'west', 'up', 'down'],
            [[u + d, v + d, u + d + w, v + d + h], [u, v + d, u + d, v + d + h], [u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h],
             [u + d + w, v + d, u + 2 * d + w, v + d + h], [u + d + w, v + d, u + d, v], [u + d + 2 * w, v, u + d + w, v + d]])}
        obj = dict(name=f"{sp['bone']}_{k}", type='cube', uuid=self.uid(), origin=self.bones[sp['bone']]['origin'],
                   box_uv=True, uv_offset=[u, v], faces=faces, rotation=[0, 0, 0], color=k % 8,
                   **{'from': sp['frm'], 'to': sp['to']})
        self.bones[sp['bone']]['children'].append(obj['uuid'])
        el.append(obj)
    buf = io.BytesIO()
    tex.save(buf, 'PNG')
    n = self.name
    obj = dict(meta=dict(format_version='4.10', model_format='free', box_uv=True), name=n,
               resolution=dict(width=256, height=256), elements=el, outliner=self.outline, animations=self.anims,
               textures=[dict(name=n + '.png', id='0', uuid=self.uid(), width=N, height=N, uv_width=256,
                              uv_height=256, relative_path=n + '.png',
                              source='data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode(), internal=True)])
    self.tex = tex
    if write:
        (B.BB / (n + '.bbmodel')).write_text(json.dumps(obj))
        gp = B.ASSETS / 'textures/entity' / (n + '_glow.png')
        if self.glow.getbbox(): gp.parent.mkdir(parents=True, exist_ok=True); self.glow.save(gp)
        elif gp.exists(): gp.unlink()
        pp = B.ASSETS / 'textures/entity' / (n + '.png')
        pp.parent.mkdir(parents=True, exist_ok=True)
        tex.save(pp)
    lit_px = sum(self.glow.getchannel('A').histogram()[1:])
    print(f"{n}: {len(el)} cubes, SS {ss}, glow px {lit_px}")


_installed = False


def install():
    global _installed
    if _installed: return
    _installed = True
    B.Rig.paint = paint17
    B.Rig.save = save17
