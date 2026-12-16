"""Faction settlements of Noctis 0.3: overworld towns, faction strongholds and the Gehena mega-cities.

Every settlement is a jigsaw structure built on a grid of 49 x 49 cells (street centre 24, so a piece
keeps its streets aligned whatever its rotation):

    core (start pool) -> district / annex / market (north, east, south, west of the core)
    district          -> ward_e, ward_w (the corner cells, walled on their two outer sides)
    district, ward    -> outer_gate / outer (the ring outside the walls, Gehena mega-cities only)

Pieces attach through jigsaw blocks at the middle of each edge (back = local north). Pools hold
several variants, so two cities of the same house never share a layout. Up to 5 x 5 cells
(245 blocks): the farthest piece ends 122 blocks from the centre, inside the 128-block jigsaw limit.

Run from the repository root (after tools/structures.py, before tools/gore_dressing.py):
    python tools/towns.py                 build everything, write data, render review sheets
    python tools/towns.py vesper_town     build only these settlements (data still written)
    python tools/towns.py --no-render     skip the renders
Outputs: data/noctis/structure/towns/<id>/<piece>.nbt (the first core variant is structure/<id>.nbt
so tools/check.py finds it), worldgen/structure|structure_set|template_pool, biome tags, loot tables,
exclusion zones patched into the older Noctis structure sets, review renders in the scratchpad and
docs/gallery/towns-0.3.png.
"""
import json
import math
import os
import random
import sys
import time
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as SK  # noqa: E402  (the kit: T, roofs, windows, renderer, validator)
import gehena_palette as GP  # noqa: E402
from structures import (T, st, stairs, slab, prop, n, OPP, DIRS, candle, leaves, stair_base, ring_trim, pilasters,  # noqa: E402
                        buttress, pinnacle, crenel, corbel_ring, chimney, bed, rug, shelves, bush, hedge, scatter, tree2,
                        statue, round_tower, put_json, validate, render, label, rot_state, Image, ImageDraw, D, W, GAL, L)
from nbtlib import Compound, String, Int, Short, List, Double, Byte  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SCR = Path(os.environ.get('NOCTIS_TOWNS_SCRATCH', str(Path(tempfile.gettempdir()) / 'noctis-scratch' / 'towns')))
CELL, C = 49, 24
NPCS = {}       # piece id -> list of (faction, role, rank)
SPAWNERS = {}   # piece id -> list of entity ids
CHESTS = {}     # piece id -> count
SPECS = {}      # settlement id -> spec (filled below)


# ================================================================ rotated views
class _B:
    """A rotated window on a dict or set keyed by (x, y, z); block states are rotated on the way in and out."""

    def __init__(s, v, store, states=True):
        s.v, s.s, s.states = v, store, states

    def _o(s, k, inv):
        if not s.states or not isinstance(k, str):
            return k
        return rot_state(k, (4 - s.v.rot) % 4 if inv else s.v.rot)

    def get(s, p, d=None):
        k = s.s.get(s.v.g(*p))
        return d if k is None else s._o(k, True)

    def __getitem__(s, p):
        return s._o(s.s[s.v.g(*p)], True)

    def __setitem__(s, p, k):
        s.s[s.v.g(*p)] = s._o(k, False)

    def __contains__(s, p):
        return s.v.g(*p) in s.s

    def pop(s, p, d=None):
        k = s.s.pop(s.v.g(*p), None)
        return d if k is None else s._o(k, True)

    def items(s):
        for P, k in list(s.s.items()):
            yield s.v.inv(*P), s._o(k, True)

    def discard(s, p):
        s.s.discard(s.v.g(*p))

    def add(s, p):
        s.s.add(s.v.g(*p))


class Kit:
    """Entity helpers shared by pieces and views: NPC markers, guard posts, lairs, spawners, loot."""

    def npc(s, x, y, z, faction, role, rank):
        s.stand(x, y, z, ['noctis_npc', f'noctis_npc_{faction}_{role}_{rank}'])
        NPCS.setdefault(s.id, []).append((faction, role, rank))

    def spawn(s, x, y, z, mob, count=2, delay=(200, 600), near=6):
        """A monster spawner: mob is a Noctis fiend id ('ghoul') or a vanilla id ('minecraft:skeleton')."""
        mid = mob if ':' in mob else n(mob)
        s.put(x, y, z, 'spawner')
        s.tiles[(x, y, z)] = Compound(id=String('minecraft:mob_spawner'), SpawnData=Compound(entity=Compound(id=String(mid))),
                                      Delay=Short(20), MinSpawnDelay=Short(delay[0]), MaxSpawnDelay=Short(delay[1]),
                                      SpawnCount=Short(count), MaxNearbyEntities=Short(near), RequiredPlayerRange=Short(14),
                                      SpawnRange=Short(4))
        SPAWNERS.setdefault(s.id, []).append(mid)

    def loot(s, x, y, z, table, facing='north', barrel=False):
        s.chest(x, y, z, 'towns/' + table, facing, barrel)
        CHESTS[s.id] = CHESTS.get(s.id, 0) + 1


class View(Kit, T):
    """The rectangle (ox, oz, w x d) of a parent template, rotated rot quarter turns clockwise.
    Buildings are written once with their front on local south and placed in any orientation."""

    def __init__(s, t, ox, oz, w, d, rot=0, oy=0):
        s.t, s.ox, s.oy, s.oz, s.w, s.d, s.rot = t, ox, oy, oz, w, d, rot % 4
        s.id = t.id
        s.sx, s.sz, s.sy, s.G = w, d, t.sy - oy, t.G - oy
        s.r = t.r
        s.b, s.tiles, s.skirt = _B(s, t.b), _B(s, t.tiles, False), _B(s, t.skirt, False)
        s.ent, s.lairs = t.ent, []
        s.trim, s.jamb, s.mull = t.trim, t.jamb, t.mull

    def g(s, x, y, z):
        w, d = s.w, s.d
        u, v = ((x, z), (d - 1 - z, x), (w - 1 - x, d - 1 - z), (z, w - 1 - x))[s.rot]
        return (s.ox + u, s.oy + y, s.oz + v)

    def inv(s, X, Y, Z):
        u, v, w, d = X - s.ox, Z - s.oz, s.w, s.d
        x, z = ((u, v), (v, d - 1 - u), (w - 1 - u, d - 1 - v), (w - 1 - v, u))[s.rot]
        return (x, Y - s.oy, z)

    def ok(s, x, y, z):
        return s.t.ok(*s.g(x, y, z))

    def stand(s, x, y, z, tags):
        s.t.stand(*s.g(x, y, z), tags)

    def lair(s, x, y, z, kind):
        s.t.lair(*s.g(x, y, z), kind)

    def face(s, f):
        """World direction of a local direction."""
        return rot_state('x|facing=' + f, s.rot).split('=')[1]


FACE_ROT = {'south': 0, 'west': 1, 'north': 2, 'east': 3}


def lot(t, x1, z1, x2, z2, face='south'):
    """View over the parent rectangle with its local south toward `face`."""
    W_, D_ = x2 - x1 + 1, z2 - z1 + 1
    rot = FACE_ROT[face]
    w, d = (W_, D_) if rot % 2 == 0 else (D_, W_)
    return View(t, x1, z1, w, d, rot)


class P(Kit, T):
    """A jigsaw piece: one 49 x 49 cell (or a free size) with ground at y = G."""

    def __init__(s, id, G, H, seed, sx=CELL, sz=CELL):
        T.__init__(s, id, sx, G + H, sz, G, seed)
        s.jigs = []

    def jig(s, side, pool=None):
        """Edge jigsaw at the middle of side ('n', 'e', 's', 'w'). 'n' is the back (where the parent is).
        pool: the pool the exit draws from (None for the back connector)."""
        x, z, f = {'n': (C, 0, 'north'), 's': (C, s.sz - 1, 'south'), 'e': (s.sx - 1, C, 'east'), 'w': (0, C, 'west')}[side]
        s.jigs.append((x, s.G, z, f, pool))

    def place_jigs(s):
        for x, y, z, f, pool in s.jigs:
            under = s.b.get((x, y, z)) or 'stone_bricks'
            if not SK.full_cube(under) or 'spawner' in under:
                under = 'stone_bricks'
            name, target = ('noctis:towns_back', 'minecraft:empty') if pool is None else ('noctis:towns_exit', 'noctis:towns_back')
            s.b[(x, y, z)] = f'jigsaw|orientation={f}_up'
            s.tiles[(x, y, z)] = Compound(id=String('minecraft:jigsaw'), name=String(name), target=String(target),
                                          pool=String(pool or 'minecraft:empty'), joint=String('rollable'),
                                          final_state=String(full_state(under)), placement_priority=Int(0), selection_priority=Int(0))


def full_state(k):
    name, _, pr = k.partition('|')
    if ':' not in name:
        name = 'minecraft:' + name
    return name + ('[' + pr + ']' if pr else '')


_AX = {}


def lg(log, axis):
    """A log/pillar with an axis when the block has one (rimewood logs and sable logs do not)."""
    name = log.split('|')[0]
    if name not in _AX:
        keys = SK.state_keys(name if ':' in name else 'minecraft:' + name)
        _AX[name] = bool(keys and 'axis' in keys)
    return st(name, axis=axis) if _AX[name] else name


def plant(S, r):
    return r.choice([p for p in S.plants if not p.endswith('|upper')])


def wsel(r, items):
    """Weighted pick from [(item, weight)]."""
    return r.choices([a for a, _ in items], [w for _, w in items])[0]


def mixer(items):
    """A block callable picking from [(block, weight)] (or a plain block)."""
    if isinstance(items, str):
        return items
    ks, ws = [a for a, _ in items], [w for _, w in items]
    rnd = random.Random(len(ks) * 31 + sum(ws))
    return lambda x, y, z: rnd.choices(ks, ws)[0]


# ================================================================ styles
class Style:
    """Everything a settlement is built from. deco: the furniture family (vesper, frost, dawn);
    line: the bloodline whose glass, lanterns and banners colour it (tools/palette.py)."""

    def __init__(s, id, faction, clan, deco, line, **k):
        s.id, s.faction, s.clan, s.deco, s.line = id, faction, clan, deco, line
        s.gehena = k.pop('gehena', False)
        s.__dict__.update(k)
        Ln = L[line]
        s.pane, s.glass = k.get('pane', Ln.pane), k.get('glass', Ln.glass)
        s.lantern_id = k.get('lantern_id', line + '_lantern')
        s.banner_id = line + '_banner'
        s.wall_s = s.__dict__.get('wall_s') or stair_base(s.wall if isinstance(s.wall, str) else s.wall[0][0])
        s.trim_s = s.__dict__.get('trim_s') or stair_base(s.trim)

    def f(s, piece, facing='north'):
        """A furniture prop of the style's family: armchair, desk, hutch, settle, trunk, wares, votives,
        curtain, sconce, pendant, pillar, capital, plinth, corbel, screen, runner, pew_left..."""
        return prop(s.deco + '_' + piece, facing)

    def lan(s, facing='north'):
        return prop(s.lantern_id, facing)

    def ban(s, facing):
        return prop(s.banner_id, facing)

    def wallk(s, r=None):
        return s.wall if isinstance(s.wall, str) else wsel(r or random, s.wall)


VESPER = Style('vesper', 'vesper', 1, 'vesper', 'vesper',
               wall=[('bricks', 62), (n('vesper_bricks'), 9), ('mud_bricks', 3), ('granite', 1)],
               walls_alt=[[('bricks', 62), (n('vesper_bricks'), 9), ('mud_bricks', 3)], [(n('gloom_bricks'), 60), ('deepslate_bricks', 6)],
                          [('bricks', 30), (n('vesper_bricks'), 30)], [('mud_bricks', 40), ('bricks', 20), ('packed_mud', 2)]],
               wall_s='brick', trim='polished_blackstone_bricks', trim_s='polished_blackstone_brick', quoin='chiseled_polished_blackstone',
               roof='deepslate_tile', roof_core='deepslate_tiles', ridge='iron_bars', timber='dark_oak_log', planks='dark_oak_planks', wood='dark_oak',
               roofs=[('deepslate_tile', 'deepslate_tiles'), ('deepslate_tile', 'deepslate_tiles'), ('polished_blackstone_brick', 'polished_blackstone_bricks'),
                      ('weathered_cut_copper', 'weathered_cut_copper'), ('cobbled_deepslate', 'cobbled_deepslate'), ('dark_prismarine', 'dark_prismarine')],
               floor='dark_oak_planks', door='dark_oak', fence='dark_oak_fence', rail='iron_bars', stone='deepslate_bricks', stone_s='deepslate_brick',
               light=n('vesper_lamp'), road=[(n('night_road'), 6), ('polished_blackstone_bricks', 3), ('deepslate_tiles', 2), ('cracked_polished_blackstone_bricks', 1)],
               kerb='polished_blackstone', ground=[('grass_block', 6), ('podzol', 2), (n('dusk_sod'), 3), ('moss_block', 1)], sub='dirt', deep='stone',
               plants=['short_grass', 'fern', n('mourning_grass'), 'wither_rose', 'lily_of_the_valley', n('bloodrose') + '|age=3', 'large_fern|upper'],
               tree=('dark_oak_log', 'dark_oak'), tree2=('dark_oak_log', n('wine_leaves')), hedge='dark_oak', carpet='red', carpet2='black', bed='red',
               metal='iron_bars', chandelier=prop('crimson_chandelier'), candelabra=prop('gothic_candelabra', 'south'), lamp_post='polished_blackstone_wall',
               bench=prop('vesper_settle', 'north'), clan_tag='vesper', brazier=n('bloodfire_brazier'), table=n('dining_table'), chair='velvet_chair')
FROST = Style('frostfang', 'frostfang', 2, 'frost', 'frost',
              wall=[(n('rimewood_planks'), 40), ('spruce_planks', 30), ('stripped_spruce_log', 4)],
              walls_alt=[[(n('rimewood_planks'), 40), ('spruce_planks', 30)], [('spruce_planks', 60), ('stripped_spruce_log|axis=y', 6)],
                         [(n('frost_tiles'), 40), ('cobblestone', 10)]],
              wall_s='spruce', trim='stripped_spruce_log', trim_s='spruce', quoin=n('rimewood_log'),
              roofs=[('spruce', 'spruce_planks'), ('spruce', 'spruce_planks'), ('dark_oak', 'dark_oak_planks'), ('mossy_cobblestone', 'mossy_cobblestone')],
              roof='spruce', roof_core='spruce_planks', ridge=n('fur_block'), timber='spruce_log', planks='spruce_planks', wood='spruce',
              floor='spruce_planks', door='spruce', fence='spruce_fence', rail='spruce_fence', stone='cobblestone', stone_s='cobblestone',
              light=n('frost_lamp_shroom'), road=[('coarse_dirt', 5), ('gravel', 3), ('cobblestone', 2), ('packed_mud', 2), ('mossy_cobblestone', 1)],
              kerb='mossy_cobblestone', ground=[('grass_block', 5), ('podzol', 4), ('coarse_dirt', 1)], sub='dirt', deep='stone',
              plants=['short_grass', 'fern', 'sweet_berry_bush|age=2', n('frost_lichen'), 'large_fern|upper', 'fern', 'short_grass'],
              tree=('spruce_log', 'spruce'), tree2=('stripped_spruce_log', 'spruce'), hedge='spruce', carpet='light_gray', carpet2='brown', bed='white',
              metal='iron_bars', chandelier=prop('antler_chandelier'), candelabra=prop('bone_totem', 'south'), lamp_post='spruce_fence',
              bench=prop('log_bench', 'north'), clan_tag='fang', brazier=n('moonfire_brazier'), table='spruce_slab|type=top', chair='frost_armchair')
DAWN = Style('dawn', 'dawn', 3, 'dawn', 'dawn',
             wall=[('stone_bricks', 50), ('cracked_stone_bricks', 8), ('polished_andesite', 6), ('tuff_bricks', 6)],
             walls_alt=[[('stone_bricks', 50), ('cracked_stone_bricks', 8), ('polished_andesite', 6)], [(n('amber_masonry'), 40), ('stone_bricks', 6)],
                        [('tuff_bricks', 40), ('polished_tuff', 10), ('stone_bricks', 10)]],
             wall_s='stone_brick', trim=n('sun_tiles'), trim_s=n('sun_tile'), quoin=n('dawn_bricks'),
             roof='deepslate_tile', roof_core='deepslate_tiles', ridge=n('dawn_bricks'), timber='spruce_log', planks='spruce_planks', wood='spruce',
             floor='spruce_planks', door='spruce', fence='spruce_fence', rail='iron_bars', stone='stone_bricks', stone_s='stone_brick',
             light=n('warding_lantern'), road=[('stone_bricks', 5), ('cobblestone', 3), ('andesite', 2), ('gravel', 1), ('cracked_stone_bricks', 1)],
             kerb='polished_andesite', ground=[('grass_block', 8), ('coarse_dirt', 1), ('podzol', 1)], sub='dirt', deep='stone',
             plants=['short_grass', 'short_grass', 'dandelion', 'poppy', 'oxeye_daisy', n('garlic_crop') + '|age=3', 'tall_grass|upper'],
             tree=('oak_log', 'oak'), tree2=('spruce_log', 'spruce'), hedge='oak', carpet='yellow', carpet2='white', bed='white',
             metal='iron_bars', chandelier=prop('dawn_pendant'), candelabra=prop('brass_candlestick', 'south'), lamp_post='stone_brick_wall',
             bench=prop('chapel_pew', 'north'), clan_tag='dawn', brazier=n('hunter_brazier'), table=n('dawn_desk'), chair='dawn_armchair')
# Gehena houses: only Noctis terrain and masonry (gehena_palette remaps anything vanilla that slips through).
THORNS = Style('thorns', 'thorns', 1, 'vesper', 'vesper', gehena=True,
               wall=[(n('rosestone_bricks'), 60), (n('rosestone'), 8), (n('vesper_bricks'), 3)],
               walls_alt=[[(n('rosestone_bricks'), 60), (n('rosestone'), 8)], [(n('mournwood_planks'), 40), (n('rosestone_bricks'), 4)],
                          [(n('thornwood_planks'), 40), (n('rosestone_bricks'), 4)]],
               wall_s=n('rosestone_brick'), trim=n('gravemire_bricks'), trim_s=n('gravemire_brick'), quoin=n('gravemire'),
               roof=n('gravemire_brick'), roof_core=n('gravemire_bricks'), ridge=n('rosestone_brick_wall'), timber=n('thornwood_log'),
               planks=n('thornwood_planks'), wood=n('thornwood'), floor=n('mournwood_planks'), door=n('thornwood'), fence=n('thornwood_fence'),
               rail=n('rosestone_brick_wall'), stone=n('rosestone_bricks'), stone_s=n('rosestone_brick'), light=n('thornglow_bulb'),
               road=[(n('night_road'), 6), (n('polished_nightstone'), 3), (n('rosestone_bricks'), 2), (n('nightstone'), 1)], kerb=n('gravemire_bricks'),
               ground=[(n('thorn_sod'), 7), (n('rose_loam'), 2), (n('dusk_sod'), 2)], sub=n('rose_loam'), deep=n('rosestone'),
               plants=[n('crimson_fern'), n('thorn_bramble'), n('mourning_lily'), n('bloodrose') + '|age=3', n('crimson_fern')],
               tree=(n('thornwood_log'), n('thornwood_leaves')), tree2=(n('mournwood_log'), n('mournwood_leaves')), hedge=n('thornwood_leaves'),
               carpet='red', carpet2='black', bed='red', metal='iron_bars', chandelier=prop('crimson_chandelier'), candelabra=prop('gothic_candelabra', 'south'),
               lamp_post=n('gravemire_brick_wall'), bench=prop('vesper_settle', 'north'), clan_tag='vesper', brazier=n('bloodfire_brazier'),
               table=n('dining_table'), chair='velvet_chair', kit='thornlands')
PALE = Style('pale', 'pale', 1, 'vesper', 'moonhowl', gehena=True,
             wall=[(n('ivorite_bricks'), 60), (n('ivorite'), 10), (n('bone_mass'), 1)],
             walls_alt=[[(n('ivorite_bricks'), 60), (n('ivorite'), 10)], [(n('mirrorstone_bricks'), 50), (n('ivorite_bricks'), 8)],
                        [(n('bonewood_planks'), 40), (n('ivorite_bricks'), 5)]],
             wall_s=n('ivorite_brick'), trim=n('hollowstone_bricks'), trim_s=n('hollowstone_brick'), quoin=n('mirrorstone_bricks'),
             roof=n('hollowstone_brick'), roof_core=n('hollowstone_bricks'), ridge=n('ivorite_brick_wall'), timber=n('bonewood_log'),
             planks=n('glasswillow_planks'), wood=n('glasswillow'), floor=n('bonewood_planks'), door=n('bonewood'), fence=n('bonewood_fence'),
             rail=n('mirrorstone_brick_wall'), stone=n('mirrorstone_bricks'), stone_s=n('mirrorstone_brick'), light=n('marrowlight'),
             road=[(n('mirrorstone_bricks'), 5), (n('ivorite_bricks'), 4), (n('hollowstone_bricks'), 2), (n('ivorite'), 1)], kerb=n('hollowstone_bricks'),
             ground=[(n('pale_sod'), 6), (n('bone_sand'), 2), (n('pale_loam'), 1)], sub=n('pale_loam'), deep=n('ivorite'),
             plants=[n('pale_thistle'), n('bone_reed'), n('ghost_bloom'), n('pale_thistle')],
             tree=(n('bonewood_log'), n('bonewood_leaves')), tree2=(n('glasswillow_log'), n('glasswillow_leaves')), hedge=n('bonewood_leaves'),
             carpet='light_blue', carpet2='white', bed='white', metal='iron_bars', chandelier=prop('crimson_chandelier'),
             candelabra=prop('gothic_candelabra', 'south'), lamp_post=n('mirrorstone_brick_wall'), bench=prop('vesper_settle', 'north'),
             clan_tag='vesper', brazier=n('moonfire_brazier'), table=n('dining_table'), chair='velvet_chair', kit='ivory_wastes')
CINDER = Style('cinder', 'cinder', 1, 'vesper', 'draugr', gehena=True,
               wall=[(n('cinderslate_bricks'), 60), (n('cinderslate'), 8), (n('polished_nightstone'), 4)],
               walls_alt=[[(n('cinderslate_bricks'), 60), (n('cinderslate'), 8)], [(n('spirestone_bricks'), 50), (n('cinderslate_bricks'), 6)],
                          [(n('cinderwood_planks'), 40), (n('cinderslate_bricks'), 4)]],
               wall_s=n('cinderslate_brick'), trim=n('polished_nightstone'), trim_s=n('spirestone_brick'), quoin=n('gilded_nightstone'),
               roof=n('spirestone_brick'), roof_core=n('spirestone_bricks'), ridge=n('spirestone_brick_wall'), timber=n('cinderwood_log'),
               planks=n('cinderwood_planks'), wood=n('cinderwood'), floor=n('cinderwood_planks'), door=n('cinderwood'), fence=n('cinderwood_fence'),
               rail=n('cinderslate_brick_wall'), stone=n('polished_ashen_basalt'), stone_s=n('cinderslate_brick'), light=n('ember_crystal_block'),
               road=[(n('polished_ashen_basalt'), 5), (n('smooth_ashen_basalt'), 3), (n('cinderslate_bricks'), 2), (n('ember_gravel'), 1)],
               kerb=n('polished_nightstone'), ground=[(n('cinder_sod'), 5), (n('char_loam'), 3), (n('ember_gravel'), 2), (n('ash_sand'), 1)],
               sub=n('char_loam'), deep=n('cinderslate'), plants=[n('ash_fern'), n('ember_bloom'), n('ash_fern'), n('spire_thorn')],
               tree=(n('cinderwood_log'), n('cinderwood_leaves')), tree2=(n('cinderwood_log'), n('cinderwood_leaves')), hedge=n('cinderwood_leaves'),
               carpet='orange', carpet2='black', bed='black', metal='iron_bars', chandelier=prop('crimson_chandelier'),
               candelabra=prop('gothic_candelabra', 'south'), lamp_post=n('cinderslate_brick_wall'), bench=prop('vesper_settle', 'north'),
               clan_tag='vesper', brazier=n('bloodfire_brazier'), table=n('dining_table'), chair='velvet_chair', kit='ember_fen')
ASHEN = Style('ashen', 'ashen', 2, 'frost', 'moonhowl', gehena=True,
              wall=[(n('rimeslate_bricks'), 50), (n('rimeslate'), 8), (n('catacomb_slate_bricks'), 8)],
              walls_alt=[[(n('frostpine_planks'), 50), (n('stripped_frostpine_log') + '|axis=y', 4)], [(n('rimeslate_bricks'), 50), (n('catacomb_slate_bricks'), 8)],
                         [(n('frostpine_planks'), 40), (n('fur_block'), 6)]],
              wall_s=n('rimeslate_brick'), trim=n('catacomb_slate_bricks'), trim_s=n('catacomb_slate_brick'), quoin=n('frostpine_log'),
              roof=n('frostpine'), roof_core=n('frostpine_planks'), ridge=n('fur_block'), timber=n('frostpine_log'), planks=n('frostpine_planks'),
              wood=n('frostpine'), floor=n('frostpine_planks'), door=n('frostpine'), fence=n('frostpine_fence'), rail=n('frostpine_fence'),
              stone=n('catacomb_slate_bricks'), stone_s=n('catacomb_slate_brick'), light=n('rime_crystal_block'),
              road=[(n('rimeslate'), 4), (n('packed_sorrow_ice'), 1), (n('rime_snow_block'), 3), (n('catacomb_slate_bricks'), 2)], kerb=n('rimeslate_bricks'),
              ground=[(n('rime_snow_block'), 7), (n('pale_loam'), 2), (n('pale_sod'), 1)], sub=n('pale_loam'), deep=n('rimeslate'),
              plants=[n('frost_lichen'), n('rime_bloom'), n('rime_snow') + '|layers=1', n('frost_lichen')],
              tree=(n('frostpine_log'), n('frostpine_leaves')), tree2=(n('frostpine_log'), n('frostpine_leaves')), hedge=n('frostpine_leaves'),
              carpet='gray', carpet2='light_blue', bed='light_gray', metal='iron_bars', chandelier=prop('antler_chandelier'),
              candelabra=prop('bone_totem', 'south'), lamp_post=n('frostpine_fence'), bench=prop('log_bench', 'north'), clan_tag='fang',
              brazier=n('moonfire_brazier'), table=n('frostpine_slab') + '|type=top', chair='frost_armchair', kit='glacier_of_sorrow')
PENITENT = Style('penitent', 'penitent', 3, 'dawn', 'dawn', gehena=True,
                 wall=[(n('dunesandstone_bricks'), 55), (n('dunesandstone'), 8), (n('saltstone_bricks'), 6)],
                 walls_alt=[[(n('dunesandstone_bricks'), 55), (n('dunesandstone'), 8)], [(n('saltstone_bricks'), 55), (n('dunesandstone_bricks'), 6)],
                            [(n('dunecypress_planks'), 40), (n('dunesandstone_bricks'), 5)]],
                 wall_s=n('dunesandstone_brick'), trim=n('saltstone_bricks'), trim_s=n('saltstone_brick'), quoin=n('saltstone'),
                 roof=n('saltstone_brick'), roof_core=n('saltstone_bricks'), ridge=n('saltstone_brick_wall'), timber=n('dunecypress_log'),
                 planks=n('dunecypress_planks'), wood=n('dunecypress'), floor=n('dunecypress_planks'), door=n('dunecypress'),
                 fence=n('dunecypress_fence'), rail=n('saltstone_brick_wall'), stone=n('saltstone_bricks'), stone_s=n('saltstone_brick'),
                 light=n('salt_lantern'), road=[(n('saltstone_bricks'), 5), (n('dunesandstone_bricks'), 3), (n('salt_sand'), 1), (n('saltstone'), 2)],
                 kerb=n('saltstone'), ground=[(n('dune_sand'), 7), (n('salt_sand'), 2), (n('pale_sod'), 1)], sub=n('dunesandstone'), deep=n('dunesandstone'),
                 plants=[n('penitent_sage'), n('dune_candle'), n('salt_crust_flower'), n('penitent_sage')],
                 tree=(n('dunecypress_log'), n('dunecypress_leaves')), tree2=(n('dunecypress_log'), n('dunecypress_leaves')),
                 hedge=n('dunecypress_leaves'), carpet='yellow', carpet2='white', bed='white', metal='iron_bars', chandelier=prop('dawn_pendant'),
                 candelabra=prop('brass_candlestick', 'south'), lamp_post=n('saltstone_brick_wall'), bench=prop('chapel_pew', 'north'),
                 clan_tag='dawn', brazier=n('hunter_brazier'), table=n('dawn_desk'), chair='dawn_armchair', kit='penitent_dunes')


# ================================================================ furnishing
ROLE_TABLE = {'merchant': 'shop', 'smith': 'armoury', 'alchemist': 'apothecary', 'scholar': 'library', 'noble': 'treasury'}


def lamp(v, x, y, z, S, h=3, head=None):
    """Street lamp: post of S.lamp_post, a capital and the style's lantern."""
    v.fill(x, y, z, x, y + h - 1, z, S.lamp_post)
    v.put(x, y + h, z, head or S.lan())


def window(v, S, axis, fixed, u, y, h, out, glass=None, lintel=None):
    """Sash window: panes, a lintel in the wall plane and a sill stair outside (no hood)."""
    for yy in range(y, y + h):
        v.put(*v.wp(axis, fixed, u, yy), glass or S.pane)
    v.put(*v.wp(axis, fixed, u, y + h), lintel or S.quoin)
    x, y_, z = v.wp(axis, fixed, u, y - 1)
    if axis == 'x':
        z += out
    else:
        x += out
    v.soft(x, y_, z, SK.out_sill(axis, out, S.trim_s))


def ladder(v, x, z, y1, y2, facing='south'):
    for y in range(y1, y2 + 1):
        v.put(x, y, z, st('ladder', facing=facing))


def fireplace2(v, S, x, z, y, axis='z', inward='east'):
    """Compact hearth one block deep: cheeks, fire, mantel with candles, chimney breast to the ceiling."""
    for k in (-1, 1):
        X, Z = (x, z + k) if axis == 'z' else (x + k, z)
        v.put(X, y, Z, S.trim)
        v.put(X, y + 1, Z, stairs(S.trim_s, OPP[inward], 'top'))
        v.put(X, y + 2, Z, candle('red' if S.clan == 1 else 'white' if S.clan == 3 else 'brown', 2, True))
    v.put(x, y, z, 'campfire|lit=true,signal_fire=false' if not S.gehena else n('bone_campfire') + '|lit=true')
    v.put(x, y + 1, z, S.trim)
    v.put(x, y + 2, z, S.trim)
    v.put(x, y + 3, z, S.trim)


