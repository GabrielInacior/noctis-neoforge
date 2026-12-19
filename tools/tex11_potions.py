"""Round eleven (3): seven vials and oils that were a tube, a box or a mug in a bottle colour.

Vanilla's potion, honey bottle and experience bottle are three different glass shapes with a cork, a lit rim, a meniscus and a bright highlight pixel.
These seven are drawn the same way, each with a shape of its own and one thing inside that says what it is:

    antivenom_vial       a sealed ampoule (pointed head, red wax tip, round foot) of green serum
    stormheart_decoction a round flask with a brass collar, blue brew and a lightning bolt caught in the glass
    vintage_mist         a tall shouldered bottle with a label; a curl of mist leaks from the cork
    mender_decoction     a flat pilgrim flask with a leather strap and a white cross label, rose brew
    necrophage_oil       a skull shaped bottle (cranium body, jaw foot) of glowing green oil
    garlic_flask         a round flask with a cork and a garlic bulb floating in pale oil
    moon_draught         (not redrawn: it is a square flask with a lit crescent, judged OK)

Keys in every palette: g h G pale glass, glint, glass shade; q r Q brew mid, light, dark; k K cork light, dark; the outline outside the body is the dark
neighbour times 0.5.

    python tools/tex11_potions.py [--out DIR]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D
import tex8_lib as L

GLASS = {"g": "#cfe4f0", "h": "#ffffff", "G": "#8fb0cc", "k": "#c08a4c", "K": "#7a5030"}


def liquid(base, dark=.5, light=1.5):
    r = D.ramp(base, 5, dark, light)
    return {"Q": r[1], "q": r[2], "r": r[3], "R": r[4]}


ICONS = {}


def icon(name, rows, extra):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), (name, [len(r) for r in rows])
    ICONS[name] = (rows, {**GLASS, **extra})


icon("antivenom_vial", [
    "................",
    "................",
    ".......ww.......",
    "......wWWw......",
    "......ohgo......",
    "......ohgo......",
    ".....ohgggo.....",
    ".....ohgqGo.....",
    "....ohqqqqQo....",
    "....hrqqqqQo....",
    "...ohrqqqqqQo...",
    "...ohqqqqqqQo...",
    "...ohqqqqqQQo...",
    "....oqqqqQQo....",
    ".....oQQQQo.....",
    "................"],
     {**liquid("#4fc26a"), "w": "#e04050", "W": "#a02032", "o": "#3a5a58"})

icon("stormheart_decoction", [
    "................",
    ".......kk.......",
    ".......KK.......",
    "......MLLM......",
    ".......hg.......",
    ".......hg.......",
    "......ohgo......",
    ".....ohggGo.....",
    "....ohqqrqQo....",
    "...ohqqrYYrQo...",
    "...ohqqYYqqQo...",
    "...ohqqqYYqQo...",
    "...ohqqYYYqQo...",
    "....ohqqqYqQo...",
    ".....oQQQQQo....",
    "......oooo......"],
     {**liquid("#3a7ae0"), "o": "#2a3e66", "M": "#7a5a22", "L": "#e0b848", "Y": "#fff0a0"})

icon("vintage_mist", [
    "......m..m......",
    ".....m.mm.m.....",
    ".......kk.......",
    "......KkkK......",
    ".......hg.......",
    ".......hg.......",
    ".......hg.......",
    "......ohgo......",
    ".....ohqrqo.....",
    ".....hrqqqQ.....",
    ".....hqLLLQ.....",
    ".....hqLllQ.....",
    ".....hqLLLQ.....",
    ".....hqqqqQ.....",
    ".....hqqqQQ.....",
    "......oooo......"],
     {**liquid("#9a8ae0"), "o": "#3a3858", "m": "#e8e4f8", "L": "#e8e0cc", "l": "#a89c80"})

icon("mender_decoction", [
    "................",
    ".......kk.......",
    "......KkkK......",
    "......ohgo......",
    "......ohgo......",
    ".....SSSSSS.....",
    "....ohqqqqQo....",
    "...ohqqWWqqQo...",
    "..ohrqqWWqqqQo..",
    "..ohrqWWWWqqQo..",
    "..ohqqqWWqqqQo..",
    "..ohqqqWWqqQQo..",
    "...ohqqqqqQQo...",
    "....ooQQQQoo....",
    "................",
    "................"],
     {**liquid("#e0587a"), "o": "#5a2a3a", "W": "#fff2f0", "S": "#7a4a28"})

icon("necrophage_oil", [
    "................",
    "......kkkk......",
    "......KkkK......",
    ".....ohgggo.....",
    "....oBBBBBBo....",
    "...oBbBBBBbBo...",
    "...oBBBBBBBBo...",
    "...oBDDBBDDBo...",
    "...oBDrBBrDBo...",
    "...oBBBBBBBBo...",
    "....oBBqqBBo....",
    "....oBqQqQBo....",
    ".....oqQqQo.....",
    ".....oqrqro.....",
    "......oQQo......",
    "................"],
     {**liquid("#7ad02a"), "o": "#3e4a22", "B": "#d8d4b8", "b": "#a8a488", "D": "#2a3a14"})

icon("garlic_flask", [
    "................",
    ".......kk.......",
    "......KkkK......",
    "......ohgo......",
    "......ohgo......",
    ".....ohgggo.....",
    "...ohqqqqqqQo...",
    "..ohrqqqWqqqQo..",
    "..ohqqqWwWqqQo..",
    "..ohqqWwwwWqQo..",
    "..ohqqWwwwWqQo..",
    "..ohqqqWWWqqQo..",
    "...ohqqqqqqQo...",
    "....ooQQQQoo....",
    "................",
    "................"],
     {**liquid("#e8d890"), "o": "#5a5238", "W": "#fff6e4", "w": "#d8cca4"})


def build(out):
    for n, (rows, pal) in ICONS.items():
        L.save_arr(n, L.outlined(rows, pal, .5, lit=1.5), out)
    return len(ICONS)


if __name__ == "__main__":
    out = L.out_dir(sys.argv[1:])
    print(build(out), "potion icons ->", out)
