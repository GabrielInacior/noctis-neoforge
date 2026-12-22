"""The three coins of Noctis (docs/TRADE.md): 16x16 sprites, their item definitions and names. `--sheet out.png` draws an enlarged review sheet."""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'src/main/resources/assets/noctis'

# outline, shadow, mid, light, glint  (+ mark colours)
PENNY = {'o': (38, 40, 54), 'd': (100, 106, 126), 'm': (148, 156, 176), 'l': (196, 204, 220), 'g': (244, 248, 255), 'k': (70, 74, 94)}
CROWN = {'o': (44, 30, 12), 'd': (138, 92, 30), 'm': (196, 140, 46), 'l': (236, 188, 78), 'g': (255, 236, 164), 'k': (112, 72, 20)}
REGAL = {'o': (26, 24, 46), 'd': (110, 104, 150), 'm': (168, 164, 204), 'l': (216, 214, 244), 'g': (255, 255, 255), 'k': (84, 74, 128),
         'r': (196, 36, 62), 'R': (255, 120, 132)}

# A single struck penny with a crescent.
P = [
    "................",
    "................",
    "................",
    ".....oooooo.....",
    "....olllllmo....",
    "...olgmmmmmdo...",
    "...olmmkkmmdo...",
    "...olmkkmmmdo...",
    "...olmkkmmmdo...",
    "...olmmkkmmdo...",
    "...omddddddko...",
    "....oddddddo....",
    ".....oooooo.....",
    "................",
    "................",
    "................",
]
# A crown: a larger gold piece over the edge of another, stamped with a three-pointed crown.
C = [
    "................",
    ".....oooooo.....",
    "...oolllllloo...",
    "..olgglmmmmlmo..",
    "..olgmmmmmmmmdo.",
    ".olmmkmmkmmkmdo.",
    ".olmmkkmkmkkmdo.",
    ".olmmkkkkkkkmdo.",
    ".olmmklllllkmdo.",
    ".olmmkkkkkkkmdo.",
    ".omdmmmmmmmmddo.",
    "..omddmmmmdddo..",
    "..oodddddddddo..",
    "...ooddddddoo...",
    ".....oooooo.....",
    "................",
]
# A regal: an eight-sided piece of pale silver with a garnet set in it.
R = [
    "................",
    "....oooooooo....",
    "...olllllllmo...",
    "..olgglmmmmmdo..",
    ".olgmmkkkkmmmdo.",
    ".olmmkooookmmdo.",
    ".olmkoRRrrokmdo.",
    ".olmkoRrrrokmdo.",
    ".olmkorrrrokmdo.",
    ".olmkorrrrokmdo.",
    ".olmmkooookmmdo.",
    ".omdmmkkkkmmddo.",
    "..omdmmmmmdddo..",
    "...oddddddddo...",
    "....oooooooo....",
    "................",
]
# treasure: a tied purse, an iron-bound strongbox, a heap
BAG = {'o': (34, 22, 16), 'd': (96, 58, 34), 'm': (132, 84, 48), 'l': (176, 120, 70), 'g': (255, 236, 164), 'k': (168, 40, 52), 'c': (236, 188, 78), 'C': (196, 140, 46)}
BOX = {'o': (24, 18, 20), 'd': (72, 40, 30), 'm': (112, 66, 42), 'l': (146, 92, 56), 'i': (100, 106, 126), 'I': (176, 184, 204), 'c': (236, 188, 78), 'g': (255, 236, 164)}
HEAP = {'o': (40, 30, 16), 'd': (138, 92, 30), 'm': (196, 140, 46), 'c': (236, 188, 78), 'g': (255, 236, 164), 's': (148, 156, 176), 'S': (222, 228, 242), 'r': (196, 36, 62)}
PURSE = [
    "................",
    "................",
    "......oooo......",
    ".....olmmdo.....",
    "......oddo......",
    ".....okkkko.....",
    "....olmmmmdo....",
    "...olmmmmmmdo...",
    "..olmmcccmmmdo..",
    "..olmcgCCCmmdo..",
    "..olmcCCCCmmdo..",
    "..olmmCCCmmddo..",
    "...odmmmmmddo...",
    "....oddddddo....",
    ".....oooooo.....",
    "................",
]
STRONGBOX = [
    "................",
    "................",
    "...oooooooooo...",
    "..olllllllllmo..",
    "..oiIlllllliio..",
    "..oiIlllllliio..",
    "..ooooooooooo...",
    "..oiImmccmmiio..",
    "..oiImmcgmmiio..",
    "..oiImmddmmiio..",
    "..oiImmmmmmiio..",
    "..oiIddddddiio..",
    "..oooooooooooo..",
    "................",
    "................",
    "................",
]
HOARD = [
    "................",
    "................",
    "................",
    "................",
    "......ooo.......",
    ".....ogcco.oo...",
    "....oocmdooSSo..",
    "...ogcodooosso..",
    "..ocmmdogccorro.",
    "..oddgccocmdoSo.",
    ".oSSocmmdddogcco",
    ".osssodddogccmdo",
    "ogccogccoocmmddo",
    "ocmmdcmmdoddddo.",
    "ooooooooooooooo.",
    "................",
]
TREASURE = {'coin_purse': (PURSE, BAG, 'Coin Purse', 'Bolsa de Moedas'), 'silver_strongbox': (STRONGBOX, BOX, 'Strongbox', 'Cofre de Prata'),
            'silver_hoard': (HOARD, HEAP, 'Silver Hoard', 'Tesouro de Prata')}
