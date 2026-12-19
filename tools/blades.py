"""Tiered blade icons, one silhouette per bloodline (Epic 3, see docs/ICON_TEXTURES.md).

Before this the 60 blades of the twelve sword lines were the vanilla iron sword recoloured (tools/regalia.py blade_icon). Here
each line has its own drawing on the vanilla sword's footprint: the same diagonal corner to corner, a blade of one to three
pixels (a few teeth and the broad and leaf blades excepted), symmetric about the diagonal. The Bjornheim Hold keeps its greataxe
(tools/lineage.py). Runs after tools/regalia.py (which wrote the vanilla clones) and after tools/gear_tiers.py.

    Vesper      estoc: a two pixel needle, a bar with an anchor drop and upswept tips
    Strigoi     falchion: hooked quillons, a disc pommel
    Lilin       dagger-sword with a diamond ring guard
    Draugr      broadsword: five pixels at the forte, a heavy bar, hooked
    Frost       leaf blade: the blade swells into an ice spearhead, a short bar
    Moonhowl    crescent horns sweeping toward the tip
    Bloodmaw    chopper: a wide flat-ended blade, a broad bar and a disc pommel
    Thornhide   thorn blade: alternating barbs, a leaf guard, a vine-wrapped grip
    Dawn        a sun: a bar, a second shorter bar and a gem at the cross
    Gunwarden   cutlass with a long knuckle bow
    Arcanum     a slender blade with a dotted rune fuller and a floating pommel gem
    Nightblade  sai: forked prongs that curve toward the tip

Coordinates. A pixel (x, y) is addressed by a = x - y + 15 (along the sword, 2 at the pommel, 28 at the tip) and c = x + y - 15
(across, 0 on the diagonal, negative on the lit upper left). Only points with a + c even are pixels, so a silhouette is
symmetric when it is symmetric in c. Light comes from the top left: on every part c < 0 is lit and c > 0 is in shade.

Tone letters (a 1 to 5 ramp, outline 0 added around every shape): steel d D M L W, guard f e c b a, grip 1 2 3 4, jewel z q j J.

Tiers: 0 Initiate dark iron, 1 Adept set steel and trim, 2 Ascendant gilt guard, a cut gem in the guard and a gem pommel,
3 Exalted the fuller burns with the pact gem and the guard grows, 4 Eternal pale gold and a longer, winged guard.

    python tools/blades.py [--out DIR] [--sheet FILE]
"""
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
from atelier import ramp, rgb  # noqa: E402
from gear_tiers import socket_spots  # noqa: E402
from sprites import SETS_ALL, TIERS, kit  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / 'src/main/resources/assets/noctis/textures/item'
LINES = [s for s in SETS_ALL if s != 'bjorn']

TONE = {}
for _i, _k in enumerate('dDMLW'):
    TONE[_k] = ('s', _i + 1)
for _i, _k in enumerate('fecba'):
    TONE[_k] = ('g', _i + 1)
for _i, _k in enumerate('1234'):
    TONE[_k] = ('r', _i + 1)
for _i, _k in enumerate('zqjJ'):
    TONE[_k] = ('j', _i + 2)


