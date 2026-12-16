"""Street pass: the last word on the outdoor furniture of a finished settlement.

Every other generator places street furniture while its piece is still being built, before the later passes have changed the pavement, so a
prop can end up on a carriageway or in front of a door after all. This pass reads the FINISHED templates with the same street map the audit
uses (tools/audit_interiors.py, carriage_layer) and

  1. moves every outdoor prop that stands on the carriageway, or in front of or behind a door, to the nearest cell against a wall that is not
     (or removes it when there is none), and thins out lamp posts that crowd each other;
  2. puts flower pots under windows that look onto the street (one pot per window cluster, a flower of the faction's garden);
  3. puts a signpost at the corner of every junction (one per junction);
  4. puts the faction's frontage piece beside shop and house doors: drying racks and pelts in the north, hide racks in Ashen tents, ingot racks
     and coal bins at the Cinder forge fronts, rose planters in Thorn, gravestones' candle racks in Pale, candle racks in the Penitent
     precincts, ammunition crates in Dawn.

Nothing is placed in a doorway or on a road, every piece needs solid ground below and free air above, and the pass is idempotent: a window
that already has a pot, a junction that already has a post and a door that already has its frontage piece are left alone.

    python tools/street_pass.py                  every settlement
    python tools/street_pass.py vesper_town ...  only these
"""
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_interiors as A  # noqa: E402
import gore_dressing as GD  # noqa: E402
import furnish as FU  # noqa: E402
from lighting import STRUCT, write, families  # noqa: E402

DEBUG = None
D4 = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
OPP = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}
PROP = re.compile(r'(park_bench|bone_table|signpost|notice_board|market_stall|(^|_)well$|fountain|crate_stack|barrel_stack|sack_pile|prisoner_cage|training_dummy|'
                  r'street_lamp|weeping_statue|angel_statue|(^|_)barrel$|(^|_)crate$|anvil|brazier|cauldron$|log_bench|pelt_rack|drying_rack|ingot_rack|coal_bin)$')
MOVABLE = re.compile(r'(park_bench|signpost|notice_board|crate_stack|barrel_stack|sack_pile|(^|_)barrel$|(^|_)crate$|log_bench|pelt_rack|drying_rack|ingot_rack|coal_bin|'
                     r'smoke_rack|rose_planter|ammunition_crates|candle_rack)$')
BLOCKER = re.compile(r'(park_bench|bone_table|signpost|notice_board|market_stall|(^|_)well$|fountain|crate_stack|barrel_stack|sack_pile|prisoner_cage|training_dummy|'
                     r'street_lamp|lamp_post|statue|(^|_)barrel$|(^|_)crate$|hay_block|log_pile|woodpile|haystack|trough|planter|cart|(^|_)bench$|settle)')
WINDOW = re.compile(r'(glass|_pane$|window)')
FRONT = {   # faction frontage pieces: (name, per door spacing, facing toward the door wall)
    'frostfang_lodge': ['frost_drying_rack', 'frost_pelt_rack'],
    'bjornheim_steading': ['frost_drying_rack', 'frost_pelt_rack'],
    'ashen_warcamp': ['ashen_pelt_rack', 'ashen_smoke_rack'],
    'cinder_forge_city': ['cinder_ingot_rack', 'cinder_coal_bin'],
    'thorn_capital': ['thorn_rose_planter'],
    'pale_necropolis': ['pale_arched_gravestone'],
    'penitent_fortress': ['penitent_candle_rack'],
    'dawn_bastion': ['dawn_ammunition_crates'],
    'vesper_town': ['street_barrel_stack', 'street_crate_stack'],
    'vesper_castle': ['street_barrel_stack', 'street_crate_stack'],
}
LAMP = {'vesper_town': 'vesper_street_lamp', 'vesper_castle': 'vesper_street_lamp', 'frostfang_lodge': 'frost_street_lamp', 'bjornheim_steading': 'frost_street_lamp',
        'dawn_bastion': 'dawn_street_lamp', 'thorn_capital': 'thorn_street_lamp', 'pale_necropolis': 'pale_street_lamp', 'cinder_forge_city': 'cinder_street_lamp',
        'ashen_warcamp': 'ashen_street_lamp', 'penitent_fortress': 'penitent_street_lamp'}
