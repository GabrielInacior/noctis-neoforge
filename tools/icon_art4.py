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
# A diagonal barrel to the upper right with a grip that drops straight down and kicks back at the butt (a diagonal grip read as a sword hilt, a
# level gun was a 90 pixel block: the comparative measured guns at 4.9 over vanilla's area band).  One pixel wide outline, 55 to 70 pixels.

WOOD3 = ("c08a50", "8a5a30", "4e3018")


def grip(c, x, y, cols=WOOD3, cap="e0a830", rows=4):
    for i in range(rows):
        xx = x if i < 2 else x - 1
        c.px(xx, y + i, cols[0])
        c.px(xx + 1, y + i, cols[1])
    c.px(x - 1, y + rows, cap)
    c.px(x, y + rows, "8a5a14")


@icon("guns", "flintlock_pistol")
def flintlock_pistol():
    c = Canvas()
    c.band((4, 9), (13, 0), ["e4ecf6", "8896ae"])
    c.px(8, 5, "ffe27c")
    c.px(7, 6, "d8a030")
    c.px(11, 2, "ffe27c")
    c.px(12, 3, "d8a030")
    c.px(3, 8, "d8a030")  # lock plate
    c.px(3, 7, "6a7890")  # the cock, bent over the pan, and its flint
    c.px(4, 7, "6a7890")
    c.px(4, 6, "f4f0e0")
    grip(c, 4, 10)
    c.px(6, 11, "6a7890")  # trigger guard
    return c.finish()


@icon("guns", "silver_flintlock")
def silver_flintlock():
    c = Canvas()
    c.band((3, 9), (12, 0), ["ffffff", "c8d4e8", "8a98b4"])
    c.band((6, 6), (9, 3), [None, None, "e0a830"])
    c.px(2, 8, "e0a830")
    c.px(2, 7, "8a98b4")
    c.px(3, 7, "8a98b4")
    c.px(3, 6, "f4f0e0")
    grip(c, 3, 10, cols=("dfe6f2", "a0acc4", "66748e"), cap="6aa8ff")
    c.px(5, 11, "8a98b4")
    c.px(6, 11, "8a98b4")
    return c.finish()


@icon("guns", "ember_pistol")
def ember_pistol():
    c = Canvas()
    c.band((6, 8), (10, 4), ["a4b2c6", "6a7890"])
    c.rect(4, 8, 6, 9, "c8401c")
    c.px(5, 8, "ffb040")
    for (x, y, col) in ((10, 3, "ffd070"), (11, 2, "ff9a30"), (12, 1, "ff6a18"), (12, 3, "ffb040"), (13, 2, "e04810"), (11, 4, "ff8820"), (13, 1, "ffe090")):
        c.px(x, y, col)
    grip(c, 4, 10)
    return c.finish()


@icon("guns", "pepperbox_revolver")
def pepperbox_revolver():
    c = Canvas()
    c.band((4, 9), (11, 2), ["c4d0e4", "8896b0", "586480"])
    c.px(7, 6, "d8a030")
    c.px(8, 5, "d8a030")
    for (x, y) in ((12, 2), (12, 3), (13, 2)):
        c.px(x, y, "2a3244")
    c.px(11, 1, "e4ecf6")
    c.px(12, 1, "c4d0e4")
    c.px(3, 9, "d8a030")
    grip(c, 4, 11, rows=3)
    return c.finish()


@icon("guns", "blunderbuss")
def blunderbuss():
    c = Canvas()
    c.band((3, 10), (6, 7), ["dfe6f2", "8896ae"])
    c.band((6, 7), (9, 4), ["dfe6f2", "a4b2c6", "6a7890"])
    c.band((9, 4), (11, 2), ["ffffff", "c8d4e8", "a0acc4", "6a7890"])
    c.band((11, 2), (12, 1), ["ffe27c", "d8a030", "d8a030", "8a5a14", "8a5a14"])
    c.px(12, 3, "2a3244")
    c.px(13, 2, "2a3244")
    c.px(2, 10, "d8a030")
    grip(c, 3, 11, cols=("c08a50", "8a5a30", "4e3018"), rows=3)
    return c.finish()


