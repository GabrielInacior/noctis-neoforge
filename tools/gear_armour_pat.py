"""Surface patterns of the armour beauty pass: functions (w, h, ox) -> rows of zone letters (see gear_armour_kit.py).

`ox` is the horizontal offset of the face inside its ring (so scales and plates line up across the four sides of a box). Everything here is
deterministic and structural: a pattern is a repeating cell, never noise. A design overlays ASCII on a pattern: '.' keeps the pattern, '_' cuts
the pixel out (transparent), any other letter replaces it.
"""


def grid(w, h, f):
    return [''.join(f(x, y) for x in range(w)) for y in range(h)]


def plain(z='P'):
    return lambda w, h, ox=0: grid(w, h, lambda x, y: z)


def lames(zs='LPp', step=3):
    """Horizontal lames (overlapping bands), each `step` rows: lit top, body, shaded lap."""
    def f(w, h, ox=0):
        return grid(w, h, lambda x, y: zs[min(len(zs) - 1, y % step)])
    return f


def scales(zs='LPr', cw=4, ch=3):
    """Scale mail: rows of rounded scales, every other row shifted by half a scale."""
    def f(w, h, ox=0):
        def c(x, y):
            row = y // ch
            xx = (x + ox + (cw // 2) * (row % 2)) % cw
            k = y % ch
            if k == 0:
                return zs[0]
            if k == ch - 1:
                return zs[2] if xx in (0, cw - 1) else zs[1]
            return zs[1]
        return grid(w, h, c)
    return f


def lamellar(plate='LPp', cord='7', knot='8', pw=3, ph=4):
    """Small rectangular plates laced with a cord: bone lamellar. Rows of plates are shifted by half a plate."""
    def f(w, h, ox=0):
        def c(x, y):
            row = y // ph
            xx = (x + ox + (1 if row % 2 else 0)) % (pw + 1)
            k = y % ph
            if xx == pw:
                return knot if k in (1, 2) else cord
            if k == 0:
                return plate[0]
            if k == ph - 1:
                return plate[2]
            return plate[1]
        return grid(w, h, c)
    return f


def facets(zs='LPpr', size=6):
    """Cut gem facets: diamonds, lit upper left half, shaded lower right half, dark seams between."""
    def f(w, h, ox=0):
        c0 = (size - 1) / 2.0

        def c(x, y):
            dx, dy = ((x + ox) % size) - c0, (y % size) - c0
            m = abs(dx) + abs(dy)
            if m > c0 + .6:
                return zs[3]
            s = dx + dy
            if s < -.9:
                return zs[0]
            if s > .9:
                return zs[2]
            return zs[1]
        return grid(w, h, c)
    return f


def plates(zs='LPp', pw=4, ph=4, rivet=None):
    """Hammered plates in a brick bond: lit top-left rim, shaded lower-right rim, optional rivet decal in the centre."""
    def f(w, h, ox=0):
        def c(x, y):
            row = y // ph
            xx = (x + ox + (pw // 2 if row % 2 else 0)) % pw
            k = y % ph
            if rivet and xx == pw // 2 and k == ph // 2:
                return rivet
            if k == 0 or xx == 0:
                return zs[0] if k == 0 else zs[1]
            if k == ph - 1 or xx == pw - 1:
                return zs[2]
            return zs[1]
        return grid(w, h, c)
    return f


def folds(zs='LPpP', period=4):
    """Vertical folds of cloth: a lit ridge, a body, a shaded valley."""
    def f(w, h, ox=0):
        return grid(w, h, lambda x, y: zs[(x + ox) % len(zs)])
    return f


def carapace(zs='LPp', ch=4, cw=8):
    """Overlapping carapace segments: each a lit arc, a body and a curved shaded lower border (convex downwards)."""
    def f(w, h, ox=0):
        def c(x, y):
            k = y % ch
            xx = (x + ox) % cw
            m = min(xx, cw - 1 - xx)           # distance to the nearest segment edge
            if k == 0:
                return zs[0]
            if k == ch - 1:
                return zs[2] if m >= 1 else zs[1]
            if k == ch - 2 and m == 0:
                return zs[2]
            return zs[1]
        return grid(w, h, c)
    return f


def fur(zs='QqL', dark='r'):
    """Fur: a body with staggered darker tufts running down."""
    def f(w, h, ox=0):
        def c(x, y):
            xx = (x + ox) % 4
            k = (y + 2 * xx) % 5
            if k == 4:
                return zs[1]
            if k == 0 and xx != 1:
                return zs[2]
            return zs[0]
        return grid(w, h, c)
    return f


def membrane(zs='PpL', rib='7', period=4):
    """Bat membrane: panels between thin ribs, a darker band along each rib."""
    def f(w, h, ox=0):
        def c(x, y):
            xx = (x + ox) % period
            if xx == 0:
                return rib
            if xx == 1:
                return zs[1]
            if y % 6 == 5:
                return zs[1]
            return zs[2] if xx == 2 and y % 6 < 2 else zs[0]
        return grid(w, h, c)
    return f


def over(base, ov):
    """Overlay ASCII on rows: '.' keeps, '_' cuts (becomes '.'), anything else replaces."""
    out = []
    for y, r in enumerate(base):
        row = list(r)
        if ov and y < len(ov):
            for x, ch in enumerate(ov[y]):
                if x >= len(row):
                    break
                if ch == '.':
                    continue
                row[x] = '.' if ch == '_' else ch
        out.append(''.join(row))
    return out


def stack(*parts):
    rows = []
    for p in parts:
        rows += p
    return rows


def hflip(rows):
    return [r[::-1] for r in rows]
