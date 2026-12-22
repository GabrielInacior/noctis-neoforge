"""Bakes the structure miniatures of the Atlas world map (docs/ATLAS.md section 13). Deterministic, no Minecraft needed.

    python tools/atlas_minis.py                  bake every miniature into src/main/resources/assets/noctis/atlas/minis.bin
    python tools/atlas_minis.py --check          fast check of the committed file (ids, sizes, a few re-bakes); used by tools/check.py
    python tools/atlas_minis.py --sheet out.png  contact sheet of every miniature (isometric, one frame each), for judging the rules by eye
    python tools/atlas_minis.py --dump <id>      one miniature as text (cells with their runs)
    python tools/atlas_minis.py --extract-colors <minecraft-sources.jar>
                                                 rebuilds tools/atlas_blockcolors.json (the map colour of every vanilla block) from Blocks.java

What it does. Each structure template (data/noctis/structure/<id>.nbt; the giant dungeons are first stitched back into one grid from their tiles,
as tools/audit_structures.py does) is read as a grid of blocks. Blocks that are not a solid mass seen from above (air, carpets, panes, doors, torches,
furniture, flowers...) are ignored. The ground layer G of the template (the layer the generator replaces the top of the ground with, from
start_height of the structure's JSON) is the plane the miniature stands on: only what rises above it is kept. The footprint is cut into cells of
c by c blocks (c chosen so the long side is at most 18 cells) and every cell becomes a few stacked runs:

  * the BODY, up to the cap, in the colour of the outside walls (the vertical faces that touch the open air, found by flooding the air from outside);
  * the CAP (a roof, a battlement, a dome) in the colour of what is seen from above, one to four blocks thick, when it differs from the wall;
  * LAYERS: what rises over the rest of the cell (a one block wall, a ridge, a tower on a roof, a steeple) is a layer of its own that keeps its own
    footprint (the bounds of the blocks that stand there), so a thin wall stays a thin wall; open air under a floor, a bridge or a lintel is a GAP run.

A cell is stacked from at most three layers of nested footprints (the base up to the 40th percentile of the heights of what stands in it, then what rises
above it, then what rises above that); the top of the last layer is the highest block of the cell, so towers and spires keep their height; a soft knee
keeps a tall town from becoming a slab (heights above 0.6 of the footprint rise at 0.55). Colours are ids of the vanilla map colour table
(net.minecraft.world.level.material.MapColor, 0 to 63), the same table the terrain of the map uses, so a stone keep and a grass field are the colours
the player already reads on the relief. A block of this mod takes the map colour nearest to the mean colour of its texture.

Vanilla structures (villages, an outpost, a mansion, a pyramid ...) have no template in this mod: a few generic miniatures are built here from boxes,
one per type, and baked by the same rules.

The file (assets/noctis/atlas/minis.bin), little endian:
    "NMIN", u8 version (2), u16 count, then per miniature
    u8 length + id ("noctis:vesper_castle"), u8 flags (bit 0: stands on the surface at the height the server sends; clear: an entrance that
    stands on the relief), u8 c (blocks per cell), u8 cols, u8 rows, u16 anchor x, u16 anchor z (blocks from the north west corner of the body:
    the centre of the start piece, the point the structure's rotation turns about), s16 ground layer G (template y of the floor the miniature stands on,
    its top face is the plane y = 0 of the miniature), then cols * rows cells in the order z then x: u8 runs (0 to 3), then per run u8 top height
    (blocks above the plane), u8 colour (0 to 63; 63 is a gap) and u16 bounds of the run inside its cell, in fifteenths of the cell: x0, x1, z0, z1, four bits
    each (a run that fills its cell is 0, 15, 0, 15). Up to six runs a cell.
"""
import argparse
import json
import math
import re
import struct
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RES = ROOT / 'src/main/resources'
STRUCT = RES / 'data/noctis/structure'
WORLDGEN = RES / 'data/noctis/worldgen/structure'
OUT = RES / 'assets/noctis/atlas/minis.bin'
COLORS = HERE / 'atlas_blockcolors.json'
MAX_COLS = 24          # cells on the long side
MAX_H = 120            # tallest run, in blocks
MAX_BYTES = 600 * 1024  # the file must stay under this
VERSION = 2


# ------------------------------------------------------------------ colours

def load_colors():
    j = json.loads(COLORS.read_text(encoding='utf8'))
    return j['rgb'], j['blocks']


def extract_colors(jar):
    """tools/atlas_blockcolors.json from the Minecraft sources: MapColor.java (the 62 colours) and Blocks.java (the colour of each block)."""
    import zipfile
    z = zipfile.ZipFile(jar)
    mc = z.read('net/minecraft/world/level/material/MapColor.java').decode('utf8')
    colors = {m.group(1): (int(m.group(2)), int(m.group(3))) for m in re.finditer(r'MapColor (\w+) = new MapColor\((\d+), (\d+)\)', mc)}
    rgb = [0] * 64
    for i, c in colors.values():
        rgb[i] = c
    src = z.read('net/minecraft/world/level/block/Blocks.java').decode('utf8')
    stm = re.findall(r'public static final Block (\w+) = (.*?);\n(?=\s*(?:public|private|static|\}))', src, re.S)
    dye = {'WHITE': 'SNOW', 'ORANGE': 'COLOR_ORANGE', 'MAGENTA': 'COLOR_MAGENTA', 'LIGHT_BLUE': 'COLOR_LIGHT_BLUE', 'YELLOW': 'COLOR_YELLOW', 'LIME': 'COLOR_LIGHT_GREEN',
           'PINK': 'COLOR_PINK', 'GRAY': 'COLOR_GRAY', 'LIGHT_GRAY': 'COLOR_LIGHT_GRAY', 'CYAN': 'COLOR_CYAN', 'PURPLE': 'COLOR_PURPLE', 'BLUE': 'COLOR_BLUE',
           'BROWN': 'COLOR_BROWN', 'GREEN': 'COLOR_GREEN', 'RED': 'COLOR_RED', 'BLACK': 'COLOR_BLACK'}
    res, copy = {}, {}
    for name, body in stm:
        n = name.lower()
        m = re.search(r'MapColor\.(\w+)', body)
        if m and m.group(1) in colors:
            res[n] = colors[m.group(1)][0]
            continue
        m = re.search(r'DyeColor\.(\w+)', body)
        if m and m.group(1) in dye:
            res[n] = colors[dye[m.group(1)]][0]
            continue
        m = re.search(r'(?:ofFullCopy|ofLegacyCopy|register\w*Stair|register\w*Slab|register\w*Wall|register\w*Fence\w*)\(\s*(?:"[a-z_]+",\s*)?([A-Z_0-9]+)', body)
        if m:
            copy[n] = m.group(1).lower()
    for _ in range(8):
        for n, b in list(copy.items()):
            if b in res:
                res[n] = res[b]
                del copy[n]
    COLORS.write_text(json.dumps({'rgb': rgb, 'blocks': dict(sorted(res.items()))}, separators=(',', ':')) + '\n', encoding='utf8')
    print('wrote', COLORS, len(res), 'blocks')


_RGB = None
_BLOCKS = None
_NOCTIS_CACHE = {}


def tables():
    global _RGB, _BLOCKS
    if _RGB is None:
        _RGB, _BLOCKS = load_colors()
    return _RGB, _BLOCKS


def nearest_color(r, g, b):
    """The map colour id nearest to an RGB colour (weighted for the eye). Water, none and ice are never picked."""
    rgb, _ = tables()
    best, bd = 11, 1e18
    for i in range(1, 64):
        if i in (12, 5, 4):
            continue
        c = rgb[i]
        dr, dg, db = r - (c >> 16 & 255), g - (c >> 8 & 255), b - (c & 255)
        d = 2 * dr * dr + 4 * dg * dg + 3 * db * db
        if d < bd:
            best, bd = i, d
    return best


# keyword fallbacks for the vanilla blocks the table has no entry for
VANILLA_FALLBACK = [
    (r'leaves|azalea', 7), (r'pale_oak', 14), (r'copper', 15), (r'glass', 0), (r'nether_brick', 35), (r'blackstone', 29), (r'deepslate', 59), (r'prismarine', 23),
    (r'purpur', 16), (r'end_stone', 18), (r'sandstone', 2), (r'terracotta', 37), (r'planks|wood|log|stem', 13), (r'tuff', 22), (r'basalt', 29), (r'sculk', 29),
]


def vanilla_color(name):
    _, blocks = tables()
    if name in blocks:
        return blocks[name]
    for pat, c in VANILLA_FALLBACK:
        if re.search(pat, name):
            return c
    base = re.sub(r'_(stairs|slab|wall|fence|fence_gate|button|pressure_plate|sign|door|trapdoor)$', '', name)
    if base in blocks:
        return blocks[base]
    for suffix in ('_planks', '_block', 's'):
        if base + suffix in blocks:
            return blocks[base + suffix]
    return 11


def _find_model(node):
    if isinstance(node, dict):
        if 'model' in node and isinstance(node['model'], str):
            return node['model']
        for v in node.values():
            r = _find_model(v)
            if r:
                return r
    elif isinstance(node, list):
        for v in node:
            r = _find_model(v)
            if r:
                return r
    return None