def shop_interior(v, S, role, rank, x1, z1, x2, z2, y, front_z):
    """Fit out a shop room (floor at y) for a denizen role; the counter faces front_z (local south)."""
    r = v.r
    cz = z2 - 2
    if role in ('merchant', 'alchemist'):
        for x in range(x1, x2):
            v.put(x, y, cz, S.f('desk', 'south'))
        v.put(x1 + 1, y + 1, cz, candle('', 3, True))
    if role == 'merchant':
        for x in range(x1, x2 + 1):
            v.put(x, y, z1, S.f('wares', 'south') if x % 2 else st('barrel', facing='up'))
            v.put(x, y + 1, z1, 'decorated_pot|facing=south' if x % 3 == 0 else st('barrel', facing='up'))
        v.loot(x2, y, z1, 'shop_' + S.id, barrel=True)
        v.put(x2, y, cz + 1, S.f('trunk', 'west'))
    elif role == 'smith':
        v.put(x1, y, z1, st('blast_furnace', facing='south', lit=True))
        v.put(x1 + 1, y, z1, 'lava_cauldron')
        v.put(x1 + 2, y, z1, 'smithing_table')
        v.put(x1 + 1, y, cz, st('anvil', facing='east'))
        v.put(x2, y, cz, st('grindstone', face='floor', facing='north'))
        for z in range(z1 + 1, z2, 2):
            v.put(x1 - 1 + 1, y + 1, z, prop('weapon_rack', 'east')) if x1 >= 1 else None
        v.loot(x2, y, z1, 'armoury_' + S.id)
        v.put(x2 - 1, y, z1, prop('weapon_rack', 'south'))
    elif role == 'alchemist':
        bench = {1: n('hemomancy_table'), 2: n('druids_cauldron'), 3: prop('holy_water_font', 'south')}[S.clan]
        v.put(x1, y, z1, 'brewing_stand')
        v.put(x1 + 1, y, z1, bench)
        v.put(x1 + 2, y, z1, 'water_cauldron|level=3')
        v.put(x2, y, z1, n('alchemists_bench'))
        for x in range(x1, x2 + 1):
            v.put(x, y + 2, z1, 'flower_pot' if x % 2 else candle('', 2, True))
        v.loot(x2, y, z1 + 1, 'apothecary_' + S.id, barrel=True)
    elif role == 'scholar':
        shelves(v, 'x', z1, x1, x2, y, 2, 'south')
        v.put((x1 + x2) // 2, y, cz, st('lectern', facing='south'))
        v.put(x1, y, cz, n('runeforge'))
        v.put(x2, y, cz, S.f('desk', 'south'))
        v.loot(x2, y, z2, 'library_' + S.id)
    v.npc((x1 + x2) // 2, y, cz - 1 if role in ('merchant', 'alchemist', 'scholar') else cz + 1, S.faction, role, rank)


def room(v, S, kind, x1, z1, x2, z2, y, rnd):
    """Furnish one domestic room (floor level y): parlour, bed, study, attic."""
    cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
    if kind == 'parlour':
        fireplace2(v, S, x1, cz, y, 'z', 'east')
        v.put(x1 + 2, y, cz - 1, prop(S.chair, 'west'))
        v.put(x1 + 2, y, cz + 1, prop(S.chair, 'west'))
        for z in range(cz - 1, cz + 2):
            v.soft(x1 + 1, y, z, f'{S.carpet}_carpet')
        v.put(x2, y, z2, S.f('hutch', 'west'))
        v.put(x2, y, z1 + 1, S.candelabra)
    elif kind == 'bed':
        bed(v, cx, y, z1 + 1, 'north', S.bed)
        v.put(cx, y, z1 + 2, S.f('trunk', 'south'))
        v.put(x1, y, z2, S.f('hutch', 'east'))
        v.put(x2, y, z1, prop('vanity_mirror', 'west') if S.clan == 1 else S.f('votives', 'south'))
        rug(v, cx - 1, z2 - 1, cx + 1, z2, y, S.carpet2)
    elif kind == 'study':
        shelves(v, 'z', x1, z1 + 1, z2, y, 2, 'east', True)
        v.put(cx + 1, y, cz, S.f('desk', 'west'))
        v.put(cx + 2, y, cz, prop(S.chair, 'west')) if cx + 2 <= x2 else None
    elif kind == 'attic':
        v.loot(x1, y, z1, 'house_' + S.id, 'south')
        v.put(x2, y, z1, st('barrel', facing='up'))
        v.put(x2, y + 1, z1, st('barrel', facing='up'))
        v.put(x1, y, z2, 'cobweb' if not S.gehena else candle('black', 2, False))
    if kind != 'attic':
        v.put(cx, y + 3, cz, S.chandelier if rnd.random() < .5 else S.f('pendant'))


def house(v, S, w, d, floors=3, shop=None, rank=2, bay=True, wallmix=None, mirror=None, exposed=(), dormers=True):
    """Terraced townhouse in a w x d lot. Front on local south: two-row yard (stoop, railing), raised ground
    floor, a two-storey bay, string courses and cornice, gable roof with dormers and a chimney stack.
    shop: a denizen role for the ground floor (shop front, counter, goods, marker)."""
    r = v.r
    G = v.G
    y0 = G + 2
    e = d - 3
    top = y0 + 5 * floors - 1
    wm = mixer(wallmix or S.wall)
    mirror = r.random() < .5 if mirror is None else mirror
    M = (lambda u: w - 1 - u) if mirror else (lambda u: u)
    du = M(2)
    bc = M(w - 3) if w >= 7 else None
    cols = list(range(2, w - 2, 2)) or [w // 2]
    nb = 2 if bay and bc is not None and floors >= 2 else 0
    if shop:
        nb = 0
    v.fill(0, G, 0, w - 1, G, e, S.stone)
    v.fill(1, G + 1, 1, w - 2, G + 1, e - 1, S.floor)
    v.walls(0, G + 1, 0, w - 1, top, e, wm)
    v.air(1, y0, 1, w - 2, top - 1, e - 1)
    for x in range(w):
        for z in (0, e):
            v.put(x, G + 1, z, S.stone)
    for z in range(e + 1):
        for x in (0, w - 1):
            v.put(x, G + 1, z, S.stone)
    for f in range(1, floors):
        yf = y0 + 5 * f - 1
        v.fill(1, yf, 1, w - 2, yf, e - 1, S.floor)
        for x in range(w):
            v.put(x, yf, e, S.trim)
            v.put(x, yf, 0, S.trim)
    v.fill(1, top, 1, w - 2, top, e - 1, S.floor)
    for y in range(G + 2, top + 1):
        if (y - G) % 2 == 0:
            for x, z in ((0, e), (w - 1, e), (0, 0), (w - 1, 0)):
                v.put(x, y, z, S.quoin)
    # ---- facade
    for f in range(floors):
        yf = y0 + 5 * f
        for u in cols:
            uu = M(u)
            if f < nb and abs(uu - bc) <= 1:
                continue
            if f == 0 and (uu == du or shop):
                continue
            window(v, S, 'x', e, uu, yf + 1, 3 if f < floors - 1 or floors < 3 else 2, 1)
            window(v, S, 'x', 0, uu, yf + 1, 2, -1)
        for side in exposed:
            xs = 0 if side == 'w' else w - 1
            for z in range(2, e - 1, 3):
                window(v, S, 'z', xs, z, yf + 1, 2, -1 if side == 'w' else 1)
    # bay window
    for f in range(nb):
        yf = y0 + 5 * f
        for u in (bc - 1, bc, bc + 1):
            v.put(u, yf, e + 1, S.trim)
            v.put(u, yf + 1, e + 1, S.pane)
            v.put(u, yf + 2, e + 1, S.pane)
            v.put(u, yf + 3, e + 1, S.trim)
            v.put(u, yf + 1, e, 'air')
            v.put(u, yf + 2, e, 'air')
            if f == 0:
                v.put(u, G + 1, e + 1, S.stone)
        v.put(bc - 2, yf + 2, e + 1, S.f('sconce', 'south')) if f == 0 and bc - 2 != du else None
    if nb:
        for u in (bc - 1, bc, bc + 1):
            v.put(u, y0 + 5 * nb - 1, e + 1, stairs(S.roof, 'north'))
    # door, stoop, railing
    v.door2(du, y0, e, S.door, 'south')
    v.put(du, y0 + 2, e, S.pane)
    v.put(du, y0 + 3, e, S.quoin)
    v.put(du, G + 1, e + 1, stairs(S.stone_s, 'north'))
    v.soft(du + (1 if not mirror else -1), y0 + 2, e + 1, S.f('sconce', 'south'))
    for x in range(w):
        if x != du and not (nb and abs(x - bc) <= 1):
            v.soft(x, G + 1, e + 1, plant(S, r) if r.random() < .6 else 'air')
        v.put(x, G + 1, e + 2, 'air' if x == du else S.rail)
    v.put(0, G + 2, e + 2, S.lan('south')) if r.random() < .5 else None
    # shop front
    if shop:
        for u in range(1, w - 1):
            if u != du:
                v.put(u, y0, e, S.planks)
                v.put(u, y0 + 1, e, S.pane)
                v.put(u, y0 + 2, e, S.pane)
            v.put(u, y0 + 3, e, S.planks if u != du else S.quoin)
            v.put(u, y0 + 4, e + 1, stairs(S.wood if not S.gehena else S.wood, 'north'))
        sc = M(w - 3)
        v.put(sc, y0 + 3, e + 1, S.ban('south'))
        shop_interior(v, S, shop, rank, 1, 1, w - 2, e - 1, y0, e)
    # ---- interior
    kinds = ['parlour', 'bed', 'study', 'bed']
    for f in range(floors):
        yf = y0 + 5 * f
        if f == 0 and shop:
            continue
        room(v, S, kinds[f % 4], 1, 1, w - 2, e - 1, yf, r)
    lx = M(w - 2)
    ladder(v, lx, 1, y0, top, 'south')
    for y in range(y0, top + 1):
        v.put(lx, y, 1, st('ladder', facing='south'))
    # ---- cornice and roof
    ring_trim(v, 0, 0, w - 1, e, top, S.trim_s, 'top')
    rf, rc = r.choice(S.roofs) if getattr(S, 'roofs', None) else (S.roof, S.roof_core)
    peak = v.gable(0, 0, w - 1, e, top + 1, 'x', rf, rc, 1, 1, wm, None, S.ridge)
    room(v, S, 'attic', 1, 2, w - 2, e - 2, top + 1, r)
    if dormers and w >= 7:
        for u in cols[::2] if w > 8 else [M(w - 3)]:
            S_dormer(v, u, e, top + 2, S, wm, rf)
    chimney(v, M(0) if not mirror else w - 2, e // 2, top + 1, peak + 1, S.stone, slab(S.stone_s, 'bottom'))
    return top


def S_dormer(v, u, front, yb, S, wm, roof=None):
    """Gabled dormer on a south roof slope (face in the front wall plane)."""
    SK.dormer(v, 'x', 'south', u, front, yb, roof or S.roof, wm, S.pane, 2)


# ================================================================ pieces, streets and lots
OUTER_D = 42   # outer-ring pieces are 49 x 42 so the ring ends 115 blocks from the centre (limit 116 with beard_box)
MAX_DIST = {1: 80, 2: 116}
ADAPT_PAD = {'beard_box': 12, 'beard_thin': 12, 'bury': 12, 'encapsulate': 12}


def piece(sid, name, S, G, H, seed, ground=True, sz=CELL):
    t = P(f'towns/{sid}/{name}', G, H, seed, sz=sz)
    t.trim = S.trim_s
    t.jamb = t.mull = None
    t.style = S
    t.walls_on = ()
    if ground:
        t.terrain(mixer(S.ground), S.sub, S.deep, 16)
    return t


def is_road(t, x, z):
    k = t.at(x, t.G, z) or ''
    return any(r in k for r, _ in t.style.road)


def streets(t, S, walls=(), cross=True, edge=True, wcross=2):
    """Road grid: the cross through the middle of the cell (5 wide) and a 2-wide street on each edge
    (4 wide where two cells meet). Walled sides keep an inner street instead."""
    G = t.G
    road = mixer(S.road)
    for x in range(CELL):
        for z in range(CELL):
            onx = abs(x - C) <= wcross and cross
            onz = abs(z - C) <= wcross and cross
            e = edge and (x <= 1 or x >= 47 or z <= 1 or z >= 47)
            if 's' in walls and z >= 42:
                e = z <= 43 and edge
                onx = onx and z <= 43
            if 'w' in walls and x <= 6:
                e = x >= 5 and edge
                onz = onz and x >= 5
            if 'e' in walls and x >= 42:
                e = x <= 43 and edge
                onz = onz and x <= 43
            if 'w' in walls and 's' in walls and x <= 4 and z >= 42:
                e = False
            if 'e' in walls and 's' in walls and x >= 44 and z >= 42:
                e = False
            if onx or onz or e:
                t.put(x, G, z, road)
    # drains and kerbs along the cross
    if cross:
        for i in range(CELL):
            for a, b in ((C - wcross - 1, i), (C + wcross + 1, i)):
                for X, Z in ((a, b), (b, a)):
                    k = t.at(X, G, Z)
                    if k and not is_road(t, X, Z):
                        t.put(X, G, Z, S.kerb)


def lots(walls=()):
    """The four blocks between streets: [(x1, z1, x2, z2, quadrant)]."""
    xs = [(2, 21), (27, 46)]
    zs = [(2, 21), (27, 46)]
    out = []
    for qz, (z1, z2) in enumerate(zs):
        for qx, (x1, x2) in enumerate(xs):
            if 's' in walls and qz == 1:
                z2 = 41
            if 'w' in walls and qx == 0:
                x1 = 7
            if 'e' in walls and qx == 1:
                x2 = 41
            out.append((x1, z1, x2, z2, ('n' if qz == 0 else 's') + ('w' if qx == 0 else 'e')))
    return out


def toward_cross(q):
    """The side of a quadrant facing the main cross street along x (the street between north and south blocks)."""
    return 'south' if q[0] == 'n' else 'north'


def terrace(t, S, x1, z1, x2, z2, face, shops=(), rank=2, floors=(2, 4), exposed=True, r=None):
    """A row of terraced houses filling the rectangle, fronts toward face. shops: roles for the first houses."""
    r = r or t.r
    v = lot(t, x1, z1, x2, z2, face)
    Wl = v.w
    widths = []
    left = Wl
    while left > 0:
        w = r.choice((7, 7, 8, 9))
        if left - (w - 1) < 6:
            w = left if not widths else left + 1
        widths.append(w)
        left -= w - (1 if len(widths) > 1 else 0)
        if left <= 0:
            break
    x = 0
    shops = list(shops)
    for i, w in enumerate(widths):
        w = min(w, Wl - x)
        if w < 5:
            break
        sub = View(v, x, 0, w, v.d)
        ex = (('w',) if i == 0 else ()) + (('e',) if x + w >= Wl else ())
        role = shops.pop(0) if shops else None
        house(sub, S, w, v.d, r.randint(*floors), role, rank, wallmix=r.choice(S.walls_alt), exposed=ex if exposed else ())
        x += w - 1
    return v


def garden(t, S, x1, z1, x2, z2, fountain=True, statue_mat=None):
    """A railed garden square: hedges, paths, trees, benches, lamps and a fountain or statue."""
    r = t.r
    G = t.G
    cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2)
            path_ = abs(x - cx) <= 1 or abs(z - cz) <= 1
            t.put(x, G, z, S.kerb if edge else mixer(S.road) if path_ else mixer(S.ground))
            if edge and not (abs(x - cx) <= 1 or abs(z - cz) <= 1):
                t.put(x, G + 1, z, S.rail)
            elif x in (x1 + 1, x2 - 1) or z in (z1 + 1, z2 - 1):
                if not path_:
                    t.put(x, G + 1, z, leaves(S.hedge))
            elif not path_ and r.random() < .3:
                t.put(x, G + 1, z, plant(S, r))
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        t.put(x, G + 1, z, S.stone)
        t.put(x, G + 2, z, S.light)
    for qx, qz in ((x1 + 4, z1 + 4), (x2 - 4, z1 + 4), (x1 + 4, z2 - 4), (x2 - 4, z2 - 4)):
        if x2 - x1 >= 12:
            tree2(t, qx, G + 1, qz, r.randint(5, 8), S.tree[0], S.tree[1], 2.4)
    for dx, dz, f in ((-3, 0, 'east'), (3, 0, 'west'), (0, -3, 'south'), (0, 3, 'north')):
        t.put(cx + dx * 1, G + 1, cz + dz * 1, 'air')
    if fountain:
        t.disk(cx, G, cz, 2.6, S.stone)
        t.ring(cx, G + 1, cz, 2.6, slab(S.stone_s, 'bottom') if not S.gehena else slab(S.stone_s), 1)
        t.disk(cx, G + 1, cz, 1.6, 'water' if S.clan != 1 else n('blood_basin') + '|blood=4,powered=false')
        t.fill(cx, G + 1, cz, cx, G + 3, cz, S.trim)
        t.put(cx, G + 4, cz, S.light)
    else:
        statue(t, cx, G + 1, cz, 'south', statue_mat or S.trim, S.quoin)
    for dx, dz, f in ((-4, -1, 'east'), (4, 1, 'west'), (-1, 4, 'north'), (1, -4, 'south')):
        if t.at(cx + dx, G + 1, cz + dz) in (None, 'air'):
            t.put(cx + dx, G + 1, cz + dz, prop(S.bench.split('|')[0].split(':')[1], f) if ':' in S.bench else S.bench)


def street_lamps(t, S, every=8):
    """Lamps along the kerbs of the cross street and benches/bins between them."""
    G = t.G
    for i in range(3, CELL - 3, every):
        for X, Z in ((C - 3, i), (C + 3, i), (i, C - 3), (i, C + 3)):
            if abs(X - C) <= 3 and abs(Z - C) <= 3:
                continue
            if t.at(X, G + 1, Z) in (None, 'air') and t.at(X, G, Z) == S.kerb and t.at(X, G + 2, Z) in (None, 'air'):
                lamp(t, X, G + 1, Z, S, 3)


def wall_run(t, S, side, kind, gate=False, towers=(), h=None):
    """Boundary on one side of the cell (local south of a view facing side), 49 long.
    kind: 'rail' (plinth, iron railing, brick piers), 'palisade' (logs), 'curtain' (stone wall with walk
    and crenels), 'great' (mega-city wall). towers: 'l' / 'r' put a corner tower at that end."""
    v = lot(t, 0, 0, CELL - 1, CELL - 1, {'s': 'south', 'n': 'north', 'e': 'east', 'w': 'west'}.get(side, side))
    G = v.G
    r = t.r
    wm = mixer(S.wall)
    if kind == 'rail':
        for u in range(CELL):
            if gate and abs(u - C) <= 2:
                continue
            v.put(u, G, 45, S.stone)
            v.put(u, G + 1, 45, S.trim)
            pier = u % 6 == 0 or (gate and abs(u - C) == 3)
            if pier:
                v.fill(u, G + 1, 45, u, G + 3, 45, S.quoin)
                v.put(u, G + 4, 45, S.light)
            else:
                v.put(u, G + 2, 45, S.rail)
                v.put(u, G + 3, 45, S.rail)
            v.soft(u, G + 1, 44, leaves(S.hedge)) if not pier and u % 3 else None
        if gate:
            for u in (C - 3, C + 3):
                v.fill(u, G + 1, 45, u, G + 5, 45, S.quoin)
                v.put(u, G + 6, 45, S.light)
            for u in range(C - 2, C + 3):
                v.put(u, G + 6, 45, S.rail)
            v.put(C, G + 7, 45, S.ban('south'))
    elif kind == 'norse':
        bj_wall(v, S, gate, towers, h)
    elif kind == 'palisade':
        H = h or 6
        for u in range(CELL):
            if gate and abs(u - C) <= 2:
                continue
            top = G + H - (u % 2)
            v.fill(u, G + 1, 45, u, top, 45, lg(S.timber, 'y'))
            v.put(u, top + 1, 45, S.fence)
            v.put(u, G + 3, 44, stairs(S.wood, 'north', 'top')) if u % 3 else v.put(u, G + 3, 44, S.planks)
        for u in range(0, CELL, 3):
            v.put(u, G + 1, 47, n('sharpened_stake') + '|facing=south') if not gate or abs(u - C) > 4 else None
        if gate:
            for u in (C - 3, C + 3):
                v.fill(u, G + 1, 45, u, G + H + 3, 45, lg(S.timber, 'y'))
                v.fill(u, G + 1, 44, u, G + H + 3, 44, lg(S.timber, 'y'))
                v.put(u, G + H + 4, 45, S.light)
            for u in range(C - 3, C + 4):
                v.put(u, G + H + 2, 45, lg(S.timber, 'x'))
                v.put(u, G + H + 3, 45, S.fence)
            v.put(C, G + H + 1, 46, S.ban('south'))
            v.put(C - 2, G + H + 1, 46, n('skull_pike') + '|facing=south') if False else None
    else:
        great = kind == 'great'
        H = h or (15 if great else 9)
        z1, z2 = (43, 47) if great else (44, 46)
        for u in range(CELL):
            for z in range(z1, z2 + 1):
                v.fill(u, G, z, u, G + H, z, wm)
            v.put(u, G + H + 1, z2, S.quoin if u % 2 else 'air')
            v.put(u, G + H + 1, z1, S.rail if u % 2 == 0 else 'air')
            v.put(u, G + H - 2, z2 + 1, stairs(S.trim_s, 'north', 'top'))
            if u % 8 == 4:
                v.fill(u, G, z2 + 1, u, G + H - 3, z2 + 1, S.trim)
                v.put(u, G + H - 2, z2 + 1, S.trim)
            if u % 8 == 0 and great:
                v.put(u, G + H - 5, z2, 'iron_bars')
                v.put(u, G + H - 6, z2, 'iron_bars')
        ring_trim(v, 0, z1, CELL - 1, z2, G + 1, S.trim_s, 'bottom')
        for u in range(0, CELL, 12):
            v.put(u + 2, G + H - 1, z1 - 1, S.lan('north'))
        # walk access stair on the inner face
        for k in range(H):
            v.put(8 + k, G + 1 + k, z1 - 1, stairs(S.trim_s, 'east'))
            v.put(8 + k, G + k, z1 - 1, S.trim) if k else None
        v.air(8, G + 2, z1, 8 + H - 1, G + H, z1) if False else None
        for u in range(CELL):
            v.put(u, G + H, z1, S.floor if False else v.at(u, G + H, z1))
        if gate:
            gh = H - 4
            v.air(C - 2, G + 1, z1, C + 2, G + gh, z2)
            v.fill(C - 2, G, z1, C + 2, G, z2 + 1, mixer(S.road))
            for z in range(z1, z2 + 1):
                v.put(C - 2, G + gh, z, stairs(S.trim_s, 'east', 'top'))
                v.put(C + 2, G + gh, z, stairs(S.trim_s, 'west', 'top'))
            for u in range(C - 1, C + 2):
                v.put(u, G + gh, z2, 'iron_bars')
                v.put(u, G + gh - 1, z2, 'iron_bars')
            # gate towers
            for u in (C - 5, C + 5):
                gate_tower(v, S, u, (z1 + z2) // 2, G, H + 8, 3.2 if great else 2.6)
            v.put(C, G + gh + 2, z2 + 1, S.ban('south'))
            v.put(C - 1, G + gh + 2, z2 + 1, S.lan('south'))
            v.put(C + 1, G + gh + 2, z2 + 1, S.lan('south'))
        for end in towers:
            gate_tower(v, S, 2 if end == 'l' else CELL - 3, (z1 + z2) // 2, G, H + 10, 4.5 if great else 3.5, cap=True)


def gate_tower(v, S, cx, cz, G, h, rad, cap=True):
    wm = mixer(S.wall)
    v.cyl(cx, G, cz, G + h, rad, wm, 1.2)
    for y in range(G + 1, G + h):
        v.disk(cx, y, cz, rad - 1.2, 'air')
    for y in range(G + 4, G + h - 2, 5):
        v.disk(cx, y, cz, rad - 1, S.floor)
        for dx, dz in ((0, round(rad)), (0, -round(rad)), (round(rad), 0), (-round(rad), 0)):
            v.put(cx + dx, y + 2, cz + dz, S.pane)
    for (x, z) in v.ring_cells(cx, cz, rad + .6):
        dx, dz = x - cx, z - cz
        f = ('west' if dx > 0 else 'east') if abs(dx) >= abs(dz) else ('north' if dz > 0 else 'south')
        v.soft(x, G + h, z, stairs(S.trim_s, f, 'top'))
        v.soft(x, G + h + 1, z, S.rail if (x + z) % 2 else S.quoin)
    v.disk(cx, G + h, cz, rad - .2, S.floor)
    if cap:
        v.cone(cx, G + h + 2, cz, rad + .4, int(rad * 2.6) + 3, S.roof_core, [S.light, 'lightning_rod'])
    v.put(cx, G + h + 1, cz, 'air')
    v.chandelier(cx, G + h - 1, cz, S.lan(), 1)


# ================================================================ layout simulation and preview
SIDES = 'nesw'
SV = {'n': (0, -1), 'e': (1, 0), 's': (0, 1), 'w': (-1, 0)}


def rot_side(side, r):
    return SIDES[(SIDES.index(side) + r) % 4]


def simulate(spec, built, seed, start=None):
    """Assemble one layout as the jigsaw placer would: breadth first from the core, a random piece per
    exit, rejected when its cell is taken or beyond the ring. Returns {cell: (piece id, rotation)}."""
    r = random.Random(seed)
    core = start or r.choice(spec['pools']['core'])
    rot0 = r.randrange(4)
    occ = {(0, 0): (core, rot0)}
    queue = [((0, 0), core, rot0)]
    lim = 2 if spec.get('outer') else 1
    while queue:
        cell, pid, rot = queue.pop(0)
        for side, pool in built[pid]['exits']:
            ws = rot_side(side, rot)
            dx, dz = SV[ws]
            tc = (cell[0] + dx, cell[1] + dz)
            if tc in occ or max(abs(tc[0]), abs(tc[1])) > lim:
                continue
            cands = spec['pools'][pool]
            child = r.choice(cands)
            crot = (SIDES.index(OPPS[ws])) % 4
            occ[tc] = (child, crot)
            queue.append((tc, child, crot))
    return occ


OPPS = {'n': 's', 's': 'n', 'e': 'w', 'w': 'e'}


def compose(occ, built, G, H):
    xs = [c[0] for c in occ]
    zs = [c[1] for c in occ]
    mx, mz = min(xs), min(zs)
    nx, nz = max(xs) - mx + 1, max(zs) - mz + 1
    big = T('preview', nx * CELL, G + H, nz * CELL, G, 1)
    for (cx, cz), (pid, rot) in occ.items():
        t = built[pid]['t']
        w_, d_ = t.sx, t.sz
        ox, oz = (cx - mx) * CELL + (CELL - d_ if rot == 1 else 0), (cz - mz) * CELL + (CELL - d_ if rot == 2 else 0)
        for (x, y, z), k in t.b.items():
            u, v = ((x, z), (d_ - 1 - z, x), (w_ - 1 - x, d_ - 1 - z), (z, w_ - 1 - x))[rot]
            big.b[(ox + u, y, oz + v)] = rot_state(k, rot)
            if (x, y, z) in t.skirt:
                big.skirt.add((ox + u, y, oz + v))
    return big


# ================================================================ data
def gehena_remap(t, kit):
    """Swap any vanilla terrain or masonry left in a Gehena piece for the biome kit (tools/gehena_palette.py)."""
    cache = {}
    for p, k in list(t.b.items()):
        if k in cache:
            if cache[k]:
                t.b[p] = cache[k]
            continue
        name, _, pr = k.partition('|')
        vid = name[10:] if name.startswith('minecraft:') else name
        new = None
        if ':' not in vid:
            tgt = GP.target(vid, kit)
            if tgt:
                if tgt.startswith('minecraft:'):
                    new = tgt[10:]
                else:
                    allowed = GP.props_of(tgt)
                    props = [kv for kv in pr.split(',') if kv and kv.split('=')[0] in allowed]
                    new = 'noctis:' + tgt + ('|' + ','.join(props) if props else '')
        cache[k] = new
        if new:
            t.b[p] = new


def finish(t, spec, kind):
    """Gore pass, Gehena remap, jigsaws, save, validate."""
    S = spec['style']
    plan = spec.get('gore', {}).get(kind) or spec.get('gore', {}).get('*')
    if plan:
        SK.GORE_PLAN[t.id] = plan
        SK.gore_dress(t, t.id)
    if S.gehena:
        gehena_remap(t, S.kit)
    t.place_jigs()
    size, count = t.save()
    errs = validate(t)
    for e in errs[:12]:
        print('  INVALID', t.id, e)
    return size, count


def write_pools(sid, spec, built):
    pools = {}
    for pid, b in built.items():
        for pool in b['pools']:
            pools.setdefault(pool, []).append((pid, b.get('weight', 1)))
    for pool, members in pools.items():
        name = n(sid) if pool == 'core' else n(f'towns/{sid}/{pool}')
        path = W / 'template_pool' / ((sid + '.json') if pool == 'core' else f'towns/{sid}/{pool}.json')
        put_json(path, {'name': name, 'fallback': 'minecraft:empty', 'elements': [
            {'weight': w, 'element': {'element_type': 'minecraft:single_pool_element', 'location': n(built[pid]['t'].id),
                                      'processors': 'minecraft:empty', 'projection': 'rigid'}} for pid, w in members]})


def write_structure(sid, spec, G):
    put_json(D / 'tags/worldgen/biome/has_structure' / (sid + '.json'),
             {'values': [b if b.startswith('#') else {'id': b, 'required': False} for b in spec['biomes']]})
    ring = 2 if spec.get('outer') else 1
    md = MAX_DIST[ring]
    adapt = spec.get('terrain', 'beard_box')
    # 26.1 refuses a jigsaw whose horizontal reach plus the terrain adaptation padding exceeds 128.
    assert md + ADAPT_PAD.get(adapt, 0) <= 128, (sid, md, adapt)
    # every piece must fit inside the reach: core centre 24, two rings of 49, the outer ring OUTER_D deep
    reach = (CELL * 2 + OUTER_D - 1 - C) if ring == 2 else (CELL * 2 - 1 - C)
    assert reach <= md, (sid, reach, md)
    put_json(W / 'structure' / (sid + '.json'), {
        'type': 'minecraft:jigsaw', 'biomes': '#noctis:has_structure/' + sid,
        'max_distance_from_center': md, 'size': 6, 'spawn_overrides': {}, 'start_pool': n(sid),
        'step': 'surface_structures', 'terrain_adaptation': spec.get('terrain', 'beard_box'), 'use_expansion_hack': False,
        'start_height': {'absolute': -1 - G}, 'project_start_to_heightmap': 'WORLD_SURFACE_WG'})


# ================================================================ big buildings
def shell(v, S, x1, z1, x2, z2, y0, floors, wm, step=3, doors=(), fh=5, quoin=True, band_=True, win_h=2, glass=None, skip=None):
    """Masonry box: walls, floor slabs, quoins, string courses, windows on all faces, cornice. Returns top."""
    top = y0 + fh * floors - 1
    v.fill(x1, y0 - 1, z1, x2, y0 - 1, z2, S.floor)
    v.walls(x1, y0 - 1, z1, x2, top, z2, wm)
    v.air(x1 + 1, y0, z1 + 1, x2 - 1, top - 1, z2 - 1)
    for f in range(1, floors):
        yf = y0 + fh * f - 1
        v.fill(x1 + 1, yf, z1 + 1, x2 - 1, yf, z2 - 1, S.floor)
        if band_:
            SK.band(v, x1, z1, x2, z2, yf, S.trim)
    v.fill(x1 + 1, top, z1 + 1, x2 - 1, top, z2 - 1, S.floor)
    if quoin:
        for y in range(y0, top + 1):
            if (y - y0) % 2 == 0:
                for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
                    v.put(x, y, z, S.quoin)
    for f in range(floors):
        yf = y0 + fh * f
        for x in range(x1 + 2, x2 - 1, step):
            for z, o in ((z1, -1), (z2, 1)):
                if skip and skip(x, z, f):
                    continue
                window(v, S, 'x', z, x, yf + 1, win_h, o, glass)
        for z in range(z1 + 2, z2 - 1, step):
            for x, o in ((x1, -1), (x2, 1)):
                if skip and skip(x, z, f):
                    continue
                window(v, S, 'z', x, z, yf + 1, win_h, o, glass)
    ring_trim(v, x1, z1, x2, z2, top, S.trim_s, 'top')
    ring_trim(v, x1, z1, x2, z2, y0 - 1, S.stone_s, 'bottom')
    return top


def porch(v, S, cx, z, y0, w=5, depth=3, h=None):
    """Columned porch on the front (local south) of a building whose front wall is at row z."""
    h = h or 4
    for x in range(cx - w // 2, cx + w // 2 + 1):
        for dz in range(1, depth + 1):
            v.put(x, y0 - 1, z + dz, S.stone)
            v.air(x, y0, z + dz, x, y0 + h - 1, z + dz)
        v.put(x, y0 + h, z + depth, S.trim)
        v.put(x, y0 + h + 1, z + depth, stairs(S.roof, 'north'))
        for dz in range(1, depth):
            v.put(x, y0 + h, z + dz, S.floor)
            v.put(x, y0 + h + 1, z + dz, S.rail)
    for x in (cx - w // 2, cx + w // 2):
        v.put(x, y0, z + depth, S.f('plinth'))
        for y in range(y0 + 1, y0 + h - 1):
            v.put(x, y, z + depth, S.f('pillar'))
        v.put(x, y0 + h - 1, z + depth, S.f('capital'))
    for x in range(cx - w // 2 + 1, cx + w // 2):
        v.put(x, y0 - 1, z + depth + 1, stairs(S.stone_s, 'north'))
    v.chandelier(cx, y0 + h - 1, z + 2, S.lan(), 1)


def manor(v, S, w, d, floors=3, rank=4, extra=('scholar',), tower=True, wallmix=None, lord='noble', treasury='treasury'):
    """The ranking noble's manor: porch, corner tower, steep hipped roof with dormers and chimneys.
    Ground: hall with a grand stair, dining room and library; first floor: the lord's study
    (noble marker, treasury); upper: bedrooms and a gallery."""
    r = v.r
    G = v.G
    y0 = G + 2
    e = d - 5
    wm = mixer(wallmix or S.wall)
    cx = w // 2
    top = shell(v, S, 0, 0, w - 1, e, y0, floors, wm, 3, skip=lambda x, z, f: f == 0 and z == e and abs(x - cx) <= 2)
    v.fill(0, G, 0, w - 1, G, e, S.stone)
    # interior partitions with doorways
    pa, pb = w // 3, w - 1 - w // 3
    for f in range(floors):
        yf = y0 + 5 * f
        for x in (pa, pb):
            v.fill(x, yf, 1, x, yf + 3, e - 1, wm)
            v.air(x, yf, e // 2, x, yf + 2, e // 2 + 1)
            v.put(x, yf + 3, e // 2, S.trim)
            v.put(x, yf + 3, e // 2 + 1, S.trim)
    # door and porch
    v.air(cx - 1, y0, e, cx + 1, y0 + 2, e)
    v.door2(cx, y0, e, S.door, 'south')
    v.put(cx - 1, y0, e, S.f('pillar'))
    v.put(cx + 1, y0, e, S.f('pillar'))
    v.put(cx - 1, y0 + 1, e, S.f('pillar'))
    v.put(cx + 1, y0 + 1, e, S.f('pillar'))
    v.put(cx, y0 + 2, e, S.pane)
    v.put(cx - 1, y0 + 2, e, S.f('capital'))
    v.put(cx + 1, y0 + 2, e, S.f('capital'))
    porch(v, S, cx, e, y0, 7, 3)
    # entrance hall: grand stair, runner, chandelier
    for z in range(2, e):
        v.put(cx, y0, z, S.f('runner', 'north'))
    v.stair_run(pa + 1, y0, 2, 1, 0, 5, S.wood, 1, S.planks) if pb - pa > 7 else None
    v.air(pa + 1, y0 + 4, 2, pa + 5, y0 + 4, 2)
    v.chandelier(cx, y0 + 3, e // 2, S.chandelier, 1)
    # dining room (left): long table and chairs; library (right)
    for z in range(2, e - 1):
        v.put(pa // 2, y0, z, n('dining_table') + '|facing=north' if S.clan == 1 else S.table)
        v.put(pa // 2 - 1, y0, z, prop(S.chair, 'east'))
        v.put(pa // 2 + 1, y0, z, prop(S.chair, 'west'))
        if z % 2:
            v.put(pa // 2, y0 + 1, z, S.candelabra if S.clan == 1 else candle('', 3, True))
    fireplace2(v, S, 1, e // 2, y0, 'z', 'east') if e > 6 else None
    v.chandelier(pa // 2, y0 + 3, e // 2, S.chandelier, 1)
    shelves(v, 'z', w - 2, 2, e - 2, y0, 3, 'west')
    shelves(v, 'x', 1, pb + 1, w - 3, y0, 3, 'south')
    v.put((pb + w) // 2, y0, e // 2, S.f('desk', 'south'))
    v.put((pb + w) // 2, y0, e // 2 + 1, prop(S.chair, 'north'))
    v.npc((pb + w) // 2, y0, e // 2 + 2, S.faction, extra[0], max(2, rank - 1)) if extra else None
    v.chandelier((pb + w) // 2, y0 + 3, e // 2, S.chandelier, 1)
    # first floor: the lord's study and treasury
    if floors >= 2:
        y1 = y0 + 5
        v.put(cx, y1, 2, prop('velvet_throne', 'south') if S.clan == 1 else S.f('armchair', 'south'))
        v.put(cx - 2, y1, 2, S.ban('south'))
        v.put(cx + 2, y1, 2, S.ban('south'))
        v.put(cx, y1, 4, S.f('desk', 'north'))
        rug(v, cx - 2, 3, cx + 2, e - 2, y1, S.carpet, S.carpet2)
        v.npc(cx, y1, 5, S.faction, lord, rank)
        v.loot(pa + 1, y1, 1, treasury + '_' + S.id, 'south')
        v.loot(pb - 1, y1, 1, treasury + '_' + S.id, 'south')
        v.put(cx, y1 + 3, e // 2, S.chandelier)
        for x in range(1, pa):
            bed(v, x, y1, 1, 'north', S.bed) if x % 3 == 1 else None
        v.put(pa // 2, y1 + 3, e // 2, S.f('pendant'))
        v.put((pb + w) // 2, y1, 2, prop('vanity_mirror', 'south') if S.clan == 1 else S.f('hutch', 'south'))
        bed(v, (pb + w) // 2, y1, 3, 'north', S.bed)
        v.put((pb + w) // 2, y1 + 3, e // 2, S.f('pendant'))
    for f in range(2, floors):
        yf = y0 + 5 * f
        for x in range(2, w - 2, 4):
            v.put(x, yf, 1, S.f('settle', 'south'))
            v.put(x, yf + 3, e // 2, S.chandelier)
    for f in range(floors):
        yf = y0 + 5 * f
        ladder(v, w - 2, e - 1, yf, yf + 4, 'north') if f < floors - 1 else None
    peak = v.hip(0, 0, w - 1, e, top + 1, S.roof, S.roof_core, 1, 1)
    for x in range(3, w - 3, 5):
        SK.dormer(v, 'x', 'south', x, e, top + 2, S.roof, wm, S.pane, 2) if abs(x - cx) > 1 else None
    for x in (2, w - 4):
        chimney(v, x, e // 2, top + 1, min(peak + 2, top + 9), S.stone, slab(S.stone_s))
    # ridge cresting
    for (x, y, z), k in list(v.b.items()) if False else []:
        pass
    if tower:
        tx = w - 2 if r.random() < .5 else 1
        gate_tower(v, S, tx, e, G + 1, 5 * floors + 4, 2.6)
    v.put(cx - 3, y0 + 2, e + 1, S.f('sconce', 'south'))
    v.put(cx + 3, y0 + 2, e + 1, S.f('sconce', 'south'))
    return top


def hall(v, S, w, d, h, kind, rank=3, roles=(), glass=None, butt=True):
    """Gothic hall, long axis z, front gable on local south with a rose window and a pointed doorway.
    kind: opera (stage, curtains, stalls, side boxes), chapel (pews, altar, font), moot (long tables,
    high seat, hearths), guild (tables, bounty board, counters), salon (armchairs, bar, music)."""
    r = v.r
    G = v.G
    y0 = G + 2
    wm = mixer(S.wall)
    glass = glass or S.pane
    sb = S.trim_s
    v.fill(0, G, 0, w - 1, G + 1, d - 1, S.stone)
    v.walls(0, y0, 0, w - 1, y0 + h, d - 1, wm)
    v.air(1, y0, 1, w - 2, y0 + h + 20, d - 2)
    v.fill(1, G + 1, 1, w - 2, G + 1, d - 2, S.floor)
    for z in range(0, d, 4):
        for x in (0, w - 1):
            v.fill(x, y0, z, x, y0 + h, z, S.trim)
            if butt:
                buttress(v, x, z, 'west' if x == 0 else 'east', y0, h - 1, S.stone, S.stone_s, 2)
                pinnacle(v, x + (-1 if x == 0 else 1), y0 + h, z, S.rail, [S.light], 1)
    for z in range(2, d - 2, 4):
        for x, o in ((0, -1), (w - 1, 1)):
            v.lancet('z', x, z, y0 + 2, h - 4, glass, 1, S.trim, o)
    ring_trim(v, 0, 0, w - 1, d - 1, y0 + h, sb, 'top')
    ring_trim(v, 0, 0, w - 1, d - 1, G + 1, S.stone_s, 'bottom')
    p = 1 if w > 11 else 2
    peak = v.gable(0, 0, w - 1, d - 1, y0 + h + 1, 'z', S.roof, S.roof_core, p, 1, wm, None, S.ridge, finial=[S.rail, S.light])
    cx = w // 2
    # front: rose window, pointed portal, flanking lancets, banners
    rr = max(2.2, min(4.2, (w - 6) / 2.6))
    v.rose('x', d - 1, cx, y0 + h - 1, rr, S.trim, lambda dd, th: glass, S.light)
    v.air(cx - 1, y0, d - 1, cx + 1, y0 + 3, d - 1)
    v.put(cx - 1, y0 + 3, d - 1, stairs(sb, 'east', 'top'))
    v.put(cx + 1, y0 + 3, d - 1, stairs(sb, 'west', 'top'))
    v.door2(cx - 1, y0, d - 1, S.door, 'south', 'left')
    v.door2(cx + 1, y0, d - 1, S.door, 'south', 'right')
    v.put(cx, y0 + 4, d - 1, S.quoin)
    for x in (cx - 3, cx + 3):
        v.put(x, y0 + 4, d, S.ban('south'))
        v.put(x, y0 + 1, d, S.f('sconce', 'south'))
    for x in range(cx - 2, cx + 3):
        v.put(x, G + 1, d, stairs(S.stone_s, 'north'))
    # interior by kind
    yi = y0
    if kind == 'opera':
        v.fill(1, yi, 1, w - 2, yi + 1, 6, S.planks)
        for x in range(1, w - 1):
            v.put(x, yi + 2, 6, S.f('curtain', 'south') if x in (1, 2, w - 3, w - 2) else 'air')
            v.put(x, yi + 7, 6, S.f('valance', 'south'))
            v.put(x, yi + 1, 7, stairs(S.wood, 'south') if 2 < x < w - 3 else S.planks)
        for x in (cx - 2, cx + 2):
            v.put(x, yi + 2, 3, S.candelabra)
        v.put(cx, yi + 2, 2, 'note_block')
        v.npc(cx, yi + 2, 4, S.faction, 'scholar', rank)
        for z in range(9, d - 3, 2):
            for x in range(2, w - 2):
                if x == cx:
                    continue
                k = 'pew_left' if x in (2, cx + 1) else 'pew_right' if x in (cx - 1, w - 3) else 'pew_middle'
                v.put(x, yi, z, S.f(k, 'north'))
        for z in range(8, d - 2):
            for x in (1, 2, w - 3, w - 2):
                v.put(x, yi + 5, z, S.floor)
            v.put(3, yi + 6, z, S.rail)
            v.put(w - 4, yi + 6, z, S.rail)
            if z % 3 == 0:
                v.put(1, yi + 6, z, S.f('armchair', 'east'))
                v.put(w - 2, yi + 6, z, S.f('armchair', 'west'))
        ladder(v, 1, d - 3, yi, yi + 5, 'north')
        for z in range(10, d - 3, 6):
            v.chandelier(cx, y0 + h - 1, z, S.chandelier, 2)
    elif kind == 'chapel':
        v.fill(1, yi, 1, w - 2, yi, 4, S.stone)
        v.put(cx, yi + 1, 2, n('pact_altar') if S.clan == 1 else prop('iron_crucifix', 'south') if S.clan == 3 else prop('bone_totem', 'south'))
        v.put(cx - 2, yi + 1, 2, S.candelabra)
        v.put(cx + 2, yi + 1, 2, S.candelabra)
        v.put(cx, yi + 1, 4, prop('sun_lectern', 'south') if S.clan == 3 else st('lectern', facing='south'))
        for z in range(6, d - 3, 2):
            for x in range(1, w - 1):
                if abs(x - cx) <= 0:
                    continue
                k = 'pew_left' if x in (1, cx + 1) else 'pew_right' if x in (cx - 1, w - 2) else 'pew_middle'
                v.put(x, yi, z, S.f(k, 'north'))
        for z in range(5, d - 1):
            v.put(cx, yi, z, S.f('runner', 'north'))
        v.put(cx - 2, yi, d - 3, prop('holy_water_font', 'north')) if S.clan == 3 else None
        v.npc(cx, yi + 1, 5, S.faction, 'scholar', rank)
        for z in range(6, d - 2, 6):
            v.chandelier(cx, y0 + h - 1, z, S.chandelier, 2)
        v.rose('x', 0, cx, y0 + h - 2, rr - .4, S.trim, lambda dd, th: glass, S.light)
    elif kind in ('moot', 'guild', 'salon'):
        v.fill(1, yi, 1, w - 2, yi, 3, S.planks)
        v.put(cx, yi + 1, 2, prop('velvet_throne', 'south') if S.clan == 1 else S.f('armchair', 'south'))
        v.put(cx - 2, yi + 1, 1, S.ban('south'))
        v.put(cx + 2, yi + 1, 1, S.ban('south'))
        v.npc(cx, yi + 1, 4, S.faction, 'noble', rank)
        if kind == 'salon':
            for z in range(6, d - 3, 4):
                for x in (3, w - 4):
                    v.put(x, yi, z, S.f('desk', 'north'))
                    v.put(x - 1, yi, z, S.f('armchair', 'east'))
                    v.put(x + 1, yi, z, S.f('armchair', 'west'))
                    v.put(x, yi + 1, z, candle('red', 3, True))
            for x in range(1, w - 1):
                v.put(x, yi, d - 3, S.f('desk', 'north') if x % 2 else st('barrel', facing='up'))
            v.put(2, yi, 5, 'note_block')
            v.put(3, yi, 5, 'jukebox')
        else:
            for z in range(6, d - 3):
                for x in (cx - 3, cx + 3):
                    v.put(x, yi, z, S.table if kind == 'guild' else n('dining_table') + '|facing=north' if S.clan == 1 else S.table)
                    v.put(x - 1, yi, z, prop(S.chair, 'east') if z % 2 else S.bench.replace('north', 'east'))
                    v.put(x + 1, yi, z, prop(S.chair, 'west') if z % 2 else S.bench.replace('north', 'west'))
            if kind == 'guild':
                v.put(1, yi + 1, d // 2, n('bounty_board'))
                v.put(w - 2, yi + 1, d // 2, n('bounty_board'))
            for z in (d // 3, 2 * d // 3):
                fireplace2(v, S, 1, z, yi, 'z', 'east')
                fireplace2(v, S, w - 2, z, yi, 'z', 'west')
        for z in range(6, d - 2, 5):
            v.chandelier(cx, y0 + h - 1, z, S.chandelier, 2)
        for role in roles:
            pass
    for i, role in enumerate(roles):
        v.npc(2 + i * 2, yi, d - 3, S.faction, role, rank - 1)
    return peak


def stall(v, S, x, z, role=None, rank=2, w=7):
    """Market stall: corner poles, a cloth roof rising to a ridge, valances, counter and goods."""
    G = v.G
    hw = w // 2
    for i in range(-hw, hw + 1):
        for j in (-2, -1, 0, 1, 2):
            if j == 0:
                v.put(x + i, G + 5, z, S.f('tent_ridge'))
            else:
                v.put(x + i, G + 6 - abs(j), z + j, S.f('tent_roof', 'north' if j < 0 else 'south'))
        for side, face in ((-1, 'north'), (1, 'south')):
            if abs(i) == hw:
                for hh in (1, 2, 3):
                    v.put(x + i, G + hh, z + 2 * side, S.f('tent_pole'))
            else:
                v.put(x + i, G + 3, z + 2 * side, S.f('valance', face))
        if abs(i) == 2:
            v.put(x + i, G + 4, z, S.f('pendant'))
    for i in range(-hw + 1, hw):
        v.put(x + i, G + 1, z + 1, S.f('desk', 'south') if abs(i) != 1 else S.f('wares', 'south'))
    v.put(x - hw + 1, G + 1, z - 1, S.f('trunk', 'south'))
    v.put(x + hw - 1, G + 1, z - 1, st('barrel', facing='up'))
    v.put(x + hw - 2, G + 1, z - 1, S.f('votives', 'south'))
    v.put(x - 2, G + 2, z, S.lan())
    if role:
        v.npc(x, G + 1, z, S.faction, role, rank)


def clocktower(v, S, x, z, G, h=26):
    """A square clock tower with a lantern stage and spire (the 'clock' is a gilded face)."""
    wm = mixer(S.wall)
    v.fill(x - 2, G, z - 2, x + 2, G, z + 2, S.stone)
    v.walls(x - 2, G + 1, z - 2, x + 2, G + h, z + 2, wm)
    v.air(x - 1, G + 1, z - 1, x + 1, G + h, z + 1)
    for y in range(G + 1, G + h + 1, 2):
        for xx, zz in ((x - 2, z - 2), (x + 2, z - 2), (x - 2, z + 2), (x + 2, z + 2)):
            v.put(xx, y, zz, S.quoin)
    v.door2(x, G + 1, z + 2, S.door, 'south')
    for k in range(G + 6, G + h - 6, 5):
        for f in ('north', 'south', 'east', 'west'):
            dx, dz = DIRS[f]
            v.put(x + dx * 2, k, z + dz * 2, S.pane)
            v.put(x + dx * 2, k + 1, z + dz * 2, S.pane)
    cy = G + h - 3
    for f in ('north', 'south', 'east', 'west'):
        dx, dz = DIRS[f]
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                X = x + dx * 2 + (a if dz else 0)
                Z = z + dz * 2 + (a if dx else 0)
                v.put(X, cy + b, Z, 'gold_block' if a == 0 and b == 0 else S.trim if abs(a) + abs(b) == 2 else n('gilded_trim'))
    ring_trim(v, x - 2, z - 2, x + 2, z + 2, G + h, S.trim_s, 'top')
    v.fill(x - 2, G + h + 1, z - 2, x + 2, G + h + 1, z + 2, S.trim)
    for xx, zz in ((x - 2, z - 2), (x + 2, z - 2), (x - 2, z + 2), (x + 2, z + 2)):
        v.fill(xx, G + h + 2, zz, xx, G + h + 4, zz, S.quoin)
    v.air(x - 1, G + h + 2, z - 1, x + 1, G + h + 4, z + 1)
    v.put(x, G + h + 2, z, 'bell|attachment=ceiling,facing=north' if not S.gehena else n('bloodbell'))
    v.chandelier(x, G + h + 4, z, S.lan(), 1) if False else None
    v.hip(x - 2, z - 2, x + 2, z + 2, G + h + 5, S.roof, S.roof_core, 2, 1)
    v.put(x, G + h + 12, z, S.light)
    v.put(x, G + h + 13, z, 'lightning_rod')
    ladder(v, x - 1, z - 1, G + 1, G + h, 'south')


# ================================================================ lot programs shared by every settlement
ROLES = ['merchant', 'smith', 'alchemist', 'scholar']


def terraces(t, S, q, r, shops=(), rank=2, floors=(2, 4), house_fn=None):
    """Fill a quadrant with one or two rows of houses facing the cross street (and the edge street)."""
    x1, z1, x2, z2, quad = q
    depth = z2 - z1 + 1
    front = toward_cross(quad)
    shops = list(shops)
    if depth >= 18:
        half = depth // 2
        if front == 'south':
            fz = (z1 + half, z2)
            bz = (z1, z1 + half - 1)
        else:
            fz = (z1, z1 + half - 1)
            bz = (z1 + half, z2)
        terrace(t, S, x1, fz[0], x2, fz[1], front, shops, rank, floors, r=r)
        terrace(t, S, x1, bz[0], x2, bz[1], OPP[front], (), rank, floors, r=r)
    else:
        terrace(t, S, x1, z1, x2, z2, front, shops, rank, floors, r=r)


def tombs(t, S, x1, z1, x2, z2, r):
    """A railed graveyard: headstones in rows, a mausoleum, yews, candles."""
    G = t.G
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2)
            t.put(x, G, z, S.kerb if edge else mixer(S.ground))
            if edge and (x + z) % 2 == 0:
                t.put(x, G + 1, z, S.rail)
    gate = ((x1 + x2) // 2, z2)
    t.put(gate[0], G + 1, gate[1], 'air')
    stone = 'polished_blackstone' if not S.gehena else 'polished_blackstone'
    for z in range(z1 + 2, z2 - 1, 3):
        for x in range(x1 + 2, x2 - 1, 2):
            if r.random() < .8 and abs(x - gate[0]) > 1:
                SK.tomb(t, x, G, z, 'south', r.randrange(5), stone, r.random() < .3)
    mx, mz = x2 - 4, z1 + 2
    if x2 - x1 >= 10:
        t.fill(mx - 2, G + 1, mz - 1, mx + 2, G + 4, mz + 2, S.stone)
        t.air(mx - 1, G + 1, mz, mx + 1, G + 3, mz + 1)
        t.put(mx, G + 1, mz + 2, 'air')
        t.put(mx, G + 2, mz + 2, 'air')
        t.put(mx, G + 1, mz, n('coffin'))
        t.put(mx, G + 3, mz + 1, S.lan())
        t.gable(mx - 2, mz - 1, mx + 2, mz + 2, G + 5, 'z', S.roof, S.roof_core, 1, 0, None, None, None, finial=[S.light])
    tree2(t, x1 + 2, G + 1, z2 - 2, 6, S.tree2[0], S.tree2[1], 2.0, r.random() < .4)


def plaza(t, S, x1, z1, x2, z2, pattern=True):
    G = t.G
    road = mixer(S.road)
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            ring = (x + z) % 7 == 0 or (x - z) % 7 == 0
            t.put(x, G, z, S.kerb if pattern and ring else road)


def lamps_round(t, S, x1, z1, x2, z2, step=6):
    G = t.G
    for x in range(x1, x2 + 1, step):
        for z in (z1, z2):
            if t.at(x, G + 1, z) in (None, 'air'):
                lamp(t, x, G + 1, z, S, 3)
    for z in range(z1 + step, z2, step):
        for x in (x1, x2):
            if t.at(x, G + 1, z) in (None, 'air'):
                lamp(t, x, G + 1, z, S, 3)


def guard_posts(t, S, pts):
    for x, z in pts:
        t.post(x, t.G + 1, z, S.clan_tag)


# ================================================================ VESPER: the vampire aristocrats' town
def vt_core(t, S, walls, r, variant):
    G = t.G
    plaza(t, S, 2, 13, 46, 35)
    for q in lots():
        x1, z1, x2, z2, quad = q
        if quad[0] == 'n':
            terrace(t, S, x1, 2, x2, 12, 'south', [r.choice(ROLES)], 2, (3, 4), r=r)
        else:
            terrace(t, S, x1, 36, x2, 46, 'north', [r.choice(ROLES)], 2, (3, 4), r=r)
    if variant == 'a':
        clocktower(t, S, C, C, G, 26)
        for x in (10, 38):
            garden(t, S, x - 5, C - 5, x + 5, C + 5, True)
    else:
        v = lot(t, 14, 14, 34, 34, 'south')
        hall(v, S, 21, 21, 10, 'salon', 3, ('merchant',))
        for x in (6, 42):
            t.put(x, G + 1, C, S.stone)
            statue(t, x, G + 1, C - 4, 'east' if x < C else 'west', S.trim, S.quoin)
            statue(t, x, G + 1, C + 4, 'east' if x < C else 'west', S.trim, S.quoin)
    lamps_round(t, S, 3, 14, 45, 34, 7)
    t.put(C + 3, G + 1, 14, n('bounty_board'))
    guard_posts(t, S, [(C - 6, 18), (C + 6, 30)])


def vt_market(t, S, walls, r, variant):
    G = t.G
    plaza(t, S, 4, 4, 44, 40)
    k = 0
    roles = ['merchant', 'smith', 'alchemist', 'scholar', 'merchant', 'merchant', 'noble', 'alchemist']
    spots = [(11, 10), (37, 10), (11, 20), (37, 20), (11, 30), (37, 30), (C, 34) if variant == 'a' else (C - 10, 37), (C + 10, 37)]
    for (x, z), role in zip(spots, roles):
        if role == 'noble':
            stall(t, S, x, z, role, 3)
        else:
            stall(t, S, x, z, role, 1 + (k % 3))
        k += 1
    if variant == 'a':
        t.disk(C, G, 18, 4.5, S.stone)
        t.ring(C, G + 1, 18, 4.5, slab(S.stone_s), 1)
        t.disk(C, G + 1, 18, 3.4, n('blood_basin') + '|blood=4,powered=false')
        t.fill(C, G + 1, 18, C, G + 4, 18, S.trim)
        for f, (dx, dz) in DIRS.items():
            t.put(C + dx, G + 3, 18 + dz, prop('bat_gargoyle', f))
        t.put(C, G + 5, 18, S.light)
    else:
        v = lot(t, 17, 6, 31, 26, 'south')
        # covered market arcade
        for x in range(0, 15):
            for z in range(0, 21):
                if (x in (0, 14) or z in (0, 20)) and x % 2 == 0 and z % 2 == 0:
                    v.fill(x, G + 1, z, x, G + 5, z, S.quoin)
                v.put(x, G + 6, z, S.floor)
        v.gable(0, 0, 14, 20, G + 7, 'z', S.roof, S.roof_core, 1, 1, None, None, S.ridge)
        for z in range(3, 18, 5):
            v.chandelier(7, G + 5, z, S.chandelier, 0)
            stall(v, S, 7, z, None, 1, 5) if False else None
            v.put(4, G + 1, z, S.f('wares', 'east'))
            v.put(10, G + 1, z, S.f('wares', 'west'))
            v.put(4, G + 1, z + 1, st('barrel', facing='up'))
            v.put(10, G + 1, z + 1, st('barrel', facing='up'))
        v.npc(7, G + 1, 8, S.faction, 'merchant', 3)
    t.put(C - 2, G + 1, 4, n('bounty_board'))
    t.put(C + 2, G + 1, 4, n('bounty_board'))
    lamps_round(t, S, 4, 4, 44, 40, 8)
    guard_posts(t, S, [(6, 40), (42, 40)])


def vt_manor(t, S, walls, r, variant):
    """The Lord's estate: manor facing the core, walled garden, gatehouse lodge."""
    G = t.G
    for x in range(2, 47):
        for z in range(2, 42):
            t.put(x, G, z, mixer(S.ground))
    for x in range(2, 47):
        for z in (2, 41):
            t.put(x, G + 1, z, S.rail if x % 5 else S.quoin)
    for z in range(2, 42):
        for x in (2, 46):
            t.put(x, G + 1, z, S.rail if z % 5 else S.quoin)
    t.air(C - 2, G + 1, 2, C + 2, G + 1, 2)
    for x in (C - 3, C + 3):
        t.fill(x, G + 1, 2, x, G + 4, 2, S.quoin)
        t.put(x, G + 5, 2, S.light)
    path_ = mixer(S.road)
    for z in range(0, 14):
        for x in range(C - 2, C + 3):
            t.put(x, G, z, path_)
    v = lot(t, 8, 10, 40, 34, 'north')
    manor(v, S, 33, 25, 3 if variant == 'a' else 4, 4, ('scholar',), True)
    # gardens behind (south): hedge parterre, fountain, statues, yews
    for x in range(6, 43):
        for z in range(35, 41):
            if (x + z) % 4 == 0:
                t.put(x, G + 1, z, leaves(S.hedge))
            elif (x * 3 + z) % 7 == 0:
                t.put(x, G + 1, z, plant(S, r))
    for x in (6, 42):
        tree2(t, x, G + 1, 8, 7, S.tree2[0], S.tree2[1], 2.6)
        tree2(t, x, G + 1, 30, 7, S.tree[0], S.tree[1], 2.8)
    for x in (C - 6, C + 6):
        statue(t, x, G + 1, 7, 'north', S.trim, S.quoin, prop('bat_gargoyle', 'north') if False else None)
    guard_posts(t, S, [(C - 4, 4), (C + 4, 4)])


def vt_district(t, S, walls, r, variant):
    G = t.G
    qs = lots(walls)
    if variant == 'opera':
        x1, z2 = 14, qs[2][3]
        v = lot(t, 14, 3, 34, z2, 'north')
        hall(v, S, 21, z2 - 2, 13, 'opera', 3, ('merchant', 'noble'))
        for q in qs:
            xa, za, xb, zb, quad = q
            if quad[1] == 'w':
                terrace(t, S, xa, za, 11, zb, 'west', [], 2, (2, 3), r=r) if 11 - xa >= 8 else None
            else:
                terrace(t, S, 37, za, xb, zb, 'east', [], 2, (2, 3), r=r) if xb - 37 >= 8 else None
        lamps_round(t, S, 12, 2, 36, z2 + 1, 6)
    elif variant == 'chapel':
        nw, ne, sw, se = qs
        v = lot(t, nw[0], nw[1], nw[2], nw[3], 'south')
        hall(v, S, nw[2] - nw[0] + 1, nw[3] - nw[1] + 1, 11, 'chapel', 3)
        tombs(t, S, ne[0], ne[1], ne[2], ne[3], r)
        terraces(t, S, sw, r, [r.choice(ROLES)])
        terraces(t, S, se, r, [])
    elif variant == 'salon':
        nw, ne, sw, se = qs
        garden(t, S, nw[0], nw[1], nw[2], nw[3], r.random() < .5)
        v = lot(t, ne[0], ne[1], ne[2], ne[3], 'south')
        hall(v, S, ne[2] - ne[0] + 1, ne[3] - ne[1] + 1, 10, 'salon', 3, ('alchemist',))
        terraces(t, S, sw, r, [r.choice(ROLES), r.choice(ROLES)])
        terraces(t, S, se, r, [r.choice(ROLES)])
    else:
        for i, q in enumerate(qs):
            if variant == 'park' and i == 1:
                garden(t, S, q[0], q[1], q[2], q[3], True)
            else:
                terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .6 else [])
    street_lamps(t, S, 8)
    guard_posts(t, S, [(C, C + 4)]) if r.random() < .5 else None


def vt_ward(t, S, walls, r, variant):
    qs = lots(walls)
    for i, q in enumerate(qs):
        if variant == 'garden' and i == 0:
            garden(t, S, q[0], q[1], q[2], q[3], True)
        elif variant == 'grave' and i == 3 - (1 if 'e' in walls else 0):
            tombs(t, S, q[0], q[1], q[2], q[3], r)
        else:
            terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .4 else [], 2, (2, 3))
    street_lamps(t, S, 8)



# ================================================================ timber halls (werewolves, war camps)
def longhouse(v, S, w, d, role=None, rank=2, moot=False, beds=True, wh=3):
    """Log longhouse, long axis z, door in the south gable: stone footing, horizontal-log walls, steep
    roof to the ground line, long hearth with fires, benches, furs, antler chandeliers, trophies."""
    r = v.r
    G = v.G
    cx = w // 2
    log = S.timber.split('|')[0]
    v.fill(0, G, 0, w - 1, G, d - 1, S.stone)
    v.fill(1, G, 1, w - 2, G, d - 2, S.floor)
    v.air(1, G + 1, 1, w - 2, G + wh + w, d - 2)
    for z in range(d):
        for x in (0, w - 1):
            for y in range(G + 1, G + wh + 1):
                v.put(x, y, z, lg(log, 'z') if z not in (0, d - 1) else lg(log, 'y'))
    for x in range(1, w - 1):
        for z in (0, d - 1):
            for y in range(G + 1, G + wh + 1):
                v.put(x, y, z, lg(log, 'y') if x % 3 == 0 else S.planks)
    for z in range(3, d - 2, 4):
        for x in (0, w - 1):
            v.put(x, G + 2, z, S.pane)
            v.put(x + (-1 if x == 0 else 1), G + 1, z, stairs(S.wood, 'east' if x == 0 else 'west', 'top')) if False else None
    p = 2 if w <= 11 else 1
    rf, rc = r.choice(S.roofs) if getattr(S, 'roofs', None) else (S.roof, S.roof_core)
    peak = v.gable(0, 0, w - 1, d - 1, G + wh + 1, 'z', rf, rc, p, 1, S.planks, S.pane, S.ridge,
                   finial=[S.fence, prop('wolf_skull_trophy', 'south')])
    # door, porch posts, lanterns
    v.air(cx - 1, G + 1, d - 1, cx + 1, G + 3, d - 1)
    v.door2(cx - 1, G + 1, d - 1, S.door, 'south', 'left')
    v.door2(cx + 1, G + 1, d - 1, S.door, 'south', 'right')
    v.put(cx, G + 1, d - 1, lg(log, 'y'))
    v.put(cx, G + 2, d - 1, lg(log, 'y'))
    v.put(cx, G + 3, d - 1, prop('wolf_skull_trophy', 'south'))
    for x in (cx - 3, cx + 3):
        v.fill(x, G + 1, d, x, G + wh + 1, d, S.fence)
        v.put(x, G + wh + 2, d, S.lan())
    v.put(cx, G + 4, d, S.ban('south'))
    # long hearth and smoke
    for z in range(4, d - 4):
        v.put(cx, G, z, S.stone)
        if z % 3 == 1:
            v.put(cx, G + 1, z, 'campfire|lit=true,signal_fire=false' if not S.gehena else n('bone_campfire') + '|lit=true')
        else:
            v.put(cx, G + 1, z, slab(S.stone_s))
        for x in (cx - 1, cx + 1):
            v.put(x, G + 1, z, prop('fur_rug', 'north') if z % 2 else 'air')
    for z in range(3, d - 3, 2):
        v.put(1, G + 1, z, prop('log_bench', 'east'))
        v.put(w - 2, G + 1, z, prop('log_bench', 'west'))
        if z % 4 == 3:
            v.put(1, G + 3, z, r.choice([prop('wolf_skull_trophy', 'east'), prop('hunting_spoils', 'east'), prop('weapon_rack', 'east')]))
            v.put(w - 2, G + 3, z, r.choice([prop('wolf_skull_trophy', 'west'), prop('hunting_spoils', 'west'), prop('weapon_rack', 'west')]))
    for z in range(5, d - 4, 6):
        v.chandelier(cx, G + wh + (w // 2) * p - 1, z, S.chandelier, max(1, (w // 2) * p - 4))
    if moot:
        v.fill(1, G + 1, 1, w - 2, G + 1, 3, S.planks)
        v.put(cx, G + 2, 2, S.f('armchair', 'south'))
        v.put(cx - 1, G + 2, 2, prop('bone_totem', 'south'))
        v.put(cx + 1, G + 2, 2, prop('bone_totem', 'south'))
        v.put(cx, G + 4, 1, S.ban('south'))
        for x in (2, w - 3):
            v.put(x, G + 2, 1, prop('hide_drum', 'south'))
        v.npc(cx, G + 2, 3, S.faction, 'noble', rank)
        v.loot(1, G + 2, 1, 'treasury_' + S.id, 'south')
        v.loot(w - 2, G + 2, 1, 'treasury_' + S.id, 'south')
    elif beds:
        for x in range(1, w - 1, 2):
            bed(v, x, G + 1, 2, 'north', S.bed)
        v.loot(w - 2, G + 1, 1, 'house_' + S.id, 'south')
    if role:
        shop_interior(View(v, 1, 0, w - 2, 6), S, role, rank, 0, 0, w - 3, 5, G + 1, 5)
    return peak


def cabin(v, S, w, d, role=None, rank=2):
    """Small log cabin with a stone chimney, front porch and a loft."""
    r = v.r
    G = v.G
    log = S.timber.split('|')[0]
    e = d - 3
    v.fill(0, G, 0, w - 1, G, e, S.stone)
    v.fill(1, G, 1, w - 2, G, e - 1, S.floor)
    for y in range(G + 1, G + 5):
        for x in range(w):
            for z in (0, e):
                v.put(x, y, z, lg(log, 'x') if x not in (0, w - 1) else lg(log, 'y'))
        for z in range(1, e):
            for x in (0, w - 1):
                v.put(x, y, z, lg(log, 'z'))
    v.air(1, G + 1, 1, w - 2, G + 4, e - 1)
    for u in range(2, w - 2, 3):
        window(v, S, 'x', e, u, G + 2, 2, 1)
        window(v, S, 'x', 0, u, G + 2, 2, -1)
        for k in (-1, 1):
            v.soft(u + k, G + 2, e + 1, st(S.wood + '_trapdoor', facing='south', half='bottom', open=True)) if False else None
    du = w // 2
    v.door2(du, G + 1, e, S.door, 'south')
    for x in range(w):
        v.put(x, G, e + 1, S.planks)
        v.put(x, G, e + 2, S.planks) if False else None
    for x in (0, w - 1):
        v.fill(x, G + 1, e + 2, x, G + 3, e + 2, S.fence)
    peak = v.gable(0, 0, w - 1, e + 2, G + 5, 'x', S.roof, S.roof_core, 1, 1, S.planks, S.pane, S.ridge)
    v.fill(1, G + 5, 1, w - 2, G + 5, e - 1, S.floor)
    v.air(1, G + 5, 1, 2, G + 5, 1)
    ladder(v, 1, 1, G + 1, G + 5, 'south')
    fireplace2(v, S, w - 2, e // 2 + 1, G + 1, 'z', 'west')
    chimney(v, w - 1, e // 2, G + 1, peak + 1, S.stone, slab(S.stone_s))
    bed(v, 2, G + 6, 2, 'north', S.bed) if e > 4 else None
    if role:
        shop_interior(v, S, role, rank, 1, 1, w - 3, e - 1, G + 1, e)
    else:
        v.put(2, G + 1, e - 1, prop('fur_rug', 'north') if S.clan == 2 else f'{S.carpet}_carpet')
        v.put(w // 2, G + 1, 1, S.table)
        v.loot(1, G + 1, e - 1, 'house_' + S.id, 'east')
    v.put(du - 1, G + 3, e + 1, S.f('sconce', 'south'))
    return peak


def forge_shed(v, S, w, d, rank=2, role='smith'):
    """Open-sided forge: posts, a lean roof, stone forge with lava and a hood, anvil, quench trough, racks."""
    G = v.G
    log = S.timber.split('|')[0]
    v.fill(0, G, 0, w - 1, G, d - 1, S.stone)
    for x, z in ((0, 0), (w - 1, 0), (0, d - 1), (w - 1, d - 1), (w // 2, d - 1)):
        v.fill(x, G + 1, z, x, G + 4, z, lg(log, 'y'))
    v.gable(0, 0, w - 1, d - 1, G + 5, 'x', S.roof, S.roof_core, 1, 1, None, None, S.ridge)
    v.fill(1, G + 1, 0, 3, G + 3, 1, S.stone)
    v.put(2, G + 1, 1, 'lava')
    v.put(2, G + 2, 1, 'iron_bars')
    v.put(2, G + 1, 2, 'iron_bars') if False else None
    v.fill(1, G + 4, 0, 3, G + 9, 1, S.stone)
    v.put(2, G + 10, 0, 'campfire|lit=false,signal_fire=false')
    v.put(5, G + 1, 3, st('anvil', facing='east'))
    v.put(w - 2, G + 1, 1, st('blast_furnace', facing='south', lit=True))
    v.put(w - 3, G + 1, 1, 'smithing_table')
    v.put(w - 2, G + 1, d - 2, 'water_cauldron|level=3')
    v.put(1, G + 1, d - 2, st('grindstone', face='floor', facing='east'))
    v.put(w - 1, G + 2, 2, prop('weapon_rack', 'west'))
    v.put(0, G + 2, d - 3, prop('weapon_rack', 'east'))
    v.loot(w - 2, G + 1, 2, 'armoury_' + S.id)
    v.chandelier(w // 2, G + 5, d // 2, S.lan(), 0)
    if role:
        v.npc(w // 2, G + 1, d // 2, S.faction, role, rank)


def totem(v, S, x, z, h=4, face='south'):
    G = v.G
    log = S.timber.split('|')[0]
    v.fill(x, G + 1, z, x, G + h, z, lg(log, 'y'))
    v.put(x, G + h + 1, z, prop('bone_totem', face))
    v.soft(x + DIRS[face][0], G + h - 1, z + DIRS[face][1], prop('wolf_skull_trophy', face))


def standing_stones(v, S, cx, cz, rad, n_=8, h=(3, 5)):
    G = v.G
    for i in range(n_):
        a = i * 2 * math.pi / n_
        x, z = cx + round(math.cos(a) * rad), cz + round(math.sin(a) * rad)
        hh = v.r.randint(*h)
        v.fill(x, G + 1, z, x, G + hh, z, S.stone)
        v.put(x, G + hh + 1, z, slab(S.stone_s))


# ================================================================ FROSTFANG: the werewolf lodge town
def ft_core(t, S, walls, r, variant):
    G = t.G
    t.disk(C, G, C, 15, mixer([('packed_mud', 3), ('coarse_dirt', 3), ('mossy_cobblestone', 1), ('gravel', 1)]))
    t.ring(C, G, C, 15, 'mossy_cobblestone', 1.2)
    for i in range(12):
        a = i * math.pi / 6 + .26
        x, z = C + round(math.cos(a) * 11), C + round(math.sin(a) * 11)
        f = ('west' if math.cos(a) > .5 else 'east' if math.cos(a) < -.5 else 'north' if math.sin(a) > 0 else 'south')
        totem(t, S, x, z, 3 + i % 3, f)
    if variant == 'a':
        t.put(C, G + 1, C, n('howl_stone'))
        t.fill(C - 1, G, C - 1, C + 1, G, C + 1, S.stone)
        for dx, dz in ((-3, 0), (3, 0), (0, -3), (0, 3)):
            t.put(C + dx, G + 1, C + dz, st(n('pyre'), half='lower', lit='true'))
            t.put(C + dx, G + 2, C + dz, st(n('pyre'), half='upper', lit='true'))
    else:
        standing_stones(t, S, C, C, 6, 8, (3, 6))
        t.put(C, G + 1, C, st(n('pyre'), half='lower', lit='true'))
        t.put(C, G + 2, C, st(n('pyre'), half='upper', lit='true'))
    for dx, dz, f in ((-7, -2, 'east'), (-7, 2, 'east'), (7, -2, 'west'), (7, 2, 'west')):
        t.put(C + dx, G + 1, C + dz, prop('hide_drum', f))
    for q in lots():
        x1, z1, x2, z2, quad = q
        face = 'south' if quad[0] == 'n' else 'north'
        if quad[1] == 'w':
            v = lot(t, 2, z1 if quad[0] == 'n' else 31, 12, z2 if quad[0] == 'n' else 46, face) if False else None
        xa, xb = (2, 14) if quad[1] == 'w' else (34, 46)
        za, zb = (2, 13) if quad[0] == 'n' else (35, 46)
        v = lot(t, xa, za, xb, zb, 'east' if quad[1] == 'w' else 'west')
        longhouse(v, S, v.w, v.d, r.choice(ROLES) if r.random() < .5 else None, 2)
    t.put(C + 4, G + 1, 8, n('bounty_board'))
    lamps_round(t, S, 8, 8, 40, 40, 16)
    guard_posts(t, S, [(C, 6), (C, 42)])


def ft_market(t, S, walls, r, variant):
    G = t.G
    roles = ['merchant', 'smith', 'alchemist', 'scholar', 'merchant', 'noble']
    spots = [(10, 9), (38, 9), (10, 19), (38, 19), (10, 31), (38, 31)]
    for k, ((x, z), role) in enumerate(zip(spots, roles)):
        stall(t, S, x, z, role, 3 if role == 'noble' else 1 + k % 3)
    v = lot(t, 16, 30, 32, 41, 'north')
    forge_shed(v, S, 17, 12, 3)
    for x in (C - 6, C + 6):
        for z in range(6, 28, 6):
            t.put(x, G + 1, z, st('barrel', facing='up'))
    t.put(C - 2, G + 1, 4, n('bounty_board'))
    rack = lot(t, 18, 6, 30, 8, 'south')
    for x in range(0, 13, 4):
        rack.fill(x, G + 1, 1, x, G + 3, 1, S.fence)
    for x in range(13):
        rack.put(x, G + 4, 1, lg(S.timber.split('|')[0], 'x'))
        if x % 4 == 2:
            rack.put(x, G + 3, 1, prop('meat_hook', 'south'))
            rack.put(x, G + 1, 1, n('spilled_blood'))
    lamps_round(t, S, 4, 4, 44, 40, 10)
    guard_posts(t, S, [(6, 40), (42, 40)])


def ft_moot(t, S, walls, r, variant):
    G = t.G
    w, d = (17, 36) if variant == 'a' else (15, 34)
    v = lot(t, C - w // 2, 3, C - w // 2 + w - 1, 3 + d - 1, 'north')
    longhouse(v, S, w, d, None, 4, True, wh=4)
    for x in (6, 42):
        v2 = lot(t, x - 4, 6, x + 4, 22, 'east' if x < C else 'west')
        cabin(v2, S, v2.w, v2.d, r.choice(ROLES), 2)
    for z in range(26, 40, 4):
        totem(t, S, 8, z, 4, 'east')
        totem(t, S, 40, z, 4, 'west')
    guard_posts(t, S, [(C - 4, 2), (C + 4, 2)])


def ft_district(t, S, walls, r, variant):
    G = t.G
    qs = lots(walls)
    for i, (x1, z1, x2, z2, quad) in enumerate(qs):
        face = toward_cross(quad)
        kind = variant
        if variant == 'mixed':
            kind = ['longhouse', 'cabins', 'smithy', 'kennel'][(i + r.randrange(4)) % 4]
        if kind == 'longhouse' or (kind == 'kennel' and i % 2):
            if z2 - z1 >= 14:
                v = lot(t, x1 + 2, z1, x2 - 2, z2, face)
                longhouse(v, S, v.w, v.d, r.choice(ROLES) if r.random() < .5 else None, 2)
            else:
                v = lot(t, x1, z1 + 1, x2, z2 - 1, 'east' if quad[1] == 'w' else 'west')
                longhouse(v, S, v.w, v.d, None, 2)
        elif kind == 'cabins':
            for k, (a, b) in enumerate(((x1, x1 + 8), (x1 + 10, min(x2, x1 + 19)))):
                if b - a >= 6:
                    v = lot(t, a, z1 + (0 if face == 'south' else (z2 - z1) // 2), b, z1 + (z2 - z1) // 2 + (0 if face == 'north' else 0) + ((z2 - z1) // 2 if face == 'south' else 0), face)
                    cabin(v, S, v.w, min(v.d, 11), r.choice(ROLES) if k == 0 and r.random() < .5 else None, 2)
            tree2(t, (x1 + x2) // 2, G + 1, (z1 + z2) // 2 + (5 if face == 'north' else -5), 8, S.tree[0], S.tree[1], 2.8)
        elif kind == 'smithy':
            v = lot(t, x1 + 1, z1 + 2, x2 - 1, z1 + 11, face)
            forge_shed(v, S, v.w, v.d, 2)
            for x in range(x1 + 1, x2, 3):
                t.put(x, G + 1, z2 - 1, st('barrel', facing='up'))
            t.put(x1 + 2, G + 1, z2 - 2, 'hay_block' if not S.gehena else S.planks)
        else:  # kennel: fenced pens, a training ring, gnawed bones
            for x in range(x1, x2 + 1):
                for z in range(z1, z2 + 1):
                    if x in (x1, x2) or z in (z1, z2) or x == (x1 + x2) // 2:
                        t.put(x, G + 1, z, S.fence)
                    else:
                        t.put(x, G, z, r.choice(['coarse_dirt', 'podzol', 'packed_mud']) if not S.gehena else mixer(S.ground))
            t.put((x1 + x2) // 2, G + 1, z2, st(S.wood + '_fence_gate', facing='south', open=False, in_wall=False))
            for k in range(4):
                t.soft(r.randint(x1 + 1, x2 - 1), G + 1, r.randint(z1 + 1, z2 - 1), n('bone_pile'))
            t.put(x1 + 1, G + 1, z1 + 1, prop('hunting_spoils', 'south'))
    street_lamps(t, S, 10)


def ft_ward(t, S, walls, r, variant):
    G = t.G
    qs = lots(walls)
    for i, (x1, z1, x2, z2, quad) in enumerate(qs):
        face = toward_cross(quad)
        if variant == 'shrine' and i == 0:
            standing_stones(t, S, (x1 + x2) // 2, (z1 + z2) // 2, 7, 9, (3, 5))
            t.put((x1 + x2) // 2, G + 1, (z1 + z2) // 2, n('howl_stone'))
            totem(t, S, (x1 + x2) // 2 + 2, (z1 + z2) // 2, 5, 'south')
            continue
        if x2 - x1 >= 14 and z2 - z1 >= 14 and r.random() < .5:
            v = lot(t, x1 + 2, z1, x2 - 2, z2, face)
            longhouse(v, S, v.w, v.d, None, 2)
        else:
            half = (z2 - z1) // 2
            for k, (a, b) in enumerate(((x1, x1 + 8), (x1 + 10, min(x2, x1 + 19)))):
                if b - a >= 6:
                    zz = (z1 + half + 1, z2) if face == 'south' else (z1, z1 + half - 1)
                    v = lot(t, a, zz[0], b, zz[1], face)
                    cabin(v, S, v.w, v.d, None, 2)
            tree2(t, (x1 + x2) // 2, G + 1, z1 + (3 if face == 'south' else z2 - z1 - 3), 9, S.tree[0], S.tree[1], 2.6)
    street_lamps(t, S, 12)



# ================================================================ DAWN: the hunters' fortress-town
def barracks(v, S, w, d, rank=2, floors=2):
    """Two-storey barracks: bunks in rows, weapon racks, footlockers, a quartermaster's counter."""
    G = v.G
    y0 = G + 2
    wm = mixer(S.wall)
    top = shell(v, S, 0, 0, w - 1, d - 1, y0, floors, wm, 3)
    v.fill(0, G, 0, w - 1, G + 1, d - 1, S.stone)
    v.fill(1, G + 1, 1, w - 2, G + 1, d - 2, S.floor)
    cx = w // 2
    v.air(cx, y0, d - 1, cx, y0 + 1, d - 1)
    v.door2(cx, y0, d - 1, S.door, 'south')
    v.put(cx, G + 1, d, stairs(S.stone_s, 'north'))
    v.put(cx - 1, y0 + 2, d, S.f('sconce', 'south'))
    v.put(cx + 1, y0 + 2, d, S.f('sconce', 'south'))
    v.put(cx, y0 + 3, d, S.ban('south'))
    for f in range(floors):
        yf = y0 + 5 * f
        for z in range(2, d - 3, 2):
            if f == 0 and z >= d - 5:
                continue
            bed(v, 1, yf, z, 'east', S.bed)
            bed(v, w - 2, yf, z, 'west', S.bed)
            v.put(3, yf, z, S.f('trunk', 'east')) if w > 8 else None
            v.put(w - 4, yf, z, S.f('trunk', 'west')) if w > 8 else None
        for z in range(3, d - 3, 4):
            v.put(1, yf + 2, z, prop('weapon_rack', 'east'))
            v.put(w - 2, yf + 2, z, prop('weapon_rack', 'west'))
            v.put(cx, yf + 3, z, S.chandelier)
        ladder(v, cx, 1, yf, yf + 4, 'south') if f < floors - 1 else None
    v.put(cx - 1, y0, d - 3, S.f('desk', 'south'))
    v.put(cx + 1, y0, d - 3, S.f('desk', 'south'))
    v.npc(cx, y0, d - 4, S.faction, 'smith', rank)
    v.loot(1, y0, 1, 'armoury_' + S.id)
    v.loot(w - 2, y0, 1, 'armoury_' + S.id)
    rf = v.gable(0, 0, w - 1, d - 1, top + 1, 'z', S.roof, S.roof_core, 1, 1, wm, S.pane, S.ridge)
    return rf


def gallows(v, S, x, z):
    """A raised gallows: plank stage on posts, steps, a beam with three cages, stakes and stains."""
    G = v.G
    log = S.timber.split('|')[0]
    v.fill(x - 3, G + 1, z - 2, x + 3, G + 2, z + 2, S.stone)
    v.fill(x - 3, G + 3, z - 2, x + 3, G + 3, z + 2, S.planks)
    for k in range(3):
        v.put(x - 1 + k, G + 1, z + 3, stairs(S.stone_s, 'north'))
        v.put(x - 1 + k, G + 2, z + 3, 'air')
    v.put(x, G + 2, z + 3, stairs(S.stone_s, 'north'))
    v.put(x, G + 1, z + 4, stairs(S.stone_s, 'north'))
    for xx in (x - 3, x + 3):
        v.fill(xx, G + 4, z, xx, G + 8, z, lg(log, 'y'))
    for xx in range(x - 3, x + 4):
        v.put(xx, G + 9, z, lg(log, 'x'))
    for xx in (x - 2, x, x + 2):
        v.put(xx, G + 8, z, 'iron_chain')
        v.put(xx, G + 7, z, prop('gibbet_cage', 'south'))
        v.put(xx, G + 4, z + 1, n('spilled_blood'))
    v.put(x - 3, G + 4, z - 2, S.brazier + '|lit=true')
    v.put(x + 3, G + 4, z - 2, S.brazier + '|lit=true')


def training_yard(t, S, x1, z1, x2, z2, r):
    """Archery butts, straw dummies, a sparring ring and weapon racks."""
    G = t.G
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            t.put(x, G, z, r.choice(['coarse_dirt', 'gravel', 'packed_mud']) if not S.gehena else mixer(S.ground))
            if x in (x1, x2) or z in (z1, z2):
                t.put(x, G + 1, z, S.fence)
    t.put((x1 + x2) // 2, G + 1, z2, 'air')
    t.put((x1 + x2) // 2, G + 1, z1, 'air')
    for x in range(x1 + 2, x2 - 1, 3):
        t.put(x, G + 1, z1 + 1, 'hay_block' if not S.gehena else S.planks)
        t.put(x, G + 2, z1 + 1, 'target')
    for x in range(x1 + 2, x2 - 1, 4):
        t.put(x, G + 1, z2 - 3, S.fence)
        t.put(x, G + 2, z2 - 3, 'hay_block' if not S.gehena else S.planks)
        t.put(x, G + 3, z2 - 3, 'carved_pumpkin|facing=south' if not S.gehena else 'target')
    t.ring((x1 + x2) // 2, G, (z1 + z2) // 2, 3, S.stone, 1)
    t.put(x1 + 1, G + 1, (z1 + z2) // 2, prop('weapon_rack', 'east'))
    t.put(x2 - 1, G + 1, (z1 + z2) // 2, prop('weapon_rack', 'west'))


def dt_core(t, S, walls, r, variant):
    G = t.G
    plaza(t, S, 6, 6, 42, 42)
    if variant == 'a':
        v = lot(t, 14, 8, 34, 30, 'south')
        hall(v, S, 21, 23, 11, 'guild', 3, ('merchant', 'scholar'))
        statue(t, C, G + 1, 36, 'south', 'polished_andesite', 'chiseled_stone_bricks')
        t.put(C, G + 5, 36, prop('dawn_roof_cross', 'south'))
    else:
        v = lot(t, 15, 6, 33, 34, 'south')
        hall(v, S, 19, 29, 13, 'chapel', 4, ())
        t.disk(C, G, 39, 2.5, S.stone)
        t.put(C, G, 39, 'water')
        t.put(C, G + 1, 39, n('warding_lantern')) if False else None
    for q in lots():
        x1, z1, x2, z2, quad = q
        xa, xb = (2, 12) if quad[1] == 'w' else (36, 46)
        v = lot(t, xa, z1, xb, z2, 'east' if quad[1] == 'w' else 'west')
        terrace(t, S, xa, z1, xb, z2, 'east' if quad[1] == 'w' else 'west', [r.choice(ROLES)], 2, (2, 3), r=r)
    for x, z in ((C - 4, 40), (C + 4, 40)):
        t.put(x, G + 1, z, n('bounty_board'))
    lamps_round(t, S, 14, 6, 34, 42, 7)
    guard_posts(t, S, [(C - 6, 40), (C + 6, 40), (C, 44)])


def dt_market(t, S, walls, r, variant):
    G = t.G
    plaza(t, S, 4, 4, 44, 40)
    roles = ['merchant', 'smith', 'alchemist', 'scholar', 'merchant', 'noble', 'smith', 'merchant']
    spots = [(11, 9), (37, 9), (11, 19), (37, 19), (11, 30), (37, 30), (C - 9, 36), (C + 9, 36)]
    for k, ((x, z), role) in enumerate(zip(spots, roles)):
        stall(t, S, x, z, role, 3 if role == 'noble' else 1 + k % 3)
    if variant == 'a':
        gallows(t, S, C, 18)
    else:
        t.disk(C, G, 18, 4, S.stone)
        t.disk(C, G + 1, 18, 3, n('holy_water_font') + '|facing=north' if False else 'water')
        t.fill(C, G + 1, 18, C, G + 3, 18, S.trim)
        t.put(C, G + 4, 18, n('warding_lantern'))
    t.put(C - 2, G + 1, 4, n('bounty_board'))
    t.put(C + 2, G + 1, 4, n('bounty_board'))
    lamps_round(t, S, 4, 4, 44, 40, 8)
    guard_posts(t, S, [(6, 40), (42, 40)])


def dt_keep(t, S, walls, r, variant):
    """The commander's keep behind its own ward wall, facing the core."""
    G = t.G
    plaza(t, S, 3, 3, 45, 40, False)
    v = lot(t, 9, 8, 39, 32, 'north')
    manor(v, S, 31, 25, 3 if variant == 'a' else 4, 4, ('scholar',), True, None)
    for x in (5, 43):
        gate_tower(t, S, x, 36, G, 18, 3.2)
    training_yard(t, S, 12, 34, 36, 41, r)
    guard_posts(t, S, [(C - 4, 4), (C + 4, 4), (C, 33)])


def dt_district(t, S, walls, r, variant):
    G = t.G
    qs = lots(walls)
    if variant == 'barracks':
        for i, (x1, z1, x2, z2, quad) in enumerate(qs):
            if i < 2:
                v = lot(t, x1 + 2, z1, x2 - 2, z2, toward_cross(quad))
                barracks(v, S, v.w, v.d, 2)
            else:
                training_yard(t, S, x1, z1, x2, z2, r)
    elif variant == 'gallows':
        nw, ne, sw, se = qs
        for x in range(nw[0], ne[2] + 1):
            for z in range(nw[1], nw[3] + 1):
                t.put(x, G, z, mixer(S.road))
        gallows(t, S, C, 10)
        gallows(t, S, C - 14, 12) if variant == 'gallows' else None
        terraces(t, S, sw, r, [r.choice(ROLES)])
        terraces(t, S, se, r, [r.choice(ROLES)])
    elif variant == 'chapel':
        nw, ne, sw, se = qs
        v = lot(t, nw[0], nw[1], nw[2], nw[3], 'south')
        hall(v, S, nw[2] - nw[0] + 1, nw[3] - nw[1] + 1, 11, 'chapel', 3)
        tombs(t, S, ne[0], ne[1], ne[2], ne[3], r)
        terraces(t, S, sw, r, [r.choice(ROLES)])
        v = lot(t, se[0] + 1, se[1], se[2] - 1, se[3], toward_cross(se[4]))
        barracks(v, S, v.w, v.d, 2)
    else:
        for q in qs:
            terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .6 else [], 2, (2, 3))
    street_lamps(t, S, 8)


def dt_ward(t, S, walls, r, variant):
    qs = lots(walls)
    for i, q in enumerate(qs):
        if variant == 'yard' and i == 0:
            training_yard(t, S, q[0], q[1], q[2], q[3], r)
        elif variant == 'grave' and i == 1:
            tombs(t, S, q[0], q[1], q[2], q[3], r)
        else:
            terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .4 else [], 2, (2, 3))
    street_lamps(t, S, 8)



# ================================================================ Gehena kit
def undercroft(t, S, x1, z1, x2, z2, depth, mobs, table, stair_at=None, h=5):
    """Vaulted catacomb under a lot: pillars every 4, niches, spawners, loot, a stair down from stair_at
    (x, z, dx, dz: the stair starts at x, z on the surface and descends toward dx, dz)."""
    G = t.G
    yb = G - depth
    t.fill(x1, yb - 1, z1, x2, G - 1, z2, S.stone)
    t.air(x1 + 1, yb, z1 + 1, x2 - 1, yb + h - 1, z2 - 1)
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            t.put(x, yb - 1, z, S.trim if (x + z) % 3 else S.stone)
    for x in range(x1 + 3, x2 - 1, 4):
        for z in range(z1 + 3, z2 - 1, 4):
            t.fill(x, yb, z, x, yb + h - 1, z, S.trim)
            for f, (dx, dz) in DIRS.items():
                t.soft(x + dx, yb + h - 1, z + dz, stairs(S.trim_s, OPP[f], 'top'))
    r = t.r
    for x in range(x1 + 2, x2 - 1, 3):
        for z in (z1 + 1, z2 - 1):
            k = r.random()
            t.put(x, yb, z, n('skeleton_remains') if k < .3 else n('skull_pile') if k < .45 else candle('black', 2, True) if k < .6 else n('coffin'))
    cells = [(x, z) for x in range(x1 + 2, x2 - 1, 4) for z in range(z1 + 2, z2 - 1, 4)]
    r.shuffle(cells)
    for i, mob in enumerate(mobs):
        if i < len(cells):
            x, z = cells[i]
            t.spawn(x, yb, z, mob)
    for i in range(max(2, len(mobs))):
        j = len(mobs) + i
        x, z = cells[j] if j < len(cells) else (x1 + 1 + i, z1 + 1)
        t.loot(x, yb, z, table, 'south')
    for x in range(x1 + 2, x2 - 1, 6):
        t.chandelier(x, yb + h - 1, (z1 + z2) // 2, S.lan(), 0)
    if stair_at:
        sx, sz, dx, dz = stair_at
        face = {(1, 0): 'west', (-1, 0): 'east', (0, 1): 'north', (0, -1): 'south'}[(dx, dz)]
        for i in range(depth + 1):
            X, Z = sx + dx * i, sz + dz * i
            for w in (-1, 0, 1):
                XX, ZZ = (X + w, Z) if dz else (X, Z + w)
                for hh in range(1, 4):
                    t.put(XX, G - i + hh, ZZ, 'air')
                t.put(XX, G - i, ZZ, stairs(S.trim_s, face))
                t.put(XX, G - i - 1, ZZ, S.stone)
    return yb


def palace(v, S, w, d, rank=5, floors=4, spire=True):
    """A ruler's palace: storeyed block with corner towers, a crossing spire, a throne hall
    (ruler marker at rank 5, courtiers), treasury chests, galleries and a balcony over the portal."""
    G = v.G
    y0 = G + 2
    wm = mixer(S.wall)
    cx = w // 2
    top = shell(v, S, 0, 0, w - 1, d - 1, y0, floors, wm, 3, skip=lambda x, z, f: f == 0 and z == d - 1 and abs(x - cx) <= 3)
    v.fill(0, G, 0, w - 1, G + 1, d - 1, S.stone)
    a, b = w // 3, w - 1 - w // 3
    v.air(a + 1, y0, 1, b - 1, y0 + 8, d - 2)
    for x in (a, b):
        for z in range(1, d - 1):
            v.fill(x, y0, z, x, y0 + 8, z, S.trim if z % 4 == 0 else wm)
            if z % 4 == 2:
                v.air(x, y0, z, x, y0 + 2, z)
    for z in range(2, d - 1):
        v.put(cx, y0, z, S.f('runner', 'north'))
        v.put(cx - 1, y0, z, f'{S.carpet2}_carpet' if z % 2 else f'{S.carpet}_carpet')
        v.put(cx + 1, y0, z, f'{S.carpet2}_carpet' if z % 2 else f'{S.carpet}_carpet')
    v.fill(a + 1, y0, 1, b - 1, y0, 3, S.trim)
    v.fill(a + 2, y0 + 1, 1, b - 2, y0 + 1, 2, S.trim)
    v.put(cx, y0 + 2, 1, prop('velvet_throne', 'south') if S.clan == 1 else S.f('armchair', 'south'))
    v.put(cx - 2, y0 + 2, 1, S.ban('south'))
    v.put(cx + 2, y0 + 2, 1, S.ban('south'))
    v.fill(cx - 1, y0 + 3, 1, cx + 1, y0 + 7, 1, n('oxblood_velvet') if S.clan == 1 else S.quoin)
    v.npc(cx, y0 + 2, 3, S.faction, 'noble', rank)
    v.npc(cx - 3, y0 + 1, 6, S.faction, 'noble', rank - 1)
    v.npc(cx + 3, y0 + 1, 6, S.faction, 'scholar', rank - 1)
    for z in range(5, d - 2, 4):
        v.chandelier(cx, y0 + 8, z, S.chandelier, 2)
        for x in (a + 1, b - 1):
            v.put(x, y0, z, S.candelabra)
    for x in (a + 2, b - 2):
        v.loot(x, y0 + 1, 1, 'treasury_' + S.id, 'south')
    v.air(cx - 2, y0, d - 1, cx + 2, y0 + 4, d - 1)
    for x in range(cx - 2, cx + 3):
        v.put(x, y0 + 4, d - 1, stairs(S.trim_s, 'east' if x < cx else 'west', 'top') if abs(x - cx) == 2 else S.quoin)
    v.door2(cx - 1, y0, d - 1, S.door, 'south', 'left')
    v.door2(cx + 1, y0, d - 1, S.door, 'south', 'right')
    v.put(cx, y0, d - 1, S.f('pillar'))
    v.put(cx, y0 + 1, d - 1, S.f('pillar'))
    v.put(cx, y0 + 2, d - 1, S.f('capital'))
    for x in range(cx - 3, cx + 4):
        v.put(x, y0 + 9, d, S.floor)
        v.put(x, y0 + 8, d, stairs(S.trim_s, 'north', 'top'))
        v.put(x, y0 + 10, d, S.rail if abs(x - cx) < 3 else S.quoin)
        v.put(x, G + 1, d, stairs(S.stone_s, 'north'))
    v.put(cx - 3, y0 + 11, d, S.lan())
    v.put(cx + 3, y0 + 11, d, S.lan())
    for f in range(floors):
        yf = y0 + 5 * f
        if f >= 2:
            for x in range(2, a, 3):
                bed(v, x, yf, 1, 'north', S.bed)
            shelves(v, 'x', 1, b + 1, w - 2, yf, 3, 'south')
            v.put(b + 3, yf, d // 2, S.f('desk', 'west'))
        if f:
            v.put(a // 2, yf + 3, d // 2, S.chandelier)
            v.put((b + w) // 2, yf + 3, d // 2, S.chandelier)
    v.npc(a // 2, y0, d // 2, S.faction, 'merchant', rank - 1)
    v.npc((b + w) // 2, y0, d // 2, S.faction, 'alchemist', rank - 1)
    for f in range(floors - 1):
        ladder(v, 1, d - 2, y0 + 5 * f, y0 + 5 * f + 4, 'north')
        ladder(v, w - 2, d - 2, y0 + 5 * f, y0 + 5 * f + 4, 'north')
    rf = v.gable(0, 0, w - 1, d - 1, top + 1, 'z', S.roof, S.roof_core, 1, 1, wm, S.pane, S.ridge, finial=[S.rail, S.light, 'lightning_rod'])
    for tx, tz in ((0, 0), (w - 1, 0), (0, d - 1), (w - 1, d - 1)):
        gate_tower(v, S, tx, tz, G + 1, 5 * floors + 10, 3.4)
    if spire:
        v.cone(cx, rf + 1, d // 2, 3.6, 18, S.roof_core, [S.light, 'iron_bars', 'lightning_rod'])
    return top


def war_tent(v, S, w, d, role=None, rank=2, chief=False):
    """A big hide tent on poles (Decor tent pieces): fur floor, bedrolls, a brazier, trophies."""
    G = v.G
    cx = w // 2
    hw = w // 2
    for x in range(w):
        for z in range(d):
            v.put(x, G, z, S.planks)
            v.air(x, G + 1, z, x, G + hw + 3, z)
    for z in range(d):
        for i in range(-hw, hw + 1):
            x = cx + i
            if i == 0:
                v.put(x, G + hw + 2, z, S.f('tent_ridge', 'north'))
            else:
                v.put(x, G + hw + 2 - abs(i), z, S.f('tent_roof', 'west' if i < 0 else 'east'))
            if abs(i) == hw:
                v.put(x, G + 1, z, S.f('valance', 'west' if i < 0 else 'east'))
    for z in (0, d - 1):
        v.fill(cx, G + 1, z, cx, G + hw + 1, z, S.f('tent_pole'))
    if chief:
        for z in range(4, d - 2, 5):
            v.fill(cx, G + 1, z, cx, G + hw + 1, z, S.f('tent_pole'))
    v.put(cx, G + 1, d // 2 + (1 if chief else 0), st(S.brazier, lit='true'))
    for z in range(1, d - 1, 2):
        v.put(1, G + 1, z, prop('fur_rug', 'north'))
        v.put(w - 2, G + 1, z, prop('fur_rug', 'north'))
    v.put(1, G + 1, 1, S.f('trunk', 'east'))
    v.put(w - 2, G + 1, d - 2, prop('hunting_spoils', 'west'))
    if chief:
        v.put(cx, G + 1, 1, S.f('armchair', 'south'))
        v.put(cx - 1, G + 1, 1, prop('bone_totem', 'south'))
        v.put(cx + 1, G + 1, 1, prop('bone_totem', 'south'))
        v.npc(cx, G + 1, 3, S.faction, 'noble', rank)
        v.loot(w - 2, G + 1, 1, 'treasury_' + S.id, 'west')
    elif role:
        v.npc(cx, G + 1, d - 3, S.faction, role, rank)
        v.loot(w - 2, G + 1, 1, ROLE_TABLE[role] + '_' + S.id, 'west')
    else:
        v.loot(w - 2, G + 1, 1, 'house_' + S.id, 'west')


def cloister(t, S, x1, z1, x2, z2, r, rank=3):
    """A cloister court: arcaded walks round a garden with a well, monks' cells above, a scriptorium."""
    G = t.G
    wm = mixer(S.wall)
    t.fill(x1, G, z1, x2, G, z2, S.stone)
    t.walls(x1, G + 1, z1, x2, G + 9, z2, wm)
    t.air(x1 + 1, G + 1, z1 + 1, x2 - 1, G + 8, z2 - 1)
    t.fill(x1 + 1, G + 5, z1 + 1, x2 - 1, G + 5, z2 - 1, S.floor)
    ix1, iz1, ix2, iz2 = x1 + 4, z1 + 4, x2 - 4, z2 - 4
    t.air(ix1, G + 1, iz1, ix2, G + 30, iz2)
    for x in range(ix1, ix2 + 1):
        for z in range(iz1, iz2 + 1):
            t.put(x, G, z, mixer(S.ground))
            if r.random() < .3:
                t.put(x, G + 1, z, plant(S, r))
    for x in range(ix1 - 1, ix2 + 2):
        for z in (iz1 - 1, iz2 + 1):
            col = x % 2 == 0
            t.put(x, G + 1, z, S.f('pillar') if col else 'air')
            t.put(x, G + 2, z, S.f('pillar') if col else 'air')
            t.put(x, G + 3, z, S.f('capital') if col else stairs(S.trim_s, 'north' if z == iz1 - 1 else 'south', 'top'))
            t.put(x, G + 4, z, S.trim)
    for z in range(iz1 - 1, iz2 + 2):
        for x in (ix1 - 1, ix2 + 1):
            col = z % 2 == 0
            t.put(x, G + 1, z, S.f('pillar') if col else 'air')
            t.put(x, G + 2, z, S.f('pillar') if col else 'air')
            t.put(x, G + 3, z, S.f('capital') if col else stairs(S.trim_s, 'west' if x == ix1 - 1 else 'east', 'top'))
            t.put(x, G + 4, z, S.trim)
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if not (ix1 <= x <= ix2 and iz1 <= z <= iz2):
                t.put(x, G + 9, z, S.trim if x in (x1, x2) or z in (z1, z2) else S.floor)
    for x in range(x1 + 1, x2, 3):
        for z in (z1, z2):
            window(t, S, 'x', z, x, G + 6, 2, -1 if z == z1 else 1)
    for z in range(z1 + 1, z2, 3):
        for x in (x1, x2):
            window(t, S, 'z', x, z, G + 6, 2, -1 if x == x1 else 1)
    cxx, czz = (x1 + x2) // 2, (z1 + z2) // 2
    t.disk(cxx, G, czz, 1.6, S.stone)
    t.put(cxx, G, czz, 'water')
    t.fill(cxx - 1, G + 1, czz, cxx - 1, G + 3, czz, S.rail)
    t.fill(cxx + 1, G + 1, czz, cxx + 1, G + 3, czz, S.rail)
    t.put(cxx - 1, G + 4, czz, S.trim)
    t.put(cxx, G + 4, czz, S.trim)
    t.put(cxx + 1, G + 4, czz, S.trim)
    t.put(cxx, G + 3, czz, 'iron_chain')
    for x in range(x1 + 2, x2 - 1, 3):
        bed(t, x, G + 6, z1 + 1, 'south', S.bed)
        t.put(x + 1, G + 6, z1 + 1, candle('white', 1, True))
    shelves(t, 'x', z2 - 1, x1 + 2, x2 - 2, G + 6, 2, 'north')
    t.put(cxx, G + 6, z2 - 3, S.f('desk', 'north'))
    t.npc(cxx, G + 6, z2 - 4, S.faction, 'scholar', rank)
    t.npc(cxx, G + 1, z1 + 2, S.faction, 'alchemist', rank - 1)
    t.loot(x1 + 1, G + 6, z2 - 1, 'library_' + S.id, 'north')
    ladder(t, x1 + 1, z1 + 1, G + 1, G + 5, 'south')
    t.air(cxx, G + 1, z2, cxx, G + 2, z2)
    t.air(cxx, G + 1, z1, cxx, G + 2, z1)
    for x in range(x1 + 1, x2):
        for z in range(z1 + 1, z2):
            if not (ix1 - 1 <= x <= ix2 + 1 and iz1 - 1 <= z <= iz2 + 1) and (x + z) % 9 == 0:
                t.put(x, G + 8, z, S.f('pendant'))
    for zz in (z1, z2):
        for x in range(x1, x2 + 1):
            t.put(x, G + 10, zz, S.rail if x % 2 else S.quoin)
    for xx in (x1, x2):
        for z in range(z1, z2 + 1):
            t.put(xx, G + 10, z, S.rail if z % 2 else S.quoin)
    for xx, zz in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        gate_tower(t, S, xx, zz, G, 16, 2.6)


def foundry(v, S, w, d, rank=3):
    """Cinder Pact foundry: hall with a lava channel, crucibles, smokestacks, anvils, smith markers."""
    G = v.G
    y0 = G + 1
    wm = mixer(S.wall)
    v.fill(0, G, 0, w - 1, G, d - 1, S.stone)
    v.walls(0, y0, 0, w - 1, y0 + 9, d - 1, wm)
    v.air(1, y0, 1, w - 2, y0 + 20, d - 2)
    cx = w // 2
    for z in range(2, d - 2):
        v.put(cx, G, z, 'lava')
        v.put(cx - 1, G, z, S.trim)
        v.put(cx + 1, G, z, S.trim)
        if z % 4 == 0:
            v.put(cx, y0, z, 'iron_bars')
    for z in range(3, d - 3, 5):
        for x in (2, w - 3):
            v.fill(x - 1, y0, z - 1, x + 1, y0 + 2, z + 1, S.stone)
            v.put(x, y0 + 2, z, 'lava')
            v.put(x, y0 + 3, z, 'iron_bars')
            xa = x + (2 if x == 2 else -2)
            v.put(xa, y0, z, st('anvil', facing='north'))
            v.put(xa, y0, z + 1, st('blast_furnace', facing='east' if x == 2 else 'west', lit=True))
    for z in range(0, d, 4):
        for x in (0, w - 1):
            v.fill(x, y0, z, x, y0 + 9, z, S.trim)
            buttress(v, x, z, 'west' if x == 0 else 'east', y0, 8, S.stone, S.stone_s, 2)
    for z in range(2, d - 2, 4):
        for x, o in ((0, -1), (w - 1, 1)):
            v.lancet('z', x, z, y0 + 3, 4, S.pane, 1, S.trim, o)
    rf = v.gable(0, 0, w - 1, d - 1, y0 + 10, 'z', S.roof, S.roof_core, 1, 1, wm, S.pane, S.ridge)
    for z in (4, d - 6):
        for x in (2, w - 4):
            v.fill(x, y0 + 3, z, x + 1, rf + 8, z + 1, S.trim)
            v.put(x, rf + 9, z, 'campfire|lit=true,signal_fire=true')
            v.put(x + 1, rf + 9, z + 1, 'campfire|lit=true,signal_fire=true')
    v.air(cx - 1, y0, d - 1, cx + 1, y0 + 3, d - 1)
    v.put(cx - 2, y0 + 4, d, S.ban('south'))
    v.put(cx + 2, y0 + 4, d, S.ban('south'))
    v.npc(cx - 3, y0, d // 2, S.faction, 'smith', rank)
    v.npc(cx + 3, y0, d // 2 + 2, S.faction, 'smith', max(1, rank - 1))
    v.loot(1, y0, 1, 'armoury_' + S.id, 'south')
    v.loot(w - 2, y0, 1, 'armoury_' + S.id, 'south')
    for z in range(4, d - 3, 6):
        v.chandelier(cx, y0 + 9, z, S.lan(), 2)


def mausoleum(v, S, w, d, role=None, rank=2):
    """A family mausoleum-house: columned porch, sarcophagi below, living floor above, dome or hip roof."""
    G = v.G
    y0 = G + 2
    wm = mixer(S.wall)
    e = d - 4
    cx = w // 2
    top = shell(v, S, 0, 0, w - 1, e, y0, 2, wm, 4, skip=lambda x, z, f: f == 0 and z == e and abs(x - cx) <= 1)
    v.fill(0, G, 0, w - 1, G, e, S.stone)
    porch(v, S, cx, e, y0, 5 if w >= 7 else 3, 2, 4)
    v.air(cx, y0, e, cx, y0 + 2, e)
    for z in range(2, e - 1, 2):
        v.put(1, y0, z, n('coffin'))
        v.put(w - 2, y0, z, n('coffin'))
        v.put(1, y0 + 1, z, candle('white', 2, True))
    v.put(cx, y0, 2, S.candelabra)
    if role:
        v.npc(cx, y0, e - 2, S.faction, role, rank)
        v.loot(w - 2, y0 + 5, 1, ROLE_TABLE[role] + '_' + S.id, 'south')
    else:
        v.loot(w - 2, y0 + 5, 1, 'house_' + S.id, 'south')
    bed(v, 2, y0 + 5, 1, 'north', S.bed)
    v.put(cx, y0 + 8, e // 2, S.f('pendant'))
    v.air(w - 2, y0 + 4, e - 1, w - 2, y0 + 4, e - 1)
    ladder(v, w - 2, e - 1, y0, y0 + 4, 'north')
    rr = min(w, e + 1) / 2 - .5
    if (w + d) % 2 and rr >= 3:
        v.dome(cx, top + 1, e // 2, rr, S.roof_core, rr * 1.1, None, True, S.trim)
        v.put(cx, top + 1 + int(rr * 1.1) + 1, e // 2, S.light)
    else:
        v.hip(0, 0, w - 1, e, top + 1, S.roof, S.roof_core, 1, 1)
    for x in (0, w - 1):
        pinnacle(v, x, top + 1, 0, S.rail, [S.light], 1)
        pinnacle(v, x, top + 1, e, S.rail, [S.light], 1)


def canal(t, S, axis, c, a1, a2, width=3, liquid=None, bridges=()):
    """A sunken channel (water or lava) with railed banks and arched bridges at the given positions."""
    G = t.G
    liquid = liquid or 'water'
    hw = width // 2
    for a in range(a1, a2 + 1):
        for k in range(-hw - 1, hw + 2):
            x, z = (a, c + k) if axis == 'x' else (c + k, a)
            edge = abs(k) == hw + 1
            t.put(x, G - 3, z, S.stone)
            t.put(x, G - 2, z, S.stone if edge else liquid)
            t.put(x, G - 1, z, S.stone if edge else liquid)
            t.put(x, G, z, S.kerb if edge else 'air')
            t.put(x, G + 1, z, (S.rail if a % 4 else S.quoin) if edge else 'air')
    for b in bridges:
        for k in range(-hw - 2, hw + 3):
            for w_ in (-2, -1, 0, 1, 2):
                x, z = (b + w_, c + k) if axis == 'x' else (c + k, b + w_)
                t.put(x, G, z, S.stone)
                t.put(x, G + 1, z, S.rail if abs(w_) == 2 else 'air')
                if abs(k) <= hw and abs(w_) < 2:
                    t.put(x, G - 1, z, 'air')
        x, z = (b - 2, c - hw - 2) if axis == 'x' else (c - hw - 2, b - 2)
        t.put(x, G + 2, z, S.lan())


def fields(t, S, x1, z1, x2, z2, crop, r):
    """Tilled rows with a crop, a scarecrow and irrigation (outside the walls)."""
    G = t.G
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if (x - x1) % 4 == 0:
                t.put(x, G, z, 'water' if not S.gehena else S.kerb)
            else:
                t.put(x, G, z, 'farmland|moisture=7' if not S.gehena else S.sub)
                t.put(x, G + 1, z, crop)
    cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
    t.fill(cx, G + 1, cz, cx, G + 2, cz, S.fence)
    t.put(cx, G + 3, cz, n('skull_pike') + '|facing=south')


def outskirts(t, S, walls, r, variant, crop=None, mobs=()):
    """Outer-ring pieces outside the great walls. 'gate' carries the approach road from a district
    gate (towers, lamp posts, fields or graves beside it); 'graves' a cemetery over a catacomb with
    spawners; 'fields' crops and farmsteads; 'shanties' cabins round a watchtower."""
    G = t.G
    road = mixer(S.road)
    guards = S.clan_tag == 'vesper' or not S.gehena
    if variant == 'gate':
        for z in range(0, t.sz):
            for x in range(C - 3, C + 4):
                t.put(x, G, z, road if abs(x - C) <= 2 else S.kerb)
        for z in range(18, CELL, 6):
            for x in (C - 4, C + 4):
                lamp(t, x, G + 1, z, S, 4)
        for x in (C - 8, C + 8):
            gate_tower(t, S, x, 8, G, 16, 3.2)
        for x in range(C - 5, C + 6):
            t.put(x, G + 12, 8, S.trim)
            t.put(x, G + 13, 8, S.rail if x % 2 else S.quoin)
        t.post(C, G + 1, 14, S.clan_tag) if guards else None
        for (x1, x2) in ((3, 17), (31, 45)):
            if crop:
                fields(t, S, x1, 16, x2, t.sz - 3, crop, r)
            else:
                tombs(t, S, x1, 16, x2, t.sz - 3, r)
    elif variant.startswith('graves'):
        tombs(t, S, 4, 4, 44, t.sz - 4, r)
        undercroft(t, S, 14, 10, 34, 30, 7, list(mobs)[:3], 'crypt_' + S.id, (C, 32, 0, -1))
    elif variant == 'fields':
        for (x1, z1, x2, z2) in ((3, 3, 21, 19), (27, 3, 45, 19), (3, 23, 21, 38), (27, 23, 45, 38)):
            if crop and r.random() < .7:
                fields(t, S, x1, z1, x2, z2, crop, r)
            else:
                v = lot(t, x1 + 4, z1 + 4, x1 + 14, z1 + 14, 'south')
                cabin(v, S, 11, 11, None, 1)
        for z in range(0, CELL):
            for x in range(C - 1, C + 2):
                t.put(x, G, z, road)
    else:
        for (x1, z1) in ((3, 3), (14, 3), (27, 3), (38, 3), (3, 29), (14, 29), (33, 29)):
            v = lot(t, x1, z1, x1 + 8, z1 + 10, 'south' if z1 < 20 else 'north')
            cabin(v, S, 9, 11, r.choice(ROLES) if r.random() < .25 else None, 1)
        gate_tower(t, S, C, C, G, 20, 3.4)
        t.post(C + 5, G + 1, C, S.clan_tag) if guards else None
    if variant != 'gate':
        street_lamps(t, S, 12)



# ---------------------------------------------------------------- Court of Thorns capital
def th_core(t, S, walls, r, variant):
    G = t.G
    plaza(t, S, 2, 2, 46, 46)
    if variant == 'a':
        v = lot(t, 6, 4, 42, 34, 'south')
        palace(v, S, 37, 31, 5, 4, True)
        canal(t, S, 'x', 41, 8, 40, 3, 'water', (C,))
        for x in (6, 42):
            garden(t, S, x - 4, 37, x + 4, 46, False)
    else:
        v = lot(t, 8, 6, 40, 30, 'south')
        palace(v, S, 33, 25, 5, 3, True)
        garden(t, S, 14, 34, 34, 46, True)
        for x in (4, 44):
            gate_tower(t, S, x, 40, G, 22, 3.2)
    lamps_round(t, S, 3, 3, 45, 45, 7)
    guard_posts(t, S, [(C - 6, 45), (C + 6, 45), (3, 3), (45, 3)])


def th_district(t, S, walls, r, variant):
    G = t.G
    qs = lots(walls)
    if variant == 'canal':
        canal(t, S, 'x', C, 2, 46, 3, 'water', (C, 10, 38))
        for q in qs:
            terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .6 else [], 2, (3, 4))
    elif variant in ('opera', 'chapel'):
        vt_district(t, S, walls, r, variant)
        return
    elif variant == 'manors':
        for q in qs[:2]:
            v = lot(t, q[0], q[1], q[2], q[3], toward_cross(q[4]))
            manor(v, S, v.w, v.d, 3, 4, (r.choice(ROLES),), True)
        for q in qs[2:]:
            garden(t, S, q[0], q[1], q[2], q[3], r.random() < .5)
    elif variant == 'catacomb':
        for i, q in enumerate(qs):
            if i == 0:
                tombs(t, S, q[0], q[1], q[2], q[3], r)
            else:
                terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .5 else [], 2, (3, 4))
        undercroft(t, S, 3, 3, 21, 20, 8, ['thorn_stalker', 'mourner', 'thorn_stalker'], 'crypt_' + S.id, (C - 4, 18, 0, -1))
    else:
        for q in qs:
            terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .6 else [], 2, (3, 5))
    street_lamps(t, S, 8)
    guard_posts(t, S, [(C, C + 4)])


def th_ward(t, S, walls, r, variant):
    qs = lots(walls)
    for i, q in enumerate(qs):
        if variant == 'garden' and i == 0:
            garden(t, S, q[0], q[1], q[2], q[3], True)
        elif variant == 'manor' and i == 0:
            v = lot(t, q[0], q[1], q[2], q[3], toward_cross(q[4]))
            manor(v, S, v.w, v.d, 3, 3, (r.choice(ROLES),), True)
        else:
            terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .4 else [], 2, (3, 4))
    street_lamps(t, S, 8)


# ---------------------------------------------------------------- Pale Dynasty necropolis-city
def pa_houses(t, S, q, r, roles=()):
    """Two rows of mausoleum-houses in a quadrant, fronts on both streets."""
    x1, z1, x2, z2, quad = q
    face = toward_cross(quad)
    roles = list(roles)
    half = (z2 - z1 + 1) // 2
    rows = ((z1 + half, z2, face), (z1, z1 + half - 1, OPP[face])) if face == 'south' else ((z1, z1 + half - 1, face), (z1 + half, z2, OPP[face]))
    for (a, b) in ((x1, x1 + 9), (x1 + 10, x2)):
        if b - a < 6:
            continue
        for j, (za, zb, f) in enumerate(rows):
            if zb - za < 8:
                continue
            v = lot(t, a, za, b, zb, f)
            mausoleum(v, S, v.w, v.d, roles.pop(0) if roles and j == 0 else None, 2)


def pa_core(t, S, walls, r, variant):
    G = t.G
    plaza(t, S, 2, 2, 46, 46)
    if variant == 'a':
        v = lot(t, 8, 6, 40, 34, 'south')
        palace(v, S, 33, 29, 5, 5, True)
    else:
        # the Ossuary Dome: a rotunda over the dynasty's tombs with the regent's court inside
        cz = 21
        wm = mixer(S.wall)
        t.cyl(C, G + 1, cz, G + 14, 13, wm, 1.4)
        for y in range(G + 1, G + 15):
            t.disk(C, y, cz, 11.6, 'air')
        t.disk(C, G, cz, 12, S.trim)
        t.dome(C, G + 15, cz, 13, S.roof_core, 12, None, True, S.trim)
        t.put(C, G + 28, cz, S.trim)
        t.put(C, G + 29, cz, S.light)
        t.put(C, G + 30, cz, 'lightning_rod')
        for i in range(16):
            a = i * math.pi / 8
            x, z = C + round(math.cos(a) * 14), cz + round(math.sin(a) * 14)
            t.fill(x, G + 1, z, x, G + 16, z, S.trim)
            pinnacle(t, x, G + 17, z, S.rail, [S.light], 1)
            if i % 2:
                xx, zz = C + round(math.cos(a) * 12.8), cz + round(math.sin(a) * 12.8)
                for y in range(G + 4, G + 12):
                    t.put(xx, y, zz, S.pane)
        for i in range(8):
            a = i * math.pi / 4
            x, z = C + round(math.cos(a) * 8), cz + round(math.sin(a) * 8)
            t.put(x, G + 1, z, n('coffin'))
            t.put(x, G + 2, z, candle('white', 3, True))
        t.fill(C - 2, G + 1, cz - 3, C + 2, G + 1, cz + 1, S.trim)
        t.put(C, G + 2, cz - 2, prop('velvet_throne', 'south'))
        t.npc(C, G + 2, cz, S.faction, 'noble', 5)
        t.npc(C - 4, G + 1, cz + 4, S.faction, 'scholar', 4)
        t.npc(C + 4, G + 1, cz + 4, S.faction, 'noble', 4)
        t.loot(C - 3, G + 1, cz - 8, 'treasury_' + S.id, 'south')
        t.loot(C + 3, G + 1, cz - 8, 'treasury_' + S.id, 'south')
        t.chandelier(C, G + 22, cz, S.chandelier, 5)
        t.air(C - 1, G + 1, cz + 11, C + 1, G + 4, cz + 14)
        for x in range(C - 1, C + 2):
            for z in range(cz + 11, cz + 15):
                t.put(x, G, z, S.trim)
        for x in (8, 40):
            for z in (8, 36):
                SK.tomb(t, x, G, z, 'south', 2, 'polished_blackstone', True)
        for x in range(6, 43, 6):
            t.fill(x, G + 1, 43, x, G + 6, 43, S.trim)
            t.put(x, G + 7, 43, S.light)
    lamps_round(t, S, 3, 3, 45, 45, 7)
    guard_posts(t, S, [(C - 6, 45), (C + 6, 45)])


def pa_district(t, S, walls, r, variant):
    G = t.G
    qs = lots(walls)
    if variant == 'mirror':
        for x in range(4, 45):
            for z in range(4, 21):
                d = ((x - C) / 19) ** 2 + ((z - 12) / 8) ** 2
                if d < 1:
                    t.put(x, G, z, 'water' if d < .8 else S.kerb)
                    if d < .8:
                        t.put(x, G - 1, z, n('mirrorstone'))
        for x in range(8, 41, 8):
            t.put(x, G + 1, 21, S.trim)
            t.put(x, G + 2, 21, S.light)
        statue(t, C, G + 1, 12, 'south', S.trim, S.quoin)
        for q in qs[2:]:
            pa_houses(t, S, q, r, [r.choice(ROLES)])
    elif variant == 'catacomb':
        for i, q in enumerate(qs):
            if i < 2:
                tombs(t, S, q[0], q[1], q[2], q[3], r)
            else:
                pa_houses(t, S, q, r, [r.choice(ROLES)])
        undercroft(t, S, 3, 3, 45, 20, 9, ['ivory_ghoul', 'glass_wraith', 'ivory_ghoul', 'ivory_ghoul'], 'crypt_' + S.id, (C, 22, 0, -1))
    elif variant == 'ossuary':
        nw, ne, sw, se = qs
        v = lot(t, nw[0], nw[1], ne[2], nw[3], 'south')
        hall(v, S, ne[2] - nw[0] + 1, nw[3] - nw[1] + 1, 12, 'chapel', 3)
        pa_houses(t, S, sw, r, [r.choice(ROLES)])
        pa_houses(t, S, se, r, [r.choice(ROLES)])
    else:
        for q in qs:
            pa_houses(t, S, q, r, [r.choice(ROLES)] if r.random() < .6 else [])
    street_lamps(t, S, 8)
    guard_posts(t, S, [(C, C + 4)])


def pa_ward(t, S, walls, r, variant):
    qs = lots(walls)
    for i, q in enumerate(qs):
        if variant == 'tombs' and i in (0, 3):
            tombs(t, S, q[0], q[1], q[2], q[3], r)
        else:
            pa_houses(t, S, q, r, [r.choice(ROLES)] if r.random() < .4 else [])
    street_lamps(t, S, 8)


# ---------------------------------------------------------------- Cinder Pact forge-city
def ci_core(t, S, walls, r, variant):
    G = t.G
    plaza(t, S, 2, 2, 46, 46)
    if variant == 'a':
        v = lot(t, 6, 4, 42, 32, 'south')
        palace(v, S, 37, 29, 5, 4, True)
        canal(t, S, 'x', 39, 4, 44, 3, 'lava', (C, 10, 38))
    else:
        v = lot(t, 12, 4, 36, 40, 'south')
        foundry(v, S, 25, 37, 4)
        for x in (5, 43):
            gate_tower(t, S, x, 12, G, 26, 3.4)
            gate_tower(t, S, x, 36, G, 20, 3.0)
        t.npc(6, G + 1, C, S.faction, 'noble', 5)
        t.loot(5, G + 1, C - 3, 'treasury_' + S.id)
        t.loot(43, G + 1, C - 3, 'treasury_' + S.id)
        t.npc(42, G + 1, C, S.faction, 'noble', 4)
    lamps_round(t, S, 3, 3, 45, 45, 7)
    guard_posts(t, S, [(C - 6, 45), (C + 6, 45)])


def ci_district(t, S, walls, r, variant):
    G = t.G
    qs = lots(walls)
    if variant == 'foundry':
        v = lot(t, 3, 2, 21, qs[2][3], 'east')
        foundry(v, S, v.w, v.d, 3)
        for q in qs[1::2]:
            terraces(t, S, q, r, [r.choice(ROLES)], 2, (3, 4))
    elif variant == 'smelters':
        canal(t, S, 'z', C, 2, 46, 3, 'lava', (10, 38))
        for q in qs:
            v = lot(t, q[0] + 1, q[1] + 1, q[2] - 1, q[1] + 11, toward_cross(q[4]) if q[4][0] == 'n' else 'north')
            forge_shed(v, S, v.w, v.d, 2)
            for x in range(q[0] + 1, q[2] - 1, 5):
                t.fill(x, G + 1, q[3] - 3, x + 1, G + 14, q[3] - 2, S.trim)
                t.put(x, G + 15, q[3] - 3, 'campfire|lit=true,signal_fire=true')
    elif variant == 'pit':
        for x in range(6, 43):
            for z in range(6, 43):
                d = math.hypot(x - C, z - C)
                if d < 15:
                    depth = int(min(8, (15 - d) * .8))
                    t.air(x, G - depth, z, x, G, z)
                    t.put(x, G - depth - 1, z, 'lava' if depth >= 7 else S.stone)
                elif d < 16.5:
                    t.put(x, G + 1, z, S.rail)
        for i in range(4):
            a = i * math.pi / 2 + .4
            x, z = C + round(math.cos(a) * 18), C + round(math.sin(a) * 18)
            gate_tower(t, S, x, z, G, 14, 2.4)
        t.spawn(C, G - 6, C - 9, 'cinder_imp')
        t.spawn(C, G - 6, C + 9, 'cinder_imp')
        t.loot(C - 9, G - 5, C, 'crypt_' + S.id)
        t.loot(C + 9, G - 5, C, 'crypt_' + S.id)
    else:
        for q in qs:
            terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .6 else [], 2, (3, 4))
    street_lamps(t, S, 8)
    guard_posts(t, S, [(C, C + 4)])


def ci_ward(t, S, walls, r, variant):
    qs = lots(walls)
    for i, q in enumerate(qs):
        if variant == 'forge' and i == 0:
            v = lot(t, q[0] + 1, q[1] + 1, q[2] - 1, q[1] + 12, toward_cross(q[4]))
            forge_shed(v, S, v.w, v.d, 2)
        else:
            terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .4 else [], 2, (3, 4))
    street_lamps(t, S, 8)


# ---------------------------------------------------------------- Ashen Pack war-camp city
def as_core(t, S, walls, r, variant):
    G = t.G
    t.disk(C, G, C, 21, mixer(S.road))
    if variant == 'a':
        v = lot(t, C - 8, 4, C + 8, 36, 'north')
        longhouse(v, S, 17, 33, None, 5, True, wh=5)
        for x in (6, 42):
            for z in (8, 22, 36):
                totem(t, S, x, z, 6, 'east' if x < C else 'west')
    else:
        v = lot(t, C - 7, 8, C + 7, 30, 'south')
        war_tent(v, S, 15, 23, None, 5, True)
        standing_stones(t, S, C, 39, 5, 8, (3, 5))
        t.put(C, G + 1, 39, n('howl_stone'))
    for x, z in ((8, 41), (40, 41), (8, 7), (40, 7)):
        v = lot(t, x - 4, z - 4, x + 4, z + 4, 'south')
        war_tent(v, S, 9, 9, r.choice(ROLES), 3)
    t.npc(C + 6, G + 1, 42, S.faction, 'noble', 4)
    lamps_round(t, S, 3, 3, 45, 45, 11)


def as_district(t, S, walls, r, variant):
    G = t.G
    qs = lots(walls)
    for i, q in enumerate(qs):
        x1, z1, x2, z2, quad = q
        kind = variant if variant != 'mixed' else ['tents', 'longhouse', 'ring', 'smithy'][(i + r.randrange(4)) % 4]
        if kind == 'tents':
            for a in range(x1, x2 - 6, 10):
                for b in range(z1, z2 - 6, 10):
                    v = lot(t, a, b, a + 8, b + 8, toward_cross(quad))
                    war_tent(v, S, 9, 9, r.choice(ROLES) if r.random() < .3 else None, 2)
        elif kind == 'longhouse':
            v = lot(t, x1 + 2, z1, x2 - 2, z2, toward_cross(quad))
            longhouse(v, S, v.w, v.d, r.choice(ROLES) if r.random() < .5 else None, 2)
        elif kind == 'ring':
            training_yard(t, S, x1, z1, x2, z2, r)
        else:
            v = lot(t, x1 + 1, z1 + 2, x2 - 1, z1 + 11, toward_cross(quad))
            forge_shed(v, S, v.w, v.d, 2)
    street_lamps(t, S, 12)


def as_ward(t, S, walls, r, variant):
    as_district(t, S, walls, r, 'tents' if variant == 'tents' else 'mixed')


# ---------------------------------------------------------------- Penitent Order fortress-monastery
def pe_core(t, S, walls, r, variant):
    G = t.G
    plaza(t, S, 2, 2, 46, 46)
    if variant == 'a':
        v = lot(t, 12, 3, 36, 44, 'south')
        hall(v, S, 25, 42, 18, 'chapel', 5, ('noble',))
        for x in (8, 40):
            gate_tower(t, S, x, 40, G, 30, 3.6)
        t.npc(C, G + 3, 9, S.faction, 'noble', 5)
    else:
        cloister(t, S, 5, 5, 43, 43, r, 4)
        t.npc(C, G + 1, 8, S.faction, 'noble', 5)
        t.loot(C - 2, G + 1, 7, 'treasury_' + S.id)
        t.loot(C + 2, G + 1, 7, 'treasury_' + S.id)
    lamps_round(t, S, 3, 3, 45, 45, 7)
    guard_posts(t, S, [(3, 3), (45, 3), (3, 45), (45, 45)])


def pe_district(t, S, walls, r, variant):
    G = t.G
    qs = lots(walls)
    if variant == 'cloister':
        cloister(t, S, 3, 3, 45, qs[2][3], r, 3)
    elif variant == 'barracks':
        for i, q in enumerate(qs):
            if i < 2:
                v = lot(t, q[0] + 2, q[1], q[2] - 2, q[3], toward_cross(q[4]))
                barracks(v, S, v.w, v.d, 3, 3)
            else:
                training_yard(t, S, q[0], q[1], q[2], q[3], r)
    elif variant == 'penance':
        for x in range(3, 46):
            for z in range(3, 21):
                t.put(x, G, z, mixer(S.road))
        gallows(t, S, 12, 10)
        gallows(t, S, 36, 10)
        for x in range(8, 41, 4):
            t.put(x, G + 1, 18, st(n('pyre'), half='lower', lit='true'))
            t.put(x, G + 2, 18, st(n('pyre'), half='upper', lit='true'))
        for q in qs[2:]:
            terraces(t, S, q, r, [r.choice(ROLES)], 3, (2, 3))
    else:
        for q in qs:
            terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .6 else [], 3, (2, 3))
        if variant == 'ossuary':
            undercroft(t, S, 3, 3, 21, 20, 8, ['dune_flagellant', 'ash_revenant'], 'crypt_' + S.id, (C - 4, 18, 0, -1))
    street_lamps(t, S, 8)
    guard_posts(t, S, [(C, C + 4)])


def pe_ward(t, S, walls, r, variant):
    qs = lots(walls)
    for i, q in enumerate(qs):
        if variant == 'yard' and i == 0:
            training_yard(t, S, q[0], q[1], q[2], q[3], r)
        elif variant == 'grave' and i == 1:
            tombs(t, S, q[0], q[1], q[2], q[3], r)
        else:
            terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .4 else [], 3, (2, 3))
    street_lamps(t, S, 8)


def gehena_market(t, S, walls, r, variant):
    if S.clan == 2:
        ft_market(t, S, walls, r, variant)
    elif S.clan == 3:
        dt_market(t, S, walls, r, variant)
    else:
        vt_market(t, S, walls, r, variant)


def _outer(kind, crop, mobs):
    return lambda t, S, walls, r, v: outskirts(t, S, walls, r, kind, crop, mobs)


def gehena_spec(style, title, biomes, core, annex, districts, wards, outers, wall='great', crop=None, mobs=(), gore=None, closeups=()):
    pieces = [(f'core_{v}', core, v, 'core') for v in ('a', 'b')]
    pieces += [(f'market_{v}', gehena_market, v, 'market') for v in ('a', 'b')]
    pieces += [(f'annex_{v}', annex[0], v, 'annex') for v in annex[1]]
    pieces += [(d, fn, v, 'district') for d, fn, v in districts]
    pieces += [(w_, fn, v, 'ward') for w_, fn, v in wards]
    pieces += [('gate_fields', _outer('gate', crop, mobs), 'gate', 'outer_gate'), ('gate_graves', _outer('gate', None, mobs), 'gate', 'outer_gate')]
    pieces += [(f'outer_{v}', _outer(v, crop, mobs), v, 'outer') for v in outers]
    return dict(style=style, dim='gehena', G=10, H=70, wall=wall, outer=True, title=title, biomes=biomes,
                core_exits={'n': 'annex', 'e': 'district', 's': 'market', 'w': 'district'}, pieces=pieces,
                gore=gore or {'*': dict(slumped=2, bones=3, splatter=4, inner_blood=2)}, closeups=list(closeups),
                wall_h=15 if wall == 'great' else 8)


GEHB = lambda *ids: ['noctis:' + i for i in ids]
SPECS['thorn_capital'] = gehena_spec(
    THORNS, 'Court of Thorns capital', GEHB('thornlands', 'weeping_grove'), th_core, (vt_manor, ('a', 'b')),
    [('canals', th_district, 'canal'), ('opera', th_district, 'opera'), ('manors', th_district, 'manors'),
     ('chapel', th_district, 'chapel'), ('catacombs', th_district, 'catacomb'), ('terraces', th_district, 'terraces')],
    [('ward_terraces', th_ward, 'terraces'), ('ward_garden', th_ward, 'garden'), ('ward_manor', th_ward, 'manor')],
    ['graves', 'fields', 'shanties'], crop=n('bloodrose') + '|age=3', mobs=('thorn_stalker', 'mourner', 'thorn_stalker'),
    closeups=[('core_a', 0, None), ('canals', 0, None), ('catacombs', 1, 6)])
SPECS['pale_necropolis'] = gehena_spec(
    PALE, 'Pale Dynasty necropolis', GEHB('ivory_wastes', 'mirror_lakes', 'hollow_deeps'), pa_core, (vt_manor, ('a', 'b')),
    [('mirror', pa_district, 'mirror'), ('catacombs', pa_district, 'catacomb'), ('ossuary', pa_district, 'ossuary'),
     ('tombs', pa_district, 'houses'), ('tombs_b', pa_district, 'houses')],
    [('ward_tombs', pa_ward, 'tombs'), ('ward_houses', pa_ward, 'houses')],
    ['graves', 'shanties', 'graves2'], crop=None, mobs=('ivory_ghoul', 'glass_wraith', 'ivory_ghoul'),
    closeups=[('core_b', 0, None), ('core_a', 0, None), ('catacombs', 0, 4)])
SPECS['cinder_forge_city'] = gehena_spec(
    CINDER, 'Cinder Pact forge-city', GEHB('ember_fen', 'obsidian_spires'), ci_core, (vt_manor, ('a', 'b')),
    [('foundry', ci_district, 'foundry'), ('smelters', ci_district, 'smelters'), ('pit', ci_district, 'pit'),
     ('terraces', ci_district, 'terraces')],
    [('ward_terraces', ci_ward, 'terraces'), ('ward_forge', ci_ward, 'forge')],
    ['shanties', 'graves', 'fields'], crop=n('ember_bloom'), mobs=('cinder_imp', 'spire_gargoyle', 'cinder_imp'),
    closeups=[('core_b', 0, None), ('smelters', 0, None), ('pit', 0, None)])
SPECS['ashen_warcamp'] = gehena_spec(
    ASHEN, 'Ashen Pack war-camp', GEHB('glacier_of_sorrow', 'frozen_catacombs', 'charnel_fields'), as_core, (ft_moot, ('a', 'b')),
    [('tents', as_district, 'tents'), ('camp', as_district, 'mixed'), ('halls', as_district, 'longhouse'), ('rings', as_district, 'mixed')],
    [('ward_tents', as_ward, 'tents'), ('ward_camp', as_ward, 'mixed')],
    ['shanties', 'graves', 'fields'], wall='palisade', crop=None, mobs=('frost_wight', 'ash_revenant', 'frost_wight'),
    gore={'*': dict(bones=6, ribcage=1, rack=1, splatter=4, slumped=2),
          'core': dict(pikes=['hunter_head_pike', 'vampire_head_pike', 'skull_pike'], ring=8, bones=6, campfire=2)},
    closeups=[('core_a', 0, None), ('tents', 0, None), ('camp', 2, None)])
SPECS['penitent_fortress'] = gehena_spec(
    PENITENT, 'Penitent Order fortress-monastery', GEHB('salt_of_ashes', 'penitent_dunes'), pe_core, (dt_keep, ('a', 'b')),
    [('cloister', pe_district, 'cloister'), ('barracks', pe_district, 'barracks'), ('penance', pe_district, 'penance'),
     ('ossuary', pe_district, 'ossuary'), ('houses', pe_district, 'houses')],
    [('ward_yard', pe_ward, 'yard'), ('ward_grave', pe_ward, 'grave'), ('ward_houses', pe_ward, 'houses')],
    ['graves', 'shanties', 'fields'], crop=n('penitent_sage'), mobs=('dune_flagellant', 'ash_revenant', 'dune_flagellant'),
    gore={'*': dict(pikes=['werewolf_head_pike', 'vampire_head_pike'], ring=3, stakes=3, splatter=3, slumped=2),
          'market': dict(pikes=['werewolf_head_pike', 'vampire_head_pike'], ring=6, pyre=1, gibbet=1)},
    closeups=[('core_a', 0, None), ('core_b', 0, 9), ('penance', 0, None)])



# ================================================================ faction strongholds (castles with boss lairs)
BOSS_NAMES = {1: 'Countess Maren', 2: 'Hrodulf', 3: 'Grandmaster Aldric', 6: 'Witchfinder Kael'}


def boss_arena(t, S, cx, cz, rad, yb, h, kind, mobs, table):
    """Round vaulted lair under the keep: patterned floor, a ring of pillars with braziers, the lair
    marker (br.noctis.Dread wakes the boss when a bound player comes within 14 blocks), a dais with the
    hoard, alcoves with spawners, chained remains."""
    R = int(rad) + 2
    t.fill(cx - R, yb - 2, cz - R, cx + R, yb + h + 1, cz + R, S.stone)
    for y in range(yb, yb + h):
        k = 1 - max(0, y - (yb + h - 5)) / 6
        t.disk(cx, y, cz, rad * (k if k > 0 else .2), 'air')
    for x in range(cx - R, cx + R + 1):
        for z in range(cz - R, cz + R + 1):
            d = math.hypot(x - cx, z - cz)
            if d <= rad:
                ring = int(d) % 4
                t.put(x, yb - 1, z, S.trim if ring == 0 else S.quoin if ring == 2 else S.stone)
    t.ring(cx, yb - 1, cz, 2.2, n('profane_obsidian') if S.clan == 1 else S.quoin, 1)
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        x, z = cx + round(math.cos(a) * rad * .72), cz + round(math.sin(a) * rad * .72)
        t.fill(x, yb, z, x, yb + h - 3, z, S.trim)
        t.put(x, yb + h - 2, z, S.quoin)
        t.put(x, yb + 3, z + (1 if z < cz else -1), st(S.brazier, lit='true'))
    # dais and hoard on the north side
    for x in range(cx - 3, cx + 4):
        for z in range(cz - int(rad) + 1, cz - int(rad) + 4):
            t.put(x, yb, z, S.trim)
    t.put(cx, yb + 1, cz - int(rad) + 1, prop('velvet_throne', 'south') if S.clan == 1 else S.f('armchair', 'south'))
    for dx in (-3, -2, 2, 3):
        t.loot(cx + dx, yb + 1, cz - int(rad) + 1, table, 'south')
    for dx in (-1, 1):
        t.put(cx + dx, yb + 1, cz - int(rad) + 1, S.ban('south'))
    # spawner alcoves east and west
    for sx, mob in ((cx - int(rad) - 1, mobs[0]), (cx + int(rad) + 1, mobs[1 % len(mobs)])):
        t.air(sx - 1, yb, cz - 1, sx + 1, yb + 3, cz + 1)
        t.spawn(sx, yb, cz, mob, 2, (300, 700), 5)
        for dz in (-1, 1):
            t.put(sx, yb, cz + dz, n('skull_pile'))
    t.lair(cx, yb, cz, kind)
    t.chandelier(cx, yb + h - 1, cz, S.chandelier, 2)


def crypt_stair(t, S, x, z, depth, dz=-1):
    """A wide stair from the surface at (x, z) down depth steps toward dz, roofed by a little shrine."""
    G = t.G
    face = 'south' if dz < 0 else 'north'
    for i in range(depth + 1):
        Z = z + dz * i
        for w in (-1, 0, 1):
            for hh in range(1, 5):
                t.put(x + w, G - i + hh, Z, 'air')
            t.put(x + w, G - i, Z, stairs(S.trim_s, face))
            t.put(x + w, G - i - 1, Z, S.stone)
        for w in (-2, 2):
            t.fill(x + w, G - i - 1, Z, x + w, G - i + 4, Z, S.stone)
        t.put(x, G - i + 4, Z, S.stone)
        if i % 3 == 1:
            t.put(x + 1, G - i + 3, Z, S.lan())
    for w in (-2, 2):
        t.fill(x + w, G + 1, z, x + w, G + 4, z, S.quoin)
        t.put(x + w, G + 5, z, S.light)
    for w in range(-2, 3):
        t.put(x + w, G + 5, z, S.trim)
    t.put(x, G + 6, z, S.ban('south' if dz < 0 else 'north') if False else S.quoin)
    return G - depth


def guardroom(t, S, x1, z1, x2, z2, y, mob, table):
    t.fill(x1, y - 1, z1, x2, y + 4, z2, S.stone)
    t.air(x1 + 1, y, z1 + 1, x2 - 1, y + 3, z2 - 1)
    t.spawn((x1 + x2) // 2, y, (z1 + z2) // 2, mob, 2, (250, 600), 6)
    t.loot(x1 + 1, y, z1 + 1, table, 'south')
    t.put(x2 - 1, y, z2 - 1, n('slumped_skeleton') + '|facing=north')
    t.put(x1 + 1, y + 2, z2 - 1, S.lan())
    for x in range(x1 + 1, x2):
        t.put(x, y + 3, z1 + 1, 'cobweb') if (x + y) % 3 == 0 and not S.gehena else None


def sh_core(t, S, walls, r, variant):
    """The keep: a towered donjon over its inner bailey; under it the lair of the faction elder."""
    G = t.G
    plaza(t, S, 2, 2, 46, 46, True)
    v = lot(t, 11, 6, 37, 32, 'south')
    wm = mixer(S.wall)
    top = shell(v, S, 0, 0, 26, 26, G + 2, 5, wm, 3, skip=lambda x, z, f: f == 0 and z == 26 and abs(x - 13) <= 2)
    v.fill(0, G, 0, 26, G + 1, 26, S.stone)
    v.air(11, G + 2, 26, 15, G + 5, 26)
    v.door2(12, G + 2, 26, S.door, 'south', 'left')
    v.door2(14, G + 2, 26, S.door, 'south', 'right')
    v.put(13, G + 2, 26, S.f('pillar'))
    v.put(13, G + 3, 26, S.f('pillar'))
    v.put(13, G + 4, 26, S.f('capital'))
    porch(v, S, 13, 26, G + 2, 9, 3, 5)
    # great hall on the ground floor, the castellan and his table
    for z in range(4, 24, 3):
        v.put(8, G + 2, z, S.table)
        v.put(18, G + 2, z, S.table)
        v.put(7, G + 2, z, prop(S.chair, 'east'))
        v.put(19, G + 2, z, prop(S.chair, 'west'))
    v.fill(9, G + 2, 1, 17, G + 2, 3, S.trim)
    v.put(13, G + 3, 2, prop('velvet_throne', 'south') if S.clan == 1 else S.f('armchair', 'south'))
    for x in (10, 16):
        v.put(x, G + 3, 1, S.ban('south'))
    v.npc(13, G + 3, 4, S.faction, 'noble', 4)
    v.npc(9, G + 2, 20, S.faction, 'smith', 3)
    v.npc(17, G + 2, 20, S.faction, 'scholar', 3)
    for z in range(5, 24, 6):
        v.put(13, G + 6, z, S.chandelier)
    fireplace2(v, S, 1, 13, G + 2, 'z', 'east')
    fireplace2(v, S, 25, 13, G + 2, 'z', 'west')
    for f in range(1, 5):
        yf = G + 2 + 5 * f
        for x in range(2, 25, 4):
            bed(v, x, yf, 1, 'north', S.bed) if f in (2, 3) else None
        if f == 1:
            shelves(v, 'x', 1, 2, 24, yf, 3, 'south')
            v.loot(2, yf, 24, 'treasury_' + S.id, 'north')
            v.loot(24, yf, 24, 'treasury_' + S.id, 'north')
        v.put(13, yf + 3, 13, S.chandelier)
    for f in range(4):
        ladder(v, 25, 25, G + 2 + 5 * f, G + 6 + 5 * f, 'north')
    rf = v.hip(0, 0, 26, 26, top + 1, S.roof, S.roof_core, 1, 1)
    for tx, tz in ((0, 0), (26, 0), (0, 26), (26, 26)):
        gate_tower(v, S, tx, tz, G + 1, 36, 4.2)
    v.cone(13, rf - 2, 13, 4.2, 16, S.roof_core, [S.light, 'iron_bars', 'lightning_rod'])
    # the lair under the keep and the stair down from the bailey
    yb = G - 11
    boss_arena(t, S, C, 18, 10, yb, 9, S.boss, S.mobs, 'hoard_' + S.id)
    crypt_stair(t, S, C, 44, 11, -1)
    t.air(C - 1, yb, 29, C + 1, yb + 3, 33)
    for z in range(29, 34):
        t.put(C - 2, yb + 2, z, S.lan('east')) if z % 2 else None
    guardroom(t, S, C - 9, 29, C - 3, 36, yb, S.mobs[0], 'crypt_' + S.id)
    guardroom(t, S, C + 3, 29, C + 9, 36, yb, S.mobs[1 % len(S.mobs)], 'crypt_' + S.id)
    for z in (31, 34):
        t.put(C - 3, yb + 1, z, 'iron_bars')
        t.put(C + 3, yb + 1, z, 'iron_bars')
    lamps_round(t, S, 3, 3, 45, 45, 8)
    guard_posts(t, S, [(6, 40), (42, 40), (6, 6), (42, 6)])


def sh_gate(t, S, walls, r, variant):
    """Outer bailey: the barbican yard behind the main gate with the quartermasters' stalls."""
    G = t.G
    plaza(t, S, 3, 3, 45, 41)
    for k, ((x, z), role) in enumerate(zip(((11, 12), (37, 12), (11, 26), (37, 26)), ('merchant', 'smith', 'alchemist', 'scholar'))):
        stall(t, S, x, z, role, 2 + k % 2)
    t.put(C - 2, G + 1, 6, n('bounty_board'))
    t.put(C + 2, G + 1, 6, n('bounty_board'))
    for x in (C - 6, C + 6):
        gate_tower(t, S, x, 20, G, 18, 2.8)
    if S.clan == 3:
        gallows(t, S, C, 30)
    else:
        t.put(C, G + 1, 30, st(n('pyre'), half='lower', lit='true'))
        t.put(C, G + 2, 30, st(n('pyre'), half='upper', lit='true'))
    lamps_round(t, S, 3, 3, 45, 41, 8)
    guard_posts(t, S, [(C - 4, 40), (C + 4, 40), (C, 20)])


def sh_wing(t, S, walls, r, variant):
    """A castle wing: great hall, chapel, barracks or library tower, with a crypt of spawners below."""
    G = t.G
    qs = lots(walls)
    nw, ne, sw, se = qs
    if variant == 'hall':
        v = lot(t, 4, 3, 44, 21, 'north')
        hall(v, S, 41, 19, 12, 'moot' if S.clan == 2 else 'guild', 3, ('merchant',)) if False else None
        v = lot(t, 14, 3, 34, 38, 'north')
        hall(v, S, 21, 36, 13, 'moot' if S.clan == 2 else 'guild', 3, ('merchant',))
        undercroft(t, S, 2, 3, 12, 38, 8, [S.mobs[0], S.mobs[-1]], 'crypt_' + S.id, (7, 40, 0, -1))
        undercroft(t, S, 36, 3, 46, 38, 8, [S.mobs[1 % len(S.mobs)]], 'crypt_' + S.id, (41, 40, 0, -1))
    elif variant == 'chapel':
        v = lot(t, nw[0], nw[1], ne[2], nw[3], 'south')
        hall(v, S, ne[2] - nw[0] + 1, nw[3] - nw[1] + 1, 14, 'chapel', 3)
        tombs(t, S, sw[0], sw[1], sw[2], sw[3], r)
        undercroft(t, S, se[0], se[1], se[2], se[3], 8, list(S.mobs)[:2], 'crypt_' + S.id, (se[0] - 3, se[1] + 2, 0, 1) if False else ((se[0] + se[2]) // 2, se[1] - 2, 0, 1))
        terraces(t, S, se, r, [], 2, (2, 3)) if False else None
    elif variant == 'barracks':
        for q in (nw, ne):
            v = lot(t, q[0] + 1, q[1], q[2] - 1, q[3], toward_cross(q[4]))
            barracks(v, S, v.w, v.d, 3, 2)
        training_yard(t, S, sw[0], sw[1], sw[2], sw[3], r)
        v = lot(t, se[0] + 1, se[1] + 1, se[2] - 1, se[1] + 11, 'north')
        forge_shed(v, S, v.w, v.d, 3)
        undercroft(t, S, 3, 3, 46, 20, 9, list(S.mobs), 'crypt_' + S.id, (C, 22, 0, -1))
    else:  # library tower and gardens
        gate_tower(t, S, 12, 12, G, 40, 6.5)
        t.air(12, G + 1, 18, 12, G + 3, 19)
        for y in range(G + 4, G + 40, 5):
            t.disk(12, y, 12, 5.2, S.floor)
            for (x, z) in t.ring_cells(12, 12, 4.3):
                if (x + z + y) % 3 == 0:
                    t.put(x, y + 1, z, 'bookshelf')
                    t.put(x, y + 2, z, 'bookshelf')
            t.put(12, y + 1, 12, n('runeforge') if y % 2 else st('lectern', facing='south'))
            t.put(11, y, 11, st('ladder', facing='south')) if False else None
        for y in range(G + 1, G + 40):
            t.put(8, y, 12, st('ladder', facing='east'))
            for yy in (y,):
                if (yy - G - 4) % 5 == 0:
                    t.put(8, yy, 12, st('ladder', facing='east'))
        t.npc(12, G + 5, 12, S.faction, 'scholar', 4)
        t.loot(14, G + 5, 12, 'library_' + S.id)
        t.loot(14, G + 20, 12, 'library_' + S.id)
        garden(t, S, ne[0], ne[1], ne[2], ne[3], True)
        terraces(t, S, sw, r, ['alchemist'], 2, (2, 3))
        undercroft(t, S, se[0], se[1], se[2], se[3], 8, list(S.mobs)[:2], 'crypt_' + S.id, ((se[0] + se[2]) // 2, se[1] - 2, 0, 1))
    street_lamps(t, S, 8)
    guard_posts(t, S, [(C, C + 4), (C - 8, C)])


def sh_bastion(t, S, walls, r, variant):
    """Corner bastion: a great round tower with a spawner dungeon, a barracks block and a yard."""
    G = t.G
    qs = lots(walls)
    big = qs[2] if ('w' in walls) else qs[3]
    inner = qs[1] if ('w' in walls) else qs[0]
    for q in qs:
        if q is inner:
            v = lot(t, q[0] + 1, q[1], q[2] - 1, q[3], toward_cross(q[4]))
            barracks(v, S, v.w, v.d, 2, 2) if variant == 'barracks' else hall(v, S, v.w, v.d, 10, 'chapel' if S.clan != 2 else 'moot', 3)
        elif q is big:
            cx, cz = (q[0] + q[2]) // 2, (q[1] + q[3]) // 2
            gate_tower(t, S, cx, cz, G, 30, 6.4)
            t.air(cx, G + 1, cz - 7, cx, G + 3, cz - 6)
            for y in range(G + 5, G + 30, 6):
                t.disk(cx, y, cz, 5.2, S.floor)
                t.put(cx + 2, y + 1, cz, st('barrel', facing='up'))
                t.put(cx - 2, y + 1, cz, prop('weapon_rack', 'east'))
            for y in range(G + 1, G + 30):
                t.put(cx + 4, y, cz, st('ladder', facing='west'))
            t.loot(cx - 3, G + 1, cz, 'armoury_' + S.id, 'east')
            undercroft(t, S, q[0], q[1], q[2], q[3], 9, [S.mobs[-1]], 'crypt_' + S.id) if False else None
            guardroom(t, S, cx - 5, cz - 5, cx + 5, cz + 5, G - 7, S.mobs[0], 'crypt_' + S.id)
            t.put(cx, G, cz + 3, 'air')
            for y in range(G - 7, G + 1):
                t.put(cx, y, cz + 3, st('ladder', facing='north'))
            t.put(cx, G - 7, cz + 4, S.stone)
        else:
            if variant == 'yard':
                training_yard(t, S, q[0], q[1], q[2], q[3], r)
            else:
                terraces(t, S, q, r, [r.choice(ROLES)] if r.random() < .3 else [], 2, (2, 3))
    street_lamps(t, S, 10)


def stronghold_spec(style, title, biomes, boss, mobs, annex, wall='great', closeups=()):
    S = Style.__new__(Style)
    S.__dict__.update(style.__dict__)
    S.boss, S.mobs = boss, mobs
    pieces = [('core_keep', sh_core, 'a', 'core'), ('gate_yard', sh_gate, 'a', 'market'),
              ('annex_a', annex, 'a', 'annex'), ('annex_b', annex, 'b', 'annex'),
              ('wing_hall', sh_wing, 'hall', 'district'), ('wing_chapel', sh_wing, 'chapel', 'district'),
              ('wing_barracks', sh_wing, 'barracks', 'district'), ('wing_library', sh_wing, 'library', 'district'),
              ('bastion_barracks', sh_bastion, 'barracks', 'ward'), ('bastion_yard', sh_bastion, 'yard', 'ward')]
    return dict(style=S, dim='overworld', G=14, H=64, wall=wall, outer=False, title=title, biomes=biomes,
                core_exits={'n': 'annex', 'e': 'district', 's': 'market', 'w': 'district'}, pieces=pieces, wall_h=16,
                gore={'*': dict(inner_blood=3, chained=3, splatter=3, bones=2, hooks=1)}, closeups=list(closeups), stronghold=True)


VESPER_CASTLE = Style('vesper_castle', 'vesper', 1, 'vesper', 'vesper',
                      **{k: v for k, v in VESPER.__dict__.items() if k not in ('id', 'faction', 'clan', 'deco', 'line', 'gehena', 'pane', 'glass',
                                                                                 'lantern_id', 'banner_id', 'wall_s', 'trim_s')})
VESPER_CASTLE.wall = [('deepslate_bricks', 40), (n('gloom_bricks'), 30), ('cracked_deepslate_bricks', 8), (n('vesper_bricks'), 6)]
VESPER_CASTLE.walls_alt = [VESPER_CASTLE.wall, [(n('gloom_bricks'), 50), ('deepslate_bricks', 10)], [('bricks', 40), (n('vesper_bricks'), 20)]]
VESPER_CASTLE.wall_s, VESPER_CASTLE.trim_s = 'deepslate_brick', 'polished_blackstone_brick'
FROST_HOLD = Style('frostfang_hold', 'frostfang', 2, 'frost', 'frost',
                   **{k: v for k, v in FROST.__dict__.items() if k not in ('id', 'faction', 'clan', 'deco', 'line', 'gehena', 'pane', 'glass',
                                                                            'lantern_id', 'banner_id', 'wall_s', 'trim_s')})
FROST_HOLD.wall = [('stone_bricks', 30), ('mossy_stone_bricks', 12), ('cobblestone', 16), (n('frost_tiles'), 10), ('andesite', 6)]
FROST_HOLD.wall_s, FROST_HOLD.trim_s, FROST_HOLD.trim, FROST_HOLD.quoin = 'stone_brick', 'spruce', 'stripped_spruce_log', n('frost_bricks')
FROST_HOLD.stone = 'cobblestone'
DAWN_CITADEL = Style('dawn_citadel', 'dawn', 3, 'dawn', 'dawn',
                     **{k: v for k, v in DAWN.__dict__.items() if k not in ('id', 'faction', 'clan', 'deco', 'line', 'gehena', 'pane', 'glass',
                                                                             'lantern_id', 'banner_id', 'wall_s', 'trim_s')})
DAWN_CITADEL.wall = [('stone_bricks', 30), (n('dawn_bricks'), 12), ('polished_andesite', 6), ('cracked_stone_bricks', 6), ('calcite', 4)]
DAWN_CITADEL.wall_s, DAWN_CITADEL.trim_s = 'stone_brick', n('sun_tile')
HUNTERS = Style('hunters_keep', 'dawn', 3, 'dawn', 'nightblade',
                **{k: v for k, v in DAWN.__dict__.items() if k not in ('id', 'faction', 'clan', 'deco', 'line', 'gehena', 'pane', 'glass',
                                                                        'lantern_id', 'banner_id', 'wall_s', 'trim_s')})
HUNTERS.wall = [('deepslate_bricks', 30), (n('nightblade_bricks'), 14), (n('gunwarden_bricks'), 14), ('cracked_deepslate_bricks', 6), ('tuff_bricks', 8)]
HUNTERS.walls_alt = [HUNTERS.wall, [(n('gunwarden_bricks'), 40), ('tuff_bricks', 10)], [('tuff_bricks', 40), ('polished_tuff', 10)]]
HUNTERS.wall_s, HUNTERS.trim_s, HUNTERS.trim, HUNTERS.quoin = 'deepslate_brick', 'polished_blackstone_brick', 'polished_blackstone_bricks', n('nightblade_bricks')
HUNTERS.roof, HUNTERS.roof_core = 'deepslate_tile', 'deepslate_tiles'
HUNTERS.brazier = n('hunter_brazier')

SPECS['vesper_castle'] = stronghold_spec(
    VESPER_CASTLE, 'House Vesper castle', ['noctis:bosque_rubro', 'noctis:ashen_moor', 'minecraft:dark_forest'], 1,
    ['feral_vampire', 'vampire_bat', 'grave_knight'], vt_manor, closeups=[('core_keep', 0, None), ('core_keep', 0, 12), ('wing_library', 0, None)])
SPECS['frostfang_hold'] = stronghold_spec(
    FROST_HOLD, 'Frostfang mountain hold', ['noctis:vale_lunar', 'minecraft:grove', 'minecraft:snowy_slopes', 'minecraft:snowy_taiga'], 2,
    ['wild_werewolf', 'wendigo', 'wild_werewolf'], ft_moot, wall='curtain', closeups=[('core_keep', 0, None), ('core_keep', 0, 12), ('wing_hall', 0, None)])
SPECS['dawn_citadel'] = stronghold_spec(
    DAWN_CITADEL, 'Dawn Order citadel', ['noctis:gilded_hollow', 'minecraft:plains', 'minecraft:meadow', 'minecraft:windswept_hills'], 3,
    ['zealot_hunter', 'grave_knight', 'crypt_archer'], dt_keep, closeups=[('core_keep', 0, None), ('core_keep', 0, 12), ('wing_chapel', 0, None)])
SPECS['hunters_keep'] = stronghold_spec(
    HUNTERS, "Hunters' keep (Nightblades and Gunwardens)", ['minecraft:forest', 'minecraft:windswept_forest', 'minecraft:savanna_plateau',
                                                              'minecraft:wooded_badlands', 'minecraft:birch_forest'], 6,
    ['zealot_hunter', 'crypt_archer', 'ghoul'], dt_keep, wall='curtain', closeups=[('core_keep', 0, None), ('core_keep', 0, 12), ('wing_barracks', 0, None)])



# ================================================================ BJORNHEIM: the Norse steading (werewolf line 12)
# Fjord longhouses, turf and shingle roofs, a stave church with dragon gables, runestones, a palisade with a
# carved gate, a smithy, a mead hall, a watchtower and a landing with a drakkar. Built from the bjorn_* kit
# (tools/rooftop.py, tools/decor.py) where it exists and from vanilla wood and stone otherwise.
def bj_has(*names):
    """True when every bjorn_<name> block has a blockstate (the decor generators have run)."""
    return all(SK.A.blockstate('noctis:bjorn_' + x) for x in names)


def bj_b(name, fallback):
    """The kit block bjorn_<name> when it exists, else a vanilla stand-in."""
    return n('bjorn_' + name) if bj_has(name) else fallback


BJ_ROOF = ('shingle', 'shingle_stairs', 'eave_stairs', 'ridge_cap', 'ridge_half', 'ridge_end', 'eave_bracket')


class BjStyle(Style):
    """Furniture and lights come from the bjorn kit when it exists and from the Frostfang kit before that."""

    def f(s, piece, facing='north'):
        for kit in (s.deco, 'frost', 'vesper'):
            if SK.A.blockstate(f'noctis:{kit}_{piece}'):
                return prop(f'{kit}_{piece}', facing)
        return prop('frost_' + piece, facing)

    def lan(s, facing='north'):
        return prop('bjorn_lantern' if bj_has('lantern') else 'frost_lantern', facing)

    def ban(s, facing):
        return prop('bjorn_banner' if bj_has('banner') else 'frost_banner', facing)


BJORN = BjStyle(
    'bjornheim', 'bjorn', 2, 'bjorn', 'bjorn',
    wall=[('spruce_planks', 34), ('dark_oak_planks', 24), ('stripped_spruce_log|axis=y', 4)],
    walls_alt=[[('spruce_planks', 40), ('dark_oak_planks', 20)], [('dark_oak_planks', 50), ('spruce_planks', 8)],
               [('spruce_planks', 30), ('stripped_dark_oak_log|axis=y', 8)]],
    wall_s='spruce', trim='stripped_dark_oak_log', trim_s='dark_oak', quoin='dark_oak_log',
    roofs=[('dark_oak', 'dark_oak_planks'), ('spruce', 'spruce_planks')], roof='dark_oak', roof_core='dark_oak_planks', ridge='dark_oak_fence',
    timber='dark_oak_log', planks='dark_oak_planks', wood='dark_oak', floor='spruce_planks', door='dark_oak', fence='dark_oak_fence',
    rail='dark_oak_fence', stone='cobblestone', stone_s='cobblestone', light='lantern|hanging=false',
    road=[('dirt_path', 5), ('coarse_dirt', 3), ('gravel', 2), ('packed_mud', 2), ('cobblestone', 1)],
    kerb='mossy_cobblestone', ground=[('grass_block', 6), ('podzol', 3), ('coarse_dirt', 1)], sub='dirt', deep='stone',
    plants=['short_grass', 'fern', 'cornflower', 'sweet_berry_bush|age=2', 'large_fern|upper', 'short_grass', 'blue_orchid', 'dandelion'],
    tree=('spruce_log', 'spruce'), tree2=('birch_log', 'birch'), hedge='spruce', carpet='blue', carpet2='brown', bed='blue',
    metal='iron_bars', chandelier=prop('antler_chandelier'), candelabra=prop('frost_votives', 'south'), lamp_post='dark_oak_fence',
    bench=prop('log_bench', 'north'), clan_tag='fang', brazier='campfire', table='spruce_slab|type=top', chair='frost_armchair',
    pane=bj_b('stained_glass_pane', 'glass_pane'), glass=bj_b('stained_glass', 'glass'))
BJORN.footing = [('cobblestone', 5), ('mossy_cobblestone', 3), ('andesite', 2), ('stone_bricks', 1)]
BJORN.shingle = bj_has(*BJ_ROOF)
BJORN.crest = bj_b('crest', 'lapis_block')          # the round woad-blue shield cube
BJORN.inlay = bj_b('inlay', 'blue_terracotta')      # carved rune cube
BJORN.bricks = bj_b('bricks', 'stone_bricks')
BJORN.brazier = bj_b('brazier', 'campfire')
BJORN.fire = 'campfire|lit=true,signal_fire=false'
BJORN.wood_pole = 'dark_oak_log'


# ---------------------------------------------------------------- roofs and gables
def turf_roof(v, S, x1, z1, x2, z2, y0, axis, oh=1, end=None):
    """Sod roof at the shallow pitch of real turf houses (one block up per two across): dark eave beams, full grass and moss
    blocks alternating with spruce slabs on the half steps, ferns and flowers on top, timber verges. Returns the ridge height."""
    r = v.r
    if axis == 'x':
        a1, a2, b1, b2, lo, hi = z1 - oh, z2 + oh, x1 - oh, x2 + oh, 'south', 'north'
    else:
        a1, a2, b1, b2, lo, hi = x1 - oh, x2 + oh, z1 - oh, z2 + oh, 'east', 'west'

    def at(a, b, y, k, soft=False):
        X, Z = (b, a) if axis == 'x' else (a, b)
        (v.soft if soft else v.put)(X, y, Z, k)

    top_y = 0
    for a in range(a1, a2 + 1):
        d = min(a - a1, a2 - a)
        face = lo if a - a1 < a2 - a else hi if a - a1 > a2 - a else None
        lvl = y0 + d // 2
        half = d % 2 == 1                               # odd steps are slabs at the next level
        top_y = max(top_y, lvl + (1 if half else 0))
        for b in range(b1, b2 + 1):
            edge = b in (b1, b2)
            if d == 0:
                at(a, b, lvl, stairs('dark_oak', face or lo))
                continue
            if edge:                                    # timber verge board
                at(a, b, lvl + (1 if half else 0), 'spruce_slab|type=bottom' if half else 'dark_oak_planks')
                if half:
                    at(a, b, lvl, 'dark_oak_planks')
                continue
            if half:
                at(a, b, lvl + 1, 'spruce_slab|type=bottom')
                at(a, b, lvl, 'spruce_planks')
            else:
                at(a, b, lvl, 'moss_block' if r.random() < .3 else 'grass_block')
                at(a, b, lvl - 1, 'spruce_planks') if d > 1 else None
                if r.random() < .24:
                    at(a, b, lvl + 1, r.choice(['short_grass', 'fern', 'short_grass', 'cornflower', 'dandelion', 'poppy']), True)
    if end:
        for a in range(a1 + oh, a2 - oh + 1):
            d = min(a - a1, a2 - a)
            top = y0 + d // 2 + (1 if d % 2 else 0)
            for b in ((x1, x2) if axis == 'x' else (z1, z2)):
                for y in range(y0, top):
                    at(a, b, y, end)
    return top_y


def bj_roof(v, S, x1, z1, x2, z2, y0, axis, kind='shingle', p=1, oh=1, end=None, endwin=None, vane=False):
    """A gable roof for the style: the bjorn shingle family (curved eaves, brackets, up-swept ridge ends), dark oak stairs, or turf."""
    if kind == 'turf':
        return turf_roof(v, S, x1, z1, x2, z2, y0, axis, oh, end)
    if S.shingle:
        return v.gable(x1, z1, x2, z2, y0, axis, 'dark_oak', 'dark_oak_planks', p, oh, end, endwin, line='bjorn', vane=vane)
    return v.gable(x1, z1, x2, z2, y0, axis, 'dark_oak', 'dark_oak_planks', p, oh, end, endwin, 'dark_oak_slab')


def dragon_head(v, S, x, y, z, out):
    """A carved dragon head looking `out`: a neck block, an up-swept snout (stairs), a lower jaw slab and a bronze eye."""
    dx, dz = DIRS[out]
    v.put(x, y, z, 'dark_oak_planks')
    v.put(x + dx, y, z + dz, stairs('dark_oak', OPP[out], 'top'))           # brow
    v.put(x + 2 * dx, y, z + 2 * dz, stairs('dark_oak', out, 'bottom'))     # snout tip curling up
    v.put(x + dx, y - 1, z + dz, 'dark_oak_slab|type=top')                    # jaw
    v.put(x, y + 1, z, stairs('dark_oak', OPP[out], 'bottom'))               # crest at the back of the head


def gable_horns(v, S, cx, top, zp, arm=2, head=False):
    """Crossed barge boards on the gable plane zp whose tips rise past the ridge (at height `top`) in a V; head=True adds a king
    post between them with a carved dragon head looking outward."""
    out = 'south' if zp > 0 else 'north'
    for sgn, f in ((1, 'west'), (-1, 'east')):
        for k in range(1, arm + 1):
            v.put(cx + sgn * k, top + k, zp, stairs('dark_oak', f))
            v.put(cx + sgn * k, top + k - 1, zp, stairs('dark_oak', OPP[f], 'top')) if k > 1 else None
    v.put(cx, top, zp, 'dark_oak_log|axis=y')
    v.put(cx, top + 1, zp, 'dark_oak_log|axis=y')
    if head:
        for y in range(top + 2, top + arm + 1):
            v.put(cx, y, zp, 'dark_oak_log|axis=y')
        dragon_head(v, S, cx, top + arm + 1, zp, out)
    else:
        v.put(cx, top + 2, zp, 'dark_oak_slab|type=bottom')


def bj_rune_stone(v, S, x, z, h=4, face='south'):
    """A standing rune stone: tapered column of andesite, carved bands, a mossy foot and a slab cap, a bronze lantern at the foot."""
    G = v.G
    v.put(x, G + 1, z, 'mossy_cobblestone')
    for y in range(G + 2, G + h + 1):
        k = 'polished_andesite' if y % 2 else 'andesite'
        if y == G + 3 or y == G + h - 1:
            k = S.inlay
        v.put(x, y, z, k)
    v.put(x, G + h + 1, z, slab('stone_brick'))
    dx, dz = DIRS[face]
    v.soft(x + dx, G + 1, z + dz, 'moss_carpet')
    v.soft(x - dx, G + 1, z - dz, r_pick(v.r, ['fern', 'short_grass', 'cornflower']))


def r_pick(r, items):
    return r.choice(items)


# ---------------------------------------------------------------- longhouses and halls
def bj_window(v, S, x, z, y, h, side):
    """A shuttered wind-eye: glass pane (woad blue where the kit exists) in the wall plane and a plank sill outside."""
    for yy in range(y, y + h):
        v.put(x, yy, z, S.pane)
    ox, oz = DIRS[side]
    v.soft(x + ox, y - 1, z + oz, 'dark_oak_slab|type=top')


def bj_longhouse(v, S, w, d, role=None, rank=2, hall=False, roof='shingle', wh=3, beds=True, table='house', name=None):
    """Norse longhouse, long axis z, door in the south gable: stone footing, stave walls with log posts, a frieze of carved
    blocks, a steep roof (shingles or turf) with crossed dragon-head barge boards, a long central hearth with a smoke
    louvre, benches and sleeping platforms. hall=True raises the walls and adds the high seat and long tables."""
    r = v.r
    G = v.G
    cx = w // 2
    wm = mixer(S.wall)
    foot = mixer(S.footing)
    lg_ = S.timber.split('|')[0]
    if hall:
        wh = max(wh, 4)
    v.fill(0, G, 0, w - 1, G, d - 1, S.stone)
    v.fill(1, G, 1, w - 2, G, d - 2, S.floor)
    v.air(1, G + 1, 1, w - 2, G + wh + w, d - 2)
    for z in range(d):
        for x in range(w):
            if 0 < x < w - 1 and 0 < z < d - 1:
                continue
            corner = x in (0, w - 1) and z in (0, d - 1)
            along = z if x in (0, w - 1) else x
            post = corner or (z in (0, d - 1) and (x - cx) % 3 == 0 and abs(x - cx) > 0) or (x in (0, w - 1) and z % 4 == 0)
            v.put(x, G + 1, z, foot)
            for y in range(G + 2, G + wh):
                v.put(x, y, z, lg(lg_, 'y') if post else wm)
            # frieze row under the eaves: carved blocks between stripped log plates
            ax = 'x' if z in (0, d - 1) else 'z'
            v.put(x, G + wh, z, S.inlay if (along % 2 == 1 and not corner) else lg('stripped_dark_oak_log', ax))
    # wind-eyes on the long walls, a slit lantern window in each gable
    for z in range(2, d - 2, 4):
        for x, side in ((0, 'west'), (w - 1, 'east')):
            bj_window(v, S, x, z, G + 2, wh - 2, side)
    y0 = G + wh + 1
    end = S.planks
    top = bj_roof(v, S, 0, 0, w - 1, d - 1, y0, 'z', roof, 1, 1, end, S.pane if roof == 'shingle' else None, vane=hall)
    for zp in (-1, d):
        gable_horns(v, S, cx, top, zp, arm=3 if hall else 2, head=hall)
    # smoke louvre over the hearth
    zc = d // 2
    for z in range(zc - 1, zc + 2):
        v.put(cx, top, z, 'air')
        v.put(cx, top + 1, z, 'air')
    for z in (zc - 2, zc + 2):
        v.put(cx, top, z, lg(lg_, 'y'))
        v.put(cx, top + 1, z, lg(lg_, 'y'))
    for z in range(zc - 2, zc + 3):
        v.put(cx, top + 2, z, 'dark_oak_slab|type=bottom')
    # door, carved posts, lanterns, banner
    v.air(cx, G + 1, d - 1, cx, G + 3, d - 1)
    v.door2(cx, G + 1, d - 1, S.door, 'south', 'left')
    for x in (cx - 2, cx + 2):
        v.fill(x, G + 1, d, x, G + wh + 1, d, lg(lg_, 'y'))
        v.put(x, G + wh + 2, d, S.f('pinnacle') if bj_has('pinnacle') else S.fence)
    for x in range(cx - 2, cx + 3):
        v.put(x, G + wh + 1, d, lg('stripped_dark_oak_log', 'x'))
    v.put(cx - 1, G + wh, d, S.lan('south'))
    v.put(cx + 1, G + wh, d, S.lan('south'))
    v.put(cx, G + wh, d, S.ban('south'))
    v.put(cx, G, d, stairs('cobblestone', 'north'))
    # stoop and the cobbled footing course in front
    for x in range(cx - 1, cx + 2):
        v.soft(x, G, d, stairs('cobblestone', 'north')) if x != cx else None
    # ---------------- interior
    for z in range(3, d - 3):
        for x in (cx - 1, cx, cx + 1):
            v.put(x, G, z, S.stone)
        v.put(cx, G + 1, z, S.fire if z % 3 == 0 else slab('stone_brick', 'bottom'))
        v.put(cx - 1, G + 1, z, 'air')
        v.put(cx + 1, G + 1, z, 'air')
    v.put(cx + 1, G + 1, zc + 1, S.f('stew_cauldron', 'west'))
    for z in range(5, d - 4, 6):
        v.chandelier(cx, G + wh + (w // 2) - 1, z, S.chandelier, max(1, (w // 2) - 3 + (wh - 3)))
    bx = (1, w - 2)
    if hall:
        # raised dais and high seat at the north end, long tables with benches either side of the fire
        v.fill(1, G + 1, 1, w - 2, G + 1, 3, 'spruce_planks')
        v.put(cx, G + 2, 2, S.f('armchair', 'south'))
        v.put(cx - 1, G + 2, 2, S.f('trunk', 'south'))
        v.put(cx + 1, G + 2, 2, S.f('votives', 'south'))
        v.put(cx, G + 4, 1, S.ban('south'))
        v.put(cx - 2, G + 2, 2, st('barrel', facing='up'))
        v.put(cx + 2, G + 2, 2, st('barrel', facing='up'))
        for x in (cx - 3, cx + 3):
            for z in range(6, d - 4):
                v.put(x, G + 1, z, 'spruce_slab|type=top')
            for z in range(7, d - 4, 2):
                v.put(x - 1 if x < cx else x + 1, G + 1, z, prop('log_bench', 'east' if x < cx else 'west'))
                v.put(x, G + 2, z, r.choice([candle('', 3, True), 'decorated_pot|facing=south', 'air', 'air']))
        for z in range(4, d - 3, 4):
            for x, f in ((1, 'east'), (w - 2, 'west')):
                v.put(x, G + 3, z, prop('weapon_rack', f))
        v.npc(cx, G + 2, 4, S.faction, 'noble', rank)
        v.loot(w - 2, G + 2, 1, 'treasury_' + S.id, 'south')
        v.loot(1, G + 2, 1, 'treasury_' + S.id, 'south')
    else:
        # benches and sleeping platforms along both walls
        for z in range(4, d - 4, 2):
            v.put(1, G + 1, z, prop('log_bench', 'east'))
            v.put(w - 2, G + 1, z, prop('log_bench', 'west'))
        for z in range(4, d - 4, 4):
            v.put(2, G + 1, z, prop('fur_rug', 'north')) if w > 8 else None
            v.put(w - 3, G + 1, z, prop('fur_rug', 'north')) if w > 8 else None
        if beds:
            for x in range(1, w - 2, 3):
                bed(v, x, G + 1, 1, 'south', S.bed)
            v.put(w - 2, G + 1, 1, S.f('trunk', 'south'))
            v.put(w - 2, G + 1, 2, st('barrel', facing='up'))
            v.loot(1, G + 1, d - 4, table + '_' + S.id, 'east')
        for z in range(5, d - 4, 5):
            v.put(1, G + 3, z, prop('weapon_rack', 'east'))
    if role:
        shop_interior(View(v, 1, 0, w - 2, 6), S, role, rank, 0, 0, w - 3, 5, G + 1, 5)
    return top


# ---------------------------------------------------------------- the stave church
def bj_stave(v, S, rank=4):
    """A stave church (15 x 23 footprint, front on local south): footing of stone, vertical-plank nave with a gallery on
    three sides, a chancel in the north, three roof tiers (gallery lean-to, nave, chancel), a belfry tower with a pyramid
    spire, and a dragon head on every ridge. Inside: stave columns, pews, the skald's lectern, rune-carved chancel wall."""
    r = v.r
    G = v.G
    wm = mixer(S.wall)
    foot = mixer(S.footing)
    LOG = 'dark_oak_log'
    SP = 'stripped_dark_oak_log'
    # ---- footing
    v.fill(0, G, 0, 14, G, 22, S.stone)
    v.fill(4, G, 0, 10, G, 7, S.stone)
    v.fill(2, G, 6, 12, G, 21, S.floor)
    v.fill(5, G, 1, 9, G, 5, 'dark_oak_planks')
    v.air(0, G + 1, 0, 14, G + 30, 22)
    # ---- gallery ring (west x 0..1, east x 13..14, south z 20..21): outer wall posts with lattice, lean-to roof
    for z in range(6, 22):
        for x in (0, 14):
            v.put(x, G + 1, z, foot)
            post = z % 3 == 0 or z in (6, 21)
            for y in range(G + 2, G + 4):
                v.put(x, y, z, lg(LOG, 'y') if post else (S.pane if (y == G + 2 and not post) else wm))
    for x in range(0, 15):
        v.put(x, G + 1, 21, foot)
        post = x % 3 == 0 or x in (0, 14)
        for y in range(G + 2, G + 4):
            v.put(x, y, 21, lg(LOG, 'y') if post else ('dark_oak_fence' if y == G + 3 else wm))
    for x in (0, 14):
        for z in range(6, 22):
            v.put(x, G + 4, z, lg(SP, 'z'))
    for x in range(0, 15):
        v.put(x, G + 4, 21, lg(SP, 'x'))
    for z in range(6, 22):
        v.put(0, G + 4, z, lg(SP, 'z'))
    # lean-to roofs of the gallery: stairs climbing to the nave wall at G + 5
    for z in range(5, 22):
        v.put(0, G + 5, z, stairs('dark_oak', 'east')) if z > 5 else None
        v.put(1, G + 6, z, stairs('dark_oak', 'east')) if z > 5 else None
        v.put(14, G + 5, z, stairs('dark_oak', 'west')) if z > 5 else None
        v.put(13, G + 6, z, stairs('dark_oak', 'west')) if z > 5 else None
    for x in range(0, 15):
        v.put(x, G + 5, 21, stairs('dark_oak', 'south'))
        v.put(x, G + 6, 20, stairs('dark_oak', 'south')) if 1 < x < 13 else None
    for x, f in ((0, 'east'), (14, 'west')):
        v.put(x, G + 5, 21, stairs('dark_oak', 'south'))
    # gallery floor and benches under it
    v.fill(1, G, 6, 1, G, 21, 'spruce_planks')
    v.fill(13, G, 6, 13, G, 21, 'spruce_planks')
    v.fill(1, G, 20, 13, G, 20, 'spruce_planks')
    for z in range(8, 20, 3):
        v.put(1, G + 1, z, prop('log_bench', 'east'))
        v.put(13, G + 1, z, prop('log_bench', 'west'))
    # ---- nave: x 2..12, z 6..19, walls G+1..G+6, wall plate G+7
    for z in range(6, 20):
        for x in range(2, 13):
            if 2 < x < 12 and 6 < z < 19:
                continue
            post = (z % 3 == 0 and x in (2, 12)) or (x % 3 == 2 and z in (6, 19)) or (x in (2, 12) and z in (6, 19))
            v.put(x, G + 1, z, foot)
            for y in range(G + 2, G + 7):
                if post:
                    v.put(x, y, z, lg(LOG, 'y'))
                elif y in (G + 4, G + 5) and x in (2, 12) and z % 3 == 1 and 7 <= z <= 18:
                    v.put(x, y, z, S.pane)          # tall windows in the nave walls above the gallery roof
                else:
                    v.put(x, y, z, wm)
            v.put(x, G + 7, z, S.inlay if (x + z) % 2 else lg(SP, 'z' if x in (2, 12) else 'x'))
    y0 = G + 8
    top_n = bj_roof(v, S, 2, 6, 12, 19, y0, 'z', 'shingle', 1, 1, S.planks, S.pane)
    # ---- chancel: x 4..10, z 0..6, walls G+1..G+5
    for z in range(0, 7):
        for x in range(4, 11):
            if 4 < x < 10 and 0 < z < 6:
                continue
            if z == 6 and 5 <= x <= 9:
                v.put(x, G + 1, z, 'air')
                continue
            post = x in (4, 10) and z % 3 == 0 or z in (0,) and x % 3 == 1
            v.put(x, G + 1, z, foot)
            for y in range(G + 2, G + 6):
                if y in (G + 3, G + 4) and z == 0 and x == 7:
                    v.put(x, y, z, S.pane)
                else:
                    v.put(x, y, z, lg(LOG, 'y') if post else wm)
            v.put(x, G + 6, z, S.inlay if (x + z) % 2 and z != 6 else lg(SP, 'z' if x in (4, 10) else 'x'))
    top_c = bj_roof(v, S, 4, 0, 10, 5, G + 7, 'z', 'shingle', 1, 1, S.planks, None)
    v.air(5, G + 2, 6, 9, G + 5, 6)
    # ---- belfry tower on the ridge: x 5..9, z 10..14 from G+11 to G+19, hip spire above
    tb = G + 10
    for y in range(tb, G + 20):
        for x in range(5, 10):
            for z in range(10, 15):
                if 5 < x < 9 and 10 < z < 14:
                    v.put(x, y, z, 'air')
                    continue
                post = x in (5, 9) and z in (10, 14)
                if post:
                    v.put(x, y, z, lg(LOG, 'y'))
                elif y >= G + 16 and y <= G + 17:
                    v.put(x, y, z, 'dark_oak_fence' if (x == 7 or z == 12) else wm)
                else:
                    v.put(x, y, z, wm)
    for x in range(4, 11):                                       # belfry gallery: overhanging slab ring and rail
        for z in range(9, 16):
            if x in (4, 10) or z in (9, 15):
                v.put(x, G + 19, z, 'dark_oak_slab|type=bottom')
                v.put(x, G + 20, z, 'dark_oak_fence') if (x + z) % 2 == 0 else None
    for x in range(5, 10):
        for z in range(10, 15):
            if x in (5, 9) or z in (10, 14):
                v.put(x, G + 19, z, lg(SP, 'x' if z in (10, 14) else 'z'))
    # carve the tower out of the nave ceiling so the belfry opens above the nave
    v.air(6, G + 9, 11, 8, G + 19, 13)
    v.put(7, G + 18, 12, 'iron_chain')
    v.put(7, G + 17, 12, 'iron_chain')
    v.put(7, G + 16, 12, 'bell|attachment=ceiling,facing=north')
    # pyramid spire: p = 2, then a finial
    apex = v.hip(5, 10, 9, 14, G + 21, 'dark_oak', 'dark_oak_planks', 2, 1, None, True, 'bjorn' if S.shingle else None)
    v.put(7, apex + 1, 12, prop('bjorn_finial', 'north') if bj_has('finial') else 'lightning_rod')
    # dragon heads: the three ridge ends and four small ones on the belfry
    gable_horns(v, S, 7, top_n, 5, 3, True)
    gable_horns(v, S, 7, top_n, 20, 3, True)
    gable_horns(v, S, 7, top_c, -1, 2, True)
    # ---- the portal: two doors in line, a carved porch gable
    v.air(7, G + 1, 21, 7, G + 3, 21)
    v.door2(7, G + 1, 21, S.door, 'south')
    v.air(7, G + 1, 19, 7, G + 3, 19)
    v.door2(7, G + 1, 19, S.door, 'south')
    v.put(7, G + 4, 21, S.inlay)
    for x in (5, 9):
        v.fill(x, G + 1, 22, x, G + 4, 22, lg(LOG, 'y'))
        v.put(x, G + 5, 22, S.f('pinnacle') if bj_has('pinnacle') else S.fence)
    for x in range(5, 10):
        v.put(x, G + 4, 22, lg(SP, 'x'))
        v.put(x, G, 22, 'spruce_planks')
    v.put(6, G + 3, 22, S.lan('south'))
    v.put(8, G + 3, 22, S.lan('south'))
    for x in (6, 7, 8):
        v.put(x, G, 23, stairs('cobblestone', 'north')) if v.ok(x, G, 23) else None
    # ---- interior of the nave
    for z in range(8, 19):
        v.put(7, G + 1, z, S.f('runner', 'north'))
    for z in range(9, 19, 3):
        v.put(4, G + 1, z, S.f('pew_left', 'east'))
        v.put(10, G + 1, z, S.f('pew_right', 'west'))
        v.put(5, G + 1, z, S.f('pew_left', 'east'))
        v.put(9, G + 1, z, S.f('pew_right', 'west'))
    for z in (8, 11, 14, 17):
        for x in (3, 11):
            v.fill(x, G + 1, z, x, G + 7, z, lg(LOG, 'y'))
            v.put(x, G + 1, z, S.f('plinth')) if bj_has('plinth') else None
    for z in (9, 12, 15):
        v.put(3, G + 3, z, S.lan('east'))
        v.put(11, G + 3, z, S.lan('west'))
    v.chandelier(7, G + 11, 15, S.chandelier, 3)
    v.chandelier(7, G + 11, 9, S.chandelier, 3)
    # ---- chancel: dais, the skald's lectern, rune wall, candles
    v.fill(5, G + 1, 1, 9, G + 1, 5, 'dark_oak_planks')
    for x in range(5, 10):
        v.put(x, G + 2, 1, S.inlay if x % 2 else 'stripped_dark_oak_log|axis=x')
    v.put(7, G + 2, 3, st('lectern', facing='south'))
    v.put(6, G + 2, 3, S.f('votives', 'south'))
    v.put(8, G + 2, 3, S.f('votives', 'south'))
    v.put(7, G + 3, 1, S.crest)
    v.put(6, G + 3, 1, S.ban('south'))
    v.put(8, G + 3, 1, S.ban('south'))
    v.put(5, G + 2, 5, candle('white', 4, True))
    v.put(9, G + 2, 5, candle('white', 4, True))
    v.npc(7, G + 2, 4, S.faction, 'scholar', rank)
    v.loot(5, G + 2, 1, 'library_' + S.id, 'south')
    v.loot(9, G + 2, 1, 'library_' + S.id, 'south')
    v.chandelier(7, G + 7, 4, S.lan(), 2)
    return top_n


# ---------------------------------------------------------------- workshops, stores, towers, landing
def bj_smithy(v, S, w=11, d=13, rank=2, role='smith'):
    """A smithy: three timber walls, an open front under a deep porch roof, a corbelled stone forge with a chimney through the
    roof, an anvil, quench trough, grindstone, racks of axes and a pile of charcoal. The axewright stands at the anvil."""
    r = v.r
    G = v.G
    LOG = 'dark_oak_log'
    foot = mixer(S.footing)
    wm = mixer(S.wall)
    v.fill(0, G, 0, w - 1, G, d - 1, S.stone)
    v.fill(1, G, 1, w - 2, G, d - 2, 'cobblestone')
    v.air(1, G + 1, 1, w - 2, G + 12, d - 2)
    for z in range(d):
        for x in range(w):
            if 0 < x < w - 1 and 0 < z < d - 1:
                continue
            if z == d - 1 and 1 < x < w - 2:
                continue
            v.put(x, G + 1, z, foot)
            post = (x in (0, w - 1) and z % 4 == 0) or (x in (0, w - 1) and z in (d - 1,)) or (z == 0 and x % 4 == 0)
            for y in range(G + 2, G + 4):
                v.put(x, y, z, lg(LOG, 'y') if post else wm)
            v.put(x, G + 4, z, lg('stripped_dark_oak_log', 'x' if z in (0, d - 1) else 'z'))
    for x in (1, w - 2):                                   # front posts and the beam they carry
        v.fill(x, G + 1, d - 1, x, G + 3, d - 1, lg(LOG, 'y'))
    for x in range(1, w - 1):
        v.put(x, G + 4, d - 1, lg('stripped_dark_oak_log', 'x'))
    y0 = G + 5
    top = bj_roof(v, S, 0, 0, w - 1, d - 1, y0, 'z', 'shingle', 1, 1, S.planks, None)
    for zp in (-1, d):
        gable_horns(v, S, w // 2, top, zp, 1)
    # forge in the back-left corner: stone block with a tall chimney, fire box facing the room
    v.fill(1, G + 1, 1, 4, G + 3, 3, 'stone_bricks')
    v.fill(2, G + 1, 2, 3, G + 2, 3, 'air')
    v.put(2, G + 1, 3, st('blast_furnace', facing='south', lit=True))
    v.put(3, G + 1, 3, 'lava_cauldron')
    v.put(2, G + 2, 3, 'iron_bars')
    v.fill(2, G + 4, 1, 3, top + 3, 2, 'cobblestone')
    v.put(2, top + 4, 1, slab('cobblestone'))
    v.put(3, top + 4, 1, slab('cobblestone'))
    v.put(2, top + 4, 2, 'campfire|lit=false,signal_fire=false')
    v.put(5, G + 1, 4, st('anvil', facing='east'))
    v.put(4, G + 1, 6, 'smithing_table')
    v.put(w - 2, G + 1, 2, 'water_cauldron|level=3')
    v.put(w - 2, G + 1, 4, st('grindstone', face='floor', facing='west'))
    v.put(w - 2, G + 1, 6, st('barrel', facing='up'))
    for z in range(2, d - 3, 3):
        v.put(w - 2, G + 3, z, prop('weapon_rack', 'west'))
    v.put(1, G + 3, 6, prop('weapon_rack', 'east'))
    v.put(1, G + 3, 9, prop('weapon_rack', 'east'))
    v.loot(w - 2, G + 1, 8, 'armoury_' + S.id, 'west')
    v.chandelier(w // 2, G + 5, d // 2, S.lan(), 0)
    v.npc(w // 2, G + 1, 7, S.faction, role, rank)
    # outside: charcoal pile, wood stack, whetstone, a lantern on the beam
    v.put(w // 2 - 1, G + 4, d, S.lan('south'))
    v.put(w // 2 + 1, G + 4, d, S.lan('south'))
    for k in range(3):
        v.put(w - 1 - k, G + 1, d + 1, 'coal_block')
    v.put(w - 1, G + 2, d + 1, 'coal_block')
    for k in range(3):
        v.fill(0, G + 1, d + 1 + k, 1, G + 1, d + 1 + k, lg('spruce_log', 'x'))
    v.put(0, G + 2, d + 1, lg('spruce_log', 'x'))
    v.put(1, G + 2, d + 1, lg('spruce_log', 'x'))
    return top


def bj_storehouse(v, S, w=5, d=7):
    """A stabbur: a granary on stone staddles with a plank floor, shuttered walls, a ladder and a turf roof."""
    G = v.G
    wm = mixer(S.wall)
    v.fill(0, G, 0, w - 1, G, d - 1, 'cobblestone')
    for x in (0, w - 1):
        for z in (0, d - 1, d // 2):
            v.fill(x, G + 1, z, x, G + 2, z, 'cobblestone_wall')
    v.fill(0, G + 3, 0, w - 1, G + 3, d - 1, 'spruce_planks')
    for z in range(d):
        for x in range(w):
            if 0 < x < w - 1 and 0 < z < d - 1:
                continue
            post = (x in (0, w - 1)) and (z in (0, d - 1, d // 2)) or x in (0, w - 1) and z in (0, d - 1)
            for y in range(G + 4, G + 7):
                v.put(x, y, z, lg('dark_oak_log', 'y') if post else wm)
    v.air(1, G + 4, 1, w - 2, G + 6, d - 2)
    v.put(w // 2, G + 5, d - 1, 'air')
    v.door2(w // 2, G + 4, d - 1, 'spruce', 'south')
    v.put(w // 2, G + 3, d, 'air')
    for y in range(G + 1, G + 4):
        v.put(w // 2, y, d, st('ladder', facing='south'))
    v.put(0, G + 5, d // 2 - 1, S.pane)
    v.put(w - 1, G + 5, d // 2 - 1, S.pane)
    top = bj_roof(v, S, 0, 0, w - 1, d - 1, G + 7, 'z', 'turf', 1, 1, 'dark_oak_planks', None)
    v.loot(1, G + 4, 1, 'house_' + S.id, 'east')
    for z in (3, 4):
        v.put(w - 2, G + 4, z, st('barrel', facing='up'))
    return top


def bj_tower(v, S, w=7, rank=3, guards=True):
    """A timber watchtower on stone footings: a log shaft with cross braces, an overhanging fighting platform behind a stave rail
    with a brazier, a hip roof with a dragon-head finial and a ladder inside."""
    G = v.G
    LOG = 'dark_oak_log'
    cx = w // 2
    v.fill(0, G, 0, w - 1, G, w - 1, 'cobblestone')
    v.air(0, G + 1, 0, w - 1, G + 22, w - 1)
    for x in (1, w - 2):
        for z in (1, w - 2):
            v.fill(x, G + 1, z, x, G + 9, z, lg(LOG, 'y'))
    for y in (G + 3, G + 6, G + 9):
        for k in range(1, w - 1):
            for X, Z, ax in ((k, 1, 'x'), (k, w - 2, 'x'), (1, k, 'z'), (w - 2, k, 'z')):
                v.put(X, y, Z, lg('stripped_dark_oak_log', ax))
    for y in range(G + 1, G + 9):                               # planked shaft above the braced base
        if y >= G + 4:
            for k in range(2, w - 2):
                for X, Z in ((k, 1), (k, w - 2), (1, k), (w - 2, k)):
                    v.put(X, y, Z, 'spruce_planks' if y % 3 else 'dark_oak_planks')
    v.fill(2, G + 10, 2, w - 3, G + 10, w - 3, 'spruce_planks')
    v.put(cx, G + 10, cx, 'air')
    for y in range(G + 1, G + 11):                              # ladder up the inside of the south face
        v.put(cx, y, w - 3, st('ladder', facing='north'))
    v.air(cx, G + 1, w - 2, cx, G + 2, w - 2)
    v.door2(cx, G + 1, w - 2, 'dark_oak', 'south')
    # fighting platform: slab ring, stave rail, corner lanterns
    for x in range(0, w):
        for z in range(0, w):
            v.put(x, G + 10, z, 'dark_oak_planks') if (x in (0, w - 1) or z in (0, w - 1)) else None
    for x in range(0, w):
        for z in range(0, w):
            if x in (0, w - 1) or z in (0, w - 1):
                v.put(x, G + 11, z, 'dark_oak_fence')
                v.put(x, G + 12, z, lg(LOG, 'y') if (x in (0, w - 1) and z in (0, w - 1)) else 'air')
    for x, z in ((0, 0), (w - 1, 0), (0, w - 1), (w - 1, w - 1)):
        v.put(x, G + 13, z, 'lantern|hanging=false')
    for k in range(2, w - 2, 2):                                # round shields on the rail
        v.put(k, G + 11, w, S.crest)
        v.put(k, G + 11, -1, S.crest)
    v.put(cx, G + 11, 1, st('campfire', lit=True, signal_fire=False))
    # hip roof, finial
    apex = v.hip(0, 0, w - 1, w - 1, G + 14, 'dark_oak', 'dark_oak_planks', 1, 1, None, True, 'bjorn' if S.shingle else None)
    for x, z in ((0, 0), (w - 1, 0), (0, w - 1), (w - 1, w - 1)):
        v.put(x, G + 12, z, lg(LOG, 'y'))
    v.fill(0, G + 12, 0, 0, G + 13, 0, lg(LOG, 'y'))
    v.put(cx, apex + 1, cx, prop('bjorn_finial', 'north') if bj_has('finial') else 'lightning_rod')
    if guards:
        v.stand(cx, G + 11, cx + 1, ['noctis_post', 'fang'])
    return apex


def bj_pool(t, S, x1, z1, x2, z2, depth=2):
    """A sunken fjord pool with a sandy bed (cells within the rounded rectangle), a mossy rim, and reeds."""
    G = t.G
    r = t.r
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            ex = min(x - x1, x2 - x) / max(1, (x2 - x1) / 2)
            ez = min(z - z1, z2 - z) / max(1, (z2 - z1) / 2)
            if min(ex, ez) < .08 or (ex < .25 and ez < .25 and r.random() < .6):
                if t.at(x, G, z) not in (None, 'air'):
                    t.put(x, G, z, r.choice(['gravel', 'coarse_dirt', 'mossy_cobblestone', 'stone']))
                continue
            for dy in range(depth):
                t.put(x, G - dy, z, 'water')
            t.put(x, G - depth, z, r.choice(['sand', 'sand', 'gravel', 'clay']))
            for y in range(G + 1, G + 4):
                t.put(x, y, z, 'air')
            if min(ex, ez) < .22 and r.random() < .35:
                t.put(x, G, z, 'water')
                t.put(x, G + 1, z, 'air')


def bj_jetty(t, S, x, z1, z2, y, width=3):
    """A plank jetty along z on log piles; piles run down to the pool bed."""
    for z in range(z1, z2 + 1):
        for x_ in range(x, x + width):
            t.put(x_, y, z, 'spruce_planks' if (x_ + z) % 3 else 'dark_oak_planks')
        if (z - z1) % 3 == 0:
            for x_ in (x, x + width - 1):
                t.fill(x_, y - 3, z, x_, y - 1, z, 'dark_oak_log|axis=y')
                t.put(x_, y + 1, z, 'dark_oak_fence')
    t.put(x + width // 2, y + 1, z2, 'dark_oak_fence')


def bj_stall(v, S, x, z, role=None, rank=2, w=7, stripe=0):
    """A market stall: four corner poles, a woad-blue and white striped awning rising to a ridge, a counter with wares, a lantern.
    Faces local south."""
    G = v.G
    hw = w // 2
    for i in range(-hw, hw + 1):
        col = 'blue_wool' if (i + stripe) % 2 == 0 else 'white_wool'
        for j in (-2, -1, 0, 1, 2):
            y = G + 6 - abs(j)
            v.put(x + i, y, z + j, col)
        for side in (-1, 1):
            if abs(i) == hw:
                for hh in (1, 2, 3):
                    v.put(x + i, G + hh, z + 2 * side, 'dark_oak_fence' if hh < 3 else lg('dark_oak_log', 'y'))
    for i in range(-hw + 1, hw):
        v.put(x + i, G + 1, z + 1, S.f('desk', 'south') if abs(i) != 1 else S.f('wares', 'south'))
    v.put(x - hw + 1, G + 1, z - 1, S.f('trunk', 'south'))
    v.put(x + hw - 1, G + 1, z - 1, st('barrel', facing='up'))
    v.put(x + hw - 2, G + 1, z - 1, S.f('votives', 'south'))
    v.put(x - 2, G + 3, z, 'lantern|hanging=true')
    v.put(x + 2, G + 3, z, 'lantern|hanging=true')
    if role:
        v.npc(x, G + 1, z, S.faction, role, rank)


def fish_rack(v, S, x, z, length=5, axis='x'):
    """A fish-drying rack: two posts, a rail, hanging cod (kelp and string stand in) and a barrel."""
    G = v.G
    for k in range(length):
        X, Z = (x + k, z) if axis == 'x' else (x, z + k)
        if k in (0, length - 1):
            v.fill(X, G + 1, Z, X, G + 3, Z, lg('dark_oak_log', 'y'))
        else:
            v.put(X, G + 3, Z, lg('stripped_spruce_log', axis))
            v.put(X, G + 2, Z, r_pick(v.r, ['dried_kelp_block', 'hanging_roots', 'air']))
    X, Z = (x + length, z) if axis == 'x' else (x, z + length)
    v.put(X, G + 1, Z, st('barrel', facing='up'))


def woodpile(v, S, x, z, w=3, h=2, axis='x'):
    G = v.G
    for k in range(w):
        for y in range(h):
            X, Z = (x + k, z) if axis == 'x' else (x, z + k)
            v.put(X, G + 1 + y, Z, lg('spruce_log', 'z' if axis == 'x' else 'x'))
    v.put(x + w - 1 if axis == 'x' else x, G + h + 1, z if axis == 'x' else z + w - 1, 'air')


def haystack(v, S, x, z, h=3):
    G = v.G
    for dx in (0, 1):
        for dz in (0, 1):
            for y in range(h - 1 if dx or dz else h):
                v.put(x + dx, G + 1 + y, z + dz, 'hay_block|axis=y')


def bj_field(t, S, x1, z1, x2, z2, crop, fence=True):
    """A fenced plot of crops in tilled rows with a water channel."""
    G = t.G
    r = t.r
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            edge = x in (x1, x2) or z in (z1, z2)
            if edge and fence:
                t.put(x, G + 1, z, 'dark_oak_fence')
                continue
            if (x - x1) % 3 == 1:
                t.put(x, G, z, 'water')
                t.put(x, G + 1, z, 'air')
            else:
                t.put(x, G, z, 'farmland|moisture=7')
                t.put(x, G + 1, z, crop + '|age=%d' % r.choice((4, 5, 6, 7)) if crop in ('wheat', 'carrots', 'potatoes', 'beetroots') else crop)
    if fence:
        t.put((x1 + x2) // 2, G + 1, z2, st('dark_oak_fence_gate', facing='south', open=False, in_wall=False))


# ---------------------------------------------------------------- the thing-stead, the barrow, the harbour
def bj_ring(t, S, cx, cz, rad, n_, h=(4, 6), fire=True, benches=True):
    """A ring of rune stones round a bonfire: the thing-stead where the clan judges and feasts."""
    G = t.G
    r = t.r
    v = View(t, 0, 0, t.sx, t.sz)
    for i in range(n_):
        a = i * 2 * math.pi / n_ + .2
        x, z = cx + round(math.cos(a) * rad), cz + round(math.sin(a) * rad)
        f = ('west' if math.cos(a) > .5 else 'east' if math.cos(a) < -.5 else 'north' if math.sin(a) > 0 else 'south')
        bj_rune_stone(v, S, x, z, r.randint(*h), f)
    if fire:
        t.disk(cx, G, cz, 2.6, 'cobblestone')
        t.ring(cx, G + 1, cz, 2.2, slab('stone_brick'), 1)
        t.put(cx, G + 1, cz, 'campfire|lit=true,signal_fire=false')
        t.put(cx, G + 2, cz, 'air')
    if benches:
        for a in range(0, 8):
            x, z = cx + round(math.cos(a * math.pi / 4) * (rad - 3)), cz + round(math.sin(a * math.pi / 4) * (rad - 3))
            f = 'east' if x < cx - 1 else 'west' if x > cx + 1 else 'south' if z < cz else 'north'
            t.soft(x, G + 1, z, prop('log_bench', f))


def bj_stone_ship(t, S, cx, cz, length=17, beam=7, axis='z'):
    """A ship setting: an outline of standing stones in the shape of a hull, the tall stems at both ends, a mast stone amidships."""
    G = t.G
    v = View(t, 0, 0, t.sx, t.sz)
    mid = (length - 1) / 2
    hb = beam // 2
    for u in range(length):
        w = round(hb * max(0.0, 1 - (abs(u - mid) / mid) ** 2.2) ** .6)
        for j in {-w, w}:
            x, z = (cx - length // 2 + u, cz + j) if axis == 'x' else (cx + j, cz - length // 2 + u)
            end = u in (0, length - 1)
            h = 5 if end else 1 + (1 if u % 3 == 0 else 0) + (1 if abs(u - mid) > mid * .6 else 0)
            if end:
                bj_rune_stone(v, S, x, z, h, 'south')
            elif w:
                t.fill(x, G + 1, z, x, G + h, z, mixer([('andesite', 3), ('stone', 2), ('mossy_cobblestone', 1)]))
                t.put(x, G + h + 1, z, slab('stone_brick')) if h > 1 else None
    x, z = (cx, cz) if True else (cx, cz)
    bj_rune_stone(v, S, x, z, 6, 'south')


def bj_barrow(t, S, cx, cz, rad=6, h=4, mobs=('frost_wight',), table='crypt'):
    """A grass-covered burial mound with a stone door framed by two rune stones and a small chamber inside: a draugr spawner
    guarding the grave goods."""
    G = t.G
    r = t.r
    for x in range(cx - rad - 1, cx + rad + 2):
        for z in range(cz - rad - 1, cz + rad + 2):
            dd = math.hypot(x - cx, z - cz)
            if dd > rad + .4:
                continue
            top = G + int(round(h * (1 - (dd / (rad + .5)) ** 2)))
            for y in range(G, top + 1):
                t.put(x, y, z, 'dirt' if y < top else ('moss_block' if r.random() < .25 else 'grass_block'))
            if top > G and r.random() < .3:
                t.put(x, top + 1, z, r.choice(['fern', 'short_grass', 'cornflower', 'dandelion']))
    # chamber and passage (south side)
    t.fill(cx - 2, G - 2, cz - 2, cx + 2, G - 2, cz + 4, 'cobblestone')
    t.air(cx - 1, G - 1, cz - 1, cx + 1, G + 1, cz + 3)
    for y in range(G - 1, G + 2):
        for x in (cx - 2, cx + 2):
            for z in range(cz - 2, cz + 5):
                t.put(x, y, z, 'mossy_cobblestone' if r.random() < .5 else 'cobblestone')
        t.put(cx, y, cz - 2, 'mossy_cobblestone')
    t.fill(cx - 2, G + 2, cz - 2, cx + 2, G + 2, cz + 4, 'stone_bricks')
    t.air(cx, G - 1, cz + 4, cx, G + 1, cz + 6)
    for k in range(rad - 1, rad + 2):
        t.put(cx, G, cz + k, 'air')
    for mob in mobs:
        t.spawn(cx - 1, G - 1, cz + 1, mob, 2, (300, 700), 4)
    t.loot(cx + 1, G - 1, cz - 1, table + '_' + S.id, 'west')
    t.put(cx, G + 1, cz + 4, 'air')
    v = View(t, 0, 0, t.sx, t.sz)
    # door: cobble frame, rune stones either side, a lantern
    for dx in (-1, 1):
        t.fill(cx + dx, G + 1, cz + rad - 1, cx + dx, G + 2, cz + rad - 1, 'mossy_cobblestone')
    t.put(cx, G + 2, cz + rad - 1, 'stone_bricks')
    for dx in (-3, 3):
        bj_rune_stone(v, S, cx + dx, cz + rad + 1, 4, 'south')
    t.put(cx, G + 1, cz + rad + 1, 'lantern|hanging=false')


def bj_landing(t, S, x1, z1, x2, z2, ship=True, jetty=True):
    """A fjord landing: a sunken pool with a plank jetty, a moored longship and a boat shed on the shore."""
    G = t.G
    bj_pool(t, S, x1, z1, x2, z2, 2)
    if jetty:
        bj_jetty(t, S, x1 + 3, z1 + 2, z2 - 1, G + 1, 3)
    if ship:
        info = SK.longship(t, x1 + 8, G - 1, z1 + (z2 - z1) // 2 + 2, 21, 7, 'x', 0.0, True, True, True, False, 0, False)
        return info


# ---------------------------------------------------------------- pieces
def bj_core(t, S, walls, r, variant):
    G = t.G
    t.disk(C, G, C, 12, mixer([('gravel', 3), ('coarse_dirt', 2), ('cobblestone', 2), ('mossy_cobblestone', 1), ('andesite', 1)]))
    t.ring(C, G, C, 12, 'mossy_cobblestone', 1.2)
    if variant == 'a':
        bj_ring(t, S, C, C, 8, 9, (4, 6))
    else:
        bj_stone_ship(t, S, C, C, 17, 7, 'z')
        t.put(C, G + 1, C + 2, 'campfire|lit=true,signal_fire=false')
    roles = [r.choice(ROLES) if r.random() < .6 else None for _ in range(8)]
    k = 0
    for xa, xb, face in ((2, 15, 'east'), (33, 46, 'west')):
        for za, zb in ((3, 11), (13, 21), (28, 36), (38, 46)):
            v = lot(t, xa, za, xb, zb, face)
            bj_longhouse(v, S, v.w, v.d, roles[k], 2, roof=r.choice(['turf', 'shingle']))
            k += 1
    tree2(t, C, G + 1, 6, 12, 'spruce_log', 'spruce', 3.4)
    tree2(t, C, G + 1, 42, 11, 'spruce_log', 'spruce', 3.2)
    for x, z in ((19, 8), (29, 8), (19, 40), (29, 40)):
        t.put(x, G + 1, z, S.fence)
        t.put(x, G + 2, z, S.fence)
        t.put(x, G + 3, z, S.lan())
    t.put(C + 4, G + 1, 9, n('bounty_board'))
    guard_posts(t, S, [(C - 5, 11), (C + 5, 38)])


def bj_market(t, S, walls, r, variant):
    G = t.G
    if variant == 'a':
        roles = ['merchant', 'alchemist', 'merchant', 'scholar', 'merchant', 'noble']
        spots = [(24, 9), (36, 9), (11, 19), (38, 19), (36, 29), (11, 27)]
        for k, ((x, z), role) in enumerate(zip(spots, roles)):
            bj_stall(t, S, x, z, role, 3 if role == 'noble' else 1 + k % 3, 7, k)
        v = lot(t, 2, 33, 13, 42, 'east')
        bj_smithy(v, S, v.w, v.d, 3)
        v = lot(t, 38, 33, 44, 40, 'west')
        bj_storehouse(v, S, v.w, v.d)
        wv = View(t, 0, 0, t.sx, t.sz)
        fish_rack(wv, S, 3, 6, 5, 'x')
        fish_rack(wv, S, 40, 28, 5, 'x')
        woodpile(wv, S, 3, 13, 4, 2)
        for x in (C - 6, C + 6):
            for z in range(6, 28, 7):
                t.put(x, G + 1, z, st('barrel', facing='up'))
    else:
        bj_landing(t, S, 4, 28, 28, 41)
        wv = View(t, 0, 0, t.sx, t.sz)
        for k, ((x, z), role) in enumerate((((38, 10), 'merchant'), ((38, 20), 'alchemist'), ((11, 9), 'merchant'))):
            bj_stall(t, S, x, z, role, 1 + k, 7, k)
        v = lot(t, 36, 30, 45, 40, 'west')
        bj_longhouse(v, S, v.w, v.d, 'smith', 2, roof='turf')
        fish_rack(wv, S, 31, 33, 5, 'z')
        fish_rack(wv, S, 31, 24, 4, 'x')
        woodpile(wv, S, 20, 6, 4, 2)
        haystack(wv, S, 4, 20)
    t.put(C - 2, G + 1, 4, n('bounty_board'))
    lamps_round(t, S, 4, 4, 44, 40, 10)
    guard_posts(t, S, [(6, 40), (42, 40)])


def bj_annex(t, S, walls, r, variant):
    G = t.G
    wv = View(t, 0, 0, t.sx, t.sz)
    if variant in ('hall', 'hall_b'):
        w, d = (13, 28) if variant == 'hall' else (11, 24)
        v = lot(t, C - w // 2, 3, C - w // 2 + w - 1, 3 + d - 1, 'north')
        bj_longhouse(v, S, w, d, None, 4, hall=True, roof='shingle')
        for x in (C - 9, C + 9):
            for z in range(4, 30, 6):
                bj_rune_stone(wv, S, x, z, 3 + z % 3, 'east' if x < C else 'west')
        for x, f in ((3, 'east'), (36, 'west')):
            v2 = lot(t, x, 6, x + 9, 17, f)
            bj_longhouse(v2, S, v2.w, v2.d, r.choice(ROLES), 2, roof='turf')
            v3 = lot(t, x, 24, x + 8, 33, f)
            bj_longhouse(v3, S, v3.w, v3.d, None, 2, roof='turf') if variant == 'hall' else bj_storehouse(lot(t, x, 24, x + 4, 30, f), S, 5, 7)
        guard_posts(t, S, [(C - 4, 2), (C + 4, 2)])
    else:
        v = lot(t, C - 7, 3, C + 7, 25, 'north')
        bj_stave(v, S, 4)
        for z in range(30, 40, 3):
            for x in range(10, 40, 4):
                if abs(x - C) > 3:
                    bj_rune_stone(wv, S, x, z, 2 + (x + z) % 3, 'south')
        for x, f in ((3, 'east'), (38, 'west')):
            v2 = lot(t, x, 6, x + 8, 17, f)
            bj_longhouse(v2, S, v2.w, v2.d, r.choice(ROLES), 2, roof='turf')
        guard_posts(t, S, [(C - 4, 2), (C + 4, 2)])
    street_lamps(t, S, 12)


def bj_district(t, S, walls, r, variant):
    G = t.G
    wv = View(t, 0, 0, t.sx, t.sz)
    qs = lots(walls)
    for i, (x1, z1, x2, z2, quad) in enumerate(qs):
        face = toward_cross(quad)
        kind = variant
        if variant == 'mixed':
            kind = ['longhouses', 'crofts', 'smithy', 'crofts'][(i + r.randrange(4)) % 4]
        if kind == 'longhouses':
            for k, (a, b) in enumerate(((x1, x1 + 8), (x1 + 11, x2))):
                dd = r.choice((14, 16, 18, z2 - z1 + 1))
                za, zb = (z1, z1 + dd - 1) if face == 'north' else (z2 - dd + 1, z2)
                if face == 'north':
                    za, zb = z2 - dd + 1, z2
                    za, zb = (za, zb)
                v = lot(t, a, z2 - dd + 1 if face == 'south' else z1, b, z2 if face == 'south' else z1 + dd - 1, face)
                bj_longhouse(v, S, v.w, v.d, r.choice(ROLES) if (k == 0 and r.random() < .4) else None, 2, roof=r.choice(['turf', 'shingle', 'turf']))
        elif kind == 'crofts':
            v = lot(t, x1, z1 if face == 'north' else z2 - 10, x1 + 6, z1 + 10 if face == 'north' else z2, face)
            bj_longhouse(v, S, 7, 11, None, 2, roof='turf', wh=3) if (v.w, v.d) == (7, 11) else bj_longhouse(v, S, v.w, v.d, None, 2, roof='turf')
            sv = lot(t, x2 - 4, z1 if face == 'north' else z2 - 6, x2, z1 + 6 if face == 'north' else z2, face)
            bj_storehouse(sv, S, sv.w, sv.d)
            bj_field(t, S, x1 + 9, z1 if face == 'south' else z1 + 12, x2 - 6, z1 + 8 if face == 'south' else z2 - 1, r.choice(['wheat', 'carrots', 'potatoes']))
            haystack(wv, S, x2 - 3, z2 - 8 if face == 'south' else z1 + 9)
            tree2(t, x1 + 12, G + 1, (z1 + z2) // 2, 8, S.tree2[0], S.tree2[1], 2.6)
        else:  # smithy yard
            v = lot(t, x1 + 2, z1 + 2 if face == 'south' else z2 - 14, x1 + 12, z1 + 14 if face == 'south' else z2 - 2, face)
            bj_smithy(v, S, v.w, v.d, 2)
            woodpile(wv, S, x2 - 5, z1 + 3, 4, 2)
            haystack(wv, S, x2 - 3, z1 + 8)
            fish_rack(wv, S, x1 + 14, z2 - 3, 5, 'x') if x1 + 19 < 46 else None
    street_lamps(t, S, 10)


def bj_ward(t, S, walls, r, variant):
    G = t.G
    wv = View(t, 0, 0, t.sx, t.sz)
    qs = lots(walls)
    west = 'w' in walls
    for i, (x1, z1, x2, z2, quad) in enumerate(qs):
        face = toward_cross(quad)
        if variant == 'shrine' and i == 0:
            cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
            bj_ring(t, S, cx, cz, 7, 8, (3, 5), True, True)
            continue
        if variant == 'shrine' and i == 1:
            bj_barrow(t, S, (x1 + x2) // 2, (z1 + z2) // 2 - 1, 6, 4, ('frost_wight',), 'crypt')
            continue
        if variant == 'tower' and i == (2 if west else 3):
            tx = x1 + 1 if west else x2 - 7
            v = lot(t, tx, z2 - 8, tx + 6, z2 - 2, 'south')
            bj_tower(v, S, 7)
            for z in range(z1 + 2, z1 + 14, 4):             # training yard: straw dummies and a shield rack
                t.fill(x2 - 3 if west else x1 + 3, G + 1, z, x2 - 3 if west else x1 + 3, G + 2, z, 'hay_block')
                t.put(x2 - 3 if west else x1 + 3, G + 3, z, S.crest)
            v2 = lot(t, x1 + 2, z1, x1 + 10, z1 + 8, face)
            bj_longhouse(v2, S, v2.w, v2.d, None, 2, roof='shingle')
            continue
        if x2 - x1 >= 14 and z2 - z1 >= 14 and r.random() < .5:
            v = lot(t, x1 + 2, z1, x1 + 10, z2, face)
            bj_longhouse(v, S, v.w, v.d, None, 2, roof=r.choice(['turf', 'shingle']))
            sv = lot(t, x1 + 13, z1 if face == 'north' else z2 - 6, x1 + 17, z1 + 6 if face == 'north' else z2, face)
            bj_storehouse(sv, S, sv.w, sv.d)
        else:
            for k, (a, b) in enumerate(((x1, x1 + 6), (x1 + 8, min(x2, x1 + 14)))):
                if b - a >= 6:
                    zz = (z1 + 9, z2) if face == 'south' else (z1, z1 + 10)
                    v = lot(t, a, zz[0], b, zz[1], face)
                    bj_longhouse(v, S, v.w, v.d, None, 2, roof='turf')
            tree2(t, (x1 + x2) // 2, G + 1, z1 + (3 if face == 'south' else z2 - z1 - 3), 9, S.tree[0], S.tree[1], 2.6)
    street_lamps(t, S, 12)


# ---------------------------------------------------------------- the palisade
def bj_wall(v, S, gate=False, towers=(), h=None):
    """The steading's boundary (the wall row is 45, outside is local south): a stone sill, a double stockade of log stakes of
    uneven height behind iron-banded cross beams, round shields on the outer face, lanterns on the tall posts and a raised
    fighting step behind. The gate is a carved portal: two tall posts with dragon heads, a lintel with crossed horns, banners
    and braziers. Corner towers are timber watchtowers set inward."""
    G = v.G
    r = v.r
    H = h or 6
    LOG = 'dark_oak_log'
    for u in range(CELL):
        if gate and abs(u - C) <= 2:
            continue
        top = G + H - (1 if u % 3 == 0 else 0) - (1 if u % 5 == 2 else 0)
        v.put(u, G, 45, 'cobblestone' if u % 4 else 'mossy_cobblestone')
        v.fill(u, G + 1, 45, u, top, 45, lg('spruce_log' if u % 2 else LOG, 'y'))
        v.put(u, top + 1, 45, stairs('dark_oak', 'south', 'bottom') if u % 2 else 'dark_oak_slab|type=bottom')
        if u % 2 == 0:                                  # the outer rank: shorter stakes
            v.fill(u, G + 1, 46, u, G + H - 2, 46, lg(LOG, 'y'))
            v.put(u, G + H - 1, 46, stairs('dark_oak', 'south', 'bottom'))
        v.put(u, G + 4, 44, 'spruce_planks' if u % 3 else 'dark_oak_planks')          # the fighting step
        v.put(u, G + 3, 44, 'air')
        if u % 4 == 1:
            v.put(u, G + 5, 44, 'dark_oak_fence')
    for u in range(0, CELL, 6):                         # iron-banded cross beams and shields
        if gate and abs(u - C) <= 4:
            continue
        v.put(u, G + 3, 47, S.crest if (u // 6) % 2 else S.inlay)
        v.put(u + 1, G + 3, 47, 'air')
    for u in range(4, CELL, 8):
        if gate and abs(u - C) <= 4:
            continue
        v.put(u, G + H + 2, 45, 'lantern|hanging=false')
        v.fill(u, G + H, 45, u, G + H + 1, 45, lg(LOG, 'y'))
    if gate:
        for u in (C - 3, C + 3):
            v.fill(u, G, 45, u, G + H + 5, 45, lg(LOG, 'y'))
            v.fill(u, G + 1, 44, u, G + H + 2, 44, lg('stripped_dark_oak_log', 'y'))
            v.fill(u, G + 1, 46, u, G + H + 1, 46, lg('stripped_dark_oak_log', 'y'))
            v.put(u, G + H + 6, 45, 'dark_oak_planks')
            dragon_head(v, S, u, G + H + 7, 45, 'south')
            v.put(u, G + H + 5, 47, S.crest)
            v.put(u, G + 4, 47, S.inlay)
        for u in range(C - 3, C + 4):
            v.put(u, G + H + 2, 45, lg('stripped_dark_oak_log', 'x'))
            v.put(u, G + H + 3, 45, 'dark_oak_planks' if u % 2 else S.inlay)
            v.put(u, G + H + 1, 45, 'dark_oak_fence') if abs(u - C) == 2 else None
        for u in range(C - 2, C + 3):
            v.put(u, G, 45, 'cobblestone')
            v.put(u, G, 46, 'gravel')
            v.put(u, G + H + 4, 45, 'dark_oak_slab|type=bottom')
        v.put(C, G + H + 3, 46, S.ban('south'))
        v.put(C - 2, G + H + 1, 46, S.lan('south'))
        v.put(C + 2, G + H + 1, 46, S.lan('south'))
        v.fill(C - 2, G + 1, 45, C + 2, G + H + 1, 45, 'air')
        for u in (C - 2, C + 2):
            v.put(u, G + H + 2, 45, 'dark_oak_planks')
        for k in (-1, 1):
            v.put(C + k, G + H + 2, 45, 'dark_oak_planks')
            v.put(C + k, G + H + 3, 45, S.crest)
        v.put(C, G + H + 3, 45, 'dark_oak_log|axis=y')
        v.put(C, G + H + 4, 45, 'dark_oak_planks')
        dragon_head(v, S, C, G + H + 5, 45, 'south')
    for end in towers:
        ox = 0 if end == 'l' else CELL - 7
        bj_tower(View(v, ox, 39, 7, 7, 2), S, 7, guards=True)


# ================================================================ loot, structure sets, exclusion zones, gallery
ITEMS = {p.stem for p in (ROOT / 'src/main/resources/assets/noctis/items').glob('*.json')}
CLAN_LOOT = {
    1: dict(mats=['vampire_fang', 'blood_vial', 'bloodstone', 'ichor', 'grave_dust', 'nightshade', 'bloodrose_petal'],
            runes=['rune_sanguis', 'rune_leech', 'rune_umbra', 'rune_vitae'], sets=['vesper', 'strigoi', 'lilin', 'draugr'],
            brews=['vintage_noble', 'vintage_mist', 'vintage_eclipse', 'vintage_sire', 'sigil_mist', 'sigil_bats'],
            charms=['blood_moon_pendant', 'grave_charm', 'ghostlight_locket', 'vesper_heart'], weapons=['sanguine_scythe', 'crimson_scythe', 'reaper_scythe'],
            oath=['oath_vesper', 'oath_strigoi', 'oath_lilin', 'oath_draugr'], book='codex_vesper'),
    2: dict(mats=['beast_pelt', 'moonsteel', 'rime_heart', 'moonpetal', 'wolfsbane', 'cursed_bone'],
            runes=['rune_lupus', 'rune_fang', 'rune_rime', 'rune_thorn'], sets=['frost', 'moonhowl', 'bloodmaw', 'thornhide'],
            brews=['beast_draught', 'moon_draught', 'barkskin_salve', 'wildheart_salve', 'stormheart_decoction'],
            charms=['fang_pendant', 'wolfking_torc', 'rimeheart_amulet', 'fetish_wolf', 'fetish_bear', 'fetish_stag', 'pelt_totem', 'bone_ward'],
            weapons=['bone_recurve', 'moonclaw', 'moonhowl_glaive', 'twin_kukris'], oath=['oath_frost', 'oath_moonhowl', 'oath_bloodmaw', 'oath_thornhide'],
            book='codex_frost'),
    3: dict(mats=['zealot_sigil', 'sunstone', 'silver_shot', 'garlic', 'moon_dust', 'grave_dust'],
            runes=['rune_sol', 'rune_aegis', 'rune_ward', 'rune_haste'], sets=['dawn', 'gunwarden', 'arcanum', 'nightblade'],
            brews=['mender_decoction', 'vampire_oil', 'beast_oil', 'silver_dust_bomb', 'garlic_decoction', 'owlsight_decoction', 'necrophage_oil'],
            charms=['inquisitor_rosary', 'zealots_seal', 'dawn_sigil', 'eclipse_ward'], weapons=['pepperbox_revolver', 'flintlock_pistol', 'hunters_crossbow', 'silver_flintlock'],
            oath=['oath_dawn', 'oath_gunwarden', 'oath_arcanum', 'oath_nightblade'], book='codex_dawn'),
}
BJORN_LOOT = dict(
    mats=['minecraft:honeycomb', 'minecraft:honey_bottle', 'beast_pelt', 'beast_pelt', 'moonsteel', 'wolfsbane'],
    runes=['rune_aegis', 'rune_ward', 'rune_lupus', 'rune_fang'], sets=['bjorn'],
    brews=['beast_draught', 'moon_draught', 'barkskin_salve', 'wildheart_salve', 'minecraft:honey_bottle'],
    charms=['fetish_bear', 'fetish_wolf', 'wolfking_torc', 'pelt_totem', 'fang_pendant', 'bone_ward'],
    weapons=['skullsplitter', 'moonclaw', 'twin_kukris'], oath=['oath_bjorn'], book='codex_frost',
    extra=[('honeycomb', 7, 2, 6), ('honey_bottle', 6, 1, 3), ('iron_axe', 3, 1, 1), ('cooked_porkchop', 6, 1, 4), ('leather', 5, 2, 6)])
BJORN.loot = BJORN_LOOT
GEHENA_LOOT = {'thorns': ['royal_garnet', 'rose_oath', 'hemolite'], 'pale': ['veil_silver', 'veil_charm', 'umbral_quartz'],
               'cinder': ['cinder_opal', 'ember_pact', 'ember_core'], 'ashen': ['veil_silver', 'rime_heart', 'umbral_quartz'],
               'penitent': ['cinder_opal', 'zealot_sigil', 'ember_core']}
KIND_TIER = {'house': 1, 'shop': 2, 'armoury': 2, 'apothecary': 2, 'library': 2, 'treasury': 3, 'crypt': 3, 'hoard': 4}
STYLES = {}


def _it(i):
    return i if ':' in i else 'noctis:' + i


def _ok(i):
    return ':' in i or i in ITEMS


def _e(i, w, lo=1, hi=1):
    e = {'type': 'minecraft:item', 'name': _it(i), 'weight': w}
    if hi > 1:
        e['functions'] = [{'function': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': lo, 'max': hi}}]
    return e


def _pool(rolls, entries):
    entries = [e for e in entries if e['type'] != 'minecraft:item' or _ok(e['name'].split(':', 1)[1] if e['name'].startswith('noctis:') else e['name'])]
    lo, hi = rolls if isinstance(rolls, tuple) else (rolls, rolls)
    return {'rolls': {'type': 'minecraft:uniform', 'min': lo, 'max': hi} if hi != lo else lo, 'entries': entries}


def loot_table(kind, S):
    """Tiered chest loot: the faction's materials, runes, brews, gear (initiate to ascendant/eternal by
    tier), amulets and, in Gehena, the house gems and charms."""
    c = getattr(S, 'loot', None) or CLAN_LOOT[S.clan]
    tier = KIND_TIER[kind] + (1 if S.gehena and kind not in ('hoard',) else 0)
    tier = min(tier, 4)
    gear = ['initiate_', '', 'exalted_', 'ascendant_'][tier - 1]
    pieces = ['blade', 'helmet', 'chestplate', 'leggings', 'boots']
    gem = GEHENA_LOOT.get(S.id.split('_')[0], []) if S.gehena else []
    pools = []
    mats = [_e(m, 6, 1, 2 + tier) for m in c['mats']] + ([] if 'extra' in c else [_e('blood_vial', 4, 1, 3), _e('ichor', 3, 1, tier + 1)])
    mats += [_e(g, 6, 1, 2 + tier) for g in gem[:1]] + [_e(g, 3, 1, 2) for g in gem[2:]]
    van = {1: [('bread', 8, 1, 4), ('cooked_mutton', 6, 1, 3), ('candle', 6, 1, 4), ('emerald', 5, 1, 3), ('iron_ingot', 5, 1, 3), ('book', 3, 1, 2), ('string', 3, 1, 4)],
           2: [('emerald', 8, 2, 6), ('gold_ingot', 6, 1, 4), ('iron_ingot', 6, 2, 5), ('experience_bottle', 4, 1, 3), ('golden_carrot', 3, 1, 3), ('name_tag', 1, 1, 1)],
           3: [('emerald', 8, 3, 9), ('gold_ingot', 6, 2, 6), ('diamond', 4, 1, 2), ('golden_apple', 3, 1, 1), ('experience_bottle', 5, 2, 5), ('ender_pearl', 3, 1, 2)],
           4: [('diamond', 7, 1, 4), ('emerald', 7, 5, 14), ('netherite_scrap', 3, 1, 2), ('golden_apple', 5, 1, 3), ('enchanted_golden_apple', 1, 1, 1),
               ('experience_bottle', 6, 3, 8), ('echo_shard', 2, 1, 2)]}[tier]
    van += c.get('extra', [])
    pools.append(_pool((2, 3 + tier), [_e('minecraft:' + a, w, lo, hi) for a, w, lo, hi in van]))
    if kind in ('house', 'shop', 'crypt', 'treasury', 'hoard'):
        pools.append(_pool((1, 2 + tier), mats))
    if kind == 'house':
        pools.append(_pool(1, [_e(c['brews'][0], 2), _e('blank_rune', 2), _e(c['book'], 1), {'type': 'minecraft:empty', 'weight': 6}]))
    if kind in ('armoury', 'crypt', 'treasury', 'hoard'):
        sets = c['sets']
        ge = [_e(gear + s_ + '_' + p, 3 if p == 'blade' else 2) for s_ in sets for p in pieces]
        if kind == 'armoury':
            ge += [_e(w, 3) for w in c['weapons']] + ([_e('silver_shot', 6, 4, 16)] if S.clan == 3 else [])
        pools.append(_pool(1 if kind != 'hoard' else (2, 3), ge + [{'type': 'minecraft:empty', 'weight': 18 if kind == 'crypt' else 8 if kind == 'armoury' else 2}]))
        if kind == 'hoard':
            pools.append(_pool(1, [_e('eternal_' + s_ + '_' + p, 1) for s_ in sets for p in pieces] + [{'type': 'minecraft:empty', 'weight': 14}]))
    if kind in ('apothecary', 'shop', 'treasury'):
        pools.append(_pool((1, 3), [_e(b, 4, 1, 2) for b in c['brews']] + [_e('mandrake', 2, 1, 2), _e('moonpetal_seeds', 2, 1, 3), _e('nightshade_seeds', 2, 1, 3)]))
    if kind in ('library', 'treasury', 'crypt', 'hoard'):
        pools.append(_pool((1, 2 if kind != 'library' else 4), [_e(x, 5) for x in c['runes']] + [_e('blank_rune', 6, 1, 3)] +
                           [_e(o, 2) for o in c['oath']] + [_e(c['book'], 2)] +
                           [_e(r_, 1) for r_ in ('rune_fortune', 'rune_gale', 'rune_ember', 'rune_thorn')] +
                           [{'type': 'minecraft:item', 'name': 'minecraft:book', 'weight': 4, 'functions': [{'function': 'minecraft:enchant_randomly'}]}]))
    if kind in ('treasury', 'hoard'):
        charms = [_e(x, 3) for x in c['charms']] + ([_e(gem[1], 3)] if gem else [])
        pools.append(_pool(1, charms + [{'type': 'minecraft:empty', 'weight': 0 if kind == 'hoard' else 10}]))
        rare = [_e('eclipse_shard', 4, 1, 2), _e('gehenite_ingot', 4, 1, 3), _e('elder_heart', 1), _e('primordial_core', 1 if kind == 'hoard' else 0)]
        pools.append(_pool(1, [e for e in rare if e['weight']] + [{'type': 'minecraft:empty', 'weight': 6 if kind == 'treasury' else 1}]))
    return {'type': 'minecraft:chest', 'pools': pools}


def write_town_loot():
    used = set()
    for t in [t for t in LOOT_SOURCES]:
        pass
    for table in sorted(SK.LOOT_USED):
        if not table.startswith('towns/'):
            continue
        kind, _, sid = table[6:].partition('_')
        S = STYLES.get(sid)
        if S is None or kind not in KIND_TIER:
            print('  loot: unknown table', table)
            continue
        lt = loot_table(kind, S)
        lt['random_sequence'] = n('chests/' + table)
        put_json(D / 'loot_table/chests' / (table + '.json'), lt)
        used.add(table)
    return used


LOOT_SOURCES = []
# One overworld set for towns and strongholds (so they never overlap each other), one Gehena set for the cities.
SETS = {
    'dominions': dict(spacing=52, separation=24, salt=51740001,
                      members=[('vesper_town', 3), ('frostfang_lodge', 3), ('dawn_bastion', 3), ('vesper_castle', 2), ('frostfang_hold', 2),
                               ('dawn_citadel', 2), ('hunters_keep', 2), ('bjornheim_steading', 3)], exclude=7, avoid='giants_overworld'),
    'gehena_cities': dict(spacing=64, separation=32, salt=51740002,
                          members=[('thorn_capital', 1), ('pale_necropolis', 1), ('cinder_forge_city', 1), ('ashen_warcamp', 1), ('penitent_fortress', 1)],
                          exclude=10, avoid='giants_gehena'),
}
GEHENA_IDS = {'thornlands', 'weeping_grove', 'sanguine_sea', 'vein_caverns', 'flesh_maw', 'charnel_fields', 'ivory_wastes', 'hollow_deeps',
              'mirror_lakes', 'ember_fen', 'obsidian_spires', 'glacier_of_sorrow', 'frozen_catacombs', 'salt_of_ashes', 'penitent_dunes'}


def structure_dim(sid):
    """overworld / gehena / other, from the biomes a structure may start in."""
    p = W / 'structure' / (sid + '.json')
    if not p.exists():
        return 'other'
    b = json.loads(p.read_text(encoding='utf-8'))['biomes']
    ids = []
    if isinstance(b, str) and b.startswith('#'):
        tp = D / 'tags/worldgen/biome' / (b[8:] + '.json') if b.startswith('#noctis:') else None
        if tp and tp.exists():
            ids = [v['id'] if isinstance(v, dict) else v for v in json.loads(tp.read_text(encoding='utf-8'))['values']]
    elif isinstance(b, list):
        ids = b
    names = [i.split(':')[-1] for i in ids]
    if any(i.startswith('#') and ('nether' in i or 'end' in i.split(':')[-1]) for i in ids):
        return 'other'
    if any(x in GEHENA_IDS for x in names):
        return 'gehena'
    if any(x in ('nether_wastes', 'crimson_forest', 'warped_forest', 'soul_sand_valley', 'basalt_deltas', 'end_highlands', 'end_midlands',
                 'small_end_islands', 'end_barrens', 'the_end') for x in names):
        return 'other'
    return 'overworld'


def register_members(names):
    """Add the settlements `names` to the member list of their set (existing placement and members stay untouched)."""
    report = []
    for sname, spec in SETS.items():
        path = W / 'structure_set' / (sname + '.json')
        if not path.exists():
            continue
        js = json.loads(path.read_text(encoding='utf-8'))
        have = {e['structure'] for e in js['structures']}
        for m, w in spec['members']:
            if m in names and n(m) not in have and (W / 'structure' / (m + '.json')).exists():
                js['structures'].append({'structure': n(m), 'weight': w})
                report.append((m, js['placement'].get('spacing'), js['placement'].get('separation'), js['placement'].get('salt'), 'joined ' + sname))
        put_json(path, js)
    return report


def write_sets():
    """Write the two settlement sets and give every older Noctis set of the same dimension an exclusion
    zone around them (sets that already exclude something keep theirs)."""
    built = {k for k in SPECS if (W / 'structure' / (k + '.json')).exists()}
    for name, s in SETS.items():
        members = [(m, w) for m, w in s['members'] if m in built]
        placement = {'type': 'minecraft:random_spread', 'spacing': s['spacing'], 'separation': s['separation'], 'salt': s['salt']}
        # older sets already pointing at another giant set cannot also exclude ours: ours keeps clear of that set instead
        other = s.get('avoid')
        if other and (W / 'structure_set' / (other + '.json')).exists():
            placement['exclusion_zone'] = {'other_set': n(other), 'chunk_count': s['exclude']}
        put_json(W / 'structure_set' / (name + '.json'), {'structures': [{'structure': n(m), 'weight': w} for m, w in members], 'placement': placement})
    report = []
    for p in sorted((W / 'structure_set').glob('*.json')):
        if p.stem in SETS:
            continue
        js = json.loads(p.read_text(encoding='utf-8'))
        dims = {structure_dim(e['structure'].split(':')[1]) for e in js['structures']}
        target = 'dominions' if dims == {'overworld'} else 'gehena_cities' if dims == {'gehena'} else None
        pl = js['placement']
        if target is None:
            report.append((p.stem, pl.get('spacing'), pl.get('separation'), pl.get('salt'), 'other dimension'))
            continue
        ez = pl.get('exclusion_zone')
        if ez and ez.get('other_set') != n(target):
            report.append((p.stem, pl.get('spacing'), pl.get('separation'), pl.get('salt'), 'keeps ' + ez['other_set']))
            continue
        pl['exclusion_zone'] = {'other_set': n(target), 'chunk_count': SETS[target]['exclude']}
        p.write_text(json.dumps(js, indent=2), encoding='utf-8')
        report.append((p.stem, pl.get('spacing'), pl.get('separation'), pl.get('salt'), f'excludes {target} {SETS[target]["exclude"]}'))
    return report


def gallery_sheet(tiles_by_sid):
    """docs/gallery/towns-0.3.png: one row per settlement, the layout overview and its close-ups."""
    rows = []
    TW, TH, OW = 520, 420, 760
    for sid, tiles in tiles_by_sid.items():
        row = Image.new('RGB', (OW + 3 * TW, TH + 28), (14, 12, 18))
        x = 0
        for i, im in enumerate(tiles[:1] + tiles[2:5]):
            im = im.copy()
            im.thumbnail((OW - 8, TH) if i == 0 else (TW - 8, TH))
            row.paste(im, (x + 4, 26 + (TH - im.height) // 2))
            x += OW if i == 0 else TW
        SK.label_at(row, 6, 4, f'{sid}  ({SPECS[sid]["title"]}, {SPECS[sid]["dim"]})')
        rows.append(row)
    if not rows:
        return
    sheet = Image.new('RGB', (rows[0].width, sum(r_.height for r_ in rows)), (14, 12, 18))
    y = 0
    for r_ in rows:
        sheet.paste(r_, (0, y))
        y += r_.height
    GAL.mkdir(parents=True, exist_ok=True)
    sheet.save(GAL / 'towns-0.3.png', optimize=True)


# ================================================================ driver
KIND_WALLS = {'core': (), 'district': ('s',), 'annex': ('s',), 'market': ('s',), 'ward_e': ('s', 'w'), 'ward_w': ('s', 'e'),
              'outer': (), 'outer_gate': ()}


def build_settlement(sid, spec):
    S = spec['style']
    G, H = spec['G'], spec['H']
    outer = spec.get('outer', False)
    built = {}
    pools = {}
    first_core = True
    base = sum(map(ord, sid)) * 131
    jobs = []
    for name, fn, variant, kind in spec['pieces']:
        if kind == 'ward':
            jobs.append((name + '_e', fn, variant, 'ward_e'))
            jobs.append((name + '_w', fn, variant, 'ward_w'))
        else:
            jobs.append((name, fn, variant, kind))
    for i, (name, fn, variant, kind) in enumerate(jobs):
        walls = spec.get('walls', KIND_WALLS)[kind] if spec.get('wall') else ()
        t = piece(sid, name, S, G, H, base + i * 7919, spec.get('ground', True), OUTER_D if kind in ('outer', 'outer_gate') else CELL)
        if kind == 'core' and first_core:
            t.id = sid
            first_core = False
        r = t.r
        t.walls_on = walls
        if spec.get('streets', True):
            streets(t, S, walls, **spec.get('street_args', {}))
        fn(t, S, walls, r, variant)
        exits = []
        if kind == 'core':
            for side in 'nesw':
                t.jig(side, n(f'towns/{sid}/{spec["core_exits"][side]}'))
                exits.append((side, spec['core_exits'][side]))
        else:
            t.jig('n')
            if kind in ('district', 'annex', 'market'):
                exits += [('e', 'ward_e'), ('w', 'ward_w')] + ([('s', 'outer_gate')] if outer else [])
            elif kind == 'ward_e' and outer:
                exits += [('s', 'outer'), ('w', 'outer')]
            elif kind == 'ward_w' and outer:
                exits += [('s', 'outer'), ('e', 'outer')]
            for side, pool in exits:
                t.jig(side, n(f'towns/{sid}/{pool}'))
        for side in walls:
            gate = (side == 's' and kind in ('district', 'annex', 'market')) or any(s_ == side for s_, _ in exits)
            towers = ()
            if kind == 'ward_e' and side == 's':
                towers = ('l',)
            if kind == 'ward_w' and side == 's':
                towers = ('r',)
            if kind in ('district', 'annex', 'market') and spec['wall'] in ('curtain', 'great'):
                towers = ('l', 'r')
            wall_run(t, S, side, spec['wall'], gate, towers, spec.get('wall_h'))
        if spec.get('after'):
            spec['after'](t, S, walls, r, kind)
        size, count = finish(t, spec, kind)
        pool = kind
        built[name] = dict(t=t, exits=exits, pools=[pool], size=size, count=count)
        pools.setdefault(pool, []).append(name)
        print(f'  {t.id:44s} {kind:10s} size={size} blocks={count} npcs={len(NPCS.get(t.id, []))}', flush=True)
    spec['pools'] = pools
    write_pools(sid, spec, built)
    write_structure(sid, spec, G)
    return built


def review_settlement(sid, spec, built, closeups):
    """Two simulated layouts (overview renders) plus close-ups and cut-aways of chosen pieces."""
    SCR.mkdir(parents=True, exist_ok=True)
    G, H = spec['G'], spec['H']
    tiles = []
    for k, seed in enumerate((1, 2)):
        occ = simulate(spec, built, seed * 977 + len(sid), spec['pools']['core'][k % len(spec['pools']['core'])])
        big = compose(occ, built, G, H)
        im = render(big, 0, maxw=2200, ymin=max(0, G - 1))
        label(im, f'{sid} layout {k + 1}: {len(occ)} pieces').save(SCR / f'{sid}_layout{k + 1}.png')
        tiles.append(im)
    for name, rot, cut in closeups:
        t = built[name]['t']
        im = render(t, rot, maxw=1400, ymin=0 if cut and cut < G else max(0, G - 1), ymax=cut)
        label(im, f'{t.id} {"cut y<=" + str(cut) if cut else ""}').save(SCR / f'{sid}_{name}_{rot}{"_cut" if cut else ""}.png')
        tiles.append(im)
    return tiles


SPECS['frostfang_lodge'] = dict(
    style=FROST, dim='overworld', G=4, H=48, wall='palisade', outer=False, title='Frostfang lodge town',
    biomes=['noctis:vale_lunar', 'minecraft:taiga', 'minecraft:snowy_taiga', 'minecraft:old_growth_spruce_taiga', 'minecraft:old_growth_pine_taiga'],
    core_exits={'n': 'annex', 'e': 'district', 's': 'market', 'w': 'district'},
    pieces=[('core_totems', ft_core, 'a', 'core'), ('core_stones', ft_core, 'b', 'core'),
            ('market', ft_market, 'a', 'market'), ('moot_hall', ft_moot, 'a', 'annex'), ('moot_hall_b', ft_moot, 'b', 'annex'),
            ('longhouses', ft_district, 'longhouse', 'district'), ('kennels', ft_district, 'mixed', 'district'),
            ('smithies', ft_district, 'smithy', 'district'), ('cabins', ft_district, 'cabins', 'district'),
            ('ward_cabins', ft_ward, 'cabins', 'ward'), ('ward_shrine', ft_ward, 'shrine', 'ward')],
    gore={'*': dict(bones=4, rack=1, splatter=2), 'core': dict(pikes=['hunter_head_pike', 'vampire_head_pike'], ring=4, bones=4, splatter=3)},
    street_args=dict(wcross=2), closeups=[('core_totems', 0, None), ('moot_hall', 2, None), ('longhouses', 0, 9)])
SPECS['bjornheim_steading'] = dict(
    style=BJORN, dim='overworld', G=4, H=48, wall='norse', outer=False, title='Bjornheim steading',
    biomes=['minecraft:taiga', 'minecraft:snowy_taiga', 'minecraft:old_growth_pine_taiga', 'minecraft:old_growth_spruce_taiga', 'minecraft:grove',
            'minecraft:snowy_plains', 'minecraft:windswept_hills', 'minecraft:windswept_forest'],
    core_exits={'n': 'annex', 'e': 'district', 's': 'market', 'w': 'district'},
    pieces=[('core_thing', bj_core, 'a', 'core'), ('core_ship', bj_core, 'b', 'core'),
            ('market_stalls', bj_market, 'a', 'market'), ('market_harbour', bj_market, 'b', 'market'),
            ('mead_hall', bj_annex, 'hall', 'annex'), ('mead_hall_b', bj_annex, 'hall_b', 'annex'), ('stave_church', bj_annex, 'stave', 'annex'),
            ('longhouses', bj_district, 'longhouses', 'district'), ('steadings', bj_district, 'mixed', 'district'),
            ('crofts', bj_district, 'crofts', 'district'), ('smithies', bj_district, 'smithy', 'district'),
            ('ward_cottages', bj_ward, 'cottages', 'ward'), ('ward_shrine', bj_ward, 'shrine', 'ward'), ('ward_tower', bj_ward, 'tower', 'ward')],
    gore={'*': dict(bones=2, rack=1), 'core': dict(pikes=['hunter_head_pike', 'skull_pike'], ring=2, bones=2)},
    street_args=dict(wcross=2), closeups=[('core_thing', 0, None), ('mead_hall', 2, None), ('stave_church', 2, None), ('market_harbour', 2, None),
                                           ('longhouses', 0, 9)])
SPECS['dawn_bastion'] = dict(
    style=DAWN, dim='overworld', G=4, H=52, wall='curtain', outer=False, title='Dawn bastion',
    biomes=['noctis:gilded_hollow', 'minecraft:plains', 'minecraft:meadow', 'minecraft:sunflower_plains', 'minecraft:windswept_hills'],
    core_exits={'n': 'annex', 'e': 'district', 's': 'market', 'w': 'district'},
    pieces=[('core_guild', dt_core, 'a', 'core'), ('core_chapel', dt_core, 'b', 'core'),
            ('market_gallows', dt_market, 'a', 'market'), ('market_font', dt_market, 'b', 'market'),
            ('keep', dt_keep, 'a', 'annex'), ('keep_tall', dt_keep, 'b', 'annex'),
            ('barracks', dt_district, 'barracks', 'district'), ('gallows', dt_district, 'gallows', 'district'),
            ('chapel', dt_district, 'chapel', 'district'), ('houses', dt_district, 'houses', 'district'),
            ('ward_houses', dt_ward, 'houses', 'ward'), ('ward_yard', dt_ward, 'yard', 'ward'), ('ward_grave', dt_ward, 'grave', 'ward')],
    gore={'*': dict(pikes=['werewolf_head_pike', 'vampire_head_pike'], ring=3, trophy=2, stakes=3, splatter=2),
          'market': dict(pikes=['werewolf_head_pike', 'vampire_head_pike'], ring=6, pyre=1, gibbet=1, splatter=4)},
    closeups=[('core_chapel', 0, None), ('keep', 2, None), ('market_gallows', 0, None), ('barracks', 0, 8)])
SPECS['vesper_town'] = dict(
    style=VESPER, dim='overworld', G=4, H=56, wall='rail', outer=False, title='Vesper town',
    biomes=['noctis:bosque_rubro', 'noctis:ashen_moor', 'minecraft:dark_forest', 'minecraft:pale_garden'],
    core_exits={'n': 'annex', 'e': 'district', 's': 'market', 'w': 'district'},
    pieces=[('core_square', vt_core, 'a', 'core'), ('core_salon', vt_core, 'b', 'core'),
            ('market_fountain', vt_market, 'a', 'market'), ('market_arcade', vt_market, 'b', 'market'),
            ('manor', vt_manor, 'a', 'annex'), ('manor_tall', vt_manor, 'b', 'annex'),
            ('opera', vt_district, 'opera', 'district'), ('chapel', vt_district, 'chapel', 'district'),
            ('salon', vt_district, 'salon', 'district'), ('terraces', vt_district, 'terraces', 'district'),
            ('park', vt_district, 'park', 'district'),
            ('ward_terraces', vt_ward, 'terraces', 'ward'), ('ward_garden', vt_ward, 'garden', 'ward'), ('ward_grave', vt_ward, 'grave', 'ward')],
    gore={'*': dict(inner_blood=3, chained=1, splatter=2), 'core': dict(pikes=['hunter_head_pike'], ring=2, splatter=3)},
    closeups=[('core_square', 0, None), ('manor', 2, None), ('opera', 2, None), ('market_fountain', 0, None), ('terraces', 0, 12)])


def main(argv):
    only = [a for a in argv if not a.startswith('--')]
    do_render = '--no-render' not in argv
    t0 = time.time()
    for spec in SPECS.values():
        STYLES[spec['style'].id] = spec['style']
    tiles = {}
    summary = []
    for sid, spec in SPECS.items():
        if only and sid not in only:
            continue
        print(sid, flush=True)
        built = build_settlement(sid, spec)
        spec['built'] = built
        if do_render:
            tiles[sid] = review_settlement(sid, spec, built, spec.get('closeups', []))
        ids = [b['t'].id for b in built.values()]
        npcs = [x for i in ids for x in NPCS.get(i, [])]
        summary.append((sid, spec['dim'], len(built), len(npcs), sum(1 for x in npcs if x[1] == 'noble'), max((x[2] for x in npcs), default=0),
                        sum(len(SPAWNERS.get(i, [])) for i in ids), sum(CHESTS.get(i, 0) for i in ids)))
        print(f'  {sid}: {len(built)} pieces, {len(npcs)} npc markers, {time.time() - t0:.0f}s', flush=True)
    used = write_town_loot()
    # a filtered run only registers its settlements in their set: rewriting the sets would re-patch every other structure's placement
    report = register_members(only) if only else write_sets()
    print(f'loot tables: {len(used)}')
    print('settlement            dim        pieces  npcs  nobles  top-rank  spawners  chests')
    for row in summary:
        print('%-21s %-10s %6d %5d %7d %9d %9d %7d' % row)
    print('structure sets:')
    for row in report:
        print('  %-22s spacing=%s separation=%s salt=%s  %s' % row)
    if tiles and not only:
        gallery_sheet(tiles)
    elif tiles:
        gallery_sheet(tiles) if '--gallery' in argv else None


if __name__ == '__main__':
    main(sys.argv[1:])
