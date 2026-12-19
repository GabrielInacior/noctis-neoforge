"""The bloodlines' own armour drawings (Epic 3, pass 2): every line draws its own helmet, chestplate, leggings and boots in all five
tiers, so no two pieces of a slot share a silhouette. tools/gear_tiers.py renders them.

Each map is the LEFT half, outer edge first (a row that is already twice as wide is used as it stands, for a diagonal strap). The
outline is added by the renderer. '_' keeps the shared map's cell, a row of '=' keeps the shared map's row.

Sizes (cells of the half map): helmet 4 x 9, chestplate 6 x 11, leggings 4 x 10, boots 4 x 8 (one boot, toe on the left).

  a b c d   body, dark to light (the tier's material: leather, steel, painted plate, blackened plate, ivory)
  t T u     trim, dark mid light        p P   cape, dark mid         X x   the pact gem, glow dark
  f g h i   fur                         m n o bone                   q r s v steel         y Y z   leather
  K k       the opening / dark inner cloth                           .     empty

The ladder every line follows (the owner asked that tiers differ in silhouette, not only in colour):
  0 Initiate  plain cloth or leather, little mass     1 Adept     straps and a small pauldron
  2 Ascendant plates, bigger pauldrons, a cape hint   3 Exalted   heavy plate, spikes or horns, a cape
  4 Eternal   the ornate gilded piece with the line's own crest (no two lines share a tier 4 helmet)
"""

SETS = {}

# ---------------------------------------------------------------------------------------------------- VESPER
# The vampire aristocrat: a frock coat. Bat ears and a bat-wing crown, a standing collar, a waist and split coat tails, a skirt
# over narrow trousers, riding boots with a folded cuff and a spur.
SETS['vesper'] = dict(
    helmet=[
        ['b...', 'bbcc', 'bccc', 'cbbb', 'bbbb', 'ccKK', 'bcKK', 'ab..', '....'],
        ['d...', 'dbcc', 'bddd', 'cddc', 'TTTT', 'ccKK', 'bcKK', 'bb..', '....'],
        ['u..T', 'ubcT', 'bddT', 'cddc', 'uuuu', 'ccKK', 'bcKK', 'bb..', '....'],
        ['d.d.', 'dbdc', 'bddd', 'cddc', 'TTXX', 'ccKK', 'bcKK', 'bb..', '....'],
        ['uu.X', 'uT.X', 'bddd', 'cddc', 'uXXu', 'ccKK', 'bcKK', 'bb..', '....'],
    ],
    chestplate=[
        ['...cc.', '.cbbbK', 'cbbbbk', 'bbbbbk', '.bbbbk', '..bbbk', '..bbbk', '...bbb', '..tttt', '.bbbbb', 'bbbb..'],
        ['...cc.', 'ddccbK', 'dccdbK', 'abcdTk', '.adcTk', '..dcTk', '..cdTk', '...ccc', '..tTTT', '.bcbbb', 'bbbb..'],
        ['u..cc.', 'dTccbK', 'dccdTK', 'abcdTk', '.adcTk', '..dcTk', '..cdTk', '...ccc', '..TTTT', '.bcbbb', 'bbbb..'],
        ['d..dc.', 'ddccbK', 'dTcdTK', 'dbcdTk', '.adcTk', '..dcXk', '..cdTk', '...ccc', '..TTTT', '.bcbbb', 'bab.b.'],
        ['T..cc.', 'uTTcbK', 'uTcdTK', 'PbcdTk', '.PdcTk', '..dcXk', '..cdTk', '...ccc', '..uTTT', 'PbcbbT', 'PPabbP'],
    ],
    leggings=[
        ['tttt', 'bbbb', 'bbbb', 'bbb.', 'bb..', 'bb..', 'tT..', 'bb..', 'bb..', 'tT..'],
        ['TTTT', 'ddcc', 'dcbb', 'dcb.', 'cc..', 'cb..', 'cb..', 'bb..', 'tt..', 'aa..'],
        ['TTTT', 'dTcc', 'dTbb', 'dcbb', 'cc.b', 'cb..', 'cb..', 'TT..', 'ba..', 'aa..'],
        ['TTTT', 'dccc', 'dcbb', 'TTbb', 'dX.b', 'cb..', 'cb..', 'TT..', 'db..', 'ba..'],
        ['uTTT', 'dccc', 'dcbb', 'dcbb', 'cXbb', 'cbbP', 'cbb.', 'uTb.', 'bab.', 'aa..'],
    ],
    boots=[
        ['....', '....', '..cc', '..cT', '..cb', '.ccb', 'cbba', 'tT..'],
        ['....', '..dd', '..dc', '..tT', '..cb', '.ccb', 'ccba', 'tta.'],
        ['.TTT', '.dcc', '..cc', '..TT', '..cb', '.ccb', 'ccba', 'bba.'],
        ['.ddd', '.dcX', '..cc', '..cb', '..cb', '.ccb', 'ccbT', 'bbaa'],
        ['.uTu', '.TXT', '..cc', '..TT', '..cb', '.ccb', 'ccbu', 'uTaa'],
    ],
)


