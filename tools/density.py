"""Block texture density pass: material-aware micro-variation for every 16x16 block face of the mod.

Why: vanilla faces change a little from pixel to pixel everywhere (4 to 9 tones per face, clusters of 1 to 4
pixels, a grain that depends on the material) while ours had large flat fields with a few loud accents.
This pass keeps the structure of each texture (brick layout, mortar, carvings, ore clusters, glow masks) and
re-grains everything else from the texture's own palette, so no new hues appear.

Usage (repository root, after the generators that write block textures and before blockbench/export.py):
    python tools/density.py                 apply to every block texture (idempotent, see below)
    python tools/density.py names...        only these textures (file stems)
    python tools/density.py --report        metric table for the committed textures, writes nothing
    python tools/density.py --out DIR [names...]   write results to DIR instead of the resource folder
    python tools/density.py --force        re-derive everything from tools/density_base (after tuning a recipe)
    python tools/density.py --restore      put the untouched bases back (generate.py does this before the generators)
    python tools/density.py --sheet FILE [names...]   contact sheet, BEFORE | AFTER pairs at 6x on inventory grey (no write)

Idempotency: tools/density_base/ holds the untouched base of every processed texture and
tools/density_manifest.json maps stem -> {base, out} SHA-1.  On a run:
  * file hash == out  : already densified, nothing to do (re-running never applies the pass twice);
  * otherwise         : the file is a fresh base (a generator just rewrote it, or it is new); it is copied to
                        density_base/ and densified, and the result is recorded.
  * --force           : every texture is re-derived from density_base/, which is how the recipes are tuned.
The result depends only on the base pixels, the texture name (seed) and the recipe table below, so
regenerating and re-running always gives the same files.

Recipes are looked up by name in RULES (first match wins); see docs/TOOLS.md for the table.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
BASE = ROOT / "tools/density_base"
MANIFEST = ROOT / "tools/density_manifest.json"
S = 16


# ======================================================================== noise primitives (all tile)
def _smooth(t):
    return t * t * (3 - 2 * t)


def lattice(rng, gx, gy):
    return rng.uniform(-1, 1, (gy, gx))


def sample(lat, u, v):
    """Bilinear (smoothstep) sample of a periodic lattice at pixel coords u, v (0..16, wrapped)."""
    gy, gx = lat.shape
    fu = (np.asarray(u, float) % S) * gx / S - 0.5
    fv = (np.asarray(v, float) % S) * gy / S - 0.5
    u0 = np.floor(fu).astype(int)
    v0 = np.floor(fv).astype(int)
    tu = _smooth(fu - u0)
    tv = _smooth(fv - v0)
    a = lat[v0 % gy, u0 % gx]
    b = lat[v0 % gy, (u0 + 1) % gx]
    c = lat[(v0 + 1) % gy, u0 % gx]
    d = lat[(v0 + 1) % gy, (u0 + 1) % gx]
    return (a * (1 - tu) + b * tu) * (1 - tv) + (c * (1 - tu) + d * tu) * tv


YY, XX = np.mgrid[0:S, 0:S].astype(float)


def vn(rng, gx, gy, u=None, v=None):
    return sample(lattice(rng, gx, gy), XX if u is None else u, YY if v is None else v)


def cells(rng, n, jitter=0.9):
    """Wrapped Voronoi: returns (cell id, distance to own site, distance to second site) per pixel."""
    pts = []
    k = int(round(np.sqrt(n)))
    for i in range(k):
        for j in range(k):
            pts.append(((i + 0.5 + rng.uniform(-jitter, jitter) / 2) * S / k, (j + 0.5 + rng.uniform(-jitter, jitter) / 2) * S / k))
    best = np.full((S, S), 99.0)
    second = np.full((S, S), 99.0)
    idx = np.zeros((S, S), int)
    for n_, (px, py) in enumerate(pts):
        dx = np.abs(XX + 0.5 - px)
        dx = np.minimum(dx, S - dx)
        dy = np.abs(YY + 0.5 - py)
        dy = np.minimum(dy, S - dy)
        d = np.hypot(dx, dy)
        m = d < best
        second = np.where(m, best, np.minimum(second, d))
        idx = np.where(m, n_, idx)
        best = np.where(m, d, best)
    return idx, best, second


def roll(a, dy, dx):
    return np.roll(np.roll(a, dy, 0), dx, 1)


# ======================================================================== colour helpers
def lum(rgb):
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def shade(rgb, dl):
    """Move colours by dl luminance units, mostly keeping hue (proportional) with a little neutral lift for darks."""
    L = np.maximum(lum(rgb), 14.0)[..., None]
    out = rgb + dl[..., None] * (0.72 * rgb / L + 0.28)
    return np.clip(out, 0, 255)


# ======================================================================== recipes
# unit    luminance units per tone step (floor, fraction of local L)
# coarse/fine/grain/white  weights of the noise layers (in tone steps, before amplitude shaping)
# grain   material grain: stone slate wood_h wood_v dirt sand flesh crystal foliage metal cloth snow none
# bevel   tone steps of light-top-left / dark-bottom-right shading inside regions (0 = off)
# speck   probability per pixel of a light or dark speckle
# target  mean small neighbour step (luminance units) the face should reach; vanilla median is 8.6, p25 6.6, p75 10.5
# tame    0..1 pull of noisy pixels towards their bilateral local mean before re-graining (calms loud terrain)
# maxc    cap on distinct colours (rare tones snap to near ones, like vanilla's tight palettes)
# crack   expected cracks per face
BASE_RECIPE = dict(sigma=1.0, target=10.0, lift=0.0, unit=(8.0, 0.07), coarse=0.55, fine=1.0, grain=0.9, white=0.5, kind="stone", bevel=0.0, speck=0.03,
                   tame=0.0, gate=(18, 48), maxc=20, crack=0.0, edge=0.7, steps=3, flatboost=1.0,
                   link=22.0, fade=0.0, cell=0.0, gap=0.0, chip=0.0, breakup=0.0, mad=6.0, dark_to=0, v1=False)

RECIPES = {
    "stone": dict(target=9.5, kind="stone", coarse=0.9, fine=0.9, grain=1.0, speck=0.03, tame=0.35, cell=0.6, bevel=0.6, breakup=0.5, crack=0.3, mad=7.0),
    "stone_bricks": dict(target=8.5, kind="stone", coarse=0.7, fine=0.8, grain=0.9, bevel=1.0, speck=0.03, tame=0.3, cell=1.3, gap=0.14, chip=0.10, fade=0.5, breakup=0.7, crack=0.9, mad=8.0),
    "slate": dict(target=10.5, kind="slate", coarse=0.9, fine=0.9, grain=1.1, speck=0.03, tame=0.4, cell=0.4, breakup=0.5, crack=0.3, mad=7.0, dark_to=28),
    "slate_bricks": dict(target=8.5, kind="slate", coarse=0.7, fine=0.8, grain=1.0, bevel=1.0, speck=0.03, tame=0.3, cell=1.3, gap=0.14, chip=0.10, fade=0.5, breakup=0.7, crack=0.9, mad=8.0),
    "deep": dict(target=11, kind="slate", coarse=1.0, fine=0.9, grain=1.1, speck=0.03, tame=0.3, cell=0.5, bevel=0.5, breakup=0.5, crack=0.3, mad=8.0, dark_to=28),
    "basalt": dict(target=10, kind="basalt", coarse=0.8, fine=0.8, grain=1.1, speck=0.02, tame=0.3, cell=0.4, breakup=0.4, crack=0.2, mad=7.0),
    "obsidian": dict(target=7.5, kind="basalt", coarse=0.6, fine=0.5, grain=0.6, speck=0.03, tame=0.2, cell=0.3, mad=5.0),
    "wood_planks": dict(target=9, kind="wood_h", coarse=0.6, fine=0.45, grain=1.2, white=0.25, bevel=1.0, speck=0.02, tame=0.3, edge=0.6, cell=1.3, gap=0.08, chip=0.07, fade=0.8, breakup=0.6, crack=0.6, mad=8.0),
    "wood_log": dict(target=9.5, kind="wood_v", coarse=0.6, fine=0.7, grain=1.2, speck=0.02, tame=0.3, cell=0.5, breakup=0.5, crack=0.2, mad=7.0),
    "wood_top": dict(target=8.5, kind="rings", coarse=0.5, fine=0.5, grain=0.8, speck=0.02, tame=0.3, cell=0.4, breakup=0.4, mad=6.0),
    "soil": dict(target=13, kind="dirt", coarse=1.0, fine=1.0, grain=0.8, speck=0.04, tame=0.6, gate=(30, 75), v1=True, maxc=12),
    "sod": dict(target=11.5, kind="foliage", coarse=0.9, fine=1.0, grain=0.8, speck=0.04, tame=0.6, gate=(30, 75), v1=True, maxc=12),
    "sand": dict(target=10, kind="sand", coarse=0.5, fine=0.8, grain=1.0, white=0.5, unit=(5.0, 0.05), speck=0.04, tame=0.45, v1=True, maxc=12),
    "snow": dict(target=3.5, kind="snow", coarse=0.5, fine=0.4, grain=0.7, white=0.2, unit=(3.0, 0.02), speck=0.02, tame=0.2, v1=True, maxc=12),
    "ice": dict(target=5.5, kind="snow", coarse=0.6, fine=0.5, grain=0.9, unit=(3.5, 0.03), speck=0.02, tame=0.2, v1=True, maxc=12),
    "ore": dict(sigma=1.3, target=9.5, kind="stone", ore=True, coarse=0.9, fine=0.9, grain=1.0, speck=0.02, tame=0.35, mad=7.5, breakup=0.5, cell=0.9),
    "flesh": dict(target=11, kind="flesh", coarse=0.8, fine=0.8, grain=1.0, speck=0.03, tame=0.35, cell=0.6, bevel=0.6, gap=0.04, breakup=0.5, mad=8.0),
    "bone": dict(target=7, kind="bone", coarse=0.6, fine=0.7, grain=0.9, speck=0.03, tame=0.35, cell=0.6, bevel=0.6, breakup=0.4, crack=0.3, mad=7.0),
    "crystal": dict(sigma=1.5, target=11, kind="crystal", coarse=0.5, fine=0.5, grain=1.0, speck=0.03, tame=0.1, edge=0.3, cell=0.8, bevel=0.8, breakup=0.6, mad=8.0),
    "metal": dict(sigma=1.25, target=7, kind="metal", coarse=0.5, fine=0.6, grain=0.8, speck=0.02, tame=0.2, edge=0.3, cell=0.6, bevel=0.8, breakup=0.5, mad=7.0),
    "foliage": dict(target=9, kind="foliage", coarse=0.9, fine=1.0, grain=0.8, speck=0.05, tame=0.5, gate=(30, 75), v1=True, maxc=12),
    "cloth": dict(target=9.5, kind="cloth", coarse=0.5, fine=0.7, grain=1.0, speck=0.03, tame=0.3, cell=0.4, breakup=0.3, mad=6.0),
    "art": dict(kind="stone", coarse=0.4, fine=0.7, grain=0.5, white=0.4, speck=0.0, tame=0.15, target=7.0, edge=0.5, maxc=14, cell=0.3, mad=4.0),
    "plain": dict(target=8, kind="stone", coarse=0.6, fine=0.7, grain=0.6, speck=0.02, tame=0.2, mad=5.0),
}

# (regex on the file stem, recipe name, overrides).  First match wins.  Textures that match nothing and are opaque get 'plain'.
RULES = [
    # finished art written by tools/masonry.py (pass 3): the density pass leaves it alone
    (r"^((arcanum|bjorn|bloodmaw|dawn|draugr|frost|gunwarden|lilin|moonhowl|nightblade|strigoi|thornhide|vesper)_bricks|flesh_block|sinew_block|ember_crystal_block|moonsteel_block|crypt_stone|cinderwood_planks)$|^(arcanum|bjorn|bloodmaw|dawn|draugr|frost|gunwarden|lilin|moonhowl|nightblade|strigoi|thornhide|vesper)_(court_ashlar|shingle|shingle_top|shingle_butt|roof_trim)$|_ore$", None, {}),
    (r"^(silverbloom|wisp_reed|spirit_lantern|glow_caps|ghostwood_(sapling|leaves|door_top|door_bottom|trapdoor))$", None, {}),  # Limiar sprites and cut-outs, drawn by tools/limiar_sprites.py
    (r"_(glow|s)$|_glow_s$", None, {}),  # companion maps stay as written
    (r"(glass(?!willow)|pane_top|^decor_water|^salon_(blood)?water|blood_(still|flow|basin_blood|overlay)|splatter|_flame$|_flame_|^candle_flame|_fire$|^blood_fire|hellfire|portal|crest|_sun$|_moon$|chalice|banner|chandelier|lantern|^sorrow_ice$)", None, {}),
    # illustrations rather than materials: books, vials, maps, globes, coins, keys, totems, pole arms stay as drawn
    (r"(_books$|vials|salon_globe|salon_map|salon_keys|salon_totem|sun_lectern_book|crypt_coins|crypt_candle|hunting_spoils_spear|gore_pike_pole|salon_ember|gore_hunter_coals|salon_mirror|frost_lamp_shroom|druids_cauldron_brew|blood_cauldron_content|salon_record|salon_dial|crypt_pipe_mouth|crypt_urn)", None, {}),
    # ---- small furniture faces, by material
    (r"(coffin_\w+_(lining|pillow)$|_lining$|_pillow$|decor_(teal|violet|wax)|salon_paper|hemomancy_candle)", "cloth", {}),
    (r"(coffin_\w+_(trim)$|^coffin_\w+_lid[fh]$|^coffin_\w+_door_(hi|lo)$|^coffin_(side|end|top|bottom)$|^coffin_\w+_side$|alchemists_bench_(side|top)|druids_cauldron_root|^hemomancy_table|vanity_mirror_front|sun_lectern_front|salon_cork|crypt_organ_case|^lumen_stem$)", "wood_planks", {}),
    (r"(lumen_stem_top)", "wood_top", {}),
    (r"(crypt_pipe$|crucifix_boss|gilded_trim|hemomancy_gold|sanguine_anvil_body)", "metal", {}),
    (r"(bat_gargoyle_face|crypt_(grotesque|grotesque_face|maiden_face|rune_base|spikes|effigy)$|salon_(rune|tomb)$|vesper_tracery|coffin_\w+_trim)", "deep", {}),
    (r"(blood_basin_|blood_cauldron_(inner|side)|druids_cauldron_(inner|top|side))", "art", {}),
    (r"(salon_(bloom|vine)|thornglow_bulb)", "foliage", {}),
    (r"(_court_inlay$|_sign$|gore_blood$|hemomancy_blood$|gore_wax$|salon_.*_sign$|blood_press|_court_crest)", "art", {}),
    (r"^cinderslate_bricks$", "slate_bricks", dict(gap=0.04, chip=0.02, fade=0.3)),
    (r"^crypt_stone$", "stone_bricks", dict(gap=0.03, chip=0.03, fade=0.0)),
    # ---- ores (host rock + clusters)
    (r"_ore$", "ore", {}),
    # ---- logs, planks and wood
    (r"_log_top$|_wood_top$|^log_bench_top$", "wood_top", {}),
    (r"_log$", "wood_log", {}),
    (r"(_planks$|_door_(top|bottom)$|_trapdoor$|_hall_wood$|_court_wood$|^decor_(oak|mahogany|sable|bark)|coffin_\w+_plank$|^crypt_wood$|^salon_plank_rough|^salon_bark|^decor_.*boards$|dining_table_top|chapel_pew_end|bounty_board|wine_rack|hide_drum|weapon_rack|howl_stone|log_bench)", "wood_planks", {}),
    (r"_leaves$", "foliage", {}),
    # ---- soils, sands, snow
    (r"_sod(_side|_top)?$|^grave_moss$|^salon_moss$|^mourning_grass$", "sod", {}),
    (r"_loam$|^blood_mud$|^gore_ash$|^decor_ash$|^salon_coal$|^ember_gravel$", "soil", {}),
    (r"_sand$", "sand", {}),
    (r"snow|frost_lichen", "snow", {}),
    (r"^packed_|wailing_ice", "ice", {}),
    # ---- flesh, bone, fur
    (r"flesh|sinew|marrow_block|pustule|gore_flesh|^salon_meat|carcass|^heart_|fang", "flesh", {}),
    (r"bone|vertebra|skull|ossuary|^crypt_bones|rib_|^decor_antler|gore_stake|gore_whittled", "bone", {}),
    (r"^fur_|_pelt$|hide$|^decor_hide|^hunting_spoils_hide|^salon_pelt", "cloth", {}),
    # ---- crystals
    (r"crystal_block$|^gehenite_block$|^bloodstone_block$|^sunstone_block$|^vermilion_block$|^ember_crystal$", "crystal", {}),
    # ---- metals
    (r"(moonsteel_block|silver_block|raw_\w+_block|^decor_(iron|steel|gold|brass|bronze|silver|blackiron|chain)|_court_metal$|^crypt_(iron|gold)|^gore_(iron|bloodfire_metal|hunter_metal|moonfire_metal)|_metal$|brazier_iron|^salon_(copper|ingot)|alchemists_bench_copper|^ember_coal_block)", "metal", {}),
    # ---- cloth
    (r"(carpet|_rug|velvet|silk|canvas|wool|_cloth$|awning|^salon_straw|parchment|binding|tent_fringe|tent_rope|^gore_rope|^crypt_rope)", "cloth", {}),
    # ---- stone masonry
    (r"(slate|catacomb|veinrock|hollowstone|rimeslate)\w*_bricks$|^vesper_shingle|_shingle(_top|_butt)?$|^frost_tiles$|^sun_tiles$", "slate_bricks", {}),
    (r"(_bricks$|_court_ashlar$|masonry|_roof_trim$|_tiles$|_slab$|^crypt_(panel|column|stone)|^gore_bone$)", "stone_bricks", {}),
    (r"(obsidian)", "obsidian", {}),
    (r"basalt", "basalt", {}),
    (r"(abyssal_slate|cobbled_abyssal_slate|catacomb_slate|cinderslate|hollowstone|veinrock|rimeslate|^night|nightstone|^polished_nightstone)", "deep", {}),
    (r"(stone|ivorite|gravemire|rock|granite|gloomstone|marble|^decor_(granite|marble)|^crypt_stone|^salon_stone|^hemomancy_stone|spirestone|rosestone|saltstone|^howl_stone|reliquary|runeforge|^pact_altar|^hall_return)", "stone", {}),
]


_FINISHED = None


def finished():
    """Faces owned by tools/finish_blocks.py (the final pass): the density pass leaves them alone."""
    global _FINISHED
    if _FINISHED is None:
        try:
            from finish_blocks import FINISHED  # noqa: PLC0415 (lazy: finish_blocks imports masonry, which imports this module)
            _FINISHED = FINISHED
        except ImportError:
            _FINISHED = frozenset()
    return _FINISHED


def recipe_for(name):
    if name in finished():
        return None
    for pat, rec, over in RULES:
        if re.search(pat, name):
            if rec is None:
                return None
            return rec, over
    return "plain", {}


# ======================================================================== the engine
def seed_of(name):
    return zlib.crc32(name.encode()) & 0xFFFFFFFF


def local_stats(rgb, mask, sigma_l=40.0, cls=None):
    """Bilateral 5x5 (wrapped) mean colour of each pixel among similar, opaque neighbours; returns mean rgb and weight."""
    L = lum(rgb)
    acc = np.zeros_like(rgb)
    wsum = np.zeros((S, S))
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            n_rgb = roll(rgb, dy, dx)
            n_m = roll(mask, dy, dx)
            w = np.exp(-(((n_rgb - rgb) ** 2).sum(-1)) / (2 * sigma_l ** 2)) * n_m
            if cls is not None:
                w = w * (roll(cls, dy, dx) == cls)
            acc += n_rgb * w[..., None]
            wsum += w
    return np.where((wsum > 1e-3)[..., None], acc / np.maximum(wsum, 1e-6)[..., None], rgb)


def contrast(L, mask, cls=None):
    c = np.zeros((S, S))
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        d = np.abs(roll(L, dy, dx) - L) * roll(mask, dy, dx)
        if cls is not None:
            d = d * (roll(cls, dy, dx) == cls)
        c = np.maximum(c, d)
    return c


def same_frac(rgb, mask):
    key = (rgb[..., 0].astype(int) * 65536 + rgb[..., 1].astype(int) * 256 + rgb[..., 2].astype(int))
    tot = np.zeros((S, S))
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if dy == 0 and dx == 0:
                continue
            tot += (roll(key, dy, dx) == key)
    return tot / 24.0


def runs(rng, vertical=False, band=(1, 2), seg=(2, 6), diag=False, lo=-1.0, hi=1.0):
    """Piecewise-constant 'streak' field: bands of 1-2 rows, each cut into random-length segments with a random tone.
    Periodic, so it tiles.  vertical=True swaps the axes; diag=True shears it into 45-degree fibres."""
    g = np.zeros((S, S))
    y = 0
    while y < S:
        th = int(rng.integers(band[0], band[1] + 1))
        th = min(th, S - y)
        x = int(rng.integers(0, S))
        # segments covering 16 px starting at a random offset (wrapped)
        pos = 0
        row = np.zeros(S)
        while pos < S:
            ln = int(rng.integers(seg[0], seg[1] + 1))
            ln = min(ln, S - pos)
            row[pos:pos + ln] = rng.uniform(lo, hi)
            pos += ln
        row = np.roll(row, x)
        g[y:y + th, :] = row
        y += th
    if diag:
        out = np.zeros((S, S))
        for yy in range(S):
            out[yy] = np.roll(g[yy], yy)
        g = out
        # fibres are 2px thick measured across the diagonal: smear one pixel along the anti-diagonal
        g = 0.65 * g + 0.35 * roll(g, 1, 0)
    if vertical:
        g = g.T
    return g


def grain_field(kind, rng, rgb, mask, L):
    """Material grain, unit-ish range [-1, 1]."""
    u, v = XX, YY
    if kind == "stone":  # horizontal streaks with broken ends
        return runs(rng, band=(1, 2), seg=(1, 5)) * 0.9 + runs(rng, band=(1, 1), seg=(1, 2)) * 0.6 + vn(rng, 6, 6) * 0.3
    if kind == "slate":  # diagonal fibres
        return runs(rng, band=(1, 2), seg=(2, 5), diag=True) * 0.8 + runs(rng, band=(1, 1), seg=(1, 3), diag=True) * 0.5 + runs(rng, band=(1, 1), seg=(1, 2)) * 0.4 + vn(rng, 5, 5) * 0.3
    if kind == "basalt":  # vertical columns
        return runs(rng, vertical=True, band=(1, 3), seg=(4, 9)) * 0.9 + runs(rng, vertical=True, band=(1, 1), seg=(1, 3)) * 0.4
    if kind == "wood_h":  # long horizontal runs
        return runs(rng, band=(1, 1), seg=(4, 11)) * 0.9 + runs(rng, band=(1, 1), seg=(1, 3)) * 0.35
    if kind == "wood_v":
        return runs(rng, vertical=True, band=(1, 2), seg=(4, 10)) * 0.9 + runs(rng, vertical=True, band=(1, 1), seg=(1, 3)) * 0.35
    if kind == "rings":
        cx = cy = 7.5
        d = np.hypot(u - cx, v - cy) + vn(rng, 4, 4) * 1.4
        return np.sin(d * 1.35) * 0.8 + runs(rng, band=(1, 2), seg=(1, 3)) * 0.5
    if kind == "dirt":
        return runs(rng, band=(1, 2), seg=(1, 4)) * 0.8 + vn(rng, 6, 6) * 0.6
    if kind == "sand":
        return runs(rng, band=(1, 1), seg=(1, 2)) * 0.7 + rng.uniform(-1, 1, (S, S)) * 0.5 + vn(rng, 9, 9) * 0.3
    if kind == "snow":
        return runs(rng, band=(1, 2), seg=(2, 5), diag=True) * 0.6 + vn(rng, 8, 8) * 0.4
    if kind == "flesh":
        idx, d1, d2 = cells(rng, 16, 0.8)
        cell = rng.uniform(-1, 1, 16)[idx % 16]
        rim = np.clip((d2 - d1), 0, 3)
        rimshade = -(1.0 - np.clip(rim / 1.6, 0, 1)) * 0.9
        return cell * 0.6 + rimshade + runs(rng, band=(1, 2), seg=(1, 3)) * 0.4
    if kind == "bone":
        return runs(rng, vertical=True, band=(1, 2), seg=(3, 7)) * 0.7 + runs(rng, band=(1, 1), seg=(1, 3)) * 0.4
    if kind == "crystal":
        idx, d1, d2 = cells(rng, 9, 0.9)
        cell = rng.uniform(-1, 1, 16)[idx % 16]
        edge = -np.clip(1.0 - (d2 - d1) / 1.2, 0, 1) * 0.7
        return cell * 1.0 + edge + vn(rng, 16, 16) * 0.2
    if kind == "metal":
        return runs(rng, band=(1, 1), seg=(5, 13)) * 0.6 + rng.uniform(-1, 1, (S, S)) * 0.25
    if kind == "foliage":
        idx, d1, d2 = cells(rng, 25, 0.9)
        cell = rng.uniform(-1, 1, 32)[idx % 32]
        return cell * 0.8 + runs(rng, band=(1, 2), seg=(1, 3)) * 0.5 + vn(rng, 5, 5) * 0.3
    if kind == "cloth":
        weave = ((XX + YY) % 2 - 0.5) * 0.35
        return runs(rng, band=(1, 1), seg=(2, 5)) * 0.5 + runs(rng, vertical=True, band=(1, 1), seg=(2, 5)) * 0.5 + weave
    return vn(rng, 8, 8)


def split_ore(rgb, mask):
    """2-means on colour: returns bool map, True where the pixel is ore (the minority cluster), host rock elsewhere."""
    m = mask > 0
    px = rgb[m]
    lo = px[np.argmin(lum(px))]
    hi = px[np.argmax(((px - lo) ** 2).sum(1))]
    cen = np.array([lo, hi])
    for _ in range(12):
        d = ((px[:, None, :] - cen[None]) ** 2).sum(2)
        lab = d.argmin(1)
        for k in range(2):
            if (lab == k).any():
                cen[k] = px[lab == k].mean(0)
    full = np.zeros((S, S), bool)
    minority = 1 if (lab == 1).sum() < (lab == 0).sum() else 0
    full[m] = lab == minority
    return full


def densify_v1(rgba, name, rec, protect=None):
    """Pass 1 engine (no cell model). Still used by the ground families that already matched vanilla (sods, loams, sands, snow, ice, leaves)."""
    rng = np.random.default_rng(seed_of(name))
    a = rgba[..., 3]
    mask = (a > 0).astype(float)
    rgb0 = rgba[..., :3].astype(float)
    if mask.sum() < 20:
        return rgba
    prot = np.zeros((S, S), bool) if protect is None else protect
    L0 = lum(rgb0)
    cls = split_ore(rgb0, mask).astype(int) if rec.get("ore") else None

    # 1. tame: pull noisy pixels towards the bilateral local mean (calms loud terrain; edges survive thanks to the bilateral weights)
    rgb = rgb0.copy()
    if rec["tame"] > 0:
        mean = local_stats(rgb0, mask, cls=cls)
        dev = np.abs(lum(mean) - L0)
        g0, g1 = rec["gate"]
        t = rec["tame"] * np.clip(1.0 - (dev - g0) / (g1 - g0), 0, 1)  # big deviations are structure: leave them
        rgb = rgb0 + (mean - rgb0) * t[..., None]

    L = lum(rgb)
    c = contrast(L0, mask, cls)
    flat = same_frac(rgb0, mask)

    # 2. amplitude: strong on flat interiors, weak on outlines
    amp = np.clip(1.0 - (c - 20) / 50.0, rec["edge"], 1.0)
    amp = amp * (0.55 + rec["flatboost"] * flat * 0.9 + 0.2)

    # 3. noise field in tone steps
    n = rec["coarse"] * vn(rng, 4, 4) + rec["fine"] * vn(rng, 8, 8, XX, YY) * 0.9 + rec["grain"] * grain_field(rec["kind"], rng, rgb, mask, L) + rec["white"] * rng.uniform(-1, 1, (S, S))
    n = (n - n.mean()) / max(n.std(), 1e-6)
    d0 = n * amp

    # 4. bevel: light top-left, shadow bottom-right inside regions
    if rec["bevel"]:
        bl = np.zeros((S, S))
        T = 22.0
        for dy, dx, sgn in ((1, 0, 1), (0, 1, 1), (-1, 0, -1), (0, -1, -1)):
            nl = roll(L0, dy, dx)
            nm = roll(mask, dy, dx)
            diff = np.abs(nl - L0)
            # roll by +1 puts the up/left neighbour here: pixel with a different thing above/left is a lit edge
            bl += sgn * ((diff > T) & (nm > 0))
        bev = rec["bevel"] * np.clip(bl, -1, 1)
    else:
        bev = 0.0

    ore_term = 0.0
    ore_scale = None
    if cls is not None:
        # ore clusters keep their shape: a lit top-left rim and a shaded bottom-right rim, gentler grain
        ore = cls == 1
        ore_scale = np.where(ore, 0.7, 1.0)
        lit = np.zeros((S, S))
        for dy, dx, sg_ in ((1, 0, 1), (0, 1, 1), (-1, 0, -1), (0, -1, -1)):
            lit += sg_ * (roll(cls, dy, dx) == 0)
        ore_term = np.where(ore, np.clip(lit, -1, 1) * 1.0, 0.0)
        sh = ((roll(cls, 1, 0) == 1) | (roll(cls, 0, 1) == 1)) & ~ore
        ore_term = ore_term - sh * 0.8

    # 5. speckles: a few lighter or darker lone pixels (mica, pebbles, bone chips)
    sp = rng.uniform(0, 1, (S, S))
    sg = rng.choice([-1.0, 1.0], (S, S))
    spk = np.where(sp < rec["speck"], sg * rng.uniform(1.6, 2.6, (S, S)), 0.0) * (amp > 0.5)

    U = np.minimum(np.maximum(rec["unit"][0], rec["unit"][1] * L), 15.0)
    rec = dict(rec)
    rec["lift"] = max(rec["lift"], float(np.clip((45.0 - L0[mask > 0].mean()) / 60.0, 0, 0.45)))
    ok = mask > 0
    best = None
    # 6. quantise to tone steps; the gain is raised until the face reaches the vanilla grain (mean small neighbour step)
    # tones never leave the texture's own range (no crushed blacks, no blown highlights): a pixel may go a little past
    # the 3rd / 97th percentile of its own face, or 4 units past where it started
    p_lo, p_hi = np.percentile(L0[ok], [4, 97])
    lo_map = np.minimum(p_lo - 3.0, L0 - 4.0)
    hi_map = np.maximum(p_hi + 5.0, L0 + 4.0)
    n_orig = len({tuple(x) for x in rgb0[ok].astype(int)})
    maxc = max(rec["maxc"], n_orig + 1)
    for gain in np.arange(0.7, 3.01, 0.1):
        d = d0 * rec["sigma"] * gain
        if ore_scale is not None:
            d = d * ore_scale
        d = d + bev + ore_term + spk
        k = np.clip(np.round(d), -rec["steps"], rec["steps"])
        # dark faces: lighter steps are bigger than darker ones so the grain stays readable above the black floor
        dl = np.where(k > 0, k * U * (1.0 + rec["lift"]), k * U * (1.0 - rec["lift"]))
        out = shade(rgb, dl)
        out = clamp_range(out, lo_map, hi_map)
        out = np.where(prot[..., None], rgb0, out)
        out = np.where(mask[..., None] > 0, out, rgb0)
        out = np.round(out)
        # 7. palette discipline
        best = limit_colours(out, mask, rgb0, maxc)
        if grain_of(best, ok) >= rec["target"]:
            break

    res = rgba.copy()
    res[..., :3] = best.astype(np.uint8)
    return res


# ---------------------------------------------------------------- pass 2: cells, lines as material, wear
def components(rgb, mask, thr=22.0):
    """4-connected regions of near-equal colour (wrapped, so a brick crossing the tile edge is one region). -1 = transparent."""
    lab = -np.ones((S, S), int)
    n = 0
    for y in range(S):
        for x in range(S):
            if lab[y, x] >= 0 or mask[y, x] == 0:
                continue
            lab[y, x] = n
            stack = [(y, x)]
            while stack:
                cy, cx = stack.pop()
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = (cy + dy) % S, (cx + dx) % S
                    if lab[ny, nx] < 0 and mask[ny, nx] > 0 and np.sqrt(((rgb[ny, nx] - rgb[cy, cx]) ** 2).sum()) <= thr:
                        lab[ny, nx] = n
                        stack.append((ny, nx))
            n += 1
    return lab, n


def depth_map(lab):
    """1 on a region's rim, growing inwards; 99 when a region has no rim (it wraps the whole tile)."""
    d = np.zeros((S, S), int)
    rim = np.zeros((S, S), bool)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        rim |= roll(lab, dy, dx) != lab
    d[rim & (lab >= 0)] = 1
    cur = 1
    while True:
        inner = (d == 0) & (lab >= 0)
        if not inner.any():
            return d
        nb = np.zeros((S, S), bool)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb |= (roll(d, dy, dx) == cur) & (roll(lab, dy, dx) == lab)
        new = inner & nb
        if not new.any():
            d[inner] = 99
            return d
        cur += 1
        d[new] = cur


