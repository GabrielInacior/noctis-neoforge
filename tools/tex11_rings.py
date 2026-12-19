"""Round eleven (7): rings.  Ten new ring forms were drawn against the claim that the ten rings were one frame in ten palettes; side by side by eye only two beat the
existing icon (howlers_band: bone fangs like wolf ears; veil_silver_ring: a pearl and a draped chain, where the old one repeated the iolite ring's single gem).
The other eight (cinder_opal_band, garnet_signet, iolite_ring, kings_signet, nemesis_signet, sanguine_signet, silver_seal_ring, vermilion_band) were judged
worse or no better than what is installed (vermilion read as a donut, cinder opal as a muddy tyre) and are NOT written: ADOPT below.  The old rings are
already distinct in outline (signet plates, horns, spikes, drops), so the mask audit was right about the palettes of the gems and wrong about the frames.

Each ring now has its own make, built from the same band routine with different width, metal and crown:

    cinder_opal_band   wide dark iron band, a flush opal cabochon, an ember line chased round the front
    garnet_signet      gold signet: thin band, an upright square plate with a faceted garnet face
    howlers_band       blue silver band with two bone fangs rising like wolf ears and an indigo cabochon between them
    iolite_ring        a solitaire: thin silver band, four prongs, a tall violet teardrop stone
    kings_signet       broad gold band, a wide flat oval plate carrying a red crown
    nemesis_signet     black iron band with three spikes along the shoulders and a red slashed seal
    sanguine_signet    thin dark steel band carrying an upright ruby drop between two small rubies
    silver_seal_ring   silver band with a round seal face cut with a cross
    veil_silver_ring   a very thin silver band, one pearl, a fine chain draping down one side
    vermilion_band     a wide vermilion lacquer band with two gold lines, no stone

    python tools/tex11_rings.py [--out DIR]
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D
import tex8_lib as L
from tex11_lib import Grid

ICONS = {}
ADOPT = ("howlers_band", "veil_silver_ring")


def ramp(base):
    return D.ramp(base, 5, .42, 1.6)


def band(g, keys, t, cx=8.0, cy=10.6, rx=5.4, ry=4.4):
    """An elliptical band of thickness t, lit from the upper left: keys is five characters dark to light."""
    for y in range(16):
        for x in range(16):
            u = ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2
            v = ((x + .5 - cx) / (rx - t)) ** 2 + ((y + .5 - cy) / (ry - t * .8)) ** 2
            if u <= 1.0 and v >= 1.0:
                d = (x + .5 - cx) * -.6 + (y + .5 - cy) * -.8
                i = 4 if d > 3.2 else 3 if d > 1.2 else 2 if d > -1.4 else 1 if d > -3.0 else 0
                g.px(x, y, keys[i])


def reg(name, g, pal):
    ICONS[name] = (g, pal)


def pal_of(**groups):
    p = {}
    for keys, base in groups.items():
        for ch, c in zip(keys, ramp(base)):
            p[ch] = c
    return p


# cinder_opal_band
g = Grid()
band(g, "abcde", 2.5, rx=5.6, ry=4.6)
for (x, y) in ((4, 12), (5, 13), (6, 14), (8, 14), (10, 13), (11, 12)):
    g.px(x, y, "f")
g.put(6, 5, [" oOOo", "oOwOOo", " oOOo"])
reg("cinder_opal_band", g, {**pal_of(abcde="#4a4048"), "f": "#e8641c", "o": "#c8601c", "O": "#f0a030", "w": "#fff0c0"})

# garnet_signet
g = Grid()
band(g, "abcde", 1.7, cy=11.2, ry=4.0)
g.rect(5, 2, 10, 7, "E"); g.rect(6, 3, 9, 6, "R")
g.px(5, 2, "e"); g.px(10, 7, "a"); g.rect(6, 3, 7, 4, "r"); g.px(6, 3, "h"); g.px(8, 5, "d"); g.px(9, 6, "d")
reg("garnet_signet", g, {**pal_of(abcde="#d8a030"), "E": "#e8b848", "R": "#b01c30", "r": "#e03a4a", "h": "#ffa0a8", "d": "#6a0e1e"})

# howlers_band
g = Grid()
band(g, "abcde", 2.0)
g.put(4, 2, ["F  ", "FF ", "FFF"]); g.put(11, 2, ["  F", " FF", "FFF"])
g.put(4, 2, ["f  ", "f  "]); g.put(13, 2, ["  ", "  "])
g.rect(7, 5, 8, 6, "i"); g.px(7, 5, "I")
reg("howlers_band", g, {**pal_of(abcde="#8a9cc4"), "F": "#f0e8d0", "f": "#b8ac8c", "i": "#3a3a9a", "I": "#a0a8ff"})

# iolite_ring
g = Grid()
band(g, "abcde", 1.3, cy=11.4, ry=3.8)
g.put(5, 1, ["  vV  ", " vvVV ", " vvVV ", "vVvVVV", " vVVV ", "  VV  "])
g.px(6, 2, "w"); g.px(6, 3, "w")
for (x, y) in ((4, 6), (11, 6), (5, 7), (10, 7)):
    g.px(x, y, "e")
reg("iolite_ring", g, {**pal_of(abcde="#c4ccdc"), "v": "#a06ae0", "V": "#6a3aa8", "w": "#f0e0ff"})

# kings_signet
g = Grid()
band(g, "abcde", 2.3, rx=5.6)
g.rect(3, 3, 12, 7, "E")
g.rect(4, 4, 11, 6, "P"); g.put(5, 3, [" "])
for (x, y) in ((5, 6), (6, 5), (6, 6), (7, 4), (7, 6), (8, 6), (9, 4), (9, 6), (10, 6), (10, 5)):
    g.px(x, y, "C")
g.px(8, 5, "C"); g.px(8, 4, "c")
reg("kings_signet", g, {**pal_of(abcde="#d8a030"), "E": "#f0c050", "P": "#a08028", "C": "#a81828", "c": "#ff6070"})

# nemesis_signet
g = Grid()
band(g, "abcde", 2.2)
for (x, y) in ((3, 7), (2, 6), (13, 7), (14, 6), (8, 2), (8, 3)):
    g.px(x, y, "S")
g.put(5, 3, [" SSSS ", "SRRRRS", " SSSS "])
g.line((6, 3), (9, 5), "r")
g.px(6, 4, "r"); g.px(9, 4, "k")
reg("nemesis_signet", g, {**pal_of(abcde="#3c3a46"), "S": "#6a6878", "R": "#8a1426", "r": "#ff4a5a", "k": "#3a0a12"})

# sanguine_signet
g = Grid()
band(g, "abcde", 1.5, cy=11.2, ry=4.0)
g.put(6, 1, ["  RR  ", " RrrR ", " RrhR ", "RrrrrR", "RrrrrR", " RRRR "])
g.put(3, 6, [" R", "RR"]); g.put(11, 6, ["R ", "RR"])
g.px(4, 6, "q"); g.px(11, 6, "q")
reg("sanguine_signet", g, {**pal_of(abcde="#5a6070"), "R": "#8a1426", "r": "#d82a3c", "h": "#ffa0a8", "q": "#ff6a78"})

# silver_seal_ring
g = Grid()
band(g, "abcde", 1.9, cy=11.0)
for y in range(16):
    for x in range(16):
        r = math.hypot(x + .5 - 8, y + .5 - 5)
        if r <= 3.4:
            g.px(x, y, "f" if r > 2.6 else "e" if (x + y) < 12 else "d")
g.rect(8, 3, 8, 7, "k"); g.rect(6, 5, 10, 5, "k")
reg("silver_seal_ring", g, {**pal_of(abcde="#b4bccc"), "d": "#9aa2b4", "e": "#d4dae8", "f": "#7a8296", "k": "#3a4256"})

# veil_silver_ring
g = Grid()
band(g, "abcde", 1.1, rx=4.6, ry=3.8, cx=6.5, cy=9.0)
g.rect(6, 3, 7, 4, "P"); g.px(6, 3, "W")
for (x, y) in ((11, 9), (12, 10), (12, 11), (11, 12), (10, 13), (11, 14), (12, 14)):
    g.px(x, y, "c")
for (x, y) in ((12, 9), (13, 11), (10, 12)):
    g.px(x, y, "b")
reg("veil_silver_ring", g, {**pal_of(abcde="#c8d0e0"), "P": "#f0ecf4", "W": "#ffffff", "c": "#e8eef8", "b": "#8a92a8"})

# vermilion_band
g = Grid()
band(g, "abcde", 3.2, rx=5.6, ry=4.6)
for (x, y) in ((3, 8), (4, 7), (5, 6), (6, 5), (7, 5), (8, 5), (9, 5), (10, 5), (11, 6), (12, 7), (13, 8)):
    g.px(x, y, "G")
for (x, y) in ((3, 13), (4, 14), (5, 14), (6, 15)):
    pass
reg("vermilion_band", g, {**pal_of(abcde="#c8321c"), "G": "#f0c050"})


def build(out):
    for n, (g, p) in ICONS.items():
        if n not in ADOPT:
            continue
        L.save_arr(n, L.outlined(g.rows(), p, .5, lit=1.5), out)
    return len(ADOPT)


if __name__ == "__main__":
    out = L.out_dir(sys.argv[1:])
    print(build(out), "ring icons ->", out)
