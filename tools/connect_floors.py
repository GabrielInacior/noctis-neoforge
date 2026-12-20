"""Ways in for the floors nobody can walk to: real stair flights, ladders and door cuts, found by the audit's own flood fill.

    python tools/connect_floors.py thorn_court [cinder_palace ...]      # connect every unreachable floor of these single templates
    python tools/connect_floors.py --check thorn_court                  # only list what it would do

The audit (`audit_structures.py`, `unreach_floor`) flood-fills the walkable floor from the ground and groups what it cannot reach into clumps of four cells
or more. A clump is a floor that has no stairs, no ladder and no door. For each clump, in this order of preference, this pass builds:

  1. door    a clump cell and a reached cell on the same level with a wall of one to four blocks between: a 1 x 2 arch is cut through it;
  2. flight  a straight stair flight of 1 to 12 steps between a reached cell and a clump cell on another level: stairs facing the way they climb,
             solid under every step (no floating flight), head room over every step (the upper floor is opened over the last three steps and a fence
             closes the opening on the upper floor), a landing on the clump's floor;
  3. ladder  a ladder in the same column as a reached cell and a clump cell (2 to 14 blocks), backed by a solid wall along its whole height, through
             a one block hole in the upper floor.

Before these, `corbels` turns the 3 x 3 plates round a pier (a capital or a lamp bracket, which a flood fill counts as a floor) into corbels: top-half stairs on
the four sides and nothing in the corners. Nobody could ever stand there; now it is no longer drawn as a floor.

Every edit is checked by building again and flood-filling again: it is kept only when the number of unreachable standing cells goes down. Cells that are
not listed in the template (the world's own terrain) are never touched, and neither is a chest, a barrel, a spawner or any other block entity (a sign or a
lectern of the story pass counts as soft: tools/story_pass.py hangs them again). Idempotent: a floor that is already reachable is left alone.
castle_dress.dress() calls `apply(name)` after the lamps and chests are placed and before the story pass.
"""
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_interiors as AI  # noqa: E402
import audit_structures as A  # noqa: E402
import flight_dress as FD  # noqa: E402
import gore_dressing as GD  # noqa: E402
import nbtlib as nb  # noqa: E402

STRUCT = A.S
DIRS = {'east': (1, 0), 'west': (-1, 0), 'south': (0, 1), 'north': (0, -1)}
OPP = {'east': 'west', 'west': 'east', 'south': 'north', 'north': 'south'}
# what a flight or a ladder may clear (furniture, carpets, lamps, cobwebs: whole words of the block name, so `mirrorstone` is not a mirror) and what is no cube
SOFT_WORDS = set("""carpet rug candle candles cobweb web vine bone bones skull skulls skeleton remains blood pool moss fern grass flower flowers rubble dust petal petals lichen
string snow banner lantern chain torch sconce sign chair stool table desk bench pew shelf bookcase rack crate pot plant statue brazier chandelier candelabra plinth
reliquary font kneeler sofa couch piano clock mirror wardrobe bed cot bunk rod hanging barrel lectern stand cushion pillow tapestry drapery curtain rope hook
pile heap drip spilled splatter rib ribs plate roots bush sprout sprouts mushroom fungus""".split())
NOT_CUBE_WORDS = SOFT_WORDS | set("""stairs slab glass pane bars fence door trapdoor wall leaves gate ladder slime honey water lava fire cactus cake head chest spawner jigsaw
anvil cauldron furnace smoker loom brewing bell button lever rail planter altar coffin sarcophagus throne organ lamp fireplace forge press grindstone enchanting
beacon conduit portal frame vault trial sculk shrieker sensor""".split())


def _words(nm):
    return set(nm.split('_'))


MAX_STEPS = 80