def lit_edges(lab):
    """+1 for each of the top and left sides of a pixel that borders another region, -1 for the bottom and right sides."""
    top = roll(lab, 1, 0) != lab
    left = roll(lab, 1, 1) != lab
    bot = roll(lab, -1, 0) != lab
    right = roll(lab, -1, 1) != lab
    return top.astype(float) + left - bot - right


def draw_cracks(rng, lab, depth, body, count):
    """Short dark cracks wandering down and to the right inside body regions; returns a bool mask."""
    out = np.zeros((S, S), bool)
    n = int(rng.poisson(count))
    ys, xs = np.where(body & (depth == 1))
    if len(ys) == 0:
        return out
    for _ in range(n):
        i = int(rng.integers(len(ys)))
        y, x = int(ys[i]), int(xs[i])
        home = lab[y, x]
        for _step in range(int(rng.integers(3, 7))):
            if lab[y % S, x % S] != home:
                break
            out[y % S, x % S] = True
            r = rng.random()
            if r < 0.4:
                y += 1
            elif r < 0.7:
                x += 1
            elif r < 0.9:
                y += 1
                x += 1
            else:
                y += 1
                x -= 1
    return out


def densify(rgba, name, rec, protect=None):
    """rgba: uint8 (16,16,4).  rec: merged recipe dict.  protect: bool mask of pixels that must stay as they are.

    Pass 2 model: the face is a set of regions (bricks, planks, facets, strokes).  Each region gets its own tone offset, a lit
    top-left and shaded bottom-right rim, and the material grain; thin strokes are treated like material (tones, gaps, chips)
    instead of outline; edges chip and cracks appear.  Pass-1 families (rec['v1']) keep the earlier engine."""
    if rec.get("v1"):
        return densify_v1(rgba, name, rec, protect)
    rng = np.random.default_rng(seed_of(name))
    mask = (rgba[..., 3] > 0).astype(float)
    rgb0 = rgba[..., :3].astype(float)
    ok = mask > 0
    if mask.sum() < 20:
        return rgba
    prot = np.zeros((S, S), bool) if protect is None else protect
    L0 = lum(rgb0)
    cls = split_ore(rgb0, mask).astype(int) if rec.get("ore") else None

    # 1. regions
    lab, nreg = components(rgb0, mask, rec["link"])
    if cls is not None:  # ore and host never share a region
        lab, nreg = components(rgb0 + cls[..., None] * 400.0, mask, rec["link"])
    depth = depth_map(lab)
    area = np.bincount(lab[ok], minlength=nreg).astype(float)
    maxd = np.zeros(nreg)
    for r in range(nreg):
        maxd[r] = depth[lab == r].max()
    body_r = (maxd >= 2) & (area >= 8)
    line_r = (maxd == 1) & (area >= 3)
    body = np.zeros((S, S), bool)
    line = np.zeros((S, S), bool)
    body[ok] = body_r[lab[ok]]
    line[ok] = line_r[lab[ok]]
    cst = contrast(L0, mask, cls)
    sline = line & (cst >= 20)  # strokes with real contrast: only those may gap or fade (faint ones would vanish)
    c85 = float(np.percentile(cst[ok], 85))

    # 2. tame (as pass 1)
    rgb = rgb0.copy()
    if rec["tame"] > 0:
        mean = local_stats(rgb0, mask, cls=cls)
        dev = np.abs(lum(mean) - L0)
        g0, g1 = rec["gate"]
        t = rec["tame"] * np.clip(1.0 - (dev - g0) / (g1 - g0), 0, 1)
        rgb = rgb0 + (mean - rgb0) * t[..., None]

    # 3. wear: strokes break up (gaps) and bodies chip along strokes; both swap in the neighbouring region's colour
    if rec["gap"] or rec["chip"]:
        new = rgb.copy()
        taken = np.zeros(nreg)
        for y in range(S):
            for x in range(S):
                if not ok[y, x] or prot[y, x]:
                    continue
                r = lab[y, x]
                nbs = [((y + dy) % S, (x + dx) % S) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))]
                if sline[y, x] and rec["gap"] and rng.random() < rec["gap"] and taken[r] < max(1, 0.18 * area[r]) and area[r] >= 6:
                    cand = [q for q in nbs if body[q] and not prot[q]]
                    if cand:
                        q = cand[int(rng.integers(len(cand)))]
                        new[y, x] = rgb[q]
                        taken[r] += 1
                elif body[y, x] and depth[y, x] == 1 and rec["chip"] and rng.random() < rec["chip"]:
                    cand = [q for q in nbs if line[q] and not prot[q]]
                    if cand:
                        q = cand[int(rng.integers(len(cand)))]
                        new[y, x] = rgb[q]
        rgb = new
    if rec["fade"]:
        # worn paint: strokes lose contrast in patches that do not line up with the 16 px period, so the motif does not stamp
        # the same way in every cell
        field = vn(rng, 3, 3) + 0.7 * vn(rng, 5, 4, XX + 1.5, YY + 3.0)
        f = np.clip((field - 0.15) * rec["fade"], 0, 0.5)
        mean_b = local_stats(rgb0, mask * body, sigma_l=200.0)
        pull = np.where(sline & ~prot, f, 0.0)[..., None]
        rgb = rgb + (mean_b - rgb) * pull
    L = lum(rgb)
    flat = same_frac(rgb0, mask)

    # 4. amplitude: strokes take the grain as well, only a touch gentler
    amp = (0.55 + rec["flatboost"] * flat * 0.9 + 0.2) * np.where(line, 0.85, 1.0)

    # 5. noise field in tone steps (coarse, fine, material grain, white, and a break-up layer that does not line up with the motif)
    n = (rec["coarse"] * vn(rng, 4, 4) + rec["fine"] * vn(rng, 8, 8, XX, YY) * 0.9 + rec["grain"] * grain_field(rec["kind"], rng, rgb, mask, L)
         + rec["white"] * rng.uniform(-1, 1, (S, S)) + rec["breakup"] * (vn(rng, 3, 3) + 0.6 * vn(rng, 5, 5, XX + 2.5, YY + 1.5)))
    n = (n - n.mean()) / max(n.std(), 1e-6)
    d0 = n * amp

    # 6. region terms: own tone per region, lit top-left rim, shaded bottom-right rim
    cell = np.zeros(nreg)
    if rec["cell"]:
        for r in range(nreg):
            if body_r[r]:
                cell[r] = np.clip(rng.normal(0, 0.8), -1.7, 1.7) * rec["cell"]
            elif line_r[r]:
                cell[r] = np.clip(rng.normal(0, 0.5), -1.0, 1.0) * rec["cell"]
        bodies = np.where(body_r)[0]
        if len(bodies) >= 2:
            cell[bodies] -= np.average(cell[bodies], weights=area[bodies])
        elif len(bodies) == 1:
            cell[bodies] = 0.0
        cell = np.round(cell * 2) / 2
    cell_term = np.zeros((S, S))
    cell_term[ok] = cell[lab[ok]]
    cell_term = cell_term * np.minimum(1.0, 10.0 / np.maximum(np.minimum(np.maximum(rec['unit'][0], rec['unit'][1] * L0), 15.0), 1.0))  # a region offset is never more than about 10 L per step
    bev = np.zeros((S, S))
    if rec["bevel"]:
        sized = (area >= 5)
        hl = np.clip(lit_edges(lab), -1.5, 1.5)
        bev = rec["bevel"] * hl * np.where(ok, sized[np.maximum(lab, 0)], False) * np.where(line, 0.8, 1.0)

    ore_term = 0.0
    ore_scale = None
    if cls is not None:
        ore = cls == 1
        ore_scale = np.where(ore, 0.7, 1.0)
        lit = np.zeros((S, S))
        for dy, dx, sg_ in ((1, 0, 1), (0, 1, 1), (-1, 0, -1), (0, -1, -1)):
            lit += sg_ * (roll(cls, dy, dx) == 0)
        ore_term = np.where(ore, np.clip(lit, -1, 1) * 1.0, 0.0)
        sh = ((roll(cls, 1, 0) == 1) | (roll(cls, 0, 1) == 1)) & ~ore
        ore_term = ore_term - sh * 0.8

    crack = np.zeros((S, S), bool)
    if rec["crack"]:
        crack = draw_cracks(rng, lab, depth, body, rec["crack"]) & ~prot

    sp = rng.uniform(0, 1, (S, S))
    sg = rng.choice([-1.0, 1.0], (S, S))
    spk = np.where(sp < rec["speck"], sg * rng.uniform(1.6, 2.6, (S, S)), 0.0)

    U = np.minimum(np.maximum(rec["unit"][0], rec["unit"][1] * L), 15.0)
    U = np.minimum(U, max(6.5, 0.5 * c85))  # a tone step never exceeds half the face's own structure contrast
    meanL = L0[ok].mean()
    lift_abs = float(np.clip(rec["dark_to"] - meanL, 0, 8)) if rec["dark_to"] else 0.0
    rec = dict(rec)
    rec["lift"] = max(rec["lift"], float(np.clip((45.0 - meanL) / 60.0, 0, 0.3)))
    p_lo, p_hi = np.percentile(L0[ok], [4, 97])
    lo_map = np.minimum(p_lo - 5.0, L0 - 9.0) + lift_abs * 0.5
    hi_map = np.maximum(p_hi + 9.0, L0 + 11.0) + lift_abs
    n_orig = len({tuple(x) for x in rgb0[ok].astype(int)})
    maxc = max(rec["maxc"], n_orig + 1)
    kmax = np.where(line, 2.0, rec["steps"] + 1.0)
    best = None
    # faces with a real stroke layout (brick mortar, runes) cap the gain by their own structure contrast so the layout stays readable
    gmax = float(np.clip(0.7 + c85 / 45.0, 0.9, 1.8)) if sline.sum() >= 12 else 1.8
    for gain in np.arange(0.8, gmax + 0.01, 0.1):
        d = d0 * rec["sigma"] * gain
        if ore_scale is not None:
            d = d * ore_scale
        d = d + cell_term + bev + ore_term + spk - crack * 2.3
        k = np.clip(np.round(d), -kmax, kmax)
        dl = np.where(k > 0, k * U * (1.0 + rec["lift"]), k * U * (1.0 - rec["lift"])) + lift_abs
        out = shade(rgb, dl)
        out = clamp_range(out, lo_map, hi_map)
        out = np.where(prot[..., None], rgb0, out)
        out = np.where(mask[..., None] > 0, out, rgb0)
        out = np.round(out)
        best = limit_colours(out, mask, rgb0, maxc, (6.0, 0.05))
        if grain_of(best, ok) >= rec["target"] and mad_of(best, rgb0, ok & ~prot) >= rec["mad"]:
            break
    res = rgba.copy()
    res[..., :3] = best.astype(np.uint8)
    return res


