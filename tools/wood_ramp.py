"""Named ramps for the hand-authored wood faces (tools/wood_art.py).

`ramp(lums, dark, light)` returns hex colours of the given luminances.  Each tone carries a chroma vector (dr, dg, db) that slides from
`dark` (tone 0) to `light` (last tone) so the ramp shifts hue the way vanilla's does (oak: olive-brown shadows, golden lights) while
every tone keeps exactly the luminance asked for.  The authoring rule the numbers come from (tools/tex_metric.py, vanilla planks and
logs): tone 0 is the crevice (gap row, fissure) and sits 40 to 60 below the body; the body tones 1..6 are 10 to 14 luminance apart
(an eight-tone ramp spread over 200 steps has no soft steps at all, which is what the old builders produced); span stays near 90.
"""


def _hex(v):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(c)))) for c in v)


def ramp(lums, dark=(0, 0, 0), light=(0, 0, 0), crevice=0.62):
    """Tone 0 (the crevice) is raised to `crevice` x the luminance of tone 3 when the typed value is darker: vanilla's board gaps and
    furrows sit at about 0.6 of the body (oak 82 under a body of 100 to 160), and a deeper black reads as stripes next to vanilla."""
    lums = list(lums)
    lums[0] = max(lums[0], int(round(crevice * lums[3])))
    n = len(lums)
    out = []
    for i, L in enumerate(lums):
        t = i / (n - 1)
        v = [d + (l - d) * t for d, l in zip(dark, light)]
        k = 0.299 * v[0] + 0.587 * v[1] + 0.114 * v[2]
        out.append(_hex([L + c - k for c in v]))
    return out


def stamp(text, *ops):
    """Stamp named strokes (cracks, thorns, knots, fibre lines) on a hand-typed grid.  Each op is a list of (x, y, char); positions wrap
    on the 16x16 tile, so a stroke that runs off one edge comes back on the other and the face still tiles.  The text may start with
    `cols` (then the stamp coordinates are still x, y of the final picture)."""
    rows = ["".join(r.split()) for r in text.strip().splitlines() if r.strip()]
    if rows and rows[0] == "cols":
        rows = ["".join(r[y] for r in rows[1:]) for y in range(len(rows[1]))]
    g = [list(r) for r in rows]
    for op in ops:
        for x, y, c in op:
            g[y % 16][x % 16] = c
    return "\n".join("".join(r) for r in g)


def line(x0, y0, dx, dy, n, chars):
    """n pixels from (x0, y0) stepping (dx, dy); `chars` is one char or a string cycled along the stroke."""
    return [(x0 + dx * i, y0 + dy * i, chars[i % len(chars)]) for i in range(n)]


def at(*pts):
    """Single pixels: at((x, y, c), ...)."""
    return list(pts)


def slant(base, step=-1):
    """16 rows built from one typed row of 8 (twice across): each row is the row above rotated by `step` columns, so the pattern runs
    on a diagonal and tiles.  The base row is the art; this only repeats it."""
    rows = []
    for y in range(16):
        r = base[(-step * y) % len(base):] + base[:(-step * y) % len(base)] if step else base
        rows.append((r * 2)[:16])
    return "\n".join(rows)


def ramp3(lums, dark, mid, light, sat=1.0):
    """Ramp through three key colours (hex or rgb): tones darker than `mid` interpolate dark..mid, lighter ones mid..light, then every
    tone is moved to exactly the asked luminance.  The key colours carry the hue of shadow, body and light the way vanilla's do."""
    def rgb(c):
        return tuple(int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) if isinstance(c, str) else tuple(c)
    d, m, l = rgb(dark), rgb(mid), rgb(light)
    lu = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    out = []
    for L in lums:
        if L <= lu(m):
            t = 0 if lu(m) == lu(d) else max(0.0, min(1.0, (L - lu(d)) / (lu(m) - lu(d))))
            v = [a + (b - a) * t for a, b in zip(d, m)]
        else:
            t = 0 if lu(l) == lu(m) else max(0.0, min(1.0, (L - lu(m)) / (lu(l) - lu(m))))
            v = [a + (b - a) * t for a, b in zip(m, l)]
        k = lu(v)
        out.append(_hex([L + sat * (c - k) for c in v]))
    return out
