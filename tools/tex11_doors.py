"""Round eleven (1): the eight door icons, each a real door with its own wood, window, hinges, handle and silhouette.

Vanilla's oak and iron door icons are 10 by 14: a lit frame, a window of four panes above a rail, two raised panels below, hinges that poke out of the
left edge and a handle on the right.  The old Noctis doors were flat 10 by 14 slabs with one mark.  Each one here is drawn in the tones of its placed
door block (`textures/block/<wood>_door_top.png` and `_bottom`) and carries the same feature as that block, so the icon and the world agree:

    bonewood      pale bone slats, a dark slit window, two leather lashings, a bone knob       dunecypress  sun-bleached planks, a gold sun disc, brass studs
    cinderwood    charred black planks, ember cracks and an ember latch, ragged burnt foot       frostpine    blue planks, a four-pane frosted window, icicles along the foot
    ghostwood     lavender planks, a leaded teal window, an iron band and studs                  glasswillow  glass-green planks, a leaf shaped window, a rounded head
    mournwood     violet planks, a pointed arch window of blue glass, a candle sconce            thornwood    red planks, bone thorns standing out of the stiles

    python tools/tex11_doors.py [--out DIR]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex8_lib as L
from tex11_lib import Grid

# the door is 10 wide, 14 tall, drawn at x=3, y=1.  O outline, a..e wood dark to light, M N hinge metal dark and light, the rest are per door.
DOORS = {}


def door(name, rows, pal, extra=None):
    assert len(rows) == 14 and all(len(r) == 10 for r in rows), (name, [len(r) for r in rows])
    g = Grid()
    g.put(3, 1, rows)
    if extra:
        extra(g)
    DOORS[name] = (g, pal)


METAL = {"M": "#4a4e58", "N": "#9aa0ac", "m": "#6a707c"}

# the shared frame.  Rows 1 to 6 are the head with its window, 7 the rail, 8 to 12 the raised lower panel (lit on its top and left edge, shaded on its
# bottom and right), 13 the foot.  Column 0 and 9 are the outline, 1 the lit stile, 8 the shaded stile.  Hinges poke out of the left outline (rows 3-4, 11-12).
HEAD = ["OOOOOOOOOO", "OeddddddcO"]
RAIL = "OdbbbbbbbO"
LOWER = ["OdeeeeeebO",
         "OdecccccbO",
         "OdecccccbO",
         "NdecccccbO",
         "MdeaaaaabO",
         "OOOOOOOOOO"]


def std(window):
    """window is four rows (2 to 5) of ten characters plus the sill row (6)."""
    return HEAD + window + [RAIL] + LOWER


# ------------------------------------------------------------------------------------------------------------------------------- bonewood
door("bonewood_door", std([
    "OdaaaaaacO",
    "NdakkkkbcO",
    "MdakkgkbcO",
    "OdakkkkbcO",
    "OdeeeeeecO"]), {**METAL, "O": "#463b2c", "a": "#80715a", "b": "#a09174", "c": "#c0b291", "d": "#d6c6a2", "e": "#ece0bf",
                     "k": "#2a2220", "g": "#6a5c52", "x": "#a8764a", "y": "#6a4a2c", "H": "#fff4d8", "h": "#a09174"},
     extra=lambda g: (
         # two leather lashings across the lower panel, a bone knob for a handle and a vertical slat seam
         g.rect(5, 9, 10, 9, "x"), g.rect(5, 12, 10, 12, "y"), g.px(10, 10, "H"), g.px(11, 10, "h"),
         g.line((8, 8), (8, 8), "b"), g.px(8, 10, "d"), g.px(8, 11, "d")))

# ------------------------------------------------------------------------------------------------------------------------------- cinderwood
door("cinderwood_door", std([
    "OcbbbbbbaO",
    "NcbbfbbbaO",
    "McbbfgbbaO",
    "OcbbbbfbaO",
    "OcaaaaaaaO"]), {**METAL, "O": "#1a1514", "a": "#2c2829", "b": "#3b3534", "c": "#504641", "d": "#675a52", "e": "#675a52", "f": "#c4501a",
                      "g": "#ff9a38", "H": "#ffc060", "h": "#c4501a"},
     extra=lambda g: (
         # ember cracks run down the lower panel into a glowing latch, and the foot is burnt ragged
         g.px(7, 9, "f"), g.px(7, 10, "g"), g.px(6, 11, "f"), g.px(10, 10, "f"), g.px(10, 10, "H"), g.px(11, 10, "h"),
         g.px(5, 14, "."), g.px(8, 14, "."), g.px(9, 14, "."), g.px(11, 14, "."), g.px(6, 13, "a"), g.px(10, 13, "a")))

# ------------------------------------------------------------------------------------------------------------------------------- dunecypress
door("dunecypress_door", std([
    "OdbbbbbbcO",
    "NdbbyybbcO",
    "MdbYYYYbcO",
    "OdbbYYbbcO",
    "OdeeeeeecO"]), {**METAL, "O": "#4a3a2c", "a": "#7a695b", "b": "#9f7c5e", "c": "#c0a181", "d": "#c8a886", "e": "#e6cea4",
                     "Y": "#f2c24a", "y": "#fde89a", "H": "#f2c24a", "h": "#b5842a", "M": "#8a6a2a", "N": "#e8c060"},
     extra=lambda g: (
         # a gold sun disc in the head, brass studs on the lower panel, brass handle; the head corners are cut round
         g.px(8, 4, "y"), g.px(9, 3, "Y"), g.rect(5, 10, 5, 10, "Y"), g.px(10, 10, "Y"), g.px(5, 12, "Y"), g.px(10, 12, "Y"),
         g.px(10, 10, "H"), g.px(11, 10, "h"), g.px(3, 1, "."), g.px(12, 1, "."), g.px(4, 1, "O"), g.px(11, 1, "O")))

# ------------------------------------------------------------------------------------------------------------------------------- frostpine
door("frostpine_door", std([
    "OdwwbwwbcO",
    "NdwibwibcO",
    "MdbbbbbbcO",
    "OdwwbwwbcO",
    "OdwibwibbO"]), {**METAL, "O": "#1c2c3a", "a": "#2f485d", "b": "#3e5b72", "c": "#4e7088", "d": "#567c96", "e": "#78aac8",
                     "w": "#8ec6e2", "i": "#d6f0fa", "H": "#d6f0fa", "h": "#8ec6e2", "I": "#b8e4f4"},
     extra=lambda g: (
         # four frosted panes, a frost rime on the lower rail, a handle of ice and icicles of three lengths under the foot
         g.px(10, 10, "H"), g.px(11, 10, "h"), g.px(5, 14, "w"), g.px(5, 15, "i"), g.px(8, 14, "w"), g.px(11, 14, "w"), g.px(11, 15, "i"),
         g.px(7, 14, "I")))

# ------------------------------------------------------------------------------------------------------------------------------- ghostwood
door("ghostwood_door", std([
    "OdbbbbbbcO",
    "NdbtTtTbcO",
    "MdbtTtTbcO",
    "OdbbbbbbcO",
    "OdeeeeeecO"]), {**METAL, "O": "#2c2a40", "a": "#4e4c69", "b": "#706d80", "c": "#848092", "d": "#9692a6", "e": "#b8b4c6",
                     "t": "#5f93a6", "T": "#9ccdd0", "s": "#4e4c69", "H": "#d6d2e6", "h": "#706d80"},
     extra=lambda g: (
         # an iron band across the middle of the lower panel with three studs, and a leaded window
         g.rect(4, 10, 11, 10, "M"), g.rect(4, 9, 11, 9, "m"), g.px(6, 9, "N"), g.px(9, 9, "N"), g.px(10, 11, "N"), g.px(11, 11, "h"), g.px(7, 4, "b"), g.px(7, 5, "b")))

# ------------------------------------------------------------------------------------------------------------------------------- glasswillow
door("glasswillow_door", std([
    "OdbbbbbbcO",
    "NdbbLLbbcO",
    "MdbLlLLbcO",
    "OdbbLLbbcO",
    "OdbbbLbbcO"]), {**METAL, "O": "#2e4d52", "a": "#4a7278", "b": "#658f93", "c": "#86b4b6", "d": "#92c4c6", "e": "#e2faf6",
                     "L": "#99c8be", "l": "#e2faf6", "H": "#e2faf6", "h": "#658f93"},
     extra=lambda g: (
         # rounded head (the corners cut), a leaf shaped window on a stem, a long willow leaf on the lower panel
         g.px(3, 1, "."), g.px(12, 1, "."), g.px(3, 2, "O"), g.px(12, 2, "O"), g.px(4, 1, "O"), g.px(11, 1, "O"),
         g.px(7, 9, "l"), g.px(7, 10, "L"), g.px(8, 11, "L"), g.px(6, 11, "d"), g.px(10, 10, "H"), g.px(11, 10, "h")))

# ------------------------------------------------------------------------------------------------------------------------------- mournwood
door("mournwood_door", std([
    "OdbbBBbbcO",
    "NdbBgGBbcO",
    "MdbBGgBbcO",
    "OdbBGGBbcO",
    "OdeeeeeecO"]), {**METAL, "O": "#1a1426", "a": "#2b2339", "b": "#4a3b62", "c": "#5e4d75", "d": "#705c8c", "e": "#9078ac",
                     "B": "#343a7c", "G": "#9aa0e6", "g": "#b8beee", "H": "#c8c0e0", "h": "#4a3b62", "C": "#d8d0b8", "F": "#ffd070"},
     extra=lambda g: (
         # pointed arch head, then a small candle sconce on the lower panel with a flame, as a mourner's door carries one
         g.px(3, 1, "."), g.px(4, 1, "."), g.px(11, 1, "."), g.px(12, 1, "."), g.px(3, 2, "."), g.px(12, 2, "."),
         g.px(4, 2, "O"), g.px(11, 2, "O"), g.px(5, 1, "O"), g.px(10, 1, "O"),
         g.px(7, 9, "F"), g.px(7, 10, "C"), g.px(7, 11, "C"), g.px(6, 11, "M"), g.px(8, 11, "M"), g.px(10, 10, "H"), g.px(11, 10, "h")))

# ------------------------------------------------------------------------------------------------------------------------------- thornwood
door("thornwood_door", std([
    "OdbbbbbbcO",
    "NdbbSbbbcO",
    "MdbSsbbbcO",
    "OdbbbbbbcO",
    "OdeeeeeecO"]), {**METAL, "O": "#2a1212", "a": "#442122", "b": "#692f2c", "c": "#8a403a", "d": "#a85850", "e": "#c47868",
                     "S": "#d8c8a0", "s": "#fff0c8", "H": "#e8d8b0", "h": "#8a403a"},
     extra=lambda g: (
         # bone thorns stand out of both stiles (they break the silhouette) and a large one crosses the lower panel
         g.px(2, 5, "S"), g.px(1, 5, "s"), g.px(2, 9, "S"), g.px(13, 4, "S"), g.px(14, 4, "s"), g.px(13, 8, "S"), g.px(14, 8, "s"), g.px(13, 12, "S"),
         g.px(2, 12, "s"), g.px(6, 9, "S"), g.px(7, 10, "S"), g.px(8, 11, "s"), g.px(10, 10, "H"), g.px(11, 10, "h")))


def build(out):
    for n, (g, pal) in DOORS.items():
        g.save(n, pal, out)
    return len(DOORS)


if __name__ == "__main__":
    out = L.out_dir(sys.argv[1:])
    print(build(out), "door icons ->", out)
