"""The wolf structures of the Limiar (docs/REALMS.md): the pack camp, the moon shrine and the wolf den.

    python tools/limiar_wolves.py            build the three templates, write data, biome tags and the structure set `limiar_packs`
    python tools/limiar_wolves.py --sheet    also draw docs/gallery/realms-limiar-wolves.png (renders through tools/structures.py)

Writes only files of its own: data/noctis/structure/<id>.nbt, worldgen/structure|template_pool/<id>.json, tags/worldgen/biome/has_structure/<id>.json
and the set `limiar_packs`. The spacing and the exclusions are applied by tools/realms.py (which runs after tools/spacing.py). Idempotent.

The templates use the Limiar stone and wood (tools/limiar_blocks.py) with the werewolf decor of the Frostfang family (hide tents, pelt racks, totems,
bone piles, rune stones). Every prop stands on a full block, never on a slab or a stair (docs/TESTING.md: structure support rules).
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as S  # noqa: E402
import limiar_structures as LS  # noqa: E402  (importing builds nothing; it only registers review colours)
from nbtlib import Compound, String, Short  # noqa: E402

D, W, ROOT = S.D, S.W, S.ROOT
st, n = S.st, S.n
L, stairs, slab, spawn, scatter = LS.L, LS.stairs, LS.slab, LS.spawn, LS.scatter

S.COL[:0] = [('frost_tent', (150, 120, 90)), ('fur_block', (120, 96, 72)), ('bone_pile', (214, 206, 184)), ('frost_totem_pole', (110, 84, 64)),
             ('frost_wolf_statue', (150, 150, 160)), ('frost_rune_stone', (120, 150, 190)), ('bone_campfire', (230, 150, 60)), ('hide_drum', (160, 120, 80)),
             ('frost_pelt_rack', (140, 110, 80)), ('frost_drying_rack', (140, 110, 80)), ('frost_fur_pallet', (130, 100, 76)), ('ashen_fur_bedroll', (130, 100, 76)),
             ('frost_moon', (200, 215, 240)), ('bone_totem', (214, 206, 184)), ('sharpened_stake', (110, 84, 64)), ('frost_lamp_shroom', (120, 200, 190))]

BIOMES = {
    'pack_camp': ['pale_heath', 'shrine_downs', 'wraith_moors', 'silverwood', 'moon_pinewood', 'fang_thicket', 'rootfall', 'mist_grove'],
    'moon_shrine': ['wraith_moors', 'pale_heath', 'glass_cliffs', 'moon_pinewood', 'silverwood', 'mist_grove'],
    'wolf_den': ['wraith_moors', 'silverwood', 'glass_cliffs', 'rootfall', 'fang_thicket', 'moon_pinewood'],
}
SETS = {'limiar_packs': ([('pack_camp', 3), ('moon_shrine', 2), ('wolf_den', 2)], 52, 30, 71140010)}
G = 3


def prop(name, facing='north', **extra):
    return st(n(name), facing=facing, **extra)


def totem(t, x, z, facing, name='frost_totem_pole', y=None):
    y = G + 1 if y is None else y
    t.put(x, y, z, prop(name, facing, half='lower'))
    t.put(x, y + 1, z, prop(name, facing, half='upper'))


def ground_disc(t, c, r, rng, blocks, weights=None):
    for x in range(t.sx):
        for z in range(t.sz):
            if math.hypot(x - c, z - c) < r:
                t.put(x, G, z, rng.choice(blocks))


# ---------------------------------------------------------------- 1. pack camp
def anchor(t):
    """A stake stands on a full block or not at all (docs/TESTING.md, structure support rules): the ones over a gap are removed."""
    for (x, y, z), v in list(t.b.items()):
        if 'sharpened_stake' in str(v):
            under = t.b.get((x, y - 1, z))
            if under is None or 'air' in str(under) or 'stake' in str(under):
                del t.b[(x, y, z)]
    return t


def pack_camp():
    """A pack's camp: a ring of ghostwood stakes with a gate to the south, three hide tents, a fire of bone and log in the middle with the pack's totem
    behind it, drying racks, a drum, a kill cairn and the pack's cache. A spawner of young werewolves hides in the biggest tent."""
    t = S.T('pack_camp', 29, 13, 29, G, 4201)
    r = t.r
    c = 14
    t.terrain(n('gloam_loam'), n('gloam_loam'), n('gloamstone'), clear=10, mask=lambda x, z: math.hypot(x - c, z - c) < 13.6)
    ground_disc(t, c, 13.2, r, [L('gloam_loam'), L('gloam_loam'), L('gloam_loam'), L('pale_gravel'), L('gloam_peat'), L('cobbled_gloamstone')])
    # the stakes: ghostwood logs of uneven height, a gap for the gate in the south
    seen = set()
    for k in range(0, 360, 8):
        a = math.radians(k)
        x, z = round(c + 12.4 * math.cos(a)), round(c + 12.4 * math.sin(a))
        if (x, z) in seen or (z > c + 9 and abs(x - c) <= 3) or r.random() < .22:
            continue
        seen.add((x, z))
        top = r.choice([2, 3, 3, 4])
        for y in range(G + 1, G + 1 + top):
            t.put(x, y, z, L('ghostwood_log'))
        t.put(x, G + 1 + top, z, prop('sharpened_stake', 'north') if r.random() < .6 else None)
    # the gate: two tall posts with a totem on each side of the path
    for x in (c - 3, c + 3):
        for y in range(G + 1, G + 6):
            t.put(x, y, c + 12, L('ghostwood_log'))
        t.put(x, G + 6, c + 12, prop('bone_totem', 'south'))
    for z in range(c + 8, c + 14):
        for x in (c - 1, c, c + 1):
            t.put(x, G, z, L('pale_gravel'))
    # the fire pit: a ring of cobbled stone, a lit bone fire, four log seats
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            d = math.hypot(dx, dz)
            if d < 2.3:
                t.put(c + dx, G, c + dz, L('cobbled_gloamstone') if d > 1.2 else L('gloam_peat'))
    t.put(c, G + 1, c, prop('bone_campfire', 'north', lit='true'))
    for dx, dz, ax in ((-4, 0, 'z'), (4, 0, 'z'), (0, 4, 'x'), (0, -4, 'x')):
        t.put(c + dx, G + 1, c + dz, st(n('ghostwood_log'), axis=ax))
    # three tents of the pack: the A-frame of the Frostfang hide tent (pole, ridge, sloped hides), open at the short ends
    def tent(x0, z0, axis, chest=False, den=False):
        L_, hw = 3, 2
        for i in range(-L_, L_ + 1):
            for j in range(-hw, hw + 1):
                x, z = (x0 + i, z0 + j) if axis == 'x' else (x0 + j, z0 + i)
                t.put(x, G, z, L('fur_block') if abs(j) < 2 and abs(i) < L_ else L('gloam_loam'))
                for y in range(G + 1, G + 5):
                    t.put(x, y, z, 'air')
                if j == 0:
                    t.put(x, G + 4, z, prop('frost_tent_ridge', 'north' if axis == 'x' else 'east'))
                elif abs(j) == 1:
                    t.put(x, G + 3, z, prop('frost_tent_roof', ('north' if j < 0 else 'south') if axis == 'x' else ('west' if j < 0 else 'east')))
                elif abs(j) == 2:
                    t.put(x, G + 2, z, prop('frost_tent_roof', ('north' if j < 0 else 'south') if axis == 'x' else ('west' if j < 0 else 'east')))
            for j in (-hw, hw):
                if abs(i) == L_:
                    x, z = (x0 + i, z0 + j) if axis == 'x' else (x0 + j, z0 + i)
                    for h in (1, 2):
                        t.put(x, G + h, z, prop('frost_tent_pole', 'north'))
        # inside: bedding and a rack
        for i in (-1, 0, 1):
            x, z = (x0 + i, z0) if axis == 'x' else (x0, z0 + i)
            t.put(x, G + 1, z, prop('frost_fur_pallet', 'north' if axis == 'x' else 'east') if i != 0 else None)
        if chest:
            cx, cz = (x0 - 2, z0) if axis == 'x' else (x0, z0 - 2)
            t.chest(cx, G + 1, cz, 'dungeons/werewolf_den_common', 'east' if axis == 'x' else 'south')
        if den:
            sx_, sz_ = (x0 + 2, z0) if axis == 'x' else (x0, z0 + 2)
            spawn(t, sx_, G + 1, sz_, 'young_werewolf', count=3, nearby=5)
    tent(c - 8, c - 5, 'x', chest=True)
    tent(c + 7, c - 6, 'z', den=True)
    tent(c - 6, c + 6, 'z')
    # the pack's totem behind the fire, a wolf statue on each side
    totem(t, c, c - 9, 'south')
    for dx in (-3, 3):
        t.put(c + dx, G, c - 9, L('chiseled_gloamstone'))
        totem(t, c + dx, c - 9, 'south', 'frost_wolf_statue', G + 1)
    # camp craft: drying racks, the drum, a pelt rack, a rune stone, bones
    t.put(c + 8, G + 1, c + 4, prop('frost_drying_rack', 'west'))
    t.put(c + 8, G + 1, c + 6, prop('frost_drying_rack', 'west'))
    t.put(c + 3, G + 1, c + 2, prop('hide_drum', 'north'))
    t.put(c - 3, G + 1, c + 8, prop('frost_pelt_rack', 'south'))
    t.put(c + 4, G + 1, c + 9, prop('frost_rune_stone', 'north', lit='true'))
    for x, z in ((c - 7, c - 1), (c + 2, c - 6), (c - 3, c + 3), (c + 6, c + 1), (c - 10, c + 2)):
        t.put(x, G + 1, z, prop('bone_pile', r.choice(['north', 'east', 'south', 'west'])))
    # a kill cairn of cobbled stone with a head on a pike
    t.put(c + 10, G + 1, c - 2, L('cobbled_gloamstone'))
    t.put(c + 10, G + 2, c - 2, L('cobbled_gloamstone'))
    t.put(c + 10, G + 3, c - 2, prop('werewolf_head_pike', 'west'))
    # bales of fur stacked by the biggest tent, glow shrooms for the night watch, a second hide drum by the fire
    for dx, dz, hh in ((6, 9, 2), (7, 9, 1), (6, 10, 1)):
        for y in range(G + 1, G + 1 + hh):
            t.put(c + dx, y, c + dz, L('fur_block'))
    for dx, dz in ((-6, -2), (5, 5), (-9, 4), (9, -4), (0, 7)):
        t.put(c + dx, G + 1, c + dz, prop('frost_lamp_shroom', 'north'))
    t.put(c - 3, G + 1, c - 2, prop('hide_drum', 'east'))
    scatter(t, [(x, z) for x in range(29) for z in range(29) if 8 < math.hypot(x - c, z - c) < 12], [L('mist_moss'), L('silverbloom'), L('wisp_reed')], 10, G + 1)
    return anchor(t)