# ---------------------------------------------------------------------------------------------------- STRIGOI
# The nosferatu: long ears, a single eye, hunched shoulders with spines, a narrow torso and ragged, torn hems.
SETS['strigoi'] = dict(
    helmet=[
        ['b...', 'bb..', 'b.cc', 'bccc', 'cbbb', 'ccKK', 'bcKK', 'ab..', '....'],
        ['d...', 'dd..', 'd.dd', 'bddd', 'TTTT', 'ccKK', 'bcKK', 'bb..', '....'],
        ['u...', 'Tu..', 'u.cc', 'bddd', 'uuuu', 'ccKK', 'bcKK', 'bb..', '....'],
        ['d...', 'dd.X', 'd.cX', 'bddX', 'TTTT', 'ccKK', 'bcKK', 'bb..', '....'],
        ['u...', 'uT.X', 'u.XX', 'TdXX', 'uuuu', 'ccKK', 'bcKK', 'bb..', '....'],
    ],
    chestplate=[
        ['b.b...', '.bbbb.', 'bbbbbK', 'bbbbbk', '..bbbk', '..bbbk', '..bbbk', '..bbbb', '..tttt', '..b.bb', '..b..b'],
        ['d.d...', 'dcccb.', 'dccdbK', 'abcddk', '..adcK', '..dcck', '..cdck', '..cccc', '..tTTT', '..b.bb', '..a..b'],
        ['u.u...', 'dTccb.', 'dccdbK', 'abcddk', '..adcK', '..dcTk', '..cdck', '..cccc', '..TTTT', '.bb.bb', '..a..b'],
        ['d.d.d.', 'dTcdb.', 'dccdbK', 'dbcddk', '..adcK', '..dcXk', '..cdck', '..cccc', '..TTTT', '..d.bb', '.ba..b'],
        ['u.u.u.', 'uTcdb.', 'TccdbK', 'PbcddK', 'P.adcK', 'P.dcXk', 'P.cdck', 'p.cccc', 'p.uTTT', 'p.d.bb', 'pPa..b'],
    ],
    leggings=[
        ['tttt', 'bbbb', 'bbbb', 'bb.b', 'bb..', 'b...', 'bb..', 'b...', 'bb..', 'b...'],
        ['TTTT', 'ddcc', 'dcbb', 'dc.b', 'cc..', 'cb..', 'c...', 'cb..', 'tt..', 'a...'],
        ['TTTT', 'dTcc', 'dTbb', 'dc.b', 'cc..', 'cb..', 'c...', 'TT..', 'ba..', 'a...'],
        ['TTTT', 'dccc', 'dcbb', 'TT.b', 'dX..', 'cb..', 'c...', 'TT..', 'db..', 'b...'],
        ['uTTT', 'dccc', 'dcbb', 'dc.b', 'cX..', 'cbP.', 'cb..', 'uT..', 'ba..', 'a...'],
    ],
    boots=[
        ['....', '....', '..cc', '..cb', '..cb', '.ccb', 'cbba', 'a.a.'],
        ['....', '..dd', '..dc', '..cc', '..cb', '.ccb', 'ccba', 't.a.'],
        ['...T', '..dd', '..cc', '..TT', '..cb', '.ccb', 'ccba', 'T.Ta'],
        ['..dd', '..dX', '..cc', '..cb', '..cb', '.ccb', 'ccba', 'd.dd'],
        ['..uT', '..dX', '..cc', '..TT', '..cb', '.ccb', 'ccba', 'u.Tu'],
    ],
)

# ---------------------------------------------------------------------------------------------------- LILIN
# The rune sorceress: a veiled hood, a rune halo, a sloping robe that widens to the hem, long sleeves, curled slippers.
SETS['lilin'] = dict(
    helmet=[
        ['....', 'bbcc', 'bccc', 'cbbb', 'bbbb', 'cckK', 'bbKK', 'bk..', '....'],
        ['....', 'bbcc', 'bddd', 'cddc', 'TTTT', 'cckK', 'bcKK', 'bk..', '....'],
        ['.TT.', 'Tbcc', 'bddd', 'cddc', 'uuuu', 'cckK', 'bcKK', 'bk..', '....'],
        ['.ddd', 'dbcc', 'bddd', 'cddc', 'TTXX', 'cckK', 'bcKK', 'bk..', '....'],
        ['.uuu', 'u...', 'u.cc', 'ubdd', 'uXXu', 'cckK', 'bcKK', 'bk..', '....'],
    ],
    chestplate=[
        ['....cc', '...ccb', '..cbbb', '.cbbbb', '..bbbb', '..bbbb', '...bbb', '...ttt', '..bbbb', '.bbbbb', 'bbbbbb'],
        ['....cc', '..dccb', '.dcddb', 'abcTdd', '..cdTc', '..ddcT', '...cdd', '...TTT', '..cbbb', '.cbbbb', 'bbbbbb'],
        ['..d.cc', '.dTccb', 'ddcddb', 'abcTdd', '..cdTc', '..ddcT', '...cdd', '...TTT', '..cbbb', '.cbbbb', 'TTTTTT'],
        ['d.d.cc', 'dTdTcb', 'ddcddb', 'abcTdd', '..cdTc', '..ddcT', '...cdX', '...TTT', '..cbbb', '.cbbbb', 'TdTdTd'],
        ['..uucc', '.uTTcb', '.dcddb', 'PbcTdd', 'P.cdTc', 'P.ddcT', '...cdX', '...uTT', '..cbbb', 'pcbbbb', 'pTuTuT'],
    ],
    leggings=[
        ['tttt', 'bbbb', 'bbbb', 'bbbb', 'bbb.', 'bbb.', 'bb..', 'bb..', 'bb..', 'tT..'],
        ['TTTT', 'ddcc', 'dcbb', 'dcbb', 'dcb.', 'cbb.', 'cb..', 'bb..', 'tt..', 'aa..'],
        ['TTTT', 'dTcc', 'dTbb', 'dcbb', 'dTb.', 'cbb.', 'cb..', 'TT..', 'ba..', 'aa..'],
        ['TTTT', 'dccc', 'dcbb', 'dXbb', 'dcb.', 'cbb.', 'cb..', 'TT..', 'db..', 'ba..'],
        ['uTTT', 'dccc', 'dcbb', 'dXbb', 'dcb.', 'cbbP', 'cbbP', 'uTbP', 'bab.', 'aa..'],
    ],
    boots=[
        ['....', '....', '..cc', '..cT', '..cb', '.ccb', 'cbba', 'tT..'],
        ['....', '..dd', '..dc', '..tT', '..cb', '.ccb', 'ccba', 'tta.'],
        ['....', '..TT', '..dc', '..cc', '..cb', '.ccb', 'cTba', 'Tba.'],
        ['..dd', '..dc', '..cX', '..cc', '..cb', '.ccb', 'cTba', 'Tbaa'],
        ['....', '..uT', '..dX', '..cc', '..TT', '.ccb', 'cuba', 'Tua.'],
    ],
)