def _model_textures(ref, depth=0):
    """The textures named by a block model of this mod and its parents, as {key: 'namespace:path'}."""
    if depth > 6 or ':' not in ref:
        return {}
    ns, path = ref.split(':', 1)
    if ns != 'noctis':
        return {}
    p = RES / 'assets/noctis/models' / (path + '.json')
    if not p.is_file():
        return {}
    j = json.loads(p.read_text(encoding='utf8'))
    out = _model_textures(j['parent'], depth + 1) if 'parent' in j else {}
    out.update({k: v for k, v in j.get('textures', {}).items() if isinstance(v, str) and not v.startswith('#')})
    return out


def noctis_color(name):
    """The map colour of one of this mod's blocks: the mean of the texture of its model (top, then side, then anything), nearest map colour."""
    if name in _NOCTIS_CACHE:
        return _NOCTIS_CACHE[name]
    from PIL import Image
    tex = None
    bs = RES / 'assets/noctis/blockstates' / (name + '.json')
    if bs.is_file():
        m = _find_model(json.loads(bs.read_text(encoding='utf8')))
        if m:
            t = _model_textures(m)
            for k in ('top', 'all', 'side', 'texture', 'end', 'front', 'particle'):
                if k in t:
                    tex = t[k]
                    break
            if tex is None and t:
                tex = next(iter(t.values()))
    cands = []
    if tex:
        cands.append(tex.split(':', 1)[-1].split('/', 1)[-1])
    cands += [name, name + '_top', name + '_side', re.sub(r'_(stairs|slab|wall|fence|fence_gate|button|pressure_plate)$', '', name),
              re.sub(r'_(stairs|slab|wall|half|eave_stairs)$', '', name) + '_block']
    color = None
    for c in cands:
        p = RES / 'assets/noctis/textures/block' / (c + '.png')
        if p.is_file():
            im = Image.open(p).convert('RGBA')
            a = np.asarray(im, dtype=np.float64)
            w = a[:, :, 3] > 128
            if w.any():
                m = a[:, :, :3][w].mean(axis=0)
                color = nearest_color(int(m[0]), int(m[1]), int(m[2]))
                break
    if color is None:
        color = vanilla_color(name)
    _NOCTIS_CACHE[name] = color
    return color


def is_noctis_block(name):
    return (RES / 'assets/noctis/blockstates' / (name + '.json')).is_file()


def block_color(name):
    return noctis_color(name) if is_noctis_block(name) else vanilla_color(name)


# a block is "solid" for a miniature when it is a mass seen from above; thin and small things are not
NOT_SOLID_EXACT = {'air', 'cave_air', 'void_air', 'water', 'lava', 'fire', 'soul_fire', 'light', 'barrier', 'structure_void', 'structure_block', 'jigsaw', 'snow', 'cobweb', 'chain',
                   'ladder', 'lever', 'tripwire', 'tripwire_hook', 'redstone_wire', 'scaffolding', 'bubble_column', 'vine', 'glow_lichen', 'sculk_vein', 'hanging_roots',
                   'torch', 'wall_torch', 'lantern', 'soul_lantern', 'iron_bars', 'chest', 'trapped_chest', 'barrel', 'bell', 'cauldron', 'flower_pot', 'grindstone',
                   'anvil', 'enchanting_table', 'brewing_stand', 'lectern', 'campfire', 'soul_campfire', 'composter', 'loom', 'smoker', 'stonecutter', 'cartography_table', 'fletching_table',
                   'lightning_rod', 'end_rod', 'pointed_dripstone', 'moss_carpet', 'big_dripleaf', 'small_dripleaf', 'cake', 'candle', 'sea_pickle', 'turtle_egg', 'frogspawn'}
NOT_SOLID_TOKENS = re.compile(
    r'(?:^|_)(?:carpet|pane|bars|fence|fence_gate|button|pressure_plate|sign|hanging_sign|banner|head|skull|pike|door|trapdoor|bed|candle|torch|lantern|sconce|lamp|brazier|'
    r'chandelier|rug|chair|armchair|bench|table|rack|lectern|bedroll|trophy|drum|totem|globe|orrery|scroll|valance|runner|bracket|pole|spoils|pile|campfire|stool|ladder|'
    r'glass|vine|vines|grass|fern|flower|flowers|sapling|bush|mushroom|tulip|dandelion|poppy|orchid|allium|bluet|cornflower|lily|rose|peony|lilac|sunflower|crop|stem|'
    r'wheat|carrots|potatoes|beetroots|kelp|seagrass|coral_fan|petals|leaf_litter|rail|string|chest|barrel|pot|cobweb|statue|pedestal|stand|rope|lever|plate|bookshelf_shelf|shelf|cage|pew|'
    r'banner|font|basin|urn|vase|coffin|sarcophagus|tombstone|gravestone|cross|candelabra|censer|incense)(?:$|_)')


def is_solid(name):
    if name in NOT_SOLID_EXACT:
        return False
    return NOT_SOLID_TOKENS.search(name) is None


# ------------------------------------------------------------------ bodies (the block grid of a structure)

def start_ground(sid, solid_share=None):
    """G: template y of the floor layer the generator replaces the top of the ground with, from the structure's start_height. None for vanilla.

    A structure with a fixed height (no projection onto the ground: the Nether, End and realm ones) has no such layer; its ground is the top of the
    biggest drop in the share of solid blocks from one layer to the next (the top of its island or plinth), found from {@code solid_share}."""
    p = WORLDGEN / (sid + '.json')
    if not p.is_file():
        return None
    j = json.loads(p.read_text(encoding='utf8'))
    h = j.get('start_height', {}).get('absolute', 0)
    if h >= 0 and not j.get('project_start_to_heightmap') and solid_share is not None:
        best, by = 0, 0.0
        for y in range(len(solid_share) - 1):
            drop = solid_share[y] - solid_share[y + 1]
            if solid_share[y] >= 0.2 and drop >= by:
                best, by = y, drop
        return best if by >= 0.12 else 0
    return -int(h) - 1


def load_single(sid):
    import nbtlib
    d = nbtlib.load(STRUCT / (sid + '.nbt'))
    sx, sy, sz = (int(v) for v in d['size'])
    names = [str(p['Name']).split(':', 1)[1] for p in d['palette']]
    grid = np.full((sx, sy, sz), -1, dtype=np.int32)
    for b in d['blocks']:
        x, y, z = (int(v) for v in b['pos'])
        grid[x, y, z] = int(b['state'])
    return grid, names, (sx / 2.0, sz / 2.0)


def load_stitched(sid):
    sys.path.insert(0, str(HERE))
    import audit_structures as AS
    sc = AS.Scene(sid)
    grid = sc.grid.copy()
    grid[sc.rock] = -1
    so = sc.start_origin
    lo = sc.origin
    ss = sc.start_size
    anchor = (so[0] - lo[0] + ss[0] / 2.0, so[2] - lo[2] + ss[2] / 2.0)
    return grid, list(sc.names), anchor


def has_tiles(sid):
    return (STRUCT / 'dungeons' / sid).is_dir() and any((STRUCT / 'dungeons' / sid).glob('*.nbt'))


def load_body(sid):
    return load_stitched(sid) if has_tiles(sid) else load_single(sid)


# ------------------------------------------------------------------ the reduction

GAP = 63  # the colour id of a run that is not drawn: the empty space under a floor, a bridge or a lintel
FULL = (0, 15, 0, 15)   # the bounds of a run that fills its cell: x0, x1, z0, z1 in fifteenths of the cell (the run is drawn between them)


def bounds_of(mask, c):
    """The bounding box of the True cells of a c by c mask (axis 0 is x, axis 1 is z) as four fifteenths of the cell: x0, x1, z0, z1 (x1 and z1 exclusive)."""
    xs = np.where(mask.any(axis=1))[0]
    zs = np.where(mask.any(axis=0))[0]
    x0, x1, z0, z1 = int(xs[0]), int(xs[-1]) + 1, int(zs[0]), int(zs[-1]) + 1
    q = lambda v: int(round(v * 15.0 / c))
    bx0, bx1, bz0, bz1 = q(x0), q(x1), q(z0), q(z1)
    if bx1 <= bx0:
        bx1 = min(15, bx0 + 1)
        bx0 = bx1 - 1
    if bz1 <= bz0:
        bz1 = min(15, bz0 + 1)
        bz0 = bz1 - 1
    return (bx0, bx1, bz0, bz1)


def span(b):
    """(width, depth) of bounds in fifteenths."""
    return b[1] - b[0], b[3] - b[2]


def layers_of(h, c):
    """The stacked layers of one cell, nested footprints, from a c by c array of heights (0 where nothing stands): a list of (floor, top, bounds, mask).

    The base layer covers everything that stands, up to the 40th percentile of the heights; what rises above it is the next layer, drawn only where it stands
    (so a one block wall, a ridge, a tower on a roof keeps its own thin footprint instead of fattening to the cell); a layer that would cover nearly the same
    ground as the one under it is joined to it. At most three layers."""
    occ = h > 0
    out = []
    floor = 0
    mask = occ
    while mask.any() and len(out) < 3:
        hs = np.sort(h[mask])
        top = int(hs[int(0.4 * (len(hs) - 1))])
        top = max(top, floor + 1)
        nxt = mask & (h > top)
        if nxt.any() and (len(out) == 2 or int(h[nxt].max()) - top < 2):
            top = int(h[mask].max())    # the last layer, or a rise of one block: absorbed
            nxt = np.zeros_like(mask)
        if nxt.any():
            bm, bn = bounds_of(mask, c), bounds_of(nxt, c)
            wm, dm = span(bm)
            wn, dn = span(bn)
            if nxt.sum() >= 0.6 * mask.sum() and wn >= 0.8 * wm and dn >= 0.8 * dm:
                top = int(h[mask].max())    # nearly the same ground: one layer
                nxt = np.zeros_like(mask)
        out.append((floor, top, bounds_of(mask, c), mask))
        if not nxt.any():
            break
        floor = top
        mask = nxt
    return out


