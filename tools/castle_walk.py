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


def start_origin(t, dims):
    TILE = D.TILE
    nt = [max(1, math.ceil(d / TILE)) for d in dims]
    ts = [math.ceil(dims[i] / nt[i]) for i in range(3)]
    mid = (nt[0] - 1) / 2, (nt[2] - 1) / 2
    ks = {(min(nt[0] - 1, p[0] // ts[0]), min(nt[2] - 1, p[2] // ts[2])) for p in t.b if p[1] // ts[1] == 0}
    k = min(ks, key=lambda k: (abs(k[0] - mid[0]) + abs(k[1] - mid[1]), k))
    return k[0] * ts[0], k[1] * ts[2]


def main(sid, out):
    D.CTX.update(v=0, grid=None)
    t = D.make(sid)
    lines = []
    seen = {}
    for kind, x1, z1, x2, z2, fy in t.kit.rooms_made:
        n = seen[kind] = seen.get(kind, 0) + 1
        w, d = x2 - x1 + 1, z2 - z1 + 1
        cx, cz = (x1 + x2) / 2 + .5, (z1 + z2) / 2 + .5
        if kind == 'tower':
            lines.append(look(f'{kind}_{fy}_{x1}_{z1}_0', cx - 2.2, fy + 1.1, cz - 2.2, cx + 2, fy + 1.4, cz + 2))
            continue
        corners = [(x1 + 1.5, z1 + 1.5)] + ([(x2 - .5, z2 - .5)] if w * d > 150 else [])
        for i, (px, pz) in enumerate(corners):
            lines.append(look(f'{kind}_{fy}_{x1}_{z1}_{i}', px, fy + 1.1, pz, cx, fy + 1.6, cz))
    for name, c, tg in OUTSIDE.get(sid, ()):
        lines.append(look(name, *c, *tg))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    ymax = max(p[1] for p in t.b) + 1
    print(len(lines), 'waypoints ->', out, ' start origin', start_origin(t, (t.sx, ymax, t.sz)))


if __name__ == '__main__':
    a = [x for x in sys.argv[1:]]
    sid = a[0] if a else 'crimson_castle'
    main(sid, a[1] if len(a) > 1 else 'build/cc/waypoints.txt')
