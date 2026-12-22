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
# blocks whose top is no place to stand: a candle is under 0.4 of a block, a lantern hangs, a candelabrum, a brazier, a statue or a chair is a prop one walks round (the Java walker reads the collision shape: at least 0.4 high and wide enough for a foot)
NO_FLOOR = re.compile(r'(^|_)(candle|candles|lantern|candelabra|candelabrum|brazier|sconce|statue|chair|stool|settle|armchair|mirror|globe|chandelier|censer|thurible|skull_candles|flower_pot)($|_)|^potted_')
PRESS = re.compile(r'(_button$|^lever$|pressure_plate$)')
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
        elif b.endswith('lantern') and props.get('hanging') == 'true':
            kind.append(1)          # a hanging lantern's body starts a sixteenth above the bottom of its cell: it hits a head and stops a 1-wide passage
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
        if NO_FLOOR.search(b):
            ok.append(False)
        elif b in AIR or b in LADDER or b.endswith('_carpet') or re.search(r'(torch|sign|banner|button|lever|vine|rail|pane|bars|chain|fence$|_wall$|^cobweb$|^water$|^lava$|flower|^(short_|tall_)?grass$|fern|bush|plate|_door$|_trapdoor$|_fence_gate$|string)', b):
            ok.append(False)
        else:
            ok.append(True)
    return np.array(ok + [False], dtype=bool)


class Walker:
    def __init__(self, grid, pal, ground=1, pad=6, fill=False):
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
        self.press = np.array([bool(PRESS.search(base(n))) for n, _ in pal] + [False])[g]       # buttons, levers and plates: what opens an iron door
        iron = np.array([bool(IRON_NO.search(base(n))) and base(n).endswith('door') for n, _ in pal] + [False])[g]
        if iron.any() and self.press.any():
            # an iron door opens for whoever can push the button beside it: a button, lever or plate within two cells of either half of the door (the treasury doors of the castle)
            near = np.zeros_like(self.press)
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    for dz in range(-2, 3):
                        near |= np.roll(self.press, (dx, dy, dz), axis=(0, 1, 2))
            self.kind = np.where(iron & near, 2, self.kind).astype(np.int8)
        self.cracked = np.array([base(n).startswith('cracked_') and base(n).endswith('bricks') for n, _ in pal] + [False])[g]
        self.water = np.array([base(n) == 'water' for n, _ in pal] + [False])[g]
        self.floorok = standable_floor(pal)[g]
        # phase 12: water one block deep is waded (the ankle-deep flood of a crypt): a water cell with a solid floor under it and no water in the cell over it is free to the feet. Deeper
        # water (a body under water) stays a swim, which only the second pass of --secrets does
        above_free = np.roll(~self.water, -1, axis=1)
        above_free[:, -1, :] = True
        below_solid = np.roll(self.floorok, 1, axis=1)
        below_solid[:, 0, :] = False
        self.kind = np.where(self.water & above_free & below_solid, 0, self.kind).astype(np.int8)
        # the flat ground all round the footprint (template y < ground is rock); under the template it is whatever the template has
        outside = np.ones((self.sx, self.sz), dtype=bool)
        outside[pad:pad + sx, pad:pad + sz] = False
        for y in range(ground):
            self.kind[:, y, :] = np.where(outside, 1, self.kind[:, y, :])
            self.floorok[:, y, :] = np.where(outside, True, self.floorok[:, y, :])
        if fill:
            # a dungeon-engine building keeps no ground in the corners of its box (the `Grounded` feature lays the real terrain there), so every empty cell under the
            # ground layer is rock, as it is in the world
            hole = (g[:, :ground, :] == len(pal))
            self.kind[:, :ground, :] = np.where(hole, 1, self.kind[:, :ground, :])
            self.floorok[:, :ground, :] = np.where(hole, True, self.floorok[:, :ground, :])
        self.ground = ground
        self.sky_seed = False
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
    def flood(self, limit=2_000_000, secret=False):
        """Cells a person can stand on, from the ground round the footprint. `secret=True` is the second pass of the designed hidden caches: the cracked brick seals of a false wall
        are broken with a pick, water is swum and a well of up to five blocks is dropped into (the diver's pit of the castle cistern). Nothing else changes."""
        saved, saved_floor = self.kind, self.floorok
        if secret == 'dive':                                   # phase 12: only the water (a flooded passage is swum), the false walls stay shut
            self.floorok = self.floorok | self.water
        elif secret:
            # a false wall carries one cracked block at feet height (the head cell stays wall): a person breaks it and crawls through the one-block hole (the swimming pose
            # fits a one-high gap), so the cell above counts as passable too
            crawl = self.cracked | np.roll(self.cracked, 1, axis=1)
            self.kind = np.where(crawl, 0, self.kind).astype(np.int8)
            self.floorok = self.floorok | self.water              # a swimmer floats: water holds a body up (the diver's pit of the castle cistern lies under the water)
        try:
            return self._flood(limit, 5 if secret == 'dive' or secret is True else 3)
        finally:
            self.kind, self.floorok = saved, saved_floor

    def _flood(self, limit, maxdrop, seeds=None):
        sx, sy, sz = self.sx, self.sy, self.sz
        seen = np.zeros((sx, sy, sz), dtype=bool)
        self.parent = {}                                  # cell -> the cell it was first reached from (for path_to)
        q = deque()
        x0, x1, z0, z1 = self.footprint
        if seeds is not None:                             # phase 12: a flood from given standing cells (the component a lost container lives in, tools/strict_gap.py)
            for c in seeds:
                seen[c] = True
                q.append(c)
        else:
            for x in range(sx):
                for z in range(sz):
                    if x0 <= x < x1 and z0 <= z < z1:
                        if not self.sky_seed:
                            continue
                        # phase 12, the End: the islands float over void and the pad round the box is not a way in, so a person arrives on the island at ground level: every standing
                        # cell there that has open sky over it (not a room: a room has a roof)
                        if not self.stand(x, self.ground, z) or self.kind[x, self.ground + 2:, z].max() == 1:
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
                for dy in (1, 0) + tuple(range(-1, -maxdrop - 1, -1)):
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
            for y in range(1, self.sy):                       # phase 12: a cellar below the ground layer holds containers too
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


