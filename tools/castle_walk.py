"""Waypoints for the preview scene `castlewalk` (src/preview/.../CastleWalk.java): one camera per room of an enriched dungeon, plus outside shots.

    python tools/castle_walk.py [structure_id] [out]      writes build/cc/waypoints.txt (template coordinates: name x y z yaw pitch) and prints the start tile origin
The scene finds a natural start (NOCTIS_WALK_ID), so the template coordinates are carried into the world by the start piece's position and rotation;
NOCTIS_START_X / NOCTIS_START_Z must be the printed origin of the start tile (castle: 43 43).
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dungeons as D  # noqa: E402


def look(name, cx, cy, cz, tx, ty, tz):
    dx, dz = tx - cx, tz - cz
    hd = math.hypot(dx, dz)
    yaw = math.degrees(math.atan2(-dx, dz))
    pitch = math.degrees(math.atan2(cy + 1.62 - ty, max(hd, .01)))
    return f'{name} {cx:.1f} {cy:.1f} {cz:.1f} {yaw:.1f} {pitch:.1f}'


OUTSIDE = {
    'crimson_castle': (('out_gate', (64, 42, 150), (64, 40, 100)), ('out_nw', (0, 70, 10), (64, 35, 70)), ('out_ne', (128, 70, 10), (64, 35, 70)),
                       ('out_se', (128, 60, 128), (64, 35, 70)), ('out_keep_south', (64, 36, 100), (64, 50, 55)), ('court_view', (60, 33, 103), (64, 33, 75)),
                       ('arena_from_door', (64, 32.1, 70), (64, 38, 45)), ('arena_high', (53, 36, 39), (70, 33, 56))),
    'gallows_fort': (('out_gate', (56, 28, 112), (56, 28, 80)), ('out_nw', (4, 50, 4), (56, 28, 56)), ('out_se', (108, 50, 108), (56, 28, 56)),
                     ('yard_from_gate', (56, 25, 86), (56, 26, 50)), ('yard_range', (80, 26, 60), (88, 24, 70)), ('yard_muster', (56, 26, 46), (56, 25, 26))),
}


FACE = {'south': (0, 1), 'west': (-1, 0), 'north': (0, -1), 'east': (1, 0)}
ROT_FACE = {0: 'south', 4: 'west', 8: 'north', 12: 'east'}


def close_views(t, prefixes):
    """One camera 2.3 cells in front of the first sign whose first line key contains each prefix (`--close seat1,hunter3,lectern`): reads the sign, its stake and
    what stands round it. 'lectern' and 'frame' pick the first of those instead."""
    out = []
    for pre in prefixes:
        hit = None
        for pos, v in sorted(t.tiles.items()):
            blk = t.b.get(pos, '')
            if pre == 'lectern' and str(v.get('id')).endswith('lectern'):
                hit = (pos, blk)
            elif str(v.get('id')).endswith('sign'):
                m0 = v['front_text']['messages'][0]
                key = str(m0.get('translate', '')) if hasattr(m0, 'get') else ''
                if f'.sign.{pre}.' in key or key.endswith(f'.sign.{pre}.1'):
                    hit = (pos, blk)
            if hit:
                break
        if pre == 'frame' and t.ent:
            for e in t.ent:
                if str(e['nbt']['id']).endswith('item_frame'):
                    p = [int(v) for v in e['blockPos']]
                    f = {3: 'south', 2: 'north', 5: 'east', 4: 'west'}.get(int(e['nbt']['Facing']), 'south')
                    dx, dz = FACE[f]
                    out.append((f'close_{pre}', (p[0] + .5 + dx * 2.3, p[1] + .1, p[2] + .5 + dz * 2.3), (p[0] + .5, p[1] + 1.5, p[2] + .5)))
                    break
            continue
        if not hit:
            continue
        (x, y, z), blk = hit
        f = None
        for part in blk.split('|')[-1].split(','):
            if part.startswith('facing='):
                f = part[7:]
            if part.startswith('rotation='):
                f = ROT_FACE.get(round(int(part[9:]) / 4) * 4 % 16, 'south')
        dx, dz = FACE.get(f or 'south')
        out.append((f'close_{pre}', (x + .5 + dx * 2.3, y + .1, z + .5 + dz * 2.3), (x + .5, y + 1.55, z + .5)))
    return out


def story_main(sid, out, n=10):
    """Cameras for a single template that tools/story_pass.py hung notices on: every lectern and about n signs, each 2.3 cells in front, plus wide views from the
    floors the notices stand on. The start origin is 0 0 (the template is its own start piece)."""
    import nbtlib as nb
    import gore_dressing as GD
    f = nb.load(Path(__file__).resolve().parents[1] / f'src/main/resources/data/noctis/structure/{sid}.nbt')
    pal = [GD.state_key(c) for c in f['palette']]
    prefix = f'noctis.misc.{sid}.'
    signs, lecterns = [], []
    for b in f['blocks']:
        nbt = b.get('nbt')
        if nbt is None or prefix not in repr(nbt):
            continue
        pos = tuple(int(v) for v in b['pos'])
        fc = [x[7:] for x in pal[int(b['state'])].split('|')[-1].split(',') if x.startswith('facing=')]
        (lecterns if 'lectern' in str(nbt['id']) else signs).append((pos, fc[0] if fc else 'south'))
    pick = lecterns + signs[::max(1, len(signs) // n)][:n]
    lines = []
    for i, ((x, y, z), fc) in enumerate(pick):
        dx, dz = FACE[fc]
        kind = 'lectern' if i < len(lecterns) else 'sign'
        lines.append(look(f'story_{kind}{i}', x + .5 + dx * 2.3, y - .8, z + .5 + dz * 2.3, x + .5, y + .55, z + .5))
        if i % 3 == 0:
            lines.append(look(f'story_wide{i}', x + .5 + dx * 5.5, y - .2, z + .5 + dz * 5.5, x + .5, y - .2, z + .5))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(len(lines), 'waypoints ->', out, ' start origin (0, 0)')


def start_origin(t, dims):
    TILE = D.TILE
    nt = [max(1, math.ceil(d / TILE)) for d in dims]
    ts = [math.ceil(dims[i] / nt[i]) for i in range(3)]
    mid = (nt[0] - 1) / 2, (nt[2] - 1) / 2
    ks = {(min(nt[0] - 1, p[0] // ts[0]), min(nt[2] - 1, p[2] // ts[2])) for p in t.b if p[1] // ts[1] == 0}
    k = min(ks, key=lambda k: (abs(k[0] - mid[0]) + abs(k[1] - mid[1]), k))
    return k[0] * ts[0], k[1] * ts[2]


def main(sid, out, close=None):
    D.CTX.update(v=0, grid=None)
    t = D.make(sid)
    lines = []
    seen = {}
    made = list(t.kit.rooms_made)
    if not made and getattr(t.kit, 'plan', None):          # a structure dressed through rooms.Plan zones (the cathedral): its recorded zones
        made = [(z.kind, z.x1, z.z1, z.x2, z.z2, z.y) for z in t.kit.plan.zones if z.kind != 'sanctuary']
    for kind, x1, z1, x2, z2, fy in made:
        n = seen[kind] = seen.get(kind, 0) + 1
        w, d = x2 - x1 + 1, z2 - z1 + 1
        cx, cz = (x1 + x2) / 2 + .5, (z1 + z2) / 2 + .5
        if kind == 'tower':
            lines.append(look(f'{kind}_{fy}_{x1}_{z1}_0', cx - 2.2, fy + 1.1, cz - 2.2, cx + 2, fy + 1.4, cz + 2))
            continue
        if kind.startswith('cave_'):         # a blob cavern: four cameras on the rim at 0.62 of the radius, each looking across the middle at the opposite rim
            hx, hz = (x2 - x1) / 2, (z2 - z1) / 2
            for i, ang in enumerate((math.radians(a) for a in (45, 135, 225, 315))):
                px, pz = cx + math.cos(ang) * hx * .62, cz + math.sin(ang) * hz * .62
                lines.append(look(f'{kind}_{fy}_{x1}_{z1}_{i}', px, fy + 1.1, pz, cx - math.cos(ang) * hx * .3, fy + 1.4, cz - math.sin(ang) * hz * .3))
            continue
        corners = [(x1 + 1.5, z1 + 1.5)] + ([(x2 - .5, z2 - .5)] if w * d > 150 else [])
        for i, (px, pz) in enumerate(corners):
            lines.append(look(f'{kind}_{fy}_{x1}_{z1}_{i}', px, fy + 1.1, pz, cx, fy + 1.6, cz))
    for name, c, tg in close_views(t, close or []):
        lines.append(look(name, *c, *tg))
    for name, c, tg in OUTSIDE.get(sid, ()):
        lines.append(look(name, *c, *tg))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    ymax = max(p[1] for p in t.b) + 1
    print(len(lines), 'waypoints ->', out, ' start origin', start_origin(t, (t.sx, ymax, t.sz)))


if __name__ == '__main__':
    a = [x for x in sys.argv[1:]]
    cl = None
    story = '--story' in a
    a = [x for x in a if x != '--story']
    if '--close' in a:
        i = a.index('--close')
        cl = a[i + 1].split(',')
        del a[i:i + 2]
    sid = a[0] if a else 'crimson_castle'
    if story:
        story_main(sid, a[1] if len(a) > 1 else 'build/cc/waypoints.txt')
        sys.exit(0)
    main(sid, a[1] if len(a) > 1 else 'build/cc/waypoints.txt', cl)