POTS = {
    'vesper_town': ['potted_red_tulip', 'potted_poppy'], 'vesper_castle': ['potted_red_tulip', 'potted_poppy'],
    'frostfang_lodge': ['potted_spruce_sapling', 'potted_fern'], 'bjornheim_steading': ['potted_spruce_sapling', 'potted_cornflower'],
    'dawn_bastion': ['potted_azure_bluet', 'potted_dandelion'], 'thorn_capital': ['potted_poppy', 'potted_red_tulip'],
    'pale_necropolis': ['potted_lily_of_the_valley', 'potted_white_tulip'], 'penitent_fortress': ['potted_white_tulip', 'potted_azure_bluet'],
    'cinder_forge_city': ['potted_dead_bush', 'potted_crimson_roots'], 'ashen_warcamp': ['potted_dead_bush'],
}


LOG = Path(__file__).resolve().parent / 'street_log'      # what the pass changed per piece, so that a second run starts from the untouched template


def _log_path(path, sid):
    return LOG / sid / (path.stem + '.json')


def fix_piece(path, sid):
    """Undo what an earlier run changed (the log keeps the cells with their old and new state), run the pass on the restored piece and write the new
    log. Two runs in a row therefore give the same template: the pass is idempotent."""
    import json
    f, t = GD.load(path, path.stem)
    lp = _log_path(path, sid)
    undone = False
    if lp.exists():
        for x, y, z, before, after in json.loads(lp.read_text(encoding='utf-8')):
            if t.b.get((x, y, z), 'air') == after:
                t.b[(x, y, z)] = before
                undone = True
    base_ = dict(t.b)
    stat, f2, t2, changed = _fix(f, t, path, sid)
    diff = [[x, y, z, base_.get((x, y, z), 'air'), v] for (x, y, z), v in sorted(t2.b.items()) if base_.get((x, y, z), 'air') != v]
    lp.parent.mkdir(parents=True, exist_ok=True)
    lp.write_text(json.dumps(diff), encoding='utf-8')
    return stat, f2, t2, (changed or undone or bool(diff))


