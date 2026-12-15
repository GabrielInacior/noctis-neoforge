"""Client and data resources for the dungeon furnishings in br.noctis.Crypt.

Run from the project root: python tools/crypt.py [--review]. Writes block textures, block and item
models, blockstates, item definitions, block loot, a few recipes under recipe/crypt, English names
and the mineable tags. Lang and tag files are read, merged and written back so other generators keep
their keys. With --review it renders every block in 3D beside vanilla references into
docs/gallery/crypt-0.3.png. Uses Pillow only (the review reads vanilla models from the 26.1 jar).

Light comes from the top left. Every material is a six-step ramp, 0 outline to 5 highlight, in the
same value range as vanilla stone, bone, iron and gold so the props sit beside vanilla blocks.
Vanilla textures are referenced, never copied (cobweb, chain, candle, soul fire).
"""
import json
import math
import re
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atelier import RES, TEX, rgb
import decor as dc
from gore import E, block_model, facing_state, item_def, put, no, hsh, vnoise, chain as gore_chain

A = RES / 'assets/noctis'
D = RES / 'data/noctis'
MC = RES / 'data/minecraft/tags/block'
ROOT = Path(__file__).resolve().parents[1]
JAVA = (ROOT / 'src/main/java/br/noctis/Crypt.java').read_text(encoding='utf-8')
WIRED = 'Crypt.init(' in (ROOT / 'src/main/java/br/noctis/Noctis.java').read_text(encoding='utf-8')

# ------------------------------------------------------------------ ramps
STONE = ['#17151a', '#28252c', '#3a3640', '#4f4a55', '#67616d', '#847d89']     # crypt limestone, cool grey
PALE = ['#2e2b2a', '#4e4a46', '#716b64', '#958e84', '#b8b0a4', '#d9d2c4']      # effigy marble
BONE = ['#3b3326', '#6a5d48', '#998a6c', '#c3b493', '#ddd0b0', '#f3ead2']
IRON = ['#0e0d11', '#1c1a20', '#2c2932', '#403c47', '#58535f', '#7a7482']
RUST = ['#2a1208', '#46200e', '#673216', '#8a4820', '#ad632e']
WOOD = ['#140c07', '#24160d', '#382315', '#4e3220', '#66442c', '#82593a']
ROPE = ['#2b2014', '#47371f', '#66522e', '#86703f', '#a58d54', '#c2aa6e']
BRASS = ['#2c1a08', '#563610', '#87591c', '#b6842a', '#e0b44a', '#fff0a6']
GOLD = ['#3c2207', '#6d4311', '#a86c1a', '#dd9d2a', '#f7d257', '#fff8be']
BLOOD = ['#1a0306', '#38060c', '#5c0b13', '#84101b', '#ab1a24', '#d23a38']
WAX = ['#4a3e30', '#7a6c58', '#a89a80', '#cbbfa4', '#e6dcc4', '#fbf6e8']
FLAME = ['#7a2a08', '#c4520c', '#f08a1c', '#ffc040', '#ffe890', '#fffbe0']
RUNE = ['#1c0830', '#3c1066', '#6a20a8', '#9a44e0', '#c88aff', '#f2dcff']    # violet rune light
RITE = ['#2a0204', '#5a060c', '#9a1018', '#d82a22', '#ff7044', '#ffd2a0']    # blood-fire circle
CLAY = ['#1d0f0b', '#3a1d14', '#5c2f1e', '#7d432a', '#9e5a38', '#c07a50']
VELV = ['#12040a', '#2a0812', '#46101e', '#64182a', '#842238', '#a83448']
GLASS_V = ['#1a0f2c', '#2e1a4e', '#4a2a78', '#6a40a4', '#9068c8', '#c0a0ec']
GLASS_G = ['#0c2014', '#16381f', '#22552e', '#3a7a44', '#5ea464', '#9ad49a']
LEAD = '#141218'


def C(c, a=255):
    c = rgb(c) if isinstance(c, str) else c
    return c[:3] + (a,)


def canvas(w=16, h=16):
    return Image.new('RGBA', (w, h), (0, 0, 0, 0))


def P(im, x, y, c, a=255):
    if 0 <= x < im.width and 0 <= y < im.height:
        im.putpixel((x, y), C(c, a))


def noise_fill(im, ramp, seed, lo=2, hi=3, s=2.4, box=None, grit=.18):
    x0, y0, x1, y1 = box or (0, 0, im.width - 1, im.height - 1)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            v = vnoise(x, y, seed, s) * .75 + hsh(x, y, seed + 3) * .25
            k = lo + min(hi - lo, int(v * (hi - lo + 1)))
            if hsh(x, y, seed + 11) < grit * .25:
                k = max(0, k - 1)
            P(im, x, y, ramp[k])
    return im


def bevel(im, x0, y0, x1, y1, r, lit=4, dark=1):
    for x in range(x0, x1 + 1):
        P(im, x, y0, r[lit])
        P(im, x, y1, r[dark])
    for y in range(y0, y1 + 1):
        P(im, x0, y, r[lit])
        P(im, x1, y, r[dark])


def grid(rows, legend):
    h, w = len(rows), len(rows[0])
    im = canvas(w, h)
    for y, r in enumerate(rows):
        assert len(r) == w, (y, r)
        for x, k in enumerate(r):
            if k != '.':
                P(im, x, y, legend[k])
    return im


def L(*pairs):
    out = {}
    for keys, r in pairs:
        for k, c in zip(keys, r):
            out[k] = c
    return out


# ------------------------------------------------------------------ textures
def ashlar(ramp, seed, courses=(0, 4, 8, 12), cracks=True):
    """Coursed stone blocks with mortar joints and chipped arrises."""
    im = noise_fill(canvas(), ramp, seed, 2, 4)
    for i, y in enumerate(courses):
        for x in range(16):
            P(im, x, y, ramp[1])
            if y + 1 < 16:
                P(im, x, y + 1, ramp[4] if hsh(x, y, seed) < .7 else ramp[3])
        off = 0 if i % 2 == 0 else 8
        for yy in range(y + 1, min(16, (courses[i + 1] if i + 1 < len(courses) else 16))):
            for xx in ((off + 0) % 16, (off + 8) % 16):
                P(im, xx, yy, ramp[1])
                P(im, (xx + 1) % 16, yy, ramp[4] if yy == y + 1 else ramp[3])
    if cracks:
        x, y = int(hsh(seed, 1) * 12) + 2, int(hsh(seed, 2) * 10) + 3
        for _ in range(5):
            P(im, x, y, ramp[0])
            x += 1 if hsh(x, y, seed) < .6 else 0
            y += 1
    return im


def tex_crypt_stone():
    return ashlar(STONE, 41)


def tex_crypt_panel():
    """Sarcophagus side: a moulded frame with two blind pointed arches and a cross."""
    im = noise_fill(canvas(), STONE, 7, 2, 3)
    bevel(im, 0, 0, 15, 15, STONE, 4, 0)
    bevel(im, 1, 1, 14, 14, STONE, 1, 4)
    for cx in (4, 11):
        for y in range(5, 13):
            P(im, cx - 2, y, STONE[1]); P(im, cx + 2, y, STONE[4])
            for x in range(cx - 1, cx + 2):
                P(im, x, y, STONE[2] if (x + y) % 3 else STONE[1])
        P(im, cx - 1, 4, STONE[1]); P(im, cx, 3, STONE[1]); P(im, cx + 1, 4, STONE[4])
        P(im, cx, 4, STONE[1])
    for y in range(4, 12):
        P(im, 7, y, STONE[4]); P(im, 8, y, STONE[1])
    for x in range(6, 10):
        P(im, x, 6, STONE[4])
    P(im, 9, 6, STONE[1])
    return im