class W:
    """The template as arrays: what a flight may clear (`CL`), what is a wall or a floor block (`CUBE`), and the audit's reach."""

    def __init__(self, sid):
        self.sid = sid
        sc = self.sc = A.Scene(sid)
        self.size = sc.size
        names = sc.names + ['air']
        self.names = names
        n = len(names)
        air_n = np.array([nm in AI.AIR for nm in names])
        soft_n = np.array([bool(_words(nm) & SOFT_WORDS) or bool(AI.THIN.search(nm)) for nm in names])
        cube_n = np.array([(nm not in AI.AIR) and not AI.THIN.search(nm) and not (_words(nm) & NOT_CUBE_WORDS) and nm != 'stone' for nm in names])
        stair_n = np.array([nm.endswith('_stairs') or nm.endswith('_slab') for nm in names])
        g = np.where(sc.grid < 0, n - 1, sc.grid)
        listed = (sc.grid >= 0) & ~sc.rock
        cl = listed & (air_n[g] | soft_n[g])
        # a cell the generator never wrote, above the template's ground, is open air (the audit reads it so as well)
        solid_share = (listed & cube_n[g]).mean(axis=(0, 2))
        self.gy = int(max([y for y in range(sc.size[1]) if solid_share[y] >= .8] or [0]))
        above = np.zeros(sc.size, dtype=bool)
        above[:, self.gy + 2:, :] = True
        cl |= ~listed & above
        cube = listed & cube_n[g]
        step = listed & stair_n[g]
        for (x, y, z), nbt in sc.tiles.items():
            idn = str(nbt.get('id', ''))
            if idn in ('minecraft:sign', 'minecraft:lectern', 'minecraft:hanging_sign'):
                cl[x, y, z] = True
            else:
                cl[x, y, z] = False
                cube[x, y, z] = False
                step[x, y, z] = False
        self.CL, self.CUBE, self.STEP = cl, cube, step
        self.stand, self.roofed, self.seen = A.reach_map(sc)
        self.clumps = [grp for grp, kind in A.unreached_clumps(sc, self.stand, self.roofed, self.seen) if kind == 'floor']
        lostm = (self.stand & self.roofed) & ~self.seen
        self.lost = int(lostm.sum())
        self.lost_cells = {tuple(int(v) for v in c) for c in np.argwhere(lostm)}
        # the structure's own stairs, fill and fence: the most common stair block that has a full block beside it in the palette
        cnt = {}
        for i, nm in enumerate(sc.names[:-1]):
            if nm.endswith('_stairs') and sc.props[i].get('half') == 'bottom':
                cnt[nm] = cnt.get(nm, 0) + int((sc.grid == i).sum())
        base = set(sc.names)
        self.stair, self.fill = 'stone_brick_stairs', 'stone_bricks'
        for nm, _ in sorted(cnt.items(), key=lambda kv: -kv[1]):
            stem = nm[:-len('_stairs')]
            for cand in (stem + 's', stem, stem + '_planks', stem + '_bricks'):
                if cand in base and cand not in ('stone',):
                    self.stair, self.fill = nm, cand
                    break
            else:
                continue
            break
        self.fence = 'dark_oak_fence'
        for nm in sc.names:
            if nm.endswith('_fence') and not nm.startswith('nether'):
                self.fence = nm
                break

    def inb(self, p):
        return 0 <= p[0] < self.size[0] and 0 <= p[1] < self.size[1] and 0 <= p[2] < self.size[2]

    def cl(self, p):
        return self.inb(p) and bool(self.CL[p])

    def cube(self, p):
        return self.inb(p) and bool(self.CUBE[p])

    def st(self, p):
        return self.inb(p) and bool(self.stand[p])

    def reached(self, p):
        return self.inb(p) and bool(self.stand[p]) and bool(self.seen[p])


# ---------------------------------------------------------------- the plans: each returns a dict {cell: state key} or None
def plan_door(w, q, d, k, dy=0):
    """A wall of k blocks from the clump cell q towards d to a reached cell on the same level (dy = 0) or one block higher or lower: cut a 1 x 2 arch.
    With a step of one block the cell of the wall next to the lower side becomes a stair, so nobody has to jump."""
    x, y, z = q
    dx, dz = DIRS[d]
    far = (x + dx * (k + 1), y + dy, z + dz * (k + 1))
    if not w.reached(far):
        return None
    hi = max(y, far[1])                                     # the level of the passage: the stand cell level of its higher end
    cells = {}
    for i in range(1, k + 1):
        p = (x + dx * i, hi, z + dz * i)
        if not (w.cube(p) and w.cube((p[0], hi + 1, p[2])) and w.cube((p[0], hi - 1, p[2]))):
            return None
        cells[p] = 'air'
        cells[(p[0], hi + 1, p[2])] = 'air'
    if dy:
        # the wall cell beside the lower end holds the step: a stair rising towards the higher end
        if dy > 0:
            c1, e = (x + dx, hi - 1, z + dz), d
        else:
            c1, e = (x + dx * k, hi - 1, z + dz * k), OPP[d]
        cells[c1] = f'{w.stair}|facing={e},half=bottom,shape=straight'
        low = q if dy > 0 else far
        if not w.cl((low[0], hi, low[2])):                  # head room over the lower end
            return None
    return cells


