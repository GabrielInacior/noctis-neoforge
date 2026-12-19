"""Oath documents, round ten (19/12/2026): nine of the thirteen oath icons did not read as documents (a sun, a diamond, a bag, a blob).

Each is a sealed paper of its own make, drawn on vanilla's paper footprint (a sheet 12 wide), lit from the upper left, one seal each:

    arcanum    vellum sheet with a folded corner and a cyan rune seal      bjorn     a hide scroll tied with a thong and an iron rune tag
    bloodmaw   a torn rawhide strip with three claw slashes and a bone toggle   dawn   a gilt edged letter, flap down, gold sun seal
    draugr     an iron cornered charter with rivets and a black seal        gunwarden a form with punch holes, a gear stamp and a pinned tag
    nightblade a black message tube with a red cord and a slim wax stub     strigoi   a folded letter tied with black cord and a green fang seal
    thornhide  a pressed leaf wrapped round a scroll, bound with a vine and a thorn

(vesper, lilin, frost and moonhowl keep their round-nine documents.)    python tools/tex10_oaths.py [--out DIR]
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


PAPER = pal(abcde=("#d9c995", .5, 1.25))          # a darkest .. e lightest
INK = (46, 34, 40)
G = lambda: [["."] * 16 for _ in range(16)]


def rect(g, x0, y0, x1, y1, ch):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g[y][x] = ch


def sheet(g, x0, y0, x1, y1, light="e", mid="c", shade="a"):
    """A paper rectangle: top and left rows lit, bottom and right rows shaded, the rest mid with a soft fold."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c = mid
            if y == y0 or x == x0:
                c = light
            elif y == y1 or x == x1:
                c = shade
            g[y][x] = c


def seal(g, cx, cy, hi, mid, lo, mark=None):
    for dx, dy, ch in ((0, -1, hi), (-1, 0, hi), (0, 0, mid), (1, 0, lo), (0, 1, lo), (-1, -1, mid), (1, -1, mid), (-1, 1, lo), (1, 1, lo)):
        g[cy + dy][cx + dx] = ch
    if mark:
        g[cy][cx] = mark


def arcanum():
    g = G(); sheet(g, 2, 2, 13, 13)
    for y in range(3, 7):
        g[y][12 - (y - 3)] = "a"                  # the folded corner
    for p in ((12, 3), (11, 3), (12, 4)):
        g[p[1]][p[0]] = "d"
    for i in range(4):
        for x in range(4, 10 - (1 if i > 1 else 0)):
            if (x + i) % 3:
                g[4 + i][x] = "b"
    seal(g, 8, 10, "W", "X", "Y", "W")
    return g, dict(W=(190, 255, 244), X=(60, 200, 190), Y=(28, 110, 120))


def bjorn():
    g = G()
    for y in range(5, 12):                         # a rolled hide: a cylinder lit from the top, an open end with the parchment spiral, a thong and an iron tag
        for x in range(3, 14):
            g[y][x] = "h" if y == 5 else "i" if y == 6 else "g" if y < 10 else "f"
    for y in range(4, 13):
        g[y][2] = "c"; g[y][3] = "d" if 5 <= y <= 11 else "."
    for y in range(5, 12):
        g[y][2] = "e" if y in (6, 10) else "c"
    g[7][2] = g[9][2] = "a"
    for y in range(4, 13):
        g[y][9] = "t"; g[y][10] = "t"
    rect(g, 9, 11, 10, 14, "S")
    g[12][9] = "K"
    return g, {**pal(fghij=("#8a5a30", .4, 1.4)), "t": (60, 40, 26), "S": (156, 162, 176), "K": (50, 54, 64)}


