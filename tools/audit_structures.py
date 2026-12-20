"""Audit of every structure OUTSIDE the towns (castles, cathedrals, keeps, camps, towers, ruins and the giant dungeons).

It stitches the jigsaw pieces of a dungeon back into one grid (the pieces of dungeons/<id>/ plus <id>.nbt), then checks the
whole building at once, which the per-piece audit in audit_interiors.py cannot do. The checks of audit_interiors.audit_arrays
(floating furniture, blocked chests, blocked doors, stairs that end in walls, ladder feet) are run on the stitched grid and
these are added:

  chest_no_loot    a chest or barrel without a loot table (an empty or hand-filled container)
  chest_shut       a chest with no free neighbour cell to stand in, or with a solid block over the lid
  chest_open       a chest in the middle of a room: no wall, rail, furniture or pillar touches it
  chest_dry        a chest outside any room recorded by the dress pass (loot with no logic); only where rooms are recorded
  spawner_buried   a spawner with fewer than 9 free cells in the 5x5 around it (no room for the mobs) or no floor near it
  spawner_float    a spawner with no solid block below it within 3 cells
  dark             walkable indoor cells with block light 0 (vanilla mobs spawn there); reported as a count and a percentage
  room_bare        a recorded room (tools/rooms_log/<id>.json) holding fewer pieces of furniture than its recipe asked for
  room_nofunc      a recorded room whose kind is the generic hall/none
  furn_outside     furniture standing outside every recorded room (only checked where rooms are recorded)
  unreach_floor    clumps (4 cells or more) of indoor standing cells that a flood fill from the open-sky ground cannot reach (steps of one block,
                   stairs and slabs climb, a full block needs head room; the same rule as flight_dress.Walk). unr% in the table is the share of
                   all indoor standing cells that are unreachable.
  unreach_chest    a chest or barrel with no reached standing cell beside it
  stair_reversed   a flight of 3 or more bottom stairs facing the way DOWN (a Minecraft stair faces the way it climbs)
  (single structures only; dungeons are stitched from jigsaw variants and have no surface entrance in the grid, so their reach is only
   computed with --dungeon-reach and is indicative)

    python tools/audit_structures.py                      table of all structures outside towns
    python tools/audit_structures.py black_cathedral      one structure, with coordinates (stitched-grid space)
    python tools/audit_structures.py --json out.json
"""
from pathlib import Path
import gzip, json, re, sys
import numpy as np
import nbtlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_interiors as AI

ROOT = Path(__file__).resolve().parents[1]
S = AI.S
LOG = ROOT / 'tools/rooms_log'
SETTLEMENTS = {'ashen_warcamp', 'bjornheim_steading', 'cinder_forge_city', 'dawn_bastion', 'frostfang_lodge', 'pale_necropolis',
               'penitent_fortress', 'thorn_capital', 'vesper_castle', 'vesper_town'}
DIRV = {'east': (1, 0, 0), 'west': (-1, 0, 0), 'up': (0, 1, 0), 'down': (0, -1, 0), 'south': (0, 0, 1), 'north': (0, 0, -1)}
HORIZ = ((1, 0), (-1, 0), (0, 1), (0, -1))
CONTAINER = re.compile(r'(^|_)chest$|^barrel$')
EMIT = [(re.compile(r'(soul_lantern|soul_torch|soul_campfire|soul_fire)'), 10), (re.compile(r'((^|_)lantern$|sea_lantern|glowstone|shroomlight|froglight|'
        r'jack_o_lantern|redstone_lamp|beacon|lava|campfire|^fire$|end_rod|torch|candelabra|chandelier|brazier|sconce|street_lamp|(^|_)lamp|'
        r'lumin|radiant|glow|fungus_lantern|lantern_fungus|ember|hearth|furnace|blast|smoker|forge|crying_obsidian|magma|enchanting|conduit|lit_)'), 14),
        (re.compile(r'candle'), 7)]
NOLIGHT = re.compile(r'(glass$|_glass$|pane|bars|leaves|water|^air|cobweb|vine|chain|ladder|rail|carpet|_rug|fence|sign|banner|button|plate|torch|lantern|'
                     r'candle|flower|grass|fern|sapling|mushroom|lichen|bloom|head|skull|lever|redstone|string|scaffolding|moss|petals|snow$)')
