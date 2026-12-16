"""Round 11: a real way in for every chest of the faction settlements that no flood fill can reach.

voidfill.py gives a furnished room a ladder or a two-high archway when it can. What it cannot fix is a room built with no
way in at all: a loft over a longhouse with no stair, a hall room behind a blank wall, a tower floor, a keep chamber. This pass finds
every container that no standing cell beside it reaches (same seeds and rules as voidfill and audit_structures), takes the room
round it (the unreached standing cells joined to the chest) and gives it, in this order of preference:

  1. a DOOR where the room meets a reached cell on the same level (a ground-floor room next to the street or a corridor): the
     settlement's own door (Style.door), jambs in the style's trim, a one or two block wall, solid on both sides of the cut, never
     the cell in front of the chest, preferring the outside to another room, a plain run of wall and a cell not crowded by furniture;
  2. a STRAIGHT FLIGHT of stairs in the style's wood (h steps over a plank riser, the deck cut over the last steps, a rail round the
     hole) from a reached floor below up to the room: soft furnishing in the way (rugs, candles, chairs, stools, benches, desks) is cleared, never a
     chest, bed, door, stair or wall;
  3. a LADDER up a plain wall (backing block behind every cell, the deck cut, a free cell in front at both ends).

    python tools/town_access.py                 every settlement
    python tools/town_access.py frostfang_lodge only these
    python tools/town_access.py --list          report what would be built, change nothing

Idempotent: with every chest reached it changes nothing. Order of a settlement: towns.py, city_dressing.py, roof_dressing.py,
voidfill.py, town_access.py, lighting.py (the lamps of the new doors and landings come from lighting.py).
"""
import re
import sys
from collections import deque
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_structures as AS  # noqa: E402
import gore_dressing as GD  # noqa: E402
import lighting as LG  # noqa: E402
import voidfill as VF  # noqa: E402

HORIZ = AS.HORIZ
DIRV = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
NOT_FULL = re.compile(VF.NOT_FULL.pattern.replace('loom', '(^|_)loom')[:-1] + '|campfire|hutch|cabinet|dresser|wardrobe|cupboard|lectern|grindstone)')        # voidfill's list reads gloom_bricks as a loom
GLASSY = re.compile(r'(pane|glass|bars)')
CLEARABLE = re.compile(r'(carpet|rug|candle|lantern|pot$|flower|chair|stool|(^|_)table|(^|_)bench|settle|crate|sack|(^|_)rack|dummy|planter|brazier|globe|vase|urn|bucket|'
                       r'basket|desk|pelt|trunk|drum|totem|bone_pile|skull|mannequin|sconce|pendant|banner|torch|plate|wares|jar|mug|book|cot$|pallet|bedroll|stand$)')


def style_of(rel):
    import towns as T
    sid = rel.split('/')[1] if rel.startswith('towns/') else rel
    return T.SPECS[sid]['style']


def trim_block(S):
    t = S.trim if isinstance(S.trim, str) else S.trim[0][0]
    if re.search(r'(_log|_wood|stem)$', t.split('|')[0]):
        t = t.split('|')[0] + '|axis=y'
    return t


class View:
    """Arrays of one stitched template that the three builders read."""

    def __init__(self, rel, town=True):
        self.sc = sc = AS.Scene(rel)
        self.stand, self.roofed, self.seen = AS.reach_map(sc, seeds=VF.seeds_for(sc) if town else None)
        names = sc.names + ['air']
        g = sc.g
        self.size = sc.size
        self.full = np.array([not NOT_FULL.search(n) and not CLEARABLE.search(n) for n in names])[g] & ~sc.rock
        self.glassy = np.array([bool(GLASSY.search(n)) for n in names])[g]
        self.air = sc.airish[g] | (sc.rock if sc.single else False)          # a single's unlisted cells are open air, not rock (reach_map does the same)
        clr = np.array([bool(CLEARABLE.search(n)) for n in names])[g]
        thin = np.array([bool(AS.AI.THIN.search(n)) and not re.search(r'(ladder|door|fence|wall$|bars|pane|chain|stairs|slab)', n) for n in names])[g]
        self.furn = clr
        self.soft = clr | thin
        self.free = self.air | self.soft
        self.tiles = set(sc.tiles)

    def inside(self, x, y, z):
        sx, sy, sz = self.size
        return 0 <= x < sx and 0 <= y < sy and 0 <= z < sz


