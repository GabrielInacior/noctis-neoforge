"""The four art scrolls, round nine (19/12/2026): a rolled scroll lying across the icon, 14 by 10, instead of the upright 170 px frame of round four.

Vanilla paper is a 100 px sheet and the written book about 120; the old scrolls filled the whole 16 by 16 with two rollers, four knobs and a border.  Here two
rollers (lit, body, shade left to right) carry a sheet lit from the top and shaded next to each roller; every scroll has its own seal and roller caps:

    art_scroll          ink lines and a brown cord tie
    art_scroll_hunter   a gold seal with a cross and two ribbon tails, gold caps
    art_scroll_vampire  a red wax drop with a fang mark, dark red caps
    art_scroll_wolf     a steel seal with a crescent, steel caps

    python tools/tex9_scrolls.py [--out DIR]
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


# sheet P (lit) Q (mid) R (shade) S (fold); roller wood fghij; gold uvwxy; wax ABCDE; steel abcde; ribbon K L (blue)
BASEP = pal(PQRST=("#dccb98", .5, 1.22), fghij=("#7a4c26", .42, 1.45))
EXTRA = {"Z": (84, 58, 42), "z": (128, 94, 62), "K": (52, 84, 150), "L": (34, 56, 108), "W": (255, 250, 225)}


def sheet():
    """Seven rows of eight characters: top row lit, last row shaded, one pixel of shadow next to each roller."""
    rows = ["T" * 8, "S" * 8, "S" * 8, "S" * 8, "S" * 8, "S" * 8, "R" * 8]
    rows = ["R" + r[1:-1] + "R" if 0 < i < 6 else r for i, r in enumerate(rows)]
    return [list(r) for r in rows]


def stamp(g, cells):
    for (x, y, ch) in cells:
        g[y][x] = ch


def rows_of(g, caps):
    out = ["................"] * 3
    out.append("..{}{}........{}{}..".format(caps[0], caps[1], caps[1], caps[2]))
    for y in range(7):
        out.append("..{}{}".format(caps[0], caps[1]) + "".join(g[y]) + "{}{}..".format(caps[1], caps[2]))
    out.append("..{}{}........{}{}..".format(caps[1], caps[2], caps[2], caps[2]))
    return out + ["................"] * (16 - len(out))


def plain():
    g = sheet()
    for y, w in ((1, 6), (3, 4), (5, 6)):
        for x in range(1, 1 + w):
            g[y][x] = "Z"
    stamp(g, [(6, 3, "g"), (6, 2, "h")])
    return rows_of(g, "jhg")


def hunter():
    g = sheet()
    stamp(g, [(3, 1, "x"), (4, 1, "x"), (2, 2, "w"), (3, 2, "y"), (4, 2, "y"), (5, 2, "w"), (2, 3, "v"), (3, 3, "y"), (4, 3, "y"), (5, 3, "v"),
              (3, 4, "v"), (4, 4, "u"), (3, 5, "K"), (4, 5, "K"), (2, 6, "L"), (5, 6, "L")])
    return rows_of(g, "xwv")


def vampire():
    g = sheet()
    stamp(g, [(3, 1, "D"), (4, 1, "D"), (2, 2, "C"), (3, 2, "E"), (4, 2, "D"), (5, 2, "C"), (2, 3, "B"), (3, 3, "D"), (4, 3, "D"), (5, 3, "B"),
              (3, 4, "W"), (4, 4, "C"), (3, 5, "B"), (4, 5, "A"), (4, 6, "A")])
    return rows_of(g, "DCB")


def wolf():
    g = sheet()
    stamp(g, [(3, 1, "d"), (4, 1, "d"), (2, 2, "d"), (3, 2, "e"), (5, 2, "c"), (2, 3, "d"), (5, 3, "c"), (2, 4, "c"), (3, 4, "d"), (4, 4, "d"), (5, 4, "b"),
              (3, 5, "K"), (4, 5, "L")])
    return rows_of(g, "dcb")


ART = {
    "art_scroll": (plain, {}),
    "art_scroll_hunter": (hunter, pal(uvwxy=("#d8a030", .4, 1.5))),
    "art_scroll_vampire": (vampire, pal(ABCDE=("#a8202c", .38, 1.5))),
    "art_scroll_wolf": (wolf, pal(abcde=("#a4acc0", .4, 1.4))),
}


def build():
    out = {}
    for n, (fn, extra) in ART.items():
        p = {**BASEP, **EXTRA, **extra}
        out[n] = L.outlined(fn(), p, .5, lit=1.3)
    return out


if __name__ == "__main__":
    out = L.out_dir(sys.argv[1:])
    for n, arr in build().items():
        L.save_arr(n, arr, out)
