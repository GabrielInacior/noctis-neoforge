"""Audit sheets for the final block and icon passes: ours next to the real vanilla sprite, tiled the same way.

    python tools/final_sheets.py blocks OUT.png name[:vanilla+vanilla2] ... [--before] [--src DIR] [--cols N] [--scale N] [--wall N]
    python tools/final_sheets.py faces  OUT.png name[:vanilla] ...          single faces at 8x (before | after | vanilla)
    python tools/final_sheets.py icons  OUT.png name[:vanilla] ... [--src DIR]   items at 1x on inventory grey and at 8x

`blocks` draws, for every name, our N x N wall and the vanilla wall at the same scale (vanilla on the right; with --before the
untouched art of tools/density_base sits in the middle). The vanilla texture comes from the merged dev jar. Without a `:vanilla`
suffix the name is looked up in `guess()` (a regex table of families). Judge walls and the 1x strip, never one face alone.
"""
import argparse
import io
import re
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
BASE = ROOT / "tools/density_base"
GREY = (139, 139, 139, 255)

# (regex on our stem, vanilla block or item). First match wins.
GUESS = [
    (r"_log_top$", "oak_log_top"), (r"^stripped_.*_log$", "stripped_oak_log"), (r"_log$", "oak_log"),
    (r"bonewood_planks", "birch_planks"), (r"mournwood_planks|frostpine_planks|rimewood_planks", "spruce_planks"), (r"cinderwood_planks|glasswillow_planks", "dark_oak_planks"),
    (r"_planks$", "oak_planks"), (r"_leaves$", "oak_leaves"),
    (r"pale_sod$|glimmer_sod$|thorn_sod$|gravemoss_sod$|dusk_sod_top|cinder_sod$|gore_sod$", "grass_block_top"),
    (r"_sod_side$|^gore_sod_side", "grass_block_side"), (r"coarse|pale_loam", "coarse_dirt"), (r"_loam$|blood_mud|charnel|char_loam", "dirt"),
    (r"_sand$", "sand"), (r"dunesandstone_bricks", "cut_sandstone"), (r"dunesandstone", "sandstone"), (r"snow", "snow"), (r"packed_sorrow|sorrow_ice", "packed_ice"), (r"wailing_ice", "blue_ice"),
    (r"basalt.*_top$", "basalt_top"), (r"polished_ashen_basalt", "polished_basalt_side"), (r"basalt", "basalt_side"),
    (r"catacomb_slate_bricks|veinrock_bricks|cinderslate_bricks|rimeslate_bricks", "deepslate_bricks"), (r"slate|veinrock|rimeslate|nightstone|hollowstone(?!_bricks)", "deepslate"),
    (r"hollowstone_bricks|mirrorstone_bricks|rosestone_bricks|saltstone_bricks|spirestone_bricks|ivorite_bricks|gravemire_bricks|gloom_bricks", "stone_bricks"),
    (r"^(mirrorstone|rosestone|saltstone|spirestone|ivorite|gravemire|decor_granite)$", "stone"),
    (r"_bricks$|_court_ashlar$", "stone_bricks"), (r"_shingle", "deepslate_tiles"), (r"_roof_trim", "dark_oak_planks"),
    (r"silver_ore", "iron_ore"), (r"sunstone_ore", "gold_ore"), (r"_ore$", "iron_ore"),
    (r"frost_tiles|sun_tiles", "deepslate_tiles"), (r"glass", "glass"), (r"lantern|lamp|candle", "sea_lantern"),
    (r"bone", "bone_block_side"), (r"flesh|sinew|pustule", "netherrack"), (r"crystal", "amethyst_block"),
    (r"carpet|rug|cloth|silk|canvas", "white_wool"), (r"_block$", "iron_block"),
]


def guess(name):
    for pat, v in GUESS:
        if re.search(pat, name):
            return v
    return "stone"


_jar = None


def jar():
    global _jar
    if _jar is None:
        cands = sorted((ROOT / "build/moddev/artifacts").glob("minecraft-patched-*-merged.jar"))
        _jar = zipfile.ZipFile(cands[-1])
    return _jar