FURN = AI.FURN
HANG = AI.HANG


def piece_files(sid):
    return sorted((S / 'dungeons' / sid).glob('*.nbt')) if (S / 'dungeons' / sid).is_dir() else []


def structure_ids():
    """(singles, dungeons): ids of everything outside the towns and the ten settlements."""
    dun = sorted(p.name for p in (S / 'dungeons').iterdir() if p.is_dir())
    singles = sorted(p.stem for p in S.glob('*.nbt') if p.stem not in dun and p.stem not in SETTLEMENTS)
    return singles, dun


class Scene:
    """Stitched blocks: grid of palette indices (-1 air), names/props, block entities by position."""
    def __init__(s, sid):
        s.sid = sid
        s.start_origin = None
        pcs = []   # (origin or None, path)
        tile = re.compile(r't(-?\d+)_(-?\d+)_(-?\d+)\.nbt$')
        files = piece_files(sid)
        if not files:
            d = nbtlib.load(S / (sid + '.nbt'))
            pcs.append(((0, 0, 0), d))
            s.pieces = [((0, 0, 0), S / (sid + '.nbt'), tuple(int(v) for v in d['size']))]
        else:
            loaded = []
            for f in files:
                m = tile.search(f.name)
                loaded.append((tuple(int(v) for v in m.groups()), nbtlib.load(f)))
            start = nbtlib.load(S / (sid + '.nbt'))
            sizes = [tuple(int(v) for v in d['size']) for _, d in loaded + [(None, start)]]
            ts = tuple(max(z[i] for z in sizes) for i in range(3))
            origins = {k: tuple(k[i] * ts[i] for i in range(3)) for k, _ in loaded}
            # origin of the start piece from the jigsaw that joins it to a child
            jig = {}
            for k, d in loaded:
                for b in d['blocks']:
                    nb = b.get('nbt')
                    if nb is not None and str(nb.get('id')) == 'minecraft:jigsaw':
                        jig[str(nb['name'])] = (k, tuple(int(v) for v in b['pos']))
            so = None
            pal = [dict(p.get('Properties', {})) for p in start['palette']]
            for b in start['blocks']:
                nb = b.get('nbt')
                if nb is not None and str(nb.get('id')) == 'minecraft:jigsaw' and str(nb['target']) in jig and 'orientation' in pal[int(b['state'])]:
                    k, pb = jig[str(nb['target'])]
                    ori = str(pal[int(b['state'])]['orientation']).split('_')[0]
                    dv = DIRV[ori]
                    pa = tuple(int(v) for v in b['pos'])
                    gb = tuple(origins[k][i] + pb[i] for i in range(3))
                    so = tuple(gb[i] - dv[i] - pa[i] for i in range(3))
                    break
            assert so is not None, sid
            pcs = [(origins[k], d) for k, d in loaded] + [(so, start)]
            s.pieces = [(origins[k], f, tuple(int(v) for v in d['size'])) for f, (k, d) in zip(files, loaded)] + [(so, S / (sid + '.nbt'), tuple(int(v) for v in start['size']))]
            s.start_origin = so
            s.start_size = tuple(int(v) for v in start['size'])
        lo = [min(o[i] + min([int(b['pos'][i]) for b in d['blocks']] + [0]) for o, d in pcs) for i in range(3)]
        hi = [max(o[i] + max(int(d['size'][i]), 1 + max([int(b['pos'][i]) for b in d['blocks']] + [0])) for o, d in pcs) for i in range(3)]
        s.origin = tuple(lo)
        s.size = tuple(hi[i] - lo[i] for i in range(3))
        s.names, s.props, index = [], [], {}
        s.grid = np.full(s.size, -1, dtype=np.int32)
        s.tiles = {}
        for o, d in pcs:
            pn = []
            for p in d['palette']:
                nm = str(p['Name']).split(':', 1)[1]
                pr = {str(k): str(v) for k, v in (p['Properties'].items() if 'Properties' in p else [])}
                key = (nm, tuple(sorted(pr.items())))
                if key not in index:
                    index[key] = len(s.names)
                    s.names.append(nm)
                    s.props.append(pr)
                pn.append(index[key])
            for b in d['blocks']:
                x, y, z = (int(b['pos'][i]) + o[i] - lo[i] for i in range(3))
                nm = s.names[pn[int(b['state'])]]
                nb = b.get('nbt')
                if nm == 'jigsaw' and nb is not None:
                    fs = str(nb['final_state'])
                    base, _, pr = fs.partition('[')
                    prd = dict(kv.split('=') for kv in pr.rstrip(']').split(',') if '=' in kv)
                    nm = base.split(':', 1)[1]
                    key = (nm, tuple(sorted(prd.items())))
                    if key not in index:
                        index[key] = len(s.names)
                        s.names.append(nm)
                        s.props.append(prd)
                    s.grid[x, y, z] = index[key]
                    continue
                s.grid[x, y, z] = pn[int(b['state'])]
                if nb is not None:
                    s.tiles[(x, y, z)] = nb
        # a cell the generator never wrote, with something solid above it in its column, is the rock or soil round the structure
        s.airish = np.array([n in AI.AIR for n in s.names] + [True])
        nonair = (s.grid >= 0) & ~s.airish[np.where(s.grid < 0, len(s.names), s.grid)]
        above = np.zeros_like(nonair)
        above[:, :-1, :] = np.logical_or.accumulate(nonair[:, ::-1, :], axis=1)[:, ::-1, :][:, 1:, :]
        rock = (s.grid < 0) & above
        s.rock = rock
        s.single = not files
        s.names.append('stone')
        s.props.append({})
        s.grid[rock] = len(s.names) - 1
        s.airish = np.array([n in AI.AIR for n in s.names] + [True])
        s.g = np.where(s.grid < 0, len(s.names), s.grid)

    def name_at(s, x, y, z):
        if not (0 <= x < s.size[0] and 0 <= y < s.size[1] and 0 <= z < s.size[2]):
            return 'air'
        i = s.grid[x, y, z]
        return s.names[i] if i >= 0 else 'air'