def tex_effigy():
    """Lid of the sarcophagus seen from above: an effigy of a robed knight holding a sword, head north."""
    rows = [
        '0111111111111110',
        '1433333333333341',
        '1432222222222341',
        '1432224554222341',
        '1432245555422341',
        '1432224554222341',
        '1432343333432341',
        '1432433553342341',
        '1432435555342341',
        '1432433553342341',
        '1432433553342341',
        '1432433553342341',
        '1432433333342341',
        '1432244334422341',
        '1433333333333341',
        '0111111111111110',
    ]
    im = grid(rows, L(('012345', PALE)))
    # sword blade and hilt in iron down the middle of the body
    for y in range(6, 13):
        P(im, 7, y, IRON[4]); P(im, 8, y, IRON[3])
    for x in range(6, 10):
        P(im, x, 7, GOLD[3])
    P(im, 7, 6, GOLD[4]); P(im, 8, 6, GOLD[2])
    return im


def tex_crypt_slab():
    """Plain dressed stone for lids and plinths."""
    im = noise_fill(canvas(), STONE, 5, 3, 4)
    bevel(im, 0, 0, 15, 15, STONE, 5, 1)
    return im


def tex_bones():
    """Jumbled bones and skulls on dark earth, for open coffins and ossuary niches."""
    im = noise_fill(canvas(), ['#0c0a0a', '#151111', '#1f1918', '#2a2220', '#352b28', '#40342f'], 3, 1, 2)
    r = BONE
    for i in range(9):
        x0, y0 = int(hsh(i, 1) * 14), int(hsh(i, 2) * 14)
        dx, dy = (1, 0) if hsh(i, 3) < .5 else (1, 1) if hsh(i, 4) < .5 else (0, 1)
        n = 3 + int(hsh(i, 5) * 4)
        for k in range(n):
            P(im, x0 + dx * k, y0 + dy * k, r[3 if k % 2 else 4])
        P(im, x0 - 1, y0, r[4]); P(im, x0 + dx * n, y0 + dy * n, r[3])
    skull(im, 9, 8)
    skull(im, 2, 3)
    return im


def skull(im, x, y, r=BONE):
    s = ['.3443.', '344443', '400400', '344443', '.3333.', '.3.3.']
    for j, row in enumerate(s):
        for i, k in enumerate(row):
            if k != '.':
                P(im, x + i, y + j, r[int(k)] if k != '0' else '#0a0806')


def tex_ossuary():
    """Catacomb wall: courses of stacked long bones and rows of skulls set in dark mortar."""
    im = canvas()
    for y in range(16):
        for x in range(16):
            P(im, x, y, '#100d0c' if hsh(x, y, 9) < .5 else '#171211')
    r = BONE
    # two rows of femurs end-on and side-on
    for row in (0, 9):
        for x in range(16):
            for yy in (row, row + 1):
                k = 3 + (1 if (x + yy) % 3 == 0 else 0) - (1 if hsh(x, yy, 4) < .2 else 0)
                P(im, x, yy, r[k])
            if x % 4 == 0:
                P(im, x, row, r[5]); P(im, x, row + 1, r[2])
        for x in range(0, 16, 2):
            P(im, x, row + 2, r[2] if hsh(x, row) < .6 else '#100d0c')
    # skull rows
    for y0, off in ((3, 0), (12, 4)):
        for x0 in range(off - 4, 16, 8):
            for j, line in enumerate(['.3443.', '344443', '400400', '.3443.']):
                for i, k in enumerate(line):
                    if k != '.' and 0 <= x0 + i < 16 and y0 + j < 16:
                        P(im, x0 + i, y0 + j, r[int(k)] if k != '0' else '#050404')
            for i in range(1, 5):
                if 0 <= x0 + i < 16 and y0 + 4 < 16:
                    P(im, x0 + i, y0 + 4, r[2] if i % 2 else '#0a0807')
    # a few gap fillers: knuckle bones
    for i in range(8):
        x, y = int(hsh(i, 21) * 16), int(hsh(i, 22) * 16)
        if im.getpixel((x, y))[0] < 40:
            P(im, x, y, r[2])
    return im


def tex_rune_base():
    """Dark flagstone in four slabs."""
    R = ['#141218', '#201d25', '#2c2833', '#39343f', '#48424f', '#5a5363']
    im = noise_fill(canvas(), R, 13, 2, 3)
    for i in range(16):
        P(im, i, 0, R[1]); P(im, 0, i, R[1]); P(im, i, 8, R[1]); P(im, 8, i, R[1])
        P(im, i, 1, R[4] if i % 8 else R[1]); P(im, 1, i, R[4] if i % 8 else R[1])
        P(im, i, 9, R[4] if i % 8 else R[1]); P(im, 9, i, R[4] if i % 8 else R[1])
    return im


def tex_rune_glow():
    """Emissive overlay: an engraved circle and four sigils that glow violet."""
    im = canvas()
    for a in range(64):
        t = a / 64 * math.tau
        x, y = 7.5 + math.cos(t) * 5.5, 7.5 + math.sin(t) * 5.5
        P(im, round(x), round(y), RUNE[3])
    for (cx, cy) in ((7, 7),):
        for d in range(-2, 3):
            P(im, cx + d, cy, RUNE[4]); P(im, cx + 1, cy + d, RUNE[4])
        P(im, cx, cy - 2, RUNE[5]); P(im, cx + 1, cy + 2, RUNE[5])
    for x, y in ((2, 2), (12, 2), (2, 12), (12, 12)):
        P(im, x, y, RUNE[4]); P(im, x + 1, y + 1, RUNE[3]); P(im, x + 1, y, RUNE[5])
    for (x, y) in ((7, 1), (14, 7), (8, 14), (1, 8)):
        P(im, x, y, RUNE[2])
    return im


def tex_iron():
    """Riveted dark iron plate with rust bleeding from the rivets."""
    im = noise_fill(canvas(), IRON, 17, 2, 3)
    for y in range(16):
        P(im, 0, y, IRON[1]); P(im, 15, y, IRON[1])
    for y in (0, 15):
        for x in range(16):
            P(im, x, y, IRON[1])
    for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13), (7, 2), (7, 13)):
        P(im, x, y, IRON[5]); P(im, x + 1, y + 1, IRON[0])
        for k in range(1, 3):
            if hsh(x, y, k) < .7:
                P(im, x, y + 1 + k, RUST[1 + k])
    return im


def tex_maiden_face():
    """Front of the iron maiden: a stern mask in hammered iron over two hinged doors."""
    im = tex_iron()
    for y in range(16):
        P(im, 7, y, IRON[0]); P(im, 8, y, IRON[4])
    face = [
        '....455554....',
        '...45444445...',
        '..4543333454..',
        '..4400330044..',
        '..4433333344..',
        '..4433443344..',
        '...44300344...',
        '....433334....',
        '.....4444.....',
    ]
    for j, row in enumerate(face):
        for i, k in enumerate(row):
            if k != '.':
                P(im, 1 + i, 1 + j, IRON[int(k)] if k != '0' else '#050405')
    for y in (11, 13):
        for x in range(2, 14):
            P(im, x, y, IRON[4] if x % 3 else IRON[1])
    P(im, 6, 4, BLOOD[4]); P(im, 9, 4, BLOOD[4]); P(im, 6, 5, BLOOD[3])
    return im


