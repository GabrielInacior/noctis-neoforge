"""Scene file for the preview `benchwalk`: matching room photographs of our castle and of other mods' templates (read in place, never copied).

    python tools/bench_scene.py out.txt --before DIR --after DIR --other label=DIR [--other label=DIR ...]

For our castle (before and after the rework) all 18 tiles are placed at their tile offsets and the cameras are the rooms the castle kit made
(tools/castle_walk.py); for every other set the biggest roofed templates are analysed (rooms = connected floor areas), classified by what is in
them (library, crypt, treasury, kitchen, cell, hall, corridor) and one camera per type is put in the best room of that type. Nothing of the other
sets is stored: the scene file holds paths, offsets and camera numbers only. Docs: docs/STRUCTURE_BENCHMARK.md.
"""
import math
import re
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_interiors as AI  # noqa: E402
import sgrid  # noqa: E402

TS = (43, 48, 43)
Y0 = -60
TYPES = {
    'library': re.compile(r'bookshelf|bookcase|lectern|library'), 'treasury': re.compile(r'chest|barrel|gold_block|emerald_block'),
    'crypt': re.compile(r'coffin|sarcoph|skull|bone|skeleton'), 'kitchen': re.compile(r'furnace|smoker|blast_furnace|cauldron|campfire'),
    'cell': re.compile(r'iron_bars'), 'hall': re.compile(r'table|crafting|dining|banner|chair|throne')}
MIN = dict(library=10, treasury=3, crypt=4, kitchen=3, cell=10, hall=3)
ORDER = ['hall', 'library', 'crypt', 'treasury', 'kitchen', 'cell', 'corridor']


def look(cx, cy, cz, tx, ty, tz):
    dx, dz = tx - cx, tz - cz
    hd = math.hypot(dx, dz)
    return math.degrees(math.atan2(-dx, dz)), math.degrees(math.atan2(cy + 1.62 - ty, max(hd, .01)))


def rooms_of(path):
    size, pal, blocks = sgrid.load(path)
    sx, sy, sz = size
    names = [n.split(':')[-1] for n, _ in pal] + ['air']
    g = np.full(size, len(names) - 1, dtype=np.int32)
    for (x, y, z), s in blocks.items():
        if 0 <= x < sx and 0 <= y < sy and 0 <= z < sz:
            g[x, y, z] = s
    thin = np.array([bool(AI.THIN.search(n)) or n in AI.AIR for n in names])
    T = thin[g]
    solid = ~T
    walk = np.zeros_like(solid)
    walk[:, 1:-2, :] = solid[:, :-3, :] & T[:, 1:-2, :] & T[:, 2:-1, :]
    ceil = np.zeros_like(solid)
    for h in range(3, 14):
        up = np.zeros_like(solid)
        up[:, :-h, :] = solid[:, h:, :]
        ceil |= up
    indoor = walk & ceil
    furn = np.array([bool(AI.FURN.search(n)) for n in names])[g]
    out = []
    for y in np.unique(np.nonzero(indoor)[1]):
        lab, n = ndimage.label(indoor[:, y, :])
        for i in range(1, n + 1):
            xs, zs = np.nonzero(lab == i)
            if len(xs) < 40:
                continue
            x1, x2, z1, z2 = xs.min(), xs.max(), zs.min(), zs.max()
            vol = g[x1:x2 + 1, y:y + 4, z1:z2 + 1]
            cnt = {k: int(sum(1 for v in np.unique(vol) if rx.search(names[v]) for _ in [0]) and sum(int((vol == v).sum()) for v in np.unique(vol) if rx.search(names[v]))) for k, rx in TYPES.items()}
            fc = int(furn[x1:x2 + 1, y:y + 4, z1:z2 + 1].sum())
            w, d = x2 - x1 + 1, z2 - z1 + 1
            cx, cz = xs.mean(), zs.mean()
            far = int(np.argmax((xs - cx) ** 2 + (zs - cz) ** 2))
            out.append(dict(y=int(y), area=len(xs), cnt=cnt, furn=fc, dens=fc / len(xs), aspect=max(w, d) / max(1, min(w, d)), cam=(int(xs[far]), int(zs[far])), center=(cx, cz)))
    return out


def classify(r):
    if r['aspect'] >= 5 and r['area'] >= 40:
        return 'corridor'
    best, score = None, 0
    for k in ('library', 'crypt', 'treasury', 'kitchen', 'cell'):
        if r['cnt'][k] >= MIN[k] and r['cnt'][k] > score:
            best, score = k, r['cnt'][k]
    if best:
        return best
    if r['area'] >= 120 and r['cnt']['hall'] >= MIN['hall']:
        return 'hall'
    return None


