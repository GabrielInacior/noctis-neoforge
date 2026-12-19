"""The 22 ore faces (texture round three, 19/12/2026): a host stone from the sampler and ore laid in its own SHAPE per mineral.

Pass 5 gave every ore the same recipe (6 to 7 chunky blobs from one list of 12 shapes, a light top-left pixel, a dark rim): every ore read
as the same ore in another colour.  Vanilla's ores differ in form: coal is a few big round lumps, iron two long pods, gold and diamond
sparkles, redstone and lapis scattered dots.  Here each mineral gets a form of its own:

    lumps      three or four round lumps of 4 to 5 px (coal, hemolite)
    shards     thin diagonal crystals of 4 to 6 px in two leans (diamond, spirit and umbral quartz)
    nuggets    small rounded nuggets, some with a satellite (gold)
    pods       two long horizontal pods and a few flakes (iron, silver)
    dots       scattered clusters of two to three pixels, a lit one in each (cinnabar)
    teardrops  tall drops, point down (bloodstone)
    sparkles   plus-shaped glints with a white heart (cinder opal, sunstone)
    veins      a branching seam two pixels wide with a lit spine (gehenite)
    gems       one or two faceted four-by-four stones with a cut face (iolite, royal garnet)
    plates     bevelled flat flakes, wide and low (moonsteel, mirror silver)
    crust      a salt crust: pale incrustations along the stone's strata with a few specks (saltpetre, veil silver)

The host is `tex_stone.solid` in its own palette (read from the old face; the near-black abyssal and blackstone hosts are lifted to a
body luminance of 30 to 36 so the ore has something to sit on), with horizontal dashes like vanilla stone.  Ore tones (light, mid, dark) come
from `tools/tex_ore_pal.json`.  Every ore is drawn from its own layout seed (stone and deepslate variants share their form, as in vanilla,
and differ in their host).  A pixel of shadow sits under each piece.

    python tools/tex_ore.py --list
"""
import json
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P
import tex_stone as S
from wood_ramp import ramp3

PAL = json.loads(Path(__file__).with_name("tex_ore_pal.json").read_text())
hexrgb = P.hexrgb

KIND = {
    "abyssal_coal_ore": "lumps", "hemolite_ore": "lumps",
    "abyssal_diamond_ore": "shards", "umbral_quartz_ore": "shards", "spirit_quartz_ore": "shards",
    "abyssal_gold_ore": "nuggets",
    "abyssal_iron_ore": "pods", "silver_ore": "pods", "deepslate_silver_ore": "pods",
    "cinnabar_ore": "dots", "blackstone_cinnabar_ore": "dots",
    "bloodstone_ore": "teardrops", "deepslate_bloodstone_ore": "teardrops",
    "cinder_opal_ore": "sparkles", "sunstone_ore": "sparkles", "deepslate_sunstone_ore": "sparkles",
    "gehenite_ore": "veins",
    "iolite_ore": "gems", "royal_garnet_ore": "gems",
    "moonsteel_ore": "plates", "deepslate_moonsteel_ore": "plates", "mirror_silver_ore": "plates",
    "saltpetre_ore": "crust", "veil_silver_ore": "crust",
}
# stone and deepslate variants of one mineral draw the same layout (vanilla does the same)
LAYOUT_KEY = {"deepslate_silver_ore": "silver_ore", "deepslate_bloodstone_ore": "bloodstone_ore", "deepslate_sunstone_ore": "sunstone_ore",
              "deepslate_moonsteel_ore": "moonsteel_ore", "blackstone_cinnabar_ore": "cinnabar_ore"}
# host luminance overrides (the near-black hosts are lifted) and their stone grain
HOST_L = {"abyssal_coal_ore": 66, "abyssal_diamond_ore": 58, "abyssal_gold_ore": 54, "abyssal_iron_ore": 52, "cinder_opal_ore": 50,
          "gehenite_ore": 64, "royal_garnet_ore": 64, "veil_silver_ore": 66, "umbral_quartz_ore": 68, "blackstone_cinnabar_ore": 52,
          "hemolite_ore": 68, "cinnabar_ore": 70}

SHAPES = {
    "lumps": [[".##.", "####", "####", ".##."], ["###", "####", "####", ".##"], [".###.", "#####", "#####", ".###."], ["##.", "###", "###", ".#."]],
    "shards": [["#..", "##.", ".##", "..#", "..#"], ["..#", ".##", "##.", "#..", "#.."], ["#.", "##", ".#", ".#"], [".#", "##", "#.", "#."]],
    "nuggets": [[".##", "###", "##."], ["##.", "###", ".#."], ["###", "###"], ["##", "##"]],
    "pods": [[".#####.", "#######", "######."], ["######", ".#####", "..##.."], ["#####.", ".#####"], ["##", "##"], ["##."]],
    "dots": [["###", "##."], [".##", "###"], ["##", "##"], ["##", "#."], ["#", "#"]],
    "teardrops": [[".#.", "###", "###", ".#."], ["##", "##", "##", ".#"], [".#", "##", "##", ".#"], ["##", "##", ".#"]],
    "sparkles": [[".#.", "###", ".#."], [".##.", "####", ".##."], [".#.", "###", ".#."], ["#"], ["#"]],
    "gems": [[".##.", "####", "####", ".##."], ["###.", "####", "####", ".###"]],
    "plates": [["#####", "#####", ".####"], ["####", "####"], ["######", ".#####"], ["###", "###"]],
    "crust": [["####", ".##."], ["###", "###"], ["##", "#."], ["#"]],
}
COUNT = {"lumps": (8, 1), "shards": (10, 3), "nuggets": (7, 4), "pods": (4, 5), "dots": (9, 4), "teardrops": (9, 1), "sparkles": (6, 4),
         "veins": (1, 0), "gems": (4, 2), "plates": (6, 4), "crust": (7, 7)}


