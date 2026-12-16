"""Clean-by-construction block face engine (the density pass since 16/12/2026, replaces the noise engine).

Vanilla faces are clean: few tones, coherent clusters and strokes, a clear material shape, nothing alone as a speckle.
So the variation here is not noise. For every face:

1. Regions (bricks, planks, facets) and strokes are found from the original art. Strokes (mortar, gold lines, runes,
   outlines, small accents) and anything under a glow overlay are never touched: they are the identity.
2. Each body gets a LOW-FREQUENCY, STROKE-ORIENTED field: white noise smoothed along the material grain (horizontal
   streaks for stone, diagonals for slate, vertical for logs and basalt, long runs for planks, round blobs for dirt and
   flesh, small clusters for sand), quantised to -1, 0, +1 tone steps (rarely 2) so it comes out as clusters of 3 to 8
   pixels. Each brick or plank also gets its own offset of a step. Bricks and planks get a lighter top/left rim row and a
   darker bottom/right rim row.
3. The steps are taken from the pixel's own colour (hue kept) and are small, like vanilla's.
4. Despeckle: single pixels and 2 pixel islands are merged into the neighbouring tone, checkerboards cannot survive.
5. Dark faces get their darks lifted a little so the grain is legible.

Deterministic: the seed is the CRC32 of the file name. Cleanliness is measured by tools/clean_metric.py.
"""
import numpy as np

from density import S, components, depth_map, lit_edges, lum, roll, seed_of, shade, split_ore


# kind: kernel family; p: share of body pixels at -1 and at +1 (each); p2: share at -2/+2 each; U: (lo, frac, hi) tone step in
# luminance units; cell: share of bodies that get a +-1 offset of their own; bevel: rim rows on bodies of at least 8 px
# blob: weight of the round blob field mixed into the stroke field
CLEAN = {
    "stone": dict(kind="h", p=0.20, p2=0.02, U=(4.5, 0.07, 9.0), cell=0.35, bevel=1, blob=0.5, link=24),
    "stone_bricks": dict(kind="h", p=0.20, p2=0.02, U=(4.5, 0.07, 9.0), cell=0.45, bevel=1, blob=0.5, link=24),
    "slate": dict(kind="d", p=0.22, p2=0.02, U=(4.0, 0.07, 8.0), cell=0.30, bevel=0, blob=0.5, link=24, dark_to=30),
    "slate_bricks": dict(kind="d", p=0.20, p2=0.02, U=(4.0, 0.07, 8.0), cell=0.45, bevel=1, blob=0.5, link=24),
    "deep": dict(kind="d", p=0.22, p2=0.03, U=(4.0, 0.08, 8.0), cell=0.30, bevel=0, blob=0.5, link=24, dark_to=30),
    "basalt": dict(kind="v", p=0.22, p2=0.02, U=(4.0, 0.07, 8.0), cell=0.30, bevel=0, blob=0.4, link=24),
    "obsidian": dict(kind="d", p=0.15, p2=0.0, U=(3.5, 0.06, 6.0), cell=0.0, bevel=0, blob=0.6, link=24),
    "wood_planks": dict(kind="run", p=0.22, p2=0.02, U=(4.0, 0.07, 8.5), cell=0.50, bevel=1, blob=0.3, link=24),
    "wood_log": dict(kind="v", p=0.22, p2=0.02, U=(4.0, 0.07, 8.5), cell=0.30, bevel=0, blob=0.3, link=24),
    "wood_top": dict(kind="blob", p=0.18, p2=0.0, U=(4.0, 0.06, 7.5), cell=0.0, bevel=0, blob=1.0, link=24),
    "soil": dict(kind="blob", p=0.22, p2=0.02, U=(4.0, 0.08, 8.5), cell=0.0, bevel=0, blob=1.0, link=30, pebbles=2),
    "sod": dict(kind="blob", p=0.22, p2=0.02, U=(4.0, 0.08, 8.0), cell=0.0, bevel=0, blob=1.0, link=30),
    "sand": dict(kind="small", p=0.20, p2=0.0, U=(3.5, 0.045, 6.0), cell=0.0, bevel=0, blob=1.0, link=30),
    "snow": dict(kind="small", p=0.15, p2=0.0, U=(2.5, 0.02, 4.0), cell=0.0, bevel=0, blob=1.0, link=30),
    "ice": dict(kind="d", p=0.15, p2=0.0, U=(2.5, 0.03, 5.0), cell=0.0, bevel=0, blob=0.8, link=30),
    "ore": dict(kind="h", p=0.20, p2=0.02, U=(4.0, 0.07, 8.0), cell=0.0, bevel=0, blob=0.5, link=24, ore=True),
    "flesh": dict(kind="blob", p=0.22, p2=0.03, U=(4.0, 0.08, 9.0), cell=0.30, bevel=0, blob=1.0, link=26),
    "bone": dict(kind="v", p=0.20, p2=0.0, U=(4.0, 0.06, 7.5), cell=0.30, bevel=0, blob=0.6, link=24),
    "crystal": dict(kind="d", p=0.15, p2=0.0, U=(4.0, 0.06, 8.0), cell=0.0, bevel=0, blob=0.5, link=22),
    "metal": dict(kind="v", p=0.15, p2=0.0, U=(3.5, 0.05, 7.0), cell=0.0, bevel=0, blob=0.4, link=22),
    "foliage": dict(kind="blob", p=0.22, p2=0.02, U=(4.0, 0.08, 8.0), cell=0.0, bevel=0, blob=1.0, link=30),
    "cloth": dict(kind="small", p=0.15, p2=0.0, U=(3.5, 0.05, 6.5), cell=0.0, bevel=0, blob=1.0, link=24),
    "art": dict(kind="small", p=0.12, p2=0.0, U=(3.0, 0.04, 5.5), cell=0.0, bevel=0, blob=1.0, link=24),
    "plain": dict(kind="small", p=0.15, p2=0.0, U=(3.5, 0.05, 6.5), cell=0.0, bevel=0, blob=1.0, link=24),
}