def light_map(sc):
    """Block light 0..15 (breadth-first by repeated maximum), opaque cells stop the spread."""
    n = len(sc.names)
    emit = np.zeros(n + 1, dtype=np.int8)
    transp = np.ones(n + 1, dtype=bool)
    for i, nm in enumerate(sc.names):
        pr = sc.props[i]
        for rx, v in EMIT:
            if rx.search(nm):
                if 'lit' in pr and pr['lit'] == 'false':
                    continue
                emit[i] = max(emit[i], v)
                break
        opaque = not (nm in AI.AIR or NOLIGHT.search(nm) or AI.THIN.search(nm) or re.search(r'(slab|stairs)$', nm))
        transp[i] = not opaque
    L = emit[sc.g].astype(np.int8)
    T = transp[sc.g]
    for _ in range(15):
        src = np.where(T, L, 0).astype(np.int8)
        new = L.copy()
        for ax in range(3):
            for sh in (1, -1):
                r = np.roll(src, sh, axis=ax)
                # roll wraps: blank the wrapped slab
                sl = [slice(None)] * 3
                sl[ax] = 0 if sh == 1 else -1
                r[tuple(sl)] = 0
                new = np.maximum(new, r - 1)
        if (new == L).all():
            break
        L = new
    return L


def walkable(sc):
    """Standing cells: free cell, free cell above it, solid full block below."""
    free = sc.airish[sc.g] | np.array([bool(AI.THIN.search(nm)) or bool(re.search(r'(carpet|rug)', nm)) for nm in sc.names] + [True])[sc.g]
    thin = np.array([bool(AI.THIN.search(nm)) for nm in sc.names] + [True])[sc.g]
    solid = ~(sc.airish[sc.g] | thin)
    w = np.zeros_like(free)
    w[:, 1:-1, :] = free[:, 1:-1, :] & free[:, 2:, :] & solid[:, :-2, :]
    ceil = np.zeros_like(free)
    for h in range(2, 14):
        ceil[:, :-h, :] |= solid[:, h:, :]
    return w, solid, free, ceil