def tex_spikes():
    im = canvas()
    for y in range(16):
        for x in range(16):
            if (x % 4 in (1, 2)) and (y % 4 in (1, 2)):
                P(im, x, y, IRON[5] if (x % 4, y % 4) == (1, 1) else IRON[3])
            else:
                P(im, x, y, IRON[1])
    for x, y in ((5, 5), (9, 9), (13, 5)):
        P(im, x, y, BLOOD[4]); P(im, x, y + 1, BLOOD[3]); P(im, x, y + 2, BLOOD[2])
    return im


def tex_wood():
    im = canvas()
    for y in range(16):
        for x in range(16):
            v = math.sin(y * 1.7 + math.sin(x * .3 + y) * .8)
            k = 3 + (1 if v > .7 else -1 if v < -.6 else 0)
            if x % 8 == 0:
                k = 1
            P(im, x, y, WOOD[k])
    for x in (3, 11):
        P(im, x, 2, IRON[4]); P(im, x, 13, IRON[4])
    return im


def tex_rope():
    im = canvas()
    for y in range(16):
        for x in range(16):
            k = 2 + ((x + y) % 4 > 1) + (1 if (x + y) % 4 == 3 else 0)
            P(im, x, y, ROPE[min(5, k)])
    return im


def tex_brass_pipe():
    """Organ pipe: vertical brass with a bright sheen down the left third and a dark mouth."""
    im = canvas()
    for y in range(16):
        for x in range(16):
            col = x % 4
            k = [2, 4, 3, 1][col]
            if hsh(x, y, 31) < .12:
                k = max(1, k - 1)
            P(im, x, y, BRASS[k])
    return im


def tex_pipe_mouth():
    im = tex_brass_pipe()
    for y in range(9, 13):
        for x in range(16):
            if x % 4 in (1, 2):
                P(im, x, y, '#120a04' if y > 9 else BRASS[1])
    for x in range(16):
        if x % 4 in (1, 2):
            P(im, x, 8, BRASS[5])
    return im


def tex_organ_case():
    """Carved dark wood casework with gilt beading."""
    im = canvas()
    for y in range(16):
        for x in range(16):
            v = math.sin(x * 1.4 + math.sin(y * .4 + x) * .9)
            P(im, x, y, VELV[0] if False else WOOD[2 + (1 if v > .7 else 0)])
    bevel(im, 0, 0, 15, 15, WOOD, 4, 0)
    for x in range(1, 15):
        P(im, x, 1, GOLD[3] if x % 2 else GOLD[2])
        P(im, x, 14, GOLD[2] if x % 2 else GOLD[1])
    for (x, y) in ((4, 7), (11, 7)):
        P(im, x, y, GOLD[4]); P(im, x - 1, y + 1, GOLD[2]); P(im, x + 1, y + 1, GOLD[2]); P(im, x, y + 2, GOLD[3])
    return im


def tex_candle():
    im = canvas()
    for y in range(16):
        for x in range(16):
            k = 3 if x % 4 in (1, 2) else 2
            if x % 4 == 1:
                k = 4
            P(im, x, y, WAX[k])
    for x, y in ((1, 2), (5, 5), (9, 1), (13, 6)):
        for k in range(3):
            P(im, x, y + k, WAX[5])
    return im


def tex_flame():
    rows = [
        '................',
        '.......5........',
        '......55........',
        '......545.......',
        '.....5445.......',
        '.....44345......',
        '....443345......',
        '....4332344.....',
        '....3322234.....',
        '....3221123.....',
        '....3210123.....',
        '.....21012......',
        '.....210012.....',
        '......1001......',
        '.......00.......',
        '................',
    ]
    return grid(rows, L(('012345', FLAME)))


def tex_bone_frame():
    """Lashed long bones for the throne frame."""
    im = canvas()
    for y in range(16):
        for x in range(16):
            P(im, x, y, '#14100c')
    for x0 in (0, 4, 8, 12):
        for y in range(16):
            P(im, x0, y, BONE[2]); P(im, x0 + 1, y, BONE[4]); P(im, x0 + 2, y, BONE[3])
        for y in (0, 15):
            P(im, x0, y, BONE[4]); P(im, x0 + 1, y, BONE[5]); P(im, x0 + 2, y, BONE[4]); P(im, x0 + 3, y, BONE[3])
        for y in (5, 6, 10, 11):
            P(im, x0 + 1, y, ROPE[2])
    return im


def tex_skull_face():
    rows = [
        '................',
        '.....344443.....',
        '...3445555443...',
        '..344555555443..',
        '..345555555543..',
        '..345444444543..',
        '..340004400043..',
        '..340004400043..',
        '..344444444443..',
        '...34440044443..',
        '...344400444...',
        '....33444433....',
        '....3.3.3.3.....',
        '....3434343.....',
        '.....33333......',
        '................',
    ]
    rows = [r.ljust(16, '.')[:16] for r in rows]
    im = grid(rows, L(('012345', BONE)))
    for (x, y) in ((5, 6), (6, 7), (9, 6), (10, 7)):
        P(im, x, y, '#050404')
    return im


def tex_velvet():
    im = canvas()
    for y in range(16):
        for x in range(16):
            k = 2 + (1 if (x * 3 + y) % 7 == 0 else 0) + (1 if (x + y * 2) % 11 == 0 else 0)
            P(im, x, y, VELV[k])
    for i in range(16):
        P(im, i, 0, GOLD[2]); P(im, i, 15, GOLD[1])
    return im


def tex_ritual():
    """Floor decal: a double circle of blood with an inscribed pentacle and runes at the points."""
    im = canvas()
    def ring(r, k):
        for a in range(160):
            t = a / 160 * math.tau
            P(im, round(7.5 + math.cos(t) * r), round(7.5 + math.sin(t) * r), RITE[k])
    ring(7.4, 2); ring(6.4, 3)
    pts = [(7.5 + math.cos(-math.pi / 2 + i * math.tau / 5) * 6.0, 7.5 + math.sin(-math.pi / 2 + i * math.tau / 5) * 6.0) for i in range(5)]
    for i in range(5):
        a, b = pts[i], pts[(i + 2) % 5]
        for s in range(24):
            f = s / 23
            P(im, round(a[0] + (b[0] - a[0]) * f), round(a[1] + (b[1] - a[1]) * f), RITE[4])
    for x, y in pts:
        P(im, round(x), round(y), RITE[5])
    P(im, 7, 7, RITE[5]); P(im, 8, 8, RITE[4]); P(im, 7, 8, RITE[3]); P(im, 8, 7, RITE[3])
    return im


def tex_chandelier_iron():
    im = canvas()
    for y in range(16):
        for x in range(16):
            P(im, x, y, IRON[2 + (1 if (x + y) % 5 == 0 else 0)])
    for x in range(16):
        P(im, x, 0, IRON[4]); P(im, x, 15, IRON[1])
    return im