def _kernel(kind):
    """List of (dy, dx, weight). Elongated along the grain so the smoothed noise forms strokes."""
    k = []
    if kind in ("h", "run"):
        n = 3 if kind == "h" else 5
        for dx in range(-n, n + 1):
            w = 1.0 - abs(dx) / (n + 1.5)
            k += [(0, dx, w), (1, dx, 0.3 * w), (-1, dx, 0.3 * w)]
    elif kind == "v":
        for dy in range(-3, 4):
            w = 1.0 - abs(dy) / 4.5
            k += [(dy, 0, w), (dy, 1, 0.3 * w), (dy, -1, 0.3 * w)]
    elif kind == "d":
        for t in range(-3, 4):
            w = 1.0 - abs(t) / 4.5
            k += [(t, t, w), (t, t + 1, 0.3 * w), (t + 1, t, 0.3 * w)]
    elif kind == "small":
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                k.append((dy, dx, 1.0 if (dy, dx) == (0, 0) else 0.6 if 0 in (dy, dx) else 0.35))
    else:  # blob
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                r2 = dy * dy + dx * dx
                if r2 <= 5:
                    k.append((dy, dx, np.exp(-r2 / 3.0)))
    return k


def _smooth(white, kern):
    out = np.zeros_like(white)
    for dy, dx, w in kern:
        out += w * roll(white, dy, dx)
    return (out - out.mean()) / (out.std() + 1e-9)


def _quantise(f, p, p2):
    """Standard-normal-ish field to integer steps with exact shares: p at -1 and +1 each, p2 at -2 and +2 each."""
    flat = np.sort(f.ravel())
    n = flat.size
    lo1, hi1 = flat[int(n * p)], flat[int(n * (1 - p)) - 1]
    lo2, hi2 = flat[int(n * p2)], flat[int(n * (1 - p2)) - 1]
    k = np.zeros(f.shape, int)
    k[f <= lo1] = -1
    k[f >= hi1] = 1
    if p2 > 0:
        k[f <= lo2] = -2
        k[f >= hi2] = 2
    return k


def _modal_neighbour(k, y, x, body, own):
    vals = []
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ny, nx = (y + dy) % S, (x + dx) % S
        if body[ny, nx]:
            vals.append(int(k[ny, nx]))
    if not vals:
        return own
    best = max(set(vals), key=lambda v: (vals.count(v), -abs(v - own)))
    return best


def despeckle(k, body, protected, min_cluster=3):
    """No lone pixels, no 2 pixel islands, no checkerboards: they are merged into the surrounding tone."""
    k = k.copy()
    for _ in range(4):
        changed = False
        # isolated pixels (no 4-neighbour with the same step)
        for y in range(S):
            for x in range(S):
                if not body[y, x] or protected[y, x]:
                    continue
                same = sum(1 for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)) if body[(y + dy) % S, (x + dx) % S] and k[(y + dy) % S, (x + dx) % S] == k[y, x])
                if same == 0:
                    nv = _modal_neighbour(k, y, x, body, k[y, x])
                    if nv != k[y, x]:
                        k[y, x] = nv
                        changed = True
        # small clusters
        lab = -np.ones((S, S), int)
        comp = 0
        for y in range(S):
            for x in range(S):
                if lab[y, x] >= 0 or not body[y, x]:
                    continue
                lab[y, x] = comp
                st = [(y, x)]
                cells = []
                while st:
                    cy, cx = st.pop()
                    cells.append((cy, cx))
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ny, nx = (cy + dy) % S, (cx + dx) % S
                        if body[ny, nx] and lab[ny, nx] < 0 and k[ny, nx] == k[y, x]:
                            lab[ny, nx] = comp
                            st.append((ny, nx))
                if len(cells) < min_cluster and not any(protected[c] for c in cells):
                    for cy, cx in cells:
                        # take the most common step among all neighbours outside the cluster
                        vals = []
                        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            ny, nx = (cy + dy) % S, (cx + dx) % S
                            if body[ny, nx] and lab[ny, nx] != comp:
                                vals.append(int(k[ny, nx]))
                        if vals:
                            nv = max(set(vals), key=lambda v: (vals.count(v), -abs(v)))
                            if nv != k[cy, cx]:
                                k[cy, cx] = nv
                                changed = True
                comp += 1
        if not changed:
            break
    return k


