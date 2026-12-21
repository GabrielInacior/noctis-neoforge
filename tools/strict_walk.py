"""Strict on-foot reachability of a single-file structure template (structures phase 10).

`audit_structures.py` and `flight_dress.Walk` call a chest reachable when a standing cell is somewhere near it; the preview walker (`CastleWalk`) used to accept any
cell of the 3 x 3 x 3 block around the chest. This tool is the strict version, meant for deciding what is really reachable:

  * a standing cell has two free cells (feet and head) and a floor you can stand on (a full block, a stair, a slab, a ladder rung is a place to be, the top of a ladder too);
  * collision is read from the block: air, carpets, rugs, torches, signs, banners, buttons, levers, vines, rails, plants and cobweb are free; doors, fence gates and wooden
    trapdoors open (an iron door or iron trapdoor does not: it needs redstone); fences, walls, panes, bars, chains and every other block, and every Noctis prop that is not
    in FREE_PROPS, stop you;
  * moves: one block north, east, south or west, up one block when there is head room above the start (stairs and slabs need no jump), down up to three blocks, up and down a
    ladder, down through a trapdoor in the floor that has a ladder under it;
  * a container is reached when a reached standing cell is orthogonally beside it (same level, one below or one above) or stands on it, and its lid is free: a chest
    under a block that conducts redstone (a full block) does not open.

The flood starts from open ground all round the footprint (6 cells of flat ground, the top of the ground at the `layer` of the structure's worldgen JSON; `--ground N` overrides). Single-file structures only: a dungeon-engine
building (jigsaw tiles) has no surface entrance in a stitched grid, so it is walked in a natural world by `CastleWalk` (NOCTIS_NATURAL_PROBE) instead.

    python tools/strict_walk.py penitent_monastery [other ids] [--ground N] [--verbose] [--pad N]
    python tools/strict_walk.py --all                       every single-file structure of structure/*.nbt that has a container

Memory is bounded: one int8 grid of the template plus a bit per standing cell (a 75 x 50 x 75 template is 280 000 cells).
"""
import re
import sys
from collections import deque
from pathlib import Path

import numpy as np
import nbtlib

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / 'src/main/resources/data/noctis/structure'

AIR = {'air', 'cave_air', 'void_air', 'structure_void', 'jigsaw'}
FREE_RE = re.compile(r'(_carpet$|_rug$|^rug|_rug_|_runner$|torch$|_sign$|_wall_sign$|banner$|_button$|pressure_plate$|^lever$|vine$|^vine$|^rail$|_rail$|redstone_wire|tripwire|^short_grass$|^tall_grass$|^grass$|^fern$|^large_fern$|'
                     r'dead_bush|flower|^poppy$|^dandelion$|^cobweb$|^moss_carpet$|sapling|sugar_cane|^snow$|glow_lichen|^lichen$|sculk_vein|_head$|^light$|^barrier$|^string$|'
                     r'^ladder$|^scaffolding$|^fire$|^soul_fire$|_petals$|^hanging_roots$|^spore_blossom$|^bamboo_sapling$|^kelp|^seagrass|^tall_seagrass|^water$|^lava$|'
                     r'(^|_)candle$|candle_cake|lantern$|^flower_pot$|^potted_)')       # candles, lanterns and pots are low (under 0.6 block): a body steps over them
# vanilla blocks that look free in a name test but stop a body, or do not: (skulls and heads are small blocks with collision, so they are not free)
SOLID_EXCEPT = re.compile(r'(_head$|_skull$|^barrier$|^water$|^lava$|^fire$|^soul_fire$)')
WOOD_OPEN = re.compile(r'(_door$|_fence_gate$|_trapdoor$)')
IRON_NO = re.compile(r'(^iron_door$|^iron_trapdoor$|copper_door|copper_trapdoor)')
# the blocks one can step onto from a block below without a jump (bottom half or stair), and stand on
STEPPY = re.compile(r'(_stairs$|_slab$|_carpet$|_bed$|^candle$|_candle$|snow)')
LADDER = {'ladder', 'scaffolding'}
# Noctis props known to have no collision shape (rugs, wall hangings, floor decals). The rest of the mod's blocks are treated as obstacles.
FREE_PROPS = re.compile(r'(_rug|_banner|_wall_hanging|_tapestry|_decal|_cobweb|_web$|_blood$|_bloodpool$|_stain$|_spilled|_drip$|_runner|_candle_line|_notice|_placard|_plaque|_poster|_map$)')

DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def base(n):
    return n.split(':', 1)[-1]


def load(path):
    d = nbtlib.load(path)
    sx, sy, sz = (int(v) for v in d['size'])
    pal = []
    for p in d['palette']:
        full = str(p['Name'])
        props = {str(k): str(v) for k, v in (p['Properties'].items() if 'Properties' in p else [])}
        pal.append((full, props))
    grid = np.full((sx, sy, sz), -1, dtype=np.int32)
    for b in d['blocks']:
        x, y, z = (int(v) for v in b['pos'])
        grid[x, y, z] = int(b['state'])
    return grid, pal


def classify(pal):
    """Per palette entry: collision kind. 0 free, 1 solid, 2 opens (door, gate, wooden trapdoor), 3 ladder (free, climbable), 4 steppy (a floor you can stand on, passable as a cell when it is a carpet)."""
    kind = []
    for full, props in pal:
        ns, b = full.split(':', 1) if ':' in full else ('minecraft', full)
        if b in AIR:
            kind.append(0)
        elif b in LADDER:
            kind.append(3)
        elif IRON_NO.search(b):
            kind.append(1)
        elif WOOD_OPEN.search(b):
            kind.append(2)
        elif ns == 'noctis':
            kind.append(0 if FREE_PROPS.search(b) else 1)
        elif b.endswith('_carpet') or b == 'moss_carpet':
            kind.append(0)
        elif FREE_RE.search(b) and not SOLID_EXCEPT.search(b):
            kind.append(0)
        else:
            kind.append(1)
    return np.array(kind + [0], dtype=np.int8)      # the last entry: no block (index -1)


def standable_floor(pal):
    """Per palette entry (+ air): can a body stand on the top of this block? Full blocks, stairs, slabs, beds and so on; not carpets (the floor under them counts) and not thin things."""
    ok = []
    for full, props in pal:
        b = base(full)
        if b in AIR or b in LADDER or b.endswith('_carpet') or re.search(r'(torch|sign|banner|button|lever|vine|rail|pane|bars|chain|fence$|_wall$|^cobweb$|^water$|^lava$|flower|grass|fern|bush|plate|_door$|_trapdoor$|_fence_gate$|string)', b):
            ok.append(False)
        else:
            ok.append(True)
    return np.array(ok + [False], dtype=bool)