def dt_ground(sid):
    """Phase 12: the ground layer a dungeon-engine generator gives its template (`DT(id, sx, sy, sz, G, ...)`; a name is looked up as `G = n` in the same function): the
    surface of an underground or Nether or End building, which has no `ground.layer` in its JSON. Feet stand one above it. None when the id is not a generator."""
    src = (ROOT / 'tools/dungeons.py').read_text(encoding='utf-8')
    m = re.search(r"def %s\(\):.*?DT\('%s',[^\n]*?,\s*([A-Za-z_0-9]+),\s*\d+,\s*th\)" % (sid, sid), src, re.S)
    if not m:
        return None
    v = m.group(1)
    if v.isdigit():
        return int(v) + 1
    body = src[src.index('def %s():' % sid):]
    g = re.search(r'\n    %s = (\d+)' % v, body)
    return int(g.group(1)) + 1 if g else None


def dim_of(sid):
    """The dimension a dungeon-engine generator registers its building in (`reg(fn, 'end', ...)`), None for a single template."""
    m = re.search(r"\nreg\(%s, '(\w+)'" % sid, (ROOT / 'tools/dungeons.py').read_text(encoding='utf-8'))
    return m.group(1) if m else None


def ground_layer(sid):
    """The `layer` of the structure's worldgen JSON: how many template layers lie under the ground (the feet of someone on the ground outside stand at that y). A building
    without one (underground, Nether, End: the JSON is a plain jigsaw) takes the ground its generator gave the template (`dt_ground`)."""
    import json
    f = ROOT / 'src/main/resources/data/noctis/worldgen/structure' / (sid + '.json')
    try:
        d = json.loads(f.read_text(encoding='utf-8'))
        if 'layer' in d.get('ground', {}):
            return int(d['ground']['layer']) or 1
    except (OSError, ValueError):
        pass
    return dt_ground(sid) or 1


def load_stitched(sid, swap=None):
    """The whole of a dungeon-engine building (start piece plus tiles, jigsaw blocks in their final state) as one grid, in the template frame of tools/stitch_template.py.
    `swap` maps a tile file name (`t1_0_1.nbt`) to a variant file that replaces it (the pool picks one of them at random in the world)."""
    import audit_structures as AS
    sc = AS.Scene(sid)
    lo = sc.origin
    pal, index, cells = [], {}, []
    for o, path, size in sc.pieces:
        path = Path(path)
        if swap and path.name in swap:
            path = swap[path.name]
        d = nbtlib.load(path)
        pl = []
        for p in d['palette']:
            pl.append((str(p['Name']), {str(k): str(v) for k, v in (p['Properties'].items() if 'Properties' in p else [])}))
        for b in d['blocks']:
            name, props = pl[int(b['state'])]
            nbt = b.get('nbt')
            if name == 'minecraft:jigsaw' and nbt is not None:
                base_, _, pr = str(nbt['final_state']).partition('[')
                name, props = base_, dict(kv.split('=') for kv in pr.rstrip(']').split(',') if '=' in kv)
            if base(name) == 'structure_void':
                continue                      # phase 12: an explicit air cell is a block of the template (it carves the ground it lies in); only the void leaves the world's own terrain
            key = (name, tuple(sorted(props.items())))
            if key not in index:
                index[key] = len(pal)
                pal.append((name, props))
            cells.append((tuple(int(b['pos'][i]) + o[i] - lo[i] for i in range(3)), index[key]))
    grid = np.full(tuple(sc.size), -1, dtype=np.int32)
    for (x, y, z), s in cells:
        if 0 <= x < grid.shape[0] and 0 <= y < grid.shape[1] and 0 <= z < grid.shape[2]:
            grid[x, y, z] = s
    return grid, pal