def tex_grotesque():
    """Weathered dark stone with moss in the crevices for the gargoyle."""
    im = noise_fill(canvas(), STONE, 61, 2, 4, s=1.8)
    for i in range(14):
        x, y = int(hsh(i, 61) * 16), int(hsh(i, 62) * 16)
        P(im, x, y, '#2f3a26' if i % 2 else '#3c4a2e')
    return im


def tex_grotesque_face():
    im = tex_grotesque()
    rows = [
        '..1......1..',
        '.141....141.',
        '.1441441441.',
        '..34444443..',
        '..40344304..',
        '..44444444..',
        '..34000043..',
        '..3x0x0x03..',
        '...333333...',
    ]
    for j, row in enumerate(rows):
        for i, k in enumerate(row):
            if k == 'x':
                P(im, 2 + i, 3 + j, BONE[4])
            elif k != '.':
                P(im, 2 + i, 3 + j, STONE[int(k)] if k != '0' else '#060507')
    P(im, 5, 7, '#a01020'); P(im, 10, 7, '#a01020')
    return im


def tex_column():
    """Fluted column shaft."""
    im = canvas()
    for y in range(16):
        for x in range(16):
            k = [4, 3, 3, 2][x % 4]
            if hsh(x, y, 71) < .15:
                k -= 1
            P(im, x, y, PALE[k])
    for i in range(5):
        x, y = int(hsh(i, 72) * 15), int(hsh(i, 73) * 13)
        P(im, x, y, PALE[1]); P(im, x + 1, y + 1, PALE[1]); P(im, x + 1, y + 2, PALE[0])
    return im


def tex_column_break():
    """Broken top: rough fracture."""
    im = noise_fill(canvas(), PALE, 74, 1, 4, s=1.4)
    return im


