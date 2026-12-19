"""Faction masonry (texture round three, 19/12/2026): the 13 `*_bricks` and 13 `*_court_ashlar` faces redrawn from the sampler.

Round two only added a one-step variation over the old flat art; the accents (a gold bar, a rune, a stud) kept a lattice of one mark per
16 pixels and the mortar was far darker than the bricks.  Here every face is built the way the stone bricks of round two are (`tex_stone.bricks`:
course and joint layout, a tone per brick, lit top and left, shaded bottom and right, chipped corners, a sampled body), then gets:

    * a mortar that sits 34 luminance under the body at most (vanilla stone bricks: 37; the old art: 50 to 90) and never below 0.58 of it;
    * its OWN layout (courses and joints differ per faction: slabs, fieldstone, tiles, long bars), so no wall is another colour of the same wall;
    * one small accent drawn by hand per face, built from the faction's idea (a gold inlay, a rune, a frost rim, moss, a vine, a stain),
      set on one brick only, with a few pixels of a second tone in the neighbouring bricks so it reads as weathering, not as a sticker.

Ashlar is the same machinery with large blocks, a thinner mortar and a hand-placed hairline crack or two.  Seeds are stored in
`tools/tex_masonry_seeds.json` (chosen by `--search` from the cluster size / soft steps band of tex_stone.best_seed).

    python tools/tex_masonry.py --search [names]     choose and store seeds
    python tools/tex_masonry.py --list
"""
import json
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P
import tex_stone as S

SEEDS_FILE = Path(__file__).with_name("tex_masonry_seeds.json")
SEEDS = json.loads(SEEDS_FILE.read_text()) if SEEDS_FILE.exists() else {}
hexrgb = P.hexrgb


def lums(b, mortar=34):
    d = min(mortar, .42 * b)
    return [int(b - d), int(b - .62 * d), int(b - .28 * d), int(b), int(b + min(10, .13 * b)), int(b + min(22, .26 * b))]


def geometry(heights, widths):
    """Bricks (x0, y0, w, h) of a layout; h includes the bed row, w includes the left joint column."""
    out, y0 = [], 0
    for h, ws in zip(heights, widths):
        x0 = 0
        for w in ws:
            out.append((x0, y0, w, h))
            x0 += w
        y0 += h
    return out


def centre(b):
    x0, y0, w, h = b
    return x0 + 1 + (w - 1) // 2, y0 + (h - 1) // 2