def bloodmaw():
    g = G()
    sheet(g, 2, 4, 13, 11, "e", "d", "c")                  # rawhide, torn along the left and right
    for p in ((2, 4), (2, 6), (2, 9), (2, 11), (13, 5), (13, 8), (13, 10), (3, 4), (12, 11)):
        g[p[1]][p[0]] = "."
    for i in range(3):                                      # three claw slashes with a drip
        for k in range(5):
            g[5 + k][4 + i * 3 + (k // 3)] = "r"
        g[10][4 + i * 3 + 1] = "R"
    for p in ((8, 3), (9, 3), (8, 12), (9, 12)):            # a bone toggle and loop at the top, a hanging tooth below
        g[p[1]][p[0]] = "B"
    g[13][8] = "B"
    return g, {**pal(abcde=("#c49a68", .5, 1.3)), "r": (120, 14, 26), "R": (170, 30, 40), "B": (236, 228, 204)}


def dawn():
    g = G(); sheet(g, 2, 4, 13, 12, "e", "d", "b")
    for x in range(2, 14):
        g[4][x] = "G" if x % 2 else "H"            # gilt edge
        g[12][x] = "H"
    for i in range(5):                             # the flap: a V of fold lines
        g[5 + i][3 + i] = "c"; g[5 + i][12 - i] = "c"
    seal(g, 8, 9, "W", "X", "Y")
    for p in ((8, 7), (8, 11), (6, 9), (10, 9)):   # sun rays
        g[p[1]][p[0]] = "X"
    return g, {**pal(abcde=("#e8d9a8", .5, 1.2)), "G": (255, 226, 130), "H": (214, 160, 50), "W": (255, 250, 200), "X": (245, 190, 60), "Y": (190, 120, 30)}


def draugr():
    g = G(); sheet(g, 2, 3, 13, 13, "e", "c", "a")
    for x0, y0 in ((2, 3), (12, 3), (2, 12), (12, 12)):    # iron corners with rivets
        rect(g, x0, y0, x0 + 1, y0 + 1, "s")
        g[y0][x0] = "S"
    for y in (6, 8, 10):
        for x in range(5, 11):
            g[y][x] = "k" if x % 4 else "c"
    seal(g, 11, 11, "Q", "R", "Z")
    return g, {**pal(abcde=("#c9bd9a", .5, 1.2)), "s": (92, 98, 112), "S": (176, 184, 200), "k": INK, "Q": (96, 96, 112), "R": (52, 52, 66), "Z": (22, 22, 30)}


def gunwarden():
    g = G(); sheet(g, 3, 2, 13, 13, "e", "d", "c")
    for y in (4, 7, 10):
        g[y][4] = "k"                              # punch holes
    for y in range(4, 12, 2):
        for x in range(6, 12):
            if x % 3:
                g[y][x] = "k" if y < 9 else "d"
    for p in ((10, 10), (11, 10), (10, 11), (11, 11), (9, 11), (12, 11), (10, 9)):   # gear stamp
        g[p[1]][p[0]] = "R"
    g[10][10] = "r"
    rect(g, 1, 11, 3, 13, "S")                     # a pinned tag
    g[12][2] = "K"
    return g, {**pal(abcde=("#d2c8aa", .5, 1.22)), "k": INK, "R": (130, 38, 34), "r": (190, 70, 50), "S": (178, 184, 196), "K": (50, 54, 64)}


def nightblade():
    g = G()
    for k in range(11):                            # a black tube on the diagonal with a red cord wound round it
        x, y = 3 + k, 12 - k
        for dx, dy, ch in ((0, 0, "n"), (1, 0, "m"), (-1, 0, "m"), (0, 1, "l"), (0, -1, "o")):
            if 0 <= x + dx < 16 and 0 <= y + dy < 16:
                g[y + dy][x + dx] = ch
        if k in (3, 7):
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                g[y + dy][x + dx] = "r"
    rect(g, 2, 12, 3, 13, "o")
    seal(g, 12, 4, "q", "r", "t")
    return g, {**pal(lmnop=("#3a3648", .4, 1.7)), "r": (176, 32, 48), "q": (240, 90, 100), "t": (96, 14, 28)}


def strigoi():
    g = G(); sheet(g, 2, 3, 13, 12, "e", "c", "a")
    for i in range(6):                             # a folded letter: the flap lines
        g[4 + i][3 + i] = "b"; g[4 + i][12 - i] = "b"
    for x in range(2, 14):
        g[8][x] = "k" if x in (2, 3, 12, 13) else g[8][x]
    for y in range(3, 13):
        g[y][7] = "k"                              # black cord round the letter
    seal(g, 7, 8, "Y", "X", "Z")
    g[10][6] = "W"; g[10][8] = "W"                 # two fangs under the seal
    return g, {**pal(abcde=("#cdbf94", .5, 1.22)), "k": (36, 34, 40), "X": (96, 160, 56), "Y": (160, 230, 100), "Z": (44, 84, 30), "W": (240, 240, 220)}


def thornhide():
    g = G()
    for y in range(2, 14):                                  # a long leaf folded round a scroll: the parchment shows at the top, a vine ties the middle
        w = 4 - abs(y - 8) * 4 // 6
        for x in range(8 - w, 8 + w + 1):
            g[y][x] = "c" if x < 8 else "b"
        g[y][8 - w] = "d"
    for y in range(3, 13):
        g[y][8] = "e" if y % 2 else "d"                     # the midrib
    for y, w in ((3, 1), (4, 2)):
        for x in range(8 - w, 8 + w + 1):
            g[y][x] = "P" if x != 8 else "Q"
    for k in range(7):
        g[6 + k // 2 * 1][4 + k] = "v" if g[6 + k // 2][4 + k] != "." else "."
    for x in range(5, 12):
        g[9][x] = "v" if g[9][x] != "." else "."
    g[9][8] = "V"; g[8][10] = "T"; g[10][6] = "T"
    return g, {**pal(abcde=("#6f9a3e", .38, 1.4)), "v": (58, 84, 34), "V": (120, 160, 60), "T": (232, 222, 190), "P": (232, 214, 160), "Q": (190, 170, 120)}

FUNCS = dict(oath_arcanum=arcanum, oath_bjorn=bjorn, oath_bloodmaw=bloodmaw, oath_dawn=dawn, oath_draugr=draugr, oath_gunwarden=gunwarden,
             oath_nightblade=nightblade, oath_strigoi=strigoi, oath_thornhide=thornhide)


def build():
    out = {}
    for n, f in FUNCS.items():
        g, extra = f()
        p = {**PAPER, **extra}
        out[n] = L.outlined(["".join(r) for r in g], p, .5, lit=1.5)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    out = L.out_dir(a)
    for n, arr in build().items():
        L.save_arr(n, arr, out)
    print(len(FUNCS), "oath icons ->", out)
