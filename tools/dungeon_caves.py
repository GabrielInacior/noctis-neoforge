"""Cavern dressing for the Moonfang den (tools/dungeons.py werewolf_den): every cavern of the warren has a purpose and is built from a recipe on the
cavern floor instead of a random scatter. The caverns are blobs, not rooms, so the recipes work on the walkable floor cells inside the ellipse:
rings round the centre, cells against the cave wall, nests with a cleared base for the spawners, and chests only where the purpose of the cavern says.

  midden    the pack's gate cavern: a fire ring with log benches and hide drums, bone heaps, trophy skulls on the walls, a scrap barrel
  whelping  the pups' den: fur pallets in nests ringed by bone toys, the mother's nest with a totem at the far end, a hidden chest in it
  larder    drying racks and pelt racks on the walls, hooks over a butchering block, stacked crates and barrels, a stew cauldron over a fire
  pool      the moon pool: standing rune stones round the water, braziers on the rim, a wolf statue shrine with an offering chest
  hoard     the pack's treasure: a stone dais with a treasure heap and a ring of chests, skull piles and fang clusters, trophy racks on the walls
"""
import math
import random
import rooms as R
from structures import st

DIRS = R.DIRS
OPP = R.OPP


class Cave:
    def __init__(s, t, cx, cz, rx, rz, fy, th, seed):
        s.t, s.cx, s.cz, s.rx, s.rz, s.fy, s.th = t, cx, cz, rx, rz, fy, th
        s.r = random.Random(seed)
        s.taken = set()
        s.cells = [(x, z) for x in range(cx - rx, cx + rx + 1) for z in range(cz - rz, cz + rz + 1) if s.u(x, z) <= 1.0 and s.ok(x, z)]

    def u(s, x, z):
        return math.hypot((x - s.cx) / s.rx, (z - s.cz) / s.rz)

    def ok(s, x, z, h=2):
        t = s.t
        below = t.at(x, s.fy, z)
        if below is None or not R.SK.full_cube(below):
            return False
        return all(R.isair(t.at(x, s.fy + k, z)) for k in range(1, h + 1))

    def free(s, x, z, h=2):
        return (x, z) not in s.taken and s.ok(x, z, h)

    def put(s, x, z, key, upper=None):
        if not s.free(x, z, 2 if upper else 1):
            return False
        s.t.put(x, s.fy + 1, z, key)
        if upper:
            s.t.put(x, s.fy + 2, z, upper)
        s.taken.add((x, z))
        return True

    def prop(s, name, x, z, facing='north'):
        if not R.have(name):
            return False
        if R.is_tall(name):
            return s.put(x, z, R.B(name, facing, False), upper=R.B(name, facing, True))
        return s.put(x, z, R.B(name, facing))

    def near(s, x, z, h=1, rad=6):
        """The free cell nearest (x, z) (the trenches the tunnels cut through a cavern floor are not floor)."""
        best = None
        for a in range(x - rad, x + rad + 1):
            for b in range(z - rad, z + rad + 1):
                if s.free(a, b, h):
                    d = abs(a - x) + abs(b - z)
                    if best is None or d < best[0]:
                        best = (d, a, b)
        return best[1:] if best else (x, z)

    def wall_side(s, x, z):
        """The direction of an adjacent cave wall (a full block at head height), or None."""
        for d, (dx, dz) in DIRS.items():
            k = s.t.at(x + dx, s.fy + 1, z + dz)
            k2 = s.t.at(x + dx, s.fy + 2, z + dz)
            if k and k2 and R.SK.full_cube(k) and R.SK.full_cube(k2):
                return d
        return None

    def at_wall(s, name, n=3, facing_out=True, min_gap=3, area=None, tries=400):
        """Up to n props against the cave wall (their backs to it), at least min_gap apart."""
        placed = []
        cells = list(s.cells)
        s.r.shuffle(cells)
        for x, z in sorted(cells, key=lambda c: -s.u(*c)):
            if len(placed) >= n:
                break
            if area and not area(x, z):
                continue
            d = s.wall_side(x, z)
            if d is None or any(abs(x - a) + abs(z - b) < min_gap for a, b in placed):
                continue
            if s.near_open(x, z):
                continue
            if s.prop(name, x, z, OPP[d]):
                placed.append((x, z))
        return placed

    def near_open(s, x, z):
        return any((x + dx, z + dz) in s.reserved for dx in (-1, 0, 1) for dz in (-1, 0, 1)) if hasattr(s, 'reserved') else False

    def ring(s, u0, u1, step=1):
        out = [c for c in s.cells if u0 <= s.u(*c) <= u1]
        return out[::step]

    def nest(s, mobs=None, around=None, where=None):
        """A 5x5 base for a spawner: the free 5x5 nearest to `where` (default: far from the centre), cleared and marked taken. Returns the centre."""
        best = None
        for x, z in s.cells:
            sq = [(x + a, z + b) for a in range(-2, 3) for b in range(-2, 3)]
            if not all(s.free(a, b, 2) for a, b in sq):
                continue
            sc = abs(x - where[0]) + abs(z - where[1]) if where else -s.u(x, z)
            if best is None or sc < best[0]:
                best = (sc, x, z, sq)
        if not best:
            return None
        for c in best[3]:
            s.taken.add(c)
        s.t.spawn(best[1], s.fy + 1, best[2], mobs or s.th['mobs'])
        return best[1], best[2]

    def chest(s, x, z, tier, barrel=False, facing='south'):
        if not s.free(x, z):
            return False
        s.taken.add((x, z))
        s.t.loot(x, s.fy + 1, z, tier, facing, barrel=barrel)
        return True

    def chest_at_wall(s, tier, barrel=False, near=None):
        cells = sorted(s.cells, key=lambda c: (abs(c[0] - near[0]) + abs(c[1] - near[1])) if near else -s.u(*c))
        for x, z in cells:
            d = s.wall_side(x, z)
            if d and s.free(x, z):
                f = OPP[d]
                fx, fz = x + DIRS[f][0], z + DIRS[f][1]
                if s.ok(fx, fz) and (fx, fz) not in s.taken:
                    return s.chest(x, z, tier, barrel, f)
        return False

    def decals(s, names, n, u0=.2, u1=.8):
        cells = s.ring(u0, u1)
        s.r.shuffle(cells)
        k = 0
        for x, z in cells:
            if k >= n:
                break
            if s.free(x, z, 1) and s.put(x, z, s.r.choice(names)):
                k += 1


