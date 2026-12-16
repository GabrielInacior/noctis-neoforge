"""Roof block family for the thirteen bloodlines, plus the reworked tent pieces.

Per line (src/main/java/br/noctis/Rooftop.java registers the same ids):
  <line>_shingle           full block, offset courses with overlap shadows
  <line>_shingle_stairs    stepped roof stairs: lit tile faces, shadowed butts (no uvlock: courses follow the ridge)
  <line>_shingle_slab
  <line>_eave_stairs       stairs with an up-turned scalloped drip edge that overhangs the wall
  <line>_ridge_cap         ridge crest running along x (facing north/south) or z (east/west)
  <line>_ridge_half        one half of a two-wide ridge; `facing` is the outer edge
  <line>_ridge_end         ridge terminal with an up-swept finial, the end points to `facing`
  <line>_finial            tall spike for gable peaks and hip apexes
  <line>_weathervane       pole with a silhouette vane
  <line>_eave_bracket      carved corbel under an eave, projecting toward `facing`
  <line>_gutter            open trough along an eave, on the `facing` side

It also rewrites the Vesper, Frostfang and Dawnwatch tent_roof, tent_ridge and tent_pole models
(canvas awnings with eight steps, scalloped fringe, lashed rafters and a finial) and the frost_tiles
texture. Run after tools/decor.py and tools/joinery.py (those write the tent pieces this overrides).

    python tools/rooftop.py            write textures, models, states, items, recipes, loot, lang, tags
    python tools/rooftop.py --review   also write docs/gallery/roofs-0.3.png (blocks at 8x next to vanilla)
"""
import json
import random
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bjorn_decor as BJ

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
A = RES / 'assets/noctis'
D = RES / 'data/noctis'
TEX = A / 'textures/block'
SCR = Path(tempfile.gettempdir()) / 'noctis-scratch'


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(x * (1 - t) + y * t) for x, y in zip(a, b))


def ramp(*cols):
    return [rgb(c) for c in cols]


# ------------------------------------------------------------------ line data
# style: slate, plate, tin, shake, lash, thatch, scale, lacquer.  crest: roof ridge ornament.
# finial: silhouette of the gable-peak spike.  vane: weathervane silhouette.  trim: 'iron', 'wood', 'copper', 'ceramic'.
LINES = {
    'vesper': dict(clan=1, name='House Vesper', mat='Crimson-Edged Slate', style='slate', crest='fleur', finial='spire', vane='bat', trim='iron',
                   body=ramp('#14131a', '#23222b', '#343440', '#484855', '#62626f', '#85859a'),
                   accent=ramp('#2a0a12', '#4a121f', '#741a2b', '#a02a3c', '#c8505c', '#f08a8a'),
                   trimr=ramp('#0c0a10', '#19161f', '#2a2631', '#403b49', '#5e5868', '#8a8494'), gem='#d9505e',
                   recipe=(['deepslate_tiles', 'red_dye'], 4)),
    'strigoi': dict(clan=1, name='Strigoi Brood', mat='Mossy Slate', style='slate', crest='spike', finial='spire', vane='crow', trim='iron',
                    body=ramp('#0f140f', '#1a2119', '#29332a', '#3a4739', '#506050', '#738672'),
                    accent=ramp('#0f2210', '#1d3f1a', '#2f6a28', '#4d9638', '#80c05a', '#b8e890'),
                    trimr=ramp('#0d110d', '#1b211b', '#2d352d', '#434d43', '#5f6b5f', '#889488'), gem='#9cff5a',
                    recipe=(['deepslate_tiles', 'moss_block'], 4)),
    'lilin': dict(clan=1, name='Lilin Coven', mat='Violet Slate', style='slate', crest='fleur', finial='crescent', vane='crescent', trim='iron',
                  body=ramp('#120a20', '#1f1334', '#31204e', '#47306f', '#62468f', '#8868b6'),
                  accent=ramp('#2a0f4a', '#4a1f80', '#6c34b4', '#9558e2', '#c18cff', '#ecd4ff'),
                  trimr=ramp('#0f0a18', '#1c1428', '#2e2342', '#473a63', '#665a86', '#9488b4'), gem='#b76bff',
                  recipe=(['deepslate_tiles', 'purple_dye'], 4)),
    'draugr': dict(clan=1, name='Draugr Host', mat='Rusted Plate', style='plate', crest='spike', finial='spike', vane='crow', trim='iron',
                   body=ramp('#17110e', '#2a1f19', '#40302a', '#5a4237', '#7b5a48', '#a37e66'),
                   accent=ramp('#2a0f07', '#52200e', '#803818', '#b05a2a', '#d88446', '#f5b980'),
                   trimr=ramp('#0d0c10', '#1d1b22', '#322f39', '#4a4653', '#696475', '#948ea1'), gem='#ff6a2a',
                   recipe=(['deepslate_tiles', 'iron_nugget'], 4)),
    'frost': dict(clan=2, name='Frostfang', mat='Frosted Shingle', style='shake', crest='roll', finial='horns', vane='wolf', trim='wood',
                  body=ramp('#2a211b', '#45362b', '#614c3c', '#806652', '#a08670', '#c2a78c'),
                  accent=ramp('#7d8ba0', '#a8b8cc', '#cfdcea', '#eaf3fa', '#f8fcff', '#ffffff'),
                  trimr=ramp('#120d0a', '#241912', '#3a2a1e', '#533d2c', '#73553d', '#977a58'), gem='#7fe0ff',
                  recipe=(['spruce_planks', 'snowball'], 4)),
    'moonhowl': dict(clan=2, name='Moonhowl Pack', mat='Moonslate', style='slate', crest='roll', finial='crescent', vane='wolf', trim='iron',
                     body=ramp('#222838', '#363e54', '#4f5a76', '#6e7b9b', '#93a1c0', '#c4d0ea'),
                     accent=ramp('#2c3858', '#46567e', '#6479a8', '#8ea4d4', '#bcd0f6', '#eef4ff'),
                     trimr=ramp('#141826', '#252b3e', '#3b4560', '#56627f', '#7b88a6', '#aab6d2'), gem='#dfe6ff',
                     recipe=(['tuff_bricks', 'quartz'], 4)),
    'bloodmaw': dict(clan=2, name='Bloodmaw Ravagers', mat='Lashed Plank', style='lash', crest='tusk', finial='horns', vane='wolf', trim='wood',
                     body=ramp('#1a0f0a', '#33190f', '#52301c', '#76492b', '#9a6a42', '#c28e5e'),
                     accent=ramp('#2a1612', '#4e2a20', '#7a4638', '#a46a54', '#d09878', '#ecc8a8'),
                     trimr=ramp('#1b120c', '#32211a', '#4d3526', '#6c4c36', '#8e6a4c', '#b49470'), gem='#ff8a2a',
                     recipe=(['spruce_planks', 'bone'], 4)),
    'thornhide': dict(clan=2, name='Thornhide Circle', mat='Living Thatch', style='thatch', crest='roll', finial='thorn', vane='leaf', trim='wood',
                      body=ramp('#2a2310', '#4a3e1c', '#6e5e2c', '#968240', '#bfa65a', '#e0cd88'),
                      accent=ramp('#0d1609', '#1b2e12', '#2d4a1b', '#436a26', '#638e35', '#94ba55'),
                      trimr=ramp('#160f09', '#2c1f13', '#47321e', '#62472b', '#80613d', '#a5845a'), gem='#7dff4a',
                      recipe=(['hay_block', 'dark_oak_planks'], 4)),
    'dawn': dict(clan=3, name='Dawn Order', mat='Verdigris Tile', style='scale', crest='ball', finial='sun', vane='sun', trim='copper',
                 body=ramp('#0e2a26', '#1a4a40', '#2b7160', '#48a085', '#7ccfae', '#c4f0dc'),
                 accent=ramp('#6e6a66', '#a9a39c', '#d4cfc6', '#ece8e0', '#fbf9f2', '#ffffff'),
                 trimr=ramp('#2a0f07', '#52200e', '#803818', '#b05a2a', '#d88446', '#f5b980'), gem='#ffe07a',
                 recipe=(['oxidized_cut_copper', 'white_terracotta'], 4)),
    'gunwarden': dict(clan=3, name='Gunwardens', mat='Riveted Tin', style='tin', crest='none', finial='rod', vane='arrow', trim='iron',
                      body=ramp('#22252b', '#3d424b', '#5f6672', '#8a93a2', '#b6bfcc', '#e2e8f0'),
                      accent=ramp('#2a1a08', '#4e3412', '#7a5420', '#a67a32', '#cfa652', '#f2d88e'),
                      trimr=ramp('#2a1a08', '#4e3412', '#7a5420', '#a67a32', '#cfa652', '#f2d88e'), gem='#ffb35a',
                      recipe=(['iron_ingot', 'copper_ingot'], 4)),
    'arcanum': dict(clan=3, name='Arcanum', mat='Glazed Tile', style='scale', crest='fleur', finial='orb', vane='star', trim='ceramic',
                    body=ramp('#05221f', '#0b413d', '#126c64', '#1f9a8e', '#44c8b4', '#9ef0dc'),
                    accent=ramp('#3c2207', '#6d4311', '#a86c1a', '#dd9d2a', '#f7d257', '#fff8be'),
                    trimr=ramp('#3c2207', '#6d4311', '#a86c1a', '#dd9d2a', '#f7d257', '#fff8be'), gem='#4affe8',
                    recipe=(['cyan_terracotta', 'prismarine_shard'], 4)),
    'nightblade': dict(clan=3, name='Nightblades', mat='Lacquer Tile', style='lacquer', crest='fin', finial='fin', vane='crow', trim='iron',
                       body=ramp('#0d0b16', '#171428', '#241f42', '#352f63', '#4d4590', '#7a72c4'),
                       accent=ramp('#2a060c', '#560c18', '#821424', '#b0182a', '#d84458', '#f08a94'),
                       trimr=ramp('#0a0910', '#16141f', '#262234', '#3a3550', '#575078', '#8279a8'), gem='#6a5cff',
                       recipe=(['polished_blackstone_bricks', 'black_dye'], 4)),
    'bjorn': dict(clan=2, name='Bjornheim Hold', mat='Rune-carved Shingle', style='stave', crest='prow', finial='prow', vane='raven', trim='carved',
                  body=ramp(*BJ.OAK), accent=ramp(*BJ.WOAD), trimr=ramp(*BJ.OAK), gem='#ffa94a',
                  recipe=(['dark_oak_planks', 'lapis_lazuli'], 4)),
}
# Tent pieces live under joinery's three lines: (fabric, shine, edge, timber, bark)
TENTS = {'vesper': ('#5a0a20', '#c0243e', '#e6ae56', '#28101a', '#602430'),
         'frost': ('#24405d', '#508799', '#eee4c8', '#291e1c', '#75543f'),
         'dawn': ('#674219', '#c68331', '#fbe6a5', '#362115', '#895937')}