def vanilla(kind, name):
    p = f"assets/minecraft/textures/{kind}/{name}.png"
    try:
        im = Image.open(io.BytesIO(jar().read(p))).convert("RGBA")
    except KeyError:
        im = Image.new("RGBA", (16, 16), (255, 0, 255, 255))
    im = im.crop((0, 0, 16, min(16, im.height)))
    if kind == "block" and TINT.get(name):
        r, g, b = TINT[name]
        px = im.load()
        for y in range(im.height):
            for x in range(im.width):
                p = px[x, y]
                px[x, y] = (p[0] * r // 255, p[1] * g // 255, p[2] * b // 255, p[3])
    return im


TINT = {"grass_block_top": (0x79, 0xc0, 0x5a), "oak_leaves": (0x59, 0xae, 0x30), "grass_block_side": None}


def ours(path):
    try:
        im = Image.open(path).convert("RGBA")
    except FileNotFoundError:
        return Image.new("RGBA", (16, 16), (255, 0, 255, 255))
    return im.crop((0, 0, 16, 16))


def wall(tile, n, scale):
    im = Image.new("RGBA", (16 * n, 16 * n), (0, 0, 0, 0))
    for y in range(n):
        for x in range(n):
            im.paste(tile, (16 * x, 16 * y))
    bg = Image.new("RGBA", im.size, GREY)
    bg.alpha_composite(im)
    return bg.resize((im.width * scale, im.height * scale), Image.NEAREST).convert("RGB")


def split(arg):
    n, _, v = arg.partition(":")
    return n, (v.split("+") if v else None)


def sheet_blocks(names, out, before, src, cols, scale, n):
    cell = []
    for a in names:
        nm, vs = split(a)
        vs = vs or [guess(nm)]
        tiles = []
        if before:
            tiles.append(ours(BASE / f"{nm}.png"))
        tiles.append(ours((src or BLOCK) / f"{nm}.png"))
        tiles += [vanilla("block", v) for v in vs[:2]]
        cell.append((nm, vs, tiles))
    w = 16 * n * scale
    pad = 6
    k = len(cell[0][2]) if len({len(c[2]) for c in cell}) == 1 else 3
    cw = k * (w + 3) + pad + 16 * 6
    ch = w + 36
    rows = (len(cell) + cols - 1) // cols
    im = Image.new("RGB", (cols * cw + pad, rows * ch + pad), (40, 40, 44))
    d = ImageDraw.Draw(im)
    for i, (nm, vs, tiles) in enumerate(cell):
        x0 = pad + (i % cols) * cw
        y0 = pad + (i // cols) * ch
        for j, t in enumerate(tiles):
            im.paste(wall(t, n, scale), (x0 + j * (w + 3), y0))
        # 1x strip: 6 x 6 walls stacked
        for j, t in enumerate([tiles[1 if before else 0], tiles[-1]]):
            im.paste(wall(t, 6, 1), (x0 + len(tiles) * (w + 3) + 4, y0 + j * 99))
        lab = ("before | " if before else "") + f"{nm}  | " + " + ".join(vs[:2])
        d.text((x0, y0 + w + 3), lab, fill=(255, 255, 255))
    im.save(out)


def sheet_faces(names, out, src):
    w = 128
    cols = 3
    pad = 6
    cw = 3 * (w + 3) + 10
    rows = (len(names) + cols - 1) // cols
    im = Image.new("RGB", (cols * cw + pad, rows * (w + 20) + pad), (40, 40, 44))
    d = ImageDraw.Draw(im)
    for i, a in enumerate(names):
        nm, vs = split(a)
        vs = vs or [guess(nm)]
        x0 = pad + (i % cols) * cw
        y0 = pad + (i // cols) * (w + 20)
        for j, t in enumerate([ours(BASE / f"{nm}.png" if (BASE / f"{nm}.png").exists() else BLOCK / f"{nm}.png"), ours((src or BLOCK) / f"{nm}.png"), vanilla("block", vs[0])]):
            im.paste(wall(t, 1, 8), (x0 + j * (w + 3), y0))
        d.text((x0, y0 + w + 3), f"{nm} (before | after | {vs[0]})", fill=(255, 255, 255))
    im.save(out)


def sheet_icons(names, out, src):
    pad = 6
    cell_w = 3 * 128 + 40 + 16 * 3
    cols = 2
    rows = (len(names) + cols - 1) // cols
    im = Image.new("RGB", (cols * (cell_w + 10) + pad, rows * (128 + 22) + pad), (40, 40, 44))
    d = ImageDraw.Draw(im)
    for i, a in enumerate(names):
        nm, vs = split(a)
        x0 = pad + (i % cols) * (cell_w + 10)
        y0 = pad + (i // cols) * (150)
        tiles = [ours((src or ITEM) / f"{nm}.png")] + [vanilla("item", v) for v in (vs or [])]
        for j, t in enumerate(tiles[:3]):
            bg = Image.new("RGBA", (16, 16), GREY)
            bg.alpha_composite(t)
            im.paste(bg.resize((128, 128), Image.NEAREST).convert("RGB"), (x0 + j * 131, y0))
        x1 = x0 + 3 * 131 + 4
        for j, t in enumerate(tiles[:3]):
            bg = Image.new("RGBA", (16, 16), GREY)
            bg.alpha_composite(t)
            im.paste(bg.convert("RGB"), (x1 + j * 18, y0 + 4))
        d.text((x0, y0 + 130), f"{nm} | " + " + ".join(vs or []), fill=(255, 255, 255))
    im.save(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["blocks", "faces", "icons"])
    ap.add_argument("out", type=Path)
    ap.add_argument("names", nargs="+")
    ap.add_argument("--before", action="store_true")
    ap.add_argument("--src", type=Path)
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--scale", type=int, default=3)
    ap.add_argument("--wall", type=int, default=4)
    a = ap.parse_args()
    if a.kind == "blocks":
        sheet_blocks(a.names, a.out, a.before, a.src, a.cols, a.scale, a.wall)
    elif a.kind == "faces":
        sheet_faces(a.names, a.out, a.src)
    else:
        sheet_icons(a.names, a.out, a.src)
