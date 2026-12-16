"""Lantern panes of the final block pass. The 13 lantern glasses were one oval glow in thirteen neon colours; now each faction's lantern
shows what burns inside it, drawn as its own shape on a pane of tinted glass with a soft halo, a light and a white core. The glow
(emission map) is exactly the light, halo and core pixels.
"""
import numpy as np

from finish_lib import S, hexrgb, ramp, to_u8

SPECS = {}

# each shape: 10 rows x 10 columns, '.' glass, 'h' halo, '#' light, 'o' core
SHAPES = {
    "vesper": [  # a tall, thin candle flame
        "....h.....", "...h#h....", "...h#h....", "..h###h...", "..h#o#h...", "..h#o#h...", "..h###h...", "...h#h....", "....h.....", ".........."],
    "strigoi": [  # witchfire wisp, leaning
        ".....h....", "....h#h...", "...h##h...", "..h##h....", "...h#oh...", "....h#oh..", "..h###oh..", "..h####h..", "...hhhh...", ".........."],
    "lilin": [  # a cut gem
        "..........", "...hhhh...", "..h####h..", ".h#o##o#h.", ".h######h.", "..h####h..", "...h##h...", "....hh....", "..........", ".........."],
    "draugr": [  # a bed of coals
        "..........", "..........", "..........", "..h.h.....", ".h#h#h.h..", "h##o##h#h.", "h#o####o#h", "h########h", ".hhhhhhhh.", ".........."],
    "frost": [  # an ice crystal on the diagonal
        ".......hh.", "......h##h", ".....h#o#h", "....h##o#h", "...h###o#h", "..h####h..", ".h####h...", "h####h....", ".hhhh.....", ".........."],
    "moonhowl": [  # a crescent moon
        "...hhh....", "..h###h...", ".h##hhh...", "h##h......", "h#o#h.....", "h#o#h.....", "h##h......", ".h##hhh...", "..h###h...", "...hhh...."],
    "bloodmaw": [  # a fire with two tongues
        "..h....h..", "..h#..h#h.", ".h##h.h##h", ".h###hh##h", "h##o####oh", "h#oo###oh.", "h#ooo##h..", ".h######h.", "..hhhhhh..", ".........."],
    "thornhide": [  # two glowing seed bulbs
        "..........", "...hhh....", "..h###h...", "..h#o#h.h.", "..h###hh#h", "...hhh.h#h", ".......hhh", "..........", "..........", ".........."],
    "dawn": [  # a small sun with rays
        "....h.....", ".h..#..h..", "..h###h...", "..h#o#h...", "h####o###h", "..h#o#h...", "..h###h...", ".h..#..h..", "....h.....", ".........."],
    "gunwarden": [  # a bulb behind a brass cross frame
        "hhhhhhhhhh", "h...hh...h", "h.h####h.h", "h.h#oo#h.h", "hhh#oo#hhh", "hhh#oo#hhh", "h.h#oo#h.h", "h.h####h.h", "h...hh...h", "hhhhhhhhhh"],
    "arcanum": [  # a rune: a bar, a bent stroke and a dot
        "...hh.....", "..h##h....", "..h#oh....", "..h#o#hh..", "..h#o###h.", "..h#o#oh..", "..h#o#h...", "..h#oh....", "..h##h....", "...hh....."],
    "nightblade": [  # a vertical slit pupil in an almond eye
        "..........", "...hhhh...", ".hh####hh.", "h###oo###h", "h###oo###h", "h###oo###h", ".hh####hh.", "...hhhh...", "..........", ".........."],
}

# glass colour (the pane), halo, light, core
PAL = {
    "vesper": ("#8e1c34", "#d6425c", "#ff8a98", "#fff0ee"),
    "strigoi": ("#4a7a2a", "#86bb48", "#c4f080", "#f4ffe0"),
    "lilin": ("#5c3a9a", "#9a6ae0", "#d0a8ff", "#f6eaff"),
    "draugr": ("#8a3a14", "#d8641c", "#ffa24a", "#ffe8b0"),
    "frost": ("#2a6a9a", "#5ab4e6", "#b4e6ff", "#ffffff"),
    "moonhowl": ("#6a7498", "#aab6dc", "#e6ecff", "#ffffff"),
    "bloodmaw": ("#8a3018", "#e0601e", "#ffa040", "#fff0c0"),
    "thornhide": ("#2c6a28", "#5ab43c", "#aaf070", "#f0ffd8"),
    "dawn": ("#b88a22", "#eac04a", "#fff0a0", "#ffffff"),
    "gunwarden": ("#6a4a1c", "#c89430", "#ffd070", "#fff8e0"),
    "arcanum": ("#1a6670", "#30b8b8", "#8af0e8", "#f0ffff"),
    "nightblade": ("#34348a", "#6a6ae0", "#aab0ff", "#f0f0ff"),
}


def lantern(f):
    shape = SHAPES[f]
    glass, halo, light, core = (hexrgb(c) for c in PAL[f])
    img = np.zeros((S, S, 3))
    emit = []
    # the pane: the glass colour with a darker top band and bottom rail (as the old panes had) and a lit left edge
    for y in range(S):
        for x in range(S):
            c = glass.copy()
            if y == 0:
                c = glass * 0.72
            elif y == S - 1:
                c = glass * 0.82
            elif x == 0:
                c = ramp(glass, [1], 0.08)[0]
            elif x == S - 1:
                c = glass * 0.9
            img[y, x] = c
    for ry, row in enumerate(shape):
        for rx, ch in enumerate(row):
            y, x = ry + 3, rx + 3
            if ch == "h":
                img[y, x] = halo
                emit.append((x, y, halo, 150))
            elif ch == "#":
                img[y, x] = light
                emit.append((x, y, light, 210))
            elif ch == "o":
                img[y, x] = core
                emit.append((x, y, core, 254))
    return to_u8(img), emit


for _f in SHAPES:
    SPECS[f"{_f}_lantern_glass"] = (lambda f=_f: lantern(f))
