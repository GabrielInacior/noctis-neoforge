"""Ores, materials, upgrade templates and the gear ladder (docs/PROGRESSION.md).

Owns, for br.noctis.Ores and the ore blocks Foundry and Gehena register:
  * textures: ores drawn the vanilla way (specks stamped over the real host rock: stone and
    deepslate from the 26.1 client jar, netherrack and blackstone likewise, Gehena rock from our
    own textures), raw items, ingots, nuggets, gems, storage blocks and the four templates;
  * blockstates, models, item definitions, loot (silk touch and fortune like vanilla), tags;
  * Overworld and Nether ore features with NeoForge biome modifiers (Gehena ores live in
    tools/gehena_world.py, which runs later and keeps Gehena free of vanilla blocks);
  * recipes: smelting/blasting (recipe/smelting/), storage and nuggets (top level, shapeless),
    the smithing ladder and the template duplication (recipe/smithing/). It deletes the old
    shapeless tier upgrades so the smithing table is the only way up;
  * template loot: NeoForge global loot modifiers add a template roll to structure chests
    without touching the chest tables other generators own;
  * English names (en_us and pt_br, game text stays English).

python tools/ores.py            writes everything
python tools/ores.py --gallery  also writes docs/gallery/ores-0.3.png (needs the client jar)
"""
import io
import json
import random
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RAMPS, draw, rgb, ring, sheet  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
A = RES / 'assets/noctis'
D = RES / 'data/noctis'
W = D / 'worldgen'
TEX = A / 'textures'
MC_TAGS = RES / 'data/minecraft/tags'
C_TAGS = RES / 'data/c/tags'
JARS = [ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.0.19-beta-merged.jar',
        Path.home() / 'AppData/Roaming/PrismLauncher/libraries/com/mojang/minecraft/26.1/minecraft-26.1-client.jar']
JAR = next((zipfile.ZipFile(j) for j in JARS if j.is_file()), None)


def put(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(v, indent=2) + '\n', encoding='utf-8')


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def no(x):
    return x if ':' in x or x.startswith('#') else 'noctis:' + x


def mc(x):
    return x if ':' in x or x.startswith('#') else 'minecraft:' + x


# ==================================================================== the ladder
SETS = ['vesper', 'strigoi', 'lilin', 'draugr', 'frost', 'moonhowl', 'bloodmaw', 'thornhide',
        'dawn', 'gunwarden', 'arcanum', 'nightblade', 'bjorn']