def knee(h, ext, k=0.6, slope=0.55):
    """Soft cap of the heights: up to k of the footprint they are as built, above it they rise slowly (a town of towers keeps its skyline and stops being a slab)."""
    lim = k * ext
    return h if h <= lim else lim + (h - lim) * slope


def reduce_body(grid, names, ground, anchor, c=None, scale=1, min_h=2, max_cols=None, tall_ok=False):
    """The cells of a miniature from a block grid. Returns (c, cols, rows, anchor, G, cells) where cells[j][i] is a list of (height, colour, bounds).

    {@code scale} blocks of the world stand for one block of the grid (the hand-made generic miniatures are drawn small and scaled up), so the cells are
    {@code c * scale} blocks wide and the heights are multiplied by 0.8 of the scale."""
    from scipy import ndimage
    max_cols = max_cols or MAX_COLS
    sx, sy, sz = grid.shape
    solid_of = np.array([False] + [is_solid(n) for n in names])
    col_of = np.array([0] + [block_color(n) for n in names], dtype=np.int32)
    solid = solid_of[grid + 1]
    colr = col_of[grid + 1]
    if c is None:
        c = 1
        while (max(sx, sz) + c - 1) // c > max_cols:
            c += 1
    cols, rows = (sx + c - 1) // c, (sz + c - 1) // c
    G = ground
    # the open air: air cells connected to the sky or to the border (6-connectivity); what touches it is the outside of the building
    air = ~solid
    pad = np.pad(air, 1, constant_values=True)
    lab, n = ndimage.label(pad)
    outside = (lab == lab[0, 0, 0])[1:-1, 1:-1, 1:-1]
    side = np.zeros_like(solid)
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        sh = np.roll(outside, (dx, dz), axis=(0, 2))
        if dx == 1:
            sh[0, :, :] = True
        if dx == -1:
            sh[-1, :, :] = True
        if dz == 1:
            sh[:, :, 0] = True
        if dz == -1:
            sh[:, :, -1] = True
        side |= sh
    side &= solid
    ys = np.arange(sy)[None, :, None]
    top = np.max(np.where(solid, ys, -1), axis=1)  # top block y of each column, -1 when none
    H = np.where(top > G, top - G, 0)
    topcol = np.zeros((sx, sz), dtype=np.int32)
    thick = np.zeros((sx, sz), dtype=np.int32)
    vtop = np.full((sx, sz), -1, dtype=np.int32)    # lowest block of the topmost solid stretch of a column whose underside is open air, -1 when it is not
    vsup = np.zeros((sx, sz), dtype=np.int32)       # the highest solid block under that open air (G when there is none)
    for x in range(sx):
        for z in range(sz):
            t = top[x, z]
            if t <= G:
                continue
            col = colr[x, t, z]
            topcol[x, z] = col
            k = 1
            while t - k > G and solid[x, t - k, z] and colr[x, t - k, z] == col:
                k += 1
            thick[x, z] = k
            tb = t
            while tb - 1 > G and solid[x, tb - 1, z]:
                tb -= 1
            if tb - 1 > G and outside[x, tb - 1, z]:
                u = tb - 1
                while u > G and outside[x, u, z]:
                    u -= 1
                if tb - u - 1 >= 2:
                    vtop[x, z] = tb
                    vsup[x, z] = max(u, G)
    hs = 0.8 * scale if scale > 1 else 1.0
    ext_blocks = max(cols, rows) * c * max(1, scale)
    # the cells are c by c, but the grid is cut to whole cells: pad the arrays so every cell is a full c by c window
    pw, pd = cols * c - sx, rows * c - sz
    Hp = np.pad(H, ((0, pw), (0, pd)))
    TCp = np.pad(topcol, ((0, pw), (0, pd)))
    TKp = np.pad(thick, ((0, pw), (0, pd)))
    VTp = np.pad(vtop, ((0, pw), (0, pd)), constant_values=-1)
    VSp = np.pad(vsup, ((0, pw), (0, pd)))
    cells = []
    for j in range(rows):
        row = []
        for i in range(cols):
            x0, x1, z0, z1 = i * c, (i + 1) * c, j * c, (j + 1) * c
            h = Hp[x0:x1, z0:z1]
            hmax = int(h.max())
            if hmax < min_h:
                row.append([])
                continue
            tc = TCp[x0:x1, z0:z1]
            tk = TKp[x0:x1, z0:z1]
            ytop = G + max(2, int(hmax * 0.6))
            sd = side[x0:min(sx, x1), G + 1:ytop + 1, z0:min(sz, z1)]
            cc = colr[x0:min(sx, x1), G + 1:ytop + 1, z0:min(sz, z1)]
            wall_col = int(np.bincount(cc[sd].ravel(), minlength=64).argmax()) if sd.any() else 0
            runs = []
            # open air under what stands in most of the cell (a floor on stilts, a bridge, the opening of an arch, a lintel): a support, the gap, then the rest
            vt = VTp[x0:x1, z0:z1]
            vs = VSp[x0:x1, z0:z1]
            vm = (vt >= 0) & (h > 0)
            gap = 0
            if vm.any() and vm.sum() * 2 >= (h > 0).sum():
                sup = int(np.median(vs[vm])) - G
                gtop = int(np.median(vt[vm])) - G - 1
                if gtop - sup >= 2 and gtop < hmax:
                    gap = gtop
                    if sup > 0:
                        runs.append((sup, wall_col if wall_col else int(np.bincount(tc[h > 0].ravel(), minlength=64).argmax()), FULL))
                    runs.append((gap, GAP, FULL))
            lays = layers_of(h, c)
            for li, (lo, hi, bnd, mask) in enumerate(lays):
                lo = max(lo, gap)
                if hi <= lo:
                    continue
                tcm = tc[mask & (h >= hi - 1)]
                cap_col = int(np.bincount(tcm.ravel(), minlength=64).argmax()) if tcm.size else 0
                sel = mask & (h >= hi - 1) & (tc == cap_col)
                cap_t = int(max(1, min(4, round(float(tk[sel].mean()))))) if sel.any() else 1
                wc = wall_col if wall_col else cap_col
                last = li == len(lays) - 1
                tall_layer = hi - lo >= (8 if last and li > 0 else 5)
                if li == 0 or tall_layer:
                    # wall up to the cap, then the cap (the roof, the battlement, the dome): two colours only when the layer is tall enough to show both
                    if wc != cap_col and hi - cap_t >= lo + 1 and (hi - lo) >= 3:
                        runs.append((hi - cap_t, wc, bnd))
                        runs.append((hi, cap_col, bnd))
                    else:
                        runs.append((hi, cap_col if hi - lo <= cap_t else wc, bnd))
                else:
                    runs.append((hi, cap_col, bnd))
            row.append(runs)
        cells.append(row)
    # the soft cap of the heights, then the scaling to the world
    for row in cells:
        for ci, cell in enumerate(row):
            row[ci] = [(r[0] * hs if tall_ok else knee(r[0] * hs, ext_blocks), r[1], r[2]) for r in cell]
    cells = [[[(max(1, min(MAX_H, int(round(r[0])))), r[1], r[2]) for r in cell] for cell in row] for row in cells]
    cells = despeckle(cells, cols, rows, min_h)
    # strictly rising tops after the scaling
    for row in cells:
        for cell in row:
            last = 0
            for k, (hh_, cc_, nn_) in enumerate(cell):
                if hh_ <= last:
                    cell[k] = (last + 1, cc_, nn_)
                last = cell[k][0]
    if scale > 1:
        anchor = (anchor[0] * scale, anchor[1] * scale)
    return c * scale, cols, rows, anchor, G, cells


def despeckle(cells, cols, rows, min_h=2):
    """Drops a lone low cell (a path stone, a post): it is noise at this size."""
    out = [[list(cell) for cell in row] for row in cells]
    if min_h < 2:
        return out
    for j in range(rows):
        for i in range(cols):
            cell = cells[j][i]
            if not cell or cell[-1][0] > 3:
                continue
            nb = 0
            for dj in (-1, 0, 1):
                for di in (-1, 0, 1):
                    if (di or dj) and 0 <= i + di < cols and 0 <= j + dj < rows and cells[j + dj][i + di]:
                        nb += 1
            if nb == 0:
                out[j][i] = []
    return out


# ------------------------------------------------------------------ generic miniatures drawn from boxes (the vanilla structures, and the entrances of the buried ones)

