"""The great mead hall of the Bjornheim Hold: tools/dungeons.py registers `bjornheim_mead_hall` and calls build() here.

A palisaded steading (gatehouse, four watch towers, runestones, firepits) round a dragon-prow longhall:
carved pillar rows, long feasting tables, a hearth trench, the Jarl's throne under a bear skull, and side halls
(barracks, armoury, brewhouse, smithy). Under the east end lies the Bear Pit, a sunken arena of runestones and
shield-wall pillars round a firepit, where Jarl Bjarnulf (Dread kind 9, lair marker noctis_lair_9) wakes. The
mead cellar and the rune vault with the hoard hang off it. Blocks of the clan (bjorn_*) are used when their
blockstate exists in the resources; vanilla stand-ins keep the preview and the data valid until the decor kit lands.

Coordinates: +x east (the throne end), +z south, the hall axis runs along x at z = CZ, ground layer at y = G.
"""
import math

SX, SZ, G = 124, 92, 22
CZ = 46
HX1, HX2, HZ1, HZ2 = 20, 104, 32, 60        # outer faces of the longhall walls
WH = 9                                      # wall height above the floor layer
Y0 = G - 17                                 # floor of the Bear Pit
AX, AZ, AR = 82, 46, 15                     # Bear Pit centre and radius
YC = G - 7                                  # floor of the mead cellar


def build(D):
    DT, st, stairs, slab, C, mix, pick, S = D.DT, D.st, D.stairs, D.slab, D.C, D.mix, D.pick, D.S
    DIRS, OPP = D.DIRS, D.OPP
    have = lambda k: (D.RES / 'assets/noctis/blockstates' / (k + '.json')).is_file()

    def bj(k, fb, **props):
        """The clan block bjorn_<k> when it exists, otherwise the stand-in fb (a complete state string)."""
        if have('bjorn_' + k):
            return st(C('bjorn_' + k), **props) if props else C('bjorn_' + k)
        return fb

    ROOF = all(have('bjorn_' + k) for k in ('shingle', 'shingle_stairs', 'eave_stairs', 'eave_bracket', 'ridge_cap', 'ridge_half', 'ridge_end', 'weathervane'))
    BRICK = bj('bricks', 'stone_bricks')
    BSTAIR = 'noctis:bjorn_brick' if have('bjorn_brick_stairs') else 'stone_brick'
    BSLAB = 'noctis:bjorn_brick' if have('bjorn_brick_slab') else 'stone_brick'
    STONE = [BRICK] * 5 + ['stone_bricks'] * 2 + ['mossy_stone_bricks'] * 2 + ['cobblestone']
    FLOOR = ['spruce_planks'] * 3 + ['dark_oak_planks'] * 2 + ['stripped_spruce_log|axis=x']
    WALL = ['dark_oak_planks'] * 5 + ['spruce_planks'] * 2
    GROUND = mix(('grass_block', 5), ('podzol', 2), ('coarse_dirt', 2), ('gravel', 1))
    th = dict(wall=mix((BRICK, 4), ('stone_bricks', 3), ('mossy_stone_bricks', 2), ('cobblestone', 1), ('andesite', 1)), trim='dark_oak_planks',
              floor=mix(('spruce_planks', 3), ('stone_bricks', 3), ('polished_andesite', 2), ('mossy_stone_bricks', 1)), pillar='stripped_dark_oak_log|axis=y',
              accent=C('fur_block'), light=D.lantern(True), lamp=D.lantern(False), fire='campfire|lit=true', glass='glass_pane', runner='blue_carpet',
              runner_edge='dark_oak_planks', key='den', roof='spruce', roof_core='spruce_planks',
              mobs=['young_werewolf', 'scarred_werewolf', 'feral_brute', 'young_werewolf'])
    S._R.seed(94010)   # the ground jag is the same in every piece variant, so the seams of the jigsaw pieces match
    t = DT('bjornheim_mead_hall', SX, G + 44, SZ, G, 9401, th)
    ctx = dict(t=t, th=th, have=have, bj=bj, ROOF=ROOF, BRICK=BRICK, BSTAIR=BSTAIR, BSLAB=BSLAB, STONE=STONE, FLOOR=FLOOR, WALL=WALL, D=D)

    def gable(x1, z1, x2, z2, y0, axis, **kw):
        """Roof of the clan's shingle family, or the spruce and dark-oak stand-in."""
        if ROOF:
            return t.gable(x1, z1, x2, z2, y0, axis, 'dark_oak', 'dark_oak_planks', line='bjorn', **kw)
        kw.pop('vane', None)
        return t.gable(x1, z1, x2, z2, y0, axis, 'dark_oak', 'dark_oak_planks', mix=[('dark_oak', 6), ('spruce', 1)], ridge=slab('dark_oak'), **kw)

    def hip(x1, z1, x2, z2, y0, **kw):
        if ROOF:
            return t.hip(x1, z1, x2, z2, y0, 'dark_oak', 'dark_oak_planks', line='bjorn', **kw)
        return t.hip(x1, z1, x2, z2, y0, 'dark_oak', 'dark_oak_planks', **kw)

    ctx.update(gable=gable, hip=hip)
    ground(ctx)
    bear_pit(ctx)
    stair_wells(ctx)
    vault(ctx)
    cellar(ctx)
    cxs = []
    for side, x1, x2, zout, kind in WINGS:
        cxs.append(wing_shell(ctx, side, x1, x2, zout))
    shaft_tops(ctx)
    for side, x1, x2, zout, kind in WINGS:
        wing_roof(ctx, side, x1, x2, zout)
    hall_shell(ctx)
    roof_and_prow(ctx)
    for (side, x1, x2, zout, kind), cx in zip(WINGS, cxs):
        wing_arch(ctx, side, cx)
    interior(ctx)
    for side, x1, x2, zout, kind in WINGS:
        wing_furnish(ctx, side, x1, x2, zout, kind)
    steading(ctx)
    yard(ctx)
    population(ctx)
    D.shell(t, rock_for(t, D), G - 3, 2)
    t.views = [('hall', (14, 28, 100, 64), G + 10, 0), ('gate', (0, 24, 40, 68), G + 14, 0), ('pit', (62, 26, 124, 66), Y0 + 12, 0),
               ('throne', (70, 28, 108, 64), G + 11, 2), ('cellar', (40, 56, 100, 90), Y0 + 8, 0)]
    return t


# ---------------------------------------------------------------- ground and steading
def ground(c):
    t, D = c['t'], c['D']
    pick = D.pick
    D.ground(t, 62, 46, 59, 44, G, mix=D.mix(('grass_block', 12), ('podzol', 3), ('coarse_dirt', 2), ('gravel', 1)), depth=10, round_=False, jag=7)
    # the terrace under the hall: a dressed stone footing that carries the walls over a slope
    for x in range(HX1 - 3, HX2 + 4):
        for z in range(HZ1 - 3, HZ2 + 4):
            edge = x < HX1 - 1 or x > HX2 + 1 or z < HZ1 - 1 or z > HZ2 + 1
            for y in range(G - 5, G):
                t.put(x, y, z, pick(t, c['STONE']))
            t.put(x, G, z, pick(t, c['STONE']) if edge else 'air')
    for x in range(HX1 - 3, HX2 + 4):
        for z in range(HZ1 - 3, HZ2 + 4):
            if x in (HX1 - 3, HX2 + 3) or z in (HZ1 - 3, HZ2 + 3):
                t.put(x, G, z, pick(t, c['STONE']))




# ---------------------------------------------------------------- the longhall
BRONZE = 'cut_copper'
FIELDS = ['blue_wool', 'white_wool', 'blue_wool', 'light_gray_wool']
LOG_Y = 'stripped_dark_oak_log|axis=y'


def round_shield(t, x, y, z, axis, field):
    """A 3x3 round shield flush in a wall (axis: the wall's normal): bronze rim, gold boss, the field in a clan colour."""
    for dy in (-1, 0, 1):
        for d in (-1, 0, 1):
            k = BRONZE if abs(d) + abs(dy) == 2 else 'gold_block' if d == dy == 0 else field
            t.put(*((x, y + dy, z + d) if axis == 'x' else (x + d, y + dy, z)), k)