def host_levels(name, sd):
    return S.solid(5, sd, [.2, .26, .26, .18, .1], 1.05, .55, 2.5)


def host_pal(name):
    h = np.array(hexrgb(PAL[name][0]), float)
    L = .299 * h[0] + .587 * h[1] + .114 * h[2]
    tgt = HOST_L.get(name, L)
    h = np.clip(h * (tgt / max(L, 1)), 0, 255)
    k = max(tgt, 50) / 100.0
    lums = [max(6, int(tgt + d * k)) for d in (-22, -11, 0, 11, 22)]
    dk = tuple(np.clip(h * .55, 0, 255))
    lt = tuple(np.clip(h + (255 - h) * .38, 0, 255))
    return S.rgbs(ramp3(lums, "#%02x%02x%02x" % tuple(int(v) for v in dk), "#%02x%02x%02x" % tuple(int(v) for v in h), "#%02x%02x%02x" % tuple(int(v) for v in lt), sat=.95))


def place(rng, shapes, n, occ, flip=True):
    out = []
    for _ in range(n):
        for _try in range(400):
            sh = shapes[int(rng.integers(len(shapes)))]
            if flip and rng.random() < .5:
                sh = [r[::-1] for r in sh]
            cells = [(x, y) for y, r in enumerate(sh) for x, c in enumerate(r) if c == "#"]
            x0, y0 = int(rng.integers(16)), int(rng.integers(16))
            pos = [((x0 + x) % 16, (y0 + y) % 16) for x, y in cells]
            margin = {((px + dx) % 16, (py + dy) % 16) for px, py in pos for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
            if any(occ[m[1], m[0]] for m in margin):
                continue
            for m in margin:
                occ[m[1], m[0]] = True
            out.append((pos, (x0, y0)))
            break
    return out


def vein(rng, occ):
    """A branching seam: a wandering line two pixels thick from one edge to the other with one side branch."""
    pts = set()
    x, y = int(rng.integers(0, 4)), int(rng.integers(3, 12))
    for _ in range(18):
        pts.add((x % 16, y % 16))
        pts.add((x % 16, (y + 1) % 16))
        x += 1
        y += int(rng.choice([-1, 0, 0, 1]))
        if x > 15:
            break
    bx, by = 5 + int(rng.integers(0, 4)), min(y, 12)
    for k in range(4):
        pts.add(((bx + k // 2) % 16, (by - k) % 16))
    for p in pts:
        occ[p[1], p[0]] = True
    return [(sorted(pts), (min(p[0] for p in pts), min(p[1] for p in pts)))]


def render(name, lay=None, sd=None):
    kind = KIND[name]
    pal = PAL[name]
    hi, mid, dk = (np.array(hexrgb(c), float) for c in pal[1:])
    sds = SEEDS.get(name, [1, 1])
    lay = sds[0] if lay is None else lay
    sd = sds[1] if sd is None else sd
    rgb = P.colour(host_levels(name, sd), host_pal(name)).astype(float)
    base = rgb.copy()
    rng = np.random.default_rng(lay + zlib.crc32(LAYOUT_KEY.get(name, name).encode()) % 1000)
    occ = np.zeros((16, 16), bool)
    big, small = COUNT[kind]
    if kind == "veins":
        groups = vein(rng, occ)
    elif kind == "crust":
        groups = place(rng, SHAPES["crust"][:2], big, occ) + place(rng, SHAPES["crust"][2:], small, occ)
    else:
        groups = place(rng, SHAPES[kind][:-2 if kind in ("nuggets", "pods", "plates", "sparkles", "shards") else len(SHAPES[kind])], big, occ)
        if small:
            groups += place(rng, SHAPES[kind][-2:], small, occ)
    for pos, (x0, y0) in groups:
        cs = set(pos)
        diag = {p: ((p[0] - x0) % 16) + ((p[1] - y0) % 16) for p in pos}
        dmin, dmax = min(diag.values()), max(diag.values())
        for p in pos:
            x, y = p
            rim = ((x + 1) % 16, y) not in cs or (x, (y + 1) % 16) not in cs
            c = mid
            if kind == "sparkles" and len(pos) == 5 and p == pos[2]:
                c = np.array([255, 255, 255.0]) if hi.mean() > 150 else hi
            elif kind == "dots":
                c = hi if diag[p] <= dmin else mid
            elif diag[p] <= dmin and len(pos) > 1:
                c = hi
            elif len(pos) > 1 and (diag[p] >= dmax or (rim and (x * 3 + y) % 3 == 0)):
                c = dk
            rgb[y, x] = c
        if kind not in ("veins", "crust"):
            for x, y in pos:
                nx, ny = x, (y + 1) % 16
                if (nx, ny) not in cs:
                    rgb[ny, nx] = base[ny, nx] * .72
    return np.clip(np.rint(rgb), 0, 255).astype(np.uint8)


SEEDS_FILE = Path(__file__).with_name("tex_ore_seeds.json")
SEEDS = json.loads(SEEDS_FILE.read_text()) if SEEDS_FILE.exists() else {}
SPECS = {n: (lambda n=n: (render(n), None)) for n in KIND}

if __name__ == "__main__":
    if "--list" in sys.argv:
        print("\n".join(KIND))
