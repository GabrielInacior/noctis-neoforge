"""Hand-authored busts for the speakers who have no body in the world (DialogueScreen). Every picture is composed from
half grids (the right edge of a row is the middle of the face, mirrored), with a recipe per character. The order and the
names come from Portraits.java; run through tools/ui_kit.py."""
import re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
W, H, COLS = 40, 48, 8

# (dark, mid, light) ramps; the outline is shared
OUT = (22, 14, 24, 255)
SKIN = {'fair': ((176, 112, 100), (222, 164, 136), (244, 196, 164)), 'tan': ((132, 80, 62), (182, 118, 84), (212, 150, 108)),
        'dark': ((74, 46, 46), (112, 72, 60), (144, 96, 76)), 'pale': ((136, 128, 156), (188, 180, 196), (220, 214, 222)),
        'old': ((150, 100, 98), (196, 148, 130), (222, 178, 156))}
HAIR = {'black': ((24, 18, 30), (48, 38, 56), (80, 66, 88)), 'brown': ((54, 32, 30), (94, 58, 42), (132, 88, 58)),
        'red': ((92, 32, 26), (156, 62, 34), (206, 104, 48)), 'blond': ((148, 104, 52), (204, 162, 80), (238, 208, 122)),
        'grey': ((92, 90, 108), (142, 140, 156), (190, 188, 200)), 'white': ((150, 150, 172), (204, 204, 218), (240, 240, 246))}
CLOTH = {'wine': ((52, 16, 34), (94, 28, 50), (136, 46, 66)), 'night': ((22, 24, 46), (40, 46, 78), (64, 74, 114)),
         'moss': ((28, 42, 34), (50, 72, 50), (78, 104, 68)), 'leather': ((50, 32, 24), (86, 56, 38), (124, 84, 54)),
         'ash': ((40, 38, 48), (68, 66, 78), (102, 98, 112)), 'linen': ((128, 114, 108), (178, 164, 150), (214, 202, 184)),
         'black': ((16, 12, 20), (34, 28, 42), (58, 48, 68)), 'red': ((86, 20, 26), (146, 36, 40), (194, 64, 56)),
         'gold': ((112, 76, 30), (170, 124, 46), (220, 178, 78)), 'teal': ((18, 52, 58), (30, 88, 92), (58, 132, 130))}

# name: (first row, half grid). s/S/z skin mid, dark, light; h/H/j hair; c/C/d cloth; g/G/i head gear; m metal; a accent
FACE = (9, '''
..............kkkkkk
............kkssssss
...........kssssszzz
..........kssssszzzz
..........kssssszzzz
.........kssssssssss
.........ksssssssSSS
.........kssssssssss
........kksssskwekss
.......ksSssssssssss
.......ksSssssssssSs
........kksssssssSzs
.........ksssssssSzs
.........ksssssssSss
.........ksssssssSSS
..........ksssssssss
..........kssssskkkk
...........ksssssSSS
............kssssssz
.............ksssssS
..............kkssss
................kkkk
''')
NECK = (30, '''
..............kSssss
..............kSSsss
..............kSSSss
..............kSSSSs
..............kkSSSS
''')
BODY = (34, '''
..............kccccc
...........kkkcddccc
........kkkccccddccc
......kkccccccccddcc
....kkcccccccccccddc
...kccccccCcccccccdd
..kcccccccCccccccccd
..kccccccCCccccccccc
.kcccccccCcccccccccc
.kcccccccCcccccccccc
.kccccccCCcccccccccc
.kccccccCccccccccccc
.kccccccCccccccccccc
.kccccccCccccccccccc
''')

