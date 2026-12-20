"""Light and orientation pass for the single-piece structures (castles, cathedrals, keeps, shrines, camps ...).

The dungeons get the full room-by-room treatment in dungeon_dress.py. The 38 single templates keep the rooms their generators
built; this pass fixes the two faults that every one of them shared:
  * indoor floor at block light 0 (monsters spawn there and the player cannot read the room): lantern posts on wall blocks are
    stood against walls until no walkable indoor cell is dark (rooms.lamp_posts, same routine as the dungeons);
  * wall furniture (racks, thrones, shrines, bookcases ...) facing into the wall: rooms.orient_props turns it to the open side.
Only air cells and blockstates change; block entities, jigsaws, chests and spawners are never touched. Safe to run twice.

    python tools/castle_dress.py            all singles
    python tools/castle_dress.py ivory_keep one or more ids
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import gore_dressing as G
import rooms as R
import single_rooms as SR
import single_zones as SZ
import hollow_dress as HD
import flight_dress as FD
import structures as S

STRUCT = Path(__file__).resolve().parent.parent / 'src/main/resources/data/noctis/structure'
SKIP = {'ashen_warcamp', 'bjornheim_steading', 'cinder_forge_city', 'dawn_bastion', 'frostfang_lodge', 'pale_necropolis', 'penitent_fortress',
        'thorn_capital', 'vesper_castle', 'vesper_town'}
STYLE = {'dawn_chapel': 'dawn', 'gunwarden_watchtower': 'dawn', 'hunter_village': 'dawn', 'hunters_last_stand': 'dawn', 'witchfinder_pyre': 'dawn',
         'lantern_hospice': 'dawn', 'frost_longhouse': 'frost', 'winter_lodge': 'frost', 'winter_moot': 'frost', 'bjorn_longship': 'frost',
         'fang_hold': 'frost', 'ember_bastion': 'dawn', 'seraph_gate': 'dawn', 'cinder_palace': 'cinder', 'ivory_keep': 'pale', 'penitent_monastery': 'penitent',
         'sunken_cathedral': 'penitent', 'capela': 'penitent'}


def ids():
    """The single-piece templates: top-level NBT files that are not a dungeon's start piece (those are dressed by dungeon_dress.py)."""
    dungeons = {p.name for p in (STRUCT / 'dungeons').iterdir() if p.is_dir()}
    return sorted(p.stem for p in STRUCT.glob('*.nbt') if p.stem not in SKIP and p.stem not in dungeons)


# single cells hand-cleared after the audit: a door's approach must be free (a fence or a mirror stood in the way)
FIXES = {'dawn_chapel': [((21, 11, 41), 'air')], 'vesper_manor': [((24, 21, 9), 'air'), ((24, 37, 8), 'polished_blackstone_bricks')]
                         # a ladder from the attic room up through the floor to the loft under the ridge
                         + [((24, y, 9), 'ladder|facing=south') for y in range(27, 38)],
         # floating props get something to stand on: a counter under the wall shelves, a plinth under the cauldron and the font
         'arcanum_observatory': [((x, 4, 27), 'spruce_planks') for x in (21, 22, 23)], 'gunwarden_watchtower': [((13, 9, 17), 'bookshelf')],
         'bloodmaw_camp': [((23, 6, 10), 'blackstone')], 'penitent_monastery': [((36, 1, 23), 'sandstone_bricks')],
         # thorn_court: the two-block dais of the throne is climbed by two steps (z27 at the floor, z26 on the dais), the third stair of the old flight stood on the carpet
         'vharn_citadel': [((53, y, z), 'air') for y in (3, 4) for z in (5, 6)] + [((56, 3, 5), 'air'), ((7, 3, 58), 'air')],
         # circulo: a calcite cross inlaid in the floor with four amethyst nodes round the offering barrel, clusters growing from the nodes
         'circulo': ([((5, 0, z), 'calcite') for z in (2, 3, 4, 6, 8)] + [((x, 0, 5), 'calcite') for x in (2, 3, 4, 6, 7, 8)]
                     + [((x, 0, z), 'amethyst_block') for x in (4, 6) for z in (4, 6)]
                     + [((x, 1, z), 'amethyst_cluster|facing=up,waterlogged=false') for x in (4, 6) for z in (4, 6)]),
         # velvet_caravan: the smugglers' barrel sat in solid dirt under a trapdoor. A three by three cellar now opens under the hatch (one block to the west), a ladder
         # down, the barrel against the east wall
         'velvet_caravan': ([((x, y, z), 'air') for x in (16, 17, 18) for z in (17, 18, 19) for y in (1, 2)] + [((16, 1, 18), 'ladder|facing=east'), ((16, 2, 18), 'ladder|facing=east'),
                            ((17, 3, 18), 'dark_oak_planks'), ((16, 3, 18), 'dark_oak_trapdoor|facing=west')]),
         'thorn_court': ([((x, 3, 27), 'air') for x in range(38, 51)] + [((x, 2, 27), 'polished_blackstone_brick_stairs|facing=north,half=bottom,shape=straight') for x in range(38, 51)]
                         + [((x, 3, 26), 'polished_blackstone_brick_stairs|facing=north,half=bottom,shape=straight') for x in range(38, 51)])}


