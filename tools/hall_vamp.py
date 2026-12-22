"""The vampire wing: the ballroom of House Vesper, the Strigoi warren, the Lilin scriptorium tower, the Draugr barrow."""
import math

from hall_core import hang, arch_top
from hall_lib import h, pick, noise


def box_cells():
    for u in range(1, 31):
        for v in range(-15, 16):
            yield u, v


def flames(d, u, v, y, p='flame', every=8):
    d.emit(u, v, y, p, 1, (.15, .15, .1), .01, every)


# =========================================================================== House Vesper: the midnight ballroom

def vesper(d):
    r = d.r
    H = 19
    for u, v in box_cells():                                              # black and white marble
        edge = abs(v) == 15 or u == 30
        r.set(u, v, 0, 'polished_blackstone' if edge or ((u // 2 + v // 2) & 1) else 'quartz_bricks')
    for u in range(0, 31):
        for v in (-15, 15):
            for y in range(1, H):
                bay = u % 5
                b = 'dark_oak_planks' if y <= 4 else 'crimson_planks'
                if y in (5, 13, H - 1):
                    b = 'gilded_blackstone' if y == 13 else 'polished_blackstone_bricks'
                elif bay == 0:
                    b = 'polished_blackstone' if y > 4 else 'stripped_dark_oak_log[axis=y]'
                elif bay in (2, 3) and 10 <= y <= 17 and y != 13 and not (y == 17 and bay == 3):
                    b = 'red_stained_glass'
                r.set(u, v, y, b)
                if b == 'red_stained_glass':
                    r.set(u, v + (1 if v > 0 else -1), y, 'pearlescent_froglight' if (u + y) % 3 == 0 else 'crimson_planks')
    for v in range(-15, 16):                                              # back wall and its great rose
        for y in range(1, H + 2):
            rr = math.hypot(v, (y - 11) * 1.05)
            ang = math.degrees(math.atan2(y - 11, v)) % 45
            b = 'dark_oak_planks' if y <= 4 else 'polished_blackstone_bricks'
            if rr <= 7.4:
                b = 'gold_block' if rr < 1.2 else 'polished_blackstone' if ang < 6 or rr > 6.5 or 3.4 < rr < 4.2 else 'red_stained_glass' if rr < 3.4 else 'purple_stained_glass' if rr < 5.4 else 'red_stained_glass'
                r.set(31, v, y, 'pearlescent_froglight' if (v + y) % 3 == 0 else 'red_nether_bricks')
            r.set(30, v, y, b)
    # coffered ceiling with gilt knots, three crystal chandeliers
    for u, v in box_cells():
        beam = u % 5 == 0 or v % 5 == 0
        r.set(u, v, H, 'gilded_blackstone' if u % 5 == 0 and v % 5 == 0 else 'dark_oak_planks' if beam else 'polished_blackstone_bricks')
        if beam and abs(v) < 15 and u < 30:
            r.set(u, v, H - 1, 'dark_oak_slab[type=top]')
    for u in (7, 15):
        x, z = r.xz(u, 0)
        hang(r.w, x, z, 12, 'vesper_grand_chandelier')
        d.emit(u, 0, 12, 'end_rod', 1, (1.2, 1.2, .4), .005, 16)
    # the upper gallery down both sides, with its balustrade and columns
    for s in (-1, 1):
        for u in range(1, 24):
            for v in (11, 12, 13, 14):
                r.set(u, s * v, 8, 'dark_oak_planks' if v > 11 else 'polished_blackstone')
            r.set(u, s * 11, 9, 'dark_oak_fence' if u % 6 else 'polished_blackstone_wall')
            r.set(u, s * 11, 7, 'dark_oak_stairs[facing=%s,half=top]' % ('R' if s > 0 else 'L'))
        for u in (6, 12, 18, 23):
            for y in range(1, 8):
                r.set(u, s * 11, y, 'chiseled_polished_blackstone' if y in (1, 7) else 'polished_blackstone_wall' if False else 'polished_blackstone')
            r.set(u, s * 11, 10, 'candle[candles=4,lit=true]')
            r.set(u, s * 10, 5, 'vesper_sconce[facing=%s]' % ('L' if s > 0 else 'R'))
        for u in (8, 14, 20):                                             # portraits and drapes of the gallery
            r.set(u, s * 14, 11, 'vesper_banner[facing=%s]' % ('L' if s > 0 else 'R'))
            r.set(u + 2, s * 14, 10, 'vesper_curtain[facing=%s]' % ('L' if s > 0 else 'R'))
            r.set(u - 2, s * 14, 10, 'vesper_curtain[facing=%s]' % ('L' if s > 0 else 'R'))
        r.set(22, s * 13, 9, 'vesper_upright_piano[facing=%s]' % ('L' if s > 0 else 'R')) if s > 0 else r.tall(22, s * 13, 9, 'vesper_grandfather_clock', 'R')
        r.tall(4, s * 14, 9, 'vesper_bookcase', 'L' if s > 0 else 'R')
        r.tall(16, s * 14, 9, 'vesper_bookcase', 'L' if s > 0 else 'R')
        r.set(9, s * 13, 9, 'vesper_armchair[facing=%s]' % ('L' if s > 0 else 'R'))
        r.set(11, s * 13, 9, 'vesper_tea_table[facing=%s]' % ('L' if s > 0 else 'R'))
    # the banquet: two long tables laid for a meal nobody eats, crimson runner between
    for u in range(3, 22):
        r.set(u, 0, 1, 'red_carpet')
        r.set(u, 1, 1, 'red_carpet')
        r.set(u, -1, 1, 'red_carpet')
    for s in (-1, 1):
        for u in range(7, 18):
            r.set(u, s * 6, 1, 'dark_oak_slab[type=top]')
            r.set(u, s * 6, 2, {0: 'red_candle[candles=3,lit=true]', 1: 'vesper_chalice', 2: 'air', 3: 'flower_pot'}[u % 4])
            if u % 2:
                for q, face in ((4, 'R'), (8, 'L')):
                    r.set(u, s * q, 1, 'vesper_armchair[facing=%s]' % (face if s > 0 else ('L' if face == 'R' else 'R')))
    # music, fire and mirrors under the galleries
    r.set(9, -13, 1, 'vesper_harpsichord[facing=R]')
    r.set(9, -12, 1, 'vesper_armchair[facing=L]')
    r.set(16, -13, 1, 'vesper_gramophone[facing=R]') if False else r.set(16, -13, 1, 'vesper_gramophone[facing=R]')
    for u in (8, 15):
        r.set(u, 14, 1, 'vesper_fireplace[facing=L,lit=true]')
        d.sound(u, 13, 1, 'block.fire.ambient', 80, .6)
        flames(d, u, 13.4 if False else 14, 2, 'smoke', 12)
        r.tall(u + 2, 14, 1, 'vesper_standing_mirror', 'L')
        r.set(u - 2, 14, 1, 'vesper_armchair[facing=F]')
    r.bed(3, 13, 1, 'vesper_coffin', 'F')
    r.tall(3, -14, 1, 'vesper_standing_coffin', 'R', ',occupied=false')
    # two fountains of the House: basins that never run dry
    for s in (-1, 1):
        cu, cv = 24, s * 10
        for du in range(-2, 3):
            for dv in range(-2, 3):
                ring = max(abs(du), abs(dv)) == 2
                r.set(cu + du, cv + dv, 0, 'polished_blackstone_bricks')
                r.set(cu + du, cv + dv, 1, 'polished_blackstone_brick_slab' if ring else 'blood[level=0]')
        for y in range(1, 6):
            r.set(cu, cv, y, 'polished_blackstone_wall' if y < 5 else 'red_nether_bricks')
        r.set(cu, cv, 6, 'vesper_chalice')
        for du, dv in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            d.emit(cu + du, cv + dv, 5.9, 'dripping_lava', 1, (.1, .1, 0), 0, 6)
        d.emit(cu, cv, 2.4, 'dust:a00818:1.4', 3, (1.2, 1.2, .3), 0, 8)
    # the dais: three steps of black marble up to the altar, candelabra, the Countess's chair
    for u in range(22, 30):
        for v in range(-7, 8):
            r.set(u, v, 1, 'polished_blackstone_brick_stairs[facing=F]' if u == 22 else 'polished_blackstone')
            if u >= 24 and abs(v) <= 5:
                r.set(u, v, 2, 'polished_blackstone_brick_stairs[facing=F]' if u == 24 else 'gilded_blackstone' if abs(v) == 5 else 'quartz_bricks')
    d.altar(25, 0, 3)
    for v in (-4, 4):
        r.set(25, v, 3, 'gothic_candelabra[facing=B]')
        r.set(28, v, 3, 'bloodfire_brazier[lit=true]')
        for y in range(3, 12):
            r.set(29, v + (2 if v > 0 else -2), y, 'vesper_pillar' if y < 11 else 'vesper_capital')
    d.manifest(28, 0, 3)
    d.lectern(3, 6, 1, 'vesper')
    d.dweller(12, 3, 1, 'npc_vesper_noble', 'host', 1.0, 0, 'L')
    d.dweller(10, -10, 1, 'npc_vesper_scholar', 'stroll', 1.0, 3, 'R')
    d.dweller(14, -12, 9, 'npc_vesper', 'stand', 1.0, 0, 'R')
    d.dweller(10, 0, 14, 'fiend_vampire_bat', 'fly', .9, 5)
    for u, v in ((8, 0), (14, -7), (18, 7)):
        d.emit(u, v, 7, 'dust:c0182f:0.8', 3, (5, 6, 5), 0, 9)
    for n, (u, pitch) in enumerate(((9, .7), (10, .9), (11, 1.05))):
        d.sound(u, -12, 2, 'block.note_block.guitar', 140 + n * 23, .5, pitch)
    d.react('approach', 25, 0, 4, 'dust:ff2040:1.3', 60, (3, 4, 2), sound='block.note_block.bell', pitch=.6)
    d.react('approach', 25, -4, 5, 'flame', 20, (.4, .4, .5), .02)
    d.react('approach', 25, 4, 5, 'flame', 20, (.4, .4, .5), .02)
    d.react('swear', 25, 0, 6, 'dust:ff1030:2.0', 200, (5, 6, 4), sound='block.bell.use', volume=2, pitch=.5)
    d.react('swear', 25, 0, 9, 'cherry_leaves', 90, (5, 7, 2))


# =========================================================================== Strigoi Brood: the warren

def strigoi(d):
    r = d.r
    rock = lambda u, v, y: pick(('gravemire', 'gravemire', 'catacomb_slate', 'deepslate', 'tuff', 'cobbled_deepslate'), u // 2, v // 2, y // 2, 3)

    def cave_top(u, v):
        """Ceiling of the cavern above (u, v); 0 where it is solid rock."""
        du, dv = (u - 16) / 15.5, v / 14.0
        e = du * du + dv * dv + (noise(u, v, 5, 11) - .5) * .7
        if u <= 6 and abs(v) <= 4 + (noise(u, v, 3, 2) > .6):
            e = min(e, .5)
        if e > 1.0 or u > 29 or abs(v) > 14:
            return 0
        return int(5 + 10 * math.sqrt(max(0, 1 - e)) + (noise(u, v, 3, 5) - .5) * 4)

    tops = {(u, v): cave_top(u, v) for u, v in box_cells()}
    for u, v in box_cells():
        ang = math.degrees(math.atan2(v, 27 - u))
        dist = math.hypot(27 - u, v)
        track = abs(((ang + 13) % 26) - 13) * math.pi / 180 * dist < 1.0 and dist > 7
        f = 'rooted_dirt' if track else 'catacomb_slate' if 7 < dist < 8.6 or 16 < dist < 17.4 else 'gravemire'
        r.set(u, v, 0, f)
        t = tops[u, v]
        if t == 0:
            near = max(tops.get((u + a, v + b), 0) for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2))
            for y in range(1, max(near + 3, 6) if near else 8):
                r.set(u, v, y, rock(u, v, y))
        else:
            near = max([t] + [tops.get((u + a, v + b), 0) for a in (-1, 0, 1) for b in (-1, 0, 1)])
            for y in range(t, near + 3):
                r.set(u, v, y, rock(u, v, y))
    for v in range(-15, 16):
        for y in range(1, 16):
            r.set(30, v, y, rock(30, v, y)) if y < 14 - abs(v) // 3 else None
    for u in range(0, 31):
        for v in (-15, 15):
            for y in range(1, 7 + int(noise(u, v, 4, 9) * 6)):
                r.set(u, v, y, rock(u, v, y))
    open_ = [(u, v) for (u, v), t in tops.items() if t]
    # black water, a bone causeway across it
    for u, v in open_:
        if abs(u - (11 + 2 * math.sin(v / 3.0))) < 1.8:
            if abs(v) <= 1:
                r.set(u, v, 0, 'bone_block[axis=U]')
            else:
                r.set(u, v, -1, 'mud')
                r.set(u, v, 0, 'water[level=0]')
                if h(u, v, 12) < .06:
                    r.set(u, v, 1, 'lily_pad')
                d.emit(u, v, 1.1, 'bubble_pop', 1, (.6, .6, 0), 0, 40) if h(u, v, 13) < .1 else None
    # ribs of the warren: arches of bone under the ceiling
    for u in (6, 15, 22):
        vs = [v for v in range(-14, 15) if tops.get((u, v), 0)]
        for v in vs:
            t = tops[u, v]
            r.set(u, v, t - 1, 'bone_block[axis=V]')
        for v in (min(vs) + 1, max(vs) - 1):
            for y in range(1, tops[u, v] - 1):
                r.set(u, v, y, 'bone_block[axis=y]')
    # burial niches in the walls, growth on the ceiling, litter on the floor
    for u, v in open_:
        edge = [(a, b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if tops.get((u + a, v + b), 0) == 0 and 1 <= u + a <= 29 and abs(v + b) <= 14]
        t = tops[u, v]
        k = h(u, v, 21)
        if edge and k < .34:
            a, b = edge[0]
            r.set(u + a, v + b, 2, 'air')
            r.set(u + a, v + b, 1, 'bone_block[axis=y]')
            r.set(u + a, v + b, 2, pick(('skeleton_skull', 'crypt_urn', 'candle[candles=2,lit=true]', 'skull_pile'), u, v, 2))
        if k > .965 and t > 6:
            r.set(u, v, t - 1, 'hanging_roots')
        elif k > .958 and t > 6:
            r.set(u, v, t - 1, 'cobweb')
        elif .90 < k <= .93 and t > 7:
            r.set(u, v, t - 1, 'pointed_dripstone[vertical_direction=down,thickness=tip]')
            d.emit(u, v, t - 2.1, 'dripping_water', 1, (.1, .1, 0), 0, 30)
        elif .885 < k <= .90:
            r.set(u, v, t, 'shroomlight')
        if 3 < u < 22 and abs(v) > 2 and abs(u - (11 + 2 * math.sin(v / 3.0))) > 2.5 and h(u, v, 22) < .07:
            r.set(u, v, 1, pick(('scattered_bones', 'skull_pile', 'bone_pile', 'brown_mushroom', 'ribcage[facing=L]', 'red_mushroom'), u, v, 5))
    for u, v, face in ((5, -8, 'R'), (8, 9, 'L'), (17, -11, 'F'), (19, 8, 'B')):
        r.bed(u, v, 1, 'strigoi_coffin', face)
    for u, v in ((4, 7), (13, -10), (19, 11), (20, -9)):
        r.set(u, v, 1, 'soul_campfire[lit=true]') if False else r.set(u, v, 1, 'bone_campfire')
        d.emit(u, v, 2, 'soul', 1, (.3, .3, .4), .02, 20)
    for u, v in ((9, -5), (18, 5), (25, -8), (25, 8)):
        r.set(u, v, 1, 'soul_soil') if False else None
        x, z = r.xz(u, v)
        hang(r.w, x, z, 5, 'soul_lantern[hanging=true]')
    # the maw: the altar sits between the jaws of something that was never a man
    for u in range(21, 30):
        for v in range(-8, 9):
            r.set(u, v, 1, 'deepslate_bricks' if u == 21 or abs(v) == 8 else 'catacomb_slate')
            for y in range(2, 14):
                if r.get(u, v, y):
                    r.set(u, v, y, 'air')
    for v in range(-8, 9):                                                # the black throat behind the fangs
        for y in range(1, 15):
            e = (v / 8.4) ** 2 + ((y - 4) / 10.0) ** 2
            if e <= 1.0:
                r.set(29, v, y, 'black_concrete')
            elif e <= 1.45:
                r.set(29, v, y, 'deepslate')
                r.set(28, v, y, 'catacomb_slate') if y > 6 else None
    for v in range(-8, 9):                                                # the brow, and the upper fangs hanging from it
        y = 12 - (v * v) // 14
        r.set(27, v, y, 'bone_block[axis=V]')
        r.set(27, v, y + 1, 'catacomb_slate')
        r.set(28, v, y, 'catacomb_slate')
        if v % 2 == 0:
            for k in range(1, {0: 2, 2: 2, 4: 5, 6: 3, 8: 2}[abs(v)]):
                r.set(27, v, y - k, 'bone_block[axis=y]')
    for s in (-1, 1):                                                     # two tusks rising from the floor
        for t in range(0, 17):
            a = t / 16.0
            v = s * int(round(9 + 2.5 * math.sin(a * math.pi) - 4 * a * a))
            y = 1 + int(round(9 * a))
            r.set(25, v, y, 'bone_block[axis=y]')
            r.set(25, v + s, y, 'bone_block[axis=y]') if a < .5 else None
        for dv in (2, 3):                                                 # two eyes far back in the dark
            r.set(29, s * dv, 7, 'ochre_froglight')
        d.emit(28, s * 3, 7, 'soul_fire_flame', 1, (.3, .3, .3), .005, 10)
    for v in (-6, -4, 4, 6):
        r.set(23, v, 1, 'bone_block[axis=y]')
        r.set(23, v, 2, 'end_rod[facing=up]')
    d.altar(24, 0, 2)
    d.manifest(27, 0, 2)
    r.set(24, -4, 2, 'skull_candles')
    r.set(24, 4, 2, 'skull_candles')
    d.lectern(3, -3, 1, 'strigoi')
    for u, v, y in ((14, -5, 8), (18, 3, 9), (10, 6, 7), (20, -2, 10), (8, -3, 6)):
        d.dweller(u, v, y, 'fiend_vampire_bat', 'fly', .8, 3.5)
    d.dweller(8, -7, 1, 'fiend_swamp_ghoul', 'crouch', .95, 0, 'R')
    d.dweller(19, 7, 1, 'fiend_ghoul', 'stroll', .9, 3, 'L')
    for u, v in ((9, 0), (18, 0)):
        d.emit(u, v, 5, 'ash', 14, (6, 8, 3), 0, 4)
    d.emit(14, 0, 9, 'spore_blossom_air', 6, (10, 10, 3), 0, 6)
    d.sound(14, 0, 4, 'ambient.cave', 260, .7)
    d.sound(11, 6, 1, 'block.pointed_dripstone.drip_water', 45, .8)
    d.react('approach', 20, 0, 6, 'poof', 40, (3, 5, 2), .05, sound='entity.bat.takeoff', volume=1.5, pitch=.6)
    d.react('approach', 24, 0, 8, 'soul', 30, (2, 4, 2), .04, sound='entity.zombie_villager.ambient', volume=.7, pitch=.4)
    d.react('swear', 24, 0, 5, 'soul_fire_flame', 150, (2, 5, 4), .08, sound='entity.bat.death', volume=1.5, pitch=.4)
    d.react('swear', 24, 0, 7, 'sculk_soul', 60, (3, 5, 4), .03)


# =========================================================================== Lilin Coven: the tower of drops

def lilin(d):
    r = d.r
    CU, R = 15, 14.3

    def rad(u, v):
        return math.hypot(u - CU, v)

    for u, v in box_cells():
        rr = rad(u, v)
        ang = math.degrees(math.atan2(v, u - CU))
        if rr > R + 1.2:
            r.set(u, v, 0, 'polished_blackstone')
            continue
        f = 'polished_blackstone'
        if rr < 1.6:
            f = 'crying_obsidian'
        elif 7.6 < rr < 8.6 or 12.4 < rr < 13.4:
            f = 'amethyst_block'
        elif 8.6 <= rr < 12.4:
            star = abs(((ang + 36) % 72) - 36) < 5
            f = 'waxed_cut_copper' if star else 'stripped_dark_oak_wood' if int(rr) % 2 else 'dark_oak_planks'
        elif rr < 7.6:
            f = 'polished_blackstone_bricks' if int(rr) % 2 else 'polished_blackstone'
        r.set(u, v, 0, f)
    # round walls: bookshelves in bays between violet windows, two ring galleries, a crooked roof
    for u in range(0, 31):
        for v in range(-15, 16):
            rr = rad(u, v)
            if not R - .5 < rr <= R + .8:
                continue
            ang = (math.degrees(math.atan2(v, u - CU)) + 360) % 360
            for y in range(1, 22):
                if (u <= 2 and abs(v) <= 4 and y <= arch_top(v, 4, 6, 4)):
                    continue
                m = ang % 30
                if y in (1, 8, 15, 21):
                    b = 'stripped_dark_oak_log[axis=y]' if m < 6 else 'polished_blackstone_bricks'
                elif m < 6:
                    b = 'stripped_dark_oak_log[axis=y]'
                elif 13 <= m <= 23 and 10 <= y <= 19 and y not in (15,):
                    b = 'lilin_stained_glass'
                elif y < 8 or y > 8:
                    b = 'bone_block[axis=y]' if 26 <= m or m < 9 else 'bookshelf'
                r.set(u, v, y, b)
                if b == 'lilin_stained_glass':
                    ou, ov = CU + (u - CU) * (rr + 1.1) / rr, v * (rr + 1.1) / rr
                    r.set(round(ou), round(ov), y, 'pearlescent_froglight' if y % 3 == 0 else 'deepslate_tiles')
    for u, v in box_cells():
        rr = rad(u, v)
        for y in (8, 15):
            if R - 3 < rr <= R - .5 and not (u < 4 and abs(v) < 6):
                r.set(u, v, y, 'dark_oak_planks' if rr > R - 2.2 else 'dark_oak_slab[type=top]')
                if rr <= R - 2.2:
                    r.set(u, v, y + 1, 'iron_bars')
        if rr <= R + .8:                                                  # witch-hat roof, crooked toward the back
            lean = max(0, R - math.hypot(u - CU - 2 * (1 - rr / R), v))
            top = 21 + int(lean * .85)
            prev = 21 + int(max(0, R - math.hypot(u - CU - 2 * (1 - rr / R), v) - 1.2) * .85)
            for y in range(min(prev + 1, top), top + 1):
                r.set(u, v, y, 'crimson_hyphae' if False else 'waxed_weathered_cut_copper' if y % 4 == 0 else 'mangrove_planks' if False else 'deepslate_tiles')
    for k in range(8):
        a = math.radians(k * 45 + 22)
        u, v = round(CU + 12.6 * math.cos(a)), round(12.6 * math.sin(a))
        if u < 6 and abs(v) < 7:
            continue
        r.set(u, v, 9, 'purple_candle[candles=4,lit=true]')
        r.set(u, v, 16, 'lilin_lantern[hanging=false]')
    # the pool of blood round the circle, crossed by two bridges
    for u, v in box_cells():
        rr = rad(u, v)
        if 4.4 < rr < 6.8:
            if abs(v) <= 1:
                r.set(u, v, 0, 'waxed_cut_copper')
            else:
                r.set(u, v, -1, 'obsidian')
                r.set(u, v, 0, 'blood[level=0]')
    for k in range(6):
        a = math.radians(k * 60 + 30)
        u, v = round(CU + 3.6 * math.cos(a)), round(3.6 * math.sin(a))
        r.set(u, v, 1, 'purple_candle[candles=%d,lit=true]' % (2 + k % 3))
    r.set(CU, 0, 1, 'hemomancy_table')
    d.emit(CU, 0, 2.2, 'witch', 4, (.6, .6, .5), .02, 4)
    d.emit(CU, 0, 3, 'enchant', 10, (.5, .5, .5), 1.2, 4)
    # the orrery of drops: an amethyst ring hung on chains, turning with particles
    for u, v in box_cells():
        rr = rad(u, v)
        if 5.6 <= rr < 6.7:
            r.set(u, v, 13, 'amethyst_block' if (u + v) % 3 else 'crying_obsidian')
    for k in range(6):
        a = math.radians(k * 60 + 30)
        u, v = round(CU + 6.1 * math.cos(a)), round(6.1 * math.sin(a))
        x, z = r.xz(u, v)
        y = 14
        while not r.w.has(x, y, z) and y < 40:
            r.w.set(x, y, z, 'iron_chain')
            y += 1
        r.set(u, v, 12, 'iron_chain')
        r.set(u, v, 11, 'amethyst_cluster[facing=down]')
    d.emit(CU, 0, 13, 'orbit:dripping_obsidian_tear:6', 6, (0, 0, 0), .06, 3)
    # the workshop of the coven around the wall
    ring = ['water_cauldron[level=3]', 'library_alchemist_shelf[facing=%s]', 'brewing_stand', 'blood_cauldron', 'library_scroll_rack[facing=%s]',
            'mirror_monolith[facing=%s]', 'crypt_urn', 'amethyst_cluster[facing=up]', 'potted_crimson_fungus', 'druids_cauldron']
    for k in range(20):
        a = math.radians(k * 18 + 9)
        u, v = round(CU + 11.8 * math.cos(a)), round(11.8 * math.sin(a))
        if u < 7 and abs(v) < 8 or u > 21 and abs(v) < 7:
            continue
        face = 'B' if math.cos(a) > .7 else 'F' if math.cos(a) < -.7 else 'L' if v > 0 else 'R'
        item = ring[k % len(ring)]
        if '%s' in item:
            item = item % face
        if item == 'brewing_stand':
            r.set(u, v, 1, 'polished_blackstone')
            r.set(u, v, 2, 'brewing_stand')
        else:
            r.set(u, v, 1, item)
            if 'cauldron' in item:
                d.emit(u, v, 2, 'witch', 1, (.2, .2, .1), 0, 9)
    for u, v in ((8, -8), (8, 8), (21, -9), (21, 9)):
        x, z = r.xz(u, v)
        hang(r.w, x, z, 6, 'soul_lantern[hanging=true]')
    for u, v in ((11, -10), (18, 11), (6, 9), (23, -8)):                  # herbs drying overhead
        x, z = r.xz(u, v)
        hang(r.w, x, z, 6, 'garlic_braid[facing=north]')
    for u in range(22, 29):
        for v in range(-5, 6):
            if rad(u, v) < R - .6:
                r.set(u, v, 1, 'dark_oak_stairs[facing=F]' if u == 22 else 'obsidian')
    d.altar(23, 0, 2)
    d.manifest(26, 0, 2)
    for v in (-3, 3):
        r.set(23, v, 2, 'purple_candle[candles=4,lit=true]')
        r.set(25, v + (1 if v > 0 else -1), 2, 'crying_obsidian')
        r.set(25, v + (1 if v > 0 else -1), 3, 'amethyst_cluster[facing=up]')
    d.lectern(4, 6, 1, 'lilin')
    d.dweller(13, -9, 1, 'fiend_mist_weaver', 'stroll', .85, 2.5, 'R')
    d.dweller(18, 9, 1, 'npc_thorns_alchemist', 'work', 1.0, 0, 'L')
    d.dweller(10, 4, 11, 'fiend_tear_moth', 'fly', .7, 4)
    d.dweller(19, -5, 10, 'fiend_lantern_moth', 'fly', .7, 3)
    d.emit(CU, 0, 9, 'dust:8a3ff0:0.9', 5, (10, 10, 6), 0, 6)
    d.sound(CU, 0, 3, 'block.amethyst_block.chime', 55, .8, .7)
    d.sound(CU, 6, 1, 'block.brewing_stand.brew', 130, .6)
    d.react('approach', 23, 0, 4, 'enchant', 120, (3, 4, 3), 1.5, sound='block.amethyst_cluster.break', pitch=.5)
    d.react('approach', CU, 0, 3, 'witch', 60, (6, 6, 2), .05, sound='entity.evoker.prepare_summon', volume=.6, pitch=1.3)
    d.react('swear', 23, 0, 4, 'witch', 120, (3, 4, 3), .06, sound='entity.evoker.cast_spell', volume=1.5, pitch=.7)
    d.react('swear', CU, 0, 8, 'dust:b76bff:2.0', 200, (11, 11, 7))


# =========================================================================== Draugr Host: the barrow muster

def draugr(d):
    r = d.r
    for u, v in box_cells():
        crack = abs(v) == 5 and 3 < u < 20
        f = ('ember_magma' if crack else 'polished_deepslate' if abs(v) <= 2 else 'chiseled_deepslate' if abs(v) in (3, 4) and u % 4 == 0
             else 'deepslate_bricks' if u % 7 == 1 else 'deepslate_tiles')
        r.set(u, v, 0, f)
        if crack and 3 < u < 21:
            d.emit(u, v, 1.1, 'smoke', 1, (.3, .3, 0), .01, 60) if h(u, v, 4) < .5 else None
    stone = lambda u, v, y: pick(('deepslate_bricks', 'deepslate_bricks', 'cracked_deepslate_bricks', 'tuff_bricks'), u, v, y)
    for u in range(0, 31):
        for v in (-15, 15):
            for y in range(1, 13):
                r.set(u, v, y, stone(u, v, y))
    for v in range(-15, 16):
        for y in range(1, 24):
            if y <= 12 + int(math.sqrt(max(0, 225 - v * v)) * .7):
                r.set(30, v, y, stone(30, v, y))
    # a low barrel vault carried by squat round arches and fat piers
    top = lambda v: 11 + int(round(math.sqrt(max(0, 225 - v * v)) * .72))
    for u in range(1, 30):
        rib = u % 7 == 1
        for v in range(-14, 15):
            y1 = top(v)
            y0 = min(y1, top(min(15, abs(v) + 1)) + 1)
            for y in range(y0, y1 + 1):
                r.set(u, v, y, 'polished_deepslate' if rib else 'deepslate_tiles')
            if rib:
                r.set(u, v, y0 - 1, 'chiseled_deepslate' if v % 4 == 0 else 'polished_deepslate')
        if rib:
            for s in (-1, 1):
                for v in (13, 14):
                    for y in range(1, top(v)):
                        r.set(u, s * v, y, 'polished_deepslate' if y < 11 else 'chiseled_deepslate')
                for y in range(1, top(12) - 1):
                    r.set(u, s * 12, y, 'tuff_brick_wall' if 2 < y < 8 else 'polished_tuff')
    # the regiment: ranks of the dead standing to attention in their open boxes
    for s in (-1, 1):
        face = 'L' if s > 0 else 'R'
        for u in (4, 6, 10, 12, 17, 19):
            r.tall(u, s * 13, 1, 'draugr_standing_coffin', face, ',occupied=true' if h(u, s) < .7 else ',occupied=false')
        for u in (3, 11, 18):
            r.set(u, s * 14, 7, 'draugr_banner[facing=%s]' % face)
        r.set(5, s * 10, 1, 'weapon_rack[facing=%s]' % face)
        r.set(18, s * 10, 1, 'weapon_rack[facing=%s]' % face)
        for u in (5, 12, 19):
            r.set(u, s * 8, 1, 'polished_deepslate')
            r.set(u, s * 8, 2, 'soul_campfire[lit=true]')
            d.emit(u, s * 8, 3, 'soul', 1, (.2, .2, .5), .02, 18)
        for u in (9, 16):
            x, z = r.xz(u, s * 6)
            hang(r.w, x, z, 7, 'soul_lantern[hanging=true]')
        r.bed(14, s * 11, 1, 'draugr_coffin', 'F')
    for u, v in ((6, 9), (13, -9), (18, 7)):
        r.set(u, v, 1, 'skull_pile')
    # the ziggurat of the barrow lord, three tiers
    for i, (u0, hw) in enumerate(((21, 9), (23, 7), (25, 5))):
        for u in range(u0, 30):
            for v in range(-hw, hw + 1):
                r.set(u, v, i + 1, 'deepslate_brick_stairs[facing=F]' if u == u0 else 'chiseled_deepslate' if abs(v) == hw else 'polished_deepslate')
    d.altar(26, 0, 4)
    d.manifest(27, 0, 4)
    for v in (-4, 4):
        r.set(26, v, 4, 'soul_campfire[lit=true]')
        r.set(23, v + (2 if v > 0 else -2), 3, 'skull_candles')
    # the sword that was driven into the floor of the world and never drawn
    for v in range(-7, 8):                                                 # the niche that lights the blade from behind
        for y in range(4, 24):
            e = (v / 6.6) ** 2 + ((y - 13) / 10.5) ** 2
            if e <= 1.0:
                r.set(29, v, y, 'cyan_terracotta' if e > .6 else 'light_blue_terracotta' if e > .22 else 'light_blue_concrete')
            elif e <= 1.35:
                r.set(29, v, y, 'verdant_froglight' if (v + y) % 3 == 0 else 'polished_deepslate')
    for s in (-1, 1):                                                      # war banners of the Host, down the piers
        for u in (8, 15):
            for y in range(3, 11):
                r.set(u, s * 11, y, 'red_wool' if y not in (3, 10) else 'gold_block')

    def blade(v, y, b):
        r.set(28, v, y, b)

    for y in range(4, 17):                                                 # the blade, point down in the barrow floor
        half = 0 if y < 6 else 1
        for v in range(-half, half + 1):
            blade(v, y, 'iron_block' if v == 0 else 'quartz_block')
    for v in range(-5, 6):                                                 # the crossguard and its curled ends
        blade(v, 17, 'gold_block')
    for s in (-1, 1):
        blade(s * 5, 16, 'gold_block')
        blade(s * 2, 16, 'gold_block')
    for y in range(18, 22):
        blade(0, y, 'brown_terracotta' if y % 2 else 'stripped_dark_oak_wood')
    for v in (-1, 0, 1):
        blade(v, 22, 'gold_block')
    blade(0, 23, 'gold_block')
    blade(0, 22, 'redstone_block')
    d.lectern(3, 7, 1, 'draugr')
    for u, v in ((8, -4), (8, 4), (15, -4), (15, 4)):
        d.dweller(u, v, 1, 'minion_grave_thrall', 'muster', 1.0, 0, 'R' if v < 0 else 'L')
    d.dweller(20, -10, 1, 'minion_draugr_archer', 'muster', 1.0, 0, 'B')
    d.dweller(20, 10, 1, 'minion_draugr_archer', 'muster', 1.0, 0, 'B')
    d.emit(14, 0, 6, 'white_ash', 20, (10, 12, 5), 0, 4)
    d.sound(14, 0, 3, 'ambient.soul_sand_valley.mood', 200, .8)
    d.sound(10, 0, 1, 'block.chain.step', 90, .7, .6)
    d.react('approach', 26, 0, 6, 'soul', 40, (2, 5, 2), .05, sound='entity.skeleton.ambient', volume=1.2, pitch=.5)
    d.react('approach', 10, 0, 2, 'soul_fire_flame', 40, (10, 4, .3), .02, sound='item.armor.equip_iron', volume=1.5, pitch=.5)
    d.react('swear', 26, 0, 8, 'soul_fire_flame', 200, (3, 7, 5), .08, sound='entity.wither.ambient', volume=.8, pitch=.6)
    d.react('swear', 10, 0, 3, 'soul', 80, (10, 12, 2), .06, sound='event.raid.horn', volume=30, pitch=.7)