def region_of(v, chest, limit=1500):
    """Unreached standing cells joined to the chest (4-neighbour moves, one block up or down)."""
    x, y, z = chest
    got, q = set(), deque()
    for dx, dz in HORIZ:
        for dy in (0, -1, 1):
            c = (x + dx, y + dy, z + dz)
            if v.inside(*c) and v.stand[c] and not v.seen[c]:
                got.add(c)
                q.append(c)
    while q and len(got) < limit:
        cx, cy, cz = q.popleft()
        for dx, dz in HORIZ:
            for dy in (0, 1, -1):
                n = (cx + dx, cy + dy, cz + dz)
                if n not in got and v.inside(*n) and v.stand[n] and not v.seen[n]:
                    got.add(n)
                    q.append(n)
    return got


# ----------------------------------------------------------------------------------------------------------------- 1. doors
def door_candidates(v, region, chest):
    out = []
    sx, sy, sz = v.size
    solid = v.full | v.glassy
    for (x, y, z) in region:
        for f, (dx, dz) in DIRV.items():
            for thick in (1, 2):
                ax, az = x + dx * (thick + 1), z + dz * (thick + 1)
                if not (0 <= ax < sx and 0 <= az < sz):
                    continue
                tgt = next(((ax, ty, az) for ty in (y, y - 1) if v.inside(ax, ty, az) and v.stand[ax, ty, az] and v.seen[ax, ty, az]), None)
                if tgt is None or (getattr(v.sc, 'rock', None) is not None and (v.sc.rock[tgt] or v.sc.rock[x + dx, y, z + dz])):
                    continue                                                           # a door never opens into an unlisted (terrain) cell
                wall = [(x + dx * i, y, z + dz * i) for i in range(1, thick + 1)]
                ok = True
                for (a, yy, b) in wall:
                    if not (v.full[a, yy, b] and v.full[a, yy + 1, b]) or (a, yy, b) in v.tiles or (a, yy + 1, b) in v.tiles:
                        ok = False
                        break
                    if thick == 1 and yy + 2 < sy and not solid[a, yy + 2, b]:
                        ok = False
                        break
                    for o in (-1, 1):
                        qa, qb = a - dz * o, b + dx * o
                        if not (0 <= qa < sx and 0 <= qb < sz and solid[qa, yy, qb] and solid[qa, yy + 1, qb] and (qa, yy, qb) not in v.tiles):
                            ok = False
                if not ok:
                    continue
                run = sum(1 for o in range(-3, 4) if v.inside(x + dx - dz * o, y, z + dz + dx * o) and v.full[x + dx - dz * o, y, z + dz + dx * o]
                          and v.full[x + dx - dz * o, y + 1, z + dz + dx * o])
                d_chest = abs(x - chest[0]) + abs(z - chest[2])
                crowd = sum(1 for ddx, ddz in HORIZ if v.inside(x + ddx, y, z + ddz) and not v.air[x + ddx, y, z + ddz] and not v.full[x + ddx, y, z + ddz])
                outside = not v.roofed[tgt]
                out.append(((1 if outside else 0, -thick, min(d_chest, 6), run, -crowd), dict(kind='door', wall=wall, facing=f, inside=(x, y, z), outside=tgt)))
    out.sort(key=lambda c: c[0], reverse=True)
    return out