def tex_shelf_front():
    """Shelf with mouldering books, a skull, jars and hanging cobweb strands."""
    im = canvas()
    for y in range(16):
        for x in range(16):
            P(im, x, y, '#0e0907')
    for y in (0, 7, 15):
        for x in range(16):
            P(im, x, y, WOOD[4] if y != 15 else WOOD[2])
            if y + 1 < 16 and y != 15:
                P(im, x, y + 1, WOOD[1])
    for x in (0, 15):
        for y in range(16):
            P(im, x, y, WOOD[3] if x == 0 else WOOD[1])
    books = [('#4a1a18', '#6a2622'), ('#22304a', '#34466a'), ('#3a3018', '#5a4a26'), ('#2a1a30', '#402848'), ('#3e2a14', '#5c3e1e')]
    x = 1
    i = 0
    while x < 9:
        w = 1 + (i % 2)
        a, b = books[i % len(books)]
        h = 5 - (i % 3 == 2)
        for xx in range(x, min(15, x + w)):
            for y in range(7 - h, 7):
                P(im, xx, y, b if xx == x else a)
            P(im, xx, 7 - h + 1, GOLD[2])
        x += w
        i += 1
    skull(im, 9, 2)
    # lower shelf: jars and a leaning tome
    for (jx, col) in ((2, '#3a5a3a'), (5, '#5a2a2a'), (11, '#2a3a5a')):
        for y in range(10, 15):
            P(im, jx, y, col); P(im, jx + 1, y, '#9ab0a0' if y == 11 else col)
        P(im, jx, 9, CLAY[3]); P(im, jx + 1, 9, CLAY[4])
    for y in range(10, 15):
        P(im, 8, y, '#5a2a2a'); P(im, 9, y - 1 if y > 10 else y, '#4a1a18')
    # cobweb strands
    for (x0, y0, dx) in ((1, 1, 1), (14, 8, -1)):
        for k in range(6):
            P(im, x0 + dx * k, y0 + k // 2, '#d8d4cc', 200)
            P(im, x0 + dx * k, y0 + k, '#c8c4bc', 150)
    return im


def tex_shelf_side():
    return tex_wood()


def tex_coins():
    """Gold coins heaped with glints, gems and a few dark gaps."""
    im = canvas()
    for y in range(16):
        for x in range(16):
            v = vnoise(x, y, 81, 1.6)
            k = 2 + int(v * 3)
            P(im, x, y, GOLD[min(5, k)])
    for i in range(10):
        x, y = int(hsh(i, 82) * 15), int(hsh(i, 83) * 15)
        P(im, x, y, GOLD[5]); P(im, x + 1, y, GOLD[3]); P(im, x, y + 1, GOLD[2])
    for (x, y, c) in ((4, 11, '#c01830'), (12, 4, '#2a8ad0'), (9, 13, '#30b050')):
        P(im, x, y, c); P(im, x + 1, y, '#ffffff')
    return im


def tex_gold_plain():
    im = noise_fill(canvas(), GOLD, 84, 3, 4)
    for x in range(16):
        P(im, x, 0, GOLD[5])
    return im


def tex_urn():
    """Bronze funerary urn: verdigris bands and a meander."""
    R = ['#16100a', '#2c2012', '#4a3518', '#6a4c22', '#8c672e', '#b0894a']
    im = noise_fill(canvas(), R, 91, 2, 3)
    for x in range(16):
        P(im, x, 3, R[5]); P(im, x, 4, R[1])
        P(im, x, 12, R[4]); P(im, x, 13, R[1])
        y = 7 + (1 if (x // 2) % 2 else 0)
        P(im, x, y, '#3a8a72'); P(im, x, y + 1, '#2a6a58')
    for i in range(6):
        x = int(hsh(i, 92) * 16)
        P(im, x, 5, '#4aa086')
    return im


def tex_rack_wheel():
    """Spoked wheel face for the rack's winch."""
    im = canvas()
    for a in range(80):
        t = a / 80 * math.tau
        P(im, round(7.5 + math.cos(t) * 7), round(7.5 + math.sin(t) * 7), WOOD[4])
        P(im, round(7.5 + math.cos(t) * 6), round(7.5 + math.sin(t) * 6), WOOD[2])
    for k in range(4):
        t = k * math.pi / 4
        for r in range(1, 6):
            P(im, round(7.5 + math.cos(t) * r), round(7.5 + math.sin(t) * r), WOOD[3])
            P(im, round(7.5 - math.cos(t) * r), round(7.5 - math.sin(t) * r), WOOD[3])
    for x, y in ((7, 7), (8, 8), (7, 8), (8, 7)):
        P(im, x, y, IRON[4])
    return im


def glass_tex(main, second, seed):
    """Leaded diamond quarries in two colours with a bright lozenge at each crossing."""
    im = canvas()
    for y in range(16):
        for x in range(16):
            u, v = (x + y) % 8, (x - y) % 8
            if u == 0 or v == 0:
                P(im, x, y, LEAD)
                continue
            q = ((x + y) // 8 + (x - y + 16) // 8) % 2
            R = main if q else second
            k = 2 + (1 if u < 3 and v < 3 else 0) + (1 if hsh(x, y, seed) < .15 else 0)
            P(im, x, y, R[k], 200)
    for x in range(16):
        P(im, x, 0, LEAD); P(im, 0, x, LEAD)
    return im


def tex_grave_glass():
    return glass_tex(GLASS_V, GLASS_G, 3)


def tex_pane_top():
    im = canvas()
    for y in range(16):
        for x in range(16):
            if 7 <= x <= 8:
                P(im, x, y, LEAD)
    return im


TEXTURES = {
    'crypt_stone': tex_crypt_stone, 'crypt_panel': tex_crypt_panel, 'crypt_effigy': tex_effigy, 'crypt_slab': tex_crypt_slab,
    'crypt_bones': tex_bones, 'ossuary_wall': tex_ossuary, 'crypt_rune_base': tex_rune_base, 'crypt_rune_glow': tex_rune_glow,
    'crypt_iron': tex_iron, 'crypt_maiden_face': tex_maiden_face, 'crypt_spikes': tex_spikes, 'crypt_wood': tex_wood,
    'crypt_rope': tex_rope, 'crypt_pipe': tex_brass_pipe, 'crypt_pipe_mouth': tex_pipe_mouth, 'crypt_organ_case': tex_organ_case,
    'crypt_candle': tex_candle, 'crypt_flame': tex_flame, 'crypt_bone_frame': tex_bone_frame, 'crypt_skull': tex_skull_face,
    'crypt_velvet': tex_velvet, 'crypt_ritual': tex_ritual, 'crypt_chandelier': tex_chandelier_iron, 'crypt_grotesque': tex_grotesque,
    'crypt_grotesque_face': tex_grotesque_face, 'crypt_column': tex_column, 'crypt_column_break': tex_column_break,
    'crypt_shelf_front': tex_shelf_front, 'crypt_coins': tex_coins, 'crypt_gold': tex_gold_plain, 'crypt_urn': tex_urn,
    'crypt_wheel': tex_rack_wheel, 'grave_stained_glass': tex_grave_glass, 'grave_stained_glass_pane_top': tex_pane_top,
}


# ------------------------------------------------------------------ models
def flame(x, y, z, h=3.0, w=2.0, emit=15):
    uv = [4, 1, 11, 15]
    return [E((x - w / 2, y, z), (x + w / 2, y + h, z), 'flame', 'ns', uv=dict(n=uv, s=uv), rot=('y', 45, (x, y, z)), shade=False, emit=emit),
            E((x, y, z - w / 2), (x, y + h, z + w / 2), 'flame', 'ew', uv=dict(e=uv, w=uv), rot=('y', 45, (x, y, z)), shade=False, emit=emit)]


def candle(x, z, y0, y1, w=2.0):
    h = w / 2
    return [E((x - h, y0, z - h), (x + h, y1, z + h), 'wax', 'nsewu')] + flame(x, y1, z, 2.5, 2.0)


def sarcophagus(open_=False):
    t = dict(stone='crypt_stone', panel='crypt_panel', lid='crypt_effigy', slab='crypt_slab', bones='crypt_bones', particle='crypt_stone')
    el = [
        E((0, 0, 0), (16, 2, 16), 'slab', 'nsewud'),                                    # plinth
        E((1, 2, 1), (15, 9, 15), dict(n='panel', s='panel', e='panel', w='panel', d='stone', u='bones' if open_ else 'stone'), 'nsewud'),
    ]
    if open_:
        # hollow: only the walls; the lid slid half off and tilted against the north side
        el = [el[0],
              E((1, 2, 1), (15, 9, 2.5), dict(n='panel', s='stone', e='stone', w='stone', u='slab', d='stone'), 'nsewud'),
              E((1, 2, 13.5), (15, 9, 15), dict(n='stone', s='panel', e='stone', w='stone', u='slab', d='stone'), 'nsewud'),
              E((1, 2, 2.5), (2.5, 9, 13.5), dict(n='stone', s='stone', e='stone', w='panel', u='slab', d='stone'), 'nsewud'),
              E((13.5, 2, 2.5), (15, 9, 13.5), dict(n='stone', s='stone', e='panel', w='stone', u='slab', d='stone'), 'nsewud'),
              E((2.5, 2, 2.5), (13.5, 5, 13.5), 'bones', 'u'),
              E((-1, 8.5, 3), (13, 10.5, 16), dict(u='lid', n='slab', s='slab', e='slab', w='slab', d='slab'), 'nsewud',
                rot=('z', 22.5, (13, 9, 8)))]
    else:
        el.append(E((0.5, 9, 0.5), (15.5, 11, 15.5), dict(u='lid', n='slab', s='slab', e='slab', w='slab', d='slab'), 'nsewud'))
        el.append(E((3, 11, 3), (13, 12, 13), 'lid', 'u', uv=dict(u=[3, 3, 13, 13])))
    return t, el


def iron_maiden():
    t = dict(iron='crypt_iron', face='crypt_maiden_face', spikes='crypt_spikes', chain='minecraft:block/iron_chain', particle='crypt_iron')
    el = [E((1, 0, 4), (15, 1, 13), 'iron', 'nsewud'),
          E((2, 1, 5), (14, 15, 13), dict(n='face', s='iron', e='iron', w='iron', u='iron', d='iron'), 'nsewud'),
          E((4, 15, 6), (12, 16, 12), 'iron', 'nsewu'),
          # the left door hangs ajar, spikes showing on its inner face
          E((1, 1, 2), (2, 15, 9), dict(e='spikes', w='iron', n='iron', s='iron', u='iron', d='iron'), 'nsewud', rot=('y', 22.5, (2, 8, 5))),
          E((6.5, 15, 8.5), (9.5, 16, 8.5), 'iron', 'ns')]
    return t, el


def torture_rack():
    t = dict(wood='crypt_wood', rope='crypt_rope', iron='crypt_iron', wheel='crypt_wheel', blood='gore_blood', particle='crypt_wood')
    el = []
    for x in (1, 13):
        for z in (1, 13):
            el.append(E((x, 0, z), (x + 2, 8, z + 2), 'wood', 'nsewud'))
    el += [E((1, 5, 3), (3, 7, 13), 'wood', 'nsewud'), E((13, 5, 3), (15, 7, 13), 'wood', 'nsewud'),
           E((3, 6, 2), (13, 7, 14), 'wood', 'nsewud'),
           E((3, 7, 2.5), (13, 9, 4.5), 'wood', 'nsewud'), E((3, 7, 11.5), (13, 9, 13.5), 'wood', 'nsewud'),
           E((-0.5, 4, 12), (0.5, 10, 18), 'wheel', 'ew', uv=dict(e=[0, 0, 16, 16], w=[0, 0, 16, 16])),
           E((6, 7, 4.5), (7, 7.5, 11.5), 'rope', 'nsewu'), E((9, 7, 4.5), (10, 7.5, 11.5), 'rope', 'nsewu'),
           E((5, 7.01, 5), (11, 7.02, 11), 'blood', 'u')]
    return t, el


def bone_throne():
    t = dict(bone='crypt_bone_frame', skull='crypt_skull', velvet='crypt_velvet', stone='crypt_slab', particle='crypt_bone_frame')
    el = [E((1, 0, 1), (15, 2, 15), 'stone', 'nsewud'),
          E((2, 2, 2), (14, 7, 14), 'bone', 'nsewud'),
          E((3, 7, 3), (13, 8, 13), 'velvet', 'nsewu'),
          E((2, 7, 12), (14, 16, 14), dict(n='velvet', s='bone', e='bone', w='bone', u='bone', d='bone'), 'nsewud'),
          E((1, 7, 2), (3, 11, 13), 'bone', 'nsewud'), E((13, 7, 2), (15, 11, 13), 'bone', 'nsewud'),
          # skulls crowning the back and the arm ends
          E((5, 16, 11.5), (11, 20, 14.5), dict(n='skull', s='bone', e='bone', w='bone', u='bone', d='bone'), 'nsewud',
            uv=dict(n=[3, 1, 13, 15])),
          E((0.5, 11, 1), (3.5, 14, 4), dict(n='skull', s='bone', e='bone', w='bone', u='bone', d='bone'), 'nsewud', uv=dict(n=[3, 2, 13, 13])),
          E((12.5, 11, 1), (15.5, 14, 4), dict(n='skull', s='bone', e='bone', w='bone', u='bone', d='bone'), 'nsewud', uv=dict(n=[3, 2, 13, 13])),
          # horns
          E((2, 14, 12.5), (4, 21, 13.5), 'bone', 'nsewu', rot=('z', 22.5, (3, 14, 13))),
          E((12, 14, 12.5), (14, 21, 13.5), 'bone', 'nsewu', rot=('z', -22.5, (13, 14, 13)))]
    return t, el


def ritual_circle():
    t = dict(rite='crypt_ritual', particle='crypt_ritual')
    return t, [E((0, .1, 0), (16, .1, 16), 'rite', 'u', uv=dict(u=[0, 0, 16, 16]), emit=12)]


def organ_pipes():
    t = dict(pipe='crypt_pipe', mouth='crypt_pipe_mouth', case='crypt_organ_case', particle='crypt_pipe')
    el = [E((0, 0, 8), (16, 4, 16), 'case', 'nsewud')]
    for i, (x, h) in enumerate(((0.5, 13), (3.5, 16), (6.5, 20), (9.5, 16), (12.5, 13))):
        el.append(E((x, 4, 9), (x + 3, 4 + h, 12), dict(n='mouth', s='pipe', e='pipe', w='pipe', u='case', d='case'), 'nsewud',
                    uv=dict(n=[4, 16 - min(16, h), 7, 16])))
        el.append(E((x + .5, 4 + h, 9.5), (x + 2.5, 5 + h, 11.5), 'pipe', 'nsewu'))
    for i, (x, h) in enumerate(((2, 10), (5, 12), (8, 14), (11, 12))):
        el.append(E((x, 4, 12.5), (x + 3, 4 + h, 15.5), dict(n='mouth', s='pipe', e='pipe', w='pipe', u='case', d='case'), 'nsewud'))
    return t, el


def great_chandelier():
    t = dict(iron='crypt_chandelier', wax='crypt_candle', flame='crypt_flame', chain='minecraft:block/iron_chain', particle='crypt_chandelier')
    el = gore_chain(8, 8, 10, 16)
    el += [E((7, 8, 7), (9, 11, 9), 'iron', 'nsewud')]
    # cross arms and an outer ring
    el += [E((0, 6, 7.5), (16, 7, 8.5), 'iron', 'nsewud'), E((7.5, 6, 0), (8.5, 7, 16), 'iron', 'nsewud')]
    for (x0, z0, x1, z1) in ((1, 1, 15, 2), (1, 14, 15, 15), (1, 2, 2, 14), (14, 2, 15, 14)):
        el.append(E((x0, 5, z0), (x1, 6, z1), 'iron', 'nsewud'))
    for (x, z) in ((1.5, 1.5), (14.5, 1.5), (1.5, 14.5), (14.5, 14.5), (8, 1.5), (8, 14.5), (1.5, 8), (14.5, 8)):
        el += candle(x, z, 6, 9 if (x == 8 or z == 8) else 8)
    el += [E((7.5, 4, 7.5), (8.5, 6, 8.5), 'iron', 'nsewud')]
    return t, el


def grotesque():
    t = dict(stone='crypt_grotesque', face='crypt_grotesque_face', slab='crypt_slab', particle='crypt_grotesque')
    el = [E((2, 0, 2), (14, 3, 14), 'slab', 'nsewud'),
          E((4, 3, 5), (12, 10, 12), 'stone', 'nsewud'),                       # crouched body
          E((3, 3, 3), (6, 7, 6), 'stone', 'nsewud'), E((10, 3, 3), (13, 7, 6), 'stone', 'nsewud'),   # fore claws
          E((5, 9, 2), (11, 15, 7), dict(n='face', s='stone', e='stone', w='stone', u='stone', d='stone'), 'nsewud',
            uv=dict(n=[2, 2, 14, 14])),                                       # head
          E((5, 14, 4), (6, 18, 5), 'stone', 'nsewu', rot=('z', 22.5, (5.5, 14, 4.5))),
          E((10, 14, 4), (11, 18, 5), 'stone', 'nsewu', rot=('z', -22.5, (10.5, 14, 4.5))),
          # folded wings rising behind
          E((1, 7, 8), (4, 16, 13), 'stone', 'nsewud', rot=('z', 22.5, (4, 7, 10))),
          E((12, 7, 8), (15, 16, 13), 'stone', 'nsewud', rot=('z', -22.5, (12, 7, 10)))]
    return t, el


def broken_column():
    t = dict(col='crypt_column', brk='crypt_column_break', slab='crypt_slab', particle='crypt_column')
    el = [E((2, 0, 2), (14, 2, 14), 'slab', 'nsewud'),
          E((3, 2, 3), (13, 11, 13), dict(n='col', s='col', e='col', w='col', u='brk', d='brk'), 'nsewud'),
          E((3, 11, 3), (9, 14, 13), dict(n='col', s='col', e='col', w='col', u='brk', d='brk'), 'nsewud'),
          E((3, 14, 6), (6, 16, 13), dict(n='col', s='col', e='col', w='col', u='brk', d='brk'), 'nsewud'),
          E((11, 0, 0), (15, 2, 3), 'brk', 'nsewu'), E((0, 0, 11), (3, 1.5, 15), 'brk', 'nsewu')]
    return t, el


def cobwebbed_shelf():
    t = dict(front='crypt_shelf_front', side='crypt_wood', web='minecraft:block/cobweb', particle='crypt_wood')
    el = [E((0, 0, 0), (16, 16, 16), dict(n='front', s='side', e='side', w='side', u='side', d='side'), 'nsewud'),
          E((0, 8, -0.01), (8, 16, -0.01), 'web', 'n', uv=dict(n=[0, 0, 8, 8])),
          E((-0.01, 0, 0), (-0.01, 10, 10), 'web', 'w', uv=dict(w=[6, 6, 16, 16]))]
    return t, el


def treasure_pile():
    t = dict(coins='crypt_coins', gold='crypt_gold', velvet='crypt_velvet', particle='crypt_coins')
    el = [E((0, 0, 0), (16, 2, 16), 'coins', 'nsewu'),
          E((2, 2, 2), (14, 4, 13), 'coins', 'nsewu'),
          E((4, 4, 4), (11, 5.5, 10), 'coins', 'nsewu'),
          # goblet
          E((11, 2, 11), (14, 3, 14), 'gold', 'nsewu'), E((12, 3, 12), (13, 6, 13), 'gold', 'nsew'),
          E((11, 6, 11), (14, 9, 14), 'gold', 'nsewu'),
          # crown, tipped
          E((3, 5, 3), (8, 7, 8), 'gold', 'nsewu', rot=('x', 22.5, (5.5, 5, 5.5))),
          E((3, 7, 3), (4, 8, 4), 'gold', 'nsewu'), E((7, 7, 3), (8, 8, 4), 'gold', 'nsewu')]
    return t, el


def crypt_urn():
    t = dict(urn='crypt_urn', particle='crypt_urn')
    el = [E((5, 0, 5), (11, 1, 11), 'urn', 'nsewud'), E((6, 1, 6), (10, 2, 10), 'urn', 'nsewud'),
          E((4, 2, 4), (12, 8, 12), 'urn', 'nsewud'), E((5, 8, 5), (11, 9, 11), 'urn', 'nsewud'),
          E((6, 9, 6), (10, 11, 10), 'urn', 'nsewud'), E((5, 11, 5), (11, 12, 11), 'urn', 'nsewud'),
          E((3, 5, 7), (4, 7, 9), 'urn', 'nsewud'), E((12, 5, 7), (13, 7, 9), 'urn', 'nsewud')]
    return t, el


def skull_candles():
    t = dict(skull='crypt_skull', bone='crypt_bone_frame', wax='crypt_candle', flame='crypt_flame', blood='gore_blood', particle='crypt_skull')
    sk = dict(n='skull', s='bone', e='bone', w='bone', u='bone', d='bone')
    el = [E((2, 0, 3), (8, 5, 9), sk, 'nsewud', uv=dict(n=[3, 1, 13, 15])),
          E((8, 0, 6), (14, 5, 12), sk, 'nsewud', uv=dict(n=[3, 1, 13, 15]), rot=('y', -22.5, (11, 0, 9))),
          E((4, 5, 5), (10, 10, 11), sk, 'nsewud', uv=dict(n=[3, 1, 13, 15])),
          E((3, 0, 10), (7, 1.5, 14), 'bone', 'nsewu')]
    el += candle(7, 8, 10, 13, 2)
    el += candle(4, 5, 5, 8, 1.6)
    el += candle(12, 10, 5, 9, 1.6)
    el += [E((6, 10, 7), (8, 10.01, 9), 'wax', 'u')]
    return t, el


def rune_floor_model():
    t = dict(base='crypt_rune_base', glow='crypt_rune_glow', particle='crypt_rune_base')
    return t, [E((0, 0, 0), (16, 16, 16), 'base', 'nsewud'),
               E((0, 16.01, 0), (16, 16.01, 16), 'glow', 'u', uv=dict(u=[0, 0, 16, 16]), emit=15)]


PROPS = dict(sarcophagus=lambda: sarcophagus(False), open_sarcophagus=lambda: sarcophagus(True), iron_maiden=iron_maiden,
             torture_rack=torture_rack, bone_throne=bone_throne, ritual_circle=ritual_circle, organ_pipes=organ_pipes,
             great_chandelier=great_chandelier, grotesque_statue=grotesque, broken_column=broken_column,
             cobwebbed_shelf=cobwebbed_shelf, treasure_pile=treasure_pile, crypt_urn=crypt_urn, skull_candles=skull_candles)
NAMES = dict(ossuary_wall='Ossuary Wall', crypt_rune_floor='Crypt Rune Floor', grave_stained_glass='Grave Stained Glass',
             grave_stained_glass_pane='Grave Stained Glass Pane', sarcophagus='Sarcophagus', open_sarcophagus='Open Sarcophagus',
             iron_maiden='Iron Maiden', torture_rack='Torture Rack', bone_throne='Bone Throne', ritual_circle='Ritual Circle',
             organ_pipes='Organ Pipes', great_chandelier='Great Chandelier', grotesque_statue='Grotesque Statue',
             broken_column='Broken Column', cobwebbed_shelf='Cobwebbed Shelf', treasure_pile='Treasure Pile', crypt_urn='Funerary Urn',
             skull_candles='Skull Candles')
RECIPES = {
    'ossuary_wall': ([['minecraft:stone_bricks', 'minecraft:bone_block']], 2),
    'crypt_rune_floor': ([['minecraft:polished_blackstone', 'minecraft:amethyst_shard']], 1),
    'grave_stained_glass': (['GGG', 'GAG', 'GGG'], {'G': 'minecraft:glass', 'A': 'minecraft:purple_dye'}, 8),
    'grave_stained_glass_pane': (['GGG', 'GGG'], {'G': 'noctis:grave_stained_glass'}, 16),
    'sarcophagus': (['SSS', 'SBS', 'SSS'], {'S': 'minecraft:stone_bricks', 'B': 'minecraft:bone'}, 1),
    'open_sarcophagus': ([['noctis:sarcophagus']], 1),
    'iron_maiden': (['III', 'INI', 'III'], {'I': 'minecraft:iron_ingot', 'N': 'minecraft:iron_bars'}, 1),
    'torture_rack': (['SRS', 'LLL'], {'S': 'minecraft:stick', 'R': 'minecraft:string', 'L': 'minecraft:dark_oak_log'}, 1),
    'bone_throne': (['B  ', 'BWB', 'B B'], {'B': 'minecraft:bone_block', 'W': 'minecraft:red_wool'}, 1),
    'ritual_circle': ([['minecraft:redstone', 'minecraft:bone_meal', 'noctis:blood_vial']], 4),
    'organ_pipes': (['G G', 'GGG', 'PPP'], {'G': 'minecraft:gold_ingot', 'P': 'minecraft:dark_oak_planks'}, 1),
    'great_chandelier': ([' C ', 'IAI', ' I '], {'C': 'minecraft:iron_chain', 'I': 'minecraft:iron_ingot', 'A': 'minecraft:candle'}, 1),
    'grotesque_statue': (['S S', 'SSS', ' S '], {'S': 'minecraft:mossy_stone_bricks'}, 1),
    'broken_column': ([['minecraft:quartz_pillar', 'minecraft:gravel']], 1),
    'cobwebbed_shelf': ([['minecraft:bookshelf', 'minecraft:string']], 1),
    'crypt_urn': ([' C ', 'C C', 'CCC'], {'C': 'minecraft:copper_ingot'}, 1),
    'skull_candles': ([['minecraft:bone_block', 'minecraft:candle', 'minecraft:candle']], 1),
}
AXE = ['torture_rack', 'cobwebbed_shelf', 'organ_pipes']


def java_ids():
    return re.findall(r'add\("(\w+)", Shape\.(\w+)', JAVA)


def write_recipe(id):
    r = RECIPES[id]
    if len(r) == 3:
        pattern, key, count = r
        v = dict(type='minecraft:crafting_shaped', category='building', pattern=pattern, key=key, result=dict(id=no(id), count=count))
    else:
        ings, count = r
        v = dict(type='minecraft:crafting_shapeless', category='building', ingredients=ings[0], result=dict(id=no(id), count=count))
    put(D / 'recipe/crypt' / (id + '.json'), v)


def tag(path, ids):
    p = MC / (path + '.json')
    v = json.loads(p.read_text(encoding='utf-8')) if p.exists() else dict(replace=False, values=[])
    v['values'] = list(dict.fromkeys(v['values'] + [no(i) for i in ids]))
    put(p, v)


def loot(id):
    pool = dict(rolls=1.0, bonus_rolls=0.0, entries=[dict(type='minecraft:item', name=no(id))], conditions=[dict(condition='minecraft:survives_explosion')])
    if 'glass' in id:
        pool['conditions'] = [dict(condition='minecraft:match_tool', predicate=dict(predicates={'minecraft:enchantments': [dict(enchantments='minecraft:silk_touch', levels=dict(min=1))]}))]
    put(D / 'loot_table/blocks' / (id + '.json'), dict(type='minecraft:block', pools=[pool], random_sequence=no('blocks/' + id)))


def pane_files(id, glass):
    """Clone of the vanilla pane blockstate and its five models with our glass and lead top."""
    put(A / 'blockstates' / (id + '.json'), {'multipart': [
        {'apply': {'model': no(f'block/{id}_post')}},
        {'apply': {'model': no(f'block/{id}_side')}, 'when': {'north': 'true'}},
        {'apply': {'model': no(f'block/{id}_side'), 'y': 90}, 'when': {'east': 'true'}},
        {'apply': {'model': no(f'block/{id}_side_alt')}, 'when': {'south': 'true'}},
        {'apply': {'model': no(f'block/{id}_side_alt'), 'y': 90}, 'when': {'west': 'true'}},
        {'apply': {'model': no(f'block/{id}_noside')}, 'when': {'north': 'false'}},
        {'apply': {'model': no(f'block/{id}_noside_alt')}, 'when': {'east': 'false'}},
        {'apply': {'model': no(f'block/{id}_noside_alt'), 'y': 90}, 'when': {'south': 'false'}},
        {'apply': {'model': no(f'block/{id}_noside'), 'y': 270}, 'when': {'west': 'false'}}]})
    for part in ('post', 'side', 'side_alt', 'noside', 'noside_alt'):
        put(A / 'models/block' / f'{id}_{part}.json', dict(parent=f'minecraft:block/template_glass_pane_{part}', render_type='minecraft:translucent',
                                                          textures=dict(pane=no('block/' + glass), edge=no('block/' + id + '_top'))))
    put(A / 'models/item' / (id + '.json'), dict(parent='minecraft:item/generated', textures=dict(layer0=no('block/' + glass))))
    item_def(id, 'item/' + id)


def write():
    tex = {}
    for name, fn in TEXTURES.items():
        im = fn()
        tex[name] = im
        p = TEX / 'block' / (name + '.png')
        p.parent.mkdir(parents=True, exist_ok=True)
        im.save(p)
    ids = java_ids()
    assert {i for i, _ in ids} == set(PROPS) | {'ossuary_wall', 'crypt_rune_floor', 'grave_stained_glass', 'grave_stained_glass_pane'}, ids
    lang = {}
    for id, shape in ids:
        lang['block.noctis.' + id] = NAMES[id]
        if shape == 'PROP':
            t, el = PROPS[id]()
            block_model(id, t, el, render='minecraft:cutout')
            put(A / 'blockstates' / (id + '.json'), facing_state(id))
            item_def(id, 'block/' + id)
        elif id == 'ossuary_wall':
            put(A / 'models/block/ossuary_wall.json', dict(parent='minecraft:block/cube_all', textures=dict(all=no('block/ossuary_wall'))))
            put(A / 'blockstates/ossuary_wall.json', dict(variants={'': [dict(model=no('block/ossuary_wall')), dict(model=no('block/ossuary_wall'), y=180)]}))
            item_def(id, 'block/' + id)
        elif id == 'crypt_rune_floor':
            t, el = rune_floor_model()
            block_model(id, t, el, render='minecraft:cutout')
            put(A / 'blockstates' / (id + '.json'), dict(variants={'': [dict(model=no('block/' + id), y=y) if y else dict(model=no('block/' + id)) for y in (0, 90, 180, 270)]}))
            item_def(id, 'block/' + id)
        elif id == 'grave_stained_glass':
            put(A / 'models/block/grave_stained_glass.json', dict(parent='minecraft:block/cube_all', render_type='minecraft:translucent',
                                                                 textures=dict(all=no('block/grave_stained_glass'))))
            put(A / 'blockstates/grave_stained_glass.json', dict(variants={'': dict(model=no('block/grave_stained_glass'))}))
            item_def(id, 'block/' + id)
        else:
            pane_files(id, 'grave_stained_glass')
        loot(id)
        if id in RECIPES and WIRED:
            write_recipe(id)
    # Tags and recipes name the blocks as registry entries: only write them once Noctis calls Crypt.init().
    if WIRED:
        tag('mineable/axe', AXE)
        tag('mineable/pickaxe', [i for i, s in ids if i not in AXE and 'glass' not in i])
    else:
        for f in (D / 'recipe/crypt').glob('*.json') if (D / 'recipe/crypt').exists() else []:
            f.unlink()
    p = A / 'lang/en_us.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    d.update(lang)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding='utf-8')
    return tex, ids


# ------------------------------------------------------------------ review
def parts_for(id):
    if id.endswith('_pane'):
        return [dc.Part(no(f'block/{id}_post')), dc.Part(no(f'block/{id}_side')), dc.Part(no(f'block/{id}_side_alt'))]
    return [dc.Part(no('block/' + id))]


def gallery(path, tex, ids):
    cell, size = 200, 184
    cols = 6
    rows = (len(ids) + cols - 1) // cols
    W = cols * cell + 16
    out = Image.new('RGBA', (W, 3000), (34, 30, 38, 255))
    d = ImageDraw.Draw(out)
    d.text((10, 10), 'Noctis 0.3 - crypt furnishings for the giant dungeons (br.noctis.Crypt). 3D from the front-left, grey = vanilla 139.', fill=(255, 210, 140))
    y = 34
    for i, (id, _) in enumerate(ids):
        x0, y0 = 8 + (i % cols) * cell, y + (i // cols) * (cell + 18)
        d.rectangle([x0, y0, x0 + size - 1, y0 + size - 1], fill=(139, 139, 139, 255))
        parts = parts_for(id)
        zoom = .8 if id in ('bone_throne', 'organ_pipes') else 1.0
        out.alpha_composite(dc.render(parts, size, zoom=zoom), (x0, y0))
        d.text((x0 + 2, y0 + size + 2), f'{id}', fill=(232, 224, 208))
    y += rows * (cell + 18) + 10
    d.text((10, y), 'Vanilla at the same scale: bookshelf, chest, chiseled stone bricks, lantern, bone block, iron bars, cobweb, gold block', fill=(255, 210, 140))
    y += 18
    x = 8
    for ref in ('bookshelf', 'chest', 'chiseled_stone_bricks', 'lantern', 'bone_block', 'iron_bars_post', 'cobweb', 'gold_block'):
        d.rectangle([x, y, x + 139, y + 139], fill=(139, 139, 139, 255))
        try:
            out.alpha_composite(dc.render([dc.Part('minecraft:block/' + ref)], 140), (x, y))
        except Exception:
            pass
        x += 146
    y += 150
    d.text((10, y), 'Textures at 6x', fill=(255, 210, 140))
    y += 18
    for i, (name, im) in enumerate(tex.items()):
        x0, y0 = 8 + (i % 12) * 100, y + (i // 12) * 116
        d.rectangle([x0, y0, x0 + 95, y0 + 95], fill=(139, 139, 139, 255))
        out.alpha_composite(im.resize((96, 96), Image.NEAREST), (x0, y0))
        d.text((x0, y0 + 98), name.replace('crypt_', '')[:15], fill=(220, 214, 200))
    y += ((len(tex) + 11) // 12) * 116
    out = out.crop((0, 0, W, y + 8))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    out.convert('RGB').save(path)


def main():
    tex, ids = write()
    if '--review' in sys.argv:
        gallery(ROOT / 'docs/gallery/crypt-0.3.png', tex, ids)
    print(f'crypt ok: {len(ids)} blocks, {len(tex)} textures' + ('' if WIRED else ' (Crypt.init() not wired yet: no tags or recipes)'))


if __name__ == '__main__':
    main()
