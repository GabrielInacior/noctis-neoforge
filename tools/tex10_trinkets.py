"""Believability pass, round ten: six icons that did not read as the object they name.

    ember_pact       (tried as an iron ring brooch, not installed: the existing flame reads better)   cinder_charm   a grey ash drop on a cord with a glowing crack
    bandolier_belt   a diagonal leather strap with brass cartridge loops and a buckle     cellar_key     an old iron key: round bow, shaft, two bit teeth, rust
    barkskin_salve   a clay pot with a bark lid and green salve under it                  beast_oil      a stoppered flask of brown oil with a tied fang

    python tools/tex10_trinkets.py [--out DIR]
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D
import tex8_lib as L


def pal(**r):
    p = {}
    for letters, (base, dark, light) in r.items():
        for ch, c in zip(letters, D.ramp(base, 5, dark, light)):
            p[ch] = c
    return p


G = lambda: [["."] * 16 for _ in range(16)]


def disc(g, cx, cy, r, ch_fn, hole=0):
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - cx, y - cy)
            if hole < d <= r:
                g[y][x] = ch_fn(x, y, d)


IRON = pal(abcde=("#5b6270", .4, 1.6))
EMBER = pal(fghij=("#e8641c", .35, 1.5))
LEATH = pal(klmno=("#8a5630", .4, 1.4))
BRASS = pal(pqrst=("#d6a84a", .4, 1.4))
ASH = pal(uvwxy=("#8a8c96", .4, 1.4))
CLAY = pal(ABCDE=("#b8683c", .4, 1.4))
GREEN = pal(FGHIJ=("#6f9a4a", .4, 1.4))
BARK = pal(KLMNO=("#6a4a2c", .4, 1.4))
OIL = pal(PQRST=("#8a5a22", .4, 1.4))
GLASS = {"z": (196, 220, 232), "Z": (110, 140, 160)}


def ember_pact():
    g = G()
    disc(g, 7.5, 8.5, 5.6, lambda x, y, d: "e" if (x + y) < 15 and d > 4.2 else "b" if d > 4.2 else "c", hole=3.6)
    for x in range(1, 15):                         # the pin bar across the ring
        g[8][x] = "d" if x < 8 else "b"
    for p in ((14, 8), (15, 8), (1, 8), (0, 8)):
        g[p[1]][p[0]] = "e"
    disc(g, 7.5, 8.5, 2.6, lambda x, y, d: "j" if d < 1.2 else "i" if (x + y) < 15 else "h")
    g[7][6] = "j"
    for p in ((7, 2), (8, 1), (9, 2)):             # a flick of flame on top
        g[p[1]][p[0]] = "h"
    return g


def cinder_charm():
    g = G()
    for p in ((5, 1), (6, 0), (7, 0), (8, 0), (9, 0), (10, 1)):
        g[p[1]][p[0]] = "o"                         # the cord
    g[2][5] = g[2][10] = "o"; g[3][6] = g[3][9] = "o"
    for y in range(4, 14):                         # a drop of ash
        w = round(2 + 2.6 * math.sin(math.pi * (y - 4) / 9.2)) if y < 13 else 1
        for x in range(8 - w, 8 + w):
            g[y][x] = "y" if x < 8 - w + 2 else "w" if x < 8 else "v" if x < 8 + w - 1 else "u"
    for p in ((8, 6), (7, 7), (8, 8), (9, 9), (8, 10), (7, 11)):   # the glowing crack
        g[p[1]][p[0]] = "j" if p[1] % 2 else "i"
    g[8][8] = "j"
    g[3][7] = g[3][8] = "q"                         # the cap
    return g


def bandolier_belt():
    g = G()
    for k in range(-1, 16):                        # the strap: three wide on the anti-diagonal running from the upper left to the lower right
        for dx in (-1, 0, 1):
            x, y = k + dx, k
            if 0 <= x < 16 and 0 <= y < 16:
                g[y][x] = "n" if dx < 0 else "m" if dx == 0 else "l"
    for k in range(1, 15, 3):                      # stitching
        if 0 <= k < 16 and 0 <= k + 0 < 16:
            g[k][k] = "o"
    for k in (4, 8, 12):                           # cartridge loops: brass shells standing across the strap
        for dy in range(-1, 2):
            for dx in (0, 1):
                x, y = k + dx - 1, k + dy + 1
                if 0 <= x < 16 and 0 <= y < 16:
                    g[y][x] = "s" if dx == 0 else "q"
        g[k][k + 1] = "t"
    for p in ((1, 0), (2, 1), (1, 1), (2, 2), (0, 1), (0, 0)):   # the buckle at the upper end
        g[p[1]][p[0]] = "d" if p[0] != p[1] else "e"
    return g


def cellar_key():
    g = G()
    disc(g, 4.5, 4.5, 3.6, lambda x, y, d: "d" if (x + y) < 9 else "c" if d > 2.3 else "b", hole=1.5)
    for k in range(7, 15):                         # the shaft
        g[k][k] = "c"; g[k - 1][k] = "d"; g[k][k - 1] = "b"
    for p in ((12, 13), (13, 14), (11, 12), (14, 13), (12, 14)):   # the bit teeth
        g[p[1]][p[0]] = "d"
    g[7][7] = g[8][8] = "e"
    for p in ((6, 4), (10, 10), (3, 6)):           # rust
        g[p[1]][p[0]] = "h"
    return g


def barkskin_salve():
    g = G()
    for y in range(6, 14):                         # a round clay pot
        w = 5 if 8 <= y <= 11 else 4
        for x in range(8 - w, 8 + w):
            g[y][x] = "E" if x < 8 - w + 2 else "D" if x < 8 else "C" if x < 8 + w - 2 else "B"
    for y in range(4, 7):                          # the bark lid, tied
        for x in range(4, 12):
            g[y][x] = "O" if y == 4 else "N" if y == 5 else "M"
    for x in range(4, 12):
        g[6][x] = "K" if x % 2 else "L"
    for p in ((6, 6), (7, 6), (8, 6)):             # salve showing under the lid
        g[p[1]][p[0]] = "I"
    g[3][7] = g[3][8] = "M"
    for y in range(9, 11):                         # a cord band
        for x in range(3, 13):
            if g[y][x] != ".":
                g[y][x] = "L"
    return g


def beast_oil():
    g = G()
    for y in range(7, 14):                         # a round flask body of brown oil in glass
        w = round(2 + 2.6 * math.sin(math.pi * (y - 6) / 8))
        for x in range(8 - w, 8 + w):
            g[y][x] = "T" if x < 8 - w + 2 else "S" if x < 8 else "R" if x < 8 + w - 1 else "Q"
    for y in range(4, 7):                          # the neck
        for x in (7, 8):
            g[y][x] = "z" if x == 7 else "Z"
    for x in range(6, 10):                         # the stopper
        g[2][x] = "M"; g[3][x] = "L"
    g[8][6] = "z"; g[9][5] = "z"                   # a glass glint
    for p in ((10, 5), (10, 6), (11, 7), (11, 8)):  # the tied fang
        g[p[1]][p[0]] = "W"
    return g


FUNCS = dict(ember_pact=(ember_pact, {**IRON, **EMBER}), cinder_charm=(cinder_charm, {**ASH, **EMBER, "o": (90, 70, 50), "q": (170, 130, 60)}),
             bandolier_belt=(bandolier_belt, {**LEATH, **BRASS, **IRON, "o": (60, 40, 24)}), cellar_key=(cellar_key, {**IRON, "h": (150, 90, 50)}),
             barkskin_salve=(barkskin_salve, {**CLAY, **BARK, **GREEN}), beast_oil=(beast_oil, {**OIL, **BARK, **GLASS, "W": (236, 228, 204)}))


def build():
    out = {}
    for n, (f, p) in FUNCS.items():
        out[n] = L.outlined(["".join(r) for r in f()], p, .5, lit=1.5)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    out = L.out_dir(a)
    for n, arr in build().items():
        if n != "ember_pact":     # the round-nine flame reads better than the ring brooch tried here: kept
            L.save_arr(n, arr, out)
    print(len(FUNCS), "icons ->", out)
