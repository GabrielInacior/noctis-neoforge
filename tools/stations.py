"""Work stations for the middle of a room (docs/INTERIORS_STRUCTURES.md, twenty-second batch: structures phase 9).

Phase 8 laid the rooms out by what they are for, but a torture chamber, a cell hall or a barracks of 25 cells across still had its pieces along the walls and a
big bare floor between them. A person standing in the middle saw nothing to do. A station is a small composed group of two to six pieces that belong together
(a rack with the brazier that heats its irons and the table that holds the tools; a cage block with the jailer's desk; a surgical table with its lamp, its
instrument bench and its basin; a drill line of dummies; a fire pit with benches facing it), laid out on an aligned lattice in the middle band of the room,
every group placed whole or not at all, every piece with an access cell so that `Zone.finish()` undoes a group that would cut a route.

    kit.stations(z, ['rack', 'irons', 'interrogation'])         # on a castle_kit.Kit; the names are STATIONS keys
    islands(z, ['station:rack', ...])                           # the same through the profile specs of the rich_<id>.py files

A STATIONS entry is a list of components (u, v, what, facing). u runs east and v runs south in the station's own frame (rotation 0); the frame is turned in
quarter turns for the rows that face each other. `what` is a Noctis prop name, a palette key of the zone (`P:desk`), or a vanilla block (`v:campfire|...`).
Tall props take two cells of height; `LAMP` is a two-high lamp post, `HANG` a chain and lantern hung from the ceiling over the cell. Every component but the
decorations (`flags`) must be placed or the group is not placed at all.
"""
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rooms as R  # noqa: E402
from structures import st, candle  # noqa: E402

import os
DEBUG = bool(os.environ.get('NOCTIS_ST_DEBUG'))
DIRN = ['north', 'east', 'south', 'west']
DIRS, OPP, isair, B, have = R.DIRS, R.OPP, R.isair, R.B, R.have


def rot_dir(d, k):
    return DIRN[(DIRN.index(d) + k) % 4] if d in DIRN else d


def rot_xy(u, v, k):
    for _ in range(k % 4):
        u, v = -v, u
    return u, v


# (u, v, what, facing[, flag]) ; facing is in the station's own frame (south = towards +v). flag 'candle' puts a candle on the piece, 'hang' hangs a lantern over it.
STATIONS = {
    # a stretching rack with the brazier that heats the irons at its head and the table of tools at its foot
    'rack': [(-1, 0, 'P:brazier', 'north'), (0, 0, 'torture_rack', 'east'), (1, 0, 'P:desk', 'south', 'candle')],
    # a second rack, the other way round, with a basin of water and the bench where the interrogator waits
    'rack_basin': [(0, 0, 'torture_rack', 'east'), (-1, 0, 'v:cauldron', 'north'), (1, 0, 'bench', 'west')],
    # irons: the anvil where they are straightened, the brazier where they are heated, the cauldron where they are quenched
    'irons': [(0, 0, 'anvil', 'north'), (1, 0, 'P:brazier', 'north'), (2, 0, 'v:cauldron', 'north')],
    # a table with the interrogator's chair behind it, the prisoner's chair in front of it and a lantern over the pair
    'interrogation': [(0, 0, 'P:desk', 'east', 'candle'), (0, -1, 'P:armchair', 'south'), (0, 1, 'P:chair', 'north', 'hang')],
    # four cages back to back, two facing each way: where the prisoners wait their turn
    'cage_block': [(0, 0, 'street_prisoner_cage', 'north'), (1, 0, 'street_prisoner_cage', 'north'), (0, 1, 'street_prisoner_cage', 'south'), (1, 1, 'street_prisoner_cage', 'south')],
    # the jailer's post: a desk with a chair behind it, the key lantern and a bench for the relief guard
    'jailer': [(0, 0, 'P:desk', 'south', 'candle'), (0, -1, 'P:chair', 'south'), (2, 0, 'LAMP', 'north'), (2, 1, 'bench', 'west')],
    # a surgical table under its hanging lamp, the instrument bench at its foot and the basin beside it
    'surgical': [(0, 0, 'pale_mortuary_slab', 'east', 'hang'), (1, 0, 'alchemists_bench', 'south'), (-1, 0, 'v:cauldron', 'north')],
    # an operating table with the surgeon's glass cabinet and a stool
    'dissection': [(0, 0, 'pale_mortuary_slab', 'east', 'hang'), (-1, 0, 'alchemists_bench', 'east'), (0, 1, 'P:chair', 'north')],
    # a drill line: four dummies a pace apart, the bench where the next pair waits
    'drill': [(-3, 0, 'P:dummy', 'south'), (-1, 0, 'P:dummy', 'south'), (1, 0, 'P:dummy', 'south'), (3, 0, 'P:dummy', 'south'), (0, 3, 'bench', 'north')],
    # an arming post: two armour stands with the ammunition crates between them
    'arming': [(-1, 0, 'P:armour', 'south'), (0, 0, 'dawn_ammunition_crates', 'south'), (1, 0, 'P:armour', 'south')],
    # a fire pit: a campfire with four settles facing it
    'fire_pit': [(0, 0, 'v:campfire|facing=north,lit=true,signal_fire=false', 'north'), (0, -2, 'bench', 'south'), (0, 2, 'bench', 'north'),
                 (-2, 0, 'bench', 'east', 'opt'), (2, 0, 'bench', 'west', 'opt')],
    # a double-sided weapon rack: two rows of racks standing back to back (each rack's back is the rack behind it), an armour stand at each end looking along the island
    'rack_row': [(-1, 0, 'weapon_rack', 'north'), (0, 0, 'weapon_rack', 'north'), (1, 0, 'weapon_rack', 'north'),
                 (-1, 1, 'weapon_rack', 'south'), (0, 1, 'weapon_rack', 'south'), (1, 1, 'weapon_rack', 'south'),
                 (-2, 0, 'P:armour', 'west', 'opt'), (2, 1, 'P:armour', 'east', 'opt')],
    # a mess bench: a table with the long settles on both sides, a lantern over it
    'mess_bench': [(0, 0, 'P:desk', 'east', 'candle'), (-1, 0, 'bench', 'east'), (1, 0, 'bench', 'west'), (0, 1, 'bench', 'north', 'hang'), (0, -1, 'bench', 'south')],
    # three gibbet cages hung from the ceiling on chains, a blood pool under each: where the condemned wait (a hung cage takes no floor, the walk under it stays free)
    'gibbets': [(0, 0, 'GIBBET', 'north'), (-2, 0, 'GIBBET', 'north', 'opt'), (2, 0, 'GIBBET', 'north', 'opt')],
    # a wash line: three cauldrons of water to scrub down after the drill, a bench behind them
    'wash': [(0, 0, 'v:water_cauldron|level=3', 'north'), (1, 0, 'v:water_cauldron|level=3', 'north'), (2, 0, 'v:water_cauldron|level=3', 'north'), (1, 1, 'bench', 'north')],
    # a whetstone bench: grindstone, anvil and barrel of water
    'whet': [(0, 0, 'v:grindstone|face=floor,facing=north', 'north'), (1, 0, 'anvil', 'north'), (2, 0, 'v:barrel|facing=up', 'north')],
}