# ---------------------------------------------------------------------------------------------------- DRAUGR
# The risen dead: a skull face, bone pauldrons, exposed ribs, tattered rags, bone sabatons with spiked toes.
SETS['draugr'] = dict(
    helmet=[
        ['....', '..cc', '.ccc', 'cbbb', 'nKKo', 'nnoK', 'mnoo', 'monm', '....'],
        ['....', '.bcc', 'bddd', 'cddc', 'nKKo', 'nnoK', 'mnoo', 'monm', '....'],
        ['....', 'bbcc', 'bddd', 'bddd', 'nKKo', 'nnoK', 'mnoo', 'monm', '....'],
        ['d..d', 'dbcd', 'bddd', 'bddd', 'nXXo', 'nnoK', 'mnoo', 'monm', '....'],
        ['T..T', 'TT.T', '.TTT', 'TTcT', 'nXXo', 'nnoK', 'mnoo', 'monm', '....'],
    ],
    chestplate=[
        ['..cb..', '.cbbbb', 'cbbbbb', 'bbmmmm', '.bbnmn', '..bmnm', '..bnmn', '..bmnm', '..tttt', '..bbbb', '..b.b.'],
        ['mmc...', 'mncb..', 'nnnbbb', 'bbmmmm', '.bbnmn', '..dmnm', '..cnmn', '..dmnm', '..tTTT', '..cbbb', '..b.b.'],
        ['moo...', 'onncb.', 'nooobb', 'Pbmmmm', 'pb.nmn', '..bmnm', '..dnmn', '..dmnm', '..TTTT', '..cbbb', '..b.b.'],
        ['mmoom.', 'onnnb.', 'nooobb', 'pbmmXm', '.b.nXn', '..bmnm', '..dnmn', '..dmnm', '..TTTT', '..cbbb', '.bb.b.'],
        ['uTmoom', 'TnnoTb', 'uooTob', 'PbmmXm', 'pb.nXn', '..bmnm', '..dnmn', '..dmnm', '..uTTT', '..cbbb', '.Pb.b.'],
    ],
    leggings=[
        ['tttt', 'bbbb', 'bbbb', 'bbb.', 'bb..', 'b...', 'bb..', 'b...', 'bb..', 'tT..'],
        ['TTTT', 'ddcc', 'dcbb', 'dcb.', 'mm..', 'nm..', 'cb..', 'cb..', 'tt..', 'aa..'],
        ['TTTT', 'dTcc', 'dTbb', 'dcb.', 'oo..', 'nm..', 'cb..', 'TT..', 'ba..', 'aa..'],
        ['TTTT', 'dccc', 'dcbb', 'TTb.', 'oX..', 'nm..', 'cb..', 'TT..', 'mm..', 'ba..'],
        ['uTTT', 'dccc', 'dcbb', 'dcbP', 'oXbP', 'nmbP', 'cbb.', 'uTb.', 'moo.', 'aa..'],
    ],
    boots=[
        ['....', '....', '..cc', '..cb', '..cb', '.ccb', 'cbba', 'tT..'],
        ['....', '..dd', '..dc', '..cc', '..cb', '.ccb', 'ccba', 'oa..'],
        ['...T', '..TT', '..dc', '..cc', '..cb', '.ocb', 'oocb', 'oba.'],
        ['..dd', '..dX', '..cc', '..cb', '..cb', '.ocb', 'oocb', 'obaa'],
        ['..uT', '..dX', '..cc', '..TT', '..cb', 'ocnb', 'oonb', 'oTaa'],
    ],
)

# ---------------------------------------------------------------------------------------------------- FROSTFANG
# The ice wolf: a pelt hood with a fur ruff, a fur mantle that wraps the neck and shoulders, fur chaps and fur-cuffed boots, and
# an ice crown of unequal icicles.
SETS['frost'] = dict(
    helmet=[
        ['.g..', '.ghi', 'ghii', 'fghh', 'ffgg', 'hhKK', 'gfKK', 'fg..', '....'],
        ['.g..', '.bcc', 'bddd', 'cddc', 'TTTT', 'hhKK', 'gfKK', 'fg..', '....'],
        ['.h..', '.bcc', 'bddd', 'cddc', 'uuuu', 'hhKK', 'ghKK', 'fg..', '....'],
        ['.dd.', 'dbcc', 'bddd', 'cddc', 'TXXT', 'hhKK', 'ghKK', 'fg..', '....'],
        ['d.u.', 'dudu', 'bddd', 'cddc', 'uXXu', 'hhKK', 'ghKK', 'fg..', '....'],
    ],
    chestplate=[
        ['..ghih', '.ghhbb', 'cbhgbb', 'bbbbbb', '.bbbbb', '..bbbb', '..bbbb', '..bbbb', '..tttt', '..bbbb', '..gfgf'],
        ['.ghihg', 'ghgihg', 'hgcddd', 'fgcddd', '.adddc', '..ddcc', '..cdcc', '..cccc', '..TTTT', '..hghg', '..fgfg'],
        ['hghihg', 'ghgihg', 'hgTddd', 'dgcddd', '.ddddc', '..ddcc', '..cdcc', '..cccc', '..TTTT', '..hghg', '..fgfg'],
        ['d.hihg', 'dghgig', 'hgTddd', 'ddcddd', '.ddddc', '..ddXc', '..cdcc', '..cccc', '..TTTT', '..hghg', '.dfgfg'],
        ['u.hihg', 'ughgih', 'hgTdTd', 'PdcddT', '.Pdddc', '..ddXc', '..cdXc', '..cccc', '..uTTT', '.hghgh', '.fgfgf'],
    ],
    leggings=[
        ['tttt', 'bbbb', 'bbbb', 'bbbb', 'bb..', 'bb..', 'bb..', 'bb..', 'hh..', 'gg..'],
        ['TTTT', 'ddcc', 'dcbb', 'dcbb', 'cc..', 'cb..', 'cb..', 'bb..', 'hh..', 'gg..'],
        ['TTTT', 'dTcc', 'dTbb', 'dcbb', 'cc..', 'cb..', 'cb..', 'bb..', 'hi..', 'gg..'],
        ['TTTT', 'dccc', 'dcbb', 'dTbb', 'dc..', 'cb..', 'cb..', 'dd..', 'hi..', 'gg..'],
        ['uTTT', 'dccc', 'dcbb', 'dTbb', 'dc..', 'cb..', 'cb..', 'uT..', 'hi..', 'gg..'],
    ],
    boots=[
        ['....', '....', '.ghh', '..hh', '..cb', '.ccb', 'cbba', 'tT..'],
        ['....', '.hhh', '.ghh', '..cc', '..cb', '.ccb', 'ccba', 'tta.'],
        ['.hhh', '.ghh', '..TT', '..cc', '..cb', '.ccb', 'ccba', 'bba.'],
        ['.hhh', '.ghX', '..dd', '..cc', '..cb', '.ccb', 'ccba', 'dbaa'],
        ['.hih', '.ghX', '..uT', '..cc', '..cb', '.ccb', 'cuba', 'uTaa'],
    ],
)