_PASS = re.compile(r'(carpet|candle|lantern|banner|rug|torch|button|lever|sign|pressure|rod|_door|fence_gate|trapdoor|grass|fern|flower|bush|vine|plant|kelp|sage|crust|bone_pile|scattered_bones|rib_bones|bone_reed|blood_pool|blood_splatter|blood_drip|blood_vine|spilled_blood|^blood$|bloodrose|bloodbell|pool|drip|rail|ladder)')
_NOPASS = re.compile(r'(fence|wall$|bars|pane|chain)')
_NOFLOOR = re.compile(r'(leaves|carpet|candle|lantern|banner|torch|button|lever|sign|rod|chain|bars|pane)')
_STEP = re.compile(r'(stairs|slab)')


def reach_map(sc, seeds=None):
    """Flood fill over the stitched grid with the rule of flight_dress.Walk (steps of one block, a stair or slab climbs, a full block needs head room).
    Returns (stand, roofed, seen) boolean arrays. Seeds default to the lowest open-sky standing cells (the way in from the ground)."""
    from collections import deque
    names = sc.names + ['air']
    ps = np.array([(n in AI.AIR) or (bool(_PASS.search(n)) and not (_NOPASS.search(n) and 'gate' not in n)) or n in ('water',) for n in names])
    fl = np.array([(n not in AI.AIR) and not _NOFLOOR.search(n) for n in names])
    st = np.array([bool(_STEP.search(n)) for n in names])
    ld = np.array([n == 'ladder' for n in names])
    td = np.array(['trapdoor' in n for n in names])
    g = sc.g
    if sc.single:
        g = np.where(sc.rock, len(names) - 1, g)      # a single's unlisted cells are open air (terrain or air), not rock
    P, F, T, Lad, Trap = ps[g], fl[g], st[g], ld[g], td[g]
    sx, sy, sz = sc.size
    stand = np.zeros_like(P)
    stand[:, 1:-2, :] = P[:, 1:-2, :] & P[:, 2:-1, :] & F[:, :-3, :]
    # the template's ground layer (the highest layer that is mostly solid): its unlisted cells are the world's own ground, so the cell above one is standable
    share = (~P).mean(axis=(0, 2))
    gy = int(max([y for y in range(sy) if share[y] >= .8] or [0]))
    if gy + 2 < sy:
        stand[:, gy + 1, :] |= P[:, gy + 1, :] & P[:, gy + 2, :] & (sc.grid[:, gy, :] < 0)
    stand |= Lad                                              # a ladder cell is a place to be (climbing)
    solid = ~P
    cs = np.concatenate([np.zeros((sx, 1, sz), dtype=np.int32), np.cumsum(solid, axis=1, dtype=np.int32)], axis=1)
    hi = np.minimum(np.arange(sy) + 34, sy)
    lo = np.minimum(np.arange(sy) + 3, sy)
    roofed = (cs[:, hi, :] - cs[:, lo, :]) > 0
    if seeds is None and sc.start_origin is not None:
        # a dungeon is entered from the surface: the walkable plateau with most open-sky floor cells is the ground the way in starts from
        op = stand & ~roofed
        cnt = op.sum(axis=(0, 2))
        y = int(np.argmax(cnt))
        seeds = [(int(a), y, int(b)) for a, b in np.argwhere(op[:, y, :])]
    elif seeds is None:
        # ground entrances: open-sky standing cells of the lowest level, and standing cells on the edge of the template box (a door in the outer wall)
        op = stand & ~roofed
        edge = np.zeros_like(stand)
        edge[0, :, :] = edge[-1, :, :] = True
        edge[:, :, 0] = edge[:, :, -1] = True
        ye = np.where((stand & edge).any(axis=(0, 2)))[0]
        yo = np.where(op.any(axis=(0, 2)))[0]
        seeds = []
        if len(ye):                                   # the way in from the surrounding ground: standing cells on the template's edge, lowest level
            ymin = int(ye.min())
            for y in range(ymin, min(ymin + 2, sy)):
                seeds += [(int(a), y, int(b)) for a, b in np.argwhere(stand[:, y, :] & edge[:, y, :])]
        if len(yo):
            below = np.zeros_like(op)
            below[:, 1:, :] = (sc.grid[:, :-1, :] >= 0) & ~sc.rock[:, :-1, :]
            ymin = int(np.argmax((op & below).sum(axis=(0, 2))))               # a bank or mound with no ground at the box edge: the best-populated open-sky level is the ground
            for y in range(ymin, min(ymin + 1, sy)):
                seeds += [(int(a), y, int(b)) for a, b in np.argwhere((op & below)[:, y, :])]
    seen = np.zeros_like(stand)
    q = deque()
    for c in seeds:
        if stand[c]:
            seen[c] = True
            q.append(c)
    while q:
        x, y, z = q.popleft()
        if y >= 2 and Trap[x, y - 1, z] and Lad[x, y - 2, z] and not seen[x, y - 2, z]:
            seen[x, y - 2, z] = True                              # a hatch in the floor over a ladder
            q.append((x, y - 2, z))
        if Lad[x, y, z]:
            for dy in (1, -1):
                if 0 <= y + dy < sy and not seen[x, y + dy, z] and stand[x, y + dy, z]:
                    seen[x, y + dy, z] = True
                    q.append((x, y + dy, z))
        for dx, dz in HORIZ:
            nx, nz = x + dx, z + dz
            if not (0 <= nx < sx and 0 <= nz < sz):
                continue
            for dy in (0, 1, -1):
                ny = y + dy
                if not (0 <= ny < sy) or seen[nx, ny, nz] or not stand[nx, ny, nz]:
                    continue
                if Lad[nx, ny, nz] and dy != 0 and not Lad[x, y, z]:
                    continue
                if dy == 1 and not (T[nx, y, nz] or P[x, y + 2, z]):
                    continue
                seen[nx, ny, nz] = True
                q.append((nx, ny, nz))
    return stand, roofed, seen


