"""Structural lint for every structure template: finds the defects a generator leaves behind.

    python tools/structure_lint.py                 # all templates -> run/lint/lint.json + docs/STRUCTURE_LINT.md
    python tools/structure_lint.py vesper_town     # only templates whose path contains the word (a summary + first examples)
    python tools/structure_lint.py --examples 8    # more example positions per kind

Checks (positions are template-local; neighbours outside the piece are unknown and never count as a defect):
  door_orphan       a door half without its other half, or a door that does not stand on anything
  door_open_side    a door whose left or right neighbour (in the wall plane) is open: a door floating in a gap, not in a wall
  door_blocked      a door with a solid block in front of it or behind it (nobody can walk through)
  stair_dead_end    a stair whose top does not meet a landing, the next stair or a ceiling-less floor (leads to nothing)
  stair_floating    a stair whose low end hangs over nothing
  stair_headroom    a stair with a block in the two cells above it
  floor_hole        an air cell in a walkable floor: its four neighbours stand on solid ground, it has nothing under it
  ceiling_hole      an air cell in a ceiling: at least three neighbours are solid at that height and the room is under it
  wall_gap          a 1x1 air gap in a wall plane with solid on both sides, above and below (a missing block or a bare slit)
  furniture_wall    a seat or cabinet whose front looks into a solid block
  furniture_float   table, chair, bed, cabinet ... with nothing under it
  bed_orphan        one half of a bed
  floater           a solid block with no solid neighbour at all
"""
import json
import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sgrid  # noqa: E402

ROOT = HERE.parent
S = ROOT / 'src/main/resources/data/noctis/structure'
OUT = ROOT / 'run/lint'

DIRS = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}
OPP = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}
SEAT = re.compile(r'(chair|armchair|settle|throne|pew|kneeler|stool|bench|sofa|couch|lounge)')
FACING_FURN = re.compile(r'(cabinet|wardrobe|bookcase|bookshelf|piano|harpsichord|confessional|fireplace|hearth|desk|lectern|dresser|gramophone|organ)')
FLOORED = re.compile(r'(table|chair|armchair|settle|throne|pew|kneeler|stool|bench|sofa|couch|bed$|_bed|cabinet|wardrobe|bookcase|bookshelf|piano|harpsichord|confessional|desk|lectern|dresser|crate|barrel|coffin|altar|plinth|statue|fountain)')
FURNITURE_ANY = re.compile(r'(banner|altar|statue|rack|bookcase|carpet|rug|sign|stall|table|desk|bench|armchair|hutch|lectern|curtain|plinth|corbel|cross|coffin|stand$|chair|throne|bed$|bedroll|pew|totem|shelf|barrel|cage|bell|fountain|well$|runner|valance|settle|tapestry|mirror|cabinet|wardrobe|piano|clock|vase|urn|sarcophag|gargoyle|harpsichord|gramophone|globe|orrery|skull|bones|crate|sack|trunk|screen|crucible|bellows|hearth|fireplace|pyre|cannon|ladder|trellis|planter|basin|crucifix|font)')
NOTSOLID = re.compile(r'(^|:)(air|cave_air|void_air|water|lava|short_grass|tall_grass|fern|large_fern|dead_bush|torch|wall_torch|soul_torch|redstone_torch|lantern|soul_lantern|chain|ladder|vine|cobweb|rail|powered_rail|detector_rail|activator_rail|fire|soul_fire|snow|light|structure_void|barrier|jigsaw)$|'
                      r'(carpet|_door|trapdoor|button|pressure_plate|_sign|banner|candle|sapling|flower|_bush|roots|_head|skull|_rod|_bars?|_pane|iron_bars|_fence|_fence_gate|_wall|_stairs|_slab|pot$|_pot|lamp|brazier|chandelier|candelabra|sconce|crystal|cluster|bud|vines|tripwire|string|mushroom$|_fungus|_sprouts|_plant|_stem|cornflower|poppy|dandelion|allium|rose|lily|tulip|azalea|dripleaf|_coral|_fan|kelp|seagrass|sea_pickle|frogspawn|lightning_rod|scaffolding|tent_pole|_pole|ridge|weathervane|finial|pinnacle|crest)')


def short(name):
    return name.split(':', 1)[1] if ':' in name else name