HAIRS = {
    'short': (6, '''
..............kkkkkk
............kkhhhhhh
..........kkhhhhjjjj
.........khhhhjjjhhh
........khhhhjhhhhhh
........khhhhhhhhhhh
........khhhHHHHhhhh
........khhH....HHHh
........khH........H
........khH.........
........kh..........
.........k..........
'''),
    'long': (6, '''
..............kkkkkk
...........kkkhhhhhh
.........kkhhhhjjjjj
........khhhhjjjhhhh
.......khhhhjhhhhhhh
......khhhhhhhhhhhHh
......khhhhhHHHHHH.H
......khhhhH........
.....khhhhH.........
.....khhhhH.........
.....khjhhH.........
.....khjhhH.........
.....khjhhH.........
.....khjhhH.........
.....khjhhhk........
.....khhhhhk........
.....khhhhhk........
.....khhhHhk........
......khhHhk........
......khhHhhk.......
.......khHHhk.......
.......kHHHk........
........kkk.........
'''),
    'bun': (3, '''
..................kk
................kkhh
...............khjjh
...............khhhh
..............kkHHHH
............kkhhhhhh
..........kkhhjjjjhh
.........khhhjjhhhhh
........khhhhhhhhhhh
........khhhhHHHHHHh
........khhhH.......
........khhH........
........khH.........
........khH.........
.........k..........
'''),
    'braids': (6, '''
..............kkkkkk
...........kkkhhhhhh
.........kkhhhjjjjhH
........khhhjjhhhhhH
.......khhhhhhhhhhHh
.......khhhhHHHHHH..
.......khhhH........
.......khhH.........
.......khhH.........
.......khhH.........
.......khH..........
.......khH..........
......khjhk.........
......kHhHk.........
......khjhk.........
......kHhHk.........
......khjhk.........
......kHhHk.........
......khjhk.........
......kHhHk.........
.......kak..........
.......khhk.........
........kk..........
'''),
    'wild': (4, '''
.............k...k..
...........kkhkkkhkk
.........kkhhhhhhhhh
........khhjjhhjjjhh
......kkhhjhhhjhhhhh
.....khhhhhhhhhhhHhh
......khhhhhHHHhhH.H
.....khhhhhH...HH...
....khhhhhH.........
......khhhH.........
.....khhhhH.........
......khhh..........
.....kkkhh..........
........kk..........
'''),
    'bald': (16, '''
........kk..........
........khH.........
........khhH........
........khhH........
........kHHk........
.........kk.........
'''),
    'none': (0, ''),
}

GEAR = {
    'hood': (3, '''
.................kkk
.............kkkkggg
...........kkggggggg
.........kkgggiiiggg
........kggiiigggggg
.......kggigggkkkkkk
......kggiggkkGGGGGG
......kgigkkGG......
.....kgggkGG........
.....kgggkG.........
....kggggkG.........
....kggggkG.........
....kggggk..........
....kggggk..........
....kggggk..........
....kggggk..........
....kggggkG.........
....kgggggk.........
.....kggggk.........
.....kgggggk........
.....kggggggk.......
.....kGggggggk......
.....kGGggggggkk....
......kGGGgggggg....
'''),
    'brim': (2, '''
.............kkkkkkk
............kggggggg
...........kgiiigggg
...........kgigggggg
..........kggigggggg
..........kggggggggg
..........kaaaaaaaaa
..........kaaaaaaaaa
..kkkkkkkkkggggggggg
.kggiiiiiiiiiiiiiiii
kgggggggggggggggggg.
.kkGGGGGGGGGGGGGGGGG
...kkkkkkkkkkkkkkkkk
'''),
    'tall': (0, '''
............kkkkkkkk
............kiiigggg
............kigggggg
............kigggggg
............kigggggg
............kigggggg
............kigggggg
............kggggggg
............kaaaaaaa
............kaaaaaaa
.........kkkggggggg.
........kiiiiiiiiiii
.........kGGGGGGGGGG
..........kkkkkkkkkk
'''),
    'veil': (4, '''
..............kkkkkk
...........kkkaaaaaa
.........kkiiigggggg
........kiiggggggggg
.......kiggkkkkkkkkk
.......kigk.........
......kiggk.........
......kigk..........
......kigk..........
.....kiggk..........
.....kigk...........
.....kigk...........
.....kiggk..........
....kiggGk..........
....kiggGk..........
....kigggGk.........
....kigggGk.........
....kigggGk.........
....kiggggGk........
....kiggggGk........
....kGggggGk........
.....kGGGGk.........
......kkkk..........
'''),
    'crown': (3, '''
...................m
.........k......k..m
.........mk....kmk.m
.........mmk..kmmmkm
.........mmmkkmmmmmm
.........mmmmmmmmmmm
.........ammmammmmam
.........kkkkkkkkkkk
'''),
    'helm': (3, '''
..................km
.............kkkkkgg
...........kkgggggii
.........kkgggiiigii
.........kgggigggggg
........kggiggggggGg
........kggggggggGGg
........kmmmmmmmmmmm
........kGGGkkkkkkGg
........kggk......kg
........kggk........
........kggk........
.........kGk........
..........kk........
'''),
    'cap': (5, '''
..............kkkkkk
...........kkkgggggg
.........kkggiiigggg
........kgggiggggggg
.......kgggggggggggg
.......kGggggggggggg
.......kkGGGGGGGGGGG
........kkkkkkkkkkkk
'''),
    'kerchief': (5, '''
..............kkkkkk
...........kkkgggggg
.........kkgiiiigggg
........kggiggaggggg
.......kgggggggggagg
.......kggkkkkkkkkkk
......kggk..........
......kgk...........
......kgk...........
.......k............
'''),
    'antlers': (0, '''
.....k..............
....kmk.k...........
....kmk.kmk.........
....kmk.kmk.........
.....kmkkmk.........
.kk...kmmmk..k......
kmmk...kmmk.kmk.....
.kmmk..kmmkkmk......
..kmmkkkmmmmk.......
...kmmmmmmmk........
....kkkkkmmmk.......
.........kmmk.......
..........kmmk......
'''),
    'none': (0, ''),
}