# ---------------------------------------------------------------------------------------------------- MOONHOWL
# The silver werewolf: a wolf hood with a moon pearl, a ruff at the neck and a long ragged cloak that hangs from the shoulders,
# loincloth strips between the legs, clawed boots.
SETS['moonhowl'] = dict(
    helmet=[
        ['..c.', '.bcc', 'bccc', 'cbbb', 'bbbb', 'ccKK', 'bcKK', 'bb..', '....'],
        ['..d.', '.bcc', 'bddd', 'cddc', 'TTTT', 'ccKK', 'bcKK', 'bb..', '....'],
        ['.dd.', '.bdc', 'bddd', 'cddc', 'uuuu', 'ccKK', 'bcKK', 'bb..', '....'],
        ['dd..', 'dbdc', 'bddd', 'cddc', 'TTXX', 'ccKK', 'bcKK', 'bb..', '....'],
        ['uu..', 'uTTu', 'TddT', 'cddc', 'uXXu', 'ccKK', 'bcKK', 'bb..', '....'],
    ],
    chestplate=[
        ['..cbbb', '.cbbbb', 'cbbbbb', 'bbbbbb', '.bbbbb', '..bbbb', '..bbbb', '..bbbb', '..tttt', '.bbbbb', '..bbbb'],
        ['..ihhh', '.dhhhh', 'cccdhh', 'abcddd', '.adddc', '..ddcc', '..cdcc', '..cccc', '..TTTT', '..abbb', '...abb'],
        ['..ihhh', 'dThhhh', 'ccchhh', 'Pbcddd', 'P.dddc', 'P..dcc', 'P..dcc', 'P..ccc', 'p..TTT', '.P.abb', '.p..ab'],
        ['d.ihhh', 'dThhhh', 'dcchhh', 'PbcddX', 'P.dddX', 'P..dcc', 'P..dcc', 'P..ccc', 'P..TTT', '.P.abb', 'p.P.ab'],
        ['u.ihhh', 'uThhhh', 'TccThh', 'PbcdTd', 'P.dddX', 'P..dXc', 'P..dXc', 'P..ccc', 'p..uTT', 'PP.abb', 'pPp.ab'],
    ],
    leggings=[
        ['tttt', 'bbbb', 'bbbb', 'bbbb', 'bb.P', 'bb.P', 'bb..', 'bb..', 'bb..', 'tT..'],
        ['TTTT', 'ddcc', 'dcbb', 'dcbP', 'cc.P', 'cb.P', 'cb..', 'bb..', 'tt..', 'aa..'],
        ['TTTT', 'dTcc', 'dTbb', 'dcbP', 'cc.P', 'cb.P', 'cb..', 'TT..', 'ba..', 'aa..'],
        ['TTTT', 'dccc', 'dcbb', 'TXbP', 'dc.P', 'cb.P', 'cb.p', 'TT..', 'db..', 'ba..'],
        ['uTTT', 'dccc', 'dcbb', 'dXbP', 'cc.P', 'cb.P', 'cb.P', 'uT.p', 'bab.', 'aa..'],
    ],
    boots=[
        ['....', '....', '..cc', '..cb', '..cb', '.ccb', 'cbba', 'a.a.'],
        ['....', '..dd', '..dc', '..cc', '..cb', '.ccb', 'ccba', 'a.aa'],
        ['.TTT', '.dcc', '..cc', '..TT', '..cb', '.ccb', 'ccba', 'T.aT'],
        ['.ddd', '.dcX', '..cc', '..cb', '..cb', '.ccb', 'ccba', 'd.ad'],
        ['.uTu', '.TXT', '..cc', '..TT', '..cb', '.ccb', 'ccba', 'u.Tu'],
    ],
)

# ---------------------------------------------------------------------------------------------------- BLOODMAW
# The blood wolf: curved horns, a bare hide with strap and claw scars, spiked pauldrons, a hem of hide strips, spiked boots.
SETS['bloodmaw'] = dict(
    helmet=[
        ['b...', '.bcc', 'bccc', 'cbbb', 'bbbb', 'ccKK', 'bcKK', 'ab..', '....'],
        ['d...', '.dcc', 'bddd', 'cddc', 'TTTT', 'ccKK', 'bcKK', 'bb..', '....'],
        ['dd..', 'dd..', 'bddd', 'cddc', 'uuuu', 'ccKK', 'bcKK', 'bb..', '....'],
        ['dd..', 'ddd.', 'bddd', 'cddc', 'TXXT', 'ccKK', 'bcKK', 'bb..', '....'],
        ['.uu.', 'uudT', 'uddd', 'cddc', 'XuuX', 'ccKK', 'bcKK', 'bb..', '....'],
    ],
    chestplate=[
        ['.b..bb', '.bbbbb', 'bbbbbb', 'bbabbb', '.bbabb', '..bbab', '..bbbb', '..bbbb', '..tttt', '..b.bb', '..b.b.'],
        ['d.d..c', 'dccbcc', 'cccdbc', 'abcdbd', '.adbdd', '..dcbc', '..cdcc', '..cccc', '..tTTT', '..b.bb', '..b.b.'],
        ['T.T.T.', 'dTccbc', 'cccdbc', 'abcdbd', '.adbdd', '..dcbc', '..cdcc', '..cccc', '..TTTT', '..b.bb', '..a.a.'],
        ['d.dd.c', 'dTdcbc', 'dccdbc', 'dbcdbd', '.adbXd', '..dcbc', '..cdcc', '..cccc', '..TTTT', '.bb.bb', '.ab.b.'],
        ['T.TTTc', 'uTdcbc', 'TccdbX', 'dbcdbd', '.adbXd', '..dcbc', '..cdcc', 'p.cccc', 'p.uTTT', 'pbb.bb', 'pab.bP'],
    ],
    leggings=[
        ['tttt', 'bbbb', 'bbbb', 'bb..', 'b.b.', 'bb..', 'bb..', 'bb..', 'bb..', 'tT..'],
        ['TTTT', 'ddcc', 'dcbb', 'dc..', 'c.b.', 'cb..', 'cb..', 'bb..', 'tt..', 'aa..'],
        ['TTTT', 'dTcc', 'dTbb', 'dT..', 'c.b.', 'cb..', 'cb..', 'TT..', 'ba..', 'aa..'],
        ['TTTT', 'dccc', 'dcbb', 'dX..', 'T.b.', 'cb..', 'cb..', 'TT..', 'db..', 'ba..'],
        ['uTTT', 'dccc', 'dcbb', 'dX..', 'u.b.', 'cb..', 'cb..', 'uT..', 'bab.', 'aa..'],
    ],
    boots=[
        ['....', '....', '..cc', '..cb', '..cb', '.ccb', 'cbba', 'tT..'],
        ['....', '..dd', '..dc', '..cc', '..cb', '.ccb', 'ccba', 'tta.'],
        ['...T', '..dd', '..dc', '..TT', '..cb', '.ccb', 'ccba', 'T.a.'],
        ['..dT', '..dX', '..cc', '..cb', '..cb', '.ccb', 'ccbT', 'Tbaa'],
        ['..uT', '..dX', '..cc', '..TT', '..cb', '.ccb', 'cTbT', 'T.aT'],
    ],
)

