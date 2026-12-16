"""Audit the inside of every structure template: furniture that floats, chests that cannot open or sit in the
middle of a room, stairs that lead nowhere, blocked doors, rooms that are bare or crowded.

    python tools/audit_interiors.py                    # all structures, summary table
    python tools/audit_interiors.py vesper_town        # one structure (folder or file stem), with coordinates
    python tools/audit_interiors.py --json out.json    # machine-readable result

A structure id groups its pieces: dungeons/<id>/*.nbt and <id>.nbt are one structure. Coordinates are piece-local
(x, y, z) of the template, so a finding can be found by loading that template.
"""
from pathlib import Path
import json, os, re, sys
import numpy as np
import nbtlib

S = Path(os.environ.get('NOCTIS_STRUCT') or (Path(__file__).resolve().parents[1] / 'src/main/resources/data/noctis/structure'))

AIR = {'air', 'cave_air', 'void_air', 'structure_void', 'jigsaw'}
# Blocks you can walk through or that never carry weight.
THIN = re.compile(r'(_carpet|_rug|rug_corner|rug_edge|_runner|_button|pressure_plate|torch|lantern|candle|_sign|banner|rail|vine|ladder|'
                  r'cobweb|flower|grass|fern|sapling|mushroom|sweet_berry|water|lava|chain|tripwire|lever|_head|_skull|'
                  r'pane|bars|snow$|fire|redstone_wire|string|scaffolding|bloom|roots|moss$|carrots|wheat|potatoes|beetroots|_stem|bush|petals|drapery|curtain|'
                  r'blood_pool|blood_splatter|spilled_blood|skeleton_remains)')
DOOR = re.compile(r'(_door$|_gate$)')
STAIR = re.compile(r'_stairs$')
CHEST = re.compile(r'(^|_)chest$|_chest_|strongbox|coffer')
GROUND = re.compile(r'(chair|armchair|stool|(^|_)bench|settle|pew_|throne|sofa|couch|(^|_)table|desk|(^|_)bed$|_bed_|bunk_bed|canopy_bed|'
                    r'(^|_)chest$|barrel|wardrobe|(^|_)shelf|bookcase|bookshelf|cabinet|crate|lectern|brazier|street_lamp|'
                    r'statue|mannequin|anvil|furnace|cauldron|piano|harpsichord|(^|_)font$|standing_mirror|ivory_clock|grandfather_clock|coffin|sarcophag)')
HANG = re.compile(r'(wall_|hanging|eave|bracket|chandelier|banner|sconce)')
FURN = re.compile(r'(chair|armchair|stool|(^|_)bench|settle|(^|_)pew|throne|sofa|couch|(^|_)table|desk|(^|_)bed($|_)|barrel|wardrobe|(^|_)shelf|bookcase|bookshelf|'
                  r'cabinet|crate|lectern|piano|harpsichord|coffin|sarcophag|fireplace|(^|_)stove|(^|_)loom$|cauldron|anvil|forge|statue|mannequin|'
                  r'(^|_)rack|mirror|clock|crucifix|brazier|altar|trunk|hutch|bedroll|pallet|(^|_)cot$|gramophone|globe|orrery|chest$)')
LOST = re.compile(r'(chair|armchair|stool|(^|_)table|desk|(^|_)bed($|_)|wardrobe|bookcase|piano|harpsichord|sofa|couch|settle|hutch|trunk|lectern|(^|_)mirror($|_)|'
                  r'grandfather_clock|gramophone|fireplace|(^|_)shelf|cabinet|vanity|dresser)')
CLOTH = re.compile(r'tent_roof|tent_ridge|awning|canopy|valance')
OUTDOOR = re.compile(r'(park_bench|bone_table|signpost|notice_board|market_stall|(^|_)well$|fountain|crate_stack|barrel_stack|sack_pile|prisoner_cage|training_dummy|street_lamp|weeping_statue|angel_statue)')
LAMP = re.compile(r'(street_lamp|lamp_post)')
OUTSIDE = []  # blocks whose position lies outside the size the template declares
FACING = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}


def name_of(entry):
    return str(entry['Name']).split(':', 1)[1]