def _no(why, n, loc):
    if why is not None:
        why.append((n, loc.get('j'), loc.get('yy'), loc.get('c') or loc.get('sc_')))
    return None


def plan_flight(w, L, d, S, why=None):
    """A flight whose first step is beside the standing cell L (the lower end) and which lands on the standing cell L + (S + 1) d + S up."""
    lx, h, lz = L
    dx, dz = DIRS[d]
    yf = h + S - 1                                          # the floor block of the upper level
    rows = [(lx + (j + 1) * dx, lz + (j + 1) * dz) for j in range(S + 2)]
    out = {}
    cleared = 0
    stair = f'{w.stair}|facing={d},half=bottom,shape=straight'
    for j in range(S):
        px, pz = rows[j]
        if not w.cube((px, h - 1, pz)):
            return _no(why, 1, locals())                                     # the floor under the flight
        for yy in range(h, h + j):                          # solid under every step (no floating flight)
            if not w.cl((px, yy, pz)):
                return _no(why, 2, locals())
            out[(px, yy, pz)] = w.fill
        sc_ = (px, h + j, pz)
        if j == S - 1:
            if not (w.cube(sc_) or w.cl(sc_) or w.STEP[sc_]):
                return _no(why, 3, locals())
        elif not w.cl(sc_):
            return _no(why, 4, locals())
        out[sc_] = stair
        for yy in (h + j + 1, h + j + 2):                   # head room
            c = (px, yy, pz)
            if yy == yf:
                if not (w.cube(c) or w.cl(c) or w.STEP[c]):
                    return _no(why, 5, locals())
                out[c] = 'air'                              # the opening in the upper floor
            else:
                if not w.cl(c):
                    return _no(why, 6, locals())
                if not (w.CL[c] and w.names[w.sc.grid[c]] in AI.AIR):
                    cleared += 1
                out[c] = 'air'
    top = (rows[S][0], h + S, rows[S][1])
    if not w.stand[top]:
        return _no(why, 7, locals())
    # a fence on the upper floor round the opening (rows S-3 and S-2), across its start and nowhere a stair is
    rails = []
    for j in (S - 3, S - 2):
        if j < 0:
            continue
        px, pz = rows[j]
        for sx_, sz_ in ((-dz, dx), (dz, -dx)):
            rails.append((px + sx_, h + S, pz + sz_))
    j0 = S - 3
    if j0 - 1 >= 0:
        rails.append((rows[j0 - 1][0], h + S, rows[j0 - 1][1]))
    elif j0 - 1 == -1:
        rails.append((lx, h + S, lz))
    for c in rails:
        if c in out:
            continue
        below = (c[0], h + S - 1, c[2])
        if w.cl(c) and w.names[w.sc.grid[c]] in AI.AIR and w.cube(below) and below not in out:
            out[c] = w.fence
    return out, cleared


def plan_ladder(w, x, z, hl, hu, f, build=False):
    """A ladder facing f in the column (x, z) from the stand level hl to hu, attached to the wall behind it (`build`: a pillar of fill block where the wall is missing)."""
    fx, fz = DIRS[f]
    out = {}
    pillar = 0
    for y in range(hl, hu):                                 # the ladder ends in the floor hole; the stand cell above is where you step out
        c = (x, y, z)
        if hu - 2 <= y <= hu - 1 and y > hl:                # the upper floor, one or two blocks thick
            if not (w.cube(c) or w.cl(c)):
                return None
        elif not w.cl(c):
            return None
        back = (x - fx, y, z - fz)
        if not w.cube(back):
            if not (build and w.cl(back) and w.names[w.sc.grid[back]] in AI.AIR if w.inb(back) and w.sc.grid[back] >= 0 else False):
                return None
            out[back] = w.fill
            pillar += 1
        out[c] = f'ladder|facing={f},waterlogged=false'
    return out, pillar


