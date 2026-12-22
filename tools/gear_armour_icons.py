"""Inventory icons of the armour beauty pass: 15 sets x helmet, chestplate, leggings, boots, drawn as half maps (the left half, six columns, centre last)
that are mirrored, shaded by gear_armour_kit.shade (light from the top left) and outlined in the dark of the set.

Vanilla conventions kept: three-quarter view, a one pixel outline in a dark shade of the material, every piece inside the vanilla footprint (helmet 12x10,
chestplate 12x13, leggings 12x12, boots 12x9 inside the outline), a lit top left edge and a shaded lower right edge. See gear_armour_kit.py for the letters.
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gear_armour_kit as K  # noqa: E402

# Mottling of the surface (percent, see gear_armour_kit._grain): icons carry a little more than the worn layers because they are seen at rest and large.
GRAIN = {'emerald': 24, 'vermilion': 30, 'gehenite': 40, 'wolfhide': 48, 'batskin': 44, 'shroud': 44, 'boneplate': 44}
PARTS = ('helmet', 'chestplate', 'leggings', 'boots')


def rows(text, w=None):
    rs = text.split()
    w = w or max(len(r) for r in rs)
    out = []
    for r in rs:
        assert len(r) <= w, (r, w)
        out.append(r + '.' * (w - len(r)))
    return out


def render(name, half):
    pal = K.PAL[name]
    full = [r + r[::-1] for r in half]
    cells = K.shade(full, pal, grad=True, grain=GRAIN.get(name, 30), seed=sum(map(ord, name)) + len(half))
    h = len(full)
    top = max(1, (16 - h) // 2)
    shifted = {(x, y + top): v for (x, y), v in cells.items()}
    shifted = K.outline_icon(shifted, pal)
    xs = [x for x, _ in shifted]
    dx = (16 - (max(xs) - min(xs) + 1)) // 2 - min(xs)
    shifted = {(x + dx, y): v for (x, y), v in shifted.items()}
    return K.to_image(shifted, (16, 16))


ICONS = {}


def icons_of(name):
    d = ICONS[name]()
    return {part: render(name, d[part]) for part in PARTS}


def piece(helm, chest, legs, boots):
    return dict(helmet=rows(helm, 5), chestplate=rows(chest, 6), leggings=rows(legs, 5), boots=[r[:5] + '.' for r in rows(boots, 6)])


def frostgold():
    return piece(
        '....Q .P..Q .P.QQ PPPPP PPPPL QQQQX PPVVV PPVVV Pp.VV',
        'PPPP.. PqPP.. PPPPP. PPPqqX pPPXqX pPPqX* pPPqX* pPPXqX pPPqqX .pPPPP ..qqqq ..PPpp',
        'PPPPP qqqqX PPPPP PPPPp PPPPp PPPP. PPPP. PqqP. PqXP. PPPP. PPPP. pppp.',
        '..qqq. ..PPP. ..PPP. ..PPp. .PPPPp PPPPP. ppppp.')


def silver():
    return piece(
        '...QL .PPPL PPPPL QVVVV PPPPL PvPvL pPPPL .pppp',
        'PPPP.. PLPPQ. PPPPQQ pPPP3P .PP3xX .PP3X* .pP3xX .pPP3P .pPPPP ..pPPP ..QQQQ ..pppp',
        'PPPPP QQQ33 PPPPP PPPPp PPPPp PPPP. PPPP. P3PP. PQQP. PPPP. PPPP. pppp.',
        '..QQQ. ..PPP. ..P3P. ..PPp. .PPPPp PPPPP. ppppp.')


def spirit_iron():
    return piece(
        '..PPP .PpPP PPPpP PPPPP QQQXX PPVVV PPVVV pp.VV',
        'PPP... PpPP.. PPPPP. pppppX PPPPXX pppppX PPPPXX pppppX .PPPXX ..pppp ..PPPP ..pppp',
        'PPPPP QQQXX PPPPP ppppp PPPP. pppp. PPPP. pppp. PPPP. pppp. PPPP. pppp.',
        '..QQQ. ..PPP. ..ppp. ..PPP. .PPPPp PPPPpp ppppp.')


def moonsteel():
    return piece(
        'P...U PP.PU PPPPP PPPXP PPXPP QQQQQ PPVVV PPVVV Pp.VV',
        'PPPQ.. PPPPQ. PPPPP. pPXPUU PPPXUU pPPPXP PPPPPP .QQQQQ ..pPPP ..pppp',
        'PPPPP QQQUU PPPPP PPPPp PPPPp PPPP. PPPP. PQQP. PQQP. PPPP. QQQQ. pppp.',
        '..QQQ. ..PPP. ..PXP. ..PPp. .PPPPp PPPPP. ppppp.')


def sunstone():
    return piece(
        'P.P.P PPPPP PPPXP QQQQQ PPlQQ PPVVV PPVVV Pp.VV',
        'PPPP.. PPPPP. PPPXXX PPXllQ PXlQ** PXlQ** PPXllQ pPPXXX .pPPPP ..PPPP ..pppp',
        'PPPPP QQXXQ PPPPP PPPPp PPPP. PPPP. PXXP. PPPP. PPPP. PPPP. QQQQ. pppp.',
        '..QQQ. ..PPP. ..PXP. ..PPp. .PPPPp PPPPP. ppppp.')


def vermilion():
    return piece(
        'Q...Q QP.PQ .PPPP PPPPP QQQQQ PPVVV PPVVV QPPVV PPP..',
        'PPPQ.. QPPPQ. PPPPPP QPPQQQ lPPQQQ QPPPPP QPPQQQ QPPPPP pPPPPP QQQQQQ ..pppp',
        'QQQQQ PPPPP QPPQP PPPPp PPPP. QPPQ. PPPP. QPPQ. PPPP. PPPP. QQQQ. pppp.',
        '..QQQ. ..PPP. ..PPP. ..QQp. .PPPPp PPPPP. ppppp.')


def gehenite():
    return piece(
        'P.... PP..P PPPPP PPPPP pVX*X PPPpp PrPpp pRPPP .ppp.',
        'PPP... PPPP.. PPPPP. PRPPXP PPPPX* PPPXXP PPPX*P PRXXPP PPXPPP pPPPPP ..pppp',
        'RRRRR PPPPP PPXXP PPPPp PPPP. PRRP. PPXP. PRRP. PPPP. PPPP. RRRR. pppp.',
        '..RRR. ..PPP. ..PXP. ..PPp. .PPPPp PPPPP. ppppp.')


def lapis():
    return piece(
        '..LPP .LPPP LPPrP QQQQQ PPLPP PPVVV PPVVV P.VVV',
        'PPL... LPPP.. LPPPLP PrPPPP PPLPPr PrPPPL LPPPrP PPLPPP .QQQQQ .PPPrP ..LPPP',
        'QQQQQ LPPPr PPLPP LPPPp PPPr. PLPP. PPPr. QQQQ. LPPP. PPPr. QQQQ. pppp.',
        '..QQQ. ..LPP. ..PPr. ..PPp. .LPPPp PPPPrp ppppp.')


def emerald():
    return piece(
        '....Q ...LP ..LPX .LPPP QQQQQ PPVVV PPVVV P.VVV',
        'LPP... LPPL.. LPPPLP QQQQQQ LPPPQX PPPQXQ PLPQXQ PPPPQX .QQQQQ ..LPPP ..pppp',
        'QQQQQ LPPPL PPPLP LPPPp PPPL. PQXP. PPPL. QQQQ. LPPP. PPPL. QQQQ. pppp.',
        '..QQQ. ..LPP. ..PXP. ..PPp. .LPPPp PPPPLp ppppp.')


def bloodstone():
    return piece(
        'P...P PP.PP PPPPP PPPPX QQQQQ PPVVV PPVVV P.VVV',
        'PPPP.. PxXP.. PPPPP. PPPPxX PPPPX+ PPPPxX PPPPPP QQQQQQ pPPPPP ..pppp',
        'QQQQQ PPPxX PPPPP PPPPp PPPP. PPPP. PxXP. PxxP. PPPP. PPPP. QQQQ. pppp.',
        '..QQQ. ..PPP. ..PxX. ..PPp. .PPPPp PPPPP. ppppp.')


def wolfhide():
    return piece(
        '.qP.. .PP.. PPPPP QQQQQ QqQQq PPVVV P.VVV',
        'QQQ... QqQQ.. QQQQQ. PPrPPP PPPrPP PPPPrP PPPPPr qqqqqq .PPPPP ..pppp',
        'qqqqq PPPPP PPPPP PPPPp PPPP. PPPP. PPPP. PPPP. PPPP. PPPP. QQQQ. QqQq.',
        '..QQQ. ..QqQ. ..PPP. ..PPp. .PPPPp PPPPP. ppppp.')


def batskin():
    return piece(
        'P...P PP.PP PPPPP PpPPp PPVVV pPVXX .PVVV ..pPP',
        'PP.... PPP... PPPPPP PpPP7P PPpP7P pPPP7P .PPP7P ..PP7P ..pP7P ...pPP',
        'QQQQQ PpPPp PPpPP PPPPp PPPP. PpPP. PPPP. PpPP. P.PP. P..P.',
        '..QQQ. ..PPP. ..PpP. ..PPp. .PPPPp PPPPPp p.pp..')


def shroud():
    return piece(
        '....P ...PP ..PPP .PPPP PPVVV PVVVV PVVX* PVVVV P.VVV',
        'PPPP.. PPPPP. PPPPPP pPPPPP pPPXXP pPPP*P .pPPPP .pPPPp ..pPPp ..p.Pp',
        'qqqqq PPPPP PPpPP PPPPp PPPP. PpPP. PPPP. PpPP. PPPP. P.PP. P..P.',
        '..qqq. ..PPP. ..PpP. ..PPp. .PPPPp PPpP.. p.p...')


def boneplate():
    return piece(
        'L.... LL... LPPPP LP77P QQQQQ PPVVV PPVVV P.VVV',
        'LPP... LPPL.. LPPP7P PPPP8P LPPP7P PPPP8P LPPP7P pPPP8P .QQQQQ ..LPPP ..pppp',
        'QQQQQ LPP7P PPP8P LPP7p PPP8. LPP7. QQQQ. LPP7. PPP8. LPP7. QQQQ. pppp.',
        '..QQQ. ..LPP. ..PPP. ..PPp. .LPPPp PPPP8p ppppp.')


def chitin():
    return piece(
        '.L... .L... ..LLP .LPPP LPPPp PXXPP PX..P .P..P',
        'LLP... LPPP.. LPPPPP pPPPPp .LPPPP ..pPPp .LPPPP ..pPPp ..LPPP ...pPP',
        'QQQQQ LPPPP pPPPp LPPPp pPPP. LPPP. pPPP. LPPP. pPPP. LPPP. QQQQ. pppp.',
        '..QQQ. ..LPP. ..pPP. ..LPp. LPPPPp pPPPPp ppppp.')


ICONS.update({'frostgold': frostgold, 'silver': silver, 'spirit_iron': spirit_iron, 'moonsteel': moonsteel, 'sunstone': sunstone, 'vermilion': vermilion,
              'gehenite': gehenite, 'lapis': lapis, 'emerald': emerald, 'bloodstone': bloodstone, 'wolfhide': wolfhide, 'batskin': batskin,
              'shroud': shroud, 'boneplate': boneplate, 'chitin': chitin})
