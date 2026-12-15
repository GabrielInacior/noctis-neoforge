"""Shared toolkit for the second creature roster (tools/fiends2_*.py).

Every group module imports this, writes rig functions in the style of tools/bosses.py (same Rig, Mat,
clip helpers, springs, glow materials) and ends with

    RIGS = [fn, fn, ...]          # rig functions, each returning a Rig named 'fiend_<id>'
    NAMES = ['Display Name', ...] # same order

Run one module on its own to build and review it:

    python tools/fiends2_<group>.py                 build + export every rig of the group
    python tools/fiends2_<group>.py id id           only these (function name = kind id)
    python tools/fiends2_<group>.py --review DIR [id ...]   turnaround, night glow and clip strips
    python tools/fiends2_<group>.py --size [id ...]         extents in blocks (hitbox guide)
    python tools/fiends2_<group>.py --lineup PATH [id ...]  at true size beside a player and two old fiends

tools/fiends2.py builds every group, exports and draws the gallery. Nothing here changes tools/bosses.py.
"""
import base64, json, math, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bosses as B
from bosses import *  # noqa: F401,F403  (Rig, Mat, lit, W, pos, loop, once, merge, sides, shake, chainwave, legs, arms, stride, breathe ...)
from bosses import (Rig, Mat, lit, rgb, shade, hsh, vgap, PATS, KIND, SIDES, W, pos, loop, once, merge, sides, mirror, shake, chainwave,
                    legs, arms, stride, breathe, wave, life, punch, ROOT, BB, ASSETS, Image, ImageDraw, ImageFont)

__all__ = [n for n in dir() if not n.startswith('_')]

# Material kinds the shared grain knows; new patterns map onto one of these through KIND, or a Mat passes kind='...'.
# Group modules may add patterns with add_pattern(); names must be unique across groups (prefix them).


def add_pattern(name, fn, kind='skin'):
    """Register pat_<name> so Mat(..., '<name>') works. fn(m, f, i, j, A, C, s) -> (level, tint) | None."""
    assert name not in PATS, 'pattern name taken: ' + name
    PATS[name] = fn
    KIND[name] = kind


# ---------------------------------------------------------------- build / export a single rig


def export_rig(name):
    """What blockbench/export.py does, for one bbmodel (avoids racing other sessions over the whole folder)."""
    d = json.loads((BB / (name + '.bbmodel')).read_text(encoding='utf8'))
    t = d['textures'][0]
    p = ASSETS / 'textures/entity' / f'{name}.png'
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(base64.b64decode(t['source'].split(',')[1]))
    cubes = {c['uuid']: c for c in d['elements']}
    groups = {c['uuid']: c for c in d.get('groups', [])}
    parts, clips = [], []

    def add(node, parent, origin):
        g = groups.get(node['uuid'], node)
        x, y, z = g['origin']
        boxes = []
        parts.append(dict(name=g['name'], parent=parent, pivot=[origin[0] - x, origin[1] - y, z - origin[2]], boxes=boxes))
        for child in node['children']:
            if isinstance(child, dict):
                add(child, g['name'], [x, y, z])
                continue
            c = cubes[child]
            a, b, e = c['from']
            X, Y, Z = c['to']
            boxes.append([*c['uv_offset'], x - X, y - Y, e - z, X - a, Y - b, Z - e])
    for g in d['outliner']: add(g, 'root', [0, 24, 0])
    for a in d['animations']:
        for k, track in a['animators'].items():
            keys = sorted([[v['time']] + [float(v['data_points'][0][axis]) for axis in 'xyz'] for v in track['keyframes'] if v['channel'] == 'rotation'])
            if keys: clips.append(dict(bone=track['name'], clip=a['name'], duration=a['length'], keys=keys))
    path = ASSETS / 'rigs' / f'{name}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(parts=parts, tracks=clips)))
    assert {'idle', 'strike', 'walk', 'awaken'} <= {k['clip'] for k in clips}, (name, 'needs idle, walk, strike and awaken')


def build(fns):
    for f in fns:
        r = f()
        r.save()
        export_rig(r.name)


# ---------------------------------------------------------------- review helpers


def _steve():
    """A flat grey 1.8 block player in the rig format, for scale."""
    boxes = {'head': (0, 0, -4, -8, -4, 8, 8, 8), 'body': (16, 16, -4, 0, -2, 8, 12, 4), 'armR': (40, 16, -8, 0, -2, 4, 12, 4),
             'armL': (32, 48, 4, 0, -2, 4, 12, 4), 'legR': (0, 16, -4, 12, -2, 4, 12, 4), 'legL': (16, 48, 0, 12, -2, 4, 12, 4)}
    parts = [dict(name=n, parent='root', pivot=[0, 0, 0], boxes=[list(b)]) for n, b in boxes.items()]
    tex = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(tex)
    for n, (u, v, x, y, z, w, h, dd) in boxes.items():
        d.rectangle([u, v, u + 2 * (w + dd), v + h + dd], fill={'head': (214, 170, 140, 255), 'body': (60, 150, 170, 255)}.get(n, (80, 70, 150, 255)))
    return dict(parts=parts, tracks=[]), _pad(tex)


