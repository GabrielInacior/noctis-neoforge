"""Final icon pass (epic 3, 16/12/2026): the four lancet items that were one stained-glass tile in four colours.

tools/lancets.py cuts frost_moon, dawn_sun, vesper_moon and vesper_chalice (16x16 item icons) from the same medallion of its mural atlas.
Each is now its own object with its own silhouette: a frost crescent with a snowflake spark, a sun disc with eight rays, a bat spread
over a crimson moon, and a chalice. Run after tools/lancets.py / tools/gems_icons.py (generate.py lists it last of the icon scripts).
"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "src/main/resources/assets/noctis/textures/item"


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def tone(pal, i):
    return hexrgb(pal[max(0, min(len(pal) - 1, i))])


def finish(cells, outline):
    """cells {(x, y): colour}; adds a one pixel outline and returns an RGBA image."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for (x, y) in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in cells and 0 <= n[0] < 16 and 0 <= n[1] < 16:
                im.putpixel(n, hexrgb(outline) + (255,))
    for (x, y), c in cells.items():
        im.putpixel((x, y), tuple(c) + (255,))
    return im


def crescent():
    pal = ["#20406e", "#3f78b4", "#7cb8e6", "#c8ecff", "#ffffff"]
    cells = {}
    for y in range(16):
        for x in range(16):
            d1 = (x - 7.2) ** 2 + (y - 7.8) ** 2
            d2 = (x - 10.2) ** 2 + (y - 6.2) ** 2
            if d1 <= 6.6 ** 2 and d2 > 5.6 ** 2:
                t = 3 - int((x + y - 4) / 5)
                cells[(x, y)] = tone(pal, t + (1 if d1 > 5.2 ** 2 and False else 0))
    # inner shade along the cut edge, a rim light on the outer edge
    for (x, y) in list(cells):
        if ((x - 10.2) ** 2 + (y - 6.2) ** 2) <= 6.9 ** 2:
            cells[(x, y)] = tone(pal, 1)
    for (x, y) in list(cells):
        if ((x - 7.2) ** 2 + (y - 7.8) ** 2) >= 5.5 ** 2 and x + y < 12:
            cells[(x, y)] = tone(pal, 4)
    return finish(cells, "#10203e")


def sun():
    pal = ["#8a3a08", "#d86a10", "#f4a020", "#ffd75a", "#fff6b0"]
    cells = {}
    for y in range(16):
        for x in range(16):
            dx, dy = x - 7.5, y - 7.5
            r2 = dx * dx + dy * dy
            if r2 <= 3.9 ** 2:
                cells[(x, y)] = tone(pal, 3 - int((dx + dy + 5) / 4.5) + (1 if r2 < 1.6 ** 2 else 0))
    for k in range(8):  # eight rays from the disc: the four straight ones 3 px long, the four diagonal ones 2 px
        dxs, dys = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))[k]
        ln = 3 if k % 2 == 0 else 2
        for i in range(ln):
            x = (8 if dxs > 0 else 7 if dxs < 0 else 7) + dxs * (4 + i) - (0 if dxs else 0)
            y = (8 if dys > 0 else 7 if dys < 0 else 7) + dys * (4 + i)
            pts = [(x, y)]
            if dxs == 0:
                pts.append((x + 1, y))
            if dys == 0:
                pts.append((x, y + 1))
            for px, py in pts:
                if 0 <= px < 16 and 0 <= py < 16:
                    cells[(px, py)] = tone(pal, 2 if k % 2 == 0 else 1)
    return finish(cells, "#4a1a04")


BAT = [
    "..............b..b..............",
]


def bat():
    pal = ["#2a0c2a", "#5a1438", "#8c1e4a", "#c0305c", "#ff5078"]
    rows = [
        "................",
        "..b..........b..",
        ".bbb...bb...bbb.",
        ".bbbb.bbbb.bbbb.",
        "bbbbbbbbbbbbbbbb",
        "bbbbbbBeBBebbbbb".replace("B", "b").replace("e", "b"),
        "bb.bbbbbbbbbb.bb",
        "b...bbbbbbbb...b",
        ".....bbbbbb.....",
        "......bbbb......",
        ".......bb.......",
        "................",
    ]
    cells = {}
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch == "b":
                t = 3 if (y <= 3 and x < 8) else (2 if y <= 5 else 1)
                if x in (7, 8) and 2 <= y <= 8:
                    t = 3
                cells[(x, y + 2)] = tone(pal, t)
    cells[(6, 7)] = tone(pal, 4)
    cells[(9, 7)] = tone(pal, 4)
    return finish(cells, "#12040f")


def chalice():
    pal = {"g": "#f0c24a", "G": "#a8741c", "r": "#c0243a", "R": "#6a0c20", "h": "#ff8a96"}
    rows = [
        "................",
        "...gGGGGGGGGg...",
        "...grrhrrrrrG...",
        "...grhrrRrrRG...",
        "....grrrrrRG....",
        "....gRrrrrRG....",
        ".....gRrrRG.....",
        "......gRRG......",
        ".......gG.......",
        ".......gG.......",
        "......gGGg......",
        ".......GG.......",
        "....gGGGGGGg....",
        "....GGGGGGGG....",
        "................",
        "................",
    ]
    cells = {(x, y): hexrgb(pal[ch]) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch != "."}
    return finish(cells, "#2a0a10")


def main(out=None):
    out = Path(out) if out else OUT
    for name, fn in (("frost_moon", crescent), ("dawn_sun", sun), ("vesper_moon", bat), ("vesper_chalice", chalice)):
        fn().save(out / f"{name}.png")
    return 4


if __name__ == "__main__":
    import sys
    print("icons", main(next((a[6:] for a in sys.argv[1:] if a.startswith("--out=")), None)))
