"""Giant dungeons, cathedrals, castles, towers and boss lairs for Noctis 0.3.

Every structure here is designed as one large composition with the architectural kit of
tools/structures.py (imported, never changed) plus the room kit below, then cut into a 3D grid of
template pieces no larger than 48 blocks on any axis. The pieces are assembled in game by the
jigsaw system: a spanning tree over the grid, one uniquely named connector pair per edge, one
template pool per piece. Connectors sit on ordinary cells of the shared face and turn back into
the block that was designed there, so the assembled structure is exactly the designed one.

Run from the repository root (after tools/crypt.py, before tools/gore_dressing.py):
    python tools/dungeons.py                  build everything, write data, review renders, gallery
    python tools/dungeons.py black_cathedral  build only these (data for these only, no gallery)
Outputs: data/noctis/structure/dungeons/<id>/<piece>.nbt, worldgen/template_pool/dungeons/<id>/...,
worldgen/structure/<id>.json, worldgen/structure_set/{giants,depths}_*.json, biome tags,
loot_table/chests/dungeons/<id>_<tier>.json, exclusion zones on the smaller structure sets, review
renders in the scratchpad (NOCTIS_DUNGEON_SCRATCH) and docs/gallery/dungeons-0.3.png.
"""
import io
import json
import math
import os
import random
import sys
from pathlib import Path

from nbtlib import Compound, List, Int, Short, Byte, Double, String, File
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as S
from structures import (T, st, stairs, slab, n, lantern, candle, stair_base, retex, rubble, put_json, render, plan, validate,
                        round_tower, pinnacle, buttress, ring_trim, pilasters, corbel_ring, tree2, overgrow, OPP, DIRS, full_cube)
import gehena_palette as GP

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
DN = RES / 'data/noctis'
W = DN / 'worldgen'
SCR = Path(os.environ.get('NOCTIS_DUNGEON_SCRATCH', ROOT / 'build/dungeon-previews'))
GAL = ROOT / 'docs/gallery'
ITEMS = {p.stem for p in (RES / 'assets/noctis/items').glob('*.json')}
TILE = 48


# ================================================================ registry and driver
REG = {}


def reg(fn, dim, biomes, mode='surface', terrain='beard_thin', group=None, faction='neutral', height=None, heightmap='WORLD_SURFACE_WG',
        lift=0, cuts=(), gehena_kit=None, gore=None):
    REG[fn.__name__] = dict(fn=fn, dim=dim, biomes=biomes, mode=mode, terrain=terrain, group=group or (('depths_' if mode == 'deep' and dim == 'overworld' else 'giants_') + dim),
                            faction=faction, height=height, heightmap=heightmap, lift=lift, cuts=cuts, kit=gehena_kit, gore=gore)




def C(k):
    return 'noctis:' + k


# ================================================================ template with dungeon furniture
class DT(T):
    """Template plus loot tiers, light-agnostic spawners, traps and statistics."""

    def __init__(s, id, sx, sy, sz, G=0, seed=1, theme=None):
        super().__init__(id, sx, sy, sz, G, seed)
        s.th = theme
        s.stats = dict(chests=0, spawners=0, traps=0)
        s.loot_tiers = set()

    def connect(s):
        """Connections for panes, bars, fences and walls; full blocks whose id ends in _wall are left alone."""
        hide = {p: k for p, k in s.b.items() if k.startswith('noctis:ossuary_wall')}
        for p in hide:
            s.b[p] = 'noctis:ossuary_bricks'
        super().connect()
        s.b.update(hide)

    def loot(s, x, y, z, tier=1, facing='north', barrel=False):
        table = f'dungeons/{s.id}_{("common", "rich", "vault")[tier - 1]}'
        s.loot_tiers.add(tier)
        if barrel:
            s.put(x, y, z, st('barrel', facing='up'))
            s.tiles[(x, y, z)] = Compound(id=String('minecraft:barrel'), LootTable=String(n('chests/' + table)))
        else:
            s.put(x, y, z, st('chest', facing=facing, type='single'))
            s.tiles[(x, y, z)] = Compound(id=String('minecraft:chest'), LootTable=String(n('chests/' + table)))
        s.stats['chests'] += 1

    def spawn(s, x, y, z, mobs=None, count=3, near=5, rng=16):
        """Spawner that ignores light (dungeons are lit to be readable) with weighted mobs."""
        mobs = mobs or s.th['mobs']
        rules = Compound(block_light_limit=Compound(min_inclusive=Int(0), max_inclusive=Int(15)),
                         sky_light_limit=Compound(min_inclusive=Int(0), max_inclusive=Int(15)))
        ids = [m if ':' in m else 'noctis:' + m for m in mobs]
        pick = ids[s.r.randrange(len(ids))]
        data = lambda m: Compound(entity=Compound(id=String(m)), custom_spawn_rules=rules)
        s.put(x, y, z, 'spawner')
        s.tiles[(x, y, z)] = Compound(
            id=String('minecraft:mob_spawner'), SpawnData=data(pick),
            SpawnPotentials=List[Compound]([Compound(weight=Int(1), data=data(m)) for m in ids]),
            Delay=Short(20), MinSpawnDelay=Short(200), MaxSpawnDelay=Short(500), SpawnCount=Short(count),
            MaxNearbyEntities=Short(near), RequiredPlayerRange=Short(rng), SpawnRange=Short(4))
        s.stats['spawners'] += 1

    def dispenser(s, x, y, z, facing, item='arrow', count=24):
        s.put(x, y, z, st('dispenser', facing=facing))
        s.tiles[(x, y, z)] = Compound(id=String('minecraft:dispenser'), Items=List[Compound](
            [Compound(Slot=Byte(i), id=String('minecraft:' + item), count=Int(1 if 'bucket' in item else count if item == 'arrow' else 8)) for i in range(3)]))

    def arrow_trap(s, x, y, z, wall_dir, item='arrow', plate='stone_pressure_plate'):
        """Pressure plate on floor cell (x, y, z) beside a wall; the dispenser in the wall fires across it."""
        dx, dz = DIRS[wall_dir]
        s.put(x, y, z, plate)
        s.dispenser(x + dx, y, z + dz, OPP[wall_dir], item)
        s.stats['traps'] += 1


# ================================================================ themes
def mix(*pairs):
    out = []
    for k, w in pairs:
        out += [k] * w
    return out


TH = {
    'catacomb': dict(wall=mix(('deepslate_bricks', 6), ('cracked_deepslate_bricks', 3), ('deepslate_tiles', 2), ('cobbled_deepslate', 1)),
                     trim='polished_deepslate', floor=mix(('deepslate_tiles', 4), ('cracked_deepslate_tiles', 2), ('polished_deepslate', 2), ('tuff', 1)),
                     pillar='polished_deepslate', accent=C('ossuary_wall'), light=lantern(True, True), lamp=lantern(False, True),
                     fire=C('bloodfire_brazier') + '|lit=true', carpet='black_carpet', glass=C('grave_stained_glass_pane'),
                     mobs=['ghoul', 'crypt_archer', 'grave_knight', 'plague_zombie', 'minecraft:skeleton'], set='neutral',
                     rubble=['cobbled_deepslate', 'gravel', 'tuff', C('bone_pile')], roof='deepslate_tile', roof_core='deepslate_tiles',
                     runner='polished_blackstone_bricks', runner_edge='chiseled_polished_blackstone'),
    'cathedral': dict(wall=mix(('stone_bricks', 6), ('cracked_stone_bricks', 2), ('mossy_stone_bricks', 1), ('andesite', 1)),
                      trim='polished_andesite', floor=mix(('polished_andesite', 3), ('stone_bricks', 2), ('chiseled_stone_bricks', 1)),
                      pillar='polished_andesite', accent='chiseled_stone_bricks', light=lantern(True), lamp=lantern(),
                      fire=C('hunter_brazier') + '|lit=true', carpet='red_carpet', glass=C('grave_stained_glass_pane'),
                      mobs=['feral_vampire', 'vampire_bat', 'grave_knight', 'wailing_spirit'], set='vampire',
                      rubble=['cobblestone', 'gravel', 'stone_bricks', 'cracked_stone_bricks'], roof='deepslate_tile', roof_core='deepslate_tiles'),
}


def hang(t, x, y, z, k, reach=40):
    """Hang k at y on a chain run up to the first solid block above; nothing if there is none."""
    for yy in range(y + 1, y + reach):
        cur = t.at(x, yy, z)
        if cur not in (None, 'air'):
            if not full_cube(cur) and 'slab' not in cur and 'stairs' not in cur:
                return False
            for y2 in range(y + 1, yy):
                t.put(x, y2, z, 'iron_chain')
            t.put(x, y, z, k)
            return True
        if cur is None:
            return False
    return False

TH.update({
    'vampire': dict(wall=mix((C('gloom_bricks'), 6), ('polished_blackstone_bricks', 3), ('cracked_polished_blackstone_bricks', 2), ('blackstone', 1)),
                    trim='polished_blackstone', floor=mix(('polished_blackstone_bricks', 3), (C('gloom_bricks'), 2), ('polished_blackstone', 1)),
                    pillar='polished_deepslate', accent=C('oxblood_velvet'), light=lantern(True, False), lamp=lantern(), fire=C('bloodfire_brazier') + '|lit=true',
                    glass=C('vesper_stained_glass_pane'), runner=C('oxblood_velvet'), runner_edge='polished_blackstone',
                    mobs=['feral_vampire', 'vampire_bat', 'grave_knight', 'minecraft:skeleton'], roof='deepslate_tile', roof_core='deepslate_tiles'),
    'hunter': dict(wall=mix(('stone_bricks', 6), ('cracked_stone_bricks', 2), ('mossy_stone_bricks', 1), ('andesite', 1)),
                   trim='polished_andesite', floor=mix(('spruce_planks', 3), ('stone_bricks', 2), ('polished_andesite', 1)),
                   pillar='stripped_spruce_log', accent=C('sun_tiles'), light=lantern(True), lamp=lantern(), fire=C('hunter_brazier') + '|lit=true',
                   glass=C('dawn_stained_glass_pane'), runner='red_wool', runner_edge='spruce_planks',
                   mobs=['zealot_hunter', 'crypt_archer', 'minecraft:vindicator', 'minecraft:pillager'], roof='spruce', roof_core='spruce_planks',
                   debris=['cobweb', C('spilled_blood'), 'candle|candles=2,lit=false', C('bone_pile') + '|facing=north']),
    'asylum': dict(wall=mix(('bricks', 6), ('mud_bricks', 2), ('packed_mud', 1)), trim='polished_diorite',
                   floor=mix(('white_terracotta', 3), ('light_gray_terracotta', 2), ('polished_diorite', 1)), pillar='smooth_stone',
                   accent='calcite', light=lantern(True, True), lamp=lantern(False, True), fire=C('hunter_brazier') + '|lit=true',
                   glass='glass_pane', runner='black_carpet', runner_edge='polished_diorite',
                   mobs=['plague_zombie', 'bloated_corpse', 'ghoul', 'wailing_spirit'], roof='deepslate_tile', roof_core='deepslate_tiles',
                   debris=[C('spilled_blood'), 'cobweb', C('skeleton_remains'), C('blood_pool')]),
    'abbey': dict(wall=mix(('mossy_stone_bricks', 4), ('mossy_cobblestone', 2), ('stone_bricks', 2), ('cracked_stone_bricks', 2)),
                  trim='stone_bricks', floor=mix(('mossy_cobblestone', 2), ('stone_bricks', 2), ('mud', 1), ('mossy_stone_bricks', 2)),
                  pillar='mossy_stone_bricks', accent='prismarine_bricks', light=lantern(True, True), lamp=lantern(False, True),
                  fire=C('moonfire_brazier') + '|lit=true', glass=C('grave_stained_glass_pane'), runner='moss_block', runner_edge='mossy_stone_bricks',
                  mobs=['minecraft:drowned', 'bloated_corpse', 'ghoul', 'plague_zombie'], roof='mossy_cobblestone', roof_core='mossy_cobblestone'),
    'mine': dict(wall=mix(('stone', 5), ('cobblestone', 2), ('andesite', 1), ('tuff', 1)), trim='spruce_planks',
                 floor=mix(('gravel', 2), ('cobblestone', 2), ('stone', 2), ('coarse_dirt', 1)), pillar='spruce_log', accent=C('moonsteel_ore'),
                 light=lantern(True), lamp=lantern(), fire='campfire|lit=true', glass='glass_pane', runner='rail', runner_edge='gravel',
                 mobs=['ghoul', 'crypt_archer', 'minecraft:cave_spider', 'minecraft:skeleton'], roof='spruce', roof_core='spruce_planks',
                 debris=['cobweb', 'gravel', C('bone_pile') + '|facing=north', 'cobblestone']),
    'den': dict(wall=mix(('stone', 4), ('tuff', 2), ('andesite', 2), ('mossy_cobblestone', 1), ('cobbled_deepslate', 1)), trim='tuff_bricks',
                floor=mix(('coarse_dirt', 3), ('stone', 2), ('rooted_dirt', 1), ('moss_block', 1), ('gravel', 1)), pillar='stripped_spruce_log',
                accent=C('fur_block'), light=lantern(True, True), lamp=lantern(False, True), fire=C('moonfire_brazier') + '|lit=true',
                glass='glass_pane', runner=C('fur_block'), runner_edge='coarse_dirt', mobs=['wild_werewolf', 'wendigo', 'wild_werewolf'],
                roof='spruce', roof_core='spruce_planks', debris=[C('bone_pile') + '|facing=north', C('ribcage') + '|facing=north', C('spilled_blood'), C('scattered_bones')]),
    'fort': dict(wall=mix(('cobblestone', 4), ('stone_bricks', 3), ('mossy_cobblestone', 2), ('andesite', 1)), trim='spruce_planks',
                 floor=mix(('spruce_planks', 3), ('cobblestone', 1)), pillar='spruce_log', accent=C('sun_tiles'), light=lantern(True), lamp=lantern(),
                 fire=C('hunter_brazier') + '|lit=true', glass='iron_bars', runner='red_wool', runner_edge='spruce_planks',
                 mobs=['zealot_hunter', 'crypt_archer', 'minecraft:vindicator', 'minecraft:pillager'], roof='spruce', roof_core='spruce_planks'),
    'colosseum': dict(wall=mix(('smooth_sandstone', 4), ('sandstone', 2), ('cut_sandstone', 2), ('chiseled_sandstone', 1)), trim='smooth_sandstone',
                      floor=mix(('sand', 3), ('coarse_dirt', 2), ('gravel', 1), ('smooth_sandstone', 1)), pillar='cut_sandstone',
                      accent='red_sandstone', light=lantern(True), lamp=lantern(), fire=C('moonfire_brazier') + '|lit=true', glass='iron_bars',
                      runner='red_sandstone', runner_edge='smooth_sandstone', mobs=['wild_werewolf', 'grave_knight', 'ghoul', 'minecraft:husk'],
                      roof='smooth_sandstone', roof_core='smooth_sandstone'),
})


TH.update({
    'blood': dict(wall=mix(('obsidian', 4), ('red_nether_bricks', 3), ('crying_obsidian', 1), ('polished_blackstone_bricks', 2)),
                  trim='polished_blackstone', floor=mix(('polished_blackstone_bricks', 3), ('red_nether_bricks', 2), ('obsidian', 1)),
                  pillar='crying_obsidian', accent=C('crypt_rune_floor'), light=lantern(True, True), lamp=lantern(False, True),
                  fire=C('bloodfire_brazier') + '|lit=true', glass=C('vesper_stained_glass_pane'), runner='red_nether_bricks', runner_edge='obsidian',
                  mobs=['minecraft:wither_skeleton', 'feral_vampire', 'minecraft:blaze', 'vampire_bat'], roof='red_nether_brick', roof_core='red_nether_bricks'),
    'bone': dict(wall=mix(('bone_block', 4), ('nether_bricks', 3), ('cracked_nether_bricks', 1), ('soul_soil', 1)), trim='nether_bricks',
                 floor=mix(('soul_soil', 2), ('nether_bricks', 2), ('bone_block', 1)), pillar='bone_block', accent=C('ossuary_wall'),
                 light=lantern(True, True), lamp=lantern(False, True), fire='soul_campfire|lit=true', glass=C('grave_stained_glass_pane'),
                 runner='soul_sand', runner_edge='nether_bricks', mobs=['minecraft:wither_skeleton', 'minecraft:skeleton', 'ash_revenant', 'wailing_spirit'],
                 roof='nether_brick', roof_core='nether_bricks'),
    'forge': dict(wall=mix(('basalt', 3), ('polished_basalt', 2), ('blackstone', 3), ('gilded_blackstone', 1)), trim='polished_blackstone',
                  floor=mix(('polished_blackstone_bricks', 3), ('blackstone', 2), ('magma_block', 1)), pillar='polished_basalt', accent='magma_block',
                  light=lantern(True), lamp=lantern(), fire=C('hunter_brazier') + '|lit=true', glass='iron_bars', runner='magma_block',
                  runner_edge='polished_blackstone', mobs=['minecraft:blaze', 'minecraft:magma_cube', 'cinder_imp', 'minecraft:wither_skeleton'],
                  roof='blackstone', roof_core='blackstone'),
    'void': dict(wall=mix(('end_stone_bricks', 4), ('purpur_block', 3), ('obsidian', 1), ('purpur_pillar', 1)), trim='purpur_block',
                 floor=mix(('end_stone_bricks', 3), ('purpur_block', 2), ('obsidian', 1)), pillar='purpur_pillar', accent='crying_obsidian',
                 light='end_rod|facing=down', lamp='end_rod|facing=up', fire=C('moonfire_brazier') + '|lit=true', glass='magenta_stained_glass_pane',
                 runner='obsidian', runner_edge='purpur_block', mobs=['minecraft:enderman', 'minecraft:endermite', 'wailing_spirit', 'spire_gargoyle'],
                 roof='purpur', roof_core='purpur_block'),
})


TH.update({
    'flesh': dict(wall=mix((C('veinrock_bricks'), 4), (C('flesh_block'), 2), (C('veined_flesh'), 2), (C('pustule_block'), 1)), trim=C('veinrock_bricks'),
                  floor=mix((C('veinrock_bricks'), 3), (C('gore_sod'), 2), (C('blood_mud'), 1), (C('veined_flesh'), 1)), pillar=C('vertebra_block') + '|axis=y',
                  accent=C('marrow_block'), light=lantern(True, True), lamp=C('marrowlight'), fire=C('bloodfire_brazier') + '|lit=true',
                  glass=C('vesper_stained_glass_pane'), runner=C('marrow_block'), runner_edge=C('veinrock_bricks'),
                  mobs=['blood_leech', 'mourner', 'thorn_stalker'], roof=C('veinrock_brick'), roof_core=C('veinrock_bricks'),
                  debris=[C('spilled_blood'), C('blood_pool'), C('flesh_growth'), C('bone_pile') + '|facing=north']),
    'ivory': dict(wall=mix((C('ivorite_bricks'), 5), (C('ivorite'), 2), (C('bone_mass') + '|axis=y', 1)), trim=C('ivorite_bricks'),
                  floor=mix((C('ivorite_bricks'), 3), (C('polished_nightstone'), 2), (C('ivorite'), 1)), pillar=C('bone_mass') + '|axis=y',
                  accent=C('pale_crystal_block'), light=lantern(True, True), lamp=C('pale_crystal_block'), fire=C('moonfire_brazier') + '|lit=true',
                  glass=C('frost_stained_glass_pane'), runner=C('polished_nightstone'), runner_edge=C('ivorite_bricks'),
                  mobs=['ivory_ghoul', 'glass_wraith', 'mourner'], roof=C('ivorite_brick'), roof_core=C('ivorite_bricks'),
                  debris=[C('bone_pile') + '|facing=north', C('scattered_bones'), C('skeleton_remains'), 'cobweb']),
    'glacial': dict(wall=mix((C('rimeslate_bricks'), 4), (C('catacomb_slate_bricks'), 3), (C('packed_sorrow_ice'), 1), (C('rimeslate'), 1)),
                    trim=C('rimeslate_bricks'), floor=mix((C('rimeslate_bricks'), 3), (C('catacomb_slate_bricks'), 2), (C('sorrow_ice'), 1)),
                    pillar=C('packed_sorrow_ice'), accent=C('rime_crystal_block'), light=lantern(True, True), lamp=C('rime_crystal_block'),
                    fire=C('moonfire_brazier') + '|lit=true', glass=C('frost_stained_glass_pane'), runner=C('wailing_ice'), runner_edge=C('rimeslate_bricks'),
                    mobs=['frost_wight', 'mourner', 'ivory_ghoul'], roof=C('rimeslate_brick'), roof_core=C('rimeslate_bricks'),
                    debris=[C('rime_snow') + '|layers=1', C('bone_pile') + '|facing=north', C('scattered_bones'), 'cobweb']),
})
GP.KITS.setdefault('flesh_maw', dict(stone='veinrock', bricks='veinrock_bricks', sod='gore_sod', loam='charnel_loam', sand='blood_sand',
                                      gravel='bone_sand', mud='blood_mud', wood='thornwood', plant='flesh_growth'))


def pick(t, ks):
    return ks[t.r.randrange(len(ks))] if isinstance(ks, list) else ks


# ================================================================ room kit
def box_shell(t, x1, y1, z1, x2, y2, z2, th, ceil=True):
    """Closed room: textured walls, patterned floor, ceiling, air inside."""
    wall = th['wall']
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2)
            t.put(x, y1, z, pick(t, th['floor']))
            for y in range(y1 + 1, y2):
                t.put(x, y, z, pick(t, wall) if edge else 'air')
            if ceil:
                t.put(x, y2, z, pick(t, wall))


def ribs(t, x1, z1, x2, z2, yc, th, step=4, axis='x'):
    """Transverse ribs under a flat ceiling at yc: trim beams with stair corbels at the walls."""
    tr = th['trim']
    sb = stair_base(tr) or 'stone_brick'
    if axis == 'x':
        for x in range(x1 + 2, x2 - 1, step):
            for z in range(z1 + 1, z2):
                t.put(x, yc - 1, z, tr)
            t.put(x, yc - 2, z1 + 1, stairs(sb, 'north', 'top'))
            t.put(x, yc - 2, z2 - 1, stairs(sb, 'south', 'top'))
    else:
        for z in range(z1 + 2, z2 - 1, step):
            for x in range(x1 + 1, x2):
                t.put(x, yc - 1, z, tr)
            t.put(x1 + 1, yc - 2, z, stairs(sb, 'west', 'top'))
            t.put(x2 - 1, yc - 2, z, stairs(sb, 'east', 'top'))


def wall_pilasters(t, x1, y1, z1, x2, y2, z2, th, step=4):
    tr = th['pillar']
    for x in range(x1 + 2, x2 - 1, step):
        for z in (z1 + 1, z2 - 1):
            if t.at(x, y1 + 1, z) == 'air':
                for y in range(y1 + 1, y2):
                    t.put(x, y, z, tr)
    for z in range(z1 + 2, z2 - 1, step):
        for x in (x1 + 1, x2 - 1):
            if t.at(x, y1 + 1, z) == 'air':
                for y in range(y1 + 1, y2):
                    t.put(x, y, z, tr)


def tunnel(t, pts, y, th, w=3, h=4, lamps=6, ribs_every=4):
    """Corridor through (x, z) waypoints (axis-aligned legs) at floor y: walls, floor, ceiling and ribs."""
    tr = th['trim']
    sb = stair_base(tr) or 'stone_brick'
    hw = w // 2
    carved = []
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        dx = (bx > ax) - (bx < ax)
        dz = (bz > az) - (bz < az)
        L = abs(bx - ax) + abs(bz - az)
        for i in range(L + 1):
            carved.append((ax + dx * i, az + dz * i, dx != 0))
    seen = set()
    for i, (x, z, alongx) in enumerate(carved):
        for o in range(-hw - 1, hw + 2):
            X, Z = (x, z + o) if alongx else (x + o, z)
            side = abs(o) == hw + 1
            for yy in range(y, y + h + 2):
                key = (X, yy, Z)
                cur = t.at(X, yy, Z)
                if side or yy == y + h + 1:
                    if cur is None:
                        t.put(X, yy, Z, pick(t, th['wall']))
                elif yy == y:
                    if cur is None or cur == 'air' or key not in seen:
                        t.put(X, yy, Z, pick(t, th['floor']))
                else:
                    t.put(X, yy, Z, 'air')
                seen.add(key)
    for i, (x, z, alongx) in enumerate(carved):
        if ribs_every and i % ribs_every == 0 and full_cube(t.at(x, y + h + 1, z) or 'air'):
            for o in range(-hw, hw + 1):
                X, Z = (x, z + o) if alongx else (x + o, z)
                if t.at(X, y + h, Z) == 'air':
                    t.put(X, y + h, Z, tr)
            for o, f in ((-hw, 'north' if alongx else 'west'), (hw, 'south' if alongx else 'east')):
                X, Z = (x, z + o) if alongx else (x + o, z)
                if t.at(X, y + h - 1, Z) == 'air':
                    t.put(X, y + h - 1, Z, stairs(sb, f, 'top'))
        if lamps and i % lamps == lamps // 2:
            if full_cube(t.at(x, y + h + 1, z) or 'air') and t.at(x, y + h, z) == 'air':
                t.put(x, y + h - 1, z, th['light'])
    return carved


def free(t, x, y, z):
    return t.at(x, y, z) in (None, 'air')


def floor_ok(t, x, y, z):
    """Walkable empty cell at y with a full block below."""
    return t.at(x, y, z) == 'air' and full_cube(t.at(x, y - 1, z) or 'air')


class Room:
    def __init__(s, x1, y1, z1, x2, y2, z2, kind='hall', trial=None):
        s.x1, s.y1, s.z1, s.x2, s.y2, s.z2, s.kind = x1, y1, z1, x2, y2, z2, kind
        s.trial = trial
        s.doors = []

    @property
    def c(s):
        return (s.x1 + s.x2) // 2, (s.z1 + s.z2) // 2

    def inner(s):
        return s.x1 + 1, s.z1 + 1, s.x2 - 1, s.z2 - 1

    def near_door(s, x, z, d=2):
        return any(abs(x - a) <= d and abs(z - b) <= d for a, b in s.doors)


def dress_room(t, r, th):
    """Common finish: a trim border round the floor, a contrasting runner down the long axis, hanging
    lights over the runner, cobwebs in the upper corners and a little debris."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1
    run = th.get('runner', th['trim'])
    alongx = (x2 - x1) >= (z2 - z1)
    cx, cz = r.c
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if t.at(x, y + 1, z) != 'air' or t.at(x, y, z) in ('water', 'lava') or not full_cube(t.at(x, y, z) or 'air'):
                continue   # a stair well, a stair or a slab in the floor layer stays as it was built
            if x in (x1, x2) or z in (z1, z2):
                t.put(x, y, z, th['trim'])
            elif (alongx and abs(z - cz) <= 1) or (not alongx and abs(x - cx) <= 1):
                t.put(x, y, z, run if (abs(z - cz) if alongx else abs(x - cx)) == 0 else th.get('runner_edge', th['trim']))
    for i, (x, z) in enumerate([(x, cz) for x in range(x1 + 3, x2 - 1, 6)] if alongx else [(cx, z) for z in range(z1 + 3, z2 - 1, 6)]):
        if t.at(x, r.y2 - 1, z) == 'air':
            t.put(x, r.y2 - 1, z, 'iron_chain' if r.y2 - r.y1 > 6 else th['light'])
            if r.y2 - r.y1 > 6:
                t.put(x, r.y2 - 2, z, th['light'])
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        for k in range(2):
            if t.at(x, r.y2 - 1 - k, z) == 'air' and t.r.random() < .7:
                t.put(x, r.y2 - 1 - k, z, 'cobweb')
    for i in range(max(2, (x2 - x1) * (z2 - z1) // 60)):
        x, z = t.r.randint(x1, x2), t.r.randint(z1, z2)
        if floor_ok(t, x, y + 1, z) and not r.near_door(x, z, 2):
            t.put(x, y + 1, z, t.r.choice(th.get('debris', [C('scattered_bones'), C('bone_pile') + '|facing=north', 'cobweb', C('spilled_blood')])))


def build_room(t, r, th, ribs_on=True):
    box_shell(t, r.x1, r.y1, r.z1, r.x2, r.y2, r.z2, th)
    if r.y2 - r.y1 >= 6:
        wall_pilasters(t, r.x1, r.y1, r.z1, r.x2, r.y2, r.z2, th)
        if ribs_on:
            ribs(t, r.x1, r.z1, r.x2, r.z2, r.y2, th, 4, 'x' if r.x2 - r.x1 >= r.z2 - r.z1 else 'z')


def door_to(t, r, x, z, th, w=3, h=4, y=None):
    """Open the room wall at (x, z) (a wall cell) with an arched doorway."""
    y = y if y is not None else r.y1 + 1
    alongx = z in (r.z1, r.z2)
    hw = w // 2
    for o in range(-hw, hw + 1):
        X, Z = (x + o, z) if alongx else (x, z + o)
        for yy in range(y, y + h):
            t.put(X, yy, Z, 'air')
        t.put(X, y - 1, Z, pick(t, th['floor']))
    sb = stair_base(th['trim']) or 'stone_brick'
    for o, f in ((-hw, 'east' if alongx else 'south'), (hw, 'west' if alongx else 'north')):
        X, Z = (x + o, z) if alongx else (x, z + o)
        t.put(X, y + h - 1, Z, stairs(sb, f, 'top'))
    for o in range(-hw - 1, hw + 2):
        X, Z = (x + o, z) if alongx else (x, z + o)
        t.put(X, y + h, Z, th['trim'])
    r.doors.append((x, z))


def spots(t, r, n, margin=1, test=None, spread=3):
    """Up to n free floor cells inside room r away from doors."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    cells = [(x, z) for x in range(x1 + margin, x2 - margin + 1) for z in range(z1 + margin, z2 - margin + 1)
             if floor_ok(t, x, y, z) and not r.near_door(x, z, 2) and (test is None or test(x, z))]
    t.r.shuffle(cells)
    out = []
    for x, z in cells:
        if all(abs(x - a) + abs(z - b) >= spread for a, b in out):
            out.append((x, z))
        if len(out) >= n:
            break
    return out


def wall_cells(t, r, h=1):
    """Floor cells against a wall with the outward direction toward that wall."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    out = []
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if not floor_ok(t, x, y, z) or r.near_door(x, z, 2):
                continue
            for d, (dx, dz) in DIRS.items():
                if full_cube(t.at(x + dx, y + h, z + dz) or 'air') and (x + dx in (r.x1, r.x2) or z + dz in (r.z1, r.z2)):
                    out.append((x, z, d))
                    break
    t.r.shuffle(out)
    return out


# ---------------------------------------------------------------- room decorators
def deco_crypt(t, r, th):
    """Rows of sarcophagi down the long axis, candle niches in the walls, a chest and a spawner."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    alongx = (x2 - x1) >= (z2 - z1)
    if alongx:
        for x in range(x1 + 2, x2 - 1, 3):
            for z, f in ((z1 + 1, 'south'), (z2 - 1, 'north')):
                if floor_ok(t, x, y, z) and not r.near_door(x, z):
                    t.put(x, y, z, st(C(t.r.choice(['sarcophagus', 'sarcophagus', 'open_sarcophagus'])), facing='east'))
    else:
        for z in range(z1 + 2, z2 - 1, 3):
            for x in (x1 + 1, x2 - 1):
                if floor_ok(t, x, y, z) and not r.near_door(x, z):
                    t.put(x, y, z, st(C(t.r.choice(['sarcophagus', 'sarcophagus', 'open_sarcophagus'])), facing='south'))
    if alongx and z2 - z1 >= 12:
        for x in range(x1 + 3, x2 - 2, 4):
            for z in (r.c[1] - 3, r.c[1] + 3):
                if floor_ok(t, x, y, z) and not r.near_door(x, z):
                    t.put(x, y, z, st(C('sarcophagus'), facing='east'))
                    t.put(x, y, z + (1 if z > r.c[1] else -1), candle('', 2, True)) if floor_ok(t, x, y, z + (1 if z > r.c[1] else -1)) else None
    elif not alongx and x2 - x1 >= 12:
        for z in range(z1 + 3, z2 - 2, 4):
            for x in (r.c[0] - 3, r.c[0] + 3):
                if floor_ok(t, x, y, z) and not r.near_door(x, z):
                    t.put(x, y, z, st(C('sarcophagus'), facing='south'))
    niches(t, r, th)
    for x, z in spots(t, r, 1, 2):
        t.spawn(x, y, z)
    for x, z, d in wall_cells(t, r)[:1]:
        t.loot(x, y, z, 1, OPP[d])
    cx, cz = r.c
    if floor_ok(t, cx, y, cz):
        t.put(cx, y, cz, st(C('crypt_urn'), facing='north'))


def niches(t, r, th, every=3):
    """Burial niches cut one deep into the walls at chest height: bones, skulls, urns and candles."""
    y = r.y1 + 2
    fill = [C('bone_pile') + '|facing=north', C('skull_pile'), C('skull_candles') + '|facing={f}', C('crypt_urn') + '|facing={f}', C('scattered_bones')]
    for x in range(r.x1 + 2, r.x2 - 1, every):
        for z, f in ((r.z1, 'south'), (r.z2, 'north')):
            if full_cube(t.at(x, y, z) or 'air') and not r.near_door(x, z, 2) and t.at(x, y, z + (1 if f == 'south' else -1)) == 'air':
                t.put(x, y, z, t.r.choice(fill).format(f=f))
                t.put(x, y + 1, z, stairs(stair_base(th['trim']) or 'stone_brick', OPP[f], 'top'))
    for z in range(r.z1 + 2, r.z2 - 1, every):
        for x, f in ((r.x1, 'east'), (r.x2, 'west')):
            if full_cube(t.at(x, y, z) or 'air') and not r.near_door(x, z, 2) and t.at(x + (1 if f == 'east' else -1), y, z) == 'air':
                t.put(x, y, z, t.r.choice(fill).format(f=f))
                t.put(x, y + 1, z, stairs(stair_base(th['trim']) or 'stone_brick', OPP[f], 'top'))


def deco_ossuary(t, r, th):
    """Walls of stacked bones and skulls, a bone altar in the middle and drifts of remains."""
    for x in range(r.x1, r.x2 + 1):
        for z in range(r.z1, r.z2 + 1):
            if x in (r.x1, r.x2) or z in (r.z1, r.z2):
                for y in range(r.y1 + 1, r.y2):
                    if full_cube(t.at(x, y, z) or 'air') and t.r.random() < .75:
                        t.put(x, y, z, C('ossuary_wall') if t.r.random() < .8 else 'bone_block')
    y = r.y1 + 1
    cx, cz = r.c
    t.fill(cx - 1, y, cz - 1, cx + 1, y, cz + 1, 'bone_block')
    t.put(cx, y + 1, cz, st(C('bloodied_altar'), facing='south'))
    for dx, dz in ((-1, -1), (1, 1), (-1, 1), (1, -1)):
        t.put(cx + dx, y + 1, cz + dz, st(C('skull_candles'), facing='south'))
    for x, z in spots(t, r, 8, 1, spread=2):
        t.put(x, y, z, t.r.choice([C('skull_pile'), C('bone_pile') + '|facing=north', C('scattered_bones'), C('rib_bones'), C('skeleton_remains')]))
    for x, z in spots(t, r, 2, 2):
        t.spawn(x, y, z, ['minecraft:skeleton', 'crypt_archer'])
    for x, z, d in wall_cells(t, r)[:1]:
        t.loot(x, y, z, 1, OPP[d])


def deco_prison(t, r, th):
    """Cells of iron bars along the long walls with chained prisoners; torture devices in the aisle."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    alongx = (x2 - x1) >= (z2 - z1)
    depth = 3
    if alongx:
        for side, zz, f in ((0, z1 + depth, 'north'), (1, z2 - depth, 'south')):
            for x in range(x1, x2 + 1):
                for yy in range(y, r.y2):
                    t.put(x, yy, zz, 'iron_bars')
            for x in range(x1, x2 + 1, 4):
                for yy in range(y, r.y2):
                    for zz2 in range(min(zz, z1 if side == 0 else z2), max(zz, z1 if side == 0 else z2) + 1):
                        t.put(x, yy, zz2, pick(t, th['wall']))
            for x in range(x1 + 2, x2, 4):
                t.put(x, y, zz, st('iron_door', facing=OPP[f], half='lower', hinge='left', open=False))
                t.put(x, y + 1, zz, st('iron_door', facing=OPP[f], half='upper', hinge='left', open=False))
                cz = (z1 + 1) if side == 0 else (z2 - 1)
                if floor_ok(t, x - 1, y, cz):
                    t.put(x - 1, y + 1, cz + (-1 if side == 0 else 1), st(C('chained_skeleton'), facing=OPP[f] if False else ('south' if side == 0 else 'north')))
                    t.put(x - 1, y, cz, C('spilled_blood'))
                if t.r.random() < .3 and floor_ok(t, x + 1, y, cz):
                    t.loot(x + 1, y, cz, 1, 'south' if side == 0 else 'north', barrel=True)
        aisle = [(x, (z1 + z2) // 2) for x in range(x1 + 3, x2 - 2, 5)]
    else:
        for side, xx, f in ((0, x1 + depth, 'west'), (1, x2 - depth, 'east')):
            for z in range(z1, z2 + 1):
                for yy in range(y, r.y2):
                    t.put(xx, yy, z, 'iron_bars')
            for z in range(z1, z2 + 1, 4):
                for yy in range(y, r.y2):
                    for xx2 in range(min(xx, x1 if side == 0 else x2), max(xx, x1 if side == 0 else x2) + 1):
                        t.put(xx2, yy, z, pick(t, th['wall']))
            for z in range(z1 + 2, z2, 4):
                t.put(xx, y, z, st('iron_door', facing=OPP[f], half='lower', hinge='left', open=False))
                t.put(xx, y + 1, z, st('iron_door', facing=OPP[f], half='upper', hinge='left', open=False))
                cx = (x1 + 1) if side == 0 else (x2 - 1)
                if floor_ok(t, cx, y, z - 1):
                    t.put(cx + (-1 if side == 0 else 1), y + 1, z - 1, st(C('chained_skeleton'), facing='east' if side == 0 else 'west'))
                    t.put(cx, y, z - 1, C('spilled_blood'))
                if t.r.random() < .3 and floor_ok(t, cx, y, z + 1):
                    t.loot(cx, y, z + 1, 1, 'east' if side == 0 else 'west', barrel=True)
        aisle = [((x1 + x2) // 2, z) for z in range(z1 + 3, z2 - 2, 5)]
    props = ['iron_maiden', 'torture_rack', 'iron_maiden']
    for i, (x, z) in enumerate(aisle):
        if floor_ok(t, x, y, z) and not r.near_door(x, z):
            if i == len(aisle) // 2:
                t.spawn(x, y, z)
            else:
                t.put(x, y, z, st(C(props[i % 3]), facing='south' if alongx else 'east'))
                if t.r.random() < .6:
                    t.put(x + (0 if alongx else 1), y, z + (1 if alongx else 0), C('blood_pool')) if floor_ok(t, x + (0 if alongx else 1), y, z + (1 if alongx else 0)) else None


def deco_library(t, r, th):
    """Shelves along every wall, reading tables, lecterns and a few cobwebs."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    for x, z, d in wall_cells(t, r, 1):
        if (x + z) % 5 == 0:
            continue
        k = st(C('cobwebbed_shelf'), facing=OPP[d]) if t.r.random() < .35 else 'bookshelf'
        for yy in range(y, min(r.y2 - 1, y + 3)):
            if t.at(x, yy, z) == 'air':
                t.put(x, yy, z, k if yy < y + 2 else 'bookshelf')
    cx, cz = r.c
    for dx in (-3, 3):
        for dz in (-2, 2):
            X, Z = cx + dx, cz + dz
            if floor_ok(t, X, y, Z) and floor_ok(t, X + 1, y, Z):
                t.put(X, y, Z, 'dark_oak_slab|type=top')
                t.put(X + 1, y, Z, 'dark_oak_slab|type=top')
                t.put(X, y + 1, Z, candle('', 3, True))
    if floor_ok(t, cx, y, cz):
        t.put(cx, y, cz, st('lectern', facing='south'))
    for x, z in spots(t, r, 4, 1, spread=4):
        if t.at(x, r.y2 - 1, z) == 'air':
            t.put(x, r.y2 - 1, z, 'cobweb')
    for x, z in spots(t, r, 2, 2):
        t.loot(x, y, z, 2, 'south')
    for x, z in spots(t, r, 1, 2):
        t.spawn(x, y, z, ['wailing_spirit', 'minecraft:witch'])


def deco_flooded(t, r, th):
    """Sunken floor under still water, a causeway of slabs and a drowned shrine island."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if not r.near_door(x, z, 1):
                t.put(x, y - 1, z, pick(t, th['floor']))
                t.put(x, y, z, 'water')
    cx, cz = r.c
    sb = stair_base(th['trim']) or 'stone_brick'
    for x in range(x1, x2 + 1):
        if t.at(x, y, cz) == 'water' and x % 7 != 3:
            t.put(x, y, cz, slab(sb, 'top') if (sb + '_slab') else th['trim'])
    for z in range(z1, z2 + 1):
        if t.at(cx, y, z) == 'water' and z % 7 != 3:
            t.put(cx, y, z, slab(sb, 'top'))
    t.fill(cx - 2, y, cz - 2, cx + 2, y, cz + 2, th['trim'])
    # the offering stands in a three-sided niche of wall on the island, open to the south, with a lamp on top of the niche
    for dx, dz in ((-1, 0), (1, 0), (0, -1)):
        t.put(cx + dx, y + 1, cz + dz, th['trim'])
    t.put(cx, y + 2, cz - 1, th['lamp'])
    t.loot(cx, y + 1, cz, 2, 'south')
    # the dive basin: a 3x3 hole four deep in a corner with kelp and the drowned crew's chest waterlogged at the bottom (air above the water to breathe)
    for bx, bz in ((x1 + 2, z2 - 2), (x2 - 2, z1 + 2), (x1 + 2, z1 + 2), (x2 - 2, z2 - 2)):
        cells = [(bx + a, bz + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        if all(x1 <= a <= x2 and z1 <= b <= z2 and t.at(a, y, b) == 'water' and full_cube(t.at(a, y - 4, b) or 'air') and not r.near_door(a, b, 2) for a, b in cells) \
                and not (abs(bx - cx) < 4 and abs(bz - cz) < 4):
            for a, b in cells:
                for yy in range(y - 3, y):
                    t.put(a, yy, b, 'water')
            t.put(bx + 1, y - 3, bz, 'chest|facing=west,type=single,waterlogged=true')   # against the basin's east wall, open to the west
            t.tiles[(bx + 1, y - 3, bz)] = Compound(id=String('minecraft:chest'), LootTable=String(n(f'chests/dungeons/{t.id}_common')))
            t.loot_tiers.add(1)
            t.stats['chests'] += 1
            for a, b in ((bx - 1, bz - 1), (bx + 1, bz + 1)):
                t.put(a, y - 3, b, 'kelp_plant' if False else 'water')
            t.put(bx - 1, y - 3, bz + 1, 'sea_pickle|pickles=2,waterlogged=true')
            t.put(bx, y - 3, bz, 'water')
            break
    room_sign(t, r, ['The abbey drowned', 'with its crew.', 'Their purse sank', 'to the deep end.'], up=2, need_floor=False)
    for x, z in ((x1 + 2, z1 + 2), (x2 - 2, z2 - 2)):
        if t.at(x, y, z) == 'water':
            t.put(x, y, z, pick(t, th['wall']))
            t.spawn(x, y + 1, z, ['minecraft:drowned', 'bloated_corpse'])
    for x, z in spots(t, r, 6, 0, spread=3) if False else []:
        pass
    for i in range(10):
        x, z = t.r.randint(x1, x2), t.r.randint(z1, z2)
        if t.at(x, r.y2 - 1, z) == 'air' and full_cube(t.at(x, r.y2, z) or 'air'):
            t.put(x, r.y2 - 1, z, 'pointed_dripstone|vertical_direction=down,thickness=tip')


def deco_trap(t, r, th, item='arrow'):
    """A gauntlet: pressure plates along both walls fire the dispensers set in them; a lava rift with a
    narrow bridge across the middle; the reward chest waits at the far end."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    alongx = (x2 - x1) >= (z2 - z1)
    if alongx:
        for x in range(x1 + 2, x2 - 1, 3):
            for z, d in ((z1, 'north'), (z2, 'south')):
                if floor_ok(t, x, y, z) and not r.near_door(x, z, 2):
                    t.arrow_trap(x, y, z, d, item)
        mid = (x1 + x2) // 2
        for x in range(mid - 1, mid + 2):
            for z in range(z1, z2 + 1):
                if abs(z - (z1 + z2) // 2) > 0:
                    t.put(x, y - 1, z, 'lava')
                    t.put(x, y - 2, z, pick(t, th['wall']))
        t.loot(x2, y, (z1 + z2) // 2, 2, 'west')
    else:
        for z in range(z1 + 2, z2 - 1, 3):
            for x, d in ((x1, 'west'), (x2, 'east')):
                if floor_ok(t, x, y, z) and not r.near_door(x, z, 2):
                    t.arrow_trap(x, y, z, d, item)
        mid = (z1 + z2) // 2
        for z in range(mid - 1, mid + 2):
            for x in range(x1, x2 + 1):
                if abs(x - (x1 + x2) // 2) > 0:
                    t.put(x, y - 1, z, 'lava')
                    t.put(x, y - 2, z, pick(t, th['wall']))
        t.loot((x1 + x2) // 2, y, z2, 2, 'north')


def deco_vault(t, r, th, tier=3, chests=4):
    """Treasure vault: gold and treasure piles on a stepped floor, rich chests along the walls."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    cx, cz = r.c
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if not r.near_door(x, z, 1) and max(abs(x - cx), abs(z - cz)) <= 2:
                t.put(x, y - 1, z, 'gold_block' if (x + z) % 2 else th['trim'])
    t.put(cx, y, cz, st(C('treasure_pile'), facing='south'))
    for x, z in spots(t, r, 6, 0, spread=2):
        if floor_ok(t, x, y, z):
            t.put(x, y, z, st(C(t.r.choice(['treasure_pile', 'treasure_pile', 'crypt_urn'])), facing=t.r.choice(list(DIRS))))
    for x, z, d in wall_cells(t, r)[:chests]:
        t.loot(x, y, z, tier, OPP[d])
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        if floor_ok(t, x, y, z):
            t.put(x, y, z, th['fire'])


def deco_chapel(t, r, th):
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    alongx = (x2 - x1) >= (z2 - z1)
    cx, cz = r.c
    if alongx:
        for x in range(x1 + 2, x2 - 4, 2):
            for z in range(z1 + 1, z2):
                if abs(z - cz) > 1 and floor_ok(t, x, y, z):
                    t.put(x, y, z, st(C('chapel_pew'), facing='east'))
        t.fill(x2 - 2, y - 1, z1 + 1, x2, y - 1, z2 - 1, th['accent'])
        t.put(x2 - 1, y, cz, st(C('bloodied_altar'), facing='west'))
        t.put(x2, y + 1, cz, st(C('wall_crucifix'), facing='west'))
        for z in (cz - 2, cz + 2):
            t.put(x2 - 1, y, z, st(C('gothic_candelabra'), facing='west'))
        t.loot(x2, y, cz - 3, 2, 'west')
    else:
        for z in range(z1 + 2, z2 - 4, 2):
            for x in range(x1 + 1, x2):
                if abs(x - cx) > 1 and floor_ok(t, x, y, z):
                    t.put(x, y, z, st(C('chapel_pew'), facing='south'))
        t.fill(x1 + 1, y - 1, z2 - 2, x2 - 1, y - 1, z2, th['accent'])
        t.put(cx, y, z2 - 1, st(C('bloodied_altar'), facing='north'))
        t.put(cx, y + 1, z2, st(C('wall_crucifix'), facing='north'))
        for x in (cx - 2, cx + 2):
            t.put(x, y, z2 - 1, st(C('gothic_candelabra'), facing='north'))
        t.loot(cx - 3, y, z2, 2, 'north')
    for x, z in spots(t, r, 1, 2):
        t.spawn(x, y, z)


def deco_hall(t, r, th, pillars=True):
    """Pillared hall with chandeliers, a spawner and a chest."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    if pillars:
        for x in range(x1 + 3, x2 - 2, 5):
            for z in range(z1 + 3, z2 - 2, 5):
                if not r.near_door(x, z, 3):
                    for yy in range(y, r.y2):
                        t.put(x, yy, z, th['pillar'])
                    t.put(x, y, z, th['trim'])
    for x in range(x1 + 5, x2 - 3, 6):
        for z in range(z1 + 5, z2 - 3, 6):
            if t.at(x, r.y2 - 1, z) == 'air':
                t.put(x, r.y2 - 1, z, st(C('great_chandelier'), facing='north') if r.y2 - r.y1 > 6 else th['light'])
    for x, z in spots(t, r, 1, 2):
        t.spawn(x, y, z)
    for x, z, d in wall_cells(t, r)[:1]:
        t.loot(x, y, z, 1, OPP[d])
    for x, z in spots(t, r, 5, 1, spread=3):
        t.put(x, y, z, t.r.choice([C('bone_pile') + '|facing=north', C('spilled_blood'), 'cobweb', C('scattered_bones')]))


def deco_torture(t, r, th):
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    for i, (x, z) in enumerate(spots(t, r, 7, 1, spread=3)):
        k = ['iron_maiden', 'torture_rack', 'iron_maiden', 'torture_rack', 'blood_pool', 'meat_hook', 'blood_pool'][i]
        if k == 'meat_hook':
            if t.at(x, r.y2 - 1, z) == 'air':
                t.put(x, r.y2 - 1, z, st(C(k), facing='north'))
                t.put(x, y, z, C('blood_pool'))
        elif k == 'blood_pool':
            t.put(x, y, z, C(k))
        else:
            t.put(x, y, z, st(C(k), facing=t.r.choice(list(DIRS))))
    for x, z, d in wall_cells(t, r, 1)[:4]:
        if t.at(x, y + 1, z) == 'air':
            t.put(x, y + 1, z, st(C('chained_skeleton'), facing=OPP[d]))
    for x, z in spots(t, r, 1, 2):
        t.spawn(x, y, z)
    for x, z, d in wall_cells(t, r)[:1]:
        t.loot(x, y, z, 1, OPP[d])


def deco_barracks(t, r, th):
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    for x, z, d in wall_cells(t, r)[:10]:
        f = OPP[d]
        dx, dz = DIRS[f]
        if floor_ok(t, x + dx, y, z + dz) and (x + z) % 3 == 0:
            t.put(x, y, z, st('red_bed', facing=OPP[f], part='head', occupied=False))
            t.put(x + dx, y, z + dz, st('red_bed', facing=OPP[f], part='foot', occupied=False))
        elif (x + z) % 3 == 1:
            t.put(x, y, z, st(C('weapon_rack'), facing=f))
        else:
            t.loot(x, y, z, 1, f, barrel=True)
    for x, z in spots(t, r, 1, 2):
        t.spawn(x, y, z)


def deco_forge(t, r, th):
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    cx, cz = r.c
    for x in range(x1 + 2, x2 - 1):
        t.put(x, y - 1, cz, 'lava')
        t.put(x, y - 2, cz, pick(t, th['wall']))
    for x in range(x1 + 2, x2 - 1, 4):
        for z in (cz - 2, cz + 2):
            if floor_ok(t, x, y, z):
                t.put(x, y, z, t.r.choice(['anvil|facing=north', 'blast_furnace|facing=south,lit=true', 'smithing_table', 'grindstone|face=floor,facing=north']))
    for x, z, d in wall_cells(t, r)[:2]:
        t.loot(x, y, z, 2, OPP[d])
    for x, z in spots(t, r, 1, 2):
        t.spawn(x, y, z)


def deco_lab(t, r, th):
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    for i, (x, z, d) in enumerate(wall_cells(t, r)[:10]):
        k = ['brewing_stand', 'cauldron', C('alchemists_bench'), C('druids_cauldron'), 'bookshelf', C('cobwebbed_shelf') + f'|facing={OPP[d]}'][i % 6]
        t.put(x, y, z, k if '|' in k or k.startswith('noctis') else k)
    for x, z in spots(t, r, 3, 1, spread=3):
        t.put(x, y, z, 'decorated_pot|facing=north,cracked=false,waterlogged=false')
    for x, z in spots(t, r, 2, 2):
        t.loot(x, y, z, 2, 'south')
    for x, z in spots(t, r, 1, 2):
        t.spawn(x, y, z, ['minecraft:witch', 'plague_zombie'])


DECO = dict(crypt=deco_crypt, ossuary=deco_ossuary, prison=deco_prison, library=deco_library, flooded=deco_flooded, trap=deco_trap,
            vault=deco_vault, chapel=deco_chapel, hall=deco_hall, torture=deco_torture, barracks=deco_barracks, forge=deco_forge, lab=deco_lab)


# ---------------------------------------------------------------- boss arena
def boss_arena(t, cx, y, cz, r, h, th, kind, exit_dir='north', shape='round', floor2=None, gallery=True, pool=None, sky=False):
    """A big lit arena: round or square floor at y, ring of 3x3 cover pillars, a raised three-step dais
    with the lair marker, braziers on the pillars, chandeliers, a gallery ring and an exit opening in
    exit_dir. Returns the exit wall cell (x, z)."""
    wall = th['wall']
    tr = th['trim']
    sb = stair_base(tr) or 'stone_brick'
    R = r + 2
    inside = (lambda x, z: math.hypot(x - cx, z - cz) <= r + .3) if shape == 'round' else (lambda x, z: max(abs(x - cx), abs(z - cz)) <= r)
    shell = (lambda x, z: math.hypot(x - cx, z - cz) <= r + 1.6) if shape == 'round' else (lambda x, z: max(abs(x - cx), abs(z - cz)) <= r + 1)
    for x in range(cx - R - 1, cx + R + 2):
        for z in range(cz - R - 1, cz + R + 2):
            if not shell(x, z):
                continue
            ins = inside(x, z)
            d = math.hypot(x - cx, z - cz)
            for yy in range(y - 1, y + h + 1):
                if yy == y - 1:
                    t.put(x, yy, z, pick(t, wall))
                elif yy == y:
                    if ins:
                        ringk = (int(d) % 4 == 0)
                        t.put(x, yy, z, (floor2 or tr) if ringk else pick(t, th['floor']))
                    else:
                        t.put(x, yy, z, pick(t, wall))
                elif yy == y + h:
                    t.put(x, yy, z, pick(t, wall))
                else:
                    t.put(x, yy, z, 'air' if ins else pick(t, wall))
    if sky:
        # open to the sky: the shell is only a parapet three blocks high with merlons
        for x in range(cx - R - 1, cx + R + 2):
            for z in range(cz - R - 1, cz + R + 2):
                if shell(x, z) and not inside(x, z):
                    for yy in range(y + 4, y + h + 1):
                        t.put(x, yy, z, 'air')
                    t.put(x, y + 4, z, pick(t, wall) if (x + z) % 2 else 'air')
                elif inside(x, z):
                    for yy in range(y + 1, y + h + 1):
                        t.put(x, yy, z, 'air')
        h = min(h, 9)
    for x in range(cx - R, cx + R + 1) if not sky else []:
        for z in range(cz - R, cz + R + 1):
            d = math.hypot(x - cx, z - cz) if shape == 'round' else max(abs(x - cx), abs(z - cz))
            if d <= r:
                lift = int(max(0, (r - d)) * .45)
                for k in range(lift):
                    t.put(x, y + h + k, z, 'air')
                t.put(x, y + h + lift, z, pick(t, wall))
                if lift and t.at(x, y + h + lift + 1, z) is None:
                    t.put(x, y + h + lift + 1, z, pick(t, wall))
    # rune ring and glowing centre
    for x in range(cx - r, cx + r + 1):
        for z in range(cz - r, cz + r + 1):
            d = math.hypot(x - cx, z - cz)
            if r * .55 - .5 < d <= r * .55 + .5:
                t.put(x, y, z, C('crypt_rune_floor'))
    # cover pillars
    pts = []
    for i in range(8):
        a = math.tau * i / 8 + math.pi / 8
        pts.append((cx + round(math.cos(a) * r * .72), cz + round(math.sin(a) * r * .72)))
    for px, pz in pts:
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for yy in range(y + 1, y + h):
                    t.put(px + dx, yy, pz + dz, th['pillar'] if (dx == 0 or dz == 0) else pick(t, wall))
        for f, (dx, dz) in DIRS.items():
            t.put(px + dx * 2, y + 1, pz + dz * 2, stairs(sb, OPP[f]))
            t.put(px + dx * 2, y + h - 1, pz + dz * 2, stairs(sb, OPP[f], 'top'))
            t.put(px + dx * 2, y + 6, pz + dz * 2, th['fire'] if False else 'air')
        t.put(px, y + 5, pz, th['pillar'])
        for f, (dx, dz) in DIRS.items():
            t.put(px + dx * 2, y + 5, pz + dz * 2, stairs(sb, OPP[f], 'top'))
            t.put(px + dx * 2, y + 6, pz + dz * 2, th['fire'])
    # dais: three steps, square, with the lair at its centre
    for step, rr in enumerate((4, 3, 2)):
        for x in range(cx - rr, cx + rr + 1):
            for z in range(cz - rr, cz + rr + 1):
                t.put(x, y + 1 + step, z, tr)
                for f, (dx, dz) in DIRS.items():
                    if max(abs(x + dx - cx), abs(z + dz - cz)) == rr + 1 and t.at(x + dx, y + 1 + step, z + dz) == 'air':
                        t.put(x + dx, y + 1 + step, z + dz, stairs(sb, OPP[f]))
    t.put(cx, y + 3, cz, C('crypt_rune_floor'))
    for dx, dz in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        t.put(cx + dx, y + 4, cz + dz, th['fire'])
    t.put(cx, y + 4, cz, C('ritual_circle') + '|facing=north')
    t.lair(cx, y + 4, cz, kind)
    t.main_lair = (kind, cx, y + 4, cz)
    # chandeliers over the floor ring
    top = y + h + int(r * .45) - 1
    for i in range(6 if not sky else 0):
        a = math.tau * i / 6
        x, z = cx + round(math.cos(a) * r * .45), cz + round(math.sin(a) * r * .45)
        for yy in range(y + h - 2, top + 1):
            if t.at(x, yy, z) == 'air':
                t.put(x, yy, z, 'iron_chain')
        t.put(x, y + h - 3, z, st(C('great_chandelier'), facing='north'))
    if not sky:
        for yy in range(y + h - 2, top + 1):
            if t.at(cx, yy, cz) == 'air':
                t.put(cx, yy, cz, 'iron_chain')
        t.put(cx, y + h - 3, cz, st(C('great_chandelier'), facing='north'))
    # gallery: a balcony ring with railings and spawners for adds
    if gallery and h >= 12 and not sky:
        gy = y + 7
        for x in range(cx - R, cx + R + 1):
            for z in range(cz - R, cz + R + 1):
                d = math.hypot(x - cx, z - cz) if shape == 'round' else max(abs(x - cx), abs(z - cz))
                if r - 2.2 < d <= r + .3 and t.at(x, gy, z) == 'air':
                    t.put(x, gy, z, slab(sb, 'top'))
                    if r - 2.2 < d <= r - 1.2:
                        t.put(x, gy + 1, z, 'iron_bars')
        for i in range(4):
            a = math.tau * i / 4 + math.pi / 4
            x, z = cx + round(math.cos(a) * (r - .8)), cz + round(math.sin(a) * (r - .8))
            if t.at(x, gy + 1, z) in ('air', None) or 'iron_bars' in (t.at(x, gy + 1, z) or ''):
                t.spawn(x, gy + 1, z, count=2, near=4, rng=20)
    # wall sconces
    for i in range(16):
        a = math.tau * i / 16
        x, z = cx + round(math.cos(a) * (r - .2)), cz + round(math.sin(a) * (r - .2))
        if t.at(x, y + 3, z) == 'air':
            t.put(x, y + 3, z, th['lamp'])
    # exit
    ex, ez = DIRS[exit_dir]
    wx, wz = cx + ex * (r + 1), cz + ez * (r + 1)
    return wx, wz


def open_wall(t, x, y, z, along, w=3, h=4, floor=None):
    hw = w // 2
    for o in range(-hw, hw + 1):
        X, Z = (x + o, z) if along == 'x' else (x, z + o)
        for yy in range(y, y + h):
            t.put(X, yy, Z, 'air')
        if floor:
            t.put(X, y - 1, Z, floor)


def spiral_shaft(t, cx, cz, y0, y1, th, r=3, door='west'):
    """Stair well: a square shaft whose stair spirals along its walls from y0 (walk level) up to y1,
    starting beside the door side so the bottom doorway opens onto the first step."""
    x1, z1, x2, z2 = cx - r, cz - r, cx + r, cz + r
    for y in range(y0 - 1, y1 + 5):
        for x in range(x1 - 1, x2 + 2):
            for z in range(z1 - 1, z2 + 2):
                edge = x in (x1 - 1, x2 + 1) or z in (z1 - 1, z2 + 1)
                if edge:
                    cur = t.at(x, y, z)
                    if cur is None or full_cube(cur):
                        t.put(x, y, z, pick(t, th['wall']))
                elif y == y0 - 1:
                    t.put(x, y, z, pick(t, th['floor']))
                else:
                    t.put(x, y, z, 'air')
    cells = t.rect_cells(x1, z1, x2, z2)
    dx, dz = DIRS[door]
    want = (cx + dx * r, cz + dz * r)
    i0 = cells.index(want) if want in cells else 0
    cells = cells[i0:] + cells[:i0]
    sb = stair_base(th['trim']) or 'stone_brick'
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            for y in range(y0, y1 + 1):
                t.put(x, y, z, th['pillar'] if (x == cx or z == cz) else pick(t, th['wall']))
    t.spiral(cells, y0, y1, sb, support=th['trim'], clear=3)
    for y in range(y0 + 3, y1, 6):
        for (lx, lz) in ((cx, z1 + 1), (cx, z2 - 1), (x1 + 1, cz), (x2 - 1, cz)):
            pass
    for k, y in enumerate(range(y0 + 4, y1 - 1, 7)):
        lx, lz = ((cx, z1), (x2, cz), (cx, z2), (x1, cz))[k % 4]
        ox, oz = (0, 1) if lz == z1 else (-1, 0) if lx == x2 else (0, -1) if lz == z2 else (1, 0)
        if t.at(lx + ox, y, lz + oz) not in (None, 'air') and full_cube(t.at(lx + ox, y, lz + oz)):
            t.put(lx + ox, y, lz + oz, th['lamp'].replace('hanging=true', 'hanging=false'))

# ---------------------------------------------------------------- layout engine
def stair_tunnel(t, x, z, d, y_top, y_bot, L, th, w=3, h=5, lamps=5):
    """Straight tunnel from wall cell (x, z) in direction d over L cells, floor (block) falling from
    y_top to y_bot as a flight of stairs centred in the run."""
    dx, dz = DIRS[d]
    dy = y_top - y_bot
    s0 = max(1, (L - dy) // 2)
    hw = w // 2
    sb = stair_base(th['trim']) or 'stone_brick'
    for i in range(L + 1):
        k = min(max(i - s0, -1), dy - 1)
        fy = y_top if i < s0 else y_top - (i - s0) if i < s0 + dy else y_bot
        step = s0 <= i < s0 + dy
        cx, cz = x + dx * i, z + dz * i
        for o in range(-hw - 1, hw + 2):
            X, Z = (cx + (-dz) * o, cz + dx * o)
            side = abs(o) == hw + 1
            for yy in range(fy - 2, fy + h + 2):
                cur = t.at(X, yy, Z)
                if side or yy == fy + h + 1 or yy < fy:
                    if cur is None:
                        t.put(X, yy, Z, pick(t, th['wall']))
                elif yy == fy:
                    t.put(X, yy, Z, stairs(sb, OPP[d]) if step else pick(t, th['floor']))
                    if step:
                        t.put(X, yy - 1, Z, pick(t, th['wall']))
                else:
                    t.put(X, yy, Z, 'air')
        if lamps and i % lamps == 2 and full_cube(t.at(cx, fy + h + 1, cz) or 'air'):
            t.put(cx, fy + h, cz, th['light'])
        if i % 4 == 0 and full_cube(t.at(cx, fy + h + 1, cz) or 'air'):
            for o in (-hw, hw):
                X, Z = (cx + (-dz) * o, cz + dx * o)
                f = DIRS_INV[((-dz) * (1 if o > 0 else -1), dx * (1 if o > 0 else -1))]
                if t.at(X, fy + h, Z) == 'air':
                    t.put(X, fy + h, Z, stairs(sb, f, 'top'))


DIRS_INV = {v: k for k, v in DIRS.items()}


def link(t, a, b, th, w=3, h=4, traps=0, item='arrow'):
    """Corridor between rooms a and b on the same level, with doors in their facing walls."""
    y = a.y1
    ox1, ox2 = max(a.x1 + 2, b.x1 + 2), min(a.x2 - 2, b.x2 - 2)
    oz1, oz2 = max(a.z1 + 2, b.z1 + 2), min(a.z2 - 2, b.z2 - 2)
    if ox2 - ox1 >= 2:
        x = (ox1 + ox2) // 2
        za, zb = (a.z2, b.z1) if a.z2 < b.z1 else (a.z1, b.z2)
        pts = [(x, za), (x, zb)]
        da, db = (x, za), (x, zb)
    elif oz2 - oz1 >= 2:
        z = (oz1 + oz2) // 2
        xa, xb = (a.x2, b.x1) if a.x2 < b.x1 else (a.x1, b.x2)
        pts = [(xa, z), (xb, z)]
        da, db = (xa, z), (xb, z)
    else:
        acx, acz = a.c
        bcx, bcz = b.c
        xa = a.x2 if bcx > acx else a.x1
        zb = b.z1 if acz < bcz else b.z2
        bx = min(max(bcx, b.x1 + 3), b.x2 - 3)
        az = min(max(acz, a.z1 + 3), a.z2 - 3)
        pts = [(xa, az), (bx, az), (bx, zb)]
        da, db = (xa, az), (bx, zb)
    carved = tunnel(t, pts, y, th, w, h)
    door_to(t, a, da[0], da[1], th, w, h)
    door_to(t, b, db[0], db[1], th, w, h)
    if traps:
        hw = w // 2
        for i, (x, z, alongx) in enumerate(carved):
            if 4 < i < len(carved) - 4 and i % 3 == 0 and traps > 0:
                o = hw if (i // 3) % 2 else -hw
                X, Z = (x, z + o) if alongx else (x + o, z)
                d = ('south' if o > 0 else 'north') if alongx else ('east' if o > 0 else 'west')
                wx, wz = X + DIRS[d][0], Z + DIRS[d][1]
                if full_cube(t.at(wx, y + 1, wz) or 'air') and floor_ok(t, X, y + 1, Z):
                    t.arrow_trap(X, y + 1, Z, d, item)
                    traps -= 1
    return carved


def descend(t, a, b, th, w=3, h=5):
    """Stair corridor from room a down to room b on a lower level; the rooms must face each other along
    one axis (b beyond a's wall in that direction, perpendicular ranges overlapping)."""
    ox1, ox2 = max(a.x1 + 2, b.x1 + 2), min(a.x2 - 2, b.x2 - 2)
    oz1, oz2 = max(a.z1 + 2, b.z1 + 2), min(a.z2 - 2, b.z2 - 2)
    if ox2 - ox1 >= 2:
        x = (ox1 + ox2) // 2
        if a.z2 < b.z1:
            d, z0, L = 'south', a.z2, b.z1 - a.z2
        else:
            d, z0, L = 'north', a.z1, a.z1 - b.z2
        stair_tunnel(t, x, z0, d, a.y1, b.y1, L, th, w, h)
        door_to(t, a, x, z0, th, w, 4)
        door_to(t, b, x, z0 + DIRS[d][1] * L, th, w, 4)
    else:
        assert oz2 - oz1 >= 2, ('descend: rooms do not face', a.kind, b.kind)
        z = (oz1 + oz2) // 2
        if a.x2 < b.x1:
            d, x0, L = 'east', a.x2, b.x1 - a.x2
        else:
            d, x0, L = 'west', a.x1, a.x1 - b.x2
        stair_tunnel(t, x0, z, d, a.y1, b.y1, L, th, w, h)
        door_to(t, a, x0, z, th, w, 4)
        door_to(t, b, x0 + DIRS[d][0] * L, z, th, w, 4)


def dungeon(t, th, rooms, links=(), descents=(), deco=True):
    """rooms: name -> (x1, y1, z1, x2, y2, z2, kind); links: (a, b[, traps]); descents: (upper, lower)."""
    R = {k: Room(*v) for k, v in rooms.items()}
    for r in R.values():
        build_room(t, r, th)
    for l in links:
        link(t, R[l[0]], R[l[1]], th, traps=l[2] if len(l) > 2 else 0)
    for a, b in descents:
        descend(t, R[a], R[b], th)
    if deco:
        finish(t, R, th)
    return R


def finish(t, R, th):
    for r in R.values():
        furnish_room(t, r, th)


def furnish_room(t, r, th):
    """Resolve the room's kind for this variant and furnish it with the room's own random stream, so
    rooms that cross a piece boundary come out identical in every variant."""
    saved = t.r
    t.r = room_rng(r)
    r.kind = room_kind(r)
    if '#' in r.kind:
        r.kind, tr = r.kind.split('#')
        r.trial = int(tr)
    if not hasattr(t, 'rooms'):
        t.rooms = []
    t.rooms.append(r)
    r.owner = t
    if r.kind != 'flooded':
        dress_room(t, r, th)
        floor_pattern(t, r, th)
        wainscot(t, r, th)
    if _DDR.author(t, r, th):
        pass
    elif r.kind in DECO:
        DECO[r.kind](t, r, th)
    if r.kind not in ('flooded',):
        weather(t, r, th)
        light_room(t, r, th)
    if not wall_mural(t, r, th):
        rose_light(t, r, th)
    t.r = saved


def gate(t, cx, cz, y, r, d, th, w=3, h=5):
    """Carve an opening through a round arena wall toward d; returns the outer wall cell."""
    dx, dz = DIRS[d]
    for k in range(r - 1, r + 4):
        x, z = cx + dx * k, cz + dz * k
        for o in range(-(w // 2), w // 2 + 1):
            X, Z = x + (-dz) * o, z + dx * o
            for yy in range(y + 1, y + 1 + h):
                t.put(X, yy, Z, 'air')
            t.put(X, y, Z, th['trim'])
    return cx + dx * (r + 3), cz + dz * (r + 3)


def arena_link(t, ax, az, room, th, d, w=3, h=4, traps=0):
    """Corridor from an arena gate cell to a room door (L-shaped)."""
    y = room.y1
    rx, rz = room.c
    if d in ('north', 'south'):
        zb = room.z2 if d == 'north' else room.z1
        bx = min(max(ax, room.x1 + 3), room.x2 - 3)
        pts = [(ax, az), (ax, (az + zb) // 2), (bx, (az + zb) // 2), (bx, zb)]
        db = (bx, zb)
    else:
        xb = room.x2 if d == 'west' else room.x1
        bz = min(max(az, room.z1 + 3), room.z2 - 3)
        pts = [(ax, az), ((ax + xb) // 2, az), ((ax + xb) // 2, bz), (xb, bz)]
        db = (xb, bz)
    pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
    tunnel(t, pts, y, th, w, h)
    door_to(t, room, db[0], db[1], th, w, h)


def shell(t, rock, ymax=None, passes=2):
    """Wrap every carved cell below ymax in rock so caves and aquifers cannot breach the dungeon."""
    ymax = t.G if ymax is None else ymax
    front = {p for p, k in t.b.items() if p[1] < ymax and k == 'air'}
    for _ in range(passes):
        nxt = set()
        for (x, y, z) in front:
            for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                q = (x + dx, y + dy, z + dz)
                if q[1] < ymax and q not in t.b and t.ok(*q):
                    t.b[q] = pick(t, rock)
                    t.skirt.add(q)
                    nxt.add(q)
        front = nxt


def exit_shaft(t, cx, cz, y0, y1, th, door='west', r=3):
    """Spiral stair shaft from floor y0 (block) up to the surface floor y1 with a door at the bottom."""
    spiral_shaft(t, cx, cz, y0 + 1, y1, th, r, door)
    dx, dz = DIRS[door]
    x, z = cx + dx * (r + 1), cz + dz * (r + 1)
    for o in (-1, 0, 1):
        X, Z = x + (-dz) * o, z + dx * o
        for yy in range(y0 + 1, y0 + 4):
            t.put(X, yy, Z, 'air')
        t.put(X, y0, Z, th['trim'])
    return x, z



# ================================================================ surface kit
def ground(t, cx, cz, rx, rz, y, top='grass_block', sub='dirt', deep='stone', depth=6, mix=None, round_=True, jag=2.0):
    """A local patch of ground (top at y) with a tapering foundation so it sits on uneven terrain."""
    for x in range(cx - rx - 2, cx + rx + 3):
        for z in range(cz - rz - 2, cz + rz + 3):
            d = math.hypot((x - cx) / max(rx, 1), (z - cz) / max(rz, 1)) if round_ else max(abs(x - cx) / max(rx, 1), abs(z - cz) / max(rz, 1))
            edge = d + (S._R.random() - .5) * jag / max(rx, 1)
            if edge > 1:
                continue
            dd = int(depth * (1.2 - edge))
            if (x, y, z) not in t.b:
                t.put(x, y, z, pick(t, mix) if mix else top)
            for k in range(1, dd + 1):
                if (x, y - k, z) not in t.b:
                    t.put(x, y - k, z, sub if k < 3 else deep)
            for k in range(1, 6):
                if (x, y + k, z) not in t.b:
                    t.b[(x, y + k, z)] = 'air'


def graveyard(t, x1, z1, x2, z2, y, n_=20, stone='polished_blackstone', fence=True):
    for i in range(n_ * 3):
        x, z = t.r.randint(x1 + 1, x2 - 1), t.r.randint(z1 + 1, z2 - 3)
        if all(t.at(x + dx, y + 1, z + dz) in (None, 'air') for dx in (-1, 0, 1) for dz in (-1, 0, 1, 2, 3)) and t.at(x, y, z) not in (None, 'air'):
            S.tomb(t, x, y, z, 'south', stone=t.r.choice([stone, 'mossy_stone_brick', 'cobbled_deepslate']), lit=t.r.random() < .3)
            n_ -= 1
            if n_ <= 0:
                break
    if fence:
        for x in range(x1, x2 + 1):
            for z in (z1, z2):
                if t.r.random() < .85 and t.at(x, y + 1, z) in (None, 'air'):
                    t.put(x, y + 1, z, 'iron_bars' if (x - x1) % 6 else 'polished_blackstone_wall')
        for z in range(z1, z2 + 1):
            for x in (x1, x2):
                if t.r.random() < .85 and t.at(x, y + 1, z) in (None, 'air'):
                    t.put(x, y + 1, z, 'iron_bars' if (z - z1) % 6 else 'polished_blackstone_wall')


def mausoleum(t, x1, z1, x2, z2, y, th, wall='polished_deepslate', trim='deepslate_tile', roof='deepslate_tile', face='south', h=9):
    """Gabled stone mausoleum on a stepped plinth with a columned porch on face; interior left open."""
    sb = stair_base(trim) or 'stone_brick'
    for k in range(3):
        for x in range(x1 - 3 + k, x2 + 4 - k):
            for z in range(z1 - 3 + k, z2 + 4 - k):
                t.put(x, y + k - 2, z, 'polished_deepslate' if k == 2 else 'cobbled_deepslate')
                for d in range(1, 7 - k):
                    if (x, y + k - 2 - d, z) not in t.b:
                        t.put(x, y + k - 2 - d, z, 'cobbled_deepslate')
    t.walls(x1, y, z1, x2, y + h, z2, wall)
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            for yy in range(y + 1, y + h + 1):
                t.put(x, yy, z, 'air')
            t.put(x, y, z, pick(t, th['floor']))
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        for yy in range(y, y + h + 2):
            t.put(x, yy, z, 'chiseled_deepslate' if yy % 4 == 0 else 'deepslate_tiles')
        t.put(x, y + h + 2, z, C('grotesque_statue') + '|facing=' + face)
    ring_trim(t, x1, z1, x2, z2, y + h, sb, 'top')
    ring_trim(t, x1, z1, x2, z2, y + 1, sb, 'bottom')
    axis = 'z' if face in ('north', 'south') else 'x'
    top = t.gable(x1, z1, x2, z2, y + h + 1, axis, roof, {'purpur': 'purpur_block'}.get(roof, roof + 's'), 1, 1, wall, th['glass'], None,
                  finial=['iron_bars', 'lightning_rod'])
    # porch and door
    mx, mz = (x1 + x2) // 2, (z1 + z2) // 2
    dx, dz = DIRS[face]
    if face in ('north', 'south'):
        zf = z2 if face == 'south' else z1
        for o in (-1, 0, 1):
            for yy in range(y + 1, y + 5):
                t.put(mx + o, yy, zf, 'air')
        t.put(mx, y + 5, zf, 'chiseled_deepslate')
        t.put(mx - 1, y + 4, zf, stairs(sb, 'east', 'top')); t.put(mx + 1, y + 4, zf, stairs(sb, 'west', 'top'))
        for o in (-3, 3):
            for k in range(1, 4):
                t.pillar(mx + o, zf + dz * k, y + 1, y + 6, 'polished_deepslate_wall' if k == 3 else 'air') if False else None
            for yy in range(y + 1, y + 7):
                t.put(mx + o, yy, zf + dz * 3, 'deepslate_tiles' if yy in (y + 1, y + 6) else 'polished_deepslate_wall')
        for x in range(mx - 4, mx + 5):
            for k in range(1, 4):
                t.put(x, y + 7, zf + dz * k, slab(trim, 'bottom') if abs(x - mx) == 4 else slab(trim, 'top'))
                t.put(x, y, zf + dz * k, 'polished_deepslate')
        for o in (-2, 2):
            t.put(mx + o, y + 1, zf + dz * 2, th['fire'])
    return top


def shaft_landing(t, cx, cz, y, th, r=3, door='south'):
    """The way off the top of a spiral shaft (phase 12). `spiral_shaft` fills the inner block of the shaft up to its top row `y` and leaves a one-wide ring of air round it for the
    stair, so the last step ends beside a trench: the ring cells that carry no stair are left open and the floor of the room round the shaft stops at the ring's wall. Here the
    ring cells with no stair in the four rows `y - 3 .. y` get a floor block at `y`, and the wall of the shaft on the side `door` is cut (three wide, three high) so a person walks
    from the floor of the room on to the ring, across it and on to the top of the core, and up or down the stair."""
    dx, dz = DIRS[door]
    for x in range(cx - r, cx + r + 1):
        for z in range(cz - r, cz + r + 1):
            if max(abs(x - cx), abs(z - cz)) != r:
                continue
            if any('stairs' in (t.at(x, yy, z) or '') for yy in range(y - 3, y + 1)):
                continue
            t.put(x, y, z, th['trim'])
    wx, wz = cx + dx * (r + 1), cz + dz * (r + 1)
    for o in (-1, 0, 1):
        X, Z = wx + (-dz) * o, wz + dx * o
        t.put(X, y, Z, th['trim'])
        for yy in range(y + 1, y + 4):
            t.put(X, yy, Z, 'air')


def exit_hut(t, cx, cz, y, th, r=3, landing=False):
    """A small ruined chapel over the top of an exit shaft. `landing` (phase 12) opens the way from the door to the top of the stair (see `shaft_landing`)."""
    x1, z1, x2, z2 = cx - r - 2, cz - r - 2, cx + r + 2, cz + r + 2
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            for d in range(0, 5):
                if (x, y - d, z) not in t.b:
                    t.put(x, y - d, z, 'cobbled_deepslate')
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if x in (x1, x2) or z in (z1, z2):
                hh = 6 - int(abs(math.sin(x * 1.3 + z)) * 3)
                for yy in range(y + 1, y + 1 + hh):
                    t.put(x, yy, z, pick(t, th['wall']))
    open_wall(t, cx, y + 1, z2, 'x', 3, 4)
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        for yy in range(y + 1, y + 8):
            t.put(x, yy, z, th['pillar'])
    t.put(cx, y + 1, z2 + 1, th['fire'])
    if landing:
        shaft_landing(t, cx, cz, y, th, r, 'south')


# ================================================================ OVERWORLD
def sunken_catacombs():
    """Three levels of catacombs under a graveyard: a pillared entry hall, crypts, an ossuary, a
    library, prisons and an arrow gauntlet, a flooded crypt, then a stair to the Gorged One's arena
    48 blocks down. The vault behind the arena climbs back to the surface by a spiral shaft."""
    th = TH['catacomb']
    G = 64
    t = DT('sunken_catacombs', 138, 92, 138, G, 4401, th)
    L1, L2, L3 = 48, 32, 16
    rooms = {
        'entry': (50, L1, 58, 86, L1 + 10, 86, 'hall|ritual|collapsed'),
        'crypt_w': (12, L1, 60, 38, L1 + 8, 84, 'crypt|ossuary'),
        'library': (98, L1, 60, 124, L1 + 9, 84, 'library|lab|ritual'),
        'ossuary': (52, L1, 98, 84, L1 + 9, 124, 'ossuary|crypt'),
        'gauntlet': (12, L1, 98, 40, L1 + 7, 112, 'trap'),
        'prison': (12, L1, 12, 44, L1 + 8, 40, 'prison|torture|barracks'),
        'chapel': (90, L1, 12, 124, L1 + 9, 40, 'chapel|ritual|library'),
        'h_land': (98, L2, 66, 124, L2 + 8, 88, 'hall|collapsed'),
        'h_flood': (98, L2, 100, 124, L2 + 8, 126, 'flooded'),
        'h_crypt': (50, L2, 100, 86, L2 + 8, 126, 'crypt|treasury|puzzle'),
        'h_barracks': (12, L2, 100, 40, L2 + 7, 126, 'barracks|prison'),
        'h_torture': (12, L2, 52, 38, L2 + 8, 84, 'torture|lab|ritual'),
        'h_ossuary': (12, L2, 12, 40, L2 + 8, 38, 'ossuary|crypt|collapsed'),
        'd_prison': (58, L3, 8, 92, L3 + 8, 34, 'guard#6'),
        'd_torture': (10, L3, 48, 34, L3 + 8, 74, 'torture|puzzle|ritual'),
        'd_vault': (104, L3, 58, 126, L3 + 8, 82, 'vault'),
    }
    links = [('entry', 'crypt_w'), ('entry', 'library'), ('entry', 'ossuary'), ('crypt_w', 'gauntlet', 3), ('crypt_w', 'prison'),
             ('prison', 'chapel'), ('h_land', 'h_flood'), ('h_flood', 'h_crypt'), ('h_crypt', 'h_barracks', 2), ('h_barracks', 'h_torture'),
             ('h_torture', 'h_ossuary')]
    R = dungeon(t, th, rooms, links, [('chapel', 'h_land') if False else ('library', 'h_land')] if False else [], deco=False)
    descend(t, R['chapel'], R['h_land'], th) if False else None
    # the two flights between levels
    descend(t, R['library'], R['h_flood'], th) if False else None
    stair_tunnel(t, 111, 40, 'south', L1, L2, 26, th)
    door_to(t, R['chapel'], 111, 40, th)
    door_to(t, R['h_land'], 111, 66, th)
    stair_tunnel(t, 40, 25, 'east', L2, L3, 18, th)
    door_to(t, R['h_ossuary'], 40, 25, th)
    door_to(t, R['d_prison'], 58, 25, th)
    # the arena of the Gorged One
    ax, az, ar = 68, 66, 21
    boss_arena(t, ax, L3, az, ar, 14, th, 4, 'east')
    gx, gz = gate(t, ax, az, L3, ar, 'north', th)
    tunnel(t, [(ax, az - ar - 1), (ax, 34)], L3, th, 3, 4)
    door_to(t, R['d_prison'], ax, 34, th)
    gx, gz = gate(t, ax, az, L3, ar, 'west', th)
    tunnel(t, [(ax - ar - 1, az), (34, az)], L3, th, 3, 4)
    door_to(t, R['d_torture'], 34, az, th)
    gx, gz = gate(t, ax, az, L3, ar, 'east', th)
    tunnel(t, [(ax + ar - 1, az), (104, az)], L3, th, 3, 4)
    door_to(t, R['d_vault'], 104, az, th)
    for (x, z, d) in ((ax, az - ar - 2, 'north'), (ax - ar - 2, az, 'west')):
        for o in (-1, 1):
            X, Z = (x + o * 2, z) if d == 'north' else (x, z + o * 2)
    # iron portcullis over the east gate (the vault): bars above the opening
    for o in (-1, 0, 1):
        t.put(ax + ar + 1, L3 + 5, az + o, 'iron_bars')
    # entrance: graveyard and mausoleum with the grand stair down to the entry hall
    ground(t, 68, 40, 34, 26, G, 'grass_block', 'dirt', 'stone', 6, mix=mix(('grass_block', 6), ('podzol', 2), ('coarse_dirt', 2), ('moss_block', 1)))
    mausoleum(t, 61, 36, 75, 50, G, th, face='north')
    stair_tunnel(t, 68, 38, 'south', G, L1, 20, th, 3, 5)
    door_to(t, R['entry'], 68, 58, th)
    graveyard(t, 38, 16, 98, 60, G, 26)
    for x, z in ((44, 22), (92, 24), (40, 54), (96, 56), (70, 18)):
        tree2(t, x, G + 1, z, 8, 'dark_oak_log', 'dark_oak', 2.5, dead=True)
    # exit: spiral from the vault to a ruined chapel on the surface
    ex, ez = 132, 70
    exit_shaft(t, ex, ez, L3, G, th, 'west')
    tunnel(t, [(126, 70), (128, 70)], L3, th, 3, 4)
    door_to(t, R['d_vault'], 126, 70, th)
    ground(t, ex, ez, 6, 6, G, 'grass_block', 'dirt', 'stone', 5)
    exit_hut(t, ex, ez, G, th)
    # rooms get their furniture after every door is cut
    finish(t, R, th)
    deco_vault(t, R['d_vault'], th, 3, 5)
    shell(t, mix(('deepslate', 3), ('tuff', 1), ('stone', 2)), G - 1)
    t.views = [('arena', (44, 42, 128, 92), L3 + 9, 0), ('crypts', (10, 56, 90, 128), L1 + 6, 0), ('entrance', (30, 14, 106, 64), 99, 0)]
    return t


LAND = ['minecraft:plains', 'minecraft:sunflower_plains', 'minecraft:meadow', 'minecraft:forest', 'minecraft:birch_forest', 'minecraft:dark_forest',
        'minecraft:taiga', 'minecraft:old_growth_spruce_taiga', 'minecraft:old_growth_pine_taiga', 'minecraft:savanna', 'minecraft:swamp',
        'minecraft:snowy_plains', 'minecraft:snowy_taiga', 'minecraft:windswept_hills', 'minecraft:windswept_forest', 'minecraft:flower_forest']
reg(sunken_catacombs, 'overworld', LAND, mode='deep', terrain='none', faction='vampire', cuts=(20, 36, 52, 70))

def nave_arcade(t, x, z1, z2, y0, h, th, step=4):
    """Open a wall line (x fixed, along z) into pointed arches between piers every `step`."""
    sb = stair_base(th['trim']) or 'stone_brick'
    for z in range(z1 + 1, z2):
        u = (z - z1) % step
        if u == 0:
            for y in range(y0, y0 + h + 1):
                t.put(x, y, z, th['pillar'])
            continue
        top = y0 + h - (1 if u in (1, step - 1) else 0)
        for y in range(y0, top):
            t.put(x, y, z, 'air')
        if u == 1:
            t.put(x, top, z, stairs(sb, 'north', 'top'))
        elif u == step - 1:
            t.put(x, top, z, stairs(sb, 'south', 'top'))


def spire(t, cx, cz, y0, r, h, mat, tip=None, lucarnes=True, glow=None):
    """Octagonal-ish spire with lucarne windows near its base."""
    t.cone(cx, y0, cz, r, h, mat, tip or ['iron_bars', 'lightning_rod', 'lightning_rod'], inner='air')
    if lucarnes:
        for d, (dx, dz) in DIRS.items():
            x, z = cx + dx * int(r - 1), cz + dz * int(r - 1)
            t.put(x, y0 + 2, z, glow or 'iron_bars')
            t.put(x, y0 + 3, z, glow or 'iron_bars')


def black_cathedral():
    """A colossal desecrated cathedral: twin west spires past 90 blocks, a buttressed nave with aisles,
    transept, crossing lantern and apse; a crypt beneath with Witchfinder Kael's arena."""
    th = TH['cathedral']
    G = 24
    t = DT('black_cathedral', 108, 128, 150, G, 9001, th)
    y = G + 1
    W_ = 'stone_bricks'
    TR = 'polished_andesite'
    sb = 'stone_brick'
    wallmix = [('stone_bricks', 6), ('cracked_stone_bricks', 2), ('mossy_stone_bricks', 1), ('tuff_bricks', 1)]
    glass_a, glass_b = C('grave_stained_glass_pane'), C('vesper_stained_glass_pane')
    ground(t, 54, 75, 52, 72, G, mix=mix(('grass_block', 8), ('podzol', 2), ('coarse_dirt', 2), ('gravel', 1)), depth=8, round_=False, jag=6)
    # plaza in front of the west front (south)
    for x in range(30, 79):
        for z in range(130, 148):
            t.put(x, G, z, t.r.choice(['stone_bricks', 'polished_andesite', 'cracked_stone_bricks', 'andesite']))
    NX1, NX2, Z1, Z2 = 42, 62, 34, 122       # nave
    AH = 16                                   # aisle height
    NH = 32                                   # nave wall height
    # aisles
    for ax1, ax2 in ((28, 42), (62, 76)):
        S.gothic_hall(t, ax1, Z1 + 6, ax2, Z2, y, AH, W_, TR, glass_a, 'deepslate_tile', 'deepslate_tiles', 'z', 1, None, 'polished_andesite',
                      None, wallmix, None)
    # nave over the aisles (its walls stand on arcades)
    top = S.gothic_hall(t, NX1, Z1, NX2, Z2, y, NH, W_, TR, glass_b, 'deepslate_tile', 'deepslate_tiles', 'z', 1, None, 'polished_andesite',
                        ('stone_brick_wall', 'lightning_rod'), wallmix, 'iron_bars')
    # transept
    S.gothic_hall(t, 14, 74, 90, 94, y, NH, W_, TR, glass_b, 'deepslate_tile', 'deepslate_tiles', 'x', 1, None, 'polished_andesite',
                  ('stone_brick_wall', 'lightning_rod'), wallmix, 'iron_bars')
    # reopen the interior: clear the crossing and the aisle/nave/transept junctions
    t.air(NX1 + 1, y, 75, NX2 - 1, y + NH + 14, 93)
    t.air(15, y, 75, 89, y + NH - 1, 93)
    t.air(NX1 + 1, y, Z1 + 1, NX2 - 1, y + NH - 1, Z2 - 1)
    for x in (NX1, NX2):
        nave_arcade(t, x, Z1 + 6, 74, y, 11, th)
        nave_arcade(t, x, 94, Z2, y, 11, th)
    for x in (NX1, NX2):
        for z in range(75, 94):
            for yy in range(y, y + NH):
                t.put(x, yy, z, 'air')
    # clerestory: big triple lancets above the aisle roofs
    for z in range(Z1 + 4, Z2 - 2, 4):
        if 72 <= z <= 96:
            continue
        for x, o in ((NX1, -1), (NX2, 1)):
            t.lancet('z', x, z, y + AH + 5, 9, glass_b, 1, 'chiseled_stone_bricks', o)
    # flying buttresses over the aisles
    for z in range(Z1 + 8, Z2 - 1, 8):
        if 70 <= z <= 98:
            continue
        S.flyer(t, NX1, z, 'west', y + NH - 3, 15, AH + 6, y, W_, sb, 'stone_brick_wall', 'lightning_rod')
        S.flyer(t, NX2, z, 'east', y + NH - 3, 15, AH + 6, y, W_, sb, 'stone_brick_wall', 'lightning_rod')
    # crossing lantern and spire
    CX, CZ = 52, 84
    t.walls(NX1, y + NH, 74, NX2, y + NH + 14, 94, W_)
    for z in range(76, 94, 4):
        for x, o in ((NX1, -1), (NX2, 1)):
            t.lancet('z', x, z, y + NH + 3, 8, glass_a, 1, 'chiseled_stone_bricks', o)
    for x in range(NX1 + 2, NX2 - 1, 4):
        for z, o in ((74, -1), (94, 1)):
            t.lancet('x', z, x, y + NH + 3, 8, glass_a, 1, 'chiseled_stone_bricks', o)
    ring_trim(t, NX1, 74, NX2, 94, y + NH + 14, sb, 'top')
    t.fill(NX1, y + NH + 15, 74, NX2, y + NH + 15, 94, 'polished_andesite')
    S.crenel(t, NX1, 74, NX2, 94, y + NH + 16, 'stone_brick_wall')
    for x, z in ((NX1, 74), (NX2, 74), (NX1, 94), (NX2, 94)):
        pinnacle(t, x, y + NH + 16, z, 'stone_brick_wall', ['lightning_rod'], 4)
    spire(t, CX, CZ, y + NH + 16, 8.5, 30, 'deepslate_tiles')
    # apse (north): half round, lower, with tall lancets
    AX, AZ, AR = 52, 34, 10
    for yy in range(y, y + NH - 4):
        for x in range(AX - AR - 1, AX + AR + 2):
            for z in range(AZ - AR - 1, AZ + 1):
                d = math.hypot(x - AX, z - AZ)
                if d <= AR + .5:
                    t.put(x, yy, z, t.r.choices([k for k, _ in wallmix], [w for _, w in wallmix])[0] if d > AR - .7 else 'air')
    for x in range(AX - AR, AX + AR + 1):
        for z in range(AZ - AR, AZ + 1):
            if math.hypot(x - AX, z - AZ) <= AR + .5:
                t.put(x, G, z, 'polished_andesite')
    for k in range(-4, 5):
        a = math.pi + k * math.pi / 10
        x, z = AX + round(math.cos(a) * AR), AZ + round(math.sin(a) * AR)
        if z < AZ - 1:
            for yy in range(y + 3, y + 18):
                t.put(x, yy, z, glass_b if yy < y + 17 else 'chiseled_stone_bricks')
    for x in range(AX - AR - 1, AX + AR + 2):
        for z in range(AZ - AR - 1, AZ + 1):
            d = math.hypot(x - AX, z - AZ)
            if d <= AR + 1.5:
                h_ = int(max(0, AR + 1.5 - d) * 1.1)
                t.put(x, y + NH - 4 + h_, z, 'deepslate_tiles')
                if d > AR + .5:
                    t.put(x, y + NH - 4, z, stairs('deepslate_tile', 'south' if z > AZ - AR / 2 else 'north'))
    # west front: twin towers, rose window, portal
    for tx1 in (27, 63):
        tx2 = tx1 + 14
        tz1, tz2 = 118, 132
        t.walls(tx1, G, tz1, tx2, y + 58, tz2, W_)
        retex(t, (tx1, G, tz1, tx2, y + 58, tz2), W_, wallmix)
        t.air(tx1 + 1, y, tz1 + 1, tx2 - 1, y + 57, tz2 - 1)
        for yy in range(y + 10, y + 58, 12):
            t.fill(tx1 + 1, yy, tz1 + 1, tx2 - 1, yy, tz2 - 1, 'spruce_planks')
            t.fill(tx1 + 2, yy, tz1 + 2, tx1 + 4, yy, tz1 + 4, 'air')
            for k in range(12):
                t.put(tx1 + 2 + (k % 3), yy - 11 + k, tz1 + 2, 'ladder|facing=south') if False else None
            for yy2 in range(yy - 11, yy + 1):
                t.put(tx1 + 3, yy2, tz1 + 1 + 0, 'ladder|facing=south')
        for c in ((tx1, tz1), (tx2, tz1), (tx1, tz2), (tx2, tz2)):
            for f, (dx, dz) in DIRS.items():
                if (dx and (c[0] + dx < tx1 or c[0] + dx > tx2)) or (dz and (c[1] + dz < tz1 or c[1] + dz > tz2)):
                    buttress(t, c[0], c[1], f, y, 44, W_, sb, 3)
        for yy in (y + 14, y + 28, y + 42):
            for xx in range(tx1 + 3, tx2 - 2, 4):
                t.lancet('x', tz2, xx, yy, 8, glass_a, 1, 'chiseled_stone_bricks', 1)
            for zz in range(tz1 + 3, tz2 - 2, 4):
                t.lancet('z', tx1, zz, yy, 8, glass_a, 1, 'chiseled_stone_bricks', -1)
                t.lancet('z', tx2, zz, yy, 8, glass_a, 1, 'chiseled_stone_bricks', 1)
        ring_trim(t, tx1, tz1, tx2, tz2, y + 58, sb, 'top')
        t.fill(tx1, y + 59, tz1, tx2, y + 59, tz2, 'polished_andesite')
        S.crenel(t, tx1, tz1, tx2, tz2, y + 60, 'stone_brick_wall')
        for x, z in ((tx1, tz1), (tx2, tz1), (tx1, tz2), (tx2, tz2)):
            pinnacle(t, x, y + 60, z, 'stone_brick_wall', ['lightning_rod'], 5)
        spire(t, (tx1 + tx2) // 2, (tz1 + tz2) // 2, y + 60, 6.5, 34, 'deepslate_tiles', glow=C('grave_stained_glass_pane'))
        # belfry bells
        t.put((tx1 + tx2) // 2, y + 56, (tz1 + tz2) // 2, 'bell|attachment=ceiling,facing=north')
    # front wall between the towers
    t.fill(NX1, G, 122, NX2, y + NH, 122, W_)
    retex(t, (NX1, G, 122, NX2, y + NH, 122), W_, wallmix)
    t.rose('x', 122, 52, y + 22, 7.5, 'polished_andesite', lambda d, th_: C('vesper_stained_glass') if d < 4 else C('grave_stained_glass'),
           'chiseled_stone_bricks', 12)
    t.gable(NX1, 122, NX2, 126, y + NH + 1, 'z', 'deepslate_tile', 'deepslate_tiles', 1, 0, W_) if False else None
    # deep stepped portal
    for k in range(4):
        w_ = 3 + (3 - k)
        for xx in range(52 - w_, 53 + w_):
            for yy in range(y, y + 9 + (3 - k) * 2 - abs(xx - 52) // 2):
                t.put(xx, yy, 122 - k, 'air' if k < 3 else 'air')
        for xx in (52 - w_ - 1, 52 + w_ + 1):
            for yy in range(y, y + 7 + (3 - k) * 2):
                t.put(xx, yy, 122 + (3 - k) - 3, TR)
    for xx in range(48, 57):
        for zz in range(119, 123):
            t.put(xx, G, zz, 'polished_andesite')
    for zz in range(123, 131):
        for xx in range(47, 58):
            t.put(xx, G, zz, 'polished_andesite' if abs(xx - 52) > 1 else 'red_nether_bricks')
    for xx in (46, 58):
        for zz in range(124, 146, 5):
            S.statue(t, xx, G + 1, zz, 'east' if xx == 46 else 'west', 'polished_andesite', 'chiseled_stone_bricks', 'stone_bricks')
    # interior: floor, pews, runner, altar, organ, chandeliers
    for x in range(NX1 + 1, NX2):
        for z in range(Z1 + 1, Z2):
            t.put(x, G, z, 'polished_andesite' if (x + z) % 2 else 'deepslate_tiles')
    for z in range(Z1 + 1, 122):
        for x in (51, 52, 53):
            t.put(x, G, z, 'red_nether_bricks' if x == 52 else 'polished_blackstone_bricks')
    for z in range(98, 120, 2):
        for x in list(range(NX1 + 2, 50)) + list(range(55, NX2 - 1)):
            t.put(x, y, z, st(C('chapel_pew'), facing='south'))
    t.fill(46, G + 1, 38, 58, G + 1, 50, 'polished_andesite')
    t.fill(48, G + 2, 38, 56, G + 2, 46, 'polished_andesite')
    for x in range(46, 59):
        t.put(x, G + 1, 51, stairs('polished_andesite', 'north'))
    t.put(52, G + 3, 42, st(C('bloodied_altar'), facing='south'))
    for x in (49, 55):
        t.put(x, G + 3, 42, st(C('gothic_candelabra'), facing='south'))
    for x in range(44, 61):
        t.put(x, G + 1, 30, st(C('organ_pipes'), facing='south'))
        t.put(x, G + 2, 30, st(C('organ_pipes'), facing='south'))
    t.put(52, G + 3, 39, st(C('bone_throne'), facing='south'))
    for z in range(40, 120, 10):
        hang(t, 52, y + 17, z, st(C('great_chandelier'), facing='north'))
    for x in (29, 75):
        for z in range(44, 120, 6):
            if floor_ok(t, x, y, z):
                t.put(x, y, z, st(C('gothic_candelabra'), facing='east' if x < 52 else 'west'))
    # loot and spawners upstairs and in the aisles
    t.loot(29, y, 50, 2, 'east'); t.loot(75, y, 110, 2, 'west'); t.loot(16, y, 84, 2, 'east'); t.loot(88, y, 84, 2, 'west')
    t.loot(32, y + 10, 122 + 4, 1, 'south'); t.loot(68, y + 22, 126, 2, 'south')
    for x, z in ((34, 60), (70, 60), (34, 104), (70, 104), (20, 80), (84, 88)):
        t.spawn(x, y, z)
    # crypt: a stair from the north transept arm down to the crypt hall
    CY = G - 18
    th2 = TH['catacomb']
    rooms = {'crypt_hall': (26, CY, 98, 60, CY + 9, 124, 'crypt|ritual|ossuary'), 'ossuary': (66, CY, 100, 92, CY + 8, 124, 'ossuary|collapsed|lab'),
             'vault': (36, CY, 40, 68, CY + 8, 58, 'vault'), 'reliquary': (70, CY, 36, 92, CY + 8, 60, 'library|treasury|ritual')}
    R = dungeon(t, th2, rooms, [('crypt_hall', 'ossuary', 2)], deco=False)
    stair_tunnel(t, 22, 93, 'south', G, CY, 22, th2, 3, 5)
    for yy in range(y, y + 4):
        for xx in (21, 22, 23):
            t.put(xx, yy, 93, 'air')
    door_to(t, R['crypt_hall'], 26, 115, th2) if False else None
    tunnel(t, [(22, 115), (26, 115)], CY, th2)
    door_to(t, R['crypt_hall'], 26, 115, th2)
    ax, az, ar = 52, 80, 17
    boss_arena(t, ax, CY - 2, az, ar, 13, th2, 6, 'north')
    gate(t, ax, az, CY - 2, ar, 'south', th2)
    tunnel(t, [(ax, az + ar - 1), (ax, 98)], CY - 2, th2)
    stair_tunnel(t, ax, 98, 'south', CY - 2, CY - 2, 1, th2) if False else None
    for xx in (51, 52, 53):
        t.put(xx, CY - 1, 98, 'air'); t.put(xx, CY - 2, 98, th2['trim'])
        t.put(xx, CY, 98, 'air')
    door_to(t, R['crypt_hall'], 52, 98, th2, y=CY - 1)
    gate(t, ax, az, CY - 2, ar, 'north', th2)
    tunnel(t, [(ax, az - ar + 1), (ax, 58)], CY - 2, th2)
    door_to(t, R['vault'], 52, 58, th2, y=CY - 1)
    link(t, R['vault'], R['reliquary'], th2)
    # vault stair back up into the apse sacristy
    stair_tunnel(t, 44, 40, 'north', CY, G, 18, th2, 3, 5) if False else None
    exit_shaft(t, 80, 48, CY, G, th2, 'south')
    door_to(t, R['reliquary'], 80, 60, th2) if False else None
    for xx in (79, 80, 81):
        for yy in range(G + 1, G + 4):
            t.put(xx, yy, 52, 'air')
    finish(t, R, th2)
    deco_vault(t, R['vault'], th2, 3, 5)
    overgrow(t, (0, G, 0, t.sx - 1, G + 40, t.sz - 1), .05, 'vine', 4)
    shell(t, mix(('stone', 4), ('tuff', 1), ('andesite', 1)), G)
    t.views = [('a_arena', (30, 58, 76, 104), CY + 7, 0), ('b_nave', (24, 60, 82, 126), y + 14, 0)]
    return t


reg(black_cathedral, 'overworld', ['minecraft:plains', 'minecraft:meadow', 'minecraft:forest', 'minecraft:dark_forest', 'minecraft:taiga',
                                   'minecraft:sunflower_plains', 'minecraft:birch_forest'], faction='vampire', cuts=(10, 26, 40, 60))

# ---------------------------------------------------------------- buildings
def building(t, x1, z1, x2, z2, y0, floors, fh, th, kinds, roof='gable', axis=None, glass=None, split=False, stair_side='w', roofmat=None,
             wallmix=None, win_every=4, stair_z=2):
    """Multi-storey block: textured walls, a floor slab per storey, windows, a straight stair per storey,
    pilasters and cornices, and a roof. kinds[i] furnishes storey i (room decorators). Returns rooms.
    `stair_z` is how far from the north wall the first step of every flight stands: a building with round corner towers (the keep, the spire) needs it past the
    tower, or the tower's ring wall and room cut the first steps away and the flight starts two blocks above the floor."""
    wall = th['wall']
    sb = stair_base(th['trim']) or 'stone_brick'
    H = floors * fh
    axis = axis or ('x' if x2 - x1 >= z2 - z1 else 'z')
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2)
            for y in range(y0, y0 + H + 1):
                if y == y0 or (y - y0) % fh == 0:
                    t.put(x, y, z, pick(t, wall) if edge else pick(t, th['floor']))
                else:
                    t.put(x, y, z, pick(t, wall) if edge else 'air')
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        for y in range(y0, y0 + H + 1):
            t.put(x, y, z, th['pillar'] if 'log' not in th['pillar'] else th['trim'])
    rooms = []
    for i in range(floors):
        fy = y0 + i * fh
        # windows
        g = glass or th['glass']
        for u in range(x1 + 3, x2 - 2, win_every):
            for zz, o in ((z1, -1), (z2, 1)):
                t.lancet('x', zz, u, fy + 2, fh - 3, g, 1, th['trim'], o)
        for u in range(z1 + 3, z2 - 2, win_every):
            for xx, o in ((x1, -1), (x2, 1)):
                t.lancet('z', xx, u, fy + 2, fh - 3, g, 1, th['trim'], o)
        ring_trim(t, x1, z1, x2, z2, fy, sb, 'top' if i else 'bottom')
        # stair to the next storey along an inner wall, alternating sides
        r = Room(x1, fy, z1, x2, fy + fh, z2, kinds[i] if i < len(kinds) else 'hall')
        if i < floors - 1:
            west = (i % 2 == 0) == (stair_side == 'w')
            sx = x1 + 1 if west else x2 - 2
            zs = z1 + stair_z
            for k in range(fh):
                for w_ in (0, 1):
                    t.put(sx + w_, fy + 1 + k, zs + k, stairs(sb, 'south'))
                    t.put(sx + w_, fy + k, zs + k, th['trim']) if k else None
                    for hh in range(1, 4):
                        if fy + 1 + k + hh < fy + fh + 4:
                            t.put(sx + w_, fy + 1 + k + hh, zs + k, 'air')
                    r.doors.append((sx + w_, zs + k))
            for k in range(-1, fh + 1):
                for w_ in (0, 1):
                    r.doors.append((sx + w_, zs + k))
        if split:
            if axis == 'x':
                mx = (x1 + x2) // 2
                for z in range(z1 + 1, z2):
                    for y in range(fy + 1, fy + fh):
                        t.put(mx, y, z, pick(t, wall))
                cz = (z1 + z2) // 2
                for z in range(cz - 1, cz + 2):
                    for y in range(fy + 1, fy + 4):
                        t.put(mx, y, z, 'air')
                ra = Room(x1, fy, z1, mx, fy + fh, z2, r.kind)
                rb = Room(mx, fy, z1, x2, fy + fh, z2, kinds[i + floors] if i + floors < len(kinds) else r.kind)
                ra.doors = [d for d in r.doors if d[0] < mx] + [(mx, cz)]
                rb.doors = [d for d in r.doors if d[0] > mx] + [(mx, cz)]
                rooms += [ra, rb]
            else:
                mz = (z1 + z2) // 2
                for x in range(x1 + 1, x2):
                    for y in range(fy + 1, fy + fh):
                        t.put(x, y, mz, pick(t, wall))
                cx = (x1 + x2) // 2
                for x in range(cx - 1, cx + 2):
                    for y in range(fy + 1, fy + 4):
                        t.put(x, y, mz, 'air')
                ra = Room(x1, fy, z1, x2, fy + fh, mz, r.kind)
                rb = Room(x1, fy, mz, x2, fy + fh, z2, kinds[i + floors] if i + floors < len(kinds) else r.kind)
                ra.doors = [d for d in r.doors if d[1] < mz] + [(cx, mz)]
                rb.doors = [d for d in r.doors if d[1] > mz] + [(cx, mz)]
                rooms += [ra, rb]
        else:
            rooms.append(r)
    if wallmix:
        retex(t, (x1, y0, z1, x2, y0 + H, z2), wallmix[0][0], wallmix)
    ring_trim(t, x1, z1, x2, z2, y0 + H, sb, 'top')
    rm = roofmat or th['roof']
    core = th['roof_core']
    if roof == 'gable':
        t.gable(x1, z1, x2, z2, y0 + H + 1, axis, rm, core, 1, 1, pick(t, wall), g, None, finial=['iron_bars', 'lightning_rod'])
    elif roof == 'hip':
        t.hip(x1, z1, x2, z2, y0 + H + 1, rm, core, 1, 1)
    elif roof == 'flat':
        t.fill(x1, y0 + H, z1, x2, y0 + H, z2, th['trim'])
        S.crenel(t, x1, z1, x2, z2, y0 + H + 1, pick(t, wall))
    return rooms


def furnish(t, rooms, th):
    for r in rooms:
        furnish_room(t, r, th)


def entrance(t, x, y, z, face, th, w=3, h=5):
    """Cut a front door into an outer wall at (x, y, z) (y = walk level) with a pointed head and steps out."""
    dx, dz = DIRS[face]
    along = 'x' if face in ('north', 'south') else 'z'
    open_wall(t, x, y, z, along, w, h)
    sb = stair_base(th['trim']) or 'stone_brick'
    for o in (-(w // 2) - 1, w // 2 + 1):
        X, Z = (x + o, z) if along == 'x' else (x, z + o)
        for yy in range(y, y + h + 1):
            t.put(X, yy, Z, th['trim'])
    for o in range(-(w // 2), w // 2 + 1):
        X, Z = (x + o, z) if along == 'x' else (x, z + o)
        t.put(X, y + h, Z, th['trim'])
        t.put(X + dx, y - 1, Z + dz, stairs(sb, OPP[face]))


def wall_walk(t, x1, z1, x2, z2, y, th):
    S.corbel_ring(t, x1, z1, x2, z2, y, stair_base(th['trim']) or 'stone_brick')


def witchfinder_spire():
    """The witch-hunters' spire: a walled compound with gallows and pyres around a 70-block tower whose
    storeys hold barracks, archives, a laboratory, cells and an interrogation floor. Grandmaster Aldric
    waits on the open crown of the tower, among braziers and merlons."""
    th = TH['hunter']
    G = 6
    t = DT('witchfinder_spire', 96, 100, 96, G, 7101, th)
    ground(t, 48, 48, 46, 46, G, mix=mix(('grass_block', 6), ('coarse_dirt', 3), ('gravel', 1), ('podzol', 1)), depth=7, round_=False, jag=5)
    cx, cz = 48, 48
    x1, z1, x2, z2 = 37, 37, 59, 59
    kinds = ['barracks|kitchen', 'library|lab', 'lab|ritual', 'prison|torture', 'torture|puzzle', 'chapel|ritual', 'guard#6']
    rooms = building(t, x1, z1, x2, z2, G, 7, 9, th, kinds, roof=None, glass=C('dawn_stained_glass_pane'), stair_z=5)
    for k in range(1, 8):
        S.band(t, x1, z1, x2, z2, G + k * 9, C('dawn_bricks'))
    top = G + 63
    # corner turrets rising beside the crown
    for tx, tz in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        round_tower(t, tx, tz, G + 1, top + 8, 3.6, 'stone_bricks', 'stone_brick_wall', 'spruce_planks', 9, 'lightning_rod', 'polished_andesite', 'iron_bars')
    for f, (dx, dz) in DIRS.items():
        for u in (-6, 0, 6):
            bx, bz = cx + dx * 11 + (u if dz else 0), cz + dz * 11 + (u if dx else 0)
            buttress(t, bx, bz, f, G + 1, 40, 'stone_bricks', 'stone_brick', 4)
    S.corbel_ring(t, x1, z1, x2, z2, top - 1, 'stone_brick', 'polished_andesite')
    # crown arena: an open platform with a parapet
    t.fill(x1 - 1, top, z1 - 1, x2 + 1, top, z2 + 1, 'polished_andesite')
    boss_arena(t, cx, top, cz, 10, 10, th, 3, 'south', shape='square', sky=True)
    # the last stair (storey 6 to the crown) and the door down
    for k in range(9):
        for w_ in (0, 1):
            t.put(x2 - 2 + w_, top - 8 + k, z1 + 5 + k, stairs('stone_brick', 'south'))
            for hh in range(1, 4):
                t.put(x2 - 2 + w_, top - 8 + k + hh, z1 + 5 + k, 'air')
    entrance(t, cx, G + 1, z2, 'south', th, 3, 5)
    furnish(t, rooms, th)
    # compound: palisade wall, gate, gallows row, pyres, a stable and a forge shed
    for x in range(6, 91):
        for z in range(6, 91):
            if x in (6, 90) or z in (6, 90):
                if abs(x - cx) <= 2 and z == 90:
                    continue
                for yy in range(G + 1, G + 6):
                    t.put(x, yy, z, 'spruce_log' if (x + z) % 7 else 'stripped_spruce_log')
                t.put(x, G + 6, z, 'spruce_fence')
    for gx in (cx - 5, cx + 5):        # the gate towers stand clear of the five-wide gap in the palisade (at cx +- 3 they closed it to one block)
        round_tower(t, gx, 90, G + 1, G + 11, 2.2, 'cobblestone', 'cobblestone_wall', 'spruce_planks', 5, 'lightning_rod')
    S.path(t, [(cx, 90), (cx, 60)], G, 1, [('gravel', 3), ('cobblestone', 2), ('coarse_dirt', 1)])
    rows = building(t, 12, 66, 30, 84, G, 2, 6, th, ['barracks|kitchen', 'forge|lab'], roof='gable')
    entrance(t, 21, G + 1, 66, 'north', th, 3, 4)
    rows2 = building(t, 66, 66, 84, 84, G, 2, 6, th, ['lab|library', 'library|ritual'], roof='gable')
    entrance(t, 75, G + 1, 66, 'north', th, 3, 4)
    furnish(t, rows + rows2, th)
    for gx in range(16, 32, 5):
        t.fill(gx, G + 1, 20, gx, G + 6, 20, 'dark_oak_log')
        t.put(gx, G + 7, 20, 'dark_oak_log')
        t.put(gx + 1, G + 7, 20, 'dark_oak_log|axis=x')
        t.put(gx + 1, G + 6, 20, 'iron_chain')
        t.put(gx + 1, G + 5, 20, st(C('gibbet_cage'), facing='south'))
        t.put(gx + 1, G + 1, 20, C('spilled_blood'))
    for px, pz in ((70, 20), (78, 26)):
        t.put(px, G + 1, pz, st(C('pyre'), half='lower', lit=True, facing='north'))
        t.put(px, G + 2, pz, st(C('pyre'), half='upper', lit=True, facing='north'))
    for x, z in ((14, 40), (80, 44), (40, 80), (60, 14)):
        t.spawn(x, G + 1, z, count=2)
    for x, z in ((12, 12), (84, 12)):
        t.loot(x, G + 1, z, 1, 'south')
    t.views = [('a_crown', (30, 30, 66, 66), 99, 0, top - 6), ('b_storeys', (34, 34, 62, 62), G + 31, 1)]
    return t


reg(witchfinder_spire, 'overworld', ['minecraft:plains', 'minecraft:meadow', 'minecraft:savanna', 'minecraft:sunflower_plains', 'minecraft:windswept_hills'],
    faction='hunter', cuts=(10, 30, 50, 75))


def plague_asylum():
    """A Victorian plague asylum: an H of brick wards round a clock tower, iron-barred windows, wards of
    cells, a surgery, a chapel, and below the morgue the Gorged One's drowned operating theatre."""
    th = TH['asylum']
    G = 22
    t = DT('plague_asylum', 120, 90, 96, G, 7202, th)
    ground(t, 60, 48, 58, 46, G, mix=mix(('grass_block', 6), ('coarse_dirt', 2), ('podzol', 2), ('gravel', 1)), depth=8, round_=False, jag=5)
    wm = [('bricks', 6), ('mud_bricks', 2), ('packed_mud', 1)]
    # wings: west and east (long along z), centre block along x
    W1 = building(t, 10, 14, 34, 82, G, 3, 7, th, ['prison', 'prison|torture', 'barracks|kitchen', 'torture|lab', 'lab|ritual', 'prison|puzzle'], 'gable', 'z',
                  'iron_bars', True, wallmix=wm)
    W2 = building(t, 86, 14, 110, 82, G, 3, 7, th, ['prison|collapsed', 'lab', 'library|lab', 'torture', 'prison|kitchen', 'barracks|collapsed'], 'gable', 'z',
                  'iron_bars', True, wallmix=wm)
    Cn = building(t, 34, 36, 86, 60, G, 3, 7, th, ['guard#6', 'chapel', 'library|ritual', 'barracks|kitchen', 'lab|treasury', 'torture|ritual'], 'gable', 'x',
                  'glass_pane', True, wallmix=wm)
    # open the wings into the centre block on every floor
    for fy in (G, G + 7, G + 14):
        for z in range(46, 51):
            for yy in range(fy + 1, fy + 4):
                t.put(34, yy, z, 'air'); t.put(86, yy, z, 'air')
    # clock tower over the entrance
    tx1, tz1, tx2, tz2 = 52, 56, 68, 68
    t.walls(tx1, G, tz1, tx2, G + 40, tz2, 'bricks')
    retex(t, (tx1, G, tz1, tx2, G + 40, tz2), 'bricks', wm)
    for yy in range(G + 22, G + 41, 6):
        t.air(tx1 + 1, yy - 5, tz1 + 1, tx2 - 1, yy, tz2 - 1)
    for x, z in ((tx1, tz1), (tx2, tz1), (tx1, tz2), (tx2, tz2)):
        t.fill(x, G, z, x, G + 42, z, 'polished_diorite')
    t.rose('x', tz2, 60, G + 33, 4.5, 'polished_diorite', 'white_stained_glass', 'gold_block', 12)
    t.rose('z', tx1, 62, G + 33, 4.5, 'polished_diorite', 'white_stained_glass', 'gold_block', 12)
    t.rose('z', tx2, 62, G + 33, 4.5, 'polished_diorite', 'white_stained_glass', 'gold_block', 12)
    ring_trim(t, tx1, tz1, tx2, tz2, G + 40, 'polished_diorite', 'top')
    t.hip(tx1, tz1, tx2, tz2, G + 41, 'deepslate_tile', 'deepslate_tiles', 2, 1)
    t.put(60, G + 59, 62, 'lightning_rod')
    entrance(t, 60, G + 1, tz2, 'south', th, 3, 5)
    for x in range(57, 64):
        for z in range(tz2 + 1, tz2 + 8):
            t.put(x, G, z, 'polished_diorite')
    for x in range(tx1 + 1, tx2):
        for z in range(tz1 + 1, tz2):
            t.put(x, G, z, 'white_terracotta' if (x + z) % 2 else 'black_terracotta')
    # chimneys on the wings
    for x, z in ((14, 20), (30, 76), (90, 20), (106, 76)):
        S.chimney(t, x, z, G + 21, G + 34, 'bricks', 'smooth_stone_slab')
    # surrounding iron railings and a cemetery of patients
    graveyard(t, 38, 64, 50, 90, G, 10)
    graveyard(t, 70, 64, 84, 90, G, 10)
    for i in range(3):
        tree2(t, 40 + i * 20, G + 1, 6, 7, 'dark_oak_log', 'dark_oak', 2.2, dead=True)
    for x in (12, 108):
        entrance(t, x if False else 22 if x == 12 else 98, G + 1, 82, 'south', th, 3, 4)
    furnish(t, W1 + W2 + Cn, th)
    # morgue below and the operating theatre
    th2 = dict(TH['catacomb'], wall=mix(('stone_bricks', 3), ('cracked_stone_bricks', 2), ('mossy_stone_bricks', 1)), floor=mix(('white_terracotta', 2), ('light_gray_terracotta', 2), ('stone_bricks', 1)),
               trim='polished_diorite', pillar='smooth_stone', runner='black_terracotta', runner_edge='polished_diorite',
               mobs=['plague_zombie', 'bloated_corpse', 'ghoul'])
    MY = G - 16
    R = dungeon(t, th2, {'morgue': (40, MY, 12, 80, MY + 8, 30, 'crypt|lab'), 'cold': (12, MY, 12, 34, MY + 8, 40, 'flooded'),
                         'vault': (88, MY, 14, 110, MY + 8, 36, 'vault')}, [('morgue', 'cold')], deco=False)
    stair_tunnel(t, 60, 36, 'north', G, MY, 6, th2) if False else None
    stair_tunnel(t, 45, 50, 'north', G, MY, 20, th2)
    door_to(t, R['morgue'], 45, 30, th2)
    for yy in range(G + 1, G + 4):
        for xx in (44, 45, 46):
            t.put(xx, yy, 50, 'air')
    ax, az = 60, 58
    boss_arena(t, ax, MY - 2, az, 15, 12, th2, 4, 'east', shape='round')
    gate(t, ax, az, MY - 2, 15, 'north', th2)
    tunnel(t, [(ax, az - 14), (ax, 30)], MY - 2, th2)
    door_to(t, R['morgue'], ax, 30, th2, y=MY - 1)
    gate(t, ax, az, MY - 2, 15, 'east', th2)
    tunnel(t, [(ax + 14, az), (99, az), (99, 36)], MY - 2, th2)
    door_to(t, R['vault'], 99, 36, th2, y=MY - 1)
    exit_shaft(t, 104, 44 + 0, MY, G, th2, 'north') if False else None
    stair_tunnel(t, 110, 25, 'east', MY, G, 0, th2) if False else None
    finish(t, R, th2)
    deco_vault(t, R['vault'], th2, 3, 4)
    exit_shaft(t, 114, 25, MY, G, th2, 'west')
    door_to(t, R['vault'], 110, 25, th2)
    exit_hut(t, 114, 25, G, th2)
    shell(t, mix(('stone', 4), ('andesite', 1)), G)
    t.views = [('theatre', (40, 38, 82, 80), MY + 8, 0), ('wards', (8, 10, 60, 86), G + 5, 0)]
    return t


reg(plague_asylum, 'overworld', ['minecraft:plains', 'minecraft:forest', 'minecraft:swamp', 'minecraft:dark_forest', 'minecraft:old_growth_spruce_taiga',
                                 'minecraft:taiga'], faction='hunter', cuts=(8, 24, 32, 44))

# ---------------------------------------------------------------- caves
def blob(t, cx, cy, cz, rx, ry, rz, th, seed=0, floor_frac=.45, ore=None):
    """Carve a noisy ellipsoid cavern; its lower part becomes a level floor of the theme's ground."""
    fy = int(cy - ry * floor_frac)
    for x in range(int(cx - rx - 2), int(cx + rx + 3)):
        for z in range(int(cz - rz - 2), int(cz + rz + 3)):
            for y in range(int(cy - ry - 2), int(cy + ry + 3)):
                n_ = S._R.random() * .0 + math.sin(x * .45 + seed) * .08 + math.cos(z * .38 + y * .3 + seed) * .08
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2
                if d <= 1 + n_:
                    if y < fy:
                        continue
                    t.put(x, y, z, pick(t, th['floor']) if y == fy else 'air')
                elif d <= 1.35 + n_ and (x, y, z) not in t.b:
                    t.put(x, y, z, (ore if ore and t.r.random() < .06 else pick(t, th['wall'])))
    return fy


def burrow(t, a, b, r, th):
    """Round tunnel between two points (x, y, z) of floors; r is the radius."""
    (ax, ay, az), (bx, by, bz) = a, b
    L = max(abs(bx - ax), abs(bz - az), abs(by - ay), 1)
    for i in range(L + 1):
        f = i / L
        x, y, z = ax + (bx - ax) * f, ay + (by - ay) * f, az + (bz - az) * f
        for dx in range(-r - 1, r + 2):
            for dz in range(-r - 1, r + 2):
                for dy in range(-1, r * 2 + 2):
                    X, Y, Z = round(x + dx), round(y + dy), round(z + dz)
                    d = math.hypot(dx, dz)
                    if dy == -1 and d <= r:
                        if t.at(X, Y, Z) in (None,) or t.at(X, Y, Z) not in ('air',):
                            t.put(X, Y, Z, pick(t, th['floor']))
                    elif dy >= 0 and d <= r and dy <= r * 2 - abs(dx) // 2:
                        t.put(X, Y, Z, 'air')
                    elif (X, Y, Z) not in t.b:
                        t.put(X, Y, Z, pick(t, th['wall']))


def stalag(t, x1, z1, x2, z2, y0, y1, n_, up='pointed_dripstone'):
    for i in range(n_):
        x, z = t.r.randint(x1, x2), t.r.randint(z1, z2)
        for y in range(y1, y0, -1):
            if t.at(x, y, z) == 'air' and full_cube(t.at(x, y + 1, z) or 'air'):
                ln = t.r.randint(1, 3)
                for k in range(ln):
                    if t.at(x, y - k, z) != 'air':
                        break
                    th_ = 'tip' if k == ln - 1 else 'frustum' if k else 'base'
                    t.put(x, y - k, z, f'{up}|vertical_direction=down,thickness={th_}')
                break


def scatter_floor(t, box, y, items, n_):
    x1, z1, x2, z2 = box
    for i in range(n_ * 4):
        x, z = t.r.randint(x1, x2), t.r.randint(z1, z2)
        for yy in range(y + 6, y - 6, -1):
            if floor_ok(t, x, yy, z):
                t.put(x, yy, z, t.r.choice(items))
                n_ -= 1
                break
        if n_ <= 0:
            break


# ================================================================ more overworld
def grade_road(t, pts, h0, h1, mix_, wall='polished_blackstone_brick_wall', stair='polished_blackstone_brick', head=4, half=1):
    """A road a person can climb on foot: three blocks wide along the polyline `pts` (from the gate at the top, down to the ground), its surface falling from layer `h0` to
    layer `h1` by one block at a time, never faster. Where the crag is higher the road is cut through it, where it is lower the road stands on a causeway of rock with a low wall
    on the open side, and every rise is a stair laid on the lower tread (half a block, then half a block more) so nobody has to jump. (The first road of the crimson castle was
    painted on the crag, whose flank falls two blocks per block, so the gate could not be reached from the ground.) `half` is the half width of the brush: 1 is three blocks wide,
    2 five (the gallows fort gate)."""
    samples = []
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        L = max(abs(bx - ax), abs(bz - az))
        for i in range(L):
            c = (round(ax + (bx - ax) * i / L), round(az + (bz - az) * i / L))
            if not samples or samples[-1] != c:
                samples.append(c)
    samples.append(pts[-1])
    n_ = len(samples)
    cell = {}
    for s, (sx, sz) in enumerate(samples):
        for dx in range(-half, half + 1):
            for dz in range(-half, half + 1):
                k = (sx + dx, sz + dz)
                d2 = dx * dx + dz * dz
                if k not in cell or d2 < cell[k][0]:
                    cell[k] = (d2, s)
    hs = {k: h0 - int((h0 - h1 + .999) * s / max(n_ - 1, 1)) for k, (d2, s) in cell.items()}
    sb = {k: s for k, (d2, s) in cell.items()}
    rr = random.Random(h0 * 31 + h1)

    def solid(x, y, z):
        v = t.at(x, y, z)
        return v not in (None, 'air') and 'vine' not in v and 'water' not in v

    def support(x, z, top):
        y = top
        while y >= 1 and not solid(x, y, z):
            t.put(x, y, z, rr.choice(['cobblestone', 'cobblestone', 'stone', 'mossy_cobblestone']))
            y -= 1
    for (x, z), h in hs.items():
        t.put(x, h, z, rr.choice(mix_))
        support(x, z, h - 1)
        for yy in range(h + 1, h + head + 1):
            t.put(x, yy, z, 'air')
    for (x, z), h in hs.items():                     # the open side of a causeway: a low wall on a footing
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if (nx, nz) in hs or solid(nx, h, nz):
                continue
            support(nx, nz, h)
            if t.at(nx, h + 1, nz) in (None, 'air'):
                t.put(nx, h + 1, nz, wall)
    for (x, z), h in hs.items():                     # the treads: a stair on the lower step, facing up the road
        best = None
        for f, (dx, dz) in DIRS.items():
            k = (x + dx, z + dz)
            if hs.get(k) == h + 1 and (best is None or sb[k] < best[0]):
                best = (sb[k], f)
        if best:
            t.put(x, h + 1, z, stairs(stair, best[1]))
    return hs


def crimson_castle():
    """A ruined vampire castle on a crag: a winding road climbs to the barbican; inside the curtain
    walls stand round towers with red-capped spires, a chapel, barracks and the great keep whose
    throne hall is Countess Maren's arena. Under the crag: prisons and a blood cistern."""
    th = TH['vampire']
    G = 30
    t = DT('crimson_castle', 128, 120, 128, 4, 8101, th)
    # the crag: a stepped rock mesa rising to G
    rock = mix(('stone', 4), ('andesite', 2), ('tuff', 1), ('cobblestone', 1), ('deepslate', 1))
    for x in range(0, 128):
        for z in range(0, 128):
            d = max(abs(x - 64) / 58, abs(z - 64) / 58) * .6 + math.hypot(x - 64, z - 64) / 82 * .4
            n_ = math.sin(x * .19) * .05 + math.cos(z * .23 + x * .07) * .05
            top = int(G - max(0, (d + n_ - .72)) * 120)
            if top < 4:
                continue
            for y in range(max(0, top - 30), top + 1):
                t.put(x, y, z, pick(t, rock) if y < top else ('grass_block' if t.r.random() < .75 else t.r.choice(['coarse_dirt', 'podzol', 'moss_block'])))
            for y in range(top + 1, top + 6):
                if (x, y, z) not in t.b:
                    t.b[(x, y, z)] = 'air'
    # curtain wall with corner towers
    S.curtain(t, 22, 22, 106, 106, G + 1, 14, C('gloom_bricks'), 'polished_blackstone_brick_wall', 5.5, 26, 'polished_blackstone_bricks',
              'deepslate_tiles', 14, 'lightning_rod', ('s',), 3, 'polished_blackstone', [(C('gloom_bricks'), 5), ('polished_blackstone_bricks', 3),
                                                                                           ('cracked_polished_blackstone_bricks', 2)])
    for x in range(23, 106):
        for z in range(23, 106):
            if t.at(x, G, z) in (None, 'air') or (23 < x < 105 and 23 < z < 105):
                t.put(x, G, z, t.r.choice(['polished_blackstone_bricks', 'cobblestone', 'gravel', 'coarse_dirt', 'polished_blackstone']))
    # barbican and road
    for gx in (57, 71):
        round_tower(t, gx, 108, G + 1, G + 22, 4.2, C('gloom_bricks'), 'polished_blackstone_brick_wall', 'deepslate_tiles', 10, 'lightning_rod',
                    'polished_blackstone', 'iron_bars')
    for x in range(61, 68):
        for yy in range(G + 9, G + 12):
            t.put(x, yy, 106, C('gloom_bricks'))
        t.put(x, G + 8, 106, 'iron_bars')
    road = [(64, 106), (64, 116), (30, 122), (10, 110), (6, 80)]
    for (ax, az), (bx, bz) in zip(road, road[1:]):
        L = max(abs(bx - ax), abs(bz - az))
        for i in range(L + 1):
            x, z = round(ax + (bx - ax) * i / L), round(az + (bz - az) * i / L)
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for yy in range(G - 8, G + 1):
                        if t.at(x + dx, yy, z + dz) in (None, 'air') and yy < G - 2:
                            continue
                    top = None
                    for yy in range(G + 2, 0, -1):
                        if t.at(x + dx, yy, z + dz) not in (None, 'air'):
                            top = yy
                            break
                    if top is not None:
                        t.put(x + dx, top, z + dz, t.r.choice(['cobblestone', 'polished_blackstone_bricks', 'gravel']))
        for i in range(0, L, 8):
            x, z = round(ax + (bx - ax) * i / L), round(az + (bz - az) * i / L)
    # keep
    KX1, KZ1, KX2, KZ2 = 44, 32, 84, 66
    rooms = building(t, KX1, KZ1, KX2, KZ2, G, 4, 9, th, ['hall', 'library|lab', 'barracks|kitchen', 'chapel|ritual', 'torture|prison', 'library|treasury', 'barracks|collapsed', 'treasury|vault'],
                     'gable', 'x', C('vesper_stained_glass_pane'), True,
                     wallmix=[(C('gloom_bricks'), 5), ('polished_blackstone_bricks', 3), ('cracked_polished_blackstone_bricks', 2)])
    for tx, tz in ((KX1, KZ1), (KX2, KZ1), (KX1, KZ2), (KX2, KZ2)):
        round_tower(t, tx, tz, G + 1, G + 46, 4.5, C('gloom_bricks'), 'polished_blackstone_brick_wall', 'deepslate_tiles', 16, 'lightning_rod',
                    'polished_blackstone', C('vesper_stained_glass_pane'))
    # great hall: the ground storey becomes Maren's arena (both halves joined)
    for z in range(KZ1 + 1, KZ2):
        for yy in range(G + 1, G + 9):
            t.put(64, yy, z, 'air')
    keep = rooms[0], rooms[1]
    boss_arena(t, 64, G, 49, 13, 9, th, 1, 'south', shape='square', gallery=False)
    entrance(t, 64, G + 1, KZ2, 'south', th, 5, 7)
    t.put(64, G + 1, KZ2 + 3, th['fire'])
    # the keep's rooms are made by tools/castle_maren.py (dungeon_dress.ZONES), after the shell is finished
    # chapel and barracks in the bailey
    ch = building(t, 28, 74, 50, 100, G, 1, 12, th, ['chapel|ritual'], 'gable', 'z', C('vesper_stained_glass_pane'))
    entrance(t, 39, G + 1, 74, 'north', th, 3, 6)
    br = building(t, 80, 74, 100, 100, G, 2, 7, th, ['barracks|kitchen', 'library|lab'], 'gable', 'z')
    entrance(t, 90, G + 1, 74, 'north', th, 3, 4)
    # courtyard: fountain of blood, dead trees, braziers
    t.disk(64, G, 86, 4, 'polished_blackstone_bricks')
    t.disk(64, G, 86, 3, C('blood_pool'))
    t.disk(64, G - 1, 86, 3, 'polished_blackstone')
    t.put(64, G + 1, 86, 'polished_blackstone_brick_wall'); t.put(64, G + 2, 86, st(C('bat_gargoyle'), facing='south'))
    for x, z in ((54, 80), (74, 80), (74, 94)):
        t.put(x, G + 1, z, th['fire'])
    for x, z in ((32, 30), (96, 30), (60, 100)):
        tree2(t, x, G + 1, z, 9, 'dark_oak_log', 'dark_oak', 2.5, dead=True)
    # dungeon inside the crag
    th2 = dict(TH['catacomb'], mobs=['feral_vampire', 'vampire_bat', 'ghoul', 'minecraft:skeleton'])
    DY = G - 18
    R = dungeon(t, th2, {'cells': (30, DY, 30, 62, DY + 8, 56, 'prison|torture'), 'cistern': (70, DY, 30, 100, DY + 10, 56, 'flooded'),
                         'crypt': (40, DY, 66, 90, DY + 8, 90, 'crypt|ossuary|puzzle'), 'vault': (96, DY, 66, 112, DY + 8, 90, 'vault')},
                [('cells', 'cistern'), ('cells', 'crypt', 3), ('crypt', 'vault')], deco=False)
    exit_shaft(t, 56, 99, DY, G, th2, 'north')
    tunnel(t, [(56, 95), (56, 90)], DY, th2)
    door_to(t, R['crypt'], 56, 90, th2)
    exit_hut(t, 56, 99, G, th)
    finish(t, R, th2)
    deco_vault(t, R['vault'], th2, 3, 4)
    shell(t, rock, G - 2, 1)
    overgrow(t, (0, G, 0, 127, G + 30, 127), .04, 'vine', 3)
    # the road painted above is only paint on the crag (its flank falls two blocks a block: nobody climbs it). The graded road is laid last, with a random stream of its own,
    # so that no later draw of the castle's stream moves (the textures of the crypt, the vines and the walls stay as they were)
    grade_road(t, [(64, 106), (64, 116), (30, 122), (10, 110), (4, 84), (0, 78)], G, 4, ['cobblestone', 'polished_blackstone_bricks', 'gravel'])
    t.views = [('throne', (40, 28, 88, 70), G + 8, 0), ('bailey', (20, 60, 108, 112), G + 14, 0)]
    return t


reg(crimson_castle, 'overworld', ['minecraft:windswept_hills', 'minecraft:windswept_forest', 'minecraft:windswept_gravelly_hills', 'minecraft:dark_forest',
                                  'minecraft:old_growth_spruce_taiga', 'minecraft:grove'], faction='vampire', terrain='beard_thin', cuts=(16, 34, 50))

def drowned_abbey():
    """A Benedictine abbey half swallowed by the marsh: a roofless church with a broken tower, a
    flooded cloister garth with arcades, the chapter house, dormitory and a sunken crypt of coffins."""
    th = TH['abbey']
    G = 14
    t = DT('drowned_abbey', 112, 70, 112, G, 8301, th)
    marsh = mix(('grass_block', 4), ('mud', 3), ('moss_block', 2), ('coarse_dirt', 1))
    ground(t, 56, 56, 54, 54, G, mix=marsh, depth=6, jag=8)
    for x in range(2, 110):
        for z in range(2, 110):
            if t.at(x, G, z) == 'mud' and t.r.random() < .5:
                t.put(x, G, z, 'water')
                t.put(x, G - 1, z, 'mud')
    wm = [('mossy_stone_bricks', 4), ('stone_bricks', 3), ('cracked_stone_bricks', 2), ('mossy_cobblestone', 1)]
    # church (along x) with a crossing tower
    S.gothic_hall(t, 18, 20, 74, 38, G + 1, 18, 'mossy_stone_bricks', 'stone_bricks', C('grave_stained_glass_pane'), 'mossy_cobblestone',
                  'mossy_cobblestone', 'x', 1, 'mossy_stone_bricks', 'stone_bricks', ('stone_brick_wall', 'lightning_rod'), wm, None)
    S.ruin(t, 18, G + 12, 20, 50, G + 34, 38, .6)
    round_tower(t, 78, 29, G + 1, G + 40, 6.5, 'mossy_stone_bricks', 'mossy_stone_brick_wall', None, 0, None, 'stone_bricks', 'iron_bars')
    S.ruin(t, 70, G + 30, 20, 86, G + 44, 38, .45)
    entrance(t, 18, G + 1, 29, 'west', th, 3, 6)
    # cloister: arcaded walks round a flooded garth
    CX1, CZ1, CX2, CZ2 = 22, 44, 62, 84
    for x in range(CX1, CX2 + 1):
        for z in range(CZ1, CZ2 + 1):
            t.put(x, G, z, pick(t, th['floor']))
            edge = min(x - CX1, CX2 - x, z - CZ1, CZ2 - z)
            if edge == 0:
                for yy in range(G + 1, G + 7):
                    t.put(x, yy, z, pick(t, th['wall']))
            elif edge <= 4:
                for yy in range(G + 1, G + 7):
                    t.put(x, yy, z, 'air')
                t.put(x, G + 7, z, 'mossy_cobblestone_slab|type=bottom')
            elif edge == 5:
                u = (x + z) % 4
                for yy in range(G + 1, G + 7):
                    t.put(x, yy, z, 'mossy_stone_bricks' if u == 0 or yy == G + 6 else 'air')
                t.put(x, G + 7, z, 'mossy_cobblestone_slab|type=bottom')
            else:
                t.put(x, G, z, 'water')
                t.put(x, G - 1, z, 'mud')
    t.disk(42, G, 64, 3, 'stone_bricks')
    t.put(42, G + 1, 64, 'stone_brick_wall'); t.put(42, G + 2, 64, C('holy_water_font') + '|facing=south')
    for i in range(6):
        tree2(t, 30 + i * 4, G + 1, 56 + (i % 2) * 14, 6, 'mangrove_log', 'mangrove', 2.0, dead=i % 2 == 0)
    rooms = building(t, 66, 44, 92, 84, G, 2, 7, th, ['chapel', 'barracks|kitchen', 'library|lab', 'barracks|ritual'], 'gable', 'z', C('grave_stained_glass_pane'), True,
                     wallmix=wm)
    entrance(t, 66, G + 1, 64, 'west', th, 3, 4)
    furnish(t, rooms, th)
    S.ruin(t, 66, G + 10, 44, 92, G + 26, 84, .4)
    # crypt beneath the church, flooded
    th2 = dict(th, floor=mix(('mossy_stone_bricks', 2), ('mud_bricks', 1), ('stone_bricks', 2)))
    DY = G - 12
    R = dungeon(t, th2, {'nave_crypt': (20, DY, 18, 72, DY + 8, 40, 'crypt|ossuary'), 'cistern': (24, DY, 50, 56, DY + 8, 78, 'flooded'),
                         'reliquary': (66, DY, 50, 96, DY + 8, 70, 'vault'), 'charnel': (66, DY, 76, 96, DY + 8, 98, 'ossuary|collapsed|ritual')},
                [('nave_crypt', 'cistern'), ('cistern', 'reliquary', 3), ('reliquary', 'charnel')], deco=False)
    stair_tunnel(t, 46, 34, 'south', G, DY, 0, th2) if False else None
    exit_shaft(t, 98, 30, DY, G, th2, 'west')
    tunnel(t, [(94, 30), (72, 30)], DY, th2)
    door_to(t, R['nave_crypt'], 72, 30, th2)
    finish(t, R, th2)
    deco_vault(t, R['reliquary'], th2, 2, 4)
    exit_hut(t, 98, 30, G, th)
    # flood the crypt floor ankle-deep
    for (x, y, z), k in list(t.b.items()):
        if y == DY + 1 and k == 'air' and t.r.random() < .55 and full_cube(t.at(x, y - 1, z) or 'air'):
            t.b[(x, y, z)] = 'water'
    for x, z in ((40, 29), (56, 29)):
        t.spawn(x, G + 1, z, ['minecraft:drowned', 'bloated_corpse'])
    t.loot(70, G + 1, 25, 2, 'west'); t.loot(24, G + 1, 34, 1, 'east')
    overgrow(t, (0, G, 0, 111, G + 44, 111), .12, 'vine', 5)
    shell(t, mix(('mud', 2), ('stone', 2), ('clay', 1)), G)
    t.views = [('cloister', (16, 16, 96, 88), G + 9, 0), ('crypt', (16, 14, 100, 100), DY + 6, 0)]
    return t


reg(drowned_abbey, 'overworld', ['minecraft:swamp', 'minecraft:mangrove_swamp', 'minecraft:river', 'minecraft:beach'], faction='neutral',
    cuts=(6, 18, 30))


def gallows_fort():
    """Gallows Hill: a hunters' hill fort. Stone curtain and square towers ring the hilltop; a gatehouse,
    barracks, an armoury and a chapel face the execution yard where Grandmaster Aldric holds court."""
    th = TH['fort']
    G = 22
    t = DT('gallows_fort', 112, 72, 112, 6, 8401, th)
    # the hill
    for x in range(112):
        for z in range(112):
            d = math.hypot(x - 56, z - 56) / 56
            top = int(G - max(0, d - .62) * 44 + math.sin(x * .2) * .8 + math.cos(z * .17) * .8)
            if top < 6:
                continue
            for y in range(max(0, top - 18), top + 1):
                t.put(x, y, z, 'grass_block' if y == top else 'dirt' if y > top - 3 else 'stone')
            for y in range(top + 1, top + 5):
                if (x, y, z) not in t.b:
                    t.b[(x, y, z)] = 'air'
    for x in range(18, 95):
        for z in range(18, 95):
            for y in range(G - 2, G + 1):
                t.put(x, y, z, 'dirt' if y < G else t.r.choice(['grass_block', 'coarse_dirt', 'gravel', 'grass_block']))
            for y in range(G + 1, G + 12):
                t.b.setdefault((x, y, z), 'air')
    # phase 12: the level plateau is a square and the hill a circle, so the corners and the south edge of the plateau hung over empty air (a slab of dirt with the hill falling away
    # under it, seen from the road): every column under the plateau is filled down to the ground layer, dirt under the top, stone below
    for x in range(18, 95):
        for z in range(18, 95):
            y = G - 3
            while y >= 6 and (x, y, z) not in t.b:
                t.b[(x, y, z)] = 'dirt' if y >= G - 6 else 'stone'
                y -= 1
    wm = [('cobblestone', 4), ('stone_bricks', 3), ('mossy_cobblestone', 2), ('andesite', 1)]
    S.curtain(t, 20, 20, 92, 92, G + 1, 11, 'stone_bricks', 'cobblestone_wall', 5.0, 20, 'cobblestone', 'spruce_planks', 9, 'lightning_rod',
              ('s',), 3, 'stone_bricks', wm)
    wall_walk(t, 20, 20, 92, 92, G + 10, th)
    for gx in (49, 63):
        t.walls(gx - 3, G + 1, 89, gx + 3, G + 18, 96, 'stone_bricks')
        S.crenel(t, gx - 3, 89, gx + 3, 96, G + 19, 'cobblestone_wall')
    for x in range(53, 60):
        for yy in range(G + 1, G + 8):
            for z in range(89, 97):
                t.put(x, yy, z, 'air')
        t.put(x, G + 8, 92, 'iron_bars'); t.put(x, G + 8, 89, 'iron_bars')
    # buildings round the yard
    a = building(t, 26, 26, 50, 42, G, 2, 7, th, ['barracks', 'forge|kitchen', 'barracks|treasury', 'library|lab'], 'gable', 'x', None, True)
    entrance(t, 38, G + 1, 42, 'south', th, 3, 4)
    b = building(t, 62, 26, 86, 42, G, 2, 7, th, ['chapel|ritual', 'lab|library', 'library|puzzle', 'guard#6'], 'gable', 'x', C('dawn_stained_glass_pane'), True)
    entrance(t, 74, G + 1, 42, 'south', th, 3, 4)
    c = building(t, 26, 58, 40, 86, G, 2, 7, th, ['prison', 'torture|puzzle'], 'gable', 'z')
    entrance(t, 40, G + 1, 72, 'east', th, 3, 4)
    furnish(t, a + b + c, th)
    # execution yard: open-sky arena with the scaffold for a dais
    boss_arena(t, 66, G, 66, 13, 10, th, 3, 'south', shape='square', sky=True)
    gate(t, 66, 66, G, 13, 'south', th, 5, 5)      # phase 12: the yard wall had no opening (the arena returns its exit cell but never cut it), so the boss pit, its pyres and the barrel were walled off
    for gx in range(56, 78, 6):
        for gz in (52,):
            t.fill(gx, G + 1, gz, gx, G + 6, gz, 'dark_oak_log')
            t.put(gx, G + 7, gz, 'dark_oak_log'); t.put(gx + 1, G + 7, gz, 'dark_oak_log|axis=x'); t.put(gx + 2, G + 7, gz, 'dark_oak_log|axis=x')
            t.put(gx + 2, G + 6, gz, 'iron_chain'); t.put(gx + 2, G + 5, gz, st(C('gibbet_cage'), facing='south'))
    for x, z in ((48, 70), (84, 80), (60, 84)):
        t.put(x, G + 1, z, st(C('pyre'), half='lower', lit=True, facing='north'))
        t.put(x, G + 2, z, st(C('pyre'), half='upper', lit=True, facing='north'))
    for x, z in ((30, 50), (88, 50), (50, 88)):
        t.spawn(x, G + 1, z)
    # gallows along the road up the hill
    for i, z in enumerate(range(98, 110, 4)):
        for x in (52, 60):
            t.fill(x, G - 2 - i * 2, z, x, G + 4 - i * 2, z, 'dark_oak_log') if False else None
    t.views = [('yard', (40, 40, 92, 92), G + 9, 0), ('fort', (14, 14, 98, 100), G + 30, 0)]
    shell(t, mix(('stone', 1),), 0, 0)
    # the gate: the hill stops flat at z 94 and falls to y17 at z 95, four blocks under the gate floor, and the road up the hill (above) was never built, so nobody could walk
    # in (0 of 75 containers on foot). A graded causeway five wide, last and with its own random stream: it climbs from the ground at the foot of the hill to the gate floor.
    grade_road(t, [(56, 90), (56, 111)], G, 6, ['cobblestone', 'gravel', 'stone_bricks', 'cobblestone'], wall='cobblestone_wall', stair='stone_brick', half=2)
    return t


reg(gallows_fort, 'overworld', ['minecraft:plains', 'minecraft:meadow', 'minecraft:windswept_hills', 'minecraft:savanna', 'minecraft:savanna_plateau',
                                'minecraft:taiga'], faction='hunter', cuts=(16, 24, 34))


def spectator_box(t, x, y, z, cx, cz, th):
    """A box in the stands: a carpeted stone platform cut into the seating, a low parapet toward the arena, two thrones, braziers at the corners and a
    cache chest against the rising seats behind (the loot that used to stand loose on a step)."""
    dx, dz = x - cx, z - cz
    if abs(dx) / 58 >= abs(dz) / 50:
        ox, oz = (1 if dx > 0 else -1), 0
    else:
        ox, oz = 0, (1 if dz > 0 else -1)
    px, pz = -oz, ox   # along the box
    for a in range(-2, 3):
        for b in range(-1, 2):
            X, Z = x + px * a + ox * b, z + pz * a + oz * b
            t.put(X, y - 1, Z, 'cut_sandstone')
            for yy in range(y, y + 4):
                t.put(X, yy, Z, 'air')
            t.put(X, y, Z, 'red_carpet')
    for a in range(-2, 3):   # parapet toward the arena
        X, Z = x + px * a - ox * 2, z + pz * a - oz * 2
        t.put(X, y - 1, Z, 'cut_sandstone')
        t.put(X, y, Z, 'sandstone_wall' if abs(a) < 2 else th['fire'])
    face = {(1, 0): 'west', (-1, 0): 'east', (0, 1): 'north', (0, -1): 'south'}[(ox, oz)]
    for a in (-1, 1):
        t.put(x + px * a, y, z + pz * a, 'noctis:vesper_throne|facing=' + {'west': 'west', 'east': 'east', 'north': 'north', 'south': 'south'}[face]) if False else t.put(x + px * a, y, z + pz * a, 'dark_oak_stairs|facing=%s,half=bottom' % {'west': 'west', 'east': 'east', 'north': 'north', 'south': 'south'}[{(1, 0): 'east', (-1, 0): 'west', (0, 1): 'south', (0, -1): 'north'}[(ox, oz)]])
    t.loot(x + ox * 1, y, z + oz * 1, 1, face)


def box_stair(t, x, y, z, cx, cz, G):
    """Phase 12: the way up to a spectator box. The boxes stand 6 to 8 blocks above the sand behind a four-high podium wall and a parapet, and the seating between is a
    wall of stepped stone with no aisle, so none of the cache chests in them could be reached. A three-wide flight of sandstone stairs now climbs from the sand through the
    podium and the seating to the middle of the box, with the parapet opened there (the same axis as the box, see `spectator_box`)."""
    dx, dz = x - cx, z - cz
    if abs(dx) / 58 >= abs(dz) / 50:
        ox, oz = (1 if dx > 0 else -1), 0
    else:
        ox, oz = 0, (1 if dz > 0 else -1)
    px, pz = -oz, ox
    face = {(1, 0): 'east', (-1, 0): 'west', (0, 1): 'south', (0, -1): 'north'}[(ox, oz)]
    for a in (-1, 0, 1):                                   # the parapet opens
        X, Z = x + px * a - ox * 2, z + pz * a - oz * 2
        t.put(X, y, Z, 'air')
        t.put(X, y - 1, Z, 'cut_sandstone')
    for s in range(1, y - G + 1):
        fy = y - 1 - s
        for a in (-1, 0, 1):
            X, Z = x + px * a - ox * (2 + s), z + pz * a - oz * (2 + s)
            for yy in range(G + 1, fy):
                if t.at(X, yy, Z) in (None, 'air', 'iron_bars'):
                    t.put(X, yy, Z, 'smooth_sandstone')
            t.put(X, fy, Z, stairs('sandstone', face) if fy > G else 'smooth_sandstone')
            for yy in range(fy + 1, fy + 6):
                t.put(X, yy, Z, 'air')


def bone_colosseum():
    """A ruined moonlit colosseum: three arcaded tiers round an oval sand floor ringed by pits, cages and
    lion gates. Fenrath the Feral is loosed into the arena; the hypogeum beneath holds his kennels."""
    th = TH['colosseum']
    G = 14
    t = DT('bone_colosseum', 124, 64, 108, G, 8501, th)
    cx, cz, RX, RZ = 62, 54, 58, 50
    ground(t, cx, cz, RX + 2, RZ + 2, G, mix=mix(('grass_block', 5), ('coarse_dirt', 2), ('sand', 1), ('gravel', 1)), depth=6, jag=5)
    wm = th['wall']
    def ell(x, z, s):
        return ((x - cx) / (RX * s)) ** 2 + ((z - cz) / (RZ * s)) ** 2
    for x in range(cx - RX - 1, cx + RX + 2):
        for z in range(cz - RZ - 1, cz + RZ + 2):
            e = ell(x, z, 1)
            if e > 1.0:
                continue
            ang = math.atan2((z - cz) / RZ, (x - cx) / RX)
            # outer wall with three tiers of arches
            if e > .9:
                for tier in range(3):
                    y0 = G + 1 + tier * 9
                    bay = int((ang + math.pi) / math.tau * 72) % 2
                    for yy in range(y0, y0 + 9):
                        arch = bay == 1 and yy < y0 + 6 and e > .93
                        t.put(x, yy, z, 'air' if arch else pick(t, wm))
                    t.put(x, y0 + 8, z, 'smooth_sandstone' if tier < 2 else 'cut_sandstone')
                ruined = math.sin(ang * 3 + 1) > .45
                top = G + 28 if not ruined else G + 10 + int((1 - math.sin(ang * 3 + 1)) * 20)
                for yy in range(top, G + 29):
                    t.put(x, yy, z, 'air')
            elif e > .45:
                # seating: concentric steps rising outward
                k = (e - .45) / .45
                h_ = int(k * 22)
                for yy in range(G, G + h_ + 1):
                    t.put(x, yy, z, 'smooth_sandstone' if yy < G + h_ else 'smooth_sandstone_slab|type=bottom' if (h_ % 2) else 'cut_sandstone')
                for yy in range(G + h_ + 1, G + 26):
                    t.b.setdefault((x, yy, z), 'air')
            else:
                t.put(x, G, z, pick(t, th['floor']))
                for yy in range(G + 1, G + 14):
                    t.put(x, yy, z, 'air')
    # podium wall round the arena with cages and gates
    for x in range(cx - RX, cx + RX + 1):
        for z in range(cz - RZ, cz + RZ + 1):
            e = ell(x, z, 1)
            if .45 < e <= .5:
                for yy in range(G + 1, G + 5):
                    t.put(x, yy, z, 'cut_sandstone' if yy < G + 4 else 'chiseled_sandstone')
                if int(math.degrees(math.atan2(z - cz, x - cx))) % 30 < 4:
                    t.put(x, G + 1, z, 'iron_bars'); t.put(x, G + 2, z, 'iron_bars')
    S.ruin(t, 0, G + 16, 0, 123, G + 28, 107, .5)
    boss_arena(t, cx, G, cz, 17, 10, th, 5, 'north', shape='round', sky=True)
    for d in ('north', 'south', 'east', 'west'):
        dx, dz = DIRS[d]
        rr = RX if dx else RZ
        for k in range(18, rr + 2):
            x, z = cx + dx * k, cz + dz * k
            for o in (-2, -1, 0, 1, 2):
                X, Z = x + (-dz) * o, z + dx * o
                for yy in range(G + 1, G + 7):
                    t.put(X, yy, Z, 'air')
                t.put(X, G, Z, 'smooth_sandstone')
    # hypogeum: kennels and cells under the seating
    th2 = dict(TH['catacomb'], wall=mix(('sandstone', 3), ('smooth_sandstone', 2), ('cut_sandstone', 1)), floor=mix(('smooth_sandstone', 2), ('sand', 1)),
               trim='cut_sandstone', pillar='cut_sandstone', runner='red_sandstone', runner_edge='smooth_sandstone', mobs=['wild_werewolf', 'ghoul', 'minecraft:husk'])
    HY = G - 10
    R = dungeon(t, th2, {'kennel_w': (16, HY, 38, 40, HY + 7, 70, 'prison'), 'kennel_e': (84, HY, 38, 108, HY + 7, 70, 'barracks'),
                         'armoury': (44, HY, 8, 80, HY + 7, 26, 'guard#4'), 'spoils': (44, HY, 82, 80, HY + 7, 100, 'vault')},
                [('kennel_w', 'armoury'), ('armoury', 'kennel_e'), ('kennel_e', 'spoils', 3), ('spoils', 'kennel_w')], deco=False)
    stair_tunnel(t, 28, 38, 'north', G, HY, 0, th2) if False else None
    exit_shaft(t, 28, 30 - 0, HY, G, th2, 'south') if False else None
    stair_tunnel(t, 62, 32, 'north', G, HY, 6, th2) if False else None
    stair_tunnel(t, 62, 46, 'north', G, HY, 20, th2)
    door_to(t, R['armoury'], 62, 26, th2)
    finish(t, R, th2)
    deco_vault(t, R['spoils'], th2, 3, 4)
    for i in range(14):
        a = i / 14 * math.tau
        x, z = cx + round(math.cos(a) * RX * .76), cz + round(math.sin(a) * RZ * .76)
        for yy in range(G + 26, G, -1):
            if floor_ok(t, x, yy, z):
                if i % 3 == 0:
                    t.spawn(x, yy, z, count=2)
                elif i % 3 == 1:
                    spectator_box(t, x, yy, z, cx, cz, th)
                    box_stair(t, x, yy, z, cx, cz, G)
                else:
                    t.put(x, yy, z, th['fire'])
                break
    shell(t, mix(('sandstone', 2), ('stone', 2)), G)
    t.views = [('arena', (24, 16, 100, 92), G + 12, 0), ('hypogeum', (10, 4, 114, 104), HY + 6, 0)]
    return t


reg(bone_colosseum, 'overworld', ['minecraft:savanna', 'minecraft:savanna_plateau', 'minecraft:desert', 'minecraft:badlands', 'minecraft:plains',
                                  'minecraft:sparse_jungle'], faction='werewolf', cuts=(8, 20, 34))

def minecart_chest(t, x, y, z, tier, axis='x'):
    """A chest minecart standing on a rail, holding the mine's loot table."""
    t.put(x, y, z, st('rail', shape='east_west' if axis == 'x' else 'north_south'))
    table = f'dungeons/{t.id}_{("common", "rich", "vault")[tier - 1]}'
    t.loot_tiers.add(tier)
    nbt = Compound(id=String('minecraft:chest_minecart'), LootTable=String(n('chests/' + table)))
    t.ent.append(Compound(pos=List[Double]([x + .5, float(y) + .0625, z + .5]), blockPos=List[Int]([x, y, z]), nbt=nbt))
    t.stats['chests'] += 1


def mine_gallery(t, pts, y, th, w=3, h=4):
    """A timbered drift: tunnel with spruce sets every 4 blocks and a rail down the middle."""
    carved = tunnel(t, pts, y, th, w, h, lamps=0, ribs_every=0)
    for i, (x, z, alongx) in enumerate(carved):
        if t.at(x, y + 1, z) == 'air' and t.r.random() < .85:
            t.put(x, y + 1, z, st('rail', shape='east_west' if alongx else 'north_south'))
        if i % 4 == 0:
            for o in (-(w // 2), w // 2):
                X, Z = (x, z + o) if alongx else (x + o, z)
                for yy in range(y + 1, y + h):
                    if t.at(X, yy, Z) == 'air':
                        t.put(X, yy, Z, 'spruce_fence' if yy < y + h - 1 else 'spruce_planks')
            for o in range(-(w // 2), w // 2 + 1):
                X, Z = (x, z + o) if alongx else (x + o, z)
                if t.at(X, y + h, Z) == 'air':
                    t.put(X, y + h, Z, 'stripped_spruce_log|axis=' + ('z' if alongx else 'x'))
            if i % 12 == 0:
                hang(t, x, y + h - 1, z, th['light'], 3)
        if t.r.random() < .04:
            t.put(x, y + h - 1, z, 'cobweb') if t.at(x, y + h - 1, z) == 'air' else None
    return carved


def silver_mine():
    """The abandoned Hallowell silver mine: a timber headframe over a deep shaft, three levels of drifts
    and stopes cut through ore, flooded workings, a collapsed gallery and the silver heart cavern."""
    th = TH['mine']
    G = 60
    t = DT('silver_mine', 128, 84, 128, G, 9101, th)
    ores = [C('moonsteel_ore'), 'iron_ore', C('moonsteel_ore'), C('sunstone_ore'), 'deepslate_iron_ore', C('bloodstone_ore')]
    # headframe and shaft
    SX, SZ = 64, 64
    ground(t, SX, SZ, 18, 18, G, mix=mix(('grass_block', 4), ('coarse_dirt', 3), ('gravel', 2)), depth=6)
    for x in range(SX - 3, SX + 4):
        for z in range(SZ - 3, SZ + 4):
            edge = x in (SX - 3, SX + 3) or z in (SZ - 3, SZ + 3)
            for y in range(12, G + 1):
                t.put(x, y, z, 'spruce_planks' if edge and y % 6 == 0 else pick(t, th['wall']) if edge else 'air')
    for y in range(13, G + 1):
        t.put(SX - 2, y, SZ, 'ladder|facing=east')
    for x, z in ((SX - 4, SZ - 4), (SX + 4, SZ - 4), (SX - 4, SZ + 4), (SX + 4, SZ + 4)):
        for y in range(G + 1, G + 22):
            t.put(x, y, z, 'spruce_log')
    for y in (G + 8, G + 15, G + 21):
        for k in range(-4, 5):
            for x, z in ((SX + k, SZ - 4), (SX + k, SZ + 4), (SX - 4, SZ + k), (SX + 4, SZ + k)):
                t.put(x, y, z, 'stripped_spruce_log|axis=' + ('x' if z in (SZ - 4, SZ + 4) else 'z'))
    t.put(SX, G + 22, SZ, 'spruce_planks'); t.put(SX, G + 21, SZ, 'spruce_log')
    for y in range(G + 1, G + 21):
        t.put(SX + 1, y, SZ, 'iron_chain')
    t.hip(SX - 5, SZ - 5, SX + 5, SZ + 5, G + 22, 'spruce', 'spruce_planks', 1, 0)
    # sheds and spoil heaps
    sh = building(t, 44, 50, 56, 60, G, 1, 6, th, ['forge'], 'gable', 'x')      # the smelter
    entrance(t, 50, G + 1, 60, 'south', th, 3, 4)
    furnish(t, sh, th)
    sh = building(t, 44, 68, 56, 78, G, 1, 6, th, ['office'], 'gable', 'x')     # the foreman's office
    entrance(t, 50, G + 1, 78, 'south', th, 3, 4)
    furnish(t, sh, th)
    for x, z in ((76, 54), (78, 72)):
        for r_ in range(5, 0, -1):
            t.disk(x, G + 6 - r_, z, r_, 'gravel')
    levels = [48, 34, 20]
    # level 1: drifts in a cross from the shaft, stopes at the ends
    for i, y in enumerate(levels):
        for xx in (SX - 2, SX - 1, SX, SX + 1, SX + 2):
            for zz in (SZ - 2, SZ - 1, SZ, SZ + 1, SZ + 2):
                if (xx, zz) == (SX - 2, SZ):
                    continue            # phase 12: the ladder runs through every landing (the planks used to cut it, so nobody could climb below the first level)
                t.put(xx, y, zz, 'spruce_planks')
        for d in ('north', 'south', 'east', 'west'):
            dx, dz = DIRS[d]
            ln = 40 + (i * 7 % 11)
            pts = [(SX + dx * 4, SZ + dz * 4), (SX + dx * ln, SZ + dz * ln)]
            if (i + len(d)) % 2:
                ex, ez = pts[1]
                pts.append((ex + dz * 14, ez + dx * 14))
            mine_gallery(t, pts, y, th)
            ex, ez = pts[-1]
            fy = blob(t, ex, y + 4, ez, 8 + i, 6, 8 + i, th, seed=i * 7 + len(d), ore=t.r.choice(ores))
            _DC.stope(t, ex, ez, fy, 8 + i, 8 + i, th, ('tool_store', 'ore_face', 'rest', 'collapse')[(i + ('north', 'south', 'east', 'west').index(d)) % 4],
                      1 + (i > 0), 9400 + i * 10 + len(d))
            mx, mz = SX + dx * (ln // 2), SZ + dz * (ln // 2)
            if (i + len(d)) % 3 == 0:
                minecart_chest(t, mx, y + 1, mz, 1 + (i > 0), 'x' if dx else 'z')
            stalag(t, ex - 8, ez - 8, ex + 8, ez + 8, fy, fy + 12, 8)
        # winze down the corners between levels
    for i in range(2):
        y = levels[i]
        stair_tunnel(t, SX + 18, SZ + 18 + 0, 'east', y, levels[i + 1], 20, th) if False else None
    # inclined drifts linking the levels away from the shaft
    stair_tunnel(t, 100, 40, 'south', levels[0], levels[1], 22, th)
    mine_gallery(t, [(100, 38), (100, SZ - 2), (SX + 4, SZ - 2)], levels[0], th) if False else None
    stair_tunnel(t, 28, 90, 'north', levels[1], levels[2], 22, th)
    # flooded workings on level 2 and the silver heart on level 3
    fy = blob(t, 30, levels[1] + 5, 30, 12, 7, 10, th, seed=3, ore=C('moonsteel_ore'))
    for x in range(14, 47):
        for z in range(16, 46):
            if t.at(x, fy + 1, z) == 'air':
                t.put(x, fy + 1, z, 'water')
    t.loot(30, fy + 1, 30, 2, 'north') if False else None
    hx, hz = 96, 96
    fy = blob(t, hx, levels[2] + 7, hz, 15, 10, 13, th, seed=11, ore=C('moonsteel_ore'))
    for k in range(40):
        a = t.r.random() * math.tau
        r_ = t.r.random() * 12
        x, z = hx + round(math.cos(a) * r_), hz + round(math.sin(a) * r_ * .8)
        for yy in range(fy + 14, fy, -1):
            if t.at(x, yy, z) == 'air' and t.at(x, yy + 1, z) not in (None, 'air'):
                t.put(x, yy, z, 'amethyst_cluster|facing=down') if k % 3 else None
                break
    t.disk(hx, fy, hz, 4, 'polished_andesite')
    t.put(hx, fy + 1, hz, st(C('treasure_pile'), facing='south'))
    for dx, dz in ((-3, 0), (3, 0), (0, -3), (0, 3)):
        t.loot(hx + dx, fy + 1, hz + dz, 3, 'north')
    for dx, dz in ((-8, -6), (8, 6), (-6, 8)):
        if floor_ok(t, hx + dx, fy + 1, hz + dz):
            t.spawn(hx + dx, fy + 1, hz + dz, ['grave_knight', 'crypt_archer', 'ghoul'])
    mine_gallery(t, [(SX + 4, SZ + 2), (hx - 14, SZ + 2), (hx - 14, hz)], levels[2], th) if False else None
    # traps: the collapsed gallery
    for k in range(6):
        x, z = SX - 10 - k * 4, SZ - 1
        if floor_ok(t, x, levels[2] + 1, z) and full_cube(t.at(x, levels[2] + 1, z - 1) or 'air'):
            t.arrow_trap(x, levels[2] + 1, z, 'north')
    t.put(SX, 12, SZ, 'water')
    # phase 12: the drifts began one block outside the lining of the shaft and the lining was never opened, so none of the 22 chests and barrels of the three levels could be reached:
    # a timbered doorway (three wide, three high) through the lining at every level and every compass point (no random draw: the rest of the mine stays as it was)
    for y in levels:
        for d in ('north', 'south', 'east', 'west'):
            dx, dz = DIRS[d]
            for o in (-1, 0, 1):
                X, Z = SX + dx * 3 + (-dz) * o, SZ + dz * 3 + dx * o
                for yy in range(y + 1, y + 4):
                    t.put(X, yy, Z, 'air')
                t.put(X, y, Z, 'spruce_planks')
            for o in (-2, 2):
                X, Z = SX + dx * 3 + (-dz) * o, SZ + dz * 3 + dx * o
                for yy in range(y + 1, y + 4):
                    t.put(X, yy, Z, 'stripped_spruce_log|axis=y')
            for o in range(-2, 3):
                t.put(SX + dx * 3 + (-dz) * o, y + 4, SZ + dz * 3 + dx * o, 'stripped_spruce_log|axis=' + ('x' if dz else 'z'))
    shell(t, mix(('stone', 4), ('andesite', 1), ('tuff', 1), ('deepslate', 1)), G, 2)
    t.views = [('heart', (60, 60, 124, 124), levels[2] + 4, 0), ('headframe', (36, 36, 92, 92), 99, 0), ('level1', (10, 10, 118, 118), levels[0] + 4, 0)]
    return t


reg(silver_mine, 'overworld', ['minecraft:windswept_hills', 'minecraft:stony_peaks', 'minecraft:jagged_peaks', 'minecraft:windswept_gravelly_hills',
                               'minecraft:meadow', 'minecraft:grove', 'minecraft:taiga', 'minecraft:snowy_slopes'], mode='deep', terrain='none',
    faction='hunter', cuts=(26, 40, 54))


def werewolf_den():
    """The Moonfang den: a cave mouth under a rock outcrop opens into a warren of caverns: whelping dens,
    a bone midden, a pool, the pack's larder and, deepest, Hrodulf's moonlit throne cavern."""
    th = TH['den']
    G = 52
    t = DT('werewolf_den', 124, 76, 124, G, 9201, th)
    rock = mix(('stone', 4), ('andesite', 2), ('tuff', 1), ('mossy_cobblestone', 1))
    # outcrop over the mouth
    for x in range(30, 94):
        for z in range(20, 70):
            d = math.hypot((x - 62) / 30, (z - 44) / 22)
            if d > 1:
                continue
            top = G + int((1 - d) * 16 + math.sin(x * .4) * 1.5)
            for y in range(G - 4, top + 1):
                t.put(x, y, z, pick(t, rock) if y < top else t.r.choice(['grass_block', 'moss_block', 'coarse_dirt', 'stone']))
    for x, z in ((40, 30), (80, 34), (56, 24), (72, 60)):
        tree2(t, x, G + int((1 - math.hypot((x - 62) / 30, (z - 44) / 22)) * 16) + 1, z, 7, 'spruce_log', 'spruce', 2.2, dead=True)
    # the mouth: a sloping cave from the surface south of the outcrop down into the first cavern
    mouth = (62, G - 1, 72)
    burrow(t, (62, G - 1, 80), (62, G - 10, 58), 3, th)
    caverns = [((62, G - 8, 46), (14, 7, 12)), ((30, G - 14, 40), (12, 6, 11)), ((94, G - 16, 42), (12, 7, 12)),
               ((32, G - 26, 86), (13, 7, 12)), ((92, G - 28, 88), (12, 7, 12)), ((62, G - 40, 92), (20, 12, 18))]
    floors = []
    t.caves = []
    for i, ((cx, cy, cz), (rx, ry, rz)) in enumerate(caverns[:-1]):
        floors.append(blob(t, cx, cy, cz, rx, ry, rz, th, seed=i * 5))
        t.caves.append((cx, cy, cz, rx, ry, rz, floors[-1], i))
    burrow(t, (62, floors[0] + 1 - 1, 46), (30, floors[1], 40), 2, th)
    burrow(t, (62, floors[0], 46), (94, floors[2], 42), 2, th)
    burrow(t, (30, floors[1], 40), (32, floors[3], 86), 2, th)
    burrow(t, (94, floors[2], 42), (92, floors[4], 88), 2, th)
    # throne cavern: the arena kit in cave stone
    TY = G - 46
    boss_arena(t, 62, TY, 92, 18, 14, th, 2, 'north', shape='round', floor2='tuff_bricks')
    burrow(t, (32, floors[3], 86), (44, TY, 92), 2, th)
    burrow(t, (92, floors[4], 88), (80, TY, 92), 2, th)
    for d in ('west', 'east'):
        gate(t, 62, 92, TY, 18, d, th)
    # dress the caverns
    names = ['midden', 'whelping', 'larder', 'pool', 'hoard']
    for i, ((cx, cy, cz), (rx, ry, rz)) in enumerate(caverns[:-1]):
        fy = floors[i]
        box = (cx - rx + 2, cz - rz + 2, cx + rx - 2, cz + rz - 2)
        stalag(t, *box, fy, fy + 14, 10)
        if names[i] == 'larder':
            for k in range(6):
                hang(t, cx - 5 + k * 2, fy + 4, cz + 3, st(C('meat_hook'), facing='north'), 12)
        if names[i] == 'pool':
            for x in range(cx - 6, cx + 7):
                for z in range(cz - 4, cz + 5):
                    if t.at(x, fy + 1, z) == 'air' and math.hypot(x - cx, (z - cz) * 1.4) < 6:
                        t.put(x, fy, z, 'water')
        import dungeon_caves
        dungeon_caves.den(t, cx, cy, cz, rx, ry, rz, fy, th, i)
    # Hrodulf's hoard behind the throne, and the way out: a long climb back to the surface
    R = dungeon(t, th, {'hoard': (52, TY, 112, 72, TY + 7, 122, 'vault')}, [], deco=False)
    tunnel(t, [(62, 92 + 18 - 1), (62, 112)], TY, th)
    door_to(t, R['hoard'], 62, 112, th)
    gate(t, 62, 92, TY, 18, 'south', th)
    deco_vault(t, R['hoard'], th, 3, 4)
    exit_shaft(t, 112, 116, TY, G, th, 'west')
    tunnel(t, [(108, 116), (72, 116)], TY, th)
    door_to(t, R['hoard'], 72, 116, th)
    exit_hut(t, 112, 116, G, th)
    ground(t, 62, 84, 14, 10, G, mix=mix(('grass_block', 4), ('coarse_dirt', 3), ('podzol', 2)), depth=4)
    for x in range(58, 67):
        for yy in range(G - 2, G + 6):
            for z in (76, 77, 78, 79, 80):
                if t.at(x, yy, z) not in ('air',) and abs(x - 62) <= 2 and yy >= G - 2:
                    pass
    burrow(t, (62, G, 92), (62, G - 3, 78), 3, th)
    for x, z in ((56, 82), (68, 82), (58, 90), (66, 90)):
        t.put(x, G + 1, z, st(C('hunter_head_pike'), facing='south'))
    shell(t, rock, G, 2)
    t.views = [('throne', (40, 70, 86, 124), TY + 9, 0), ('warren', (14, 26, 110, 104), G - 14, 0), ('mouth', (26, 16, 100, 100), 99, 0)]
    return t


reg(werewolf_den, 'overworld', ['minecraft:taiga', 'minecraft:snowy_taiga', 'minecraft:old_growth_pine_taiga', 'minecraft:old_growth_spruce_taiga',
                                'minecraft:grove', 'minecraft:snowy_plains', 'minecraft:windswept_forest'], mode='deep', terrain='none', faction='werewolf',
    cuts=(12, 26, 40, 56))


# ================================================================ NETHER
def nether_ground(t, cx, cz, rx, rz, G, mixk, depth=14):
    for x in range(cx - rx - 3, cx + rx + 4):
        for z in range(cz - rz - 3, cz + rz + 4):
            d = math.hypot((x - cx) / rx, (z - cz) / rz)
            if d > 1.05 + math.sin(x * .3 + z * .2) * .06:
                continue
            dd = int(depth * (1.3 - d))
            for k in range(0, dd + 1):
                t.put(x, G - k, z, pick(t, mixk) if k == 0 else t.r.choice(['netherrack', 'netherrack', 'blackstone', 'basalt']))
            for k in range(1, 8):
                t.b.setdefault((x, G + k, z), 'air')


def flight(t, x, z, d, y0, n_, w, mat, clear=4):
    """Straight stair of n_ steps from (x, z) walking toward d, rising from walk level y0; w wide to the right."""
    dx, dz = DIRS[d]
    px, pz = -dz, dx
    for i in range(n_):
        for k in range(w):
            X, Z = x + dx * i + px * k, z + dz * i + pz * k
            t.put(X, y0 + i, Z, stairs(mat, d))
            t.put(X, y0 + i - 1, Z, mat + ('s' if not mat.endswith('s') and mat + 's' else '')) if False else None
            for h in range(1, clear + 1):
                t.put(X, y0 + i + h, Z, 'air')


def terrace(t, cx, cz, r, y0, top, wm, wallk):
    """Square terrace: a solid mass of blackstone faced with a 2-thick wall, paved on top, crenellated."""
    for x in range(cx - r, cx + r + 1):
        for z in range(cz - r, cz + r + 1):
            edge = min(x - (cx - r), (cx + r) - x, z - (cz - r), (cz + r) - z)
            for yy in range(y0, top):
                t.put(x, yy, z, pick(t, wm) if edge <= 1 else 'blackstone')
            t.put(x, top, z, pick(t, wm) if edge <= 1 else 'polished_blackstone_bricks')
    S.crenel(t, cx - r, cz - r, cx + r, cz + r, top + 1, wallk)
    S.corbel_ring(t, cx - r, cz - r, cx + r, cz + r, top - 1, 'polished_blackstone_brick')


def blood_citadel():
    """A citadel of obsidian and blood on the Nether's lava sea: two stepped terraces of walls and
    towers holding halls and cells, a lava moat crossed by a causeway, and a black keep whose summit
    hall is Countess Maren's arena."""
    th = TH['blood']
    G = 8
    t = DT('blood_citadel', 124, 100, 124, G, 10101, th)
    cx, cz = 62, 62
    nether_ground(t, cx, cz, 60, 60, G, mix(('netherrack', 3), ('crimson_nylium', 2), ('blackstone', 1)))
    for x in range(124):
        for z in range(124):
            if 53 <= max(abs(x - cx), abs(z - cz)) <= 56 and t.at(x, G, z) is not None:
                t.put(x, G, z, 'lava'); t.put(x, G - 1, z, 'magma_block')
    for z in range(cz + 50, cz + 59):
        for x in range(cx - 3, cx + 4):
            t.put(x, G, z, 'polished_blackstone_bricks' if abs(x - cx) < 3 else 'red_nether_brick_wall')
    wm = mix(('obsidian', 4), ('red_nether_bricks', 3), ('crying_obsidian', 1), ('polished_blackstone_bricks', 2))
    T1, T2 = G + 10, G + 20
    terrace(t, cx, cz, 40, G + 1, T1, wm, 'red_nether_brick_wall')
    terrace(t, cx, cz, 28, T1 + 1, T2, wm, 'red_nether_brick_wall')
    for r, y0, y1 in ((40, G + 1, T1 + 12), (28, T1 + 1, T2 + 12)):
        for tx, tz in ((cx - r, cz - r), (cx + r, cz - r), (cx - r, cz + r), (cx + r, cz + r)):
            round_tower(t, tx, tz, y0, y1, 4.5, 'obsidian', 'red_nether_brick_wall', 'red_nether_bricks', 10, C('bloodfire_brazier') + '|lit=true',
                        'red_nether_bricks', 'iron_bars')
    # stairs up the south faces
    for x in range(cx - 2, cx + 3):
        for i in range(10):
            z = cz + 50 - i
            t.put(x, G + 1 + i, z, stairs('polished_blackstone_brick', 'north'))
            for h in range(1, 4):
                t.put(x, G + 1 + i + h, z, 'air')
        for i in range(10):
            z = cz + 38 - i
            t.put(x, T1 + 1 + i, z, stairs('polished_blackstone_brick', 'north'))
            for h in range(1, 4):
                t.put(x, T1 + 1 + i + h, z, 'air')
    # halls carved into the terraces
    rooms = {'barracks': (cx - 36, G, cz - 36, cx - 8, G + 8, cz - 16, 'barracks|kitchen'), 'cells': (cx + 8, G, cz - 36, cx + 36, G + 8, cz - 16, 'prison|torture'),
             'blood_crypt': (cx - 36, G, cz - 8, cx - 16, G + 8, cz + 30, 'crypt|ritual|ossuary'), 'treasury': (cx + 16, G, cz - 8, cx + 36, G + 8, cz + 16, 'treasury'),
             'torture': (cx + 16, G, cz + 20, cx + 36, G + 8, cz + 34, 'torture|lab|puzzle'),
             'library': (cx - 24, T1, cz - 24, cx - 4, T1 + 8, cz - 6, 'library|lab'), 'chapel': (cx + 4, T1, cz - 24, cx + 24, T1 + 8, cz - 6, 'chapel|ritual')}
    R = dungeon(t, th, rooms, [('barracks', 'cells', 2), ('barracks', 'blood_crypt'), ('cells', 'treasury'), ('treasury', 'torture', 2),
                               ('library', 'chapel')], deco=False)
    tunnel(t, [(cx - 40, cz + 10), (cx - 36, cz + 10)], G, th)
    door_to(t, R['blood_crypt'], cx - 36, cz + 10, th)
    for o in (-1, 0, 1):
        for yy in range(G + 1, G + 5):
            t.put(cx - 40, yy, cz + 10 + o, 'air'); t.put(cx - 41, yy, cz + 10 + o, 'air')
    tunnel(t, [(cx - 14, cz - 6), (cx - 14, cz + 28)], T1, th)
    door_to(t, R['library'], cx - 14, cz - 6, th)
    for o in (-1, 0, 1):
        for yy in range(T1 + 1, T1 + 5):
            t.put(cx - 14 + o, yy, cz + 28, 'air')
    finish(t, R, th)
    deco_vault(t, R['treasury'], th, 3, 5)
    # the keep and the summit arena
    KY = T2
    keep = building(t, cx - 14, cz - 14, cx + 14, cz + 14, KY, 3, 9, th, ['guard#4', 'library|treasury', 'torture|ritual'], 'flat', 'x', C('vesper_stained_glass_pane'),
                    wallmix=[('obsidian', 4), ('red_nether_bricks', 3), ('crying_obsidian', 1)])
    entrance(t, cx, KY + 1, cz + 14, 'south', th, 3, 5)
    furnish(t, keep, th)
    AY = KY + 27
    for tx, tz in ((cx - 14, cz - 14), (cx + 14, cz - 14), (cx - 14, cz + 14), (cx + 14, cz + 14)):
        round_tower(t, tx, tz, KY + 1, AY + 22, 3.5, 'obsidian', 'red_nether_brick_wall', 'red_nether_bricks', 14, C('bloodfire_brazier') + '|lit=true',
                    'crying_obsidian', C('vesper_stained_glass_pane'))
    boss_arena(t, cx, AY, cz, 12, 14, th, 1, 'south', shape='round')
    for w_ in (0, 1):
        for i in range(9):
            t.put(cx + 10 + w_, AY - 8 + i, cz - 4 + i, stairs('polished_blackstone_brick', 'south'))
            for h in range(1, 4):
                t.put(cx + 10 + w_, AY - 8 + i + h, cz - 4 + i, 'air')
    for x, z in ((12, 12), (110, 12), (12, 110), (110, 110), (40, 112), (84, 112)):
        if floor_ok(t, x, G + 1, z):
            t.spawn(x, G + 1, z)
    for x, z in ((cx - 30, cz + 44), (cx + 30, cz + 44)):
        t.spawn(x, T1 + 1, z) if floor_ok(t, x, T1 + 1, z) else None
    t.views = [('summit', (44, 44, 80, 80), AY + 10, 0), ('halls', (18, 18, 106, 106), G + 6, 0), ('citadel', (0, 0, 123, 123), 200, 0)]
    return t


reg(blood_citadel, 'nether', ['minecraft:crimson_forest', 'minecraft:nether_wastes'], height=24, terrain='beard_thin', faction='vampire', cuts=(14, 24, 40, 60))


def bone_basilica():
    """A basilica built from bone in a soul sand valley: a nave of bone ribs under nether-brick vaults,
    soul-fire aisles, ossuary transepts and a charnel crypt of a thousand pilgrims beneath."""
    th = TH['bone']
    G = 20
    t = DT('bone_basilica', 104, 96, 120, G, 10201, th)
    nether_ground(t, 52, 60, 50, 58, G, mix(('soul_sand', 3), ('soul_soil', 3), ('bone_block', 1)))
    wm = [('bone_block', 4), ('nether_bricks', 3), ('cracked_nether_bricks', 1)]
    S.gothic_hall(t, 34, 20, 70, 104, G + 1, 26, 'bone_block', 'nether_bricks', C('grave_stained_glass_pane'), 'nether_brick', 'nether_bricks', 'z', 1,
                  'nether_bricks', 'polished_blackstone_bricks', ('nether_brick_fence', 'soul_lantern'), wm, 'nether_brick_fence')
    S.gothic_hall(t, 10, 52, 94, 72, G + 1, 22, 'bone_block', 'nether_bricks', C('grave_stained_glass_pane'), 'nether_brick', 'nether_bricks', 'x', 1,
                  'nether_bricks', 'polished_blackstone_bricks', ('nether_brick_fence', 'soul_lantern'), wm, 'nether_brick_fence')
    t.air(35, G + 1, 53, 69, G + 21, 71)
    t.air(11, G + 1, 53, 93, G + 21, 71)
    for z in range(24, 104, 4):
        for x in range(35, 70):
            u = abs(x - 52)
            t.put(x, G + 26 - int((u / 17) ** 2 * 8), z, 'bone_block|axis=x')
    for x in range(35, 70):
        for z in range(21, 104):
            t.put(x, G, z, 'polished_blackstone_bricks' if abs(x - 52) <= 1 else 'soul_soil' if (x + z) % 2 else 'nether_bricks')
    for z in range(30, 100, 6):
        for x in (38, 66):
            t.put(x, G + 1, z, 'soul_campfire|lit=true')
    for z in range(78, 100, 2):
        for x in list(range(40, 50)) + list(range(55, 65)):
            t.put(x, G + 1, z, st(C('chapel_pew'), facing='north'))
    for z in range(28, 100, 10):
        hang(t, 52, G + 17, z, st(C('great_chandelier'), facing='north'))
    entrance(t, 52, G + 1, 104, 'south', th, 5, 8)
    t.rose('x', 104, 52, G + 18, 6.5, 'nether_bricks', C('grave_stained_glass'), 'bone_block', 10)
    t.fill(46, G + 1, 22, 58, G + 2, 30, 'nether_bricks')
    t.put(52, G + 3, 25, st(C('bone_throne'), facing='south'))
    for x in range(44, 61, 2):
        t.put(x, G + 3, 22, st(C('organ_pipes'), facing='south'))
    for x in (11, 93):
        for z in range(54, 71):
            for yy in range(G + 1, G + 14):
                t.put(x, yy, z, C('ossuary_wall') if (z + yy) % 5 else 'bone_block')
    for x, z in ((20, 58), (84, 66), (40, 40), (64, 80), (52, 62)):
        t.spawn(x, G + 1, z)
    for x, z in ((36, 30), (68, 90), (14, 62), (90, 62)):
        t.loot(x, G + 1, z, 2, 'south')
    for tx, tz in ((34, 104), (70, 104)):
        round_tower(t, tx, tz, G + 1, G + 46, 5.5, 'bone_block', 'nether_brick_fence', 'nether_bricks', 16, 'soul_lantern', 'nether_bricks',
                    C('grave_stained_glass_pane'))
    DY = G - 12
    R = dungeon(t, th, {'charnel': (30, DY, 40, 74, DY + 9, 84, 'ossuary|crypt'), 'reliquary': (78, DY, 40, 98, DY + 8, 60, 'vault'),
                        'pilgrims': (6, DY, 40, 26, DY + 8, 84, 'crypt|kitchen|collapsed'), 'shrine': (40, DY, 92, 64, DY + 8, 112, 'chapel|ritual')},
                [('charnel', 'reliquary', 3), ('charnel', 'pilgrims'), ('charnel', 'shrine')], deco=False)
    stair_tunnel(t, 88, 90, 'north', G, DY, 26, th)
    for xx in (87, 88, 89):
        for yy in range(G + 1, G + 4):
            t.put(xx, yy, 90, 'air')
    door_to(t, R['reliquary'], 88, 60, th) if False else None
    tunnel(t, [(88, 64), (88, 60)], DY, th)
    door_to(t, R['reliquary'], 88, 60, th)
    finish(t, R, th)
    deco_vault(t, R['reliquary'], th, 3, 4)
    t.views = [('nave', (30, 18, 74, 108), G + 14, 0), ('charnel', (4, 36, 100, 116), DY + 6, 0)]
    return t


reg(bone_basilica, 'nether', ['minecraft:soul_sand_valley'], height=12, terrain='beard_thin', faction='neutral', cuts=(12, 26, 42))


def cinder_forge():
    """The Cinder Forge: a basalt foundry inside a lava moat. Four furnace halls with chimneys, forges,
    armouries and cells round a crucible ringed by molten channels where Vharn, the Cinder Tyrant, waits."""
    th = TH['forge']
    G = 8
    t = DT('cinder_forge', 116, 76, 116, G, 10301, th)
    cx, cz = 58, 58
    nether_ground(t, cx, cz, 56, 56, G, mix(('basalt', 3), ('blackstone', 2), ('magma_block', 1)))
    for x in range(116):
        for z in range(116):
            if 46 <= math.hypot(x - cx, z - cz) <= 51 and t.at(x, G, z) is not None:
                t.put(x, G, z, 'lava'); t.put(x, G - 1, z, 'magma_block')
    for z in range(cz + 44, cz + 54):
        for x in range(cx - 2, cx + 3):
            t.put(x, G, z, 'polished_blackstone_bricks')
    wm = [('basalt', 3), ('polished_basalt', 2), ('blackstone', 3), ('gilded_blackstone', 1)]
    halls = []
    for (x1, z1, x2, z2), kinds in (((14, 14, 50, 34), ['forge', 'barracks|kitchen']), ((66, 14, 102, 34), ['forge', 'library|lab']),
                                    ((14, 82, 50, 102), ['forge', 'prison|torture']), ((66, 82, 102, 102), ['forge', 'treasury|vault'])):
        halls += building(t, x1, z1, x2, z2, G, 2, 9, th, kinds, 'flat', 'x', 'iron_bars', wallmix=wm)
    for (x, z, f) in ((32, 34, 'south'), (84, 34, 'south'), (32, 82, 'north'), (84, 82, 'north')):
        entrance(t, x, G + 1, z, f, th, 3, 5)
    for x, z in ((18, 18), (46, 30), (70, 18), (98, 30), (18, 98), (46, 86), (70, 98), (98, 86)):
        S.chimney(t, x, z, G + 19, G + 40, 'polished_blackstone_bricks', 'polished_blackstone_slab')
    furnish(t, halls, th)
    boss_arena(t, cx, G, cz, 17, 16, th, 7, 'north', shape='round')
    for d in ('north', 'south', 'east', 'west'):
        gate(t, cx, cz, G, 17, d, th)
    for i in range(16):
        a = i / 16 * math.tau
        if i % 4 == 2:
            for r_ in range(13, 17):
                x, z = cx + round(math.cos(a) * r_), cz + round(math.sin(a) * r_)
                t.put(x, G, z, 'lava')
    for x, z in ((cx, cz - 24), (cx, cz + 24), (cx - 24, cz), (cx + 24, cz)):
        t.spawn(x, G + 1, z, ['minecraft:blaze', 'cinder_imp'])
    for x, z in ((cx - 24, cz - 24), (cx + 24, cz + 24)):
        t.loot(x, G + 1, z, 2, 'north')
    t.views = [('crucible', (36, 36, 80, 80), G + 10, 0), ('halls', (10, 10, 106, 40), G + 6, 0)]
    return t


reg(cinder_forge, 'nether', ['minecraft:basalt_deltas', 'minecraft:nether_wastes', 'minecraft:crimson_forest'], height=24, terrain='beard_thin',
    faction='hunter', cuts=(12, 20, 30))


def basalt_prison():
    """The Pillar of Chains: a round basalt prison tower over the delta. Seven rings of cells round a
    hollow well hung with gibbets above a lava pit, and on its crown the Warden's yard."""
    th = dict(TH['forge'], mobs=['minecraft:wither_skeleton', 'minecraft:skeleton', 'ash_revenant', 'cinder_imp'])
    G = 8
    t = DT('basalt_prison', 76, 112, 76, G, 10401, th)
    cx, cz = 38, 38
    nether_ground(t, cx, cz, 36, 36, G, mix(('basalt', 3), ('blackstone', 2), ('soul_soil', 1)))
    R_ = 22
    STO = 12
    top = G + 7 * STO
    t.cyl(cx, G + 1, cz, top, R_, 'polished_basalt', 2.2)
    retex(t, (0, G, 0, 75, top, 75), 'polished_basalt', [('polished_basalt', 3), ('basalt', 2), ('blackstone', 2), ('polished_blackstone_bricks', 1)])
    for y in range(G + 1, top + 1):
        t.disk(cx, y, cz, R_ - 2.2, 'air')
    chords = ['south', 'east', 'north', 'west']
    def in_sector(a, d):
        target = {'east': 0, 'south': math.pi / 2, 'west': math.pi, 'north': -math.pi / 2}[d]
        return abs((a - target + math.pi) % math.tau - math.pi) < .62
    for k in range(7):
        y = G + k * STO
        for x in range(cx - R_, cx + R_ + 1):
            for z in range(cz - R_, cz + R_ + 1):
                d = math.hypot(x - cx, z - cz)
                if k == 0 and d < R_ - 1:
                    t.put(x, y, z, 'lava' if d < 6 else 'blackstone')
                elif 8.5 < d < R_ - 1:
                    t.put(x, y, z, 'polished_blackstone_bricks')
        for i in range(14):
            a = i / 14 * math.tau
            if in_sector(a, chords[k % 4]):
                continue
            for r_ in range(13, R_ - 1):
                x, z = cx + round(math.cos(a) * r_), cz + round(math.sin(a) * r_)
                for yy in range(y + 1, y + 6):
                    t.put(x, yy, z, 'basalt')
        for i in range(160):
            a = i / 160 * math.tau
            if in_sector(a, chords[k % 4]):
                continue
            x, z = cx + round(math.cos(a) * 13), cz + round(math.sin(a) * 13)
            for yy in range(y + 1, y + 6):
                if t.at(x, yy, z) == 'air':
                    t.put(x, yy, z, 'iron_bars')
        if k:
            for i in range(100):
                a = i / 100 * math.tau
                x, z = cx + round(math.cos(a) * 9), cz + round(math.sin(a) * 9)
                t.put(x, y + 1, z, 'nether_brick_fence')
            hang(t, cx, y + 5, cz, st(C('gibbet_cage'), facing='south'), STO + 2) if k < 6 else None
        for i in range(6):
            a = i / 6 * math.tau + k
            x, z = cx + round(math.cos(a) * 10), cz + round(math.sin(a) * 10)
            t.put(x, y + 4 + 0, z, 'soul_lantern') if t.at(x, y + 4, z) == 'air' and False else None
            # the lantern stands on the fence rail, or on the floor where the rail is missing; never over an empty cell (six of them floated)
            if 'fence' in (t.at(x, y + 1, z) or ''):
                t.put(x, y + 2, z, 'soul_lantern')
            elif t.at(x, y + 1, z) in ('air', None) and t.at(x, y, z) not in ('air', None, 'lava') and 'iron_bars' not in (t.at(x, y, z) or ''):
                t.put(x, y + 1, z, 'soul_lantern')
    def flight(k):
        y = G + k * STO
        d = chords[k % 4]
        dx, dz = DIRS[d]
        px, pz = -dz, dx
        # chord STO long at distance 16 from the centre, rising one per step
        sx, sz = cx + dx * 16 - px * 6, cz + dz * 16 - pz * 6
        for i in range(STO):
            for w_ in (0, 1, 2):
                X, Z = sx + px * i + dx * (w_ - 1), sz + pz * i + dz * (w_ - 1)
                f = DIRS_INV[(px, pz)]
                t.put(X, y + 1 + i, Z, stairs('polished_blackstone_brick', f))
                for h in range(1, 4):
                    t.put(X, y + 1 + i + h, Z, 'air')

    for k in range(7):
        flight(k)
    # the cell wedges by purpose (tools/dungeon_ring.py), after the stair chords have cut their holes: doors in the bars, a theme per storey
    for k in range(7):
        _DR.ring_cells(t, cx, cz, G + k * STO, k, lambda a, _d, k=k: in_sector(a, chords[k % 4]), th, 1 + (k > 3))
    # phase 12: the top of every flight came out in the cells of the next storey, behind the bars and the walls between the cells (the flight only passed the floor, the cells and
    # their doors were laid after it), and the last flight ended under the floor of the Warden's yard, so nobody could climb past the third storey. Each landing now has an aisle three
    # wide through the walls and the bars to the walkway, and the yard floor is opened over the last flight again after the crown is laid.
    for k in range(6):
        d = chords[k % 4]
        dx, dz = DIRS[d]
        px, pz = -dz, dx
        ty = G + (k + 1) * STO
        tx, tz = cx + dx * 16 + px * 5, cz + dz * 16 + pz * 5
        for m in range(0, 7):
            for o in (-1, 0, 1):
                X, Z = tx - dx * m + px * o, tz - dz * m + pz * o
                for yy in range(ty + 1, ty + 5):
                    t.put(X, yy, Z, 'air')
                if t.at(X, ty, Z) in (None, 'air', 'lava'):
                    t.put(X, ty, Z, 'polished_blackstone_bricks')
    t.disk(cx, top, cz, R_, 'polished_blackstone_bricks')
    flight(6)
    boss_arena(t, cx, top, cz, 15, 10, th, 3, 'south', shape='round', sky=True)
    for o in (-1, 0, 1):                                    # the yard to the arena: the parapet opens where the last flight comes up
        for kk in range(14, 19):
            for yy in range(top + 1, top + 6):
                t.put(cx + o, yy, cz - kk, 'air')
            t.put(cx + o, top, cz - kk, 'polished_blackstone_bricks')
    d = chords[6 % 4]
    entrance(t, cx, G + 1, cz + R_, 'south', th, 3, 5)
    for back in (1, 2):         # phase 12: the wall of the tower is three blocks thick and the door only went through the outer one, so the whole prison was sealed from the yard
        open_wall(t, cx, G + 1, cz + R_ - back, 'x', 3, 5)
    for k in range(8):
        a = k / 8 * math.tau
        x, z = cx + round(math.cos(a) * R_), cz + round(math.sin(a) * R_)
        f = 'east' if math.cos(a) > .7 else 'west' if math.cos(a) < -.7 else 'south' if math.sin(a) > 0 else 'north'
        if f in ('east', 'west', 'north') or abs(x - cx) > 4:
            buttress(t, x, z, f, G + 1, 60, 'basalt', 'blackstone', 3)
    t.views = [('crown', (14, 14, 62, 62), 300, 0), ('cells', (14, 14, 62, 62), G + 3 * STO + 6, 0)]
    return t


reg(basalt_prison, 'nether', ['minecraft:basalt_deltas', 'minecraft:soul_sand_valley', 'minecraft:nether_wastes'], height=24, terrain='beard_thin',
    faction='hunter', cuts=(14, 40, 70))


# ================================================================ END
def end_island(t, cx, cz, rx, rz, top, depth, mats=('end_stone',)):
    for x in range(cx - rx - 2, cx + rx + 3):
        for z in range(cz - rz - 2, cz + rz + 3):
            d = math.hypot((x - cx) / rx, (z - cz) / rz) + math.sin(x * .35) * .04 + math.cos(z * .29) * .04
            if d > 1:
                continue
            for y in range(top - int(depth * (1 - d) ** .7), top + 1):
                t.put(x, y, z, t.r.choice(mats))


def void_cathedral():
    """A cathedral of purpur and obsidian on its own island over the void: a nave lit by end rods,
    magenta glass, flying buttresses, twin spires and a glazed crossing lantern where Nyx descends."""
    th = TH['void']
    G = 30
    t = DT('void_cathedral', 112, 120, 120, G, 11101, th)
    end_island(t, 56, 60, 54, 58, G, 30, ('end_stone', 'end_stone', 'end_stone', 'end_stone_bricks'))
    wm = [('end_stone_bricks', 5), ('purpur_block', 3)]
    S.gothic_hall(t, 40, 22, 72, 100, G + 1, 28, 'purpur_block', 'end_stone_bricks', 'magenta_stained_glass_pane', 'purpur', 'purpur_block', 'z', 1,
                  'obsidian', 'end_stone_bricks', ('end_rod', 'end_rod'), wm, 'end_rod')
    S.gothic_hall(t, 16, 50, 96, 72, G + 1, 28, 'purpur_block', 'end_stone_bricks', 'magenta_stained_glass_pane', 'purpur', 'purpur_block', 'x', 1,
                  'obsidian', 'end_stone_bricks', ('end_rod', 'end_rod'), wm, 'end_rod')
    t.air(41, G + 1, 51, 71, G + 27, 71)
    t.air(17, G + 1, 51, 95, G + 27, 71)
    for z in range(26, 100, 8):
        if 46 <= z <= 76:
            continue
        for x, o in ((40, 'west'), (72, 'east')):
            S.flyer(t, x, z, o, G + 24, 9, 16, G + 1, 'end_stone_bricks', 'end_stone_brick', 'purpur_pillar', 'end_rod')
    for tx in (36, 66):
        t.walls(tx, G, 96, tx + 10, G + 52, 106, 'end_stone_bricks')
        t.air(tx + 1, G + 1, 97, tx + 9, G + 51, 105)
        retex(t, (tx, G, 96, tx + 10, G + 52, 106), 'end_stone_bricks', wm)
        for yy in range(G + 8, G + 48, 10):
            t.lancet('x', 106, tx + 5, yy, 7, 'magenta_stained_glass_pane', 1, 'purpur_pillar', 1)
        S.crenel(t, tx, 96, tx + 10, 106, G + 53, 'end_stone_brick_wall')
        spire(t, tx + 5, 101, G + 53, 5.5, 28, 'purpur_block', ['end_rod', 'end_rod', 'end_rod'])
    t.fill(47, G, 100, 65, G + 29, 100, 'purpur_block')
    t.rose('x', 100, 56, G + 18, 7, 'obsidian', lambda d, a: 'magenta_stained_glass' if d < 4 else 'purple_stained_glass', 'crying_obsidian', 12)
    entrance(t, 56, G + 1, 100, 'south', th, 5, 8)
    for x in range(41, 72):
        for z in range(23, 100):
            t.put(x, G, z, 'obsidian' if abs(x - 56) <= 1 else 'purpur_block' if (x + z) % 2 else 'end_stone_bricks')
    for z in range(30, 96, 8):
        hang(t, 56, G + 20, z, 'end_rod|facing=down')
    boss_arena(t, 56, G, 61, 11, 26, th, 8, 'north', shape='square', gallery=False)
    t.walls(41, G + 28, 50, 71, G + 40, 72, 'purpur_block')
    for u in range(44, 70, 3):
        for yy in range(G + 30, G + 39):
            t.put(u, yy, 50, 'magenta_stained_glass_pane'); t.put(u, yy, 72, 'magenta_stained_glass_pane')
    spire(t, 56, 61, G + 41, 9, 26, 'purpur_block', ['end_rod', 'end_rod', 'end_rod'])
    DY = G - 12
    R = dungeon(t, th, {'undercroft': (36, DY, 24, 76, DY + 9, 46, 'crypt|ritual|library'), 'vault': (80, DY, 26, 100, DY + 8, 46, 'vault'),
                        'cells': (12, DY, 26, 32, DY + 8, 46, 'prison|puzzle')}, [('undercroft', 'vault', 3), ('undercroft', 'cells')], deco=False)
    stair_tunnel(t, 24, 74, 'north', G, DY, 28, th)
    for xx in (23, 24, 25):
        for yy in range(G + 1, G + 4):
            t.put(xx, yy, 74, 'air')
    door_to(t, R['cells'], 24, 46, th)
    finish(t, R, th)
    deco_vault(t, R['vault'], th, 3, 4)
    # phase 12: the east arm of the transept (two chests) is closed all round: the boss arena wall stands at its west end, the other three sides are the plain wall of the arm. The
    # west arm has the stair to the undercroft in its south wall; the east arm gets a portal at the same place on the other side
    entrance(t, 88, G + 1, 72, 'south', th, 3, 6)
    for x, z in ((44, 30), (68, 90), (22, 60), (90, 62)):
        t.spawn(x, G + 1, z)
    for x, z in ((42, 90), (70, 30), (18, 56), (94, 66)):
        t.loot(x, G + 1, z, 2, 'south')
    for i in range(14):
        x, z = t.r.randint(10, 100), t.r.randint(10, 112)
        if t.at(x, G, z) == 'end_stone' and t.at(x, G + 1, z) in (None, 'air'):
            h_ = t.r.randint(3, 7)
            for yy in range(G + 1, G + 1 + h_):
                t.put(x, yy, z, 'chorus_plant|up=true,down=true')
            t.put(x, G + 1 + h_, z, 'chorus_flower|age=5')
    t.views = [('crossing', (36, 40, 76, 82), G + 22, 0), ('front', (20, 80, 92, 119), 200, 0)]
    return t


reg(void_cathedral, 'end', ['minecraft:end_highlands', 'minecraft:end_midlands', 'minecraft:small_end_islands', 'minecraft:end_barrens'],
    height=40, terrain='none', faction='neutral', cuts=(22, 40, 60))


def astral_observatory():
    """A drifting observatory: five islands joined by purpur causeways, a glass-ribbed dome over a
    great brass telescope, star-map libraries, a laboratory and a shulker-guarded instrument vault."""
    th = TH['void']
    G = 40
    t = DT('astral_observatory', 112, 96, 112, G, 11201, th)
    isles = [(56, 56, 26, 24, G), (18, 22, 13, 12, G + 8), (94, 26, 12, 13, G - 6), (24, 92, 12, 12, G - 4), (92, 92, 13, 12, G + 4)]
    for cx, cz, rx, rz, top in isles:
        end_island(t, cx, cz, rx, rz, top, 20 + rx // 2, ('end_stone', 'end_stone', 'end_stone_bricks', 'obsidian'))
    for cx, cz, rx, rz, top in isles[1:]:
        L = max(abs(cx - 56), abs(cz - 56))
        for i in range(L + 1):
            x, z = round(56 + (cx - 56) * i / L), round(56 + (cz - 56) * i / L)
            y = round(G + (top - G) * i / L)
            for ox in (-1, 0, 1):
                for oz in (-1, 0, 1):
                    t.soft(x + ox, y, z + oz, 'purpur_block')
            if i % 5 == 0:
                t.soft(x + 2, y + 1, z, 'end_rod|facing=up'); t.soft(x - 2, y + 1, z, 'end_rod|facing=up')
    t.dome(56, G + 1, 56, 15, 'purpur_block', 15, glass=lambda dx, y, dz: 'magenta_stained_glass' if (abs(dx) + abs(dz) + y) % 5 else None)
    t.cyl(56, G + 1, 56, G + 3, 15, 'end_stone_bricks', 1.2)
    entrance(t, 56, G + 1, 71, 'south', th, 3, 5)
    entrance(t, 56, G + 1, 70, 'south', th, 3, 5)          # phase 12: the dome wall is two blocks thick here, the first door only cut the outer one
    for x in range(42, 71):
        for z in range(42, 71):
            if math.hypot(x - 56, z - 56) < 14:
                t.put(x, G, z, 'obsidian' if int(math.hypot(x - 56, z - 56)) % 4 == 0 else 'purpur_block')
    t.fill(55, G + 1, 55, 57, G + 3, 57, 'cut_copper')
    for k in range(12):
        t.put(56 + k // 2, G + 4 + k, 56 - k // 3, 'copper_block' if k < 11 else 'tinted_glass')
    for i in range(8):
        a = i / 8 * math.tau
        x, z = 56 + round(math.cos(a) * 11), 56 + round(math.sin(a) * 11)
        t.put(x, G + 1, z, 'lectern|facing=north' if i % 2 else 'bookshelf')
    # the lens hall: lens-grinding benches (grindstone, glass and a lectern of notes) on the diagonals, a cartography table by the telescope's foot
    for k, (dx, dz) in enumerate(((7, 7), (-7, 7), (7, -7), (-7, -7))):
        x, z = 56 + dx, 56 + dz
        t.put(x, G + 1, z, 'grindstone|face=floor,facing=%s' % ('north' if dz > 0 else 'south'))
        t.put(x + (1 if dx > 0 else -1), G + 1, z, 'cartography_table')
        t.put(x, G + 2, z, 'tinted_glass')
        t.put(x + (2 if dx > 0 else -2), G + 1, z, 'end_rod|facing=up')
    for x, z in ((50, 50), (62, 62)):
        t.loot(x, G + 1, z, 2, 'south')
    t.spawn(50, G + 1, 62, ['minecraft:enderman', 'wailing_spirit'])
    t.spawn(62, G + 1, 50, ['minecraft:enderman', 'wailing_spirit'])
    for k, (cx, cz, rx, rz, top) in enumerate(isles[1:]):
        kinds = ['library', 'lab', 'vault', 'barracks'][k]
        rooms = building(t, cx - 7, cz - 7, cx + 7, cz + 7, top, 2, 6, th, [kinds, 'orrery' if k == 0 else 'library'], 'hip', 'x', 'magenta_stained_glass_pane')
        entrance(t, cx, top + 1, cz + 7 if cz < 56 else cz - 7, 'south' if cz < 56 else 'north', th, 3, 4)
        furnish(t, rooms, th)
        if kinds == 'vault':
            deco_vault(t, rooms[0], th, 3, 3)
        t.spawn(cx + 9, top + 1, cz, ['minecraft:shulker', 'minecraft:enderman'])
    t.views = [('dome', (36, 36, 76, 76), G + 8, 0)]
    return t


reg(astral_observatory, 'end', ['minecraft:end_highlands', 'minecraft:end_midlands', 'minecraft:small_end_islands', 'minecraft:end_barrens'],
    height=60, terrain='none', faction='neutral', cuts=(42, 50, 60))


def end_ossuary():
    """The Ossuary of Stars: an end-stone island hollowed into catacombs. A purpur mausoleum leads down
    to crypts, a bone-white ossuary and the sunken orrery where Nyx keeps her vigil."""
    th = dict(TH['catacomb'], wall=mix(('end_stone_bricks', 5), ('end_stone', 2), (C('ossuary_wall'), 1)),
              floor=mix(('end_stone_bricks', 2), ('purpur_block', 1), ('bone_block', 1)), trim='purpur_block', pillar='purpur_pillar',
              runner='obsidian', runner_edge='purpur_block', light='end_rod|facing=down', lamp='end_rod|facing=up',
              fire=C('moonfire_brazier') + '|lit=true', mobs=['minecraft:enderman', 'minecraft:skeleton', 'wailing_spirit', 'spire_gargoyle'])
    G = 48
    t = DT('end_ossuary', 112, 84, 112, G, 11301, th)
    end_island(t, 56, 56, 52, 52, G, 46, ('end_stone', 'end_stone', 'end_stone', 'end_stone_bricks'))
    mausoleum(t, 48, 26, 64, 40, G, th, wall='purpur_block', trim='end_stone_brick', roof='purpur', face='south')
    L1, L2 = G - 16, G - 34
    rooms = {'nave': (34, L1, 46, 78, L1 + 9, 70, 'crypt'), 'ossuary': (10, L1, 40, 30, L1 + 9, 76, 'ossuary|collapsed'),
             'library': (82, L1, 40, 102, L1 + 9, 76, 'library'), 'cells': (34, L1, 76, 78, L1 + 8, 96, 'ritual'),
             'vault': (80, L2, 50, 102, L2 + 8, 74, 'vault'), 'ante': (38, L2, 76, 60, L2 + 8, 98, 'ritual')}
    R = dungeon(t, th, rooms, [('nave', 'ossuary'), ('nave', 'library', 2), ('nave', 'cells')], deco=False)
    stair_tunnel(t, 56, 28, 'south', G, L1, 18, th)
    door_to(t, R['nave'], 56, 46, th)
    ax, az = 52, 56
    boss_arena(t, ax, L2, az, 17, 13, th, 8, 'east', shape='round')
    gate(t, ax, az, L2, 17, 'east', th)
    tunnel(t, [(ax + 16, az), (80, az)], L2, th)
    door_to(t, R['vault'], 80, az, th)
    # the descent to the orrery: a spiral well under the ossuary, then the antechamber (a room, not a tunnel) before the arena
    spiral_shaft(t, 20, 86, L2 + 1, L1, th, 3, 'east')
    tunnel(t, [(24, 86), (37, 86)], L2, th)
    door_to(t, R['ante'], 38, 86, th)
    tunnel(t, [(ax - 4, 75), (ax - 4, az + 16)], L2, th)
    door_to(t, R['ante'], ax - 4, 76, th)
    for o in (-1, 0, 1):
        for yy in range(L1 + 1, L1 + 4):
            t.put(20 + o, yy, 82, 'air')
    tunnel(t, [(20, 81), (20, 76)], L1, th)
    door_to(t, R['ossuary'], 20, 76, th)
    finish(t, R, th)
    deco_vault(t, R['vault'], th, 3, 4)
    for i in range(30):
        x, z = t.r.randint(14, 98), t.r.randint(14, 98)
        if t.at(x, G, z) == 'end_stone' and t.at(x, G + 1, z) in (None, 'air') and not (42 < x < 70 and 20 < z < 46):
            S.tomb(t, x, G, z, 'south', stone='end_stone_brick', lit=False)
    t.views = [('orrery', (30, 34, 104, 78), L2 + 8, 0), ('crypts', (6, 36, 106, 100), L1 + 6, 0)]
    return t


reg(end_ossuary, 'end', ['minecraft:end_highlands', 'minecraft:end_midlands', 'minecraft:end_barrens'], height=20, terrain='none',
    faction='neutral', cuts=(16, 34, 52))


# ================================================================ GEHENA
def gehena_ground(t, cx, cz, rx, rz, G, top, sub, depth=8, jag=4):
    ground(t, cx, cz, rx, rz, G, top if isinstance(top, str) else 'stone', sub, sub, depth, mix=top if isinstance(top, list) else None, jag=jag)


def drip(t, box, y0, y1, k, n_):
    x1, z1, x2, z2 = box
    for i in range(n_ * 3):
        x, z = t.r.randint(x1, x2), t.r.randint(z1, z2)
        for y in range(y1, y0, -1):
            if t.at(x, y, z) == 'air' and full_cube(t.at(x, y + 1, z) or 'air'):
                t.put(x, y, z, k)
                n_ -= 1
                break
        if n_ <= 0:
            return


def flesh_labyrinth():
    """The Gullet: under a ring of bone teeth in the Maw, a labyrinth of veined flesh twelve cells
    square, with trapped dead ends, nests and larders, around a heart chamber where the Gorged One feeds."""
    th = TH['flesh']
    G = 30
    N_, CELL = 12, 9
    X0 = 6
    t = DT('flesh_labyrinth', X0 * 2 + N_ * CELL + 2, 60, X0 * 2 + N_ * CELL + 2, G, 12101, th)
    S_ = t.sx
    MY = G - 14            # maze floor
    H = 6
    gehena_ground(t, S_ // 2, S_ // 2, S_ // 2 - 2, S_ // 2 - 2, G, mix((C('gore_sod'), 4), (C('blood_mud'), 2), (C('charnel_loam'), 2)), C('charnel_loam'), 6, 6)
    # solid maze block, then carve
    x1, x2 = X0, X0 + N_ * CELL
    mfloor = mix((C('polished_nightstone'), 4), (C('blood_mud'), 1), (C('bone_mass') + '|axis=x', 1))
    for x in range(x1, x2 + 1):
        for z in range(x1, x2 + 1):
            t.put(x, MY, z, pick(t, mfloor))
            for y in range(MY + 1, MY + H):
                t.put(x, y, z, pick(t, th['wall']))
            t.put(x, MY + H, z, pick(t, th['wall']))
    centre = {(i, j) for i in range(4, 8) for j in range(4, 8)}
    rnd = random.Random(77)
    seen = set(centre)
    stack = [(0, 0)]
    seen.add((0, 0))
    edges = []
    while stack:
        i, j = stack[-1]
        nb = [(i + di, j + dj) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= i + di < N_ and 0 <= j + dj < N_ and (i + di, j + dj) not in seen]
        if not nb:
            stack.pop()
            continue
        k = rnd.choice(nb)
        seen.add(k)
        edges.append(((i, j), k))
        stack.append(k)
    # a few loops so the maze can be read and escaped
    for _ in range(14):
        i, j = rnd.randrange(N_), rnd.randrange(N_ - 1)
        a, b = (i, j), (i, j + 1)
        if a not in centre and b not in centre:
            edges.append((a, b))
    def cell_box(i, j):
        cx, cz = x1 + i * CELL + CELL // 2, x1 + j * CELL + CELL // 2
        return cx, cz
    deg = {}
    for a, b in edges:
        deg[a] = deg.get(a, 0) + 1
        deg[b] = deg.get(b, 0) + 1
    for (i, j) in seen - centre:
        cx, cz = cell_box(i, j)
        t.air(cx - 2, MY + 1, cz - 2, cx + 2, MY + H - 1, cz + 2)
    for a, b in edges:
        ax, az = cell_box(*a)
        bx, bz = cell_box(*b)
        t.air(min(ax, bx) - 1, MY + 1, min(az, bz) - 1, max(ax, bx) + 1, MY + H - 1, max(az, bz) + 1)
    # ribs of vertebrae over the passages, lights and growths
    for (x, y, z), k in list(t.b.items()):
        if y == MY + H - 1 and k == 'air' and (x + z) % 7 == 0:
            t.put(x, y, z, th['light'])
        elif y == MY + 1 and k == 'air' and t.r.random() < .03:
            t.put(x, y, z, t.r.choice([C('flesh_growth'), C('spilled_blood'), C('blood_pool'), C('bone_pile') + '|facing=north']))
    # vein corridors with a logic: every passage on the way to the heart carries a tendon of sinew in the middle of the floor, so a lost visitor can
    # follow the veins inward; the dead-end branches carry none (they are the trapped nests and larders)
    adj = {}
    for a_, b_ in edges:
        adj.setdefault(a_, []).append(b_)
        adj.setdefault(b_, []).append(a_)
    inner = [c for c in seen - centre if any((c[0] + di, c[1] + dj) in centre for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    dist = {c: 0 for c in inner}
    queue = list(inner)
    while queue:
        c = queue.pop(0)
        for nb_ in adj.get(c, []):
            if nb_ not in dist and nb_ not in centre:
                dist[nb_] = dist[c] + 1
                queue.append(nb_)
    on_way = set()
    for c in dist:
        if deg.get(c, 0) >= 2:
            on_way.add(c)
    for a_, b_ in edges:
        if a_ in on_way and b_ in on_way and (dist.get(a_, 99) != dist.get(b_, 99)):
            ax_, az_ = cell_box(*a_)
            bx_, bz_ = cell_box(*b_)
            n_ = max(abs(ax_ - bx_), abs(az_ - bz_))
            for k_ in range(n_ + 1):
                x_, z_ = round(ax_ + (bx_ - ax_) * k_ / max(1, n_)), round(az_ + (bz_ - az_) * k_ / max(1, n_))
                if t.at(x_, MY + 1, z_) in ('air', None) or (t.at(x_, MY + 1, z_) or '').split('|')[0] in ('noctis:flesh_growth', 'noctis:spilled_blood', 'noctis:blood_pool'):
                    t.put(x_, MY, z_, C('sinew_block'))
                    t.put(x_, MY + 1, z_, 'air')
    # dead ends: nests, larders, organ chambers, traps (a purpose each, loot only where it belongs)
    for (i, j) in sorted(seen - centre):
        if deg.get((i, j), 0) != 1:
            continue
        cx, cz = cell_box(i, j)
        r = (i * 7 + j * 3) % 4
        if r == 0:      # the nest: eggs of bone and a heap of bedding, the brood spawner on a base
            t.spawn(cx, MY + 1, cz, count=3)
            for dx, dz in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
                t.put(cx + dx, MY + 1, cz + dz, C('bone_pile') + '|facing=north')
            for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                t.put(cx + dx, MY, cz + dz, C('blood_mud'))
            t.loot(cx + 2, MY + 1, cz, 2, 'west')
        elif r == 1:    # the organ chamber: a lump of flesh and sinew round a vein-crystal heart, the cache in its wall
            for dx in range(-1, 2):
                for dz in range(-1, 2):
                    if dx or dz:
                        t.put(cx + dx, MY + 1, cz + dz, C('flesh_block') if (dx + dz) % 2 else C('sinew_block'))
            t.put(cx, MY + 1, cz, C('vein_crystal_block'))
            t.put(cx, MY + 2, cz, C('vein_crystal') + '|facing=up')
            t.put(cx - 2, MY + 1, cz, C('blood_pool'))
            t.loot(cx + 2, MY + 1, cz + 2, 2, 'west')
        elif r == 2:    # the throat trap: arrow traps in the walls of the last cell, a pantry barrel at the end
            t.loot(cx, MY + 1, cz, 1, 'north', barrel=True)
            for dx, d in ((-2, 'west'), (2, 'east')):
                if full_cube(t.at(cx + dx + DIRS[d][0], MY + 1, cz) or 'air'):
                    t.arrow_trap(cx + dx, MY + 1, cz, d)
        else:           # the larder: carcasses on hooks round a butcher's block
            for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                hang(t, cx + dx, MY + 4, cz + dz, st(C('meat_hook'), facing='north'), 3)
            t.put(cx, MY + 1, cz, 'cauldron')
            t.loot(cx + 2, MY + 1, cz - 1, 1, 'west')
    # heart chamber
    hx, hz = cell_box(5, 5)
    hx += CELL // 2; hz += CELL // 2
    boss_arena(t, hx, MY, hz, 16, 13, th, 4, 'south', shape='round', floor2=C('marrow_block'))
    for d in ('north', 'south', 'east', 'west'):
        dx, dz = DIRS[d]
        gate(t, hx, hz, MY, 16, d, th)
        for k in range(17, 21):
            t.air(hx + dx * k - (1 if dz else 0), MY + 1, hz + dz * k - (1 if dx else 0), hx + dx * k + (1 if dz else 0), MY + 4, hz + dz * k + (1 if dx else 0))
            for o in (-1, 0, 1):
                t.put(hx + dx * k + (o if dz else 0), MY, hz + dz * k + (o if dx else 0), th['trim'])
            if k in (18, 19):   # the throat before the heart: teeth in the floor and hanging from the roof leave a one-wide way
                for o in (-1, 1):
                    X, Z = hx + dx * k + (o if dz else 0), hz + dz * k + (o if dx else 0)
                    t.put(X, MY + 1, Z, C('bone_stalagmite'))
                    t.put(X, MY + 4, Z, 'pointed_dripstone|vertical_direction=down,thickness=tip')
    # the Maw: ring of bone teeth round a descending throat to cell (0, 0)
    ex, ez = cell_box(0, 0)
    for i in range(14):
        a = i / 14 * math.tau
        x, z = ex + round(math.cos(a) * 7), ez + 8 + round(math.sin(a) * 7)
        h_ = 5 + (i * 5) % 5
        for k in range(h_):
            t.put(x, G + 1 + k, z, C('bone_mass') + '|axis=y' if k < h_ - 1 else C('bone_stalagmite'))
    stair_tunnel(t, ex, ez + 22, 'north', G, MY, 20, th)
    for o in (-1, 0, 1):
        for yy in range(G + 1, G + 5):
            t.put(ex + o, yy, ez + 22, 'air')
    # treasure gut behind the heart, exit by a spiral to the surface at the far corner
    vx, vz = cell_box(11, 11)
    R = dungeon(t, th, {'gut': (vx - 9, MY - 10, vz - 9, vx + 4, MY - 2, vz + 4, 'vault')}, [], deco=False)
    spiral_shaft(t, vx, vz, MY - 9, G, th, 3, 'north')
    t.air(vx - 1, MY - 9, vz - 9, vx + 1, MY - 7, vz - 4)
    deco_vault(t, R['gut'], th, 3, 4)
    stair_tunnel(t, hx, hz + 16, 'south', MY, MY - 10, 0, th) if False else None
    stair_tunnel(t, hx + 6, hz + 19, 'south', MY, MY - 10, 14, th) if False else None
    tunnel(t, [(hx, hz + 20), (hx, vz - 12)], MY, th) if False else None
    stair_tunnel(t, vx - 4, vz - 23, 'south', MY, MY - 10, 14, th)
    door_to(t, R['gut'], vx - 4, vz - 9, th)
    for yy in range(G + 1, G + 4):
        for o in (-1, 0, 1):
            t.put(vx + o, yy, vz - 4, 'air')
    exit_hut(t, vx, vz, G, th)
    shell(t, mix((C('veinrock'), 3), (C('flesh_block'), 1)), G)
    t.views = [('a_heart', (hx - 22, hz - 22, hx + 22, hz + 22), MY + 9, 0), ('b_maze', (0, 0, S_ - 1, S_ - 1), MY + 3, 0)]
    return t


reg(flesh_labyrinth, 'gehena', S.GEH('flesh_maw', 'vein_caverns', 'hollow_deeps'), terrain='beard_thin', faction='vampire', gehena_kit='flesh_maw',
    cuts=(12, 20, 32))


def ellipsoid(t, cx, cy, cz, rx, ry, rz, k, hollow=False, cut=None):
    for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for z in range(int(cz - rz) - 1, int(cz + rz) + 2):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2
                if d <= 1 and (cut is None or cut(x, y, z)):
                    t.put(x, y, z, pick(t, k) if not (hollow and d < .6) else 'air')


def ivory_colossus():
    """The Sepulchre of the Pale King: a seated colossus of ivory and bone sixty blocks high on a stepped
    throne-plinth in the Ivory Wastes. Between its feet a door leads into the plinth's tomb halls and down
    to the Hollow Seraph's sepulchre; a stair climbs inside the statue to a reliquary in its chest."""
    th = TH['ivory']
    G = 22
    t = DT('ivory_colossus', 112, 110, 112, G, 12201, th)
    gehena_ground(t, 56, 56, 54, 54, G, mix((C('pale_sod'), 4), (C('bone_sand'), 3), (C('pale_loam'), 1)), C('pale_loam'), 8, 6)
    IV = mix((C('ivorite'), 5), (C('ivorite_bricks'), 2), (C('bone_mass') + '|axis=y', 1))
    # stepped plinth
    for k, (r, h) in enumerate(((40, 4), (34, 4), (28, 6))):
        y0 = G + 1 + sum(hh for _, hh in ((40, 4), (34, 4), (28, 6))[:k])
        for x in range(56 - r, 56 + r + 1):
            for z in range(60 - r, 60 + r + 1):
                for yy in range(y0, y0 + h):
                    t.put(x, yy, z, C('ivorite_bricks') if yy == y0 + h - 1 else C('ivorite'))
        S.ring_trim(t, 56 - r, 60 - r, 56 + r, 60 + r, y0 + h - 1, C('ivorite_brick'), 'top')
    P = G + 14                                    # top course of the plinth
    # the throne: dark nightstone seat and back with gilded edges and pinnacles, so the ivory figure reads against it
    cx, cz = 56, 62
    NS = mix((C('polished_nightstone'), 5), (C('nightstone'), 2), (C('gilded_nightstone'), 1))
    for x in range(cx - 17, cx + 18):
        for z in range(cz - 16, cz + 7):
            for yy in range(P + 1, P + 13):
                t.put(x, yy, z, pick(t, NS))
        for z in range(cz - 19, cz - 13):
            for yy in range(P + 13, P + 44):
                t.put(x, yy, z, pick(t, NS) if abs(x - cx) < 16 and yy < P + 43 else C('gilded_nightstone'))
    for side in (-1, 1):
        for yy in range(P + 13, P + 20):
            for z in range(cz - 13, cz + 7):
                for x in (cx + side * 16, cx + side * 17):
                    t.put(x, yy, z, C('gilded_nightstone') if yy == P + 19 else pick(t, NS))
        for yy in range(P + 44, P + 54):
            t.put(cx + side * 17, yy, cz - 16, C('polished_nightstone') if yy < P + 52 else C('pale_crystal_block'))
    for x in range(cx - 14, cx + 15, 4):
        t.put(x, P + 44, cz - 16, C('ivorite_brick_wall') if False else C('pale_crystal_block'))
    # the figure, ivory
    for side in (-1, 1):
        ellipsoid(t, cx + side * 6, P + 16, cz - 1, 4.5, 4, 10, IV)                   # thighs on the seat
        ellipsoid(t, cx + side * 6, P + 8, cz + 10, 4, 8, 4, IV)                      # shins
        ellipsoid(t, cx + side * 6, P + 2, cz + 13, 4, 2, 6, IV)                      # feet
        ellipsoid(t, cx + side * 14, P + 30, cz - 7, 4, 7, 4, IV)                     # upper arms
        ellipsoid(t, cx + side * 9, P + 24, cz + 4, 3, 3, 8, IV)                      # forearms reaching to the hilt
        # wings sweeping out and up behind the throne
        for k in range(26):
            for f_ in range(9):
                x = cx + side * (14 + k)
                y = P + 34 + k // 2 - f_ * 2 + (k * k) // 60
                z = cz - 22 - k // 5
                if y > P + 12:
                    t.put(x, y, z, C('bone_mass') + '|axis=y' if f_ % 2 else C('ivorite'))
                    if f_ == 8 or k == 25:
                        t.put(x, y - 1, z, C('ivorite_bricks'))
    ellipsoid(t, cx, P + 30, cz - 7, 11, 13, 7, IV, hollow=True)                    # torso: the hollow reliquary
    ellipsoid(t, cx, P + 18, cz + 1, 12, 4, 9, IV)                                  # robe over the lap
    ellipsoid(t, cx, P + 46, cz - 7, 6, 7, 6, IV)                                   # head
    for x in range(cx - 5, cx + 6):
        t.put(x, P + 47, cz - 1, C('polished_nightstone'))                           # blindfold
    for i in range(12):
        a = i / 12 * math.tau
        x, z = cx + round(math.cos(a) * 5), cz - 7 + round(math.sin(a) * 5)
        for k in range(2 + (i % 2) * 3):
            t.put(x, P + 52 + k, z, C('gilded_nightstone') if k == 0 else C('pale_crystal_block'))
    # the great sword planted between the feet, hands on the pommel
    for yy in range(P + 1, P + 26):
        for o in (-1, 0, 1):
            t.put(cx + o, yy, cz + 13, C('polished_nightstone') if o else C('gilded_nightstone'))
    for x in range(cx - 5, cx + 6):
        t.put(x, P + 22, cz + 13, C('gilded_nightstone'))
    ellipsoid(t, cx, P + 27, cz + 12, 3.5, 2.5, 3, IV)
    t.put(cx, P + 30, cz + 13, C('pale_crystal_block'))
    # phase 12: the three-wide blade filled the whole alley between the feet (x cx - 1 .. cx + 1) and the toes touch it at cx +- 2, so the door in the seat front could not be
    # reached: a notch in each toe leaves a way round the blade, one block wide on each side
    for o in (-2, 2):
        t.air(cx + o, P + 1, cz + 13, cx + o, P + 4, cz + 13)
    # inner stair: a door in the seat front, a spiral up into the reliquary
    t.air(cx - 1, P + 1, cz - 4, cx + 1, P + 4, cz + 8)          # phase 12: it stopped at cz - 2, one block of seat wall short of the stair room (cz - 4)
    for z in range(cz - 2, cz + 9):
        for x in (cx - 1, cx, cx + 1):
            t.put(x, P, z, C('polished_nightstone'))
    for x in range(cx - 3, cx + 4):
        for z in range(cz - 10, cz - 3):
            for yy in range(P + 1, P + 30):
                t.put(x, yy, z, 'air')
    for yy in range(P + 1, P + 27):
        t.put(cx, yy, cz - 7, C('bone_mass') + '|axis=y')
    cells = t.rect_cells(cx - 2, cz - 9, cx + 2, cz - 5)
    i0 = cells.index((cx, cz - 5)) if (cx, cz - 5) in cells else 0
    t.spiral(cells[i0:] + cells[:i0], P + 1, P + 26, C('ivorite_brick'), support=C('ivorite_bricks'), clear=3)
    ordered = cells[i0:] + cells[:i0]
    # phase 12: the floor of the reliquary was laid over every air cell at P + 26, including the headroom of the last three steps of the stair (they clear three blocks above
    # each step), so nobody could climb the last three blocks to the chests: the cells of those steps stay open
    keep = {ordered[(yy - (P + 1)) % len(ordered)] for yy in (P + 23, P + 24, P + 25)}
    for x in range(cx - 7, cx + 8):
        for z in range(cz - 12, cz - 1):
            if (x, z) in keep:
                continue
            if t.at(x, P + 26, z) == 'air' and math.hypot((x - cx) / 8, (z - cz + 7) / 5) < 1:
                t.put(x, P + 26, z, C('polished_nightstone'))
    for x, z in ((cx - 5, cz - 8), (cx + 5, cz - 8), (cx, cz - 11)):
        t.loot(x, P + 27, z, 3, 'south')
    t.put(cx + 3, P + 27, cz - 5, st(C('treasure_pile'), facing='south'))
    t.put(cx - 3, P + 27, cz - 5, C('pale_crystal_block'))
    # approach: an avenue of kneeling statues and braziers up the plinth steps
    for z in range(100, 112):
        for x in range(52, 61):
            t.put(x, G, z, C('polished_nightstone'))
    for k in range(14):
        z = 100 - k
        for x in range(52, 61):
            t.put(x, G + 1 + k, z, stairs(C('ivorite_brick'), 'north'))
            for h in range(1, 4):
                t.put(x, G + 2 + k + h - 1, z, 'air') if t.at(x, G + 2 + k + h - 1, z) not in (None,) else None
    for z in range(104, 112, 4):
        for x in (48, 64):
            S.statue(t, x, G + 1, z, 'west' if x > 56 else 'east', C('ivorite'), C('ivorite_bricks'), C('ivorite_bricks'))
    for x, z in ((52, 86), (60, 86), (40, 40), (72, 40)):
        t.put(x, P + 1, z, th['fire'])
    # tomb halls inside the plinth and the sepulchre beneath
    TY = G + 1
    R = dungeon(t, th, {'w_tombs': (20, TY, 40, 44, TY + 9, 76, 'crypt|ossuary|ritual'), 'e_tombs': (68, TY, 40, 92, TY + 9, 76, 'crypt|puzzle|treasury'),
                        'library': (44, TY, 26, 68, TY + 9, 40, 'library|lab'), 'vault': (40, TY - 22, 82, 72, TY - 14, 98, 'vault')},
                [('w_tombs', 'library'), ('library', 'e_tombs', 3)], deco=False)
    tunnel(t, [(56, 92), (56, 78), (44, 78), (44, 70)], TY, th) if False else None
    tunnel(t, [(56, 98), (56, 86), (32, 86), (32, 76)], TY, th)
    door_to(t, R['w_tombs'], 32, 76, th)
    for o in (-1, 0, 1):
        for yy in range(TY + 1, TY + 5):
            t.put(56 + o, yy, 98, 'air'); t.put(56 + o, yy, 99, 'air')
    SY = TY - 22  # Keep both the arena floor and its foundation inside the template.
    boss_arena(t, 56, SY, 60, 19, 15, th, 0, 'south', shape='round', floor2=C('polished_nightstone'))
    stair_tunnel(t, 80, 40, 'south', TY, SY, 0, th) if False else None
    exit_shaft(t, 98, 58, SY, TY, th, 'west') if False else None
    spiral_shaft(t, 80, 33, SY + 1, TY, th, 3, 'south')
    for o in (-1, 0, 1):
        for yy in range(TY + 1, TY + 4):
            t.put(80 + o, yy, 37, 'air')
    shaft_landing(t, 80, 33, TY, th, 3, 'south')          # phase 12: the last step of the stair ended beside a trench, the ring row of the shaft had no floor
    tunnel(t, [(80, 38), (80, 40)], TY, th)
    door_to(t, R['e_tombs'], 80, 40, th)
    tunnel(t, [(80, 29), (80, 22), (56, 22), (56, 41)], SY, th)
    gate(t, 56, 60, SY, 19, 'north', th)
    gate(t, 56, 60, SY, 19, 'south', th)
    tunnel(t, [(56, 78), (56, 82)], SY, th)
    for o in (-1, 0, 1):
        for yy in range(SY + 1, SY + 5):
            t.put(56 + o, yy, 82, 'air')
    t.put(56, SY, 82, th['trim'])
    finish(t, R, th)
    deco_vault(t, R['vault'], th, 3, 5)
    for x, z in ((30, 30), (84, 30), (30, 96), (84, 96)):
        t.spawn(x, G + 1, z)
    shell(t, mix((C('ivorite'), 3), (C('pale_loam'), 1)), G)
    t.views = [('a_sepulchre', (30, 30, 82, 104), SY + 10, 0), ('b_tombs', (16, 22, 96, 80), TY + 6, 0)]
    return t


reg(ivory_colossus, 'gehena', S.GEH('ivory_wastes', 'mirror_lakes'), terrain='beard_thin', faction='neutral', gehena_kit='ivory_wastes', cuts=(4, 26, 50, 80))


def glacial_catacombs():
    """The Glacier's Throat: catacombs frozen into the ice of the Glacier of Sorrow. Three levels of crypts,
    cells and libraries ring an ice chasm crossed by bridges; at its floor, under falling snow, Hrodulf
    waits in the frozen arena. A spiral climbs from the vault back to the ice."""
    th = TH['glacial']
    G = 60
    t = DT('glacial_catacombs', 134, 90, 140, G, 12301, th)
    L1, L2, L3 = G - 16, G - 32, G - 48
    cx, cz, CR = 65, 65, 19
    rooms = {
        'n': (50, L1, 14, 80, L1 + 8, 38, 'crypt|ritual'), 's': (50, L1, 92, 80, L1 + 8, 116, 'ossuary|kitchen'),
        'w': (12, L1, 50, 36, L1 + 8, 80, 'library|lab'), 'e': (94, L1, 50, 118, L1 + 8, 80, 'prison|torture'),
        'nw2': (12, L2, 10, 40, L2 + 8, 30, 'torture|puzzle'), 'ne2': (88, L2, 12, 118, L2 + 8, 38, 'barracks|kitchen'),
        'w2': (12, L2, 54, 30, L2 + 8, 76, 'chapel|ritual'), 'e2': (100, L2, 54, 118, L2 + 8, 76, 'library|collapsed'),
        'sw2': (12, L2, 90, 42, L2 + 8, 118, 'crypt|ossuary'), 'se2': (88, L2, 90, 118, L2 + 8, 118, 'crypt|treasury'),
        's3': (44, L3, 98, 70, L3 + 8, 122, 'guard#6'), 'vault': (100, L3, 54, 122, L3 + 8, 76, 'vault'),
    }
    R = {k: Room(*v) for k, v in rooms.items()}
    for r in R.values():
        build_room(t, r, th)
    # the chasm: an ice well from the arena floor to above level 1
    for x in range(cx - CR - 3, cx + CR + 4):
        for z in range(cz - CR - 3, cz + CR + 4):
            d = math.hypot(x - cx, z - cz)
            for y in range(L3 + 1, L1 + 12):
                if d <= CR:
                    t.put(x, y, z, 'air')
                elif d <= CR + 2.5:
                    t.put(x, y, z, C('packed_sorrow_ice') if (y + x) % 5 else C('rimeslate_bricks'))
    boss_arena(t, cx, L3, cz, 17, 12, th, 2, 'south', shape='round', sky=True, floor2=C('wailing_ice'))
    for l in [('n', 's'), ('w', 'e'), ('w2', 'e2'), ('nw2', 'ne2'), ('sw2', 'se2'), ('nw2', 'w2'), ('w2', 'sw2'), ('ne2', 'e2'), ('e2', 'se2'),
              ('n', 'w', 2), ('s', 'e', 2)]:
        link(t, R[l[0]], R[l[1]], th, traps=l[2] if len(l) > 2 else 0)
    # bridge railings over the chasm
    for (x, y, z), k in list(t.b.items()):
        if y in (L1 + 1, L2 + 1) and k == 'air' and math.hypot(x - cx, z - cz) < CR and full_cube(t.at(x, y - 1, z) or 'air'):
            if any(t.at(x + dx, y - 1, z + dz) == 'air' for dx, dz in DIRS.values()):
                t.put(x, y, z, C('rimeslate_brick_wall'))
    # descents
    # phase 12: the descent started in the same place as the corridor from the north hall to the west hall and its headroom cut the corridor's floor for four cells (one chest was
    # on the far side of the hole); the flight now runs a few blocks further west
    stair_tunnel(t, 16, 50, 'north', L1, L2, 20, th)
    door_to(t, R['w'], 16, 50, th)
    door_to(t, R['nw2'], 16, 30, th)
    stair_tunnel(t, 88, 104, 'west', L2, L3, 18, th)
    door_to(t, R['se2'], 88, 104, th)
    door_to(t, R['s3'], 70, 104, th)
    gate(t, cx, cz, L3, 17, 'south', th) if False else None
    tunnel(t, [(cx, cz + CR - 1), (cx, 98)], L3, th)
    door_to(t, R['s3'], cx, 98, th)
    tunnel(t, [(cx + CR - 1, cz), (100, cz)], L3, th)
    door_to(t, R['vault'], 100, cz, th)
    exit_shaft(t, 128, cz, L3, G, th, 'west')
    tunnel(t, [(124, cz), (122, cz)], L3, th)
    door_to(t, R['vault'], 122, cz, th)
    # surface: a frozen ziggurat over the stair down to the southern ossuary
    gehena_ground(t, 65, 126, 30, 13, G, mix((C('rime_snow_block'), 5), (C('packed_sorrow_ice'), 1), (C('rimeslate'), 1)), C('rimeslate'), 6, 3)
    for k, r in enumerate((11, 8, 5)):
        for x in range(65 - r - 3, 65 + r + 4):
            for z in range(128 - r, 128 + r + 1):
                for yy in range(G + 1 + k * 4, G + 5 + k * 4):
                    t.put(x, yy, z, C('rimeslate_bricks') if (yy + x) % 6 else C('rime_crystal_block'))
    for x in range(63, 68):
        for yy in range(G + 1, G + 7):
            for z in range(116, 140):
                if yy - G < 6:
                    t.put(x, yy, z, 'air') if 63 < x < 67 else None
    stair_tunnel(t, 65, 136, 'north', G, L1, 20, th)
    door_to(t, R['s'], 65, 116, th)
    for x in (60, 70):
        t.put(x, G + 1, 138, th['fire'])
    exit_hut(t, 128, cz, G, th, landing=True)
    finish(t, R, th)
    deco_vault(t, R['vault'], th, 3, 5)
    # ice dressing: icicles under every ceiling, snow drifts on floors, frozen pools
    for r in R.values():
        drip(t, r.inner(), r.y1 + 2, r.y2 - 1, C('ice_stalactite'), 6)
    drip(t, (cx - CR, cz - CR, cx + CR, cz + CR), L3 + 4, L1 + 11, C('ice_stalactite'), 30)
    for (x, y, z), k in list(t.b.items()):
        if k == 'water':
            t.b[(x, y, z)] = C('sorrow_ice')
    shell(t, mix((C('rimeslate'), 3), (C('packed_sorrow_ice'), 1)), G)
    t.views = [('a_chasm', (cx - 24, cz - 24, cx + 24, cz + 24), L2 + 6, 0), ('b_level1', (8, 8, 122, 122), L1 + 5, 0)]
    return t


reg(glacial_catacombs, 'gehena', S.GEH('glacier_of_sorrow', 'frozen_catacombs'), mode='deep', terrain='none', faction='werewolf',
    gehena_kit='glacier_of_sorrow', cuts=(16, 32, 48, 64))


# ---------------------------------------------------------------- Bjornheim mead hall (tools/bjorn_hall.py)
def bjornheim_mead_hall():
    """The great mead hall of the Bjornheim Hold: palisaded steading, dragon-prow longhall, side halls and, beneath the
    dais, the bear pit where Jarl Bjarnulf wakes. The builder lives in tools/bjorn_hall.py."""
    import bjorn_hall
    return bjorn_hall.build(sys.modules[__name__])


reg(bjornheim_mead_hall, 'overworld', ['minecraft:taiga', 'minecraft:snowy_taiga', 'minecraft:old_growth_pine_taiga', 'minecraft:old_growth_spruce_taiga',
                                       'minecraft:grove', 'minecraft:snowy_slopes', 'minecraft:windswept_hills', 'minecraft:windswept_forest'],
    terrain='beard_thin', group='bjornheim_mead_hall', faction='bjorn', cuts=(9, 12, 24, 34))


# ================================================================ room kit, second pass: variants, dressing, murals, new rooms
# Every builder runs VARIANTS times. Variant 0 fixes every room; later variants re-roll the kind (from
# the "a|b|c" alternatives) and the furnishing of each room that lies wholly inside one jigsaw piece,
# so the pieces of different variants still meet seamlessly and each piece's pool can pick any variant.
VARIANTS = 3
CTX = dict(v=0, grid=None)
HOUSE = {'catacomb': ('vesper', 'strigoi'), 'cathedral': ('vesper', 'vesper'), 'vampire': ('vesper', 'vesper'), 'hunter': ('dawn', 'dawn'),
         'asylum': ('dawn', 'arcanum'), 'abbey': ('dawn', 'dawn'), 'mine': ('dawn', 'gunwarden'), 'den': ('frost', 'moonhowl'),
         'fort': ('dawn', 'gunwarden'), 'colosseum': ('frost', 'bloodmaw'), 'blood': ('vesper', 'vesper'), 'bone': ('vesper', 'draugr'),
         'forge': ('dawn', 'gunwarden'), 'void': ('vesper', 'lilin'), 'flesh': ('vesper', 'strigoi'), 'ivory': ('frost', 'draugr'),
         'glacial': ('frost', 'frost')}
CRACK = {'stone_bricks': ['cracked_stone_bricks', 'mossy_stone_bricks'], 'deepslate_bricks': ['cracked_deepslate_bricks'],
         'deepslate_tiles': ['cracked_deepslate_tiles'], 'polished_blackstone_bricks': ['cracked_polished_blackstone_bricks'],
         'nether_bricks': ['cracked_nether_bricks'], 'cobblestone': ['mossy_cobblestone'], 'bricks': ['mud_bricks', 'packed_mud'],
         'end_stone_bricks': ['end_stone'], 'sandstone': ['smooth_sandstone'], 'tuff_bricks': ['tuff']}
# extra glow (floor and wall plants or crystals) and colour-matched light per theme
GLOW = {'catacomb': [C('lantern_fungus'), 'glow_lichen|down=true'], 'den': [C('lantern_fungus'), 'glow_lichen|down=true'],
        'mine': ['glow_lichen|down=true'], 'abbey': ['glow_lichen|down=true', C('lantern_fungus')],
        'flesh': [C('vein_crystal') + '|facing=up', C('thornglow_bulb')], 'ivory': [C('pale_crystal') + '|facing=up'],
        'glacial': [C('rime_crystal') + '|facing=up'], 'void': ['amethyst_cluster|facing=up'], 'blood': [C('vein_crystal') + '|facing=up'],
        'bone': ['soul_campfire|lit=true'], 'forge': [C('ember_crystal') + '|facing=up']}
MURAL = {   # glass for the mural field (A), its accent (B), light colour (C) and the light behind it
    'catacomb': ('purple_stained_glass', 'black_stained_glass', 'lime_stained_glass', 'verdant_froglight'),
    'cathedral': ('red_stained_glass', 'black_stained_glass', 'orange_stained_glass', 'ochre_froglight'),
    'vampire': ('red_stained_glass', 'black_stained_glass', 'magenta_stained_glass', 'ochre_froglight'),
    'hunter': ('yellow_stained_glass', 'white_stained_glass', 'orange_stained_glass', 'ochre_froglight'),
    'asylum': ('light_gray_stained_glass', 'black_stained_glass', 'lime_stained_glass', 'verdant_froglight'),
    'abbey': ('green_stained_glass', 'white_stained_glass', 'cyan_stained_glass', 'verdant_froglight'),
    'den': ('light_blue_stained_glass', 'white_stained_glass', 'cyan_stained_glass', 'pearlescent_froglight'),
    'colosseum': ('orange_stained_glass', 'brown_stained_glass', 'yellow_stained_glass', 'ochre_froglight'),
    'blood': ('red_stained_glass', 'black_stained_glass', 'orange_stained_glass', 'shroomlight'),
    'bone': ('cyan_stained_glass', 'white_stained_glass', 'light_blue_stained_glass', 'pearlescent_froglight'),
    'forge': ('orange_stained_glass', 'black_stained_glass', 'yellow_stained_glass', 'shroomlight'),
    'void': ('magenta_stained_glass', 'black_stained_glass', 'purple_stained_glass', 'pearlescent_froglight'),
    'flesh': (C('vesper_stained_glass'), C('strigoi_stained_glass'), C('vesper_stained_glass'), C('vein_crystal_block')),
    'ivory': (C('frost_stained_glass'), C('draugr_stained_glass'), C('frost_stained_glass'), C('pale_crystal_block')),
    'glacial': (C('frost_stained_glass'), C('moonhowl_stained_glass'), C('frost_stained_glass'), C('rime_crystal_block')),
}
MURAL['mine'] = MURAL['hunter']
MURAL['fort'] = MURAL['hunter']
MOTIFS = {
    'skull': ["..EEEEE..", ".EEEEEEE.", "EEEEEEEEE", "EDDEEEDDE", "EDDEEEDDE", "EEEEDEEEE", ".EEEEEEE.", "..EDEDE..", "..EEEEE.."],
    'bat': ["..D...D..", ".DD...DD.", "DDDD.DDDD", "DDDDDDDDD", "DDDCDCDDD", ".DDDDDDD.", "..DD.DD..", "...D.D...", "....B...."],
    'eye': [".........", "..CCCCC..", ".CEEEEEC.", "CEEDDDEEC", "CEDDCDDEC", "CEEDDDEEC", ".CEEEEEC.", "..CCCCC..", "........."],
    'moon': ["...EEE...", "..EE.....", ".EE......", ".EE...C..", ".EE......", ".EE......", "..EE.....", "...EEE...", "........."],
    'sun': ["....C....", ".C..C..C.", "..CBBBC..", ".CBBEBBC.", "CCBEEEBCC", ".CBBEBBC.", "..CBBBC..", ".C..C..C.", "....C...."],
    'chalice': [".........", ".CCCCCCC.", ".CEEEEEC.", "..CEEEC..", "...CEC...", "....C....", "....C....", "...CCC...", "..CCCCC.."],
    'flame': ["....C....", "...CC....", "...CCC...", "..CCEC...", "..CEECC..", ".CCEECC..", ".CEEEEC..", "..CEEC...", "...CC...."],
    'wolf': ["B.......B", "BB.....BB", "BBB...BBB", "BBBBBBBBB", "BCBBBBBCB", "BBBBBBBBB", ".BBBDBBB.", "..BBBBB..", "...BBB..."],
    'key': ["...CCC...", "..C...C..", "..C...C..", "...CCC...", "....C....", "....C....", "....CC...", "....C....", "....CC..."],
    'swords': ["E.......E", ".E.....E.", "..E...E..", "...E.E...", "....B....", "...D.D...", "..D...D..", ".D.....D.", "D.......D"],
}
THEME_MOTIFS = {'catacomb': ['skull', 'eye', 'key'], 'cathedral': ['chalice', 'bat', 'sun'], 'vampire': ['bat', 'chalice', 'eye'],
                'hunter': ['sun', 'swords', 'flame'], 'asylum': ['eye', 'key', 'skull'], 'abbey': ['sun', 'chalice', 'moon'],
                'den': ['wolf', 'moon', 'swords'], 'colosseum': ['wolf', 'swords', 'sun'], 'blood': ['chalice', 'bat', 'flame'],
                'bone': ['skull', 'moon', 'eye'], 'forge': ['flame', 'swords', 'key'], 'void': ['eye', 'moon', 'key'], 'mine': ['key', 'sun'],
                'fort': ['swords', 'sun'], 'flesh': ['eye', 'chalice', 'skull'], 'ivory': ['skull', 'moon', 'chalice'], 'glacial': ['moon', 'wolf', 'skull']}


def theme_key(th):
    return th.get('key', 'catacomb')


for _k, _v in list(TH.items()):
    _v.setdefault('key', _k)


def rkey(r):
    return (r.x1 * 73856093) ^ (r.y1 * 19349663) ^ (r.z1 * 83492791) ^ (r.x2 * 2654435761) ^ (r.z2 * 40503)


def contained(r, below=2):
    g = CTX['grid']
    if g is None:
        return False
    ts = g
    for lo, hi, s in ((r.x1, r.x2, ts[0]), (r.y1 - below, r.y2, ts[1]), (r.z1, r.z2, ts[2])):
        if max(lo, 0) // s != hi // s:
            return False
    return True


def room_rng(r):
    v = CTX['v'] if contained(r) else 0
    return random.Random(rkey(r) + v * 7919)


def room_kind(r):
    alts = r.kind.split('|')
    if len(alts) == 1:
        return alts[0]
    if not contained(r):
        return alts[0]
    return alts[CTX['v'] % len(alts)]


def mural(t, axis, fixed, cu, y0, out, th, motif=None):
    """A lancet of 9 x 13 stained glass in the wall plane (axis x: along x at z=fixed), lit by a row of
    light blocks behind it (out: +1/-1, the side away from the room)."""
    key = theme_key(th)
    A, B, Cc, light = MURAL.get(key, MURAL['catacomb'])
    motif = MOTIFS[motif or THEME_MOTIFS.get(key, ['skull'])[0]]
    half = [0, 1, 2, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4]
    for r in range(13):
        for c in range(9):
            dx = abs(c - 4)
            if dx > half[r]:
                continue
            ch = 'B' if dx == half[r] or r == 12 else 'C' if r == 11 else 'A'
            if 2 <= r <= 10:
                m = motif[r - 2][c]
                if m != '.' and ch == 'A':
                    ch = m
            k = {'A': A, 'B': B, 'C': Cc, 'D': 'black_stained_glass', 'E': 'white_stained_glass'}[ch]
            u, y = cu + c - 4, y0 + 12 - r
            p = (u, y, fixed) if axis == 'x' else (fixed, y, u)
            t.put(*p, k)
            q = (u, y, fixed + out) if axis == 'x' else (fixed + out, y, u)
            if t.at(*q) is None or full_cube(t.at(*q) or 'air'):
                t.put(*q, light)


def wall_mural(t, r, th):
    """Pick the longest wall of a tall room (deterministically) for a mural behind the room's focus."""
    x1, z1, x2, z2 = r.inner()
    if r.y2 - r.y1 < 15:
        return False
    h = rkey(r) & 0xffff
    opts = []
    if x2 - x1 >= 10:
        cu = (x1 + x2) // 2
        opts += [('x', r.z1, cu, -1), ('x', r.z2, cu, 1)]
    if z2 - z1 >= 10:
        cu = (z1 + z2) // 2
        opts += [('z', r.x1, cu, -1), ('z', r.x2, cu, 1)]
    for i in range(len(opts)):
        axis, fixed, cu, out = opts[(h + i) % len(opts)]
        # keep doors clear of the window
        if any(abs((d[0] if axis == 'x' else d[1]) - cu) < 6 and (d[1] if axis == 'x' else d[0]) == fixed for d in r.doors):
            continue
        motifs = THEME_MOTIFS.get(theme_key(th), ['skull'])
        mural(t, axis, fixed, cu, r.y1 + 2, out, th, motifs[h % len(motifs)])
        return True
    return False


def weather(t, r, th, crack=.18, chains=3, moss=.05):
    """Age a room: cracked and mossy courses, hanging chains, rubble in a corner, lichen and cobwebs."""
    for x in range(r.x1, r.x2 + 1):
        for z in range(r.z1, r.z2 + 1):
            if not (x in (r.x1, r.x2) or z in (r.z1, r.z2)):
                continue
            for y in range(r.y1 + 1, r.y2):
                k = t.at(x, y, z)
                if k and k in CRACK and t.r.random() < crack:
                    t.put(x, y, z, t.r.choice(CRACK[k]))
    x1, z1, x2, z2 = r.inner()
    for i in range(chains):
        x, z = t.r.randint(x1 + 1, max(x1 + 1, x2 - 1)), t.r.randint(z1 + 1, max(z1 + 1, z2 - 1))
        if t.at(x, r.y2 - 1, z) == 'air' and not r.near_door(x, z, 2):
            n_ = t.r.randint(1, max(1, (r.y2 - r.y1) // 2 - 1))
            for k in range(n_):
                if t.at(x, r.y2 - 1 - k, z) == 'air':
                    t.put(x, r.y2 - 1 - k, z, 'iron_chain')
            if t.r.random() < .4 and t.at(x, r.y2 - 1 - n_, z) == 'air':
                t.put(x, r.y2 - 1 - n_, z, st(C('meat_hook'), facing='north') if t.r.random() < .5 else th['light'])
    cx, cz = t.r.choice([(x1, z1), (x2, z1), (x1, z2), (x2, z2)])
    if not r.near_door(cx, cz, 3):
        sb = stair_base(th['trim']) or 'stone_brick'
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                x, z = cx + dx, cz + dz
                if floor_ok(t, x, r.y1 + 1, z) and t.r.random() < .7:
                    t.put(x, r.y1 + 1, z, t.r.choice([pick(t, th['wall']), slab(sb), 'gravel', stairs(sb, t.r.choice(list(DIRS)))]))
    for i in range(int((x2 - x1 + z2 - z1) * moss * 4)):
        x, z = t.r.randint(x1, x2), t.r.randint(z1, z2)
        y = t.r.randint(r.y1 + 1, r.y2 - 1)
        if t.at(x, y, z) == 'air':
            for d, (dx, dz) in DIRS.items():
                if full_cube(t.at(x + dx, y, z + dz) or 'air'):
                    t.put(x, y, z, f'glow_lichen|{d}=true' if th.get('key') in ('catacomb', 'den', 'mine', 'abbey') else 'cobweb')
                    break


def light_room(t, r, th):
    """Colour-matched light: sconces on the walls at head height, standing candles, glow plants."""
    house, line = HOUSE.get(theme_key(th), ('vesper', 'vesper'))
    y = r.y1 + 3
    n_ = 0
    for x, z, d in wall_cells(t, r, 2):
        if n_ >= max(2, (r.x2 - r.x1 + r.z2 - r.z1) // 8):
            break
        if t.at(x, y, z) == 'air' and t.at(x, y - 1, z) == 'air' and full_cube(t.at(x + DIRS[d][0], y, z + DIRS[d][1]) or 'air'):
            t.put(x, y, z, st(C(house + '_sconce'), facing=OPP[d]))
            n_ += 1
    glow = GLOW.get(theme_key(th))
    if glow:
        x1, z1, x2, z2 = r.inner()
        for i in range(4):
            x, z = t.r.choice([(x1, t.r.randint(z1, z2)), (x2, t.r.randint(z1, z2)), (t.r.randint(x1, x2), z1), (t.r.randint(x1, x2), z2)])
            if floor_ok(t, x, r.y1 + 1, z) and not r.near_door(x, z, 2):
                g = t.r.choice(glow)
                if 'lichen' in g:
                    continue
                t.put(x, r.y1 + 1, z, g)


def banners(t, r, th, n_=2):
    house, line = HOUSE.get(theme_key(th), ('vesper', 'vesper'))
    for x, z, d in wall_cells(t, r, 3)[:n_ * 3]:
        if n_ <= 0:
            break
        if t.at(x, r.y1 + 3, z) == 'air' and t.at(x, r.y1 + 2, z) == 'air':
            t.put(x, r.y1 + 3, z, st(C(line + '_banner'), facing=OPP[d]))
            n_ -= 1


def cluster(t, r, th, n_=2, elite=False):
    mobs = th.get('elite', th['mobs']) if elite else th['mobs']
    for x, z in spots(t, r, n_, 2, spread=4):
        t.spawn(x, r.y1 + 1, z, mobs, count=1 if elite else 3, near=2 if elite else 5)


# ---------------------------------------------------------------- signs: readable clues (plain-string text components in the block entity)
def secret_hint(t, x, y, z, facing):
    """The functional sign beside a false wall. It is left out where the wall stands among bookcases (a library already reads as a wall of text, and the hint was repeated in
    every dungeon): the cracked block, the dripping blood, the candles and the drag marks in the floor still point at the wall (phase 7, books instead of signs)."""
    shelves = sum(1 for dx in range(-5, 6) for dz in range(-5, 6) for dy in range(0, 3) if 'bookshelf' in (t.at(x + dx, y + dy, z + dz) or ''))
    if shelves >= 6:
        return False
    return wall_sign(t, x, y, z, facing, ['A cold draught', 'creeps from the', 'stone. The dust', 'is trodden here.'])


def wall_sign(t, x, y, z, facing, lines, wood='dark_oak'):
    """A wall sign at the air cell (x, y, z) with its back to the full block behind it; four short lines. False when the spot does not fit."""
    dx, dz = DIRS[facing]
    if t.at(x, y, z) != 'air' or not full_cube(t.at(x - dx, y, z - dz) or 'air'):
        return False
    t.put(x, y, z, f'{wood}_wall_sign|facing={facing}')
    ln = [String(v) for v in (list(lines) + ['', '', '', ''])[:4]]
    side = lambda: Compound(messages=List[String](ln), color=String('white'), has_glowing_text=Byte(0))
    t.tiles[(x, y, z)] = Compound(id=String('minecraft:sign'), is_waxed=Byte(1), front_text=side(),
                                  back_text=Compound(messages=List[String]([String('')] * 4), color=String('black'), has_glowing_text=Byte(0)))
    return True


def room_sign(t, r, lines, walls=('south', 'north', 'east', 'west'), up=1, skip=None, need_floor=True):
    """The first wall of room r (in the order given) with a free spot near its middle, away from doors, for a sign reading `lines`; returns the cell or None."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1 + up
    for w in walls:
        if w in ('north', 'south'):
            zz = z1 if w == 'south' else z2          # a sign on the north wall faces south, the wall behind it is at z1 - 1
            face = 'south' if w == 'south' else 'north'
            zz = z1 if face == 'south' else z2
            span = sorted(range(x1 + 1, x2), key=lambda v: abs(v - (x1 + x2) // 2))
            cells = [(v, zz) for v in span]
        else:
            face = 'east' if w == 'west' else 'west'
            xx = x1 if face == 'east' else x2
            span = sorted(range(z1 + 1, z2), key=lambda v: abs(v - (z1 + z2) // 2))
            cells = [(xx, v) for v in span]
        for x, z in cells:
            if r.near_door(x, z, 2) or (skip and skip(x, z)):
                continue
            if (not need_floor or floor_ok(t, x, y - 1, z)) and wall_sign(t, x, y, z, face, lines):
                return (x, y, z)
    return None


def false_wall(t, r, th, depth=4):
    """Partition the far end of the room into a sealed cache: a false wall of cracked blocks with a
    bloody hand smear and a skull candle as the only clue, a chest and remains inside."""
    x1, z1, x2, z2 = r.inner()
    alongx = (x2 - x1) >= (z2 - z1)
    if (x2 - x1 if alongx else z2 - z1) < depth + 8:
        return False
    rr = t.r
    if alongx:
        wx = x2 - depth
        if any(abs(d[0] - x2) <= depth + 1 for d in r.doors) or any(d[0] == r.x2 for d in r.doors):
            return False
        for z in range(r.z1 + 1, r.z2):
            for y in range(r.y1 + 1, r.y2):
                t.put(wx, y, z, pick(t, th['wall']))
        cz = (z1 + z2) // 2
        t.put(wx, r.y1 + 1, cz, t.r.choice(CRACK.get(pick(t, th['wall']), ['cracked_stone_bricks'])) if False else 'cracked_stone_bricks' if 'stone' in th['wall'][0] else pick(t, th['wall']))
        t.put(wx, r.y1 + 2, cz, pick(t, th['wall']))
        t.put(wx - 1, r.y1 + 2, cz, st(C('blood_drip'), facing='west'))
        secret_hint(t, wx - 1, r.y1 + 2, cz - 1, 'west')
        t.put(wx - 1, r.y1 + 1, cz + 2, st(C('skull_candles'), facing='west')) if floor_ok(t, wx - 1, r.y1 + 1, cz + 2) else None
        for k, blk in ((1, 'coarse_dirt'), (2, 'gravel'), (3, 'coarse_dirt')):   # drag marks in the floor lead to the false wall, a second candle opposite the first
            if floor_ok(t, wx - k, r.y1 + 1, cz):
                t.put(wx - k, r.y1, cz, blk)
        t.put(wx - 1, r.y1 + 1, cz - 2, st(C('skull_candles'), facing='west')) if floor_ok(t, wx - 1, r.y1 + 1, cz - 2) else None
        t.loot(x2, r.y1 + 1, cz, 3, 'west')
        t.put(x2, r.y1 + 1, cz - 2, C('skeleton_remains')) if floor_ok(t, x2, r.y1 + 1, cz - 2) else None
        t.put(wx + 1, r.y1 + 1, cz + 1, st(C('treasure_pile'), facing='west')) if floor_ok(t, wx + 1, r.y1 + 1, cz + 1) else None
    else:
        wz = z2 - depth
        if any(abs(d[1] - z2) <= depth + 1 for d in r.doors) or any(d[1] == r.z2 for d in r.doors):
            return False
        for x in range(r.x1 + 1, r.x2):
            for y in range(r.y1 + 1, r.y2):
                t.put(x, y, wz, pick(t, th['wall']))
        cx = (x1 + x2) // 2
        t.put(cx, r.y1 + 1, wz, 'cracked_stone_bricks' if 'stone' in th['wall'][0] else pick(t, th['wall']))
        t.put(cx, r.y1 + 2, wz - 1, st(C('blood_drip'), facing='north'))
        secret_hint(t, cx - 1, r.y1 + 2, wz - 1, 'north')
        t.put(cx + 2, r.y1 + 1, wz - 1, st(C('skull_candles'), facing='north')) if floor_ok(t, cx + 2, r.y1 + 1, wz - 1) else None
        for k, blk in ((1, 'coarse_dirt'), (2, 'gravel'), (3, 'coarse_dirt')):
            if floor_ok(t, cx, r.y1 + 1, wz - k):
                t.put(cx, r.y1, wz - k, blk)
        t.put(cx - 2, r.y1 + 1, wz - 1, st(C('skull_candles'), facing='north')) if floor_ok(t, cx - 2, r.y1 + 1, wz - 1) else None
        t.loot(cx, r.y1 + 1, z2, 3, 'north')
        t.put(cx - 2, r.y1 + 1, z2, C('skeleton_remains')) if floor_ok(t, cx - 2, r.y1 + 1, z2) else None
    t.stats['secrets'] = t.stats.get('secrets', 0) + 1
    return True


# ---------------------------------------------------------------- new and upgraded rooms
def deco_library2(t, r, th):
    """Library: shelving on every wall (some mouldering), reading nooks with an armchair, desk, candle
    and lectern, a mezzanine with a railing in tall rooms, and a false bookcase hiding a cache."""
    house, line = HOUSE.get(theme_key(th), ('vesper', 'vesper'))
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    secret = false_wall(t, r, th, 3) if t.r.random() < .6 else False
    for x, z, d in wall_cells(t, r, 1):
        if (x + z) % 6 == 0:
            continue
        for yy in range(y, min(r.y2 - 1, y + 4)):
            if t.at(x, yy, z) == 'air':
                t.put(x, yy, z, st(C('cobwebbed_shelf'), facing=OPP[d]) if t.r.random() < .25 else
                      ('chiseled_bookshelf|facing=' + OPP[d]) if t.r.random() < .15 else 'bookshelf')
    # nooks: armchair facing a desk with a candle and a book
    for i, (x, z) in enumerate(spots(t, r, 3, 2, spread=6)):
        f = t.r.choice(list(DIRS))
        dx, dz = DIRS[f]
        if floor_ok(t, x + dx, y, z + dz):
            t.put(x, y, z, st(C(house + '_armchair'), facing=f))
            t.put(x + dx, y, z + dz, st(C(house + '_desk'), facing=OPP[f]))
            t.put(x + dx, y + 1, z + dz, candle('', 2, True)) if t.at(x + dx, y + 1, z + dz) == 'air' else None
            if floor_ok(t, x - dz, y, z + dx):
                t.put(x - dz, y, z + dx, st(C(house + '_runner'), facing=f)) if False else t.put(x - dz, y, z + dx, 'red_carpet' if house == 'vesper' else 'brown_carpet')
    cx, cz = r.c
    if floor_ok(t, cx, y, cz):
        t.put(cx, y, cz, st('lectern', facing='south'))
    if r.y2 - r.y1 >= 10:
        gy = r.y1 + 5
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                edge = min(x - x1, x2 - x, z - z1, z2 - z)
                if edge <= 1 and t.at(x, gy, z) == 'air' and not r.near_door(x, z, 2):
                    t.put(x, gy, z, 'dark_oak_slab|type=top')
                    if edge == 1 and t.at(x, gy + 1, z) == 'air':
                        t.put(x, gy + 1, z, 'dark_oak_fence')
        for yy in range(y, gy + 1):
            if t.at(x1, yy, cz) in ('air', None) or 'slab' in (t.at(x1, yy, cz) or ''):
                t.put(x1, yy, cz, 'ladder|facing=east')
        t.loot(x2 - 1, gy + 1, z1 + 1, 2, 'south') if t.at(x2 - 1, gy + 1, z1 + 1) == 'air' else None
    for x, z in spots(t, r, 1, 2):
        t.loot(x, y, z, 2, 'south')
    for x, z in spots(t, r, 5, 1, spread=4):
        if t.at(x, r.y2 - 1, z) == 'air':
            t.put(x, r.y2 - 1, z, 'cobweb')
    cluster(t, r, th, 1)
    banners(t, r, th, 1)


def deco_treasury(t, r, th):
    """Treasury: an outer hall of trapped chests (each fires the dispenser above it when opened) and a
    vault behind a double iron door opened by the buttons either side; gold, piles and rich chests inside."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    alongx = (x2 - x1) >= (z2 - z1)
    if alongx:
        wx = (x1 + x2) // 2 + 2
        for z in range(r.z1 + 1, r.z2):
            for yy in range(y, r.y2):
                t.put(wx, yy, z, th['trim'] if (z - r.z1) % 3 == 0 else pick(t, th['wall']))
        cz = (z1 + z2) // 2
        for o, hinge in ((0, 'left'), (1, 'right')):
            t.put(wx, y, cz + o, st('iron_door', facing='west', half='lower', hinge=hinge, open=False))
            t.put(wx, y + 1, cz + o, st('iron_door', facing='west', half='upper', hinge=hinge, open=False))
        t.put(wx - 1, y + 1, cz - 1, 'stone_button|face=wall,facing=west')
        t.put(wx + 1, y + 1, cz + 2, 'stone_button|face=wall,facing=east')
        inner = Room(wx, r.y1, r.z1, r.x2, r.y2, r.z2, 'vault')
        outer = Room(r.x1, r.y1, r.z1, wx, r.y2, r.z2, 'trap')
    else:
        wz = (z1 + z2) // 2 + 2
        for x in range(r.x1 + 1, r.x2):
            for yy in range(y, r.y2):
                t.put(x, yy, wz, th['trim'] if (x - r.x1) % 3 == 0 else pick(t, th['wall']))
        cx = (x1 + x2) // 2
        for o, hinge in ((0, 'right'), (1, 'left')):
            t.put(cx + o, y, wz, st('iron_door', facing='north', half='lower', hinge=hinge, open=False))
            t.put(cx + o, y + 1, wz, st('iron_door', facing='north', half='upper', hinge=hinge, open=False))
        t.put(cx - 1, y + 1, wz - 1, 'stone_button|face=wall,facing=north')
        t.put(cx + 2, y + 1, wz + 1, 'stone_button|face=wall,facing=south')
        inner = Room(r.x1, r.y1, wz, r.x2, r.y2, r.z2, 'vault')
        outer = Room(r.x1, r.y1, r.z1, r.x2, r.y2, wz, 'trap')
    inner.doors = r.doors + [(wx, cz), (wx, cz + 1)] if alongx else r.doors + [(cx, wz), (cx + 1, wz)]
    outer.doors = inner.doors
    deco_vault(t, inner, th, 3, 3)
    # trapped chests along the outer walls with dispensers above them
    k = 0
    for x, z, d in wall_cells(t, outer, 1):
        if k >= 3:
            break
        if t.at(x, y + 1, z) == 'air' and floor_ok(t, x + DIRS[OPP[d]][0], y, z + DIRS[OPP[d]][1]):
            t.put(x, y, z, st('trapped_chest', facing=OPP[d], type='single'))
            t.tiles[(x, y, z)] = Compound(id=String('minecraft:trapped_chest'), LootTable=String(n(f'chests/dungeons/{t.id}_rich')))
            t.loot_tiers.add(2)
            t.stats['chests'] += 1
            # the dispenser stands beside the chest (a trapped chest powers every neighbour), never on the lid: a block over the lid keeps it shut
            px, pz = (1, 0) if d in ('north', 'south') else (0, 1)
            side = [(x + a * px, z + a * pz) for a in (1, -1) if t.at(x + a * px, y, z + a * pz) == 'air' and t.at(x + a * px, y - 1, z + a * pz) not in (None, 'air')]
            if side:
                t.dispenser(side[0][0], y, side[0][1], OPP[d], 'arrow')
                t.stats['traps'] += 1
            k += 1
    for x, z in spots(t, outer, 3, 1, spread=3):
        t.put(x, y, z, t.r.choice([C('treasure_pile') + '|facing=north', C('crypt_urn') + '|facing=north', C('skeleton_remains')]))
    cluster(t, outer, th, 1, elite=True)


def deco_lab2(t, r, th):
    """Alchemy laboratory: workbenches of cauldrons and brewing stands, shelves of jars and vials, a
    still on a fire, a dissection table and a spilled reagent pool; a lab chest and a sealed cabinet."""
    house, line = HOUSE.get(theme_key(th), ('vesper', 'vesper'))
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    for i, (x, z, d) in enumerate(wall_cells(t, r, 1)[:16]):
        k = ['water_cauldron|level=3', 'brewing_stand', C('alchemists_bench'), C('druids_cauldron'), 'cauldron',
             'decorated_pot|facing=north,cracked=false,waterlogged=false', C('cobwebbed_shelf') + f'|facing={OPP[d]}', 'brewing_stand'][i % 8]
        t.put(x, y, z, k)
        if i % 3 == 0 and t.at(x, y + 2, z) == 'air':
            t.put(x, y + 2, z, 'spruce_slab|type=top')
            t.put(x, y + 3, z, t.r.choice(['potted_crimson_fungus', 'potted_warped_fungus', 'potted_wither_rose', 'decorated_pot|facing=north,cracked=true,waterlogged=false']))
    cx, cz = r.c
    if floor_ok(t, cx, y, cz) and floor_ok(t, cx + 1, y, cz):
        t.put(cx, y, cz, 'dark_oak_slab|type=top'); t.put(cx + 1, y, cz, 'dark_oak_slab|type=top')
        t.put(cx, y + 1, cz, C('slumped_skeleton') + '|facing=east') if False else t.put(cx, y + 1, cz, C('rib_bones'))
        t.put(cx + 1, y + 1, cz, candle('green', 3, True))
        t.put(cx - 1, y, cz, C('blood_pool')) if floor_ok(t, cx - 1, y, cz) else None
    for x, z in spots(t, r, 2, 2, spread=5):
        t.put(x, y, z, 'campfire|lit=true')
        if t.at(x, y + 1, z) == 'air':
            t.put(x, y + 1, z, 'cauldron')
    for x, z in spots(t, r, 2, 2):
        t.loot(x, y, z, 2, 'south')
    cluster(t, r, th, 2)


def deco_ritual(t, r, th):
    """Ritual chamber: a rune-inlaid circle with the ritual sigil at its heart, a ring of lit candles and
    skull candles, four braziers, a bloodied altar before the room's mural, chained victims on the walls."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    cx, cz = r.c
    R_ = max(2, min(x2 - x1, z2 - z1) // 2 - 2)
    for x in range(cx - R_, cx + R_ + 1):
        for z in range(cz - R_, cz + R_ + 1):
            d = math.hypot(x - cx, z - cz)
            if R_ - .6 < d <= R_ + .4 and t.at(x, y, z) == 'air':
                t.put(x, y - 1, z, C('crypt_rune_floor'))
            if R_ - 1.6 < d <= R_ - .6 and t.at(x, y, z) == 'air' and (x + z) % 2 == 0:
                t.put(x, y, z, candle(t.r.choice(['red', 'black', 'white']), t.r.randint(1, 4), True))
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            t.put(cx + dx, y, cz + dz, st(C('ritual_circle'), facing='north'))
    for dx, dz in ((-R_ - 1, 0), (R_ + 1, 0), (0, -R_ - 1), (0, R_ + 1)):
        if floor_ok(t, cx + dx, y, cz + dz):
            t.put(cx + dx, y, cz + dz, th['fire'])
    for x, z, d in wall_cells(t, r, 1)[:4]:
        if t.at(x, y + 1, z) == 'air':
            t.put(x, y + 1, z, st(C('chained_skeleton'), facing=OPP[d]))
            t.put(x, y, z, C('blood_pool'))
    for x, z, d in wall_cells(t, r, 1)[4:6]:
        t.put(x, y, z, st(C('bloodied_altar'), facing=OPP[d]))
        if t.at(x, y + 1, z) == 'air':
            t.put(x, y + 1, z, st(C('skull_candles'), facing=OPP[d]))
    for x, z in spots(t, r, 1, 1):
        t.loot(x, y, z, 2, 'south')
    cluster(t, r, th, 2)


def deco_kitchen(t, r, th):
    """Kitchen and larder: hearths with smokers and furnaces, a cauldron over a fire, butcher's tables,
    hanging carcasses, barrels and sacks of grain."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    for i, (x, z, d) in enumerate(wall_cells(t, r, 1)[:14]):
        k = [f'smoker|facing={OPP[d]},lit=true', f'furnace|facing={OPP[d]},lit=true', 'barrel|facing=up', 'hay_block', 'barrel|facing=up',
             'water_cauldron|level=2', f'smoker|facing={OPP[d]},lit=false'][i % 7]
        t.put(x, y, z, k)
        if 'barrel' in k and i % 2 == 0:
            t.loot(x, y, z, 1, 'north', barrel=True)
    for x, z in spots(t, r, 4, 2, spread=4):
        t.put(x, y, z, 'spruce_slab|type=top')
        if t.at(x, y + 1, z) == 'air':
            t.put(x, y + 1, z, t.r.choice(['candle|candles=2,lit=true', C('bone_pile') + '|facing=north', C('rib_bones')]))
    for i in range(5):
        x, z = t.r.randint(x1 + 1, x2 - 1), t.r.randint(z1 + 1, z2 - 1)
        if not r.near_door(x, z):
            hang(t, x, y + 2, z, st(C('meat_hook'), facing=t.r.choice(list(DIRS))), r.y2 - r.y1)
            if floor_ok(t, x, y, z):
                t.put(x, y, z, C('spilled_blood'))
    cx, cz = r.c
    if floor_ok(t, cx, y, cz):
        t.put(cx, y, cz, 'campfire|lit=true')
    cluster(t, r, th, 1)


def deco_collapsed(t, r, th):
    """Collapsed gallery: the vault has come down in two places, leaving mounds of rubble and broken
    columns, a fallen chandelier, a buried chest and a narrow way through."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    sb = stair_base(th['trim']) or 'stone_brick'
    for k in range(2):
        cx, cz = t.r.randint(x1 + 3, max(x1 + 3, x2 - 3)), t.r.randint(z1 + 3, max(z1 + 3, z2 - 3))
        if r.near_door(cx, cz, 4):
            continue
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                d = math.hypot(dx, dz)
                x, z = cx + dx, cz + dz
                if not (x1 <= x <= x2 and z1 <= z <= z2) or r.near_door(x, z, 2):
                    continue
                h_ = int(max(0, 3.2 - d))
                for yy in range(y, y + h_):
                    t.put(x, yy, z, t.r.choice([pick(t, th['wall']), 'gravel', 'cobblestone']))
                if t.at(x, y + h_, z) == 'air' and d < 3.5 and t.r.random() < .5:
                    t.put(x, y + h_, z, t.r.choice([slab(sb), stairs(sb, t.r.choice(list(DIRS))), C('bone_pile') + '|facing=north']))
                if d < 2:
                    t.put(x, r.y2, z, 'air')
        t.put(cx, y, cz, st('chest', facing='south', type='single'))
        t.tiles[(cx, y, cz)] = Compound(id=String('minecraft:chest'), LootTable=String(n(f'chests/dungeons/{t.id}_common')))
        t.loot_tiers.add(1)
        t.stats['chests'] += 1
    for x, z in spots(t, r, 3, 1, spread=4):
        t.put(x, y, z, st(C('broken_column'), facing=t.r.choice(list(DIRS))))
    for x, z in spots(t, r, 1, 2):
        t.put(x, y, z, st(C('great_chandelier'), facing='north'))
    room_sign(t, r, ['The roof fell on', 'the last of us.', 'Our pay lies', 'under the stone.'])
    cluster(t, r, th, 1)


def deco_puzzle(t, r, th):
    """The Choosing: four sealed alcoves behind iron doors, each opened by the lever beside it. Three hide
    a trap (an elite spawner, an arrow volley, a lava grate); one holds the reward. The mural over the true
    door matches the room's motif."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    alongx = (x2 - x1) >= (z2 - z1)
    good = t.r.randrange(4)
    if alongx:
        zz = z1 + 3
        if zz >= z2 - 2:
            return deco_hall(t, r, th)
        for x in range(r.x1 + 1, r.x2):
            for yy in range(y, r.y2):
                t.put(x, yy, zz, pick(t, th['wall']))
        xs = [x1 + 2 + i * max(3, (x2 - x1 - 3) // 4) for i in range(4)]
        for i, x in enumerate(xs):
            if x >= x2:
                continue
            t.put(x, y, zz, st('iron_door', facing='south', half='lower', hinge='left', open=False))
            t.put(x, y + 1, zz, st('iron_door', facing='south', half='upper', hinge='left', open=False))
            t.put(x + 1, y + 1, zz + 1, 'lever|face=wall,facing=south,powered=false') if t.at(x + 1, y + 1, zz + 1) == 'air' else None
            t.put(x, y + 3, zz, 'gold_block' if i == good else pick(t, th['wall']))
            inner = (x, zz - 1)
            if i == good:
                t.loot(x, y, zz - 2, 3, 'south')
                t.put(x, y, zz - 1, C('treasure_pile') + '|facing=south')
            elif i % 2:
                t.spawn(x, y, zz - 2, th.get('elite', th['mobs']), count=1, near=2, rng=6)
            else:
                t.put(x, y, zz - 1, 'stone_pressure_plate')
                t.dispenser(x, y, zz - 2, 'south', 'arrow')
                t.stats['traps'] += 1
    else:
        xx = x1 + 3
        if xx >= x2 - 2:
            return deco_hall(t, r, th)
        for z in range(r.z1 + 1, r.z2):
            for yy in range(y, r.y2):
                t.put(xx, yy, z, pick(t, th['wall']))
        zs = [z1 + 2 + i * max(3, (z2 - z1 - 3) // 4) for i in range(4)]
        for i, z in enumerate(zs):
            if z >= z2:
                continue
            t.put(xx, y, z, st('iron_door', facing='east', half='lower', hinge='left', open=False))
            t.put(xx, y + 1, z, st('iron_door', facing='east', half='upper', hinge='left', open=False))
            t.put(xx + 1, y + 1, z + 1, 'lever|face=wall,facing=east,powered=false') if t.at(xx + 1, y + 1, z + 1) == 'air' else None
            t.put(xx, y + 3, z, 'gold_block' if i == good else pick(t, th['wall']))
            if i == good:
                t.loot(xx - 2, y, z, 3, 'east')
                t.put(xx - 1, y, z, C('treasure_pile') + '|facing=east')
            elif i % 2:
                t.spawn(xx - 2, y, z, th.get('elite', th['mobs']), count=1, near=2, rng=6)
            else:
                t.put(xx - 1, y, z, 'stone_pressure_plate')
                t.dispenser(xx - 2, y, z, 'east', 'arrow')
                t.stats['traps'] += 1
    t.stats['puzzles'] = t.stats.get('puzzles', 0) + 1
    # the clue: a plaque facing the four doors says what to look at (the gold over the true lintel) and what the levers cost
    room_sign(t, r, ['Four doors, four', 'levers. Three', 'doors bite. Gold', 'crowns the true.'], walls=('north', 'south') if alongx else ('west', 'east'))
    cluster(t, r, th, 1)


def deco_trap2(t, r, th):
    """Trap corridor: arrow plates along the walls, lava grates (a plate powers the dispenser under the
    floor beside it, which pours lava up through the grate) and a spike pit crossed by a one-block ledge."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    alongx = (x2 - x1) >= (z2 - z1)
    deco_trap(t, r, th, item='arrow' if t.r.random() < .6 else 'fire_charge')
    # lava grates on the approach
    k = 0
    for i in range(30):
        if k >= 2:
            break
        x, z = (t.r.randint(x1 + 2, (x1 + x2) // 2 - 3), t.r.randint(z1 + 1, z2 - 1)) if alongx else (t.r.randint(x1 + 1, x2 - 1), t.r.randint(z1 + 2, (z1 + z2) // 2 - 3))
        nx, nz = (x, z + 1) if alongx else (x + 1, z)
        if floor_ok(t, x, y, z) and floor_ok(t, nx, y, nz) and not r.near_door(x, z, 2):
            t.put(x, y, z, 'stone_pressure_plate')
            t.dispenser(nx, y - 1, nz, 'up', 'lava_bucket')
            t.put(nx, y - 2, nz, pick(t, th['wall']))
            t.stats['traps'] += 1
            k += 1
    # tells: the floor under every plate is cracked, a fallen delver lies before the rift, a plaque warns at the room's end
    for (x, yy, z), kk in list(t.b.items()):
        if kk == 'stone_pressure_plate' and r.x1 < x < r.x2 and r.z1 < z < r.z2 and yy == y and full_cube(t.at(x, y - 1, z) or 'air'):
            t.put(x, y - 1, z, 'cracked_stone_bricks')
    for q in range(40):
        x, z = (t.r.randint(x1 + 1, (x1 + x2) // 2 - 1), t.r.randint(z1, z2)) if alongx else (t.r.randint(x1, x2), t.r.randint(z1 + 1, (z1 + z2) // 2 - 1))
        if floor_ok(t, x, y, z) and not r.near_door(x, z, 2):
            t.put(x, y, z, C('skeleton_remains'))
            break
    room_sign(t, r, ['Mind the cracked', 'stones. The lava', 'rises. One ledge', 'one block wide.'], walls=('south', 'north') if alongx else ('west', 'east'))
    # spike pit beyond the lava rift
    if alongx:
        px1, px2 = (x1 + x2) // 2 + 3, min(x2 - 3, (x1 + x2) // 2 + 6)
        for x in range(px1, px2 + 1):
            for z in range(z1, z2 + 1):
                if z == z1 or r.near_door(x, z, 1):
                    continue
                for yy in range(y - 3, y):
                    t.put(x, yy, z, 'air')
                t.put(x, y - 4, z, pick(t, th['floor']))
                t.put(x, y - 3, z, st(C('sharpened_stake' if (x + z) % 2 else 'stake_bundle'), facing='north'))
    else:
        pz1, pz2 = (z1 + z2) // 2 + 3, min(z2 - 3, (z1 + z2) // 2 + 6)
        for z in range(pz1, pz2 + 1):
            for x in range(x1, x2 + 1):
                if x == x1 or r.near_door(x, z, 1):
                    continue
                for yy in range(y - 3, y):
                    t.put(x, yy, z, 'air')
                t.put(x, y - 4, z, pick(t, th['floor']))
                t.put(x, y - 3, z, st(C('sharpened_stake' if (x + z) % 2 else 'stake_bundle'), facing='north'))


def deco_guard(t, r, th):
    """Guard hall before the arena: racks and banners, braziers, elite guards and, where the dungeon
    has one, a trial lair: a lesser terror that must fall before the way on is safe."""
    x1, z1, x2, z2 = r.inner()
    y = r.y1 + 1
    house, line = HOUSE.get(theme_key(th), ('vesper', 'vesper'))
    for x, z, d in wall_cells(t, r, 1)[:6]:
        t.put(x, y, z, st(C('weapon_rack'), facing=OPP[d]))
    banners(t, r, th, 3)
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        if floor_ok(t, x, y, z):
            t.put(x, y, z, th['fire'])
    cluster(t, r, th, 2, elite=True)
    for x, z, d in wall_cells(t, r)[:2]:
        t.loot(x, y, z, 2, OPP[d])
    if r.trial is not None:
        cx, cz = r.c
        t.put(cx, y - 1, cz, C('crypt_rune_floor'))
        t.lair(cx, y, cz, r.trial)


def deco_crypt2(t, r, th):
    deco_crypt(t, r, th)
    if t.r.random() < .5:
        false_wall(t, r, th, 3)
    for x, z, d in wall_cells(t, r, 1)[:3]:
        if t.at(x, y_ := r.y1 + 1, z) == 'air':
            t.put(x, y_, z, t.r.choice([C('crypt_urn') + f'|facing={OPP[d]}', C('skull_candles') + f'|facing={OPP[d]}']))
    cluster(t, r, th, 1)


def deco_prison2(t, r, th):
    deco_prison(t, r, th)
    cluster(t, r, th, 1)


def deco_ossuary2(t, r, th):
    deco_ossuary(t, r, th)
    for x, z in spots(t, r, 2, 2, spread=5):
        t.put(x, r.y1 + 1, z, st(C('sarcophagus'), facing=t.r.choice(['north', 'east'])))


DECO.update(library=deco_library2, treasury=deco_treasury, lab=deco_lab2, ritual=deco_ritual, kitchen=deco_kitchen, collapsed=deco_collapsed,
            puzzle=deco_puzzle, trap=deco_trap2, guard=deco_guard, crypt=deco_crypt2, prison=deco_prison2, ossuary=deco_ossuary2)
import dungeon_caves as _DC
import dungeon_ring as _DR
import dungeon_dress as _DDR           # rooms with a recipe (tools/rooms.py): hall, barracks, kitchen, lab, chapel, guard, library
_DDR.install(DECO)


# ---------------------------------------------------------------- floors, wainscots and small rose windows
FLOORK = {   # kind -> (field, accent) floor materials, patterned by floor_pattern
    'library': ('dark_oak_planks', 'spruce_planks'), 'lab': ('white_terracotta', 'black_terracotta'), 'kitchen': ('bricks', 'packed_mud'),
    'barracks': ('spruce_planks', 'stripped_spruce_log|axis=x'), 'chapel': ('polished_andesite', 'chiseled_stone_bricks'),
    'treasury': ('polished_blackstone_bricks', 'gilded_blackstone'), 'ritual': ('polished_blackstone', 'chiseled_polished_blackstone'),
    'prison': ('cobblestone', 'mossy_cobblestone'), 'torture': ('cobblestone', 'polished_blackstone'),
}
GEHENA_FLOOR = {'flesh': (C('veinrock_bricks'), C('marrow_block')), 'ivory': (C('ivorite_bricks'), C('polished_nightstone')),
                'glacial': (C('rimeslate_bricks'), C('wailing_ice'))}


def floor_pattern(t, r, th):
    """Lay a designed floor: a herringbone-like field with an accent grid every four blocks, by room kind.
    Gehena rooms keep Noctis materials."""
    key = theme_key(th)
    if r.kind not in FLOORK and r.kind not in ('crypt', 'ossuary', 'hall', 'guard', 'puzzle', 'vault'):
        return
    if key in GEHENA_FLOOR:
        a, b = GEHENA_FLOOR[key]
    elif r.kind in FLOORK:
        a, b = FLOORK[r.kind]
    else:
        a, b = th['trim'], th.get('runner_edge', th['trim'])
    x1, z1, x2, z2 = r.inner()
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            cur = t.at(x, r.y1, z)
            if not cur or not full_cube(cur) or t.at(x, r.y1 + 1, z) not in ('air', None) and 'carpet' in (t.at(x, r.y1 + 1, z) or ''):
                continue
            if cur in (th.get('runner'), th.get('runner_edge')):
                continue
            u, v = x - x1, z - z1
            t.put(x, r.y1, z, b if (u % 4 == 0 and v % 4 == 0) or (u % 4 == 2 and v % 4 == 2) else a)


def wainscot(t, r, th):
    """A plinth course round the walls at floor level and a cornice under the ceiling."""
    tr = th['trim']
    sb = stair_base(tr) or 'stone_brick'
    for x in range(r.x1, r.x2 + 1):
        for z in range(r.z1, r.z2 + 1):
            if x in (r.x1, r.x2) or z in (r.z1, r.z2):
                if full_cube(t.at(x, r.y1 + 1, z) or 'air') and 'glass' not in (t.at(x, r.y1 + 1, z) or ''):
                    t.put(x, r.y1 + 1, z, tr)
    x1, z1, x2, z2 = r.inner()
    lane = {tuple(d) for d in getattr(r, 'doors', [])}   # the cornice never hangs over a stair flight or a doorway (it was the dead-stair cause)
    for x in range(x1, x2 + 1):
        for z, f in ((z1, 'north'), (z2, 'south')):
            if (x, z) not in lane and t.at(x, r.y2 - 1, z) == 'air' and full_cube(t.at(x, r.y2 - 1, z + (-1 if f == 'north' else 1)) or 'air'):
                t.put(x, r.y2 - 1, z, stairs(sb, f, 'top'))
    for z in range(z1, z2 + 1):
        for x, f in ((x1, 'west'), (x2, 'east')):
            if (x, z) not in lane and t.at(x, r.y2 - 1, z) == 'air' and full_cube(t.at(x + (-1 if f == 'west' else 1), r.y2 - 1, z) or 'air'):
                t.put(x, r.y2 - 1, z, stairs(sb, f, 'top'))


def rose_light(t, r, th):
    """A small backlit rose window in the wall opposite the main door, for rooms too low for a mural."""
    if r.y2 - r.y1 < 8:
        return
    key = theme_key(th)
    A, B, Cc, light = MURAL.get(key, MURAL['catacomb'])
    x1, z1, x2, z2 = r.inner()
    h = rkey(r) & 0xff
    opts = [('x', r.z1, (x1 + x2) // 2, -1), ('x', r.z2, (x1 + x2) // 2, 1), ('z', r.x1, (z1 + z2) // 2, -1), ('z', r.x2, (z1 + z2) // 2, 1)]
    for i in range(4):
        axis, fixed, cu, out = opts[(h + i) % 4]
        if any(abs((d[0] if axis == 'x' else d[1]) - cu) < 5 and (d[1] if axis == 'x' else d[0]) == fixed for d in r.doors):
            continue
        cy = r.y1 + (r.y2 - r.y1) // 2 + 1
        rr = 3 if r.y2 - r.y1 >= 9 else 2
        for du in range(-rr, rr + 1):
            for dy in range(-rr, rr + 1):
                d = math.hypot(du, dy)
                if d > rr + .3:
                    continue
                k = th['trim'] if d > rr - .7 else (B if d < 1 else A if (du + dy) % 2 else Cc)
                p = (cu + du, cy + dy, fixed) if axis == 'x' else (fixed, cy + dy, cu + du)
                if not full_cube(t.at(*p) or 'air'):
                    continue
                t.put(*p, k)
                q = (p[0], p[1], p[2] + out) if axis == 'x' else (p[0] + out, p[1], p[2])
                if 'glass' in k and (t.at(*q) is None or full_cube(t.at(*q) or 'air')):
                    t.put(*q, light)
        return


# ---------------------------------------------------------------- encounters: fiends that fit each place (Fiends.java), elites for guards
MOBS = {
    'catacomb': (['ghoul', 'crypt_archer', 'crypt_arbalist', 'grave_knight', 'gravedigger', 'plague_zombie'], ['grave_champion', 'grave_herald']),
    'cathedral': (['feral_vampire', 'feral_scout', 'vampire_bat', 'wailing_spirit', 'grave_knight'], ['vampire_matriarch', 'feral_brute']),
    'vampire': (['feral_vampire', 'feral_scout', 'vampire_bat', 'grave_knight'], ['vampire_matriarch', 'feral_brute']),
    'hunter': (['zealot_hunter', 'zealot_marksman', 'crypt_archer', 'minecraft:vindicator'], ['zealot_pyrebearer', 'pyre_archer']),
    'asylum': (['plague_zombie', 'plague_doctor', 'bloated_corpse', 'swamp_ghoul', 'wailing_spirit'], ['plague_hulk']),
    'abbey': (['swamp_ghoul', 'bloated_corpse', 'minecraft:drowned', 'ghoul'], ['plague_hulk']),
    'mine': (['ghoul', 'crypt_archer', 'gravedigger', 'minecraft:cave_spider'], ['grave_champion']),
    'den': (['wild_werewolf', 'young_werewolf', 'scarred_werewolf', 'wendigo'], ['packlord_werewolf']),
    'fort': (['zealot_hunter', 'zealot_marksman', 'crypt_arbalist'], ['zealot_pyrebearer']),
    'colosseum': (['wild_werewolf', 'scarred_werewolf', 'grave_knight', 'ghoul'], ['packlord_werewolf']),
    'blood': (['minecraft:wither_skeleton', 'feral_vampire', 'vampire_bat', 'minecraft:blaze'], ['vampire_matriarch']),
    'bone': (['minecraft:wither_skeleton', 'minecraft:skeleton', 'ash_revenant', 'wailing_spirit'], ['ossuary_brute']),
    'forge': (['minecraft:blaze', 'minecraft:magma_cube', 'cinder_imp', 'ember_toad'], ['obsidian_sentinel']),
    'void': (['minecraft:enderman', 'minecraft:endermite', 'wailing_spirit', 'spire_gargoyle', 'glass_wraith'], ['obsidian_sentinel']),
    'flesh': (['blood_leech', 'gore_crawler', 'sinew_flayer', 'vein_spinner'], ['clot_golem']),
    'ivory': (['ivory_ghoul', 'bone_chorister', 'glass_wraith', 'mourner'], ['ossuary_brute']),
    'glacial': (['frost_wight', 'rime_wraith', 'ice_ghoul', 'winter_hound'], ['frozen_knight']),
}
_FIENDS = set(__import__('re').findall(r'new Kind\("(\w+)"', (ROOT / 'src/main/java/br/noctis/Fiends.java').read_text(encoding='utf-8')))
for _k, (_m, _e) in MOBS.items():
    for _id in _m + _e:
        assert ':' in _id or _id in _FIENDS, ('unknown fiend', _id)
    if _k in TH:
        TH[_k]['mobs'] = _m
        TH[_k]['elite'] = _e

# ================================================================ jigsaw tiler
def state_str(k):
    name, _, props = k.partition('|')
    if ':' not in name:
        name = 'minecraft:' + name
    return name + (f'[{props}]' if props else '')


SIMPLE_BAD = ('jigsaw', '_door', '_bed', 'piston')


def emit(t, meta, variants=None):
    """Cut t into <=TILE pieces and write NBT, pools, structure and biome tag. Returns piece stats."""
    sid = t.id
    out_dir = DN / 'structure/dungeons' / sid
    pool_dir = W / 'template_pool/dungeons' / sid
    variants = list(variants or [])
    for d in (out_dir, pool_dir, out_dir / 'v'):
        if d.exists():
            for p in d.glob('*.*'):
                p.unlink()
    def piece_id(k):
        return sid if k == start else f'dungeons/{sid}/t{k[0]}_{k[1]}_{k[2]}'
    t.connect()
    for vt in variants:
        vt.connect()
    ymax = max(max(p[1] for p in vt.b) for vt in [t] + variants) + 1
    # a generator may write a block past its declared footprint: the tiles must still cover it (blocks outside a piece's size are not placed)
    dims = (max(t.sx, max(max(p[0] for p in vt.b) for vt in [t] + variants) + 1), ymax, max(t.sz, max(max(p[2] for p in vt.b) for vt in [t] + variants) + 1))
    nt = [max(1, math.ceil(d / TILE)) for d in dims]
    ts = [math.ceil(dims[i] / nt[i]) for i in range(3)]
    def tile_of(p):
        return tuple(min(nt[i] - 1, p[i] // ts[i]) for i in range(3))
    def bounds(k):
        lo = [k[i] * ts[i] for i in range(3)]
        hi = [min(dims[i], lo[i] + ts[i]) - 1 for i in range(3)]
        return lo, hi
    buckets = {}
    for p in t.b:
        buckets.setdefault(tile_of(p), []).append(p)
    ents = {}
    for e in t.ent:
        bp = tuple(int(v) for v in e['blockPos'])
        ents.setdefault(tile_of(bp), []).append(e)
    nonempty = set(buckets)
    # start: bottom-layer tile nearest the footprint centre
    mid = (nt[0] - 1) / 2, (nt[2] - 1) / 2
    start = min((k for k in nonempty if k[1] == 0), key=lambda k: (abs(k[0] - mid[0]) + abs(k[2] - mid[1]), k))
    used = {k: set() for k in nonempty}
    jig = {k: [] for k in nonempty}   # (pos, orientation, name, target, pool, final)
    depth = {start: 0}
    order = [start]
    edges = 0
    tiles_ent = {p for vt in [t] + variants for e in vt.ent for p in [tuple(int(v) for v in e['blockPos'])]}
    def good(p):
        k = t.b.get(p)
        return (k is not None and p not in tiles_ent and not any(b in k for b in SIMPLE_BAD)
                and all(p not in vt.tiles and not any(b in (vt.b.get(p) or '') for b in SIMPLE_BAD) for vt in [t] + variants))
    while order:
        a = order.pop(0)
        for axis in range(3):
            for sgn in (1, -1):
                b = list(a)
                b[axis] += sgn
                b = tuple(b)
                if b not in nonempty or b in depth:
                    continue
                alo, ahi = bounds(a)
                blo, bhi = bounds(b)
                fa = ahi[axis] if sgn > 0 else alo[axis]
                fb = fa + sgn
                o1, o2 = [i for i in range(3) if i != axis]
                cands = []
                for u in range(alo[o1], ahi[o1] + 1):
                    for v in range(alo[o2], ahi[o2] + 1):
                        pa = [0, 0, 0]; pa[axis] = fa; pa[o1] = u; pa[o2] = v
                        pb = list(pa); pb[axis] = fb
                        pa, pb = tuple(pa), tuple(pb)
                        if pa in used[a] or pb in used[b]:
                            continue
                        sa, sb_ = good(pa), good(pb)
                        score = (2 if sa and sb_ else 1 if (sa and pb not in t.b) or (sb_ and pa not in t.b) else 0)
                        if score:
                            # prefer cells that are air on both sides, then solid on both
                            ka, kb = t.b.get(pa), t.b.get(pb)
                            pref = 2 if ka == kb == 'air' else 1 if ka == kb else 0
                            cands.append((score, pref, -abs(u - (alo[o1] + ahi[o1]) / 2) - abs(v - (alo[o2] + ahi[o2]) / 2), pa, pb))
                if not cands:
                    continue
                cands.sort(reverse=True)
                _, _, _, pa, pb = cands[0]
                for vt in [t] + variants:
                    for p, q in ((pa, pb), (pb, pa)):
                        if p not in vt.b:
                            vt.b[p] = 'air' if vt.b.get(q) == 'air' else vt.b.get(q, 'air')
                used[a].add(pa); used[b].add(pb)
                dirs = {(0, 1): 'east', (0, -1): 'west', (2, 1): 'south', (2, -1): 'north', (1, 1): 'up', (1, -1): 'down'}
                fwd, back = dirs[(axis, sgn)], dirs[(axis, -sgn)]
                ori = lambda d: f'{d}_north' if d in ('up', 'down') else f'{d}_up'
                name = f'noctis:{sid}/c{edges}'
                pool = 'noctis:' + piece_id(b)
                jig[a].append((pa, ori(fwd), f'noctis:{sid}/p{edges}', name, pool, state_str(t.b[pa])))
                jig[b].append((pb, ori(back), name, 'minecraft:empty', 'minecraft:empty', state_str(t.b[pb])))
                depth[b] = depth[a] + 1
                order.append(b)
                edges += 1
    missing = nonempty - set(depth)
    assert not missing, (sid, 'unreachable pieces', missing)
    # write pieces: every variant of a piece shares the connector positions; identical variants are merged
    def piece_blocks(vt, k):
        lo, hi = bounds(k)
        palette, index, blocks = [], {}, []
        jpos = {j[0]: j for j in jig[k]}
        def pal(key):
            if key not in index:
                index[key] = len(palette)
                name, _, pr = key.partition('|')
                if ':' not in name:
                    name = 'minecraft:' + name
                c = Compound(Name=String(name))
                if pr:
                    c['Properties'] = Compound({kv.split('=')[0]: String(kv.split('=')[1]) for kv in pr.split(',')})
                palette.append(c)
            return index[key]
        cells = [q for q in vt.b if tile_of(q) == k] if vt is not t else buckets.get(k, [])
        cells = set(cells) | set(jpos)
        sig = []
        for q in sorted(cells, key=lambda q: (q[1], q[0], q[2])):
            rel = [q[i] - lo[i] for i in range(3)]
            if q in jpos:
                _, ori, name, target, pool, _f = jpos[q]
                final = state_str(vt.b.get(q, 'air'))
                e = Compound(pos=List[Int](rel), state=Int(pal(f'minecraft:jigsaw|orientation={ori}')))
                e['nbt'] = Compound(id=String('minecraft:jigsaw'), name=String(name), target=String(target), pool=String(pool),
                                    final_state=String(final), joint=String('aligned' if ori.startswith(('up', 'down')) else 'rollable'),
                                    placement_priority=Int(0), selection_priority=Int(0))
                sig.append((q, 'J' + final))
            else:
                e = Compound(pos=List[Int](rel), state=Int(pal(vt.b[q])))
                if q in vt.tiles:
                    e['nbt'] = vt.tiles[q]
                sig.append((q, vt.b[q], str(vt.tiles.get(q, ''))))
            blocks.append(e)
        el = []
        for e in vt.ent:
            bp = [int(v) for v in e['blockPos']]
            if tile_of(tuple(bp)) != k:
                continue
            pos = [float(v) for v in e['pos']]
            el.append(Compound(pos=List[Double]([pos[i] - lo[i] for i in range(3)]), blockPos=List[Int]([bp[i] - lo[i] for i in range(3)]), nbt=e['nbt']))
            sig.append(('E', tuple(bp), str(e['nbt'])))
        return blocks, palette, el, hash(tuple(sig))
    pieces = 0
    files = 0
    for k in sorted(nonempty):
        lo, hi = bounds(k)
        size = [hi[i] - lo[i] + 1 for i in range(3)]
        assert max(size) <= TILE, size
        pid = piece_id(k)
        seen_sig = set()
        locs = []
        for i, vt in enumerate([t] + variants):
            blocks, palette, el, sig = piece_blocks(vt, k)
            if sig in seen_sig:
                continue
            seen_sig.add(sig)
            loc = pid if i == 0 else f'dungeons/{sid}/v/t{k[0]}_{k[1]}_{k[2]}_v{i}'
            p = DN / 'structure' / (loc + '.nbt')
            p.parent.mkdir(parents=True, exist_ok=True)
            File(dict(DataVersion=Int(4786), size=List[Int](size), blocks=List[Compound](blocks), palette=List[Compound](palette),
                      entities=List[Compound](el))).save(p, gzipped=True)
            locs.append(loc)
            files += 1
        put_json(W / 'template_pool' / (pid + '.json'), {'name': 'noctis:' + pid, 'fallback': 'minecraft:empty', 'elements': [
            {'weight': 1, 'element': {'element_type': 'minecraft:single_pool_element', 'location': 'noctis:' + loc,
                                      'processors': 'noctis:frame_fix' if pid == 'plague_asylum' else 'minecraft:empty', 'projection': 'rigid'}} for loc in locs]})
        pieces += 1
    # structure, reach checks
    slo, shi = bounds(start)
    cxs, czs = (slo[0] + shi[0]) / 2, (slo[2] + shi[2]) / 2
    reach_h = max(cxs, t.sx - cxs, czs, t.sz - czs)
    reach_o = max(slo[0], t.sx - slo[0], slo[2], t.sz - slo[2])
    # 26.1: horizontal distance plus the terrain adaptation padding (12 unless none) must stay <= 128
    limit = 128 - (0 if meta['terrain'] == 'none' else 12)
    # every tile must lie inside the distance box as a whole, the ones left and north of the footprint too (negative grid index)
    for k in nonempty:
        lo, hi = bounds(k)
        reach_h = max(reach_h, cxs - lo[0], hi[0] + 1 - cxs, czs - lo[2], hi[2] + 1 - czs)
    hdist = int(math.ceil(reach_h)) + 4
    assert hdist <= limit and reach_o <= 124, (sid, hdist, limit, reach_o)
    mdc = {'horizontal': hdist, 'vertical': ymax + 16}
    biomes = meta['biomes']
    put_json(DN / 'tags/worldgen/biome/has_structure' / (sid + '.json'),
             {'values': [b if b.startswith('#') else {'id': b, 'required': False} for b in biomes]})
    sj = {'type': 'minecraft:jigsaw', 'biomes': '#noctis:has_structure/' + sid, 'max_distance_from_center': mdc,
          'size': max(1, max(depth.values())), 'spawn_overrides': {}, 'start_pool': 'noctis:' + sid,
          'step': meta.get('step', 'surface_structures' if meta['mode'] != 'deep' else 'underground_structures'),
          'terrain_adaptation': meta['terrain'], 'use_expansion_hack': False}
    if meta.get('height') is not None:
        sj['start_height'] = {'absolute': meta['height']}
    else:
        sj['start_height'] = {'absolute': -1 - t.G + meta.get('lift', 0)}
        sj['project_start_to_heightmap'] = meta.get('heightmap', 'WORLD_SURFACE_WG')
    put_json(W / 'structure' / (sid + '.json'), sj)
    return dict(pieces=pieces, files=files, depth=max(depth.values()), dims=dims, grid=nt, mdc=mdc)


# ================================================================ loot
SETS = {'vampire': ['vesper', 'strigoi', 'lilin', 'draugr'], 'werewolf': ['frost', 'moonhowl', 'bloodmaw', 'thornhide', 'bjorn'],
        'hunter': ['dawn', 'gunwarden', 'arcanum', 'nightblade']}
SETS['neutral'] = SETS['vampire'] + SETS['werewolf'] + SETS['hunter']
SETS['bjorn'] = ['bjorn'] * 4 + ['frost', 'moonhowl', 'bloodmaw', 'thornhide']   # the Hold's own hall: its gear is half of the gear pool
PIECES = ['helmet', 'chestplate', 'leggings', 'boots', 'blade']
WEAPONS = {'vampire': ['crimson_scythe', 'sanguine_scythe', 'ripper_cleaver', 'twin_kukris', 'hemomancer_staff', 'vesper_aegis'],
           'werewolf': ['moonclaw', 'moonhowl_glaive', 'bone_recurve', 'carrion_sickle', 'wolfhide_buckler', 'thornroot_staff', 'skullsplitter'],
           'bjorn': ['skullsplitter', 'moonclaw', 'carrion_sickle', 'thornroot_staff'],
           'hunter': ['silver_brand', 'hunters_crossbow', 'repeating_crossbow', 'flintlock_pistol', 'silver_flintlock', 'pepperbox_revolver',
                      'blunderbuss', 'double_barrel', 'yew_longbow', 'sunlance', 'dawn_pavise'],
           'deep': ['grave_greatsword', 'reaper_scythe', 'dragonmouth', 'ember_pistol', 'starfall_bow', 'eclipse_handcannon', 'eclipse_ward'],
           'gehena': ['gehenite_arbalest', 'gehenite_bulwark', 'gehenite_reaper', 'gehenite_warbow', 'eclipse_handcannon', 'starfall_bow']}
AMULETS = ['fang_pendant', 'pelt_totem', 'grave_charm', 'ghostlight_locket', 'rimeheart_amulet', 'bone_ward', 'ember_heart', 'zealots_seal',
           'blood_moon_pendant', 'wolfking_torc', 'inquisitor_rosary']
ALCH = ['vampire_oil', 'beast_oil', 'necrophage_oil', 'void_oil', 'silver_dust_bomb', 'dancing_star', 'moon_dust', 'samum', 'garlic_decoction',
        'mender_decoction', 'owlsight_decoction', 'stormheart_decoction', 'beast_draught', 'moon_draught', 'barkskin_salve', 'wildheart_salve']
SPOILS = ['vampire_fang', 'beast_pelt', 'grave_dust', 'ectoplasm', 'rime_heart', 'cursed_bone', 'ember_core', 'zealot_sigil']
RUNES = ['rune_' + r for r in ('vitae', 'fang', 'aegis', 'gale', 'leech', 'ember', 'rime', 'thorn', 'umbra', 'haste', 'ward', 'fortune', 'sanguis', 'lupus', 'sol')]
DIMTIER = {'overworld': (0, 1, 2), 'nether': (1, 2, 3), 'end': (2, 3, 3), 'gehena': (3, 4, 4)}
TIERS = ['initiate_', '', 'ascendant_', 'exalted_', 'eternal_']
VAN = {1: [('iron_ingot', 10, 2, 6), ('gold_ingot', 6, 1, 4), ('bread', 6, 2, 5), ('arrow', 6, 6, 16), ('bone', 6, 2, 6), ('emerald', 4, 1, 3),
           ('book', 4, 1, 3), ('candle', 4, 1, 4), ('name_tag', 1, 1, 1), ('saddle', 1, 1, 1)],
       2: [('gold_ingot', 8, 2, 6), ('diamond', 5, 1, 3), ('emerald', 6, 2, 5), ('golden_apple', 4, 1, 2), ('experience_bottle', 6, 2, 6),
           ('ender_pearl', 3, 1, 2), ('iron_block', 2, 1, 1), ('lapis_lazuli', 4, 3, 9)],
       3: [('diamond', 8, 2, 5), ('netherite_scrap', 4, 1, 2), ('enchanted_golden_apple', 1, 1, 1), ('golden_apple', 5, 1, 3),
           ('experience_bottle', 6, 4, 10), ('totem_of_undying', 1, 1, 1), ('gold_block', 3, 1, 2), ('echo_shard', 2, 1, 2)]}
EXTRA = {'overworld': ['bloodstone', 'moonsteel', 'sunstone'], 'nether': ['bloodstone', 'moonsteel', 'sunstone', 'gehenite_ingot', 'ember_core'],
         'end': ['eclipse_shard', 'void_crystal', 'umbral_quartz', 'gehenite_ingot'],
         'gehena': ['gehenite_ingot', 'eclipse_shard', 'royal_garnet', 'veil_silver', 'cinder_opal', 'hemolite', 'umbral_quartz', 'primordial_core']}
LOOT = {}


def ient(name, w, lo=1, hi=1, ench=False):
    if not name.startswith('minecraft:'):
        assert name in ITEMS, ('unknown item', name)
        name = 'noctis:' + name
    e = {'type': 'minecraft:item', 'name': name, 'weight': w}
    f = []
    if hi > 1:
        f.append({'function': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': lo, 'max': hi}})
    if ench:
        f.append({'function': 'minecraft:enchant_randomly'})
    if f:
        e['functions'] = f
    return e


def write_loot(sid, dim, faction, tiers):
    lo_t, mid_t, hi_t = DIMTIER[dim]
    sets = SETS.get(faction, SETS['neutral'])
    weps = WEAPONS.get(faction, []) + (WEAPONS['deep'] if dim in ('nether', 'end') else []) + (WEAPONS['gehena'] if dim == 'gehena' else [])
    if not weps:
        weps = WEAPONS['deep']
    extra = EXTRA[dim]
    for tier in sorted(tiers):
        gear_t = [lo_t, mid_t, hi_t][tier - 1]
        gear = [ient(f'{TIERS[gear_t]}{s}_{p}', 1, ench=tier > 1) for s in sets for p in PIECES if s != 'bjorn' or f'{TIERS[gear_t]}{s}_{p}' in ITEMS]
        pools = [
            {'rolls': {'type': 'minecraft:uniform', 'min': 3, 'max': 5 + tier}, 'entries':
                [ient('minecraft:' + a, w, lo, hi) for a, w, lo, hi in VAN[min(3, tier + (1 if dim != 'overworld' else 0))]]},
            {'rolls': {'type': 'minecraft:uniform', 'min': 2, 'max': 3 + tier}, 'entries':
                [ient(s, 4, 1, 2 + tier) for s in SPOILS] + [ient('blood_vial', 6, 1, 3), ient('ichor', 6, 1, 2 + tier), ient('silver_shot', 4, 4, 12),
                                                            ient('blank_rune', 3, 1, 2)] + [ient(a, 3, 1, 2) for a in ALCH] +
                [ient(x, 3 + tier, 1, tier + 1) for x in extra if x in ITEMS]},
            {'rolls': {'type': 'minecraft:uniform', 'min': tier - 1, 'max': tier}, 'entries':
                [ient(r, 3) for r in RUNES] + [ient(a, 1) for a in AMULETS] + [{'type': 'minecraft:empty', 'weight': 20 - 6 * tier}]},
            {'rolls': {'type': 'minecraft:uniform', 'min': 0, 'max': tier}, 'entries':
                gear + [ient(w, 3) for w in weps if w in ITEMS] + [{'type': 'minecraft:empty', 'weight': max(1, len(gear) * (4 - tier))}]},
            {'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': 'minecraft:book', 'weight': 3,
                                      'functions': [{'function': 'minecraft:enchant_randomly'}]}, {'type': 'minecraft:empty', 'weight': 4 - tier}]}]
        if faction == 'bjorn':
            # the Hold's own hoard: honey and mead stores, furs, runes, emeralds, its gear a tier above the rest, the greataxe and the oath rarely
            own = lambda names: [ient(n_, w, lo, hi, e) for n_, w, lo, hi, e in names if n_.startswith('minecraft:') or n_ in ITEMS]
            hoard = own([('minecraft:honey_bottle', 8, 1, 2 + tier, False), ('minecraft:honeycomb', 8, 2, 4 + 2 * tier, False), ('beast_pelt', 7, 1, 2 + tier, False),
                         ('minecraft:emerald', 6, 1, 2 + 2 * tier, False), ('minecraft:cooked_porkchop', 5, 4, 10, False), ('minecraft:bread', 4, 3, 8, False),
                         ('minecraft:gold_nugget', 5, 3, 9 + 3 * tier, False), ('minecraft:copper_ingot', 6, 2, 4 + 2 * tier, False),
                         ('minecraft:iron_axe', 3, 1, 1, tier > 1), ('minecraft:shield', 3, 1, 1, tier > 1)] +
                        [('rune_' + r, 3, 1, 1, False) for r in ('aegis', 'ward', 'fang', 'haste', 'thorn', 'fortune', 'lupus')])
            top = own([('ascendant_bjorn_' + p, 3, 1, 1, True) for p in PIECES] + ([('exalted_bjorn_' + p, 2, 1, 1, True) for p in PIECES] if tier == 3 else []) +
                      [('skullsplitter', 1 if tier < 3 else 3, 1, 1, True), ('oath_bjorn', 0 if tier < 3 else 1, 1, 1, False)])
            top = [e for e in top if e['weight'] > 0]
            pools.append({'rolls': {'type': 'minecraft:uniform', 'min': 2, 'max': 3 + tier}, 'entries': hoard})
            if top:
                pools.append({'rolls': {'type': 'minecraft:uniform', 'min': 0, 'max': tier}, 'entries': top + [{'type': 'minecraft:empty', 'weight': 14 - 3 * tier}]})
        if tier == 3 and dim == 'gehena':
            pools.append({'rolls': 1, 'entries': [ient('seraph_feather', 1), ient('eternal_crown', 1) if 'eternal_crown' in ITEMS else ient('primordial_core', 1),
                                                  ient('primordial_core', 3), {'type': 'minecraft:empty', 'weight': 6}]})
        name = f'dungeons/{sid}_{("common", "rich", "vault")[tier - 1]}'
        put_json(DN / 'loot_table/chests' / (name + '.json'), {'type': 'minecraft:chest', 'pools': pools, 'random_sequence': n('chests/' + name)})


SETDEF = {   # set -> spacing, separation, salt, exclusion (other set, chunks)
    'giants_overworld': (44, 22, 50260001, ('noctis:dominions', 8)),
    'depths_overworld': (52, 26, 50260002, ('noctis:giants_overworld', 8)),
    'giants_nether': (36, 18, 50260003, ('noctis:vharn_citadel', 6)),
    'giants_end': (30, 15, 50260004, ('noctis:nyx_sanctum', 5)),
    'giants_gehena': (32, 16, 50260005, ('noctis:gehena_cities', 10)),
    'bjornheim_mead_hall': (58, 24, 50260010, ('noctis:giants_overworld', 8)),
}
# smaller existing sets keep clear of the giants of their dimension
SMALL = {'overworld': ['arcanum_observatory', 'bloodmaw_camp', 'dawn_chapel', 'draugr_barrow', 'frost_longhouse', 'gunwarden_watchtower',
                       'lantern_hospice', 'lilin_spire', 'moonhowl_circle', 'nightblade_hideout', 'strigoi_crypt', 'thornhide_grove',
                       'velvet_caravan', 'vesper_manor', 'winter_moot', 'witchfinder_pyre'],
         'nether': ['vesper_blood_shrine', 'hunters_last_stand'], 'end': ['void_observatory'],
         'gehena': ['ashen_warren', 'penitent_monastery', 'sunken_cathedral', 'seraph_gate']}


def built(name):
    return all(p.is_file() for p in (DN / 'structure' / (name + '.nbt'), W / 'template_pool' / (name + '.json'), W / 'structure' / (name + '.json')))


def set_exists(ref):
    return (W / 'structure_set' / (ref.split(':')[1] + '.json')).is_file()


def write_sets():
    groups = {}
    for name, m in REG.items():
        if built(name):
            groups.setdefault(m['group'], []).append(name)
    for g in SETDEF:
        if g not in groups and (W / 'structure_set' / (g + '.json')).is_file():
            (W / 'structure_set' / (g + '.json')).unlink()
    for g in sorted(groups, key=lambda g: g.startswith('depths')):
        names = groups[g]
        sp, se, salt, ex = SETDEF[g]
        try:
            import spacing as SP
            sp, se = SP.TABLE.get(g, (sp, se))
        except ImportError:
            pass
        pl = {'type': 'noctis:spread', 'spacing': sp, 'separation': se, 'salt': salt}
        if ex and set_exists(ex[0]):
            pl['exclusion_zone'] = {'other_set': ex[0], 'chunk_count': ex[1]}
        put_json(W / 'structure_set' / (g + '.json'), {'structures': [{'structure': n(k), 'weight': 1} for k in names], 'placement': pl})
    for dim, sets in SMALL.items():
        g = 'giants_' + dim
        if g not in groups:
            continue
        for s in sets:
            p = W / 'structure_set' / (s + '.json')
            if not p.exists():
                continue
            v = json.loads(p.read_text(encoding='utf-8'))
            if 'exclusion_zone' not in v['placement'] or v['placement']['exclusion_zone'].get('other_set') == 'noctis:' + g:
                v['placement']['exclusion_zone'] = {'other_set': 'noctis:' + g, 'chunk_count': 6}
                put_json(p, v)
    return groups


def gehena_remap(t, kit):
    """Every vanilla terrain and masonry block becomes its Noctis twin from the biome kit."""
    cache = {}
    for p, k in list(t.b.items()):
        if k in cache:
            nk = cache[k]
        else:
            name, _, pr = k.partition('|')
            vid = name[10:] if name.startswith('minecraft:') else name
            nk = k
            if ':' not in vid:
                tg = GP.target(vid, kit)
                if tg:
                    nid = tg if ':' in tg else 'noctis:' + tg
                    allowed = GP.props_of(tg)
                    props = [kv for kv in pr.split(',') if kv and kv.split('=')[0] in allowed] if pr else []
                    if nid == 'minecraft:water':
                        props = []
                    nk = nid + ('|' + ','.join(props) if props else '')
            cache[k] = nk
        t.b[p] = nk


def sub(t, x1, z1, x2, z2, ymin=0, ymax=999, drop_shell=None):
    """A cropped copy of t for close-up renders (cells outside the box are dropped)."""
    u = T(t.id, x2 - x1 + 1, t.sy, z2 - z1 + 1, 0)
    for (x, y, z), k in t.b.items():
        if x1 <= x <= x2 and z1 <= z <= z2 and ymin <= y <= ymax:
            u.b[(x - x1, y, z - z1)] = k
    return u


def closeup(t, name, box, ymax, rot=0, scale=None, maxw=1400, ymin=0):
    x1, z1, x2, z2 = box
    u = sub(t, x1, z1, x2, z2, ymin, ymax)
    u.skirt = {(x - x1, y, z - z1) for (x, y, z) in t.skirt if x1 <= x <= x2 and z1 <= z <= z2}
    im = render(u, rot, maxw=maxw, scale=scale, ymin=ymin)
    S.label(im, f'{t.id} {name}')
    SCR.mkdir(parents=True, exist_ok=True)
    im.save(SCR / f'{t.id}_5{name}.png')
    return im


def review(t, meta, stats):
    SCR.mkdir(parents=True, exist_ok=True)
    big = 1600
    y0 = 0
    im = render(t, 0, maxw=big, ymin=y0)
    S.label(im, f'{t.id} SE').save(SCR / f'{t.id}_1se.png')
    S.label(render(t, 2, maxw=big, ymin=y0), f'{t.id} NW').save(SCR / f'{t.id}_2nw.png')
    for c in meta['cuts']:
        S.label(render(t, 1, ymax=c, maxw=big), f'{t.id} cut y<={c}').save(SCR / f'{t.id}_3cut{c:03d}.png')
    s = max(3, min(8, 1200 // max(t.sx, t.sz)))
    plans = [S.label(plan(t, c, s=s), f'plan y={c}') for c in meta['cuts']]
    if plans:
        Wp = sum(p.width for p in plans) + 6 * len(plans)
        sheet = Image.new('RGB', (Wp, max(p.height for p in plans)), (12, 10, 14))
        x = 0
        for p in plans:
            sheet.paste(p, (x, 0))
            x += p.width + 6
        sheet.save(SCR / f'{t.id}_4plans.png')
    for p in list(SCR.glob(f'{t.id}_5*.png')) + list(SCR.glob(f'{t.id}_6*.png')):
        p.unlink()
    shown = []
    pool_rooms = list(getattr(t, 'rooms', [])) + [r for vt in getattr(t, 'variant_ts', []) for r in getattr(vt, 'rooms', [])]
    for r in sorted(pool_rooms, key=lambda r: -((r.x2 - r.x1) * (r.z2 - r.z1))):
        if r.kind in shown or len(shown) >= 8 or r.x2 - r.x1 < 8 or r.kind in ('hall', 'vault'):
            continue
        shown.append(r.kind)
        u = sub(r.owner, r.x1 - 1, r.z1 - 1, r.x2 + 1, r.z2 + 1, r.y1 - 1, r.y1 + 5)
        u.skirt = set()
        im = render(u, 0, maxw=760, ymin=r.y1 - 1)
        S.label(im, f'{t.id} room: {r.kind}').save(SCR / f'{t.id}_6{len(shown)}_{r.kind}.png')
    t.closeups = [closeup(t, v[0], v[1], v[2], v[3], ymin=v[4] if len(v) > 4 else 0) for v in getattr(t, 'views', [])]
    return im


def finish_arena(t, name):
    """Codex's arena finish (tools/arena_finish.py) on the designed template, round the main lair."""
    import arena_finish as AF
    if name not in AF.rooms or not getattr(t, 'main_lair', None):
        return
    _, x, y, z = t.main_lair
    cx, cy, cz = x, y - 4, z
    def edit(dx, dy, dz, material, mode='air', **attrs):
        q = (cx + dx, cy + dy, cz + dz)
        if q not in t.b or q in t.tiles:
            return
        old = t.b[q].split('|')[0].split(':')[-1]
        if AF.blocked(old, mode):
            return
        t.b[q] = material + ('|' + ','.join(f'{a}={b}' for a, b in attrs.items()) if attrs else '')
    AF.apply(name, edit)
    for (x_, y_, z_), tag in t.tiles.items():
        if tag.get('id') == 'minecraft:mob_spawner' and abs(x_ - cx) < 30 and abs(z_ - cz) < 30:
            tag['Delay'] = Short(45 + (x_ * 13 + y_ * 7 + z_ * 5) % 90)


def make(name):
    m = REG[name]
    t = m['fn']()
    finish_arena(t, name)
    import dungeon_dress as DDR        # room-by-room dressing (tools/rooms.py recipes and the chest, spawner, orientation and light passes)
    DDR.dress(t, name)
    if m['kit']:
        gehena_remap(t, m['kit'])
    return t


def build(name):
    m = REG[name]
    CTX.update(v=0, grid=None)
    t = make(name)
    ymax = max(q[1] for q in t.b) + 1
    dims = (t.sx, ymax, t.sz)
    nt = [max(1, math.ceil(d / TILE)) for d in dims]
    CTX['grid'] = tuple(math.ceil(dims[i] / nt[i]) for i in range(3))
    variants = []
    for v in range(1, VARIANTS):
        CTX['v'] = v
        variants.append(make(name))
    CTX.update(v=0, grid=None)
    errs = validate(t)
    for vt in variants:
        errs += [e for e in validate(vt) if e not in errs]
    for e in errs[:20]:
        print('  INVALID', name, e)
    stats = emit(t, m, variants)
    t.variant_ts = variants
    write_loot(name, m['dim'], m['faction'], set().union(t.loot_tiers, *[vt.loot_tiers for vt in variants]) or {1})
    stats.update(t.stats)
    stats['lairs'] = [k for k, *_ in t.lairs]
    stats['blocks'] = len(t.b)
    stats['rooms'] = sorted({r.kind for vt in [t] + variants for r in getattr(vt, 'rooms', [])})
    stats['variants'] = [dict(chests=vt.stats['chests'], spawners=vt.stats['spawners'], traps=vt.stats['traps']) for vt in variants]
    return t, stats


def main(only):
    results = {}
    tiles = {}
    for name in REG:
        if only and name not in only:
            continue
        t, stats = build(name)
        results[name] = stats
        tiles[name] = review(t, REG[name], stats)
        print(f'{name:22s} {REG[name]["dim"]:9s} dims={stats["dims"]} pieces={stats["pieces"]} depth={stats["depth"]} '
              f'chests={stats["chests"]} spawners={stats["spawners"]} traps={stats["traps"]} lairs={stats["lairs"]}', flush=True)
    groups = write_sets()
    SCR.mkdir(parents=True, exist_ok=True)
    old = json.loads((SCR / 'stats.json').read_text(encoding='utf-8')) if (SCR / 'stats.json').is_file() else {}
    old.update({k: {a: (list(b) if isinstance(b, tuple) else b) for a, b in v.items()} for k, v in results.items()})
    (SCR / 'stats.json').write_text(json.dumps(old, indent=1), encoding='utf-8')
    if '--no-gallery' not in sys.argv:
        gallery()
    return results


def gallery(tiles=None, results=None):
    """docs/gallery/dungeons-0.3.png from the review renders on disk: per built structure an overview,
    two cut-away close-ups and a strip of four furnished room types (from any variant); never above 8000 px."""
    names = [k for k in REG if built(k) and (SCR / f'{k}_1se.png').is_file()]
    if not names:
        return
    stats = json.loads((SCR / 'stats.json').read_text(encoding='utf-8')) if (SCR / 'stats.json').is_file() else {}
    CW, CH = 1180, 730
    cols = 2
    rows = (len(names) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * CW, rows * CH + 40), (14, 12, 18))
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype('arial.ttf', 18)
        f2 = ImageFont.truetype('arial.ttf', 13)
    except Exception:
        f = f2 = ImageFont.load_default()
    d.text((10, 10), f'Noctis 0.3 - giant dungeons ({len(names)}). Overview, cut-aways, and four furnished room types per dungeon '
                     f'(rooms are re-rolled per jigsaw piece, {VARIANTS} variants each).', fill=(255, 210, 140), font=f)
    def fit(path, w, h):
        c = Image.open(path).convert('RGB')
        bb = Image.eval(c, lambda v: 255 if v > 30 else 0).getbbox()
        if bb:
            c = c.crop(bb)
        c.thumbnail((w, h))
        return c
    boss = {0: 'Hollow Seraph', 1: 'Countess Maren', 2: 'Hrodulf', 3: 'Grandmaster Aldric', 4: 'The Gorged One', 5: 'Fenrath',
            6: 'Witchfinder Kael', 7: 'Vharn', 8: 'Nyx', 9: 'Jarl Bjarnulf'}
    for i, k in enumerate(names):
        x0, y0 = (i % cols) * CW, 40 + (i // cols) * CH
        st_ = stats.get(k, {})
        ov = fit(SCR / f'{k}_1se.png', 560, 420)
        sheet.paste(ov, (x0 + 4, y0 + 44))
        for j, u in enumerate(sorted(SCR.glob(f'{k}_5*.png'))[:2]):
            c = fit(u, 600, 205)
            sheet.paste(c, (x0 + 572, y0 + 44 + j * 212))
        allrooms = sorted(SCR.glob(f'{k}_6*.png'))
        if not st_.get('rooms'):
            st_['rooms'] = [u.stem.split('_')[-1] for u in allrooms]
        pref = ['library', 'treasury', 'lab', 'ritual', 'puzzle', 'trap', 'kitchen', 'collapsed', 'torture', 'crypt', 'guard']
        rooms_ = sorted(allrooms, key=lambda u: (pref.index(u.stem.split('_')[-1]) if u.stem.split('_')[-1] in pref else 99, u.name))[:4]
        for j, u in enumerate(rooms_):
            c = fit(u, 288, 240)
            sheet.paste(c, (x0 + 4 + j * 294, y0 + 470))
            d.text((x0 + 6 + j * 294, y0 + 712), u.stem.split('_')[-1], fill=(220, 200, 170), font=f2)
        m = REG[k]
        lairs = ', '.join(boss[b] for b in st_.get('lairs', [])) or 'no boss'
        d.text((x0 + 8, y0 + 4), f"{k}  [{m['dim']}]  {lairs}", fill=(240, 225, 210), font=f)
        dims = st_.get('dims', ['?'] * 3)
        d.text((x0 + 8, y0 + 26), f"{dims[0]}x{dims[2]}x{dims[1]}  pieces {st_.get('pieces', '?')} ({st_.get('files', '?')} templates)  chests {st_.get('chests', '?')}  "
                                  f"spawners {st_.get('spawners', '?')}  traps {st_.get('traps', '?')}  rooms: {', '.join(st_.get('rooms', []))}",
               fill=(190, 180, 170), font=f2)
    GAL.mkdir(parents=True, exist_ok=True)
    assert max(sheet.size) <= 8000, sheet.size
    sheet.save(GAL / 'dungeons-0.3.png')


if __name__ == '__main__':
    main([a for a in sys.argv[1:] if not a.startswith('--')])
