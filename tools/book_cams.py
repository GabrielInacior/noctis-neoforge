"""Cameras for the book captures of phase 7 (preview scene `castlewalk`, src/preview/.../CastleWalk.java).

    python tools/book_cams.py <id> books <out.txt> [--n 2] [--append]     for the first n lecterns that hold a volume: `book_<id>_<volume>_p1` (title page), `_p2`, `_p3` and `lectern_<volume>` (the lectern in its room)
    python tools/book_cams.py <id> wall <out.txt> [--head]     the wall with the densest cluster of signs of the committed template (`--head`: read from git HEAD, the state before the
                                                               book pass) as one camera `wall`; use the same file for the before and the after capture
A camera whose name starts with `book_` makes the preview open the written book of the lectern nearest to it in the vanilla book screen (page N for `_pN`). The cameras come from
tools/castle_walk.py (free cell, head room, clear line); the template is placed alone at (0, -60, 0) of the flat world (NOCTIS_WALK_PLACE=<id>), so the coordinates are template coordinates.
"""
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import castle_walk as CW  # noqa: E402
import gore_dressing as GD  # noqa: E402
import nbtlib as nb  # noqa: E402

ROOT = HERE.parent
REL = 'src/main/resources/data/noctis/structure'


def face_of(state_key):
    parts = state_key.split('|')[-1].split(',')
    fc = [x[7:] for x in parts if x.startswith('facing=')]
    rot = [int(x[9:]) for x in parts if x.startswith('rotation=')]
    return fc[0] if fc else CW.ROT_FACE.get(round(rot[0] / 4) * 4 % 16, 'south') if rot else 'south'


def blocks(sid, head=False):
    if head:
        raw = subprocess.run(['git', 'show', f'HEAD:{REL}/{sid}.nbt'], cwd=ROOT, capture_output=True, check=True).stdout
        import gzip
        import io
        f = nb.File.parse(io.BytesIO(gzip.decompress(raw)))
    else:
        f = nb.load(ROOT / REL / f'{sid}.nbt')
    pal = [GD.state_key(c) for c in f['palette']]
    return [(tuple(int(v) for v in b['pos']), pal[int(b['state'])], b.get('nbt')) for b in f['blocks']]


def wall_camera(v, signs):
    """The camera (feet cell, yaw towards the centroid of what it sees) from which most signs of the list are in view: 2.5 to 10 cells away, within 38 degrees of the view axis, clear line,
    the sign facing the camera. Candidates are the free standing cells within 9 cells of the ten densest signs."""
    dens = sorted(signs, key=lambda s: -sum(1 for q, _ in signs if abs(q[0] - s[0][0]) + abs(q[2] - s[0][2]) <= 7 and abs(q[1] - s[0][1]) <= 3))[:10]
    cands = set()
    for (x, y, z), _ in dens:
        for dx in range(-9, 10):
            for dz in range(-9, 10):
                for fy in (y - 1, y - 2):
                    if v.eye_ok(x + dx, fy, z + dz, 1):
                        cands.add((x + dx, fy, z + dz))
    best = None
    for (cx, fy, cz) in sorted(cands):
        eye = (cx + .5, fy + 1.6, cz + .5)
        vis = []
        for (sx, sy, sz), fc in signs:
            d = math.hypot(sx + .5 - eye[0], sz + .5 - eye[2])
            if not 2.5 <= d <= 10 or abs(sy - eye[1]) > 5:
                continue
            fx, fz = CW.FACE[fc]
            if (eye[0] - sx - .5) * fx + (eye[2] - sz - .5) * fz <= 0:
                continue
            if v.ray(eye, (sx + .5 + fx * .5, sy + .55, sz + .5 + fz * .5)):
                vis.append((sx + .5, sy + .5, sz + .5))
        if len(vis) < 3:
            continue
        for k in range(24):
            yaw = math.radians(k * 15)
            ax, az = -math.sin(yaw), math.cos(yaw)
            inview = [p for p in vis if (lambda dx, dz: (dx * ax + dz * az) / max(math.hypot(dx, dz), .01) > math.cos(math.radians(38)))(p[0] - eye[0], p[2] - eye[2])]
            sc_ = len(inview) + .02 * v.openness(cx, fy, cz)
            if best is None or sc_ > best[0]:
                best = (sc_, len(inview), (cx + .5, fy, cz + .5), (sum(p[0] for p in inview) / max(len(inview), 1), sum(p[1] for p in inview) / max(len(inview), 1), sum(p[2] for p in inview) / max(len(inview), 1)))
    return (best[1], best[2], best[3]) if best else None


def main(sid, mode, out, n=2, head=False):
    v = CW.View(sid)
    lines = []
    bl = blocks(sid, head)
    if mode == 'books':
        vol = f'noctis.misc.{sid}.vol.' if sid != 'crimson_castle' else 'noctis.misc.castle.vol.'
        found = []
        for pos, st, nbt in bl:
            if nbt is not None and str(nbt.get('id')).endswith('lectern') and vol in repr(nbt):
                key = [k for k in repr(nbt).split("'") if k.startswith(vol)][0][len(vol):].rsplit('.', 1)[0]
                found.append((pos, face_of(st), key))
        found.sort(key=lambda t: (t[0][1], t[0][0], t[0][2]))
        step = max(1, len(found) // n)
        for pos, fc, key in found[::step][:n]:
            x, y, z = pos
            fv = CW.front_view(v, pos, fc)
            if fv is None:
                continue
            _, cx, fy, cz = fv
            lines.append(CW.look(f'book_{sid}_{key}_p1', cx, fy, cz, x + .5, y + .55, z + .5))
            lines.append(CW.look(f'book_{sid}_{key}_p2', cx, fy, cz, x + .5, y + .55, z + .5))
            lines.append(CW.look(f'book_{sid}_{key}_p3', cx, fy, cz, x + .5, y + .55, z + .5))
            wv = CW.wide_view(v, pos, fc)
            if wv:
                lines.append(CW.look(f'lectern_{sid}_{key}', wv[1], wv[2], wv[3], x + .5, y - .1, z + .5))
    else:
        signs = [(pos, face_of(st)) for pos, st, nbt in bl if nbt is not None and str(nbt.get('id')).endswith('sign') and f'noctis.misc.{sid}.' in repr(nbt)]
        best = wall_camera(v, signs)
        if best:
            n, (cx, cy, cz), (tx, ty, tz) = best
            lines.append(CW.look('wall', cx, cy, cz, tx, ty, tz))
            print(f'wall camera sees {n} signs')
    lines = [f'{ln} {sid}' for ln in lines]                  # the 7th field names the template (several templates in one run: NOCTIS_WALK_PLACE=a,b,c)
    mode_w = 'a' if '--append' in sys.argv else 'w'
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with open(out, mode_w, encoding='utf-8') as fh:
        fh.write('\n'.join(lines) + '\n')
    print(len(lines), 'waypoints ->', out)


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    n = int(sys.argv[sys.argv.index('--n') + 1]) if '--n' in sys.argv else 2
    if '--n' in sys.argv:
        a.remove(str(n))
    main(a[0], a[1], a[2], n, '--head' in sys.argv)
