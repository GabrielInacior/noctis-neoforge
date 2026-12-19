"""Leaves of the Limiar and Gehena (texture round two, 19/12/2026): clumps of leaf cells with a dark gap, a lit upper left and holes.

Vanilla's leaves are not speckle: they are clusters of 2 to 4 pixels (a leaf or a tuft), each a little lighter at its upper left, separated
by a dark gap that is open to the sky in 1 to 3 pixel holes; about a third of the face is transparent.  Each wood's leaf shape is a Voronoi
metric on the torus: round clusters, diamond (pointed) leaves, tall strands, wide fans, diagonal needles, scales.  Gap pixels are the holes
(with the share `hole` of them open) so the openings are connected shapes, never lone pixels.

    python tools/tex_leaves.py --sheet OUT.png          review sheet on a leaf-green ground
"""
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P
import tex_soil as SO

OFFS = (-38, -18, -5, 8, 21)

# name: (base colour, style, cells, hole share, hand marks)
LEAVES = {
    "ghostwood_leaves": ("#2f6a66", "round", 16, .30),
    "thornwood_leaves": ("#94263b", "diamond", 18, .30),
    "mournwood_leaves": ("#4a2a5c", "strand", 14, .42),
    "bonewood_leaves": ("#d4ceb6", "fan", 12, .36),
    "dunecypress_leaves": ("#6a7229", "scale", 20, .26),
    "frostpine_leaves": ("#4e7592", "needle", 20, .34),
    "garnet_leaves": ("#8a2040", "round", 15, .13),
    "wine_leaves": ("#5c1a3c", "diamond", 15, .13),
    "pale_leaves": ("#5f8294", "fan", 14, .16),
    "cinderwood_leaves": ("#7a706c", "round", 15, .38),
}
SEEDS_FILE = Path(__file__).with_name("tex_leaves_seeds.json")
import json
SEEDS = json.loads(SEEDS_FILE.read_text()) if SEEDS_FILE.exists() else {}


def centres(seed, n, style):
    rng = np.random.default_rng(seed + 31)
    g = {12: (4, 3), 14: (4, 4), 15: (4, 4), 16: (4, 4), 18: (5, 4), 20: (5, 4)}.get(n, (4, 4))
    pts = []
    for j in range(g[1]):
        for i in range(g[0]):
            x = (i + .5) * 16 / g[0] + (rng.random() - .5) * 3.2 + (16 / g[0] / 2 if style == "scale" and j % 2 else 0)
            y = (j + .5) * 16 / g[1] + (rng.random() - .5) * 3.2
            pts.append((x % 16, y % 16))
    return pts


def cell_map(pts, style):
    ids = np.zeros((16, 16), int)
    d1 = np.zeros((16, 16))
    for y in range(16):
        for x in range(16):
            best = (1e9, 0)
            for i, (px, py) in enumerate(pts):
                dx = min(abs(x - px), 16 - abs(x - px))
                dy = min(abs(y - py), 16 - abs(y - py))
                sx, sy = ((x - px + 8) % 16) - 8, ((y - py + 8) % 16) - 8
                if style == "round":
                    d = dx * dx + dy * dy
                elif style == "diamond":
                    d = (dx + dy) ** 2 * .8
                elif style == "strand":
                    d = dx * dx * 1.7 + dy * dy * .22
                elif style == "fan":
                    d = dx * dx * .3 + dy * dy * 1.6
                elif style == "scale":
                    d = dx * dx + dy * dy * 1.5 + (0 if sy >= 0 else 2.5)
                else:  # needle: elongated along the diagonal
                    u, v = (sx + sy) * .7, (sx - sy) * .7
                    d = u * u * .22 + v * v * 1.6
                if d < best[0]:
                    best = (d, i)
            ids[y, x], d1[y, x] = best[1], best[0]
    return ids, pts


def build(name, seed=None):
    base, style, n, hole = LEAVES[name]
    sd = SEEDS.get(name, zlib.crc32(name.encode()) % 900) if seed is None else seed
    rng = np.random.default_rng(sd)
    pts = centres(sd, n, style)
    ids, _ = cell_map(pts, style)
    pal = SO.palette(base, OFFS, .95)
    gap = (ids != np.roll(ids, -1, 1)) | (ids != np.roll(ids, -1, 0))
    em = SO.emit_from_files(name)
    keep = {(x, y) for x, y, _, _ in em}
    jit = [rng.normal(0, .55) for _ in pts]
    tgt = np.zeros((16, 16))
    fixed = {}
    open_ = np.zeros((16, 16), bool)
    for y in range(16):
        for x in range(16):
            px, py = pts[ids[y, x]]
            dx, dy = ((x - px + 8) % 16) - 8, ((y - py + 8) % 16) - 8
            tgt[y, x] = 2.6 + jit[ids[y, x]] - (dx + dy) / 3.2
            if gap[y, x] and rng.random() < .8:
                fixed[(x, y)] = 0
                if (x, y) not in keep and (x, y) in fixed and rng.random() < hole * 2.1:
                    open_[y, x] = True
    k = P.paint_fast(5, .5, .5, sd, temp=1.5, bias=P.target_bias(tgt, 1.5, 5), fixed=fixed)
    out = np.zeros((16, 16, 4), np.uint8)
    for y in range(16):
        for x in range(16):
            out[y, x, :3] = pal[int(k[y, x])]
            out[y, x, 3] = 0 if open_[y, x] else 255
    for x, y, col, e in em:
        out[y, x, :3] = (0xd6, 0x5d, 0x15)
        out[y, x, 3] = 255
    return out, [(x, y, (0xd6, 0x5d, 0x15), e) for x, y, _, e in em]


def search(count=20):
    import tex_metric as M
    out = dict(SEEDS)
    for n, (base, style, cells, hole) in LEAVES.items():
        b0 = zlib.crc32(n.encode()) % 900
        best = None
        for sd in range(b0, b0 + count):
            rgba, _ = build(n, sd)
            tr = float((rgba[..., 3] == 0).mean())
            m = M.measure(rgba[..., :3])
            s = abs(tr - hole) * 6 + abs(m["cl"] - 2.6) * .3 + max(0, m["lowf"] - .14)
            if best is None or s < best[0]:
                best = (s, sd, tr)
        out[n] = best[1]
        print(f"{n:22s} seed {best[1]} transparent {best[2]:.2f} (aim {hole})")
    SEEDS_FILE.write_text(json.dumps(out, indent=1, sort_keys=True))


def spec(name):
    rgba, em = build(name)
    return rgba, em


SPECS = {n: (lambda n=n: spec(n)) for n in LEAVES}

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--search":
        search()
