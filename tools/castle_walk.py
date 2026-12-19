"""Waypoints for the preview scene `castlewalk` (src/preview/.../CastleWalk.java): one camera per room of Countess Maren's castle, plus outside shots.

    python tools/castle_walk.py [out]      writes build/cc/waypoints.txt (template coordinates: name x y z yaw pitch)
The scene finds a natural start, so the template coordinates are carried into the world by the start piece's position and rotation.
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


def main(out):
    D.CTX.update(v=0, grid=None)
    t = D.make('crimson_castle')
    lines = []
    seen = {}
    for kind, x1, z1, x2, z2, fy in t.kit.rooms_made:
        n = seen[kind] = seen.get(kind, 0) + 1
        w, d = x2 - x1 + 1, z2 - z1 + 1
        cx, cz = (x1 + x2) / 2 + .5, (z1 + z2) / 2 + .5
        # two views of a big room from opposite corners, one of a small one
        corners = [(x1 + 1.5, z1 + 1.5)] + ([(x2 - .5, z2 - .5)] if w * d > 150 else [])
        for i, (px, pz) in enumerate(corners):
            lines.append(look(f'{kind}_{fy}_{x1}_{z1}_{i}', px, fy + 1.1, pz, cx, fy + 1.6, cz))
    # outside
    for name, c, tg in (('out_gate', (64, 42, 150), (64, 40, 100)), ('out_nw', (0, 70, 10), (64, 35, 70)), ('out_ne', (128, 70, 10), (64, 35, 70)),
                        ('out_se', (128, 60, 128), (64, 35, 70)), ('out_keep_south', (64, 36, 100), (64, 50, 55)),
                        ('court_view', (60, 33, 103), (64, 33, 75)), ('arena_from_door', (64, 32.1, 70), (64, 38, 45)),
                        ('arena_high', (53, 36, 39), (70, 33, 56))):
        lines.append(look(name, *c, *tg))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(len(lines), 'waypoints ->', out)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'build/cc/waypoints.txt')
