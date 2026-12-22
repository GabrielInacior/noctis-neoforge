"""Worn designs of the fifteen sets (face dictionaries for gear_armour_worn.paint). See gear_armour_kit.py for the letters.

Each design is hand drawn at the pixel; patterns (gear_armour_pat.py) fill the big quiet surfaces, ASCII overlays carry the motif.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gear_armour_pat import (carapace, facets, folds, fur, hflip, lamellar, lames, membrane, over, plain, plates, scales, stack)  # noqa: E402


def chk(face, rows, w, h):
    assert len(rows) == h and all(len(r) == w for r in rows), f'{face}: want {w}x{h}, got {[len(r) for r in rows]} x {len(rows)}'
    return rows


def build(d, defaults=True):
    """Fill the faces that a set leaves to the common rule: the four arm faces from one drawing, the three leg faces and boot faces likewise."""
    out = dict(d)
    if 'arm' in out:
        a = out.pop('arm')
        for k in ('outer', 'front', 'inner', 'back'):
            out.setdefault('arm.' + k, a)
    if 'leg' in out:
        a = out.pop('leg')
        for k in ('front', 'side', 'back'):
            out.setdefault('leg.' + k, a)
    if 'boot' in out:
        a = out.pop('boot')
        for k in ('front', 'side', 'back'):
            out.setdefault('boot.' + k, a)
    if 'waist' in out:
        a = out.pop('waist')
        out.setdefault('waist.front', a)
        out.setdefault('waist.back', a)
        out.setdefault('waist.side', [r[:4] for r in a])
    sizes = {'head': (8, 8), 'hat': (8, 8), 'body.front': (8, 12), 'body.back': (8, 12), 'body.side': (4, 12), 'arm.top': (4, 4), 'arm.outer': (4, 12),
             'arm.front': (4, 12), 'arm.inner': (4, 12), 'arm.back': (4, 12), 'boot.sole': (4, 4), 'boot.front': (4, 6), 'boot.side': (4, 6), 'boot.back': (4, 6),
             'leg.front': (4, 7), 'leg.side': (4, 7), 'leg.back': (4, 7), 'leg.top': (4, 4), 'waist.front': (8, 5), 'waist.back': (8, 5), 'waist.side': (4, 5)}
    for k, rows in out.items():
        key = k if k in sizes else k.split('.')[0]
        w, h = sizes[key]
        chk(k, rows, w, h)
    return out


def rows(text):
    """Rows from a whitespace separated string: rows('PPPP QQQQ')."""
    return text.split()


BLANK8 = rows('........ ........ ........ ........ ........ ........ ........ ........')


# ================================================================================================== FROSTGOLD
# Warm gold with pale blue enamel: a circlet helm with an enamel brow and a snowflake stud, a snowflake of enamel on the breast.
def frostgold():
    d = {}
    d['head.front'] = rows('PPPPPPPP PPPPPPPP PqqXXqqP P..PP..P P..PP..P ........ ........ ........')
    d['head.side'] = rows('PPPPPPPP PPPPPPPP qqqqqqXq PPPPPPPP PPPP.... PPP..... pp...... ........')
    d['head.back'] = rows('PPPPPPPP PPPPPPPP qqqqqqqq PPPPPPPP PPPPPPPP pPPPPPPp .pPPPPp. ........')
    d['head.top'] = rows('PPPPPPPP PPPPPPPP PPPPPPPP PPPXXPPP PPPXXPPP PPPPPPPP PPPPPPPP PPPPPPPP')
    d['hat.front'] = rows('........ ........ QQQQQQQQ ........ ........ ........ ........ ........')
    d['hat.side'] = rows('........ ........ QQQQQQQQ ........ ........ ........ ........ ........')
    d['hat.back'] = rows('........ ........ QQQQQQQQ ........ ........ ........ ........ ........')
    d['body.front'] = rows('PPPPPPPP PqqXXqqP PXqXXqXP PqX**XqP PqX**XqP PXqXXqXP PqqXXqqP PPPPPPPP pPPPPPPp pppppppp ........ ........')
    d['body.back'] = rows('PPPPPPPP PqqqqqqP PqPPPPqP PPPppPPP PPPppPPP PPPppPPP PqPPPPqP PqqqqqqP PPPPPPPP pppppppp ........ ........')
    d['body.side'] = rows('PPPP qqqq PPPP PPPP PPPP PPPP PPPP qqqq PPPP pppp .... ....')
    d['arm'] = rows('PPPP PqqP PPPP pppp PPPP PPPP pppp .... .... PPPP PqqP pppp')
    d['arm.top'] = rows('PPPP PXXP PPPP pppp')
    d['leg'] = rows('PPPP PPPP PPPP PPPP PqXP PqqP pppp')
    d['waist'] = rows('PPPPPPPP qqqXXqqq PPPPPPPP pPPPPPPp .pppppp.')
    d['boot'] = rows('qqqq PPPP PPPP pppp PPPP pppp')
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== SILVER
# Fine filigree on cool steel, a full visored armet, the wolf-bane (aconite) bud in violet on the breast.
def silver():
    d = {}
    d['head.front'] = rows('PPPPPPPP PPPPPPPP P3PPPP3P QVVQQVVQ PPPQQPPP PvPQQPvP PPPQQPPP .pPQQPp.')
    d['head.side'] = rows('PPPPPPPP PPPPPPPP PP3PPPPP QQQQQQVQ PPPPPPPP pPPPPPPP .pPPPPvP ..pPPPPP')
    d['head.back'] = rows('PPPPPPPP PPPPPPPP P3PPPP3P QQQQQQQQ pPPPPPPp .pPPPPp. ..pPPp.. ........')
    d['head.top'] = rows('PPP33PPP PPP33PPP PPP33PPP PPP33PPP PPP33PPP PPP33PPP PPP33PPP PPP33PPP')
    d['body.front'] = rows('QQQQQQQQ PQQQQQQP PP3333PP P3xXXx3P P3X**X3P P3xXXx3P P3PxxP3P PP3333PP PPPPPPPP pppppppp ........ ........')
    d['body.back'] = rows('QQQQQQQQ PQQQQQQP PP3PP3PP PPP33PPP PPP33PPP PPP33PPP PPP33PPP PP3PP3PP PPPPPPPP pppppppp ........ ........')
    d['body.side'] = rows('QQQQ PPPP PPPP PPPP PPPP PPPP PPPP PPPP PPPP pppp .... ....')
    d['arm'] = rows('PPPP P3PP PPPP pppp PPPP PPPP pppp .... QQQQ PPPP P3PP pppp')
    d['arm.top'] = rows('PPPP PPPP PPPP pppp')
    d['leg'] = rows('PPPP PPPP P3PP PPPP PQQP PQQP pppp')
    d['waist'] = rows('QQQQQQQQ PP3PP3PP PPPPPPPP pPPPPPPp .pppppp.')
    d['boot'] = rows('QQQQ PPPP PPPP pppp PPPP pppp')
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== SPIRIT IRON
# Layered ghostly plates (each lame lies over the next) with a teal rune line down the spine and a runed brow. Emissive: the runes.
def spirit_iron():
    d = {}
    d['head.front'] = rows('PPPPPPPP PPPPPPPP pppppppp QQXQQXQQ P..PP..P P..PP..P ........ ........')
    d['head.side'] = rows('PPPPPPPP PPPPPPPP pppppppp QQQQQQXQ PPPPPPP. pPPPP... ppp..... ........')
    d['head.back'] = rows('PPPPPPPP PPPPPPPP pppppppp PPPPPPPP PPPPPPPP pppppppp .PPPPPP. .pppppp.')
    d['head.top'] = rows('PPPPPPPP pppppppp PPPXXPPP PPPXXPPP pppppppp PPPPPPPP pppppppp PPPPPPPP')
    d['hat.front'] = rows('........ ........ ........ pppppppp ........ ........ ........ ........')
    d['hat.side'] = rows('........ ........ ........ pppppppp ........ ........ ........ ........')
    d['hat.back'] = rows('........ pppppppp ........ pppppppp ........ pppppppp ........ ........')
    d['body.front'] = rows('QQQQQQQQ PPP**PPP PXPXXPXP pppXXppp PPPXXPPP PPP**PPP PXPXXPXP pppXXppp PPPXXPPP pppppppp ........ ........')
    d['body.back'] = rows('QQQQQQQQ PPPPPPPP PPP**PPP pppXXppp PPPXXPPP PPPXXPPP pppXXppp PPP**PPP PPPXXPPP pppppppp ........ ........')
    d['body.side'] = rows('QQQQ PPPP pppp PPPP PPPP pppp PPPP PPPP pppp pppp .... ....')
    d['arm'] = rows('PPPP PPPP pppp PPPP PPPP pppp .... .... .... PPPP PXXP pppp')
    d['arm.top'] = rows('PPPP PXXP PPPP pppp')
    d['leg'] = rows('PPPP PPPP pppp PPPP PPPP pppp PPPP')
    d['waist'] = rows('QQQQQQQQ PPPXXPPP pppXXppp PPPPPPPP .pppppp.')
    d['boot'] = rows('QQQQ PPPP pppp PPPP PPPP pppp')
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== MOONSTEEL
# Dark blue steel with a silver-blue crescent holding a gold star, on the brow and the breast. Emissive: the crescent and the star.
def moonsteel():
    d = {}
    d['head.front'] = rows('PPPUUPPP PXPUUPXP PPXPPXPP PPPXXPPP P..PP..P P..PP..P ........ ........')
    d['head.side'] = rows('PPPPPPPP PPPPPPPP PPPPPPQP QQQQQQQQ PPPPPPP. pPPPP... ppp..... ........')
    d['head.back'] = rows('PPPPPPPP PPPXXPPP PPXPPXPP QQQQQQQQ PPPPPPPP pPPPPPPp .pPPPPp. ........')
    d['head.top'] = rows('PPPPPPPP PPPPPPPP PPPXXPPP PPXPPXPP PPPXXPPP PPPPPPPP PPPPPPPP PPPPPPPP')
    d['hat.front'] = rows('........ ........ ........ QQQQQQQQ ........ ........ ........ ........')
    d['hat.side'] = rows('........ ........ ........ QQQQQQQQ ........ ........ ........ ........')
    d['hat.back'] = rows('........ ........ ........ QQQQQQQQ ........ ........ ........ ........')
    d['body.front'] = rows('QQQQQQQQ PPPPPPPP PXPUUPXP PPXUUXPP PPPXXPPP PPPPPPPP QQQQQQQQ PPPPPPPP pPPPPPPp pppppppp ........ ........')
    d['body.back'] = rows('QQQQQQQQ PPPPPPPP PPPXXPPP PPXPPXPP PPPXXPPP PPPPPPPP QQQQQQQQ PPPPPPPP pPPPPPPp pppppppp ........ ........')
    d['body.side'] = rows('QQQQ PPPP PPPP PPPP PPPP PPPP QQQQ PPPP PPPP pppp .... ....')
    d['arm'] = rows('PPPP PQQP PPPP pppp PPPP PPPP pppp .... QQQQ PPPP PXXP pppp')
    d['arm.top'] = rows('PPPP PQQP PQQP pppp')
    d['leg'] = rows('PPPP PPPP PXPP PPPP PQQP PQQP pppp')
    d['waist'] = rows('QQQQQQQQ PPPUUPPP PPPPPPPP pPPPPPPp .pppppp.')
    d['boot'] = rows('QQQQ PPPP PXPP pppp PPPP pppp')
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== SUNSTONE
# Gold-orange plate with a radiant sun: a disc of white gold ringed by eight rays on the breast, a notched sun-crown helm. Emissive: the rays.
def sunstone():
    d = {}
    d['head.front'] = rows('P.PPPP.P PPPPPPPP PXPllPXP QQQQQQQQ P..PP..P P..PP..P ........ ........')
    d['head.side'] = rows('PPPPPPPP PPXPPPXP PPPPPPPP QQQQQQQQ PPPPPPP. pPPPP... ppp..... ........')
    d['head.back'] = rows('P.PPPP.P PPPPPPPP PXPPPPXP PPPPPPPP PPPPPPPP pPPPPPPp .pPPPPp. ........')
    d['head.top'] = rows('PPPPPPPP PPXPPXPP PXPllPXP PPlQQlPP PPlQQlPP PXPllPXP PPXPPXPP PPPPPPPP')
    d['hat.front'] = rows('........ ........ ........ QQQQQQQQ ........ ........ ........ ........')
    d['hat.side'] = rows('........ ........ ........ QQQQQQQQ ........ ........ ........ ........')
    d['hat.back'] = rows('........ ........ ........ QQQQQQQQ ........ ........ ........ ........')
    d['body.front'] = rows('PPPPPPPP PPPXXPPP PXPPPPXP PPlQQlPP XPQ**QPX XPQ**QPX PPlQQlPP PXPPPPXP PPPXXPPP pppppppp ........ ........')
    d['body.back'] = rows('PPPPPPPP PPPPPPPP PPPPPPPP PPPXXPPP PPXllXPP PPXllXPP PPPXXPPP PPPPPPPP PPPPPPPP pppppppp ........ ........')
    d['body.side'] = rows('PPPP PPPP PPPP PPPP PPXP PPXP PPPP PPPP PPPP pppp .... ....')
    d['arm'] = rows('PPPP PPPP PXXP PPPP pppp .... .... .... .... .... .... ....')
    d['arm.top'] = rows('PXXP XQQX XQQX PXXP')
    d['leg'] = rows('PPPP PPPP PPPP PPPP PXXP PPPP pppp')
    d['waist'] = rows('QQQQQQQQ PPXXXXPP PPPPPPPP pPPPPPPp .pppppp.')
    d['boot'] = rows('QQQQ PPPP PXPP PPPP PPPP pppp')
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== VERMILION
# Red lacquer with gold borders: a kabuto helm with a gold brow plate and a flared neck guard, a gold mon on the breast, big layered shoulder plates.
def vermilion():
    d = {}
    d['head.front'] = rows('PPPPPPPP PPPQQPPP PPQllQPP QQQQQQQQ P..PP..P P..PP..P ........ ........')
    d['head.side'] = rows('PPPPPPPP PPPPPPPP PPPPPPPP QQQQQQQQ PPPPPPP. pPPPP... ppp..... ........')
    d['head.back'] = rows('PPPPPPPP PPPPPPPP PPPPPPPP QQQQQQQQ PPPPPPPP pPPPPPPp pPPPPPPp QQQQQQQQ')
    d['head.top'] = rows('PPPPPPPP PPPQQPPP PPQllQPP PPQllQPP PPQllQPP PPQllQPP PPPQQPPP PPPPPPPP')
    d['hat.front'] = rows('........ ........ ........ QQQQQQQQ ........ ........ ........ ........')
    d['hat.side'] = rows('........ ........ ........ QQQQQQQQ ........ ........ ........ ........')
    d['hat.back'] = rows('........ ........ ........ QQQQQQQQ ........ ........ ........ QQQQQQQQ')
    d['body.front'] = rows('QQQQQQQQ PPPPPPPP PPPQQPPP PPQllQPP PPQllQPP PPPQQPPP pppppppp PPPPPPPP PPPPPPPP QQQQQQQQ ........ ........')
    d['body.back'] = rows('QQQQQQQQ PPPPPPPP PPPPPPPP PPPQQPPP PPPQQPPP PPPPPPPP pppppppp PPPPPPPP PPPPPPPP QQQQQQQQ ........ ........')
    d['body.side'] = rows('QQQQ PPPP PPPP PPPP PPPP PPPP pppp PPPP PPPP QQQQ .... ....')
    d['arm'] = rows('PPPP PPPP PPPP PPPP pppp QQQQ .... .... .... .... .... ....')
    d['arm.top'] = rows('PPPP PQQP PQQP pppp')
    d['leg'] = rows('PPPP PPPP PPPP PPPP PQQP PPPP pppp')
    d['waist'] = rows('QQQQQQQQ PPPPPPPP PPPPPPPP pPPPPPPp .pppppp.')
    d['boot'] = rows('QQQQ PPPP PPPP PPPP PPPP QQQQ')
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== GEHENITE
# Blackened plate cracked by ember veins: a closed helm with burning eye slits, a cracked cuirass. Emissive: the veins and the eyes.
def gehenite():
    d = {}
    d['head.front'] = rows('PPPPPPPP PPPppPPP PPPPPPPP pVX**XVp PPPppPPP PrPppPrP pRPPPPRp .pppppp.')
    d['head.side'] = rows('PPPPPPPP PPPPPPPP PPPPPXPP PPPPXVVP PPPPPPPP pPPPPPPP .pRPPPRP ..pppppp')
    d['head.back'] = rows('PPPPPPPP PPPXPPPP PPXPPPPP PPPPXPPP PPPPPPPP pPPPPPPp .pPPPPp. ........')
    d['head.top'] = rows('PPPPPPPP PPPPPPPP PPPPXPPP PPPXXPPP PPPXPPPP PPPPPPPP PPPPPPPP PPPPPPPP')
    d['hat.front'] = rows('........ ........ pppppppp ........ ........ ........ ........ ........')
    d['hat.side'] = rows('........ ........ pppppppp ........ ........ ........ ........ ........')
    d['hat.back'] = rows('........ ........ pppppppp ........ ........ ........ ........ ........')
    d['body.front'] = rows('pPPPPPPp PPPPPPPP PRPPXPRP PPPPX*PP PPPXXPPP PPPX*PPP PRXXPPRP PPXPPPPP pPPPPPPp pppppppp ........ ........')
    d['body.back'] = rows('pPPPPPPp PPPPPPPP PRPPPPRP PPPXPPPP PPXX*PPP PPPXPPPP PRPPPPRP PPPPPPPP pPPPPPPp pppppppp ........ ........')
    d['body.side'] = rows('pPPP PPPP PRPP PPPP PXPP PPXP PPPP PPPP PPPP pppp .... ....')
    d['arm'] = rows('PPPP PRRP PPPP pppp PPXP PPPP pppp .... PRRP PPPP PXPP pppp')
    d['arm.top'] = rows('PPPP PRRP PRRP pppp')
    d['leg'] = rows('PPPP PRRP PPXP PPPP PPPP PRRP pppp')
    d['waist'] = rows('RRRRRRRR PPPPPPPP PPXXPPPP pPPPPPPp .pppppp.')
    d['boot'] = rows('RRRR PPPP PPXP pppp PPPP pppp')
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


def fleck(rows_, ch, mod=11, mul=(5, 3), only='L', off=0):
    """Scatter a decal over the pixels of a pattern that carry one of the letters `only`: a fixed lattice, not noise."""
    out = []
    for y, r in enumerate(rows_):
        out.append(''.join(ch if (c in only and (x * mul[0] + y * mul[1] + off) % mod == 0) else c for x, c in enumerate(r)))
    return out


def tile(pat, w, h, ox=0):
    return pat(w, h, ox)


# ================================================================================================== LAPIS
# Deep blue cut as scale mail, a few flecks of gold, gold hems; a scale coif that leaves the face open.
def lapis():
    sc = scales('LPp', 4, 4)
    d = {}
    d['head.front'] = over(fleck(tile(sc, 8, 8), '8', 17), rows('........ ........ ........ QQQQQQQQ PP____PP P______P ........ ........'))
    d['head.side'] = over(fleck(tile(sc, 8, 8, 2), '8', 17), rows('........ ........ ........ QQQQQQQQ PPPPPP__ PPPP.... PP...... ........'))
    d['head.back'] = over(fleck(tile(sc, 8, 8, 4), '8', 17), rows('........ ........ ........ QQQQQQQQ ........ ........ ..PPPP.. ........'))
    d['head.top'] = fleck(tile(sc, 8, 8), '8', 17)
    d['body.front'] = over(fleck(tile(sc, 8, 12), '8', 17), rows('QQQQQQQQ ........ ........ ........ ........ ........ ........ ........ QQQQQQQQ ........ ........ ........'))
    d['body.back'] = over(fleck(tile(sc, 8, 12, 4), '8', 17), rows('QQQQQQQQ ........ ........ ........ ........ ........ ........ ........ QQQQQQQQ ........ ........ ........'))
    d['body.side'] = over(tile(sc, 4, 12), rows('QQQQ .... .... .... .... .... .... .... QQQQ .... .... ....'))
    d['arm'] = over(tile(sc, 4, 12), rows('.... .... .... .... QQQQ .... .... ____ ____ ____ ____ ____'))
    d['arm.top'] = tile(sc, 4, 4)
    d['leg'] = over(tile(sc, 4, 7), rows('QQQQ .... .... .... .... .... ....'))
    d['waist'] = over(tile(sc, 8, 5), rows('QQQQQQQQ ........ ........ ........ ........'))
    d['boot'] = over(tile(sc, 4, 6), rows('QQQQ .... .... .... .... pppp'))
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== EMERALD
# Faceted green: the breast and the dome are cut stones (one large facet each), the limbs polished plate, with gold bands and a big gem on the brow and the breast.
def emerald():
    fc = facets('LPpr', 8)
    d = {}
    d['head.front'] = over(tile(plain('P'), 8, 8), rows('........ ........ ...XX... QQQQQQQQ P..PP..P P..PP..P ........ ........'))
    d['head.side'] = over(tile(plain('P'), 8, 8), rows('........ ........ ........ QQQQQQQQ ......__ ....___. ........ ........'))
    d['head.back'] = over(tile(plain('P'), 8, 8), rows('........ ........ ........ QQQQQQQQ ........ ........ ..PPPP.. ........'))
    d['head.top'] = tile(fc, 8, 8)
    d['hat.front'] = rows('........ ........ ...QQ... ...QQ... ........ ........ ........ ........')
    d['body.front'] = over(tile(fc, 8, 12), rows('QQQQQQQQ ........ ..QQQQ.. .QXXXXQ. .QX**XQ. .QXXXXQ. ..QQQQ.. ........ QQQQQQQQ ........ ........ ........'))
    d['body.back'] = over(tile(fc, 8, 12, 0), rows('QQQQQQQQ ........ ........ ........ ........ ........ ........ ........ QQQQQQQQ ........ ........ ........'))
    d['body.side'] = over(tile(plain('P'), 4, 12), rows('QQQQ .... .... .... .... .... .... .... QQQQ .... .... ....'))
    d['arm'] = over(tile(plain('P'), 4, 12), rows('.... .... .... QQQQ .... .... .... ____ ____ ____ ____ ____'))
    d['arm.top'] = over(tile(plain('P'), 4, 4), rows('.... .XX. .XX. ....'))
    d['leg'] = over(tile(plain('P'), 4, 7), rows('QQQQ .... .... .... .QX. .... ....'))
    d['waist'] = over(tile(plain('P'), 8, 5), rows('QQQQQQQQ ........ ...XX... ........ ........'))
    d['boot'] = over(tile(plain('P'), 4, 6), rows('QQQQ .... .... .... .... pppp'))
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== BLOODSTONE
# Dark iron plate set with crimson cabochons: a spiked helm with a stone on the brow, a stone on each pauldron and one on the breast.
def bloodstone():
    d = {}
    d['head.front'] = rows('PPPPPPPP PPPPPPPP PPPxXXxPP'[:0] or 'PPPPPPPP PPPPPPPP PPUXXPPP QQQQQQQQ P..PP..P P..PP..P ........ ........')
    d['head.side'] = rows('PPPPPPPP PPPPPPPP PPPPPPPP QQQQQQQQ PPPPPPP. pPPPP... ppp..... ........')
    d['head.back'] = rows('PPPPPPPP PPPPPPPP PPPPPPPP QQQQQQQQ PPPPPPPP pPPPPPPp .pPPPPp. ........')
    d['head.top'] = rows('PPPPPPPP PPPPPPPP PPPPPPPP PPPxXPPP PPPXxPPP PPPPPPPP PPPPPPPP PPPPPPPP')
    d['hat.front'] = rows('........ ........ ..xXX... ..XX+... ........ ........ ........ ........'.replace('..xXX...', '...xX...').replace('..XX+...', '...U....'))
    d['body.front'] = rows('QQQQQQQQ PPPPPPPP PPxXXxPP PPX+XXPP PPxXXxPP PPPxxPPP PPPPPPPP QQQQQQQQ pPPPPPPp pppppppp ........ ........')
    d['body.back'] = rows('QQQQQQQQ PPPPPPPP PPPPPPPP PPPppPPP PPPppPPP PPPppPPP PPPPPPPP QQQQQQQQ pPPPPPPp pppppppp ........ ........')
    d['body.side'] = rows('QQQQ PPPP PPPP PPPP PPPP PPPP PPPP QQQQ PPPP pppp .... ....')
    d['arm'] = rows('PPPP PxXP PxxP pppp PPPP PPPP pppp .... QQQQ PPPP PPPP pppp')
    d['arm.top'] = rows('PPPP PPPP PPPP pppp')
    d['leg'] = rows('PPPP PPPP PPPP PPPP PxXP PxxP pppp')
    d['waist'] = rows('QQQQQQQQ PPPxXPPP PPPPPPPP pPPPPPPp .pppppp.')
    d['boot'] = rows('QQQQ PPPP PPPP pppp PPPP pppp')
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== WOLFHIDE
# Hide and fur: a cap with a fur brim, a fur mantle over a leather jerkin crossed by a strap with an iron buckle, claws at the throat.
def wolfhide():
    fr = fur('QqL')
    d = {}
    d['head.front'] = over(tile(plain('P'), 8, 8), rows('........ ........ QQQQQQQQ QqQQQQqQ P_QQQQ_P P______P ........ ........'))
    d['head.side'] = over(tile(plain('P'), 8, 8), rows('........ ........ QQQQQQQQ QqQQQQqQ PPPPP___ PPP..... ........ ........'))
    d['head.back'] = over(tile(plain('P'), 8, 8), rows('........ ........ QQQQQQQQ qQQqQQqQ PPPPPPPP pPPPPPPp ..pPPp.. ........'))
    d['head.top'] = tile(plain('P'), 8, 8)
    d['hat.front'] = rows('........ ........ QqQQQQqQ ........ ........ ........ ........ ........')
    d['hat.side'] = rows('........ ........ QqQQQQqQ ........ ........ ........ ........ ........')
    d['hat.back'] = rows('........ ........ QqQQQQqQ ........ ........ ........ ........ ........')
    d['body.front'] = over(tile(plain('P'), 8, 12), rows('QqQQQQqQ QQXQQXQQ ........ ..r..... ...r.... ....rr.. ......r. ......r. ...uUUu.. ........ ........ ........'.replace('...uUUu..', 'qqqqqqqq')))
    d['body.back'] = over(tile(plain('P'), 8, 12), rows('QqQQQQqQ QQQQQQQQ ........ .....r.. ....r... ...r.... ..r..... ..r..... qqqqqqqq ........ ........ ........'))
    d['body.side'] = rows('QQQQ PPPP PPPP PPPP PPPP PPPP PPPP qqqq PPPP pppp .... ....')
    d['arm'] = rows('QqQQ QQQQ QqQQ pppp PPPP PPPP PPPP pppp QQQQ qQQq PPPP pppp')
    d['arm.top'] = rows('QqQQ QQQQ QqQQ QQQQ')
    d['leg'] = rows('PPPP PPPP PPPP PPPP PPPP PPPP pppp')
    d['waist'] = rows('qqqqqqqq PPuUUuPP PPPPPPPP pPPPPPPp .pppppp.')
    d['boot'] = rows('QqQQ QQQq PPPP PPPP PPPP pppp')
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== BATSKIN
# Bat membrane stretched on bone spars, dark violet, scalloped at every edge: the spars of two wings meet in a red heart on the breast; a hood with two red eyes.
def batskin():
    mb = plain('P')
    d = {}
    d['head.front'] = rows('PPPPPPPP PPPPPPPP P7PPPP7P P.VVVV.P PVX..XVP PVVVVVVP .PVVVVP. ..PPPP..')
    d['head.front'][4] = 'PVX**XVP'
    d['head.side'] = rows('PPPPPPPP PPPPPPPP PP7PPPPP PPPPPPPP PPPPPPV. pPPPPV.. .pPPP... ........')
    d['head.back'] = rows('PPPPPPPP PPPPPPPP PPP77PPP PPPPPPPP pPPPPPPp .pPPPPp. ..pPPp.. ........')
    d['head.top'] = rows('PPPPPPPP PP7PP7PP PPP77PPP PPPPPPPP PPPPPPPP PPPPPPPP PPPPPPPP PPPPPPPP')
    d['body.front'] = rows('QQQQQQQQ PPPPPPPP P7PPPP7P PP7PP7PP PPP77PPP PPPXXPPP PPPXXPPP PPPPPPPP pPPPPPPp ..pppp.. ........ ........')
    d['body.back'] = rows('QQQQQQQQ PPPPPPPP PPPPPPPP PPP77PPP PPP77PPP PPP77PPP PPPPPPPP PPPPPPPP pPPPPPPp ..pppp.. ........ ........')
    d['body.side'] = rows('QQQQ PPPP PPPP PPPP PPPP PPPP PPPP PPPP pPPP .... .... ....')
    d['arm'] = rows('PPPP P7PP PPPP PPPP pppp .... .... .... .... .... .... ....')
    d['arm.top'] = rows('PPPP P77P PPPP pppp')
    d['leg'] = rows('PPPP PPPP PPPP PPPP PPPP PPPP p..p')
    d['waist'] = rows('QQQQQQQQ PPPPPPPP PPPPPPPP pPPPPPPp .p.pp.p.')
    d['boot'] = rows('QQQQ PPPP PPPP PPPP PPPP pppp')
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== WRAITHSHROUD
# Layers of tattered cloth fading into nothing at every hem, a hood on a dark void with two ghost eyes, ectoplasm at the clasp. Emissive: eyes and clasp.
def shroud():
    cl = folds('PPLPPPpP')
    d = {}
    d['head.front'] = rows('PPPPPPPP PPPPPPPP PPPPPPPP PVVVVVVP PVVVVVVP PVX**XVP PVVVVVVP P.VVVV.P')
    d['head.side'] = over(tile(cl, 8, 8, 1), rows('........ ........ ........ ........ ........ ........ .._..... ____....'))
    d['head.back'] = over(tile(cl, 8, 8, 3), rows('........ ........ ........ ........ ........ ........ _.__.__. __.__.__'))
    d['head.top'] = tile(cl, 8, 8)
    d['body.front'] = over(tile(cl, 8, 12), rows('QQQQQQQQ ........ ........ ...XX... ...**... ........ ........ ........ ........ ........ _.._..._ __.__.__'))
    d['body.back'] = over(tile(cl, 8, 12, 2), rows('........ ........ ........ ........ ........ ........ ........ ........ ........ ........ _.._..._ __.__.__'))
    d['body.side'] = over(tile(cl, 4, 12), rows('.... .... .... .... .... .... .... .... .... .... _.._ __.__'.replace('__.__', '_.._')))
    d['arm'] = over(tile(cl, 4, 12), rows('.... .... .... .... .... .... .... .... ____ ____ ____ ____'))
    d['arm.top'] = tile(cl, 4, 4)
    d['leg'] = over(tile(cl, 4, 7), rows('.... .... .... .... .... .... ....'))
    d['waist'] = over(tile(cl, 8, 5), rows('qqqqqqqq ........ ........ ........ _.._..._'))
    d['boot'] = over(tile(cl, 4, 6), rows('.... .... .... .... _.._ ____'))
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== BONEPLATE
# Lamellar plate: small bone plates laced with sinew, a skull-cap with a brow ridge, tusk pauldrons and a lashed breast.
def boneplate():
    lm = lamellar('LPp', '7', '8')
    d = {}
    d['head.front'] = over(tile(lm, 8, 8), rows('........ ........ QQQQQQQQ PPPPPPPP P_PPPP_P P__PP__P ________ ________'))
    d['head.side'] = over(tile(lm, 8, 8, 1), rows('........ ........ QQQQQQQQ ........ ........ ____.... ........ ........'))
    d['head.back'] = over(tile(lm, 8, 8, 2), rows('........ ........ QQQQQQQQ ........ ........ ........ _......_ __....__'))
    d['head.top'] = over(tile(lm, 8, 8), rows('........ ........ ...77... ...77... ...77... ...77... ........ ........'))
    d['body.front'] = over(tile(lm, 8, 12), rows('QQQQQQQQ PPPPPPPP ........ ........ ...77... ...88... ...77... ........ QQQQQQQQ ........ ........ ........'))
    d['body.back'] = over(tile(lm, 8, 12, 2), rows('QQQQQQQQ PPPPPPPP ........ ........ ...77... ...77... ...77... ........ QQQQQQQQ ........ ........ ........'))
    d['body.side'] = over(tile(lm, 4, 12), rows('QQQQ PPPP .... .... .... .... .... .... QQQQ .... .... ....'))
    d['arm'] = over(tile(lm, 4, 12), rows('.PP. PPPP .... QQQQ .... .... ____ ____ QQQQ .... .... QQQQ'))
    d['arm.top'] = over(tile(lm, 4, 4), rows('.PP. PPPP .... ....'))
    d['leg'] = over(tile(lm, 4, 7), rows('QQQQ .... .... .... QQQQ .... ....'))
    d['waist'] = over(tile(lm, 8, 5), rows('QQQQQQQQ ........ ...88... ........ ........'))
    d['boot'] = over(tile(lm, 4, 6), rows('QQQQ .... .... .... .... pppp'))
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


# ================================================================================================== CHITIN
# Overlapping carapace segments, each with a lit arc and a curved shade, an iridescent sheen of teal, violet and gold along the arcs.
def chitin():
    cp = carapace('LPp')
    d = {}
    d['head.front'] = over(tile(cp, 8, 8), rows('........ ........ ........ P8UUU8P. XX....XX XX____XX ________ ________'.replace('P8UUU8P.', 'Q8Q..Q8Q')))
    d['head.side'] = over(tile(cp, 8, 8, 2), rows('........ ........ ........ ........ ....____ ....____ ........ ........'))
    d['head.back'] = over(tile(cp, 8, 8, 4), rows('........ ........ ........ ........ ........ _......_ __....__ ___..___'))
    d['head.top'] = over(tile(cp, 8, 8), rows('........ ...88... ...88... ........ ........ ........ ........ ........'))
    d['body.front'] = over(tile(cp, 8, 12), rows('QQQQQQQQ ........ ...88... ..8UU8.. ...88... ........ ........ ........ ........ ........ ........ ........'))
    d['body.back'] = over(tile(cp, 8, 12, 3), rows('QQQQQQQQ ........ ........ ...88... ........ ........ ........ ........ ........ ........ ........ ........'))
    d['body.side'] = over(tile(cp, 4, 12), rows('QQQQ .... .... .... .... .... .... .... .... .... .... ....'))
    d['arm'] = over(tile(cp, 4, 12), rows('.... .... .... .... .... .... .... .... QQQQ .... .... ....'))
    d['arm.top'] = over(tile(cp, 4, 4), rows('.... .88. .88. ....'))
    d['leg'] = over(tile(cp, 4, 7), rows('QQQQ .... .... .... .... .... ....'))
    d['waist'] = over(tile(cp, 8, 5), rows('QQQQQQQQ ........ ........ ........ ........'))
    d['boot'] = over(tile(cp, 4, 6), rows('QQQQ .... .... .... .... pppp'))
    d['boot.sole'] = rows('pppp pppp pppp pppp')
    return build(d)


DESIGNS = {'frostgold': frostgold, 'silver': silver, 'spirit_iron': spirit_iron, 'moonsteel': moonsteel, 'sunstone': sunstone, 'vermilion': vermilion,
           'gehenite': gehenite, 'lapis': lapis, 'emerald': emerald, 'bloodstone': bloodstone, 'wolfhide': wolfhide, 'batskin': batskin, 'shroud': shroud,
           'boneplate': boneplate, 'chitin': chitin}
