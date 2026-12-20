"""The towers, the barbican and the cistern of Countess Maren's castle (crimson_castle). tools/castle_maren.py calls `dress_towers` and `dress_cistern`.

The shell (tools/structures.round_tower) leaves a tower as a hollow cylinder with a stone disk every six blocks and no way in. Here each tower gets
  * a doorway on the side that faces open ground (found by search, never into the curtain wall),
  * a ladder shaft with a hole in every disk (the ladder hangs on the inner wall, which is continuous),
  * a room with a job on every floor (props along the wall, a chest or a book, a sign, hanging lights), furnished through a masked rooms.Zone,
and the flooded cistern gets a proper causeway (full blocks, rails, chained lanterns), landings with stores, a sluice and a diver's corpse.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rooms as R  # noqa: E402
import castle_kit as K  # noqa: E402
import castle_lore as L  # noqa: E402
import structures as S  # noqa: E402
from rooms import isair, have, OPP, DIRS  # noqa: E402
from structures import st, candle  # noqa: E402

G = 30
BANNER = ('banner', 4)
BARREL = ('v', 'barrel|facing=up')
N4 = [('north', (0, -1)), ('south', (0, 1)), ('west', (-1, 0)), ('east', (1, 0))]


def solid(k):
    return k is not None and not isair(k) and S.full_cube(k)


def have_all(seq):
    return [s for s in seq if not isinstance(s, str) or ':' in s or have(s)]


# ------------------------------------------------------------------ geometry of a round tower
def floors_of(t, cx, cz, y0, y1):
    """Floor levels (y of the disk) of a round tower: a full block under the centre with two free cells over it."""
    out = []
    for y in range(y0 - 1, y1):
        if solid(t.at(cx, y, cz)) and isair(t.at(cx, y + 1, cz)) and isair(t.at(cx, y + 2, cz)):
            out.append(y)
    return out


def interior(t, cx, cz, fy, limit=8):
    """The cells of the room on the floor at fy: flood fill from the centre over cells with floor and two free cells over them."""
    seen = {(cx, cz)}
    todo = [(cx, cz)]
    while todo:
        x, z = todo.pop()
        for _, (dx, dz) in N4:
            c = (x + dx, z + dz)
            if c in seen or abs(c[0] - cx) > limit or abs(c[1] - cz) > limit:
                continue
            if solid(t.at(c[0], fy, c[1])) and isair(t.at(c[0], fy + 1, c[1])) and isair(t.at(c[0], fy + 2, c[1])):
                seen.add(c)
                todo.append(c)
    return seen


def rim_cells(t, mask, fy):
    """(x, z, d): mask cells with a wall block on side d (d is the direction the wall lies in)."""
    out = []
    for x, z in mask:
        for d, (dx, dz) in N4:
            if (x + dx, z + dz) not in mask and R.is_wall(t.at(x + dx, fy + 1, z + dz)) and R.is_wall(t.at(x + dx, fy + 2, z + dz)):
                out.append((x, z, d))
    return out


def find_door(t, mask, fy, toward):
    """A doorway through the shell: (rim cell, direction, outside cell, wall cells) whose outside is open ground and walkable, nearest to `toward`."""
    best = None
    for x, z, d in rim_cells(t, mask, fy):
        dx, dz = DIRS[d]
        wall = []
        k = 1
        while k <= 3 and R.is_wall(t.at(x + dx * k, fy + 1, z + dz * k)):
            wall.append((x + dx * k, z + dz * k))
            k += 1
        ox, oz = x + dx * k, z + dz * k
        if not wall or k > 3:
            continue
        ok = all(solid(t.at(ox + dx * j, fy, oz + dz * j)) and isair(t.at(ox + dx * j, fy + 1, oz + dz * j)) and isair(t.at(ox + dx * j, fy + 2, oz + dz * j)) for j in range(0, 3))
        # the cells beside the outside cell stay open too, so the way is not a slit between two walls
        side = [(ox + dz, oz + dx), (ox - dz, oz - dx)]
        ok = ok and sum(1 for sx, sz in side if isair(t.at(sx, fy + 1, sz))) >= 1
        if not ok:
            continue
        score = abs(ox - toward[0]) + abs(oz - toward[1])
        if best is None or score < best[0]:
            best = (score, (x, z), d, (ox, oz), wall)
    return best[1:] if best else None


class Tower:
    def __init__(s, kit, name, cx, cz, y0, y1, toward, plan):
        s.kit, s.t, s.name, s.cx, s.cz, s.y0, s.y1, s.toward, s.plan = kit, kit.t, name, cx, cz, y0, y1, toward, plan
        s.fys = floors_of(s.t, cx, cz, y0, y1)
        s.masks = {fy: interior(s.t, cx, cz, fy) for fy in s.fys}
        s.zones = []
        s.lore = L
        s.ladder = None
        s.door = None

    def top_of(s, i):
        return s.fys[i + 1] if i + 1 < len(s.fys) else s.y1 - 1

    def build(s):
        t, kit = s.t, s.kit
        fys = s.fys
        if len(fys) < 2:
            return
        # the ladder: a rim cell present on every floor with wall behind it all the way up
        key_mask = s.masks[fys[0]]
        cands = []
        for x, z, d in rim_cells(t, key_mask, fys[0]):
            dx, dz = DIRS[d]
            if all(R.is_wall(t.at(x + dx, y, z + dz)) for y in range(fys[0] + 1, fys[-1] + 2)) and all((x, z) in s.masks[f] for f in fys[1:]):
                cands.append((x, z, OPP[d]))
        # the ladder goes opposite the door
        door = find_door(t, key_mask, fys[0], s.toward)
        s.door = door
        if door:
            ox, oz = door[2]
            cands.sort(key=lambda c: -(abs(c[0] - ox) + abs(c[1] - oz)))
        if cands:
            lx, lz, f = cands[0]
            s.ladder = (lx, lz, f)
            for i, fy in enumerate(fys[:-1]):
                nxt = fys[i + 1]
                t.put(lx, nxt, lz, 'air')                       # the hole in the disk above
                for y in range(fy + 1, nxt + 2):
                    t.put(lx, y, lz, st('ladder', facing=f))
        top = fys[-1]
        # the rooms (before the doorway is cut, so the masks and the flood fill see a closed shell)
        for i, fy in enumerate(fys):
            nxt = s.top_of(i)
            rect = (s.cx - 6, s.cz - 6, s.cx + 6, s.cz + 6)
            z = kit.zone(rect, fy, 'tower', h=max(3, nxt - fy - 1))
            z.mask = {c for c in s.masks[fy] if not (s.ladder and (c[0], c[1]) == (s.ladder[0], s.ladder[1]))}
            if s.ladder:
                # the foot and the head of the ladder stay clear
                dx, dz = DIRS[s.ladder[2]]
                z.hard |= {(s.ladder[0] + dx * k, s.ladder[1] + dz * k) for k in range(1, 3)}
            z.entries = []
            if s.ladder:
                dx, dz = DIRS[s.ladder[2]]
                z.entries.append((s.ladder[0] + dx, s.ladder[1] + dz, s.ladder[2]))
            s.zones.append(z)
        if door:
            (rx, rz), d, (ox, oz), wall = door
            dx, dz = DIRS[d]
            for wx, wz in wall:
                for y in (fys[0] + 1, fys[0] + 2):
                    t.put(wx, y, wz, 'air')
            for k in range(0, 3):
                s.zones[0].hard.add((rx - dx * k, rz - dz * k))
            s.zones[0].entries.append((rx, rz, d))

    def rim_free(s, z):
        """Free cells touching a wall, with the direction away from it: where props go."""
        t = s.t
        out = []
        for x, zz in sorted(z.mask):
            if not z.free(x, zz, 1) or (x, zz) in z.hard:
                continue
            for d, (dx, dz) in N4:
                if R.is_wall(t.at(x + dx, z.y + 1, zz + dz)):
                    out.append((x, zz, OPP[d]))
                    break
        return out

    def sign(s, z, sid, skip=()):
        keys = s.lore.sign_keys(sid)
        for x, zz, f in s.rim_free(z):
            if (x, zz) in skip:
                continue
            if s.kit.sign(x, z.y + 3, zz, f, keys):
                return True
        return False

    def props(s, z, seq, n=None, seed=0, stride=2):
        """Props from `seq` against the wall of the round room, in order, around the rim: the rim cells sorted by angle, every `stride`-th one, so there are
        gaps to walk through and the ladder and the doorway stay free."""
        import math
        cells = s.rim_free(z)
        cells.sort(key=lambda c: math.atan2(c[1] - s.cz, c[0] - s.cx))
        if not cells:
            return 0
        seq = have_all(seq)
        off = seed % stride
        placed = 0
        k = 0
        i = off
        guard = 0
        while i < len(cells) and (n is None or placed < n) and guard < 200:
            guard += 1
            x, zz, f = cells[i]
            it = seq[k % len(seq)]
            ax, az = z.ahead(x, zz, f)
            ok = False
            if isinstance(it, tuple) and it[0] == 'v':
                ok = z.put(x, zz, it[1].replace('{f}', f), access=(ax, az))
            elif isinstance(it, tuple) and it[0] == 'banner':
                ok = False
            else:
                ok = z.piece(x, zz, it, f, access=(ax, az))
            k += 1
            i += stride if ok else 1
            placed += 1 if ok else 0
        return placed

    def centre_set(s, z, kind, seed=0):
        """One group on the middle of the room (a table, a map table, a brazier, a statue)."""
        import random
        rng = random.Random(K.h3(s.cx, z.y, s.cz) + seed)
        return s.kit.island(z, kind, s.cx, s.cz, rng) or s.kit.island(z, kind, s.cx + 1, s.cz, rng) or s.kit.island(z, kind, s.cx, s.cz + 1, rng)


# ------------------------------------------------------------------ programs: one function per floor
def floor_plan(prog, tw, i, z):
    """Run the program of the tower for floor i."""
    kit = tw.kit
    spec = prog[min(i, len(prog) - 1)]
    kind = spec.get('kind', 'service')
    tw.props(z, spec.get('props', []), spec.get('n'), seed=i)
    for k in spec.get('centre', []):
        tw.centre_set(z, k, seed=i)
    if spec.get('chest'):
        kit.chest(z, spec['chest'], near=(tw.cx + 3, tw.cz + 3), key=spec.get('key'))
    if spec.get('book'):
        title, author, bid = spec['book']
        cells = tw.rim_free(z)
        for x, zz, f in cells:
            if kit.lectern_in(z, x, zz, f, title, author, tw.lore.book_keys(bid)):
                break
    if spec.get('sign'):
        tw.sign(z, spec['sign'])
    if spec.get('rug'):
        z.carpet([(x, zz) for x, zz in z.mask if abs(x - tw.cx) <= 1 and abs(zz - tw.cz) <= 1], spec['rug'])
    if getattr(tw.lore, 'notes', None):          # the notices of the structure's profile on the walls of every tower floor
        import dungeon_rich as DR
        DR.wall_notes(kit, z, tw.lore, spec.get('layers', 'service'), spec.get('notes', max(2, min(8, len(z.cells()) // 10))), spec.get('wood', 'dark_oak'), seed=i)
    if spec.get('lights', True):
        kit.lights(z, pitch=3)
    kit.layers(z, spec.get('layers', 'service'), density=spec.get('density', .09), webs=False, frames=spec.get('frames', 0), seed=i)
    z.asked += 6


GUARD = [
    dict(props=['weapon_rack', 'dawn_armour_stand', BARREL, 'dawn_bunk_bed', 'weapon_rack', 'dawn_ammunition_crates'], centre=['table'], chest='armoury', sign='watch_post', layers='war'),
    dict(props=['dawn_ammunition_crates', 'weapon_rack', 'dawn_rifle_rack', BARREL, 'dawn_armour_stand'], centre=['crates'], chest='armoury', sign='archers', layers='war'),
    dict(props=['bloodfire_brazier', 'weapon_rack', BARREL, 'dawn_ammunition_crates'], centre=['brazier'], chest='watch', sign='beacon', book=("Beacon Orders", 'Marshal Caius Vell', 'beacon'), layers='war'),
    dict(props=['weapon_rack', 'bloodfire_brazier', 'dawn_armour_stand'], book=("The Sergeant's Watch Log", 'Sergeant Pell', 'watch'), sign='lookout', layers='war', density=.05),
]
OBSERVATORY = [
    dict(props=['vesper_bookcase', 'library_scroll_rack', 'vesper_desk', 'vesper_bookcase', BARREL], centre=['desk'], chest='library', sign='observatory', layers='living'),
    dict(props=['library_globe', 'library_scroll_rack', 'vesper_bookcase', 'library_alchemist_shelf'], centre=['desk'], sign='orrery', layers='living', rug='purple_carpet'),
    dict(props=['library_scroll_rack', 'library_globe', 'vesper_bookcase', 'gothic_candelabra'], centre=['table'], chest='library', book=("Star Charts, Vol. IX", 'Lysander Crowe', 'lens'), layers='living', rug='purple_carpet'),
    dict(props=['library_globe', 'gothic_candelabra', 'library_scroll_rack'], book=("Observations", 'Lysander Crowe', 'astronomer'), layers='living', density=.05),
]
ARCHIVE = [
    dict(props=['vesper_standing_mirror', 'pale_wall_mirror', 'vesper_bookcase', 'vesper_hutch', 'gothic_candelabra'], centre=['statue'], chest='gallery', sign='mask_archive', layers='living'),
    dict(props=['pale_wall_mirror', 'vesper_standing_mirror', 'vesper_wardrobe', 'vesper_weeping_statue', 'gothic_candelabra'], centre=['statue'], book=("The Archive Index", 'Ines Marrow', 'archive'), layers='living', frames=2, rug='red_carpet'),
    dict(props=['vesper_standing_mirror', 'pale_wall_mirror', 'vesper_hutch', 'library_scroll_rack'], centre=['plinth'], chest='atelier', layers='living', frames=2),
    dict(props=['pale_wall_mirror', 'gothic_candelabra', 'vesper_weeping_statue'], layers='living', density=.05),
]
OSSUARY = [
    dict(props=['pale_ossuary_shelf', 'crypt_urn', 'pale_ossuary_shelf', 'skull_pile', 'pale_reliquary_niche'], centre=['grave'], chest='crypt', sign='ossuary', layers='crypt'),
    dict(props=['pale_ossuary_shelf', 'pale_reliquary_niche', 'penitent_candle_rack', 'crypt_urn', 'bone_pile'], centre=['coffin'], book=("The Ossuary Ledger", 'Brother Anselm', 'bones'), layers='crypt'),
    dict(props=['penitent_candle_rack', 'pale_reliquary_niche', 'pale_ossuary_shelf', 'gothic_candelabra'], centre=['brazier'], chest='reliquary', layers='holy'),
    dict(props=['penitent_candle_rack', 'gothic_candelabra', 'crypt_urn'], layers='holy', density=.05),
]
GATE_W = [
    dict(props=['weapon_rack', 'dawn_armour_stand', BARREL, 'dawn_bunk_bed', 'dawn_ammunition_crates'], centre=['table'], chest='armoury', sign='gatehouse', book=("The Gatekeeper's Record", 'Dunmore the Younger', 'gate'), layers='war'),
    dict(props=[('v', 'grindstone|face=floor,facing={f}'), ('v', 'cauldron'), BARREL, 'weapon_rack', ('v', 'grindstone|face=floor,facing={f}')], centre=['cauldron'], sign='winch', book=("Notes on the Portcullis", 'Brenna Ashfall', 'winch'), layers='war'),
]
GATE_E = [dict(GATE_W[0], book=None), dict(GATE_W[1], book=None)]


def dress_towers(kit, P):
    """Every tower of the castle: curtain corners (watch, observatory, mask archive, ossuary), the barbican pair and a doorway for each."""
    t = kit.t
    specs = [('watch', 22, 22, GUARD), ('observatory', 106, 22, OBSERVATORY), ('archive', 22, 106, ARCHIVE), ('ossuary', 106, 106, OSSUARY)]
    zones = []
    out = []
    for name, cx, cz, prog in specs:
        tw = Tower(kit, name, cx, cz, G + 1, G + 1 + 26, (64, 64), P)
        tw.build()
        for i, z in enumerate(tw.zones):
            floor_plan(prog, tw, i, z)
        zones += tw.zones
        out.append(tw)
    for name, gx, prog in (('gate_w', 57, GATE_W), ('gate_e', 71, GATE_E)):
        tw = Tower(kit, name, gx, 108, G + 1, G + 22, (64, 108), P)
        tw.build()
        for i, z in enumerate(tw.zones):
            floor_plan(prog, tw, i, z)
        zones += tw.zones
        out.append(tw)
    return zones, out


# ------------------------------------------------------------------ the cistern
CX1, CZ1, CX2, CZ2 = 71, 31, 99, 55      # inside the cistern walls
DY = 12                                    # water level cell; the causeway is a full block on it, so the walking surface is DY + 1


def dress_cistern(kit, P):
    """A causeway of full blocks (spine along x = 85, cross arm along z = 43) with rails, chained lanterns, four landings with stores, a sluice wheel and a
    diver's last page. The old slabs stay under water where they were."""
    t = kit.t
    zones = []
    cx = 85
    cz = 43
    path = set()
    for z in range(CZ1, CZ2 + 1):
        for x in (cx - 1, cx, cx + 1):
            path.add((x, z))
    for x in range(CX1 - 4, CX2 + 1):
        for z in (cz - 1, cz, cz + 1):
            path.add((x, z))
    for x, z in path:
        if t.at(x, DY, z) in ('water', 'polished_blackstone_bricks', None) or 'slab' in (t.at(x, DY, z) or ''):
            t.put(x, DY, z, 'polished_blackstone_bricks' if (x + z) % 5 else 'cracked_polished_blackstone_bricks')
        for y in (DY + 1, DY + 2, DY + 3):
            if t.at(x, y, z) in ('air', None):
                t.put(x, y, z, 'air')
    # rails: two bars high on the water cells beside the walk, with a gap every sixth cell
    edge = []
    for x, z in sorted(path):
        for dx, dz in DIRS.values():
            nx, nz = x + dx, z + dz
            if (nx, nz) not in path and t.at(nx, DY, nz) == 'water':
                edge.append((nx, nz))
    for i, (x, z) in enumerate(sorted(set(edge))):
        if (x * 7 + z * 3) % 6 and isair(t.at(x, DY + 1, z)):
            t.put(x, DY + 1, z, 'iron_bars')
            t.put(x, DY + 2, z, 'iron_bars')
    # chained lanterns over the causeway every four blocks, one per arm
    top = DY + 10
    lamps = 0
    for z in range(CZ1 + 2, CZ2, 4):
        for x in (cx,):
            lamps += hang(t, x, z, top)
    for x in range(CX1 + 3, CX2, 4):
        if abs(x - cx) > 1:
            lamps += hang(t, x, cz, top)
    # landings: four 9x7 platforms in the corners, each a store with a job, lit by lanterns on chains, lamp posts and braziers (the first version was 5x5 and dim)
    W, D = 9, 7
    landings = [((CX1 + 1, CZ1 + 1, CX1 + W, CZ1 + D), 'sluice'), ((CX2 - W, CZ1 + 1, CX2 - 1, CZ1 + D), 'stores'),
                ((CX1 + 1, CZ2 - D, CX1 + W, CZ2 - 1), 'diver'), ((CX2 - W, CZ2 - D, CX2 - 1, CZ2 - 1), 'lamp')]
    for rect, kind in landings:
        x1, z1, x2, z2 = rect
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if t.at(x, DY, z) == 'water':
                    t.put(x, DY, z, 'polished_blackstone_bricks' if (x + z) % 2 else 'stone_bricks')
        # a two-wide bridge from the landing to the nearest arm
        if kind in ('sluice', 'diver'):
            xs = range(x2 + 1, cx - 1)
        else:
            xs = range(cx + 2, x1)
        zc = (z1 + z2) // 2
        for x in xs:
            for dz in (0, 1):
                if t.at(x, DY, zc + dz) == 'water':
                    t.put(x, DY, zc + dz, 'polished_blackstone_bricks')
        z = kit.zone(rect, DY, 'cistern_' + kind, h=8)
        zones.append(z)
        if kind == 'sluice':
            kit.scatter(z, have_all(['street_barrel_stack', 'weapon_rack', 'gothic_candelabra', 'dawn_ammunition_crates']), 6, seed=1)
            for dx, dz in ((2, 2), (6, 4)):
                z.put(x1 + dx, z1 + dz, 'grindstone|face=floor,facing=north')
            kit.islands(z, ['barrels', 'lamp', 'crates'], pitch=3, inset=2, seed=11)
            kit.lectern_in(z, x1 + 3, z1, 'south', "A Cistern Keeper's Notes", 'Hob Tillet', L.book_keys('cistern'))
            kit.sign(x1 + 2, DY + 3, z1 - 1, 'south', L.sign_keys('sluice'), 'dark_oak') if not isair(t.at(x1 + 2, DY + 3, z1 - 1)) else None
        elif kind == 'stores':
            kit.scatter(z, have_all(['street_crate_stack', 'street_barrel_stack', 'street_sack_pile', BARREL]), 9, seed=2)
            kit.islands(z, ['crates', 'barrels', 'lamp', 'brazier'], pitch=3, inset=2, seed=12)
            kit.chest(z, 'cistern_store', near=(x2, z1), barrel=True)
        elif kind == 'diver':
            kit.scatter(z, have_all(['skeleton_remains', 'bone_pile', 'crypt_urn', 'scattered_bones']), 6, seed=3)
            kit.islands(z, ['lamp', 'ossuary', 'brazier', 'grave'], pitch=3, inset=2, seed=13)
            kit.chest(z, 'diver', near=(x1, z2))
            kit.lectern_in(z, x1 + 2, z2, 'north', "A Diver's Last Page", 'Unsigned', L.book_keys('diver'))
        else:
            kit.scatter(z, have_all(['gothic_candelabra', 'street_crate_stack', BARREL, 'bloodfire_brazier']), 7, seed=4)
            kit.islands(z, ['lamp', 'candelabra', 'crates', 'brazier'], pitch=3, inset=2, seed=14)
            kit.chest(z, 'cistern_store', near=(x1, z1), barrel=True)
        for px, pz in (((x1 + x2) // 2, (z1 + z2) // 2), (x1 + 2, z1 + 2), (x2 - 2, z2 - 2)):
            hang(t, px, pz, DY + 10, soul=False)
        kit.layers(z, 'service', density=.08, webs=False, frames=0, seed=7)
    # tools/walk_check.py: the diver's cache (a chest in a 3 x 3 x 3 flooded pit under the west landing, x 72..74, z 52..54, y 9..11) was shut in by the landing
    # floor. A two-wide well in the floor, flush with it, lets a swimmer dive to the chest.
    for x in (73, 74):
        for y in (12,):
            if t.at(x, y, 53) not in (None, 'air', 'water'):
                t.put(x, y, 53, 'water')
    return zones


def hang(t, x, z, top, soul=True):
    """A chain from the ceiling and a lantern at its foot, over the causeway (a soul lantern) or a landing (a plain lantern, light 15)."""
    y = top
    while y < top + 6 and isair(t.at(x, y, z)):
        y += 1
    if isair(t.at(x, y, z)) or not R.is_wall(t.at(x, y, z)):
        return 0
    for yy in range(y - 1, y - 5, -1):
        if not isair(t.at(x, yy, z)):
            return 0
    for yy in range(y - 1, y - 4, -1):
        t.put(x, yy, z, 'iron_chain|axis=y')
    t.put(x, y - 4, z, ('soul_lantern' if soul else 'lantern') + '|hanging=true')
    return 1
