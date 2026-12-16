"""The quick-cast plate left of the hotbar: one small frame per bloodline, three styles by pact.

56x22 px, sized to the old plate so QuickCast keeps its layout:
  icon socket  (2,2)-(19,19)  -> the 16x16 icon sits at (3,3)
  text recess  (22,3)-(52,12) -> the energy number
  bar trough   (21,14)-(52,18)-> the fill is drawn in code at (22,15)-(51,17)
  exposure     (22,19)-(51,19)
Vampires: black iron, crenellated top, a spear-tip end and fang-tipped socket.
Werewolves: carved bone and wood, claw-torn end, tooth inlays.
Hunters: riveted brass, a toothed socket ring, gauge ticks above the bar.
Bjornheim Hold (the fifth werewolf line) has its own variant of the werewolf plate on the same geometry:
carved oak with bronze studs, a woad rune border and a woad inlay in the end cap.
"""
import sys
import random
from pathlib import Path
from PIL import Image
from palette import LINES

OUT = Path(__file__).resolve().parent.parent / 'src/main/resources/assets/noctis/textures/gui'
W, H = 56, 22
ORDER = list(LINES)
# style of every line (0 vampire, 1 werewolf, 2 hunter): palette order, with the 5th werewolf line last; never i // 4
PACT0 = {k: (i // 4 if i < 12 else 1) for i, k in enumerate(ORDER)}


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hsh(x, y, s=0):
    return ((x * 73856093) ^ (y * 19349663) ^ (s * 83492791)) & 255


class Plate:
    def __init__(self, line, pact):
        p = LINES[line]
        self.line, self.pact = line, pact
        self.dom, self.sec, self.acc, self.light = (rgb(p[k]) for k in ('dominant', 'second', 'accent', 'light'))
        body = {0: (30, 20, 30), 1: (52, 42, 34), 2: (54, 38, 24)}[pact]
        metal = {0: mix(self.acc, (120, 100, 60), .25), 1: mix((196, 186, 160), self.acc, .15), 2: mix((196, 140, 62), self.acc, .1)}[pact]
        self.norse = line == 'bjorn'
        if self.norse:   # carved oak and bronze instead of bone
            body, metal = (86, 58, 34), mix((198, 150, 70), self.acc, .45)
        self.body = mix(body, self.dom, .08 if self.norse else .13)
        self.metal = metal
        self.im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        self.mask = [[False] * W for _ in range(H)]

    def put(self, x, y, c, a=255):
        if 0 <= x < W and 0 <= y < H:
            self.im.putpixel((x, y), (*c, a))

    def box(self, x0, y0, x1, y1, c, a=255):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c, a)

    def shape(self):
        """Silhouette per style; the mask is filled afterwards with body, bevel and outline."""
        m = self.mask
        for y in range(H):
            for x in range(W):
                m[y][x] = True
        def cut(x, y):
            if 0 <= x < W and 0 <= y < H:
                m[y][x] = False
        if self.pact == 0:
            # chamfered left, crenellated top, spear-tip on the right
            for d in range(3):
                for k in range(3 - d):
                    cut(k, d); cut(k, H - 1 - d)
            for x in range(24, 52, 6):
                for y in range(0, 1):
                    cut(x, y); cut(x + 1, y)
            for d in range(6):
                for y in range(d):
                    cut(W - 1 - (5 - d), y); cut(W - 1 - (5 - d), H - 1 - y)
        elif self.pact == 1:
            # bone plate: nicked corners and three bite marks along the right end
            for (x, y) in ((0, 0), (1, 0), (0, 1), (0, H - 1), (1, H - 1), (0, H - 2), (W - 1, 0), (W - 2, 0), (W - 1, 1), (W - 1, H - 1), (W - 2, H - 1), (W - 1, H - 2)):
                cut(x, y)
            for y in (6, 11, 16):
                cut(W - 1, y); cut(W - 2, y); cut(W - 1, y - 1); cut(W - 1, y + 1)
        else:
            for (x, y) in ((0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1)):
                cut(x, y)

    def paint(self):
        m = self.mask
        dark = (10, 7, 12)
        for y in range(H):
            for x in range(W):
                if not m[y][x]:
                    continue
                edge = any(not (0 <= x + dx < W and 0 <= y + dy < H and m[y + dy][x + dx])
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if edge:
                    self.put(x, y, dark)
                    continue
                n = hsh(x, y, 1)
                c = mix(self.body, (255, 255, 255), .05) if n < 36 else mix(self.body, (0, 0, 0), .12) if n > 222 else self.body
                if self.norse:   # plank grain: short horizontal streaks
                    g = hsh(x // 4, y, 7)
                    c = mix(c, (0, 0, 0), .2) if g < 60 else mix(c, (255, 226, 170), .09) if g > 236 else c
                ring = self._ring(x, y)
                if ring == 1:
                    lit = not self._lit(x, y - 1) or not self._lit(x - 1, y)
                    c = mix(self.body, self.metal, .85 if not self.norse else .5) if lit else mix(self.body, self.metal, .22 if not self.norse else .1)
                elif ring == 2:
                    c = mix(self.body, (0, 0, 0), .4)
                self.put(x, y, c)

    def _ring(self, x, y):
        """1 on the pixel just inside the outline, 2 on the next, 0 deeper in."""
        for r in (1, 2):
            if any(self._edge(x + dx * r, y + dy * r) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                return r
        return 0

    def _edge(self, x, y):
        m = self.mask
        if not (0 <= x < W and 0 <= y < H and m[y][x]):
            return True
        return any(not (0 <= x + dx < W and 0 <= y + dy < H and m[y + dy][x + dx]) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))

    def _lit(self, x, y):
        return 0 <= x < W and 0 <= y < H and self.mask[y][x] and not self._edge(x, y)

    def recess(self, x0, y0, x1, y1, fill):
        dark, lit = (8, 5, 10), mix(self.body, self.metal, .35)
        self.box(x0, y0, x1, y1, fill)
        for x in range(x0, x1 + 1):
            self.put(x, y0, dark); self.put(x, y1, lit)
        for y in range(y0, y1 + 1):
            self.put(x0, y, dark); self.put(x1, y, lit)
        self.put(x1, y1, lit)

    def furnish(self):
        trough = mix((8, 6, 12), self.dom, .12)
        self.recess(22, 3, 52, 12, mix((10, 7, 14), self.dom, .10))      # number
        self.recess(21, 14, 52, 18, trough)                                 # bar
        self.box(22, 15, 51, 17, mix((16, 12, 20), self.dom, .18))
        self.box(22, 19, 51, 19, mix((10, 7, 14), self.dom, .12))          # exposure
        # icon socket: a bezel in the pact's metal around a dark seat
        for x in range(2, 20):
            for y in range(2, 20):
                edge = x in (2, 19) or y in (2, 19)
                self.put(x, y, mix(self.metal, (0, 0, 0), .35) if edge else mix((9, 6, 12), self.dom, .12))
        self.put(2, 2, self.metal); self.put(19, 2, mix(self.metal, (0, 0, 0), .2))
        self.put(2, 19, mix(self.metal, (0, 0, 0), .5)); self.put(19, 19, mix(self.metal, (0, 0, 0), .5))
        for x in range(3, 19):
            self.put(x, 3, mix((9, 6, 12), (0, 0, 0), .5)); 
        {0: self.vampire, 1: self.wolf, 2: self.hunter}[self.pact]() if not self.norse else self.oak()

    def vampire(self):
        d, a = self.dom, self.acc
        hi = mix(d, (255, 255, 255), .35)
        # fangs hanging off the socket
        for x in (4, 17):
            self.put(x, 20, a); self.put(x, 21, mix(a, (0, 0, 0), .55))
        # blood-red inlay line along the top and bottom of the plate
        for x in range(23, 51):
            if hsh(x, 0, 2) % 7 != 0:
                self.put(x, 1, mix(d, (0, 0, 0), .35))
        for x in range(23, 51):
            self.put(x, 20, mix(d, (0, 0, 0), .45))
        # drip beads under the trough
        for x in (26, 33, 41, 48):
            self.put(x, 20, d)
        self.put(33, 21, mix(d, (0, 0, 0), .3))
        # spear tip jewel on the right
        for (x, y, c) in ((51, 10, d), (52, 10, hi), (51, 11, d), (52, 11, mix(d, (0, 0, 0), .3))):
            self.put(x + 1, y, c)
        for y in (9, 12):
            self.put(53, y, mix(self.metal, (0, 0, 0), .3))
        # a thin gold arch across the left shoulder
        self.put(1, 3, self.metal); self.put(1, 4, self.metal); self.put(2, 1, self.metal)

    def wolf(self):
        d, a = self.dom, self.acc
        bone = mix((226, 214, 186), a, .12)
        # bone teeth along the bottom groove, three pixels wide
        for x in range(24, 52, 6):
            self.box(x, 20, x + 2, 20, bone); self.put(x + 1, 21, mix(bone, (0, 0, 0), .5))
        # a dominant-coloured slash scar across the end cap, clear of the text and the bar
        for t in range(4):
            self.put(54 - t, 2 + t, mix(d, (255, 255, 255), .25) if t == 0 else d)
            self.put(54 - t, 19 - t, mix(d, (0, 0, 0), .2))
        # fur tufts on the shoulder
        for x, y in ((3, 1), (5, 0), (8, 1), (11, 0), (14, 1), (17, 0)):
            self.put(x, y, mix(self.body, (255, 255, 255), .22))
        # rune dashes on the bezel
        for x in (6, 10, 14):
            self.put(x, 20, d)
        # bone collar between the socket and the number
        for y in (4, 7, 10):
            self.put(20, y, bone)
            self.put(21, y, mix(bone, (0, 0, 0), .4))

    def oak(self):
        """Bjornheim: oak plate, bronze studs, a woad rune border and a woad knot inlay in the end cap."""
        d, a = self.dom, self.acc
        woad, woad_d, woad_l = d, mix(d, (0, 0, 0), .5), mix(d, (255, 255, 255), .45)
        stud, stud_d = mix(self.metal, (255, 255, 255), .4), mix(self.metal, (0, 0, 0), .5)
        # rune border: a woad band under the plate's top edge, a stave and a branch every four pixels
        for x in range(23, 52):
            self.put(x, 1, woad_d)
        for x in range(24, 51, 4):
            self.put(x, 1, woad_l)
            self.put(x + 1, 1, woad)
            self.put(x + 2, 0, woad_d)
        # the same band along the bottom, offset, with bronze dots between the runes
        for x in range(23, 52):
            self.put(x, 20, woad_d)
        for x in range(25, 51, 4):
            self.put(x, 20, woad)
            self.put(x + 1, 20, stud)
            self.put(x + 2, 21, woad_d)
        # studs on the socket bezel and the plate shoulders
        for (x, y) in ((3, 3), (18, 3), (3, 18), (18, 18)):
            self.put(x, y, stud)
        for (x, y) in ((1, 10), (1, 11)):
            self.put(x, y, stud_d)
        for (x, y) in ((22, 2), (51, 2), (22, 19), (51, 19)):
            self.put(x, y, stud); self.put(x + 1, y, stud_d) if x < 50 else None
        # woad inlay band between the socket and the text, with a bronze rivet
        for y in (4, 7, 10):
            self.put(20, y, woad_l if y == 4 else woad)
            self.put(21, y, woad_d)
        # the end cap: a woad knot (diamond) with a bronze heart, clear of the text and the bar
        for (x, y, c) in ((54, 8, woad), (53, 9, woad), (54, 9, woad_l), (55, 9, woad_d), (52, 10, woad_d), (53, 10, woad), (54, 10, stud),
                          (55, 10, woad), (53, 11, woad_d), (54, 11, woad), (55, 11, woad_d), (54, 12, woad_d)):
            self.put(x, y, c)

    def hunter(self):
        d, a = self.dom, self.acc
        rivet, rivet_d = mix(self.metal, (255, 255, 255), .35), mix(self.metal, (0, 0, 0), .5)
        for (x, y) in ((22, 1), (50, 1), (22, 20), (50, 20)):
            self.put(x, y, rivet); self.put(x + 1, y, rivet_d)
        # rivets in the socket corners, so the icon looks bolted in
        for (x, y) in ((3, 3), (18, 3), (3, 18), (18, 18)):
            self.put(x, y, mix(self.metal, (0, 0, 0), .35))
        # gauge ticks above the bar, brass with a longer mark every fifth
        for i, x in enumerate(range(22, 52, 3)):
            self.put(x, 13, self.metal if i % 5 else mix(self.metal, (255, 255, 255), .4))
        # coloured needle housing at the right end
        for (x, y) in ((53, 8), (54, 9), (53, 10), (54, 11), (52, 9), (55, 10)):
            self.put(x, y, mix(self.metal, (255, 255, 255), .15))
        self.put(54, 10, mix(d, (255, 255, 255), .25))
        for x in range(25, 50, 6):
            self.put(x, 20, mix(a, (0, 0, 0), .25))

    def build(self):
        self.shape(); self.paint(); self.furnish()
        return self.im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = (len(ORDER) + 3) // 4
    sheet = Image.new('RGBA', (W * 4 * 8 + 10, H * rows * 8 + 10), (62, 62, 68, 255))
    for i, line in enumerate(ORDER):
        im = Plate(line, PACT0[line]).build()
        im.save(OUT / f'plate_{line}.png')
        sheet.alpha_composite(im.resize((W * 8, H * 8), Image.NEAREST), ((i % 4) * W * 8 + 4, (i // 4) * H * 8 + 4))
    if '--review' in sys.argv:   # an 8x contact sheet of every plate
        sheet.convert('RGB').save(Path(sys.argv[sys.argv.index('--review') + 1]) / 'plates.png')
    print('plates', len(ORDER))


if __name__ == '__main__':
    main()