# ---------------------------------------------------------------- 2. moon shrine
def moon_shrine():
    """Where the packs howl: a round platform of gloamstone on three steps, a ring of eight standing stones with moon runes, a tall obelisk in the middle
    capped with a moon, two wolf statues facing it, four braziers and a cache in the plinth. The old liturgy of the borderland, kept by wolves."""
    t = S.T('moon_shrine', 25, 17, 25, G, 4202)
    r = t.r
    c = 12
    t.terrain(n('silverwood_duff'), n('gloam_loam'), n('gloamstone'), clear=14, mask=lambda x, z: math.hypot(x - c, z - c) < 12.4)
    for x in range(25):
        for z in range(25):
            d = math.hypot(x - c, z - c)
            if d < 7.8:
                t.put(x, G, z, L('polished_gloamstone') if d < 5.2 else L('gloamstone_bricks'))
            elif d < 9.4:
                t.put(x, G, z, L('cobbled_gloamstone') if r.random() < .55 else L('gloamstone_bricks'))
            elif d < 11.4:
                t.put(x, G, z, r.choice([L('pale_gravel'), L('cobbled_gloamstone'), L('silverwood_duff')]))
    for x in range(25):                                # the stair from the south: three treads
        for z in range(c + 7, c + 11):
            if abs(x - c) <= 2:
                t.put(x, G, z, stairs('polished_gloamstone', 'north') if z < c + 10 else L('polished_gloamstone'))
    # the ring of eight standing stones, each a different height, a moon rune at the foot
    for k in range(8):
        a = math.radians(k * 45 + 22.5)
        x, z = round(c + 6.3 * math.cos(a)), round(c + 6.3 * math.sin(a))
        h = (4, 5, 3, 5, 4, 6, 3, 5)[k]
        t.put(x, G + 1, z, L('chiseled_gloamstone'))
        for y in range(G + 2, G + 1 + h):
            t.put(x, y, z, L('cobbled_gloamstone') if y % 2 else L('polished_gloamstone'))
        t.put(x, G + 1 + h, z, L('spirit_lamp') if k % 2 == 0 else L('polished_gloamstone'))
    for k in range(8):                                 # the runes in front of the stones
        a = math.radians(k * 45 + 22.5)
        x, z = round(c + 4.6 * math.cos(a)), round(c + 4.6 * math.sin(a))
        face = 'north' if abs(z - c) > abs(x - c) and z > c else 'south' if abs(z - c) > abs(x - c) else 'west' if x > c else 'east'
        t.put(x, G + 1, z, prop('frost_rune_stone', face, lit='true'))
    # the obelisk: a plinth, a tall column of polished stone, the moon on top
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            t.put(c + dx, G + 1, c + dz, L('chiseled_gloamstone'))
    for y in range(G + 2, G + 10):
        t.put(c, y, c, L('polished_gloamstone') if y < G + 9 else L('chiseled_gloamstone'))
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for y in range(G + 2, G + 5):
            t.put(c + dx, y, c + dz, L('cobbled_gloamstone') if y == G + 2 else None)
    t.put(c, G + 10, c, L('spirit_lamp'))
    t.put(c, G + 11, c, prop('frost_moon', 'south'))
    # two wolf statues at the foot of the stair, braziers on the diagonals, the cache sunk into the plinth
    for dx in (-3, 3):
        t.put(c + dx, G + 1, c + 4, L('chiseled_gloamstone'))
        totem(t, c + dx, c + 4, 'north', 'frost_wolf_statue', G + 2)
    for dx, dz in ((-4, -4), (4, -4)):
        t.put(c + dx, G + 1, c + dz, L('gloamstone_bricks'))
        t.put(c + dx, G + 2, c + dz, prop('frost_brazier', 'north'))
    t.chest(c, G + 1, c - 3, 'dungeons/werewolf_den_rich', 'south')
    spawn(t, c + 3, G + 1, c - 2, 'scarred_werewolf', count=1, nearby=2)
    # planters of moon flowers on the diagonals, pikes with the heads of rivals at the stair, offerings of bone round the plinth
    for dx, dz in ((-5, 2), (5, 2), (-2, -5), (2, -5)):
        t.put(c + dx, G + 1, c + dz, L('gloamstone_bricks'))
        t.put(c + dx, G + 2, c + dz, L('spirit_lantern') if (dx + dz) % 2 else L('silverbloom'))
    for dx in (-2, 2):
        t.put(c + dx, G + 1, c + 9, L('cobbled_gloamstone'))
        t.put(c + dx, G + 2, c + 9, prop('werewolf_head_pike', 'south'))
    for dx, dz in ((-2, 2), (2, 2), (0, 2)):
        t.put(c + dx, G + 1, c + dz, prop('bone_pile', r.choice(['north', 'east', 'south', 'west'])))
    scatter(t, [(x, z) for x in range(25) for z in range(25) if 8 < math.hypot(x - c, z - c) < 11.6], [L('silverbloom'), L('mist_moss'), L('wisp_reed'), L('glow_caps')], 9, G + 1)
    return anchor(t)


