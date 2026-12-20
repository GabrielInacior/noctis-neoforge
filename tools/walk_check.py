"""Walk test: can a player on foot get from the entrance of a giant structure to every room, tower floor and chest?

    python tools/walk_check.py crimson_castle [gallows_fort ...] [--json out.json] [--verbose]

It stitches the jigsaw pieces of the structure (audit_structures.Scene), opens the secret walls named in SECRET (a pick breaks them), and floods the
standing cells from the ENTRANCE with the walking rule of the audit (steps of one block, stairs and slabs climb, full blocks need head room, doors and
trapdoors open, ladders climb, iron bars and fences stop). Every room the dress pass recorded (tools/rooms_log/<id>.json, tower floors included) must
have a reached standing cell and the reached share is printed; every chest, barrel and lectern must have a reached standing cell beside it. Named
targets (NAMED) are the rooms the owner cares about: the entrance is the only seed, so a room that only the flood fill from "the open ground" found
would fail here. Exit status 1 when a named target or a chest is shut off.

Limits (said honestly): it is a model of walking, not a player. It does not test doors that need a key or a lever, does not climb with a jump over two
blocks, and counts a trapdoor or door as open. The cracked walls are opened by assumption. A spectator camera flying through the structure proves
nothing about reach; this does.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_structures as AS  # noqa: E402

ROOT = HERE.parent
LOG = ROOT / 'tools/rooms_log'

# where a visitor first sets foot inside (standing cell of the way in; the flood starts here and nowhere else)
ENTRANCE = {
    'crimson_castle': [(64, 31, 110), (64, 31, 111)],
    'plague_asylum': [(60, 23, 66), (60, 23, 67)],           # inside the clock tower's south door (the entrance of the generator, x 60, z 68)
    'gallows_fort': [(56, 23, 92), (55, 23, 92)],             # inside the gate passage of the curtain wall (x 53..59, z 89..96)
    'blood_citadel': [(62, 9, 116), (62, 9, 114)],            # on the causeway over the lava moat, at the foot of the south stairs (z 112..120)
    'black_cathedral': [(52, 25, 108), (52, 25, 106)],        # on the nave floor (the outer door was not located: this proves the rooms connect to the nave, not the way in)
    'werewolf_den': [(62, 50, 86), (62, 50, 88)],             # in the sunken mouth of the burrow (the cut in the ground pad, floor y 49; a three block drop from the pad: the walk model cannot jump, so it starts inside)
}
# walls a pick breaks (block cells that become air)
SECRET = {
    'crimson_castle': [(75, 49, 62), (75, 50, 62)],
}
# rooms that must be reached: kind prefixes or kinds
NAMED = {
    'crimson_castle': ['treasury', 'study', 'tower'],
    'gallows_fort': ['tower', 'barracks', 'chapel', 'laboratory', 'prison_block', 'torture_chamber'],
    'blood_citadel': ['barracks', 'prison_block', 'crypt_hall', 'treasury', 'torture_chamber', 'library', 'chapel', 'armory', 'antechamber'],
    'werewolf_den': ['cave_', 'hoard_vault'],
    'black_cathedral': ['sacristy', 'scriptorium', 'baptistery', 'ossuary_room', 'crypt_hall', 'ossuary_hall', 'treasury', 'library', 'belfry', 'side_chapel'],
    'plague_asylum': ['treasury', 'surgery', 'chapel', 'ward', 'library', 'flooded', 'antechamber'],
}
# structures on open ground or lava (no soil, no rock round them): the audit's "unwritten cell under something solid is rock" model would wall their porches in
ROCK_OPEN = {'blood_citadel'}
CONT = re.compile(r'(^|_)chest$|^barrel$|^lectern$')


def check(sid, verbose=False):
    sc = AS.Scene(sid)
    air = sc.names.index('air') if 'air' in sc.names else None
    if air is None:
        sc.names.append('air')
        sc.props.append({})
        air = len(sc.names) - 1
        sc.airish = np.array([n in AS.AI.AIR for n in sc.names] + [True])
        sc.g = np.where(sc.grid < 0, len(sc.names), sc.grid)
    # the jigsaw grid can start left of the start piece (blood_citadel): every coordinate below is in template space and is shifted into grid space
    ox, oy, oz = -sc.origin[0], -sc.origin[1], -sc.origin[2]
    entrance = [(x + ox, y + oy, z + oz) for x, y, z in ENTRANCE.get(sid, [])] or None
    if sid in ROCK_OPEN:
        sc.grid[sc.rock] = air
    for x, y, z in SECRET.get(sid, []):
        x, y, z = x + ox, y + oy, z + oz
        if sc.name_at(x, y, z) not in ('air',):
            sc.grid[x, y, z] = air
    sc.g = np.where(sc.grid < 0, len(sc.names), sc.grid)
    stand, roofed, seen = AS.reach_map(sc, seeds=entrance)
    log = json.loads((LOG / (sid + '.json')).read_text())['rooms']
    seeds_ok = sum(1 for c in (entrance or []) if stand[c])
    rows, bad = [], []
    for r in log:
        r = dict(r, x1=r['x1'] + ox, x2=r['x2'] + ox, z1=r['z1'] + oz, z2=r['z2'] + oz, y1=r['y1'] + oy, y2=r['y2'] + oy)
        y = r['y1'] + 1
        sub_s = stand[r['x1']:r['x2'] + 1, y, r['z1']:r['z2'] + 1]
        sub_r = seen[r['x1']:r['x2'] + 1, y, r['z1']:r['z2'] + 1]
        n, k = int(sub_s.sum()), int(sub_r.sum())
        named = any(r['kind'] == nm or r['kind'].startswith(nm) for nm in NAMED.get(sid, []))
        rows.append((r['kind'], r['x1'], r['z1'], r['y1'], n, k, named))
        if named and k == 0 and n > 0:
            bad.append(f"room {r['kind']} ({r['x1']},{r['z1']}) y{r['y1']}: {n} standing cells, none reached")
        if named and n == 0:
            bad.append(f"room {r['kind']} ({r['x1']},{r['z1']}) y{r['y1']}: no standing cell at all (floor missing?)")
    # swimming: water cells touching a reached standing cell (the pool edge) and the water connected to them are reachable by a swimmer
    wid = np.array([nm == 'water' for nm in sc.names] + [False])
    water = wid[sc.g]
    from collections import deque
    sx, sy, sz = sc.size
    swim = np.zeros_like(water)
    dq = deque()
    for x, y, z in np.argwhere(seen):
        # a player at feet level y steps into water beside him at y or one block lower (a hole in the floor), or drops into the cell below
        for a, b, c in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y - 1, z),
                        (x + 1, y - 1, z), (x - 1, y - 1, z), (x, y - 1, z + 1), (x, y - 1, z - 1)):
            if 0 <= a < sx and 0 <= b < sy and 0 <= c < sz and water[a, b, c] and not swim[a, b, c]:
                swim[a, b, c] = True
                dq.append((a, b, c))
    while dq:
        x, y, z = dq.popleft()
        for a, b, c in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
            if 0 <= a < sx and 0 <= b < sy and 0 <= c < sz and water[a, b, c] and not swim[a, b, c]:
                swim[a, b, c] = True
                dq.append((a, b, c))
    # containers
    names = np.array(sc.names + ['air'])
    ids = np.array([bool(CONT.search(nm)) for nm in names])
    cont = np.argwhere(ids[sc.g])
    lost = []
    for x, y, z in cont:
        ok = False
        for dx, dz in AS.HORIZ:
            for dy in (0, -1):
                a, b, c = x + dx, y + dy, z + dz
                if 0 <= a < sc.size[0] and 0 <= b < sc.size[1] and 0 <= c < sc.size[2] and (seen[a, b, c] or swim[a, b, c]):
                    ok = True
        if not ok and y + 1 < sc.size[1] and swim[x, y + 1, z]:          # a diver opens the lid from the water above it
            ok = True
        if not ok:
            lost.append((sc.name_at(int(x), int(y), int(z)), int(x), int(y), int(z)))
    summary = dict(id=sid, seeds_standing=seeds_ok, rooms=len(rows), rooms_reached=sum(1 for r in rows if r[5] > 0), rooms_with_floor=sum(1 for r in rows if r[4] > 0),
                   named=sum(1 for r in rows if r[6]), named_reached=sum(1 for r in rows if r[6] and r[5] > 0), containers=len(cont), containers_lost=len(lost),
                   stand_total=int(stand.sum()), stand_reached=int(seen.sum()))
    for nm, x, y, z in lost:
        bad.append(f'{nm} at ({x},{y},{z}) has no reached cell beside it')
    if seeds_ok == 0:
        bad.append('entrance seed is not a standing cell: fix ENTRANCE')
    return summary, rows, bad, lost


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = None
    if '--json' in sys.argv:
        out = sys.argv[sys.argv.index('--json') + 1]
        args = [a for a in args if a != out]
    verbose = '--verbose' in sys.argv
    allres, fail = {}, 0
    for sid in args:
        summary, rows, bad, lost = check(sid, verbose)
        allres[sid] = dict(summary=summary, bad=bad, rooms=rows)
        print(sid, json.dumps(summary))
        if verbose:
            for r in rows:
                print('  %-22s (%3d,%3d) y%-3d standing %4d reached %4d %s' % (r[0], r[1], r[2], r[3], r[4], r[5], '*' if r[6] else ''))
        for b in bad[:40]:
            print('  FAIL', b)
        if len(bad) > 40:
            print('  ... and', len(bad) - 40, 'more')
        fail += len(bad)
    if out:
        Path(out).write_text(json.dumps(allres, indent=1))
    print('walk_check:', 'OK' if not fail else f'{fail} problems')
    sys.exit(1 if fail else 0)


if __name__ == '__main__':
    main()