def candidates(w, grp):
    out = []
    seen_sig = set()
    cells = set(grp)
    for (x, y, z) in grp:
        for d, (dx, dz) in DIRS.items():
            for k in range(1, 5):
                for ddy in (0, 1, -1):
                    e = plan_door(w, (x, y, z), d, k, ddy)
                    if e:
                        out.append((1 + k + abs(ddy), 'door', e, f'door {d} at {(x, y, z)} through {k} (step {ddy})'))
                        break
            for S in range(1, 10):
                for low in ((x - (S + 1) * dx, y - S, z - (S + 1) * dz), (x, y, z)):
                    if (low, d, S) in seen_sig:
                        continue
                    hi = (low[0] + (S + 1) * dx, low[1] + S, low[2] + (S + 1) * dz)
                    if not (w.st(low) and w.st(hi)):
                        continue
                    a, b = (w.reached(low), hi in cells), (low in cells, w.reached(hi))
                    if not (all(a) or all(b)):
                        continue
                    seen_sig.add((low, d, S))
                    r = plan_flight(w, low, d, S)
                    if r:
                        e, cleared = r
                        out.append((10 + 3 * S + cleared * .5, 'flight', e, f'flight {d} of {S} from {low}'))
    # ladders: the clump cell and a reached cell in one column
    for (x, y, z) in grp:
        for y2 in range(max(1, y - 30), min(w.size[1] - 1, y + 31)):
            if abs(y2 - y) < 2 or not w.reached((x, y2, z)):
                continue
            hl, hu = (y2, y) if y2 < y else (y, y2)
            for f in DIRS:
                for build in (False, True):
                    r = plan_ladder(w, x, z, hl, hu, f, build)
                    if r:
                        e, pillar = r
                        out.append((25 + (hu - hl) + pillar * 2 + (8 if build else 0), 'ladder', e, f'ladder {f} at {(x, z)} y{hl}..{hu}' + (' on a pillar' if pillar else '')))
                        break
    out.sort(key=lambda r: r[0])
    uniq, sig = [], set()
    for r in out:
        k = tuple(sorted(r[2].items()))
        if k not in sig:
            sig.add(k)
            uniq.append(r)
    return uniq


def helpers(w, grp):
    """The small lost groups (of any size) that lie in the same columns as the clump, below it: a chamber over a chamber reaches the ground through the one under it."""
    cols = {(x, z) for x, y, z in grp}
    ymax = max(y for x, y, z in grp)
    left = {c for c in w.lost_cells if (c[0], c[2]) in cols and c[1] < ymax - 1 and c not in set(grp)}
    out = []
    while left:
        c = left.pop()
        g, q = [c], [c]
        while q:
            x, y, z = q.pop()
            for dx, dz in DIRS.values():
                for dy in (0, 1, -1):
                    n = (x + dx, y + dy, z + dz)
                    if n in left:
                        left.discard(n)
                        g.append(n)
                        q.append(n)
        out.append(g)
    out.sort(key=lambda g: -min(c[1] for c in g))
    return out


def corbels(w):
    """The 3 x 3 plates round a pier (a capital or a lamp bracket) that a flood fill counts as a floor: top-half stairs on the four sides, nothing in the corners."""
    edits = {}
    plates = set()
    small = {c for grp in w.clumps if len(grp) <= 9 for c in grp}        # a plate is a clump of nine cells or fewer
    for x, y, z in sorted(small):
        for cx in range(x - 1, x + 2):
            for cz in range(z - 1, z + 2):
                if (cx, cz, y) in plates or not (w.cube((cx, y - 1, cz)) and w.cube((cx, y, cz)) and w.cube((cx, y + 1, cz))):
                    continue
                ring = [(cx + a, cz + c) for a in (-1, 0, 1) for c in (-1, 0, 1) if (a, c) != (0, 0)]
                have = [q for q in ring if w.cube((q[0], y - 1, q[1])) and w.cl((q[0], y, q[1]))]     # the plate cells that stand free (the rest is wall)
                if len(have) < 4:
                    continue
                plates.add((cx, cz, y))
                for q in have:
                    a_, c_ = q[0] - cx, q[1] - cz
                    if abs(a_) + abs(c_) == 2:              # a corner of the plate
                        edits[(q[0], y - 1, q[1])] = 'air'
                        for yy in (y, y + 1):
                            edits[(q[0], yy, q[1])] = 'air' if w.cl((q[0], yy, q[1])) else edits.get((q[0], yy, q[1]), None) or 'air'
                    else:                                   # a side: a corbel, the tall back against the pier
                        face = 'east' if q[0] < cx else 'west' if q[0] > cx else 'south' if q[1] < cz else 'north'
                        edits[(q[0], y - 1, q[1])] = f'{w.stair}|facing={face},half=top,shape=straight'
    return edits, len(plates)


