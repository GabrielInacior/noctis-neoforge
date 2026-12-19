"""Dust, seeds and two charms, round nine (19/12/2026): the weak ones of the eye ledger drawn as ASCII sprites (palette per sprite, outline added outside).

grave_dust was a small dark blob next to vanilla's gunpowder and sugar mounds.  It now has vanilla's mound footprint (88 px: three rows of apex, a base of
twelve) in a cold lilac ash with bone flecks and dark cinders.  moonpetal_seeds were six identical dots; now five pale teardrop seeds with a glint.
grave_charm was a grey padlock: a small gravestone on a cord with a carved cross and moss.  sigil_mist was a grey cloud: a silver medallion with a mist spiral.

    python tools/tex9_trinkets.py [--out DIR] [names ...]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex8_lib as L

ART = {}

ART["grave_dust"] = ([
    "................",
    "................",
    "................",
    ".......ed.......",
    "......eedc......",
    ".....edddcb.....",
    "....edddTcbb....",
    "...edddddcccb...",
    "..eddddUdcccbb..",
    "..edddtdddccbb..",
    "..cdddddcUccbb..",
    "...ccdddcUbbb...",
    "....bccdccbb....",
    "......bbab......",
    "................",
    "................",
], {"a": (54, 48, 62), "b": (88, 80, 102), "c": (120, 112, 136), "d": (154, 146, 170), "e": (192, 186, 208), "T": (236, 228, 204), "t": (196, 184, 152),
    "U": (40, 34, 46)})


def seed(x, y):
    return [(x + 1, y, "w"), (x, y + 1, "l"), (x + 1, y + 1, "m"), (x, y + 2, "m"), (x + 1, y + 2, "d")]


def seeds():
    g = [["."] * 16 for _ in range(16)]
    for (x, y) in ((3, 3), (9, 2), (6, 6), (11, 7), (3, 10), (8, 11)):
        for (cx, cy, ch) in seed(x, y):
            g[cy][cx] = ch
    g[7][7] = "W"
    return ["".join(r) for r in g]


ART["moonpetal_seeds"] = (seeds(), {"w": (234, 242, 255), "l": (206, 222, 246), "m": (150, 172, 218), "d": (96, 112, 170), "W": (255, 255, 255)})

ART["grave_charm"] = ([
    "................",
    ".......tt.......",
    "......t..t......",
    ".....t....t.....",
    "......edeec.....",
    ".....edddeec....",
    "...edddkkdeccb..",
    "...eddddkdeccb..",
    "...edkkkkkkcbb..",
    "...eddddkdeccb..",
    "...edddkkdecbb..",
    "...mMdddddecbb..",
    "...MmmddddcbbB..",
    "....bMmmbbbbb...",
    "................",
    "................",
], {"t": (150, 112, 70), "e": (196, 202, 210), "d": (158, 166, 178), "c": (118, 126, 140), "b": (82, 88, 102), "k": (58, 62, 72), "m": (84, 128, 78),
    "M": (112, 164, 96), "B": (60, 92, 58)})

SPIRAL = [(8, 8), (9, 8), (10, 8), (10, 7), (10, 6), (9, 5), (8, 5), (7, 5), (6, 6), (5, 7), (5, 8), (5, 9), (6, 10), (7, 11), (8, 11), (9, 11), (10, 10)]


def mist():
    g = [list(r) for r in [
        "................",
        "................",
        "................",
        "......eeee......",
        ".....eddddc.....",
        "....edddddcc....",
        "....edddddccb...",
        "....edddddccb...",
        "....edddddccb...",
        "....edddddccb...",
        "....edddddccb...",
        ".....dddddcb....",
        "......cccbb.....",
        "................",
        "................",
        "................",
    ]]
    for i, (x, y) in enumerate(SPIRAL):
        g[y][x] = "W" if i % 3 else "w"
    for (x, y) in ((4, 13), (5, 14), (11, 13), (12, 12)):
        g[y][x] = "m"
    return ["".join(r) for r in g]


ART["sigil_mist"] = (mist(), {"e": (160, 176, 206), "d": (116, 132, 170), "c": (84, 98, 140), "b": (58, 68, 104), "W": (255, 255, 255), "w": (214, 232, 255),
                              "m": (170, 190, 214)})


def grain(rows, mod=5):
    """Vanilla's dust is a mottle of neighbouring tones: every fifth cell of a body tone steps one tone up or down (deterministic)."""
    order = "abcde"
    out = []
    for y, r in enumerate(rows):
        row = ""
        for x, ch in enumerate(r):
            k = (x * 7 + y * 13) % mod
            if ch in order and k == 0 and 0 < order.index(ch) < 4:
                ch = order[order.index(ch) + (1 if (x + y) % 2 else -1)]
            row += ch
        out.append(row)
    return out


def build():
    out = {}
    for n, (rows, pal) in ART.items():
        rows = L.pad(rows)
        if n == "grave_dust":
            rows = grain(rows, 3)
        out[n] = L.outlined(rows, pal, .72 if n == "grave_dust" else .5)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    out = L.out_dir(a)
    names = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--out")]
    for n, arr in build().items():
        if not names or n in names:
            L.save_arr(n, arr, out)