def _campfire(c, x, z):
    x, z = c.near(x, z)
    c.put(x, z, 'noctis:bone_campfire|lit=true' if R.have('bone_campfire') else 'campfire|lit=true')
    return x, z


def _fire(c, x, z, bench_ring=True, benches=4, drums=2):
    x, z = _campfire(c, x, z)
    n = 0
    for dx, dz, f in ((3, 0, 'west'), (-3, 0, 'east'), (0, 3, 'north'), (0, -3, 'south')):
        if n < benches and R.have('log_bench') and c.put(x + dx, z + dz, R.B('log_bench', f)):
            n += 1
    for dx, dz in ((2, 2), (-2, -2), (2, -2), (-2, 2)):
        if drums and R.have('hide_drum') and c.put(x + dx, z + dz, R.B('hide_drum', 'north')):
            drums -= 1
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if c.free(x + dx, z + dz, 1) and (abs(dx) + abs(dz)) <= 3 and c.r.random() < .6 and R.have('fur_rug'):
                c.put(x + dx, z + dz, R.B('fur_rug', 'north'))


def midden(c, i):
    cx, cz = c.cx, c.cz
    _fire(c, cx, cz)
    for k in range(5):
        a = k / 5 * math.tau
        x, z = round(cx + math.cos(a) * c.rx * .6), round(cz + math.sin(a) * c.rz * .6)
        for name in ('bone_pile', 'ribcage', 'skull_pile'):
            if c.put(x, z, R.B(name, c.r.choice(['north', 'east', 'south', 'west']))):
                break
    c.at_wall('wolf_skull_trophy', 4, min_gap=3)
    c.nest(where=(cx + 6, cz - 4))
    c.nest(where=(cx - 6, cz + 4))
    c.chest_at_wall(1, barrel=True, near=(cx - 4, cz + 4))
    c.decals(['noctis:scattered_bones', 'noctis:spilled_blood', 'noctis:bone_pile|facing=north'], 6, .4, .85)