def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=True))


# ------------------------------------------------------------------ texture painters
# All painters draw the "wall" orientation: row 0 is the high side of the roof, row 15 the eave.
class Pix:
    def __init__(self, w=16, h=16):
        self.im = Image.new('RGBA', (w, h), (0, 0, 0, 255))
        self.w, self.h = w, h

    def put(self, x, y, c):
        self.im.putpixel((x % self.w, y % self.h), tuple(c) + (255,))

    def get(self, x, y):
        return self.im.getpixel((x % self.w, y % self.h))[:3]


def tone(r, i):
    return r[max(0, min(len(r) - 1, i))]


def paint_slate(spec, rng):
    """Four courses of 4 rows. Each tile: shadow row under the course above, two body rows, a lit butt edge."""
    p = Pix()
    body, acc = spec['body'], spec['accent']
    name = spec['name']
    accent_tiles = {(1, 1)} if name == 'House Vesper' else set()
    shadow = 1
    for c in range(4):
        off = 0 if c % 2 == 0 else 4
        tones = [rng.choice([2, 2, 3, 3, 4]) for _ in range(2)]
        for y4 in range(4):
            y = c * 4 + y4
            for x in range(16):
                tx = (x - off) % 16
                k, lx = tx // 8, tx % 8
                t = tones[k]
                r = body
                if (c, k) in accent_tiles:
                    r, t = acc, 2
                if y4 == 0:
                    col = tone(r, t - 1)
                elif y4 == 3:
                    col = tone(r, t + 1)
                else:
                    col = tone(r, t + (1 if (y4 == 1 and lx in (2, 3, 4)) else 0))
                if name == 'House Vesper' and c == 3 and y4 == 3 and k == 0:
                    col = tone(acc, 1) if 0 < lx < 7 else tone(r, t)        # crimson edge course
                if lx == 0 and y4 > 0:
                    col = tone(r, max(1, t - 2))
                if rng.random() < .05 and 0 < y4 < 3:
                    col = tone(r, t + rng.choice([-1, 1]))
                p.put(x, y, col)
        cx = (off + tones[0] * 3 + c * 5) % 16                          # chipped corner
        p.put(cx, c * 4 + 2, tone(body, 1))
    if name == 'Strigoi Brood':
        moss(p, rng, acc, 14)
    if name == 'Moonhowl Pack':
        for _ in range(5):
            p.put(rng.randrange(16), rng.randrange(4) * 4 + 3, tone(acc, 5))
    if name == 'Lilin Coven':
        for _ in range(4):
            p.put(rng.randrange(16), rng.randrange(4) * 4 + 1, tone(acc, 4))
    return p


def moss(p, rng, ramp_, n):
    for _ in range(n):
        x, c = rng.randrange(16), rng.randrange(4)
        for j in range(rng.choice([1, 2, 2, 3])):
            p.put(x + j, c * 4, tone(ramp_, rng.choice([1, 2, 2, 3])))
            if rng.random() < .5:
                p.put(x + j, c * 4 + 1, tone(ramp_, 1))


def paint_plate(spec, rng):
    """Draugr: riveted iron plates 8x8 with rust streaks. Gunwarden: standing-seam tin with brass rivets."""
    p = Pix()
    body, acc = spec['body'], spec['accent']
    if spec['style'] == 'plate':
        for c in range(2):
            off = 0 if c == 0 else 4
            for y8 in range(8):
                y = c * 8 + y8
                for x in range(16):
                    tx = (x - off) % 16
                    lx = tx % 8
                    k = tx // 8
                    t = 2 + (1 if (c + k) % 2 else 0)
                    col = tone(body, t)
                    if y8 == 0:
                        col = tone(body, t - 2)
                    elif y8 == 1:
                        col = tone(body, t + 2)
                    elif y8 == 7:
                        col = tone(body, t - 1)
                    if lx == 0:
                        col = tone(body, 0)
                    elif lx == 1 and 1 < y8 < 7:
                        col = tone(body, t + 1)
                    elif lx == 7 and y8 > 1:
                        col = tone(body, t - 1)
                    p.put(x, y, col)
                # rivets
            for k in range(2):
                for rx, ry in ((2, 3), (5, 3), (2, 6), (5, 6)):
                    X, Y = (off + k * 8 + rx), c * 8 + ry
                    p.put(X, Y, tone(body, 5))
                    p.put(X + 1, Y, tone(body, 1))
                    p.put(X, Y + 1, tone(body, 1))
        for _ in range(6):          # rust streaks running down from a seam
            x, y = rng.randrange(16), rng.choice([2, 3, 10, 11])
            for j in range(rng.randrange(3, 6)):
                p.put(x, y + j, tone(acc, 2 if j < 3 else 1))
            p.put(x, y, tone(acc, 3))
        for _ in range(7):
            p.put(rng.randrange(16), rng.randrange(16), tone(acc, rng.choice([1, 2, 2])))
    else:
        for y in range(16):
            lap = y % 8
            for x in range(16):
                off = 0 if y < 8 else 4
                lx = (x - off) % 8
                col = tone(body, (2, 2, 3, 3, 2, 2, 1, 1)[lx])
                if lx == 0:
                    col = tone(body, 4)
                elif lx == 7:
                    col = tone(body, 0)
                if lap == 0:
                    col = tone(body, 0)
                elif lap == 1:
                    col = tone(body, 4)
                elif lap == 7:
                    col = tone(body, 1)
                p.put(x, y, col)
        for y in (2, 10):
            for x in (1, 5, 9, 13):
                p.put(x + (0 if y < 8 else 2), y, tone(acc, 4))
                p.put(x + (0 if y < 8 else 2), y + 1, tone(acc, 1))
        for _ in range(14):
            p.put(rng.randrange(16), rng.randrange(16), tone(body, rng.choice([2, 2, 4])))
    return p