@icon("guns", "double_barrel")
def double_barrel():
    c = Canvas()
    c.band((3, 9), (12, 0), ["e4ecf6", "8896ae"])
    c.band((5, 9), (13, 1), ["c0ccde", "6a7890"])
    c.px(12, 0, "3a4458")
    c.px(13, 1, "3a4458")
    c.px(4, 10, "d8a030")
    c.px(5, 10, "d8a030")
    for (x, y) in ((3, 10), (2, 11), (1, 12), (0, 13)):  # a long straight stock
        c.px(x, y, "c08a50")
        c.px(x + 1, y, "8a5a30")
    c.px(0, 14, "8a5a30")
    return c.finish()


@icon("guns", "eclipse_handcannon")
def eclipse_handcannon():
    c = Canvas()
    c.band((4, 9), (11, 2), ["d4b8ff", "8a5ae0", "4a2c80", "2a1850"])
    c.crescent((8.5, 6.5), 2.4, (9.5, 5.5), 1.9, ["ffe27c", "d8a030"])
    for (x, y, col) in ((12, 1, "ff6a18"), (12, 2, "ffb040"), (13, 1, "ffe090"), (13, 3, "ff9a30")):
        c.px(x, y, col)
    c.px(3, 9, "d8a030")
    grip(c, 4, 11, cols=("6a4a9a", "3a2058", "24143c"), cap="ffe27c", rows=3)
    return c.finish()


@icon("guns", "dragonmouth")
def dragonmouth():
    c = Canvas()
    c.band((4, 9), (9, 4), ["dfe6f2", "8896ae"])
    c.band((9, 3), (12, 0), ["f08a3c", "c42c30", "8a1c28"])
    c.band((10, 5), (13, 2), ["8a1c28", "c42c30", "f08a3c"])
    for (x, y) in ((10, 2), (11, 1), (13, 4), (14, 3)):
        c.px(x, y, "f4f0e0")
    c.px(11, 3, "ffe090")
    c.px(12, 2, "ffb040")
    c.px(3, 9, "d8a030")
    grip(c, 4, 10)
    return c.finish()


# ---------------------------------------------------------------------------------------------------------------------- rings
# Nine rings that were one icon in nine colours.  A band is an ellipse ring shaded along the diagonal (lit upper left, shadow lower right, a dark inner
# wall); what sits on top (the head) is drawn by hand and differs in shape, size and material.


def band(c, tones, cx=8, cy=10.5, rx=5.4, ry=4.7, th=.3, inner="none"):
    n = len(tones)
    for y in range(16):
        for x in range(16):
            d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if (1 - th) ** 2 <= d <= 1.0:
                t = ((x - cx) / rx + (y - cy) / ry) / 2.0  # -1 upper left, +1 lower right
                k = min(n - 1, max(0, int((t + 1) / 2 * n)))
                c.px(x, y, tones[k])
            elif d < (1 - th) ** 2 and d > (1 - th - .32) ** 2 and inner != "none" and x >= cx - 1 and y <= cy + 1 and (x - cx) + (y - cy) < 2:
                c.px(x, y, inner if inner != "auto" else tones[-1])  # the inner wall in shadow, upper right


GOLD4 = ["fff0a0", "ffd24a", "e0a030", "9a6a18"]
SILVER4 = ["ffffff", "d4dcea", "98a6bc", "5c6a82"]
IRON4 = ["8a92a6", "5e667a", "3e4458", "262a3a"]


@icon("rings", "garnet_signet")
def garnet_signet():
    c = Canvas()
    band(c, GOLD4)
    c.poly([(5, 2), (11, 2), (12, 6), (4, 6)], ["ff9aa8", "d8304c", "9a1430", "6a0c20"], rim="ffc4cc")  # a square cut garnet in a bezel
    c.rect(4, 1, 11, 1, "ffd24a")
    c.px(4, 6, "e0a030")
    c.px(11, 6, "9a6a18")
    c.px(6, 3, "ffffff")
    return c.finish()


@icon("rings", "iolite_ring")
def iolite_ring():
    c = Canvas()
    band(c, SILVER4, th=.26)
    c.crescent((8, 5), 3.0, (8, 9), 0, ["e4c8ff", "a868f0", "6a34b8", "3e1a78"])  # a round violet stone on prongs
    for x in (4, 12):
        c.px(x, 6, "d4dcea")
        c.px(x, 5, "98a6bc")
    c.px(7, 4, "ffffff")
    return c.finish()