def ours(label, root, base_x, lines, shots):
    """root is a data/noctis/structure folder (or a copy of the castle's files laid out the same way)."""
    root = Path(root).resolve()
    for f in sorted((root / 'dungeons/crimson_castle').glob('t*.nbt')):
        k = tuple(int(v) for v in re.findall(r'\d+', f.stem))
        lines.append(f'place {f.as_posix()} {base_x + k[0] * TS[0]} {Y0 + k[1] * TS[1]} {k[2] * TS[2]} ents')
    lines.append(f'place {(root / "crimson_castle.nbt").as_posix()} {base_x + TS[0]} {Y0} {TS[2]} ents')
    return base_x


def main():
    a = sys.argv[1:]
    out = a[0]
    opts = {}
    others = []
    i = 1
    while i < len(a):
        if a[i] == '--other':
            lab, d = a[i + 1].split('=', 1)
            others.append((lab, d))
        else:
            opts[a[i]] = a[i + 1]
        i += 2
    import castle_walk as CW  # noqa: E402  (our own rooms)
    import dungeons as D
    D.CTX.update(v=0, grid=None)
    t = D.make('crimson_castle')
    lines, shots = [], []
    types = {'great_hall': 'hall', 'library': 'library', 'crypt': 'crypt', 'treasury': 'treasury', 'kitchen': 'kitchen', 'cell_hall': 'cell', 'gallery': 'corridor'}
    for lab, d, bx in (('ours_before', opts['--before'], 0), ('ours_after', opts['--after'], 300)):
        ours(lab, d, bx, lines, shots)
        seen = set()
        for kind, x1, z1, x2, z2, fy in t.kit.rooms_made:
            ty = types.get(kind)
            if not ty or ty in seen:
                continue
            seen.add(ty)
            cx, cz = (x1 + x2) / 2 + .5, (z1 + z2) / 2 + .5
            px, pz = x1 + 1.5, z1 + 1.5
            yaw, pitch = look(px, fy + 1.1, pz, cx, fy + 1.6, cz)
            shots.append(f'shot {lab}__{ty} {bx + px:.1f} {Y0 + fy + 1.1:.1f} {pz:.1f} {yaw:.1f} {pitch:.1f}')
        for nm, c, tg in (('exterior', (64, 40, 150), (64, 40, 90)), ('exterior_high', (0, 75, 10), (64, 38, 66))):
            yaw, pitch = look(*c, *tg)
            shots.append(f'shot {lab}__{nm} {bx + c[0]:.1f} {Y0 + c[1]:.1f} {c[2]:.1f} {yaw:.1f} {pitch:.1f}')
    slot = 600
    for n, (lab, d) in enumerate(others):
        paths = sorted(Path(d).rglob('*.nbt'))
        cands = []
        for p in paths:
            try:
                size, _, _ = sgrid.load(p)
            except Exception:
                continue
            if min(size) >= 5 and size[0] * size[1] * size[2] >= 6000:
                cands.append((size[0] * size[1] * size[2], p))
        cands.sort(reverse=True)
        best = {}
        for vol, p in cands[:40]:
            try:
                rooms = rooms_of(p)
            except Exception:
                continue
            for r in rooms:
                ty = classify(r)
                if not ty:
                    continue
                score = r['dens'] * 100 + min(r['area'], 400) / 20
                if ty not in best or score > best[ty][0]:
                    best[ty] = (score, p, r)
        placed = {}
        for ty in ORDER:
            if ty not in best:
                continue
            score, p, r = best[ty]
            if p not in placed:
                placed[p] = (slot * (n + 2) + 220 * len(placed), 0)
                lines.append(f'place {p.as_posix()} {placed[p][0]} {Y0} {placed[p][1]}')
            bx, bz = placed[p]
            size, _, _ = sgrid.load(p)
            px, pz = r['cam']
            cx, cz = r['center']
            yaw, pitch = look(px + .5, r['y'], pz + .5, cx + .5, r['y'] + 1.5, cz + .5)
            shots.append(f'shot {lab}__{ty} {bx + px + .5:.1f} {Y0 + r["y"] + .1:.1f} {bz + pz + .5:.1f} {yaw:.1f} {pitch:.1f}')
            print(lab, ty, p.name, 'area', r['area'], 'furn/cell %.2f' % r['dens'], 'cnt', r['cnt'][ty] if ty in r['cnt'] else '')
        for p, (bx, bz) in placed.items():
            size, _, _ = sgrid.load(p)
            c = (bx - 8, Y0 + size[1] * .6 + 6, bz - 8)
            tg = (bx + size[0] / 2, Y0 + size[1] * .35, bz + size[2] / 2)
            yaw, pitch = look(*c, *tg)
            shots.append(f'shot {lab}__exterior_{p.stem[:20]} {c[0]:.1f} {c[1]:.1f} {c[2]:.1f} {yaw:.1f} {pitch:.1f}')
    Path(out).write_text('\n'.join(lines + shots) + '\n', encoding='utf-8')
    print(len(lines), 'places', len(shots), 'shots ->', out)


if __name__ == '__main__':
    main()
