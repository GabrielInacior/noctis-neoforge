"""Round twelve brick engine (19/12/2026): vanilla's stone-brick craft as a function.

Vanilla stone_bricks (read with tools/tex8_dump.py): courses 8 px high; every brick has a 1 px lit top row and left column (two tones above the
body), a calm body of one tone with sparse two-pixel grain, and a mortar that is only ONE tone under the body (the bottom row and the right column).
Courses offset, joints never stack.  This kit draws that for any layout, then lets each material add its own motif on top.

    wall(spec) -> (16, 16, 3) uint8

spec keys: base/shade/light (hex ramp anchors), k (contrast, 1 = vanilla stone), courses [(h, offset, [widths])] (h and widths include the 1 px mortar),
mort (tone index of the mortar, 0 darkest .. 3 body), hl (tones the top and left edge sit above the body), inner (tone under the body for the
inner bottom and right row of bricks big enough), body (body tone index), var (brick to brick tone drift), grain (share of the body that carries
grain), seed, stamps [(x, y, rows, {char: hex})] ('0'-'6' use the ramp, '.' keeps), px [(x, y, tone_or_hex)].
"""
import random

import numpy as np


def h2c(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


D = [-34, -20, -7, 0, 7, 26, 44]


KB = 0.9


def lum(c):
    return float(c @ (.299, .587, .114))


def ramp(base, shade=None, light=None, k=1.0):
    """Seven tones whose luminance sits D (times k) from the base; darks lean to `shade`, lights to `light`."""
    b = h2c(base)
    L = max(lum(b), 20.0)
    sh = h2c(shade) if shade else b * 0.30
    li = h2c(light) if light else np.minimum(255, b * 0.6 + 140)
    out = []
    for i, d in enumerate(D):
        f = 1 + k * d * min(1.0, 0.55 + L / 240) / L
        c = b * f
        if i < 3:
            m = .25 * (3 - i) / 3
            c = c * (1 - m) + sh * m * (c.mean() / max(sh.mean(), 1))
        elif i > 3:
            m = .16 * (i - 3) / 3
            c = c * (1 - m) + li * m * (c.mean() / max(li.mean(), 1))
        mx = c.max()
        if mx > 255:
            c = c * (255 / mx)
        out.append(np.clip(c, 0, 255))
    return out


def wall(spec, with_ramp=False):
    pal = ramp(spec["base"], spec.get("shade"), spec.get("light"), spec.get("k", 1.0) * KB)
    mr = spec.get("mratio")
    if mr:
        # round twelve, owner pass (20/12/2026): the joint sits at a fixed share of the body tone (vanilla stone bricks 0.70, tuff 0.61, deepslate 0.55)
        # instead of the ramp's darkest tone, so the mortar stays close to the brick and the wall does not read as a dark grid
        body_c = pal[spec.get("body", 3)]
        m = np.clip(body_c * mr, 0, 255)
        pal[0] = m * 0.92
        pal[1] = m
        pal[2] = np.clip(body_c * (mr + (1 - mr) * .5), 0, 255)
    rng = random.Random(spec.get("seed", 1))
    img = np.zeros((16, 16, 3))
    tone = np.full((16, 16), 3, int)
    mort = spec.get("mort", 2)
    hl = spec.get("hl", 2)
    inner = spec.get("inner", 0)
    body = spec.get("body", 3)
    var = spec.get("var", 1)
    grain = spec.get("grain", 0.9)
    y0 = 0
    prev = 0
    nb = 0
    for (h, off, widths) in spec["courses"]:
        assert sum(widths) == 16, (spec["courses"], widths)
        x0 = off
        for w in widths:
            t = body
            bt = spec.get("btone")
            if bt:
                t = bt[nb % len(bt)]
            elif var:
                d = rng.choice([-var, 0, 0, 0, var])
                if d == prev:
                    d = 0
                prev = d
                t = body + d
            cells = {}
            for ly in range(h):
                for lx in range(w):
                    if lx == w - 1 or ly == h - 1:
                        tt = mort + (1 if rng.random() < spec.get("mnoise", .32) and mort < 3 else 0)
                    elif ly == 0 or lx == 0:
                        tt = min(6, t + hl - (1 if rng.random() < spec.get("hnoise", .28) else 0))
                    elif (ly == h - 2 and h >= 5) or (lx == w - 2 and w >= 5):
                        tt = t - inner
                    else:
                        tt = t
                    cells[(lx, ly)] = tt
            nb += 1
            if spec.get("panel") and w >= 7 and h >= 7:
                for ly in range(2, h - 2):
                    for lx in range(2, w - 2):
                        if ly == 2 or lx == 2:
                            cells[(lx, ly)] = t - 1
                        elif ly == h - 3 or lx == w - 3:
                            cells[(lx, ly)] = t + 1
            if spec.get("chamfer") and w >= 6 and h >= 6:
                for c in ((0, 0), (w - 2, 0), (0, h - 2), (w - 2, h - 2)):
                    cells[c] = mort
            # grain: smooth random field over the body, top and bottom shares go one tone up or down (blotches 2 to 4 px, soft steps)
            inside = [(lx, ly) for ly in range(1, h - 1) for lx in range(1, w - 1)
                      if cells[(lx, ly)] == t and not (spec.get('panel') and 2 <= lx <= w - 3 and 2 <= ly <= h - 3 and False)]
            if inside:
                r = {(lx, ly): rng.random() for ly in range(h) for lx in range(w)}
                sm = {c: (r[c] * 2 + r.get((c[0] - 1, c[1]), r[c]) + r.get((c[0], c[1] - 1), r[c])) / 4 for c in inside}
                order = sorted(inside, key=lambda c: sm[c])
                n = len(order)
                share = spec.get("grain", 1.3) / 3.2
                for c in order[:int(n * share)]:
                    cells[c] = t - 1
                for c in order[n - int(n * share):]:
                    cells[c] = t + 1
            for (lx, ly), tt in cells.items():
                X, Y = (x0 + lx) % 16, (y0 + ly) % 16
                tone[Y, X] = max(0, min(6, tt))
            x0 += w
        y0 += h
    assert y0 == 16, spec["courses"]
    # round twelve, second pass: per-course body shift, carved motifs (groove one-two tones under the stone, lit lip below and to the right), hex inlays
    over = {}
    for (cy, cx, cw, ch_, dt) in spec.get("shift", []):
        for yy in range(cy, cy + ch_):
            for xx in range(cx, cx + cw):
                if 1 <= tone[yy % 16, xx % 16] <= 5:
                    tone[yy % 16, xx % 16] = max(0, min(6, tone[yy % 16, xx % 16] + dt))
    for (x, y, rows, cols) in spec.get("carve", []):
        g = {}
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch != ".":
                    g[((x + i) % 16, (y + j) % 16)] = ch
        before = tone.copy()
        for (X, Y), ch in g.items():
            if ch in "#o":
                tone[Y, X] = max(0, before[Y, X] - spec.get("depth", 2))
            elif ch == "x":
                tone[Y, X] = max(0, before[Y, X] - 1)
            elif ch == "+":
                tone[Y, X] = min(6, before[Y, X] + 1)
            elif ch in "0123456":
                tone[Y, X] = int(ch)
            if ch in cols:
                over[(X, Y)] = cols[ch]
        if spec.get("lit", True):
            for (X, Y), ch in g.items():
                if ch in "#o":
                    for dx, dy in ((1, 0), (0, 1)):
                        n = ((X + dx) % 16, (Y + dy) % 16)
                        if n not in g and before[n[1], n[0]] >= 2:
                            tone[n[1], n[0]] = min(6, before[n[1], n[0]] + 1)
    amp = spec.get("jit", 0.0)
    g = np.array([[rng.choice([-2, -1, -1, 0, 0, 0, 1, 1, 2]) for _ in range(16)] for _ in range(16)], float)
    g = (g + np.roll(g, 1, axis=1)) / 2  # two-pixel grain, wraps so the tile stays seamless
    g = np.round(g)
    for y in range(16):
        for x in range(16):
            f = 1 + amp * g[y, x] / 2 * (1.0 if 1 <= tone[y, x] <= 4 else .5)
            img[y, x] = np.clip(pal[tone[y, x]] * f, 0, 255)
    for (X, Y), c in over.items():
        img[Y, X] = h2c(c) if isinstance(c, str) else pal[c]
    for (x, y, rows, cols) in spec.get("stamps", []):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch == ".":
                    continue
                if ch in "0123456":
                    c = pal[int(ch)]
                else:
                    c = h2c(cols[ch])
                img[(y + j) % 16, (x + i) % 16] = c
    for (x, y, c) in spec.get("px", []):
        img[y % 16, x % 16] = pal[c] if isinstance(c, int) else h2c(c)
    out = np.clip(img + .5, 0, 255).astype(np.uint8)
    return (out, pal) if with_ramp else out
