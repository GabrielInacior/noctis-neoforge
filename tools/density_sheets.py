"""Review sheets for the block texture density pass (tools/density.py): tiled walls next to the closest vanilla block.

    python tools/density_sheets.py walls OUT.png [names...]    6x6 wall at 3x plus 1x thumbnails: BEFORE | AFTER | vanilla
    python tools/density_sheets.py zoom  OUT.png [names...]    4x4 wall at 8x: BEFORE | AFTER | vanilla
    python tools/density_sheets.py faces OUT.png [names...]    single faces at 8x, same columns
    options: --after DIR  read the AFTER faces from DIR instead of the resources (for review before applying)

BEFORE is tools/density_base, AFTER the current resources (or --after), vanilla comes from the merged dev jar.
Repetition of a big motif is what you see in the game, so judge the walls, not only single faces.
"""
import argparse
import io
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "tools/density_base"
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"

# our block -> closest vanilla material
VANILLA = {
    "dawn_bricks": "stone_bricks", "bjorn_bricks": "stone_bricks", "crypt_stone": "stone_bricks", "hollowstone_bricks": "stone_bricks",
    "vesper_bricks": "bricks", "bloodcoral_rock_bricks": "bricks", "amber_masonry": "bricks", "nightblade_bricks": "polished_blackstone_bricks",
    "cinderslate_bricks": "polished_blackstone_bricks", "catacomb_slate_bricks": "deepslate_bricks", "vesper_shingle": "deepslate_tiles",
    "frost_shingle": "deepslate_tiles", "cinderwood_planks": "dark_oak_planks", "bonewood_planks": "birch_planks", "mournwood_planks": "spruce_planks",
    "bonewood_log": "birch_log", "cinderwood_log": "dark_oak_log", "thornwood_log": "oak_log", "frostpine_log": "spruce_log",
    "flesh_block": "netherrack", "sinew_block": "netherrack", "abyssal_slate": "deepslate", "catacomb_slate": "deepslate",
    "nightstone": "blackstone", "abyssal_iron_ore": "deepslate_iron_ore", "silver_ore": "iron_ore", "moonsteel_ore": "iron_ore",
    "abyssal_gold_ore": "deepslate_gold_ore", "abyssal_diamond_ore": "deepslate_diamond_ore", "sunstone_ore": "gold_ore", "deepslate_sunstone_ore": "deepslate_gold_ore",
    "deepslate_silver_ore": "deepslate_iron_ore", "deepslate_moonsteel_ore": "deepslate_iron_ore", "deepslate_bloodstone_ore": "deepslate_redstone_ore", "bloodstone_ore": "redstone_ore",
    "bone_sand": "sand", "dune_sand": "sand", "charnel_loam": "dirt", "pale_loam": "coarse_dirt", "pale_sod": "grass_block_top",
    "moonsteel_block": "iron_block", "silver_block": "iron_block", "ember_crystal_block": "amethyst_block", "void_crystal_block": "amethyst_block",
    "ashen_basalt": "basalt_side", "salon_ashen_carpet": "white_wool", "rime_snow_block": "snow", "bone_mass": "bone_block_side",
    "thornwood_leaves": "oak_leaves", "crypt_slab": "stone_bricks", "decor_granite": "granite",
}
DEFAULT = ["dawn_bricks", "bjorn_bricks", "cinderslate_bricks", "cinderwood_planks", "crypt_stone", "flesh_block", "ember_crystal_block",
           "vesper_shingle", "abyssal_slate", "moonsteel_block", "sinew_block", "catacomb_slate_bricks", "bonewood_log", "bone_sand",
           "abyssal_iron_ore", "charnel_loam", "pale_sod", "ashen_basalt"]


def vanilla_tile(name):
    cands = sorted((ROOT / "build/moddev/artifacts").glob("minecraft-patched-*-merged.jar"))
    with zipfile.ZipFile(cands[-1]) as z:
        im = Image.open(io.BytesIO(z.read(f"assets/minecraft/textures/block/{name}.png"))).convert("RGBA")
    return im.crop((0, 0, 16, 16))


def tile_of(path):
    im = Image.open(path).convert("RGBA")
    return im.crop((0, 0, 16, 16))


def wall(tile, n, scale):
    im = Image.new("RGBA", (16 * n, 16 * n))
    for y in range(n):
        for x in range(n):
            im.paste(tile, (16 * x, 16 * y))
    bg = Image.new("RGBA", im.size, (139, 139, 139, 255))
    bg.alpha_composite(im)
    return bg.resize((im.width * scale, im.height * scale), Image.NEAREST)


def sources(name, after):
    return [tile_of(BASE / f"{name}.png"), tile_of((after or BLOCK) / f"{name}.png"), vanilla_tile(VANILLA.get(name, "stone"))]


def render(kind, names, out, after):
    names = names or DEFAULT
    pad = 8
    if kind == "walls":
        w3, w1 = 6 * 16 * 3, 6 * 16
        W = 3 * (w3 + pad) + w1 + pad * 2
        H = len(names) * (w3 + 18 + pad) + pad
        im = Image.new("RGB", (W, H), (40, 40, 44))
        d = ImageDraw.Draw(im)
        for i, n in enumerate(names):
            y = pad + i * (w3 + 18 + pad)
            t = sources(n, after)
            for j, tl in enumerate(t):
                im.paste(wall(tl, 6, 3).convert("RGB"), (pad + j * (w3 + pad), y))
                im.paste(wall(tl, 6, 1).convert("RGB"), (pad + 3 * (w3 + pad), y + j * (w1 + 4)))
            d.text((pad, y + w3 + 3), f"{n}   (BEFORE | AFTER | {VANILLA.get(n, 'stone')})", fill=(255, 255, 255))
    elif kind == "zoom":
        w = 4 * 16 * 8
        im = Image.new("RGB", (3 * (w + pad) + pad, len(names) * (w + 18 + pad) + pad), (40, 40, 44))
        d = ImageDraw.Draw(im)
        for i, n in enumerate(names):
            y = pad + i * (w + 18 + pad)
            for j, tl in enumerate(sources(n, after)):
                im.paste(wall(tl, 4, 8).convert("RGB"), (pad + j * (w + pad), y))
            d.text((pad, y + w + 3), f"{n}   (BEFORE | AFTER | {VANILLA.get(n, 'stone')})", fill=(255, 255, 255))
    else:
        w = 16 * 8
        cols = 2
        rows = (len(names) + cols - 1) // cols
        cw = 3 * (w + 4) + 10
        im = Image.new("RGB", (cols * cw + pad, rows * (w + 18 + pad) + pad), (40, 40, 44))
        d = ImageDraw.Draw(im)
        for i, n in enumerate(names):
            x0 = pad + (i % cols) * cw
            y = pad + (i // cols) * (w + 18 + pad)
            for j, tl in enumerate(sources(n, after)):
                im.paste(wall(tl, 1, 8).convert("RGB"), (x0 + j * (w + 4), y))
            d.text((x0, y + w + 3), f"{n}   (vs {VANILLA.get(n, 'stone')})", fill=(255, 255, 255))
    im.save(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["walls", "zoom", "faces"])
    ap.add_argument("out", type=Path)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--after", type=Path)
    a = ap.parse_args()
    render(a.kind, a.names, a.out, a.after)
