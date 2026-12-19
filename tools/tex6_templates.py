"""Upgrade templates, round six (19/12/2026): the four Noctis upgrade templates as smithing-template cards.

Vanilla's `netherite_upgrade_smithing_template` is a card of 11 by 13 pixels (columns 3 to 13, rows 1 to 13) with rounded corners, a lit top and left
edge, a dark right and bottom edge, a body that steps from light to dark in five tones along the diagonal, and a three tone emblem in the lower middle.
The old Noctis icons were plaques and shields with no card at all (`area- iso+ coh+ contr+` against the counterpart).  The card here is vanilla's own
shape (read from the client jar for measurement, redrawn with one palette per tier), and every tier keeps an emblem of its own: a sunburst (Ascendant),
a diamond (Exalted), a ring (Eternal) and crossed bars (Pact).  Body tones are the tier colour from the old icon.

    python tools/tex6_templates.py [--out DIR]       (run after icons_pass5.py, which draws the old plaques)
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"

def card_rows():
    """Round seven: the card is 12 by 14 like vanilla's (165 pixels against the 144 of round six), the corners cut by one cell, a lit top and left, the body
    stepping from light to shade along the diagonal, a dark right and bottom edge."""
    g = [["."] * 16 for _ in range(16)]
    for y in range(1, 15):
        for x in range(2, 14):
            corner = (y in (1, 14)) and (x in (2, 13))
            if corner:
                continue
            if y in (1, 14) or x in (2, 13):
                g[y][x] = "D"
                continue
            d = (x - 3) + (y - 2)
            g[y][x] = "C" if d <= 3 else "B" if d <= 9 else "A" if d <= 15 else "E"
    for x in range(3, 13):
        if g[2][x] != ".":
            g[2][x] = "C" if x < 9 else "B"
    for y in range(2, 14):
        g[y][3] = "C" if y < 8 else "B"
    for y in range(2, 14):
        if g[y][12] in "AE":
            g[y][12] = "E"
    for x in range(3, 13):
        if g[13][x] in "AE":
            g[13][x] = "E"
    return ["".join(r) for r in g]


CARD = "\n".join(card_rows())
# the card: A mid, B light-mid, C light, D outline, E shadow; the emblem is stamped over rows 4 to 11
EMBLEMS = {
    "ascendant": ["..g..", "g.h.g", ".hgh.", "g.h.g", "..g.."],
    "exalted": ["..h..", ".hgh.", "hgggh", ".hgh.", "..h.."],
    "eternal": [".hhh.", "hg.gh", "h...h", "hg.gh", ".hhh."],
    "pact": ["h...h", ".h.h.", "..g..", ".h.h.", "h...h"],
}
# D outline, E shadow, A mid, B light-mid, C light, f emblem shadow, h emblem mid, g emblem light
PALETTES = {
    "ascendant": dict(D="#32160a", E="#5a280e", A="#8a4418", B="#9e5520", C="#b86c2c", f="#3a1606", h="#f4b840", g="#fff0b0"),
    "exalted": dict(D="#120a2a", E="#241648", A="#3c2870", B="#4a3688", C="#6248a8", f="#1c0e40", h="#b48cf0", g="#f2e6ff"),
    "eternal": dict(D="#05060b", E="#0e121e", A="#1a2032", B="#262e46", C="#38456a", f="#4e3608", h="#f0c040", g="#fff2a8"),
    "pact": dict(D="#17171c", E="#34343c", A="#55555f", B="#6b6b76", C="#868693", f="#4a0812", h="#d42838", g="#ff8e92"),
}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def build(tier):
    pal = {k: rgb(v) for k, v in PALETTES[tier].items()}
    pal["D"] = tuple(int(round(a * .45 + b * .55)) for a, b in zip(pal["D"][:3], pal["E"][:3])) + (255,)  # round seven: the outline is the shade step, not black
    im = Image.new("RGBA", (16, 16))
    for y, row in enumerate(CARD.split("\n")):
        for x, c in enumerate(row):
            if c != ".":
                im.putpixel((x, y), pal[c])
    em = EMBLEMS[tier]
    for j, row in enumerate(em):  # 5 by 5 centred on the card body (columns 6 to 10, rows 5 to 9), a drop shadow one pixel down and right
        for i, c in enumerate(row):
            if c != ".":
                x, y = 6 + i, 5 + j
                if im.getpixel((x + 1, y + 1))[3] and im.getpixel((x + 1, y + 1)) in (pal["A"], pal["B"], pal["C"]):
                    im.putpixel((x + 1, y + 1), pal["f"])
    for j, row in enumerate(em):
        for i, c in enumerate(row):
            if c != ".":
                im.putpixel((6 + i, 5 + j), pal[c])
    return im


def main():
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else ITEM
    out.mkdir(parents=True, exist_ok=True)
    for t in PALETTES:
        build(t).save(out / f"{t}_upgrade_template.png")


if __name__ == "__main__":
    main()
