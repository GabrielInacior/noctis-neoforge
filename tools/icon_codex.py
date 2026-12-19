"""The three codices drawn as three different books (round five, 19/12/2026).

The old icons were vanilla's `knowledge_book` silhouette in three colours (same slanted shape, an emblem on the cover).  Now each has its own shape:
Codex Aurorae is an open book with a sun rising over the gutter, Codex Lupinus a closed tome with a fur trim, icicle fringe and a fang clasp, Codex
Vesper a tall slanted tome chained shut with a gem.  Drawn with icon_lib (lit upper left, selective outline).

    python tools/icon_codex.py [--out DIR]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from icon_lib import Canvas

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"


def dawn():
    c = Canvas()
    gold, edge = ["f2cf6a", "d8a43a", "a8741e"], "7a4e12"
    c.poly([(1, 7), (7, 9), (7, 13), (1, 11)], ["fbf2d2", "f0e2b4", "dccb96"])  # left page
    c.poly([(8, 9), (14, 7), (14, 11), (8, 13)], ["f6ebc6", "e8d8a8", "d2c08a"])  # right page
    c.line((1, 12), (7, 14), "c9962e")
    c.line((8, 14), (14, 12), "a8741e")
    c.line((1, 13), (7, 15), "8a5a16")
    c.line((8, 15), (14, 13), "7a4e12")
    c.line((7, 9), (7, 14), edge)
    for (x0, y0, x1, y1) in ((2, 8, 6, 9), (2, 10, 6, 11), (9, 9, 13, 8), (9, 11, 13, 10)):  # ink lines on the pages
        c.line((x0, y0), (x1, y1), "b09860")
    for (x, y) in ((8, 4), (8, 5), (7, 4), (9, 4), (7, 5), (9, 5), (8, 6)):  # the sun's disc
        c.px(x, y, "fff2a0" if y == 4 else "ffd95a")
    c.px(8, 3, "ffe27a")
    for (x, y) in ((8, 1), (5, 2), (11, 2), (4, 5), (12, 5), (6, 7), (10, 7), (5, 3), (11, 3)):  # the rays
        c.px(x, y, "e8b83c")
    return c.finish(0.4)


def frost():
    c = Canvas()
    c.poly([(4, 1), (13, 1), (13, 13), (4, 13)], ["a8cdea", "7ea8d2", "5580ae"])  # cover
    c.rect(4, 13, 13, 13, "e8e0c8")  # the page edge under the cover
    c.line((5, 14), (13, 14), "bdb49a")
    for y in range(1, 14):  # a rim of darker blue inside the cover's edge
        c.px(12, y, "4a72a0")
    for x in range(5, 13):
        c.px(x, 2, "c6e0f4")
    for (x0, x1, y) in ((1, 4, 2), (0, 4, 3), (1, 4, 4), (0, 4, 5), (1, 4, 6), (0, 4, 7), (1, 4, 8), (0, 4, 9), (1, 4, 10), (0, 4, 11), (1, 4, 12), (1, 4, 13)):  # fur spine
        for x in range(x0, x1 + 1):
            c.px(x, y, "ffffff" if (x + y) % 3 else "e4f0fa")
    for (x, y) in ((2, 1), (1, 14), (3, 14), (2, 15)):
        c.px(x, y, "f2f8ff")
    for (x, y) in ((8, 5), (7, 6), (8, 6), (9, 6), (8, 7), (6, 5), (10, 5), (6, 7), (10, 7)):  # the snowflake
        c.px(x, y, "f4fbff" if (x, y) in ((8, 5), (7, 6), (8, 6), (9, 6), (8, 7)) else "c4e0f6")
    c.poly([(11, 8), (13, 8), (12, 12)], ["ffffff", "e8e4d6"])  # the fang clasp points down over the edge
    c.px(12, 13, "d8d2bf")
    for (x, y) in ((6, 15), (9, 15), (12, 15)):  # icicles
        c.px(x, y, "9cc8ec")
    return c.finish(0.4)


def vesper():
    c = Canvas()
    c.poly([(2, 3), (4, 2), (4, 14), (2, 13)], ["7a1830", "5a1024"])  # spine
    c.poly([(4, 2), (12, 4), (12, 14), (4, 14)], ["c23458", "a02444", "7a1830"])  # cover
    c.line((5, 3), (11, 5), "e6c060")  # gold rule along the top edge
    c.line((5, 13), (11, 13), "b8902c")
    c.line((11, 5), (11, 13), "c8a040")
    for (x, y) in ((5, 4), (11, 6), (5, 12), (11, 12)):  # gold corner caps
        c.px(x, y, "ffe08a")
    for (x, y) in ((7, 6), (8, 6), (9, 6)):  # a gilt crescent over the gem
        c.px(x, y, "e6c060")
    c.px(8, 8, "ff6a7a")  # the gem and its glint
    c.px(8, 9, "d02848")
    c.px(7, 8, "ff9aa4")
    c.px(9, 9, "9a1830")
    c.line((12, 6), (14, 8), "aab0ba")  # the chain: three loops across the cover's edge
    c.line((14, 8), (13, 11), "7a808a")
    c.line((13, 11), (14, 14), "aab0ba")
    c.px(14, 15, "6a707a")
    c.px(4, 15, "5a1024")
    return c.finish(0.4)


MAKERS = {"codex_dawn": dawn, "codex_frost": frost, "codex_vesper": vesper}


def main():
    a = sys.argv[1:]
    out = ITEM
    if "--out" in a:
        out = Path(a[a.index("--out") + 1])
        out.mkdir(parents=True, exist_ok=True)
    for n, f in MAKERS.items():
        f().save(out / f"{n}.png")
        print("wrote", n)


if __name__ == "__main__":
    main()