# ----------------------------------------------------------------------------------------------------------------- 2. flights
def flight_candidates(v, region):
    """Straight flights: the landing is a region cell at feet y U; h steps climb from a reached cell s0 at feet L = U - h (h 3..7)."""
    out = []
    for (ux, uy, uz) in region:
        for f, (dx, dz) in DIRV.items():
            for h in (5, 4, 6, 3, 7, 8):
                L = uy - h
                s0 = (ux - dx * (h + 1), L, uz - dz * (h + 1))
                if L < 1 or not v.inside(*s0) or not (v.seen[s0] and v.stand[s0]) or v.furn[s0[0], L - 1, s0[2]] or v.air[s0[0], L - 1, s0[2]]:
                    continue                                                           # the foot of the flight stands on a real floor, not on a desk
                cells, clears, fills, bad = [], [], [], False
                for k in range(1, h + 1):
                    cx, cz = s0[0] + dx * k, s0[2] + dz * k
                    yk = L + k - 1
                    if not v.inside(cx, yk + 2, cz) or not v.inside(cx, uy + 1, cz):
                        bad = True
                        break
                    for yy in range(L, yk):                                           # riser
                        if v.full[cx, yy, cz] and (cx, yy, cz) not in v.tiles:
                            continue
                        if v.free[cx, yy, cz] and (cx, yy, cz) not in v.tiles:
                            fills.append((cx, yy, cz))
                        else:
                            bad = True
                    for yy in range(yk, yk + 3):                                      # the step and its head room
                        c = (cx, yy, cz)
                        if c in v.tiles:
                            bad = True
                        elif v.air[c]:
                            pass
                        elif v.soft[c]:
                            clears.append(c)
                        elif yy == uy - 1 and v.full[c]:
                            clears.append(c)                                          # the deck over the flight is cut
                        else:
                            bad = True
                    if bad:
                        break
                    cells.append((cx, yk, cz))
                if bad:
                    continue
                for k in (h - 2, h - 1):                                              # the upper floor over the cut deck must be free too
                    cx, cz = s0[0] + dx * k, s0[2] + dz * k
                    for yy in (uy, uy + 1):
                        if v.air[cx, yy, cz]:
                            continue
                        if v.soft[cx, yy, cz] and (cx, yy, cz) not in v.tiles:
                            clears.append((cx, yy, cz))
                        else:
                            bad = True
                if bad:
                    continue
                lx, lz = s0[0] + dx * (h + 1), s0[2] + dz * (h + 1)                   # the cell at the top of the flight: standable, two high
                if not (v.stand[lx, uy, lz] or (v.free[lx, uy, lz] and v.free[lx, uy + 1, lz])):
                    continue
                crowd = sum(1 for c in clears if not v.air[c])
                out.append(((-crowd, -abs(h - 5)), dict(kind='flight', s0=s0, facing=f, h=h, L=L, uy=uy, cells=cells, clears=sorted(set(clears)), fills=sorted(set(fills)))))
    out.sort(key=lambda c: c[0], reverse=True)
    return out


def build_flight(t, S, o, plan):
    from structures import stairs as mkstairs
    ox, oy, oz = o
    f, h, uy = plan['facing'], plan['h'], plan['uy']
    for (x, y, z) in plan['clears']:
        t.b[(x + ox, y + oy, z + oz)] = 'air'
    for (x, y, z) in plan['fills']:
        t.b[(x + ox, y + oy, z + oz)] = S.planks
    for (x, yk, z) in plan['cells']:
        t.b[(x + ox, yk + oy, z + oz)] = mkstairs(S.wood, f)
    dx, dz = DIRV[f]
    lx, lz = -dz, dx
    for (x, yk, z) in plan['cells'][h - 3:h - 1]:                                       # a rail on the open sides of the hole
        for s in (-1, 1):
            q = (x + lx * s + ox, uy + oy, z + lz * s + oz)
            if (t.b.get(q) or 'air') in ('air', 'cave_air'):
                t.b[q] = S.fence