def _fix(f, t, path, sid):
    sx, sy, sz = t.sx, t.sy, t.sz
    grid, names, props = A.from_blocks(t.b, (sx, sy, sz))
    M = A.masks(grid, names, props)
    g = M['g']
    solid_ = M['solid']
    roads, kerbs = A.road_names(sid)
    stat = Counter()
    if not roads:
        return stat, f, t, False
    rd = np.array([n in roads for n in names] + [False])[g]
    kd = np.array([n in kerbs for n in names] + [False])[g]
    car = np.zeros_like(rd)
    for y in set(int(v) for v in np.argwhere(rd)[:, 1]):
        car[:, y, :] = A.carriage_layer(rd[:, y, :], kd[:, y, :])
    name_at = lambda x, y, z: (names[g[x, y, z]] if 0 <= x < sx and 0 <= y < sy and 0 <= z < sz and 0 <= g[x, y, z] < len(names) else 'air')
    is_air = lambda x, y, z: name_at(x, y, z) in A.AIR or bool(FU.PLANTS.search(name_at(x, y, z)))        # a plant in the yard gives way to a pot
    # the street level of the piece: the layer where most carriageway cells are
    ys = np.argwhere(car)[:, 1]
    if not len(ys):
        return stat, f, t, False
    open_above = np.zeros_like(car)              # only road cells with free air over them are a street surface (foundations repeat the road blocks)
    open_above[:, :-1, :] = car[:, :-1, :] & np.array([n in A.AIR for n in names] + [True])[g][:, 1:, :]
    ys = np.argwhere(open_above)[:, 1]
    if not len(ys):
        return stat, f, t, False
    ly = int(np.bincount(ys).argmax())           # floor level of the street; props stand at ly + 1
    py = ly + 1
    ceil = np.zeros((sx, sy, sz), dtype=bool)                     # covered by something within five blocks: a porch roof, an arcade, an awning
    for h in range(2, 6):
        if py + h < sy:
            ceil[:, py, :] |= solid_[:, py + h, :]

    def solid_floor(x, z):
        n = name_at(x, ly, z)
        return n not in A.AIR and not A.THIN.search(n) and n not in ('water', 'lava') and not n.endswith('_leaves') and 'carpet' not in n

    def solid_floor_at(x, y, z):
        n = name_at(x, y, z)
        return not (n in A.AIR or A.THIN.search(n) or n in ('water', 'lava') or n.endswith('_leaves'))

    def near_door(x, z, r=1):
        for i in range(-r, r + 1):
            for j in range(-r, r + 1):
                for k in (0, 1):
                    nm = name_at(x + i, py + k, z + j)
                    if nm.endswith('_door') or nm.endswith('_gate'):
                        return True
        return False

    def open_cell(x, z, h=2):
        if DEBUG is not None and 0 <= x < sx and 0 <= z < sz:
            DEBUG[(solid_floor(x, z), bool(car[x, ly, z]), all(is_air(x, py + k, z) for k in range(h)), bool(ceil[x, py, z]), near_door(x, z))] += 1
        return 0 <= x < sx and 0 <= z < sz and solid_floor(x, z) and not car[x, ly, z] and all(is_air(x, py + k, z) for k in range(h)) \
            and not ceil[x, py, z] and not near_door(x, z)

    def wall_side(x, z):
        """The directions in which a solid wall two blocks high touches the cell (building fronts)."""
        out = []
        for d, (dx, dz) in D4.items():
            a, b = x + dx, z + dz
            na, nb = name_at(a, py, b), name_at(a, py + 1, b)
            if na not in A.AIR and nb not in A.AIR and not A.THIN.search(na) and not PROP.search(na) and not na.endswith('_door') and na not in ('water', 'lava'):
                out.append(d)
        return out

    taken = set()

    def remove(x, y, z):
        nm = name_at(x, y, z)
        t.b[(x, y, z)] = 'air'
        for k in (1, 2, 3):
            if name_at(x, y + k, z) == nm:
                t.b[(x, y + k, z)] = 'air'
            else:
                break

    # 0. the landing at the top of a staircase stays clear of gore and bodies (the gore pass runs before this one and knows nothing of stairs)
    GORE = re.compile(r'(slumped_skeleton|chained_skeleton|skeleton_remains|bone_pile|entrails|corpse|hanging_body|cage)')
    for pid, nm in enumerate(names):
        if not nm.endswith('_stairs') or props[pid].get('half') == 'top' or re.search(r'(shingle|eave|ridge|gutter|roof)', nm):
            continue
        dx, dz = A.FACING.get(props[pid].get('facing', 'north'), (0, -1))
        for x, y, z in np.argwhere(grid == pid):
            x, y, z = int(x), int(y), int(z)
            if name_at(x + dx, y + 1, z + dz).endswith('_stairs'):
                continue                                  # not the top step
            for k in (1, 2):
                if GORE.search(name_at(x + dx, y + k, z + dz)):
                    t.b[(x + dx, y + k, z + dz)] = 'air'
                    stat['landing_cleared'] += 1
    # 0a. a ladder hangs on a full block: a stair, slab or window pane in its backing wall (left by an eave, a buttress or a window pass) is made a wall block again
    for pid, nm in enumerate(names):
        if nm != 'ladder':
            continue
        dx, dz = A.FACING.get(props[pid].get('facing', 'north'), (0, -1))
        for x, y, z in np.argwhere(grid == pid):
            x, y, z = int(x), int(y), int(z)
            bx, bz = x - dx, z - dz
            bn = name_at(bx, y, bz)
            if bn in A.AIR or not re.search(r'(stairs|slab|pane|bars|glass)$', bn):
                continue
            repl = None
            for k in (1, -1, 2, -2, 3, -3):
                cand = name_at(bx, y + k, bz)
                if cand not in A.AIR and not A.THIN.search(cand) and not re.search(r'(stairs|slab|wall|fence|door|trapdoor|_leaves)$', cand):
                    repl = t.b.get((bx, y + k, bz)) or cand
                    break
            if repl:
                t.b[(bx, y, bz)] = repl
                stat['ladder_backing'] += 1
    # 0b. a street prop with nothing under it (a post at the rim of a pit, a stack on a carved edge) is lowered onto the ground below or removed
    for pid, nm in enumerate(names):
        if nm in A.AIR or props[pid].get('half') == 'upper' or not (PROP.search(nm) or A.LAMP.search(nm)):
            continue
        for x, y, z in np.argwhere(grid == pid):
            x, y, z = int(x), int(y), int(z)
            if y < 2 or solid_floor_at(x, y - 1, z):
                continue
            if t.b.get((x, y, z), 'air').split('|')[0].split(':')[-1] != nm or ceil[x, y, z]:
                continue
            st_ = t.b[(x, y, z)]
            up = t.b.get((x, y + 1, z))
            remove(x, y, z)
            for k in (1, 2):
                if solid_floor_at(x, y - 1 - k, z) and name_at(x, y - k, z) in A.AIR:
                    t.b[(x, y - k, z)] = st_
                    if up and up.split('|')[0].split(':')[-1] == nm:
                        t.b[(x, y - k + 1, z)] = up
                    break
            stat['floating_fixed'] += 1
    # 1. props on the carriageway or against a door, crowded lamps
    todo = []
    kept = [(x, y, z) for (x, y, z), k in t.b.items() if y == py and re.search(r'street_lamp', k.split('|')[0]) and not car[x, y - 1, z]]
    for pid, nm in enumerate(names):
        if nm in A.AIR or props[pid].get('half') == 'upper':
            continue
        if not (PROP.search(nm) or BLOCKER.search(nm) and nm not in A.AIR):
            continue
        for x, y, z in np.argwhere(grid == pid):
            x, y, z = int(x), int(y), int(z)
            if y != py or ceil[x, y, z]:
                continue
            on_road = car[x, y - 1, z]
            at_door = False
            for dx, dz in D4.values():
                for sg in (1, -1):
                    for k in (0,):
                        d_ = name_at(x + sg * dx, y, z + sg * dz)
                        if d_.endswith('_door') and A.FACING.get(props[g[x + sg * dx, y, z + sg * dz]].get('facing', 'north'), (0, 0)) in ((dx, dz), (-dx, -dz)):
                            at_door = True
            if (on_road or at_door) and (MOVABLE.search(nm) or A.LAMP.search(nm)) and not re.search(r'(well|fountain|market_stall|statue|cauldron|anvil|brazier|prisoner)', nm):
                todo.append((nm, x, y, z, dict(props[pid]), 'road' if on_road else 'door'))
    for nm, x, y, z, pr, why in todo:
        keyed = t.b.get((x, y, z))
        if keyed is None or keyed.split('|')[0].split(':')[-1] != nm:
            continue
        remove(x, y, z)
        best = None
        if A.LAMP.search(nm):                          # a lamp post moves to the nearest kerb cell: free ground, street cell beside it
            for r_ in range(1, 4):
                for i in range(-r_, r_ + 1):
                    for j in range(-r_, r_ + 1):
                        X, Z = x + i, z + j
                        if max(abs(i), abs(j)) != r_ or (X, Z) in taken or not open_cell(X, Z, 3):
                            continue
                        if any(0 <= X + a < sx and 0 <= Z + b < sz and rd[X + a, ly, Z + b] for a, b in D4.values()) and not any(
                                max(abs(X - a), abs(Z - c)) < 4 for a, b_, c in kept if abs(b_ - y) <= 2):
                            best = (X, Z)
                            break
                    if best:
                        break
                if best:
                    break
        else:
            for r_ in range(1, 6):
                for i in range(-r_, r_ + 1):
                    for j in range(-r_, r_ + 1):
                        if max(abs(i), abs(j)) != r_:
                            continue
                        X, Z = x + i, z + j
                        if (X, Z) in taken or not open_cell(X, Z, 2 if FU.tall(nm) else 1) or not wall_side(X, Z):
                            continue
                        best = (X, Z)
                        break
                    if best:
                        break
                if best:
                    break
        if best:
            X, Z = best
            ws_ = wall_side(X, Z)
            f_ = OPP[ws_[0]] if ws_ else 'south'
            st_ = keyed
            if 'facing=' in st_ and not A.LAMP.search(nm):
                st_ = re.sub(r'facing=\w+', 'facing=' + f_, st_)
            t.b[(X, y, Z)] = st_
            if FU.tall(nm):
                t.b[(X, y + 1, Z)] = FU.piece(nm, f_, True, True)
            if A.LAMP.search(nm):
                kept.append((X, y, Z))
            taken.add((X, Z))
            stat['moved'] += 1
        else:
            stat['removed'] += 1
    # lamp posts that crowd each other: the second goes
    lamps = []
    for pid, nm in enumerate(names):
        if A.LAMP.search(nm) and props[pid].get('half') != 'upper':
            for x, y, z in np.argwhere(grid == pid):
                k = t.b.get((int(x), int(y), int(z)))
                if k and k.split('|')[0].split(':')[-1] == nm:
                    lamps.append((int(x), int(y), int(z)))
    kept = []
    for (x, y, z) in sorted(lamps):
        if any(abs(y - b) <= 2 and max(abs(x - a), abs(z - c)) < 4 for a, b, c in kept):
            remove(x, y, z)
            stat['lamp_thinned'] += 1
        else:
            kept.append((x, y, z))
    # 2. flower pots under windows that look onto open ground
    pots = POTS.get(sid, [])
    placed_pots = [(x, z) for (x, y, z), k in t.b.items() if y == py and 'potted_' in k]
    if pots:
        cand = []
        for x in range(sx):
            for z in range(sz):
                if not open_cell(x, z, 1):
                    continue
                for d in wall_side(x, z):
                    dx, dz = D4[d]
                    if WINDOW.search(name_at(x + dx, py + 1, z + dz)) or WINDOW.search(name_at(x + dx, py + 2, z + dz)):
                        cand.append((x, z, d))
                        break
        stat['cand'] += len(cand)
        cand.sort(key=lambda c: (c[0] * 7 + c[1] * 13) % 11)
        for x, z, d in cand:
            if any(max(abs(x - a), abs(z - b)) < 4 for a, b in placed_pots) or (x, z) in taken:
                continue
            if not any(car[x + i, ly, z + j] for i in range(-6, 7) for j in range(-6, 7) if 0 <= x + i < sx and 0 <= z + j < sz):
                continue                                 # only windows that look onto the street
            t.b[(x, py, z)] = pots[(x + z) % len(pots)]
            placed_pots.append((x, z))
            taken.add((x, z))
            stat['pot'] += 1
    # 3. a signpost at the corner of each junction
    signs = [(x, z) for (x, y, z), k in t.b.items() if y == py and 'signpost' in k]
    if FU.has('street_signpost'):
        junction = set()
        for x in range(2, sx - 2):
            for z in range(2, sz - 2):
                if car[x, ly, z] and car[x - 1, ly, z] and car[x + 1, ly, z] and car[x, ly, z - 1] and car[x, ly, z + 1]:
                    junction.add((x, z))
        seen = set()
        for jx, jz in sorted(junction):
            if (jx, jz) in seen:
                continue
            comp = [(jx, jz)]
            seen.add((jx, jz))
            for a, b in comp:
                for dx, dz in D4.values():
                    q = (a + dx, b + dz)
                    if q in junction and q not in seen:
                        seen.add(q)
                        comp.append(q)
            if len(comp) < 6:
                continue
            xs, zs = [c[0] for c in comp], [c[1] for c in comp]
            if any(min(abs(jx2 - a) + abs(jz2 - b) for jx2, jz2 in [(a, b)]) < 0 for a, b in signs):
                continue
            if any(abs((min(xs) + max(xs)) // 2 - a) + abs((min(zs) + max(zs)) // 2 - b) < 9 for a, b in signs):
                continue
            for cx_, cz_ in ((max(xs) + 1, max(zs) + 1), (min(xs) - 1, max(zs) + 1), (max(xs) + 1, min(zs) - 1), (min(xs) - 1, min(zs) - 1)):
                if open_cell(cx_, cz_, 2) and (cx_, cz_) not in taken and not car[cx_, ly, cz_]:
                    t.b[(cx_, py, cz_)] = FU.piece('street_signpost', 'south')
                    if FU.tall('street_signpost'):
                        t.b[(cx_, py + 1, cz_)] = FU.piece('street_signpost', 'south', True, True)
                    taken.add((cx_, cz_))
                    signs.append((cx_, cz_))
                    stat['signpost'] += 1
                    break
    # 5. lamp spacing: a stretch of carriageway left under light 4 gets a lamp post on the kerb beside it
    lamp = LAMP.get(sid)
    if lamp and FU.has(lamp):
        from lightmap import block_light
        import lighting as LT
        deco_ = LT.families()[sid][0]
        # the street layer, and every other layer that is a real street for the audit (a raised yard, a terrace): the lamp rule is the same on each
        open_cnt_ = {}
        for y_ in set(int(v_) for v_ in np.argwhere(car)[:, 1]):
            if y_ + 1 < sy:
                open_cnt_[y_] = int((car[:, y_, :] & M['is_air'][:, y_ + 1, :] & ~M['ceil8'][:, y_ + 1, :]).sum())
        top_ = max(open_cnt_.values(), default=0)
        layers_ = [ly] + [y_ for y_ in sorted(open_cnt_) if y_ != ly and open_cnt_[y_] >= max(40, top_ * 0.4)]
        ly0_, py0_ = ly, py
        for ly in layers_:
            py = ly + 1
            for h in range(2, 6):
                if py + h < sy:
                    ceil[:, py, :] |= solid_[:, py + h, :]
            for rnd_ in range(4):
                gr_, nm_, pr_ = A.from_blocks(t.b, (sx, sy, sz))
                lt = block_light(gr_, nm_, pr_)
                dark_ = [(x, z) for x in range(sx) for z in range(sz) if car[x, ly, z] and lt[x, py, z] < 4 and not ceil[x, py, z]]
                if not dark_:
                    break
                lamps_ = [(x, z) for (x, y, z), k in t.b.items() if y == py and A.LAMP.search(k.split('|')[0].split(':')[-1])]
                lit = set()
                placed = 0
                for cx_, cz_ in dark_:
                    if (cx_, cz_) in lit:
                        continue
                    best = None
                    for gap_, rmax_ in ((4, 6), (4, 11)):                # the usual search first, then the same spacing over a wider area
                        for r_ in range(1, rmax_):
                            for i in range(-r_, r_ + 1):
                                for j in range(-r_, r_ + 1):
                                    X, Z = cx_ + i, cz_ + j
                                    if max(abs(i), abs(j)) != r_ or (X, Z) in taken or not open_cell(X, Z, 3):
                                        continue
                                    if not any(0 <= X + a < sx and 0 <= Z + b < sz and car[X + a, ly, Z + b] for a, b in D4.values()):
                                        continue
                                    if any(max(abs(X - a), abs(Z - b)) < gap_ for a, b in lamps_):
                                        continue
                                    best = (X, Z)
                                    break
                                if best:
                                    break
                            if best:
                                break
                        if best:
                            break
                    if best is None:                                 # a street with walls on both sides: a wall lamp bracket at head height instead of a post
                        for r_ in range(0, 5):
                            for i in range(-r_, r_ + 1):
                                for j in range(-r_, r_ + 1):
                                    X, Z = cx_ + i, cz_ + j
                                    if max(abs(i), abs(j)) != r_ or not (0 <= X < sx and 0 <= Z < sz) or not car[X, ly, Z] or not is_air(X, py + 2, Z) \
                                            or any(max(abs(X - a), abs(Z - b)) < 4 for a, b in lamps_) or near_door(X, Z):
                                        continue
                                    for d_, (ax, az) in D4.items():
                                        W = (X + ax, Z + az)
                                        if 0 <= W[0] < sx and 0 <= W[1] < sz and solid_floor_at(W[0], py + 2, W[1]) and solid_floor_at(W[0], py + 1, W[1]) \
                                                and name_at(W[0], py + 2, W[1]) not in ('water', 'lava') and not name_at(W[0], py + 2, W[1]).endswith(('_door', '_trapdoor', '_leaves')):
                                            best = (X, Z, OPP[d_])
                                            break
                                    if best:
                                        break
                                if best:
                                    break
                            if best:
                                break
                        if best is None:
                            continue
                        X, Z, f_ = best
                        t.b[(X, py + 2, Z)] = LT.prop_state(LT.emitters(deco_)[0], f_)
                        lamps_.append((X, Z))
                        for a in range(X - 8, X + 9):
                            for b in range(Z - 8, Z + 9):
                                lit.add((a, b))
                        stat['bracket_added'] += 1
                        placed += 1
                        continue
                    X, Z = best
                    t.b[(X, py, Z)] = FU.piece(lamp, 'south')
                    if FU.tall(lamp):
                        t.b[(X, py + 1, Z)] = FU.piece(lamp, 'south', True, True)
                    taken.add((X, Z))
                    lamps_.append((X, Z))
                    for a in range(X - 8, X + 9):
                        for b in range(Z - 8, Z + 9):
                            lit.add((a, b))
                    stat['lamp_added'] += 1
                    placed += 1
                if not placed:
                    break
        ly, py = ly0_, py0_
    # 4. faction stock on the pavement strip beside the facades, yards, squares and flower boxes (tools/street_items.py)
    import street_items as SI
    import towns as T
    site = SI.Site(t, T.SPECS[sid]['style'], sid, py, ly, path.stem, dict(
        open_cell=open_cell, wall_side=wall_side, solid_at=lambda x, y, z: 0 <= x < sx and 0 <= y < sy and 0 <= z < sz and bool(solid_[x, y, z]), near_door=near_door, name_at=name_at, taken=taken, sx=sx, sz=sz, names=names,
        street_near=lambda x, z: any(car[x + i, ly, z + j] for i in range(-6, 7) for j in range(-6, 7) if 0 <= x + i < sx and 0 <= z + j < sz)))
    SI.dress(site, stat)
    return stat, f, t, bool(stat)


def job(a):
    path, sid = a
    stat, f, t, changed = fix_piece(path, sid)
    if changed:
        write(f, t, Counter(), path)
    return path, stat


def run(args):
    fam = families()
    jobs = []
    for sid in fam:
        if args and sid not in args:
            continue
        for p in [STRUCT / (sid + '.nbt')] + sorted((STRUCT / 'towns' / sid).glob('*.nbt')):
            if p.exists():
                jobs.append((p, sid))
    tot = Counter()
    from multiprocessing import Pool
    with Pool(min(10, len(jobs) or 1)) as pool:
        for path, stat in pool.imap_unordered(job, jobs):
            tot.update(stat)
    print('street pass:', len(jobs), 'pieces', dict(tot))


if __name__ == '__main__':
    run([a for a in sys.argv[1:] if not a.startswith('--')])