# ---------------------------------------------------------------- 3. wolf den
def wolf_den():
    """A den under a hill of heather and stone: a dome of cobbled gloamstone and turf with a low mouth to the south, a chamber inside with a floor of fur,
    bones, a cache, and the spawner of the wild ones; a totem and a kill cairn stand at the mouth."""
    t = S.T('wolf_den', 27, 15, 27, G, 4203)
    r = t.r
    c = 13
    t.terrain(n('silverwood_duff'), n('gloam_loam'), n('gloamstone'), clear=12, mask=lambda x, z: math.hypot(x - c, z - c) < 13)
    # the hill: a half-ellipsoid, outer skin of turf and cobbled stone, hollow chamber (radius 5, height 4), mouth tunnel to the south
    for x in range(27):
        for z in range(27):
            for y in range(G, G + 9):
                d = math.sqrt(((x - c) / 11.5) ** 2 + ((y - G) / 8.0) ** 2 + ((z - c) / 11.5) ** 2)
                if d < 1.0:
                    k = r.choice([L('cobbled_gloamstone'), L('cobbled_gloamstone'), L('gloamstone'), L('gloam_loam'), L('gloam_peat')])
                    t.put(x, y, z, k)
    # cap the hill with turf where air lies above
    for x in range(27):
        for z in range(27):
            for y in range(G + 8, G - 1, -1):
                if t.at(x, y, z) not in (None, 'air') and t.at(x, y + 1, z) in (None, 'air'):
                    if y > G:
                        t.put(x, y, z, r.choice([L('silverwood_duff'), L('silverwood_duff'), L('heather_turf'), L('cobbled_gloamstone')]))
                    break
    # the chamber
    for x in range(27):
        for z in range(27):
            d = math.hypot(x - c, z - c)
            if d < 5.6:
                t.put(x, G, z, L('fur_block') if d < 4.2 else L('gloam_peat'))
                for y in range(G + 1, G + 5 - (1 if d > 4.2 else 0) - (1 if d > 5 else 0)):
                    t.put(x, y, z, 'air')
    for x in range(c - 1, c + 2):                      # the mouth tunnel, three wide, three high
        for z in range(c + 5, c + 13):
            t.put(x, G, z, L('pale_gravel') if z > c + 8 else L('gloam_peat'))
            for y in range(G + 1, G + 4):
                t.put(x, y, z, 'air')
    # bedding, bones, light, loot
    for dx, dz in ((-3, -2), (-2, 2), (3, 1), (2, -3)):
        t.put(c + dx, G + 1, c + dz, prop('frost_fur_pallet', r.choice(['north', 'east', 'south', 'west'])))
    for dx, dz in ((0, 3), (-4, 0), (4, -1), (1, -4), (-2, -4), (3, 3)):
        t.put(c + dx, G + 1, c + dz, prop('bone_pile', r.choice(['north', 'east', 'south', 'west'])))
    t.put(c, G + 1, c, prop('bone_campfire', 'north', lit='false'))
    t.put(c - 4, G + 1, c + 3, prop('frost_lamp_shroom', 'north'))
    t.put(c + 4, G + 1, c + 2, prop('frost_lamp_shroom', 'north'))
    t.chest(c, G + 1, c - 4, 'dungeons/werewolf_den_rich', 'south')
    spawn(t, c + 3, G + 1, c - 3, 'wild_werewolf', count=2, nearby=4, rng=16)
    # the larder: an alcove cut into the west wall, with drying racks, pelts and a cache
    for x in range(c - 9, c - 5):
        for z in range(c - 2, c + 3):
            t.put(x, G, z, L('gloam_peat'))
            for y in range(G + 1, G + 4):
                t.put(x, y, z, 'air')
    t.put(c - 9, G + 1, c, prop('frost_drying_rack', 'east'))
    t.put(c - 9, G + 1, c - 2, prop('frost_pelt_rack', 'east'))
    t.put(c - 9, G + 1, c + 2, prop('frost_drying_rack', 'east'))
    t.chest(c - 8, G + 1, c + 2, 'dungeons/werewolf_den_common', 'north')
    t.put(c - 7, G + 1, c - 2, prop('bone_pile', 'east'))
    t.put(c - 8, G + 1, c - 2, prop('frost_lamp_shroom', 'north'))
    # a skull of a rival on a block of stone by each side of the chamber, bones on the floor, moon vines hanging from the roof
    for dx, dz in ((-5, -1), (5, 0)):
        t.put(c + dx, G + 1, c + dz, L('cobbled_gloamstone'))
        t.put(c + dx, G + 2, c + dz, prop('wolf_skull_trophy', 'east' if dx < 0 else 'west'))
    for dx, dz in ((-2, 1), (2, -2), (1, 2)):
        t.put(c + dx, G + 1, c + dz, prop('bone_pile', r.choice(['north', 'east', 'south', 'west'])))
    for dx, dz in ((-3, -3), (3, -3), (-3, 3), (3, 3), (0, -3), (-1, 3), (2, 0), (-2, 0)):
        if math.hypot(dx, dz) < 4.0:
            t.put(c + dx, G + 4, c + dz, L('moon_vine'))
    # standing stones and a cairn on the crown, so that the mound is a place and not a pile
    for dx, dz, h in ((-4, -3, 4), (3, -4, 3), (5, 2, 3), (-5, 3, 2)):
        top = G + 8
        while top > G and t.at(c + dx, top, c + dz) in (None, 'air'):
            top -= 1
        for y in range(top + 1, top + 1 + h):
            t.put(c + dx, y, c + dz, L('cobbled_gloamstone') if y % 2 else L('polished_gloamstone'))
    # at the mouth: the totem, a kill cairn and two stakes
    totem(t, c - 3, c + 11, 'south')
    t.put(c + 3, G + 1, c + 11, L('cobbled_gloamstone'))
    t.put(c + 3, G + 2, c + 11, prop('wolf_skull_trophy', 'south'))
    for dx in (-2, 2):
        t.put(c + dx, G + 1, c + 13, prop('sharpened_stake', 'north'))
    return anchor(t)