# ----------------------------------------------------------------------------------------------------------------- 3. ladders
def ladder_candidates(v, region):
    """A ladder up a plain wall: the top cell is a region cell or a piece of soft furniture beside one, the way off is a region cell."""
    out = []
    cells_ok = set(region)
    for (x, y, z) in region:
        for dx, dz in HORIZ:
            c = (x + dx, y, z + dz)
            if v.inside(*c) and v.soft[c] and not v.air[c] and v.free[c[0], y + 1, c[2]] and v.full[c[0], y - 1, c[2]]:
                cells_ok.add(c)
    for (ux, uy, uz) in cells_ok:
        for f, (dx, dz) in DIRV.items():                                              # f: the way the ladder faces; the wall is behind it
            bx, bz, fx, fz = ux - dx, uz - dz, ux + dx, uz + dz
            if not (v.inside(bx, uy, bz) and v.inside(fx, uy, fz)) or (fx, uy, fz) not in region:
                continue
            for h in range(3, 9):
                L = uy - h
                if L < 1 or not (v.seen[fx, L, fz] and v.stand[fx, L, fz]) or v.furn[fx, L - 1, fz] or v.air[fx, L - 1, fz]:
                    continue
                cells = [(ux, y, uz) for y in range(L, uy + 1)]
                if any(((not v.air[c]) and not v.soft[c] and not (c[1] == uy - 1 and v.full[c])) or c in v.tiles for c in cells):
                    continue
                back = [(bx, y, bz) for y in range(L, uy + 1)]
                if any(c in v.tiles or not (v.full[c] or v.free[c]) for c in back):
                    continue
                pegs = [c for c in back if not v.full[c]]                           # a free cell behind the ladder gets a plank post to hang on
                if len(pegs) > 6:
                    continue
                if not (v.free[ux, uy + 1, uz] and v.free[fx, uy + 1, fz] and v.free[fx, L, fz] and v.free[fx, L + 1, fz]):
                    continue
                out.append(((-sum(1 for c in cells if not v.air[c]) - 2 * len(pegs), -abs(h - 5)), dict(kind='ladder', x=ux, z=uz, L=L, uy=uy, facing=f, pegs=pegs)))
    out.sort(key=lambda c: c[0], reverse=True)
    return out


def shaft_candidates(v, region):
    """A ladder shaft between a region cell and a reached floor straight above or below it, cut through whatever lies between
    (a floor deck, the solid mass of a keep). The ladder hangs on a full block behind it (a plank post where there is none, at most 6)."""
    out = []
    sx, sy, sz = v.size
    for (rx, ry, rz) in region:
        for f, (dx, dz) in DIRV.items():
            bx, bz, fx, fz = rx - dx, rz - dz, rx + dx, rz + dz
            if not (v.inside(bx, ry, bz) and v.inside(fx, ry, fz)) or not (v.free[fx, ry, fz] and v.free[fx, ry + 1, fz]):
                continue
            for sign in (1, -1):
                for H in range(3, 17):
                    T = ry + sign * H
                    if not v.inside(rx, T, rz) or not v.inside(fx, T + 1, fz):
                        break
                    if not (v.seen[rx, T, rz] and v.stand[rx, T, rz] and v.seen[fx, T, fz] and v.stand[fx, T, fz] and not v.furn[fx, T - 1, fz]):
                        continue
                    lo, hi = min(ry, T), max(ry, T)
                    col = [(rx, y, rz) for y in range(lo, hi + 1)]
                    if any(c in v.tiles for c in col):
                        continue
                    cuts = [c for c in col if not (v.air[c] or v.soft[c])]
                    if any(not v.full[c] for c in cuts) or len(cuts) > 14:
                        continue
                    back = [(bx, y, bz) for y in range(lo, hi + 1)]
                    if any(c in v.tiles or not (v.full[c] or v.free[c]) for c in back):
                        continue
                    pegs = [c for c in back if not v.full[c]]
                    if len(pegs) > 6:
                        continue
                    if not (v.free[rx, hi + 1, rz] and v.free[rx, lo + 1, rz] or True):
                        continue
                    out.append(((-len(cuts) - 2 * len(pegs), -H), dict(kind='shaft', x=rx, z=rz, lo=lo, hi=hi, facing=f, cuts=cuts, pegs=pegs)))
    out.sort(key=lambda c: c[0], reverse=True)
    return out


def build_shaft(t, S, o, plan):
    ox, oy, oz = o
    for (x, y, z) in plan['cuts']:
        t.b[(x + ox, y + oy, z + oz)] = 'air'
    for y in range(plan['lo'], plan['hi'] + 1):
        t.b[(plan['x'] + ox, y + oy, plan['z'] + oz)] = 'ladder|facing=' + plan['facing']
    for (x, y, z) in plan['pegs']:
        t.b[(x + ox, y + oy, z + oz)] = S.planks


