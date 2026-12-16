"""Approximate block light of a structure template, for the interior audit and the furnishing engine.

Emitters are read from the Java catalogues (Decor / HallPieces / Salon props carry a light level) plus the vanilla table below. Light
spreads one level less per step through every cell that is not an opaque full cube, exactly like Minecraft's block light (sky light is
left out on purpose: mobs spawn in the dark of the night too). The result is an approximation: partial blocks (stairs, slabs) let light
through here, which they mostly do in the game.

    from lightmap import block_light
    light = block_light(grid, names, props)      # uint8 array [x, y, z], 0..15
"""
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / 'src/main/java/br/noctis'

VANILLA = {'lantern': 15, 'soul_lantern': 10, 'torch': 14, 'wall_torch': 14, 'soul_torch': 10, 'soul_wall_torch': 10, 'glowstone': 15, 'sea_lantern': 15,
           'shroomlight': 15, 'jack_o_lantern': 15, 'redstone_lamp': 15, 'end_rod': 14, 'lava': 15, 'fire': 15, 'campfire': 15, 'soul_campfire': 10,
           'magma_block': 3, 'furnace': 13, 'blast_furnace': 13, 'smoker': 13, 'lava_cauldron': 15, 'beacon': 15, 'froglight': 15, 'crying_obsidian': 10,
           'enchanting_table': 7, 'brewing_stand': 1, 'candle': 3, 'respawn_anchor': 15, 'conduit': 15, 'ochre_froglight': 15, 'verdant_froglight': 15,
           'pearlescent_froglight': 15, 'sculk_catalyst': 6, 'amethyst_cluster': 5, 'glow_lichen': 7, 'redstone_torch': 7}
NEEDS_LIT = {'furnace', 'blast_furnace', 'smoker', 'campfire', 'soul_campfire', 'redstone_lamp', 'redstone_torch', 'candle'}
OPAQUE_NAME = re.compile(r'(_planks|_log$|_wood$|stone|bricks|_block$|cobblestone|dirt|^sand$|_sand$|gravel|slate|concrete|wool|terracotta|_ore$|basalt|deepslate|'
                         r'obsidian|quartz|plaster|ashlar|masonry|moss_block|_stem$|_hyphae$|netherrack|_tiles$|^bricks$|mud|clay|podzol|grass_block|mycelium|'
                         r'sandstone|_bricks$|tent_roof|thatch)')
NOT_OPAQUE = re.compile(r'(stairs|slab|_wall$|fence|door|glass|pane|bars|leaves|trapdoor|lantern|chain|carpet|rug|candle|_sign|banner|button|plate|'
                        r'torch|rail|ladder|vine|head|skull|campfire|lamp$|chandelier|sconce|cauldron|stonecutter|grindstone|anvil|lectern|loom|'
                        r'scaffolding|cobweb|water|lava|ice$|honey|slime|bell|brewing|enchanting|bed$|pot$|flower)')
AIRISH = {'air', 'cave_air', 'void_air', 'structure_void', 'jigsaw'}

_noctis = {}


def noctis_lights():
    """Noctis prop id -> light level, from Decor.prop(...), Salon.add(...) and the crypt and gore catalogues."""
    if _noctis:
        return _noctis
    pats = [re.compile(r'prop\("(\w+)",\s*(-?\d+),\s*(\d+),'), re.compile(r'Salon\.add\("(\w+)",\s*Salon\.Kind\.(\w+),\s*(\d+),'),
            re.compile(r'Gore\.add\("(\w+)",\s*\w+\.Kind\.\w+,\s*(\d+),'), re.compile(r'Crypt\.add\("(\w+)",\s*[\w.]+,\s*(\d+),')]
    for f in JAVA.glob('*.java'):
        try:
            text = f.read_text(encoding='utf-8')
        except OSError:
            continue
        for m in pats[0].finditer(text):
            _noctis[m.group(1)] = max(_noctis.get(m.group(1), 0), int(m.group(3)))
        for m in pats[1].finditer(text):
            _noctis[m.group(1)] = max(_noctis.get(m.group(1), 0), int(m.group(3)))
        for m in pats[2].finditer(text):
            _noctis[m.group(1)] = max(_noctis.get(m.group(1), 0), int(m.group(2)))
        for m in pats[3].finditer(text):
            _noctis[m.group(1)] = max(_noctis.get(m.group(1), 0), int(m.group(2)))
    for k in ('chandelier', 'antler_chandelier', 'crimson_chandelier'):
        _noctis[k] = max(_noctis.get(k, 0), 15)
    for k in ('hunter_brazier', 'blood_brazier', 'bone_campfire', 'salt_lantern', 'bloodfire_brazier'):
        _noctis.setdefault(k, 15)
    return _noctis


def emission(name, p, lit_pieces=None):
    """Light a block of this name and state gives off."""
    if name in VANILLA:
        base = VANILLA[name]
        if name in NEEDS_LIT and p.get('lit', 'true') != 'true':
            return 0
        if name == 'candle':
            return 3 * int(p.get('candles', '1'))
        return base
    if name.endswith('_candle') and p.get('lit') == 'true':
        return 3 * int(p.get('candles', '1'))
    lv = noctis_lights().get(name)
    if lv:
        if p.get('lit') == 'false':
            return 0
        return lv
    if 'lantern' in name or 'brazier' in name or 'chandelier' in name or 'campfire' in name:
        return 15 if p.get('lit', 'true') != 'false' else 0
    return 0


def block_light(grid, names, props):
    """Block light [x, y, z] (0..15) of a template given as (grid, names, props) from audit_interiors."""
    sx, sy, sz = grid.shape
    em = np.array([emission(n, p) for n, p in zip(names, props)] + [0], dtype=np.int16)
    opaque = np.array([bool(OPAQUE_NAME.search(n)) and not NOT_OPAQUE.search(n) and n not in AIRISH for n in names] + [False])
    g = np.where(grid < 0, len(names), grid)
    light = em[g].astype(np.int16)
    block = opaque[g]
    for _ in range(15):
        best = np.zeros_like(light)
        for ax in range(3):
            for sh in (1, -1):
                s = np.roll(light, sh, axis=ax)
                if sh == 1:
                    sl = [slice(None)] * 3
                    sl[ax] = 0
                    s[tuple(sl)] = 0
                else:
                    sl = [slice(None)] * 3
                    sl[ax] = -1
                    s[tuple(sl)] = 0
                best = np.maximum(best, s)
        spread = np.where(block, 0, np.maximum(best - 1, 0))
        # an opaque cell is lit by its neighbours but does not pass the light on
        new = np.maximum(light, spread)
        if (new == light).all():
            break
        light = new
    return light.astype(np.uint8)