@icon("rings", "kings_signet")
def kings_signet():
    c = Canvas()
    band(c, GOLD4, th=.36, rx=5.6)
    c.rect(4, 2, 11, 6, "e0a030")  # a flat seal plate with a crown cut into it
    c.rect(4, 2, 11, 2, "ffe27c")
    c.rect(4, 6, 11, 6, "9a6a18")
    for (x, y) in ((5, 5), (6, 4), (7, 5), (8, 3), (9, 5), (10, 4), (11, 5)):
        pass
    for (x, y) in ((5, 5), (6, 5), (7, 5), (8, 5), (9, 5), (10, 5), (5, 4), (7, 4), (8, 4), (10, 4), (7, 3), (8, 3), (6, 4), (9, 4)):
        c.px(x, y, "5a1a22")
    for (x, y) in ((5, 3), (8, 2)):
        c.px(x, y, "c4303c")
    return c.finish()


@icon("rings", "sanguine_signet")
def sanguine_signet():
    c = Canvas()
    band(c, IRON4)
    c.poly([(8, 1), (11, 5), (8, 7), (5, 5)], ["ff9a9a", "d4263c", "8a1020", "560a14"], rim="ffc0c0")  # a blood drop
    c.px(7, 4, "ffffff")
    c.px(8, 8, "d4263c")  # a drip down the band
    return c.finish()


@icon("rings", "silver_seal_ring")
def silver_seal_ring():
    c = Canvas()
    band(c, SILVER4, th=.3)
    c.poly([(4, 2), (12, 2), (13, 5), (11, 7), (5, 7), (3, 5)], ["f4f8ff", "c4cede", "8a98b0", "5c6a82"], rim="ffffff")  # an oval seal
    for (x, y) in ((8, 3), (8, 4), (8, 5), (7, 4), (9, 4)):
        c.px(x, y, "56627a")  # a cross
    return c.finish()


@icon("rings", "howlers_band")
def howlers_band():
    c = Canvas()
    band(c, IRON4, th=.34, rx=5.6)
    for (x, y, col) in ((4, 5, "8a92a6"), (4, 4, "8a92a6"), (5, 3, "5e667a"), (5, 4, "5e667a"), (5, 5, "5e667a"), (11, 5, "3e4458"), (11, 4, "5e667a"), (10, 3, "5e667a"), (10, 4, "5e667a"), (10, 5, "3e4458")):
        c.px(x, y, col)  # two ears
    c.px(5, 2, "8a92a6")
    c.px(10, 2, "5e667a")
    c.px(8, 6, "ffe27c")  # one amber eye between them
    return c.finish()


@icon("rings", "cinder_opal_band")
def cinder_opal_band():
    c = Canvas()
    band(c, ["8a7a74", "5a4a46", "3a2c2a", "241a1a"], th=.34)
    c.poly([(5, 3), (11, 3), (12, 6), (8, 8), (4, 6)], ["ffe090", "ff9a30", "d8501c", "8a2410"], rim="fff0b0")
    for (x, y) in ((7, 4), (9, 6)):
        c.px(x, y, "3a1408")  # a crack in the stone
    c.px(6, 4, "ffffff")
    return c.finish()


@icon("rings", "vermilion_band")
def vermilion_band():
    c = Canvas()
    band(c, ["ff8a64", "d8381c", "a02010", "5a0e08"], th=.36, rx=5.4)
    c.rect(4, 3, 11, 3, "ffd24a")  # a gold edge on the top and one at the foot
    c.rect(4, 4, 11, 5, "c42c18")
    c.rect(4, 5, 11, 5, "8a1a0c")
    c.px(8, 4, "ffe27c")
    return c.finish()


@icon("rings", "veil_silver_ring")
def veil_silver_ring():
    c = Canvas()
    band(c, ["f4f8ff", "c8d4e8", "92a2bc", "56627a"], th=.22, rx=5.0, ry=4.4)
    c.poly([(8, 1), (11, 4), (8, 7), (5, 4)], ["d8fff8", "7ad8d0", "38a0a0", "1e6a78"], rim="ffffff")  # a diamond of teal glass
    c.px(7, 3, "ffffff")
    return c.finish()