# ---------------------------------------------------------------- data
BUILDERS = [pack_camp, moon_shrine, wolf_den]
TERRAIN = {'pack_camp': 'beard_box', 'moon_shrine': 'beard_box', 'wolf_den': 'beard_box'}


def write_data(name, t):
    S.put_json(D / 'tags/worldgen/biome/has_structure' / (name + '.json'), {'values': [{'id': 'noctis:' + b, 'required': False} for b in BIOMES[name]]})
    S.put_json(W / 'structure' / (name + '.json'), {
        'type': 'minecraft:jigsaw', 'biomes': '#noctis:has_structure/' + name, 'max_distance_from_center': 80, 'size': 1, 'spawn_overrides': {},
        'start_pool': n(name), 'step': 'surface_structures', 'terrain_adaptation': TERRAIN[name], 'use_expansion_hack': False,
        'start_height': {'absolute': -1 - t.G}, 'project_start_to_heightmap': 'WORLD_SURFACE_WG'})
    S.put_json(W / 'template_pool' / (name + '.json'), {'name': n(name), 'fallback': 'minecraft:empty', 'elements': [
        {'weight': 1, 'element': {'element_type': 'minecraft:single_pool_element', 'location': n(name), 'processors': 'minecraft:empty', 'projection': 'rigid'}}]})


