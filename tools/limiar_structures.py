"""The sparse structures of the Limiar (docs/LIMIAR.md): ferry landing, mirror shrine, wraith ruin and the Sovereign dais.

    python tools/limiar_structures.py            build the four templates, write data, loot, biome tags and the three structure sets
    python tools/limiar_structures.py --sheet    also draw docs/gallery/limiar-structures-0.3.png (renders through tools/structures.py)

Writes only files of its own: data/noctis/structure/<id>.nbt, worldgen/structure|template_pool/<id>.json, tags/worldgen/biome/has_structure/<id>.json,
loot_table/chests/<id>.json and the structure sets limiar_dais, limiar_sanctuaries and limiar_sites. The chapel and the stone circle (capela, circulo, the
Seal sites) keep their templates; only their `biomes` and their set change here. Idempotent. Spacing and exclusions are applied by tools/spacing.py.

The templates use the Limiar blocks (tools/limiar_blocks.py, br.noctis.Limiar). They are built with the template class of tools/structures.py.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as S  # noqa: E402  (the template class T, state helpers and the renderer; importing builds nothing)
from nbtlib import Compound, String, Short  # noqa: E402

D, W, ROOT = S.D, S.W, S.ROOT
st, n = S.st, S.n

# ---------------------------------------------------------------- biomes and sets
BIOMES = {
    'vigil_chapel': ['pale_heath', 'shrine_downs', 'silverwood', 'moon_pinewood'],
    'moon_circle': ['shrine_downs', 'wraith_moors', 'pale_heath'],
    'ferry_landing': ['mirror_shallows', 'gloam_marsh', 'spirit_fen'],
    'mirror_shrine': ['shrine_downs', 'pale_heath', 'silverwood', 'spirit_fen', 'mist_grove'],
    'wraith_ruin': ['wraith_moors', 'glass_cliffs', 'pale_heath', 'fang_thicket'],
    'sovereign_dais': ['pale_heath', 'shrine_downs', 'wraith_moors'],
}
# set -> (members with weights, spacing, separation, salt). Spacing is in chunks; tools/spacing.py ranks the sets and adds the exclusions.
SETS = {
    'limiar_dais': ([('sovereign_dais', 1)], 108, 72, 71140001),
    'limiar_sanctuaries': ([('vigil_chapel', 1), ('moon_circle', 1)], 66, 42, 71140002),
    'limiar_sites': ([('ferry_landing', 2), ('mirror_shrine', 2), ('wraith_ruin', 2)], 84, 56, 71140003),
}

# ---------------------------------------------------------------- colours for the review renders
S.COL[:0] = [
    ('ghostwood_leaves', (120, 150, 170)), ('ghostwood_planks', (150, 160, 170)), ('ghostwood', (125, 135, 150)), ('gloamstone_brick', (86, 92, 118)),
    ('chiseled_gloamstone', (100, 106, 132)), ('polished_gloamstone', (104, 110, 136)), ('gloamstone', (92, 98, 124)), ('twilight_sod', (70, 110, 120)),
    ('gloam_loam', (84, 76, 98)), ('pale_gravel', (150, 152, 160)), ('mirror_sand', (196, 200, 214)), ('mirror_glass', (170, 205, 235)),
    ('mirror_monolith', (150, 190, 225)), ('spirit_lamp', (190, 235, 245)), ('silverbloom', (200, 220, 245)), ('wisp_reed', (120, 170, 160)),
    ('spirit_lantern', (150, 235, 220)), ('mist_moss', (110, 150, 150)), ('glow_caps', (120, 220, 200)), ('pact_altar', (160, 25, 70)),
]


def L(k, **p):
    return st(n(k), **p) if p else n(k)


def stairs(base, facing, half='bottom'):
    return st(n(base + '_stairs'), facing=facing, half=half)


def slab(base, kind='bottom'):
    return st(n(base + '_slab'), type=kind)


def log(axis='y', stripped=False):
    return st(n(('stripped_' if stripped else '') + 'ghostwood_log'), axis=axis)


def spawn(t, x, y, z, mob, count=2, nearby=4, rng=14):
    """A spawner of a Noctis creature, with the settings of the other mod spawners (see bjorn_longship)."""
    t.put(x, y, z, 'spawner')
    t.tiles[(x, y, z)] = Compound(id=String('minecraft:mob_spawner'), SpawnData=Compound(entity=Compound(id=String(n(mob)))),
                                  Delay=Short(20), MinSpawnDelay=Short(400), MaxSpawnDelay=Short(900), SpawnCount=Short(count),
                                  MaxNearbyEntities=Short(nearby), RequiredPlayerRange=Short(rng), SpawnRange=Short(4))


def disc(t, cx, cz, r, y, block, inner=0.0):
    for x in range(t.sx):
        for z in range(t.sz):
            d = math.hypot(x - cx, z - cz)
            if inner <= d < r:
                t.put(x, y, z, block)


def scatter(t, cells, blocks, count, y):
    """Plants and moss on free floor cells, deterministic through t.r."""
    cells = list(cells)
    t.r.shuffle(cells)
    k = 0
    for x, z in cells:
        if k >= count:
            break
        if t.at(x, y, z) in (None, 'air') and t.at(x, y - 1, z) not in (None, 'air', 'water'):
            t.put(x, y, z, t.r.choice(blocks))
            k += 1


# ---------------------------------------------------------------- 1. mirror shrine
def mirror_shrine():
    """A round plaza of gloamstone round a standing mirror monolith, a pool of still water in front of it, four wall posts with lamps."""
    G = 3
    t = S.T('mirror_shrine', 17, 13, 17, G, 4101)
    r = t.r
    c = 8
    t.terrain(n('twilight_sod'), n('gloam_loam'), n('gloamstone'), clear=10, mask=lambda x, z: math.hypot(x - c, z - c) < 8.6)
    for x in range(17):
        for z in range(17):
            d = math.hypot(x - c, z - c)
            if d >= 7.6:
                continue
            if d > 6.4:
                t.put(x, G, z, L('gloamstone_bricks') if r.random() > .35 else L('cobbled_gloamstone'))
            elif d > 4.4:
                t.put(x, G, z, L('polished_gloamstone') if (x + z) % 2 else L('gloamstone_bricks'))
            else:
                t.put(x, G, z, L('polished_gloamstone'))
    # the monolith on a chiseled plinth, facing south onto the pool
    t.put(c, G + 1, c - 2, L('chiseled_gloamstone'))
    for dy in (2, 3, 4):
        t.put(c, G + dy, c - 2, L('mirror_monolith', facing='south'))
    t.put(c, G + 5, c - 2, slab('gloamstone_bricks'))
    for dx in (-1, 1):
        t.put(c + dx, G + 1, c - 2, stairs('polished_gloamstone', 'east' if dx < 0 else 'west'))
    # the pool: mirror glass bed under still water, rimmed by polished slabs
    for x in range(c - 2, c + 3):
        for z in range(c, c + 4):
            t.put(x, G, z, 'water|level=0')
            t.put(x, G - 1, z, L('mirror_glass'))
    for x in range(c - 3, c + 4):
        for z in range(c - 1, c + 5):
            if abs(x - c) == 3 or z in (c - 1, c + 4):
                if t.at(x, G, z) not in ('water|level=0',) and math.hypot(x - c, z - c) < 7.6:
                    t.put(x, G, z, L('polished_gloamstone'))
                    t.put(x, G + 1, z, slab('polished_gloamstone') if (x + z) % 2 else None)
    # four wall posts with lamps on the diagonals
    for sx_, sz_ in ((-5, -5), (5, -5), (-5, 5), (5, 5)):
        x, z = c + sx_, c + sz_
        t.put(x, G + 1, z, L('gloamstone_bricks_wall'))
        t.put(x, G + 2, z, L('gloamstone_bricks_wall'))
        t.put(x, G + 3, z, L('spirit_lamp'))
    # plants round the rim, moss on the cracks
    ring = [(x, z) for x in range(17) for z in range(17) if 6.6 < math.hypot(x - c, z - c) < 8.3]
    scatter(t, ring, [L('silverbloom'), L('wisp_reed'), L('mist_moss'), L('glow_caps')], 11, G + 1)
    # the offering chest in a niche behind the monolith, the spawner on a plinth to the south-west
    t.put(c, G + 1, c - 4, L('gloamstone_bricks'))
    t.chest(c + 3, G + 1, c - 4, 'mirror_shrine', 'south')
    t.put(c + 2, G + 1, c - 4, L('gloamstone_bricks_wall'))
    t.put(c + 4, G + 1, c - 4, L('gloamstone_bricks_wall'))
    t.put(c - 4, G + 1, c + 2, L('chiseled_gloamstone'))
    spawn(t, c - 4, G + 2, c + 2, 'mirror_double')
    return t


# ---------------------------------------------------------------- 2. wraith ruin
def wraith_ruin():
    """A roofless nave of cracked gloamstone with broken pillars, an apse arch, moss and a fallen beam, and the stump of a bridge arch to the east."""
    G = 3
    t = S.T('wraith_ruin', 25, 13, 13, G, 4102)
    r = t.r
    t.terrain(n('gloam_loam'), n('gloam_loam'), n('gloamstone'), clear=10, mask=lambda x, z: x < 15 or 4 <= z <= 8)
    for x in range(1, 14):
        for z in range(1, 12):
            t.put(x, G, z, r.choice([L('gloamstone_bricks'), L('gloamstone_bricks'), L('cobbled_gloamstone'), L('pale_gravel'), L('polished_gloamstone')]))
    # the walls (x 1..13, z 1..11), ragged
    for x in range(1, 14):
        for z in (1, 11):
            for y in range(G + 1, G + 6):
                t.put(x, y, z, L('gloamstone_bricks') if r.random() > .12 else L('cobbled_gloamstone'))
    for z in range(1, 12):
        for x in (1,):
            for y in range(G + 1, G + 7):
                t.put(x, y, z, L('gloamstone_bricks') if r.random() > .12 else L('cobbled_gloamstone'))
    for z in range(1, 12):
        for y in range(G + 1, G + 4):
            t.put(13, y, z, L('gloamstone_bricks') if r.random() > .2 else L('cobbled_gloamstone'))
    # lancet openings in the long walls
    for x in (4, 7, 10):
        for z in (1, 11):
            for y in (G + 2, G + 3, G + 4):
                t.put(x, y, z, 'air')
            t.put(x, G + 5, z, stairs('gloamstone_bricks', 'south' if z == 1 else 'north', 'top'))
    # the west gable and an apse arch in it
    for y in (G + 1, G + 2, G + 3):
        t.put(1, y, 5, 'air')
        t.put(1, y, 6, 'air')
        t.put(1, y, 7, 'air')
    t.put(1, G + 4, 5, stairs('gloamstone_bricks', 'east', 'top'))
    t.put(1, G + 4, 7, stairs('gloamstone_bricks', 'east', 'top'))
    t.put(1, G + 4, 6, L('chiseled_gloamstone'))
    # broken pillars
    for x in (4, 7, 10):
        for z in (4, 8):
            h = r.randint(1, 5)
            for y in range(G + 1, G + 1 + h):
                t.put(x, y, z, L('gloamstone_bricks') if y < G + h else L('chiseled_gloamstone'))
            if h < 3:
                t.put(x, G + 1 + h, z, slab('gloamstone_bricks', 'bottom'))
    # knock holes into the top of everything, as a ruin
    S.ruin(t, 1, G + 3, 1, 13, G + 6, 11, .8, keep=lambda x, y, z: y <= G + 3)
    # altar block and the chest at the apse, a fallen ghostwood beam across the nave, moss and webs
    t.put(2, G + 1, 6, L('polished_gloamstone'))
    t.put(2, G + 2, 6, L('chiseled_gloamstone'))
    t.chest(3, G + 1, 6, 'wraith_ruin', 'east')
    for x in range(5, 11):
        t.put(x, G + 1, 6, log('x'))
    t.put(11, G + 1, 6, log('x', True))
    t.put(5, G + 2, 6, L('ghostwood_slab'))
    floor = [(x, z) for x in range(2, 13) for z in range(2, 11)]
    scatter(t, floor, [L('mist_moss')], 16, G + 1)
    scatter(t, floor, [L('glow_caps'), L('wisp_reed'), L('silverbloom')], 6, G + 1)
    scatter(t, floor, ['cobweb'], 4, G + 1)
    t.put(12, G + 1, 2, S.lantern(False, True))
    t.put(2, G + 1, 10, S.lantern(False, True))
    spawn(t, 9, G + 1, 9, 'wailing_spirit', 2, 3, 14)
    # the stump of a bridge: two piers and a half arch reaching east over a dry cut
    for z in (4, 8):
        for y in range(G + 1, G + 6):
            t.put(18, y, z, L('gloamstone_bricks'))
    for x in range(14, 19):
        for z in range(4, 9):
            t.put(x, G, z, L('gloamstone_bricks') if r.random() > .25 else L('cobbled_gloamstone'))
    for x in range(14, 19):
        for z in (4, 8):
            t.put(x, G + 1, z, L('gloamstone_bricks_wall') if x < 18 else L('gloamstone_bricks'))
    for i, x in enumerate(range(19, 23)):
        for z in range(4, 9):
            y = G + 5 - (0 if i < 2 else i - 1)
            t.put(x, y, z, L('gloamstone_bricks') if r.random() > .2 else L('cobbled_gloamstone'))
        t.put(x, G + 4 - (0 if i < 2 else i - 1), 4, stairs('gloamstone_bricks', 'south', 'top'))
    t.put(19, G + 6, 4, L('gloamstone_bricks_wall'))
    t.put(19, G + 6, 8, L('gloamstone_bricks_wall'))
    return t


# ---------------------------------------------------------------- 3. sovereign dais
def sovereign_dais():
    """Concentric rings of gloamstone round the Pact Altar, open sky above, four lamp pillars, a ritual chest on the north rim."""
    G = 3
    t = S.T('sovereign_dais', 33, 14, 33, G, 4103)
    r = t.r
    c = 16
    t.terrain(n('twilight_sod'), n('gloam_loam'), n('gloamstone'), clear=12, mask=lambda x, z: math.hypot(x - c, z - c) < 15.4)
    for x in range(33):
        for z in range(33):
            d = math.hypot(x - c, z - c)
            if d >= 14.6:
                continue
            ang = math.degrees(math.atan2(z - c, x - c)) % 360
            spoke = min(ang % 45, 45 - ang % 45) < 4.5
            if d < 2.6:
                b = L('polished_gloamstone')
            elif d < 3.6:
                b = L('chiseled_gloamstone')
            elif d < 6.6:
                b = L('gloamstone_bricks') if not spoke else L('polished_gloamstone')
            elif d < 7.6:
                b = L('mirror_sand') if not spoke else L('chiseled_gloamstone')
            elif d < 11.6:
                b = L('polished_gloamstone') if not spoke else L('gloamstone_bricks')
            elif d < 12.6:
                b = L('chiseled_gloamstone') if spoke else L('gloamstone_bricks')
            elif d < 13.6:
                b = L('gloamstone_bricks') if r.random() > .15 else L('cobbled_gloamstone')
            else:
                b = None
            if b:
                t.put(x, G, z, b)
            elif d < 14.6:
                dx, dz = x - c, z - c
                face = ('west' if dx > 0 else 'east') if abs(dx) > abs(dz) else ('north' if dz > 0 else 'south')
                t.put(x, G, z, stairs('cobbled_gloamstone', face))
    t.put(c, G + 1, c, n('pact_altar'))
    # eight small obelisks on the spoke ring: a brick post and a silverbloom-free lantern
    for k in range(8):
        a = math.radians(k * 45)
        x, z = round(c + 9.5 * math.cos(a)), round(c + 9.5 * math.sin(a))
        t.put(x, G + 1, z, L('gloamstone_bricks_wall'))
        t.put(x, G + 2, z, S.lantern(False, True) if k % 2 else L('spirit_lamp'))
    # four tall lamp pillars on the diagonals of the outer ring
    for sx_, sz_ in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        x, z = c + sx_ * 9, c + sz_ * 9
        t.put(x, G + 1, z, L('chiseled_gloamstone'))
        for y in (G + 2, G + 3, G + 4, G + 5):
            t.put(x, y, z, L('polished_gloamstone'))
        t.put(x, G + 6, z, slab('gloamstone_bricks', 'bottom'))
        t.put(x, G + 7, z, L('spirit_lamp'))
    # the ritual chest on the north rim between two wall posts
    t.chest(c, G + 1, c - 12, 'sovereign_dais', 'south')
    for dx in (-1, 1):
        t.put(c + dx, G + 1, c - 12, L('gloamstone_bricks_wall'))
        t.put(c + dx, G + 2, c - 12, L('gloamstone_bricks_wall'))
    t.put(c, G + 2, c - 12, slab('gloamstone_bricks', 'bottom'))
    t.put(c, G + 3, c - 12, 'air')
    # a little growth in the seams of the outer ring
    ring = [(x, z) for x in range(33) for z in range(33) if 13.0 < math.hypot(x - c, z - c) < 14.2]
    scatter(t, ring, [L('silverbloom'), L('wisp_reed'), L('mist_moss')], 14, G + 1)
    return t


# ---------------------------------------------------------------- 4. ferry landing
def ferry_landing():
    """A ghostwood jetty on stilts running east into the water from a ferryman's hut on a bank, lamp posts along it and a ferry moored on the south side."""
    G = 7
    t = S.T('ferry_landing', 36, 16, 17, G, 4104)
    r = t.r
    d0 = G + 1                                           # deck height: one block over the water line
    # the bank under the hut
    t.terrain(n('mirror_sand'), n('mirror_sand'), n('gloamstone'), clear=9, mask=lambda x, z: x <= 9 and 2 <= z <= 14)
    for x in range(0, 10):
        for z in range(2, 15):
            if x == 9 or z in (2, 14):
                t.put(x, G, z, n('pale_gravel'))
    # stilts and the deck, z 6..10, x 8..33
    for x in range(8, 34):
        for z in range(6, 11):
            t.put(x, d0, z, L('ghostwood_planks') if (x + z) % 5 else L('stripped_ghostwood_log', axis='x'))
    for x in range(10, 34, 4):
        for z in (6, 10):
            for y in range(1, d0):
                t.put(x, y, z, log())
            t.put(x, d0, z, log())
    # rails and lamp posts
    for x in range(8, 34):
        for z in (6, 10):
            if z == 10 and 20 <= x <= 26:
                continue                                  # the boarding gap
            t.put(x, d0 + 1, z, L('ghostwood_fence'))
    for x in range(10, 34, 8):
        for z in (6, 10):
            t.put(x, d0 + 1, z, L('ghostwood_fence'))
            t.put(x, d0 + 2, z, L('ghostwood_fence'))
            t.put(x, d0 + 3, z, S.lantern(False, True) if (x // 8) % 2 else S.lantern(False))
    t.put(33, d0 + 1, 8, L('ghostwood_fence'))
    t.put(33, d0 + 2, 8, L('ghostwood_fence'))
    t.put(33, d0 + 3, 8, L('spirit_lamp'))
    # the hut: floor at deck height, walls h+1..h+4, gable roof along x with the ridge at z=8
    h = d0
    for x in range(0, 8):
        for z in range(3, 14):
            t.put(x, h, z, L('ghostwood_planks'))
    for y in range(h + 1, h + 5):
        for x in range(0, 8):
            for z in (3, 13):
                t.put(x, y, z, L('ghostwood_planks'))
        for z in range(3, 14):
            for x in (0, 7):
                t.put(x, y, z, L('ghostwood_planks'))
        for x, z in ((0, 3), (7, 3), (0, 13), (7, 13)):
            t.put(x, y, z, log())
    for x in (3, 4):                                      # window panes in the long walls
        for z in (3, 13):
            t.put(x, h + 3, z, L('mirror_glass_pane'))
    t.put(7, h + 1, 8, st(n('ghostwood_door'), facing='east', half='lower', hinge='left', open=False))
    t.put(7, h + 2, 8, st(n('ghostwood_door'), facing='east', half='upper', hinge='left', open=False))
    for k in range(5):
        for x in range(-1, 9):
            t.put(x, h + 5 + k, 3 + k, stairs('ghostwood', 'south'))
            t.put(x, h + 5 + k, 13 - k, stairs('ghostwood', 'north'))
    for x in range(-1, 9):
        t.put(x, h + 9, 8, L('ghostwood_planks'))
        t.put(x, h + 10, 8, slab('ghostwood'))
    for x in (0, 7):                                      # the gable ends, filled up to the roof
        for z in range(4, 13):
            for y in range(h + 5, h + 5 + min(z - 3, 13 - z)):
                t.put(x, y, z, L('ghostwood_planks'))
    for x in range(1, 7):                                 # inside: a table, a barrel, the chest, straw, light
        for z in range(4, 13):
            for y in range(h + 1, h + 5):
                t.put(x, y, z, 'air')
    t.chest(1, h + 1, 12, 'ferry_landing', 'east')
    t.put(1, h + 1, 11, st('barrel', facing='up'))
    t.put(1, h + 1, 4, 'hay_block|axis=y')
    t.put(2, h + 1, 4, 'hay_block|axis=y')
    t.put(4, h + 1, 8, L('ghostwood_fence'))
    t.put(4, h + 2, 8, L('ghostwood_pressure_plate'))
    t.put(3, h + 1, 8, stairs('ghostwood', 'east'))
    t.put(5, h + 1, 8, stairs('ghostwood', 'west'))
    t.put(4, h + 4, 6, S.lantern(True, True))
    t.put(6, h + 1, 12, 'candle|candles=3,lit=true')
    # the ferry: a hull of ghostwood on the south side of the pier, a mast and a hanging lantern
    cx = 23
    for x in range(cx - 5, cx + 6):
        for z in range(11, 16):
            dx, dz = (x - cx) / 5.6, (z - 13) / 2.8
            if dx * dx + dz * dz <= 1:
                t.put(x, G, z, L('ghostwood_planks'))
                if dx * dx + dz * dz > .55 or abs(x - cx) == 5:
                    t.put(x, G + 1, z, L('ghostwood_planks') if abs(x - cx) < 5 else stairs('ghostwood', 'west' if x < cx else 'east'))
    t.put(cx, G + 1, 13, L('ghostwood_fence'))
    for y in range(G + 2, G + 5):
        t.put(cx, y, 13, L('ghostwood_fence'))
    t.put(cx, G + 5, 13, S.lantern(False, True))
    t.put(cx - 2, G + 1, 13, slab('ghostwood'))
    t.put(cx + 2, G + 1, 13, slab('ghostwood'))
    spawn(t, cx, G + 1, 12, 'ferryman', 2, 3, 16)
    return t


# ---------------------------------------------------------------- loot
def entry(item, weight, lo=1, hi=1):
    e = {'type': 'minecraft:item', 'name': item, 'weight': weight}
    if hi > 1:
        e['functions'] = [{'function': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': lo, 'max': hi}}]
    return e


LOOT = {
    'ferry_landing': [
        (2, 3, [entry('minecraft:bread', 6, 1, 3), entry('minecraft:cooked_cod', 6, 1, 3), entry('minecraft:string', 5, 2, 5), entry('minecraft:lantern', 3),
                entry('minecraft:glow_berries', 5, 2, 6), entry('minecraft:lead', 3), entry('minecraft:bone_meal', 4, 2, 6)]),
        (1, 2, [entry(n('spirit_quartz'), 6, 1, 3), entry(n('mirror_silver'), 5, 1, 3), entry(n('spirit_pearl'), 2), entry(n('silverbloom'), 4, 1, 2),
                entry(n('blood_vial'), 4, 1, 2), entry('minecraft:ender_pearl', 1)]),
    ],
    'mirror_shrine': [
        (2, 3, [entry(n('spirit_quartz'), 8, 1, 4), entry(n('mirror_silver'), 7, 1, 3), entry(n('mirror_glass'), 5, 2, 6), entry(n('spirit_lamp'), 3, 1, 2),
                entry('minecraft:amethyst_shard', 6, 2, 6)]),
        (1, 2, [entry(n('spirit_pearl'), 3), entry(n('blank_rune'), 4, 1, 2), entry(n('blood_vial'), 4, 1, 2), entry(n('ichor'), 3, 1, 2),
                entry('minecraft:golden_apple', 1), entry('minecraft:ender_pearl', 2)]),
    ],
    'wraith_ruin': [
        (2, 4, [entry('minecraft:bone', 7, 2, 6), entry('minecraft:rotten_flesh', 5, 2, 5), entry('minecraft:iron_nugget', 5, 3, 9), entry('minecraft:candle', 4, 1, 3),
                entry(n('spirit_quartz'), 6, 1, 3), entry(n('mirror_silver'), 4, 1, 2), entry('minecraft:book', 3)]),
        (1, 2, [entry(n('blank_rune'), 5, 1, 2), entry(n('spirit_pearl'), 3), entry(n('ichor'), 3, 1, 2), entry(n('silver_ingot'), 4, 1, 3),
                entry('minecraft:ender_pearl', 2)]),
    ],
    'sovereign_dais': [
        (3, 4, [entry(n('bloodstone'), 6, 1, 3), entry(n('moonsteel'), 6, 1, 3), entry(n('sunstone'), 6, 1, 3), entry(n('ichor'), 7, 1, 3),
                entry(n('blood_vial'), 6, 2, 4), entry(n('spirit_quartz'), 6, 2, 5), entry(n('mirror_silver'), 6, 2, 4)]),
        (1, 2, [entry('minecraft:ender_eye', 5, 1, 2), entry(n('spirit_pearl'), 5, 1, 2), entry('minecraft:golden_apple', 3), entry('minecraft:diamond', 2),
                {'type': 'minecraft:item', 'name': 'minecraft:book', 'weight': 4, 'functions': [{'function': 'minecraft:enchant_randomly'}]}]),
    ],
}


def put_json(p, v):
    S.put_json(p, v)


def write_loot():
    for name, pools in LOOT.items():
        put_json(D / 'loot_table/chests' / (name + '.json'), {'type': 'minecraft:chest', 'random_sequence': n('chests/' + name), 'pools': [
            {'rolls': {'type': 'minecraft:uniform', 'min': lo, 'max': hi}, 'entries': ents} for lo, hi, ents in pools]})



# ---------------------------------------------------------------- 5. vigil chapel (Crimson Seal) and 6. moon circle (Lunar Seal)
def vigil_chapel():
    """The Limiar's own Crimson Seal chapel: a small open-raftered nave of gloamstone brick and ghostwood with mirror-glass lancets, a pew on each
    side, an offering barrel and, at the far end, the altar pair the Crimson Seal reads (a redstone block on crying obsidian)."""
    G = 3
    t = S.T('vigil_chapel', 13, 14, 17, G, 4105)
    r = t.r
    X0, X1, Z0, Z1 = 3, 9, 2, 14                       # wall lines: the nave is x 4..8, z 3..13
    t.terrain(n('twilight_sod'), n('gloam_loam'), n('gloamstone'), clear=11, mask=lambda x, z: 1 <= x <= 11 and 0 <= z <= 16)
    for x in range(1, 12):
        for z in range(0, 17):
            t.put(x, G, z, L('gloamstone_bricks') if (x in (1, 11) or z in (0, 16)) else L('cobbled_gloamstone') if r.random() < .25 else L('polished_gloamstone'))
    for x in range(X0, X1 + 1):
        for z in range(Z0, Z1 + 1):
            t.put(x, G, z, L('polished_gloamstone') if (x + z) % 2 else L('gloamstone_bricks'))
    for z in range(Z0, Z1 + 1):                        # a pale runner down the aisle
        t.put(6, G, z, L('mirror_sand') if z % 3 else L('chiseled_gloamstone'))
    # walls: gloamstone brick with ghostwood posts every fourth block and lancets of mirror glass between them
    for y in range(G + 1, G + 6):
        for z in range(Z0, Z1 + 1):
            for x in (X0, X1):
                post = (z - Z0) % 4 == 0
                t.put(x, y, z, log() if post else L('gloamstone_bricks'))
                if not post and y in (G + 2, G + 3) and (z - Z0) % 4 == 2:
                    t.put(x, y, z, L('mirror_glass_pane'))
    for y in range(G + 1, G + 6):
        for x in range(X0, X1 + 1):
            t.put(x, y, Z1, log() if x in (X0, X1) else L('gloamstone_bricks'))
            t.put(x, y, Z0, log() if x in (X0, X1) else L('gloamstone_bricks'))
    for x in (5, 6, 7):                                # the door: a three-wide opening in the front wall under a stair lintel
        for y in range(G + 1, G + 4):
            t.put(x, y, Z0, 'air')
        t.put(x, G + 4, Z0, stairs('gloamstone_bricks', 'north', 'top') if x != 6 else L('chiseled_gloamstone'))
    for x in (4, 5, 6, 7, 8):
        t.put(x, G, Z0 - 1, stairs('polished_gloamstone', 'north') if x in (5, 6, 7) else L('polished_gloamstone'))
    for y in (G + 2, G + 3):                           # a rose window of glass over the altar
        for x in (5, 6, 7):
            t.put(x, y, Z1, L('mirror_glass'))
    t.put(6, G + 3, Z1, L('mirror_glass'))
    # open raftered roof: ghostwood stairs on a diagonal, planks at the ridge, gable ends in brick
    for k in range(5):
        y = G + 5 + k
        for z in range(Z0 - 1, Z1 + 2):
            xl, xr = 2 + k, 10 - k
            if xl < xr:
                t.put(xl, y, z, stairs('ghostwood', 'east'))
                t.put(xr, y, z, stairs('ghostwood', 'west'))
            else:
                t.put(6, y, z, L('ghostwood_planks'))
        if k and k < 4:
            for z in (Z0, Z1):
                for x in range(3 + k, 10 - k):
                    t.put(x, y, z, L('gloamstone_bricks'))
    for x in (3, 9):                                   # the wall tops under the roof
        for z in range(Z0, Z1 + 1):
            t.put(x, G + 5, z, L('ghostwood_planks') if z not in (Z0, Z1) and (z - Z0) % 4 else log())
    for z in (5, 9):                                   # tie beams across the nave
        for x in range(4, 9):
            t.put(x, G + 5, z, slab('ghostwood', 'top'))
    # pews, lamp posts, the offering barrel, the altar pair
    for z in (5, 7, 9):
        for x in (4, 5, 7, 8):
            t.put(x, G + 1, z, stairs('ghostwood', 'north'))
    for x, z in ((4, 3), (8, 3), (4, 12), (8, 12)):
        t.put(x, G + 1, z, L('ghostwood_fence'))
        t.put(x, G + 2, z, L('spirit_lamp'))
    t.put(6, G + 1, 11, st('barrel', facing='up'))
    t.tiles[(6, G + 1, 11)] = Compound(id=String('minecraft:barrel'), LootTable=String(n('capela')))
    t.put(6, G + 1, 13, 'crying_obsidian')
    t.put(6, G + 2, 13, 'redstone_block')
    for x in (5, 7):
        t.put(x, G + 1, 13, L('chiseled_gloamstone'))
        t.put(x, G + 2, 13, L('spirit_lamp'))
    ring = [(x, z) for x in range(1, 12) for z in range(0, 17) if x in (1, 2, 10, 11) or z in (0, 1, 15, 16)]
    scatter(t, ring, [L('silverbloom'), L('wisp_reed'), L('mist_moss'), L('glow_caps')], 12, G + 1)
    return t


def moon_circle():
    """The Limiar's own Lunar Seal circle: eight gloamstone uprights of unequal height round a polished disc, four capped with lintels, a cross of
    pale gravel inlaid in the floor with an amethyst node in each arm, the offering barrel in the centre and the altar pair the Lunar Seal reads
    (an amethyst block on a lodestone) on the south side."""
    G = 3
    t = S.T('moon_circle', 17, 11, 17, G, 4106)
    r = t.r
    c = 8
    t.terrain(n('twilight_sod'), n('gloam_loam'), n('gloamstone'), clear=9, mask=lambda x, z: math.hypot(x - c, z - c) < 8.6)
    for x in range(17):
        for z in range(17):
            d = math.hypot(x - c, z - c)
            if d < 6.4:
                spoke = abs(x - c) <= 0 or abs(z - c) <= 0
                t.put(x, G, z, L('pale_gravel') if spoke and d > 1.5 else L('polished_gloamstone') if d < 4.5 else L('gloamstone_bricks'))
            elif d < 7.6:
                t.put(x, G, z, L('cobbled_gloamstone') if r.random() < .6 else L('gloamstone_bricks'))
    for k, h in enumerate((5, 4, 6, 4, 5, 3, 6, 4)):   # the uprights, on a ring of radius 6
        a = math.radians(k * 45 + 22.5)
        x, z = round(c + 6 * math.cos(a)), round(c + 6 * math.sin(a))
        t.put(x, G + 1, z, L('chiseled_gloamstone'))
        for y in range(G + 2, G + h):
            t.put(x, y, z, L('polished_gloamstone'))
        t.put(x, G + h, z, slab('gloamstone_bricks', 'bottom') if k % 2 else L('spirit_lamp'))
    for k in (0, 2, 4, 6):                             # lintels between pairs of neighbouring uprights
        a1, a2 = math.radians(k * 45 + 22.5), math.radians((k + 1) * 45 + 22.5)
        p1 = (round(c + 6 * math.cos(a1)), round(c + 6 * math.sin(a1)))
        p2 = (round(c + 6 * math.cos(a2)), round(c + 6 * math.sin(a2)))
        steps = max(abs(p2[0] - p1[0]), abs(p2[1] - p1[1]))
        h = (5, 6, 5, 6)[k // 2]
        for i in range(1, steps):
            x = round(p1[0] + (p2[0] - p1[0]) * i / steps)
            z = round(p1[1] + (p2[1] - p1[1]) * i / steps)
            t.put(x, G + min(h, 4), z, L('gloamstone_bricks'))
    for dx, dz in ((-3, 0), (3, 0), (0, -3), (0, 3)):  # the four amethyst nodes, each with a cluster growing from it
        t.put(c + dx, G, c + dz, 'amethyst_block')
        t.put(c + dx, G + 1, c + dz, st('amethyst_cluster', facing='up', waterlogged='false'))
    t.put(c, G + 1, c, st('barrel', facing='up'))
    t.tiles[(c, G + 1, c)] = Compound(id=String('minecraft:barrel'), LootTable=String(n('circulo')))
    t.put(c, G + 1, c + 2, 'lodestone')
    t.put(c, G + 2, c + 2, 'amethyst_block')
    ring = [(x, z) for x in range(17) for z in range(17) if 5.2 < math.hypot(x - c, z - c) < 8.2]
    scatter(t, ring, [L('silverbloom'), L('wisp_reed'), L('mist_moss'), L('glow_caps'), L('spirit_lantern')], 12, G + 1)
    return t


# ---------------------------------------------------------------- data
TERRAIN = {'vigil_chapel': 'beard_box', 'moon_circle': 'beard_box', 'mirror_shrine': 'beard_box', 'wraith_ruin': 'beard_box', 'sovereign_dais': 'beard_box', 'ferry_landing': 'none'}


def write_data(name, t, size):
    put_json(D / 'tags/worldgen/biome/has_structure' / (name + '.json'),
             {'values': [{'id': 'noctis:' + b, 'required': False} for b in BIOMES[name]]})
    sj = {'type': 'minecraft:jigsaw', 'biomes': '#noctis:has_structure/' + name, 'max_distance_from_center': 80, 'size': 1, 'spawn_overrides': {},
          'start_pool': n(name), 'step': 'surface_structures', 'terrain_adaptation': TERRAIN[name], 'use_expansion_hack': False,
          'start_height': {'absolute': -1 - t.G}, 'project_start_to_heightmap': 'WORLD_SURFACE_WG'}
    put_json(W / 'structure' / (name + '.json'), sj)
    put_json(W / 'template_pool' / (name + '.json'), {'name': n(name), 'fallback': 'minecraft:empty', 'elements': [
        {'weight': 1, 'element': {'element_type': 'minecraft:single_pool_element', 'location': n(name), 'processors': 'minecraft:empty', 'projection': 'rigid'}}]})


def write_sets():
    for key, (members, spacing, sep, salt) in SETS.items():
        put_json(W / 'structure_set' / (key + '.json'), {
            'structures': [{'structure': n(m), 'weight': w} for m, w in members],
            'placement': {'type': 'noctis:spread', 'spacing': spacing, 'separation': sep, 'salt': salt}})
    import spacing                                       # the exclusions of the three sets (the ranking lives in tools/spacing.py)
    spacing.limiar_exclusions()
    old = W / 'structure_set/sanctuaries.json'           # capela and circulo leave the Overworld set
    d = json.loads(old.read_text(encoding='utf-8'))
    d['structures'] = [s for s in d['structures'] if s['structure'] not in ('noctis:capela', 'noctis:circulo')]
    old.write_text(json.dumps(d, indent=2), encoding='utf-8')


BUILDERS = [mirror_shrine, wraith_ruin, sovereign_dais, ferry_landing, vigil_chapel, moon_circle]


def validate(t):
    """Vanilla blocks and properties through tools/structures.py, plus: every noctis block must have a blockstate file (a template that
    names a block that does not exist loads as air in the game, which is how the first templates lost their wall posts and slabs)."""
    known = {f.stem for f in (ROOT / 'src/main/resources/assets/noctis/blockstates').glob('*.json')}
    bad = sorted({k.partition('|')[0][7:] for k in t.b.values() if k.startswith('noctis:') and k.partition('|')[0][7:] not in known})
    return [e for e in S.validate(t) if 'noctis:' not in e] + ['unknown noctis block ' + b for b in bad]


def main(sheet=False):
    tiles = []
    for fn in BUILDERS:
        t = fn()
        size, count = t.save()
        for e in validate(t)[:20]:
            print('  INVALID', t.id, e)
        write_data(t.id, t, size)
        tiles.append((t, S.review(t, (t.G + 2, t.G + 6))))
        print(f'{t.id:16s} size={size} blocks={count}', flush=True)
    write_loot()
    write_sets()
    if sheet:
        gallery(tiles)
    if S._unknown:
        print('unknown render colours:', sorted(S._unknown))


def gallery(tiles):
    from PIL import Image
    imgs = [S.label(im.convert('RGB'), t.id) if hasattr(S, 'label') else im for t, im in tiles]
    w = max(i.width for i in imgs)
    h = max(i.height for i in imgs)
    cols = 3
    sheet = Image.new('RGB', (w * cols, h * ((len(imgs) + cols - 1) // cols)), (18, 16, 24))
    for k, im in enumerate(imgs):
        sheet.paste(im, ((k % cols) * w, (k // cols) * h))
    out = ROOT / 'docs/gallery/limiar-structures-0.3.png'
    sheet.thumbnail((3000, 3000))
    sheet.save(out)
    print('sheet', out, sheet.size)


if __name__ == '__main__':
    main('--sheet' in sys.argv)
