"""Icons of the plain tools (docs/GEAR.md): pickaxe, axe, shovel and hoe of eight materials, 32 sprites.

    python tools/tex_tools_gear.py [--out DIR]

Vanilla draws every tool on one diagonal handle with a head at the top right, lit from the upper left. We keep that layout (it is what makes a tool
read as a tool at 16 pixels) and make each material its own: a head silhouette of its own for every tool, an own handle (wood, wrap, collar and
pommel) and an own ornament. Heads are written as masks ('#' body, A/B/C material accents, '.' empty); the shading is derived from the mask
exactly as vanilla's bevel reads: a lit upper or left edge, a shaded lower or right edge, a corner highlight, a darker outline all round.
No vanilla pixel is read or copied.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'src/main/resources/assets/noctis/textures/item'


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# ---------------------------------------------------------------- materials: head ramp (highlight .. shade), outline, accents, handle, shapes
# handle: (outline, dark, mid, light) ; wrap: colour of the grip wrap and its rows; collar: metal band under the head; pommel: the two cells at the foot
MATS = {
    'frostgold': dict(
        ramp=['#fffbe0', '#f6e08a', '#dfbd5c', '#b89440', '#8a6a2c'], out='#4a3818', acc=['#ffffff', '#bfe6ff', '#7fb8e6'],
        handle=('#5b5240', '#8c8268', '#b3a98c', '#3a3326'), wrap=('#8fc4e8', '#5f94c0'), wrap_rows=(10, 11), collar='#dfbd5c', pommel=('#bfe6ff', '#7fb8e6'),
        shape=dict(pickaxe=0, axe=0, shovel=0, hoe=0)),
    'silver': dict(
        ramp=['#ffffff', '#e6edf6', '#bcc9da', '#8e9db6', '#5f6e8a'], out='#2a3244', acc=['#ffffff', '#9fb0c8', '#5f6e8a'],
        handle=('#2f2418', '#4f3d2a', '#6e5638', '#1a130c'), wrap=('#5f6e8a', '#3c485f'), wrap_rows=(9, 10), collar='#bcc9da', pommel=('#e6edf6', '#8e9db6'),
        shape=dict(pickaxe=1, axe=1, shovel=1, hoe=1)),
    'spirit_iron': dict(
        ramp=['#e6fff6', '#a5e6cf', '#6cc2a8', '#4a9884', '#2f6a5c'], out='#173a33', acc=['#f4fff9', '#bdeedd', '#4a9884'],
        handle=('#2a3a38', '#4a5e5a', '#6e8680', '#182220'), wrap=('#a5e6cf', '#6cc2a8'), wrap_rows=(11, 12), collar='#6cc2a8', pommel=('#a5e6cf', '#4a9884'),
        shape=dict(pickaxe=2, axe=2, shovel=2, hoe=2)),
    'vermilion': dict(
        ramp=['#ffe6c4', '#f7925a', '#e0563a', '#b03a2e', '#7c2422'], out='#3e1212', acc=['#fff0a8', '#f0c450', '#ba8228'],
        handle=('#3e1212', '#6e2420', '#9a3a2c', '#240a0a'), wrap=('#f0c450', '#ba8228'), wrap_rows=(10, 11), collar='#f0c450', pommel=('#fff0a8', '#ba8228'),
        shape=dict(pickaxe=3, axe=3, shovel=3, hoe=3)),
    'bloodstone': dict(
        ramp=['#ffd6d6', '#e0707a', '#b83a4a', '#8a2236', '#5a1224'], out='#2c0812', acc=['#ffb0b0', '#d02a40', '#7a1226'],
        handle=('#2c1a1a', '#4e2c2a', '#74453f', '#180d0d'), wrap=('#5a1224', '#3a0a18'), wrap_rows=(9, 10, 11), collar='#8a2236', pommel=('#e0707a', '#8a2236'),
        shape=dict(pickaxe=4, axe=4, shovel=4, hoe=4)),
    'moonsteel': dict(
        ramp=['#f0f8ff', '#a8d4f6', '#6aa6e0', '#4a7fcb', '#2f5296'], out='#14244a', acc=['#ffffff', '#cfe8ff', '#345aa0'],
        handle=('#141a30', '#2a3558', '#44527e', '#0a0e1c'), wrap=('#a8d4f6', '#6aa6e0'), wrap_rows=(11,), collar='#6aa6e0', pommel=('#ffffff', '#4a7fcb'),
        shape=dict(pickaxe=5, axe=5, shovel=5, hoe=5)),
    'sunstone': dict(
        ramp=['#fff6c0', '#ffd24a', '#f0a020', '#c77614', '#8c4a0c'], out='#4a2406', acc=['#ffffff', '#ffe27a', '#e0602a'],
        handle=('#5a3a10', '#8c5c1c', '#b88430', '#3a2408'), wrap=('#e0602a', '#a8401a'), wrap_rows=(10, 11), collar='#ffd24a', pommel=('#ffe27a', '#c77614'),
        shape=dict(pickaxe=6, axe=6, shovel=6, hoe=6)),
    'gehenite': dict(
        ramp=['#d8b8ff', '#9a6ad0', '#6c459f', '#4a2f7a', '#2c1a47'], out='#12081f', acc=['#ffd678', '#ff9640', '#c8462a'],
        handle=('#0e0a16', '#241a36', '#3a2c52', '#06040a'), wrap=('#4a2f7a', '#2c1a47'), wrap_rows=(10, 11), collar='#6c459f', pommel=('#ff9640', '#c8462a'),
        shape=dict(pickaxe=7, axe=7, shovel=7, hoe=7)),
}

# ---------------------------------------------------------------- head masks (16x16, absolute). Rows listed from the first non-empty row.
def M(y0, rows):
    assert all(len(r) <= 16 for r in rows), rows
    out = ['.' * 16] * y0 + [r.ljust(16, '.') for r in rows]
    return out + ['.' * 16] * (16 - len(out))


PICK = [
    # 0 stubby classic arc
    M(2, ["......#####", ".....#######", "....###...####", "...###.....####", "...##.......###", "............###", "............###", ".............##"]),
    # 1 slim, long curved blade with sharp tips
    M(2, [".....#####", "...####..###", "..###......###", ".##.........###", ".#..........###", "#............###", "..............##", "...............#"]),
    # 2 hooked beak: big hook down the right, a small spike left, a hole in the eye
    M(1, ["......####", ".....######", "....###..###", "...###....###", "..##......####", "..#.......####", "..........###", ".........###", ".........##"]),
    # 3 chisel and point: a flared flat end on the left, a long tapering point on the right
    M(2, ["....#######", "...#########", "...####..#####", "...###....#####", "...###.....####", "............###", "............##", ".............#"]),
    # 4 classic arc with a gem boss on top
    M(1, ["........AA", "......#AAB#", ".....##ABB##", "....####BB###", "...###...####", "...##......###", "............##", "............##", ".............#"]),
    # 5 crescent: thick middle, both tips sweep away
    M(1, ["....#.....", "...###..###", "...#########", "..###########", "..###......###", "..##........###", "..#..........##", "..............#"]),
    # 6 arc with a gem set in the crown and three small rays
    M(0, ["........#.#", ".......#####", "......###AB##", ".....####BB###", "....###...####", "...##.......###", "...#........###", "............##"]),
    # 7 serrated spikes
    M(1, ["....#...#", "...###.###.#", "...#########", "..###########", "..##C.....###", ".##..C.....##", ".#..........##", "............#B#", "............###", ".............#."]),
]
AXE = [
    # 0 short wedge, edge to the left
    M(1, ["......##...", "......####", ".....######", ".....######", "......####", "......###", ".....##"]),
    # 1 bearded: a long hook down the lower edge, a sharpened edge line on the left
    M(1, [".........##", "......A####", ".....A######", ".....A#####C", "....A######", "....A#####", "....A####", ".....A###"]),
    # 2 double bit: a blade up and a blade down flaring left, the haft through the narrow neck
    M(1, [".......###", "....A#####", "...A#######", "....A#####", "......####", "......###C", "....A#####", "...A#######", "....A#####", ".......###"]),
    # 3 butterfly: a wedge to the left and a small blade on the far side of the haft
    M(1, ["........###", ".......#####", "......######", "......#####..##", "......####..###", ".......##...###", "............#"]),
    # 4 tomahawk with a gem inlay
    M(1, [".....###", ".....######", "....###AB##", "....#ABB###", ".....#####", "......####", ".....##"]),
    # 5 half-moon: a broad fan with a bite of moon cut into the edge and a star
    M(1, [".......####", "....A#######", "...A#########", "...A..#B####", "...A.##B###", "....A######", ".....A####", ".......##"]),
    # 6 fan with a sun gem
    M(1, ["........###", "......######", ".....#######", "....#AABB##", ".....#ABB#", "....####", ".....###"]),
    # 7 cleaver with a notched edge
    M(0, ["....#.....###", "....##...####", ".....#######", "....#C#####", ".....#C####", "....#######", ".....#####", "......###", "......#"]),
]
SHOVEL = [
    # 0 round spade
    M(1, ["..........###", ".........#####", ".........######", "..........#####", "...........###", "............#"]),
    # 1 pointed spade
    M(0, ["...........##", "..........####", "..........#####", ".........#####", ".........####", "..........##", "..........#"]),
    # 2 square, flat shovel with a worn edge
    M(1, ["........#####", "........######", "........######", "........#####", ".........####", "..........##"]),
    # 3 heart-shaped, with a gold neck
    M(1, ["..........##.##", ".........#######", ".........######", "..........####", "...........##"]),
    # 4 broad scoop with a gem
    M(1, ["..........###", ".........#####", "........##AA##", "........#ABB##", ".........#####", "..........###"]),
    # 5 leaf blade
    M(0, ["............#", "...........##", "..........###", ".........####", ".........####", "..........###", "...........#"]),
    # 6 sun disc
    M(0, ["..........#.#.#", "...........###", "..........#####", ".........##AA##", "..........#####", "...........###"]),
    # 7 jagged blade
    M(1, ["..........#.##", ".........######", "........#######", ".........#####", "..........#C#C", "...........#"]),
]
HOE = [
    # 0 short bar, small blade down
    M(2, ["......#####", "......#####", "......##"]),
    # 1 long thin blade, a sickle sweep
    M(1, ["......######", ".....#######", "....###...##", "....##", "....#"]),
    # 2 broad bar with a tooth
    M(1, ["......######", "......#######", ".......###.##", ".......##", ".......#"]),
    # 3 double-ended
    M(1, ["....#########", "....##########", "....##....###", "....#"]),
    # 4 curved scythe blade with a gem
    M(1, ["......#####", ".....#######", "....###ABB#", "....##..AB#", "....#.....#"]),
    # 5 crescent
    M(1, ["......##", ".....####", "....#####", "....###.###", "....##...###", ".........##"]),
    # 6 radiant bar
    M(0, ["......#.#.#", "......#######", ".....##ABB###", "......######", "......#.#"]),
    # 7 hooked claw
    M(1, ["......#.###", ".....#######", "....###..C##", "....##....#", "....#C"]),
]
MASKS = {'pickaxe': PICK, 'axe': AXE, 'shovel': SHOVEL, 'hoe': HOE}
HANDLE_TOP = {'pickaxe': 5, 'axe': 4, 'shovel': 4, 'hoe': 4}


def handle(spec, kind):
    """The shared diagonal, a three pixel wide haft with a lit middle and a dark lower edge, an own wrap, collar and pommel per material."""
    o, lo, mid, dk = [rgb(c) for c in spec['handle']]
    px = {}
    top = HANDLE_TOP[kind]
    for y in range(13, top - 1, -1):
        x0 = 15 - y
        px[(x0, y)] = o
        px[(x0 + 1, y)] = mid if y % 2 else lo
        px[(x0 + 2, y)] = dk
        if y in spec['wrap_rows']:
            w = [rgb(c) for c in spec['wrap']]
            px[(x0 + 1, y)] = w[0]
            px[(x0, y)] = w[1]
    # a collar right under the head
    c = rgb(spec['collar'])
    y = top + 2
    if (15 - y, y) in px:
        px[(15 - y + 1, y)] = c
        px[(15 - y, y)] = tuple(int(v * .7) for v in c)
    pa, pb = [rgb(x) for x in spec['pommel']]
    px[(2, 14)] = pa
    px[(3, 14)] = pb
    px[(2, 13)] = pb if px.get((2, 13)) is None else px[(2, 13)]
    return px


def shade_head(mask, spec):
    ramp = [rgb(c) for c in spec['ramp']]
    acc = [rgb(c) for c in spec['acc']]
    out = rgb(spec['out'])
    cells = {(x, y) for y, r in enumerate(mask) for x, ch in enumerate(r) if ch != '.'}
    px = {}
    for (x, y) in cells:
        ch = mask[y][x]
        if ch in 'ABC':
            px[(x, y)] = acc['ABC'.index(ch)]
            continue
        up = (x, y - 1) not in cells
        left = (x - 1, y) not in cells
        down = (x, y + 1) not in cells
        right = (x + 1, y) not in cells
        lit = up or left
        dark = down or right
        if up and left:
            t = 0
        elif lit and dark:
            t = 2
        elif lit:
            t = 1
        elif dark:
            t = 4 if (down and right) else 3
        else:
            t = 1 if ((x - 1, y - 1) not in cells or (x, y - 1) not in cells and False) else 2
        px[(x, y)] = ramp[t]
    return px, cells, out


def draw(kind, mat):
    spec = MATS[mat]
    mask = MASKS[kind][spec['shape'][kind]]
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    hpx = handle(spec, kind)
    head, cells, out = shade_head(mask, spec)
    allpx = dict(hpx)
    allpx.update(head)
    occupied = set(allpx)
    # outline: the handle carries its own dark edge; the head gets one all round
    for (x, y) in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in occupied and 0 <= n[0] < 16 and 0 <= n[1] < 16:
                allpx[n] = out
                occupied.add(n)
    for (x, y), c in allpx.items():
        im.putpixel((x, y), tuple(c) + (255,))
    return im


def build():
    return {f'{m}_{k}': draw(k, m) for m in MATS for k in MASKS}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out')
    a = ap.parse_args()
    out = Path(a.out) if a.out else OUT
    out.mkdir(parents=True, exist_ok=True)
    imgs = build()
    for k, im in imgs.items():
        im.save(out / (k + '.png'))
    print('wrote', len(imgs), 'tool icons to', out)