def write_sets():
    for key, (members, spacing, sep, salt) in SETS.items():
        S.put_json(W / 'structure_set' / (key + '.json'), {
            'structures': [{'structure': n(m), 'weight': w} for m, w in members],
            'placement': {'type': 'noctis:spread', 'spacing': spacing, 'separation': sep, 'salt': salt}})


def main(sheet=False):
    tiles = []
    for fn in BUILDERS:
        t = fn()
        size, count = t.save()
        for e in LS.validate(t)[:20]:
            print('  INVALID', t.id, e)
        write_data(t.id, t)
        tiles.append((t, S.review(t, (t.G + 2, t.G + 6))))
        print(f'{t.id:14s} size={size} blocks={count}', flush=True)
    write_sets()
    if sheet:
        from PIL import Image
        imgs = [im.convert('RGB') for _, im in tiles]
        w, h = max(i.width for i in imgs), max(i.height for i in imgs)
        out = Image.new('RGB', (w * len(imgs), h), (18, 16, 24))
        for k, im in enumerate(imgs):
            out.paste(im, (k * w, 0))
        out.thumbnail((3000, 3000))
        p = ROOT / 'docs/gallery/realms-limiar-wolves.png'
        out.save(p)
        print('sheet', p, out.size)
    if S._unknown:
        print('unknown render colours:', sorted(S._unknown))


if __name__ == '__main__':
    main('--sheet' in sys.argv)
