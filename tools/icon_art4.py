"""Item icons, round four (19/12/2026): hand-built with tools/icon_lib.py (strokes, shapes, selective outline), one family at a time.

    python tools/icon_art4.py [family ...]        writes textures/item (all families by default)
    python tools/icon_art4.py --sheet OUT.png family   before (git HEAD) / after / vanilla sheet is built by tools/icon_sheets.py, not here

Families: melee (long weapons that were overfilled: 88 px of area against vanilla's 60).  The held models are separate files (textures/item/held) and are not touched.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from icon_lib import Canvas

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"

FAMILIES = {}
ICONS = {}


def icon(family, name):
    def deco(f):
        ICONS[name] = f
        FAMILIES.setdefault(family, []).append(name)
        return f
    return deco


WOOD = ["a8763e", "6e4a24", "4a3018"]
STEEL = ["f2f6fc", "b4c0d2", "7c8aa0", "4e5a70"]
GOLD = ["ffe27c", "e0a830", "9a6a18"]


# ---------------------------------------------------------------------------------------------------------------------- melee
@icon("melee", "silver_brand")
def silver_brand():
    c = Canvas()
    c.band((5, 9), (13, 1), ["f4f8ff", "a4b4cc"])
    c.px(13, 1, "ffffff")
    c.band((6, 9), (12, 3), [None, "dce6f4"])  # the lit fuller beside the edge
    c.band((3, 8), (8, 13), ["ffe27c", "c68a22"], dx=1, dy=0)  # cross guard, perpendicular to the blade
    c.px(2, 7, "9a6a18")
    c.px(9, 13, "7a4e12")
    c.line((4, 12), (2, 14), "6e4a24")
    c.px(3, 12, "a8763e")
    c.px(1, 15, "e0a830")
    return c.finish()


@icon("melee", "twin_kukris")
def twin_kukris():
    c = Canvas()
    spine = [(5, 9), (6, 8), (6, 7), (7, 6), (8, 5), (9, 4), (10, 4), (11, 3), (12, 3)]
    # two kukris side by side, the far one (upper left) darker: lit spine, a belly that swells toward the lower right, brass guard, wooden grip
    for dx, dy, (hi, mid, lo) in ((-3, -1, ("c4d0e4", "8896b0", "586480")), (1, 1, ("f4f8ff", "b4c4da", "7c8aa0"))):
        for i, (x, y) in enumerate(spine):
            c.px(x + dx, y + dy, hi)
            if i < len(spine) - 1:
                c.px(x + 1 + dx, y + dy, mid)
            if 2 <= i <= 6:
                c.px(x + 2 + dx, y + dy, lo)
        c.px(4 + dx, 10 + dy, "e0a830")
        c.px(5 + dx, 10 + dy, "9a6a18")
        c.px(3 + dx, 11 + dy, "6e4a24")
        c.px(2 + dx, 12 + dy, "4a3018")
    return c.finish()


@icon("melee", "skullsplitter")
def skullsplitter():
    c = Canvas()
    c.band((2, 14), (10, 6), ["a8763e", "5a3a1e"])
    c.px(3, 13, "d8b060")
    c.crescent((7.5, 5.5), 5.4, (11, 9), 5.2, ["f2f6fc", "b4c0d2", "7c8aa0", "4e5a70"], rim="ffffff")
    for x, y in ((6, 5), (7, 5)):
        c.px(x, y, "2a1a28")  # the skull's eyes, cut into the bit
    c.px(6, 7, "2a1a28")
    c.line((11, 5), (13, 3), "7c8aa0")  # the back spike
    c.px(14, 2, "b4c0d2")
    c.px(11, 4, "4e5a70")
    return c.finish()


@icon("melee", "ripper_cleaver")
def ripper_cleaver():
    c = Canvas()
    c.band((1, 14), (6, 9), ["a8763e", "5a3a1e"])
    c.px(6, 10, "e0a830")
    c.px(5, 9, "e0a830")
    # a broad slab running along the diagonal, square cut tip, five teeth along the lower edge
    c.poly([(6, 8), (9, 5), (12, 2), (14, 4), (11, 11), (8, 12)], ["eef2f8", "b4c0d2", "7c8aa0", "4e5a70"], rim="ffffff")
    c.rect(10, 6, 11, 7, "2a2230")
    for x, y in ((8, 12), (10, 11), (12, 9), (13, 7)):
        c.px(x + 1, y + 1, "4e5a70")
    c.px(12, 5, "9c2030")
    c.px(11, 8, "c4303c")
    return c.finish()


@icon("melee", "grave_greatsword")
def grave_greatsword():
    c = Canvas()
    c.band((6, 9), (13, 2), ["c8c0d4", "7a728c", "4a4260"])
    c.px(14, 1, "e8e0f0")
    c.px(7, 8, "e8e0f0")
    c.band((3, 8), (8, 13), ["efe8cc", "b8ac8a"], dx=1, dy=0)  # a guard of bone
    c.px(2, 7, "efe8cc")
    c.px(9, 14, "8a7e5c")
    c.line((5, 12), (3, 14), "4a3a28")
    c.rect(1, 14, 2, 15, "efe8cc")  # skull pommel
    c.px(1, 14, "efe8cc")
    c.px(2, 15, "2a1a1a")
    return c.finish()


@icon("melee", "moonhowl_glaive")
def moonhowl_glaive():
    c = Canvas()
    c.band((1, 14), (9, 6), ["8a5a2e", "4a3018"])
    c.px(3, 12, "c8d0e4")
    c.px(5, 10, "c8d0e4")  # silver bands
    c.poly([(9, 7), (9, 4), (11, 2), (14, 1), (14, 4), (13, 7), (11, 8)], ["e4f0ff", "9cb8e0", "5a7cb0", "34508a"], rim="f4faff")
    c.px(10, 5, "ffffff")
    c.px(12, 3, "2a3a68")  # moon notch
    c.px(11, 3, "2a3a68")
    c.px(8, 8, "c8d0e4")
    return c.finish()


@icon("melee", "sunlance")
def sunlance():
    c = Canvas()
    c.band((1, 14), (9, 6), ["c8843a", "6a3e18"])
    c.px(4, 11, "ffe27c")
    c.px(7, 8, "ffe27c")
    c.band((9, 6), (10, 5), ["ffe27c", "c68a22"])  # collar
    # a long leaf shaped head of gold, widest in the middle, a lit edge and a red sun disc in the socket
    c.band((10, 5), (13, 2), ["fff4b0", "ffd24a", "e0a028"])
    c.band((11, 4), (13, 2), [None, None, "9a6a10"])
    c.px(14, 1, "ffffff")
    c.px(13, 1, "fff4b0")
    c.px(14, 2, "e8a020")
    c.px(14, 3, "9a6a10")
    c.px(11, 7, "e8601c")  # a pennant under the head
    c.px(12, 8, "c8401c")
    c.px(10, 8, "e8601c")
    return c.finish()



# ---------------------------------------------------------------------------------------------------------------------- guns
# Drawn level, muzzle to the right (a diagonal pistol read as a sword with a bent hilt).  Four of the eight guns: the other four (flintlock, silver
# flintlock, pepperbox, blunderbuss) keep their older art.  Rows whose last pixel would touch column 15 are shifted left so the outline fits.
GUN = {"l": "e4ecf6", "m": "a4b2c6", "d": "6a7890", "k": "3a4458", "g": "ffe27c", "G": "d8a030", "w": "b07a40", "W": "7e5128", "v": "4e3018",
       "o": "ffb040", "O": "f06a18", "R": "d83a3c", "r": "8a1c28", "P": "8a5ae0", "p": "d4b8ff", "q": "4a2c80", "e": "3a2058", "y": "fff0a0", "t": "f2f2e6"}


def gun(rows, y0=0):
    rows = [r[1:] + "." if r[15] != "." and r[0] == "." else r for r in rows]
    c = Canvas()
    c.grid(rows, GUN, y0)
    return c.finish()


@icon("guns", "ember_pistol")
def ember_pistol():
    return gun([
        ".........oO.....",
        "....kkkkkOokO...",
        "..kkdddddOOoOO..",
        "..dmmmmOoooOoo..",
        "..kddddkOOoOO...",
        "..kkWWwk.OO.....",
        "...wWWv.........",
        "...wWv..........",
        "..wWWv..........",
        "..GGgG..........",
    ], 4)


@icon("guns", "double_barrel")
def double_barrel():
    return gun([
        "......llllllllll",
        "......mmmmmmmmmm",
        "......kkkkkkkkkk",
        "......llllllllll",
        "....Ggmmmmmmmmmm",
        "...wwwddddddddkk",
        "..wwwWWWkk......",
        ".wwwWWWv........",
        "wwWWWvv.........",
        "wWWvv...........",
    ], 4)


@icon("guns", "eclipse_handcannon")
def eclipse_handcannon():
    return gun([
        "..........OoO...",
        "......eeeeqqqOo.",
        "....eqqqqqqPPqO.",
        "...eqPpPqggGPPqo",
        "...eqPqqgGqqGPqO",
        "...eqqqqqgGGPPq.",
        "....eeqqqqqPPq..",
        "..GgGeeqqeeee...",
        "..eqqe..qe......",
        "..eqPe..........",
        "...eee..........",
    ], 3)


@icon("guns", "dragonmouth")
def dragonmouth():
    return gun([
        "...........t.t..",
        "....kkkkkkRtRtR.",
        "...kddddddrRRRRO",
        "..kdmmmmmdRoyyyo",
        "..kddddddkRRRRRO",
        "..kkkkkkkrtRtRtR",
        "...wWdk.....t.t.",
        "...wWWv.........",
        "..wWWv..........",
        ".GgGv...........",
    ], 4)


def write(families=None, out=None):
    out = Path(out) if out else ITEM
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for fam, names in FAMILIES.items():
        if families and fam not in families:
            continue
        for name in names:
            ICONS[name]().save(out / f"{name}.png")
            n += 1
    return n


if __name__ == "__main__":
    args = sys.argv[1:]
    out = args[args.index("--out") + 1] if "--out" in args else None
    fams = [a for a in args if not a.startswith("-") and a != out]
    print(f"icon_art4: {write(fams or None, out)} icons written")
