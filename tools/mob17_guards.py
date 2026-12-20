"""Mobs 17: the clan guards, kings and the Gehena house guards (nightwing / direwolf / dawnwarden, _guard0..2 and stages 2 and 3).

These models come from tools/forge_art2.py (kept as an optional generator: --recreate-models).  Their atlases are hand-tuned, so this does not
repaint them.  It reads the committed bbmodel, finds every box face on the atlas and adds, in place:
  * wear: low-frequency light and shadow, a lit top-left rim and a shaded bottom-right rim on every face of 3 texels or more;
  * the mark of the role on the torso, the back and the face (Vanguard a shield and a ward scar, Ember Shot a bandolier and a target
    ring, Hexweaver a rune circle and an ink-stained hand), and an elite mark for stage 2 and the king's crown scars for stage 3.
Idempotent: the bbmodel carries a 'mob17' marker after the pass, so a second run is a no-op.  generate.py runs it last, after
forge_art2.py (which only runs with --recreate-models and writes unmarked bbmodels).

    python tools/mob17_guards.py [--out DIR]
"""
import base64, io, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bosses as B
import mob17_paint as P
import mob17_lib as L
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BB = ROOT / 'blockbench'
ASSETS = ROOT / 'src/main/resources/assets/noctis'
FAM = {'nightwing': dict(acc='ae2248', edge='89617a', glow='ff3755', ink='1a0a10'),
       'direwolf': dict(acc='426887', edge='8791a3', glow='59eaff', ink='0a1018'),
       'dawnwarden': dict(acc='905324', edge='718389', glow='ffcb4c', ink='181008')}
ROLES = {0: 'Vanguard', 1: 'Ember Shot', 2: 'Hexweaver'}


def faces(e):
    a, b, c = e['from']; x, y, z = e['to']
    w, h, d = round(x - a), round(y - b), round(z - c)
    u, v = e['uv_offset']
    return dict(right=(u, v + d, d, h), front=(u + d, v + d, w, h), left=(u + d + w, v + d, d, h), back=(u + 2 * d + w, v + d, w, h),
                top=(u + d, v, w, d), bottom=(u + d + w, v, w, d)), (w, h, d)


class Plain:
    name, base, pat, emit = 'g', '888888', 'plain', False
    o = {}


def wear(F, seed):
    A, C = F.fw, F.fh
    if min(A, C) == 2:                                                    # a strip of wing membrane: a vein down its lit edge, a fold at the tip
        for j in range(C):
            F.flvl(0, j, -.5 + .35 * P.h2(j, 3, seed)); F.flvl(1, j, .25 * (P.h2(j, 9, seed) - .5))
        for i in range(A): F.flvl(i, C - 1, -.7)
        return
    for j in range(C):
        for i in range(A):
            n = P.vn(i * .5 + 3, j * .5 + 7, seed) - .5
            d = n * 1.0
            if i == 0 or j == 0: d += .55                                 # lit rim, top and left
            if i == A - 1 or j == C - 1: d -= .75                        # shaded rim, bottom and right
            if P.h2(i, j, seed + 5) > .93: d -= .5                       # a scuff
            F.flvl(i, j, d)


def marks(name, fam, role, stage, idx, e, size, F, f):
    c = FAM[fam]
    acc, edge, ink = c['acc'], c['edge'], c['ink']
    w, h, d = size
    n = e['name'].split('_')[0]
    on = (idx['torso'] == e['name'])
    if on and f == 'front' and w >= 8 and h >= 5:
        if role == 0: L.glyph(F, 'gate', .5, .5, edge, 1, edge=ink)          # ward / shield
        elif role == 1:
            L.line(F, (0, .15), (1, .95), '3a2a1c'); L.line(F, (.0, .25), (1, 1.0), '5a4430')   # bandolier
            for k in range(3): L.dot(F, .2 + .25 * k, .3 + .27 * k, acc)
        elif role == 2: L.glyph(F, 'rune_c', .5, .5, acc, 1, edge=ink)
        elif stage == 2: L.glyph(F, 'star', .5, .5, edge, 1, edge=ink)
        elif stage == 3: L.glyph(F, 'sun' if fam == 'dawnwarden' else 'crescent' if fam == 'direwolf' else 'drop', .5, .5, c['glow'], 1, edge=ink)
    elif on and f == 'back' and w >= 8:
        if role == 0: L.rivets(F, .2, 3, edge, ink, 1); L.crease(F, .55)
        elif role == 1: L.rect(F, 1, 1, 3, 4, '3a2a1c'); L.rivets(F, .2, 2, edge, ink, 1)   # quiver strap
        elif role == 2: L.glyph(F, 'ring', .5, .45, acc, 1)
        else: L.crack(F, .5, 0, 7, ink, drift=(.1, 1))
    elif n == 'head' and f == 'front' and w >= 7 and h >= 7:
        if role == 0: L.scar(F, (.2, .2), (.34, .75), c='c8b0a8', edge=ink, amp=.15)
        elif role == 1: L.scar(F, (.72, .3), (.86, .7), c='c8b0a8', edge=ink, amp=.15)
        elif role == 2: L.dot(F, .5, .12, acc)
        elif stage == 3: L.scar(F, (.2, .2), (.4, .8), c='c8b0a8', edge=ink, amp=.2); L.scar(F, (.7, .3), (.85, .8), c='c8b0a8', edge=ink, amp=.2)


def run(out=None):
    outbb = (out / 'blockbench') if out else BB
    outas = (out / 'assets/textures/entity') if out else (ASSETS / 'textures/entity')
    outbb.mkdir(parents=True, exist_ok=True); outas.mkdir(parents=True, exist_ok=True)
    done = []
    for fam in FAM:
        names = [f'{fam}_guard{r}' for r in range(3)] + [fam + '2', fam + '3']
        for name in names:
            role = int(name[-1]) if '_guard' in name else -1
            stage = int(name[-1]) if '_guard' not in name else 1
            d = json.loads((BB / (name + '.bbmodel')).read_text(encoding='utf-8'))
            if d.get('mob17'): continue
            t = d['textures'][0]
            tex = Image.open(io.BytesIO(base64.b64decode(t['source'].split(',')[1]))).convert('RGBA')
            els = d['elements']
            torso = next(e['name'] for e in els if e['name'].startswith('body_') and e['uv_offset'] == [27, 0])      # body_1: shoulders and breastplate, the visible chest
            seen = set()
            for k, e in enumerate(els):
                fs, size = faces(e)
                for f, (x, y, w, h) in fs.items():
                    key = (x, y, w, h, f)
                    if w < 2 or h < 2 or key in seen or x + w > 256 or y + h > 256: continue
                    seen.add(key)
                    F = P.FineFace(tex, x, y, w, h, Plain, None, f, 7 + k, 1, 99)
                    F.protect = False
                    wear(F, 41 + k)
                    marks(name, fam, role, stage, {'torso': torso}, e, size, F, f)
            buf = io.BytesIO(); tex.save(buf, 'PNG')
            t['source'] = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
            d['mob17'] = 1
            (outbb / (name + '.bbmodel')).write_text(json.dumps(d), encoding='utf-8')
            tex.save(outas / (name + '.png'))
            done.append(name)
    print('guards:', len(done), 'textures')


if __name__ == '__main__':
    a = sys.argv[1:]
    run(Path(a[a.index('--out') + 1]) if '--out' in a else None)