# ---------------------------------------------------------------------------------------------------- THORNHIDE
# The bark and thorn line: a branching antler rack over a bark mask, leaf and bark plates with a vine strap, a leafy fringe and
# leaf-cuffed root boots.
SETS['thornhide'] = dict(
    helmet=[
        ['....', '.bcc', 'bccc', 'cbbb', 'bbbb', 'ccKK', 'bcKK', 'bb..', '....'],
        ['....', '.d..', '.dcc', 'bddd', 'cddc', 'TTTT', 'ccKK', 'bb..', '....'],
        ['.u..', '.ud.', '.bcc', 'bddd', 'cddc', 'uuuu', 'ccKK', 'bb..', '....'],
        ['.d..', 'dd..', '.bcc', 'bddd', 'cddc', 'TXXT', 'ccKK', 'bb..', '....'],
        ['.u..', 'uu..', '.ucc', 'bddd', 'cddc', 'uXXu', 'ccKK', 'bb..', '....'],
    ],
    chestplate=[
        ['..cb..', '.cbbbb', 'cbbbbb', 'bbbbbb', '.bbbbb', '..bbbb', '..bbbb', '..bbbb', '..tttt', '..b.b.', '..bbb.'],
        ['ddc...', 'dccb..', 'cccdb.', 'abcgdd', '.adcgc', '..ddcg', '..cdcc', '..cccc', '..tTTT', '..b.b.', '..bbb.'],
        ['uTc.u.', 'dTcb..', 'cccdb.', 'abcgdd', '.adcgc', '..ddcg', '..cdcc', '..cccc', '..TTTT', '..b.b.', '..bbb.'],
        ['dc.d..', 'dTcdb.', 'dccdb.', 'dbcgdd', '.adcgc', '..ddcg', '..cdcX', '..cccc', '..TTTT', '.b.b.b', '..bbb.'],
        ['uTcu..', 'TTcdb.', 'uccdbT', 'PbcgdT', '.Pdcgc', '..ddcg', '..cdcX', '..cccc', '..uTTT', '.b.b.b', 'p.bbb.'],
    ],
    leggings=[
        ['tttt', 'bbbb', 'bbbb', 'bbb.', 'bb..', 'bb..', 'bb..', 'bb..', 'b.b.', 'tT..'],
        ['TTTT', 'ddcc', 'dcbb', 'dcb.', 'cc..', 'cb..', 'cb..', 'bb..', 'b.b.', 'a.a.'],
        ['TTTT', 'dTcc', 'dTbb', 'dcb.', 'cc..', 'cb..', 'cb..', 'TT..', 'b.b.', 'a.a.'],
        ['TTTT', 'dccc', 'dcbb', 'TXb.', 'dc..', 'cb..', 'cb..', 'TT..', 'd.b.', 'b.a.'],
        ['uTTT', 'dccc', 'dcbb', 'dXbP', 'cc.P', 'cb.p', 'cb..', 'uT..', 'b.b.', 'a.a.'],
    ],
    boots=[
        ['....', '....', '..cc', '..cb', '..cb', '.ccb', 'cbba', 'tT..'],
        ['....', '.g.g', '..dd', '..dc', '..cb', '.ccb', 'ccba', 'tta.'],
        ['.g.g', '.TTT', '..dc', '..cc', '..cb', '.ccb', 'ccba', 'bba.'],
        ['.g.g', '.dcX', '..cc', '..cb', '..cb', '.ccb', 'ccba', 'bbaa'],
        ['.u.u', '.TXT', '..cc', '..TT', '..cb', '.ccb', 'ccbu', 'uTaa'],
    ],
)


def full(half):
    """A half row mirrored, for the rows that need an asymmetric strap."""
    return half + half[::-1]


def strap(rows, x0, ch, width=2):
    """Lay a diagonal strap over rows that are already full (twice as wide): it starts at column x0 in the first row and moves one
    column to the right per row."""
    rows = list(rows)
    for i, r in enumerate(rows):
        r = list(r)
        for k in range(width):
            x = x0 + i + k
            if 0 <= x < len(r) and r[x] not in '.K':
                r[x] = ch
        rows[i] = ''.join(r)
    return rows