def mad_of(rgb, base, ok):
    """Mean absolute luminance difference between a result and its base over the given pixels (the 'is it visible' metric)."""
    if not ok.any():
        return 0.0
    return float(np.abs(lum(rgb.astype(float)) - lum(base.astype(float)))[ok].mean())


def clamp_range(rgb, lo, hi):
    """Keep each pixel's luminance in [lo, hi] by sliding it along the grey axis (hue and saturation barely move)."""
    L = lum(rgb)
    shift = np.where(L > hi, hi - L, np.where(L < lo, lo - L, 0.0))
    return np.clip(rgb + shift[..., None], 0, 255)


def grain_of(rgb, ok):
    """Mean absolute luminance step between neighbouring pixels, ignoring outline-sized jumps (> 30)."""
    L = lum(rgb.astype(float))
    tot = 0.0
    n = 0
    for dy, dx in ((0, 1), (1, 0)):
        d = np.abs(L - np.roll(np.roll(L, -dy, 0), -dx, 1))
        both = ok & np.roll(np.roll(ok, -dy, 0), -dx, 1)
        sel = both & (d <= 30)
        tot += d[sel].sum()
        n += sel.sum()
    return tot / max(n, 1)


def limit_colours(out, mask, rgb0, maxc, rec_tol=(9.0, 0.10)):
    """Merge the least used tone into its nearest neighbour while there are more than maxc colours, but only when the two are
    close (so accents such as glowing seams or gold inlays are never absorbed by the dominant rock)."""
    m = (mask.reshape(-1) > 0)
    flat_ = out.reshape(-1, 3).copy()
    while True:
        cols, inv, cnt = np.unique(flat_[m], axis=0, return_inverse=True, return_counts=True)
        if len(cols) <= maxc:
            break
        inv = inv.ravel()
        order = np.argsort(cnt)
        merged = False
        for i in order:
            d = np.sqrt(((cols - cols[i]) ** 2).sum(1))
            d[i] = 1e9
            j = int(np.argmin(d))
            tol = rec_tol[0] + rec_tol[1] * float(lum(cols[i]))
            if d[j] <= tol:
                sel = np.where(m)[0][inv == i]
                flat_[sel] = cols[j]
                merged = True
                break
        if not merged:
            break
    return flat_.reshape(out.shape)