def paint_shake(spec, rng):
    """Frostfang: split wooden shakes of uneven width with snow caught on the upper edge of each course."""
    p = Pix()
    body, snow = spec['body'], spec['accent']
    for c in range(4):
        widths, tot = [], 0
        while tot < 16:
            w = min(rng.choice([4, 5, 6]), 16 - tot)
            if 16 - tot - w in (1, 2, 3):
                w = 16 - tot
            widths.append(w)
            tot += w
        x = (c * 3) % 16
        for w in widths:
            t = rng.choice([1, 2, 2, 3])
            for lx in range(w):
                for y4 in range(4):
                    y = c * 4 + y4
                    col = tone(body, t + (1 if lx % 3 == 1 else 0) - (1 if lx % 3 == 2 and y4 == 2 else 0))
                    if y4 == 0:
                        col = tone(body, t - 1)
                    if y4 == 3:
                        col = tone(body, t + 1)
                    if lx == 0:
                        col = tone(body, 0)
                    p.put(x + lx, y, col)
            x += w
        x = (c * 3) % 16
        for w in widths:                           # snow caught on the upper edge of each shake, ragged and uneven
            h = rng.choice([0, 0, 1, 2]) if c in (0, 2) else rng.choice([0, 0, 0, 1])
            for lx in range(w):
                hh = h - (1 if lx in (0, w - 1) and h else 0)
                for j in range(hh):
                    p.put(x + lx, c * 4 + j, tone(snow, 4 if j == 0 else 3))
                if hh:
                    p.put(x + lx, c * 4 + hh, tone(snow, 0) if False else mix(tone(body, 2), tone(snow, 1), .5))
            x += w
    return p


def paint_lash(spec, rng):
    """Bloodmaw: heavy planks, bone-coloured rawhide lashings and a stretched hide patch."""
    p = Pix()
    body, hide = spec['body'], spec['accent']
    for c in range(4):
        cut = (c * 7 + 3) % 16
        for y4 in range(4):
            y = c * 4 + y4
            for x in range(16):
                t = 2 + ((x - cut) % 16 > 8)
                col = tone(body, t + (1 if y4 == 1 else 0))
                if y4 == 0:
                    col = tone(body, t - 2)
                elif y4 == 3:
                    col = tone(body, t - 1)
                if (x - cut) % 16 == 0:
                    col = tone(body, 0)
                if rng.random() < .12:
                    col = tone(body, t + rng.choice([-1, 1]))
                p.put(x, y, col)
    for x0 in (3, 11):                            # lashings
        for y in range(16):
            for dx in range(2):
                bone = (y + dx) % 4 < 2
                p.put(x0 + dx, y, rgb('#d9c8a0') if bone else rgb('#9a8660'))
            p.put(x0 + 2, y, tone(body, 0))
        for y in (0, 4, 8, 12):
            p.put(x0, y + 1, rgb('#f4e8c8'))
    for y in range(9, 13):                         # hide patch
        for x in range(5, 11):
            edge = y in (9, 12) or x in (5, 10)
            col = tone(hide, 1 if edge else rng.choice([2, 3, 3, 4]))
            p.put(x, y, col)
    p.put(7, 10, tone(hide, 5))
    return p


def paint_thatch(spec, rng):
    """Thornhide: living thatch. Bundled straw runs, dark cord bindings, moss and a few small blooms."""
    p = Pix()
    straw, green = spec['body'], spec['accent']
    for x in range(16):
        y = rng.randrange(3)
        t = rng.choice([2, 3, 3, 4])
        while y < 16:
            run = rng.randrange(3, 7)
            for j in range(run):
                col = tone(straw, t - (1 if j == 0 else 0) + (1 if j == run - 1 and rng.random() < .5 else 0))
                p.put(x, y + j, col)
            y += run
            t = max(1, min(5, t + rng.choice([-1, 0, 1])))
            if y < 16:
                p.put(x, y, tone(straw, 1))
                y += 1
    for y in (5, 13):                               # cord bindings
        for x in range(16):
            p.put(x, y, rgb('#2a1a0e') if x % 4 else rgb('#4a3018'))
            p.put(x, y + 1, tone(straw, 1) if x % 2 else rgb('#3a2412'))
    for _ in range(24):
        x, y = rng.randrange(16), rng.randrange(16)
        if y in (5, 6, 13, 14):
            continue
        p.put(x, y, tone(green, rng.choice([1, 2, 3, 3, 4])))
    for x, y in ((3, 9), (12, 2)):
        p.put(x, y, rgb('#ffe9a8'))
        p.put(x + 1, y, rgb('#f2c14b'))
    return p


SCALE = [8, 8, 8, 6, 4, 2]


def paint_scale(spec, rng):
    """Dawn and Arcanum glazed scale tiles; Nightblade lacquer tiles with crimson cord."""
    p = Pix()
    body, acc = spec['body'], spec['accent']
    name = spec['name']
    for y in range(16):
        for x in range(16):
            p.put(x, y, tone(body, 0))
    for band in (3, 2, 1, 0):                       # lower courses first: the course above overlaps them
        off = 0 if band % 2 == 0 else 4
        for k in range(2):
            x0 = off + k * 8
            white = (name == 'Dawn Order' and (band, k) in ((1, 1), (3, 0)))
            r = acc if white else body
            t = 3 if white else rng.choice([2, 3, 3])
            if name == 'Nightblades':
                t = rng.choice([2, 2, 3])
            for dy, w in enumerate(SCALE):
                for dx in range(w):
                    x = x0 + 4 - w // 2 + dx
                    y = band * 4 + dy
                    edge = dx == 0 or dx == w - 1 or dy == len(SCALE) - 1 or w < 8 and dx in (1, w - 2) and dy > 3
                    if name == 'Nightblades':
                        col = tone(r, t - (1 if dy < 2 else 0))
                        if edge and dy >= 3:
                            col = tone(acc, 2) if band % 2 == 0 and dy >= 5 else tone(r, 0)
                        elif edge:
                            col = tone(r, 1)
                        elif dx in (2, 3) and 1 < dy < 5:
                            col = tone(r, t + 2)
                        elif dx in (4, 5) and dy == 3:
                            col = tone(r, t + 1)
                    else:
                        col = tone(r, t - (1 if dy < 2 else 0) + (1 if dx < 3 and dy in (2, 3) else 0))
                        if edge:
                            col = tone(r, t - 2) if dy < 5 else tone(r, 1)
                        elif dy == len(SCALE) - 2 or (dy == 3 and dx > 5):
                            col = tone(r, t + 1) if name == 'Arcanum' else tone(r, t - 1)
                    p.put(x, y, col)
            # specular glint on the glazed ones
            if name in ('Arcanum', 'Dawn Order') and (band + k) % 3 != 1:
                p.put(x0 + 2, band * 4 + 2, tone(r, 5))
                p.put(x0 + 3, band * 4 + 2, tone(r, 4))
            if name == 'Arcanum':
                p.put(x0 + 4, band * 4 + 5, tone(acc, 4))
    for x in range(16):                              # ridge-side shadow so courses never read as flat
        for y in (0,):
            c = p.get(x, y)
            p.put(x, y, mix(c, (0, 0, 0), .25))
    return p


def paint_stave(spec, rng):
    """Bjornheim Hold: stave-church oak shingles with a woad course (tools/bjorn_decor.py)."""
    p = Pix()
    p.im = BJ.roof_shingle()
    return p


PAINT = {'stave': paint_stave, 'slate': paint_slate, 'plate': paint_plate, 'tin': paint_plate, 'shake': paint_shake, 'lash': paint_lash,
         'thatch': paint_thatch, 'scale': paint_scale, 'lacquer': paint_scale}