def hall_shell(c):
    t, D, bj = c['t'], c['D'], c['bj']
    st, stairs, pick = D.st, D.stairs, D.pick
    STONE = c['STONE']
    pane = bj('stained_glass_pane', 'blue_stained_glass_pane')
    # the interior volume first: air up to the underside of the roof (the gable puts its stairs one layer above), floor and walls go over it
    for x in range(HX1 + 1, HX2):
        for z in range(HZ1 + 1, HZ2):
            for y in range(G + 1, G + WH + min(z - (HZ1 - 1), HZ2 + 1 - z)):
                t.put(x, y, z, 'air')
    for x in range(HX1, HX2 + 1):
        for z in range(HZ1, HZ2 + 1):
            t.put(x, G, z, 'dark_oak_planks' if (z // 2) % 2 else 'spruce_planks')
            if (x * 7 + z * 3) % 11 == 0:
                t.put(x, G, z, 'stripped_spruce_log|axis=x')
    # long walls: stone footing 3 high, a sill beam, planks, a wall plate; posts every 6; shields in the even bays, glass in the odd
    for x in range(HX1, HX2 + 1):
        u, bay = (x - HX1) % 6, (x - HX1) // 6
        for z in (HZ1, HZ2):
            for y in range(G + 1, G + WH + 1):
                h = y - G
                if h <= 3:
                    k = pick(t, STONE)
                elif u == 0:
                    k = LOG_Y
                elif h in (4, WH):
                    k = 'dark_oak_log|axis=x'
                else:
                    k = 'dark_oak_planks' if (x + h) % 3 else 'spruce_planks'
                    if bay % 2 == 1 and 2 <= u <= 4 and h in (5, 6):
                        k = pane
                t.put(x, y, z, k)
            if bay % 2 == 1 and 2 <= u <= 4:
                t.put(x, G + 7, z, stairs('dark_oak', 'south' if z == HZ1 else 'north', 'top'))
    for bay in range(0, 14, 2):
        for z in (HZ1, HZ2):
            round_shield(t, HX1 + bay * 6 + 3, G + 6, z, 'z', FIELDS[(bay // 2) % len(FIELDS)])
    # gable walls: stone footing, timber above, posts every 8
    for x in (HX1, HX2):
        for z in range(HZ1, HZ2 + 1):
            u = (z - HZ1) % 8
            for y in range(G + 1, G + WH + 1):
                h = y - G
                k = pick(t, STONE) if h <= 3 else LOG_Y if u == 0 else 'dark_oak_log|axis=z' if h in (4, WH) else \
                    'dark_oak_planks' if (z + h) % 3 else 'spruce_planks'
                t.put(x, y, z, k)
    # the great doors of the west gable: 7 wide, 6 high, under a carved lintel
    for z in range(CZ - 3, CZ + 4):
        for y in range(G + 1, G + 7):
            t.put(HX1, y, z, 'air')
        t.put(HX1, G + 7, z, 'dark_oak_log|axis=z')
    for z in (CZ - 3, CZ + 3):
        t.put(HX1, G + 6, z, stairs('dark_oak', 'east', 'top'))
    # pillar rows: carved posts with a bronze ring, flared heads and a tie beam over the nave
    for x in range(HX1 + 6, HX2 - 4, 6):
        for z in (CZ - 7, CZ + 7):
            for y in range(G + 1, G + WH + 1):
                t.put(x, y, z, LOG_Y)
            t.put(x, G + 1, z, 'stone_bricks' if not c['have']('bjorn_plinth') else st(D.C('bjorn_plinth'), facing='north'))
            t.put(x, G + 2, z, 'dark_oak_log|axis=y')
            t.put(x, G + 5, z, BRONZE)
            for f, (dx, dz) in D.DIRS.items():
                t.put(x + dx, G + WH, z + dz, stairs('dark_oak', D.OPP[f], 'top'))
            t.put(x, G + WH, z, 'dark_oak_planks')
        for z in range(HZ1 + 1, HZ2):
            t.put(x, G + WH + 1, z, 'dark_oak_log|axis=z')


def roof_and_prow(c):
    t, D = c['t'], c['D']
    st, stairs, slab = D.st, D.stairs, D.slab
    top = c['gable'](HX1, HZ1, HX2, HZ2, G + WH + 1, 'x', oh=1, end='dark_oak_planks', vane=True)
    c['ridge'] = top + 1
    for xe, out in ((HX1 - 1, -1), (HX2 + 1, 1)):
        prow(c, xe, top + 1, out)
        # the great round shield on each gable, over the doors and over the skull
        round_disc(t, xe - out, G + 17, CZ, 'x', 4, 'blue_wool')


DISC = (BRONZE, 'gold_block')


def round_disc(t, x, y, z, axis, r, field):
    """A big round shield flush in a wall: bronze rim, a field cut into eight by bronze spokes, a gold boss with a ring."""
    for dy in range(-r, r + 1):
        for d in range(-r, r + 1):
            dd = math.hypot(d, dy)
            if dd > r + .35:
                continue
            ang = math.atan2(dy, d)
            k = field
            if dd > r - .8:
                k = DISC[0]
            elif dd < 1.1:
                k = DISC[1]
            elif dd < 2.1:
                k = 'white_wool' if field == 'blue_wool' else 'blue_wool'
            elif abs(((ang * 4 / math.pi) + .5) % 1 - .5) < .17 and dd < r - .8:
                k = DISC[0]
            t.put(*((x, y + dy, z + d) if axis == 'x' else (x + d, y + dy, z)), k)


PROW = [   # side view, outward to the right: N neck, H head, E eye, T fang, J jaw, h horn, R ring
    "..........hh.",
    ".........hHH.",
    "........NHHEH",
    ".......NNHHHH",
    "......NNN.TTT",
    ".....NNN..J.J",
    "....NNN......",
    "...NNN.......",
    "..NNN........",
    ".NNN.........",
]


def prow(c, xe, y_ridge, out):
    """The dragon head on a ridge end: a neck of carved logs that sweeps out and up, a head with horns, an amber eye and fangs."""
    t, D = c['t'], c['D']
    stairs = D.stairs
    rows = len(PROW)
    for r, line in enumerate(PROW):
        y = y_ridge + rows - 1 - r - 1
        for u, ch in enumerate(line):
            if ch == '.':
                continue
            x = xe + out * u
            for dz in (-1, 0, 1):
                z = CZ + dz
                k = None
                if ch == 'N':
                    k = 'dark_oak_log|axis=x' if dz == 0 or r % 3 else 'stripped_dark_oak_log|axis=x'
                    if abs(dz) == 1 and r % 2 == 0:
                        k = None
                elif ch == 'H':
                    k = 'dark_oak_planks' if dz == 0 else 'stripped_dark_oak_log|axis=x'
                elif ch == 'E':
                    k = 'shroomlight' if dz != 0 else 'dark_oak_planks'
                elif ch == 'T':
                    k = 'quartz_stairs|facing=south,half=top' if dz == 0 else None
                elif ch == 'J':
                    k = 'dark_oak_slab|type=top' if dz == 0 else None
                elif ch == 'h':
                    k = 'dark_oak_stairs|facing=%s,half=bottom' % ('east' if out > 0 else 'west') if dz == 0 else None
                if k:
                    t.put(x, y, z, k)
    # bronze collar where the neck leaves the ridge
    for dz in (-1, 0, 1):
        t.put(xe + out * 3, y_ridge + 1, CZ + dz, BRONZE)


# ---------------------------------------------------------------- the steading
PX1, PX2, PZ1, PZ2 = 8, 116, 10, 82     # palisade
GATE_Z = (CZ - 4, CZ + 4)


def stave_tower(c, cx, cz, h, r=2, open_side=None, banner=True):
    """A timber watch tower: log corners, plank walls with arrow slits, a railed platform and a shingle hip roof."""
    t, D, bj = c['t'], c['D'], c['bj']
    st, stairs = D.st, D.stairs
    x1, z1, x2, z2 = cx - r, cz - r, cx + r, cz + r
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            for y in range(G - 3, G):
                t.put(x, y, z, 'cobblestone')
            t.put(x, G, z, 'stone_bricks')
            edge = x in (x1, x2) or z in (z1, z2)
            corner = x in (x1, x2) and z in (z1, z2)
            for y in range(G + 1, G + h + 1):
                if not edge:
                    t.put(x, y, z, 'air')
                elif corner:
                    t.put(x, y, z, LOG_Y)
                elif y <= G + 2:
                    t.put(x, y, z, 'stone_bricks')
                elif y in (G + 3, G + h - 4):
                    t.put(x, y, z, 'dark_oak_log|axis=%s' % ('x' if z in (z1, z2) else 'z'))
                elif y in (G + 5, G + 6) and (x == cx or z == cz):
                    t.put(x, y, z, 'air')   # arrow slits
                else:
                    t.put(x, y, z, 'dark_oak_planks')
    # open platform on top: floor, fence, braziers
    for x in range(x1 - 1, x2 + 2):
        for z in range(z1 - 1, z2 + 2):
            t.put(x, G + h - 3, z, 'dark_oak_planks')
    for x in range(x1 - 1, x2 + 2):
        for z in range(z1 - 1, z2 + 2):
            if x in (x1 - 1, x2 + 1) or z in (z1 - 1, z2 + 1):
                t.put(x, G + h - 2, z, 'dark_oak_fence')
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if not (x in (x1, x2) or z in (z1, z2)):
                for y in range(G + h - 2, G + h + 1):
                    t.put(x, y, z, 'air')
    for x, z in ((x1, z1), (x2, z1), (x1, z2), (x2, z2)):
        for y in range(G + h - 2, G + h + 3):
            t.put(x, y, z, LOG_Y)
        t.put(x, G + h - 2 + 5 - 1, z, 'lantern|hanging=false')
    c['hip'](x1 - 1, z1 - 1, x2 + 1, z2 + 1, G + h + 3, oh=1)
    # ladder up the inside and a door
    for y in range(G + 1, G + h - 2):
        t.put(cx, y, cz + r - 1, 'ladder|facing=north')
    for o in (-0, ):
        for y in (G + 1, G + 2):
            t.put(cx + o, y, z2 if open_side != 'north' else z1, 'air')


def palisade(c):
    t, D = c['t'], c['D']
    runs = [((PX1, PZ1), (PX2, PZ1)), ((PX2, PZ1), (PX2, PZ2)), ((PX2, PZ2), (PX1, PZ2)), ((PX1, PZ2), (PX1, PZ1))]
    for (ax, az), (bx, bz) in runs:
        dx, dz = (bx > ax) - (bx < ax), (bz > az) - (bz < az)
        n = abs(bx - ax) + abs(bz - az)
        for i in range(n):
            x, z = ax + dx * i, az + dz * i
            if x == PX1 and GATE_Z[0] <= z <= GATE_Z[1]:
                continue
            tall = 4 if (x + z) % 3 else 5
            for y in range(G - 3, G + tall + 1):
                t.put(x, y, z, 'spruce_log|axis=y')
            t.put(x, G + tall + 1, z, 'spruce_fence' if tall == 5 else 'spruce_slab|type=bottom')


def gatehouse(c):
    t, D, bj = c['t'], c['D'], c['bj']
    st, stairs = D.st, D.stairs
    for cz in (CZ - 7, CZ + 7):
        stave_tower(c, PX1, cz, 13, 2, open_side='east')
    # the span: a lintel of logs with a walkway on it, hung with a shield and two banners
    for x in range(PX1 - 1, PX1 + 2):
        for z in range(GATE_Z[0] - 3, GATE_Z[1] + 4):
            for y in range(G + 8, G + 10):
                t.put(x, y, z, 'dark_oak_log|axis=z' if y == G + 8 else 'dark_oak_planks')
            t.put(x, G + 10, z, 'dark_oak_fence' if x != PX1 else 'air')
    for z in range(GATE_Z[0], GATE_Z[1] + 1):
        for y in range(G + 1, G + 8):
            t.put(PX1, y, z, 'air')
            t.put(PX1 - 1, y, z, 'air')
            t.put(PX1 + 1, y, z, 'air')
    round_disc(t, PX1 - 2, G + 12, CZ, 'x', 2, 'blue_wool')
    # dragon posts outside the gate
    for z in (CZ - 6, CZ + 6):
        for y in range(G + 1, G + 8):
            t.put(PX1 - 4, y, z, 'dark_oak_log|axis=y')
        t.put(PX1 - 4, G + 8, z, 'dark_oak_stairs|facing=west,half=bottom')
        t.put(PX1 - 5, G + 8, z, 'dark_oak_stairs|facing=west,half=top')
        t.put(PX1 - 4, G + 9, z, 'lantern|hanging=false')
        t.put(PX1 - 5, G + 9, z, 'air')


def runestone(c, x, z, h=4, face='south'):
    """A standing stone: a dressed shaft with a capstone and a recessed rune panel on the face."""
    t, D = c['t'], c['D']
    for dy in range(h):
        t.put(x, G + 1 + dy, z, 'stone_bricks' if dy == 0 else 'polished_andesite' if dy < h - 1 else 'chiseled_stone_bricks')
    t.put(x, G + 1 + h, z, D.slab('stone_brick'))
    dx, dz = D.DIRS[face]
    for dy in range(1, h - 1):
        t.put(x + dx, G + 1 + dy, z + dz, 'light_blue_glazed_terracotta')


def steading(c):
    t, D, bj = c['t'], c['D'], c['bj']
    st, stairs, slab, pick = D.st, D.stairs, D.slab, D.pick
    palisade(c)
    gatehouse(c)
    for cx, cz in ((PX1 + 3, PZ1 + 3), (PX2 - 3, PZ1 + 3), (PX1 + 3, PZ2 - 3), (PX2 - 3, PZ2 - 3)):
        stave_tower(c, cx, cz, 11, 2)
    # the approach: a path from the gate to the great doors, lantern posts either side
    for x in range(0, HX1 - 2):
        for z in range(CZ - 2, CZ + 3):
            t.put(x, G, z, 'dirt_path' if abs(z - CZ) < 2 else 'gravel')
    for x in range(PX1 + 6, HX1 - 3, 6):
        for z in (CZ - 3, CZ + 3):
            for y in range(G + 1, G + 4):
                t.put(x, y, z, 'dark_oak_fence')
            t.put(x, G + 4, z, 'lantern|hanging=false')
    for x, z, f in ((30, 16, 'south'), (38, 74, 'north'), (96, 16, 'south'), (100, 76, 'north'), (14, 30, 'east'), (14, 62, 'east'),
                    (112, 36, 'west'), (112, 56, 'west')):
        runestone(c, x, z, 4, f)


# ---------------------------------------------------------------- inside the longhall
def disc_cells(cx, cz, r):
    return [(x, z) for x in range(cx - r - 1, cx + r + 2) for z in range(cz - r - 1, cz + r + 2) if math.hypot(x - cx, z - cz) <= r + .3]


BONE_SKULL = [   # the great bear skull over the throne, seen from the hall: B bone, W calcite crest, K socket, G amber glow, N nose, T tooth
    "...BBBBB...",
    "..BBBWBBB..",
    ".BBBBWBBBB.",
    "BBBBBWBBBBB",
    "BBKKBBBKKBB",
    "BBKGBBBGKBB",
    ".BBBBNBBBB.",
    "..BBNNNBB..",
    "..BTBBBTB..",
    "...T...T...",
]


def skull(c, x, y0, z0):
    """Bear skull as a relief on the east wall plane x, base row y0, centred on z0."""
    t = c['t']
    rows = len(BONE_SKULL)
    for r, line in enumerate(BONE_SKULL):
        y = y0 + rows - 1 - r
        for i, ch in enumerate(line):
            z = z0 - 5 + i
            k = {'B': 'bone_block|axis=y', 'W': 'calcite', 'K': 'coal_block', 'G': 'shroomlight', 'N': 'blackstone', 'T': 'quartz_block'}.get(ch)
            if k:
                t.put(x, y, z, k)
                if ch in 'BWT' and r not in (3, 4, 5):
                    t.put(x - 1, y, z, 'bone_block|axis=y') if ch != 'T' else None
    # sagittal crest and brow ridges stand proud
    for r in (3, 4):
        for i in (0, 10):
            t.put(x - 1, y0 + rows - 1 - r, z0 - 5 + i, 'bone_block|axis=y')


def interior(c):
    t, D, bj, th = c['t'], c['D'], c['bj'], c['th']
    st, stairs, slab, pick, C = D.st, D.stairs, D.slab, D.pick, D.C
    banner = lambda f: bj('banner', 'blue_wall_banner|facing=' + f, **({'facing': f} if True else {}))
    # --- the Bear Pit grate in the floor in front of the dais, with a rail round it
    for x, z in disc_cells(AX, AZ, 4):
        t.put(x, G, z, 'iron_bars')
        for y in range(G - 3, G):
            t.put(x, y, z, 'air')
    for x, z in disc_cells(AX, AZ, 6):
        d = math.hypot(x - AX, z - AZ)
        if 4.3 < d <= 5.4:
            t.put(x, G, z, 'stone_bricks')
            if abs(x - AX) > 1.2 and abs(z - AZ) > 1.2:
                t.put(x, G + 1, z, 'stone_brick_wall')
    # --- hearth trench with a long fire
    for x in range(34, 75):
        for z in range(CZ - 2, CZ + 3):
            rim = abs(z - CZ) == 2 or x in (34, 74)
            t.put(x, G, z, 'stone_bricks' if rim else 'netherrack')
            if not rim:
                if z == CZ and x % 2 == 0:
                    t.put(x, G + 1, z, 'fire')
                elif z != CZ and x % 4 == (0 if z < CZ else 2):
                    t.put(x, G + 1, z, 'campfire|lit=true,facing=north')
                elif z == CZ:
                    t.put(x, G + 1, z, 'dark_oak_log|axis=x')
    for x in range(34, 75, 8):
        t.put(x, G + 1, CZ - 2, 'stone_brick_wall')
        t.put(x, G + 1, CZ + 2, 'stone_brick_wall')
    # --- two rows of long tables with benches, candles and food
    for zt in (CZ - 4, CZ + 4):
        for x in range(30, 74):
            if (x - 30) % 12 in (10, 11):
                continue
            t.put(x, G + 1, zt, 'dark_oak_slab|type=top')
            for zb, f in ((zt - 1, 'south'), (zt + 1, 'north')):
                t.put(x, G + 1, zb, slab('spruce', 'bottom'))
            roll = (x * 31 + zt * 17) % 9
            if roll == 0:
                t.put(x, G + 2, zt, 'candle|candles=3,lit=true')
            elif roll == 3:
                t.put(x, G + 2, zt, 'cake|bites=%d' % ((x // 3) % 4))
            elif roll == 5:
                t.put(x, G + 2, zt, 'decorated_pot|facing=north,cracked=false,waterlogged=false')
            elif roll == 7:
                t.put(x, G + 2, zt, 'lantern|hanging=false')
    # --- carpets: from the door to the hearth, and from the pit to the dais
    for x in range(HX1 + 1, 34):
        for z in range(CZ - 2, CZ + 3):
            t.put(x, G + 1, z, bj('runner', 'blue_carpet', facing='east') if abs(z - CZ) < 2 and c['have']('bjorn_runner') else 'blue_carpet')
    for x in range(87, 93):
        for z in range(CZ - 3, CZ + 4):
            t.put(x, G + 1, z, 'blue_carpet' if abs(z - CZ) < 3 else 'gray_carpet')
    # --- the dais, the throne under the skull
    for x in range(92, HX2):
        for z in range(CZ - 9, CZ + 10):
            t.put(x, G + 1, z, 'stone_bricks' if (x + z) % 5 else 'polished_andesite')
    for x in range(96, HX2):
        for z in range(CZ - 6, CZ + 7):
            t.put(x, G + 2, z, 'dark_oak_planks' if (x + z) % 2 else 'spruce_planks')
    for z in range(CZ - 9, CZ + 10):
        t.put(91, G + 1, z, stairs(c['BSTAIR'], 'east'))
    for z in range(CZ - 6, CZ + 7):
        t.put(95, G + 2, z, stairs('dark_oak', 'east'))
    for x in range(96, HX2):
        for z in range(CZ - 3, CZ + 4):
            t.put(x, G + 3, z, 'blue_carpet')
    # the high seat: carved posts, a back panel, arms, and a bronze crest
    for dz in (-2, 2):
        for y in range(G + 3, G + 9):
            t.put(102, y, CZ + dz, LOG_Y)
        t.put(102, G + 9, CZ + dz, BRONZE)
    for z in range(CZ - 1, CZ + 2):
        for y in range(G + 3, G + 9):
            t.put(103, y, z, 'dark_oak_planks')
    t.put(102, G + 3, CZ, stairs('dark_oak', 'west'))
    t.put(101, G + 3, CZ, stairs('dark_oak', 'west'))
    for dz in (-1, 1):
        t.put(101, G + 3, CZ + dz, slab('dark_oak', 'top'))
        t.put(102, G + 3, CZ + dz, 'dark_oak_planks')
    t.put(102, G + 5, CZ, bj('crest', 'gold_block'))
    for z, f in ((CZ - 4, 'west'), (CZ + 4, 'west')):
        for y in (G + 4, G + 5):
            t.put(103, y, z, 'dark_oak_planks')
    skull(c, 103, G + 10, CZ)
    for z in (CZ - 8, CZ + 8, CZ - 6, CZ + 6):
        for y in range(G + 3, G + 9):
            pass
    for z in (CZ - 7, CZ + 7):
        for y in (G + 5, G + 6, G + 7):
            t.put(103, y, z, 'blue_wool')
        t.put(103, G + 8, z, BRONZE)
        t.put(103, G + 4, z, BRONZE)
    for z in (CZ - 10, CZ + 10):
        round_shield(t, 103, G + 6, z, 'x', 'blue_wool')
    for z in (CZ - 4, CZ + 4):
        t.put(100, G + 3, z, 'stone_bricks')
        t.put(100, G + 4, z, bj('brazier', 'campfire|lit=true', facing='west') if c['have']('bjorn_brazier') else 'campfire|lit=true,facing=west')
    for z in (CZ - 5, CZ + 5):
        t.put(98, G + 3, z, st(C('fur_rug'), facing='east'))
    # --- trusses: queen posts and collars over the pillar rows, a king post, chandeliers over the hearth and the dais
    for x in range(HX1 + 6, HX2 - 4, 6):
        for z in (CZ - 6, CZ + 6):
            for y in range(G + WH + 2, G + 18):
                if t.at(x, y, z) == 'air':
                    t.put(x, y, z, 'dark_oak_log|axis=y')
        for z in range(CZ - 7, CZ + 8):
            if t.at(x, G + 17, z) == 'air':
                t.put(x, G + 17, z, 'dark_oak_log|axis=z')
        for y in range(G + 18, G + 30):
            if t.at(x, y, CZ) == 'air':
                t.put(x, y, CZ, 'dark_oak_log|axis=y')
            else:
                break
    chand = bj('grand_chandelier', None)
    for x in list(range(32, 94, 12)):
        for y in range(G + 13, G + 17):
            t.put(x, y, CZ, 'iron_chain')
        if chand:
            t.put(x, G + 12, CZ, chand)
        else:
            t.put(x, G + 12, CZ, 'lantern|hanging=true')
            for dz in (-2, 2):
                t.put(x, G + 14, CZ + dz, 'iron_chain')
                t.put(x, G + 13, CZ + dz, 'lantern|hanging=true')
            t.put(x, G + 15, CZ, 'iron_chain')
    for x in range(HX1 + 3, HX2 - 2, 6):
        for z in (CZ - 3, CZ + 3, CZ - 12, CZ + 12):
            if t.at(x, G + WH, z) == 'air':
                t.put(x, G + WH, z, 'lantern|hanging=true') if (x + z) % 2 == 0 else None
    # --- north aisle: box beds in the west half, weapon racks and a trophy wall in the east half
    for x in range(24, 62, 3):
        t.put(x, G + 1, HZ1 + 1, 'blue_bed|facing=north,part=head,occupied=false')
        t.put(x, G + 1, HZ1 + 2, 'blue_bed|facing=north,part=foot,occupied=false')
        t.put(x + 1, G + 1, HZ1 + 1, 'barrel|facing=up' if x % 2 else 'dark_oak_slab|type=top')
        t.put(x + 1, G + 2, HZ1 + 1, 'candle|candles=2,lit=true') if x % 2 == 0 else None
        for z in (HZ1 + 1,):
            t.put(x, G + 3, z, 'air')
    for x in range(26, 62, 6):
        t.put(x, G + 1, HZ1 + 4, st(C('fur_rug'), facing='north'))
    for x in range(64, 92, 3):
        t.put(x, G + 1, HZ1 + 1, st(C('weapon_rack'), facing='south'))
    for x in range(65, 92, 6):
        t.put(x, G + 1, HZ1 + 3, 'hay_block|axis=x')
        t.put(x, G + 2, HZ1 + 3, 'target')
    # --- south aisle: storage and a drinking corner
    for x in range(24, 62, 2):
        t.put(x, G + 1, HZ2 - 1, 'barrel|facing=up' if x % 4 else 'chest|facing=north,type=single')
        if x % 4 == 2:
            t.put(x, G + 2, HZ2 - 1, 'barrel|facing=up')
    for x in range(64, 92, 4):
        t.put(x, G + 1, HZ2 - 1, st(C('wine_rack'), facing='north') if c['have']('wine_rack') or True else 'bookshelf')
        t.put(x + 1, G + 1, HZ2 - 1, st(C('log_bench'), facing='north'))
    for x in range(26, 62, 6):
        t.put(x, G + 1, HZ2 - 4, st(C('fur_rug'), facing='south'))


# ---------------------------------------------------------------- side halls
WW = 6    # wall height of the side halls
WINGS = (('n', 30, 44, 14, 'barracks'), ('n', 54, 68, 14, 'armoury'), ('n', 76, 88, 14, 'stairs'),
         ('s', 30, 44, 78, 'brewhouse'), ('s', 54, 68, 78, 'smithy'), ('s', 76, 88, 78, 'stairs'))


def wing_shell(c, side, x1, x2, zout):
    """A gabled side hall against a long wall of the longhall: footing, floor, walls, the doors. Its ridge runs across the hall."""
    t, D, bj = c['t'], c['D'], c['bj']
    stairs, pick, STONE = D.stairs, D.pick, c['STONE']
    za, zb = (zout, HZ1 - 1) if side == 'n' else (HZ2 + 1, zout)
    cx = (x1 + x2) // 2
    for x in range(x1, x2 + 1):
        for z in range(za, zb + 1):
            for y in range(G - 5, G):
                if t.at(x, y, z) is None or t.at(x, y, z) in ('grass_block', 'dirt', 'podzol', 'coarse_dirt', 'gravel'):
                    t.put(x, y, z, pick(t, STONE))
            t.put(x, G, z, 'dark_oak_planks' if (z // 2) % 2 else 'spruce_planks')
            edge = x in (x1, x2) or z == zout
            top = G + WW + min(x - (x1 - 1), (x2 + 1) - x) - 1      # last air layer under the roof
            for y in range(G + 1, top + 1):
                if not edge:
                    t.put(x, y, z, 'air')
    pane = bj('stained_glass_pane', 'blue_stained_glass_pane')
    for x in range(x1, x2 + 1):
        for z in range(za, zb + 1):
            if not (x in (x1, x2) or z == zout):
                continue
            along = (z - za) if x in (x1, x2) else (x - x1)
            for y in range(G + 1, G + WW + 1):
                h = y - G
                if h <= 3:
                    k = pick(t, STONE)
                elif along % 6 == 0:
                    k = LOG_Y
                elif h in (4, WW):
                    k = 'dark_oak_log|axis=%s' % ('z' if x in (x1, x2) else 'x')
                elif h == 5 and along % 6 == 3:
                    k = pane
                else:
                    k = 'dark_oak_planks' if (x + z + h) % 3 else 'spruce_planks'
                t.put(x, y, z, k)
    for o in (-1, 0, 1):                       # the yard door
        for y in range(G + 1, G + 5):
            t.put(cx + o, y, zout, 'air')
        t.put(cx + o, G + 5, zout, 'dark_oak_log|axis=x')
    return cx


def wing_arch(c, side, cx):
    """The arch through the longhall wall into a side hall (cut after the hall is built)."""
    t = c['t']
    z = HZ1 if side == 'n' else HZ2
    for o in range(-2, 3):
        for y in range(G + 1, G + 6):
            t.put(cx + o, y, z, 'air')
        t.put(cx + o, G + 6, z, 'dark_oak_log|axis=x')
    for o in (-2, 2):
        t.put(cx + o, G + 5, z, c['D'].stairs('dark_oak', 'east' if o < 0 else 'west', 'top'))


def wing_roof(c, side, x1, x2, zout):
    za, zb = (zout, HZ1 + 7) if side == 'n' else (HZ2 - 7, zout)
    c['gable'](x1, za, x2, zb, G + WW + 1, 'z', oh=1, end='dark_oak_planks')
    cx = (x1 + x2) // 2
    zf = zout - 1 if side == 'n' else zout + 1
    round_disc(c['t'], cx, G + WW + 4, zf, 'z', 2, 'blue_wool' if (cx // 2) % 2 else 'white_wool')


def wing_furnish(c, side, x1, x2, zout, kind):
    t, D, bj = c['t'], c['D'], c['bj']
    st, stairs, slab, C = D.st, D.stairs, D.slab, D.C
    za, zb = (zout + 1, HZ1 - 1) if side == 'n' else (HZ2 + 1, zout - 1)
    wall_z = za if side == 'n' else zb            # the outer end wall's inner row
    hall_z = zb if side == 'n' else za            # the row beside the hall wall
    sgn = 1 if side == 'n' else -1                # from the outer wall toward the hall
    cx = (x1 + x2) // 2
    face_in = 'south' if side == 'n' else 'north'  # facing from the outer wall into the room
    rng = t.r
    if kind == 'barracks':
        for x in range(x1 + 1, x2, 3):
            for zrow in (wall_z, wall_z + 4 * sgn):
                pass
        for x in (x1 + 1, x2 - 1):
            for z in range(za + 1, zb - 1, 3):
                f = 'east' if x == x1 + 1 else 'west'
                dx = 1 if x == x1 + 1 else -1
                t.put(x, G + 1, z, 'blue_bed|facing=%s,part=head,occupied=false' % ('west' if dx > 0 else 'east'))
                t.put(x + dx, G + 1, z, 'blue_bed|facing=%s,part=foot,occupied=false' % ('west' if dx > 0 else 'east'))
                t.put(x, G + 1, z + 1, 'barrel|facing=up')
        t.put(cx, G + 1, (za + zb) // 2, 'stone_bricks')
        t.put(cx, G + 2, (za + zb) // 2, 'campfire|lit=true,facing=north')
        for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            t.put(cx + dx, G + 1, (za + zb) // 2 + dz, 'stone_brick_wall' if dx else 'stone_brick_slab|type=bottom')
        for x in range(cx - 3, cx + 4, 2):
            t.put(x, G + 1, wall_z + sgn, st(C('weapon_rack'), facing=face_in))
        for x in range(x1 + 3, x2 - 2, 4):
            t.put(x, G + 1, zb - 1 if side == 'n' else za + 1, st(C('fur_rug'), facing='north'))
        t.spawn(cx - 4, G + 1, (za + zb) // 2 + 3 * sgn * -1, ['young_werewolf', 'scarred_werewolf'], 2, 4, 20)
        t.spawn(cx + 4, G + 1, (za + zb) // 2 + 3 * sgn * -1, ['feral_brute', 'young_werewolf'], 2, 4, 20)
        t.loot(cx - 2, G + 1, wall_z + (sgn if False else 0), 1, face_in)
        t.loot(cx + 2, G + 1, wall_z, 1, face_in)
    elif kind == 'armoury':
        for x in range(x1 + 2, x2 - 1, 2):
            t.put(x, G + 1, wall_z, st(C('weapon_rack'), facing=face_in))
        for z in range(za + 2, zb - 2, 3):
            for x, f in ((x1 + 1, 'east'), (x2 - 1, 'west')):
                t.put(x, G + 1, z, st(C('weapon_rack'), facing=f))
        for x in range(cx - 2, cx + 3, 2):
            z = (za + zb) // 2
            t.put(x, G + 1, z, 'anvil|facing=north' if x == cx else 'grindstone|face=floor,facing=north')
        t.put(cx - 5, G + 1, (za + zb) // 2, 'smithing_table')
        t.put(cx + 5, G + 1, (za + zb) // 2, 'blast_furnace|facing=south,lit=true')
        for dx in (-6, 6):
            t.put(cx + dx, G + 1, wall_z, 'copper_block' if False else BRONZE)
        t.loot(x1 + 1, G + 1, wall_z, 2, face_in)
        t.loot(x2 - 1, G + 1, wall_z, 2, face_in)
        t.spawn(cx, G + 1, wall_z + 3 * sgn, ['scarred_werewolf', 'feral_brute'], 2, 3, 20)
    elif kind == 'brewhouse':
        for x in range(x1 + 1, x2, 2):
            t.put(x, G + 1, wall_z, 'barrel|facing=up')
            t.put(x, G + 2, wall_z, 'barrel|facing=up') if x % 4 == 1 else None
        for x in range(cx - 4, cx + 5, 4):
            z = (za + zb) // 2
            t.put(x, G + 1, z, 'cauldron')
            t.put(x, G + 1, z + 2 * sgn, 'campfire|lit=true,facing=north')
        for z in range(za + 1, zb - 1, 2):
            t.put(x1 + 1, G + 1, z, 'barrel|facing=up')
            t.put(x2 - 1, G + 1, z, 'honey_block' if z % 4 else 'bee_nest|facing=west')
        t.put(cx, G + 1, hall_z, 'brewing_stand')
        t.put(cx + 2, G + 1, hall_z, 'hay_block|axis=x')
        t.put(cx - 2, G + 1, hall_z, C('alchemists_bench'))
        t.loot(x1 + 1, G + 1, hall_z, 1, 'east', barrel=True)
        t.loot(x2 - 1, G + 1, hall_z - 0, 2, 'west', barrel=True)
    elif kind == 'smithy':
        z = (za + zb) // 2
        for x in (cx - 3, cx + 3):
            t.put(x, G + 1, wall_z, 'blast_furnace|facing=%s,lit=true' % face_in)
        t.put(cx, G + 1, wall_z, 'smithing_table')
        t.put(cx - 1, G + 1, z, 'anvil|facing=east')
        t.put(cx + 1, G + 1, z, 'grindstone|face=floor,facing=north')
        t.put(cx, G + 1, z + 3 * sgn, 'water_cauldron' if False else 'cauldron')
        for x in range(x1 + 1, x2, 3):
            t.put(x, G + 1, hall_z, st(C('weapon_rack'), facing='north' if side == 'n' else 'south'))
        t.put(cx, G + 1, hall_z - sgn, 'hay_block|axis=x') if False else None
        t.loot(x2 - 1, G + 1, z, 2, 'west')
        t.spawn(x1 + 3, G + 1, z, ['scarred_werewolf'], 1, 2, 18)
    # lanterns under the ridge of every side hall
    for x in range(x1 + 2, x2 - 1, 4):
        z = (za + zb) // 2
        t.put(x, G + WW + 1, z, 'lantern|hanging=true') if t.at(x, G + WW + 2, z) in (None, 'air') else None
        t.put(x, G + WW, z, 'lantern|hanging=false') if False else None


# ---------------------------------------------------------------- beneath: the Bear Pit, its stairs, the cellar and the vault
ARENA_H = 13       # clear height above the pit floor (the boss stands about 4 blocks tall)


def rock_for(t, D):
    return D.mix(('stone', 5), ('andesite', 2), ('cobblestone', 2), ('mossy_cobblestone', 1))


def bear_pit(c):
    t, D, bj, th = c['t'], c['D'], c['bj'], c['th']
    st, stairs, slab, pick, C = D.st, D.stairs, D.slab, D.pick, D.C
    rock = rock_for(t, D)
    wall = th['wall']
    R = AR + 2
    top = Y0 + ARENA_H + 1               # ceiling course (the hall floor lies at G)
    for x in range(AX - R - 1, AX + R + 2):
        for z in range(AZ - R - 1, AZ + R + 2):
            d = math.hypot(x - AX, z - AZ)
            if d > AR + 2.6:
                continue
            for y in range(Y0 - 3, G):
                if d > AR + .3 or y < Y0 or y >= top:
                    t.put(x, y, z, pick(t, wall) if y >= Y0 else pick(t, rock))
            if d <= AR + .3:
                for y in range(Y0 + 1, top):
                    t.put(x, y, z, 'air')
                # the floor: dressed stone, a rune ring, a plank-paved inner court
                ring = 9.2 < d <= 10.4
                k = pick(t, th['floor'])
                if ring:
                    k = 'chiseled_stone_bricks' if int(math.degrees(math.atan2(z - AZ, x - AX)) + 360) // 15 % 2 else 'light_blue_glazed_terracotta'
                elif d > AR - 1.8:
                    k = 'polished_andesite'
                t.put(x, Y0, z, k)
    # raised bench of stone round the rim
    for x, z in disc_cells(AX, AZ, AR):
        d = math.hypot(x - AX, z - AZ)
        if AR - 1.6 < d <= AR + .3:
            t.put(x, Y0 + 1, z, slab('stone_brick', 'bottom'))
    # the longfire in the middle: a ring of stone, netherrack, four braziers
    for x, z in disc_cells(AX, AZ, 3):
        d = math.hypot(x - AX, z - AZ)
        if d > 2.4:
            t.put(x, Y0 + 1, z, 'stone_bricks')
            t.put(x, Y0, z, 'stone_bricks')
        else:
            t.put(x, Y0, z, 'netherrack')
            t.put(x, Y0 + 1, z, 'fire')
    for k in range(4):
        a = math.tau * k / 4 + math.pi / 4
        x, z = AX + round(math.cos(a) * 5.6), AZ + round(math.sin(a) * 5.6)
        t.put(x, Y0 + 1, z, 'stone_bricks')
        t.put(x, Y0 + 2, z, 'stone_bricks')
        t.put(x, Y0 + 3, z, bj('brazier', 'campfire|lit=true', facing='north') if c['have']('bjorn_brazier') else 'campfire|lit=true')
    # twelve runestones on the rune ring, rune faces toward the fire
    for k in range(12):
        a = math.tau * k / 12
        x, z = AX + round(math.cos(a) * 12), AZ + round(math.sin(a) * 12)
        for dy in range(1, 6):
            t.put(x, Y0 + dy, z, 'stone_bricks' if dy == 1 else 'polished_andesite' if dy < 5 else 'chiseled_stone_bricks')
        t.put(x, Y0 + 6, z, slab('stone_brick', 'bottom'))
        ix, iz = AX + round(math.cos(a) * 11), AZ + round(math.sin(a) * 11)
        for dy in (2, 3, 4):
            t.put(ix, Y0 + dy, iz, 'light_blue_glazed_terracotta')
    # eight shield-wall pillars between them, round shields on the faces toward the middle
    for k in range(8):
        a = math.tau * (k + .5) / 8
        px, pz = AX + round(math.cos(a) * 8), AZ + round(math.sin(a) * 8)
        if math.hypot(px - AX, pz - AZ) < 6.5:
            continue
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for y in range(Y0 + 1, Y0 + ARENA_H):
                    edge = abs(dx) == 1 and abs(dz) == 1
                    t.put(px + dx, y, pz + dz, LOG_Y if edge else pick(t, wall) if y < Y0 + 3 or y > Y0 + ARENA_H - 3 else 'dark_oak_planks')
        for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            t.put(px + dx, Y0 + 1, pz + dz, 'stone_bricks')
        ax_ = 'x' if abs(AX - px) > abs(AZ - pz) else 'z'
        sx = (1 if AX > px else -1) * 2
        sz = (1 if AZ > pz else -1) * 2
        for dy in (4, 8):
            if ax_ == 'x':
                round_shield(t, px + sx // 2 * 1 + (1 if sx > 0 else -1) * 0, Y0 + dy, pz, 'x', FIELDS[k % 4])
            else:
                round_shield(t, px, Y0 + dy, pz + (1 if sz > 0 else -1) * 0, 'z', FIELDS[k % 4])
        t.put(px, Y0 + ARENA_H, pz, 'dark_oak_planks')
    # the wall ring: ribs of carved logs, bronze bands, hanging lanterns
    for k in range(24):
        a = math.tau * k / 24
        x, z = AX + round(math.cos(a) * (AR + .3)), AZ + round(math.sin(a) * (AR + .3))
        for y in range(Y0 + 2, Y0 + ARENA_H):
            t.put(x, y, z, LOG_Y)
        t.put(x, Y0 + 6, z, BRONZE)
        ix, iz = AX + round(math.cos(a) * (AR - .7)), AZ + round(math.sin(a) * (AR - .7))
        t.put(ix, Y0 + 10, iz, 'lantern|hanging=false') if t.at(ix, Y0 + 10, iz) == 'air' and k % 2 == 0 else None
    # ceiling: plank deck with ring beams and radial beams, hanging lanterns
    for x, z in disc_cells(AX, AZ, AR):
        d = math.hypot(x - AX, z - AZ)
        ang = math.degrees(math.atan2(z - AZ, x - AX)) % 45
        beam = abs(d - 5) < .6 or abs(d - 10) < .6 or (min(ang, 45 - ang) < 4.5 / max(d, 1) * 12 and d > 2)
        t.put(x, top, z, 'dark_oak_log|axis=x' if beam else 'dark_oak_planks')
    for rr, n in ((7.5, 8), (12.5, 12)):
        for k in range(n):
            a = math.tau * (k + .5) / n
            x, z = AX + round(math.cos(a) * rr), AZ + round(math.sin(a) * rr)
            for y in range(Y0 + ARENA_H - 2, top):
                t.put(x, y, z, 'iron_chain')
            t.put(x, Y0 + ARENA_H - 3, z, 'lantern|hanging=true')
    # open the ceiling above the fire to the grate in the hall floor
    for x, z in disc_cells(AX, AZ, 4):
        for y in range(top, G):
            t.put(x, y, z, 'air')
    # gates in the wall ring: N, S for the stairs, E toward the vault
    for d, (gx, gz) in (('north', (AX, AZ - AR)), ('south', (AX, AZ + AR)), ('east', (AX + AR, AZ))):
        D.gate(t, AX, AZ, Y0, AR, d, th, 5, 6)
    t.lair(AX, Y0 + 1, AZ, 9)
    t.main_lair = (9, AX, Y0 + 1, AZ)


def stair_wells(c):
    """Two spiral stairs from the side halls down into the Bear Pit (north and south gates), each with a short tunnel."""
    t, D, th = c['t'], c['D'], c['th']
    # north: well at (82, 20), door to the south, tunnel to the north gate (82, 31)
    D.exit_shaft(t, 82, 20, Y0, G, th, 'south')
    D.tunnel(t, [(82, 24), (82, AZ - AR - 1)], Y0, th, 5, 6, 4)
    # south: well at (82, 72), door to the north, tunnel to the south gate (82, 61)
    D.exit_shaft(t, 82, 72, Y0, G, th, 'north')
    D.tunnel(t, [(82, 68), (82, AZ + AR + 1)], Y0, th, 5, 6, 4)


def shaft_tops(c):
    """Phase 12: the floor of the two stair wings (`wing_shell`, built after the wells) was laid over the top of the spiral stairs, so the last steps ended under planks and none of
    the 47 chests and barrels of the pit, the cellar and the vault could be reached from the hall (the wells led nowhere). The two shafts are cut again through the finished wing
    floor and given a landing and a doorway towards the hall (`shaft_landing`). The random state is saved and restored, so no other block of the steading moves."""
    t, D, th = c['t'], c['D'], c['th']
    state = t.r.getstate()
    D.exit_shaft(t, 82, 20, Y0, G, th, 'south')
    D.shaft_landing(t, 82, 20, G, th, 3, 'south')
    D.exit_shaft(t, 82, 72, Y0, G, th, 'north')
    D.shaft_landing(t, 82, 72, G, th, 3, 'north')
    t.r.setstate(state)


def vault(c):
    """East of the pit: the rune-stone vault with the hoard (rich chests, treasure piles, four rune-pillars round a bronze dais)."""
    t, D, bj, th = c['t'], c['D'], c['bj'], c['th']
    st, stairs, slab, pick, C = D.st, D.stairs, D.slab, D.pick, D.C
    x1, x2, z1, z2 = 106, 120, AZ - 8, AZ + 8
    yb, yt = Y0, Y0 + 8
    for x in range(x1 - 1, x2 + 2):
        for z in range(z1 - 1, z2 + 2):
            for y in range(yb - 1, yt + 1):
                edge = x in (x1 - 1, x2 + 1) or z in (z1 - 1, z2 + 1) or y in (yb - 1, yt)
                t.put(x, y, z, pick(t, th['wall']) if edge else 'air')
            t.put(x, yb, z, pick(t, th['floor']))
    D.tunnel(t, [(AX + AR + 2, AZ), (x1 - 1, AZ)], Y0, th, 5, 6, 4)
    for z in range(AZ - 2, AZ + 3):
        for y in range(Y0 + 1, Y0 + 6):
            t.put(x1 - 1, y, z, 'air')
        t.put(x1 - 1, Y0 + 6, z, 'dark_oak_log|axis=z')
    cx, cz = (x1 + x2) // 2 + 2, AZ
    # bronze dais with four rune-pillars
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            if max(abs(dx), abs(dz)) <= 3:
                t.put(cx + dx, Y0, cz + dz, BRONZE if max(abs(dx), abs(dz)) == 3 else 'polished_andesite')
    for dx, dz in ((-4, -4), (4, -4), (-4, 4), (4, 4)):
        for y in range(Y0 + 1, Y0 + 7):
            t.put(cx + dx, y, cz + dz, 'polished_andesite' if y < Y0 + 6 else 'chiseled_stone_bricks')
        for y in (Y0 + 2, Y0 + 3, Y0 + 4):
            t.put(cx + dx - (1 if dx > 0 else -1), y, cz + dz, 'light_blue_glazed_terracotta')
    t.put(cx, Y0 + 1, cz, st(C('treasure_pile'), facing='south'))
    for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        t.put(cx + dx, Y0 + 1, cz + dz, 'gold_block' if (dx + dz) % 2 else BRONZE)
    for z in (z1, z2):
        for x in range(x1 + 2, x2 - 1, 3):
            f = 'south' if z == z1 else 'north'
            t.loot(x, Y0 + 1, z, 3, f)
    for x, z in ((x2, z1 + 3), (x2, z2 - 3)):
        t.put(x, Y0 + 1, z, st(C('treasure_pile'), facing='west'))
    for z in range(z1 + 2, z2 - 1, 3):
        t.put(x2, Y0 + 1, z, 'lantern|hanging=false') if False else None
    for x, z in ((x1 + 1, z1 + 1), (x1 + 1, z2 - 1), (x2 - 1, z1 + 1), (x2 - 1, z2 - 1)):
        t.put(x, Y0 + 1, z, 'stone_bricks')
        t.put(x, Y0 + 2, z, bj('brazier', 'campfire|lit=true', facing='north') if c['have']('bjorn_brazier') else 'campfire|lit=true')
    t.spawn(cx - 5, Y0 + 1, cz, ['grave_knight', 'scarred_werewolf'], 2, 3, 16)
    t.spawn(cx + 5, Y0 + 1, cz + 3, ['grave_knight', 'feral_brute'], 2, 3, 16)
    for x in range(x1 + 1, x2, 4):
        for z in (z1 + 1, z2 - 1):
            t.put(x, Y0 + 7, z, 'lantern|hanging=true')


def cellar(c):
    """South-west of the pit: the mead cellar, rows of barrels and honey vats; its door opens from the south tunnel."""
    t, D, bj, th = c['t'], c['D'], c['bj'], c['th']
    st, stairs, slab, pick, C = D.st, D.stairs, D.slab, D.pick, D.C
    x1, x2, z1, z2 = 46, 70, 66, 80
    yb, yt = Y0, Y0 + 7
    for x in range(x1 - 1, x2 + 2):
        for z in range(z1 - 1, z2 + 2):
            for y in range(yb - 1, yt + 1):
                edge = x in (x1 - 1, x2 + 1) or z in (z1 - 1, z2 + 1) or y in (yb - 1, yt)
                t.put(x, y, z, pick(t, th['wall']) if edge else 'air')
            t.put(x, yb, z, pick(t, th['floor']))
    D.tunnel(t, [(82, 64), (x2 + 3, 64), (x2 + 3, 70)], Y0, th, 3, 5, 4)
    for z in range(69, 72):
        for y in range(Y0 + 1, Y0 + 5):
            t.put(x2 + 1, y, z, 'air')
    cx = (x1 + x2) // 2
    for x in range(x1 + 2, x2 - 1, 3):
        for z, f in ((z1, 'south'), (z2, 'north')):
            t.put(x, Y0 + 1, z, 'barrel|facing=up')
            t.put(x, Y0 + 2, z, 'barrel|facing=up')
            if x % 6 == 0:
                t.put(x, Y0 + 3, z, 'barrel|facing=up')
            t.put(x + 1, Y0 + 1, z, st(C('wine_rack'), facing=f))
    for x in range(x1 + 3, x2 - 2, 5):
        for z in (z1 + 4, z2 - 4):
            t.put(x, Y0 + 1, z, 'cauldron')
            t.put(x, Y0 + 2, z, 'honey_block') if False else None
        t.put(x, Y0 + 1, (z1 + z2) // 2, 'honey_block')
        t.put(x + 1, Y0 + 1, (z1 + z2) // 2, 'honeycomb_block')
    for x in range(x1 + 1, x2, 6):
        t.put(x, Y0 + 1, (z1 + z2) // 2 + 2, 'hay_block|axis=x')
    for x in range(x1 + 2, x2, 6):
        for y in range(Y0 + 1, yt):
            t.put(x, y, z1 + 4, 'dark_oak_fence') if False else None
    t.loot(x1 + 1, Y0 + 1, (z1 + z2) // 2, 2, 'east')
    t.loot(x2 - 1, Y0 + 1, z1 + 2, 1, 'west', barrel=True)
    t.loot(cx, Y0 + 1, z2 - 1, 2, 'north')
    t.spawn(cx - 4, Y0 + 1, (z1 + z2) // 2, ['young_werewolf', 'feral_brute'], 2, 3, 16)
    for x in range(x1 + 3, x2, 6):
        t.put(x, Y0 + 6, (z1 + z2) // 2, 'lantern|hanging=true')
        t.put(x, Y0 + 6, z1 + 3, 'lantern|hanging=true')


# ---------------------------------------------------------------- the yard, the people, the monsters
def yard(c):
    t, D, bj = c['t'], c['D'], c['bj']
    st, stairs, slab, pick, C = D.st, D.stairs, D.slab, D.pick, D.C
    # banner poles along the approach
    for x in range(PX1 + 12, HX1 - 3, 6):
        for z in (CZ - 3, CZ + 3):
            t.put(x, G + 5, z, st('blue_banner', rotation=0))
    # a well in the north-east of the yard
    wx, wz = 106, 22
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if max(abs(dx), abs(dz)) == 2:
                t.put(wx + dx, G + 1, wz + dz, 'cobblestone_wall' if abs(dx) != abs(dz) else 'stone_bricks')
            elif max(abs(dx), abs(dz)) <= 1:
                t.put(wx + dx, G, wz + dz, 'water')
    for dx, dz in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        for y in range(G + 2, G + 5):
            t.put(wx + dx, y, wz + dz, 'dark_oak_fence')
    c['hip'](wx - 2, wz - 2, wx + 2, wz + 2, G + 5, oh=0) if False else None
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            t.put(wx + dx, G + 5, wz + dz, 'dark_oak_slab|type=bottom')
    # a longfire with log seats in the south-east yard
    fx, fz = 100, 74
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            r = max(abs(dx), abs(dz))
            if r == 2 and abs(dx) != abs(dz):
                t.put(fx + dx, G + 1, fz + dz, st('dark_oak_log', axis='x' if dz else 'z'))
            elif r <= 1:
                t.put(fx + dx, G, fz + dz, 'stone_bricks')
    t.put(fx, G + 1, fz, 'campfire|lit=true,facing=north')
    # hay and barrels by the palisade, a cart
    for x, z in ((14, 18), (15, 18), (14, 19), (112, 70), (113, 70), (112, 71)):
        t.put(x, G + 1, z, 'hay_block|axis=x')
    for x, z in ((16, 74), (17, 74), (16, 75)):
        t.put(x, G + 1, z, 'barrel|facing=up')
    # the sparring ground: a ring of hay dummies and targets
    sx, sz = 18, 70
    for x in range(sx - 5, sx + 6):
        for z in range(sz - 5, sz + 6):
            if math.hypot(x - sx, z - sz) <= 5.3:
                t.put(x, G, z, 'sand' if (x + z) % 3 else 'coarse_dirt')
    for dx, dz in ((-3, -3), (3, -3), (0, 3)):
        t.put(sx + dx, G + 1, sz + dz, 'hay_block|axis=y')
        t.put(sx + dx, G + 2, sz + dz, 'target')
        t.put(sx + dx, G + 3, sz + dz, 'carved_pumpkin|facing=south') if False else None
    for dx in (-5, 5):
        t.put(sx + dx, G + 1, sz, st(C('weapon_rack'), facing='east' if dx < 0 else 'west'))
    # standing stones round the hall are placed in steading(); a few spruces outside the palisade
    for x, z in ((4, 6), (3, 40), (4, 88), (60, 4), (96, 3), (121, 20), (120, 60), (110, 89), (70, 90), (30, 90)):
        D.tree2(t, x, G + 1, z, 9 + (x + z) % 4, 'spruce_log', 'spruce', 2.4)


def population(c):
    t, D = c['t'], c['D']
    st = D.st
    npc = lambda x, y, z, role, rank: t.stand(x, y, z, ['noctis_npc', 'noctis_npc_bjorn_%s_%d' % (role, rank)])
    npc(27, G + 1, 37, 'merchant', 2)
    npc(88, G + 1, 54, 'scholar', 3)
    npc(56, G + 1, 66, 'smith', 3)
    npc(37, G + 1, 72, 'alchemist', 2)
    t.post(24, G + 1, CZ + 4, 'fang')
    t.post(28, G + 1, 24, 'fang')
    # hall chests and spawners
    for x, z, f, tier in ((23, HZ1 + 4, 'east', 1), (23, HZ2 - 4, 'east', 1), (HX2 - 2, HZ1 + 1, 'south', 1), (HX2 - 2, HZ2 - 1, 'north', 1)):
        t.loot(x, G + 1, z, tier, f)
    t.loot(101, G + 3, CZ - 6, 2, 'west')
    t.loot(101, G + 3, CZ + 6, 2, 'west')
    t.loot(60, G + 1, HZ1 + 3, 2, 'south', barrel=True)
    for x, z in ((62, HZ1 + 5), (62, HZ2 - 5), (92, HZ1 + 5), (92, HZ2 - 5)):
        t.spawn(x, G + 1, z)
