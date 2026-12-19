"""Painter for the natural block faces (stone, soil, sand, bark; epic 2, round two, 19/12/2026).

Why a sampler and not smoothed noise.  The older builders (finish_lib.fnoise + levels) cut a gaussian-filtered noise field into five
levels.  Smoothing makes every cluster a round blob (mean size 4 to 6 pixels where vanilla's is 2 to 3) and rank-cutting spaces the
tones evenly, so no tone is "next to" another the way a hand-painted ramp is.  Here a face is a field of integer levels sampled from
a small Markov random field on the 16x16 torus (so it tiles), and the field is what an artist does by hand in miniature:

    * coupling is on the level DISTANCE (|a - b|), so neighbours prefer the same or the next tone and a jump of three is rare
      (soft steps, no speckle);
    * horizontal and vertical couplings are separate (jh, jv): stone runs in horizontal dashes, bark in vertical lanes, soil in
      round clumps (jh = jv), sand in tiny clumps;
    * the share of each level is fixed up front (`shares`), as a painter fixes how much of each tone the face gets;
    * `bias` (16x16xN, optional) lets the hand-placed structure (a vein, a crack, a pebble) pull levels where it must be, and the
      sampler fills the rest around it.

`candidates()` draws many seeds and keeps the one whose numbers (tex_metric) sit closest to a target band, so a face is chosen by the
metric first and by eye second; the chosen seed is stored in the face's spec, so the art stays editable and reproducible.

    paint(shares, jh, jv, seed, temp=..., bias=None) -> int array (16, 16) of levels 0..n-1
    colour(levels, ramp) -> uint8 (16, 16, 3)
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

S = 16


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def paint(shares, jh=1.0, jv=1.0, seed=0, temp=1.0, sweeps=60, jd=0.0, bias=None, fixed=None, rounds=5):
    """Levels sampled by Gibbs sweeps.  shares: target fraction per level (sums to 1 after normalising).  fixed: optional dict
    {(x, y): level} of pixels the sampler may not change (hand-placed structure)."""
    free = isinstance(shares, int)  # an int: that many levels, no share control (the bias map decides)
    n = shares if free else len(shares)
    tgt = np.full(n, 1.0 / n) if free else np.asarray(shares, float)
    tgt = tgt / tgt.sum()
    prior = np.zeros(n) if free else -np.log(tgt)
    rng = np.random.default_rng(seed)
    lv = np.arange(n)
    k = rng.choice(n, size=(S, S), p=tgt)
    fixed = fixed or {}
    for (x, y), v in fixed.items():
        k[y, x] = v
    for r in range(rounds):
        for sw in range(sweeps // rounds):
            order = rng.permutation(S * S)
            for idx in order:
                y, x = divmod(int(idx), S)
                if (x, y) in fixed:
                    continue
                kl, kr = k[y, (x - 1) % S], k[y, (x + 1) % S]
                ku, kd = k[(y - 1) % S, x], k[(y + 1) % S, x]
                cost = jh * (np.abs(lv - kl) + np.abs(lv - kr)) + jv * (np.abs(lv - ku) + np.abs(lv - kd)) + prior
                if jd:
                    for dy, dx in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                        cost = cost + jd * np.abs(lv - k[(y + dy) % S, (x + dx) % S])
                if bias is not None:
                    cost = cost + bias[y, x]
                p = np.exp(-(cost - cost.min()) / temp)
                p /= p.sum()
                k[y, x] = rng.choice(n, p=p)
        if free:
            continue
        have = np.bincount(k.ravel(), minlength=n) / (S * S)
        prior += 0.8 * (np.log(have + 0.02) - np.log(tgt))
    return k


def colour(k, ramp):
    rgb = [hexrgb(c) if isinstance(c, str) else c for c in ramp]
    out = np.zeros((S, S, 3), np.uint8)
    for i, c in enumerate(rgb):
        out[k == i] = c
    return out


def shift(k, dx=0, dy=0):
    return np.roll(np.roll(k, dy, 0), dx, 1)


def score(rgb, target):
    """Distance of a face's metrics from a target {metric: (lo, hi)} band, summed relative overshoot (0 = inside everywhere)."""
    import tex_metric as M
    m = M.measure(rgb)
    s = 0.0
    for key, (lo, hi) in target.items():
        v = m[key]
        w = max(hi - lo, 1e-6)
        if v < lo:
            s += (lo - v) / w
        elif v > hi:
            s += (v - hi) / w
    return s, m


def candidates(make, seeds, target):
    """make(seed) -> rgb face; returns the list of (score, seed, rgb) best first."""
    out = []
    for sd in seeds:
        rgb = make(sd)
        s, _ = score(rgb, target)
        out.append((s, sd, rgb))
    out.sort(key=lambda t: (t[0], t[1]))
    return out


def target_bias(tgt, weight, n):
    """Cost map pulling each pixel toward the level `tgt[y, x]` (float map): weight x |level - tgt|."""
    lv = np.arange(n)[None, None, :]
    return weight * np.abs(lv - np.asarray(tgt, float)[:, :, None])


def paint_fast(shares, jh=1.0, jv=1.0, seed=0, temp=1.0, sweeps=60, jd=0.0, bias=None, fixed=None, rounds=5):
    """Same model as `paint`, sampled with checkerboard sweeps (all pixels of one parity at once; valid because the couplings are to the four
    neighbours): about 100 times faster, a different random stream.  The woods were drawn with `paint` and keep it so their seeds stay valid;
    everything from the stone pass on uses this one."""
    free = isinstance(shares, int)
    n = shares if free else len(shares)
    tgt = np.full(n, 1.0 / n) if free else np.asarray(shares, float)
    tgt = tgt / tgt.sum()
    prior = np.zeros(n) if free else -np.log(tgt)
    rng = np.random.default_rng(seed)
    lv = np.arange(n)[None, None, :]
    k = rng.choice(n, size=(S, S), p=tgt)
    fixed = fixed or {}
    fm = np.zeros((S, S), bool)
    for (x, y), v in fixed.items():
        k[y, x] = v
        fm[y, x] = True
    par = (np.add.outer(np.arange(S), np.arange(S)) % 2)
    for r in range(rounds):
        for sw in range(sweeps // rounds):
            for q in (0, 1):
                kl, kr = np.roll(k, 1, 1)[..., None], np.roll(k, -1, 1)[..., None]
                ku, kd = np.roll(k, 1, 0)[..., None], np.roll(k, -1, 0)[..., None]
                cost = jh * (np.abs(lv - kl) + np.abs(lv - kr)) + jv * (np.abs(lv - ku) + np.abs(lv - kd)) + prior[None, None, :]
                if jd:
                    for dy, dx in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                        cost = cost + jd * np.abs(lv - np.roll(np.roll(k, -dy, 0), -dx, 1)[..., None])
                if bias is not None:
                    cost = cost + bias
                p = np.exp(-(cost - cost.min(axis=2, keepdims=True)) / temp)
                p /= p.sum(axis=2, keepdims=True)
                u = rng.random((S, S, 1))
                new = (p.cumsum(axis=2) < u).sum(axis=2).clip(0, n - 1)
                m = (par == q) & ~fm
                k = np.where(m, new, k)
        if free:
            continue
        have = np.bincount(k.ravel(), minlength=n) / (S * S)
        prior += 0.8 * (np.log(have + 0.02) - np.log(tgt))
    return k