POST = {'velvet_caravan': [((16, 4, 18), 'air')],      # the cell over the cellar hatch stays free
        'gunwarden_watchtower': [((23, 27, 11), 'air')]}   # a hanging lantern the war room put in a wall niche with nothing above it

# block entities carried to a better cell after the audit: (old cell, new cell, state of the new cell, state the old cell becomes).
# A spawner of the longship sat in the stern gunwale (shut in); a chest of the watchtower stood in the middle of the floor.
MOVES = {'bjorn_longship': [((13, 11, 15), (16, 11, 13), None, 'spruce_planks')],
         'gunwarden_watchtower': [((19, 18, 16), (20, 18, 15), 'chest|facing=west,type=single', 'air')],
         'velvet_caravan': [((17, 2, 18), (18, 1, 18), 'barrel|facing=up', 'air')]}


def move_entities(f, name):
    pal = f['palette']
    by_pos = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}

    def state(k):
        for i, c in enumerate(pal):
            if G.state_key(c) == k:
                return i
        pal.append(G.state_compound(k))
        return len(pal) - 1
    n = 0
    for old, new, st_new, st_old in MOVES.get(name, []):
        e = by_pos.get(old)
        if e is None or 'nbt' not in e:
            continue                                  # already moved (the pass is idempotent)
        other = by_pos.get(new)
        if other is not None:
            f['blocks'].remove(other)
        e['pos'] = G.nb.List[G.nb.Int]([G.nb.Int(v) for v in new])
        if st_new:
            e['state'] = G.nb.Int(state(st_new))
        f['blocks'].append(G.nb.Compound(pos=G.nb.List[G.nb.Int]([G.nb.Int(v) for v in old]), state=G.nb.Int(state(st_old))))
        n += 1
    return n


# themed spawners for rebuilt rooms: pos of the spawner block, the mob id, the box of the floor inlay under it (a 3 x 3 plinth, nothing round it for two blocks)
SPAWNERS = {
    'cinder_palace': [dict(pos=(58, 5, 31), mob='noctis:ash_revenant', base=(57, 4, 30, 59, 4, 32)),       # barracks, south end: the ash revenants the garrison left
                      dict(pos=(58, 5, 52), mob='noctis:cinder_imp', base=(57, 4, 51, 59, 4, 53))],        # foundry gallery: cinder imps out of the forge
}

NO_CHOKE = {'penitent_monastery', 'thorn_court', 'dawn_chapel', 'vharn_citadel'}          # rebuilt singles whose doorways must stay free of lamp posts


