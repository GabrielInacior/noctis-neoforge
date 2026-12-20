"""Cameras for room captures of a finished template (preview scene `castlewalk`, flat world, NOCTIS_WALK_PLACE=a,b,c):

    python tools/room_cams.py <out.txt> <id>:<kind>[:<n>] [<id>:<kind>[:<n>] ...] [--rect id:x1,z1,x2,z2,floor,name]

For every named room kind of tools/rooms_log/<id>.json (the n-th largest of that kind, default the largest) two cameras stand at opposite ends of the room, inside it
(feet on the floor, head room, at most three wall cells touching), looking down the room with a clear line to the far end. Waypoint lines carry the template id in
the 7th field (as tools/book_cams.py does). The cameras depend only on the walls, so the same file photographs the template before and after a change to its furniture.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import castle_walk as CW  # noqa: E402


def rooms_of(sid, kind, nth=0):
    d = json.loads((HERE / 'rooms_log' / f'{sid}.json').read_text())
    seen, rs = set(), []
    for r in d['rooms']:
        if r['kind'] != kind:
            continue
        k = (r['x1'], r['z1'], r['x2'], r['z2'], r['y1'])
        if k not in seen:
            seen.add(k)
            rs.append(r)
    rs.sort(key=lambda r: -((r['x2'] - r['x1']) * (r['z2'] - r['z1'])))
    return rs[nth] if len(rs) > nth else None


def cams(v, name, x1, z1, x2, z2, fy):
    """Two cameras at the opposite ends of the long axis of the room."""
    cx, cz = (x1 + x2) / 2 + .5, (z1 + z2) / 2 + .5
    w, d = x2 - x1 + 1, z2 - z1 + 1
    ax = 'x' if w >= d else 'z'
    out = []
    for sgn in (-1, 1):
        best = None
        for inset in (1, 2, 3):
            for off in (0, -.25, .25, -.4, .4):
                if ax == 'x':
                    px = x1 + inset + .5 if sgn < 0 else x2 - inset + .5
                    pz = cz + off * d
                else:
                    pz = z1 + inset + .5 if sgn < 0 else z2 - inset + .5
                    px = cx + off * w
                ix, iz = int(math.floor(px)), int(math.floor(pz))
                for dy in (1,):
                    y = fy + dy
                    if not v.eye_ok(ix, y, iz, 3):
                        continue
                    tx, tz = (cx - sgn * w * .22, cz) if ax == 'x' else (cx, cz - sgn * d * .22)
                    if not v.ray((px, y + 1.6, pz), (tx, y + 1.0, tz)):
                        continue
                    s = v.openness(ix, y, iz) - inset * .2 - abs(off)
                    if best is None or s > best[0]:
                        best = (s, px, y, pz, tx, tz)
        if best:
            _, px, y, pz, tx, tz = best
            out.append(CW.look(f'{name}_{"ab"[sgn > 0]}', px, y + .0, pz, tx, y + .6, tz))
    return out


def main():
    a = sys.argv[1:]
    out = a[0]
    lines = []
    views = {}
    for spec in a[1:]:
        if spec.startswith('--'):
            continue
        parts = spec.split(':')
        sid, kind = parts[0], parts[1]
        nth = int(parts[2]) if len(parts) > 2 else 0
        r = rooms_of(sid, kind, nth)
        if r is None:
            print('no room', spec)
            continue
        v = views.get(sid) or views.setdefault(sid, CW.View(sid))
        fy = r['y1']
        for ln in cams(v, f'{sid}_{kind}{nth or ""}', r['x1'], r['z1'], r['x2'], r['z2'], fy):
            lines.append(f'{ln} {sid}')
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(len(lines), 'cameras ->', out)


if __name__ == '__main__':
    main()