def build_ladder(t, S, o, plan):
    ox, oy, oz = o
    for y in range(plan['L'], plan['uy'] + 1):
        t.b[(plan['x'] + ox, y + oy, plan['z'] + oz)] = 'ladder|facing=' + plan['facing']
    for (x, y, z) in plan.get('pegs', []):
        t.b[(x + ox, y + oy, z + oz)] = S.planks


# ----------------------------------------------------------------------------------------------------------------- doors, written
def build_door(t, S, o, plan):
    from structures import door as mkdoor
    ox, oy, oz = o
    f = plan['facing']
    dx, dz = DIRV[f]
    for i, (x, y, z) in enumerate(plan['wall']):
        if i == 0:
            t.b[(x + ox, y + oy, z + oz)] = mkdoor(S.door, f, 'lower')
            t.b[(x + ox, y + 1 + oy, z + oz)] = mkdoor(S.door, f, 'upper')
        else:
            t.b[(x + ox, y + oy, z + oz)] = 'air'
            t.b[(x + ox, y + 1 + oy, z + oz)] = 'air'
    trim = trim_block(S)
    for (x, y, z) in plan['wall']:
        for s in (-1, 1):
            for yy in (y, y + 1):
                p = (x - dz * s + ox, yy + oy, z + dx * s + oz)
                cur = (t.b.get(p) or 'air').split('|')[0]
                if cur != 'air' and not GLASSY.search(cur) and not NOT_FULL.search(cur):
                    t.b[p] = trim


def build(plan, t, S, o):
    {'door': build_door, 'flight': build_flight, 'ladder': build_ladder, 'shaft': build_shaft}[plan['kind']](t, S, o, plan)


def all_candidates(v, region, chest):
    """Doors first, then flights, then ladders; each list best first."""
    out = []
    for fn in (lambda: door_candidates(v, region, chest), lambda: flight_candidates(v, region), lambda: ladder_candidates(v, region), lambda: shaft_candidates(v, region)):
        out += [c[1] for c in fn()[:8]]
    return out


def state(rel):
    """(unreached containers, number of unreached standing cells under a roof) of one template."""
    v = View(rel)
    lost = int((v.stand & v.roofed & ~v.seen).sum())
    fill, kept, chests, origin = VF.analyse(rel)
    return v, {(x, y, z) for nm, x, y, z in chests}, lost


def process(a):
    path, listing = a
    rel = path.relative_to(AS.S).as_posix()[:-4]
    S = style_of(rel)
    log, done = [], 0
    v, chests, lost = state(rel)
    skip = set()
    for it in range(12):
        todo = sorted(c for c in chests if c not in skip)
        if not todo:
            break
        target = todo[0]
        reg = region_of(v, target)
        cands = all_candidates(v, reg, target)
        if not cands:
            log.append((target, len(reg), 'NO WAY IN FOUND'))
            skip.add(target)                                                          # another chest may open the way (a vault under a tower)
            continue
        original = path.read_bytes()
        best = None
        for plan in cands[:10]:
            brief = {k: plan[k] for k in plan if k in ('kind', 'facing', 'h', 'wall', 's0', 'x', 'z', 'lo', 'hi')}
            if listing:
                log.append((target, len(reg), brief))
                best = (None, plan, brief, None)
                break
            f, t = GD.load(path, path.stem)
            build(plan, t, S, v.sc.origin)
            LG.write(f, t, {}, path)
            v2, chests2, lost2 = state(rel)
            reg2 = region_of(v2, target) if target in chests2 else set()
            path.write_bytes(original)
            # valid: no container that was reached is lost, little else is shut in, and the target is reached or its room has shrunk
            if chests2 <= chests and lost2 <= lost + 2 and (target not in chests2 or len(reg2) < len(reg)):
                rank = (len(chests2), len(reg2), lost2, {'door': 0, 'flight': 1, 'ladder': 2, 'shaft': 3}[plan['kind']])
                if best is None or rank < best[0]:
                    best = (rank, plan, brief, (chests2, lost2, len(reg2)))
        if listing:
            break
        if best is None:
            log.append((target, len(reg), 'NO CANDIDATE PASSED THE CHECK'))
            skip.add(target)
            continue
        rank, plan, brief, res = best
        f, t = GD.load(path, path.stem)
        build(plan, t, S, v.sc.origin)
        LG.write(f, t, {}, path)
        v, chests, lost = state(rel)
        log.append((target, len(reg), brief, 'reached' if target not in chests else f'room {len(reg)} > {res[2]}'))
        done += 1
        skip.clear()
    if done:
        fixed = repair_ladders(path, S)
        if fixed:
            log.append(('backing', fixed, 'plank posts behind ladders that hung on furniture'))
    return rel, done, log