def is_building(sid):
    return (S / 'dungeons' / sid).is_dir()


def reach_report(w, seen, seen2):
    ch = w.chests()
    foot, pick, lost, shut = [], [], [], []
    for x, y, z, n in ch:
        c = (x - w.pad, y, z - w.pad, n)
        if w.reached(seen, x, y, z):
            (foot if (w.lid_free(x, y, z) or n == 'barrel') else shut).append(c)
        elif seen2 is not None and w.reached(seen2, x, y, z):
            pick.append(c)
        else:
            lost.append(c)
    return len(ch), foot, pick, lost, shut


def run(sid, ground, pad, verbose, fill=False, secrets=False, swap=None):
    p = S / (sid + '.nbt')
    if is_building(sid):
        grid, pal = load_stitched(sid, swap)
        fill = dim_of(sid) != 'end'               # a building keeps no ground in the corners of its box: the world's own terrain is there (phase 12: not in the End, where the islands float over void)
    elif not p.is_file():
        print(sid, 'no single template')
        return None
    else:
        grid, pal = load(p)
    if ground is None:
        ground = ground_layer(sid)
    w = Walker(grid, pal, ground=ground, pad=pad, fill=fill)
    w.sky_seed = is_building(sid) and dim_of(sid) == 'end'
    seen = w.flood()
    seen2 = w.flood(secret=True) if secrets else None
    seen3 = w.flood(secret='dive') if secrets else None
    n, foot, pick, lost, shut = reach_report(w, seen, seen2)
    dive = [c for c in pick if w.reached(seen3, c[0] + w.pad, c[1], c[2] + w.pad)] if secrets else []
    inside = int(seen[w.footprint[0]:w.footprint[1], :, w.footprint[2]:w.footprint[3]].sum())
    print('%-24s containers %3d  on foot %3d  by pick or dive %2d  lost %2d  lid_blocked %2d  standing_inside %6d%s' % (sid + (' (stitched)' if is_building(sid) else ''), n, len(foot), len(pick), len(lost), len(shut), inside,
                                                                                                                  ('  (swimming only %d, false walls %d)' % (len(dive), len(pick) - len(dive))) if secrets else ''))
    if verbose or lost or shut or pick:
        for t in pick:
            print('   by %s' % ('swimming only' if t in dive else 'pick (a false wall)'), t)
        for t in lost:
            print('   unreached', t)
        for t in shut:
            print('   lid blocked', t)
    return n, len(lost), len(shut)


def main(argv):
    ids = [a for a in argv if not a.startswith('--') and not a.isdigit()]
    ground = int(argv[argv.index('--ground') + 1]) if '--ground' in argv else None
    pad = int(argv[argv.index('--pad') + 1]) if '--pad' in argv else 6
    verbose = '--verbose' in argv
    secrets = '--secrets' in argv
    if '--all' in argv:
        dun = {p.name for p in (S / 'dungeons').iterdir() if p.is_dir()} if (S / 'dungeons').is_dir() else set()
        ids = sorted(p.stem for p in S.glob('*.nbt') if p.stem not in dun and not p.stem.startswith('zz_') and not (S / 'towns' / p.stem).is_dir())   # whole buildings only: not a start piece of a jigsaw
    tot = [0, 0, 0]
    for sid in ids:
        r = run(sid, ground, pad, verbose, secrets=secrets)
        if r and '--variants' in argv and is_building(sid):
            vd = S / 'dungeons' / sid / 'v'
            for vf in sorted(vd.glob('*.nbt')) if vd.is_dir() else []:
                base_tile = vf.name.rsplit('_v', 1)[0] + '.nbt'
                print('  variant', vf.name, end=' ')
                run(sid, ground, pad, verbose, secrets=secrets, swap={base_tile: vf})
        if r:
            tot = [a + b for a, b in zip(tot, r)]
    if len(ids) > 1:
        print('TOTAL containers %d lost %d lid_blocked %d' % tuple(tot))


if __name__ == '__main__':
    main(sys.argv[1:])