# ---------------------------------------------------------------- writing
def write(sid, edits):
    path = STRUCT / (sid + '.nbt')
    f = nb.load(path)
    pal = f['palette']
    ns = {}
    for c in pal:
        full = str(c['Name'])
        ns.setdefault(full.split(':', 1)[1], full)
    index = {}
    for i, c in enumerate(pal):
        index.setdefault(GD.state_key(c), i)
    by_pos = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}
    for pos, k in edits.items():
        name, _, props = k.partition('|')
        full = ns.get(name, 'minecraft:' + name)
        kk = (full[10:] if full.startswith('minecraft:') else full) + ('|' + props if props else '')
        if kk not in index:
            pal.append(GD.state_compound(kk))
            index[kk] = len(pal) - 1
        b = by_pos.get(pos)
        if b is None:
            b = nb.Compound(pos=nb.List[nb.Int]([nb.Int(v) for v in pos]))
            f['blocks'].append(b)
            by_pos[pos] = b
        b['state'] = nb.Int(index[kk])
        if 'nbt' in b:
            del b['nbt']
    GD.save(f, path)


def try_target(sid, w, tgt, check, log, accept=None):
    """Build the best way in to the cells `tgt`; it stays only if the flood fill then reaches more. Returns the new W or None."""
    path = STRUCT / (sid + '.nbt')
    for score, kind, edits, desc in candidates(w, tgt)[:10]:
        if check:
            log.append(f'{kind}: {desc} ({len(edits)} cells)')
            return w
        backup = path.read_bytes()
        write(sid, edits)
        w2 = W(sid)
        if w2.lost <= w.lost - max(1, len(tgt) // 2) and (accept is None or accept(w2)):
            log.append(f'{kind}: {desc} ({len(edits)} cells; lost {w.lost} -> {w2.lost})')
            return w2
        path.write_bytes(backup)
    return None


def apply(sid, check=False, quiet=False):
    path = STRUCT / (sid + '.nbt')
    log = []
    dead = set()
    w = W(sid)
    before = len(w.clumps)
    if not check:
        e, n = corbels(w)
        if e:
            backup = path.read_bytes()
            write(sid, e)
            w2 = W(sid)
            if w2.lost < w.lost or len(w2.clumps) < len(w.clumps):
                log.append(f'corbels: {n} pier plates')
                w = w2
            else:
                path.write_bytes(backup)
    for step in range(MAX_STEPS):
        done = False
        for grp in sorted(w.clumps, key=len, reverse=True):
            sig = min(grp)
            if sig in dead:
                continue
            direct = bool(candidates(w, grp))
            targets = [grp] if direct else (helpers(w, grp) or [grp])
            anchor = min(grp)

            def opens(w2, anchor=anchor):
                # a helper is worth building only when the clump above it can then be reached
                g2 = [g for g in w2.clumps if anchor in g]
                return not g2 or bool(candidates(w2, g2[0]))
            for tgt in targets:
                w2 = try_target(sid, w, tgt, check, log, None if direct else opens)
                if w2 is not None:
                    w, done = w2, True
                    break
            if done:
                break
            dead.add(sig)
        if not done or check or not w.clumps:
            break
    if not quiet:
        print(f'{sid:24s} floors unreachable {before} -> {len(w.clumps)} ({len(log)} edits)')
        for l in log:
            print('   ', l)
        for grp in w.clumps:
            print('    LEFT', len(grp), 'cells at', min(grp))
    return log, len(w.clumps)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    for sid in args:
        apply(sid, check='--check' in sys.argv)


if __name__ == '__main__':
    main()