def reversed_stairs(sc):
    """Stairs laid the wrong way up: a bottom stair whose next step up lies behind it (a Minecraft stair faces the way it climbs). Chains of 3 or more."""
    res = []
    D = {'east': (1, 0), 'west': (-1, 0), 'south': (0, 1), 'north': (0, -1)}
    for f, (dx, dz) in D.items():
        ids = [i for i, (n, pr) in enumerate(zip(sc.names, sc.props)) if n.endswith('_stairs') and pr.get('half') == 'bottom' and pr.get('facing') == f]
        if not ids:
            continue
        m = np.isin(sc.grid, ids)
        sx, sy, sz = m.shape
        # pair[x,y,z]: stair here and the same stair one up and one back
        pair = np.zeros_like(m)
        a = np.s_[max(0, dx):sx + min(0, dx), :-1, max(0, dz):sz + min(0, dz)]       # cells (x, y, z) that have a back neighbour
        b = np.s_[max(0, -dx):sx - max(0, dx), 1:, max(0, -dz):sz - max(0, dz)]
        pair[a] = m[a] & m[b] if False else False
        for x, y, z in np.argwhere(m):
            bx, by, bz = x - dx, y + 1, z - dz
            if 0 <= bx < sx and by < sy and 0 <= bz < sz and m[bx, by, bz]:
                pair[x, y, z] = True
        for x, y, z in np.argwhere(pair):
            bx, by, bz = x - dx, y + 1, z - dz
            if 0 <= bx < sx and by < sy and 0 <= bz < sz and pair[bx, by, bz]:
                res.append(('reversed_stair', int(x), int(y), int(z)))
    return res


ROOF_EXEMPT = True                  # exterior stair and slab ledges (roof slopes, eaves, buttress trim) are reported as `rib_floor`, not as rooms