def _key(z, what, facing):
    """The block key of a component and its height (2 for a tall prop or a lamp post)."""
    if what == 'LAMP':
        return None, 2
    if what.startswith('P:'):
        name = z.P.get(what[2:])
        if not name or not have(name):
            return None, 0
        return name, 2 if R.is_tall(name) else 1
    if what.startswith('v:'):
        return what[2:], 1
    if what == 'anvil':
        return st('anvil', facing=R.LEFT[facing]), 1
    if what == 'bench':
        name = 'vesper_settle' if have('vesper_settle') else z.P['chair']
        return name, 1
    if not have(what):
        return None, 0
    return what, 2 if R.is_tall(what) else 1


def _ceiling(z, x, zz):
    """The y of the first wall block over the cell (the ceiling), or None."""
    for k in range(3, z.h + 3):
        if R.is_wall(z.t.at(x, z.y + k, zz)):
            return z.y + k
    return None


def _place_one(z, x0, z0, rot, name):
    """One station on the anchor (x0, z0), turned `rot` quarter turns. All required cells are checked first. Returns the list of cells placed or None."""
    comps = STATIONS[name]
    cells = {}
    plan = []
    foot = set()
    for c in comps:
        u, v, what, facing = c[:4]
        flag = c[4] if len(c) > 4 else ''
        du, dv = rot_xy(u, v, rot)
        x, zz = x0 + du, z0 + dv
        foot.add((x, zz))
        f = rot_dir(facing, rot)
        key, h = _key(z, what, f)
        if what == 'GIBBET':
            top = _ceiling(z, x, zz)
            if top is None or top - z.y < 6 or not z.free(x, zz, 1) or not all(isair(z.t.at(x, yy, zz)) for yy in range(z.y + 2, top)):
                if flag == 'opt':
                    continue
                return None
            plan.append((x, zz, 'GIBBET', (top, f), 1, flag))
            continue
        if what == 'LAMP':
            if not z.free(x, zz, 2):
                if flag == 'opt':
                    continue
                return None
            plan.append((x, zz, 'LAMP', None, 2, flag))
            continue
        if key is None:
            if flag == 'opt':
                continue
            return None
        if not z.free(x, zz, h):
            if flag == 'opt':
                continue
            return None
        plan.append((x, zz, what, (key, f), h, flag))
    if not plan:
        return None
    pid = ('st', name, x0, z0)
    cellset = {(p[0], p[1]) for p in plan}
    placed = 0
    for x, zz, what, kf, h, flag in plan:
        # an access cell: a free neighbour of the group that is not a piece of it
        acc = None
        for d in ('south', 'north', 'east', 'west'):
            a = z.ahead(x, zz, d)
            if a not in cellset and z.walkable(*a):
                acc = a
                break
        if acc:
            z.hard.add(acc)         # the litter and wall passes that run later must not take the cell a player stands on
        if what == 'GIBBET':
            top, gf = kf                                       # the cage hangs at y + 4 on a chain from the ceiling; the floor under it is free to walk, with a blood pool on it
            cells = [(x, zz)]
            if not z.free(x, zz, 1):
                continue
            for yy in range(z.y + 5, top):
                z._mark(pid, (x, yy, zz))
                z.t.put(x, yy, zz, 'iron_chain|axis=y')
            z._mark(pid, (x, z.y + 4, zz))
            z.t.put(x, z.y + 4, zz, B('gibbet_cage', gf, lit=True))
            if have('blood_pool'):
                z._mark(pid, (x, z.y + 1, zz))
                z.t.put(x, z.y + 1, zz, 'noctis:blood_pool')
            z.plan.occ.add((x, z.y, zz))
            z.items += 1
            ok = True
        elif what == 'LAMP':
            ok = z.put(x, zz, z.t_wall(), h=2, upper='lantern|hanging=false', access=acc, pid=pid)
        else:
            key, f = kf
            if what.startswith('v:') or what == 'anvil':
                ok = z.put(x, zz, key, access=acc, pid=pid)
            elif h == 2:
                ok = z.put(x, zz, B(key, f, False, True), upper=B(key, f, True, True), access=acc, pid=pid)
            else:
                ok = z.put(x, zz, B(key, f, lit=True), access=acc, pid=pid)
        if not ok:
            if flag == 'opt':
                continue
            z.undo(pid)
            return None
        placed += 1
        if flag == 'candle' and isair(z.t.at(x, z.y + 2, zz)):
            z._mark(pid, (x, z.y + 2, zz))
            z.t.put(x, z.y + 2, zz, candle('', 3, True))
        elif flag == 'hang':
            R.hang_light(z, x, zz)
    return cellset if placed else None


