"""Tomes, round ten (19/12/2026): five books that read as books.

Round seven's lying lozenges (vanilla's composition) read as cushions: the emblem filled the cover and the cream page edge ran all round it.  Here each tome
stands upright and compact (about 120 px, vanilla's book is 120) in a three quarter view: a ridged spine on the left, the lit cover with a five by five
emblem, the pages as a cream strip on the right and at the foot, and one feature that leaves the box so that no two share an outline:

    codex_dawn     gilt corners and spine bands on a cream and gold cover, a sun
    codex_frost    a pale blue cover with three icicles hanging from the foot, a snowflake
    codex_vesper   crimson with a red ribbon bookmark hanging out below the pages, a blood drop
    grimorio       black violet leather, a strap across the cover ending in a silver lock that sticks out at the right, an eye
    sigil_tome     teal with iron bands and a round clasp standing out of the right edge, a sigil

    python tools/tex10_books.py [--out DIR]
"""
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


EMB = {
    "sun": ["..e..", "e.e.e", ".eee.", "e.e.e", "..e.."],
    "snow": ["e.e.e", ".eee.", "eeeee", ".eee.", "e.e.e"],
    "drop": ["..e..", ".eee.", "eeeee", "eeeee", ".eee."],
    "eye": [".eee.", "eeEee", "eeEee", ".eee.", "....."],
    "sigil": ["..e..", ".eee.", "ee.ee", ".eee.", "..e.."],
}


def book(emb, extras, x0=3, y0=1, w=9, h=13):
    g = [["."] * 16 for _ in range(16)]
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            g[y][x] = "C"
    for y in range(y0, y0 + h):                    # ridged spine, lit cover, shaded cover rim
        g[y][x0] = "s"; g[y][x0 + 1] = "S"
        g[y][x0 + w - 1] = "D"
    for x in range(x0 + 2, x0 + w - 1):
        g[y0][x] = "c"
        g[y0 + h - 1][x] = "D"
    for y in range(y0 + 2, y0 + h - 2, 3):         # raised bands on the spine
        g[y][x0] = "m"; g[y][x0 + 1] = "M"
    for y in range(y0 + 1, y0 + h):                # the pages: a cream strip at the right and at the foot
        g[y][x0 + w] = "p" if y % 2 else "q"
    for x in range(x0 + 2, x0 + w + 1):
        g[y0 + h][x] = "q" if x % 2 else "p"
    g[y0][x0 + w] = "."
    # the emblem, centred on the cover
    ex, ey = x0 + 2 + (w - 3 - 5) // 2 + 1, y0 + 2 + (h - 4 - 5) // 2
    for j, row in enumerate(EMB[emb]):
        for i, ch in enumerate(row):
            if ch != ".":
                g[ey + j][ex + i] = ch
    extras(g)
    return g


def dawn(g):
    for p in ((5, 1), (11, 1), (5, 13), (11, 13)):
        g[p[1]][p[0]] = "M"
    for p in ((5, 2), (5, 12), (11, 2), (11, 12), (6, 1), (10, 1), (6, 13), (10, 13)):
        g[p[1]][p[0]] = "m"


def frost(g):
    for x, n in ((5, 2), (8, 3), (11, 1)):
        for k in range(n):
            g[15 - 2 + k + (1 if n == 1 else 0)][x] = "I" if k < n - 1 else "J"
    for x in (5, 8, 11):
        g[14][x] = "I"


def vesper(g):
    for y in (14, 15):
        g[y][9] = "R"
    g[15][8] = "R"; g[15][10] = "R"; g[14][9] = "R"
    g[14][8] = "r"; g[13][9] = "R"


def grimorio(g):
    for x in range(5, 12):                         # the strap across the cover and a lock
        g[8][x] = "m"
        g[9][x] = "n"
    for p in ((12, 7), (13, 7), (12, 8), (13, 8), (12, 9), (13, 9), (12, 10)):
        g[p[1]][p[0]] = "M" if p[1] < 9 else "m"
    g[8][12] = "n"
    for p in ((4, 1), (4, 13)):
        g[p[1]][p[0]] = "m"


def sigil(g):
    for x in range(5, 11):
        g[3][x] = "m"; g[11][x] = "m"
    for p in ((13, 6), (14, 6), (13, 7), (14, 7), (13, 8), (14, 8), (13, 9)):
        g[p[1]][p[0]] = "M" if p[1] < 8 else "m"
    g[7][13] = "e"


def tone(cover, metal, emblem, **kw):
    cv = D.ramp(cover, 5, .4, 1.4)
    mt = D.ramp(metal, 5, .4, 1.4)
    pg = D.ramp("#d8caa0", 5, .5, 1.2)
    p = dict(s=cv[0], S=cv[1], C=cv[2], c=cv[3], D=cv[1], m=mt[2], M=mt[4], n=mt[1], p=pg[3], q=pg[1], e=emblem, E=D.shade(emblem, .6))
    p.update(kw)
    return p


TOMES = {
    "codex_dawn": ("sun", dawn, tone("#c9a34c", "#f0cd5a", (255, 246, 196))),
    "codex_frost": ("snow", frost, tone("#5f8fb4", "#cfe6f4", (236, 248, 255), I=(190, 226, 246), J=(240, 252, 255))),
    "codex_vesper": ("drop", vesper, tone("#9c2438", "#d8a850", (255, 120, 130), R=(200, 40, 56), r=(120, 20, 34))),
    "grimorio": ("eye", grimorio, tone("#4a3a68", "#c8ccd8", (200, 150, 255))),
    "sigil_tome": ("sigil", sigil, tone("#2f8a86", "#8a96a8", (170, 255, 240))),
}


def build():
    out = {}
    for n, (emb, ex, p) in TOMES.items():
        g = book(emb, ex)
        out[n] = L.outlined(["".join(r) for r in g], p, .5, lit=1.5)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    out = L.out_dir(a)
    for n, arr in build().items():
        L.save_arr(n, arr, out)
    print(len(TOMES), "tome icons ->", out)