def unreached_clumps(sc, stand, roofed, seen):
    """[(cells, 'floor' | 'rib')]: the clumps (4 cells or more) of indoor standing cells that the flood fill did not reach. A clump whose floor is mostly
    thin (a wall top, parapet, pillar cap or ledge) is a `rib`; the rest are rooms and floors that need a way in (tools/connect_floors.py builds it)."""
    from collections import deque
    solid_full = walkable(sc)[1]
    lost = (stand & roofed) & ~seen
    sx, sy, sz = sc.size
    todo = {tuple(int(v) for v in c) for c in np.argwhere(lost)}
    res = []
    # open sky: no block at or above the cell (the outside round the building); a roof ledge is a standing cell with such a column within two cells sideways
    sky = ~np.logical_or.accumulate((solid_full & ~sc.rock)[:, ::-1, :], axis=1)[:, ::-1, :]
    steps = np.array([bool(_STEP.search(nm)) for nm in sc.names] + [False])[sc.g]
    while todo:
        c = todo.pop()
        grp = [c]
        q = deque([c])
        while q:
            x, y, z = q.popleft()
            for dx, dz in HORIZ:
                for dy in (0, 1, -1):
                    n = (x + dx, y + dy, z + dz)
                    if n in todo:
                        todo.discard(n)
                        grp.append(n)
                        q.append(n)
        # a clump whose floor is mostly stair or slab blocks is a vault rib, an arch top, a jetty strip or a roof ledge, not a room: it is kept apart
        # (`rib_floor`, not in KEYS) so the figures that remain are rooms. A clump needs at least 4 cells standing on a full block.
        fullb = sum(1 for (a, b, c2) in grp if b > 0 and bool(solid_full[a, b - 1, c2]))
        xs_ = [g[0] for g in grp]
        zs_ = [g[2] for g in grp]
        sup = [sum(1 for dx_, dz_ in HORIZ if 0 <= a + dx_ < sx and 0 <= c2 + dz_ < sz and b > 0 and bool(solid_full[a + dx_, b - 1, c2 + dz_])) for (a, b, c2) in grp]
        narrow = (min(max(xs_) - min(xs_), max(zs_) - min(zs_)) <= 1) or (sum(sup) / len(sup) <= 2.3)     # a wall top, parapet, pillar cap or ledge: thin support, not a floor
        # an exterior roof ledge (the slopes and eaves under a higher roof): mostly stair or slab blocks, open sky within two cells sideways. Not a room.
        stepfl = sum(1 for (a, b, c2) in grp if b > 0 and bool(steps[a, b - 1, c2]))
        outside = sum(1 for (a, b, c2) in grp if bool(sky[max(0, a - 2):a + 3, b, max(0, c2 - 2):c2 + 3].any()))
        roof = ROOF_EXEMPT and outside >= 0.5 * len(grp) and (stepfl >= 0.5 * len(grp) or min(g[1] for g in grp) >= 28)
        if len(grp) >= 4 and fullb >= 4 and fullb >= 0.5 * len(grp) and not narrow and not roof:
            res.append((grp, 'floor'))
        elif len(grp) >= 4:
            res.append((grp, 'rib'))
    return res


def reach_findings(sc, out):
    """Adds unreach_floor (indoor standing cells nobody can walk to, grouped in clumps of 4 or more), unreach_chest and unreach_spawner."""
    stand, roofed, seen = reach_map(sc)
    solid_full = walkable(sc)[1]
    indoor = stand & roofed
    lost = indoor & ~seen
    out['unreach_floor'] = []
    out['unreach_chest'] = []
    n_lost = int(lost.sum())
    if int(seen.sum()) < 20:
        return dict(indoor=int(indoor.sum()), lost=n_lost, reached=int(seen.sum()))
    # clumps of unreached cells
    for grp, kind in unreached_clumps(sc, stand, roofed, seen):
        if kind == 'floor':
            out['unreach_floor'].append(('cells=%d' % len(grp),) + min(grp))
        else:
            out.setdefault('rib_floor', []).append(('cells=%d' % len(grp),) + min(grp))
    sx, sy, sz = sc.size
    for pos in sc.tiles:
        x, y, z = pos
        if not CONTAINER.search(sc.name_at(x, y, z)):
            continue
        ok = False
        for dx, dz in HORIZ:
            for dy in (0, -1, 1):
                a, b, c = x + dx, y + dy, z + dz
                if 0 <= a < sx and 0 <= b < sy and 0 <= c < sz and seen[a, b, c]:
                    ok = True
        if not ok:
            out['unreach_chest'].append((sc.name_at(x, y, z), x, y, z))
    return dict(indoor=int(indoor.sum()), lost=n_lost, reached=int(seen.sum()))


COMPLETE = {'black_cathedral'}      # templates whose rooms are all authored zones (dungeon_dress.ZONES)


def rooms_of(sid):
    p = LOG / (sid + '.json')
    return json.loads(p.read_text()) if p.is_file() else None