BEARD = {
    'full': (24, '''
.........kh.........
.........khh........
.........khhh.....hh
..........khhhhhhhhh
..........khhhhhkkkk
...........khjhhhhhh
............khjhhhhh
.............khhjhhH
..............kHhhHH
...............kkHHH
.................kkk
'''),
    'long': (24, '''
.........kh.........
.........khh........
.........khhh.....hh
..........khhhhhhhhh
..........khhhhhkkkk
...........khjhhhhhh
...........khjhhhhhh
...........khhjhhhhh
............khjhhhHh
............khhjhhHh
.............khjhhHh
..............khhhHh
...............kHhHh
................kkHh
..................kk
'''),
    'moustache': (25, '''
.................khh
..............khhhhh
.............khhkkkk
.............kk.....
'''),
    'stubble': (25, '''
..........H.H.H..H.H
...........H.H.H.H.H
............H.H.....
.............H.H.H.H
..............H.H.H.
'''),
    'none': (0, ''),
}

# special figures that are not people
SPECIAL = {
    'echo': (8, '''
..............kkkkkk
...........kkkiiiiii
.........kkiigggggii
........kigggggggggg
.......kiggggggggggg
.......kigggGGGGGggg
.......kigGGkkkkkGGg
.......kgGkkGGGGGGGk
.......kgGkGGGyyGGGG
.......kgGkGGGyyGGGG
.......kgGkGGGGGGGGG
.......kgGkGGGGGGGGG
.......kgGkkGGGGGGGG
.......kggGk........
.......kgggGkk......
......kggggggGkkkkkk
.....kgggggggggggggg
....kgg.gggggg.ggggg
...kg.g.gg.ggg.gg.gg
..kg..g..g..g..g..g.
..k...g..g..g..g..g.
.........k..k..k..k.
'''),
    'ferryman': (6, '''
..............kkkkkk
...........kkkgggggg
.........kkggiiiiigg
........kgiiiggggggg
.......kgiggggkkkkkk
......kgiggkkkkkkkkk
......kgigkkkkkkkkkk
.....kgiggkkkkkkkkkk
.....kgggkkkkkkkkkkk
.....kgggkkkkkyykkkk
.....kgggkkkkkyykkkk
.....kgggkkkkkkkkkkk
.....kgggkkkkkkkkkkk
.....kgggkkkkkkkkkkk
.....kggggkkkkkkkkkk
.....kgggggkkkkkkkkk
....kggggggggkkkkkkk
...kggggGggggggkkkkk
..kggggGggggggggggkk
.kggggGgggggggggggmm
.kgggGggggggggggggmm
kggggGgggggggggggggg
kgggGggggggggggggggg
kgggGggggggggggggggg
'''),
    'mask': (9, '''
..............kkkkkk
............kkiiiiii
...........kiiiggggg
..........kiigggggmm
.........kigggggggmm
.........kiggggggggg
.........kiggkkkkggg
.........kigkyyyykgg
.........kiggkkkkggg
.........kiggggggggG
.........kiggggggggG
.........kiggggggGgg
.........kigggggGGgg
.........kgggggggggg
..........kggggggggg
..........kgggggkkkk
...........kgggggggg
............kggggggg
.............kkGgggg
...............kkGGG
.................kkk
'''),
    'moth': (8, '''
.....kk.............
.......kk...........
.........kk...k.....
..kkkk.....kk.kk....
.kiiiikk.....kkgg...
kigggggik....kgggggg
kigaggggik..kggkyygg
kiggggggggikkggkyygg
.kiggggggggggkgggggg
..kigggggmmggkkGgggg
...kkGgggggggkiikkGG
.....kkggGggkiiggkkk
......kgggggkiigggGG
.....kggaggGkkiiggkk
.....kgggggk.kiiggGG
.....kGgggk..kkiiggk
......kGGk.....kkkGG
.......kk........kkk
'''),
    'stag': (16, '''
..................kk
.....kk..........kss
.....kssk.......ksss
......kSssk....kssss
.......kSSsk..kssszz
........kkSSkkssszzz
...........ksssssszz
...........ksssssssz
...........kskyykssz
...........ksskksssz
............kssssssz
............kssssssz
.............kssssSz
.............kssssSz
..............kssssS
..............kssSkk
..............kssSkk
...............ksssk
................kkkk
'''),
}