# ======================================================================== metrics (the target of the pass)
def metrics(rgba):
    a = rgba[..., :3].astype(int)
    L = lum(a.astype(float))
    c = a[1:-1, 1:-1]
    eq = np.all(c == a[:-2, 1:-1], -1) & np.all(c == a[2:, 1:-1], -1) & np.all(c == a[1:-1, :-2], -1) & np.all(c == a[1:-1, 2:], -1)
    d = np.concatenate([np.abs(L[:, 1:] - L[:, :-1]).ravel(), np.abs(L[1:] - L[:-1]).ravel()])
    q = (L // 12).astype(int)
    pats = {tuple(q[y - 1:y + 2, x - 1:x + 2].ravel()) for y in range(1, S - 1) for x in range(1, S - 1)}
    gr = grain_of(a.astype(float), np.ones((S, S), bool))
    return dict(grain=float(gr), flat=float(eq.mean()), micro=float(((d >= 1.5) & (d <= 30)).mean()), strong=float((d > 45).mean()),
                ncol=len({tuple(x) for x in a.reshape(-1, 3)}), pats=len(pats) / ((S - 2) ** 2), std=float(L.std()))


# ======================================================================== file level
def sha(p):
    return hashlib.sha1(Path(p).read_bytes()).hexdigest()


def eligible(path):
    """Opaque or leaf-like 16x16 block faces only; animated strips, sprites and masks are left alone."""
    name = path.stem
    if recipe_for(name) is None:
        return None
    if path.with_suffix(".png.mcmeta").exists() or Path(str(path) + ".mcmeta").exists():
        return None
    im = Image.open(path)
    if im.size != (S, S):
        return None
    a = np.array(im.convert("RGBA"))
    opaque = a[..., 3] == 255
    cover = (a[..., 3] > 0).mean()
    if opaque.all():
        return a
    # leaf-like cutouts: mostly solid, binary alpha
    if cover >= 0.5 and set(np.unique(a[..., 3])) <= {0, 255} and re.search(r"leaves|door|trapdoor", name):
        return a
    return None


def merged_recipe(name):
    rec, over = recipe_for(name)
    m = dict(BASE_RECIPE)
    m.update(RECIPES[rec])
    m.update(over)
    return rec, m


def glow_mask(path):
    g = path.with_name(path.stem + "_glow.png")
    if g.exists():
        ga = np.array(Image.open(g).convert("RGBA"))
        if ga.shape[:2] == (S, S):
            return ga[..., 3] > 0
    return None


def _save(arr, ref, dest):
    """Write RGBA array, keeping the base file's colour mode (opaque RGB stays RGB)."""
    im = Image.fromarray(arr)
    if Image.open(ref).mode == "RGB" and (arr[..., 3] == 255).all():
        im = im.convert("RGB")
    im.save(dest)


def process(path, src=None):
    """Return the densified RGBA array for texture `path`, reading pixels from `src` (defaults to path)."""
    rec_name, rec = merged_recipe(path.stem)
    a = np.array(Image.open(src or path).convert("RGBA"))
    import clean  # noqa: PLC0415 (clean imports this module)
    return clean.clean_face(a, path.stem, rec_name, None, glow_mask(path))


def stems_to_do(names):
    paths = [BLOCK / f"{n}.png" for n in names] if names else sorted(BLOCK.glob("*.png"))
    return [p for p in paths if p.exists() and eligible(p) is not None]


def restore():
    """Put the untouched base textures back (run before the generators so none of them reads a densified face)."""
    n = 0
    for b in sorted(BASE.glob("*.png")):
        shutil.copyfile(b, BLOCK / b.name)
        n += 1
    print(f"density: restored {n} base textures")


def apply(names, force=False, out=None):
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    for stale in [k for k in manifest if recipe_for(k) is None]:  # finished art (tools/masonry.py) is not tracked
        del manifest[stale]
    done = skipped = 0
    for p in stems_to_do(names):
        ent = manifest.get(p.stem)
        cur = sha(p)
        if out is not None:  # dry run into a folder, derived from the stored base when there is one
            src = BASE / p.name if (BASE / p.name).exists() else p
            out.mkdir(parents=True, exist_ok=True)
            _save(process(p, src), src or p, out / p.name)
            done += 1
            continue
        if ent and ent["out"] == cur and not force:
            skipped += 1
            continue
        if force and (BASE / p.name).exists():
            pass  # re-derive from the stored base
        else:  # a fresh base: first run, or a generator just rewrote the file
            BASE.mkdir(exist_ok=True)
            shutil.copyfile(p, BASE / p.name)
        res = process(p, BASE / p.name)
        _save(res, BASE / p.name, p)
        manifest[p.stem] = {"base": sha(BASE / p.name), "out": sha(p)}
        done += 1
    if out is None:
        MANIFEST.write_text(json.dumps(manifest, indent=0, sort_keys=True) + "\n")
    print(f"density: {done} densified, {skipped} already up to date")


def vanilla_jar():
    cands = sorted((ROOT / "build/moddev/artifacts").glob("minecraft-patched-*-merged.jar"))
    return cands[-1] if cands else None


def report(jar, after_dir=None):
    """Median / p25 / p75 of the density metrics: vanilla block textures, ours before (density_base) and after (current)."""
    import io
    import zipfile

    def stats(items):
        keys = ["grain", "flat", "micro", "strong", "pats", "ncol"]
        rows = {}
        for k in keys:
            v = np.array([m[k] for m in items])
            rows[k] = (np.percentile(v, 25), np.median(v), np.percentile(v, 75))
        return rows

    van = []
    if jar:
        with zipfile.ZipFile(jar) as z:
            for n in z.namelist():
                if n.startswith("assets/minecraft/textures/block/") and n.endswith(".png"):
                    im = Image.open(io.BytesIO(z.read(n))).convert("RGBA")
                    if im.size == (S, S) and (np.array(im)[..., 3] == 255).all():
                        van.append(metrics(np.array(im)))
    before, after, fam = [], [], {}
    for p in stems_to_do([]):
        b = BASE / p.name
        bi = np.array(Image.open(b if b.exists() else p).convert("RGBA"))
        ai = np.array(Image.open((after_dir / p.name) if after_dir else p).convert("RGBA"))
        before.append(metrics(bi))
        m = metrics(ai)
        m["mad"] = mad_of(ai[..., :3], bi[..., :3], ai[..., 3] > 0)
        after.append(m)
        fam.setdefault(recipe_for(p.stem)[0], []).append((metrics(bi), m))
    print(f"{'metric':8s} {'vanilla p25/med/p75':>26s} {'ours before':>26s} {'ours after':>26s}   (n vanilla {len(van)}, ours {len(after)})")
    sv, sb, sa = (stats(x) if x else None for x in (van, before, after))
    for k in ["grain", "flat", "micro", "strong", "pats", "ncol"]:
        f = lambda t: "%7.3f %7.3f %7.3f" % t if t else "-"
        print(f"{k:8s} {f(sv[k]) if sv else '-':>26s} {f(sb[k]):>26s} {f(sa[k]):>26s}")
    print("mean abs luminance difference before -> after (MAD), all faces: median %.1f, p25 %.1f" % (np.median([m["mad"] for m in after]), np.percentile([m["mad"] for m in after], 25)))
    print(f"{'family':13s} {'n':>3s} {'MAD med':>8s} {'MAD min':>8s} {'grain b->a':>12s} {'ncol a':>6s}")
    for k, v in sorted(fam.items()):
        print(f"{k:13s} {len(v):3d} {np.median([a['mad'] for _, a in v]):8.1f} {min(a['mad'] for _, a in v):8.1f} {np.median([b['grain'] for b, _ in v]):5.1f} -> {np.median([a['grain'] for _, a in v]):4.1f} {np.median([a['ncol'] for _, a in v]):6.0f}")


def sheet(path, names, cols=4, scale=6, after_dir=None):
    """BEFORE | AFTER pairs (from density_base and the current texture) in a grid; reads only."""
    from PIL import ImageDraw
    items = [p for p in stems_to_do(names) if (BASE / p.name).exists()]
    sz = S * scale
    rows = (len(items) + cols - 1) // cols
    im = Image.new("RGBA", (cols * (2 * sz + 20) + 8, rows * (sz + 22) + 8), (40, 40, 44, 255))
    d = ImageDraw.Draw(im)
    for i, p in enumerate(items):
        x = 8 + (i % cols) * (2 * sz + 20)
        y = 8 + (i // cols) * (sz + 22)
        for j, f in enumerate((BASE / p.name, (after_dir / p.name) if after_dir else p)):
            t = Image.open(f).convert("RGBA").resize((sz, sz), Image.NEAREST)
            bg = Image.new("RGBA", (sz, sz), (139, 139, 139, 255))
            bg.alpha_composite(t)
            im.alpha_composite(bg, (x + j * (sz + 2), y))
        d.text((x, y + sz + 2), p.stem[:34], fill=(255, 255, 255, 255))
    im.convert("RGB").save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--force", action="store_true", help="re-derive every texture from density_base (use after tuning a recipe)")
    ap.add_argument("--restore", action="store_true", help="copy the untouched bases back over the densified textures")
    ap.add_argument("--report", action="store_true", help="print the vanilla / before / after metric table")
    ap.add_argument("--sheet", type=Path, help="write a BEFORE | AFTER contact sheet of the named textures (or all) and exit")
    ap.add_argument("--after", type=Path, help="with --report or --sheet: read the AFTER faces from this folder (review before applying)")
    ap.add_argument("--jar", type=Path, help="merged Minecraft jar for --report (default: the dev jar under build/moddev)")
    args = ap.parse_args()
    if args.sheet:
        sheet(args.sheet, args.names, after_dir=args.after)
    elif args.restore:
        restore()
    elif args.report:
        report(args.jar or vanilla_jar(), args.after)
    else:
        apply(args.names, args.force, args.out)


if __name__ == "__main__":
    main()