def load(path):
    d = nbtlib.load(path)
    sx, sy, sz = (int(v) for v in d['size'])
    names = [name_of(p) for p in d['palette']]
    props = [{str(k): str(v) for k, v in (p['Properties'].items() if 'Properties' in p else [])} for p in d['palette']]
    grid = np.full((sx, sy, sz), -1, dtype=np.int32)
    for b in d['blocks']:
        x, y, z = (int(v) for v in b['pos'])
        if not (0 <= x < sx and 0 <= y < sy and 0 <= z < sz):
            OUTSIDE.append((Path(path).name, names[int(b['state'])], x, y, z))
            continue
        grid[x, y, z] = int(b['state'])
    return grid, names, props


def from_blocks(blocks, size):
    """(grid, names, props) from an in-memory {(x, y, z): 'name|k=v'} dict (a generator's template), for audit_arrays."""
    sx, sy, sz = size
    names, props, index = [], [], {}
    grid = np.full((sx, sy, sz), -1, dtype=np.int32)
    for (x, y, z), k in blocks.items():
        if not (0 <= x < sx and 0 <= y < sy and 0 <= z < sz):
            continue
        if k not in index:
            nm, _, pr = k.partition('|')
            index[k] = len(names)
            names.append(nm.split(':', 1)[-1])
            props.append(dict(kv.split('=', 1) for kv in pr.split(',') if '=' in kv))
        grid[x, y, z] = index[k]
    return grid, names, props


ROADS = {}   # settlement id -> (road block names, kerb block names) (tools/furnished/<id>.json, keys _road and _kerb)


def road_names(sid):
    if sid not in ROADS:
        p = Path(__file__).resolve().parent / 'furnished' / (sid + '.json')
        try:
            d = json.loads(p.read_text(encoding='utf8'))
            ROADS[sid] = (set(d.get('_road', [])), set(d.get('_kerb', [])))
        except (OSError, ValueError):
            ROADS[sid] = (set(), set())
    return ROADS[sid]


OPEN_SQUARE = [False]      # a ward's square or cloister court: its settles are garden benches


def audit_piece(path):
    grid, names, props = load(path)
    rel = Path(path).relative_to(S)
    OPEN_SQUARE[0] = rel.parts[0] == 'wards' and bool(re.search(r'square|cloister', rel.stem))
    sid = rel.parts[1] if rel.parts[0] == 'towns' and len(rel.parts) > 2 else (rel.stem if rel.parts[0] != 'towns' else rel.stem)
    return audit_arrays(grid, names, props, road_names(sid))