# slug: (skin, hair style, hair, gear, gear cloth, beard, coat, trim, extras); a slug missing here is a hooded stranger
R = {
    'wenna': ('old', 'long', 'grey', 'hood', 'leather', 'none', 'leather', 'gold', 'lamp'),
    'hallam': ('tan', 'short', 'brown', 'cap', 'leather', 'full', 'ash', 'gold', 'glasses lamp'),
    'steward': ('pale', 'bald', 'grey', 'none', 'wine', 'none', 'black', 'red', 'collar'),
    'well_witness': ('pale', 'long', 'black', 'veil', 'teal', 'none', 'teal', 'linen', ''),
    'isbet': ('fair', 'braids', 'red', 'none', 'ash', 'none', 'night', 'gold', ''),
    'odile': ('dark', 'bun', 'black', 'none', 'ash', 'none', 'night', 'linen', 'glasses collar'),
    'wilf': ('fair', 'short', 'blond', 'helm', 'ash', 'stubble', 'moss', 'leather', ''),
    'tansy': ('fair', 'short', 'red', 'cap', 'moss', 'none', 'moss', 'gold', ''),
    'seraphine': ('pale', 'long', 'white', 'crown', 'gold', 'none', 'wine', 'gold', 'collar'),
    'edmund': ('old', 'short', 'grey', 'brim', 'night', 'moustache', 'night', 'gold', 'lamp'),
    'scribe': ('old', 'bald', 'white', 'none', 'ash', 'none', 'ash', 'linen', 'glasses collar'),
    'drunk': ('old', 'wild', 'grey', 'none', 'ash', 'stubble', 'leather', 'ash', ''),
    'witness_market': ('tan', 'bun', 'brown', 'kerchief', 'red', 'none', 'linen', 'red', ''),
    'witness_priest': ('fair', 'short', 'black', 'none', 'ash', 'none', 'black', 'linen', 'collar'),
    'witness_child': ('fair', 'braids', 'blond', 'none', 'ash', 'none', 'red', 'linen', 'child'),
    'anselm': ('tan', 'bald', 'brown', 'none', 'ash', 'full', 'leather', 'gold', ''),
    'aud': ('fair', 'braids', 'white', 'hood', 'moss', 'none', 'moss', 'linen', ''),
    'beatrix': ('tan', 'bun', 'brown', 'brim', 'leather', 'none', 'red', 'gold', 'scar'),
    'bellamy': ('pale', 'short', 'black', 'tall', 'black', 'moustache', 'wine', 'gold', 'collar'),
    'brenna': ('tan', 'wild', 'red', 'none', 'ash', 'none', 'leather', 'linen', 'scar'),
    'calliope': ('dark', 'long', 'black', 'none', 'ash', 'none', 'teal', 'gold', ''),
    'cassian': ('pale', 'long', 'black', 'none', 'ash', 'none', 'black', 'red', 'collar'),
    'cecily': ('fair', 'none', 'brown', 'veil', 'black', 'none', 'black', 'linen', 'collar'),
    'cormac': ('tan', 'short', 'red', 'none', 'ash', 'full', 'ash', 'red', ''),
    'edric': ('tan', 'short', 'brown', 'helm', 'ash', 'moustache', 'night', 'gold', ''),
    'eirik': ('fair', 'long', 'blond', 'none', 'ash', 'long', 'leather', 'gold', ''),
    'fenrik': ('tan', 'wild', 'grey', 'none', 'ash', 'full', 'ash', 'linen', 'scar'),
    'fenwick': ('fair', 'short', 'blond', 'cap', 'moss', 'none', 'moss', 'linen', 'glasses'),
    'gideon': ('old', 'bald', 'grey', 'hood', 'leather', 'full', 'leather', 'linen', ''),
    'gunnhild': ('fair', 'braids', 'blond', 'helm', 'ash', 'none', 'teal', 'gold', ''),
    'helena': ('pale', 'bun', 'black', 'brim', 'black', 'none', 'black', 'red', 'collar'),
    'hrodulf': ('old', 'wild', 'white', 'crown', 'ash', 'long', 'ash', 'linen', ''),
    'hush': ('pale', 'none', 'black', 'hood', 'black', 'none', 'black', 'ash', 'masked'),
    'isaure': ('fair', 'bun', 'red', 'none', 'ash', 'none', 'wine', 'linen', 'glasses'),
    'isidor': ('pale', 'short', 'white', 'none', 'ash', 'none', 'night', 'gold', 'collar'),
    'kethra': ('dark', 'braids', 'white', 'none', 'ash', 'none', 'ash', 'red', 'scar'),
    'lucan': ('pale', 'short', 'brown', 'none', 'ash', 'none', 'wine', 'gold', 'collar'),
    'maelis': ('pale', 'long', 'white', 'hood', 'night', 'none', 'night', 'gold', ''),
    'orsolya': ('old', 'bun', 'white', 'veil', 'black', 'none', 'wine', 'gold', 'collar'),
    'ottoline': ('old', 'bun', 'grey', 'kerchief', 'moss', 'none', 'moss', 'linen', ''),
    'pell': ('old', 'bald', 'grey', 'cap', 'leather', 'moustache', 'linen', 'leather', 'lamp'),
    'ragnvald': ('tan', 'wild', 'brown', 'crown', 'ash', 'long', 'leather', 'gold', 'scar'),
    'roland': ('old', 'bald', 'grey', 'none', 'ash', 'stubble', 'linen', 'red', 'scar'),
    'sabine': ('fair', 'none', 'grey', 'veil', 'linen', 'none', 'ash', 'linen', ''),
    'sigrun': ('tan', 'braids', 'red', 'none', 'ash', 'none', 'red', 'leather', 'scar'),
    'skarn': ('pale', 'bald', 'black', 'none', 'ash', 'none', 'ash', 'red', 'scar red'),
    'tallow': ('old', 'wild', 'white', 'brim', 'ash', 'stubble', 'leather', 'ash', ''),
    'thaddeus': ('pale', 'short', 'grey', 'tall', 'night', 'none', 'black', 'linen', 'collar'),
    'tomas': ('tan', 'short', 'black', 'none', 'ash', 'stubble', 'moss', 'linen', ''),
    'ulf': ('fair', 'short', 'blond', 'none', 'ash', 'full', 'ash', 'leather', ''),
    'ulfgar': ('pale', 'long', 'white', 'helm', 'night', 'long', 'night', 'linen', ''),
    'verbena': ('fair', 'long', 'blond', 'crown', 'gold', 'none', 'moss', 'gold', ''),
    'maren': ('pale', 'long', 'black', 'crown', 'ash', 'none', 'wine', 'gold', 'collar red'),
    'rada': ('old', 'wild', 'white', 'kerchief', 'wine', 'none', 'wine', 'gold', ''),
    'naamah': ('pale', 'long', 'red', 'veil', 'black', 'none', 'black', 'red', 'red'),
    'steinar': ('pale', 'wild', 'grey', 'helm', 'ash', 'long', 'ash', 'leather', 'red'),
    'oona': ('tan', 'long', 'white', 'antlers', 'moss', 'none', 'moss', 'linen', ''),
    'dagan': ('dark', 'short', 'black', 'none', 'ash', 'stubble', 'leather', 'ash', 'scar'),
    'hesper': ('tan', 'long', 'brown', 'antlers', 'moss', 'none', 'leather', 'moss', ''),
    'aldric': ('old', 'short', 'white', 'none', 'ash', 'full', 'gold', 'linen', 'collar'),
    'dorcas': ('dark', 'bun', 'grey', 'brim', 'leather', 'none', 'ash', 'gold', 'scar'),
    'quell': ('old', 'short', 'white', 'tall', 'teal', 'moustache', 'teal', 'gold', 'glasses'),
    'lamb': ('pale', 'short', 'blond', 'brim', 'linen', 'none', 'linen', 'black', 'collar'),
    'bjarnulf': ('fair', 'wild', 'blond', 'none', 'ash', 'long', 'night', 'gold', ''),
}