@icon("rings", "nemesis_signet")
def nemesis_signet():
    c = Canvas()
    band(c, ["5a5666", "3a3646", "262230", "14101c"])
    c.rect(4, 2, 11, 6, "262230")
    c.rect(4, 2, 11, 2, "5a5666")
    for i in range(5):  # a crimson X
        c.px(5 + i * 1.2 // 1 if False else 5 + i + (1 if i > 2 else 0), 2 + i, "d4263c")
    for (x, y) in ((10, 3), (9, 4), (7, 4), (6, 3), (8, 4)):
        c.px(x, y, "d4263c")
    for (x, y) in ((6, 3), (10, 3)):
        c.px(x, y, "ff8a8a")
    return c.finish()


# ---------------------------------------------------------------------------------------------------------------------- chandeliers and altars
# The 26 block item icons were 249 pixel opaque squares (a dark backdrop with a drawing on it); vanilla's block items are silhouettes on nothing.  Three
# chandelier forms and three altar forms, dealt out over the 13 factions with the faction's own metal and flame colour.
FAC = {  # metal light, metal mid, metal dark, flame or gem
    "arcanum": ("d8d0b4", "a29a84", "6a6454", "22c3b5"), "bjorn": ("e8bc5c", "c0903f", "86652c", "2f6bb8"), "bloodmaw": ("b09a80", "88745e", "5f5142", "d0561c"),
    "dawn": ("e8e4d8", "a9a497", "7a766b", "f5c542"), "draugr": ("7a7c88", "4f5058", "37383e", "a8321e"), "frost": ("b8c8dc", "8390a2", "5c6571", "5fc6ff"),
    "gunwarden": ("a89c88", "7b7164", "564f46", "c98a3a"), "lilin": ("9a98b8", "6b6a82", "4b4a5b", "8a3ff0"), "moonhowl": ("c0c4dc", "8d8fa5", "636474", "b9c8ff"),
    "nightblade": ("a8283c", "741724", "511019", "7a6af0"), "strigoi": ("a8a48c", "787564", "545246", "8fc44a"), "thornhide": ("a88850", "786037", "544326", "6ac43a"),
    "vesper": ("a47c40", "74562c", "513c1f", "e0283c"),
}
ORDER = list(FAC)


def candle(c, x, y, flame, h=2):
    for i in range(h):
        c.px(x, y + i, "fff6dc" if i == 0 else "d8cdae")
    c.px(x, y - 1, flame)
    if h > 1:
        c.px(x, y - 2, "ffe890") if False else None


def chandelier(f, form):
    lt, md, dk, fl = FAC[f]
    c = Canvas()
    if form == 0:  # a cross bar with five candles and a drop finial
        c.line((8, 1), (8, 3), dk)
        c.rect(2, 6, 13, 6, md)
        c.rect(2, 7, 13, 7, dk)
        c.rect(2, 6, 13, 6, md)
        c.band((2, 6), (13, 6), [lt], dy=0)
        for x in (3, 5, 8, 10, 12):
            candle(c, x, 4, fl)
        c.line((8, 7), (8, 11), md)
        c.px(7, 12, lt)
        c.px(8, 12, md)
        c.px(8, 13, dk)
        c.px(9, 12, dk)
    elif form == 1:  # a ring with four candles, three chains rising to one hook
        c.line((8, 1), (8, 2), dk)
        c.line((8, 2), (3, 6), dk)
        c.line((8, 2), (12, 6), dk)
        for (x, y, col) in ((3, 7, lt), (4, 8, lt), (5, 9, md), (7, 10, md), (9, 10, dk), (11, 9, dk), (12, 8, dk), (13, 7, md)):
            c.px(x, y, col)
        c.band((4, 7), (11, 7), [md])
        for x in (4, 7, 9, 12):
            candle(c, x, 5, fl, 1)
        c.px(8, 11, lt)
        c.px(8, 12, md)
        c.px(8, 13, dk)
    else:  # two tiers: three candles over five
        c.line((8, 1), (8, 3), dk)
        c.rect(5, 5, 11, 5, lt)
        c.rect(5, 6, 11, 6, md)
        for x in (5, 8, 11):
            candle(c, x, 3, fl, 1)
        c.line((8, 7), (8, 8), md)
        c.rect(1, 9, 14, 9, lt)
        c.rect(1, 10, 14, 10, dk)
        for x in (2, 5, 8, 11, 13):
            candle(c, x, 7, fl, 1)
        c.px(8, 11, md)
        c.px(8, 12, md)
        c.px(7, 13, md)
        c.px(9, 13, dk)
    return c.finish()


def altar(f, form):
    lt, md, dk, fl = FAC[f]
    stone = ("8c8890", "5e5a62", "3e3a44")
    c = Canvas()
    if form == 0:  # a basin on a column
        c.rect(6, 8, 9, 12, stone[1])
        c.rect(6, 8, 6, 12, stone[0])
        c.rect(9, 8, 9, 12, stone[2])
        c.rect(3, 13, 12, 14, stone[1])
        c.rect(3, 13, 12, 13, stone[0])
        c.rect(3, 14, 12, 14, stone[2])
        c.poly([(2, 5), (13, 5), (11, 8), (4, 8)], [lt, md, dk])
        c.rect(4, 4, 11, 4, fl)  # the rite: a lit surface
        c.rect(5, 3, 10, 3, fl)
        c.px(7, 2, fl)
        c.px(8, 2, "ffffff")
    elif form == 1:  # a slab with a gem and two candles
        c.rect(2, 9, 13, 10, stone[0])
        c.rect(2, 10, 13, 10, stone[1])
        c.rect(3, 11, 12, 14, stone[1])
        c.rect(3, 11, 3, 14, stone[0])
        c.rect(12, 11, 12, 14, stone[2])
        c.rect(4, 14, 11, 14, stone[2])
        c.poly([(8, 4), (10, 7), (8, 9), (6, 7)], [fl, md, dk], rim="ffffff")
        candle(c, 3, 7, fl)
        candle(c, 12, 7, fl)
        c.px(2, 9, lt)
    else:  # a tripod brazier
        c.line((4, 14), (6, 9), dk)
        c.line((11, 14), (9, 9), dk)
        c.line((8, 14), (8, 9), md)
        c.rect(3, 14, 12, 14, dk)
        c.poly([(3, 6), (12, 6), (10, 9), (5, 9)], [lt, md, dk])
        for (x, y, col) in ((8, 1, "ffffff"), (7, 2, fl), (8, 2, fl), (6, 3, fl), (7, 3, "ffffff"), (8, 3, fl), (9, 3, fl), (5, 4, fl), (6, 4, fl), (7, 4, fl), (8, 4, fl), (9, 4, fl), (10, 4, fl), (6, 5, md), (9, 5, fl)):
            c.px(x, y, col)
    return c.finish()


@icon("furnishings", "hall_return_stone")
def hall_return_stone():
    c = Canvas()
    c.poly([(4, 14), (4, 4), (6, 1), (10, 1), (12, 4), (12, 14)], ["a8aab8", "787a8c", "56586a", "3a3c4c"], rim="d4d6e2")  # an upright standing stone
    c.rect(3, 14, 13, 14, "3a3c4c")
    c.rect(2, 15, 13, 15, "262838") if False else None
    for (x, y) in ((8, 4), (8, 5), (8, 6), (7, 5), (9, 5), (8, 8), (7, 9), (9, 9), (8, 10), (8, 11)):  # a gold glyph: a cross over a chevron
        c.px(x, y, "ffd24a")
    c.px(8, 5, "fff6b0")
    c.px(8, 10, "fff6b0")
    for (x, y) in ((6, 12), (10, 12)):
        c.px(x, y, "e0a030")
    return c.finish()


for _i, _f in enumerate(ORDER):
    if (Path(__file__).with_name("tex11_lights.py")).exists():
        continue   # round eleven: one hand drawn form per faction (tools/tex11_lights.py); these three shared forms are kept as history
    ICONS[f"{_f}_grand_chandelier"] = (lambda f=_f, i=_i: chandelier(f, i % 3))
    ICONS[f"{_f}_oath_altar"] = (lambda f=_f, i=_i: altar(f, (i + 1) % 3))
    FAMILIES.setdefault("furnishings", []).extend([f"{_f}_grand_chandelier", f"{_f}_oath_altar"])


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
