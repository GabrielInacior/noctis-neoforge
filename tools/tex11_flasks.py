"""Round eleven (11): mask twins among the vials, plus the star that was a bomb.

    mender_decoction   was a round flask in the shape garlic_flask got in family 3 (IoU 0.96): now a square shouldered apothecary bottle with a white cross
    vampire_oil        was a wine bottle twin of vintage_noble (IoU 0.93): now a decanter with a glass ball stopper, a gold neck band and a label
    dancing_star       was the silver_dust_bomb silhouette (IoU 1.00, a ball with a fuse): now a five pointed star with a white core and sparks

    python tools/tex11_flasks.py [--out DIR]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex8_lib as L
import tex11_potions as P

ICONS = {}


def icon(name, rows, pal):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), (name, [len(r) for r in rows])
    ICONS[name] = (rows, pal)


icon("mender_decoction", [
    "................",
    ".......kk.......",
    "......KkkK......",
    "......ohgo......",
    "....hgggggGG....",
    "....hqqqqqqQ....",
    "....hrqqWWqqQ...",
    "....hqqqWWqqQ...",
    "....hWWWWWWWQ...",
    "....hWWWWWWWQ...",
    "....hqqqWWqqQ...",
    "....hqqqWWqqQ...",
    "....hQQQQQQQQ...",
    "................",
    "................",
    "................"],
     {**P.GLASS, **P.liquid("#e0587a"), "o": "#5a2a3a", "W": "#fff2f0"})

icon("vampire_oil", [
    "................",
    ".......GG.......",
    "......GggG......",
    "......GggG......",
    ".......GG.......",
    "......hGGq......",
    "......MmmM......",
    ".....hqqqqQ.....",
    "....hrqqqqqQ....",
    "...hrqqqqqqqQ...",
    "...hrqqLLLLqQ...",
    "...hqqqLbbLqQ...",
    "...hqqqqqqqqQ...",
    "....hqqqqqqQ....",
    ".....QQQQQQ.....",
    "................"],
     {**P.GLASS, **P.liquid("#8a1426"), "G": "#bcd4e8", "g": "#e8f4ff", "M": "#e0b848", "m": "#a8801c", "L": "#e8dcc0", "b": "#3a1a1a"})

icon("dancing_star", [
    "................",
    ".......HH.......",
    "......HFFH......",
    "......HFFH......",
    ".HHHHHHFFHHHHHH.",
    "..HFFFFFFFFFFH..",
    "...HFFFWWFFFH...",
    "....HFFWWFFH....",
    "....HFFFFFFH....",
    "...HFFFHHFFFH...",
    "...HFFH..HFFH...",
    "..HFFH....HFFH..",
    "..HFH......HFH..",
    "..HH........HH..",
    "................",
    "................"],
     {"H": "#b8621c", "F": "#f2c840", "W": "#fffbe8"})


def build(out):
    for n, (rows, pal) in ICONS.items():
        L.save_arr(n, L.outlined(rows, pal, .5, lit=1.5), out)
    return len(ICONS)


if __name__ == "__main__":
    out = L.out_dir(sys.argv[1:])
    print(build(out), "flask icons ->", out)