def audit(sid):
    sc = Scene(sid)
    base = AI.audit_arrays(sc.grid, sc.names, sc.props)
    out = {k: [(n, x, y, z) for n, x, y, z in v] for k, v in base['issues'].items()}
    for k in ('floating_cover', 'lost'):
        out.pop(k, None)
    w, solid, free, ceil = walkable(sc)
    sx, sy, sz = sc.size
    # a door is blocked only when a side cannot be stepped into: wall tops, stairs, slabs, carpets and listed air count as passable (the generic rule
    # called a door beside the first step of a spiral stair, or onto a roof deck, blocked)
    sd, sfree = walkable(sc)[1], walkable(sc)[2]
    keep = []
    for (n_, x, y, z) in out.get('blocked_door', []):
        p_ = sc.props[sc.grid[x, y, z]] if sc.grid[x, y, z] >= 0 else {}
        dx_, dz_ = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}.get(p_.get('facing', 'north'), (0, -1))
        def passable(a, c):
            if not (0 <= a < sc.size[0] and 0 <= c < sc.size[2]):
                return True
            return not (sd[a, y, c] and not re.search(r'(stairs|slab)', sc.name_at(a, y, c))) and not (sd[a, min(y + 1, sc.size[1] - 1), c] and not re.search(r'(stairs|slab)', sc.name_at(a, y + 1, c)))
        if not (passable(x + dx_, z + dz_) and passable(x - dx_, z - dz_)):
            keep.append((n_, x, y, z))
    out['blocked_door'] = keep
    for k in ('unreach_floor', 'unreach_chest', 'chest_no_loot', 'chest_shut', 'chest_open', 'chest_dry', 'spawner_buried', 'spawner_float', 'room_bare', 'room_nofunc', 'furn_outside'):
        out[k] = []
    rooms = rooms_of(sid)
    def in_room(x, y, z):
        if not rooms:
            return True
        ox, oy, oz = sc.origin
        for r in rooms['rooms']:
            if r['x1'] <= x + ox <= r['x2'] and r['z1'] <= z + oz <= r['z2'] and r['y1'] - 1 <= y + oy <= r['y2']:
                return True
        return False
    # a chest or a piece of furniture 'outside every room' only means something where the whole template is covered by authored zones
    complete = bool(rooms) and sid in COMPLETE
    nchest = nspawn = 0
    for pos, nb in sc.tiles.items():
        x, y, z = pos
        nm = sc.name_at(x, y, z)
        if CONTAINER.search(nm):
            nchest += 1
            if 'LootTable' not in nb:
                out['chest_no_loot'].append((nm, x, y, z))
            nbs = [(x + dx, z + dz) for dx, dz in HORIZ]
            if (y + 1 < sy and solid[x, y + 1, z]) or not any(0 <= a < sx and 0 <= b < sz and free[a, y, b] for a, b in nbs):
                out['chest_shut'].append((nm, x, y, z))
            elif nm == 'chest' and not any(0 <= a < sx and 0 <= b < sz and not free[a, y, b] for a, b in nbs) and ceil[x, y, z]:
                out['chest_open'].append((nm, x, y, z))
            if complete and not in_room(x, y, z):
                out['chest_dry'].append((nm, x, y, z))
        elif nm == 'spawner':
            nspawn += 1
            box = free[max(0, x - 2):x + 3, y:y + 2, max(0, z - 2):z + 3]
            if int(box[:, 0, :].sum()) < 9 and not any(0 <= x + dx < sx and 0 <= z + dz < sz and free[x + dx, y, z + dz] for dx, dz in HORIZ):
                out['spawner_buried'].append((nm, x, y, z))
            elif int(box[:, 0, :].sum()) < 9 and (x - 2 >= 0 and z - 2 >= 0) and int(free[max(0, x - 2):x + 3, y + 1:y + 2, max(0, z - 2):z + 3].sum()) < 9:
                out['spawner_buried'].append((nm, x, y, z))
            if not solid[x, max(0, y - 3):y, z].any():
                out['spawner_float'].append((nm, x, y, z))
    out['stair_reversed'] = reversed_stairs(sc)
    rch = reach_findings(sc, out) if (sc.start_origin is None or '--dungeon-reach' in sys.argv) else dict(indoor=0, lost=0, reached=0)
    L = light_map(sc)
    indoor = w & ceil
    dark = indoor & (L == 0)
    dcount = int(dark.sum())
    icount = int(indoor.sum())
    if rooms:
        ox, oy, oz = sc.origin
        furn_cells = []
        if not complete:
            furn_cells = None
        for pid, nm in (enumerate(sc.names) if complete else []):
            if FURN.search(nm) and not HANG.search(nm) and not re.search(r'(statue|altar|fireplace|brazier|anvil|forge|coffin|sarcophag|font)$', nm):
                for x, y, z in np.argwhere(sc.grid == pid):
                    if not in_room(int(x), int(y), int(z)):
                        furn_cells.append((nm, int(x), int(y), int(z)))
        out['furn_outside'] = furn_cells or []
        for r in rooms['rooms']:
            if r.get('pieces', 1) < r.get('asked', 1) * .5:
                out['room_bare'].append((r['kind'], r['x1'], r['y1'], r['z1']))
            if r['kind'] in ('hall', 'none', ''):
                out['room_nofunc'].append((r['kind'], r['x1'], r['y1'], r['z1']))
    return dict(size=sc.size, chests=nchest, spawners=nspawn, indoor=icount, dark=dcount, issues=out, rooms=len(rooms['rooms']) if rooms else 0, reach=rch)