STRENGTH = dict(p=1.6, U=2.0, ulo=1.7)


def clean_face(rgba, name, rec_name, over=None, protect=None):
    """rgba uint8 (16,16,4) -> cleaned rgba. rec_name selects the CLEAN row."""
    r = dict(CLEAN.get(rec_name, CLEAN["plain"]))
    if over:
        r.update(over)
    rng = np.random.default_rng(seed_of(name))
    mask = rgba[..., 3] > 0
    if mask.sum() < 20:
        return rgba
    rgb0 = rgba[..., :3].astype(float)
    prot = np.zeros((S, S), bool) if protect is None else protect
    L0 = lum(rgb0)
    cls = split_ore(rgb0, mask.astype(float)) if r.get("ore") else None

    key = rgb0 + (cls[..., None] * 400.0 if cls is not None else 0)
    lab, n = components(key, mask.astype(float), r["link"])
    depth = depth_map(lab)
    area = np.bincount(lab[mask], minlength=n)
    maxd = np.array([depth[lab == i].max() if (lab == i).any() else 0 for i in range(n)])
    body_r = (maxd >= 2) & (area >= 8)
    body = body_r[np.clip(lab, 0, n - 1)] & mask & ~prot
    if cls is not None:
        body &= ~cls  # ore clusters stay as drawn (they already carry their highlight and shadow)
    if body.sum() < 8:
        return rgba

    # stroke-oriented field, quantised to tone steps
    kern = _kernel(r["kind"])
    f = _smooth(rng.normal(size=(S, S)), kern)
    if r["blob"] > 0 and r["kind"] not in ("blob",):
        f = f + r["blob"] * _smooth(rng.normal(size=(S, S)), _kernel("blob"))
    k = _quantise(f, min(0.38, r["p"] * STRENGTH["p"]), r["p2"] * STRENGTH["p"])
    # per brick offset (only when there are several bodies)
    if r["cell"] > 0:
        ids = [i for i in range(n) if body_r[i]]
        if len(ids) >= 3:
            off = np.zeros(n, int)
            pick = list(rng.permutation(ids))
            m = int(round(len(ids) * r["cell"]))
            for j, i in enumerate(pick[:m]):
                off[i] = 1 if j % 2 == 0 else -1
            k = k + off[np.clip(lab, 0, n - 1)]
    # light from the top left: lit rim rows up, shaded rim rows down (only inside bodies with a rim)
    if r["bevel"]:
        le = lit_edges(lab)
        rim = depth == 1
        k = k + np.where(rim & body & (le > 0), 1, 0) - np.where(rim & body & (le < 0), 1, 0)
    k = np.clip(k, -2, 2)
    k = despeckle(k, body, np.zeros((S, S), bool))
    # sparse pebbles for soils: a lighter 2 pixel stone with a shadow below it, at most a couple per face
    if r.get("pebbles"):
        cand = np.argwhere(body & (k == 0))
        for _ in range(r["pebbles"]):
            if len(cand) == 0:
                break
            y, x = cand[rng.integers(len(cand))]
            for dy, dx, v in ((0, 0, 2), (0, 1, 1), (1, 0, -1), (1, 1, -1)):
                yy, xx = (y + dy) % S, (x + dx) % S
                if body[yy, xx]:
                    k[yy, xx] = v

    U = np.clip(L0 * r["U"][1] * STRENGTH["U"], r["U"][0] * STRENGTH["ulo"], r["U"][2] * 1.3)
    dl = k * U
    if r.get("dark_to"):
        meanL = float(L0[mask].mean())
        if meanL < r["dark_to"]:
            dl = dl + np.where(body, min(8.0, (r["dark_to"] - meanL) * 0.45), 0.0)
    out = np.where(body[..., None], shade(rgb0, np.where(body, dl, 0.0)), rgb0)
    res = rgba.copy()
    res[..., :3] = np.clip(np.round(out), 0, 255).astype(np.uint8)
    return res