class Walker:
    def __init__(self, grid, pal, ground=1, pad=6):
        sx, sy, sz = grid.shape
        self.pad = pad
        self.ox, self.oz = pad, pad
        self.sx, self.sy, self.sz = sx + 2 * pad, sy + 6, sz + 2 * pad
        g = np.full((self.sx, self.sy, self.sz), len(pal), dtype=np.int32)         # len(pal) = the "nothing" entry
        g[pad:pad + sx, :sy, pad:pad + sz] = np.where(grid < 0, len(pal), grid)
        self.g = g
        self.pal = pal
        kind = classify(pal)
        self.kind = kind[g]                                                          # collision kind per cell
        self.floorok = standable_floor(pal)[g]
        # the flat ground all round the footprint (template y < ground is rock); under the template it is whatever the template has
        outside = np.ones((self.sx, self.sz), dtype=bool)
        outside[pad:pad + sx, pad:pad + sz] = False
        for y in range(ground):
            self.kind[:, y, :] = np.where(outside, 1, self.kind[:, y, :])
            self.floorok[:, y, :] = np.where(outside, True, self.floorok[:, y, :])
        self.ground = ground
        self.names = [base(n) for n, _ in pal] + ['air']
        self.props = [p for _, p in pal] + [{}]
        self.footprint = (pad, pad + sx, pad, pad + sz)

    # --- cell predicates -------------------------------------------------------------------------------------------------------------------------------------------------
    def inb(self, x, y, z):
        return 0 <= x < self.sx and 0 <= y < self.sy and 0 <= z < self.sz

    def free(self, x, y, z):
        if not self.inb(x, y, z):
            return y >= self.sy       # the sky above the template is free
        k = self.kind[x, y, z]
        if k == 1:
            return False
        if k == 2:
            return self.door_ok(x, y, z)
        return True

    def door_ok(self, x, y, z):
        return True               # a wooden door, gate or trapdoor can be opened by hand

    def ladder(self, x, y, z):
        return self.inb(x, y, z) and self.kind[x, y, z] == 3

    def floor(self, x, y, z):
        """The cell below (x, y, z) holds a surface to stand on."""
        if y - 1 < 0:
            return True
        if not self.inb(x, y - 1, z):
            return False
        if self.kind[x, y - 1, z] == 3:
            return True           # the top rung of a ladder is a place to stand in the cell above
        return bool(self.floorok[x, y - 1, z])

    def stand(self, x, y, z):
        if not self.inb(x, y, z) or y >= self.sy - 2 or y < 1:
            return False
        if self.ladder(x, y, z):
            return self.free(x, y + 1, z)
        return self.free(x, y, z) and self.free(x, y + 1, z) and self.floor(x, y, z)

    def steppy(self, x, y, z):
        """The block below the feet at (x, y, z) is a stair, slab, bed or carpet: no jump is needed to climb onto it."""
        if not self.inb(x, y - 1, z):
            return False
        return bool(STEPPY.search(self.names[self.g[x, y - 1, z]]))

    # --- the flood -------------------------------------------------------------------------------------------------------------------------------------------------------
    def flood(self, limit=2_000_000):
        sx, sy, sz = self.sx, self.sy, self.sz
        seen = np.zeros((sx, sy, sz), dtype=bool)
        self.parent = {}                                  # cell -> the cell it was first reached from (for path_to)
        q = deque()
        x0, x1, z0, z1 = self.footprint
        for x in range(sx):
            for z in range(sz):
                if x0 <= x < x1 and z0 <= z < z1:
                    continue
                if self.stand(x, self.ground, z):
                    seen[x, self.ground, z] = True
                    q.append((x, self.ground, z))
        n = 0
        while q:
            x, y, z = q.popleft()
            n += 1
            if n > limit:
                raise RuntimeError('flood exceeded the cell limit')
            if self.ladder(x, y, z):
                for dy in (1, -1):
                    ny = y + dy
                    if self.inb(x, ny, z) and not seen[x, ny, z] and (self.ladder(x, ny, z) or self.stand(x, ny, z)) and self.free(x, ny + 1, z):
                        seen[x, ny, z] = True
                        self.parent[(x, ny, z)] = (x, y, z)
                        q.append((x, ny, z))
            # a trapdoor hatch in the floor of this cell over a ladder: open it and climb down
            if y - 2 >= 0 and self.inb(x, y - 1, z) and self.names[self.g[x, y - 1, z]].endswith('trapdoor') and self.ladder(x, y - 2, z) and not seen[x, y - 2, z]:
                seen[x, y - 2, z] = True
                self.parent[(x, y - 2, z)] = (x, y, z)
                q.append((x, y - 2, z))
            # a ladder rung one step below the feet when the floor is the ladder top (descend)
            if self.inb(x, y - 1, z) and self.ladder(x, y - 1, z) and not seen[x, y - 1, z]:
                seen[x, y - 1, z] = True
                self.parent[(x, y - 1, z)] = (x, y, z)
                q.append((x, y - 1, z))
            for dx, dz in DIRS:
                nx, nz = x + dx, z + dz
                for dy in (1, 0, -1, -2, -3):
                    ny = y + dy
                    if not self.stand(nx, ny, nz):
                        continue
                    if dy == 1 and not self.steppy(nx, ny, nz) and not self.free(x, y + 2, z):
                        continue                  # a full block needs a jump: head room over the start
                    if dy <= -2 and not self.steppy(nx, ny, nz) and not (self.free(nx, y, nz) and self.free(nx, y + 1, nz)):
                        continue                  # a real drop must not clip the edge (stairs and slabs are walked down under a sloping ceiling)
                    if dy == 1 and not self.steppy(nx, ny, nz) and self.kind[nx, ny - 1, nz] != 1 and not self.ladder(nx, ny, nz):
                        pass
                    if not seen[nx, ny, nz]:
                        seen[nx, ny, nz] = True
                        self.parent[(nx, ny, nz)] = (x, y, z)
                        q.append((nx, ny, nz))
                    break
        return seen

    def path_to(self, cell):
        out = [cell]
        while out[-1] in self.parent:
            out.append(self.parent[out[-1]])
        return out[::-1]

    def chests(self):
        out = []
        x0, x1, z0, z1 = self.footprint
        for x in range(x0, x1):
            for y in range(self.ground, self.sy):
                for z in range(z0, z1):
                    i = self.g[x, y, z]
                    n = self.names[i]
                    if n.endswith('chest') or n == 'barrel':
                        out.append((x, y, z, n))
        return out

    def lid_free(self, x, y, z):
        """A chest opens when the cell above is not a block that conducts redstone (a full block) and no solid full-face block sits there."""
        if not self.inb(x, y + 1, z):
            return True
        b = self.names[self.g[x, y + 1, z]]
        if self.kind[x, y + 1, z] == 0 or self.kind[x, y + 1, z] == 3:
            return True
        return bool(re.search(r'(_slab$|_stairs$|_fence$|_wall$|bars|pane|lantern|chain|candle|_head$|_skull$|_bed$|^bell$|_rack|_lectern$|^lectern$|noctis)', b)) and not re.search(r'(^|_)(planks|bricks|stone|log|concrete|block)$', b)

    def reached(self, seen, x, y, z):
        """A reached standing cell orthogonally beside the container (feet one below, level or one above) or on top of it."""
        for dx, dz in DIRS:
            for dy in (-1, 0, 1):
                nx, ny, nz = x + dx, y + dy, z + dz
                if self.inb(nx, ny, nz) and seen[nx, ny, nz]:
                    return True
        return bool(self.inb(x, y + 1, z) and seen[x, y + 1, z])