# ---------------------------------------------------------------------------------------------------- DAWN
# The sun paladin: a great helm with a cross-shaped visor and a ray crown, a tall gorget between round pauldrons, a tabard that
# hangs below the belt, tasset plates over a tabard skirt, sabatons.
SETS['dawn'] = dict(
    helmet=[
        ['...b', '.bcc', 'bccc', 'cbbb', 'bcbK', 'bKKK', 'bbbK', 'abb.', '....'],
        ['...b', '.bcc', 'bddd', 'cddc', 'cdcK', 'cKKK', 'cdcK', 'bbc.', '....'],
        ['..T.', '.bcc', 'bddd', 'cddc', 'cdcK', 'TKKK', 'cdcK', 'bbc.', '....'],
        ['u.u.', '.bdc', 'bddd', 'cddc', 'cXcK', 'dKKK', 'cdcK', 'bbc.', '....'],
        ['u.uu', 'uTTT', 'bddd', 'cddc', 'cXcK', 'TKKK', 'cdcK', 'bbc.', '....'],
    ],
    chestplate=[
        ['..cb.c', '.cbbbc', 'cbbbbb', 'bbbbbb', '.bbbbb', '..bbbb', '..bbbb', '..bbbb', '..tttt', '..bbbb', '...bbb'],
        ['.dd.cc', 'dccbcc', 'cccdbc', 'abcddd', '.adddc', '..ddcc', '..cdcc', '..cccc', '..TTTT', '..abbb', '...abb'],
        ['ddd.cc', 'dTcbcc', 'cccdbc', 'abcddd', '.adddc', '..ddcc', '..cdcc', '..cccc', '..TTTT', '..abPP', '..aaPP'],
        ['.dd.cc', 'dTcbcc', 'ccTdbc', 'dbcdPP', '.adPPP', '..dPXP', '..cPPP', '..cPPP', '..TPPP', '.cabPP', '..caPP'],
        ['.ud.uc', 'uTTbTc', 'TccdbT', 'dbcdPP', '.adPPP', '..dPXP', '..cPXP', '..cPPP', '..uPPP', '.cabPP', '.TuaPP'],
    ],
    leggings=[
        ['tttt', 'bbbb', 'bbbb', 'bbb.', 'bb..', 'bb..', 'bb..', 'bb..', 'bb..', 'tT..'],
        ['TTTT', 'ddcc', 'dcbb', 'dcb.', 'cc..', 'cb..', 'cb..', 'bb..', 'tt..', 'aa..'],
        ['TTTT', 'dTcc', 'dTbb', 'dcbb', 'ccPP', 'cbPP', 'cbPP', 'TTPP', 'ba..', 'aa..'],
        ['TTTT', 'dccc', 'dTbb', 'dcbb', 'dXPP', 'cbPP', 'cbPP', 'TTPP', 'db..', 'ba..'],
        ['uTTT', 'dccc', 'dTbb', 'dcbb', 'cXPP', 'cbPP', 'cbPP', 'uTPP', 'bapP', 'aa..'],
    ],
    boots=[
        ['....', '....', '..cc', '..cT', '..cb', '.ccb', 'cbba', 'tT..'],
        ['....', '..dd', '..dc', '..cc', '..cb', '.ccb', 'ccba', 'tta.'],
        ['..dd', '..dc', '..TT', '..cc', '..cb', '.ccb', 'dcba', 'tba.'],
        ['..dd', '..cX', '..TT', '..cc', '..cb', '.dcb', 'dcba', 'tbaa'],
        ['..uT', '..dX', '..TT', '..cc', '..cb', '.ucb', 'ducb', 'Tba.'],
    ],
)

# ---------------------------------------------------------------------------------------------------- GUNWARDEN
# The gunslinger: a tricorn, a long double-breasted coat with wide lapels, flat epaulettes, a diagonal bandolier of shells, coat
# tails, tall boots with a raised heel.
SETS['gunwarden'] = dict(
    helmet=[
        ['....', '.ccc', '.bcc', 'bbbb', 'cbbb', 'bbKK', 'bcKK', 'bb..', '....'],
        ['....', '..dd', '.bdd', 'cccc', 'TTTT', 'ccKK', 'bcKK', 'bb..', '....'],
        ['....', '.cdd', 'cbdd', 'ccuu', 'TTTT', 'ccKK', 'bcKK', 'bb..', '....'],
        ['d...', 'ddcc', 'cbdd', 'ddTT', 'TXXT', 'ccKK', 'bcKK', 'bb..', '....'],
        ['..uX', '.uuX', 'uTdd', 'TTuu', 'uXXu', 'ccKK', 'bcKK', 'bb..', '....'],
    ],
    chestplate=[
        ['..cbbb', '.cbbbb', 'cbbbbb', 'bbbbbb', '.bbbbb', '..bbbb', '..bbbb', '..bbbb', '..tttt', '.bbbbb', 'bbbbb.'],
        ['TT.cbb', 'dcccbb', 'cccdbb', 'abcddd', '.adddc', '..ddcc', '..cdcc', '..cccc', '..TTTT', '.bcbbb', 'bbbbb.'],
        ['TTT.bb', 'dcccbb', 'cccdbb', 'abcddd', '.adddc', '..ddcc', '..cdcc', '..cccc', '..TTTT', '.bcbbb', 'bbbbb.'],
        ['TTT.bb', 'dcccbb', 'cTcdbb', 'abcddd', '.adddc', '..ddcc', '..cdcc', '..cccc', '..TTTT', 'bbcbbb', 'bbbbb.'],
        ['TTTTbb', 'TTTcbb', 'cTcdbb', 'abcddd', '.adddc', '..ddcc', '..cdcc', '..cccc', '..TTTT', 'bbcbbb', 'bTbTbb'],
    ],
    leggings=[
        ['tttt', 'bbbb', 'bbbb', 'bbb.', 'bb..', 'bb..', 'bb..', 'bb..', 'bb..', 'tT..'],
        ['TTTT', 'ddcc', 'dcbb', 'dcbb', 'cc..', 'cb..', 'cb..', 'bb..', 'tt..', 'aa..'],
        ['TTTT', 'dTcc', 'dTbb', 'dcbb', 'cb.b', 'cb..', 'cb..', 'TT..', 'ba..', 'aa..'],
        ['TTTT', 'dccc', 'dcbb', 'TXbb', 'db.b', 'cb..', 'cb..', 'TT..', 'db..', 'ba..'],
        ['uTTT', 'dccc', 'dcbb', 'dXbb', 'cb.P', 'cb.P', 'cb..', 'uT..', 'bab.', 'aa..'],
    ],
    boots=[
        ['....', '....', '..cc', '..cb', '..cb', '.ccb', 'cbba', 'tT.a'],
        ['....', '..dd', '..dc', '..cc', '..cb', '.ccb', 'ccba', 'tt.a'],
        ['.TTT', '.dcc', '..cc', '..TT', '..cb', '.ccb', 'ccba', 'bb.a'],
        ['.ddd', '.dcX', '..cc', '..cb', '..cb', '.ccb', 'ccba', 'bb.a'],
        ['.uTu', '.TXT', '..cc', '..TT', '..cb', '.ccb', 'ccbT', 'uT.T'],
    ],
)
# the diagonal bandolier of the long coat (tier 1 to 4): a strap of leather with brass shells, from the left shoulder to the right hip
_t = SETS['gunwarden']['chestplate']
for _tier in range(1, 5):
    _rows = [full(r) for r in _t[_tier]]
    _rows[3:9] = strap(_rows[3:9], 2, 'Y' if _tier < 4 else 'T')
    _t[_tier] = _rows