def masks(grid, names, props):
    """The boolean layers every check reads: air, thin, solid, steppy, free, floor, ceil, interior (a standable cell under a ceiling
    with a wall on both sides of both axes) and the palette index grid g."""
    sx, sy, sz = grid.shape
    kind = np.array([n for n in names] + ['air'], dtype=object)
    airish = np.array([n in AIR for n in names] + [True])
    thin = np.array([bool(THIN.search(n)) for n in names] + [True])
    g = np.where(grid < 0, len(names), grid)
    is_air = airish[g]
    solid = ~(is_air | thin[g])
    steppy = np.array([bool(re.search(r'(_stairs|_slab)$', n)) for n in names] + [False])[g]       # a stoop step in front of a door is walkable
    # Interior cells: free cell standing on something, with a ceiling within 8 and walls on both sides of both axes.
    free = is_air | thin[g]
    floor = np.zeros_like(solid)
    floor[:, 1:, :] = solid[:, :-1, :] & free[:, 1:, :]
    ceil = np.zeros_like(solid)
    ceil8 = np.zeros_like(solid)                    # covered within eight blocks: what counts as 'under a roof' for outdoor props
    proplike = np.array([bool(OUTDOOR.search(n) or GROUND.search(n)) for n in names] + [False])[g]
    roofsolid = solid & ~proplike                 # a lamp post or a tall piece is not a roof over itself
    for h in range(1, 9):
        ceil8[:, :-h, :] |= roofsolid[:, h:, :]
    for h in range(1, 49):                      # halls and naves are up to 25 high, a 46-wide Pale nave 38 under its ridge
        ceil[:, :-h, :] |= solid[:, h:, :]
    def has_wall(arr, axis, forward):
        r = np.zeros_like(arr)
        cur = np.zeros_like(arr)
        n = arr.shape[axis]
        sl = [slice(None)] * 3
        idx = range(n - 1, -1, -1) if forward else range(n)
        for i in idx:
            sl[axis] = i
            r[tuple(sl)] = cur[tuple(sl)]
            cur[tuple(sl)] = cur[tuple(sl)] | solid[tuple(sl)]
            # propagate the running OR in the direction of travel
            if forward:
                nxt = i - 1
            else:
                nxt = i + 1
            if 0 <= nxt < n:
                sl2 = list(sl)
                sl2[axis] = nxt
                cur[tuple(sl2)] = cur[tuple(sl)]
        return r
    wx = has_wall(solid, 0, True) & has_wall(solid, 0, False)
    wz = has_wall(solid, 2, True) & has_wall(solid, 2, False)
    head = np.zeros_like(solid)                  # a player needs two free cells: a one-block gap under a corbel or an eave is not a room
    head[:, :-1, :] = ~solid[:, 1:, :]
    wet = np.array([n in ('water', 'lava') for n in names] + [False])[g]
    interior = floor & ceil & wx & wz & head & ~wet     # a pool is not a room
    cover24 = np.zeros_like(solid)
    for h in range(1, 25):
        cover24[:, :-h, :] |= solid[:, h:, :]
    sky = ~cover24                                      # open to the sky within 24 blocks
    outdoor = sky.copy()                                # a cell beside an open column is a street or a yard, even under an eave
    for ax in (0, 2):
        outdoor |= np.roll(sky, 1, axis=ax) | np.roll(sky, -1, axis=ax)
    return dict(outdoor=outdoor, g=g, is_air=is_air, thin=thin, solid=solid, steppy=steppy, free=free, floor=floor, ceil=ceil, ceil8=ceil8, interior=interior, airish=airish)


def carriage_layer(layer, kerb):
    """Carriageway cells of one storey: street-material cells that are not part of a plaza (paving filling 85 percent of a 9 x 9 window) and
    either lie in the two outer rows of the piece or sit in a run of 4 to 6 cells along an axis (a street, not a pavement or a yard).
    Shared by the audit and by city_dressing.py so that both agree on what the carriageway is."""
    sx, sz = layer.shape
    lx = np.zeros(layer.shape, dtype=np.int16)
    lz = np.zeros(layer.shape, dtype=np.int16)
    for z in range(sz):
        row = layer[:, z]
        x = 0
        while x < sx:
            if row[x]:
                e = x
                while e < sx and row[e]:
                    e += 1
                lx[x:e, z] = e - x
                x = e
            else:
                x += 1
    for x in range(sx):
        col = layer[x, :]
        z = 0
        while z < sz:
            if col[z]:
                e = z
                while e < sz and col[e]:
                    e += 1
                lz[x, z:e] = e - z
                z = e
            else:
                z += 1
    paved = (layer | kerb).astype(np.float32)
    pad = np.pad(paved, 4)
    dens = np.zeros_like(paved)
    for dx in range(9):
        for dz in range(9):
            dens += pad[dx:dx + sx, dz:dz + sz]
    plaza = dens >= 0.85 * 81
    edge = np.zeros_like(layer)
    edge[:2, :] = True
    edge[-2:, :] = True
    edge[:, :2] = True
    edge[:, -2:] = True
    return layer & ~plaza & (edge | (((lx >= 4) & (lx <= 6)) | ((lz >= 4) & (lz <= 6))))