# figures: slug -> (grid, gear ramp, eye light)
F = {
    'echo': ('echo', ((60, 74, 120), (108, 132, 184), (176, 200, 236)), (240, 248, 255)),
    'ferryman': ('ferryman', ((30, 36, 46), (52, 62, 76), (84, 98, 112)), (168, 228, 214)),
    'double': ('mask', ((112, 112, 136), (176, 178, 196), (230, 232, 240)), (150, 200, 240)),
    'mothkeeper': ('moth', ((96, 74, 62), (160, 130, 96), (220, 196, 150)), (255, 224, 130)),
    'stag': ('stag', ((150, 156, 180), (206, 212, 228), (244, 246, 252)), (130, 210, 255)),
}


def put(img, grid, pal, dy=0, mirror=True, dx=0):
    top, text = grid
    for y, row in enumerate(text.strip('\n').split('\n') if text.strip() else []):
        assert len(row) == 20, f'row of {len(row)}: {row!r}'
        for x, ch in enumerate(row):
            if ch == '.':
                continue
            for px in (x, W - 1 - x) if mirror else (x,):
                if 0 <= px + dx < W and 0 <= top + y + dy < H:
                    img.putpixel((px + dx, top + y + dy), pal[ch])


def rgba(c):
    return (*c, 255)