def place_at(z, name, x, zz, rot=0, search=1):
    """One station on a chosen anchor (phase 10: the rooms that have a real plan, a training yard or a holding block, name every station and where it goes instead of
    leaving it to the lattice). Tries the anchor and then its neighbours within `search` cells. Returns True when the group was placed."""
    offs = sorted(((du, dv) for du in range(-search, search + 1) for dv in range(-search, search + 1)), key=lambda o: abs(o[0]) + abs(o[1]))
    for du, dv in offs:
        if _place_one(z, x + du, zz + dv, rot, name):
            if DEBUG:
                print('   station', name, (x + du, zz + dv), 'placed (place_at)', 'zone', z.kind, flush=True)
            return True
    if DEBUG:
        print('   station', name, (x, zz), 'REFUSED (place_at)', 'zone', z.kind, flush=True)
    return False


def place(z, names, pitch=(6, 5), inset=3, seed=0, limit=99, band=None, xband=None):
    """Lay the stations `names` (cycled) on an aligned lattice in the middle of the zone. The rows alternate their turn so that they face each other.
    `band` = (z_lo, z_hi) or (x_lo, x_hi) restricts the lattice to a strip of the room (the part the cells do not take). Returns the number of stations placed."""
    names = [n for n in names if n in STATIONS]
    if not names:
        return 0
    x_lo, x_hi = z.x1 + inset, z.x2 - inset
    z_lo, z_hi = z.z1 + inset, z.z2 - inset
    if band:
        z_lo, z_hi = max(z_lo, band[0]), min(z_hi, band[1])
    if xband:
        x_lo, x_hi = max(x_lo, xband[0]), min(x_hi, xband[1])
    if x_hi < x_lo or z_hi < z_lo:
        x_lo, x_hi, z_lo, z_hi = z.x1 + 3, z.x2 - 3, z.z1 + 3, z.z2 - 3
        if band:
            z_lo, z_hi = max(z_lo, band[0]), min(z_hi, band[1])
        if xband:
            x_lo, x_hi = max(x_lo, xband[0]), min(x_hi, xband[1])
        if x_hi < x_lo or z_hi < z_lo:
            return 0
    pu, pv = pitch
    cols = max(1, (x_hi - x_lo + 1) // pu)
    rows = max(1, (z_hi - z_lo + 1) // pv)
    n = 0
    k = 0
    offs = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, -1), (1, -1), (-1, 1)]
    for r in range(rows):
        zc = z_lo + int(round((r + .5) * (z_hi - z_lo + 1) / rows - .5))
        for c in range(cols):
            if n >= limit:
                return n
            xc = x_lo + int(round((c + .5) * (x_hi - x_lo + 1) / cols - .5))
            name = names[k % len(names)]
            rot = 0 if r % 2 == 0 else 2
            ok = False
            for du, dv in offs:
                if _place_one(z, xc + du, zc + dv, rot, name):
                    n += 1
                    ok = True
                    break
            if DEBUG:
                print('   station', name, (xc, zc), 'placed' if ok else 'REFUSED', 'zone', z.kind, (z.x1, z.z1, z.x2, z.z2, z.y), flush=True)
            k += 1
    return n