def repair_ladders(path, S):
    """A ladder the audit calls bad (its backing cell is not solid for it: a hearth, a hutch) gets a plank post behind it; returns the number fixed."""
    import audit_interiors as AI
    f, t = GD.load(path, path.stem)
    grid, names, props = AI.from_blocks(t.b, (t.sx, t.sy, t.sz))
    bad = AI.audit_arrays(grid, names, props)['issues']['bad_ladder']
    n = 0
    for (_, x, y, z) in bad:
        k = t.b.get((x, y, z), 'air')
        face = dict(p.split('=') for p in k.split('|')[1].split(',')).get('facing', 'north') if '|' in k else 'north'
        dx, dz = AI.FACING.get(face, (0, -1))
        t.b[(x - dx, y, z - dz)] = S.planks
        n += 1
    if n:
        LG.write(f, t, {}, path)
    return n


# ----------------------------------------------------------------------------------------------------------------- the single structures (castles, keeps, villages)
SINGLE_STYLE = {'thorn_court': 'thorn_capital', 'fang_hold': 'frostfang_lodge', 'hunter_village': 'dawn_bastion', 'vesper_city': 'vesper_town', 'vharn_citadel': 'vesper_town',
                'vesper_manor': 'vesper_town', 'blood_cathedral': 'vesper_town', 'cinder_palace': 'cinder_forge_city', 'ivory_keep': 'pale_necropolis',
                'ashen_warren': 'ashen_warcamp', 'penitent_monastery': 'penitent_fortress', 'ember_bastion': 'dawn_bastion', 'dawn_chapel': 'dawn_bastion',
                'sunken_cathedral': 'penitent_fortress', 'seraph_gate': 'dawn_bastion', 'nyx_sanctum': 'vesper_town', 'lilin_spire': 'vesper_town'}


def single_style(sid):
    import towns as T
    return T.SPECS[SINGLE_STYLE.get(sid, 'vesper_town')]['style']


def rooms_of_view(v):
    """Clumps of unreached indoor standing cells that audit_structures counts as rooms (unreach_floor), biggest first."""
    sc = v.sc
    solid_full = AS.walkable(sc)[1]
    lost = v.stand & v.roofed & ~v.seen
    sx, sy, sz = sc.size
    out = []
    for grp in VF.clumps(lost):
        fullb = sum(1 for (a, b, c) in grp if b > 0 and bool(solid_full[a, b - 1, c]))
        xs_ = [g[0] for g in grp]
        zs_ = [g[2] for g in grp]
        sup = [sum(1 for dx, dz in HORIZ if 0 <= a + dx < sx and 0 <= c + dz < sz and b > 0 and bool(solid_full[a + dx, b - 1, c + dz])) for (a, b, c) in grp]
        narrow = (min(max(xs_) - min(xs_), max(zs_) - min(zs_)) <= 1) or (sum(sup) / len(sup) <= 2.3)
        if len(grp) >= 4 and fullb >= 4 and fullb >= 0.5 * len(grp) and not narrow:
            out.append(set(grp))
    out.sort(key=len, reverse=True)
    return out