def dress(name):
    path = STRUCT / (name + '.nbt')
    import lift as LF
    LF.unlift(name)                  # a raised template (crypt under the floor) is lowered again: every pass works on the unraised one
    f, t = G.load(path, name)
    t.id = name
    t.tiles = {}
    chests0 = set()
    for b in f['blocks']:
        pos = tuple(int(v) for v in b['pos'])
        if 'nbt' in b and R.base(t.b.get(pos)) == 'chest':
            t.tiles[pos] = {'id': 'minecraft:chest'}
            chests0.add(pos)
    before = dict(t.b)
    for pos, k in FIXES.get(name, []):
        t.b[pos] = k
    turned = FD.flip_reversed(t)
    if turned:
        print('  stairs turned the right way up:', turned)
    flights = FD.apply(t, name)
    if flights:
        print('  flights:', flights)
    cuts = FD.apply_doors(t, name, tuple(int(v) for v in f['size']))
    if cuts:
        print('  doors cut:', len(cuts), cuts[:8])
    if name == 'blood_cathedral':
        import cathedral_build as CB
        CB.upper(t)
    hollow = HD.apply(t, name, tuple(int(v) for v in f['size']))   # floors, stairs and rooms in the hollow towers (before the unlisted cells are filled)
    if hollow:
        print('  hollow:', hollow)
    # A cell the template does not list is the world's own terrain, so it counts as solid here (a chest must never be moved into rock).
    sx, sy, sz = (int(v) for v in f['size'])
    holes = [(x, y, z) for x in range(sx) for y in range(sy) for z in range(sz) if (x, y, z) not in t.b]
    for q in holes:
        t.b[q] = 'stone'
    spawners = []
    for sp in SPAWNERS.get(name, []):
        x, y, z = sp['pos']
        bx1, by1, bz1, bx2, by2, bz2 = sp['base']
        if t.b.get(sp['pos']) == 'spawner':
            spawners.append(sp)
            continue
        clear = all(R.isair(t.b.get((a, yy, c))) or t.b.get((a, yy, c)) is None for a in range(bx1, bx2 + 1) for c in range(bz1, bz2 + 1) for yy in (y, y + 1))
        if not clear:
            print('  spawner area not clear, skipped:', sp['pos'])
            continue
        for a in range(bx1, bx2 + 1):
            for c in range(bz1, bz2 + 1):
                t.b[(a, by1, c)] = 'chiseled_polished_blackstone'
        t.b[sp['pos']] = 'spawner'
        for a, c in ((bx1, bz1), (bx2, bz1), (bx1, bz2), (bx2, bz2)):
            t.b[(a, y, c)] = 'polished_blackstone_brick_wall'
            t.b[(a, y + 1, c)] = 'soul_lantern|hanging=false'
        spawners.append(sp)
    import castle_plans as CP
    import castle_rooms as CR
    if name in CP.AUTHORED:        # round 10: every room has a purpose chosen by the faction (castle_plans.py), the generic pass is skipped
        rooms_done = CR.furnish(t, name, STYLE.get(name, 'vesper'), CP.zones(name, t))
        for sp in getattr(t, 'room_spawners', []):
            spawners.append(sp)
    else:
        rooms_done = SR.furnish(t, (sx, sy, sz), name, STYLE.get(name, 'vesper')) if name in SR.APPLY else []
    rooms_done += SZ.furnish(t, name, STYLE.get(name, 'vesper'))
    n_orient = R.orient_props(t)
    placed, left = R.lamp_posts(t, None, STYLE.get(name, 'vesper'), rounds=10, spacing=8, no_choke=name in NO_CHOKE)
    if name == 'blood_cathedral':
        print('  pockets plugged:', CB.plug(t, (sx, sy, sz), (18, 1, 2)))
    # chests: against a wall, front and lid free, facing the room; one in the open or shut in moves to the nearest wall cell of its floor.
    kept, turned, moved, stuck = R.settle_chests(t)
    hole_set = set(holes)
    for pos in list(t.tiles):
        # a chest still shut in rock (the template does not list the cells round it): carve its niche, lid and front, so it can be opened
        x, y, z = pos
        key = t.b.get(pos, '')
        face = R._unpack(key)[1].get('facing', 'south') if hasattr(R, '_unpack') else 'south'
        dx, dz = R.DIRS.get(face, (0, 1))
        for q in ((x, y + 1, z), (x + dx, y, z + dz), (x + dx, y + 1, z + dz)):
            if q in hole_set and t.b.get(q) == 'stone':
                t.b[q] = 'air'
    for q in holes:
        if t.b.get(q) == 'stone':
            del t.b[q]
    # doorways last, after the fill of unlisted cells is undone: steps, no plants, hand cuts, nothing in either doorway cell
    for pos, k in POST.get(name, []):                      # cells a lamp or a prop must not take (run after the lamps)
        t.b[pos] = k
    FD.add_sills(t)                   # a door onto ground one block lower gets a step
    FD.clear_doorways(t)                                   # plants and hedges never stand in a doorway
    FD.manual_cuts(t, name)                                # lamp posts and props never close a hand-cut door again
    for (cx_, cy_, cz_, cd_) in cuts:                      # nor a door cut between rooms: whatever furniture, lamp or plant stands in either doorway cell is cleared
        if cd_ in FD.DIRS:
            ddx, ddz = FD.DIRS[cd_]
            for sg in (-1, 1):
                for yy in (cy_, cy_ + 1):
                    k_ = t.b.get((cx_ + sg * ddx, yy, cz_ + sg * ddz))
                    if k_ is None:
                        t.b[(cx_ + sg * ddx, yy, cz_ + sg * ddz)] = 'air'
                    elif not R.isair(k_) and not FD.solid(k_):
                        t.b[(cx_ + sg * ddx, yy, cz_ + sg * ddz)] = 'air'
    pal = f['palette']
    index = {}
    for i, c in enumerate(pal):
        index.setdefault(G.state_key(c), i)
    by_pos = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}
    count = 0
    # a moved chest takes its block entity along: swap the two block entries
    gone = chests0 - set(t.tiles)
    came = set(t.tiles) - chests0
    pairs = []
    free_new = set(came)
    for old in sorted(gone):
        new = min(free_new, key=lambda q: abs(q[0] - old[0]) + abs(q[1] - old[1]) + abs(q[2] - old[2]))
        free_new.discard(new)
        pairs.append((old, new))
    for old, new in pairs:
        e = by_pos[old]
        e['pos'] = G.nb.List[G.nb.Int]([G.nb.Int(v) for v in new])
        other = by_pos.get(new)
        if other is not None:
            other['pos'] = G.nb.List[G.nb.Int]([G.nb.Int(v) for v in old])
        by_pos[new] = e
        if other is not None:
            by_pos[old] = other
        else:
            del by_pos[old]
        before[new] = None   # force the state write below for both cells
        before[old] = None
    for pos, k in t.b.items():
        if before.get(pos) == k:
            continue
        b = by_pos.get(pos)
        if b is not None and 'nbt' in b and R.base(k) != 'chest':
            continue
        if k not in index:
            pal.append(G.state_compound(k))
            index[k] = len(pal) - 1
        if b is None:
            b = G.nb.Compound(pos=G.nb.List[G.nb.Int]([G.nb.Int(v) for v in pos]))
            f['blocks'].append(b)
            by_pos[pos] = b
        b['state'] = G.nb.Int(index[k])
        count += 1
    for pos, table in getattr(t, 'hollow_tiles', {}).items():   # chests the hollow pass placed get their block entity (a loot table)
        b = by_pos.get(pos)
        if b is not None and 'nbt' not in b:
            b['nbt'] = G.nb.Compound(id=G.nb.String('minecraft:chest'), LootTable=G.nb.String(table))
    for sp in spawners:
        b = by_pos.get(sp['pos'])
        if b is not None and 'nbt' not in b:
            b['nbt'] = G.nb.Compound(id=G.nb.String('minecraft:mob_spawner'), Delay=G.nb.Int(20),
                                     SpawnData=G.nb.Compound(entity=G.nb.Compound(id=G.nb.String(sp['mob']))))
    count += move_entities(f, name)
    G.save(f, path)
    if name in LF.LIFT:
        import cathedral_build as CB
        LF.lift(name)
        print('  crypt cells:', CB.crypt(name))
    import connect_floors as CF                      # a way in (stairs, ladder or door) to every floor the flood fill cannot reach
    for line in CF.apply(name, quiet=True)[0]:
        print('  connect:', line)
    import story_pass as STP                         # the notices and lecterns of tools/rich_<id>.py (a structure without a profile is left alone)
    STP.apply(name, quiet=True)
    print(f'{name:24s} lamps={placed:<4} dark left={left:<4} oriented={n_orient} rooms={len(rooms_done)} chests kept={kept} turned={turned} moved={moved} stuck={stuck} cells changed={count}', flush=True)


def main():
    todo = [a for a in sys.argv[1:] if not a.startswith('-')] or ids()
    for n in todo:
        dress(n)


if __name__ == '__main__':
    main()