class Grid:
    def __init__(self, size, pal, blocks):
        self.size = size
        self.pal = pal
        self.b = blocks
        self.names = [short(n) for n, _ in pal]
        self._solid = {}

    def at(self, p):
        """None when outside the piece, '' for air (nothing listed), else the palette index."""
        x, y, z = p
        if not (0 <= x < self.size[0] and 0 <= y < self.size[1] and 0 <= z < self.size[2]):
            return None
        return self.b.get(p, -1)

    def name(self, p):
        s = self.at(p)
        if s is None:
            return None
        if s == -1:
            return 'air'
        return self.names[s]

    def props(self, p):
        s = self.at(p)
        return {} if s in (None, -1) else self.pal[s][1]

    def air(self, p):
        n = self.name(p)
        return n in ('air', 'cave_air', 'void_air')

    def full(self, p):
        """A block that fills the whole cube (walls, floors)."""
        s = self.at(p)
        if s in (None, -1):
            return False
        if s not in self._solid:
            n = self.names[s]
            self._solid[s] = not NOTSOLID.search(n) and not n.endswith(('_glass_pane',)) and 'moss_carpet' not in n
        return self._solid[s]

    def occupied(self, p):
        s = self.at(p)
        return s not in (None, -1) and self.names[s] not in ('air', 'cave_air', 'void_air', 'structure_void', 'jigsaw')

    def structural(self, p):
        """A full block that is architecture, not a table or a cabinet."""
        s = self.at(p)
        return self.full(p) and not FURNITURE_ANY.search(self.names[s])

    def sky(self, p):
        """No solid block anywhere above in this column."""
        x, y, z = p
        return not any(self.full((x, yy, z)) for yy in range(y + 1, self.size[1]))

    def stairs(self, p):
        n = self.name(p)
        return n is not None and n.endswith('_stairs')


def add(res, kind, p, note=''):
    res[kind].append((tuple(p), note))


def lint(path):
    size, pal, blocks = sgrid.load(path)
    g = Grid(size, pal, blocks)
    res = defaultdict(list)
    for p, s in blocks.items():
        n = g.names[s]
        pr = pal[s][1]
        x, y, z = p
        if n.endswith('_door') and pr.get('half') == 'lower':
            up = (x, y + 1, z)
            if g.at(up) is not None and not (g.name(up) == n and g.props(up).get('half') == 'upper'):
                add(res, 'door_orphan', p, 'no upper half')
            below = (x, y - 1, z)
            if g.at(below) is not None and not g.occupied(below):
                add(res, 'door_orphan', p, 'nothing under the door')
            f = pr.get('facing', 'north')
            dx, dz = DIRS[f]
            # the wall runs along the axis perpendicular to the facing
            sx, sz = (1, 0) if dx == 0 else (0, 1)
            sides = [(x + sx, y, z + sz), (x - sx, y, z - sz)]
            for q in sides:
                if g.at(q) is not None and not g.occupied(q):
                    add(res, 'door_open_side', p, f'open at {q}')
                    break
            front, back = (x + dx, y, z + dz), (x - dx, y, z - dz)
            for q in (front, back):
                if g.at(q) is not None and g.full(q):
                    add(res, 'door_blocked', p, f'solid at {q}')
                    break
        elif n.endswith('_door') and pr.get('half') == 'upper':
            low = (x, y - 1, z)
            if g.at(low) is not None and not (g.name(low) == n and g.props(low).get('half') == 'lower'):
                add(res, 'door_orphan', p, 'no lower half')
        if n.endswith('_stairs') and pr.get('half', 'bottom') == 'bottom' and not g.sky(p):
            f = pr.get('facing', 'north')
            dx, dz = DIRS[f]
            ahead = (x + dx, y, z + dz)
            behind = (x - dx, y, z - dz)
            up_n = (x + dx, y + 1, z + dz)
            dn_n = (x - dx, y - 1, z - dz)
            chain_up = g.stairs(up_n) and g.props(up_n).get('facing') == f
            chain_dn = g.stairs(dn_n) and g.props(dn_n).get('facing') == f
            if chain_up or chain_dn:                      # a lone stair is furniture or trim, not a flight
                if not chain_up and g.at(ahead) is not None and g.at(up_n) is not None:
                    if not (g.occupied(ahead) or g.stairs(ahead)):
                        add(res, 'stair_dead_end', p, f'{f}: nothing ahead at {ahead}')
                if not chain_dn and g.at(behind) is not None and g.at(dn_n) is not None:
                    if not (g.occupied(dn_n) or g.occupied(behind)):
                        add(res, 'stair_floating', p, f'{f}: nothing under the low end at {behind}')
                if g.full((x, y + 1, z)) and not chain_up:
                    add(res, 'stair_headroom', p, 'solid directly above the top step')
                elif g.full((x, y + 2, z)) and g.full((x, y + 1, z)):
                    add(res, 'stair_headroom', p, 'solid directly above')
        base = re.sub(r'^(vesper|strigoi|lilin|draugr|frost|moonhowl|bloodmaw|thornhide|dawn|gunwarden|arcanum|nightblade|bjorn|thorn|penitent|ashen|pale|cinder|noctis)_', '', n)
        if SEAT.search(n) or FACING_FURN.search(n):
            f = pr.get('facing')
            if f in DIRS:
                dx, dz = DIRS[f]
                q = (x + dx, y, z + dz)
                if g.at(q) is not None and g.structural(q):
                    add(res, 'furniture_wall', p, f'{n} facing {f} into {g.name(q)}')
        if FLOORED.search(n) and not re.search(r'(banner|wall_|hanging|rug|carpet)', n):
            below = (x, y - 1, z)
            if g.at(below) is not None and not g.occupied(below) and pr.get('part') != 'head':
                add(res, 'furniture_float', p, n)
        if n.endswith('bed') and 'part' in pr:
            f = pr.get('facing', 'north')
            dx, dz = DIRS[f]
            other = (x + dx, y, z + dz) if pr['part'] == 'foot' else (x - dx, y, z - dz)
            if g.at(other) is not None and not (g.name(other) == n and g.props(other).get('part') != pr['part']):
                add(res, 'bed_orphan', p, n)
        if g.full(p) and not n.endswith(('_leaves',)):
            if not any(g.occupied((x + a, y + b, z + c)) for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))):
                if all(g.at((x + a, y + b, z + c)) is not None for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))):
                    add(res, 'floater', p, n)
    # holes: an air cell whose whole ring is built (at least 7 of the 8 neighbours), so it is a missing block, not a doorway or a nook
    sx_, sy_, sz_ = size
    ring = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
    for x in range(1, sx_ - 1):
        for z in range(1, sz_ - 1):
            for y in range(1, sy_ - 2):
                p = (x, y, z)
                if g.at(p) != -1:
                    continue
                if not g.occupied((x, y - 1, z)) and g.air((x, y + 1, z)) and g.air((x, y + 2, z)):
                    floors = sum(1 for a, b in ring if g.occupied((x + a, y - 1, z + b)) and g.air((x + a, y, z + b)) and g.air((x + a, y + 1, z + b)))
                    if floors >= 7:
                        add(res, 'floor_hole', p, f'{floors}/8 floor tiles around')
                if g.air((x, y - 1, z)) and g.air((x, y - 2, z)):
                    solid = sum(1 for a, b in ring if g.structural((x + a, y, z + b)))
                    if solid >= 7:
                        add(res, 'ceiling_hole', p, f'{solid}/8 ceiling blocks around')
                for ax in (0, 1):   # the wall runs along x (normal z) or along z (normal x)
                    nx, nz = (0, 1) if ax == 0 else (1, 0)
                    ux, uz = (1, 0) if ax == 0 else (0, 1)
                    plane = [(ux, 0), (-ux if ux else 0, 0)] if False else None
                    cells = [(x + du * ux, y + dy, z + du * uz) for du in (-1, 0, 1) for dy in (-1, 0, 1) if (du, dy) != (0, 0)]
                    if sum(1 for q in cells if g.structural(q)) >= 8 and g.air((x + nx, y, z + nz)) and g.air((x - nx, y, z - nz)):
                        add(res, 'wall_gap', p, 'a block is missing in a wall')
    return res