# ---------------------------------------------------------------------------------------------------- ARCANUM
# The scholar mage: a tall pointed hood, a high rounded rune collar over a robe with wide sleeves and a sash, a layered tabard
# robe, wrapped slippers.
SETS['arcanum'] = dict(
    helmet=[
        ['....', '..cc', '.bcc', 'bccc', 'cbbb', 'ccKK', 'bcKK', 'bb..', '....'],
        ['...d', '..dd', '.bdd', 'bddd', 'cddc', 'ccKK', 'bcKK', 'bb..', '....'],
        ['...T', '..Td', '.bTd', 'bddd', 'cddc', 'uuKK', 'bcKK', 'bb..', '....'],
        ['..dd', '.dcc', '.bdd', 'bddd', 'cXXc', 'ccKK', 'bcKK', 'bb..', '....'],
        ['..uX', '.uXX', '.Tuu', 'bddd', 'cuuc', 'ccKK', 'bcKK', 'bb..', '....'],
    ],
    chestplate=[
        ['...ccc', '.cbbbb', 'cbbbbb', 'bbbbbb', 'bbbbbb', 'bb.bbb', '.b.bbb', '...bbb', '...ttt', '..bbbb', '.ctTtT'],
        ['..cccc', '.dcccX', 'dcddTk', 'abcdTk', 'cdddTk', 'cd.dTk', '.d.dTk', '...cTk', '...TTk', '..cbTk', '.cTtTk'],
        ['.ucccc', 'udcccX', 'dcddTk', 'abcdTk', 'cdddTk', 'cd.dTk', '.d.dTk', '...cTk', '...TTk', '..cbTk', '.cTtTk'],
        ['.uccdd', 'uTcccX', 'dcTdTk', 'abcdTk', 'cdddTk', 'cd.dTk', '.d.dTk', '...cTk', '...TTk', '..cbTk', 'TcTtTk'],
        ['uuuuuu', 'uTTccX', 'dcTdTk', 'PbcdTk', 'PdddTk', 'Pd.dTk', '.d.dTk', '...cTk', '...uTk', '..cbTk', 'TcTuTk'],
    ],
    leggings=[
        ['tttt', 'bbbb', 'bbbb', 'bbbb', 'bbbb', 'bbb.', 'bb..', 'bb..', 'bb..', 'tT..'],
        ['TTTT', 'ddcc', 'dcbb', 'dcbb', 'dcbb', 'cbb.', 'cb..', 'bb..', 'tt..', 'aa..'],
        ['TTTT', 'dTcc', 'dTbb', 'dTbb', 'dcbb', 'cbb.', 'cb..', 'TT..', 'ba..', 'aa..'],
        ['TTTT', 'dccc', 'dcbb', 'dXbb', 'dcbb', 'cbb.', 'cb..', 'TT..', 'db..', 'ba..'],
        ['uTTT', 'dccc', 'dcbb', 'dXbb', 'dTbb', 'cbbP', 'cbb.', 'uT..', 'bab.', 'aa..'],
    ],
    boots=[
        ['....', '....', '....', '..cc', '..cb', '.ccb', 'cbba', 'tT..'],
        ['....', '....', '..dd', '..dc', '..cb', '.ccb', 'ccba', 'tta.'],
        ['....', '..TT', '..dc', '..cc', '..cb', '.ccb', 'ccba', 'bba.'],
        ['..dd', '..dd', '..dX', '..cc', '..cb', '.ccb', 'ccba', 'bbaa'],
        ['....', '..uu', '..TX', '..cc', '..TT', '.ccb', 'cuba', 'uTaa'],
    ],
)

# ---------------------------------------------------------------------------------------------------- NIGHTBLADE
# The assassin: a hood over a masked face with glowing eyes, a high-hooded cloak that drops from sloping shoulders to a ragged
# hem, crossed dagger hilts at the belt, slim wrapped legs with a trailing sash, soft wrapped boots.
SETS['nightblade'] = dict(
    helmet=[
        ['....', '....', '.bcc', 'bccc', 'cXkk', 'bkkk', 'bkkk', 'bbk.', '....'],
        ['....', '.bcc', 'bddd', 'cddc', 'cXkk', 'bkkk', 'bkkk', 'bbk.', '....'],
        ['...c', '.bdc', 'bddd', 'cddc', 'uXkk', 'bkkk', 'bkkk', 'bbk.', '....'],
        ['.d.d', 'dbdc', 'bddd', 'cddc', 'dXkk', 'dkkk', 'bkkk', 'bbk.', '....'],
        ['u.uu', 'uTTT', 'bddd', 'cddc', 'uXkk', 'Tkkk', 'bkkk', 'bbk.', '....'],
    ],
    chestplate=[
        ['.....c', '....cc', '.cbbbb', 'bbbbbb', '.bbbbb', '..bbbb', '..bbbb', '..bbbb', '..tttt', '..bbbb', '..b.b.'],
        ['.....c', '....cc', 'dcccbk', 'dbcddd', '.adddc', '..ddcc', '..cdcc', '..cccc', '..TTTT', '.pbbbb', '.p.b.b'],
        ['.....c', '...ccc', 'dccdbk', 'PbcdTd', 'PadddT', 'P.ddcc', 'P.cdcc', 'p.cccc', 'p.TTTT', 'pPbbbb', 'p.p.p.'],
        ['....cc', '...ccc', 'dTcdbk', 'PbcddX', 'PPdddX', 'PP.dcc', 'PP.dcc', 'Pp.ccc', 'Pp.TTT', 'pPbbbb', 'P.p.p.'],
        ['...ucc', '..uccc', 'TTcdTk', 'PbcdTX', 'PPdddT', 'PP.dXc', 'PP.dcc', 'PP.ccc', 'Pp.uTT', 'pPPbbb', 'P.PpP.'],
    ],
    leggings=[
        ['tttt', 'bbbb', 'bbbb', 'bbb.', 'bb..', 'bb..', 'bb..', 'bb..', 'bb..', 'tT..'],
        ['TTTT', 'dcbb', 'dcb.', 'dcb.', '.cb.', '.cb.', '.cb.', '.bb.', '.tt.', '.aa.'],
        ['TTTT', 'dTbb', 'dcb.', 'dcb.', '.cb.', '.cb.', '.cb.', '.TT.', '.ba.', '.aa.'],
        ['TTTT', 'dccc', 'dcb.', 'dXb.', '.cb.', '.cb.', '.cb.', '.TT.', '.db.', '.ba.'],
        ['uTTT', 'dccc', 'dcbP', 'dXbP', '.cbP', '.cbp', '.cb.', '.uT.', '.ba.', '.aa.'],
    ],
    boots=[
        ['....', '....', '....', '..cc', '..cb', '..cb', 'ccba', 'tT..'],
        ['....', '....', '..dd', '..dc', '..ab', '..cb', 'cdba', 'tta.'],
        ['....', '..dd', '..dc', '..ab', '..cb', '..ab', 'cdba', 'bba.'],
        ['..dd', '..dd', '..dX', '..ab', '..cb', '..ab', 'cdba', 'bbaa'],
        ['....', '..uu', '..dX', '..ab', '..uT', '..ab', 'cuba', 'uTaa'],
    ],
)