KEYS = ['floating', 'blocked_chest', 'chest_no_loot', 'chest_shut', 'chest_open', 'chest_dry', 'spawner_buried', 'spawner_float', 'dead_stair', 'blocked_door',
        'foot_blocked', 'room_bare', 'room_nofunc', 'furn_outside', 'unreach_floor', 'unreach_chest', 'stair_reversed']
SHORT = dict(floating='float', blocked_chest='chBlk', chest_no_loot='chNoLt', chest_shut='chShut', chest_open='chOpen', chest_dry='chDry', spawner_buried='spBur',
             spawner_float='spFlt', dead_stair='deadSt', blocked_door='dBlk', foot_blocked='ladFt', room_bare='rmBare', room_nofunc='rmNoFn', furn_outside='frnOut', unreach_floor='unrFl', unreach_chest='unrCh', stair_reversed='stRev')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    jsonout = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
    if jsonout:
        args = [a for a in args if a != jsonout]
    singles, dun = structure_ids()
    ids = [a for a in args] or singles + dun
    from multiprocessing import Pool
    with Pool(min(6, len(ids))) as pool:
        res = pool.map(audit, ids, chunksize=1)
    print(f"{'structure':24} {'chests':>6} {'spawn':>5} {'rooms':>5} {'dark%':>6} {'unr%':>5} " + ' '.join(f'{SHORT[k]:>6}' for k in KEYS) + '   total')
    rows = []
    for sid, r in zip(ids, res):
        cnt = {k: len(r['issues'].get(k, [])) for k in KEYS}
        dp = 100.0 * r['dark'] / r['indoor'] if r['indoor'] else 0
        rows.append((sum(cnt.values()), sid, r, cnt, dp, 100.0 * r['reach'].get('lost', 0) / max(1, r['reach'].get('indoor', 0))))
    for tot, sid, r, cnt, dp, up in sorted(rows, key=lambda r: r[:2], reverse=True):
        print(f"{sid:24} {r['chests']:>6} {r['spawners']:>5} {r['rooms']:>5} {dp:>6.1f} {up:>5.1f} " + ' '.join(f'{cnt[k]:>6}' for k in KEYS) + f'   {tot}')
    print('TOTAL', sum(r[0] for r in rows), 'findings;', len(rows), 'structures')
    if len(args) == 1:
        for k in KEYS:
            for t in res[0]['issues'].get(k, [])[:50]:
                print('  ', k, t)
    if jsonout:
        Path(jsonout).write_text(json.dumps({sid: dict(size=r['size'], chests=r['chests'], spawners=r['spawners'], rooms=r['rooms'], dark=r['dark'], indoor=r['indoor'],
                                                       counts={k: len(r['issues'].get(k, [])) for k in KEYS}, detail={k: r['issues'].get(k, [])[:60] for k in KEYS})
                                             for sid, r in zip(ids, res)}))


if __name__ == '__main__':
    main()
