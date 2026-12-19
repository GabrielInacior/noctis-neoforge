"""Crystal and metal blocks (texture round three, 19/12/2026).

Round two's faces were outlined drawings: contrast 44 against 16 for vanilla's amethyst and ice, span 180 against 92, soft steps 0.08 against 0.30, and the
faceted look came from near-black outlines and white highlight lines.  Vanilla's crystals and metals get their shape from tone steps between
neighbours (amethyst: five violets in soft clumps, iron block: a bevel of one lit and one shaded row, three body tones).  Here:

    crystals   facet cells (`tex_stone.cobble`, a different layout per crystal: prisms, diagonal ice shards, big violet planes, cracked rubies,
               molten lumps), each cell one tone off its neighbour, lit toward its upper left, a rim only one or two tones darker where two facets meet;
               a palette of six tones about 14 apart (span 95) from the old art's own key colours
    metals     plates by the brick sampler (a bevel of one lit and one shaded row, brushed streaks along x), rivets as one dark pixel with a lit
               neighbour, a different layout per metal; raw silver is rough lumps without mortar

The emission companions of the crystals are rewritten here from the new tones (a glossy `_s` with the old smoothness 235; the brightest 26 to 44 percent
of the pixels, per crystal, form the full-bright overlay and emit at 254; the middle tier at 190, the rest at 110; ember keeps only its overlay pixels).
Seeds in tools/tex_crystal_seeds.json.
"""
import json
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P
import tex_stone as S

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
SEEDS_FILE = Path(__file__).with_name("tex_crystal_seeds.json")
SEEDS = json.loads(SEEDS_FILE.read_text()) if SEEDS_FILE.exists() else {}

# name: (median luminance, keys, cell points, glow share, cobble kwargs)
CR = {
    "pale_crystal_block": (190, ("#51649a", "#a8bce8", "#ffffff"), [(2, 3), (2, 11), (6, 7), (6, 15), (10, 2), (10, 10), (14, 6), (14, 14)], .26, dict(light=1.0, tone_jitter=.8)),
    "rime_crystal_block": (128, ("#155072", "#308cb7", "#e0ffff"), [(1, 1), (6, 2), (11, 4), (3, 7), (8, 9), (13, 11), (2, 13), (9, 15)], .26, dict(light=1.2, tone_jitter=.7)),
    "void_crystal_block": (72, ("#260c40", "#471f73", "#c89cff"), [(3, 3), (11, 2), (7, 9), (14, 12), (2, 13)], .26, dict(light=1.3, tone_jitter=.8)),
    "vein_crystal_block": (110, ("#5b0717", "#d42a40", "#ffc8c0"), [(2, 2), (8, 1), (13, 4), (5, 6), (11, 9), (1, 10), (7, 13), (14, 14)], .44, dict(light=1.0, tone_jitter=.9)),
    "ember_crystal_block": (105, ("#3a0e06", "#b8400c", "#ffd890"), [(3, 2), (10, 1), (14, 7), (6, 7), (1, 11), (10, 12), (6, 15)], .27, dict(light=1.1, tone_jitter=.9)),
}
PLATES = {
    # name: (median luminance, keys, heights, widths, rivets, streak jh)
    "moonsteel_block": (135, ("#2f629c", "#4c96cc", "#88d0ee"), [6, 5, 5], [[10, 6], [5, 11], [8, 8]], [(2, 2), (13, 2), (7, 7), (10, 12)]),
    "silver_block": (158, ("#333c4d", "#8f9cb1", "#f6f9fc"), [8, 8], [[8, 8], [8, 8]], [(2, 2), (6, 2), (10, 2), (14, 2), (2, 10), (6, 10), (10, 10), (14, 10)]),
    "vermilion_block": (115, ("#6a140a", "#d84a1c", "#ffbe86"), [4, 4, 4, 4], [[16], [8, 8], [16], [8, 8]], [(7, 1), (3, 5), (11, 5), (7, 9), (3, 13), (11, 13)]),
}


def lums(m, span=12):
    """Body tones 11 apart (soft steps), one wide step down to the facet rim and one up to the glint: span about 90 like amethyst."""
    d0 = min(span * 4.2, .6 * m)
    return [int(max(6, m - d0)), int(m - .5 * d0), int(m - 11), int(m), int(min(252, m + 11)), int(min(254, m + span * 2.9))]


def crystal_levels(name, sd):
    m, keys, pts, gs, kw = CR[name]
    return S.cobble(6, sd, pts, mortar=(1, 1, 2), base=3.2, jh=.55, jv=.55, temp=1.35, **kw)