def whelping(c, i):
    cx, cz = c.cx, c.cz
    # the mother's nest at the far (north) end: two pallets, a totem behind them, a hidden chest tucked against the wall
    c.at_wall('frost_totem_pole', 1, min_gap=2, area=lambda x, z: z < cz - 2)
    for dx in (-1, 1):
        c.prop('frost_fur_pallet', cx + dx * 2, cz - c.rz // 2, 'north')
    c.chest_at_wall(1, near=(cx, cz - c.rz + 3))
    # pup nests: a pallet with a fur rug and bone toys, spread round the cavern
    for k in range(5):
        a = k / 5 * math.tau + .4
        x, z = round(cx + math.cos(a) * c.rx * .55), round(cz + math.sin(a) * c.rz * .55)
        if c.free(x, z, 1) and c.prop('frost_fur_pallet', x, z, c.r.choice(['north', 'east', 'south', 'west'])):
            for dx, dz in ((1, 0), (0, 1), (-1, 0)):
                if c.free(x + dx, z + dz, 1) and c.r.random() < .8:
                    c.put(x + dx, z + dz, R.B('fur_rug', 'north') if c.r.random() < .5 else 'noctis:scattered_bones')
    _campfire(c, cx, cz)
    c.nest(where=(cx + 6, cz + 4))
    c.nest(where=(cx - 6, cz + 4))
    c.decals(['noctis:scattered_bones', 'noctis:bone_pile|facing=north'], 5, .3, .85)


def larder(c, i):
    cx, cz = c.cx, c.cz
    c.at_wall('frost_drying_rack', 4, min_gap=3)
    c.at_wall('frost_pelt_rack', 3, min_gap=3)
    fx, fz = _campfire(c, cx, cz + 1)
    c.prop('frost_stew_cauldron', *c.near(fx + 1, fz), 'north')
    for dx in (-2, 2):
        if R.have('log_bench'):
            c.put(fx + dx, fz, R.B('log_bench', 'east' if dx < 0 else 'west'))
    for k, (dx, dz) in enumerate(((-6, -4), (6, -4), (-6, 5), (6, 5))):
        c.prop('street_crate_stack' if k % 2 else 'street_barrel_stack', cx + dx, cz + dz, 'north')
    c.chest_at_wall(1, barrel=True, near=(cx - 6, cz - 4))
    c.chest_at_wall(2, barrel=True, near=(cx + 6, cz - 4))
    c.nest(where=(cx + 5, cz - 6))
    c.nest(where=(cx - 5, cz + 6))
    c.decals(['noctis:scattered_bones', 'noctis:spilled_blood'], 5, .3, .85)


def pool(c, i):
    cx, cz = c.cx, c.cz
    # rune stones stand round the water, braziers on the rim
    n = 0
    for k in range(8):
        a = k / 8 * math.tau
        x, z = round(cx + math.cos(a) * c.rx * .66), round(cz + math.sin(a) * c.rz * .66)
        if c.free(x, z, 2):
            if k % 2 == 0 and c.prop('frost_rune_stone', x, z, 'north'):
                n += 1
            elif c.put(x, z, R.B('moonfire_brazier', 'north', lit=True) if R.have('moonfire_brazier') else 'soul_campfire|lit=true'):
                n += 1
    # a wolf shrine on the north rim with the offering chest in front of it
    shrine = c.at_wall('frost_wolf_statue', 1, min_gap=2, area=lambda x, z: z < cz)
    if shrine:
        sx, sz = shrine[0]
        c.chest(sx + 2, sz + 1, 2) or c.chest_at_wall(2, near=(sx, sz))
    else:
        c.chest_at_wall(2, near=(cx, cz - c.rz))
    c.nest(where=(cx - 6, cz + 5))
    c.nest(where=(cx + 6, cz + 5))
    c.decals(['noctis:scattered_bones', 'moss_carpet', 'noctis:fur_rug|facing=north'], 6, .3, .9)


def hoard(c, i):
    cx, cz = c.cx, c.cz
    # a stone dais with the heap on it, the chests round it facing out
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            if c.free(cx + dx, cz + dz - 3, 1):
                c.t.put(cx + dx, c.fy + 1, cz + dz - 3, 'tuff_brick_slab|type=bottom')
                c.taken.add((cx + dx, cz + dz - 3))
    c.t.put(cx, c.fy + 2, cz - 3, 'noctis:treasure_pile|facing=south') if R.have('treasure_pile') else None
    for dx in (-3, -1, 1, 3):
        x, z = c.near(cx + dx, cz + 1)
        c.chest(x, z, 2, facing='north')
    for k in range(6):
        a = k / 6 * math.tau + .5
        x, z = round(cx + math.cos(a) * c.rx * .62), round(cz + math.sin(a) * c.rz * .62)
        for name in ('skull_pile', 'fang_cluster', 'ribcage'):
            if R.have(name) and c.put(x, z, R.B(name, c.r.choice(['north', 'east', 'south', 'west']))):
                break
    c.at_wall('frost_pelt_rack', 3, min_gap=4)
    c.at_wall('wolf_skull_trophy', 3, min_gap=3)
    c.nest(where=(cx + 7, cz + 4))
    c.nest(where=(cx - 7, cz + 4))


DRESS = [midden, whelping, larder, pool, hoard]


def lore(c, i):
    """What the pack left behind that tells who they were: moon banners on the walls (the pack's colours), a howl-stone and a moonlit brazier (the place they
    gathered to howl), a pelt rack of trophies and a wolf-head pike by the way in. Props only, no chest and no spawner, so the cave keeps its loot logic."""
    c.at_wall('moonhowl_banner', 3, min_gap=4)
    c.at_wall('moonhowl_brazier', 2, min_gap=6)
    c.at_wall('frost_pelt_rack' if i % 2 else 'ashen_pelt_rack', 1, min_gap=4)
    cx, cz = c.cx, c.cz
    for dx, dz in ((-3, 0), (3, 0), (0, 3), (0, -3)):
        if c.free(cx + dx, cz + dz, 1):
            if c.prop('howl_stone', cx + dx, cz + dz, 'north'):
                break
    c.at_wall('werewolf_head_pike', 1, min_gap=4)


def den(t, cx, cy, cz, rx, ry, rz, fy, th, i):
    c = Cave(t, cx, cz, rx - 1, rz - 1, fy, th, 9300 + i)
    DRESS[i](c, i)
    lore(c, i)
    return c


# ================================================================ mine stopes (silver_mine)
def _bed(c, x, z, d):
    """A bed with its head against the wall in direction d at (x, z)."""
    f = OPP[d]
    fx, fz = x + DIRS[f][0], z + DIRS[f][1]
    if not (c.free(x, z, 1) and c.free(fx, fz, 1)):
        return False
    c.put(x, z, st('gray_bed', facing=f, part='head', occupied=False))
    c.put(fx, fz, st('gray_bed', facing=f, part='foot', occupied=False))
    return True


def _props_square(c, x, z, h=3):
    """A timber prop: a spruce log set from the floor to the roof."""
    if not c.free(x, z, 1):
        return False
    top = 0
    for k in range(1, 9):
        b = c.t.at(x, c.fy + k, z)
        if b is not None and not R.isair(b):
            top = k
            break
    if not top:
        return False
    for k in range(1, top):
        c.t.put(x, c.fy + k, z, 'spruce_log|axis=y')
    c.taken.add((x, z))
    return True


def stope(t, ex, ez, fy, rx, rz, th, kind, tier, seed):
    """One stope (the cavern at the end of a drift) dressed by purpose.
      tool_store  tool walls, ammunition crates and barrels against the walls, an anvil and a grindstone, a tool chest
      ore_face    timber props, heaps of raw ore, ingot racks, a loaded bucket, a shift chest by the face
      rest        the miners' rest: bunks against the wall, a table and chairs round a lantern, a barrel of water (no spawner, no chest)
      collapse    a rock fall across half the floor, split rails, cobwebs; the shift's pay chest lies behind the fall (a lit lantern marks the way)"""
    c = Cave(t, ex, ez, rx - 1, rz - 1, fy, th, seed)
    if kind != 'rest':
        c.nest(th['mobs'])
    if kind == 'tool_store':
        c.at_wall('cinder_tool_wall', 3, min_gap=4)
        c.at_wall('dawn_ammunition_crates', 3, min_gap=3)
        ax, az = c.near(ex, ez + 2)
        c.prop('cinder_anvil_stand', ax, az, 'north')
        gx, gz = c.near(ex + 3, ez + 2)
        c.put(gx, gz, 'grindstone|face=floor,facing=north')
        for x, z in c.ring(.5, .9, 7)[:4]:
            c.put(x, z, 'barrel|facing=up')
        c.chest_at_wall(tier)
    elif kind == 'ore_face':
        for x, z in c.ring(.55, .95, 3)[:7]:
            _props_square(c, x, z)
        for x, z in c.ring(.2, .7, 4)[:6]:
            c.put(x, z, c.r.choice(['raw_iron_block', 'raw_copper_block', 'raw_gold_block', 'cobblestone']))
        c.at_wall('cinder_ingot_rack', 2, min_gap=4)
        bx, bz = c.near(ex - 3, ez - 2)
        c.put(bx, bz, 'cauldron')
        c.chest_at_wall(tier, near=(ex, ez - rz))
    elif kind == 'rest':
        n = 0
        for x, z in sorted(c.cells, key=lambda q: -c.u(*q)):
            d = c.wall_side(x, z)
            if d and n < 3 and _bed(c, x, z, d):
                n += 1
        tx, tz = c.near(ex, ez)
        c.prop('dining_table', tx, tz, 'north')
        for dx, dz, f in ((2, 0, 'west'), (-2, 0, 'east')):
            c.prop('velvet_chair', *c.near(tx + dx, tz + dz, rad=2), f)
        c.put(*c.near(tx, tz - 2), 'lantern|hanging=false')
        c.put(*c.near(ex + 3, ez + 3), 'barrel|facing=up')
        c.put(*c.near(ex - 3, ez - 3), 'campfire|lit=true')
    else:   # collapse
        cells = [q for q in c.ring(.25, .95) if q[0] <= ex + 1]
        for x, z in cells:
            if c.free(x, z, 1) and c.r.random() < .5:
                c.put(x, z, c.r.choice(['gravel', 'cobblestone', 'cracked_stone_bricks', 'andesite']))
                if c.r.random() < .35 and c.free(x, z, 1) is False and R.isair(t.at(x, fy + 2, z)):
                    t.put(x, fy + 2, z, 'gravel')
        c.decals(['cobweb', 'noctis:scattered_bones'], 5, .2, .9)
        c.chest_at_wall(tier, near=(ex - rx + 2, ez))
        lx, lz = c.near(ex - rx + 4, ez + 2)
        c.put(lx, lz, 'lantern|hanging=false')
    return c