def palette(skin, hair, gear, coat, trim, eye):
    s, h, g, c = SKIN[skin], HAIR[hair], gear, CLOTH[coat]
    return {'k': OUT, 'S': rgba(s[0]), 's': rgba(s[1]), 'z': rgba(s[2]), 'H': rgba(h[0]), 'h': rgba(h[1]), 'j': rgba(h[2]),
            'G': rgba(g[0]), 'g': rgba(g[1]), 'i': rgba(g[2]), 'C': rgba(c[0]), 'c': rgba(c[1]), 'd': rgba(c[2]),
            'a': rgba(CLOTH[trim][2]), 'm': (214, 178, 100, 255), 'w': (236, 232, 228, 255), 'e': rgba(eye), 'y': (255, 232, 150, 255)}


def extras(img, pal, what, dy):
    def dot(x, y, c):
        img.putpixel((x, y + dy), c)
    if 'collar' in what:
        put(img, (35, '..............kwwk..\n..............kwwwk.\n...............kwwwk\n................kwwk\n.................kwm'.replace('k..\n', 'k..\n')), pal, dy)
    if 'glasses' in what:
        for x0 in (13, 22):
            for x in range(x0, x0 + 5):
                dot(x, 15, pal['m']), dot(x, 19, pal['m'])
            for y in range(16, 19):
                dot(x0, y, pal['m']), dot(x0 + 4, y, pal['m'])
        for x in range(18, 22):
            dot(x, 16, pal['m'])
    if 'scar' in what:
        for i in range(7):
            dot(13 + i // 2, 14 + i, pal['S'] if i % 3 else (150, 60, 64, 255))
    if 'masked' in what:
        for y in range(21, 31):
            for x in range(11 + max(0, y - 25), 29 - max(0, y - 25)):
                dot(x, y, pal['C'] if y in (21, 30) else pal['c'])
    if 'lamp' in what:
        put_lamp(img)


def put_lamp(img):
    lamp = ['...kk...', '..kmmk..', '.k....k.', '.kmmmmk.', 'kmyyyymk', 'kmywwymk', 'kmywwymk', 'kmyyyymk', 'kmmmmmmk', '.kkkkkk.']
    pal = {'k': OUT, 'm': (170, 124, 46, 255), 'y': (255, 206, 92, 255), 'w': (255, 246, 196, 255)}
    for y, row in enumerate(lamp):
        for x, ch in enumerate(row):
            if ch != '.':
                img.putpixel((31 + x, 37 + y), pal[ch])


def bust(slug):
    img = Image.new('RGBA', (W, H))
    if slug in F:
        name, ramp, eye = F[slug]
        pal = palette('pale', 'white', ramp, 'ash', 'linen', eye)
        pal['y'] = rgba(eye)
        if name == 'stag':
            pal.update({'s': rgba(ramp[1]), 'S': rgba(ramp[0]), 'z': rgba(ramp[2])})
            put(img, GEAR['antlers'], pal, 3)
            put(img, BODY, dict(pal, c=rgba(ramp[0]), C=OUT, d=rgba(ramp[1])))
        if name == 'mask':
            put(img, NECK, dict(pal, s=rgba(ramp[1]), S=rgba(ramp[0])))
        dy = {'moth': 12, 'echo': 6, 'ferryman': 16}.get(name, 0)
        if dy:
            # these have no shoulders of their own: a cloak below them, so they do not float
            put(img, BODY, dict(pal, c=rgba(ramp[0]), C=OUT, d=rgba(ramp[1])), 6 if name == 'ferryman' else 0)
        put(img, SPECIAL[name], pal, dy if name != 'ferryman' else 16)
        if name == 'mask':
            put(img, BODY, palette('pale', 'white', ramp, 'black', 'linen', eye))
            put(img, SPECIAL[name], pal)
        return img
    skin, hs, hc, gear, gc, beard, coat, trim, ex = R.get(slug, ('pale', 'none', 'black', 'hood', 'ash', 'none', 'ash', 'linen', 'masked'))
    eye = (224, 60, 60) if 'red' in ex else (70, 54, 92)
    pal = palette(skin, hc, CLOTH[gc], coat, trim, eye)
    dy = 3 if 'child' in ex else 0
    if hs in ('long', 'braids'):
        put(img, HAIRS[hs], pal, dy)
    put(img, BODY, pal, 0)
    put(img, NECK, pal, dy)
    put(img, FACE, pal, dy)
    # brows and the far side of the mouth are what the mirror gives; the eyes take the hair colour above them
    for x in (14, 15, 16, 23, 24, 25):
        img.putpixel((x, 15 + dy), pal['H'])
    if hs != 'none':
        put(img, HAIRS[hs], pal, dy)
    put(img, BEARD[beard], pal, dy)
    extras(img, pal, ex.replace('lamp', ''), dy)
    put(img, GEAR[gear], pal, dy)
    if 'lamp' in ex:
        put_lamp(img)
    return img


def order():
    java = (ROOT / 'src/main/java/br/noctis/Portraits.java').read_text(encoding='utf-8')
    return re.findall(r'\{"([a-z_]+)", "[^"]*"\}', java)


def sheet():
    slugs = order() + ['stranger']
    img = Image.new('RGBA', (W * COLS, H * ((len(slugs) + COLS - 1) // COLS)))
    for i, slug in enumerate(slugs):
        img.paste(bust(slug), (i % COLS * W, i // COLS * H))
    return img