def plate_levels(name, sd):
    m, keys, h, w, rivets = PLATES[name]
    k = S.bricks(6, sd, h, w, mortar=(1, 1, 2), base=3.2, lit=1.5, jitter=.25, temp=1.2, jh=1.8, jv=.25, chips=0)
    return k


GLINTS = {  # the lightest tone on a plus of three pixels, as amethyst's pink glints: where light sits on a facet
    "pale_crystal_block": [(3, 3), (11, 9), (6, 13)], "rime_crystal_block": [(5, 4), (12, 11), (2, 9)], "void_crystal_block": [(4, 6), (12, 4), (8, 13)],
    "vein_crystal_block": [(10, 3), (4, 10), (13, 13)], "ember_crystal_block": [(4, 4), (11, 10), (7, 14)],
}


def render(name):
    sd = SEEDS.get(name, 1)
    if name in CR:
        m, keys = CR[name][:2]
        pl = S.pal(lums(m, 14 if m > 90 else 12), *keys, sat=1.0)
        rgb = P.colour(crystal_levels(name, sd), pl)
        for (x, y) in GLINTS[name]:
            for dx, dy, k in ((0, 0, 5), (-1, 0, 4), (1, 0, 4), (0, -1, 4), (0, 1, 4)):
                rgb[(y + dy) % 16, (x + dx) % 16] = pl[k]
        return rgb, pl
    m, keys, h, w, rivets = PLATES[name]
    pl = S.pal(lums(m, 14), *keys, sat=.95)
    rgb = P.colour(plate_levels(name, sd), pl)
    for (x, y) in rivets:
        rgb[y, x] = pl[1]
        rgb[(y - 1) % 16, (x - 1) % 16] = pl[5]
    return rgb, pl


def companions(name, rgb):
    """Emission files for a crystal from its new tones (see the module docstring)."""
    L = rgb[..., 0] * .299 + rgb[..., 1] * .587 + rgb[..., 2] * .114
    share = CR[name][3]
    order = np.sort(L.ravel())
    top = order[int(len(order) * (1 - share))]
    mid = order[int(len(order) * (1 - share - .36))]
    ember = name == "ember_crystal_block"
    s = np.zeros((16, 16, 4), np.uint8)
    g = np.zeros((16, 16, 4), np.uint8)
    gs = np.zeros((16, 16, 4), np.uint8)
    s[..., 0], s[..., 1] = (120 if ember else 235), 10
    for y in range(16):
        for x in range(16):
            if L[y, x] >= top:
                s[y, x, 3] = 254 if not ember else (254 if L[y, x] >= order[int(len(order) * .96)] else 190)
                g[y, x] = (*rgb[y, x], 255)
                gs[y, x] = (120, 10, 0, s[y, x, 3])
            elif not ember:
                s[y, x, 3] = 190 if L[y, x] >= mid else 110
    Image.fromarray(s).save(BLOCK / f"{name}_s.png")
    Image.fromarray(g).save(BLOCK / f"{name}_glow.png")
    Image.fromarray(gs).save(BLOCK / f"{name}_glow_s.png")


def spec(name):
    rgb, _ = render(name)
    if name in CR:
        companions(name, rgb)
    return rgb, None  # companions are written above (None: finish_blocks leaves them)


def search(names=None, count=16):
    out = dict(SEEDS)
    for n in names or list(CR) + list(PLATES):
        b0 = zlib.crc32(n.encode()) % 900
        if n in CR:
            pl = S.pal(lums(CR[n][0], 14 if CR[n][0] > 90 else 12), *CR[n][1])
            mk = lambda sd, n=n: crystal_levels(n, sd)
        else:
            pl = S.pal(lums(PLATES[n][0], 14), *PLATES[n][1])
            mk = lambda sd, n=n: plate_levels(n, sd)
        sc, sd, _ = S.best_seed(mk, range(b0, b0 + count), pl, want=dict(cl=(1.8, 3.2), step=(0.25, 0.6), lowf=(0.0, 0.22)))
        out[n] = sd
        print(f"{n:22s} seed {sd} score {sc:.2f}")
    SEEDS_FILE.write_text(json.dumps(out, indent=1, sort_keys=True))


SPECS = {n: (lambda n=n: spec(n)) for n in list(CR) + list(PLATES)}

if __name__ == "__main__":
    if "--search" in sys.argv:
        search(sys.argv[2:] or None)
