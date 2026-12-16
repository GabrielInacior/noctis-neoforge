"""Blood cathedral, round 8: the north portal, the choir loft with its organ, the pockets behind furniture and the crypt under the nave.

The cathedral comes from world2.py (a nave between two flanking towers). Everything here runs as a pass of castle_dress.dress('blood_cathedral'), on the
unraised template (coordinates as world2 wrote them), except crypt(), which runs after lift.lift() on the raised template (nave floor at y = D).

    upper(t)     portal in the north front, choir loft over the porch, organ; returns what it built
    plug(t, size, start)    stand a candelabrum or urn in every one or two cell pocket the flood fill cannot reach
    crypt(name)  the undercroft: stair hall, ossuary, sarcophagus hall, bone chapel with a spawner, reliquary vault with a lever door and a locked chest
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rooms as R  # noqa: E402
from structures import st, stairs, slab, door  # noqa: E402
import flight_dress as FD  # noqa: E402

B = R.B
WALL = 'deepslate_bricks'
DARK = 'polished_blackstone_bricks'
TRIM = 'chiseled_tuff_bricks'
STONE = 'tuff_bricks'


def _air(c):
    return c is None or R.isair(c)


# ---------------------------------------------------------------- portal
def portal(t):
    """The north front was an open gap 13 wide and 36 high between the towers. Close it with a two-thick gable wall, cut a pointed portal with a raised
    portcullis, put a three-light window and a rose above it, pilasters and braziers outside, a paved way to the outer gate."""
    filled = 0
    for z in (4, 5):
        for y in range(1, 38):
            if not _air(t.b.get((26, y, z))):
                continue
            lo = 26
            while lo > 16 and _air(t.b.get((lo - 1, y, z))):
                lo -= 1
            hi = 26
            while hi < 36 and _air(t.b.get((hi + 1, y, z))):
                hi += 1
            if lo <= 16 or hi >= 36:
                continue                                   # not bounded by walls or roof on both sides
            for x in range(lo, hi + 1):
                t.b[(x, y, z)] = WALL if (x + y) % 7 else 'cracked_deepslate_bricks'
                filled += 1
    # base course and string courses
    for z in (4, 5):
        for x in range(19, 34):
            if t.b.get((x, 1, z)) == WALL:
                t.b[(x, 1, z)] = DARK
        for y in (9, 22):
            for x in range(18, 35):
                if t.b.get((x, y, z)) in (WALL, 'cracked_deepslate_bricks'):
                    t.b[(x, y, z)] = TRIM
    # the portal: 7 wide to y7, pointed above
    for z in (4, 5):
        t.air(23, 1, z, 29, 7, z)
        t.air(24, 8, z, 28, 8, z)
        t.air(25, 9, z, 27, 9, z)
        t.air(26, 10, z, 26, 10, z)
        for (x, y, face) in ((23, 8, 'west'), (24, 9, 'west'), (25, 10, 'west'), (29, 8, 'east'), (28, 9, 'east'), (27, 10, 'east')):
            t.put(x, y, z, stairs('polished_blackstone_brick', face, 'top'))
        t.put(26, 11, z, TRIM)
        for x in (22, 30):
            for y in range(1, 8):
                t.put(x, y, z, TRIM if y % 3 else STONE)
    # the raised portcullis: bars hanging in the head of the arch, chains above
    for z in (4,):
        for x in range(24, 29):
            t.put(x, 8, z, 'iron_bars')
        for x in range(25, 28):
            t.put(x, 9, z, 'iron_bars')
    # a three-light window and a rose above the portal (both planes of the wall)
    for z in (4, 5):
        t.lancet('x', z, 26, 12, 8, 'red_stained_glass', 3, 'polished_blackstone_brick_slab', 0, 'tuff_bricks', 'black_stained_glass')
        t.lancet('x', z, 22, 12, 6, 'purple_stained_glass', 1, None, 0, 'tuff_bricks')
        t.lancet('x', z, 30, 12, 6, 'purple_stained_glass', 1, None, 0, 'tuff_bricks')
        t.rose('x', z, 26, 27, 4.6, TRIM, lambda d, th: 'red_stained_glass' if d < 2.8 else 'magenta_stained_glass', core='ochre_froglight')
    # pilasters and hood moulding on the outer face, braziers, a paved way
    for x in (21, 31):
        for y in range(1, 20):
            t.put(x, y, 3, STONE if y % 4 else TRIM)
        t.put(x, 20, 3, stairs('tuff_brick', 'north', 'bottom'))
    for x in (22, 30):
        t.put(x, 1, 2, B('vesper_brazier', 'north'))
    for z in range(0, 4):
        for x in range(24, 29):
            t.put(x, 0, z, 'polished_blackstone_bricks' if (x + z) % 2 else 'stone_bricks')
    for x in (23, 29):
        t.put(x, 1, 1, 'polished_blackstone_brick_wall')
        t.put(x, 2, 1, 'soul_lantern|hanging=false')
    return filled


# ---------------------------------------------------------------- choir loft
LOFT_Y = 7           # floor block of the loft; the towers' first floor is at the same level
LOFT = (19, 9, 33, 11)


def loft(t):
    """A choir gallery over the south end of the porch: deck on the tower floors' level, a corbelled front with a balustrade facing the nave, the organ
    (a bank of pipes stepped up in the middle) against the wall behind, the console on the rail, candelabra at the ends; doors from both towers."""
    x1, z1, x2, z2 = LOFT
    y = LOFT_Y
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if _air(t.b.get((x, y, z))) or R.base(t.b.get((x, y, z))) in ('lantern',):
                t.b[(x, y, z)] = 'dark_oak_planks' if (x + z) % 3 else 'spruce_planks'
            for yy in range(y + 1, y + 6):
                if not _air(t.b.get((x, yy, z))) and R.base(t.b.get((x, yy, z))) in ('lantern', 'carpet', 'chain'):
                    t.b[(x, yy, z)] = 'air'
    # corbelled front under the south edge and under the ends
    for x in range(x1, x2 + 1):
        t.put(x, y - 1, z2, stairs('dark_oak', 'north', 'top'))
        t.put(x, y - 2, z2, 'dark_oak_slab|type=top' if x % 2 else 'dark_oak_trapdoor|facing=north,half=top,open=false')
    # pipes against the north wall of the gallery (the porch's inner screen)
    for x in range(x1 + 1, x2):
        top = 4 - min(abs(x - 26) // 2, 3)
        for h in range(top):
            t.put(x, y + 1 + h, z1, B('organ_pipes', 'south'))
    for x in (x1, x2):
        t.put(x, y + 1, z1, B('vesper_candelabra' if R.have('vesper_candelabra') else 'gothic_candelabra', 'north'))
    # the console on the rail and a bench behind it, balustrade, candelabra
    t.put(26, y + 1, z2, B('vesper_reading_lectern', 'north'))
    t.put(26, y + 1, z2 - 1, stairs('dark_oak', 'south', 'bottom'))
    for x in range(x1, x2 + 1):
        if x not in (26,):
            t.put(x, y + 1, z2, 'dark_oak_fence')
    for x in (x1 + 3, x2 - 3):
        t.put(x, y + 1, z2 - 1, B('gothic_candelabra', 'north'))
    for x in (x1 + 6, x2 - 6):
        t.put(x, y + 1, z2 - 1, B('vesper_banner', 'north') if R.have('vesper_banner') else 'air')
    for x in (x1, x2):                                    # the slab columns on the wall faces would shut the tower doors
        for zz in range(z1, z2 + 1):
            for yy in range(y + 1, y + 4):
                if R.base(t.b.get((x, yy, zz))) in ('polished_blackstone_brick_slab', 'lantern'):
                    t.b[(x, yy, zz)] = 'air'
    # the doors from the towers' first floor (x = 18 and 34, the row z = 10)
    for x, face in ((18, 'west'), (34, 'east')):
        for yy in (y + 1, y + 2):
            t.b[(x, yy, 10)] = 'air'
        t.put(x, y + 1, 10, door('dark_oak', face, 'lower'))
        t.put(x, y + 2, 10, door('dark_oak', face, 'upper'))
    return True


# ---------------------------------------------------------------- pockets
def plug(t, size, start, style='vesper', max_group=8):
    """Every group of at most max_group indoor standing cells the flood fill from `start` cannot reach (a gap between a bench and a pillar, a
    corner behind a stair) gets a candelabrum, urn or statue plinth: the cell stops being floor nobody can use. Returns the number of cells filled."""
    from collections import deque
    W = FD.Walk(t, size)
    seen = W.reach(start)
    cand = {(x, y, z) for x in range(size[0]) for z in range(size[2]) for y in range(1, size[1] - 2)
            if (x, y, z) not in seen and W.stand(x, y, z) and W.roofed(x, y, z)}
    done = 0
    todo = set(cand)
    P = R.pal(style)
    props = [P['candelabra'], 'crypt_urn', P['brazier']]
    while todo:
        c = todo.pop()
        grp = [c]
        q = deque([c])
        while q:
            x, y, z = q.popleft()
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for dy in (0, 1, -1):
                    n = (x + dx, y + dy, z + dz)
                    if n in todo:
                        todo.discard(n)
                        grp.append(n)
                        q.append(n)
        if len(grp) > max_group:
            continue
        # a pocket: every cell has a block or a piece of furniture on at least two sides (a wall top or a ledge has open air round it)
        def blocked(x, y, z):
            return sum(1 for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)) if not W.passable(x + dx, y, z + dz))
        if any(blocked(*c) < 2 for c in grp):
            continue
        for i, (x, y, z) in enumerate(grp):
            name = props[(x + z) % 3]
            if R.have(name):
                t.b[(x, y, z)] = B(name, ('north', 'south', 'east', 'west')[(x * 3 + z) % 4])
                if R.is_tall(name) if hasattr(R, 'is_tall') else False:
                    t.b[(x, y + 1, z)] = 'air'
            else:
                t.b[(x, y, z)] = 'polished_blackstone_brick_wall'
            done += 1
    return done


def upper(t):
    n = portal(t)
    loft(t)
    return n


# ---------------------------------------------------------------- the crypt (raised template: nave floor block at y = D)
D = 10                 # layers under the nave floor (lift.LIFT)
FLOOR_Y = 1            # crypt floor block; feet at y = 2, air y2..y7, ceiling y8
X1, Z1, X2, Z2 = 14, 23, 38, 40            # interior of the rooms under the south half of the nave
SHAFT = (15, 17)       # the stair's x range, z15..z22 (k = 1..8), arriving in the ossuary at z23
HALLS = dict(ossuary=(14, 23, 19, 40), hall=(21, 23, 31, 40), chapel=(33, 23, 38, 31), vault=(33, 33, 38, 40))


def crypt(name='blood_cathedral'):
    """Build the undercroft. Returns a short report."""
    import gore_dressing as G
    import lift as LF
    import nbtlib as nb
    from nbtlib import Compound, String, Int
    path = LF.STRUCT / (name + '.nbt')
    f, t = G.load(path, name)
    t.id = name
    before = dict(t.b)
    tiles = {}
    rnd = __import__('random').Random(77)

    def wall_block(x, y, z):
        r = rnd.random()
        return 'cracked_deepslate_bricks' if r < .12 else 'mossy_stone_bricks' if r < .17 else 'chiseled_deepslate' if (y == 5 and (x + z) % 7 == 0) else WALL

    # the solid mass, then the rooms cut out of it
    for x in range(13, 40):
        for z in range(13, 42):
            for y in range(0, 10):
                t.b[(x, y, z)] = wall_block(x, y, z)
    for x in range(13, 40):
        for z in range(13, 42):
            t.b[(x, 8, z)] = 'deepslate_tiles'
    for key, (x1, z1, x2, z2) in HALLS.items():
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                t.b[(x, FLOOR_Y, z)] = 'polished_deepslate' if (x + z) % 2 or key == 'ossuary' else 'deepslate_tiles'
                for y in range(2, 8):
                    t.b[(x, y, z)] = 'air'
    # the stair down from the nave: x15..17, z15..22, facing north (it climbs northwards); a hole in the nave floor and the aisle cleared above it
    for x in range(SHAFT[0], SHAFT[1] + 1):
        for k in range(1, 9):
            z = 14 + k
            sy = D - k
            for y in range(sy + 1, sy + 4):
                t.b[(x, y, z)] = 'air'
            t.b[(x, sy, z)] = stairs('polished_blackstone_brick', 'north', 'bottom')
            t.b[(x, sy - 1, z)] = 'deepslate_bricks'
        for z in range(14, 18):
            for y in range(D + 1, D + 5):
                if R.base(t.b.get((x, y, z), 'air')) in ('lantern', 'soul_lantern', 'candelabra', 'gothic_candelabra', 'chain', 'iron_chain', 'vesper_brazier'):
                    t.b[(x, y, z)] = 'air'
    # lanterns hung in the head room of the stair, one flight apart
    for k in (4, 6, 8):
        t.b[(16, D - k + 3, 14 + k)] = 'lantern|hanging=true'
    # doorways between the rooms
    def arch(x, zs, facing):
        for z in zs:
            for y in (2, 3, 4):
                t.b[(x, y, z)] = 'air'
            t.b[(x, 5, z)] = 'chiseled_deepslate'
        t.b[(x, 5, zs[0] - 1)] = 'chiseled_deepslate'
        t.b[(x, 5, zs[-1] + 1)] = 'chiseled_deepslate'
    arch(20, (31, 32), 'east')
    arch(32, (26, 27), 'east')
    # the vault door: an iron door, opened by a lever behind a candle shrine in the hall
    t.b[(32, 2, 36)] = door('iron', 'west', 'lower')
    t.b[(32, 3, 36)] = door('iron', 'west', 'upper')
    t.b[(31, 2, 35)] = 'lever|face=wall,facing=west,powered=false'
    t.b[(31, 2, 34)] = B('skull_candles', 'west')
    t.b[(31, 3, 35)] = B('wall_crucifix', 'west')
    for z in (35, 37):
        t.b[(32, 4, z)] = 'chiseled_deepslate'
    # vault ribs over the hall and the ossuary: chamfers springing from both walls, slabs between
    for rx1, rx2, zs in ((21, 31, (25, 29, 33, 37)), (14, 19, (26, 30, 34, 38))):
        for zz in zs:
            for x in range(rx1, rx2 + 1):
                if x == rx1:
                    t.b[(x, 7, zz)] = stairs('deepslate_brick', 'west', 'top')
                elif x == rx2:
                    t.b[(x, 7, zz)] = stairs('deepslate_brick', 'east', 'top')
                else:
                    t.b[(x, 7, zz)] = 'deepslate_brick_slab|type=top'
            for x in (rx1, rx2):
                for y in range(2, 7):
                    if y in (2, 6) and R.isair(t.b.get((x, y, zz))):
                        t.b[(x, y, zz)] = 'chiseled_deepslate' if y == 6 else 'polished_deepslate'
    # the plan: furniture by recipe in each room
    plan = R.Plan(t, name + '_crypt', 'vesper')
    done = []
    for key, rect in HALLS.items():
        x1, z1, x2, z2 = rect
        done.append((key, rect))
    z = plan.zone(*HALLS['hall'][:2], *HALLS['hall'][2:], FLOOR_Y, 'crypt_hall', h=6, seed=3, listed=False)
    for q in [(x, zz) for x in (30, 31) for zz in (26, 27, 34, 35, 36, 37)] + [(x, zz) for x in (21, 22) for zz in (31, 32)]:
        z.hard.add(q)
    try:
        R.RECIPES['crypt_hall'](z)
        z.finish()
    except Exception as e:
        print('  crypt_hall skipped', type(e).__name__, e)
    z = plan.zone(*HALLS['ossuary'][:2], *HALLS['ossuary'][2:], FLOOR_Y, 'ossuary_hall', h=6, seed=5, listed=False)
    for q in [(x, zz) for x in range(15, 18) for zz in (23, 24)] + [(x, zz) for x in (18, 19) for zz in (31, 32)]:
        z.hard.add(q)
    try:
        R.RECIPES['ossuary_hall'](z)
        z.finish()
    except Exception as e:
        print('  ossuary_hall skipped', type(e).__name__, e)
    z = plan.zone(*HALLS['chapel'][:2], *HALLS['chapel'][2:], FLOOR_Y, 'ossuary_room', h=6, seed=7, listed=False)
    for q in [(x, zz) for x in (33, 34) for zz in (25, 26, 27, 28)] + [(x, zz) for x in range(35, 38) for zz in range(26, 29)]:
        z.hard.add(q)
    try:
        R.RECIPES['ossuary_room'](z)
        z.finish()
    except Exception as e:
        print('  ossuary_room skipped', type(e).__name__, e)
    # the bone chapel's spawner on a plinth, the guardian of the way to the vault
    for x in range(35, 38):
        for zz in range(26, 29):
            t.b[(x, 2, zz)] = 'chiseled_polished_blackstone'
            for y in range(3, 6):
                t.b[(x, y, zz)] = 'air'
    t.b[(36, 3, 27)] = 'spawner'
    tiles[(36, 3, 27)] = Compound(id=String('minecraft:mob_spawner'), Delay=Int(20),
                                  SpawnData=Compound(entity=Compound(id=String('noctis:grave_knight'))))
    for x, zz in ((35, 26), (37, 26), (35, 28), (37, 28)):
        t.b[(x, 3, zz)] = 'polished_blackstone_brick_wall'
        t.b[(x, 4, zz)] = 'soul_lantern|hanging=false'
    # the reliquary vault: runner, plinths with relics down both walls, braziers, the chest against the far wall
    for zz in range(33, 40):
        for x in (35, 36):
            t.b[(x, 2, zz)] = 'black_carpet' if x == 35 else 'red_carpet'
    for zz in (34, 37):
        for x, face in ((33, 'east'), (38, 'west')):
            t.b[(x, 2, zz)] = B('vesper_plinth', face)
            t.b[(x, 3, zz)] = B('reliquary', face)
    for x, zz in ((33, 33), (38, 33), (33, 39), (38, 39)):
        t.b[(x, 2, zz)] = B('vesper_brazier', 'north')
    for zz in (35, 38):
        t.b[(33, 2, zz)] = B('gothic_candelabra', 'east')
    t.b[(35, 2, 39)] = 'chest|facing=north,type=single'
    t.b[(36, 2, 39)] = 'chest|facing=north,type=single'
    for p in ((35, 2, 39), (36, 2, 39)):
        tiles[p] = Compound(id=String('minecraft:chest'), LootTable=String('noctis:chests/vesper_crypt'))
    t.b[(35, 3, 39)] = 'air'
    for x in (34, 37):
        t.b[(x, 7, 36)] = 'iron_chain|axis=y'
        t.b[(x, 6, 36)] = 'iron_chain|axis=y'
        t.b[(x, 5, 36)] = 'lantern|hanging=true'
    # light for the ossuary and the hall ends (the recipes hang one or two lanterns; add wall braziers)
    for x, zz in ((14, 40), (19, 40), (14, 23), (21, 40), (31, 40), (38, 31), (33, 31)):
        if R.isair(t.b.get((x, 2, zz))):
            t.b[(x, 2, zz)] = B('vesper_brazier', 'north')
    # a barrel of the cathedral's grave goods in the ossuary
    t.b[(19, 2, 39)] = 'barrel|facing=up,open=false'
    tiles[(19, 2, 39)] = Compound(id=String('minecraft:barrel'), LootTable=String('noctis:blood_cathedral'))
    n = LF.commit(f, t, before, tiles, G)
    G.save(f, path)
    return n