def paint_butt(spec, rng):
    """Riser faces. Rows 0-7 and 8-15 are two 8-row bands: lit butt edge, then shadow under the overhang."""
    p = Pix()
    body = spec['body']
    style = spec['style']
    for band in range(2):
        off = 4 * band
        tones = [rng.choice([2, 3, 3]) for _ in range(3)]
        for y8 in range(8):
            y = band * 8 + y8
            for x in range(16):
                tx = (x + off) % 16
                k, lx = tx // 8, tx % 8
                t = tones[k]
                if y8 == 0:
                    col = tone(body, t + 1)
                elif y8 == 1:
                    col = tone(body, t)
                elif y8 in (2, 3):
                    col = tone(body, max(1, t - 2))
                else:
                    col = tone(body, max(1, t - 1))
                if lx == 0 and y8 > 0:
                    col = tone(body, 0)
                if style == 'thatch' and y8 > 1:
                    col = tone(body, 1 + (x + band) % 2 - (y8 > 4)) if (x * 3 + y8) % 4 else tone(body, 3)
                if style == 'lash' and x in (3, 4, 11, 12) and y8 < 7:
                    col = rgb('#d9c8a0') if (y8 + x) % 3 else rgb('#9a8660')
                if style == 'scale' or style == 'lacquer':
                    if y8 == 0:
                        col = tone(body, t + 1)
                    if y8 in (2, 3):
                        col = tone(spec['accent'] if style == 'lacquer' and y8 == 2 else body, 2 if style == 'lacquer' else t - 1)
                if rng.random() < .06 and y8 > 1:
                    col = tone(body, 0)
                p.put(x, y, col)
    if style == 'shake':
        snow = spec['accent']
        for x in range(16):
            if rng.random() < .5:
                p.put(x, 0, tone(snow, 3))
                p.put(x, 8, tone(snow, 3))
    if style == 'slate' and spec['name'] == 'House Vesper':
        for x in range(0, 16, 1):
            if (x // 4) % 3 == 1:
                p.put(x, 0, tone(spec['accent'], 3))
                p.put(x, 1, tone(spec['accent'], 2))
    return p


def top_of(p):
    """Tile faces on stair steps: texture u runs up the slope (x), v along the ridge (z)."""
    t = Pix()
    for x in range(16):
        for z in range(16):
            t.put(x, z, p.get(z, 15 - x))
    return t


def paint_trim(spec, rng):
    r = spec['trimr']
    kind = spec['trim']
    p = Pix()
    for y in range(16):
        for x in range(16):
            if kind == 'wood':
                t = (1, 2, 3, 3, 2, 3, 4, 2)[(y + (x // 8) * 3) % 8]
                if (x * 5 + y // 4) % 11 == 0:
                    t += 1
                if y % 4 == 0:
                    t = 0
                col = tone(r, t)
            elif kind == 'iron':
                col = tone(r, (1, 2, 3, 4, 3, 3, 2, 1)[x % 8])
                if y % 8 == 0:
                    col = tone(r, 1)
            elif kind == 'copper':
                col = tone(r, (2, 3, 4, 4, 3, 3, 2, 1)[(x + y // 8 * 3) % 8])
                if y % 8 == 7:
                    col = tone(r, 1)
            else:
                col = tone(r, 2 + (1 if y % 8 < 3 else 0) - (1 if y % 8 == 7 else 0))
                if x % 8 == 0:
                    col = tone(r, 4)
            p.put(x, y, col)
    for x, y in ((3, 3), (11, 3), (3, 11), (11, 11)):
        p.put(x, y, tone(r, 5))
        p.put(x + 1, y + 1, tone(r, 0))
    return p


# ------------------------------------------------------------------ tent canvas
def paint_canvas(tent, rng, kind):
    fabric, shine, edge, timber, bark = (rgb(c) for c in TENTS[tent])
    p = Pix()
    for y in range(16):
        for x in range(16):
            stripe = (x // 4) % 2
            base = mix(fabric, shine, .42 if stripe else .12)
            weave = ((x + y) % 2) * .06 + (.04 if y % 4 == 0 else 0)
            col = mix(base, (255, 255, 255), weave)
            if x % 8 == 0:
                col = mix(col, (0, 0, 0), .28)             # seam
            if x % 8 == 1:
                col = mix(col, edge, .12)
            if x % 8 == 0 and y % 3 == 0:
                col = mix(edge, bark, .35)                 # stitches
            if rng.random() < .05:
                col = mix(col, (0, 0, 0), .15)
            if kind == 'fringe' and y > 12:
                col = mix(col, edge, .45 if (x + y) % 4 < 2 else .15)
            p.put(x, y, col)
    if kind == 'canvas':
        for x, y in ((3, 4), (4, 4), (4, 5)):             # a mended patch
            p.put(x + 7, y + 6, mix(fabric, edge, .5))
    return p


def paint_rope(tent, rng):
    fabric, shine, edge, timber, bark = (rgb(c) for c in TENTS[tent])
    p = Pix()
    for y in range(16):
        for x in range(16):
            t = ((x + y) // 2) % 2
            p.put(x, y, mix(mix(edge, bark, .45), timber, .35 if t else 0))
    return p


# ------------------------------------------------------------------ model helpers
FACES = ('north', 'east', 'south', 'west', 'up', 'down')


def default_uv(face, f, t):
    fx, fy, fz = f
    tx, ty, tz = t
    return {'up': [fx, fz, tx, tz], 'down': [fx, 16 - tz, tx, 16 - fz], 'north': [16 - tx, 16 - ty, 16 - fx, 16 - fy],
            'south': [fx, 16 - ty, tx, 16 - fy], 'west': [fz, 16 - ty, tz, 16 - fy], 'east': [16 - tz, 16 - ty, 16 - fz, 16 - fy]}[face]


def clampuv(uv):
    return [max(0, min(16, round(v, 3))) for v in uv]


def el(f, t, tex, up=None, side=None, down=None, skip=(), cull=True, shade=True):
    """One element. tex is the default texture key; up/side/down override it per face group."""
    faces = {}
    for d in FACES:
        if d in skip:
            continue
        key = up if (d == 'up' and up) else down if (d == 'down' and down) else side if (side and d not in ('up', 'down')) else tex
        face = {'uv': clampuv(default_uv(d, f, t)), 'texture': '#' + key}
        if cull:
            if (d == 'north' and f[2] == 0) or (d == 'south' and t[2] == 16) or (d == 'west' and f[0] == 0) or \
               (d == 'east' and t[0] == 16) or (d == 'down' and f[1] == 0) or (d == 'up' and t[1] == 16):
                face['cullface'] = d
        faces[d] = face
    e = {'from': list(f), 'to': list(t), 'faces': faces}
    if not shade:
        e['shade'] = False
    return e


def tiles(f, t, skip=()):
    """Roof step: tile texture on top, butt texture on the risers and underside."""
    return el(f, t, 'butt', up='top', skip=skip)


def stair_elems(shape, lips=False, line_trim=True):
    L = ((0, 0, 0), (16, 8, 16))
    out = [tiles(*L)]
    if shape == 'straight':
        out.append(tiles((8, 8, 0), (16, 16, 16), skip=('down',)))
    elif shape == 'outer':
        out.append(tiles((8, 8, 8), (16, 16, 16), skip=('down',)))
    else:
        out.append(tiles((8, 8, 0), (16, 16, 16), skip=('down',)))
        out.append(tiles((0, 8, 8), (8, 16, 16), skip=('down',)))
    if lips:
        sides = {'straight': [('W', 0, 16)], 'outer': [('W', 0, 16), ('N', 0, 16)], 'inner': [('W', 0, 8), ('N', 0, 8)]}[shape]
        for side, a, b in sides:
            out += eave_lip(side, a, b)
    return out


def eave_lip(side, a, b):
    """Up-turned drip edge: a fascia board kicked out 1 px past the block, a raised lip and scalloped tiles."""
    els = []

    def X(w0, y0, a0, w1, y1, a1, tex, **kw):
        # w is the coordinate across the edge (x for the west side, z for the north side), a runs along it
        if side == 'W':
            els.append(el((w0, y0, a0), (w1, y1, a1), tex, cull=False, **kw))
        else:
            els.append(el((a0, y0, w0), (a1, y1, w1), tex, cull=False, **kw))
    X(-1, 5, a, 0, 9, b, 'trim')                        # fascia / raised lip
    X(0, 8, a, 2, 9.5, b, 'trim', up='trim')            # kicked lip on the step top
    z = a
    while z < b:                                        # scalloped tiles under the lip
        X(-1.5, 3, z, -1, 5, min(z + 4, b), 'butt', up='top')
        X(-1, 1.5, z + 1, -.5, 3, min(z + 3, b), 'butt', up='top')
        z += 4
    return els


def slab_elems(top):
    y0, y1 = (8, 16) if top else (0, 8)
    return [el((0, y0, 0), (16, y1, 16), 'butt', up='top')]


def cube_elems():
    return [el((0, 0, 0), (16, 16, 16), 'sh')]


def stairs_state(name):
    v = {}
    for facing, base in [('east', 0), ('north', 270), ('south', 90), ('west', 180)]:
        for half in ('bottom', 'top'):
            for shape in ('inner_left', 'inner_right', 'outer_left', 'outer_right', 'straight'):
                m = name + ('_inner' if 'inner' in shape else '_outer' if 'outer' in shape else '')
                y = base
                if half == 'bottom' and shape.endswith('left'):
                    y -= 90
                if half == 'top' and shape.endswith('right'):
                    y += 90
                y %= 360
                d = {'model': 'noctis:block/' + m}
                if half == 'top':
                    d['x'] = 180
                if y:
                    d['y'] = y
                v[f'facing={facing},half={half},shape={shape}'] = d
    return {'variants': v}


def facing_state(name):
    return {'variants': {f'facing={f}': ({'model': 'noctis:block/' + name, 'y': y} if y else {'model': 'noctis:block/' + name})
                         for f, y in (('north', 0), ('east', 90), ('south', 180), ('west', 270))}}


def write_model(name, textures, elements, cutout=False, parent='minecraft:block/block'):
    m = {'parent': parent, 'textures': textures, 'elements': elements}
    if cutout:
        m['render_type'] = 'minecraft:cutout'
    save_json(A / f'models/block/{name}.json', m)


def item(name):
    save_json(A / f'items/{name}.json', {'model': {'type': 'minecraft:model', 'model': 'noctis:block/' + name}})


def loot(name, slab=False):
    entry = {'type': 'minecraft:item', 'name': 'noctis:' + name}
    if slab:
        entry['functions'] = [{'function': 'minecraft:set_count', 'add': False, 'count': 2.0, 'conditions': [{
            'condition': 'minecraft:block_state_property', 'block': 'noctis:' + name, 'properties': {'type': 'double'}}]},
            {'function': 'minecraft:explosion_decay'}]
        pool = {'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [entry]}
    else:
        pool = {'rolls': 1.0, 'bonus_rolls': 0.0, 'entries': [entry], 'conditions': [{'condition': 'minecraft:survives_explosion'}]}
    save_json(D / f'loot_table/blocks/{name}.json', {'type': 'minecraft:block', 'pools': [pool], 'random_sequence': 'noctis:blocks/' + name})


def recipe(name, result_count, ingredients=None, pattern=None, key=None):
    r = {'category': 'building' if pattern else 'decorations'}
    if pattern:
        r.update({'type': 'minecraft:crafting_shaped', 'pattern': pattern, 'key': key})
    else:
        r.update({'type': 'minecraft:crafting_shapeless', 'ingredients': ingredients})
    r['result'] = {'id': 'noctis:' + name, 'count': result_count}
    save_json(D / f'recipe/{name}.json', r)


# ------------------------------------------------------------------ prop models per line
def B(x0, y0, z0, x1, y1, z1, tex='trim', **kw):
    return el((x0, y0, z0), (x1, y1, z1), tex, cull=False, **kw)


def ridge_cap(spec, end=False):
    """Ridge crest along x (facing north/south). With end=True the ridge runs along z and ends at the north edge with a swept finial."""
    crest = spec['crest']
    els = []
    # rolled saddle: three stepped courses of cap tiles with a raised spine
    els += [B(0, 0, 2, 16, 3, 14, 'sh'), B(0, 3, 3, 16, 6, 13, 'sh'), B(0, 6, 4, 16, 9, 12, 'trim'), B(0, 9, 6, 16, 10, 10, 'trim')]
    els += [B(0, 0, 1.5, 16, 1.5, 2, 'trim'), B(0, 0, 14, 16, 1.5, 14.5, 'trim')]       # drip lines on both slopes
    for x in (4, 12):
        if crest == 'fleur':
            els += [B(x - 1, 10, 7, x + 1, 11, 9), B(x - .5, 11, 7.5, x + .5, 14, 8.5), B(x - 1.5, 12, 7.5, x + 1.5, 13, 8.5), B(x - .5, 14, 7.5, x + .5, 15, 8.5, 'sh')]
        elif crest == 'spike':
            els += [B(x - 1, 10, 7, x + 1, 12, 9), B(x - .5, 12, 7.5, x + .5, 15, 8.5)]
        elif crest == 'ball':
            els += [B(x - 1, 10, 7, x + 1, 11, 9), B(x - 1.5, 11, 6.5, x + 1.5, 13, 9.5, 'sh')]
        elif crest == 'tusk':
            els += [B(x - 1, 10, 7, x + 1, 11, 9), B(x - .5, 11, 7, x + .5, 13, 9, 'sh'), B(x - .5, 13, 7.5, x + .5, 15, 8.5, 'sh')]
        elif crest == 'fin':
            els += [B(x - 1.5, 10, 7, x + 1.5, 12, 9), B(x - .5, 12, 7.5, x + .5, 14, 8.5, 'sh'), B(x + .5, 13, 7.5, x + 1.5, 14, 8.5, 'sh')]
    if crest == 'roll':
        els += [B(0, 10, 5, 16, 12, 11, 'sh'), B(0, 12, 6, 16, 13, 10, 'sh')]
        for x in (2, 7, 12):
            els.append(B(x, 9.5, 4.5, x + 1, 12.5, 11.5, 'trim'))
    if crest == 'none':
        els += [B(0, 10, 5.5, 16, 11, 10.5, 'trim')]
        for x in (3, 11):
            els.append(B(x, 11, 5.5, x + 1, 11.5, 10.5, 'trim'))
    return els


def ridge_half(spec):
    """Half of a two-wide ridge. The outer edge is on the north side, the crest on the south edge of the block, so two blocks
    facing away from each other form one symmetrical ridge with the crest ornaments straddling the joint."""
    crest = spec['crest']
    els = [B(0, 0, 1, 16, 3, 16, 'sh'), B(0, 3, 4, 16, 6, 16, 'sh'), B(0, 6, 8, 16, 8.5, 16, 'trim'), B(0, 8.5, 12, 16, 10.5, 16, 'trim'),
           B(0, 0, .5, 16, 1.5, 1, 'trim')]
    els.append(B(0, 10.5, 14, 16, 11.5, 16, 'trim'))
    for x in (4, 12):
        if crest in ('fleur', 'spike', 'fin', 'tusk'):
            els += [B(x - 1, 11.5, 15, x + 1, 13, 16), B(x - .5, 13, 15.5, x + .5, 16, 16)]
        elif crest == 'ball':
            els += [B(x - 1.5, 11.5, 14.5, x + 1.5, 13.5, 16, 'sh')]
        elif crest == 'roll':
            els += [B(x - 2, 11.5, 14, x + 2, 13, 16, 'sh')]
    if crest == 'roll':
        els += [B(0, 10.5, 12, 16, 12, 16, 'sh')]
    return els


def ridge_end(spec):
    """Ridge along z, terminal at the north end: the roll turns up into a finial."""
    crest = spec['crest']
    els = [B(4, 0, 4, 12, 3, 16, 'sh'), B(5, 3, 5, 11, 6, 16, 'sh'), B(6, 6, 6, 10, 9, 16, 'trim'), B(7, 9, 7, 9, 10, 16, 'trim')]
    # end cap: a block that closes the ridge, then a swept spike
    els += [B(3.5, 0, 2, 12.5, 4, 4, 'trim'), B(4.5, 4, 3, 11.5, 7, 5, 'trim'), B(5.5, 7, 4, 10.5, 10, 6, 'trim')]
    if crest in ('fleur', 'spike', 'fin', 'tusk'):
        els += [B(7, 10, 4, 9, 12, 6), B(7.5, 12, 3.5, 8.5, 15, 5.5), B(7.5, 15, 3, 8.5, 16, 4.5, 'sh')]
        if crest == 'fleur':
            els += [B(6, 12, 4.5, 10, 13, 5.5)]
    elif crest == 'ball':
        els += [B(6.5, 10, 3.5, 9.5, 13, 6.5, 'sh'), B(7.5, 13, 4.5, 8.5, 15, 5.5)]
    else:
        els += [B(6.5, 10, 3, 9.5, 12, 6, 'sh'), B(7, 12, 2.5, 9, 14, 5, 'sh')]
    return els


def finial(spec):
    k = spec['finial']
    els = [B(4, 0, 4, 12, 2, 12, 'sh'), B(5, 2, 5, 11, 4, 11, 'trim'), B(6.5, 4, 6.5, 9.5, 7, 9.5)]
    if k == 'spire':
        els += [B(7, 7, 7, 9, 11, 9), B(6, 9, 6, 10, 10, 10), B(7.5, 11, 7.5, 8.5, 16, 8.5), B(6.5, 12, 7.5, 9.5, 13, 8.5), B(7.5, 12, 6.5, 8.5, 13, 9.5)]
    elif k == 'crescent':
        els += [B(7.5, 7, 7.5, 8.5, 9, 8.5), B(5, 9, 7.5, 7, 15, 8.5), B(9, 9, 7.5, 11, 15, 8.5), B(7, 9, 7.5, 9, 10, 8.5),
                B(6, 14, 7.5, 7, 16, 8.5), B(9, 14, 7.5, 10, 16, 8.5), B(7.5, 12, 7.5, 8.5, 15, 8.5, 'sh')]
    elif k == 'spike':
        els += [B(7, 7, 7, 9, 10, 9), B(7.5, 10, 7.5, 8.5, 16, 8.5), B(6, 8, 7.5, 7.5, 9, 8.5), B(8.5, 8, 7.5, 10, 9, 8.5)]
    elif k == 'horns':
        els += [B(7, 7, 7, 9, 12, 9), B(5.5, 10, 7, 7, 15, 9), B(9, 10, 7, 10.5, 15, 9), B(4.5, 14, 7.5, 6, 16, 8.5), B(10, 14, 7.5, 11.5, 16, 8.5)]
    elif k == 'sun':
        els += [B(7.5, 7, 7.5, 8.5, 10, 8.5), B(5.5, 10, 5.5, 10.5, 15, 10.5, 'trim'), B(6, 15, 6, 10, 16, 10, 'sh'), B(7.5, 9, 4, 8.5, 16, 12, 'sh', shade=False),
                B(4, 12, 7.5, 12, 13, 8.5, 'sh', shade=False)]
    elif k == 'rod':
        els += [B(7.5, 7, 7.5, 8.5, 16, 8.5), B(6.5, 11, 7.5, 9.5, 12, 8.5), B(7, 13, 7, 9, 14, 9, 'sh')]
    elif k == 'orb':
        els += [B(7, 7, 7, 9, 9, 9), B(5.5, 9, 5.5, 10.5, 14, 10.5, 'sh'), B(7, 14, 7, 9, 16, 9)]
    elif k == 'thorn':
        els += [B(7, 7, 7, 9, 10, 9, 'sh'), B(7.5, 10, 7.5, 9.5, 13, 8.5, 'sh'), B(8.5, 13, 7.5, 9.5, 15, 8.5, 'sh'), B(9, 15, 7.5, 10, 16, 8.5, 'sh'),
                B(5.5, 9, 7.5, 7, 11, 8.5, 'sh'), B(4.5, 11, 7.5, 5.5, 13, 8.5, 'sh')]
    elif k == 'fin':
        els += [B(7, 7, 6.5, 9, 10, 9.5), B(7.5, 10, 6, 8.5, 13, 8), B(7.5, 12, 7.5, 8.5, 15, 9.5), B(7.5, 14, 9, 8.5, 16, 11, 'sh')]
    return els


VANES = {
    # 14 x 8 silhouettes: x across, y up. '#' filled.
    'bat':     ['..#.......#...', '.###.....###..', '#####..#.#####', '#.####.#.####.', '..###.###.###.', '...##.###.##..', '....#.#.#.#...', '.....#...#....'],
    'crow':    ['.......##.....', '......####....', '.....#####....', '#.#######.....', '.#########....', '..########....', '...####.......', '..#..#........'],
    'wolf':    ['......##..#...', '.....#####.##.', '....########..', '#..#########..', '##.#########..', '.#####.#####..', '.####...####..', '.#.#....#.#...'],
    'sun':     ['.....#..#.....', '..#...##...#..', '...########...', '.#.########.#.', '..##########..', '.#.########.#.', '...########...', '..#...##...#..'],
    'star':    ['......##......', '......##......', '.....####.....', '###########...', '.#########....', '..#######.....', '.#########....', '.##.....##....'],
    'crescent': ['....####.....', '..###..###....', '.##.....##....', '.#......#.....', '.##....##.....', '..###.###.....', '....###.......', '..............'],
    'arrow':   ['..........#...', '.........##...', '###########...', '###########...', '.........##...', '..........#...', '..............', '..............'],
    'raven':   BJ.RAVEN,
    'leaf':    ['......###....', '....#######...', '..#########...', '###########...', '..#########...', '...#######....', '.....####.....', '......##......'],
}


def weathervane(spec):
    els = [B(5, 0, 5, 11, 2, 11, 'sh'), B(6, 2, 6, 10, 3, 10, 'trim'), B(7.5, 3, 7.5, 8.5, 11, 8.5)]
    els += [B(6.5, 7, 7.5, 9.5, 8, 8.5, 'trim'), B(7.5, 7, 6.5, 8.5, 8, 9.5, 'trim')]
    els += [B(7, 10.5, 7, 9, 11.5, 9, 'sh')]
    rows = VANES[spec['vane']]
    for j, row in enumerate(rows):
        y = 15 - j
        x = 0
        while x < len(row):
            if row[x] == '#':
                e = x
                while e < len(row) and row[e] == '#':
                    e += 1
                els.append(B(1 + x, y, 7.4, 1 + e, y + 1, 8.6, 'sh'))
                x = e
            else:
                x += 1
    return [e for e in els if e['to'][1] <= 16]


def eave_bracket(spec):
    """Corbel carved as an S-scroll, projecting to the north from a wall plate on the south side."""
    return [B(5, 11, 13, 11, 16, 16, 'trim'), B(6, 12, 10, 10, 16, 13, 'trim'), B(6.5, 13, 7, 9.5, 16, 10, 'trim'),
            B(6.5, 14, 4, 9.5, 16, 7, 'trim'), B(7, 7, 12, 9, 12, 15, 'trim'), B(7.2, 5, 13, 8.8, 7, 15, 'trim'),
            B(7, 9, 9, 9, 12, 12, 'sh'), B(7, 11, 6, 9, 14, 9, 'sh'), B(7.5, 12, 2.5, 8.5, 16, 4, 'sh'), B(6, 15, 2, 10, 16, 4, 'trim')]


def gutter(spec):
    """Open trough hung on the north edge: brass/iron lip, back plate and a stub downspout."""
    return [B(0, 9, 0, 16, 10, 5, 'trim'), B(0, 10, 0, 16, 13, 1, 'trim'), B(0, 10, 4, 16, 12, 5, 'trim'),
            B(1, 8, 1, 5, 9, 4, 'trim'), B(11, 8, 1, 15, 9, 4, 'trim'), B(0, 12, 5, 16, 16, 6, 'sh')]


# ------------------------------------------------------------------ tent pieces
def tent_roof(tent):
    """Lean-to awning with its high edge at the back: eight overlapping canvas steps, lashed rafters, scalloped fringe."""
    els = []
    for j in range(8):
        els.append(el((0, 2 * j, 2 * j), (16, 2 * j + 3, 2 * j + 2.5 if j < 7 else 16), 'canvas', up='canvas', cull=False))
    for x in (0, 15):                                    # side rafters following the slope
        for j in range(8):
            els.append(el((x, 2 * j, 2 * j), (x + 1, 2 * j + 3.5, 2 * j + 2.5), 'rope', cull=False))
    for x in (5.5, 10.5):                                # cross-lashing seams
        for j in range(0, 8, 2):
            els.append(el((x, 2 * j + 2.9, 2 * j), (x + .5, 2 * j + 3.1, 2 * j + 2.5), 'rope', cull=False))
    for x in range(0, 16, 4):                            # fringe tabs along the low edge
        els.append(el((x + .5, -0.5, -0.5), (x + 3.5, 2, 0.2), 'fringe', cull=False))
        els.append(el((x + 1, -2, -0.4), (x + 3, -.5, 0.1), 'fringe', cull=False))
    els.append(el((0, 0, -.6), (16, 1.2, 0), 'rope', cull=False))
    return els


def tent_ridge(tent):
    """Gabled ridge: a rope-wrapped ridge pole under two stepped canvas slopes, fringe on both low edges."""
    els = []
    for j in range(4):
        y0 = 1.5 + 2 * j
        els.append(el((0, y0, 2 * j), (16, y0 + 2.4, 2 * j + 2.6), 'canvas', up='canvas', cull=False))
        els.append(el((0, y0, 16 - 2 * j - 2.6), (16, y0 + 2.4, 16 - 2 * j), 'canvas', up='canvas', cull=False))
    els.append(el((0, 9.2, 6.2), (16, 11.6, 9.8), 'canvas', up='canvas', cull=False))
    els.append(el((0, 11.6, 7), (16, 13, 9), 'rope', cull=False))
    for x in (5.5, 10.5):
        els.append(el((x, 8.8, 5.6), (x + .5, 12, 10.4), 'rope', cull=False))
    for x in range(0, 16, 4):
        els.append(el((x + .5, .6, -0.4), (x + 3.5, 2.6, 0.2), 'fringe', cull=False))
        els.append(el((x + 1, -.5, -0.3), (x + 3, .6, 0.1), 'fringe', cull=False))
        els.append(el((x + .5, .6, 15.8), (x + 3.5, 2.6, 16.4), 'fringe', cull=False))
        els.append(el((x + 1, -.5, 15.9), (x + 3, .6, 16.3), 'fringe', cull=False))
    els.append(el((0, 1.2, -.4), (16, 2.2, 0.4), 'rope', cull=False))
    els.append(el((0, 1.2, 15.6), (16, 2.2, 16.4), 'rope', cull=False))
    for x in (0, 15):                                    # gable end posts with finial knobs
        els.append(el((x, 0, 6.5), (x + 1, 13.5, 9.5), 'rope', cull=False))
        els.append(el((x - (0 if x == 0 else 0), 13.5, 7), (x + 1, 15.5, 9), 'fringe', cull=False))
    return els


def tent_pole(tent):
    """Lashed mast: footing block, rope-wrapped shaft, canvas collars and a carved cap with a tasselled finial."""
    return [el((5.5, 0, 5.5), (10.5, 1.5, 10.5), 'rope', cull=False), el((6.5, 1.5, 6.5), (9.5, 14, 9.5), 'rope', cull=False),
            el((6, 4, 6), (10, 5, 10), 'canvas', cull=False), el((6, 8, 6), (10, 9, 10), 'canvas', cull=False),
            el((5.5, 12.5, 5.5), (10.5, 14, 10.5), 'rope', cull=False), el((7, 14, 7), (9, 15, 9), 'canvas', cull=False),
            el((7.5, 15, 7.5), (8.5, 16, 8.5), 'fringe', cull=False)]


# ------------------------------------------------------------------ frost tiles
def paint_frost_tiles(rng):
    spec = LINES['moonhowl'] | dict(name='Frostfang', style='slate')
    spec['body'] = ramp('#1c2a3c', '#2c4058', '#46627e', '#6788a6', '#94b6d0', '#cce2f2')
    spec['accent'] = ramp('#7d8ba0', '#a8b8cc', '#cfdcea', '#eaf3fa', '#f8fcff', '#ffffff')
    p = paint_slate(spec, rng)
    for _ in range(12):                                 # frost rime in the joints
        p.put(rng.randrange(16), rng.randrange(4) * 4, tone(spec['accent'], rng.choice([3, 4, 5])))
    return p


# ------------------------------------------------------------------ driver
def title(spec, what):
    return f"{spec['name']} {spec['mat']} {what}"


NAMES = {'shingle': 'Roof Block', 'shingle_stairs': 'Roof Stairs', 'shingle_slab': 'Roof Slab', 'eave_stairs': 'Curved Eave Stairs',
         'ridge_cap': 'Ridge Cap', 'ridge_half': 'Ridge Half', 'ridge_end': 'Ridge End', 'finial': 'Finial', 'weathervane': 'Weathervane',
         'eave_bracket': 'Eave Bracket', 'gutter': 'Gutter'}


def build():
    lang_path = A / 'lang/en_us.json'
    lang = json.loads(lang_path.read_text(encoding='utf8'))
    pick, axe, stairs_tag, slabs_tag = [], [], [], []
    for li, (line, spec) in enumerate(LINES.items()):
        spec['line'] = line
        rng = random.Random(7100 + li)
        n = PAINT[spec['style']](spec, rng)
        n.im.save(TEX / f'{line}_shingle.png')
        top_of(n).im.save(TEX / f'{line}_shingle_top.png')
        if line == 'bjorn':
            BJ.roof_butt().save(TEX / f'{line}_shingle_butt.png')
            BJ.roof_trim().save(TEX / f'{line}_roof_trim.png')
        else:
            paint_butt(spec, rng).im.save(TEX / f'{line}_shingle_butt.png')
            paint_trim(spec, rng).im.save(TEX / f'{line}_roof_trim.png')
        base = {'sh': f'noctis:block/{line}_shingle', 'top': f'noctis:block/{line}_shingle_top',
                'butt': f'noctis:block/{line}_shingle_butt', 'trim': f'noctis:block/{line}_roof_trim'}
        tx = dict(base, particle=base['sh'])
        sid = f'{line}_shingle'
        save_json(A / f'models/block/{sid}.json', {'parent': 'minecraft:block/cube_all', 'textures': {'all': base['sh']}})
        save_json(A / f'blockstates/{sid}.json', {'variants': {'': {'model': 'noctis:block/' + sid}}})
        # stairs and the curved-eave stairs
        for nm, lips in ((f'{line}_shingle_stairs', False), (f'{line}_eave_stairs', True)):
            for suffix, shape in (('', 'straight'), ('_inner', 'inner'), ('_outer', 'outer')):
                write_model(nm + suffix, tx, stair_elems(shape, lips))
            save_json(A / f'blockstates/{nm}.json', stairs_state(nm))
        write_model(f'{line}_shingle_slab', tx, slab_elems(False))
        write_model(f'{line}_shingle_slab_top', tx, slab_elems(True))
        save_json(A / f'blockstates/{line}_shingle_slab.json', {'variants': {
            'type=bottom': {'model': f'noctis:block/{line}_shingle_slab'}, 'type=double': {'model': 'noctis:block/' + sid},
            'type=top': {'model': f'noctis:block/{line}_shingle_slab_top'}}})
        props = {'ridge_cap': ridge_cap(spec), 'ridge_half': ridge_half(spec), 'ridge_end': ridge_end(spec), 'finial': finial(spec), 'weathervane': weathervane(spec),
                 'eave_bracket': eave_bracket(spec), 'gutter': gutter(spec)}
        if line == 'bjorn':
            props.update({'ridge_cap': BJ.ridge_cap(B), 'ridge_half': BJ.ridge_half(B), 'ridge_end': BJ.ridge_end(B), 'finial': BJ.finial(B),
                          'eave_bracket': BJ.eave_bracket(B), 'gutter': BJ.gutter(B)})
        for kind, elements in props.items():
            nm = f'{line}_{kind}'
            write_model(nm, tx, elements, cutout=True)
            save_json(A / f'blockstates/{nm}.json', facing_state(nm))
        for kind in NAMES:
            nm = f'{line}_{kind}'
            lang['block.noctis.' + nm] = title(spec, NAMES[kind])
            item(nm)
            loot(nm, slab=(kind == 'shingle_slab'))
            (axe if spec['trim'] in ('wood', 'carved') and kind not in ('shingle',) and spec['style'] in ('shake', 'lash', 'thatch', 'stave') else pick).append('noctis:' + nm)
        stairs_tag += [f'noctis:{line}_shingle_stairs', f'noctis:{line}_eave_stairs']
        slabs_tag.append(f'noctis:{line}_shingle_slab')
        mats, count = spec['recipe']
        ing = ['minecraft:' + m for m in mats]
        recipe(sid, count, ingredients=ing)
        s = 'noctis:' + sid
        recipe(f'{line}_shingle_stairs', 4, pattern=['X  ', 'XX ', 'XXX'], key={'X': s})
        recipe(f'{line}_shingle_slab', 6, pattern=['XXX'], key={'X': s})
        recipe(f'{line}_eave_stairs', 1, ingredients=[f'noctis:{line}_shingle_stairs', 'minecraft:stick'])
        recipe(f'{line}_ridge_cap', 2, ingredients=[f'noctis:{line}_shingle_slab', 'minecraft:iron_nugget'])
        recipe(f'{line}_ridge_half', 2, ingredients=[f'noctis:{line}_ridge_cap', f'noctis:{line}_shingle_slab'])
        recipe(f'{line}_ridge_end', 1, ingredients=[f'noctis:{line}_ridge_cap', 'minecraft:iron_nugget'])
        recipe(f'{line}_finial', 1, ingredients=[s, 'minecraft:iron_nugget', 'minecraft:stick'])
        recipe(f'{line}_weathervane', 1, ingredients=[f'noctis:{line}_finial', 'minecraft:iron_ingot'])
        recipe(f'{line}_eave_bracket', 2, ingredients=[f'noctis:{line}_shingle_slab', 'minecraft:stick', 'minecraft:stick'])
        recipe(f'{line}_gutter', 3, ingredients=[f'noctis:{line}_shingle_slab', 'minecraft:iron_nugget', 'minecraft:iron_nugget'])
    # ---- tents
    for ti, tent in enumerate(TENTS):
        rng = random.Random(7500 + ti)
        paint_canvas(tent, rng, 'canvas').im.save(TEX / f'{tent}_tent_canvas.png')
        paint_canvas(tent, rng, 'fringe').im.save(TEX / f'{tent}_tent_fringe.png')
        paint_rope(tent, rng).im.save(TEX / f'{tent}_tent_rope.png')
        tx = {'canvas': f'noctis:block/{tent}_tent_canvas', 'fringe': f'noctis:block/{tent}_tent_fringe', 'rope': f'noctis:block/{tent}_tent_rope'}
        tx['particle'] = tx['canvas']
        for piece, fn in (('tent_roof', tent_roof), ('tent_ridge', tent_ridge), ('tent_pole', tent_pole)):
            write_model(f'{tent}_{piece}', tx, fn(tent), cutout=True)
    # frost tiles texture: tile courses with frost in the joints (stairs, slab, wall models already point at it)
    paint_frost_tiles(random.Random(7700)).im.save(TEX / 'frost_tiles.png')
    lang_path.write_text(json.dumps(lang, indent=2, ensure_ascii=False), encoding='utf8')
    for tagname, ids in (('mineable/pickaxe', pick), ('mineable/axe', axe), ('stairs', stairs_tag), ('slabs', slabs_tag)):
        p = RES / f'data/minecraft/tags/block/{tagname}.json'
        v = json.loads(p.read_text()) if p.exists() else {'replace': False, 'values': []}
        v['values'] = list(dict.fromkeys(v['values'] + ids))
        save_json(p, v)
    print(len(LINES) * len(NAMES), 'roof blocks, 3 tent sets,', len(LINES) * 13, 'recipes')


# ------------------------------------------------------------------ review sheet
def _font(n):
    for f in ('arial.ttf', 'C:/Windows/Fonts/arial.ttf'):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()


def _stack(images, bg=(18, 16, 24), gap=14):
    w = max(i.width for i in images)
    h = sum(i.height for i in images) + gap * (len(images) - 1)
    out = Image.new('RGB', (w, h), bg)
    y = 0
    for i in images:
        out.paste(i, (0, y))
        y += i.height + gap
    return out


def _title(text, width, size=22):
    im = Image.new('RGB', (width, size + 16), (18, 16, 24))
    ImageDraw.Draw(im).text((8, 6), text, fill=(255, 215, 150), font=_font(size))
    return im


def sheet_blocks(S, sc=56):
    cols = ['shingle', 'shingle_stairs', 'shingle_slab', 'eave_stairs', 'ridge_cap', 'ridge_half', 'ridge_end', 'finial', 'weathervane', 'eave_bracket', 'gutter']
    state = {'shingle': '', 'shingle_stairs': '|facing=east,half=bottom,shape=straight', 'eave_stairs': '|facing=east,half=bottom,shape=straight',
             'shingle_slab': '|type=bottom'}
    W, H = 2 * sc, 3 * sc
    im = Image.new('RGB', (130 + W * len(cols), 30 + H * len(LINES)), (22, 20, 28))
    d = ImageDraw.Draw(im)
    f = _font(15)
    for i, c in enumerate(cols):
        d.text((130 + i * W + 6, 8), c, fill=(230, 220, 200), font=f)
    for r, line in enumerate(LINES):
        d.text((8, 30 + r * H + H // 2), line, fill=(230, 220, 200), font=f)
        for i, c in enumerate(cols):
            sp = S.sprite(f'noctis:{line}_{c}' + state.get(c, '|facing=north'), sc)
            im.paste(sp, (130 + i * W, 30 + r * H), sp)
    return im


def sheet_textures(sc=8):
    import io
    import zipfile
    jar = zipfile.ZipFile(Path.home() / 'AppData/Roaming/PrismLauncher/libraries/com/mojang/minecraft/26.1/minecraft-26.1-client.jar')

    def van(n):
        return Image.open(io.BytesIO(jar.read('assets/minecraft/textures/block/' + n + '.png'))).convert('RGBA')
    T = 16 * sc
    keys = ['shingle', 'shingle_top', 'shingle_butt', 'roof_trim']
    refs = ['deepslate_tiles', 'stone_bricks', 'oxidized_cut_copper', 'spruce_planks']
    im = Image.new('RGB', (110 + T * 4 * 3 + 20, 28 + (T + 4) * 4), (22, 20, 28))
    d = ImageDraw.Draw(im)
    f = _font(15)
    # three columns of lines (4 each), each cell is the four textures; the vanilla reference row sits at the end
    names = list(LINES)
    for n, line in enumerate(names):
        col, row = divmod(n, 4)
        x0 = 4 + col * (T * 4 + 6)
        y0 = 28 + row * (T + 4)
        d.text((x0 + 4, y0 - 20 if row == 0 else y0 - 16), line, fill=(230, 220, 200), font=f)
        for i, k in enumerate(keys):
            t = Image.open(TEX / f'{line}_{k}.png').convert('RGBA').resize((T, T), Image.NEAREST)
            im.paste(t, (x0 + i * T, y0))
    return im.crop((0, 0, 4 + 3 * (T * 4 + 6), 28 + 4 * (T + 4))), [van(r).resize((T // 2, T // 2), Image.NEAREST) for r in refs]


def scene(S, line, sc=15):
    t = S.T('demo', 30, 19, 14, 0)
    wall = 'spruce_planks' if LINES[line]['clan'] == 2 else 'stone_bricks'
    for x in range(30):
        for z in range(14):
            t.put(x, 0, z, 'grass_block')
    for x in range(2, 14):
        for z in range(3, 9):
            for y in range(1, 6):
                if x in (2, 13) or z in (3, 8):
                    t.put(x, y, z, wall)
    t.gable(2, 3, 13, 8, 6, 'x', None, None, 1, 1, end=wall, line=line, vane=True)
    for x in range(18, 25):
        for z in range(4, 11):
            for y in range(1, 8):
                if x in (18, 24) or z in (4, 10):
                    t.put(x, y, z, wall)
    t.hip(18, 4, 24, 10, 8, None, None, 1, 1, line=line)
    im = S.render(t, 0, scale=sc, skip_skirt=True)
    from PIL import ImageChops
    box = ImageChops.difference(im, Image.new('RGB', im.size, (22, 20, 28))).getbbox()
    return im.crop((0, max(0, box[1] - 6), im.width, im.height)) if box else im


def sheet_scenes(S):
    cells = []
    f = _font(17)
    for line in LINES:
        im = scene(S, line)
        cell = Image.new('RGB', (im.width, im.height + 24), (18, 16, 24))
        cell.paste(im, (0, 24))
        ImageDraw.Draw(cell).text((8, 3), f"{LINES[line]['name']}  {LINES[line]['mat']}", fill=(240, 225, 205), font=f)
        cells.append(cell)
    # trim the empty sky of every cell, then lay out 3 columns
    cw, chh = max(c.width for c in cells), max(c.height for c in cells)
    cols = 3
    out = Image.new('RGB', (cw * cols, chh * ((len(cells) + cols - 1) // cols)), (18, 16, 24))
    for i, c in enumerate(cells):
        out.paste(c, ((i % cols) * cw, (i // cols) * chh))
    return out


def sheet_tents(S, sc=96):
    ks = []
    for t in TENTS:
        ks += [f'noctis:{t}_tent_roof|facing=north', f'noctis:{t}_tent_ridge|facing=north', f'noctis:{t}_tent_pole|facing=north']
    im = Image.new('RGB', (len(ks) * 2 * sc, 3 * sc + 30), (22, 20, 28))
    d = ImageDraw.Draw(im)
    for i, k in enumerate(ks):
        sp = S.sprite(k, sc)
        im.paste(sp, (i * 2 * sc, 30), sp)
        d.text((i * 2 * sc + 8, 6), k.split(':')[1].split('|')[0], fill=(230, 220, 200), font=_font(15))
    return im


def sheet_before_after():
    folder = SCR / 'roof_before_after'
    ims = []
    for p in sorted(folder.glob('*.png'), key=lambda q: int(q.stem)):
        im = Image.open(p).convert('RGB')
        k = 1200 / im.width
        ims.append(im.resize((1200, int(im.height * k)), Image.LANCZOS))
    cols = 2
    rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]
    H = sum(max(i.height for i in r) for r in rows)
    out = Image.new('RGB', (1200 * cols, H), (18, 16, 24))
    y = 0
    for r in rows:
        for j, i in enumerate(r):
            out.paste(i, (j * 1200, y))
        y += max(i.height for i in r)
    return out


def review():
    sys.path.insert(0, str(ROOT / 'tools'))
    import structures as S
    S._sprites.clear()
    S.A = S.Assets()
    tex, refs = sheet_textures()
    parts = [_title('Noctis 0.3 roofs: block family, 12 bloodlines (shingle, stairs, slab, curved eave stairs, ridge cap/half/end, finial, weathervane, eave bracket, gutter)', 2400),
             sheet_blocks(S),
             _title('Textures at 8x: shingle | stair top (rotated to follow the slope) | stair butt | trim.  Vanilla reference: deepslate tiles, stone bricks, oxidized cut copper, spruce planks', 2400)]
    t = Image.new('RGB', (tex.width + 4 * 16 * 4 + 40, tex.height), (22, 20, 28))
    t.paste(tex, (0, 0))
    for i, r in enumerate(refs):
        t.paste(r.resize((64, 64), Image.NEAREST), (tex.width + 20 + (i % 2) * 70, 30 + (i // 2) * 70))
    parts += [t, _title('Gable (even ridge, vane) and hip built with T.gable/hip(line=...)', 2400), sheet_scenes(S),
              _title('Tent pieces: Vesper, Frostfang, Dawnwatch (roof, ridge, pole)', 2400), sheet_tents(S)]
    ba = SCR / 'roof_before_after'
    if ba.exists() and any(ba.glob('*.png')):
        parts += [_title('Existing structures before / after tools/roof_dressing.py: vesper manor, vesper town manor, dawn bastion chapel, frostfang longhouses, arcanum observatory, nightblade hideout', 2400),
                  sheet_before_after()]
    out = _stack(parts)
    k = min(1.0, 7900 / max(out.size))
    if k < 1:
        out = out.resize((int(out.width * k), int(out.height * k)), Image.LANCZOS)
    dst = ROOT / 'docs/gallery/roofs-0.3.png'
    out.save(dst)
    print('wrote', dst, out.size)


if __name__ == '__main__':
    build()
    if '--review' in sys.argv:
        review()