class Canvas:
    """A small voxel drawing. {@code scale} is how many blocks of the world one canvas block stands for (heights are scaled by 0.8 of it)."""

    def __init__(self, w, h, d, scale=1):
        self.size = (w, h, d)
        self.scale = scale
        self.names = []
        self.index = {}
        self.grid = np.full((w, h, d), -1, dtype=np.int32)

    def _id(self, name):
        if name not in self.index:
            self.index[name] = len(self.names)
            self.names.append(name)
        return self.index[name]

    def box(self, x0, y0, z0, x1, y1, z1, name):
        """Fills x0 <= x < x1 and so on."""
        w, h, d = self.size
        self.grid[max(0, x0):min(w, x1), max(0, y0):min(h, y1), max(0, z0):min(d, z1)] = self._id(name)

    def hollow(self, x0, y0, z0, x1, y1, z1, name):
        self.box(x0, y0, z0, x1, y1, z1, name)
        self.grid[x0 + 1:x1 - 1, y0:y1, z0 + 1:z1 - 1] = -1

    def gable(self, x0, z0, x1, z1, y, name, along='x'):
        """A pitched roof over the rectangle, ridge along x or z: one block up for every block in."""
        k = 0
        if along == 'x':
            while z0 + k <= z1 - 1 - k:
                self.box(x0 - (1 if k == 0 else 0), y + k, z0 + k, x1 + (1 if k == 0 else 0), y + k + 1, z1 - k, name)
                k += 1
        else:
            while x0 + k <= x1 - 1 - k:
                self.box(x0 + k, y + k, z0 - (1 if k == 0 else 0), x1 - k, y + k + 1, z1 + (1 if k == 0 else 0), name)
                k += 1

    def pyramid(self, x0, z0, x1, z1, y, name):
        k = 0
        while x0 + k < x1 - k and z0 + k < z1 - k:
            self.box(x0 + k, y + k, z0 + k, x1 - k, y + k + 1, z1 - k, name)
            k += 1

    def disc(self, cx, cz, r, y0, y1, name, hollow=False):
        """A round slab of radius r (half blocks allowed) centred on the block (cx, cz), from y0 up to y1 (exclusive)."""
        w, h, d = self.size
        nid = self._id(name)
        for x in range(w):
            for z in range(d):
                dd = (x + 0.5 - cx - 0.5) ** 2 + (z + 0.5 - cz - 0.5) ** 2
                if dd <= r * r and not (hollow and dd <= (r - 1.2) ** 2):
                    self.grid[x, max(0, y0):min(h, y1), z] = nid

    def dome(self, cx, cz, r, y, name, hollow=True):
        """A half sphere: a disc of radius r at y, one block smaller for every block up (the walls are one block thick when hollow)."""
        k = 0
        while r - k * 0.9 >= 0.8:
            rr = math.sqrt(max(0.0, r * r - (k * 1.0) ** 2))
            self.disc(cx, cz, rr, y + k, y + k + 1, name, hollow=hollow and k < r - 1)
            k += 1

    def pole(self, x, z, y0, y1, name):
        self.box(x, y0, z, x + 1, y1, z + 1, name)


def house(cv, x, z, w, d, hgt, wall, roof, base, along='x'):
    cv.box(x, 0, z, x + w, 1, z + d, base)
    cv.hollow(x, 1, z, x + w, 1 + hgt, z + d, wall)
    cv.gable(x, z, x + w, z + d, 1 + hgt, roof, along)


def flat_house(cv, x, z, w, d, hgt, wall, roof, base, lip=0):
    """A flat roofed house (desert, savanna): walls and a slab roof that may overhang by {@code lip} blocks."""
    cv.box(x, 0, z, x + w, 1, z + d, base)
    cv.hollow(x, 1, z, x + w, 1 + hgt, z + d, wall)
    cv.box(x - lip, 1 + hgt, z - lip, x + w + lip, 2 + hgt, z + d + lip, roof)