# the counter's category icons: 12 x 12, one bold shape each, drawn to be told apart at a glance
ICO = {'o': (20, 14, 18), 'w': (236, 232, 240), 's': (160, 168, 190), 'g': (232, 188, 82), 'G': (168, 120, 44), 'b': (150, 96, 56),
       'B': (106, 66, 42), 'r': (214, 72, 84), 'R': (150, 34, 52), 'n': (112, 190, 92), 'N': (60, 124, 60), 'p': (168, 108, 214),
       'c': (112, 200, 226), 'k': (112, 112, 128)}
ICONS = {
    'all': ["............", ".wwww..wwww.", ".wssw..wssw.", ".wssw..wssw.", ".wwww..wwww.", "............",
            "............", ".wwww..wwww.", ".wssw..wssw.", ".wssw..wssw.", ".wwww..wwww.", "............"],
    'arms': ["..........ww", ".........wws", "........wws.", ".......wws..", "......wws...", "..g..wws....",
             "..gGwws.....", "...gws......", "...bgg......", "..bB.Gg.....", ".bB.........", "gg.........."],
    'build': ["............", "rrrrr.rrrrrr", "rRRRR.rRRRRR", "rRRRR.rRRRRR", "............", "rr.rrrrr.rrr",
              "RR.rRRRR.rRR", "RR.rRRRR.rRR", "............", "rrrrr.rrrrrr", "rRRRR.rRRRRR", "rRRRR.rRRRRR"],
    'furniture': ["..b.........", "..bb........", "..bg........", "..bg........", "..bb........", "..bbbbbbbb..",
                  "..gggggggg..", "..BBBBBBBB..", "..b.....bb..", "..b......b..", "..b......b..", "..B......B.."],
    'seeds': ["............", "nnn.........", "nNNn....nnn.", ".nNNn..nNNn.", "..nNNnnNNn..", "...nnnNnn...",
              ".....Nn.....", ".....Nn.....", "..bbbNNbbb..", ".bBBBBBBBBb.", ".BBBBBBBBBB.", "............"],
    'mines': ["....ssss....", "..ssssssss..", ".sssccsssss.", ".sscwcsskks.", "sssccsskkkks", "ssssssccsskk",
              "sskkscwcsskk", "skkkksccsssk", "ssskksssssss", ".kssssccssk.", ".kkssscsskk.", "..kkkkkkkk.."],
    'provisions': ["............", "............", "....gggg....", "..ggwggwgg..", ".gggGgggGgg.", "gggGgggGgggg",
                   "gggggggggggg", "bggggggggggb", "bbggggggggbb", ".bbbbbbbbbb.", "..BBBBBBBB..", "............"],
    'brews': ["....bbbb....", "....bBBb....", ".....ww.....", ".....ws.....", "....wssw....", "...wpppsw...",
              "..wppwpppw..", "..wpwpppps..", "..wppppppw..", "..spppppps..", "...ssssss...", "............"],
    'curios': ["............", "....gggg....", "..ggwwwwgg..", ".gwwrrrrwwg.", "gwwrrRRrrwwg", "gwwrRoorRwwg",
               "gwwrrRRrrwwg", ".gwwrrrrwwg.", "..ggwwwwgg..", "....gggg....", "............", "............"],
}