def single_state(sid):
    v = View(sid, town=False)
    rooms = rooms_of_view(v)
    chests = set()
    for pos in v.tiles:
        x, y, z = pos
        if AS.CONTAINER.search(v.sc.name_at(x, y, z)) and not any(v.inside(x + dx, y + dy, z + dz) and v.seen[x + dx, y + dy, z + dz] for dx, dz in HORIZ for dy in (0, -1, 1)):
            chests.add(pos)
    return v, rooms, chests


def process_single(a):
    sid, listing, limit = a
    path = AS.S / (sid + '.nbt')
    S = single_style(sid)
    log, done = [], 0
    v, rooms, chests = single_state(sid)
    skip = set()
    for it in range(limit * 8):
        if done >= limit:
            break
        todo = sorted([r for r in rooms if min(r) not in skip], key=lambda r: (min(c[1] for c in r), -len(r)))        # lowest floors first: an upper floor needs a reached one below
        if not todo:
            break
        room = todo[0]
        rock = v.sc.rock
        if sum(1 for c in room if rock[c]) > 0.25 * len(room):                          # a pocket of unlisted terrain cells is not a built room
            log.append((min(room), len(room), 'ROCK POCKET (unlisted cells), skipped'))
            skip.add(min(room))
            continue
        room = {c for c in room if not rock[c]}
        cx = sum(c[0] for c in room) // len(room)
        cz = sum(c[2] for c in room) // len(room)
        cands = all_candidates(v, room, (cx, min(c[1] for c in room), cz))
        if not cands:
            log.append((min(room), len(room), 'NO WAY IN FOUND'))
            skip.add(min(room))
            continue
        original = path.read_bytes()
        best = None
        for plan in cands[:8]:
            brief = {k: plan[k] for k in plan if k in ('kind', 'facing', 'h', 'wall', 's0', 'x', 'z', 'lo', 'hi')}
            if listing:
                log.append((min(room), len(room), brief))
                break
            f, t = GD.load(path, path.stem)
            build(plan, t, S, v.sc.origin)
            LG.write(f, t, {}, path)
            v2, rooms2, chests2 = single_state(sid)
            path.write_bytes(original)
            still = [r for r in rooms2 if r & room]
            if chests2 <= chests and len(rooms2) <= len(rooms) and (not still or len(still[0]) < len(room)):
                rank = (len(rooms2), sum(len(r) for r in rooms2), {'door': 0, 'flight': 1, 'ladder': 2, 'shaft': 3}[plan['kind']])
                if best is None or rank < best[0]:
                    best = (rank, plan, brief, len(rooms2))
        if listing:
            break
        if best is None:
            log.append((min(room), len(room), 'NO CANDIDATE PASSED THE CHECK'))
            skip.add(min(room))
            continue
        _, plan, brief, n2 = best
        f, t = GD.load(path, path.stem)
        build(plan, t, S, v.sc.origin)
        LG.write(f, t, {}, path)
        v, rooms, chests = single_state(sid)
        log.append((min(room), len(room), brief, f'rooms now {len(rooms)}'))
        done += 1
    return sid, done, log


def run_singles(ids, listing=False, limit=8):
    from multiprocessing import Pool
    with Pool(min(6, len(ids) or 1)) as pool:
        for sid, done, log in pool.imap_unordered(process_single, [(i, listing, limit) for i in ids]):
            for row in log:
                print(f'{sid:22s} {row}', flush=True)
            print(f'{sid}: {done} ways in built', flush=True)


def run(args, listing=False):
    jobs = []
    for sid in VF.SETTLEMENTS:
        if args and sid not in args:
            continue
        files = [AS.S / (sid + '.nbt')] + sorted((AS.S / 'towns' / sid).glob('*.nbt'))
        jobs += [(p, listing) for p in files if p.exists()]
    from multiprocessing import Pool
    total = 0
    with Pool(min(10, len(jobs) or 1)) as pool:
        for rel, done, log in pool.imap_unordered(process, jobs):
            total += done
            for row in log:
                print(f'{rel:46s} {row}', flush=True)
    print('town_access: listing only' if listing else f'town_access: {total} ways in built')


if __name__ == '__main__':
    ids = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--singles' in sys.argv:
        run_singles(ids, '--list' in sys.argv)
    else:
        run(ids, '--list' in sys.argv)
