"""Draws the icon sheets of the Atlas (compass and world map): textures/gui/atlas_small.png (9 px cells, the compass) and
textures/gui/atlas_big.png (15 px cells, the map). Original shapes, drawn here with polygons at eight times the size and reduced to pixels,
so both sheets show the same icons. Fill is near white so the game can tint it (a faction colour, a pact colour, an age fade);
the outline is a dark violet and stays dark under any tint.

Order of the cells = Atlas.I_* in src/main/java/br/noctis/Atlas.java:
 0 quest diamond  1 area diamond (hollow)  2 town  3 castle  4 crypt  5 lair (Seat of an Elder)  6 dungeon  7 portal  8 camp  9 shrine
 10 ruin  11 Nemesis (crossed blades)  12 death (skull)  13 bed  14 custom waypoint (flag)  15 player arrow  16 edge arrow  17 ring
 18 star  19 home  20 pickaxe  21 sword  22 tree  23 gem  24 chest  25 anchor  26 cross  27 drop  28 heart   (the icons a waypoint can have: Marks.ICONS)

and textures/gui/atlas_ui.png: 11 px cells of plain glyphs for the buttons of the map screen (near white, no outline, tinted by the game), in the
order of MapUi.G_*: eye, eye off, trash, pencil, plus, locate, filter, scroll, search, book, layers, close, cube, flat, rose, check, up, down,
left, right, pin (hand drawn on a 9 by 9 grid).

  python tools/atlas_icons.py            writes both sheets and a preview at build/atlas_icons_preview.png
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'src/main/resources/assets/noctis/textures/gui'
INK = (26, 12, 30, 255)
FILL = (250, 246, 240, 255)
SS = 8


def poly(d, pts, s, fill=255):
    d.polygon([(x * s, y * s) for x, y in pts], fill=fill)


def rect(d, x0, y0, x1, y1, s, fill=255):
    d.rectangle([x0 * s, y0 * s, x1 * s - 1, y1 * s - 1], fill=fill)


def circle(d, cx, cy, r, s, fill=255):
    d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s - 1, (cy + r) * s - 1], fill=fill)


def quest(d, s):
    poly(d, [(.5, 0), (1, .5), (.5, 1), (0, .5)], s)


def area(d, s):
    poly(d, [(.5, 0), (1, .5), (.5, 1), (0, .5)], s)
    poly(d, [(.5, .27), (.73, .5), (.5, .73), (.27, .5)], s, 0)


def town(d, s):
    poly(d, [(.5, .02), (1, .46), (.86, .46), (.86, .98), (.14, .98), (.14, .46), (0, .46)], s)
    rect(d, .42, .62, .58, .98, s, 0)


def castle(d, s):
    rect(d, .08, .30, .92, .98, s)
    for x in (.08, .38, .66):
        rect(d, x, .05, x + .26, .34, s)
    poly(d, [(.38, .98), (.38, .66), (.5, .56), (.62, .66), (.62, .98)], s, 0)


def crypt(d, s):
    rect(d, .12, .3, .88, .98, s)
    circle(d, .5, .34, .38, s)
    rect(d, .44, .3, .56, .86, s, 0)
    rect(d, .3, .45, .7, .56, s, 0)


def lair(d, s):
    poly(d, [(0, .94), (0, .28), (.24, .56), (.5, .04), (.76, .56), (1, .28), (1, .94)], s)
    rect(d, .0, .72, 1, .8, s, 0)


def dungeon(d, s):
    rect(d, .08, .06, .92, .98, s)
    circle(d, .5, .34, .34, s, 0)
    rect(d, .16, .34, .84, .98, s, 0)
    for x in (.26, .44, .62):
        rect(d, x, .1, x + .1, .94, s)


def portal(d, s):
    circle(d, .5, .5, .5, s)
    circle(d, .5, .5, .26, s, 0)
    rect(d, .46, 0, .54, .12, s, 0)


def camp(d, s):
    poly(d, [(.5, .04), (1, .96), (0, .96)], s)
    poly(d, [(.5, .5), (.66, .96), (.34, .96)], s, 0)


def shrine(d, s):
    rect(d, .4, .02, .6, .98, s)
    rect(d, .12, .26, .88, .44, s)
    poly(d, [(.2, .98), (.8, .98), (.7, .84), (.3, .84)], s)


def ruin(d, s):
    poly(d, [(.04, .98), (.04, .1), (.3, .0), (.34, .3), (.4, .98)], s)
    poly(d, [(.56, .98), (.6, .5), (.74, .38), (.78, .56), (.96, .5), (.96, .98)], s)


def nemesis(d, s):
    w = .12
    for sx in (1, -1):
        a = (.5 - sx * .5, .02)
        b = (.5 + sx * .5, .98)
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        nx, ny = -dy / n * w, dx / n * w
        poly(d, [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], s)
    circle(d, .5, .5, .16, s)


def death(d, s):
    circle(d, .5, .4, .46, s)
    rect(d, .26, .66, .74, .98, s)
    circle(d, .32, .42, .12, s, 0)
    circle(d, .68, .42, .12, s, 0)
    poly(d, [(.5, .52), (.42, .68), (.58, .68)], s, 0)
    for x in (.38, .5, .62):
        rect(d, x - .02, .8, x + .02, .98, s, 0)


def bed(d, s):
    rect(d, 0, .56, 1, .82, s)
    rect(d, 0, .22, .14, .98, s)
    rect(d, .86, .5, 1, .98, s)
    rect(d, .2, .36, .44, .56, s)
    rect(d, .02, .2, .14, .3, s)


def flag(d, s):
    rect(d, .12, 0, .24, 1, s)
    poly(d, [(.24, .06), (.96, .06), (.7, .32), (.96, .58), (.24, .58)], s)


def player(d, s):
    poly(d, [(.5, 0), (1, 1), (.5, .72), (0, 1)], s)


def edge(d, s):
    poly(d, [(.5, 0), (1, .9), (0, .9)], s)


def ring(d, s):
    circle(d, .5, .5, .5, s)
    circle(d, .5, .5, .36, s, 0)


def star(d, s):
    pts = []
    for k in range(10):
        r = .5 if k % 2 == 0 else .21
        a = -math.pi / 2 + k * math.pi / 5
        pts.append((.5 + r * math.cos(a), .54 + r * math.sin(a)))
    poly(d, pts, s)


def home(d, s):
    poly(d, [(.5, .04), (1, .5), (.86, .5), (.86, .96), (.14, .96), (.14, .5), (0, .5)], s)
    rect(d, .42, .6, .58, .96, s, 0)
    rect(d, .66, .16, .8, .38, s)


def pick(d, s):
    # the classic pickaxe: a crescent head over a straight handle
    poly(d, [(0.0, .46), (.08, .22), (.3, .06), (.5, .02), (.7, .06), (.92, .22), (1.0, .46), (.86, .36), (.7, .24), (.5, .2), (.3, .24), (.14, .36)], s)
    rect(d, .42, .16, .58, .98, s)


def sword(d, s):
    # a sword standing up, turned a quarter of the way round
    def rot(pts, deg):
        a = math.radians(deg)
        return [(.5 + (x - .5) * math.cos(a) - (y - .5) * math.sin(a), .5 + (x - .5) * math.sin(a) + (y - .5) * math.cos(a)) for x, y in pts]
    blade = [(.5, -.04), (.62, .12), (.62, .62), (.38, .62), (.38, .12)]
    guard = [(.2, .62), (.8, .62), (.8, .74), (.2, .74)]
    grip = [(.44, .74), (.56, .74), (.56, .92), (.44, .92)]
    for part in (blade, guard, grip):
        poly(d, rot(part, 45), s)
    circle(d, .15, .85, .1, s)


def tree(d, s):
    poly(d, [(.5, 0), (.86, .38), (.14, .38)], s)
    poly(d, [(.5, .2), (.96, .68), (.04, .68)], s)
    rect(d, .42, .66, .58, .98, s)


def gem(d, s):
    poly(d, [(.24, .06), (.76, .06), (1, .36), (.5, .98), (0, .36)], s)
    poly(d, [(.0, .36), (1, .36), (.96, .4), (.04, .4)], s, 0)
    poly(d, [(.36, .36), (.5, .12), (.64, .36), (.5, .84)], s, 0)


def chest(d, s):
    poly(d, [(.04, .46), (.04, .26), (.14, .1), (.86, .1), (.96, .26), (.96, .46)], s)
    rect(d, .04, .54, .96, .96, s)
    rect(d, .42, .38, .58, .66, s, 0)
    rect(d, .46, .44, .54, .6, s)


def anchor(d, s):
    circle(d, .5, .14, .12, s)
    rect(d, .44, .2, .56, .86, s)
    rect(d, .2, .3, .8, .4, s)
    poly(d, [(.0, .6), (.12, .6), (.3, .86), (.5, .94), (.7, .86), (.88, .6), (1, .6), (.9, .88), (.5, 1.0), (.1, .88)], s)


def cross(d, s):
    w = .2
    poly(d, [(.0, .16), (.16, 0), (.5, .34), (.84, 0), (1, .16), (.66, .5), (1, .84), (.84, 1), (.5, .66), (.16, 1), (0, .84), (.34, .5)], s)


def drop(d, s):
    poly(d, [(.5, 0), (.84, .54), (.9, .7), (.5, 1), (.1, .7), (.16, .54)], s)
    circle(d, .5, .66, .34, s)


def heart(d, s):
    circle(d, .28, .32, .26, s)
    circle(d, .72, .32, .26, s)
    poly(d, [(.03, .42), (.97, .42), (.5, .98)], s)


ICONS = [quest, area, town, castle, crypt, lair, dungeon, portal, camp, shrine, ruin, nemesis, death, bed, flag, player, edge, ring, star, home, pick, sword, tree, gem, chest, anchor, cross, drop, heart]




def diamond_tick(n):
    """The solid diamond of n pixels with a tick cut out of the middle."""
    h = n // 2
    rows = [['#' if abs(x - h) + abs(y - h) <= h else '.' for x in range(n)] for y in range(n)]
    for x, y in [(3, 6), (4, 7), (5, 8), (6, 7), (7, 6), (8, 5), (9, 4), (4, 6), (5, 7), (6, 6), (7, 5), (8, 4)]:
        rows[y][x] = '.'
    return [''.join(r) for r in rows]

# ---------------------------------------------------------------- hand drawn pixel icons (7 by 7 for the compass, 13 by 13 for the map)
# '#' is a lit pixel. The outline is added by sheet(). Drawn by hand, one grid per size, so each size is read on its own and no small
# icon is a squashed big one. Order = Atlas.I_QUEST_OFF ... I_NEM_HIGH.
PIXEL = {
    'quest_off': (  # a followed quest is the solid diamond; the others on the map are hollow with a dot
        ['...#...', '..#.#..', '.#...#.', '#..#..#', '.#...#.', '..#.#..', '...#...'],
        ['......#......', '.....###.....', '....##.##....', '...##...##...', '..##.....##..', '.##...#...##.', '##...###...##', '.##...#...##.', '..##.....##..', '...##...##...', '....##.##....', '.....###.....', '......#......'],
    ),
    'quest_done': (  # a quest ready to hand in: the diamond with a tick cut out of it
        ['...#...', '..###..', '.####..', '##.#.##', '.##.##.', '..###..', '...#...'],
        diamond_tick(13),
    ),
    'vampire_castle': (  # two thin towers and a high gable: the courts of the night
        ['...#...', '#..#..#', '#.###.#', '#.###.#', '#######', '##.#.##', '#######'],
        ['......#......', '..#...#...#..', '..#..###..#..', '.###.###.###.', '.###.###.###.', '.###.###.###.', '.###########.', '.##.#####.##.', '.##.##.##.##.', '.###########.', '#############', '#############', '#############'],
    ),
    'werewolf_den': (  # a wolf head: ears, slanted eyes, a dark nose
        ['#.....#', '##...##', '#######', '##.#.##', '#######', '.##.##.', '..###..'],
        ['#...........#', '##.........##', '###.......###', '####.....####', '#############', '#############', '###..###..###', '#############', '.###########.', '..####.####..', '...#######...', '....#####....', '.....###.....'],
    ),
    'hunter_post': (  # a lookout on stilts, braced
        ['...#...', '..###..', '.#####.', '.##.##.', '.#...#.', '.#...#.', '#.....#'],
        ['......#......', '.....###.....', '....#####....', '...#######...', '..#########..', '...#######...', '...###.###...', '...#######...', '...#.....#...', '...##...##...', '...#.#.#.#...', '...##...##...', '...#.....#...'],
    ),
    'boss': (  # a horned skull: the arena of a boss
        ['#.....#', '#.###.#', '.#####.', '.#.#.#.', '.#####.', '..#.#..', '..###..'],
        ['#...........#', '##.........##', '.##.#####.##.', '..#########..', '..##..#..##..', '..##..#..##..', '..#########..', '...##.#.##...', '...#######...', '....#.#.#....', '....#####....', '.............', '.............'],
    ),
    'nemesis_low': (  # a lone dagger: a lowly Nemesis
        ['...#...', '..###..', '..###..', '..###..', '.#####.', '...#...', '...#...'],
        ['......#......', '.....###.....', '.....###.....', '.....###.....', '.....###.....', '.....###.....', '.....###.....', '..#########..', '..#########..', '......#......', '.....###.....', '......#......', '.............'],
    ),
    'nemesis_high': (  # a crown over crossed blades: a great Nemesis
        ['#..#..#', '#######', '#######', '.#...#.', '..#.#..', '...#...', '.#...#.'],
        ['#.....#.....#', '##...###...##', '#############', '#############', '.##.......##.', '..##.....##..', '...##...##...', '....##.##....', '.....###.....', '....##.##....', '...##...##...', '..##.....##..', '.##.......##.'],
    ),
}


# ---------------------------------------------------------------- plain glyphs for the buttons of the map screen (no outline)
# hand drawn on a 9 by 9 grid: X is a pixel
EYE = ['.........', '.........', '..XXXXX..', '.X..X..X.', 'X..XXX..X', '.X..X..X.', '..XXXXX..', '.........', '.........']
GLYPH_BITS = {
    'eye': EYE,
    'eye_off': ['.........', '......XX.', '..XXXXXX.', '.X..X.X.X', 'X..XXXX.X', '.XXXX.XX.', '.XXXXXX..', 'XX.......', '.........'],
    'trash': ['...XXX...', 'XXXXXXXXX', '.XXXXXXX.', '.X.X.X.X.', '.X.X.X.X.', '.X.X.X.X.', '.X.X.X.X.', '.XXXXXXX.', '.........'],
    'pencil': ['......XX.', '.....XXXX', '....XXXX.', '...XXXX..', '..XXXX...', '.XXXX....', 'XXXX.....', 'XXX......', '.........'],
    'plus': ['...XXX...', '...XXX...', '...XXX...', 'XXXXXXXXX', 'XXXXXXXXX', 'XXXXXXXXX', '...XXX...', '...XXX...', '...XXX...'],
    'locate': ['....X....', '..XXXXX..', '.X..X..X.', '.X.....X.', 'XX.XXX.XX', '.X.....X.', '.X..X..X.', '..XXXXX..', '....X....'],
    'filter': ['XXXXXXXXX', 'XXXXXXXXX', '.XXXXXXX.', '..XXXXX..', '...XXX...', '...XXX...', '...XXX...', '...XXX...', '.........'],
    'scroll': ['.XXXXXXX.', '.X.....X.', '.X.XXX.X.', '.X.....X.', '.X.XXX.X.', '.X.....X.', '.X.XXX.X.', '.X.....X.', '.XXXXXXX.'],
    'search': ['..XXXX...', '.X....X..', 'X......X.', 'X......X.', 'X......X.', '.X....XX.', '..XXXXXXX', '......XXX', '.......XX'],
    'book': ['..XXXXX..', '.XX...XX.', '.XX...XX.', '.....XX..', '....XX...', '...XX....', '...XX....', '.........', '...XX....'],
    'layers': ['....X....', '..XXXXX..', 'XXXXXXXXX', '..XXXXX..', '....X....', '.........', 'X.......X', '.XX...XX.', '...XXX...'],
    'close': ['XX.....XX', 'XXX...XXX', '.XXX.XXX.', '..XXXXX..', '...XXX...', '..XXXXX..', '.XXX.XXX.', 'XXX...XXX', 'XX.....XX'],
    'cube': ['....X....', '..XXXXX..', '.XX.X.XX.', 'X.X.X.X.X', 'X..XXX..X', 'X...X...X', '.X..X..X.', '..X.X.X..', '....X....'],
    'flat': ['XXXXXXXXX', 'X..X..X.X', 'X..X..X.X', 'XXXXXXXXX', 'X..X..X.X', 'X..X..X.X', 'XXXXXXXXX', 'X..X..X.X', 'XXXXXXXXX'],
    'rose': ['....X....', '...XXX...', '...XXX...', 'XXXXXXXXX', '.XXXXXXX.', '...XXX...', '...XXX...', '....X....', '.........'],
    'check': ['.........', '........X', '.......XX', 'X.....XX.', 'XX...XX..', '.XX.XX...', '..XXX....', '...X.....', '.........'],
    'up': ['.........', '.........', '....X....', '...XXX...', '..XXXXX..', '.XXXXXXX.', '.........', '.........', '.........'],
    'down': ['.........', '.........', '.........', '.XXXXXXX.', '..XXXXX..', '...XXX...', '....X....', '.........', '.........'],
    'left': ['.........', '.....X...', '....XX...', '...XXX...', '..XXXX...', '...XXX...', '....XX...', '.....X...', '.........'],
    'right': ['.........', '...X.....', '...XX....', '...XXX...', '...XXXX..', '...XXX...', '...XX....', '...X.....', '.........'],
    'pin': ['..XXXXX..', '.XXXXXXX.', 'XXX...XXX', 'XXX...XXX', 'XXX...XXX', '.XXXXXXX.', '..XXXXX..', '...XXX...', '....X....'],
    'flag': ['.X.......', '.XXXXX...', '.XXXXXXX.', '.XXXXXX..', '.XXXX....', '.X.......', '.X.......', '.X.......', 'XXX......'],
    'cog': ['....X....', '.X.XXX.X.', '..XXXXX..', '.XXX.XXX.', 'XXX...XXX', '.XXX.XXX.', '..XXXXX..', '.X.XXX.X.', '....X....'],
}
GLYPHS = list(GLYPH_BITS)


def glyph_sheet(n=11):
    img = Image.new('RGBA', (n * len(GLYPHS), n), (0, 0, 0, 0))
    px = img.load()
    for i, name in enumerate(GLYPHS):
        rows = GLYPH_BITS[name]
        assert len(rows) == 9 and all(len(r) == 9 for r in rows), name
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c == 'X':
                    px[i * n + x + 1, y + 1] = FILL
    return img


def sheet(n):
    """n is the cell size; the shape gets n - 2 pixels and a one pixel outline. The first icons are drawn with polygons and reduced, the last ones are pixel grids."""
    inner = n - 2
    names = list(PIXEL)
    total = len(ICONS) + len(names)
    img = Image.new('RGBA', (n * total, n), (0, 0, 0, 0))
    for i in range(total):
        if i < len(ICONS):
            big = Image.new('L', (inner * SS, inner * SS), 0)
            d = ImageDraw.Draw(big)
            ICONS[i](d, inner * SS)
            small = big.resize((inner, inner), Image.BOX)
            mask = [[small.getpixel((x, y)) >= 110 for x in range(inner)] for y in range(inner)]
        else:
            rows = PIXEL[names[i - len(ICONS)]][0 if inner == 7 else 1]
            assert len(rows) == inner and all(len(r) == inner for r in rows), (names[i - len(ICONS)], inner, [len(r) for r in rows])
            mask = [[rows[y][x] == '#' for x in range(inner)] for y in range(inner)]
        cell = Image.new('RGBA', (n, n), (0, 0, 0, 0))
        px = cell.load()
        for y in range(inner):
            for x in range(inner):
                if mask[y][x]:
                    px[x + 1, y + 1] = FILL
        # outline: every empty pixel that touches a filled one (8 neighbours)
        ref = [[(cell.getpixel((x, y))[3] > 0) for x in range(n)] for y in range(n)]
        for y in range(n):
            for x in range(n):
                if ref[y][x]:
                    continue
                if any(0 <= x + dx < n and 0 <= y + dy < n and ref[y + dy][x + dx] for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    px[x, y] = INK
        img.paste(cell, (i * n, 0))
    return img


NAMES = ['quest', 'area', 'town', 'castle', 'crypt', 'lair', 'dungeon', 'portal', 'camp', 'shrine', 'ruin', 'nemesis', 'death', 'bed', 'waypoint flag', 'player', 'edge arrow', 'ring', 'star', 'home',
         'pickaxe', 'sword', 'tree', 'gem', 'chest', 'anchor', 'cross', 'drop', 'heart'] + ['quest (not followed)', 'quest (ready)', 'vampire castle', 'werewolf den', 'hunter post', 'boss arena', 'Nemesis (low)', 'Nemesis (high)']


def gallery(small, big, ui):
    """One labelled sheet of every icon for docs/gallery: the 13 pixel map icons and the 7 pixel compass icons at 6x on the dark ground of the map, tinted as the game tints them."""
    from PIL import ImageFont
    z, cols = 6, 10
    cw, ch = 15 * z + 10, 15 * z + 9 * z + 40
    rows = (len(NAMES) + cols - 1) // cols
    img = Image.new('RGBA', (cols * cw + 10, rows * ch + 10 + 11 * 4 * z // 2 + 30), (30, 24, 34, 255))
    d = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    tints = {'death': (216, 208, 224), 'bed': (156, 203, 239), 'nemesis': (224, 53, 79), 'quest': (255, 216, 106), 'vampire castle': (224, 53, 79), 'werewolf den': (156, 203, 239), 'hunter post': (227, 173, 102)}
    for i, name in enumerate(NAMES):
        x, y = 10 + (i % cols) * cw, 10 + (i // cols) * ch
        t = tints.get(name, tints.get(name.split(' ')[0], (233, 217, 184)))
        for sheet, cell, oy in ((big, 15, 0), (small, 9, 15 * z + 6)):
            c = sheet.crop((i * cell, 0, (i + 1) * cell, cell)).resize((cell * z, cell * z), Image.NEAREST)
            px = c.load()
            for yy in range(c.height):
                for xx in range(c.width):
                    r, g, b, a = px[xx, yy]
                    if a and r > 200:
                        px[xx, yy] = (t[0], t[1], t[2], a)
            img.paste(c, (x, y + oy), c)
        d.text((x, y + 15 * z + 9 * z + 14), name, fill=(200, 190, 170, 255), font=font)
    gy = rows * ch + 24
    d.text((10, gy - 14), 'Buttons of the map screen (11 px cells)', fill=(200, 190, 170, 255), font=font)
    u = ui.resize((ui.width * z // 2, ui.height * z // 2), Image.NEAREST)
    img.paste(u, (10, gy), u)
    out = ROOT / 'docs' / 'gallery'
    out.mkdir(parents=True, exist_ok=True)
    img.convert('RGB').save(out / 'atlas-icons.png', optimize=True)


# the pictures of the map (tools/icon_sources/atlas, see its README): 16 pixel cells in this order = Atlas.A_* in Atlas.java
ART = ['quest_scroll', 'nemesis_mark', 'waypoint_flag', 'death_mark', 'player_arrow', 'locate_target', 'vampire_castle', 'werewolf_den', 'hunter_post', 'ruins', 'dungeon', 'town', 'cave', 'boss_skull', 'shrine',
       'cathedral', 'camp', 'mine', 'filter_funnel', 'legend_book', 'quest_list', 'layers', 'search_glass', 'compass_rose']


def art_sheet():
    img = Image.new('RGBA', (16 * len(ART), 16), (0, 0, 0, 0))
    for i, name in enumerate(ART):
        c = Image.open(ROOT / 'tools' / 'icon_sources' / 'atlas' / (name + '.png')).convert('RGBA')
        assert c.size == (16, 16), name
        img.paste(c, (i * 16, 0))
    return img


def glyph_small(small):
    """The compass sheet of the Skyrim style: the 9 px icons in pale white with a soft dark translucent shadow where the outline was, so a pictogram reads on snow and in a cave without a coloured frame."""
    img = small.copy()
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            red, g, b, a = px[x, y]
            if a == 0:
                continue
            px[x, y] = (242, 242, 242, 255) if red > 200 else (0, 0, 0, 120)
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    small, big = sheet(9), sheet(15)
    small.save(OUT / 'atlas_small.png', optimize=True)
    big.save(OUT / 'atlas_big.png', optimize=True)
    art_sheet().save(OUT / 'atlas_art.png', optimize=True)
    glyph_small(small).save(OUT / 'atlas_glyph.png', optimize=True)
    ui = glyph_sheet()
    ui.save(OUT / 'atlas_ui.png', optimize=True)
    prev = Image.new('RGBA', (big.width * 4, big.height * 4 + small.height * 4 + ui.height * 4 + 24), (30, 24, 34, 255))
    u4 = ui.resize((ui.width * 4, ui.height * 4), Image.NEAREST)
    prev.paste(u4, (0, big.height * 4 + small.height * 4 + 24), u4)
    prev.paste(big.resize((big.width * 4, big.height * 4), Image.NEAREST), (0, 0), big.resize((big.width * 4, big.height * 4), Image.NEAREST))
    sm = small.resize((small.width * 4, small.height * 4), Image.NEAREST)
    prev.paste(sm, (0, big.height * 4 + 12), sm)
    gallery(small, big, ui)
    p = ROOT / 'build'
    p.mkdir(exist_ok=True)
    prev.save(p / 'atlas_icons_preview.png')
    print('wrote', OUT / 'atlas_small.png', small.size, OUT / 'atlas_big.png', big.size)


if __name__ == '__main__':
    main()