# ---------------------------------------------------------------------------------------------------- silhouette profiles
# Two pieces are small and alike in vanilla, so their silhouette comes from a profile per line and a ladder per tier (code in
# tools/gear_tiers.py, shape_legs and shape_boots), and the hand maps above only carry the letters.
# Leggings, one token per row (rows 0 to 9): F both columns of the leg, L inner column only, R outer column only (W and S exist in
# gear_tiers.LEG_TOKEN but a third column would close the gap). The waistband (FAULD) and the tabard strip (TAB) grow with the tier.
LEG_PROFILE = {   # round ten: ten rows, each one of F (two cells), W (three), S (inner two), L (one), R (outer one): the silhouette of the legs from belt to cuff
    'vesper':     'WWFFFFFFLL',    # tailcoat trousers tapering to narrow cuffs
    'strigoi':    'WFFRRFFSSR',    # ragged and gaunt, the hems torn
    'lilin':      'WWWWWWWWFF',    # a gown: a wide skirt narrowing to the slippers
    'draugr':     'WWWFWWFFWW',    # plate: knee couters and heavy greaves
    'frost':      'WWFFFFRFRL',    # straight tassets, icicle hems
    'moonhowl':   'WWFFFWWWFF',    # fur thigh wraps, fur cuffs
    'bloodmaw':   'WFFFFSSSSS',    # bare thick legs under a loincloth
    'thornhide':  'WFFSSFFSSF',    # bark bands, a zigzag
    'dawn':       'WWWWFFFWWF',    # flared tassets, straight greaves
    'gunwarden':  'WFFFFFFFFF',    # plain straight trousers, a holster belt
    'arcanum':    'WWSSSSSSLL',    # a slit robe narrowing to the ankle
    'nightblade': 'WFLLLLLLFF',    # wrapped bindings, thin where they cross
    'bjorn':      'WWWWWFFFFF',    # a fur kilt, heavy boots
}
# a tabard or kilt hangs between the legs down to this row at tiers 2, 3 and 4 (None: the legs stay open)
TAB_LINE = {
    'vesper': [None, None, None, 6, 8], 'strigoi': [None] * 5, 'lilin': [None, None, 6, 7, 8], 'draugr': [None] * 5,
    'frost': [None, None, 4, 5, 5], 'moonhowl': [None, None, 5, 6, 6], 'bloodmaw': [None] * 5, 'thornhide': [None, None, 3, 4, 6],
    'dawn': [None, None, 4, 5, 7], 'gunwarden': [None] * 5, 'arcanum': [None, None, 5, 7, 8], 'nightblade': [None, None, None, None, 5],
    'bjorn': [None, None, 3, 3, 3],
}
# the shaft of the boots, rows 0 to 4 of the half map, x is filled (outer cell first)
BOOT_SHAFT = {
    'vesper': ['.xxx', '..xx', '..xx', '..xx', '..xx'], 'strigoi': ['..x.', '..xx', '..x.', '..xx', '..xx'],
    'lilin': ['..xx', '..xx', '..xx', '..xx', '..xx'], 'draugr': ['xxxx', '.xxx', '.xxx', '..xx', '.xxx'],
    'frost': ['.xxx', '..xx', '.xxx', '..xx', '.xxx'], 'moonhowl': ['xxxx', '.xxx', '..xx', '..xx', '.xxx'],
    'bloodmaw': ['.xxx', '.xxx', '.xxx', '.xxx', '.xxx'], 'thornhide': ['..xx', '.xxx', '..xx', '.xxx', '..xx'],
    'dawn': ['.xxx', '.xxx', '..xx', '..xx', '..xx'], 'gunwarden': ['xxxx', '..xx', '..xx', '..xx', '..xx'],
    'arcanum': ['..x.', '..xx', '..xx', '.xxx', '..xx'], 'nightblade': ['...x', '..xx', '..xx', '..xx', '..xx'],
}
# the cheek guards and chin of the helmet, one row per tier (row 7 of the half map)
CHIN_STYLE = {
    'vesper': ['....', '.b..', '.bb.', '.bbb', '.bbb'], 'strigoi': ['a...', 'ab..', 'abb.', 'abbb', 'abbb'],
    'lilin': ['....', '....', 'a...', 'ab..', 'abb.'], 'frost': ['ab..', 'abb.', 'abbb', 'abbb', 'abbb'],
    'moonhowl': ['a...', 'ab..', 'abb.', '.bbb', 'abbb'], 'bloodmaw': ['ab..', 'abb.', 'abbb', 'abbb', 'abbb'],
    'thornhide': ['....', 'a...', '.b..', '.bb.', 'abb.'], 'dawn': ['....', '.b..', 'ab..', 'abb.', 'abbb'],
    'gunwarden': ['a...', 'ab..', 'abb.', 'abb.', 'abbb'], 'arcanum': ['....', '....', '.b..', '.bb.', '.bbb'],
}
# Boots, the foot of the half map (rows 5, 6 and 7 of the 8): A '.xxx', B 'xxxx', C '..xx' / A 'xxxx', B '.xxx' /
# A 'xxx.', B 'xx..', C 'xxxx', D '.xx.'
BOOT_FOOT = {
    'vesper': 'AAA', 'strigoi': 'AAB', 'lilin': 'CAD', 'draugr': 'BAC', 'frost': 'ABA', 'moonhowl': 'ABB', 'bloodmaw': 'BAA',
    'thornhide': 'ABD', 'dawn': 'BBA', 'gunwarden': 'ABC', 'arcanum': 'CBA', 'nightblade': 'CBB', 'bjorn': 'BAD',
}


# No face on the legs: two gem cells above an opening read as eyes, so the leggings carry no gem. The Exalted and the Eternal get a
# gilded knee plate on each leg (row 5) instead.
for _d in SETS.values():
    for _t, _m in enumerate(_d['leggings']):
        _m = [r.replace('X', 'T') for r in _m]
        if _t >= 3:
            _m[5] = 'uT' + _m[5][2:]
        _d['leggings'][_t] = _m
