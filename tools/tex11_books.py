"""Round eleven (8): the five tomes had one 9 by 13 body (mask IoU 0.96 between all of them, the owner's "codices as near twins").
Same kit as round ten (`tools/tex10_books.py`) but each tome has its own proportions and a part of the silhouette that belongs to it alone:

    codex_dawn     broad and short (10 by 11) with a halo of gold rays standing out of the top edge and gilt corners
    codex_frost    tall and narrow (8 by 13) with three icicles from the foot and a rime crest on the spine
    codex_vesper   wide ledger (12 by 9) with a bat-ear point at each top corner and a ribbon hanging out of the pages
    grimorio       almost square (10 by 12), a strap across the cover ending in a silver lock that sticks out of the right edge
    sigil_tome     small and thick (8 by 10), iron bands and a round clasp standing out of the right edge

    python tools/tex11_books.py [--out DIR]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex8_lib as L
import tex10_books as B


def dawn(g):
    for (x, y) in ((2, 3), (11, 3)):
        g[y][x] = "m"
    for (x, y) in ((2, 13), (11, 13), (3, 13), (10, 13)):
        g[y][x] = "m"
    for (x, y) in ((4, 2), (4, 1), (7, 2), (7, 1), (7, 0), (10, 2), (10, 1), (5, 1), (9, 1)):
        g[y][x] = "M"
    g[0][7] = "m"; g[1][4] = "m"; g[1][10] = "m"


def frost(g):
    for x, n in ((5, 2), (7, 2), (9, 1), (11, 2)):
        for k in range(n):
            g[14 + k][x] = "I" if k < n - 1 else "J"
    g[0][3] = "J"; g[0][4] = "I"; g[1][3] = "I"


def vesper(g):
    g[3][1] = "M"; g[3][12] = "M"; g[2][1] = "m"; g[2][12] = "m"
    for (x, y) in ((8, 13), (8, 14), (8, 15), (9, 14), (7, 15), (9, 15)):
        g[y][x] = "R"
    g[14][8] = "r"


def grimorio(g):
    for x in range(4, 11):
        g[8][x] = "m"; g[9][x] = "n"
    for p in ((12, 7), (13, 7), (12, 8), (13, 8), (12, 9), (13, 9), (12, 10)):
        g[p[1]][p[0]] = "M" if p[1] < 9 else "m"
    g[8][12] = "n"
    for p in ((3, 2), (3, 13)):
        g[p[1]][p[0]] = "m"


def sigil(g):
    for x in range(5, 11):
        g[6][x] = "m"; g[12][x] = "m"
    for p in ((12, 8), (13, 8), (12, 9), (13, 9), (12, 10), (13, 10), (12, 11)):
        g[p[1]][p[0]] = "M" if p[1] < 10 else "m"
    g[9][12] = "e"


# name -> (emblem, extras, palette, x0, y0, w, h)
SPEC = {
    "codex_dawn": ("sun", dawn, B.TOMES["codex_dawn"][2], 2, 3, 10, 11),
    "codex_frost": ("snow", frost, B.TOMES["codex_frost"][2], 4, 0, 8, 13),
    "codex_vesper": ("drop", vesper, B.TOMES["codex_vesper"][2], 1, 4, 12, 9),
    "grimorio": ("eye", grimorio, B.TOMES["grimorio"][2], 2, 2, 10, 12),
    "sigil_tome": ("sigil", sigil, B.TOMES["sigil_tome"][2], 3, 5, 8, 10),
}


def build():
    out = {}
    for n, (emb, ex, p, x0, y0, w, h) in SPEC.items():
        g = B.book(emb, ex, x0, y0, w, h)
        out[n] = L.outlined(["".join(r) for r in g], p, .5, lit=1.5)
    return out


if __name__ == "__main__":
    out = L.out_dir(sys.argv[1:])
    for n, arr in build().items():
        L.save_arr(n, arr, out)
    print(len(SPEC), "tome icons ->", out)