COINS = {'silver_penny': (P, PENNY, 'Silver Penny'), 'silver_crown': (C, CROWN, 'Silver Crown'), 'silver_regal': (R, REGAL, 'Silver Regal')}
PT = {'silver_penny': 'Vintém de Prata', 'silver_crown': 'Coroa de Prata', 'silver_regal': 'Régio de Prata'}


def draw(rows, pal, size=16):
    assert len(rows) == size and all(len(r) == size for r in rows), [len(r) for r in rows]
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != '.':
                im.putpixel((x, y), pal[c] + (255,))
    return im


def dump(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf8', newline='\n')


def main():
    sheet = Image.new('RGBA', (16 * 3 * 10, 320), (139, 139, 139, 255))
    for i, (name, (rows, pal, _)) in enumerate(COINS.items()):
        im = draw(rows, pal)
        im.save(ASSETS / 'textures/item' / (name + '.png'))
        sheet.alpha_composite(im.resize((160, 160), Image.NEAREST), (i * 160, 0))
        dump(ASSETS / 'items' / (name + '.json'), {'model': {'type': 'minecraft:model', 'model': 'noctis:item/' + name}})
        dump(ASSETS / 'models/item' / (name + '.json'), {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:item/' + name}})
    for name, (rows, pal, _, _) in TREASURE.items():
        draw(rows, pal).save(ASSETS / 'textures/item' / (name + '.png'))
        sheet.alpha_composite(draw(rows, pal).resize((160, 160), Image.NEAREST), (list(TREASURE).index(name) * 160, 160))
        dump(ASSETS / 'items' / (name + '.json'), {'model': {'type': 'minecraft:model', 'model': 'noctis:item/' + name}})
        dump(ASSETS / 'models/item' / (name + '.json'), {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'noctis:item/' + name}})
    icons = ASSETS / 'textures/gui/trade'
    icons.mkdir(parents=True, exist_ok=True)
    for name, rows in ICONS.items():
        draw(rows, ICO, 12).save(icons / (name + '.png'))
    strip = Image.new('RGBA', (len(ICONS) * 112, 112), (34, 24, 28, 255))
    for i, name in enumerate(ICONS):
        strip.alpha_composite(draw(ICONS[name], ICO, 12).resize((96, 96), Image.NEAREST), (i * 112 + 8, 8))
    if '--sheet' in sys.argv:
        strip.save(sys.argv[sys.argv.index('--sheet') + 1].replace('.png', '_icons.png'))
    for lang, names in (('en_us', {k: v[2] for k, v in {**COINS, **TREASURE}.items()}), ('pt_br', {**PT, **{k: v[3] for k, v in TREASURE.items()}})):
        p = ASSETS / 'lang' / (lang + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        for k, v in names.items():
            d['item.noctis.' + k] = v
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf8')
    if '--sheet' in sys.argv:
        sheet.save(sys.argv[sys.argv.index('--sheet') + 1])
    print('coins: %d written' % len(COINS))


if __name__ == '__main__':
    main()
