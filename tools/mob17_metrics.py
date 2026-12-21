"""Mobs 17 texture metrics: ranks every creature skin by how smooth it is, before and after.

    python tools/mob17_metrics.py BEFORE_DIR AFTER_DIR [--csv OUT.csv]       (dirs that hold *.png entity skins)

Per skin (only painted texels; a 512 skin is sampled at its logical 256 grid so the numbers compare):
  tones   distinct colours
  flat    share of fully painted 3x3 windows whose luminance range is 4 or less (flat panels; vanilla zombie .04, skeleton .00, pillager .11)
  edge    mean luminance difference between neighbouring texels (vanilla 8.6 to 18.5)
  strong  share of neighbour pairs differing by 5 or more
"""
import csv, sys
from pathlib import Path
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
from PIL import Image

GROUPS = [('boss_', 'boss'), ('fiend_', 'fiend'), ('npc_', 'npc'), ('nightwing', 'guard'), ('direwolf', 'guard'), ('dawnwarden', 'guard')]


def lum(a): return .3 * a[..., 0] + .59 * a[..., 1] + .11 * a[..., 2]


def measure(path):
    a = np.asarray(Image.open(path).convert('RGBA'))
    if a.shape[0] == 512: a = a[::2, ::2]
    A = a[..., 3] > 0
    L = lum(a[..., :3].astype(float))
    Lw, Aw = sw(L, (3, 3)), sw(A, (3, 3))
    full = Aw.all(axis=(2, 3))
    flat = ((Lw.max(axis=(2, 3)) - Lw.min(axis=(2, 3)) <= 4) & full).sum() / max(1, full.sum())
    d = []
    for ax in (0, 1):
        x, y = (L[1:], L[:-1]) if ax == 0 else (L[:, 1:], L[:, :-1])
        m = (A[1:] & A[:-1]) if ax == 0 else (A[:, 1:] & A[:, :-1])
        d.append(np.abs(x - y)[m])
    d = np.concatenate(d)
    return dict(tones=len({tuple(p) for p in a[A][:, :3]}), flat=flat, edge=d.mean() if len(d) else 0, strong=(d >= 5).mean() if len(d) else 0, px=int(A.sum()))


def group(n):
    for p, g in GROUPS:
        if n.startswith(p): return g
    return None


def main(argv):
    b, a = Path(argv[0]), Path(argv[1])
    rows = []
    for f in sorted(a.glob('*.png')):
        n = f.stem
        if n.endswith('_glow') or not group(n) or not (b / f.name).exists(): continue
        if group(n) == 'guard' and not ('_guard' in n or n[-1] in '23'): continue
        mb, ma = measure(b / f.name), measure(f)
        rows.append((n, group(n), mb, ma))
    rows.sort(key=lambda r: (-r[2]['flat'], r[2]['tones']))
    if '--csv' in argv:
        with open(argv[argv.index('--csv') + 1], 'w', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(['name', 'group', 'flat_before', 'flat_after', 'tones_before', 'tones_after', 'edge_before', 'edge_after', 'strong_before', 'strong_after'])
            for n, g, mb, ma in rows:
                w.writerow([n, g, '%.3f' % mb['flat'], '%.3f' % ma['flat'], mb['tones'], ma['tones'], '%.1f' % mb['edge'], '%.1f' % ma['edge'], '%.2f' % mb['strong'], '%.2f' % ma['strong']])
    for g in ('boss', 'fiend', 'npc', 'guard'):
        r = [x for x in rows if x[1] == g]
        if not r: continue
        f = lambda k, s: np.mean([x[s][k] for x in r])
        print('%-6s n=%3d  flat %.3f -> %.3f   tones %4.0f -> %4.0f   edge %.1f -> %.1f   strong %.2f -> %.2f' % (
            g, len(r), f('flat', 2), f('flat', 3), f('tones', 2), f('tones', 3), f('edge', 2), f('edge', 3), f('strong', 2), f('strong', 3)))
    return rows


if __name__ == '__main__':
    main(sys.argv[1:])