def work(path):
    try:
        r = lint(path)
        return path, {k: v for k, v in r.items()}
    except Exception as e:  # a malformed file must not stop the run
        return path, {'error': [((0, 0, 0), repr(e))]}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    ex = 3
    if '--examples' in sys.argv:
        ex = int(sys.argv[sys.argv.index('--examples') + 1])
        args = [a for a in args if a != str(ex)]
    files = sorted(S.rglob('*.nbt'))
    if args:
        files = [f for f in files if any(a in f.as_posix() for a in args)]
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(6) as pool:
        rows = pool.map(work, files, chunksize=4)
    per = {}
    tot = Counter()
    for path, r in rows:
        rel = path.relative_to(S).as_posix()[:-4]
        per[rel] = {k: dict(count=len(v), examples=[[list(p), note] for p, note in v[:ex]]) for k, v in r.items()}
        for k, v in r.items():
            tot[k] += len(v)
    (OUT / 'lint.json').write_text(json.dumps(per, indent=1), encoding='utf-8')
    kinds = ['door_orphan', 'door_open_side', 'door_blocked', 'stair_dead_end', 'stair_floating', 'stair_headroom', 'floor_hole', 'ceiling_hole',
             'wall_gap', 'furniture_wall', 'furniture_float', 'bed_orphan', 'floater', 'error']
    print(f'{len(files)} templates')
    for k in kinds:
        n_s = sum(1 for r in per.values() if k in r)
        print(f'  {k:16s} {tot[k]:7d} in {n_s:4d} templates')
    worst = sorted(per.items(), key=lambda kv: -sum(v['count'] for v in kv[1].values()))[:25]
    print('worst:')
    for name, r in worst:
        print(f'  {name:48s} ' + ' '.join(f'{k}={v["count"]}' for k, v in sorted(r.items(), key=lambda kv: -kv[1]['count'])[:5]))


if __name__ == '__main__':
    main()
