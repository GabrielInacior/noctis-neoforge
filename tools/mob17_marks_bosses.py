"""Hand-placed marks of the 19 bosses (mobs 17).  Address = (bone, nth box of that bone, faces) as printed by tools/mob17_parts.py.
Every mark says something about who the boss is (docs/LORE.md): the cloth, the wounds and the heraldry are the character's story."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bosses import lit
import mob17_paint as P
import mob17_lib as L

M = P.MARKS


def mark(rig, bone, nth, faces=None):
    def deco(fn):
        M.setdefault(rig, []).append((bone, nth, faces, fn))
        return fn
    return deco


# ---------------------------------------------------------------- Countess Maren, Elder of Vesper
# "One of her blood strong enough to stop fearing her" / "a girl asked if feeding hurt her": a woman who still has a face.
@mark('boss_maren', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.44, gap=.5, eye_w=2.2, white='f4ecea', iris='b0203a', pupil='120408', brow='2a141c', lips='a02a3c', lips_v=.8, lip_w=.4, fangs=True, cheek=-.4, lash='1a0a10')
    L.freckles(F, '7a1a2a', 2, (.2, .55, .8, .65), 3)     # a tear track that dried
    L.line(F, (.3, .54), (.3, .68), '8a1a2a'); L.line(F, (.7, .54), (.7, .62), '8a1a2a')


@mark('boss_maren', 'chest', 0, ('front',))
def _(F, f):
    L.brocade(F, .1, .95, '9a2a3c', 3, 'diamond')
    L.band(F, 'h', .62, .8, '2a0a12', edge=None); L.rivets(F, .66, 2, 'd9a441', '2a0a12', 1)
    L.glyph(F, 'drop', .5, .32, '1a0a10', 1, edge='b0405a')   # the Vesper drop at her heart


@mark('boss_maren', 'chest', 0, ('back',))
def _(F, f):
    L.brocade(F, .05, .98, '8a2436', 3, 'scale')
    L.stitches(F, (.5, .05), (.5, .98), '2a0a12', 3, 1)


for b in ('skirt1', 'skirt2', 'skirt3'):
    @mark('boss_maren', b, 0, ('front', 'back', 'left', 'right'))
    def _(F, f, b=b):
        L.brocade(F, .0, .75, '8a2436', 3, 'diamond')
        L.hem(F, 1, '1a0a10', '3a0e1a', 2, 'zig')


# ---------------------------------------------------------------- Grandmaster Aldric: 3,008 burnings, one innocent
@mark('boss_aldric', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.5, gap=.52, eye_w=2.0, white='e8e0d0', iris='5a7a9a', pupil='0e1218', brow='b9b5ad', brow_v=.36, nose_v=.66, lips='7a4a46', lips_v=.84, lip_w=.3, cheek=-.7, jaw=-.5)
    L.scar(F, (.18, .3), (.34, .78), c='c8a090', edge='6a3a30', amp=.2)        # the cut of the one he could not save
    L.freckles(F, '8a6a50', 6, (.15, .45, .85, .8), 9)


@mark('boss_aldric', 'chest', 0, ('front',))
def _(F, f):
    L.glyph(F, 'sun', .5, .38, 'e8c860', edge='5a3a14')                         # the Dawn sun, worn on the heart
    L.band(F, 'h', .74, .9, '3e2818'); L.rivets(F, .76, 2, 'c8a850', '2a1a0e', 1)
    L.tally(F, .12, .88, 10, 'c8b898', 1.1, 2)                                  # his count of the burnings, scratched into the coat
    L.wound(F, .8, .3, 1.2, 'burn')


@mark('boss_aldric', 'chest', 0, ('back',))
def _(F, f):
    L.glyph(F, 'cross', .5, .4, 'c8a850', edge='3a2412', scale=1)
    L.crease(F, .55)
    L.spatter(F, '2a1a0e', 10, (0, .5, 1, 1), 1, 4)


@mark('boss_aldric', 'chest', 22, ('front',))
def _(F, f):
    L.stitches(F, (.5, 0), (.5, 1), '9a9488', 2, 1)                              # the white surplice
    L.brocade(F, .1, .9, 'cfc8b8', 3, 'stripe')
    L.spatter(F, '7a1a1a', 5, (0, .4, 1, 1), 1, 6)


# ---------------------------------------------------------------- Witchfinder Kael
@mark('boss_kael', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.52, gap=.55, eye_w=1.8, white='e8d8c0', iris='c85a14', pupil='1a0a04', brow='18141a', brow_v=.38, lips='5a3030', lips_v=.84, lip_w=.28, cheek=-.9, jaw=-.7)
    L.scar(F, (.2, .6), (.45, .9), c='9a8070', edge='3a2020', stitch='1a1418', amp=.2)


@mark('boss_kael', 'chest', 0, ('front',))
def _(F, f):
    L.glyph(F, 'x', .3, .3, '7a1a1a', 1)                                         # accusation marks, one per name
    L.glyph(F, 'x', .62, .46, '7a1a1a', 1)
    L.band(F, 'v', .5, .5, '3a3640'); L.rivets(F, .2, 2, 'a0a0a8', '101014', 1)
    L.wound(F, .75, .72, 1.2, 'burn')


@mark('boss_kael', 'chest', 0, ('back',))
def _(F, f):
    L.crease(F, .45); L.crease(F, .78)
    L.claws(F, .2, .2, 3, 4, '0a0a0e', 1.0, .3, 3)
    L.stitches(F, (.5, 0), (.5, 1), '34303a', 3, 1)


@mark('boss_kael', 'coatB', 0, ('front', 'back'))
def _(F, f):
    L.crease(F, .35); L.crease(F, .7)
    L.hem(F, 1, '34303a', '16141a', 2, 'zig')
    L.spatter(F, '5a4a3a', 12, (0, .5, 1, 1), 1, 2)


# ---------------------------------------------------------------- Dorcas Reed, Marshal of the Gunwarden: claw marks under wildflowers
@mark('boss_dorcas', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.5, gap=.52, eye_w=2.0, white='f0e8d8', iris='4a6a3a', pupil='0e1208', brow='4a3a2a', brow_v=.35, lips='9a5a4a', lips_v=.82, lip_w=.3, cheek=-.5, jaw=-.5)
    L.freckles(F, 'a06a4a', 9, (.15, .5, .85, .72), 4)
    L.scar(F, (.74, .3), (.9, .62), c='d8a890', edge='7a4a38', amp=.1)


@mark('boss_dorcas', 'chest', 0, ('front',))
def _(F, f):
    L.claws(F, .22, .22, 3, 5, '6a4a2a', 1.1, .25, 1)                           # the marks under the flowers
    L.band(F, 'h', .62, .8, '5a3e26'); L.rivets(F, .66, 2, 'd0b070', '2a1a0e', 1)
    L.patch(F, .6, .12, 2.5, 2, '8a6a4a', '3a2a1a')


@mark('boss_dorcas', 'body', 2, ('front',))
def _(F, f):
    L.crease(F, .4); L.crease(F, .75)
    L.hem(F, 1, '6a583a', '8f774f', 2, 'zig')


@mark('boss_dorcas', 'chest', 12, ('front', 'back'))
def _(F, f):
    L.spatter(F, '5a4a2a', 8, (0, 0, 1, 1), 1, 5)
    L.crease(F, .5)


# ---------------------------------------------------------------- Magister Quell (the hidden name)
@mark('boss_quell', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.5, gap=.52, eye_w=2.0, white='f0f0f0', iris='40c0c8', pupil='062428', brow='c8c8d0', brow_v=.34, lips='8a6a6a', lips_v=.83, lip_w=.26, cheek=-.5, jaw=-.5)
    L.wobbly(F, (.2, .22), (.8, .22), '8a8a98', .3, 1, 3)                        # old man's forehead lines
    L.wobbly(F, (.25, .27), (.75, .27), '9a9aa8', .3, 1, 4)


@mark('boss_quell', 'chest', 0, ('front',))
def _(F, f):
    L.glyph(F, 'rune_a', .3, .35, lit('60e0f0'), 1)
    L.glyph(F, 'rune_c', .5, .35, lit('60e0f0'), 1)
    L.glyph(F, 'rune_d', .7, .35, lit('60e0f0'), 1)
    L.band(F, 'h', .6, .8, '0e2a30'); L.rivets(F, .64, 2, 'd6b050', '06161a', 1)
    L.spatter(F, 'e8e0cc', 6, (0, .7, 1, 1), 1, 9)                                # ledger dust


@mark('boss_quell', 'chest', 0, ('back',))
def _(F, f):
    for k, g in enumerate(('rune_b', 'rune_a', 'rune_c', 'rune_d')):
        L.glyph(F, g, .2 + .2 * k, .3 + .12 * (k % 2), lit('40c8d8'), 1)         # his hidden name, nearly spelled
    L.crease(F, .62)


@mark('boss_quell', 'body', 1, ('front', 'back'))
def _(F, f):
    L.brocade(F, .0, 1, '2a7a84', 3, 'diamond')
    L.crease(F, .5)


# ---------------------------------------------------------------- Mister Lamb
@mark('boss_lamb', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.5, gap=.5, eye_w=2.0, white='f4ece4', iris='6a7a8a', pupil='10141a', brow='6a5a48', brow_v=.36, lips='a06a60', lips_v=.82, lip_w=.28, cheek=-.4, jaw=-.4, lash=None)
    L.freckles(F, 'b88a70', 5, (.2, .55, .8, .7), 6)
    L.dot(F, .5, .9, '8a5a50')


@mark('boss_lamb', 'chest', 0, ('front',))
def _(F, f):
    L.stitches(F, (.5, 0), (.5, 1), '3c3f46', 2, 1)
    L.patch(F, .12, .55, 2.4, 2.4, '8a8e98', '3c3f46')
    L.spatter(F, '6a1a1a', 4, (.3, .3, 1, 1), 1, 8)                               # one stain he scrubs every night
    for k in range(3): L.dot(F, .72, .18 + k * .16, '2a2c32')


@mark('boss_lamb', 'chest', 1, ('front', 'back', 'top'))
def _(F, f):
    L.spatter(F, 'b8b0a0', 14, (0, 0, 1, 1), 1, 2)                                # the scarf of wool, thin spots


# ---------------------------------------------------------------- Rada, Mother Naamah, Steinar Unpaid
@mark('boss_rada', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.5, gap=.5, eye_w=2.0, white='e8e0c0', iris='6a8a3a', pupil='10180a', brow='3a3426', brow_v=.34, lips='7a5a42', lips_v=.82, lip_w=.3, cheek=-.7, jaw=-.7)
    for k in range(4): L.wobbly(F, (.15, .2 + k * .04), (.85, .2 + k * .04), '8a7a5a', .25, 1, k)   # the lines of a hundred winters


@mark('boss_rada', 'chest', 0, ('front',))
def _(F, f):
    L.patch(F, .1, .5, 2.4, 2.2, '6a5a3a', '2a2214')                              # patched, mended, kept
    L.patch(F, .62, .2, 2.0, 2.0, '7a6a4a', '2a2214')
    L.tally(F, .1, .12, 7, 'c8b898', 1.1, 2)                                     # the rent roll, by household
    L.crease(F, .45)


@mark('boss_rada', 'skirt1', 0, ('front', 'back'))
def _(F, f):
    L.spatter(F, '3a5a28', 14, (0, .4, 1, 1), 1, 3)                              # moss from the cellar
    L.hem(F, 1, '3a2e20', '5b4632', 2, 'dots')


@mark('boss_naamah', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.5, gap=.5, eye_w=2.2, white='f8f0f8', iris='b070e8', pupil='1a0a28', brow='1a1024', brow_v=.34, lips='8a3a6a', lips_v=.83, lip_w=.3, cheek=-.35, jaw=-.4, lash='120a1c')
    L.wound(F, .5, .12, .6, 'gash', col=lit('e8b4ff'))                            # a sigil mark between the brows


@mark('boss_naamah', 'chest', 0, ('front',))
def _(F, f):
    for k, g in enumerate(('rune_a', 'rune_c', 'rune_b', 'rune_d', 'rune_a')):
        L.glyph(F, g, .12 + .19 * k, .25 + .06 * (k % 2), lit('e8b4ff'), 1)      # the one sentence, unfinished
    L.brocade(F, .5, .98, '5a2f7a', 3, 'diamond')


@mark('boss_naamah', 'skirt2', 0, ('front', 'back', 'left', 'right'))
def _(F, f):
    L.brocade(F, 0, .8, '5a2f7a', 3, 'scale')
    L.hem(F, 1, '16101e', '3a1f56', 2, 'zig')


@mark('boss_steinar', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.5, gap=.52, eye_w=1.8, white='3a423e', iris=lit('dff4ff'), pupil='0e1216', brow='3a423e', brow_v=.34, lips='4a4a48', lips_v=.84, lip_w=.3, cheek=-.9, jaw=-.9)
    L.crack(F, .35, .12, 7, '1a201e', drift=(.15, 1))


@mark('boss_steinar', 'chest', 0, ('front',))
def _(F, f):
    L.tally(F, .08, .1, 15, 'd8d0b8', 1.0, 3)                                    # the debts, each a stroke
    L.tally(F, .08, .4, 10, 'd8d0b8', 1.0, 3)
    L.glyph(F, 'bar', .5, .8, '1a1e20', 1)
    L.crack(F, .8, .2, 8, '14181a', drift=(-.2, 1))


@mark('boss_steinar', 'chest', 0, ('back',))
def _(F, f):
    L.wound(F, .5, .4, 1.4, 'rot')
    L.crack(F, .3, .1, 9, '14181a', drift=(.1, 1))
    L.hem(F, 1, '2a3030', '4a5852', 2, 'dots')


# ---------------------------------------------------------------- Oona, Dagan, Hesper (the Limiar wolves)
@mark('boss_oona', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.5, gap=.5, eye_w=2.0, white='eef4ff', iris='80b8f0', pupil='0a1020', brow='d8e2f4', brow_v=.34, lips='6a7a9a', lips_v=.83, lip_w=.28, cheek=-.5, jaw=-.5)
    L.scar(F, (.16, .3), (.3, .7), c='d0d8e8', edge='5a6a8a', amp=.15)
    L.dot(F, .5, .08, lit('d8f0ff'))


@mark('boss_oona', 'chest', 0, ('front',))
def _(F, f):
    L.glyph(F, 'crescent', .5, .4, lit('c8e0ff'), 1)
    L.brocade(F, .6, .98, '4a5a8a', 3, 'diamond')
    L.spatter(F, 'f0f6ff', 7, (0, 0, 1, .5), 1, 4)


@mark('boss_dagan', 'head', 0, ('front',))
def _(F, f):
    L.scar(F, (.06, .05), (.2, .38), c='a08068', edge='2a1a12', amp=.2)
    L.scar(F, (.8, .6), (.92, .95), c='a08068', edge='2a1a12', amp=.2)
    L.wound(F, .5, .78, .6, 'gash')


@mark('boss_dagan', 'chest', 0, ('front',))
def _(F, f):
    for k in range(5): L.wobbly(F, (.15 + .17 * k, .15), (.2 + .17 * k, .85), '3a261a', .3, 1, k)   # ribs showing through the fur: the lean one
    L.claws(F, .6, .1, 3, 6, '2a1a12', 1.0, .3, 2)


@mark('boss_hesper', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.5, gap=.5, eye_w=2.0, white='1a2412', iris=lit('d8ffb0'), pupil='0a1208', brow='3a2a1c', brow_v=.34, lips='6a4a3a', lips_v=.83, lip_w=.28, cheek=-.7, jaw=-.7)
    L.crack(F, .8, .15, 6, '2a2014', drift=(-.2, 1))
    L.freckles(F, '4a7a3a', 5, (.1, .2, .9, .9), 2)


@mark('boss_hesper', 'chest', 0, ('front',))
def _(F, f):
    L.crack(F, .3, .05, 12, '241a10', drift=(.1, 1)); L.crack(F, .7, .1, 10, '241a10', drift=(-.15, 1))
    L.spatter(F, '6a8a3a', 10, (0, .5, 1, 1), 1, 7)
    L.blob(F, .5, .5, 1.5, '3a2a1a', edge='1a120a', wob=.5)                          # a knothole: where the hemlock went in


# ---------------------------------------------------------------- The Hollow Seraph: a steward of an empty seat
@mark('boss_seraph', 'head', 1, ('front',))
def _(F, f):
    L.crack(F, .62, 0, 12, '8a7a6a', drift=(-.15, 1))                             # a hollow mask that has not been cared for
    L.wobbly(F, (.2, .46), (.4, .46), lit('b898ff'), .2, 1, 1); L.wobbly(F, (.6, .46), (.8, .46), lit('b898ff'), .2, 1, 2)
    L.line(F, (.5, .62), (.5, .78), 'd8d0c0')
    L.dot(F, .5, .9, 'd8b25c'); L.dot(F, .5, .12, 'd8b25c')


@mark('boss_seraph', 'chest', 1, ('front',))
def _(F, f):
    L.brocade(F, .05, .95, 'd8b25c', 4, 'diamond')
    L.glyph(F, 'wing', .5, .3, 'd8b25c', edge='5a4a2a')
    L.stitches(F, (.5, .45), (.5, 1), '9a8a6a', 3, 1)
    L.spatter(F, '8a7a9a', 10, (0, 0, 1, 1), 1, 6)


@mark('boss_seraph', 'robe', 1, ('front', 'back', 'left', 'right'))
def _(F, f):
    L.brocade(F, .1, .9, 'cdbd98', 4, 'stripe')
    L.hem(F, 1, '8a7a52', 'd8b25c', 2, 'zig')
    L.crease(F, .4)


@mark('boss_seraph', 'hemF', 0, ('front',))
def _(F, f):
    L.brocade(F, 0, 1, 'cdbd98', 3, 'stripe')
    L.spatter(F, '3c2a5c', 10, (0, .4, 1, 1), 1, 7)                                # the void leaking through the cloth


# ---------------------------------------------------------------- The Gorged One
@mark('boss_gorged', 'belly', 0, ('front',))
def _(F, f):
    L.wobbly(F, (.5, .08), (.5, .94), '2a1018', .6, 1, 5); L.stitches(F, (.5, .08), (.5, .94), '1a0a10', 2, 1)   # the surgeon's seam
    for k in range(5): L.wound(F, .15 + .17 * k, .2 + .14 * ((k * 5) % 4), .9, 'gash', col='8a1a2a', tag=k)
    L.crack(F, .2, .05, 14, '5a1a3a', drift=(.1, 1)); L.crack(F, .82, .1, 12, '5a1a3a', drift=(-.1, 1))
    L.bite(F, .72, .72, '4a0c14', 2.5)


@mark('boss_gorged', 'belly', 0, ('back',))
def _(F, f):
    L.crack(F, .3, .02, 16, '5a1a3a', drift=(.1, 1)); L.crack(F, .7, .02, 14, '5a1a3a', drift=(-.1, 1))
    L.wound(F, .5, .5, 1.6, 'rot')


@mark('boss_gorged', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.42, gap=.54, eye_w=2.0, white='f0d8d8', iris='b01a3a', pupil='0a0206', brow='2a1a2a', brow_v=.3, lips='5a1a2a', lips_v=.82, lip_w=.5, fangs=True, cheek=-.6, jaw=-.8)
    L.wound(F, .15, .7, .8, 'gash')


@mark('boss_gorged', 'chest', 0, ('front',))
def _(F, f):
    L.bite(F, .3, .35, '4a0c14', 2.2); L.bite(F, .66, .6, '4a0c14', 1.8)
    L.crack(F, .5, .0, 10, '5a1a3a', drift=(0, 1))
    L.drips(F, .75, '7a0f1a', 4, 3, 1)


# ---------------------------------------------------------------- Hrodulf, Alpha of Frostfang: three wars, each just
@mark('boss_hrodulf', 'chest', 0, ('front',))
def _(F, f):
    for k in range(3): L.scar(F, (.2 + .08 * k, .1 + .1 * k), (.45 + .08 * k, .55 + .1 * k), c='c8c0b8', edge='1a1a22', amp=.3, tag=k)   # one scar per war
    L.claws(F, .72, .15, 3, 6, '2a2a34', 1.1, .3, 5)
    L.spatter(F, 'e8f0ff', 14, (0, 0, 1, .5), 1, 4)


@mark('boss_hrodulf', 'chest', 0, ('back',))
def _(F, f):
    L.glyph(F, 'rune_b', .5, .35, lit('9ad8ff'), 1)
    L.spatter(F, 'e8f0ff', 12, (0, 0, 1, .6), 1, 6)


@mark('boss_hrodulf', 'head', 0, ('front',))
def _(F, f):
    L.scar(F, (.3, .0), (.4, .6), c='d0d0d8', edge='1a1a22', amp=.2)
    L.eyes(F, .28, .72, .42, lit('b8ecff'), None, w=1.6, h=1.0)


@mark('boss_hrodulf', 'chest', 18, ('front', 'right', 'left'))
def _(F, f):
    L.glyph(F, 'rune_a', .5, .5, 'c8d0d8', 1); L.rivets(F, .1, 2, 'e8f0f8', '1a1e24', 1)


# ---------------------------------------------------------------- Fenrath the Feral: lost to the moon
@mark('boss_fenrath', 'chest', 0, ('front',))
def _(F, f):
    for k in range(4): L.wobbly(F, (.18 + .2 * k, .12), (.22 + .2 * k, .8), '18100c', .35, 1, k)   # ribs: starved
    L.claws(F, .1, .1, 3, 7, '5a1010', 1.2, .35, 3)
    L.wound(F, .7, .62, 1.4, 'gash'); L.spatter(F, '5a1010', 8, (0, 0, 1, 1), 1, 9)


@mark('boss_fenrath', 'head', 0, ('front',))
def _(F, f):
    L.scar(F, (.2, .1), (.38, .8), c='9a8a7a', edge='18100c', amp=.2)
    L.eyes(F, .27, .73, .4, lit('9adfff'), None, w=1.4, h=1.0)
    L.bite(F, .72, .7, '4a0c14', 1.4)


@mark('boss_fenrath', 'chest', 6, ('front',))
def _(F, f):
    L.rivets(F, .5, 2, 'c8ccd4', '202228', 1, None)


# ---------------------------------------------------------------- Vharn, the Cinder Tyrant
@mark('boss_vharn', 'chest', 0, ('front',))
def _(F, f):
    L.crack(F, .5, .05, 14, '0a0808', glow=lit('ff6a1e'), drift=(0, 1))
    L.crack(F, .2, .3, 9, '0a0808', glow=lit('ff8a2e'), drift=(.3, 1)); L.crack(F, .8, .25, 10, '0a0808', glow=lit('ff6a1e'), drift=(-.3, 1))
    L.glyph(F, 'sun', .5, .22, lit('ffb44a'), 1)
    L.rivets(F, .88, 3, 'd6a43c', '1a1210', 1)


@mark('boss_vharn', 'chest', 0, ('back',))
def _(F, f):
    L.crack(F, .5, .0, 18, '0a0808', glow=lit('ff6a1e'), drift=(.05, 1))
    L.crack(F, .25, .1, 12, '0a0808', glow=lit('ff5a14'), drift=(.2, 1))
    L.spatter(F, '5a5048', 12, (0, 0, 1, 1), 1, 4)


@mark('boss_vharn', 'head', 0, ('front',))
def _(F, f):
    L.face(F, eye_v=.46, gap=.52, eye_w=2.0, white=lit('ffd070'), iris=None, pupil=None, glowing=True, brow='1a1210', brow_v=.32, lips='3a2a26', lips_v=.84, lip_w=.4, cheek=-.9, jaw=-.9)
    L.crack(F, .2, 0, 9, '1a1210', glow=lit('ff6a1e'), drift=(.1, 1)); L.crack(F, .85, .1, 8, '1a1210', glow=lit('ff6a1e'), drift=(-.2, 1))


@mark('boss_vharn', 'body', 0, ('front', 'back', 'left', 'right'))
def _(F, f):
    L.rivets(F, .5, 2, 'd6a43c', '1a1210', 1)
    L.crack(F, .4, 0, 5, '0a0808', glow=lit('ff6a1e'), drift=(0, 1))


# ---------------------------------------------------------------- Nyx, Shepherd of the Void
@mark('boss_nyx', 'head', 0, ('front',))
def _(F, f):
    L.spatter(F, lit('b898ff'), 16, (.1, .1, .9, .9), 1, 3)
    L.eyes(F, .3, .7, .44, lit('d8c8ff'), None, w=1.4, h=1.0)
    L.wobbly(F, (.3, .7), (.7, .7), lit('6a4ab8'), .3, 1, 2)


@mark('boss_nyx', 'chest', 0, ('front',))
def _(F, f):
    L.glyph(F, 'ring', .5, .35, lit('b898ff'), 1)
    L.glyph(F, 'star', .5, .35, lit('e8dcff'), 1)
    L.crack(F, .2, .0, 12, '2a2418', drift=(.1, 1)); L.crack(F, .8, .1, 10, '2a2418', drift=(-.1, 1))


@mark('boss_nyx', 'chest', 1, ('front', 'back', 'left', 'right'))
def _(F, f):
    L.spatter(F, lit('8a6af0'), 10, (0, 0, 1, 1), 1, 5)
    L.spatter(F, '0a0618', 10, (0, 0, 1, 1), 1, 6)


@mark('boss_nyx', 'shroudF', 0, ('front', 'back'))
def _(F, f):
    L.spatter(F, lit('8a6af0'), 14, (0, 0, 1, 1), 1, 7)
    L.hem(F, 1, '0a0618', '1e1630', 2, 'zig')


# ---------------------------------------------------------------- Jarl Bjarnulf of Bjornheim
@mark('boss_bjarnulf', 'chest', 0, ('front',))
def _(F, f):
    for k in range(3): L.wobbly(F, (.12, .22 + .13 * k), (.88, .22 + .13 * k - .05), '2f6bb8', .5, 2, k)       # woad bands across the chest
    L.scar(F, (.2, .05), (.42, .5), c='b09a80', edge='1a120c', amp=.3)
    L.claws(F, .72, .1, 3, 8, '2a1a10', 1.4, .25, 7)


@mark('boss_bjarnulf', 'chest', 0, ('back',))
def _(F, f):
    L.glyph(F, 'paw', .5, .4, '2f6bb8', 1)
    L.spatter(F, '7a5a3c', 18, (0, 0, 1, 1), 1, 3)


@mark('boss_bjarnulf', 'head', 0, ('front',))
def _(F, f):
    L.scar(F, (.22, .1), (.4, .75), c='b09a80', edge='1a120c', amp=.2)
    L.eyes(F, .28, .72, .42, lit('9ad0ff'), None, w=1.6, h=1.0)
    L.band(F, 'h', .58, .5, '2f6bb8')


@mark('boss_bjarnulf', 'body', 1, ('front',))
def _(F, f):
    L.rivets(F, .5, 3, 'd8b060', '2a1a10', 1)
    L.crease(F, .3)


@mark('boss_bjarnulf', 'tassetF', 0, ('front',))
def _(F, f):
    L.brocade(F, .1, .9, '9ad0ff', 3, 'diamond')
    L.hem(F, 1, '1a3a6a', '2f6bb8', 2, 'zig')