class Sword:
    """(a, c) -> (material, level). Materials: s steel, g guard, r grip, j jewel."""

    def __init__(self, tier=4):
        self.p = {}
        self.tier = tier

    def g(self, tmin, a, spec):
        """Cells that only exist from tier tmin on (the Initiate's hilt is the plain one)."""
        if self.tier >= tmin:
            self.at(a, spec)

    def at(self, a, spec):
        """spec: space separated '<c><tone letter>' tokens, e.g. '-1W 0M 1L'."""
        for tok in spec.split():
            c, ch = int(tok[:-1]), tok[-1]
            assert (a + c) % 2 == 0, f'a={a} c={c} is not a pixel'
            self.p[(a, c)] = TONE[ch]

    def blade(self, a0, a1, kind):
        """kind 3: three pixels wide (c -1..1), 5: five wide, 2: two wide (c -1..0)."""
        for a in range(a0, a1 + 1):
            ev = a % 2 == 0
            if kind == '3':
                self.at(a, '0M' if ev else '-1W 1L')
            elif kind == '5':
                self.at(a, '-2L 0M 2D' if ev else '-1W 1L')
            elif kind == '2':
                self.at(a, '0L' if ev else '-1W')

    def bar(self, a, half, lit='b', mid='c', dark='e', t0=None):
        if t0 is not None and self.tier < 1:
            half = t0
        for c in range(-half, half + 1):
            if (a + c) % 2 == 0:
                self.at(a, '%d%s' % (c, lit if c < 0 else dark if c > 0 else mid))

    def grip(self, a0, a1):
        for a in range(a0, a1 + 1):
            if a % 2 == 0:
                self.at(a, '0' + ('3' if (a // 2) % 2 else '2'))

    def pommel(self, kind='ball'):
        if self.tier < 1:      # the Initiate's is a bare knob
            self.at(2, '0c')
            return
        if kind == 'disc':
            self.at(4, '-2b 0c 2e')
        self.at(2, '0c')   # round eight: the ball pommel is the one cell knob (vanilla's grip ends in a point), the disc keeps its two rows

    def tip(self):
        self.at(28, '0W')
        self.at(27, '-1W 1L')

    def cells(self):
        return {((a + c) // 2, (30 - a + c) // 2): v for (a, c), v in self.p.items()}


_LINE = ''


def finish(s, tier, gem=(12, 0), pom=(2, 0), ex3=(), ex4=(), glow=True):
    """What the tier adds: a gem in the guard and on the pommel (2), the burning fuller and a longer guard (3), more guard (4)."""
    if tier >= 2:
        s.at(gem[0], '%dj' % gem[1])
        if pom:
            s.at(pom[0], '%dJ' % pom[1])
        # round eight: the gilt pommel cap (an extra row and a collar) is gone; the gem alone marks the tier
    if tier >= 3:
        if glow:
            for (a, c), (m, lv) in list(s.p.items()):
                if m == 's' and c == 0 and 16 <= a <= 26 and lv == 3:
                    s.p[(a, c)] = ('j', 3)
        for a, c, ch in ex3:
            s.at(a, '%d%s' % (c, ch))
    if tier >= 4 and _LINE not in OWN_ETERNAL:
        for a, c, ch in list(ex4)[:2]:   # round eight: one wing tip per side (the second row made the Eternal guard 20 percent heavier than vanilla's)
            s.at(a, '%d%s' % (c, ch))
    return s


def vesper(t):
    s = Sword(t)
    s.tip()
    s.at(26, '0L')
    for a in range(16, 26):
        s.at(a, '0L' if a % 2 == 0 else '-1W')
    s.blade(14, 15, '3')
    s.bar(13, 5, t0=3)
    s.at(12, '0c')
    s.g(1, 14, '-4a 4c')
    s.grip(4, 10)
    s.pommel()
    return finish(s, t, ex3=[(13, -7, 'b'), (13, 7, 'e')], ex4=[(13, -7, 'a'), (13, 7, 'c'), (14, -6, 'a'), (14, 6, 'c')])


def strigoi(t):
    s = Sword(t)
    s.tip()
    s.blade(14, 26, '3')
    s.at(22, '-2L 2D')        # round ten: the falchion's clip-point belly near the tip
    s.at(24, '-2L 2D')
    s.bar(13, 3)
    s.at(12, '-4b 4e')
    s.g(1, 11, '-5c 5e')
    s.grip(4, 11)
    s.pommel('disc')
    return finish(s, t, ex3=[(13, -5, 'b'), (13, 5, 'e')], ex4=[(13, -5, 'a'), (13, 5, 'c'), (13, -7, 'a'), (13, 7, 'c')])


def lilin(t):
    s = Sword(t)
    s.tip()
    s.blade(17, 26, '3')
    s.at(16, '-2b 0f 2e')
    s.at(15, '-3b 3e')
    s.g(1, 14, '-4b 4e')
    s.at(13, '-3c 3e')
    s.at(12, '-2c 0c 2e')
    s.grip(4, 11)
    s.pommel()
    return finish(s, t, ex3=[(16, -2, 'b'), (16, 2, 'e')], ex4=[(17, -3, 'a'), (17, 3, 'c')])


def draugr(t):
    s = Sword(t)
    s.tip()
    s.blade(14, 26, '3')
    s.blade(14, 19, '5')      # round ten: a broad forte (the falchion's belly is at the tip), so strigoi and draugr no longer share a blade
    s.bar(13, 3, t0=3)
    s.at(12, '-4b 4e')
    s.g(1, 11, '-3c 3e')
    s.grip(4, 10)
    s.pommel('disc')
    return finish(s, t, ex3=[(14, -4, 'b'), (14, 4, 'e')], ex4=[(11, -5, 'b'), (11, 5, 'e')])  # round nine: a narrower forte (was bar 5, wings at 6 and 7)


def frost(t):
    s = Sword(t)
    s.tip()
    s.blade(14, 26, '3')
    s.blade(20, 23, '5')
    s.at(25, '-1W 1L')
    s.at(26, '0W')
    s.bar(13, 3, t0=1)
    s.at(12, '-2c 0e 2e')
    s.grip(4, 11)
    s.pommel()
    return finish(s, t, ex3=[(13, -5, 'b'), (13, 5, 'e')], ex4=[(14, -6, 'a'), (14, 6, 'c')])


def moonhowl(t):
    s = Sword(t)
    s.tip()
    s.blade(14, 26, '3')
    s.at(13, '-3b -1c 1e 3e')
    s.at(14, '-4b 4e')
    s.at(15, '-5a 5c')
    s.g(1, 16, '-4a 4c')
    s.at(12, '0c')
    s.grip(4, 11)
    s.pommel()
    return finish(s, t, ex3=[], ex4=[])  # round ten: the crescent comes from sig_moonhowl


def bloodmaw(t):
    s = Sword(t)
    s.blade(14, 25, '3')
    s.blade(22, 23, '5')
    for a in (16, 18, 20, 22, 24):      # a blooded fuller on the iron
        s.at(a, '0z')
    s.at(26, '-2L 0W 2L')
    s.at(27, '-1W 1L')
    s.bar(13, 3, t0=3)
    s.g(1, 14, '-4b 4e')
    s.at(12, '-2c 2e')
    s.grip(4, 11)
    s.pommel('disc')
    return finish(s, t, ex3=[(15, -3, 'b'), (15, 3, 'e')], ex4=[(16, -4, 'a'), (16, 4, 'c')])  # round nine: the forte no longer outweighs the blade


def thornhide(t):
    s = Sword(t)
    s.tip()
    s.blade(14, 26, '3')
    for a, c in ((18, -2), (22, -2), (24, 2)):
        s.at(a, '%d%s' % (c, 'L' if c < 0 else 'D'))
    s.at(13, '-3b -1c 1e 3e')
    s.at(14, '-4b 4e')
    s.g(1, 15, '-3c 3e')
    s.grip(4, 11)
    for a in (5, 9):
        s.at(a, '-1j')
    s.pommel()
    return finish(s, t, ex3=[(16, -2, 'b'), (16, 2, 'e')], ex4=[(17, -3, 'a'), (17, 3, 'c')])


def dawn(t):
    s = Sword(t)
    s.tip()
    s.blade(14, 26, '3')
    s.bar(13, 5, t0=3)
    s.at(12, '-2c 0c 2e')
    s.g(1, 11, '-1b 1e')
    s.at(10, '0c')
    s.grip(4, 9)
    s.pommel()
    return finish(s, t, ex3=[(15, -5, 'a'), (15, 5, 'c')], ex4=[(16, -6, 'a'), (16, 6, 'c')])


def gunwarden(t):
    s = Sword(t)
    s.tip()
    s.blade(15, 26, '3')
    s.at(14, '0M')
    s.at(13, '-3b -1c 1e 3e')
    for a, c in ((12, -4), (11, -5), (10, -4), (9, -3), (8, -2), (7, -1)):
        if a != 11 or s.tier >= 1:
            s.at(a, '%db' % c)
    s.grip(4, 11)
    s.pommel()
    return finish(s, t, ex3=[(14, -4, 'b'), (14, 4, 'e')], ex4=[(15, -5, 'a'), (15, 5, 'c')])


def arcanum(t):
    s = Sword(t)
    s.tip()
    for a in range(14, 27):
        if a % 2:
            s.at(a, '-1W 1L')
        else:
            s.at(a, '0q' if (a // 2) % 2 else '0M')
    s.bar(13, 3, t0=1)
    s.at(12, '0j')
    s.g(1, 14, '-2b 2e')
    s.grip(6, 11)
    s.at(4, '0J')
    s.g(2, 2, '0c')
    return finish(s, t, pom=(4, 0), ex3=[(15, -3, 'b'), (15, 3, 'e')], ex4=[(16, -4, 'a'), (16, 4, 'c')])


def prong(s, hi, side=-1, c0=5, lit='W'):
    """A prong that runs beside the blade as a solid stair (c0 on odd rows, c0 + 1 on even rows): a lone diagonal of pixels reads as dither once outlined."""
    for a in range(15, hi + 1):
        s.at(a, '%d%s' % (side * (c0 if a % 2 else c0 + 1), lit))


def nightblade(t):
    """Round ten: a jitte. One long prong runs beside the central blade on the lit side (the dark side keeps only a short hook), so it is lopsided
    where every other line is symmetric, and it shares nothing with the moonhowl's paired horns."""
    s = Sword(t)
    s.tip()
    s.blade(14, 26, '3')
    s.bar(13, 3)
    s.at(14, '-4b 4e')
    s.g(1, 12, '4e')
    prong(s, 17 + (2 if t >= 1 else 0))
    s.grip(4, 12)
    s.at(3, '-1b')
    s.at(2, '0c')
    return finish(s, t, gem=(13, 1), ex3=[], ex4=[])


DESIGN = dict(vesper=vesper, strigoi=strigoi, lilin=lilin, draugr=draugr, frost=frost, moonhowl=moonhowl, bloodmaw=bloodmaw,
              thornhide=thornhide, dawn=dawn, gunwarden=gunwarden, arcanum=arcanum, nightblade=nightblade)



# ---- round ten: the Exalted and Eternal blades each get their own silhouette feature, not the stock winged guard in another palette ----------------------
def pair(s, a, c, lit='b', dark='e'):
    """A cell on each side of the diagonal (lit on the upper left)."""
    s.at(a, '%d%s %d%s' % (-c, lit, c, dark))


def sig_vesper(s, t):     # a cup guard under the bar, long drooping quillons
    for a, c in ((12, 4), (11, 3), (10, 2))[:3 if t >= 4 else 2]:
        pair(s, a, c)
    pair(s, 13, 7, 'a', 'c')
    if t >= 4:
        pair(s, 14, 6, 'a', 'c')


def sig_strigoi(s, t):    # a saw back and a fanged guard
    for a in (18, 20, 22) + ((16, 24) if t >= 4 else ()):
        s.at(a, '2M')
    pair(s, 13, 7, 'a', 'c')
    if t >= 4:
        pair(s, 12, 6, 'a', 'c')


def sig_lilin(s, t):      # a ring pommel around the grip
    for a, c in ((7, 1), (6, 2), (5, 1)):
        pair(s, a, c)
    if t >= 4:
        pair(s, 8, 2, 'a', 'c')
        pair(s, 17, 3, 'a', 'c')


def sig_draugr(s, t):     # a broad blade the whole length, rivets and a skull plate on the forte
    s.blade(14, 21 if t >= 4 else 19, '5')
    if t >= 4:
        pair(s, 22, 2, 'L', 'M')
    pair(s, 11, 5, 'a', 'c')


def sig_frost(s, t):      # ice shards standing beside the blade
    for a in (15, 17) + ((19, 21) if t >= 4 else ()):
        pair(s, a, 3, 'W', 'L')
    pair(s, 13, 5)


def sig_moonhowl(s, t):   # the crescent: the horns sweep up and close in on the blade
    for a, c in ((16, 6),) + (((18, 6), (19, 7)) if t >= 4 else ()):
        pair(s, a, c, 'a', 'c')


def sig_bloodmaw(s, t):   # a full cleaver: a broad flat-ended blade, a beard under the edge
    s.blade(16, 21 if t >= 4 else 19, '5')
    pair(s, 14, 4, 'a', 'c')
    if t >= 4:
        pair(s, 12, 6, 'a', 'c')


def sig_thornhide(s, t):  # barbs down both edges, long thorns at the Eternal
    for a in (16, 20, 24):
        pair(s, a, 2, 'L', 'D')
    for a in (18, 22):
        pair(s, a, 2, 'L', 'D')
    if t >= 4:
        s.at(19, '-3W')
        s.at(21, '3L')
        pair(s, 13, 5, 'a', 'c')


def sig_dawn(s, t):       # sun rays fanning from the guard
    for a, c in ((14, 4), (15, 5)) + (((16, 6), (15, 3), (17, 3)) if t >= 4 else ()):
        pair(s, a, c, 'a', 'c')


def sig_gunwarden(s, t):  # a cutlass belly on the lit edge, the knuckle bow closes into a basket
    for a in (20, 22, 24):
        s.at(a, '-2L')
    if t >= 4:
        for a, c in ((12, 4), (11, 5), (10, 4), (9, 3), (8, 2), (7, 1)):
            s.at(a, '%de' % c)


def sig_arcanum(s, t):    # runes that float beside the blade
    s.at(19, '-3q 3q')
    if t >= 4:
        s.at(23, '-3z 3z')
        s.at(15, '-3q 3q')


def sig_nightblade(s, t):  # the prong grows; the Eternal gets a second, inner prong on the dark side too
    prong(s, 23 if t >= 4 else 21)
    if t >= 4:
        prong(s, 19, 1, 5, 'L')
    pair(s, 12, 4, 'a', 'c')


SIG = dict(vesper=sig_vesper, strigoi=sig_strigoi, lilin=sig_lilin, draugr=sig_draugr, frost=sig_frost, moonhowl=sig_moonhowl, bloodmaw=sig_bloodmaw,
           thornhide=sig_thornhide, dawn=sig_dawn, gunwarden=sig_gunwarden, arcanum=sig_arcanum, nightblade=sig_nightblade)
OWN_ETERNAL = set(SIG) - {'strigoi'}


# round ten: the Ascendant tier changes the edge geometry (notches and swells along the blade), the Exalted and Eternal add their SIG feature
EDGE = dict(vesper=[(22, -2, 'L')], strigoi=[(20, 2, 'D')], lilin=[(18, -2, 'L'), (22, -2, 'L')], draugr=[(18, 2, 'D'), (20, -2, 'L')],
            frost=[(20, -2, 'L'), (24, 2, 'L')], moonhowl=[(18, 2, 'D'), (22, 2, 'D')], bloodmaw=[(24, -2, 'L')], thornhide=[(20, -2, 'L')],
            dawn=[(18, -2, 'L'), (20, -2, 'L'), (22, -2, 'L')], gunwarden=[(24, -2, 'L')], arcanum=[(22, -2, 'W'), (22, 2, 'W')],
            nightblade=[(22, 2, 'D'), (24, -2, 'L')])


def paint(cells, mats):
    """Fill, then a dark outline around the whole shape (the lit up-left sides one step lighter, as in vanilla)."""
    im = Image.new('RGBA', (16, 16))
    for (x, y), (m, lv) in cells.items():
        if 0 <= x < 16 and 0 <= y < 16:
            im.putpixel((x, y), rgb(mats[m][lv]))
    edge = {}
    for (x, y), (m, lv) in cells.items():
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in cells and 0 <= n[0] < 16 and 0 <= n[1] < 16:
                k = 0 if (dx > 0 or dy > 0) else 1
                prev = edge.get(n)
                if prev is None or k < prev[1]:
                    edge[n] = (m, k)
    for (x, y), (m, k) in edge.items():
        # round eight: vanilla's outline is the dark step of the material (rim -69 against our -115): mix the darkest tone with the next one
        c0, c1 = rgb(mats[m][0]), rgb(mats[m][1])
        c = tuple(int(c0[i] * .55 + c1[i] * .45) for i in range(3)) + (255,)
        if k:
            c = tuple(min(255, int(v * 1.45) + 6) for v in c[:3]) + (255,)
        im.putpixel((x, y), c)
    return im


# Lines whose set steel is a coloured metal read as wood or clay on a wide blade: a share of plain iron keeps it metal.
IRONISE = {'bloodmaw': 1.0}


def materials(line, tier):
    steel, guard, grip, stone = kit(line, tier)[1]
    st = ramp(steel)
    k = IRONISE.get(line, 0) if tier else 0
    if k:
        ir = ramp('iron')
        st = ['#%02x%02x%02x' % tuple(round(a + (b - a) * k) for a, b in zip(rgb(x)[:3], rgb(y)[:3])) for x, y in zip(st, ir)]
    return {'s': st, 'g': ramp(guard), 'r': ramp(grip), 'j': ramp(stone)}


def blade(line, tier):
    global _LINE
    _LINE = line
    sw = DESIGN[line](tier)
    if tier >= 2:
        for a, c, ch in EDGE[line]:
            sw.at(a, '%d%s' % (c, ch))
    if tier >= 3:
        SIG[line](sw, tier)
    return paint(sw.cells(), materials(line, tier))


def write_sockets(line, images, out):
    for i, (x, y) in enumerate(socket_spots(images)):
        m = Image.new('RGBA', (16, 16))
        m.putpixel((x, y), (255, 255, 255, 255))
        m.putpixel((x + 1, y), (190, 190, 190, 255))
        m.putpixel((x, y + 1), (150, 150, 150, 255))
        m.save(Path(out) / f'socket_{line}_blade_{i}.png')


def main(only=None, out=None):
    out = Path(out) if out else ITEM
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for line in LINES:
        if only and line not in only:
            continue
        images = [blade(line, t) for t in range(5)]
        for t, im in enumerate(images):
            im.save(out / f'{TIERS[t]}{line}_blade.png')
            n += 1
        write_sockets(line, images, out)
    print('blade icons', n)


def sheet(path, out=None, scale=6):
    out = Path(out) if out else ITEM
    cell = 16 * scale + 4
    im = Image.new('RGB', (110 + 5 * cell + 10, (16 * scale + 6) * len(LINES) + 4), (139, 139, 139))
    d = ImageDraw.Draw(im)
    for r, line in enumerate(LINES):
        d.text((4, r * (16 * scale + 6) + 40), line, fill=(0, 0, 0))
        for t in range(5):
            a = Image.open(out / f'{TIERS[t]}{line}_blade.png').convert('RGBA').resize((16 * scale, 16 * scale), Image.NEAREST)
            im.paste(a, (110 + t * cell, r * (16 * scale + 6) + 2), a)
    im.save(path)


if __name__ == '__main__':
    out = None
    only = [a for a in sys.argv[1:] if not a.startswith('--')]
    for a in sys.argv[1:]:
        if a.startswith('--out='):
            out = a[6:]
    main(only or None, out)
    for a in sys.argv[1:]:
        if a.startswith('--sheet='):
            sheet(a[8:], out)