def plot(cv, x, z, w, d, soil='farmland', edge='oak_planks', water=True):
    """A farm plot: a low bed with a rim, a water strip down the middle."""
    cv.box(x, 0, z, x + w, 1, z + d, edge)
    cv.box(x + 1, 0, z + 1, x + w - 1, 1, z + d - 1, soil)
    if water:
        cv.box(x + w // 2, 0, z + 1, x + w // 2 + 1, 1, z + d - 1, 'dirt_path')


def well(cv, x, z, base, water='water', pit=False):
    if pit:
        cv.box(x, 0, z, x + 3, 1, z + 3, base)
        cv.box(x + 1, 0, z + 1, x + 2, 1, z + 2, water)
        return
    cv.box(x, 0, z, x + 3, 2, z + 3, base)
    cv.box(x + 1, 2, z + 1, x + 2, 3, z + 2, water)
    for (dx, dz) in ((0, 0), (2, 0), (0, 2), (2, 2)):
        cv.pole(x + dx, z + dz, 2, 5, 'oak_log')
    cv.box(x, 5, z, x + 3, 6, z + 3, 'oak_planks')


def church(cv, x, z, wall, roof, base):
    """A nave with a gable and a square bell tower with a pyramid roof at one end."""
    cv.box(x, 0, z, x + 5, 1, z + 9, base)
    cv.hollow(x, 1, z + 4, x + 5, 4, z + 9, wall)
    cv.gable(x, z + 4, x + 5, z + 9, 4, roof, 'z')
    cv.hollow(x, 1, z, x + 4, 9, z + 4, wall)
    cv.pyramid(x, z, x + 4, z + 4, 9, roof)


def village_plains():
    """A cross of paths, gabled oak houses, a church with a tall tower, a well in the square and two farm plots."""
    cv = Canvas(24, 14, 24, 2)
    cv.box(0, 0, 11, 24, 1, 13, 'dirt_path')
    cv.box(11, 0, 0, 13, 1, 24, 'dirt_path')
    house(cv, 1, 2, 6, 5, 3, 'oak_planks', 'spruce_planks', 'cobblestone', 'x')
    house(cv, 15, 1, 6, 6, 3, 'oak_planks', 'spruce_planks', 'cobblestone', 'z')
    house(cv, 3, 15, 6, 5, 2, 'cobblestone', 'spruce_planks', 'cobblestone', 'x')
    church(cv, 15, 14, 'cobblestone', 'cobblestone', 'cobblestone')
    plot(cv, 1, 8, 8, 3, 'grass_block')
    plot(cv, 14, 8, 8, 3, 'grass_block')
    well(cv, 9, 9, 'cobblestone')
    return cv


def village_desert():
    """A dense huddle of flat roofed sandstone houses of different heights round a plaza with a pit well and a tall bell house."""
    cv = Canvas(22, 14, 22, 2)
    cv.box(0, 0, 0, 22, 1, 22, 'sandstone')
    rows = [(1, 1, 5, 5, 2, 'cut_sandstone'), (7, 1, 4, 4, 3, 'smooth_sandstone'), (13, 2, 6, 5, 2, 'cut_sandstone'), (1, 8, 4, 5, 3, 'cut_sandstone'),
            (14, 10, 5, 4, 2, 'smooth_sandstone'), (2, 15, 5, 5, 2, 'smooth_sandstone'), (9, 16, 5, 4, 3, 'cut_sandstone'), (16, 16, 4, 5, 2, 'cut_sandstone')]
    for (x, z, w, d, h, wall) in rows:
        flat_house(cv, x, z, w, d, h, wall, 'smooth_sandstone', 'sandstone')
    # the bell house: the tallest, a roof of orange terracotta over a narrow lantern
    cv.hollow(7, 1, 7, 11, 10, 11, 'cut_sandstone')
    cv.box(6, 10, 6, 12, 11, 12, 'orange_terracotta')
    well(cv, 12, 8, 'sandstone', pit=True)
    cv.box(4, 6, 6, 5, 7, 8, 'cut_sandstone')
    return cv


def village_savanna():
    """Acacia houses with wide flat roofs that overhang like mushrooms, set round a long hall, with two granaries."""
    cv = Canvas(24, 14, 24, 2)
    cv.box(8, 0, 9, 16, 1, 15, 'coarse_dirt')
    for (x, z, w, d, h) in [(1, 2, 5, 5, 3), (9, 1, 6, 5, 3), (18, 3, 5, 5, 3), (1, 14, 5, 6, 3), (18, 13, 5, 6, 3)]:
        flat_house(cv, x, z, w, d, h, 'acacia_planks', 'acacia_planks', 'cobblestone', lip=1)
    cv.hollow(8, 1, 15, 17, 4, 20, 'acacia_planks')      # the long hall
    cv.box(7, 4, 14, 18, 5, 21, 'red_terracotta')
    for (x, z) in ((5, 9), (19, 10)):                  # granaries on stilts
        cv.box(x, 0, z, x + 1, 3, z + 1, 'dark_oak_planks')
        cv.box(x + 2, 0, z, x + 3, 3, z + 1, 'dark_oak_planks')
        cv.box(x - 1, 3, z - 1, x + 4, 5, z + 3, 'acacia_planks')
        cv.box(x - 1, 5, z - 1, x + 4, 6, z + 3, 'orange_terracotta')
    cv.box(11, 0, 6, 13, 2, 8, 'cobblestone')
    return cv


def village_taiga():
    """Few houses with steep spruce roofs strung along a path that runs corner to corner, a mossy well and a log watchtower."""
    cv = Canvas(24, 16, 24, 2)
    for k in range(24):
        cv.box(k, 0, max(0, min(22, k - 1)), min(24, k + 2), 1, max(0, min(22, k - 1)) + 2, 'coarse_dirt')
    for (x, z, w, d, al) in [(1, 8, 6, 5, 'x'), (6, 1, 5, 6, 'z'), (14, 13, 6, 5, 'x'), (17, 5, 5, 5, 'z'), (3, 17, 5, 5, 'z')]:
        cv.box(x, 0, z, x + w, 1, z + d, 'mossy_cobblestone')
        cv.hollow(x, 1, z, x + w, 3, z + d, 'spruce_log' if (x + z) % 2 else 'spruce_planks')
        cv.gable(x, z, x + w, z + d, 3, 'spruce_planks', al)
        cv.gable(x + 1, z + 1, x + w - 1, z + d - 1, 5, 'spruce_log', al) if min(w, d) >= 5 else None
    well(cv, 11, 8, 'mossy_cobblestone')
    cv.box(10, 0, 17, 14, 1, 21, 'mossy_cobblestone')       # the watchtower
    cv.hollow(11, 1, 18, 13, 11, 20, 'spruce_log')
    cv.box(10, 11, 17, 14, 12, 21, 'spruce_planks')
    cv.pyramid(10, 17, 14, 21, 12, 'spruce_planks')
    return cv


def village_snowy():
    """Spruce houses under heavy snow roofs and a domed barn, round a frozen pond of packed ice, a lamp post at each corner."""
    cv = Canvas(24, 14, 24, 2)
    cv.disc(12, 12, 5, 0, 1, 'packed_ice')
    cv.disc(12, 12, 3, 0, 1, 'blue_ice')
    for (x, z, w, d, al) in [(1, 1, 7, 5, 'x'), (15, 1, 6, 6, 'z'), (1, 17, 6, 5, 'z'), (16, 16, 6, 6, 'x')]:
        cv.box(x, 0, z, x + w, 1, z + d, 'packed_ice')
        cv.hollow(x, 1, z, x + w, 3, z + d, 'spruce_planks')
        cv.gable(x, z, x + w, z + d, 3, 'snow_block', al)
    cv.dome(4, 11, 3.6, 0, 'snow_block')
    for (x, z) in ((8, 8), (16, 8), (8, 16), (16, 16)):
        cv.pole(x, z, 0, 4, 'spruce_log')
        cv.box(x, 4, z, x + 1, 5, z + 1, 'snow_block')
    cv.box(10, 0, 0, 14, 1, 24, 'snow_block')
    return cv


def portal_frame(cv, x, z, y=1, legs=(5, 5), top=True, bottom=False, name='obsidian', lintel='crying_obsidian', width=4, d=1):
    """A portal frame standing in the x direction: two legs of the given heights, a lintel and a sill."""
    cv.box(x, y, z, x + 1, y + legs[0], z + d, name)
    cv.box(x + width - 1, y, z, x + width, y + legs[1], z + d, name)
    if top:
        cv.box(x, y + 4, z, x + width, y + 5, z + d, lintel)
    if bottom:
        cv.box(x + 1, y, z, x + width - 1, y + 1, z + d, name)


def portals():
    """The seven ruined portals, each with its own plan: id suffix -> Canvas."""
    out = {}
    # the plain one: an arch half fallen, the lintel lying in the rubble beside it
    cv = Canvas(13, 9, 8, 1)
    cv.box(0, 0, 0, 13, 1, 8, 'netherrack')
    portal_frame(cv, 2, 2, legs=(5, 3), top=False)
    cv.box(2, 5, 2, 5, 6, 4, 'crying_obsidian')
    cv.box(8, 1, 4, 11, 2, 6, 'crying_obsidian')
    cv.box(7, 1, 2, 9, 2, 3, 'obsidian')
    out[''] = cv
    # desert: swallowed by a dune, only the head of the frame and one leg show
    cv = Canvas(15, 9, 11, 1)
    cv.pyramid(0, 0, 15, 11, 0, 'sand')
    cv.box(4, 4, 4, 6, 7, 6, 'obsidian')
    cv.box(4, 6, 4, 10, 7, 6, 'crying_obsidian')
    cv.box(9, 4, 4, 10, 6, 6, 'obsidian')
    out['_desert'] = cv
    # jungle: green with moss, the frame whole on one side, leaves and moss over the rubble
    cv = Canvas(13, 9, 9, 1)
    cv.box(0, 0, 0, 13, 1, 9, 'mossy_cobblestone')
    portal_frame(cv, 3, 3, legs=(5, 2), top=False, bottom=False)
    cv.box(3, 5, 3, 6, 6, 5, 'obsidian')
    cv.box(0, 1, 1, 3, 3, 4, 'jungle_leaves')
    cv.box(8, 1, 5, 12, 3, 8, 'jungle_leaves')
    cv.box(4, 6, 3, 8, 7, 5, 'jungle_leaves')
    out['_jungle'] = cv
    # mountain: the frame stands whole on a stone ledge above a drop
    cv = Canvas(12, 11, 9, 1)
    cv.box(0, 0, 0, 12, 4, 6, 'stone')
    cv.box(0, 0, 6, 12, 2, 9, 'gravel')
    portal_frame(cv, 4, 2, y=4, legs=(5, 5))
    cv.box(8, 4, 1, 11, 5, 3, 'cobblestone')
    out['_mountain'] = cv
    # nether: a wide platform of netherrack and magma, a tall frame with a gold lintel stone and a broken ring of blocks
    cv = Canvas(15, 10, 11, 1)
    cv.box(0, 0, 0, 15, 1, 11, 'netherrack')
    cv.box(2, 1, 2, 13, 2, 9, 'netherrack')
    cv.box(5, 1, 3, 9, 2, 5, 'magma_block')
    portal_frame(cv, 5, 5, y=2, legs=(5, 5), lintel='gold_block')
    cv.box(1, 2, 8, 3, 3, 10, 'crying_obsidian')
    cv.box(12, 2, 1, 14, 3, 3, 'crying_obsidian')
    out['_nether'] = cv
    # ocean: the frame lies flat on the seabed like a rectangular ring, one leg on its side
    cv = Canvas(13, 6, 11, 1)
    cv.box(0, 0, 0, 13, 1, 11, 'sand')
    cv.box(3, 1, 2, 8, 2, 4, 'obsidian')
    cv.box(3, 1, 4, 5, 2, 9, 'obsidian')
    cv.box(6, 1, 4, 8, 2, 9, 'crying_obsidian')
    cv.box(3, 1, 8, 8, 2, 9, 'obsidian')
    cv.box(9, 1, 3, 12, 3, 5, 'gravel')
    out['_ocean'] = cv
    # swamp: sunk in mud under a leaf crown, a leg and the lintel left, one leg fallen across
    cv = Canvas(13, 10, 9, 1)
    cv.box(0, 0, 0, 13, 1, 9, 'mud')
    cv.box(2, 1, 1, 11, 2, 8, 'moss_block')
    portal_frame(cv, 3, 3, y=2, legs=(5, 1), top=False, bottom=False)
    cv.box(3, 6, 3, 8, 7, 5, 'crying_obsidian')
    cv.box(7, 2, 2, 10, 3, 4, 'obsidian')
    cv.box(2, 7, 2, 9, 9, 6, 'oak_leaves')
    out['_swamp'] = cv
    return out


def vanilla_structures():
    """id -> Canvas for every vanilla structure the atlas and the place names know."""
    out = {}
    out['minecraft:village_plains'] = village_plains()
    out['minecraft:village_desert'] = village_desert()
    out['minecraft:village_savanna'] = village_savanna()
    out['minecraft:village_snowy'] = village_snowy()
    out['minecraft:village_taiga'] = village_taiga()
    # a pillager outpost: the tall timber tower on a cobble plinth, two grey tents
    cv = Canvas(16, 20, 16, 3)
    cv.box(4, 0, 4, 12, 2, 12, 'cobblestone')
    cv.hollow(5, 2, 5, 11, 8, 11, 'dark_oak_log')
    cv.box(4, 8, 4, 12, 9, 12, 'dark_oak_planks')
    cv.hollow(5, 9, 5, 11, 14, 11, 'dark_oak_planks')
    cv.pyramid(4, 4, 12, 12, 14, 'dark_oak_planks')
    cv.gable(0, 11, 4, 15, 0, 'gray_wool', 'x')
    cv.gable(12, 0, 16, 4, 0, 'gray_wool', 'x')
    out['minecraft:pillager_outpost'] = cv
    # a woodland mansion: a long dark oak and cobble hall of three storeys under a pitched roof, two towers
    cv = Canvas(18, 16, 14, 3)
    cv.box(0, 0, 0, 18, 1, 14, 'cobblestone')
    cv.hollow(2, 1, 3, 16, 5, 11, 'cobblestone')
    cv.hollow(2, 5, 3, 16, 9, 11, 'dark_oak_planks')
    cv.gable(2, 3, 16, 11, 9, 'dark_oak_stairs', 'x')
    cv.hollow(0, 1, 1, 4, 11, 5, 'cobblestone')
    cv.pyramid(0, 1, 4, 5, 11, 'dark_oak_stairs')
    cv.hollow(14, 1, 9, 18, 11, 13, 'cobblestone')
    cv.pyramid(14, 9, 18, 13, 11, 'dark_oak_stairs')
    out['minecraft:mansion'] = cv
    # a stronghold: a stone brick hall over the stairs, with a dark door
    cv = Canvas(12, 8, 12, 3)
    cv.box(0, 0, 0, 12, 1, 12, 'cobblestone')
    cv.hollow(2, 1, 2, 10, 5, 10, 'stone_bricks')
    cv.pyramid(2, 2, 10, 10, 5, 'mossy_stone_bricks')
    cv.box(5, 1, 1, 7, 3, 2, 'polished_blackstone')
    out['minecraft:stronghold'] = cv
    # an ancient city: a reinforced deepslate frame in a patch of sculk
    cv = Canvas(16, 10, 12, 3)
    cv.box(0, 0, 0, 16, 1, 12, 'sculk')
    cv.box(3, 1, 4, 13, 2, 8, 'deepslate_tiles')
    cv.box(4, 2, 5, 6, 8, 7, 'reinforced_deepslate')
    cv.box(10, 2, 5, 12, 8, 7, 'reinforced_deepslate')
    cv.box(4, 8, 5, 12, 9, 7, 'reinforced_deepslate')
    cv.box(1, 1, 1, 3, 3, 3, 'sculk_catalyst')
    out['minecraft:ancient_city'] = cv
    # an ocean monument: the prismarine block with its four corner spires and the gold crown
    cv = Canvas(18, 20, 18, 3)
    cv.box(1, 0, 1, 17, 2, 17, 'prismarine_bricks')
    cv.box(3, 2, 3, 15, 6, 15, 'prismarine')
    cv.box(5, 6, 5, 13, 9, 13, 'prismarine_bricks')
    for (x, z) in ((3, 3), (14, 3), (3, 14), (14, 14)):
        cv.box(x, 2, z, x + 1, 11, z + 1, 'prismarine_bricks')
    cv.box(7, 9, 7, 11, 15, 11, 'dark_prismarine')
    cv.box(8, 15, 8, 10, 17, 10, 'gold_block')
    out['minecraft:monument'] = cv
    # a nether fortress: a long bridge between two bastion towers
    cv = Canvas(18, 12, 10, 3)
    cv.box(0, 0, 3, 18, 2, 7, 'nether_bricks')
    cv.hollow(1, 2, 1, 6, 9, 9, 'nether_bricks')
    cv.box(1, 9, 1, 6, 10, 9, 'red_nether_bricks')
    cv.hollow(12, 2, 1, 17, 8, 9, 'nether_bricks')
    cv.box(12, 8, 1, 17, 9, 9, 'red_nether_bricks')
    cv.box(0, 2, 3, 18, 3, 4, 'nether_brick_wall')
    out['minecraft:fortress'] = cv
    # a bastion remnant: a blackstone keep with gilded corners
    cv = Canvas(16, 12, 16, 3)
    cv.box(1, 0, 1, 15, 2, 15, 'polished_blackstone_bricks')
    cv.hollow(3, 2, 3, 13, 8, 13, 'blackstone')
    cv.box(3, 8, 3, 13, 9, 13, 'polished_blackstone')
    for (x, z) in ((2, 2), (12, 2), (2, 12), (12, 12)):
        cv.box(x, 2, z, x + 2, 11, z + 2, 'gilded_blackstone')
    out['minecraft:bastion_remnant'] = cv
    # an end city: stacked purpur towers and two low wings
    cv = Canvas(18, 22, 18, 3)
    cv.hollow(5, 0, 5, 13, 7, 13, 'purpur_block')
    cv.box(4, 7, 4, 14, 8, 14, 'end_stone_bricks')
    cv.hollow(6, 8, 6, 12, 14, 12, 'purpur_block')
    cv.box(5, 14, 5, 13, 15, 13, 'end_stone_bricks')
    cv.box(8, 15, 8, 10, 21, 10, 'purpur_pillar')
    cv.box(0, 0, 7, 5, 4, 11, 'purpur_block')
    cv.box(13, 0, 7, 18, 4, 11, 'purpur_block')
    out['minecraft:end_city'] = cv
    # trial chambers: a tuff brick entrance with a copper roof and a copper door
    cv = Canvas(14, 8, 14, 3)
    cv.box(0, 0, 0, 14, 1, 14, 'tuff_bricks')
    cv.hollow(3, 1, 3, 11, 5, 11, 'tuff_bricks')
    cv.pyramid(3, 3, 11, 11, 5, 'oxidized_copper')
    cv.box(6, 1, 2, 8, 4, 3, 'copper_block')
    out['minecraft:trial_chambers'] = cv
    # a desert pyramid: the stepped sandstone pyramid with its four corner towers
    cv = Canvas(18, 12, 18, 2)
    cv.pyramid(0, 0, 18, 18, 0, 'sandstone')
    cv.box(7, 8, 7, 11, 9, 11, 'orange_terracotta')
    for (x, z) in ((0, 0), (15, 0), (0, 15), (15, 15)):
        cv.box(x, 0, z, x + 3, 6, z + 3, 'cut_sandstone')
        cv.box(x, 6, z, x + 3, 7, z + 3, 'orange_terracotta')
    out['minecraft:desert_pyramid'] = cv
    # a jungle temple: three mossy steps and a little shrine
    cv = Canvas(12, 12, 14, 3)
    cv.box(0, 0, 0, 12, 3, 14, 'mossy_cobblestone')
    cv.box(1, 3, 1, 11, 6, 13, 'cobblestone')
    cv.box(3, 6, 3, 9, 9, 11, 'mossy_cobblestone')
    cv.box(4, 9, 4, 8, 10, 10, 'cobblestone')
    out['minecraft:jungle_temple'] = cv
    # a swamp hut: a spruce hut on stilts under a dark oak roof
    cv = Canvas(10, 10, 10, 3)
    for (x, z) in ((1, 1), (8, 1), (1, 8), (8, 8)):
        cv.box(x, 0, z, x + 1, 3, z + 1, 'oak_log')
    cv.box(0, 3, 0, 10, 4, 10, 'spruce_planks')
    cv.hollow(1, 4, 1, 9, 7, 9, 'spruce_planks')
    cv.gable(1, 1, 9, 9, 7, 'dark_oak_stairs', 'x')
    out['minecraft:swamp_hut'] = cv
    out['minecraft:jungle_pyramid'] = out['minecraft:jungle_temple']
    # buried treasure: a low rounded dune of sand with a ring of gravel and the chest lid showing at the crest
    cv = Canvas(11, 5, 11, 1)
    cv.disc(5, 5, 5.2, 0, 1, 'sand')
    cv.disc(5, 5, 3.6, 1, 2, 'sand')
    cv.disc(5, 5, 2.2, 2, 3, 'gravel')
    cv.box(4, 3, 4, 7, 4, 6, 'chest')
    out['minecraft:buried_treasure'] = cv
    # an igloo: a round dome of snow blocks with a tunnel and an ice doorway on one side
    cv = Canvas(15, 7, 11, 1)
    cv.disc(5, 5, 5.4, 0, 1, 'snow_block')
    cv.dome(5, 5, 4.6, 1, 'snow_block')
    cv.box(10, 1, 4, 14, 3, 7, 'snow_block')
    cv.box(13, 1, 5, 14, 2, 6, 'packed_ice')
    out['minecraft:igloo'] = cv
    # a mineshaft: a timber head frame over the shaft in a stone mound, a shed (the surface face of the tunnels)
    for suffix, ground, beam in (('', 'stone', 'oak_planks'), ('_mesa', 'red_sandstone', 'dark_oak_planks')):
        cv = Canvas(11, 9, 8, 2)
        cv.box(0, 0, 0, 11, 1, 8, ground)
        cv.box(1, 1, 1, 3, 7, 3, 'oak_log')
        cv.box(1, 1, 5, 3, 7, 7, 'oak_log')
        cv.box(1, 7, 1, 3, 8, 7, beam)
        cv.box(1, 4, 3, 3, 5, 5, beam)
        cv.hollow(5, 1, 2, 10, 4, 6, beam)
        cv.gable(5, 2, 10, 6, 4, 'cobblestone', 'x')
        out['minecraft:mineshaft' + suffix] = cv
    # a nether fossil: the ribs and the spine of a huge skeleton half sunk in soul sand
    cv = Canvas(13, 8, 8, 2)
    cv.box(0, 0, 0, 13, 1, 8, 'soul_sand')
    cv.box(1, 1, 3, 12, 2, 5, 'bone_block')
    for x, h in ((2, 5), (4, 7), (6, 7), (8, 6), (10, 4)):
        cv.box(x, 1, 1, x + 1, 1 + h, 2, 'bone_block')
        cv.box(x, 1, 6, x + 1, 1 + h, 7, 'bone_block')
        cv.box(x, 1 + h, 1, x + 1, 2 + h, 7, 'bone_block')
    out['minecraft:nether_fossil'] = cv
    # ocean ruins: broken walls round a floor, one pillar left standing
    for suffix, wall, floor in (('cold', 'stone_bricks', 'gravel'), ('warm', 'sandstone', 'sand')):
        cv = Canvas(12, 6, 12, 2)
        cv.box(0, 0, 0, 12, 1, 12, floor)
        cv.hollow(2, 1, 2, 10, 3, 10, wall)
        cv.box(2, 3, 2, 5, 4, 3, wall)
        cv.box(7, 3, 9, 10, 4, 10, wall)
        cv.box(9, 1, 2, 10, 6, 3, 'mossy_cobblestone' if suffix == 'cold' else 'cut_sandstone')
        out['minecraft:ocean_ruin_' + suffix] = cv
    # a shipwreck: a long hull of planks, the stump of a mast and a broken deck; the beached one lies on its side on the sand
    cv = Canvas(15, 8, 7, 2)
    cv.box(0, 0, 0, 15, 1, 7, 'sand')
    cv.hollow(1, 1, 1, 14, 3, 6, 'oak_planks')
    cv.box(0, 2, 2, 1, 4, 5, 'oak_planks')
    cv.box(14, 2, 2, 15, 3, 5, 'oak_planks')
    cv.box(2, 3, 1, 8, 4, 6, 'spruce_planks')
    cv.box(6, 1, 3, 7, 7, 4, 'spruce_log')
    out['minecraft:shipwreck'] = cv
    cv = Canvas(15, 8, 7, 2)
    cv.box(0, 0, 0, 15, 1, 7, 'sand')
    cv.box(1, 1, 3, 14, 2, 7, 'sand')
    cv.hollow(1, 2, 2, 14, 5, 7, 'oak_planks')
    cv.box(0, 3, 3, 1, 5, 6, 'oak_planks')
    cv.box(4, 5, 2, 9, 6, 7, 'spruce_planks')
    cv.box(10, 2, 4, 11, 7, 5, 'spruce_log')
    out['minecraft:shipwreck_beached'] = cv
    # trail ruins: low walls of mud brick and terracotta round a square, one stump of a tower
    cv = Canvas(12, 8, 12, 2)
    cv.box(0, 0, 0, 12, 1, 12, 'coarse_dirt')
    cv.hollow(1, 1, 1, 9, 3, 9, 'mud_bricks')
    cv.box(1, 3, 1, 4, 4, 2, 'terracotta')
    cv.box(6, 3, 8, 9, 4, 9, 'terracotta')
    cv.hollow(7, 1, 6, 11, 7, 10, 'brown_terracotta')
    cv.box(7, 7, 6, 9, 8, 8, 'white_terracotta')
    out['minecraft:trail_ruins'] = cv
    for suffix, cvp in portals().items():
        out['minecraft:ruined_portal' + suffix] = cvp
    return out


def entrances():
    """The surface face of four buried structures whose templates hold almost nothing above ground: id -> Canvas (stands on the relief at the structure's ground layer)."""
    out = {}
    cv = Canvas(14, 14, 12, 3)    # silver mine: a timber head frame over the shaft, a shed and a cart on rails
    cv.box(0, 0, 0, 14, 1, 12, 'stone')
    cv.box(2, 1, 2, 4, 11, 4, 'dark_oak_log')
    cv.box(2, 1, 8, 4, 11, 10, 'dark_oak_log')
    cv.box(2, 11, 2, 4, 12, 10, 'dark_oak_planks')
    cv.box(2, 6, 3, 4, 7, 9, 'dark_oak_planks')
    cv.box(3, 8, 5, 4, 12, 7, 'iron_block')
    cv.hollow(7, 1, 3, 13, 5, 9, 'spruce_planks')
    cv.gable(7, 3, 13, 9, 5, 'cobblestone', 'x')
    out['silver_mine'] = cv
    cv = Canvas(14, 12, 12, 3)    # glacial catacombs: an ice gate in a snowy mound
    cv.box(0, 0, 0, 14, 2, 12, 'snow_block')
    cv.box(2, 2, 2, 12, 4, 10, 'packed_ice')
    cv.box(3, 4, 3, 11, 5, 9, 'snow_block')
    cv.box(3, 2, 2, 5, 9, 4, 'blue_ice')
    cv.box(9, 2, 2, 11, 9, 4, 'blue_ice')
    cv.box(3, 9, 2, 11, 10, 4, 'blue_ice')
    out['glacial_catacombs'] = cv
    cv = Canvas(14, 9, 14, 3)     # flesh labyrinth: a mound of raw flesh ringed by bone teeth
    cv.box(2, 0, 2, 12, 2, 12, 'nether_wart_block')
    cv.box(4, 2, 4, 10, 4, 10, 'nether_wart_block')
    cv.box(6, 4, 6, 8, 6, 8, 'red_nether_bricks')
    for (x, z) in ((1, 3), (1, 6), (1, 9), (12, 3), (12, 6), (12, 9), (3, 1), (6, 1), (9, 1), (3, 12), (6, 12), (9, 12)):
        cv.box(x, 0, z, x + 1, 4, z + 1, 'bone_block')
    out['flesh_labyrinth'] = cv
    cv = Canvas(14, 10, 12, 3)    # sunken catacombs: a drowned stone arch over a stair going down
    cv.box(0, 0, 0, 14, 1, 12, 'mossy_cobblestone')
    cv.box(2, 1, 2, 5, 7, 5, 'stone_bricks')
    cv.box(9, 1, 2, 12, 7, 5, 'stone_bricks')
    cv.box(2, 7, 2, 12, 9, 5, 'stone_bricks')
    cv.box(5, 1, 5, 9, 2, 10, 'mossy_stone_bricks')
    out['sunken_catacombs'] = cv
    return out


# structures whose template holds (almost) nothing above ground: the miniature is drawn by hand ({@link entrances})
ENTRANCE_IDS = ('silver_mine', 'glacial_catacombs', 'flesh_labyrinth', 'sunken_catacombs')


# ------------------------------------------------------------------ the file

def structure_ids():
    """Every id that needs a miniature: the structures of this mod, and the vanilla ones the atlas and the place names know."""
    noctis = sorted(p.stem for p in WORLDGEN.glob('*.json'))
    lex = json.loads((RES / 'data/noctis/places/lexicon.json').read_text(encoding='utf8'))['struct']
    atlas = re.findall(r'add\("(\w+)", Kind\.', (ROOT / 'src/main/java/br/noctis/Atlas.java').read_text(encoding='utf8'))
    vanilla = sorted({k for k in lex if k.startswith('minecraft:')} | {'minecraft:' + a for a in atlas if a not in noctis})
    return ['noctis:' + n for n in noctis], vanilla


def bake_one(fid, vanilla, entr=None):
    """The reduced miniature of one id: (flags, c, cols, rows, anchor, G, cells). flags bit 0: stands at the height the server sends."""
    if fid.startswith('minecraft:'):
        cv = vanilla[fid]
        c, cols, rows, anchor, G, cells = reduce_body(cv.grid, cv.names, -1, (cv.size[0] / 2.0, cv.size[2] / 2.0), c=1, scale=cv.scale, min_h=1, tall_ok=True)
        return 0, c, cols, rows, anchor, G, cells
    sid = fid.split(':', 1)[1]
    if sid in ENTRANCE_IDS:
        cv = (entr or entrances())[sid]
        c, cols, rows, anchor, _g, cells = reduce_body(cv.grid, cv.names, 0, (cv.size[0] / 2.0, cv.size[2] / 2.0), c=1, scale=cv.scale, min_h=1, tall_ok=True)
        return 1, c, cols, rows, anchor, start_ground(sid), cells
    grid, names, anchor = load_body(sid)
    share = np.array([False] + [is_solid(n) for n in names])[grid + 1].mean(axis=(0, 2))
    G = start_ground(sid, share)
    c, cols, rows, anchor, G2, cells = reduce_body(grid, names, G, anchor)
    if sum(1 for row in cells for cell in row if cell) < 6 and G >= 1:
        # a low structure (a shrine on a paved floor): the floor layer joins the model as a one block pad, so the footprint shows
        c, cols, rows, anchor, G2, cells = reduce_body(grid, names, G - 1, anchor, min_h=1)
    return 1, c, cols, rows, anchor, G2, cells


def pack_bounds(b):
    return b[0] | b[1] << 4 | b[2] << 8 | b[3] << 12


def unpack_bounds(v):
    return (v & 15, v >> 4 & 15, v >> 8 & 15, v >> 12 & 15)


MAX_RUNS = 6          # runs a cell can hold in the file (MiniData.MAX_RUNS)


def limit_runs(cell, cap=MAX_RUNS):
    """A cell with more runs than the file allows loses its flattest ones: the run with the smallest step in height (a gap is never dropped, nor the top), the lowest first."""
    cell = list(cell)
    while len(cell) > cap:
        best, step = None, None
        for i in range(len(cell) - 1):
            if cell[i][1] == GAP:
                continue
            st = cell[i][0] - (cell[i - 1][0] if i else 0)
            if step is None or st < step:
                best, step = i, st
        if best is None:
            best = 0
        del cell[best]
    return cell


def encode(entries):
    out = bytearray(b'NMIN')
    out += struct.pack('<BH', VERSION, len(entries))
    for fid, (flags, c, cols, rows, anchor, G, cells) in entries:
        b = fid.encode('ascii')
        out += struct.pack('<B', len(b)) + b
        out += struct.pack('<BBBBHHh', flags, c, cols, rows, int(round(anchor[0])), int(round(anchor[1])), G)
        for row in cells:
            for cell in row:
                cell = limit_runs(cell)
                out += struct.pack('<B', len(cell))
                for h, col, bnd in cell:
                    out += struct.pack('<BBH', h, col, pack_bounds(bnd))
    return bytes(out)


def decode(data):
    assert data[:4] == b'NMIN', 'magic'
    ver, n = struct.unpack_from('<BH', data, 4)
    assert ver == VERSION
    p = 7
    out = {}
    for _ in range(n):
        ln = data[p]
        fid = data[p + 1:p + 1 + ln].decode('ascii')
        p += 1 + ln
        flags, c, cols, rows, ax, az, G = struct.unpack_from('<BBBBHHh', data, p)
        p += 10
        cells = []
        for j in range(rows):
            row = []
            for i in range(cols):
                k = data[p]
                p += 1
                cell = []
                for _r in range(k):
                    h, cc, bv = struct.unpack_from('<BBH', data, p)
                    p += 4
                    cell.append((h, cc & 63, unpack_bounds(bv)))
                row.append(cell)
            cells.append(row)
        out[fid] = dict(flags=flags, c=c, cols=cols, rows=rows, anchor=(ax, az), G=G, cells=cells)
    assert p == len(data), 'trailing bytes'
    return out


def bake_all(only=None, log=print):
    noctis, vanilla_ids = structure_ids()
    vanilla = vanilla_structures()
    entr = entrances()
    entries = []
    t0 = time.time()
    for fid in noctis + vanilla_ids:
        if only and fid not in only:
            continue
        t = time.time()
        e = bake_one(fid, vanilla, entr)
        entries.append((fid, e))
        n = sum(1 for row in e[6] for cell in row if cell)
        log(f'{fid:42s} c={e[1]} {e[2]}x{e[3]} cells={n:4d} G={e[5]:3d} {time.time() - t:5.1f}s')
    log(f'baked {len(entries)} in {time.time() - t0:.1f}s')
    return entries


# ------------------------------------------------------------------ the preview (isometric, for judging by eye)

PALETTE_GRADE = None


def graded(cid):
    """The colour the map shows for a map colour id (the same grade as MapSample.grade in Java)."""
    rgb, _ = tables()
    if cid == 0:
        return (0x2a, 0x24, 0x30)
    c = rgb[cid]
    r, g, b = c >> 16 & 255, c >> 8 & 255, c & 255
    grey = (r * 30 + g * 59 + b * 11) // 100
    r = (r + (grey - r) * 42 // 100) * 92 // 100
    g = (g + (grey - g) * 42 // 100) * 92 // 100
    b = (b + (grey - b) * 42 // 100) * 92 // 100
    return (r + (214 - r) * 20 // 100, g + (190 - g) * 20 // 100, b + (146 - b) * 20 // 100)


def render_iso(m, scale=4, size=None, turn=0):
    from PIL import Image, ImageDraw
    c, cols, rows = m['c'], m['cols'], m['rows']
    ext = max(cols, rows) * c
    S = scale
    w = size[0] if size else int(ext * 1.74 * S) + 16
    h = size[1] if size else int(ext * S + 100 * S) + 16
    im = Image.new('RGB', (w, h), (0x4a, 0x5a, 0x34))
    dr = ImageDraw.Draw(im)
    ox, oy = w / 2, h - ext * 0.5 * S - 6

    def proj(x, y, z):
        return (ox + (x + z - ext) * 0.866 * S, oy + (z - x) * 0.5 * S - y * S)

    def shade(col, f):
        return tuple(min(255, int(v * f)) for v in col)

    dr.polygon([proj(0, 0, 0), proj(ext, 0, 0), proj(ext, 0, ext), proj(0, 0, ext)], fill=(0x58, 0x6b, 0x3c))
    boxes = []
    for j in range(rows):
        for i in range(cols):
            cell = m['cells'][j][i]
            lo = 0
            for h_, col, bnd in cell:
                if col != GAP:
                    boxes.append((i, j, lo, h_, col, bnd))
                lo = h_
    boxes.sort(key=lambda b: ((b[1] - b[0]), b[2]))
    for i, j, lo, hi, col, bnd in boxes:
        x0, x1, z0, z1 = i * c + bnd[0] * c / 15.0, i * c + bnd[1] * c / 15.0, j * c + bnd[2] * c / 15.0, j * c + bnd[3] * c / 15.0
        base = graded(col)
        dr.polygon([proj(x0, hi, z0), proj(x1, hi, z0), proj(x1, hi, z1), proj(x0, hi, z1)], fill=shade(base, 1.04))
        dr.polygon([proj(x0, lo, z1), proj(x1, lo, z1), proj(x1, hi, z1), proj(x0, hi, z1)], fill=shade(base, 0.52))   # south
        dr.polygon([proj(x0, lo, z0), proj(x0, lo, z1), proj(x0, hi, z1), proj(x0, hi, z0)], fill=shade(base, 0.84))   # west
    return im


def sheet(entries, path, per_row=6, cell=(250, 230), page=24):
    from PIL import Image, ImageDraw
    m = decode(encode(entries))
    allitems = list(m.items())
    for pg in range(0, len(allitems), page):
        sheet_page(allitems[pg:pg + page], str(path).replace('.png', f'_{pg // page}.png') if len(allitems) > page else path, per_row, cell)


def sheet_page(items, path, per_row, cell):
    from PIL import Image, ImageDraw
    rows = (len(items) + per_row - 1) // per_row
    im = Image.new('RGB', (per_row * cell[0], rows * cell[1]), (0x2a, 0x22, 0x1a))
    dr = ImageDraw.Draw(im)
    for n, (fid, mini) in enumerate(items):
        ext = max(mini['cols'], mini['rows']) * mini['c']
        hmax = max([r[-1][0] for row in mini['cells'] for r in row if r] + [4])
        s = max(0.6, min((cell[0] - 8) / (ext * 1.74), (cell[1] - 22) / (ext + hmax)))
        t = render_iso(mini, scale=s, size=cell)
        im.paste(t, ((n % per_row) * cell[0], (n // per_row) * cell[1]))
        dr.text(((n % per_row) * cell[0] + 3, (n // per_row) * cell[1] + 2), fid.split(':', 1)[1], fill=(240, 230, 200))
    im.save(path)
    print('wrote', path, im.size)


# ------------------------------------------------------------------ checks

def check():
    data = OUT.read_bytes()
    assert len(data) < MAX_BYTES, f'{len(data)} bytes, over {MAX_BYTES}'
    m = decode(data)
    noctis, vanilla = structure_ids()
    need = set(noctis) | set(vanilla)
    missing = sorted(need - set(m))
    assert not missing, 'no miniature for ' + ', '.join(missing)
    extra = sorted(set(m) - need)
    assert not extra, 'a miniature for an id that does not exist: ' + ', '.join(extra)
    for fid, v in m.items():
        assert 4 <= v['cols'] <= MAX_COLS and 4 <= v['rows'] <= MAX_COLS, (fid, v['cols'], v['rows'])
        n = sum(1 for row in v['cells'] for cell in row if cell)
        assert n >= 6, (fid, 'almost empty', n)
        for row in v['cells']:
            for cell in row:
                assert len(cell) <= MAX_RUNS, (fid, 'too many runs in a cell', len(cell))
                last = 0
                for h, col, bnd in cell:
                    assert 0 < h <= MAX_H and bnd[0] < bnd[1] and bnd[2] < bnd[3] and h > last and 0 <= col < 64, (fid, h, col)
                    last = h
        assert 0 <= v['anchor'][0] <= v['cols'] * v['c'] and 0 <= v['anchor'][1] <= v['rows'] * v['c'], (fid, 'anchor')
    # determinism and agreement with the templates: bake a few ids again and compare the bytes of each entry
    vanilla_defs = vanilla_structures()
    # the variants are different drawings: the five villages and the seven ruined portals are not one plan in several palettes
    for group in (['minecraft:village_' + b for b in ('plains', 'desert', 'savanna', 'snowy', 'taiga')], ['minecraft:ruined_portal' + b for b in ('', '_desert', '_jungle', '_mountain', '_nether', '_ocean', '_swamp')]):
        shapes = {json.dumps([[[(h, b) for h, _c, b in cell] for cell in row] for row in m[g]['cells']]) for g in group}
        assert len(shapes) == len(group), ('variants share a plan', group)
    thin = sum(1 for v in m.values() for row in v['cells'] for cell in row for h, col, b in cell if col != GAP and b != FULL)
    assert thin >= 800, ('thin features are kept as thin runs', thin)
    sample = ['noctis:capela', 'noctis:vesper_manor', 'noctis:moon_circle', 'minecraft:village_plains', 'minecraft:village_desert', 'minecraft:ruined_portal_nether', 'minecraft:igloo', 'minecraft:mansion', 'minecraft:swamp_hut']
    for fid in sample:
        a = encode([(fid, bake_one(fid, vanilla_defs))])
        b = encode([(fid, bake_one(fid, vanilla_defs))])
        assert a == b, ('not deterministic', fid)
        one = decode(a)[fid]
        assert one == m[fid], ('the committed file is stale for', fid)
    print(f'{len(m)} miniatures, {len(data) // 1024} KB, ids complete, sizes bounded, variants distinct, {thin} thin runs, {len(sample)} re-baked identical. OK')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--sheet')
    ap.add_argument('--dump')
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--extract-colors')
    ap.add_argument('--out', default=str(OUT))
    a = ap.parse_args()
    if a.extract_colors:
        extract_colors(a.extract_colors)
        return
    if a.check:
        check()
        return
    if a.dump:
        m = decode(OUT.read_bytes())[a.dump]
        print({k: v for k, v in m.items() if k != 'cells'})
        for row in m['cells']:
            print(' '.join('.' if not cell else f'{cell[-1][0]:2d}' for cell in row))
        return
    entries = bake_all(a.only)
    if a.sheet:
        sheet(entries, a.sheet)
        if not a.out or a.only:
            return
    if a.only:
        return
    data = encode(entries)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_bytes(data)
    print(f'wrote {a.out}: {len(data)} bytes ({len(entries)} miniatures)')


if __name__ == '__main__':
    main()