def ground_layer(sid):
    """The `layer` of the structure's worldgen JSON: how many template layers lie under the ground (the feet of someone on the ground outside stand at that y)."""
    import json
    f = ROOT / 'src/main/resources/data/noctis/worldgen/structure' / (sid + '.json')
    try:
        return int(json.loads(f.read_text(encoding='utf-8')).get('ground', {}).get('layer', 1)) or 1
    except (OSError, ValueError):
        return 1


def run(sid, ground, pad, verbose):
    p = S / (sid + '.nbt')
    if not p.is_file():
        print(sid, 'no single template')
        return None
    grid, pal = load(p)
    if ground is None:
        ground = ground_layer(sid)
    w = Walker(grid, pal, ground=ground, pad=pad)
    seen = w.flood()
    ch = w.chests()
    lost, shut = [], []
    for x, y, z, n in ch:
        r = w.reached(seen, x, y, z)
        o = w.lid_free(x, y, z) or n == 'barrel'
        if not r:
            lost.append((x - w.pad, y, z - w.pad, n))
        elif not o:
            shut.append((x - w.pad, y, z - w.pad, n))
    inside = int(seen[w.footprint[0]:w.footprint[1], :, w.footprint[2]:w.footprint[3]].sum())
    print('%-24s containers %3d  reached %3d  lost %2d  lid_blocked %2d  standing_inside %6d' % (sid, len(ch), len(ch) - len(lost) - len(shut), len(lost), len(shut), inside))
    if verbose or lost or shut:
        for t in lost:
            print('   unreached', t)
        for t in shut:
            print('   lid blocked', t)
    return len(ch), len(lost), len(shut)


def main(argv):
    ids = [a for a in argv if not a.startswith('--') and not a.isdigit()]
    ground = int(argv[argv.index('--ground') + 1]) if '--ground' in argv else None
    pad = int(argv[argv.index('--pad') + 1]) if '--pad' in argv else 6
    verbose = '--verbose' in argv
    if '--all' in argv:
        dun = {p.name for p in (S / 'dungeons').iterdir() if p.is_dir()} if (S / 'dungeons').is_dir() else set()
        ids = sorted(p.stem for p in S.glob('*.nbt') if p.stem not in dun and not p.stem.startswith('zz_') and not (S / 'towns' / p.stem).is_dir())   # whole buildings only: not a start piece of a jigsaw
    tot = [0, 0, 0]
    for sid in ids:
        r = run(sid, ground, pad, verbose)
        if r:
            tot = [a + b for a, b in zip(tot, r)]
    if len(ids) > 1:
        print('TOTAL containers %d lost %d lid_blocked %d' % tuple(tot))


if __name__ == '__main__':
    main(sys.argv[1:])