PACT = {s: i // 4 for i, s in enumerate(SETS) if s != 'bjorn'}   # 0 vampire, 1 werewolf, 2 hunter
PACT['bjorn'] = 1                                       # the fifth werewolf line (index 12) is not in the fourth group of four
MINERAL = ['bloodstone', 'moonsteel', 'sunstone']       # clan mineral of each pact
TIERS = ['initiate_', '', 'ascendant_', 'exalted_', 'eternal_']
TIER_NAME = ['Initiate', 'Adept', 'Ascendant', 'Exalted', 'Eternal']
PARTS = ['helmet', 'chestplate', 'leggings', 'boots', 'blade']
TEMPLATES = ['pact', 'ascendant', 'exalted', 'eternal']  # template i lifts tier i to tier i + 1
ADDITION = [None, 'vermilion_ingot', 'gehenite_ingot', 'primordial_core']  # [0] is per pact

# ==================================================================== blocks and items
# id: (texture kind, host, speck style, ramp, loot drop, (min, max) count, fortune, tool)
ORES = {
    'bloodstone_ore':           ('stone', 'bloodstone', 'gem', 'bloodstone', (1, 1), True, 'iron'),
    'deepslate_bloodstone_ore': ('deepslate', 'bloodstone', 'gem', 'bloodstone', (1, 1), True, 'iron'),
    'moonsteel_ore':            ('stone', 'moonsteel', 'metal', 'raw_moonsteel', (1, 1), True, 'stone'),
    'deepslate_moonsteel_ore':  ('deepslate', 'moonsteel', 'metal', 'raw_moonsteel', (1, 1), True, 'stone'),
    'sunstone_ore':             ('stone', 'sunstone', 'gem', 'sunstone', (1, 1), True, 'iron'),
    'deepslate_sunstone_ore':   ('deepslate', 'sunstone', 'gem', 'sunstone', (1, 1), True, 'iron'),
    'silver_ore':               ('stone', 'silver', 'metal', 'raw_silver', (1, 1), True, 'stone'),
    'deepslate_silver_ore':     ('deepslate', 'silver', 'metal', 'raw_silver', (1, 1), True, 'stone'),
    'cinnabar_ore':             ('netherrack', 'cinnabar', 'crystal', 'cinnabar', (1, 2), True, 'stone'),
    'blackstone_cinnabar_ore':  ('blackstone', 'cinnabar', 'crystal', 'cinnabar', (1, 2), True, 'stone'),
    'gehenite_ore':             ('abyssal_slate', 'gehenite', 'debris', 'raw_gehenite', (1, 1), True, 'diamond'),
    'iolite_ore':               ('rimeslate', 'iolite', 'prism', 'iolite', (1, 1), True, 'iron'),
    'saltpetre_ore':            ('saltstone', 'saltpetre', 'crust', 'saltpetre', (2, 4), True, 'stone'),
    # Gehena house gems (registered by Gehena.java): redrawn in the abyssal slate they mostly sit in.
    'royal_garnet_ore':         ('abyssal_slate', 'garnet', 'gem', 'royal_garnet', (1, 1), True, 'iron'),
    'veil_silver_ore':          ('abyssal_slate', 'veil', 'shard', 'veil_silver', (1, 1), True, 'iron'),
    'cinder_opal_ore':          ('abyssal_slate', 'opal', 'gem', 'cinder_opal', (1, 1), True, 'iron'),
}
NEW_ORES = [k for k in ORES if k not in ('bloodstone_ore', 'moonsteel_ore', 'sunstone_ore',
                                          'royal_garnet_ore', 'veil_silver_ore', 'cinder_opal_ore')]
STORAGE = {  # block: (item it stores, texture style, tool tier)
    'bloodstone_block': ('bloodstone', 'gem', 'iron'), 'sunstone_block': ('sunstone', 'gem', 'iron'),
    'moonsteel_block': ('moonsteel', 'metal', 'stone'), 'raw_moonsteel_block': ('raw_moonsteel', 'raw', 'stone'),
    'silver_block': ('silver_ingot', 'metal', 'stone'), 'raw_silver_block': ('raw_silver', 'raw', 'stone'),
    'vermilion_block': ('vermilion_ingot', 'metal', 'iron'), 'gehenite_block': ('gehenite_ingot', 'metal', 'diamond'),
}
ITEMS = ['raw_moonsteel', 'moonsteel_nugget', 'raw_silver', 'silver_ingot', 'silver_nugget', 'cinnabar',
         'vermilion_ingot', 'iolite', 'saltpetre', 'raw_gehenite'] + [t + '_upgrade_template' for t in TEMPLATES]
XP = {'bloodstone_ore': 1.0, 'sunstone_ore': 1.0, 'moonsteel_ore': 0.7, 'silver_ore': 0.7, 'cinnabar_ore': 0.4,
      'gehenite_ore': 2.0, 'iolite_ore': 1.0, 'saltpetre_ore': 0.3}

NAMES = {
    'deepslate_bloodstone_ore': 'Deepslate Bloodstone Ore', 'deepslate_moonsteel_ore': 'Deepslate Moonsteel Ore',
    'deepslate_sunstone_ore': 'Deepslate Sunstone Ore', 'silver_ore': 'Silver Ore', 'deepslate_silver_ore': 'Deepslate Silver Ore',
    'cinnabar_ore': 'Cinnabar Ore', 'blackstone_cinnabar_ore': 'Blackstone Cinnabar Ore', 'gehenite_ore': 'Gehenite Ore',
    'iolite_ore': 'Iolite Ore', 'saltpetre_ore': 'Saltpetre Ore',
    'bloodstone_block': 'Block of Bloodstone', 'sunstone_block': 'Block of Sunstone', 'moonsteel_block': 'Block of Moonsteel',
    'raw_moonsteel_block': 'Block of Raw Moonsteel', 'silver_block': 'Block of Silver', 'raw_silver_block': 'Block of Raw Silver',
    'vermilion_block': 'Block of Vermilion', 'gehenite_block': 'Block of Gehenite',
    'raw_moonsteel': 'Raw Moonsteel', 'moonsteel_nugget': 'Moonsteel Nugget', 'raw_silver': 'Raw Silver',
    'silver_ingot': 'Silver Ingot', 'silver_nugget': 'Silver Nugget', 'cinnabar': 'Cinnabar', 'vermilion_ingot': 'Vermilion Ingot',
    'iolite': 'Iolite', 'saltpetre': 'Saltpetre', 'raw_gehenite': 'Raw Gehenite',
    'pact_upgrade_template': 'Pact Upgrade Template', 'ascendant_upgrade_template': 'Ascendant Upgrade Template',
    'exalted_upgrade_template': 'Exalted Upgrade Template', 'eternal_upgrade_template': 'Eternal Upgrade Template',
}
TEMPLATE_TEXT = {
    'pact': ('Initiate pact armor and blades', 'Bloodstone, Moonsteel or Sunstone',
             'Add an Initiate armor piece or blade', "Add your pact's mineral"),
    'ascendant': ('Adept pact armor and blades', 'Vermilion Ingot',
                  'Add an Adept armor piece or blade', 'Add a Vermilion Ingot'),
    'exalted': ('Ascendant pact armor and blades', 'Gehenite Ingot',
                'Add an Ascendant armor piece or blade', 'Add a Gehenite Ingot'),
    'eternal': ('Exalted pact armor and blades', 'Primordial Core',
                'Add an Exalted armor piece or blade', 'Add a Primordial Core'),
}

# ==================================================================== palettes
# Speck ramps, darkest to highlight (levels 1-5 of the stamps below).
SPECK = {
    'bloodstone': ['#4a0c1c', '#8c1830', '#c82c44', '#f0606a', '#ffc0b0'],
    'moonsteel':  ['#1a3462', '#2f629c', '#58a2d6', '#98daf4', '#eafcff'],
    'sunstone':   ['#6a300c', '#b05c14', '#e8962a', '#ffd056', '#fff8c4'],
    'silver':     ['#2e3446', '#6c7894', '#aab8d4', '#dce6f8', '#ffffff'],
    'cinnabar':   ['#4a0806', '#a01a0e', '#e2401c', '#ff7c40', '#ffd2a8'],
    'gehenite':   ['#1c0e26', '#5a3a78', '#8a68b0', '#bca2de', '#f0e4ff'],
    'iolite':     ['#1a1040', '#4a2ea0', '#7450e0', '#a88cff', '#ece0ff'],
    'saltpetre':  ['#3e2a12', '#8e6a34', '#d2b06a', '#f2dea0', '#fffbe8'],
    'garnet':     RAMPS['garnet'][1:],
    'veil':       RAMPS['veil'][1:],
    'opal':       RAMPS['opal'][1:],
}
GLINT = {'gehenite': ['#4a0a14', '#a8182c', '#ff4458']}  # crimson sparks inside gehenite chunks

# Speck shapes per style: clusters grown by a seeded random walk, then lit like vanilla ores
# (dark rim where the speck faces down or right, lit edge up and left, one glint near the top
# left, the rock shaded under it). (clusters, (min, max) cells, step directions, glints)
STYLE = {  # (clusters, (min, max) cells, metric (x, y, xy) that shapes each cluster, glints)
    'metal':   (7, (10, 16), (1, 1.3, .5), 2),
    'gem':     (8, (5, 9), (1, 1, -.6), 1),
    'crystal': (7, (7, 11), (1, 1, -.9), 2),
    'shard':   (7, (5, 8), (1, 1, 1.7), 1),
    'debris':  (6, (11, 16), (1, 1, 0), 2),
    'prism':   (7, (6, 9), (1.4, .3, 0), 1),
    'crust':   (7, (8, 12), (.3, 2, 0), 2),
}


# ==================================================================== host rock
def jar_png(path):
    return Image.open(io.BytesIO(JAR.read(path))).convert('RGBA') if JAR else None


def host(name):
    if name in ('stone', 'deepslate', 'netherrack', 'blackstone'):
        return jar_png(f'assets/minecraft/textures/block/{name}.png')
    return Image.open(TEX / 'block' / (name + '.png')).convert('RGBA').crop((0, 0, 16, 16))


def shade(c, f):
    return (round(c[0] * f), round(c[1] * f), round(c[2] * f), 255)


def specks(seed, style):
    """Grow the speck clusters of one ore: {(x, y): level 1-5 or 'r'} plus the shaded rock cells."""
    count, (lo, hi), steps, glints = STYLE[style]
    rng = random.Random(seed)
    cells, owner = {}, {}
    centres = []
    tries = 0
    while len(centres) < count and tries < 4000:
        tries += 1
        c = (rng.randint(1, 14), rng.randint(1, 14))
        if all((c[0] - x) ** 2 + (c[1] - y) ** 2 >= 20 for x, y in centres):
            centres.append(c)
    mx_, my_, mxy = STYLE[style][2]
    for i, (cx, cy) in enumerate(centres):
        blob = {(cx, cy)}
        size = rng.randint(lo, hi)
        while len(blob) < size:
            cand = {(x + dx, y + dy) for x, y in blob for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - blob
            cand = [q for q in cand if 0 <= q[0] < 16 and 0 <= q[1] < 16 and not any(
                owner.get((q[0] + a, q[1] + b), i) != i for a in (-1, 0, 1) for b in (-1, 0, 1))]
            if not cand:
                break
            score = lambda q: mx_ * (q[0] - cx) ** 2 + my_ * (q[1] - cy) ** 2 + mxy * (q[0] - cx) * (q[1] - cy) + rng.random() * 1.6
            blob.add(min(sorted(cand), key=score))
        for q in blob:
            owner[q] = i
        mx = sum(x for x, _ in blob) / len(blob)
        my = sum(y for _, y in blob) / len(blob)
        for x, y in blob:
            down, right = (x, y + 1) not in blob, (x + 1, y) not in blob
            up, left = (x, y - 1) not in blob, (x - 1, y) not in blob
            tilt = (x - mx) + (y - my)
            if down and right:
                lvl = 1
            elif down or right:
                lvl = 2 if tilt > 0 else 3
            elif up or left:
                lvl = 4
            else:
                lvl = 3
            cells[(x, y)] = lvl
        lit = sorted(blob, key=lambda q: (q[0] - mx) + (q[1] - my))
        for q in lit[:glints if len(blob) >= 4 else 0]:
            cells[q] = 5
        if style == 'debris' and len(blob) >= 6:
            cells[lit[len(lit) // 2]] = 'r'
    shadow = {(x + dx, y + dy) for (x, y) in cells for dx, dy in ((1, 0), (0, 1), (1, 1))} - set(cells)
    return cells, {q for q in shadow if 0 <= q[0] < 16 and 0 <= q[1] < 16}


def ore_texture(rock, speck, style):
    """Specks over the host rock. Second hosts (deepslate, blackstone) grow their own clusters,
    the way vanilla deepslate ores rearrange theirs."""
    base = host(rock)
    if base is None:
        return None
    im = base.copy()
    tones = [rgb(c) for c in SPECK[speck]]
    glint = rgb(GLINT.get(speck, SPECK[speck])[-1])
    second = rock in ('deepslate', 'blackstone')
    cells, shadow = specks(f'{speck}:{style}:{second}', style)
    for q in shadow:
        im.putpixel(q, shade(im.getpixel(q), .7))
    for q, lvl in cells.items():
        im.putpixel(q, glint if lvl == 'r' else tones[lvl - 1])
    return im


# ==================================================================== item sprites
# atelier.draw grids: 0 outline (relit), 1-5 first ramp, a-f second ramp, A-F third, '*' glint.
SPRITES = {
    'raw_silver': ("""
................
................
.....000........
....03450.......
...0345420000...
...034432034500.
..03443210345420
..0343210344331.
.03432103443210.
.0343221033210..
.022221100110...
..0111100.......
...00000........
................
................
................""", 'silver'),
    'raw_moonsteel': ("""
................
................
......0000......
....004554000...
...03455443300..
..0345444333320.
..034432233332..
.03442211223320.
.0344210012332..
.033221001233210
..0222100123220.
...01110002110..
....0000.0000...
................
................
................""", 'moon'),
    'raw_gehenite': ("""
................
................
.......000......
.....0034300....
....034e54300...
...03455433200..
..034443d322200.
..0344322221110.
.033432d2211100.
.0232221111e00..
..0221111000....
...00110000.....
.....000........
................
................
................""", 'violet', 'blood'),
    'silver_ingot': ("""
................
................
................
................
......00000.....
....00455540....
..0045555443300.
.0344444433320..
.033333333221100
.0222222222110..
..0011111111000.
....00000000....
................
................
................
................""", 'silver'),
    'vermilion_ingot': ("""
................
................
................
................
......00000.....
....00e5ee40....
..0045e5e443300.
.034444d4433320.
.0333333d321100.
.02222222d110...
..0011111111000.
....00000000....
................
................
................
................""", 'copper', 'gold'),
    'silver_nugget': ("""
................
................
................
................
................
................
.......000......
......04540.....
.....0444320....
.....0333210....
......02110.....
.......000......
................
................
................
................""", 'silver'),
    'moonsteel_nugget': ("""
................
................
................
................
................
................
.......000......
......0455......
.....04400......
.....0430.......
.....03320......
......0110......
.......00.......
................
................
................""", 'moon'),
    'cinnabar': ("""
................
................
.........00.....
........0450....
...00..04530....
..0450.04320.00.
..04530.0310.040
..043320030.0430
...03210.0..0320
.00.0310.00.020.
0450.020045.00..
04320.00.43200..
.03210..00310...
..0210...0110...
...00.....00....
................""", 'opal'),
    'iolite': ("""
................
................
.......00.......
......0450......
.....045530.....
....04555330....
....04554320....
...0455543320...
...0445443320...
...0344433220...
....03433220....
....03332210....
.....032210.....
......0210......
.......00.......
................""", 'violet'),
    'saltpetre': ("""
................
................
................
................
.......00.......
......0450......
...00.0440.00...
..0450.00.0540..
.0455400.045430.
.044330.0444330.
..033200.033220.
.0.0210.0.0210..
0450.0..0450.0..
04430..044330...
.0220...02200...
..00.....00.....""", 'ivory'),
}
def ingot_grid(band=None):
    """A cast ingot seen from above and in front, light from the top left. band: a column of
    second-ramp inlay across the front face (vermilion's gold seam)."""
    g = [['.'] * 16 for _ in range(16)]
    def fill(y, x0, x1, k):
        for x in range(x0, x1 + 1):
            g[y][x] = k
    fill(5, 7, 12, '5'); fill(6, 5, 12, '4'); fill(7, 3, 12, '4')
    g[6][6] = '5'; g[7][4] = '5'
    fill(8, 2, 12, '3'); fill(9, 2, 12, '3'); fill(10, 2, 12, '2'); fill(11, 3, 11, '1')
    for y, xs in ((5, (13,)), (6, (13,)), (7, (13, 14)), (8, (13, 14)), (9, (13, 14)), (10, (13,)), (11, (12,))):
        for x in xs:
            g[y][x] = '2' if y < 8 else '1'
    g[8][3] = '4'; g[9][12] = '2'
    if band:
        for y in range(5, 12):
            x = band - (y - 5) // 2 if y < 8 else band - 1
            if g[y][x] != '.':
                g[y][x] = 'e' if y < 8 else 'd' if y < 10 else 'c'
    return ring([''.join(r) for r in g], corners=True)


NUGGET = [
    '................', '................', '................', '................',
    '................', '................', '.......000......', '.....0045400....',
    '....04454320....', '....03443210....', '.....0322100....', '......00000.....',
    '................', '................', '................', '................']
RAW_MOONSTEEL = [
    '................', '................', '................', '......000.......',
    '....0034400.....', '...034554300....', '..0345344432000.', '..0344033332440.',
    '.03443003322530.', '.0343200333320..', '.02332100222210.', '..0221100111100.',
    '...00110.0000...', '.....00.........', '................', '................']
CINNABAR = [
    '................', '................', '.........00.....', '........0450....',
    '...00..04530....', '..0450.04320.00.', '..04530.0310.040', '..043320030.0430',
    '...03210.0..0320', '.00.0310.00.020.', '0450.020045.00..', '04320.00.43200..',
    '.03210..00310...', '..0210...0110...', '...00.....00....', '................']
for _g in (NUGGET, RAW_MOONSTEEL, CINNABAR):
    assert len(_g) == 16 and all(len(r) == 16 for r in _g)
VERMILION = ['#2a0604', '#6c120a', '#b0240e', '#e2401c', '#ff7a44', '#ffc8a0']
SPRITES.update({
    'silver_ingot': (ingot_grid(), 'silver'),
    'vermilion_ingot': (ingot_grid(band=9), VERMILION, 'gold'),
    'silver_nugget': (NUGGET, 'silver'),
    'moonsteel_nugget': (NUGGET, 'moon'),
    'raw_moonsteel': (RAW_MOONSTEEL, 'moon'),
    'cinnabar': (CINNABAR, VERMILION),
})


TEMPLATE_RAMPS = {  # plate, sigil, frame
    'pact': ('pewter', 'crimson', 'iron'),
    'ascendant': ('rust', 'opal', 'brass'),
    'exalted': ('obsid', 'violet', 'pewter'),
    'eternal': ('sable', 'gold', 'gold'),
}
TEMPLATE_PLATE = """
................
................
...0000000000...
..0BAAAAAAAAB0..
..0A33333333A0..
..0A32222221A0..
..0A32222221A0..
..0A32222221A0..
..0A32222221A0..
..0A32222221A0..
..0A32222221A0..
..0A31111111A0..
..0BAAAAAAAAB0..
...0000000000...
................
................"""
SIGILS = {  # 16x16 overlays painted on the plate; '~' keeps the plate
    'pact': [
        '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~',
        '~~~~~~~ee~~~~~~~', '~~~~~~ebbe~~~~~~', '~~~~~~~ee~~~~~~~', '~~~~~~~~~~~~~~~~',
        '~~~~dd~~~~ee~~~~', '~~~dccd~~ebbe~~~', '~~~~dd~~~~ee~~~~', '~~~~~~~~~~~~~~~~',
        '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~'],
    'ascendant': [
        '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~',
        '~~~~~~~e~~~~~~~~', '~~~~~~~de~~~~~~~', '~~~~~~edd~~~~~~~', '~~~~~~dcde~~~~~~',
        '~~~~~edccd~~~~~~', '~~~~~dcccd~~~~~~', '~~~~~~dbd~~~~~~~', '~~~~~~~~~~~~~~~~',
        '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~'],
    'exalted': [
        '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~',
        '~~~~~~~ee~~~~~~~', '~~~~~~e~~e~~~~~~', '~~~~~edccde~~~~~', '~~~~~e~cbc~e~~~~',
        '~~~~~edccde~~~~~', '~~~~~~e~~e~~~~~~', '~~~~~~~ee~~~~~~~', '~~~~~~~~~~~~~~~~',
        '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~'],
    'eternal': [
        '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~',
        '~~~~~~eeee~~~~~~', '~~~~~e2112e~~~~~', '~~~~~e1001d~~~~~', '~~~~~e1001d~~~~~',
        '~~~~~e2112d~~~~~', '~~~~~~dddd~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~',
        '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~', '~~~~~~~~~~~~~~~~'],
}


def template_sprite(t):
    plate, sigil, frame = TEMPLATE_RAMPS[t]
    rows = [list(r) for r in TEMPLATE_PLATE.strip('\n').split('\n')]
    over = SIGILS[t]
    assert len(over) == 16 and all(len(r) == 16 for r in over), t
    for y in range(16):
        for x in range(16):
            if over[y][x] != '~':
                rows[y][x] = over[y][x]
    # corner rivets of the frame ramp
    for x, y in [(4, 4), (11, 4), (4, 11), (11, 11)]:
        if rows[y][x] in '0123':
            rows[y][x] = 'E'
    return draw([''.join(r) for r in rows], plate, sigil, frame)


# ==================================================================== storage blocks
def storage_texture(kind, ramp_name, seed):
    r = [rgb(c) for c in RAMPS[ramp_name]] if isinstance(ramp_name, str) else [rgb(c) for c in ramp_name]
    rng = random.Random(seed)
    im = Image.new('RGBA', (16, 16))
    if kind == 'metal':  # bevelled plate, brushed rows, rivets: the iron_block convention
        for y in range(16):
            for x in range(16):
                edge = x in (0, 15) or y in (0, 15)
                lit = (y == 1 and 0 < x < 15) or (x == 1 and 0 < y < 15)
                dark = (y == 14 and 0 < x < 15) or (x == 14 and 0 < y < 15)
                c = r[1] if edge else r[5] if lit else r[2] if dark else r[4 if (y // 2) % 3 == 0 else 3]
                if not (edge or lit or dark) and rng.random() < .12:
                    c = r[3] if c == r[4] else r[4]
                im.putpixel((x, y), c)
        for x, y in [(3, 3), (12, 3), (3, 12), (12, 12)]:
            im.putpixel((x, y), r[5])
            im.putpixel((x + 1, y + 1), r[2])
    elif kind == 'gem':  # faceted panes with diagonal light, the diamond_block convention
        for y in range(16):
            for x in range(16):
                edge = x in (0, 15) or y in (0, 15)
                c = r[1] if edge else r[3]
                if not edge:
                    d = (x + y) % 8
                    if d in (0, 1):
                        c = r[4]
                    if d == 0 and 3 < x < 12:
                        c = r[5]
                    if x == 14 or y == 14:
                        c = r[2]
                    if x == 1 or y == 1:
                        c = r[4]
                im.putpixel((x, y), c)
        for x, y in [(4, 4), (11, 11)]:
            im.putpixel((x, y), r[5])
    else:  # raw: lumps packed together, the raw_iron_block convention
        seeds = [(rng.uniform(0, 16), rng.uniform(0, 16)) for _ in range(9)]
        for y in range(16):
            for x in range(16):
                ds = sorted(((min(abs(x - sx), 16 - abs(x - sx)) ** 2 + min(abs(y - sy), 16 - abs(y - sy)) ** 2) ** .5, i)
                            for i, (sx, sy) in enumerate(seeds))
                gap = ds[1][0] - ds[0][0]
                sx, sy = seeds[ds[0][1]]
                ux, uy = (x - sx), (y - sy)
                lvl = 3 - (ux + uy) * .35 - ds[0][0] * .15
                if gap < .8:
                    lvl = 1
                im.putpixel((x, y), r[max(1, min(4, round(lvl)))])
    return im


STORAGE_RAMP = {
    'bloodstone_block': 'crimson', 'sunstone_block': 'sun', 'moonsteel_block': 'moon', 'raw_moonsteel_block': 'moon',
    'silver_block': 'silver', 'raw_silver_block': 'silver', 'vermilion_block': ['#2a0604', '#6a140a', '#a82a12', '#d84a1c', '#f47a3a', '#ffbe86'],
    'gehenite_block': ['#0e0814', '#24142e', '#3a2450', '#56386e', '#7a5a96', '#ac92c8'],
}


# ==================================================================== writers
def write_textures():
    if JAR is None:
        print('ores: Minecraft 26.1 jar not found, ore textures left as they are')
    for ore, (rock, speck, style, *_rest) in ORES.items():
        im = ore_texture(rock, speck, style)
        if im is not None:
            im.save(TEX / 'block' / (ore + '.png'))
    for block, (_, kind, _) in STORAGE.items():
        storage_texture(kind, STORAGE_RAMP[block], block).save(TEX / 'block' / (block + '.png'))
    for item, (grid, *ramps) in SPRITES.items():
        draw(grid, *ramps).save(TEX / 'item' / (item + '.png'))
    for t in TEMPLATES:
        template_sprite(t).save(TEX / 'item' / (t + '_upgrade_template.png'))


def write_models():
    for b in list(ORES) + list(STORAGE):
        put(A / 'blockstates' / (b + '.json'), {'variants': {'': {'model': no('block/' + b)}}})
        put(A / 'models/block' / (b + '.json'), {'parent': 'minecraft:block/cube_all', 'textures': {'all': no('block/' + b)}})
        put(A / 'items' / (b + '.json'), {'model': {'type': 'minecraft:model', 'model': no('block/' + b)}})
    for i in ITEMS:
        put(A / 'models/item' / (i + '.json'), {'parent': 'minecraft:item/generated', 'textures': {'layer0': no('item/' + i)}})
        put(A / 'items' / (i + '.json'), {'model': {'type': 'minecraft:model', 'model': no('item/' + i)}})


SILK = {'condition': 'minecraft:match_tool',
        'predicate': {'predicates': {'minecraft:enchantments': [{'enchantments': 'minecraft:silk_touch', 'levels': {'min': 1}}]}}}


def ore_loot(ore, drop, counts, fortune):
    fns = []
    if counts != (1, 1):
        fns.append({'function': 'minecraft:set_count', 'add': False,
                    'count': {'type': 'minecraft:uniform', 'min': float(counts[0]), 'max': float(counts[1])}})
    if fortune:
        fns.append({'enchantment': 'minecraft:fortune', 'formula': 'minecraft:ore_drops', 'function': 'minecraft:apply_bonus'})
    fns.append({'function': 'minecraft:explosion_decay'})
    return {'type': 'minecraft:block', 'pools': [{'bonus_rolls': 0.0, 'rolls': 1.0, 'entries': [{
        'type': 'minecraft:alternatives', 'children': [
            {'type': 'minecraft:item', 'conditions': [SILK], 'name': no(ore)},
            {'type': 'minecraft:item', 'functions': fns, 'name': no(drop)}]}]}],
        'random_sequence': no('blocks/' + ore)}


def write_loot():
    for ore, (_r, _s, _st, drop, counts, fortune, _t) in ORES.items():
        put(D / 'loot_table/blocks' / (ore + '.json'), ore_loot(ore, drop, counts, fortune))
    for b in STORAGE:
        put(D / 'loot_table/blocks' / (b + '.json'), {'type': 'minecraft:block', 'pools': [{
            'bonus_rolls': 0.0, 'rolls': 1.0, 'conditions': [{'condition': 'minecraft:survives_explosion'}],
            'entries': [{'type': 'minecraft:item', 'name': no(b)}]}], 'random_sequence': no('blocks/' + b)})


def merge_tag(path, values):
    v = read(path) if path.exists() else {'replace': False, 'values': []}
    v['values'] = list(dict.fromkeys(v['values'] + values))
    put(path, v)


def write_tags():
    blocks = list(ORES) + list(STORAGE)
    merge_tag(MC_TAGS / 'block/mineable/pickaxe.json', [no(b) for b in blocks])
    tool = {b: v[6] for b, v in ORES.items()} | {b: v[2] for b, v in STORAGE.items()}
    for level in ('stone', 'iron', 'diamond'):
        p = MC_TAGS / f'block/needs_{level}_tool.json'
        want = [no(b) for b, t in tool.items() if t == level]
        v = read(p) if p.exists() else {'replace': False, 'values': []}
        # an ore belongs to one tier only
        v['values'] = [x for x in v['values'] if x[7:] not in tool or tool[x[7:]] == level]
        v['values'] = list(dict.fromkeys(v['values'] + want))
        put(p, v)
    merge_tag(MC_TAGS / 'block/beacon_base_blocks.json', [no(b) for b, v in STORAGE.items() if v[1] != 'raw'])
    merge_tag(MC_TAGS / 'item/beacon_payment_items.json', [no('silver_ingot'), no('gehenite_ingot')])
    merge_tag(MC_TAGS / 'item/piglin_loved.json', [no('vermilion_ingot'), no('vermilion_block')])
    # conventional tags
    family = {'bloodstone': ['bloodstone_ore', 'deepslate_bloodstone_ore'], 'moonsteel': ['moonsteel_ore', 'deepslate_moonsteel_ore'],
              'sunstone': ['sunstone_ore', 'deepslate_sunstone_ore'], 'silver': ['silver_ore', 'deepslate_silver_ore'],
              'cinnabar': ['cinnabar_ore', 'blackstone_cinnabar_ore'], 'gehenite': ['gehenite_ore'], 'iolite': ['iolite_ore'],
              'saltpetre': ['saltpetre_ore'], 'garnet': ['royal_garnet_ore'], 'veil_silver': ['veil_silver_ore'], 'opal': ['cinder_opal_ore']}
    for kind in ('block', 'item'):
        for name, ores in family.items():
            put(C_TAGS / kind / 'ores' / (name + '.json'), {'replace': False, 'values': [no(o) for o in ores]})
        merge_tag(C_TAGS / kind / 'ores.json', ['#c:ores/' + n for n in family])
        for ground, ores in {'stone': ['bloodstone_ore', 'moonsteel_ore', 'sunstone_ore', 'silver_ore'],
                             'deepslate': ['deepslate_bloodstone_ore', 'deepslate_moonsteel_ore', 'deepslate_sunstone_ore', 'deepslate_silver_ore'],
                             'netherrack': ['cinnabar_ore']}.items():
            merge_tag(C_TAGS / kind / 'ores_in_ground' / (ground + '.json'), [no(o) for o in ores])
        for b, (stored, style, _) in STORAGE.items():
            name = b.replace('_block', '')
            put(C_TAGS / kind / 'storage_blocks' / (name + '.json'), {'replace': False, 'values': [no(b)]})
            merge_tag(C_TAGS / kind / 'storage_blocks.json', ['#c:storage_blocks/' + name])
    items = C_TAGS / 'item'
    for name, vals in {'ingots/silver': ['silver_ingot'], 'ingots/moonsteel': ['moonsteel'], 'ingots/vermilion': ['vermilion_ingot'],
                       'ingots/gehenite': ['gehenite_ingot'], 'nuggets/silver': ['silver_nugget'], 'nuggets/moonsteel': ['moonsteel_nugget'],
                       'raw_materials/silver': ['raw_silver'], 'raw_materials/moonsteel': ['raw_moonsteel'],
                       'raw_materials/gehenite': ['raw_gehenite'], 'gems/bloodstone': ['bloodstone'], 'gems/sunstone': ['sunstone'],
                       'gems/cinnabar': ['cinnabar'], 'gems/iolite': ['iolite'], 'dusts/saltpetre': ['saltpetre']}.items():
        put(items / (name + '.json'), {'replace': False, 'values': [no(v) for v in vals]})
        merge_tag(items / (name.split('/')[0] + '.json'), ['#c:' + name])
    put(D / 'tags/item/pact_minerals.json', {'replace': False, 'values': [no(m) for m in MINERAL]})
    put(D / 'tags/item/gehena_gems.json', {'replace': False, 'values': [no(x) for x in (
        'royal_garnet', 'veil_silver', 'cinder_opal', 'iolite', 'saltpetre', 'hemolite', 'umbral_quartz')]})


# ---------------------------------------------------------------- recipes
REC = D / 'recipe'


def shapeless(id, ingredients, count=1, name=None, category='misc'):
    put(REC / ((name or id) + '.json'), {'type': 'minecraft:crafting_shapeless', 'category': category,
                                         'ingredients': [no(x) if x.startswith('#') or ':' in x or x in OURS else mc(x) for x in ingredients],
                                         'result': {'id': ing(id), 'count': count}})


OURS = set(ITEMS) | set(ORES) | set(STORAGE) | set(MINERAL) | {'gehenite_ingot', 'primordial_core', 'eclipse_shard', 'ichor',
                                                                 'silver_shot', 'silver_brand', 'abyssal_slate', 'veil_silver', 'royal_garnet', 'cinder_opal'}


def ing(x):
    return x if x.startswith('#') or ':' in x else no(x) if x in OURS else mc(x)


def write_recipes():
    sub = REC / 'smithing'
    smelt = REC / 'smelting'
    for d in (sub, smelt):
        for p in d.glob('*.json'):
            p.unlink()
    # smelting and blasting: raw metals, gems from silk-touched ores, every ore block
    cook = {'raw_moonsteel': 'moonsteel', 'raw_silver': 'silver_ingot', 'raw_gehenite': 'gehenite_ingot'}
    for ore, v in ORES.items():
        drop = v[3]
        cook[ore] = cook.get(drop, drop)
    for src, out in cook.items():
        base = src.replace('deepslate_', '').replace('blackstone_', '')
        xp = XP.get(base[4:] + '_ore' if base.startswith('raw_') else base, 0.7)
        for kind, time in (('smelting', 200), ('blasting', 100)):
            put(smelt / f'{out}_from_{kind}_{src}.json', {'type': 'minecraft:' + kind, 'category': 'misc', 'cookingtime': time,
                                                          'experience': xp, 'group': out, 'ingredient': ing(src),
                                                          'result': {'id': ing(out)}})
    # storage and nuggets
    for b, (stored, _, _) in STORAGE.items():
        shapeless(b, [stored] * 9, 1, category='building')
        shapeless(stored, [b], 9, name=f'{stored}_from_{b}')
    for nug, ingot in (('silver_nugget', 'silver_ingot'), ('moonsteel_nugget', 'moonsteel')):
        shapeless(nug, [ingot], 9, name=f'{nug}_from_{ingot}')
        shapeless(ingot, [nug] * 9, 1, name=f'{ingot}_from_nuggets')
    # Nether and Gehena materials, and what silver and saltpetre are good for
    shapeless('vermilion_ingot', ['cinnabar'] * 4 + ['gold_ingot'])
    shapeless('gunpowder', ['saltpetre', 'saltpetre', '#minecraft:coals'], 3, name='gunpowder_from_saltpetre')
    shapeless('silver_shot', ['silver_nugget', 'silver_nugget', 'gunpowder'], 8, name='silver_shot_from_silver')
    shapeless('silver_brand', ['iron_sword', 'silver_ingot', 'silver_ingot'], 1, name='silver_brand_from_silver', category='equipment')
    # templates: one from scratch for the pact, duplication for all four (the netherite pattern)
    put(sub / 'pact_upgrade_template.json', shaped('pact_upgrade_template', ['MDM', 'MCM', 'MMM'],
                                                   M='#noctis:pact_minerals', D='diamond', C='cobbled_deepslate'))
    dup = {'pact': ([' M ', 'MTM', ' C '], '#noctis:pact_minerals', 'cobbled_deepslate'),
           'ascendant': (['MTM', 'MCM', 'MMM'], 'cinnabar', 'blackstone'),
           'exalted': (['MTM', 'MCM', 'MMM'], '#noctis:gehena_gems', 'abyssal_slate'),
           'eternal': (['MTM', 'MCM', 'MMM'], 'eclipse_shard', 'gehenite_ingot')}
    for t, (pattern, m, c) in dup.items():
        put(sub / f'{t}_upgrade_template_duplicate.json',
            shaped(t + '_upgrade_template', pattern, 2, M=m, T=t + '_upgrade_template', C=c))
    # the ladder
    removed = 0
    for s in SETS:
        for tier in range(1, 5):
            for part in PARTS:
                if part == 'blade' and not (A / 'items' / (TIERS[0] + s + '_blade.json')).exists():
                    continue        # a blade family that tools/arsenal.py has not registered yet (the Bjornheim greataxes)
                id = TIERS[tier] + s + '_' + part
                old = REC / (id + '.json')
                if old.exists():
                    old.unlink()
                    removed += 1
                add = MINERAL[PACT[s]] if tier == 1 else ADDITION[tier - 1]
                put(sub / (id + '.json'), {'type': 'minecraft:smithing_transform',
                                           'template': no(TEMPLATES[tier - 1] + '_upgrade_template'),
                                           'base': no(TIERS[tier - 1] + s + '_' + part), 'addition': no(add),
                                           'result': {'id': no(id)}})
    return removed


def shaped(result, pattern, count=1, **key):
    return {'type': 'minecraft:crafting_shaped', 'category': 'misc', 'key': {k: ing(v) for k, v in key.items()},
            'pattern': pattern, 'result': {'id': no(result), 'count': count}}


# ---------------------------------------------------------------- worldgen (Overworld and Nether)
def ore_feature(targets, size, discard=0.0):
    return {'type': 'minecraft:ore', 'config': {'discard_chance_on_air_exposure': discard, 'size': size, 'targets': [
        {'state': {'Name': no(b)}, 'target': t} for t, b in targets]}}


STONE = {'predicate_type': 'minecraft:tag_match', 'tag': 'minecraft:stone_ore_replaceables'}
DEEP = {'predicate_type': 'minecraft:tag_match', 'tag': 'minecraft:deepslate_ore_replaceables'}
RACK = {'predicate_type': 'minecraft:block_match', 'block': 'minecraft:netherrack'}
BLACK = {'predicate_type': 'minecraft:block_match', 'block': 'minecraft:blackstone'}


def height(kind, lo, hi):
    return {'type': 'minecraft:height_range', 'height': {'type': 'minecraft:' + kind, 'min_inclusive': lo, 'max_inclusive': hi}}


def ab(y):
    return {'absolute': y}


# placed feature: (configured, count, height, biomes)
OVERWORLD = {
    'ore_silver':            ('silver', 8, height('trapezoid', ab(-56), ab(56)), '#minecraft:is_overworld'),
    'ore_bloodstone_buried': ('bloodstone_small', 4, height('trapezoid', ab(-64), ab(16)), '#minecraft:is_overworld'),
    'ore_bloodstone':        ('bloodstone', 10, height('uniform', ab(-24), ab(72)), '#noctis:has_ore/bloodstone'),
    'ore_moonsteel_buried':  ('moonsteel_small', 4, height('trapezoid', ab(-64), ab(16)), '#minecraft:is_overworld'),
    'ore_moonsteel':         ('moonsteel', 12, height('trapezoid', ab(-16), ab(192)), '#noctis:has_ore/moonsteel'),
    'ore_sunstone_buried':   ('sunstone_small', 4, height('trapezoid', ab(-64), ab(16)), '#minecraft:is_overworld'),
    'ore_sunstone':          ('sunstone', 10, height('uniform', ab(0), ab(80)), '#noctis:has_ore/sunstone'),
    'ore_cinnabar':          ('cinnabar', 12, height('uniform', {'above_bottom': 10}, {'below_top': 10}), '#minecraft:is_nether'),
    'ore_cinnabar_deltas':   ('cinnabar_small', 16, height('uniform', {'above_bottom': 10}, {'below_top': 10}), '#noctis:has_ore/cinnabar_rich'),
}
CONFIGURED = {
    'silver': ([(STONE, 'silver_ore'), (DEEP, 'deepslate_silver_ore')], 9, 0.0),
    'bloodstone': ([(STONE, 'bloodstone_ore'), (DEEP, 'deepslate_bloodstone_ore')], 7, 0.2),
    'bloodstone_small': ([(STONE, 'bloodstone_ore'), (DEEP, 'deepslate_bloodstone_ore')], 5, 0.5),
    'moonsteel': ([(STONE, 'moonsteel_ore'), (DEEP, 'deepslate_moonsteel_ore')], 9, 0.0),
    'moonsteel_small': ([(STONE, 'moonsteel_ore'), (DEEP, 'deepslate_moonsteel_ore')], 5, 0.0),
    'sunstone': ([(STONE, 'sunstone_ore'), (DEEP, 'deepslate_sunstone_ore')], 7, 0.2),
    'sunstone_small': ([(STONE, 'sunstone_ore'), (DEEP, 'deepslate_sunstone_ore')], 5, 0.5),
    'cinnabar': ([(RACK, 'cinnabar_ore'), (BLACK, 'blackstone_cinnabar_ore')], 8, 0.0),
    'cinnabar_small': ([(RACK, 'cinnabar_ore'), (BLACK, 'blackstone_cinnabar_ore')], 6, 0.0),
}
BIOME_TAGS = {
    'bloodstone': ['minecraft:dark_forest', 'minecraft:pale_garden', 'minecraft:swamp', 'minecraft:mangrove_swamp',
                   'minecraft:deep_dark'],
    'moonsteel': ['#minecraft:is_taiga', '#minecraft:is_mountain', 'minecraft:snowy_plains', 'minecraft:ice_spikes',
                  'minecraft:windswept_hills', 'minecraft:windswept_gravelly_hills', 'minecraft:windswept_forest'],
    'sunstone': ['minecraft:plains', 'minecraft:sunflower_plains', 'minecraft:meadow', '#minecraft:is_savanna',
                 '#minecraft:is_badlands', 'minecraft:desert'],
    'cinnabar_rich': ['minecraft:basalt_deltas', 'minecraft:soul_sand_valley'],
}


def write_worldgen():
    for k, (targets, size, discard) in CONFIGURED.items():
        put(W / 'configured_feature' / f'ore_{k}.json', ore_feature(targets, size, discard))
    for k, (cf, count, h, biomes) in OVERWORLD.items():
        put(W / 'placed_feature' / f'{k}.json', {'feature': no('ore_' + cf), 'placement': [
            {'type': 'minecraft:count', 'count': count}, {'type': 'minecraft:in_square'}, h, {'type': 'minecraft:biome'}]})
        put(D / 'neoforge/biome_modifier' / f'{k}.json', {'type': 'neoforge:add_features', 'biomes': biomes,
                                                          'features': no(k), 'step': 'underground_ores'})
    for k, values in BIOME_TAGS.items():
        put(D / 'tags/worldgen/biome/has_ore' / f'{k}.json', {'replace': False, 'values': [
            v if v.startswith('#') else {'id': v, 'required': False} for v in values]})
    # The Limiar biomes keep their own three features; they gain the deepslate twins.
    for m in MINERAL:
        put(W / 'configured_feature' / f'{m}_ore.json', ore_feature([(STONE, m + '_ore'), (DEEP, 'deepslate_' + m + '_ore')], 7))


# ---------------------------------------------------------------- template loot
CHESTS = {
    # template: [(chance %, [loot tables])]
    'pact': [(40, ['noctis:chests/' + c for c in (
        'arcanum_observatory', 'bloodmaw_camp', 'dawn_chapel', 'dawn_undercroft', 'draugr_barrow', 'frost_lair', 'frost_longhouse',
        'gunwarden_armory', 'lantern_hospice', 'lilin_spire', 'moonhowl_den', 'nightblade_hideout', 'strigoi_crypt',
        'thornhide_grove', 'velvet_caravan', 'vesper_crypt', 'vesper_manor', 'witchfinder_pyre', 'winter_moot')]
              + ['noctis:' + c for c in ('blood_cathedral', 'capela', 'circulo', 'ember_bastion', 'fang_hold', 'hunter_village',
                                         'scarlet_belfry', 'vesper_city', 'winter_lodge')])],
    'ascendant': [(50, ['noctis:chests/hunters_last_stand', 'noctis:chests/vesper_blood_shrine', 'noctis:chests/vharn_citadel',
                        'minecraft:chests/bastion_treasure']),
                  (12, ['minecraft:chests/bastion_other', 'minecraft:chests/bastion_bridge', 'minecraft:chests/bastion_hoglin_stable',
                        'minecraft:chests/nether_bridge'])],
    'exalted': [(45, ['noctis:chests/' + c for c in ('ashen_warren', 'cinder_palace', 'ivory_keep', 'penitent_monastery',
                                                      'seraph_gate', 'sunken_cathedral', 'thorn_court')]
                 + ['noctis:thorn_court', 'noctis:ivory_keep', 'noctis:cinder_palace']),
                (25, ['noctis:chests/nyx_sanctum', 'noctis:chests/void_observatory', 'minecraft:chests/end_city_treasure'])],
    'eternal': [(15, ['noctis:chests/seraph_gate'])],
}


def write_template_loot():
    entries = []
    folder = D / 'loot_modifiers'
    for p in folder.glob('*_template*.json'):
        p.unlink()
    for t, groups in CHESTS.items():
        for chance, tables in groups:
            missing = [x for x in tables if x.startswith('noctis:') and not (D / 'loot_table' / (x[7:] + '.json')).exists()]
            assert not missing, missing
            name = f'{t}_template_{chance}'
            put(D / 'loot_table/templates' / (name + '.json'), {'type': 'minecraft:chest', 'pools': [{
                'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [
                    {'type': 'minecraft:item', 'name': no(t + '_upgrade_template'), 'weight': chance},
                    {'type': 'minecraft:empty', 'weight': 100 - chance}]}], 'random_sequence': no('templates/' + name)})
            put(folder / (name + '.json'), {'type': 'neoforge:add_table', 'table': no('templates/' + name), 'conditions': [
                {'condition': 'minecraft:any_of', 'terms': [{'condition': 'neoforge:loot_table_id', 'loot_table_id': x} for x in tables]}]})
            entries.append(no(name))
    p = RES / 'data/neoforge/loot_modifiers/global_loot_modifiers.json'
    v = read(p) if p.exists() else {'replace': False, 'entries': []}
    v['entries'] = [e for e in v['entries'] if '_template_' not in e] + entries
    put(p, v)


# ---------------------------------------------------------------- names
def write_lang():
    for loc in ('en_us', 'pt_br'):
        p = A / 'lang' / (loc + '.json')
        lang = read(p)
        for k, v in NAMES.items():
            lang[('item.noctis.' if k in ITEMS else 'block.noctis.') + k] = v
        for t, texts in TEMPLATE_TEXT.items():
            for part, text in zip(('applies_to', 'ingredients', 'base_slot_description', 'additions_slot_description'), texts):
                lang[f'item.noctis.smithing_template.{t}.{part}'] = text
        p.write_text(json.dumps(lang, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


# ---------------------------------------------------------------- gallery
def gallery(path):
    """Every ore, material and template beside its vanilla counterpart, at 1x and 8x, and the ladder."""
    def ours(kind, n):
        return Image.open(TEX / kind / (n + '.png')).convert('RGBA').crop((0, 0, 16, 16))

    def van(kind, n):
        return jar_png(f'assets/minecraft/textures/{kind}/{n}.png').crop((0, 0, 16, 16))

    rows = [
        ('Overworld', [('block', 'stone', 'v'), ('block', 'silver_ore', 'o'), ('block', 'bloodstone_ore', 'o'), ('block', 'moonsteel_ore', 'o'),
                       ('block', 'sunstone_ore', 'o'), ('block', 'iron_ore', 'v'), ('block', 'diamond_ore', 'v')]),
        ('Deepslate', [('block', 'deepslate', 'v'), ('block', 'deepslate_silver_ore', 'o'), ('block', 'deepslate_bloodstone_ore', 'o'),
                       ('block', 'deepslate_moonsteel_ore', 'o'), ('block', 'deepslate_sunstone_ore', 'o'), ('block', 'deepslate_iron_ore', 'v'),
                       ('block', 'deepslate_diamond_ore', 'v')]),
        ('Nether', [('block', 'netherrack', 'v'), ('block', 'cinnabar_ore', 'o'), ('block', 'nether_quartz_ore', 'v'),
                    ('block', 'blackstone', 'v'), ('block', 'blackstone_cinnabar_ore', 'o'), ('block', 'gilded_blackstone', 'v'),
                    ('block', 'ancient_debris_side', 'v')]),
        ('Gehena', [('block', 'abyssal_slate', 'o'), ('block', 'gehenite_ore', 'o'), ('block', 'royal_garnet_ore', 'o'),
                    ('block', 'veil_silver_ore', 'o'), ('block', 'cinder_opal_ore', 'o'), ('block', 'iolite_ore', 'o'),
                    ('block', 'saltpetre_ore', 'o')]),
        ('Raw and ingots', [('item', 'raw_silver', 'o'), ('item', 'silver_ingot', 'o'), ('item', 'silver_nugget', 'o'),
                            ('item', 'raw_moonsteel', 'o'), ('item', 'moonsteel', 'o'), ('item', 'moonsteel_nugget', 'o'),
                            ('item', 'raw_iron', 'v'), ('item', 'iron_ingot', 'v'), ('item', 'iron_nugget', 'v')]),
        ('Gems and alloys', [('item', 'bloodstone', 'o'), ('item', 'sunstone', 'o'), ('item', 'cinnabar', 'o'), ('item', 'vermilion_ingot', 'o'),
                             ('item', 'raw_gehenite', 'o'), ('item', 'gehenite_ingot', 'o'), ('item', 'iolite', 'o'), ('item', 'saltpetre', 'o'),
                             ('item', 'quartz', 'v'), ('item', 'netherite_scrap', 'v')]),
        ('Templates', [('item', t + '_upgrade_template', 'o') for t in TEMPLATES] + [('item', 'netherite_upgrade_smithing_template', 'v')]),
        ('Storage', [('block', b, 'o') for b in STORAGE] + [('block', 'iron_block', 'v'), ('block', 'raw_iron_block', 'v')]),
    ]
    S, cell, left = 6, 6 * 16 + 30, 150
    width = left + 10 * cell + 40
    ladder_h = 230
    out = Image.new('RGBA', (width, 40 + len(rows) * (cell + 22) + ladder_h), (34, 30, 38, 255))
    d = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype('arial.ttf', 14)
        small = ImageFont.truetype('arial.ttf', 11)
    except OSError:
        font = small = ImageFont.load_default()
    d.text((12, 10), 'Noctis 0.3 ores, materials and templates. Orange frame: Noctis. Grey frame: vanilla 26.1 for comparison. 1x beside 6x.',
           fill=(230, 220, 210), font=font)
    y = 40
    for title, items in rows:
        d.text((12, y + 40), title, fill=(240, 200, 150), font=font)
        for i, (kind, name, who) in enumerate(items):
            im = ours(kind, name) if who == 'o' else van(kind, name)
            x = left + i * cell
            d.rectangle((x - 3, y - 3, x + 16 * S + 2, y + 16 * S + 2), outline=(230, 140, 40) if who == 'o' else (140, 140, 140), width=2)
            out.alpha_composite(im.resize((16 * S, 16 * S), Image.NEAREST), (x, y))
            out.alpha_composite(im, (x + 16 * S + 6, y + 16 * S - 16))
            d.text((x - 2, y + 16 * S + 5), name.replace('_upgrade_template', ' tpl').replace('_', ' ')[:18], fill=(200, 200, 200), font=small)
        y += cell + 22
    # the ladder
    steps = [('Initiate', 'crafting table', 'iron piece + clan mineral', None),
             ('Adept', 'pact_upgrade_template', 'Bloodstone / Moonsteel / Sunstone', 'bloodstone'),
             ('Ascendant', 'ascendant_upgrade_template', 'Vermilion Ingot (Nether cinnabar)', 'vermilion_ingot'),
             ('Exalted', 'exalted_upgrade_template', 'Gehenite Ingot (Gehena)', 'gehenite_ingot'),
             ('Eternal', 'eternal_upgrade_template', 'Primordial Core (Hollow Seraph)', 'primordial_core')]
    d.text((12, y + 4), 'Gear ladder: every step after Initiate is a smithing-table upgrade that keeps runes and enchantments.',
           fill=(240, 200, 150), font=font)
    bx = 20
    for i, (name, tpl, add, item) in enumerate(steps):
        x = bx + i * ((width - 40) // 5)
        gear = ours('item', ('' if i == 1 else ['initiate_', '', 'ascendant_', 'exalted_', 'eternal_'][i]) + 'vesper_chestplate')
        out.alpha_composite(gear.resize((64, 64), Image.NEAREST), (x + 40, y + 40))
        d.text((x + 40, y + 110), name, fill=(240, 230, 220), font=font)
        if i:
            out.alpha_composite(ours('item', tpl).resize((32, 32), Image.NEAREST), (x - 40, y + 130))
            out.alpha_composite(ours('item', item).resize((32, 32), Image.NEAREST), (x - 4, y + 130))
            d.text((x - 60, y + 70), '->', fill=(230, 140, 40), font=font)
            d.text((x - 50, y + 170), add, fill=(190, 190, 190), font=small)
        else:
            d.text((x + 10, y + 170), add, fill=(190, 190, 190), font=small)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.save(path)


def main():
    write_textures()
    write_models()
    write_loot()
    write_tags()
    removed = write_recipes()
    write_worldgen()
    write_template_loot()
    write_lang()
    print(f'ores: {len(ORES)} ores, {len(STORAGE)} storage blocks, {len(ITEMS)} items, '
          f'{len(SETS) * 4 * len(PARTS)} smithing upgrades ({removed} old shapeless upgrades removed)')
    if '--gallery' in sys.argv and JAR:
        gallery(ROOT / 'docs/gallery/ores-0.3.png')
    if '--sheet' in sys.argv:
        ims = [Image.open(TEX / 'block' / (o + '.png')) for o in ORES] + [Image.open(TEX / 'block' / (b + '.png')) for b in STORAGE] \
            + [Image.open(TEX / 'item' / (i + '.png')) for i in ITEMS]
        sheet(ims, sys.argv[sys.argv.index('--sheet') + 1], columns=8)


if __name__ == '__main__':
    main()
