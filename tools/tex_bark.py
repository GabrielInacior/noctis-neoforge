"""Bark and clean-grain builders on top of tex_paint (epic 2, round two).

A log side is vertical lanes of 2 to 3 pixels separated by dashed fissures (vanilla: oak_log and spruce_log are lanes of one body
tone with 1 to 3 pixel vertical runs, short dark fissures, a lit pixel right of each).  Hand-placed here: the fissures (`trace`),
and the features that give the wood its identity (stubs, knots, strands, grooves).  Sampled: everything between them.

    trace(x, y, "ddlddr")      pixels of a stroke starting at (x, y): d down, l down-left, r down-right, L left, R right
    bark(...)                  -> grid text of ramp digits (the language of tools/wood_art.py)
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P

MOVES = {"d": (0, 1), "l": (-1, 1), "r": (1, 1), "L": (-1, 0), "R": (1, 0), "u": (0, -1)}


def trace(x, y, moves):
    pts = [(x % 16, y % 16)]
    for m in moves:
        dx, dy = MOVES[m]
        x, y = x + dx, y + dy
        pts.append((x % 16, y % 16))
    return pts


def grid_text(k, ch="0123456789"):
    return "\n".join("".join(ch[v] for v in row) for row in k)


def bark(shares, seed, jh=0.4, jv=0.95, temp=1.9, fissures=(), dark=0, lit=None, shade=None, extra=None, sweeps=60):
    """fissures: list of traces (pixel lists); each pixel is a fixed `dark` level, its right neighbour `lit` and left neighbour
    `shade` when those are given (and free).  extra: {(x, y): level} hand-placed pixels, they win over everything."""
    fixed = {}
    for tr in fissures:
        for x, y in tr:
            fixed[(x, y)] = dark
    for tr in fissures:
        for x, y in tr:
            if lit is not None and ((x + 1) % 16, y) not in fixed:
                fixed[((x + 1) % 16, y)] = lit
            if shade is not None and ((x - 1) % 16, y) not in fixed:
                fixed[((x - 1) % 16, y)] = shade
    if extra:
        fixed.update(extra)
    k = P.paint(shares, jh, jv, seed, temp=temp, fixed=fixed, sweeps=sweeps)
    return k


def best(make, seeds, target=None, keep=4):
    """Try seeds, return [(score, seed, k)] best first; target is a {metric: (lo, hi)} band (tex_metric names)."""
    import tex_metric as M
    out = []
    for sd in seeds:
        k = make(sd)
        out.append((sd, k))
    return out


def board_map(kind, heights=None, widths=None):
    """Board id and the position across the board for each pixel.  kind 'h': boards stacked top to bottom (heights incl. the gap row
    at the end of each); 'v': side by side; 'd': 45 degree slats of `heights[0]` pixels (x + y)."""
    bid = np.zeros((16, 16), int)
    pos = np.zeros((16, 16), int)
    size = np.zeros((16, 16), int)
    if kind in "hv":
        edges = np.cumsum([0] + list(heights))
        assert edges[-1] == 16, edges
        for i in range(len(heights)):
            for t in range(edges[i], edges[i + 1]):
                for u in range(16):
                    y, x = (t, u) if kind == "h" else (u, t)
                    bid[y, x], pos[y, x], size[y, x] = i, t - edges[i], heights[i]
    else:
        w = heights[0]
        for y in range(16):
            for x in range(16):
                d = (x + y) % 16
                bid[y, x], pos[y, x], size[y, x] = d // w, d % w, w
    return bid, pos, size


def planks(seed, kind="h", heights=(4, 4, 4, 4), n=7, tops=(5, 4, 4, 3), gap_levels=(0, 0, 0, 1), joints=(), extra=None,
           jh=1.1, jv=0.25, temp=1.4, weight=0.9, wave=None, lit_rows=None):
    """Planks: boards with a one-pixel dark gap at the end of each (gap_levels sampled per pixel), body tones pulled toward `tops[row
    in board]`, long runs along the grain.  joints: list of (u, board) end joints (a dark line across the board, 1 px, with a lit px
    after it).  wave: (amplitude, period) shifts the target along the grain (S-shaped ripple).  Always written along the grain on
    the 'h' layout and transposed for 'v'; 'd' is sampled directly."""
    rng = np.random.default_rng(seed + 991)
    bid, pos, size = board_map(kind, heights)
    tgt = np.zeros((16, 16))
    fixed = {}
    for y in range(16):
        for x in range(16):
            p, sz = pos[y, x], size[y, x]
            u = x if kind in "hd" else y
            if p == sz - 1 and kind != "d":
                lv = gap_levels[int(rng.integers(len(gap_levels)))]
                fixed[(x, y)] = lv
                continue
            if kind == "d" and p == sz - 1:
                fixed[(x, y)] = gap_levels[int(rng.integers(len(gap_levels)))]
                continue
            row = min(p, len(tops) - 1)
            t = tops[row] if sz - 1 >= len(tops) or p < len(tops) else tops[-1]
            if p == sz - 2 and sz - 1 > 2:
                t = min(t, tops[-1])
            if wave:
                t += wave[0] * np.sin((u + 3.1 * bid[y, x]) * 2 * np.pi / wave[1])
            tgt[y, x] = t
    for (u, b) in joints:  # end joints
        for y in range(16):
            for x in range(16):
                if bid[y, x] == b and pos[y, x] < size[y, x] - 1:
                    uu = x if kind in "hd" else y
                    if uu == u % 16:
                        fixed[(x, y)] = 1
                    elif uu == (u + 1) % 16:
                        fixed[(x, y)] = max(tgt[y, x], 4)
    if extra:
        fixed.update(extra)
    bias = P.target_bias(tgt, weight, n)
    if kind == "v":  # sample along y with the grain, then it is already laid out: couplings swapped
        jh, jv = jv, jh
    return P.paint(n, jh, jv, seed, temp=temp, bias=bias, fixed=fixed)
