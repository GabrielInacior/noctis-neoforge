"""Drawing kit for hand-built 16x16 item icons (round four, 19/12/2026).

Each icon is a few strokes and shapes in a small palette, lit from the upper left, then `finish()` adds vanilla's selective outline: every empty
pixel next to a painted one becomes a dark shade of the neighbouring colour (not one black), so a gold hilt gets a brown rim and a steel blade a
blue-grey one.

    c = Canvas()
    c.band((5, 9), (13, 1), ["e8eef6", "9aa8bc"])         diagonal stripe, one colour per column, light first
    c.line((3, 11), (1, 13), "5a3a1e")                      one pixel line
    c.poly([(x, y), ...], ["light", "mid", "dark"])         filled shape (4x supersampled), tone by position top-left to bottom-right
    c.px(x, y, "ffffff")                                    one pixel
    c.rect(x0, y0, x1, y1, colour)
    c.finish(outline=0.42)  ->  PIL RGBA image
"""
import numpy as np
from PIL import Image, ImageDraw


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Canvas:
    def __init__(self):
        self.a = np.zeros((16, 16, 4), np.uint8)

    def px(self, x, y, col):
        if 0 <= x < 16 and 0 <= y < 16:
            self.a[y, x] = (*rgb(col), 255)

    def clear(self, x, y):
        if 0 <= x < 16 and 0 <= y < 16:
            self.a[y, x] = 0

    def rect(self, x0, y0, x1, y1, col):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, col)

    def line(self, p0, p1, col):
        (x0, y0), (x1, y1) = p0, p1
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.px(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), col)

    def band(self, p0, p1, cols, dx=1, dy=0):
        """A stripe along the line p0 to p1, one pixel per colour across (offset (dx, dy) per colour)."""
        (x0, y0), (x1, y1) = p0, p1
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
            for j, col in enumerate(cols):
                if col:
                    self.px(x + dx * j, y + dy * j, col)

    def mask(self, pts):
        m = Image.new("L", (64, 64), 0)
        ImageDraw.Draw(m).polygon([(x * 4 + 2, y * 4 + 2) for x, y in pts], fill=255)
        m = np.asarray(m.resize((16, 16), Image.BOX))
        return m >= 128

    def poly(self, pts, tones, rim=None, dither=False):
        """Fill a polygon (pixel centre coordinates); tone index grows from the top left to the bottom right of the shape."""
        m = self.mask(pts)
        ys, xs = np.nonzero(m)
        if not len(xs):
            return
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        n = len(tones)
        for y, x in zip(ys, xs):
            t = ((x - x0) / max(1, x1 - x0) + (y - y0) / max(1, y1 - y0)) / 2
            k = min(n - 1, int(t * n))
            self.px(x, y, tones[k])
        if rim:
            for y, x in zip(ys, xs):
                if not (m[y - 1, x] if y else False) or not (m[y, x - 1] if x else False):
                    self.px(x, y, rim)

    def crescent(self, c1, R, c2, r, tones, rim=None, clip=None):
        """A disc of radius R at c1 minus a disc of radius r at c2 (a moon, a curved blade); tone by diagonal position like `poly`.
        clip: optional predicate (x, y) -> bool keeping only some pixels."""
        pts = [(x, y) for y in range(16) for x in range(16)
               if (x - c1[0]) ** 2 + (y - c1[1]) ** 2 <= R * R and (x - c2[0]) ** 2 + (y - c2[1]) ** 2 > r * r and (not clip or clip(x, y))]
        if not pts:
            return
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        have = set(pts)
        n = len(tones)
        for (x, y) in pts:
            t = ((x - x0) / max(1, x1 - x0) + (y - y0) / max(1, y1 - y0)) / 2
            self.px(x, y, tones[min(n - 1, int(t * n))])
            if rim and ((x - 1, y) not in have or (x, y - 1) not in have):
                self.px(x, y, rim)

    def grid(self, rows, pal, y0=0):
        """ASCII rows (16 characters, '.' empty) with a symbol to colour map; the first row lands on y0."""
        for j, row in enumerate(rows):
            assert len(row) == 16, (j, row)
            for x, ch in enumerate(row):
                if ch != ".":
                    self.px(x, y0 + j, pal[ch])

    def finish(self, outline=0.42, light_outline=None):
        a = self.a
        out = a.copy()
        for y in range(16):
            for x in range(16):
                if a[y, x, 3]:
                    continue
                best = None
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < 16 and 0 <= yy < 16 and a[yy, xx, 3]:
                        c = a[yy, xx, :3].astype(float)
                        L = c @ (.299, .587, .114)
                        if best is None or L < best[0]:
                            best = (L, c)
                if best:
                    c = best[1] * outline
                    out[y, x] = (*[int(v) for v in c], 255)
        return Image.fromarray(out)