def audit_arrays(grid, names, props, roads=((), ())):
    sx, sy, sz = grid.shape
    M = masks(grid, names, props)
    g, is_air, thin, solid, steppy, free, floor, ceil, interior, airish = (M[k] for k in ('g', 'is_air', 'thin', 'solid', 'steppy', 'free', 'floor', 'ceil', 'interior', 'airish'))
    out = {'floating': [], 'blocked_chest': [], 'open_chest': [], 'dead_stair': [], 'blocked_door': [], 'floating_cover': [], 'foot_blocked': [], 'bad_ladder': [], 'lost': [], 'road_prop': [], 'lamp_off': [], 'prop_door': [], 'lamp_cluster': [], 'lamp_gap': [], 'dark': []}
    cells = int(interior.sum())
    furn_cells = 0
    chests = 0
    beds = 0
    for (x, y, z), idx in np.ndenumerate(grid[:, :, :1]) if False else []:
        pass
    # Per-block checks.
    for pid, n in enumerate(names):
        if n in AIR:
            continue
        where = np.argwhere(grid == pid)
        if not len(where):
            continue
        p = props[pid]
        if FURN.search(n) and not HANG.search(n):
            furn_cells += len(where)
        if (GROUND.search(n) or OUTDOOR.search(n)) and not HANG.search(n):
            for x, y, z in where:
                if y > 0 and airish[g[x, y - 1, z]] and not (p.get('part') == 'head' and n.endswith('bed') and False):
                    out['floating'].append((n, int(x), int(y), int(z)))
        if THIN.search(n) and re.search(r'(_carpet|_rug|rug_corner|rug_edge|_runner)$', n):
            for x, y, z in where:
                if y > 0 and airish[g[x, y - 1, z]]:
                    out['floating_cover'].append((n, int(x), int(y), int(z)))
        if CHEST.search(n):
            for x, y, z in where:
                chests += 1
                if y + 1 < sy and solid[x, y + 1, z]:
                    out['blocked_chest'].append((n, int(x), int(y), int(z)))
                walls = sum(1 for dx, dz in FACING.values() if 0 <= x + dx < sx and 0 <= z + dz < sz and solid[x + dx, y, z + dz])
                if walls == 0 and interior[x, y, z]:
                    out['open_chest'].append((n, int(x), int(y), int(z)))
        if DOOR.search(n) and p.get('half', 'lower') == 'lower':
            for x, y, z in where:
                ax = p.get('facing', 'north')
                dx, dz = FACING.get(ax, (0, -1))
                ok = lambda a, b: 0 <= a < sx and 0 <= b < sz
                f = ok(x + dx, z + dz) and solid[x + dx, y, z + dz] and solid[x + dx, min(y + 1, sy - 1), z + dz]
                b = ok(x - dx, z - dz) and solid[x - dx, y, z - dz] and solid[x - dx, min(y + 1, sy - 1), z - dz]
                if f or b or any(ok(x + sg * dx, z + sg * dz) and not ((free[x + sg * dx, y, z + sg * dz] or steppy[x + sg * dx, y, z + sg * dz]) and free[x + sg * dx, min(y + 1, sy - 1), z + sg * dz]) for sg in (1, -1)):
                    out['blocked_door'].append((n, int(x), int(y), int(z)))
        if n == 'ladder':
            for x, y, z in where:
                dx0, dz0 = FACING.get(p.get('facing', 'north'), (0, -1))
                a0, c0 = x - dx0, z - dz0
                if not (0 <= a0 < sx and 0 <= c0 < sz and solid[a0, y, c0]):
                    out['bad_ladder'].append((n, int(x), int(y), int(z)))       # nothing to hang on: the ladder drops off in game
                if y > 0 and grid[x, y - 1, z] == pid:
                    continue                       # judge the foot of each ladder only
                dx, dz = FACING.get(p.get('facing', 'north'), (0, -1))
                a, c2 = x + dx, z + dz
                if 0 <= a < sx and 0 <= c2 < sz and not (free[a, y, c2] and free[a, min(y + 1, sy - 1), c2]):
                    out['foot_blocked'].append((n, int(x), int(y), int(z)))
        if LOST.search(n) and not n.startswith('street_') and not HANG.search(n) and 'bone_table' not in n and not (n.endswith('_settle') and OPEN_SQUARE[0]):     # the pack's open-air feast tables are camp furniture
            for x, y, z in where:
                if not ceil[x, y, z]:                # under the open sky: indoor furniture left in a street, a yard or on a roof
                    if any(g[x, yy, z] < len(names) and CLOTH.search(names[g[x, yy, z]]) for yy in range(y + 1, min(y + 7, sy))):
                        continue                     # the counter of a market stall stands under its cloth roof
                    out['lost'].append((n, int(x), int(y), int(z)))
        if STAIR.search(n):
            for x, y, z in where:
                if p.get('half') == 'top' or not ceil[x, y, z]:
                    continue
                f = p.get('facing', 'north')
                dx, dz = FACING.get(f, (0, -1))
                # stairs rise toward their facing. Only a run (two or more steps in a line) is a staircase: a lone stair is a seat or trim
                prev = (x - dx, y - 1, z - dz)
                nxt = (x + dx, y + 1, z + dz)
                def is_step(c):
                    a, b2, c2 = c
                    return 0 <= a < sx and 0 <= b2 < sy and 0 <= c2 < sz and grid[a, b2, c2] >= 0 and STAIR.search(names[grid[a, b2, c2]]) \
                        and props[grid[a, b2, c2]].get('facing') == f and props[grid[a, b2, c2]].get('half') != 'top'
                if not (is_step(prev) or is_step(nxt)):
                    continue
                if is_step(nxt):
                    continue                       # judge a run once, at its top step
                def stand(a, b2, c2):             # a cell a player can occupy: two free cells over something to stand on
                    if not (0 <= a < sx and 0 <= b2 < sy - 2 and 0 <= c2 < sz):
                        return False
                    return free[a, b2, c2] and free[a, b2 + 1, c2] and b2 > 0 and (not airish[g[a, b2 - 1, c2]] or is_step((a - dx, b2 - 1, c2 - dz)) or is_step((a, b2 - 1, c2)))
                # walk down to the bottom step of the run
                bx, by, bz = x, y, z
                while is_step((bx - dx, by - 1, bz - dz)):
                    bx, by, bz = bx - dx, by - 1, bz - dz
                run = 1
                cx_, cy_, cz_ = bx, by, bz
                while is_step((cx_ + dx, cy_ + 1, cz_ + dz)):
                    cx_, cy_, cz_ = cx_ + dx, cy_ + 1, cz_ + dz
                    run += 1
                # a roof is a run of stairs too: an indoor staircase has a ceiling right over its bottom step, a roof has the sky
                ex, ez = bx - dx, bz - dz
                if run < 3 or not (0 <= ex < sx and 0 <= ez < sz) or not ceil[ex, by, ez] or not any(solid[bx, by + h, bz] for h in range(2, 7) if by + h < sy) \
                        or re.search(r'(shingle|eave|ridge|gutter|roof)', n):
                    continue
                if solid[ex, by, ez] and solid[ex, by + 1, ez]:
                    continue                       # climbs out of a wall: a stepped gable or a pediment, not a staircase
                px, pz = (dz, dx) if dx == 0 or dz == 0 else (0, 0)
                inwall = 0
                for k in range(run):
                    sx_, sy_, sz_ = bx + dx * k, by + k, bz + dz * k
                    if all(0 <= sx_ + sgn * px < sx and 0 <= sz_ + sgn * pz < sz and solid[sx_ + sgn * px, sy_, sz_ + sgn * pz] for sgn in (1, -1)):
                        inwall += 1
                if inwall * 5 >= run * 3:
                    continue                       # a stepped pediment between two walls
                # a roof slope has the open sky beneath its steps; an indoor stair stands on a riser or over a floor
                under = [not (solid[bx + dx * k, by + k - 1, bz + dz * k] and not steppy[bx + dx * k, by + k - 1, bz + dz * k]) for k in range(run) if 0 <= by + k - 1]
                if under and sum(under) * 2 > len(under):
                    continue
                capped = [solid[bx + dx * k, by + k + 1, bz + dz * k] for k in range(run) if by + k + 1 < sy]
                if capped and sum(capped) * 2 > len(capped):
                    continue                       # a ceiling right over most steps: a roof edge or a stepped corbel, nobody climbs it
                top_ok = stand(x + dx, y + 1, z + dz) and free[x, y + 1, z] and free[x, y + 2, z]
                bot_ok = stand(bx - dx, by, bz - dz)
                if not top_ok or not bot_ok:
                    out['dead_stair'].append((n, int(x), int(y), int(z)))
    # -- streets: a prop standing in front of or behind a door, lamp posts that crowd each other
    BLOCKER = re.compile(r'(park_bench|bone_table|signpost|notice_board|market_stall|(^|_)well$|fountain|crate_stack|barrel_stack|sack_pile|prisoner_cage|training_dummy|street_lamp|lamp_post|'
                         r'statue|(^|_)barrel$|(^|_)crate$|hay_block|log_pile|woodpile|haystack|trough|planter|cart|(^|_)bench$|settle)')
    doors = []
    for pid, n in enumerate(names):
        if DOOR.search(n) and props[pid].get('half', 'lower') == 'lower':
            for x, y, z in np.argwhere(grid == pid):
                doors.append((int(x), int(y), int(z), props[pid].get('facing', 'north')))
    if doors:
        blk = np.array([bool(BLOCKER.search(n)) and not HANG.search(n) and not re.search(r'(door|trapdoor|fence_gate)', n) for n in names] + [False])[g]
        for x, y, z, f_ in doors:
            dx, dz = FACING.get(f_, (0, -1))
            for sg in (1, -1):
                a, c2 = x + sg * dx, z + sg * dz
                if 0 <= a < sx and 0 <= c2 < sz and blk[a, y, c2] and not M['ceil8'][a, y, c2]:
                    out['prop_door'].append((names[g[a, y, c2]], a, y, c2))
    lamps_ = []
    for pid, n in enumerate(names):
        if LAMP.search(n) and props[pid].get('half', 'lower') != 'upper':
            lamps_ += [(int(x), int(y), int(z)) for x, y, z in np.argwhere(grid == pid)]
    for i, (x, y, z) in enumerate(lamps_):
        for (x2, y2, z2) in lamps_[i + 1:]:
            if abs(y - y2) <= 2 and max(abs(x - x2), abs(z - z2)) < 4:
                out['lamp_cluster'].append(('lamp', x, y, z))
                break
    # -- streets: props on the carriageway, lamps away from the kerb
    roads, kerbs = roads
    roads_ = bool(roads)
    if roads:
        rd = np.array([n in roads for n in names] + [False])[g]
        kd = np.array([n in kerbs for n in names] + [False])[g]
        def isr(a, b2, c2):
            return 0 <= a < sx and 0 <= c2 < sz and bool(rd[a, b2, c2])
        # a carriageway is a road cell in a narrow band (at most 6 wide across one axis): a plaza is wider than that in both
        carriage = np.zeros_like(rd)
        for y in set(int(v) for v in np.argwhere(rd)[:, 1]):
            carriage[:, y, :] = carriage_layer(rd[:, y, :], kd[:, y, :])
        for pid, n in enumerate(names):
            if n in AIR or not (OUTDOOR.search(n) or re.search(r'(barrel|crate|chest|anvil|brazier|cauldron)$', n)):
                continue
            for x, y, z in np.argwhere(grid == pid):
                if y > 0 and not M['ceil8'][x, y, z] and carriage[x, y - 1, z]:
                    out['road_prop'].append((n, int(x), int(y), int(z)))
                if LAMP.search(n) and y > 0 and not (props[pid].get('half') == 'upper'):
                    near = any(isr(x + dx, y - 1, z + dz) for dx, dz in list(FACING.values()) + [(0, 0)])
                    if not near:
                        out['lamp_off'].append((n, int(x), int(y), int(z)))
    # -- light: standing cells next to furniture that block light cannot reach 8
    try:
        from lightmap import block_light
        light = block_light(grid, names, props)
        if roads_:
            # lamp spacing: a stretch of carriageway (6 x 6 cells) at least 4 cells inside the piece where the street stays under light 4 is a gap between lamps
            gaps = set()
            open_cnt = {}
            for y in set(int(v) for v in np.argwhere(carriage)[:, 1]):
                if y + 1 < sy:
                    open_cnt[y] = int((carriage[:, y, :] & is_air[:, y + 1, :] & ~M['ceil8'][:, y + 1, :]).sum())
            top = max(open_cnt.values(), default=0)
            for y in sorted(open_cnt):
                if open_cnt[y] < max(40, top * 0.4):        # wall tops, platforms and foundations repeat the road blocks: only the street layers count
                    continue
                for x, z in np.argwhere(carriage[:, y, :]):
                    if 4 <= x < sx - 4 and 4 <= z < sz - 4 and is_air[x, y + 1, z] and not M['ceil8'][x, y + 1, z] and light[x, y + 1, z] < 4:
                        gaps.add((int(x) // 6, y, int(z) // 6))
            for bx, y, bz in sorted(gaps):
                out['lamp_gap'].append(('street', bx * 6, y + 1, bz * 6))
        furn_mask = np.zeros(grid.shape, dtype=bool)
        for pid, n in enumerate(names):
            if FURN.search(n) and not HANG.search(n):
                furn_mask |= (grid == pid)
        near_f = furn_mask.copy()
        for ax in (0, 2):
            for sh in (1, -1, 2, -2):
                near_f |= np.roll(furn_mask, sh, axis=ax)
        for x, y, z in np.argwhere(interior & ~M['outdoor'] & near_f & (light < 8)):
            out['dark'].append(('dark', int(x), int(y), int(z)))
    except ImportError:
        pass
    return {'cells': cells, 'furniture': furn_cells, 'chests': chests, 'issues': out}


def group(path):
    rel = path.relative_to(S)
    if rel.parts[0] == 'towns' and len(rel.parts) > 2:
        return rel.parts[1]            # towns/<settlement>/<piece>.nbt belongs to the settlement
    return rel.parts[0] if len(rel.parts) > 1 else rel.stem


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    jsonout = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
    if jsonout:
        args = [a for a in args if a != jsonout]
    files = sorted(S.rglob('*.nbt'))
    if args:
        files = [f for f in files if group(f) in args or f.stem in args]
    agg = {}
    from multiprocessing import Pool
    with Pool(min(8, len(files) or 1)) as pool:
        results = pool.map(audit_piece, files, chunksize=1)
    for f, r in zip(files, results):
        a = agg.setdefault(group(f), {'pieces': 0, 'cells': 0, 'furniture': 0, 'chests': 0, 'detail': {}})
        a['pieces'] += 1
        for k in ('cells', 'furniture', 'chests'):
            a[k] += r[k]
        for k, v in r['issues'].items():
            a['detail'].setdefault(k, []).extend([(f.relative_to(S).as_posix(),) + t for t in v])
    if OUTSIDE:
        print(f'NOTE: {len(OUTSIDE)} blocks lie outside their template size, e.g. {OUTSIDE[:3]}')
    keys = ['floating', 'floating_cover', 'blocked_chest', 'open_chest', 'dead_stair', 'blocked_door', 'foot_blocked', 'bad_ladder', 'lost', 'road_prop', 'lamp_off', 'prop_door', 'lamp_cluster', 'lamp_gap', 'dark']
    print(f"{'structure':26} {'pcs':>3} {'room cells':>10} {'furn':>6} {'dens':>6} " + ' '.join(f'{k[:9]:>9}' for k in keys))
    rows = []
    for sid, a in agg.items():
        counts = {k: len(a['detail'].get(k, [])) for k in keys}
        dens = a['furniture'] / a['cells'] if a['cells'] else 0
        rows.append((sum(counts.values()), sid, a, counts, dens))
    for total, sid, a, counts, dens in sorted(rows, reverse=True):
        print(f"{sid:26} {a['pieces']:>3} {a['cells']:>10} {a['furniture']:>6} {dens:>6.3f} " + ' '.join(f'{counts[k]:>9}' for k in keys))
    if args:
        for sid, a in agg.items():
            for k in keys:
                for t in a['detail'].get(k, [])[:40]:
                    print(f'  {sid} {k}: {t}')
    if jsonout:
        Path(jsonout).write_text(json.dumps({sid: {**a, 'detail': {k: v for k, v in a['detail'].items()}} for sid, a in agg.items()}))


if __name__ == '__main__':
    main()
