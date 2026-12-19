"""Gems, round six (19/12/2026): the bloodstone, redrawn in vanilla's gem technique.

The old bloodstone was a round green blob with a pale green rim (vanilla outlines gems in their darkest tone, never a light one) and soft red dabs;
next to the emerald it read as a fuzzy stone (`iso- coh+ light+ rim+`).  Now: a dark outline all round, a lit upper left (light, mid-light, mid), a shaded lower
right (dark, deep), a two pixel specular and heliotrope's red flecks in three clusters each with a lit pixel.

    python tools/tex6_gems.py [--out DIR]
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
PAL = dict(F="#0a1a12", L="#7cc08a", B="#4f9560", C="#35704a", E="#245238", I="#16382a", R="#a81e34", r="#e8506a", s="#701226", W="#d8f4dc")
GRIDS = {
    "bloodstone": """\
................
......FFFF......
....FFLLLBFF....
...FLLWLBBCCF...
..FLLWBBBBCCCF..
..FLBBBRRBCCCF..
..FBBBBRrBCCEF..
..FBBCCBBCCCEF..
..FBCCCCCCCEEF..
..FCCCCRsCEEEF..
..FCCCCsCEEEIF..
..FCCCEEEEEIIF..
...FCEEEEEIIF...
....FEEEEIIF....
.....FFFFFF.....
................""",
}


def build(name):
    im = Image.new("RGBA", (16, 16))
    for y, row in enumerate(GRIDS[name].split("\n")):
        assert len(row) == 16, (name, y, len(row))
        for x, c in enumerate(row):
            if c != ".":
                h = PAL[c]
                im.putpixel((x, y), tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    return im


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else ITEM
    out.mkdir(parents=True, exist_ok=True)
    for n in GRIDS:
        build(n).save(out / f"{n}.png")