def stamp(rgb, bi, geo, rows, colours, dx=0, dy=0):
    """Draw a small pattern centred in brick `bi`; '.' keeps the body, any other char is looked up in `colours` (hex)."""
    cx, cy = centre(geo[bi])
    h, w = len(rows), max(len(r) for r in rows)
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch != "." and ch in colours:
                rgb[(cy - h // 2 + j + dy) % 16, (cx - w // 2 + i + dx) % 16] = hexrgb(colours[ch])


def px(rgb, pts, colour):
    for x, y in pts:
        rgb[y % 16, x % 16] = hexrgb(colour)


def tint(rgb, pts, colour, a):
    """Blend toward a colour (weathering stains: a stone next to the accent takes a little of it)."""
    c = np.array(hexrgb(colour), float)
    for x, y in pts:
        rgb[y % 16, x % 16] = np.clip(np.rint(rgb[y % 16, x % 16] * (1 - a) + c * a), 0, 255)


# name: (body luminance, keys, heights, widths, accent(rgb, geo))
FAC = {}
ASH = {}


def acc_dawn(rgb, g):
    stamp(rgb, 3, g, ["gGGg", ".dd."], dict(g="#e8b93a", G="#f6d56a", d="#a87b1c"))
    tint(rgb, [(2, 2), (3, 2), (12, 12), (13, 12)], "#c9a24a", .25)


def acc_bjorn(rgb, g):
    stamp(rgb, 5, g, [".b.", "bbb", ".b."], dict(b="#4f8fd8"))  # a rune cross
    px(rgb, [(10, 13), (11, 13), (11, 12)], "#4fa890")  # patina
    tint(rgb, [(6, 2), (7, 2)], "#4fa890", .3)


def acc_arcanum(rgb, g):
    stamp(rgb, 2, g, [".t.", "tTt", ".t."], dict(t="#4f9f8a", T="#8ad6bf"))
    tint(rgb, [(3, 12), (4, 12), (9, 5)], "#6b9889", .35)


def acc_bloodmaw(rgb, g):
    stamp(rgb, 1, g, ["BBB", "B.B"], dict(B="#d8ceb8"))  # a bone chip set in the wall
    px(rgb, [(12, 6), (12, 7), (13, 10)], "#7a3226")  # rust runs
    tint(rgb, [(11, 6), (13, 6)], "#7a3226", .3)


def acc_frost(rgb, g):
    for bi in (0, 3, 6):
        x0, y0, w, h = g[bi]
        px(rgb, [(x0 + 2, y0), (x0 + 3, y0), (x0 + 4, y0), (x0 + 3, y0 + 1)], "#d6e6f6")
    px(rgb, [(13, 6)], "#d6e6f6")


def acc_gunwarden(rgb, g):
    stamp(rgb, 2, g, ["rr.rr", "RR.RR"], dict(r="#d98a3a", R="#8a4f1e"))  # two iron rivets
    tint(rgb, [(3, 9), (4, 9), (12, 13)], "#8a4f1e", .3)


def acc_lilin(rgb, g):
    stamp(rgb, 0, g, [".A.", "AaA", ".A."], dict(A="#b05fd8", a="#e6b8ff"))  # an amethyst glint
    px(rgb, [(12, 12), (12, 13)], "#9a52c0")


def acc_moonhowl(rgb, g):
    stamp(rgb, 2, g, [".w.", "wWw", ".w."], dict(w="#9fb4e6", W="#e8f0ff"))  # a star
    tint(rgb, [(12, 5), (13, 5)], "#9fb4e6", .25)


def acc_nightblade(rgb, g):
    stamp(rgb, 1, g, ["RRr"], dict(R="#c8323c", r="#7a1a24"))  # a slit of red
    px(rgb, [(11, 8)], "#7a1a24")


def acc_strigoi(rgb, g):
    for bi, n in ((0, 3), (3, 4), (6, 2)):
        x0, y0, w, h = g[bi]
        for k in range(n):
            px(rgb, [(x0 + 2 + k, y0)], "#6c8a4a" if k % 2 == 0 else "#4e6a38")
        px(rgb, [(x0 + 3, y0 + 1)], "#4e6a38")
    px(rgb, [(14, 9)], "#4e6a38")


def acc_thornhide(rgb, g):
    px(rgb, [(3, 5), (4, 6), (5, 6), (6, 7), (7, 7)], "#4e8a3a")
    px(rgb, [(4, 5), (6, 6), (5, 7)], "#8ac45a")
    px(rgb, [(8, 8)], "#b8d878")
    tint(rgb, [(11, 3), (12, 3), (11, 4)], "#4e8a3a", .35)


def acc_vesper(rgb, g):
    stamp(rgb, 1, g, ["r.r"], dict(r="#c8324a"))  # two studs
    stamp(rgb, 5, g, ["r.r"], dict(r="#c8324a"), dx=2)
    px(rgb, [(12, 12), (13, 12)], "#8a2434")


def acc_draugr(rgb, g):
    px(rgb, [(5, 3), (5, 4), (6, 4), (6, 5)], "#7a2a2a")
    px(rgb, [(11, 11), (11, 12)], "#5a1e22")
    tint(rgb, [(4, 3), (7, 5), (12, 11)], "#7a2a2a", .25)


def add(name, body, keys, h, w, acc, **kw):
    FAC[name] = (body, keys, h, w, acc, kw)


def add_ash(name, body, keys, h, w, cracks=(), **kw):
    ASH[name] = (body, keys, h, w, cracks, kw)


add("dawn", 204, ("#8a7a60", "#d4ccb8", "#f8f0da"), [5, 5, 6], [[10, 6], [6, 10], [8, 8]], acc_dawn)
add("bjorn", 110, ("#3a4048", "#6c717a", "#a8afb9"), [5, 4, 4, 3], [[7, 9], [5, 6, 5], [9, 7], [4, 12]], acc_bjorn)
add("arcanum", 204, ("#9a9070", "#d7cbac", "#fdf2d2"), [4, 4, 4, 4], [[6, 5, 5], [5, 5, 6], [6, 5, 5], [5, 6, 5]], acc_arcanum)
add("bloodmaw", 96, ("#2f221f", "#6f5e52", "#a08a78"), [4, 4, 4, 4], [[4, 8, 4], [8, 4, 4], [4, 4, 8], [8, 8]], acc_bloodmaw)
add("frost", 92, ("#1f2638", "#4a5b75", "#9fb4d0"), [6, 5, 5], [[8, 8], [5, 6, 5], [10, 6]], acc_frost)
add("gunwarden", 102, ("#2c211d", "#6e6259", "#a89a8c"), [4, 4, 4, 4], [[8, 8], [4, 8, 4], [8, 8], [4, 8, 4]], acc_gunwarden)
add("lilin", 86, ("#1e1530", "#4f4668", "#8a7fb0"), [5, 5, 6], [[5, 6, 5], [8, 8], [4, 8, 4]], acc_lilin)
add("moonhowl", 92, ("#202238", "#565a78", "#9aa0c8"), [4, 4, 4, 4], [[6, 10], [8, 8], [10, 6], [8, 8]], acc_moonhowl)
add("nightblade", 74, ("#101018", "#35343d", "#6a6878"), [4, 4, 4, 4], [[10, 6], [4, 12], [12, 4], [6, 10]], acc_nightblade)
add("strigoi", 78, ("#1e1c1e", "#4e4c47", "#8a8878"), [4, 4, 4, 4], [[4, 8, 4], [8, 8], [4, 8, 4], [8, 8]], acc_strigoi)
add("thornhide", 96, ("#2c211b", "#6b5847", "#a8927a"), [6, 5, 5], [[7, 9], [9, 7], [6, 10]], acc_thornhide)
add("vesper", 100, ("#2e2428", "#6a5f61", "#a89498"), [4, 4, 4, 4], [[8, 8], [4, 8, 4], [8, 8], [4, 8, 4]], acc_vesper)
add("draugr", 86, ("#17161c", "#4b4950", "#8a8896"), [5, 5, 6], [[6, 10], [10, 6], [8, 8]], acc_draugr)

CR = S.trace
add_ash("dawn", 206, FAC["dawn"][1], [8, 8], [[11, 5], [5, 11]], [CR(3, 2, "dlrd")])
add_ash("bjorn", 112, FAC["bjorn"][1], [6, 5, 5], [[8, 8], [5, 6, 5], [10, 6]], [CR(11, 1, "dldd"), CR(3, 12, "Rr")])
add_ash("arcanum", 204, FAC["arcanum"][1], [5, 6, 5], [[16], [8, 8], [16]], [CR(5, 6, "ddrd")])
add_ash("bloodmaw", 98, FAC["bloodmaw"][1], [8, 8], [[6, 10], [10, 6]], [CR(9, 2, "dldr")])
add_ash("frost", 94, FAC["frost"][1], [4, 6, 6], [[8, 8], [6, 10], [10, 6]], [CR(12, 5, "dl")])
add_ash("gunwarden", 104, FAC["gunwarden"][1], [8, 8], [[8, 8], [4, 8, 4]], [CR(4, 3, "drd")])
add_ash("lilin", 82, FAC["lilin"][1], [5, 5, 6], [[6, 10], [10, 6], [8, 8]], [CR(12, 6, "dldl")])
add_ash("moonhowl", 94, FAC["moonhowl"][1], [10, 6], [[8, 8], [5, 6, 5]], [CR(3, 1, "drdd")])
add_ash("nightblade", 76, FAC["nightblade"][1], [6, 5, 5], [[10, 6], [6, 10], [8, 8]], [CR(2, 7, "dRd")])
add_ash("strigoi", 80, FAC["strigoi"][1], [8, 8], [[5, 11], [11, 5]], [CR(8, 9, "ddld")])
add_ash("thornhide", 98, FAC["thornhide"][1], [5, 5, 6], [[7, 9], [9, 7], [8, 8]], [CR(5, 0, "ddr")])
add_ash("vesper", 102, FAC["vesper"][1], [6, 5, 5], [[12, 4], [8, 8], [6, 10]], [CR(13, 7, "dl")])
add_ash("draugr", 82, FAC["draugr"][1], [8, 8], [[9, 7], [7, 9]], [CR(2, 10, "drd"), CR(11, 3, "dl")])


def levels(layout, seed, ash=False):
    body, keys, h, w = layout[:4]
    pl = S.pal(lums(body, 26 if ash else 34), *keys, sat=.95)
    mk = lambda sd: S.bricks(6, sd, h, w, base=3.3, lit=1.1 if not ash else 1.3, jitter=.8, temp=1.15, chips=1 if ash else 2)
    return pl, mk


def seed_of(key):
    return SEEDS.get(key, 1)


def make(key, ash=False):
    layout = (ASH if ash else FAC)[key]
    pl, mk = levels(layout, seed_of(f"{key}_{'ash' if ash else 'br'}"), ash)
    k = mk(seed_of(f"{key}_{'ash' if ash else 'br'}"))
    rgb = P.colour(k, pl)
    geo = geometry(layout[2], layout[3])
    if ash:
        for tr in layout[4]:
            for (x, y) in tr:
                if k[y, x] > 1:
                    rgb[y, x] = pl[1]
    else:
        layout[4](rgb, geo)
    return rgb


def search(names=None, count=14):
    out = dict(SEEDS)
    for ash in (False, True):
        for key, layout in (ASH if ash else FAC).items():
            sk = f"{key}_{'ash' if ash else 'br'}"
            if names and f"{key}_bricks" not in names and f"{key}_court_ashlar" not in names:
                continue
            pl, mk = levels(layout, 1, ash)
            b0 = zlib.crc32(sk.encode()) % 900
            s, sd, _ = S.best_seed(mk, range(b0, b0 + count), pl)
            out[sk] = sd
            print(f"{sk:18s} seed {sd} score {s:.2f}")
    SEEDS_FILE.write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


NAMES = [f"{k}_bricks" for k in FAC] + [f"{k}_court_ashlar" for k in ASH]
SPECS = {f"{k}_bricks": (lambda k=k: make(k)) for k in FAC}
SPECS.update({f"{k}_court_ashlar": (lambda k=k: make(k, True)) for k in ASH})

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--search":
        search(set(a[1:]) or None)
    elif a and a[0] == "--list":
        print("\n".join(NAMES))
