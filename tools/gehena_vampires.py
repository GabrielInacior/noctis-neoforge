"""The vampire structures of Gehena (docs/REALMS.md): the blood ossuary, the blood font and the graveyard of the houses.

    python tools/gehena_vampires.py            build the three templates, write data, biome tags and the structure set `gehena_ruins`
    python tools/gehena_vampires.py --sheet    also draw docs/gallery/realms-gehena-vampires.png

Gehena is the vampires' world. The Ashen Pack and the Penitent Order no longer have their holds here (tools/realms.py moves them), so these small,
unmistakably vampiric places take their share of the land: a bone-white mausoleum with a blood basin and a throne of bone, a ruined fountain of blood
with weeping statues, and a graveyard of crosses, urns and standing coffins. Writes only files of its own; the spacing and exclusions are applied by
tools/realms.py. Every prop stands on a full block; nothing hangs or floats (docs/TESTING.md: structure support rules). Idempotent.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as S  # noqa: E402
import limiar_structures as LS  # noqa: E402
import limiar_wolves as LW  # noqa: E402  (write_data/write_sets shape; nothing is built on import)

D, W, ROOT = S.D, S.W, S.ROOT
st, n = S.st, S.n
G = 3

S.COL[:0] = [('ivorite_bricks', (214, 204, 188)), ('ivorite', (222, 212, 196)), ('bloodcoral_rock_bricks', (130, 48, 58)), ('veinrock_bricks', (84, 40, 48)),
             ('ossuary_wall', (200, 190, 170)), ('skull_pile', (210, 200, 180)), ('blood_basin', (140, 24, 34)), ('blood_pool', (150, 20, 30)),
             ('bone_throne', (210, 200, 180)), ('crypt_rune_floor', (120, 40, 60)), ('vesper_cross_gravestone', (110, 106, 112)),
             ('penitent_cracked_gravestone', (110, 106, 112)), ('vesper_weeping_statue', (150, 150, 160)), ('vesper_standing_coffin', (80, 40, 40)),
             ('crypt_urn', (150, 110, 90)), ('skull_candles', (230, 220, 190)), ('thorn_blood_fountain', (150, 40, 60)), ('blood_brazier', (200, 60, 40)),
             ('thorn_sod', (110, 30, 50)), ('gore_sod', (120, 28, 40))]

BIOMES = {
    'blood_ossuary': ['charnel_fields', 'ivory_wastes', 'frozen_catacombs', 'glacier_of_sorrow'],
    'blood_font': ['thornlands', 'weeping_grove', 'ember_fen', 'mirror_lakes'],
    'vampire_graveyard': ['thornlands', 'charnel_fields', 'weeping_grove', 'salt_of_ashes', 'penitent_dunes', 'ivory_wastes'],
}
SETS = {'gehena_ruins': ([('blood_ossuary', 2), ('blood_font', 2), ('vampire_graveyard', 3)], 48, 28, 51740020)}
LW.BIOMES = BIOMES
LW.SETS = SETS
LW.TERRAIN = {k: 'beard_box' for k in BIOMES}


def P(name, facing='north', **extra):
    return st(n(name), facing=facing, **extra)


def B(name):
    return n(name)


def tall(t, x, y, z, name, facing):
    t.put(x, y, z, P(name, facing, half='lower'))
    t.put(x, y + 1, z, P(name, facing, half='upper'))


def stairs(base, facing, half='bottom'):
    return st(n(base + '_stairs'), facing=facing, half=half)


def slab(base, kind='bottom'):
    return st(n(base + '_slab'), type=kind)


# ---------------------------------------------------------------- 1. blood ossuary
def blood_ossuary():
    """A bone-white mausoleum of ivorite brick with buttresses of bloodcoral rock and a gabled roof of vein-rock stairs, open to the south through a pointed
    doorway. Inside: a nave of rune-floor and brick, ossuary niches of skulls in the walls, a basin of blood on a plinth, a throne of bone with two standing
    coffins behind it, candles of skull wax and a cache. A ghoul spawner waits behind the plinth."""
    t = S.T('blood_ossuary', 23, 17, 25, G, 5101)
    r = t.r
    t.terrain(n('gore_sod'), n('blood_mud'), n('veinrock'), clear=14, mask=lambda x, z: 1 <= x <= 21 and 1 <= z <= 23)
    X0, X1, Z0, Z1 = 4, 18, 4, 20                       # outer wall lines; the nave is x 5..17, z 5..19
    for x in range(X0 - 2, X1 + 3):                     # a platform of brick round the walls and the stair
        for z in range(Z0 - 2, Z1 + 4):
            t.put(x, G, z, B('ivorite_bricks') if (x + z) % 3 else B('bloodcoral_rock_bricks'))
    for x in range(X0, X1 + 1):
        for z in range(Z0, Z1 + 1):
            wall = x in (X0, X1) or z in (Z0, Z1)
            if wall:
                for y in range(G + 1, G + 8):
                    t.put(x, y, z, B('ivorite_bricks') if r.random() > .08 else B('bloodcoral_rock_bricks'))
            else:
                t.put(x, G, z, B('crypt_rune_floor') if (x - X0 + z - Z0) % 4 == 0 else B('ivorite_bricks'))
                for y in range(G + 1, G + 8):
                    t.put(x, y, z, 'air')
    for x, z in ((X0, Z0), (X1, Z0), (X0, Z1), (X1, Z1), (X0, 12), (X1, 12), (11, Z0), (11, Z1)):   # buttresses
        for y in range(G + 1, G + 9):
            t.put(x, y, z, B('bloodcoral_rock_bricks'))
        t.put(x, G + 9, z, slab('bloodcoral_rock_brick', 'bottom') if False else B('bloodcoral_rock_bricks'))
    # the doorway: three wide, four high, a stair lintel; the way in is the south wall (z = Z1)
    for x in (10, 11, 12):
        for y in range(G + 1, G + 5):
            t.put(x, y, Z1, 'air')
    for x in (10, 12):
        t.put(x, G + 5, Z1, stairs('ivorite_brick', 'south', 'top'))
    t.put(11, G + 5, Z1, B('ivorite_bricks'))
    for z in range(Z1 + 1, Z1 + 4):                     # three steps down to the path
        for x in (10, 11, 12):
            t.put(x, G, z, stairs('ivorite_brick', 'south') if z == Z1 + 3 else B('ivorite_bricks'))
    # tall pointed windows in the long walls
    for z in (8, 12, 16):
        for x in (X0, X1):
            for y in (G + 2, G + 3, G + 4):
                t.put(x, y, z, 'red_stained_glass')
            t.put(x, G + 5, z, 'red_stained_glass')
    # gabled roof: ridge along z, stairs ascending to the middle from both sides, gable ends closed with brick
    for k in range(0, 8):
        y = G + 8 + k
        xl, xr = X0 - 1 + k, X1 + 1 - k
        for z in range(Z0 - 1, Z1 + 2):
            if xl < xr:
                t.put(xl, y, z, stairs('veinrock_brick', 'east'))
                t.put(xr, y, z, stairs('veinrock_brick', 'west'))
            elif xl == xr:
                t.put(xl, y, z, B('veinrock_bricks'))
        for z in (Z0, Z1):
            for x in range(xl + 1, xr):
                t.put(x, y, z, B('ivorite_bricks'))
    for x in range(X0, X1 + 1):                          # close the ceiling under the roof so nothing floats
        for z in range(Z0, Z1 + 1):
            if t.at(x, G + 8, z) in (None, 'air') and not (x in (X0, X1) or z in (Z0, Z1)):
                t.put(x, G + 8, z, B('veinrock_bricks'))
    # ossuary niches: skull walls along both long walls, inside
    for z in range(6, 19):
        if z in (8, 12, 16):
            continue
        for y in (G + 1, G + 2, G + 3):
            t.put(X0 + 1, y, z, B('ossuary_wall'))
            t.put(X1 - 1, y, z, B('ossuary_wall'))
    for z in (8, 12, 16):                                # candles on the pier between the windows
        t.put(X0 + 1, G + 1, z, P('skull_candles', 'east'))
        t.put(X1 - 1, G + 1, z, P('skull_candles', 'west'))
    # the plinth and the basin of blood, the throne and the standing coffins behind
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            t.put(11 + dx, G + 1, 10 + dz, B('bloodcoral_rock_bricks'))
    t.put(11, G + 2, 10, st(n('blood_basin'), blood=3, powered='false'))
    t.put(11, G + 1, 6, B('ivorite_bricks'))
    t.put(11, G + 2, 6, P('bone_throne', 'south'))
    tall(t, 8, G + 1, 6, 'vesper_standing_coffin', 'south') if False else None
    for x in (7, 15):
        t.put(x, G + 1, 6, st(n('vesper_standing_coffin'), facing='south', half='lower', occupied='false'))
        t.put(x, G + 2, 6, st(n('vesper_standing_coffin'), facing='south', half='upper', occupied='false'))
    for x, z in ((6, 14), (16, 14), (6, 18), (16, 18), (9, 16), (13, 16)):
        t.put(x, G + 1, z, B('skull_pile') if (x + z) % 2 else P('crypt_urn', r.choice(['north', 'south'])))
    t.chest(11, G + 1, 17, 'vesper_crypt', 'north')
    LS.spawn(t, 9, G + 1, 8, 'ghoul', count=3, nearby=5, rng=16) if False else None
    t.put(13, G + 1, 8, 'spawner')
    from nbtlib import Compound, String, Short
    t.tiles[(13, G + 1, 8)] = Compound(id=String('minecraft:mob_spawner'), SpawnData=Compound(entity=Compound(id=String(n('ghoul')))), Delay=Short(20),
                                       MinSpawnDelay=Short(400), MaxSpawnDelay=Short(900), SpawnCount=Short(2), MaxNearbyEntities=Short(4),
                                       RequiredPlayerRange=Short(16), SpawnRange=Short(4))
    # skull pikes at the foot of the stair, blood mud scattered on the approach
    for x in (8, 14):
        t.put(x, G + 1, Z1 + 3, B('ivorite_bricks'))
        t.put(x, G + 2, Z1 + 3, P('skull_pike', 'south'))
    return t


# ---------------------------------------------------------------- 2. blood font
def blood_font():
    """A ruined fountain court: a round platform of bloodcoral brick on two steps, a fountain of blood in the middle with a basin ring of pooled blood, four
    broken arches of vein-rock, two weeping statues and braziers on the diagonals, a cache under the lip of the platform."""
    t = S.T('blood_font', 21, 14, 21, G, 5102)
    r = t.r
    c = 10
    t.terrain(n('thorn_sod'), n('blood_mud'), n('veinrock'), clear=11, mask=lambda x, z: math.hypot(x - c, z - c) < 10.4)
    for x in range(21):
        for z in range(21):
            d = math.hypot(x - c, z - c)
            if d < 7.6:
                t.put(x, G, z, B('bloodcoral_rock_bricks') if d > 3.4 else B('ivorite_bricks'))
            elif d < 9.4:
                t.put(x, G, z, B('veinrock_bricks') if r.random() < .6 else B('bloodcoral_rock_bricks'))
    for x in range(21):
        for z in range(21):
            d = math.hypot(x - c, z - c)
            if 2.6 <= d < 3.6:
                t.put(x, G + 1, z, B('ivorite_bricks'))
                t.put(x, G, z, B('ivorite_bricks'))
            elif d < 2.6:
                t.put(x, G, z, B('blood_pool'))
    tall(t, c, G + 1, c, 'thorn_blood_fountain', 'south')
    # four broken arches: two uprights of unequal height, a stub of lintel
    for k in range(4):
        a = math.radians(k * 90 + 45)
        for side in (-1, 1):
            x = round(c + 6.2 * math.cos(a) + side * 1.3 * -math.sin(a))
            z = round(c + 6.2 * math.sin(a) + side * 1.3 * math.cos(a))
            h = r.choice([3, 4, 5, 6])
            for y in range(G + 1, G + 1 + h):
                t.put(x, y, z, B('veinrock_bricks') if y < G + h else stairs('veinrock_brick', 'north'))
    for x, z, f in ((c - 4, c + 4, 'north'), (c + 4, c + 4, 'north')):
        t.put(x, G + 1, z, B('ivorite_bricks'))
        tall(t, x, G + 2, z, 'vesper_weeping_statue', f)
    for x, z in ((c - 5, c - 5), (c + 5, c - 5)):
        t.put(x, G + 1, z, B('veinrock_bricks'))
        t.put(x, G + 2, z, B('blood_brazier'))
    t.chest(c, G, c + 8, 'vesper_crypt', 'north') if False else t.chest(c + 3, G + 1, c - 5, 'vesper_crypt', 'south')
    return t


# ---------------------------------------------------------------- 3. graveyard
def vampire_graveyard():
    """The burying ground of a house: a low wall of vein-rock brick with an arched gate, rows of cross gravestones and urns on blood-dark turf, three standing
    coffins in a stone alcove at the back, a chapel-like mausoleum front with a skull-candle altar, and a weeping statue at the crossing of the paths."""
    t = S.T('vampire_graveyard', 27, 12, 27, G, 5103)
    r = t.r
    t.terrain(n('gore_sod'), n('blood_mud'), n('veinrock'), clear=9, mask=lambda x, z: 1 <= x <= 25 and 1 <= z <= 25)
    for x in range(1, 26):
        for z in range(1, 26):
            wall = x in (1, 25) or z in (1, 25)
            t.put(x, G, z, B('veinrock_bricks') if wall else (B('ivorite_bricks') if (x == 13 or z == 13) else B('gore_sod')))
            if wall and not (z == 25 and 11 <= x <= 15):
                t.put(x, G + 1, z, B('veinrock_brick_wall')) if False else t.put(x, G + 1, z, B('veinrock_bricks'))
                if (x + z) % 4 == 0:
                    t.put(x, G + 2, z, B('veinrock_bricks'))
    for x in (11, 15):                                  # the gate: two tall piers and a lintel of stairs
        for y in range(G + 1, G + 5):
            t.put(x, y, 25, B('bloodcoral_rock_bricks'))
    t.put(12, G + 5, 25, stairs('bloodcoral_rock_brick', 'south', 'top')); t.put(13, G + 5, 25, B('bloodcoral_rock_bricks')); t.put(14, G + 5, 25, stairs('bloodcoral_rock_brick', 'south', 'top'))
    t.put(11, G + 5, 25, B('bloodcoral_rock_bricks')); t.put(15, G + 5, 25, B('bloodcoral_rock_bricks'))
    for x in (12, 13, 14):
        for y in range(G + 1, G + 5):
            t.put(x, y, 25, 'air')
    # the mausoleum front at the back (north): a block of brick with an alcove of three standing coffins and a skull-candle altar before it
    for x in range(8, 19):
        for y in range(G + 1, G + 6):
            t.put(x, y, 2, B('ivorite_bricks'))
            t.put(x, y, 3, B('ivorite_bricks') if x in (8, 18) or y == G + 5 else 'air')
    for x in (10, 13, 16):
        t.put(x, G + 1, 3, st(n('vesper_standing_coffin'), facing='south', half='lower', occupied='false'))
        t.put(x, G + 2, 3, st(n('vesper_standing_coffin'), facing='south', half='upper', occupied='false'))
    for x in range(9, 18):
        t.put(x, G, 4, B('ivorite_bricks'))
    t.put(13, G + 1, 5, B('bloodcoral_rock_bricks'))
    t.put(13, G + 2, 5, P('skull_candles', 'south'))
    t.chest(11, G + 1, 4, 'vesper_crypt', 'south')
    # the crossing of the paths: a weeping statue on a plinth
    t.put(13, G + 1, 13, B('ivorite_bricks'))
    tall(t, 13, G + 2, 13, 'vesper_weeping_statue', 'south')
    # the graves: rows of crosses and urns, each one a block of turf with a marker, a few opened with a skull pile
    for z in range(7, 23, 3):
        for x in list(range(4, 11, 2)) + list(range(16, 23, 2)):
            if r.random() < .12:
                continue
            kind = r.random()
            if kind < .6:
                t.put(x, G + 1, z, P('vesper_cross_gravestone', 'south'))
            elif kind < .8:
                t.put(x, G + 1, z, P('penitent_cracked_gravestone', 'south'))
            elif kind < .92:
                t.put(x, G + 1, z, P('crypt_urn', r.choice(['north', 'south'])))
            else:
                t.put(x, G + 1, z, B('skull_pile'))
    t.put(5, G + 1, 23, 'spawner')
    from nbtlib import Compound, String, Short
    t.tiles[(5, G + 1, 23)] = Compound(id=String('minecraft:mob_spawner'), SpawnData=Compound(entity=Compound(id=String(n('ghoul')))), Delay=Short(20),
                                       MinSpawnDelay=Short(400), MaxSpawnDelay=Short(900), SpawnCount=Short(2), MaxNearbyEntities=Short(4),
                                       RequiredPlayerRange=Short(16), SpawnRange=Short(4))
    return t


BUILDERS = [blood_ossuary, blood_font, vampire_graveyard]


def main(sheet=False):
    LW.BUILDERS = BUILDERS
    LW.main(sheet)


if __name__ == '__main__':
    LW.BUILDERS = BUILDERS
    sheet = '--sheet' in sys.argv
    tiles = []
    for fn in BUILDERS:
        t = fn()
        size, count = t.save()
        for e in LS.validate(t)[:20]:
            print('  INVALID', t.id, e)
        LW.write_data(t.id, t)
        tiles.append((t, S.review(t, (t.G + 2, t.G + 6))))
        print(f'{t.id:18s} size={size} blocks={count}', flush=True)
    LW.write_sets()
    if sheet:
        from PIL import Image
        imgs = [im.convert('RGB') for _, im in tiles]
        w, h = max(i.width for i in imgs), max(i.height for i in imgs)
        out = Image.new('RGB', (w * len(imgs), h), (18, 16, 24))
        for k, im in enumerate(imgs):
            out.paste(im, (k * w, 0))
        out.thumbnail((3000, 3000))
        p = ROOT / 'docs/gallery/realms-gehena-vampires.png'
        out.save(p)
        print('sheet', p, out.size)