def _pad(tex):
    out = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    out.alpha_composite(tex)
    return out


def _tile(name, S, label=None, yaw=-32, pitch=12, night=.62):
    rig, tex, glow = B.load(name, True)
    return B.tile(B.render(rig, tex, B.pose(rig, None, 0, .3), yaw, pitch, S, glow=glow, night=night), label or name, S)


def lineup(names, labels, path, S=4, refs=('fiend_ghoul', 'fiend_wild_werewolf'), cols=None):
    """Creatures at the same pixel scale beside a 1.8 block player and two older fiends. The grey Steve is the yardstick."""
    rig, tex = _steve()
    steve = B.tile(B.render(rig, tex, {}, -32, 12, S), 'player 1.8', S)
    tiles = [steve] + [_tile(r, S, r[6:]) for r in refs] + [_tile(n, S, l) for n, l in zip(names, labels)]
    cols = cols or min(len(tiles), 6)
    B.sheet(tiles, cols).convert('RGB').save(path)
    print('lineup', path)


def extent(name):
    """Idle-pose extent in blocks: (x, y, z) span of every box corner after the bone rotations. A hitbox guide:
    width = the body, not wings, tails or reaching arms; height = the standing height."""
    import numpy as np
    rig = json.loads((ASSETS / 'rigs' / (name + '.json')).read_text())
    rot = B.pose(rig, None, 0, 0)

    def R(x, y, z):
        x, y, z = map(math.radians, (x, y, z))
        cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
        return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    world = {'root': (np.eye(3), np.zeros(3))}
    pts = []
    for p in rig['parts']:
        PR, PT = world[p['parent']]
        M = PR @ R(*rot.get(p['name'], (0, 0, 0)))
        T = PT + PR @ np.array(p['pivot'], float)
        world[p['name']] = (M, T)
        for (u, v, x, y, z, w, h, d) in p['boxes']:
            for cx in (x, x + w):
                for cy in (y, y + h):
                    for cz in (z, z + d): pts.append(T + M @ np.array([cx, cy, cz], float))
    a = np.array(pts)
    lo, hi = a.min(0), a.max(0)
    return (hi[0] - lo[0]) / 16, (hi[1] - lo[1]) / 16, (hi[2] - lo[2]) / 16, (24 - hi[1]) / 16


def review(names, out):
    """Turnaround, night view with glow, and a filmstrip of every clip, per rig (as tools/bosses.py --render)."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    S = 4
    for name in names:
        rig, tex, glow = B.load(name, True)
        P = B.pose(rig)
        rows = [[B.tile(B.render(rig, tex, P, 0, 8, S), 'front', S), B.tile(B.render(rig, tex, P, -35, 14, S), '3/4', S),
                 B.tile(B.render(rig, tex, P, 90, 5, S), 'side', S), B.tile(B.render(rig, tex, P, 180, 10, S), 'back', S),
                 B.tile(B.render(rig, tex, P, -35, 14, S, glow=glow, night=.28), 'night + glow', S)]]
        for c in B.clips_of(rig): rows.append(B.strip(rig, tex, glow, c, 8, S))
        B.sheet([B.sheet(r, len(r), 4, (24, 18, 30, 255)) for r in rows], 1, 0).save(out / (name + '.png'))
        tex.resize((512, 512), Image.NEAREST).save(out / (name + '_tex.png'))
        print('rendered', name)


def main(module):
    """CLI shared by every group module (see the docstring on top)."""
    fns = {f.__name__: f for f in module.RIGS}
    labels = dict(zip([f.__name__ for f in module.RIGS], module.NAMES))
    argv = sys.argv[1:]

    def pick(rest):
        rest = [a for a in rest if not a.startswith('--')]
        return [fns[a.replace('fiend_', '')] for a in rest] or list(fns.values())
    if '--review' in argv:
        k = argv.index('--review')
        review(['fiend_' + f.__name__ for f in pick(argv[k + 2:])], argv[k + 1])
    elif '--size' in argv:
        for f in pick(argv[argv.index('--size') + 1:]):
            w, h, d, lift = extent('fiend_' + f.__name__)
            print(f'{f.__name__}: x {w:.2f} y {h:.2f} z {d:.2f} blocks (feet {lift:+.2f} above ground)')
    elif '--lineup' in argv:
        k = argv.index('--lineup')
        sel = pick(argv[k + 2:])
        lineup(['fiend_' + f.__name__ for f in sel], [labels[f.__name__] for f in sel], argv[k + 1])
    else:
        build(pick(argv))
