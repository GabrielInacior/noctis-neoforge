"""The werewolf wing: the Frostfang glacier camp, the Moonhowl circle under the open sky, the Bloodmaw pit,
the Thornhide living grove, and the mead hall of Bjornheim at its far end."""
import math

from hall_core import hang, arch_top
from hall_lib import h, pick, noise


def box_cells():
    for u in range(1, 31):
        for v in range(-15, 16):
            yield u, v


def cliffs(d, block, lo, hi, seed, thick=2):
    """Ragged natural walls around the three closed sides of a domain."""
    r = d.r
    for u in range(0, 33):
        for v in range(-17, 18):
            out = max(abs(v) - 15, u - 30)                               # 0 on the boundary
            inner = max(abs(v) - (15 - thick) - int(noise(u, v, 3, seed) * 2.4), u - (30 - thick) - int(noise(u, v, 3, seed + 1) * 2.4))
            if inner < 0 or out > 0 or (u == 0):
                continue
            top = lo + int(noise(u, v, 4, seed + 2) * (hi - lo)) - (0 if out == 0 else 3)
            for y in range(1, max(2, top)):
                r.set(u, v, y, block(u, v, y, top))


def tree(d, u, v, y, height, log, leaf, snow=False):
    r = d.r
    for k in range(height):
        r.set(u, v, y + k, f'{log}[axis=y]')
    for k in range(2, height + 2):
        rad = max(0, min(3, (height + 2 - k) // 2 + (1 if k % 2 == 0 else 0)))
        for du in range(-rad, rad + 1):
            for dv in range(-rad, rad + 1):
                if du * du + dv * dv <= rad * rad + 1 and not r.has(u + du, v + dv, y + k) and abs(v + dv) <= 15 and 1 <= u + du <= 30:
                    r.set(u + du, v + dv, y + k, leaf)
    r.set(u, v, y + height + 2, leaf)
    r.set(u, v, y + height + 1, leaf) if not r.has(u, v, y + height + 1) else None


# =========================================================================== Frostfang: the camp on the glacier

def frost(d):
    r = d.r
    for u, v in box_cells():
        n = noise(u, v, 4, 31)
        f = 'blue_ice' if n > .72 else 'packed_ice' if n > .58 else 'snow_block'
        if math.hypot(u - 14, v - 7) < 4.6:
            f = 'blue_ice' if h(u, v) < .7 else 'ice'
        r.set(u, v, 0, f)
        if f == 'snow_block' and h(u, v, 3) < .2 and abs(v) > 2:
            r.set(u, v, 1, 'snow[layers=%d]' % (1 + int(h(u, v, 4) * 3)))
    cliffs(d, lambda u, v, y, top: 'snow_block' if y >= top - 1 else pick(('packed_ice', 'packed_ice', 'blue_ice', 'stone', 'stone', 'calcite'), u // 2, v // 2, y // 3), 9, 21, 41)
    for u, v in box_cells():                                              # icicles from the overhangs
        for y in range(6, 18):
            if not r.has(u, v, y) and r.has(u, v, y + 1) and h(u, v, y, 8) < .25:
                r.set(u, v, y, 'ice_stalactite' if h(u, v, y) < .6 else 'pointed_dripstone[vertical_direction=down,thickness=tip]')
    # a frozen fall down the back wall
    for v in (-10, -9, -8, 9, 10):
        for y in range(1, 17 - abs(v) % 3):
            r.set(29, v, y, 'blue_ice' if (y + v) % 4 else 'packed_ice')
        r.set(28, v, 1, 'ice')
        d.emit(28, v, 8, 'snowflake', 2, (.5, .5, 6), .01, 8)
    # the A-frame lodge on the left, open to the camp
    for u in range(5, 19):
        for v in range(-14, -4):
            r.set(u, v, 0, 'spruce_planks')
        for k in range(6):
            for side, face in ((-14 + k, 'R'), (-4 - k, 'L')):
                r.set(u, side, 1 + k * 1 + (0), 'dark_oak_stairs[facing=%s]' % face) if False else None
                r.set(u, side, 2 + k, 'dark_oak_stairs[facing=%s]' % face)
                r.set(u, side, 1 + k, 'dark_oak_planks')
        r.set(u, -9, 8, 'spruce_log[axis=U]')
        r.set(u, -10, 7, 'dark_oak_planks')
        r.set(u, -8, 7, 'dark_oak_planks')
    for u in (5, 18):
        for k in range(6):
            r.set(u, -14 + k, 1 + k, 'stripped_spruce_log[axis=y]')
            r.set(u, -4 - k, 1 + k, 'stripped_spruce_log[axis=y]')
    for v in range(-13, -5):                                              # gable of the far end
        for y in range(1, 9 - abs(v + 9)):
            r.set(18, v, y, 'spruce_planks')
    for u in range(5, 19):                                                # clear the doorway side of the lodge floor
        for y in range(1, 4):
            for v in (-7, -6):
                if y < 3 and r.get(u, v, y) and 'planks' in r.get(u, v, y) and u != 18:
                    r.set(u, v, y, 'air')
    r.set(11, -9, 1, 'frost_hearth[facing=R,lit=true]')
    d.emit(11, -9, 2, 'campfire_cosy_smoke', 1, (.2, .2, 0), 0, 16)
    d.sound(11, -9, 1, 'block.campfire.crackle', 30, .8)
    for u, v, b in ((8, -12, 'frost_fur_pallet[facing=F]'), (14, -12, 'frost_fur_pallet[facing=F]'), (16, -11, 'frost_trunk[facing=R]'),
                    (9, -9, 'frost_stew_cauldron[facing=R,lit=true]'), (7, -12, 'frost_wares[facing=R]'), (16, -8, 'frost_hutch[facing=R]')):
        if r.get(u, v, 1) is None or 'planks' not in (r.get(u, v, 1) or ''):
            r.set(u, v, 1, b)
    x, z = r.xz(11, -9)
    hang(r.w, x, z, 5, 'soul_lantern[hanging=true]')
    for u, v, b in ((8, 11, 'frost_drying_rack[facing=L]'), (11, 12, 'frost_pelt_rack[facing=L]'), (20, -9, 'frost_pelt_rack[facing=R]'),
                    (6, 10, 'frost_hide_tent[facing=B]'), (20, 9, 'frost_hide_tent[facing=L]'), (7, 4, 'frost_wares[facing=B]')):
        r.set(u, v, 1, b)
    r.tall(4, -5, 1, 'frost_totem_pole', 'B')
    r.tall(21, 6, 1, 'frost_wolf_statue', 'B')
    r.tall(21, -6, 1, 'frost_wolf_statue', 'B')
    for u, v, hh in ((6, 12, 6), (18, 11, 8), (24, 11, 6), (23, -11, 7), (4, -13, 5)):
        tree(d, u, v, 1, hh, 'spruce_log', 'spruce_leaves')
    for u, v in ((9, 6), (12, 4), (17, -3), (7, -2), (16, 9)):
        r.set(u, v, 1, 'rime_crystal[facing=up]')
    for u, v in ((5, 6), (16, 5)):
        r.set(u, v, 1, 'spruce_fence')
        r.set(u, v, 2, 'spruce_fence')
        r.set(u, v, 3, 'soul_lantern[hanging=false]')
    # the altar between the two fangs of the winter
    for u in range(22, 29):
        for v in range(-6, 7):
            r.set(u, v, 1, 'packed_ice' if u > 22 else 'blue_ice')
    d.altar(24, 0, 2)
    d.manifest(27, 0, 2)
    for s in (-1, 1):
        for t in range(0, 41):
            a = t / 40.0 * math.pi * .52
            v = s * (10 - 8 * (1 - math.cos(a)) * 1.0)
            y = 1 + 15 * math.sin(a)
            thick = 2 if t < 16 else 1 if t < 32 else 0
            for dv in range(-thick // 1, thick + 1):
                for du in range(-(thick > 1), (thick > 1) + 1):
                    r.set(26 + du, int(round(v)) + dv, int(round(y)), 'blue_ice' if (t // 4) % 3 else 'white_concrete')
                    if thick:
                        r.set(26 + du, int(round(v)) + dv, int(round(y)) - 1, 'packed_ice') if t > 0 else None
        r.set(23, s * 4, 2, 'moonfire_brazier[lit=true]')
    d.lectern(3, 4, 1, 'frost')
    d.dweller(10, -7, 1, 'npc_frostfang_smith', 'work', 1.0, 0, 'F')
    d.dweller(13, 2, 1, 'minion_frost_wolf', 'stroll', 1.0, 4, 'F')
    d.dweller(18, -4, 1, 'minion_frost_wolf', 'sit', 1.0, 0, 'B')
    d.dweller(14, 7, 1, 'minion_frost_wolf', 'stroll', .85, 3, 'L')
    d.emit(14, 0, 12, 'snowflake', 22, (12, 13, 3), .02, 3)
    d.emit(20, 0, 7, 'white_ash', 10, (8, 12, 4), 0, 5)
    d.sound(14, 0, 8, 'item.elytra.flying', 190, .12, .6)
    d.sound(24, 0, 2, 'block.powder_snow.step', 100, .8)
    d.react('approach', 24, 0, 5, 'snowflake', 160, (3, 6, 3), .15, sound='entity.wolf.howl' if False else 'noctis:art.howl', volume=1.5, pitch=.5)
    d.react('approach', 24, 0, 2, 'cloud', 30, (3, 6, .2), .03, sound='block.glass.break', volume=.6, pitch=.5)
    d.react('swear', 24, 0, 7, 'snowflake', 400, (5, 9, 5), .35, sound='entity.player.hurt_freeze', volume=1.5, pitch=.5)
    d.react('swear', 24, 0, 3, 'end_rod', 100, (4, 6, 2), .1, sound='noctis:art.howl', volume=3, pitch=.4)


# =========================================================================== Moonhowl: the circle under the moon

def moonhowl(d):
    r = d.r
    for u, v in box_cells():
        n = noise(u, v, 4, 51)
        f = 'moss_block' if n > .62 else 'pale_moss_block' if n < .34 else 'grass_block'
        rr = math.hypot(u - 14, v)
        if 4.4 <= rr < 5.6:
            f = 'calcite'
        r.set(u, v, 0, f)
    cliffs(d, lambda u, v, y, top: 'moss_block' if y >= top - 1 else pick(('stone', 'mossy_cobblestone', 'tuff', 'stone', 'andesite'), u // 2, v, y // 2), 3, 8, 61, 1)
    # the mirror pool and the stepping path across it
    for u, v in box_cells():
        rr = math.hypot(u - 14, v)
        if rr < 4.4:
            if abs(v) <= 1:
                r.set(u, v, 0, 'calcite' if (u + v) % 2 else 'diorite')
            else:
                r.set(u, v, -1, 'black_concrete')
                r.set(u, v, 0, 'water[level=0]')
                if h(u, v, 2) < .08:
                    r.set(u, v, 1, 'lily_pad')
    d.emit(14, 0, 1.2, 'end_rod', 1, (3, 3, 0), .002, 9)
    # nine standing stones, each a different height, a howl carved in the tallest
    for k in range(10):
        a = math.radians(k * 36 + 18)
        u, v = round(14 + 9.4 * math.cos(a)), round(9.4 * math.sin(a))
        if u < 6 and abs(v) < 5 or u >= 20 and abs(v) < 8:
            continue
        hh = 5 + (k * 7) % 5
        for y in range(1, hh):
            b = pick(('stone', 'andesite', 'tuff', 'mossy_cobblestone'), k, y)
            r.set(u, v, y, b)
            if y < hh - 2:
                r.set(u + (1 if u < 14 else -1) * 0, v + (1 if v <= 0 else -1), y, b)
        r.set(u, v, hh, 'howl_stone' if k % 3 == 0 else 'moon_crystal_block' if False else 'chiseled_tuff')
        d.emit(u, v, hh + .6, 'glow', 1, (.6, .6, .6), 0, 18)
    for u, v, hh in ((4, -11, 7), (9, -12, 9), (20, -12, 8), (25, -10, 10), (5, 11, 8), (11, 12, 7), (21, 12, 9), (26, 9, 7), (3, 8, 5)):
        tree(d, u, v, 1, hh, 'pale_oak_log', 'pale_oak_leaves' if (u + v) % 2 else 'birch_leaves')
    for u, v in box_cells():
        if 1 < u < 28 and abs(v) < 13 and not r.has(u, v, 1) and r.get(u, v, 0) and ('moss' in r.get(u, v, 0) or 'grass' in r.get(u, v, 0)):
            k = h(u, v, 77)
            if k < .3 and abs(v) > 2:
                r.set(u, v, 1, pick(('short_grass', 'short_grass', 'azure_bluet', 'white_tulip', 'lily_of_the_valley', 'fern', 'oxeye_daisy'), u, v, 6))
            elif k > .985:
                r.set(u, v, 1, 'ghost_bloom')
    # bedrolls of the pack round a fire, drums for the howl
    r.set(6, -7, 1, 'campfire[lit=true]')
    d.emit(6, -7, 2, 'campfire_cosy_smoke', 1, (.2, .2, 0), 0, 18)
    d.sound(6, -7, 1, 'block.campfire.crackle', 35, .7)
    for u, v, b in ((5, -9, 'white_carpet'), (6, -9, 'light_gray_carpet'), (8, -8, 'white_carpet'), (8, -7, 'light_gray_carpet'),
                    (4, -7, 'white_carpet'), (4, -6, 'light_gray_carpet')):
        r.set(u, v, 1, b)
    for u, v in ((8, -5), (4, -4)):
        r.set(u, v, 1, 'stripped_birch_log[axis=U]')
    r.set(6, 7, 1, 'hide_drum')
    r.set(8, 8, 1, 'hide_drum')
    r.set(5, 9, 1, 'frost_rune_stone[facing=B]') if False else r.set(5, 9, 1, 'howl_stone')
    # the moon gate: a ring of pale stone with the whole moon set in it
    for v in range(-12, 13):
        for y in range(1, 27):
            rr = math.hypot(v, y - 13)
            if 9.4 <= rr <= 11.4:
                r.set(29, v, y, 'calcite' if rr < 10.6 else 'polished_diorite')
                r.set(28, v, y, 'diorite_wall') if 10.2 < rr < 10.9 and y % 3 == 0 and False else None
            elif rr < 7.6:
                crater = noise(v, y, 3, 9)
                r.set(29, v, y, 'pearlescent_froglight' if crater < .56 else 'white_concrete' if crater < .72 else 'calcite')
            elif rr < 9.4 and y <= 3:
                r.set(29, v, y, 'calcite')
            if y <= 4 and rr > 9.4 and abs(v) <= 9:
                r.set(29, v, y, 'calcite')
    for k in range(8):                                                    # the eight phases hold the disc in the ring
        a = math.radians(k * 45 + 22.5)
        for t in (7.6, 8.4, 9.0):
            r.set(29, round(t * math.cos(a)), round(13 + t * math.sin(a)), 'iron_bars' if False else 'calcite')
    d.emit(27, 0, 13, 'end_rod', 3, (.5, 8, 8), .004, 6)
    for u in range(22, 28):
        for v in range(-5, 6):
            r.set(u, v, 1, 'stone_brick_stairs[facing=F]' if u == 22 else 'calcite' if abs(v) < 5 else 'mossy_stone_bricks')
            for y in range(2, 5):
                if r.get(u, v, y):
                    r.set(u, v, y, 'air')
    d.altar(23, 0, 2)
    d.manifest(26, 0, 2)
    for v in (-4, 4):
        r.set(23, v, 2, 'moon_crystal_block')
        r.set(23, v, 3, 'moon_crystal[facing=up]')
        r.set(27, v, 2, 'moonfire_brazier[lit=true]')
    d.lectern(3, 4, 1, 'moonhowl')
    for i, (u, v) in enumerate(((21, 0), (14, 7), (7, 0), (14, -7))):
        d.dweller(u, v, 1, 'minion_spirit_wolf', 'circle:14:0:7', .95, 7)
    d.dweller(8, -9, 1, 'npc_frostfang_scholar', 'sit', 1.0, 0, 'R')
    d.emit(14, 0, 4, 'firefly', 6, (12, 12, 3), 0, 6)
    d.emit(20, 0, 9, 'dust:dfe6ff:0.7', 4, (8, 11, 6), 0, 7)
    d.sound(14, 0, 3, 'noctis:art.howl', 280, .7, .5)
    d.sound(14, 0, 1, 'ambient.underwater.loop.additions.rare', 200, .3, 1.4)
    d.react('approach', 27, 0, 13, 'end_rod', 120, (1, 9, 9), .03, sound='block.bell.resonate', volume=1.2, pitch=1.4)
    d.react('approach', 23, 0, 4, 'dust:ffffff:1.2', 60, (2, 3, 4), sound='noctis:art.howl', volume=2, pitch=.45)
    d.react('swear', 23, 0, 9, 'end_rod', 250, (2, 3, 9), .12, sound='block.beacon.activate', volume=1.5, pitch=1.2)
    d.react('swear', 14, 0, 2, 'glow', 150, (10, 12, 1), .05, sound='noctis:art.howl', volume=3, pitch=.6)


# =========================================================================== Bloodmaw: the pit

def bloodmaw(d):
    r = d.r
    for u, v in box_cells():
        n = noise(u, v, 4, 71)
        r.set(u, v, 0, 'red_sand' if n > .55 else 'coarse_dirt' if n > .38 else 'terracotta' if n > .25 else 'red_sandstone')
    cliffs(d, lambda u, v, y, top: ('terracotta', 'red_terracotta', 'orange_terracotta', 'brown_terracotta', 'red_sandstone', 'red_terracotta', 'granite')[(y + int(noise(u, v, 6, 5) * 3)) % 7], 8, 19, 81)
    # the pit: two steps down, ringed with sharpened stakes, stairs on the near side
    CU = 13

    def pit(u, v):
        return max(abs(u - CU), abs(v)) + min(abs(u - CU), abs(v)) * .42

    for u, v in box_cells():
        p = pit(u, v)
        if p < 6.6:
            for y in range(-2, 1):
                r.set(u, v, y, 'air')
            r.set(u, v, -3, 'netherrack' if h(u, v, 5) < .15 else 'coarse_dirt' if h(u, v, 6) < .5 else 'red_sand')
            r.set(u, v, -4, 'red_sandstone')
        elif p < 8:
            for y in range(-3, 1):
                r.set(u, v, y, 'red_nether_bricks' if y == 0 else 'red_terracotta')
            if p >= 7 and (u + v) % 2 == 0 and abs(v) > 2 and u < 19:
                r.set(u, v, 1, 'sharpened_stake')
    for v in (-1, 0, 1):                                                  # the stair into the pit
        for k in range(3):
            r.set(CU - 6 + k, v, -k, 'red_sandstone_stairs[facing=B]')
            for y in range(-3, -k):
                r.set(CU - 6 + k, v, y, 'red_sandstone')
            for y in range(-k + 1, 2):
                r.set(CU - 6 + k, v, y, 'air')
        r.set(CU - 7, v, 1, 'air')
    for u, v, b in ((11, -3, 'scattered_bones'), (15, 3, 'skull_pile'), (13, 4, 'bone_pile'), (16, -2, 'blood_splatter'), (10, 2, 'blood_splatter'),
                    (14, 0, 'blood_pool'), (12, -4, 'ribcage[facing=R]'), (17, 1, 'bone_pile')):
        r.set(u, v, -2, b)
    d.emit(13, 0, -1, 'ash', 14, (5, 5, 2), 0, 4)
    # the rim: hooks on a gallows frame, cages, trophies, drums, hide awnings, fires
    for s in (-1, 1):
        for u in (6, 13, 20):
            for y in range(1, 9):
                r.set(u, s * 9, y, 'stripped_dark_oak_log[axis=y]')
        for u in range(6, 21):
            r.set(u, s * 9, 9, 'dark_oak_log[axis=U]')
        for u in (8, 11, 15, 18):
            r.set(u, s * 9, 8, 'iron_chain')
            r.set(u, s * 9, 7, 'iron_chain')
            r.set(u, s * 9, 6, 'meat_hook[facing=%s]' % ('L' if s > 0 else 'R'))
        for u in (6, 13, 20):
            r.set(u, s * 8, 4, 'wall_torch[facing=%s]' % ('L' if s > 0 else 'R'))
        for u in range(7, 13):                                            # awning of raw hides
            for v in (10, 11, 12, 13):
                r.set(u, s * v, 5 + (13 - v) // 2, 'brown_wool' if (u + v) % 3 else 'hide_patchwork')
        for u in (7, 12):
            for y in range(1, 6):
                r.set(u, s * 12, y, 'dark_oak_fence')
    for u, v, b in ((8, 12, 'torture_rack[facing=L]'), (10, 12, 'ashen_bone_table[facing=L]'), (11, 12, 'ashen_smoke_rack[facing=L]'),
                    (8, -12, 'hide_drum'), (10, -11, 'hide_drum'), (10, -13, 'hide_drum'), (16, -12, 'hunter_head_pike[facing=R]'),
                    (17, 12, 'ashen_pelt_rack[facing=L]'), (3, -11, 'bone_totem'), (3, 11, 'bone_totem'), (19, -12, 'hunting_spoils'),
                    (22, 11, 'skull_pike'), (22, -11, 'skull_pike'), (5, -6, 'skull_pike'), (5, 6, 'skull_pike')):
        r.set(u, v, 1, b if '[' not in b or not b.startswith(('bone_totem', 'skull_pike')) else b)
    for u, v in ((4, -9), (4, 9), (21, -7), (21, 7)):
        r.set(u, v, 1, 'campfire[lit=true]')
        d.emit(u, v, 2, 'flame', 2, (.3, .3, .5), .04, 6)
        d.emit(u, v, 3, 'lava', 1, (.2, .2, 0), 0, 30)
    for u, v in ((16, 13), (6, 13), (15, -14)):                           # lava seeping from the mesa wall
        for y in range(1, 9):
            r.set(u, v, y, 'ember_magma' if y < 8 else 'shroomlight')
    # the maw above the altar: an open jaw of bone, fourteen high
    for u in range(22, 29):
        for v in range(-8, 9):
            r.set(u, v, 1, 'red_sandstone_stairs[facing=F]' if u == 22 else 'netherrack' if h(u, v) < .3 else 'red_nether_bricks')
            if u >= 24 and abs(v) <= 5:
                r.set(u, v, 2, 'nether_brick_stairs[facing=F]' if u == 24 else 'red_nether_bricks')
            for y in range(3, 7):
                if r.get(u, v, y):
                    r.set(u, v, y, 'air')
    for v in range(-12, 13):
        for y in range(1, 24):
            e = (v / 11.0) ** 2 + ((y - 9) / 11.0) ** 2
            if e <= 1.0:
                gum = e > .55
                r.set(29, v, y, 'nether_wart_block' if gum else 'black_concrete')
                if gum and e < .78:
                    r.set(28, v, y, 'red_nether_bricks')
    for v in range(-7, 8, 2):                                             # fangs, the long ones at the corners
        ln = 5 if abs(v) == 7 else 3 if abs(v) == 5 else 2
        top = int(9 + 11 * math.sqrt(max(0, .55 - (v / 11.0) ** 2)))
        for k in range(ln):
            r.set(28, v, top - k, 'bone_block[axis=y]')
            r.set(27, v, top - k, 'bone_block[axis=y]') if k < 2 else None
        r.set(28, v, top - ln, 'end_rod[facing=down]')
        bot = max(3, int(9 - 11 * math.sqrt(max(0, .55 - (v / 11.0) ** 2))) + 1)
        for k in range(ln - 1):
            r.set(28, v, bot + k, 'bone_block[axis=y]')
    for s in (-1, 1):
        for dv in (0, 1):
            r.set(28, s * (4 + dv), 21, 'ochre_froglight')
            r.set(29, s * (4 + dv), 21, 'ochre_froglight')
            r.set(29, s * (4 + dv), 20, 'nether_wart_block')
    d.altar(25, 0, 3)
    d.manifest(27, 0, 3)
    for v in (-4, 4):
        r.set(25, v, 3, 'hunter_brazier[lit=true]')
        r.set(23, v + (2 if v > 0 else -2), 2, 'bone_throne[facing=B]') if v > 0 else r.set(23, -6, 2, 'skull_candles')
    d.lectern(3, 4, 1, 'bloodmaw')
    d.dweller(13, -3, -2, 'minion_ravager_wolf', 'stroll', 1.0, 3, 'R')
    d.dweller(15, 3, -2, 'minion_ravager_wolf', 'stroll', .9, 3, 'L')
    d.dweller(9, -10, 1, 'fiend_feral_brute', 'work', .9, 0, 'R')
    d.dweller(17, 10, 1, 'npc_ashen', 'stand', 1.0, 0, 'L')
    d.emit(14, 0, 8, 'crimson_spore', 16, (12, 12, 6), 0, 4)
    d.sound(9, -11, 2, 'block.note_block.basedrum', 14, .5, .5)
    d.sound(13, 0, 0, 'noctis:art.howl', 170, .5, .4)
    d.react('approach', 25, 0, 4, 'lava', 30, (4, 7, 1), sound='entity.ravager.roar', volume=.8, pitch=.7)
    d.react('approach', 25, 0, 3, 'flame', 60, (4, 6, .5), .08, sound='block.note_block.basedrum', volume=2, pitch=.5)
    d.react('swear', 28, 0, 9, 'flame', 300, (1, 6, 7), .12, sound='entity.ravager.roar', volume=2, pitch=.4)
    d.react('swear', 13, 0, -1, 'angry_villager', 40, (5, 5, 2), sound='noctis:art.howl', volume=3, pitch=.4)


# =========================================================================== Thornhide: the living grove

def thornhide(d):
    r = d.r
    for u, v in box_cells():
        n = noise(u, v, 4, 91)
        r.set(u, v, 0, 'moss_block' if n > .55 else 'grass_block' if n > .4 else 'rooted_dirt' if n > .28 else 'mud')
    cliffs(d, lambda u, v, y, top: 'oak_leaves' if y > top - 3 else pick(('oak_log[axis=y]', 'dark_oak_wood', 'mossy_cobblestone', 'oak_leaves', 'mangrove_roots'), u // 1, v, y // 4), 7, 14, 101)
    # a brook from wall to wall, crossed by a bridge of living root
    for u, v in box_cells():
        if abs(u - (10 + 2.2 * math.sin(v / 4.0 + 1))) < 1.6 and abs(v) <= 13:
            if abs(v) <= 2:
                r.set(u, v, 0, 'mangrove_roots')
                if abs(v) == 2:
                    r.set(u, v, 1, 'mangrove_roots')
            else:
                r.set(u, v, -1, 'mud')
                r.set(u, v, 0, 'water[level=0]')
                if h(u, v, 2) < .1:
                    r.set(u, v, 1, 'lily_pad')
                d.emit(u, v, 1.1, 'bubble_pop', 1, (.8, .8, 0), 0, 30) if h(u, v, 3) < .12 else None
    d.sound(10, 8, 1, 'block.water.ambient', 40, .8)
    d.sound(10, -8, 1, 'block.water.ambient', 47, .8)
    # great trunks that lean into each other and carry the roof of leaves
    for bu, bv in ((5, -10), (5, 10), (15, -11), (15, 11), (23, -11), (23, 11)):
        lean = -1 if bv > 0 else 1
        for y in range(1, 17):
            off = int(max(0, y - 6) * .55) * lean
            for du in (0, 1):
                for dv in (0, 1):
                    r.set(bu + du, bv + off + dv, y, 'dark_oak_log[axis=y]' if (du + dv + y // 3) % 3 else 'stripped_dark_oak_log[axis=y]')
                    if off != int(max(0, y - 7) * .55) * lean:
                        r.set(bu + du, bv + off + dv - lean, y, 'dark_oak_wood')
        for k in range(4):
            r.set(bu + (2 if bu < 20 else -1), bv + k % 2, 1, 'mangrove_roots') if k < 2 else r.set(bu - 1, bv + k % 2, 1, 'mangrove_roots')
    for u, v in box_cells():                                              # the vault of the canopy, pierced with sky
        dome = 19 - int((v / 15.0) ** 2 * 8) - int(noise(u, v, 3, 5) * 3)
        if noise(u, v, 4, 111) > .33:
            for y in range(dome - 1, dome + 1):
                r.set(u, v, y, 'azalea_leaves' if h(u, v, y) < .3 else 'flowering_azalea_leaves' if h(u, v, y) > .92 else 'oak_leaves')
    for bu, bv in ((5, -7), (5, 7), (11, -9), (11, 9), (19, -8), (19, 8), (25, -6), (25, 6)):   # lamps the grove grows
        x, z = r.xz(bu, bv)
        hang(r.w, x, z, 7, 'shroomlight')
    for u in (5, 15, 23):                                                 # boughs that tie the trunks to the leaves
        for v in range(-12, 13):
            y = 19 - int((v / 15.0) ** 2 * 8) - 3
            r.set(u, v, y, 'dark_oak_log[axis=V]')
            r.set(u, v, y - 1, 'dark_oak_log[axis=V]') if abs(v) > 7 else None
            if h(u, v, 7) < .35:
                r.set(u, v, y - 1, 'cave_vines_plant[berries=true]' if h(u, v) < .4 else 'hanging_roots')
                if 'plant' in r.get(u, v, y - 1):
                    r.set(u, v, y - 2, 'cave_vines[berries=true]')
    # undergrowth, mushrooms, herbs under the cauldron
    for u, v in box_cells():
        base_ = r.get(u, v, 0)
        if 1 < u < 28 and abs(v) < 13 and not r.has(u, v, 1) and base_ and ('moss' in base_ or 'grass' in base_ or 'rooted' in base_):
            k = h(u, v, 123)
            if k < .4 and abs(v) > 2:
                r.set(u, v, 1, pick(('short_grass', 'fern', 'fern', 'moss_carpet', 'short_grass', 'poppy', 'allium', 'azalea', 'brown_mushroom'), u, v, 4))
            elif k > .975 and abs(v) > 3:
                r.set(u, v, 1, 'glow_caps')
    for u, v, b in ((7, -5, 'druids_cauldron'), (7, 6, 'alchemists_bench[facing=B]'), (13, -6, 'composter'), (14, 6, 'log_bench[facing=L]'),
                    (18, -7, 'flowering_azalea'), (18, 7, 'beehive[facing=west]'), (5, 4, 'potted_azalea_bush'), (20, -5, 'mandrake_crop[age=3]')):
        if b.startswith('mandrake'):
            r.set(u, v, 0, 'farmland[moisture=7]')
            for dv in (-1, 0, 1):
                r.set(u, v + dv, 0, 'farmland[moisture=7]')
                r.set(u, v + dv, 1, b)
        else:
            r.set(u, v, 1, b)
    d.emit(7, -5, 2, 'happy_villager', 2, (.4, .4, .3), 0, 9)
    for u, v in ((8, 8), (13, 3), (19, -3), (22, 7), (6, -7)):
        x, z = r.xz(u, v)
        hang(r.w, x, z, 5, 'verdant_froglight' if False else 'lantern[hanging=true]')
    # the Heart Tree: a trunk as wide as a tower, hollow and lit, with the altar in its roots
    for u in range(24, 31):
        for v in range(-7, 8):
            for y in range(1, 22):
                flare = max(0, 6 - y) * .55 + max(0, y - 15) * .4
                e = math.hypot((u - 28.5) * 1.15, v) + noise(u * 3, v * 3 + y, 4, 3) - .5
                if e <= 4.2 + flare:
                    hollow = math.hypot((u - 26) * 1.0, v * 1.1, (y - 4) * .85) < 4.0
                    if not hollow:
                        r.set(u, v, y, 'dark_oak_wood' if (v + y // 4) % 4 == 0 else 'oak_wood' if (v % 3 == 0) else 'dark_oak_log[axis=y]')
                    else:
                        r.set(u, v, y, 'air')
    for u, v, y in ((28, 0, 5), (28, -2, 3), (28, 2, 3), (27, 0, 7), (25, -5, 12), (25, 4, 16), (24, 0, 14)):
        if r.has(u, v, y):
            r.set(u, v, y, 'verdant_froglight')
    for s in (-1, 1):
        for k in range(8):                                                # roots running out over the floor
            r.set(24 - k // 2, s * (4 + k), 1, 'mangrove_roots')
    for u in range(21, 27):
        for v in range(-4, 5):
            r.set(u, v, 1, 'oak_stairs[facing=F]' if u == 21 else 'moss_block')
            for y in range(2, 5):
                if r.get(u, v, y) and u < 27:
                    r.set(u, v, y, 'air')
    d.altar(23, 0, 2)
    d.manifest(26, 0, 2)
    for v in (-3, 3):
        r.set(23, v, 2, 'flowering_azalea')
        r.set(25, v + (1 if v > 0 else -1), 2, 'skull_candles') if v < 0 else r.set(25, 4, 2, 'lantern[hanging=false]')
    d.lectern(3, 4, 1, 'thornhide')
    d.dweller(16, -4, 1, 'minion_thorn_stag', 'stroll', 1.0, 3.5, 'R')
    d.dweller(13, 8, 1, 'fiend_briar_hound', 'sit', 1.0, 0, 'L')
    d.dweller(7, -7, 1, 'npc_thorns_alchemist', 'work', 1.0, 0, 'R')
    d.emit(15, 0, 10, 'spore_blossom_air', 14, (10, 11, 5), 0, 4)
    d.emit(15, 0, 14, 'falling_spore_blossom', 4, (10, 11, 1), 0, 8)
    d.emit(25, 0, 6, 'composter', 5, (2, 4, 4), 0, 7)
    d.sound(15, 0, 6, 'block.azalea_leaves.step', 70, .7, .8)
    d.sound(25, 0, 5, 'block.beehive.work', 90, .6, .6)
    d.react('approach', 24, 0, 5, 'happy_villager', 120, (2, 5, 4), .1, sound='block.sculk_catalyst.bloom' if False else 'block.moss.break', volume=2, pitch=.5)
    d.react('approach', 26, 0, 8, 'spore_blossom_air', 120, (3, 6, 6), sound='entity.warden.heartbeat', volume=1.2, pitch=.7)
    d.react('swear', 24, 0, 6, 'cherry_leaves', 150, (5, 9, 7), sound='block.roots.break', volume=2, pitch=.4)
    d.react('swear', 24, 0, 4, 'happy_villager', 200, (4, 8, 4), .2, sound='entity.warden.heartbeat', volume=2, pitch=.5)


# =========================================================================== Bjorn: the mead hall of Bjornheim

def bjorn(d):
    r = d.r
    END = 34
    for u in range(1, END + 1):
        for v in range(-15, 16):
            r.set(u, v, 0, 'spruce_planks' if (u // 3 + v) % 7 else 'stripped_spruce_wood')
    wall = lambda u, y: 'stripped_dark_oak_log[axis=y]' if u % 6 == 0 else 'spruce_log[axis=U]' if y > 2 else 'cobblestone'
    for v in range(-15, 16):                                              # the gable that faces the wing, with its door
        r.set(0, v, 0, 'stripped_spruce_wood')
        for y in range(1, 12):
            if abs(v) > 6 or y > arch_top(v, 6, 7, 5):
                r.set(0, v, y, 'stripped_dark_oak_log[axis=y]' if abs(v) in (7, 12) else 'spruce_planks')
    for u in range(0, END + 1):
        for v in (-15, 15):
            for y in range(1, 10):
                r.set(u, v, y, 'blue_wool' if y == 7 and u % 6 in (2, 3, 4) else wall(u, y))
    for v in range(-15, 16):
        for y in range(1, 10 + (15 - abs(v))):
            r.set(END + 1, v, y, 'spruce_planks' if v % 4 else 'stripped_dark_oak_log[axis=y]')
            r.set(0, v, y, 'spruce_planks' if v % 4 else 'stripped_dark_oak_log[axis=y]') if y > 12 and abs(v) > 6 else None
        for y in range(12, 10 + (15 - abs(v))):
            r.set(0, v, y, 'spruce_planks' if v % 4 else 'stripped_dark_oak_log[axis=y]')
    # the steep roof, its trusses and carved king posts
    for u in range(1, END + 1):
        for v in range(-15, 16):
            y = 10 + (15 - abs(v))
            face = 'R' if v < 0 else 'L'
            r.set(u, v, y, 'dark_oak_stairs[facing=%s]' % face if v else 'stripped_dark_oak_log[axis=U]')
            r.set(u, v, y - 1, 'spruce_planks')
        if u % 6 == 0:
            for v in range(-14, 15):
                r.set(u, v, 11, 'stripped_dark_oak_log[axis=V]')
            for y in range(12, 24):
                r.set(u, 0, y, 'stripped_dark_oak_log[axis=y]')
            for s in (-1, 1):
                for y in range(1, 12):
                    r.set(u, s * 11, y, 'stripped_spruce_log[axis=y]')
                r.set(u, s * 10, 10, 'dark_oak_stairs[facing=%s,half=top]' % ('R' if s > 0 else 'L'))
                r.set(u, s * 10, 5, 'wall_torch[facing=%s]' % ('L' if s > 0 else 'R'))
    for u in (3, 9, 15, 21, 27):                                           # lanterns down both walls, tapestries between
        for s in (-1, 1):
            r.set(u, s * 12, 9, 'stripped_dark_oak_log[axis=V]')
            r.set(u, s * 13, 9, 'stripped_dark_oak_log[axis=V]')
            r.set(u, s * 14, 9, 'stripped_dark_oak_log[axis=V]')
            r.set(u, s * 12, 8, 'iron_chain')
            r.set(u, s * 12, 7, 'lantern[hanging=true]')
            for du in (2, 3):
                for y in range(3, 9):
                    r.set(u + du, s * 15, y, 'yellow_wool' if y in (3, 8) else 'red_wool' if du == 2 else 'blue_wool')
    for u in (12, 24):
        for y in (7,):
            for yy in range(y + 1, 11):
                r.set(u, 0, yy, 'iron_chain')
            r.set(u, 0, 11, 'stripped_dark_oak_log[axis=V]')
            r.set(u, 0, y, 'antler_chandelier[facing=%s]' % 'B')
    # the long fire and the two long boards
    for u in range(9, 23):
        for v in (-1, 0, 1):
            r.set(u, v, 0, 'bricks')
        r.set(u, 0, 1, 'campfire[lit=true]')
        r.set(u, -1, 1, 'cobblestone_slab')
        r.set(u, 1, 1, 'cobblestone_slab')
        if u % 3 == 0:
            d.emit(u, 0, 2, 'flame', 3, (.4, .4, .6), .02, 5)
    d.emit(15, 0, 4, 'campfire_cosy_smoke', 3, (6, .5, 2), 0, 9)
    d.sound(12, 0, 1, 'block.campfire.crackle', 20, 1)
    d.sound(20, 0, 1, 'block.fire.ambient', 55, .7)
    for s in (-1, 1):
        for u in range(8, 24):
            r.set(u, s * 6, 1, 'spruce_slab[type=top]' if u not in (8, 23) else 'stripped_spruce_log[axis=U]')
            item = {0: 'candle[candles=2,lit=true]', 2: 'flower_pot', 3: 'cake' if u % 8 == 3 else 'air'}.get(u % 4, 'air')
            r.set(u, s * 6, 2, item)
            r.set(u, s * 8, 1, 'spruce_stairs[facing=%s]' % ('R' if s > 0 else 'L'))
            if u % 2:
                r.set(u, s * 4, 1, 'spruce_stairs[facing=%s]' % ('L' if s > 0 else 'R'))
        for u in (3, 9, 15, 21, 27):
            r.set(u, s * 14, 5, 'bjorn_crest[facing=%s]' % ('L' if s > 0 else 'R'))
            r.set(u + 2, s * 14, 7, 'bjorn_banner[facing=%s]' % ('L' if s > 0 else 'R'))
        for u, b in ((3, 'barrel[facing=up]'), (4, 'barrel[facing=up]'), (5, 'bjorn_wares[facing=%s]'), (26, 'bjorn_hutch[facing=%s]'),
                     (28, 'bjorn_trunk[facing=%s]'), (29, 'barrel[facing=up]')):
            r.set(u, s * 14, 1, b % ('L' if s > 0 else 'R') if '%s' in b else b)
        r.set(3, s * 13, 1, 'barrel[facing=up]')
        r.set(3, s * 14, 2, 'barrel[facing=up]')
        r.set(13, s * 13, 1, 'bjorn_armchair[facing=%s]' % ('L' if s > 0 else 'R'))
        r.set(18, s * 13, 1, 'bjorn_settle[facing=%s]' % ('L' if s > 0 else 'R'))
    for u, v in ((6, -3), (6, -2), (7, -3), (24, 3), (25, 3), (25, 4)):
        r.set(u, v, 1, 'brown_carpet')
    # the dais and the prow of the first ship, its dragon head looking down the hall
    for u in range(26, END + 1):
        for v in range(-9, 10):
            r.set(u, v, 1, 'spruce_stairs[facing=F]' if u == 26 else 'spruce_planks' if abs(v) < 9 else 'stripped_dark_oak_log[axis=U]')
            if u >= 28 and abs(v) <= 6:
                r.set(u, v, 2, 'dark_oak_stairs[facing=F]' if u == 28 else 'dark_oak_planks')
    d.altar(29, 0, 3)
    d.manifest(31, 0, 3)
    for y in range(2, 18):                                                # the neck curving up and forward
        u = 33 - int(max(0, y - 9) * .55)
        for v in (-1, 0, 1):
            r.set(u, v, y, 'dark_oak_wood' if v else 'stripped_dark_oak_wood')
            r.set(u + 1, v, y, 'dark_oak_planks') if y < 16 else None
    for v in (-2, -1, 0, 1, 2):
        for u in range(25, 31):
            r.set(u, v, 18, 'dark_oak_wood') if abs(v) < 2 or u > 27 else None
            r.set(u, v, 19, 'dark_oak_planks') if u > 26 else None
        r.set(26, v, 16, 'dark_oak_stairs[facing=F,half=top]') if abs(v) < 2 else None
        r.set(25, v, 17, 'bone_block[axis=y]') if abs(v) == 1 else None
    for s in (-1, 1):
        r.set(27, s * 2, 19, 'gold_block')
        r.set(30, s * 2, 20, 'bone_block[axis=y]')
        r.set(30, s * 2, 21, 'bone_block[axis=y]')
        for k in range(1, 9):                                             # the ship's sides sweeping back from the neck
            r.set(33, s * k, 3 + k, 'dark_oak_wood')
            r.set(33, s * k, 2 + k, 'dark_oak_wood')
            r.set(33, s * k, 1 + k, 'spruce_planks')
            for y in range(1, 1 + k):
                r.set(33, s * k, y, 'spruce_planks' if y % 2 else 'dark_oak_planks')
        r.set(29, s * 4, 3, 'hunter_brazier[lit=true]')
        r.set(28, s * 8, 2, 'bone_totem')
    d.lectern(3, 5, 1, 'bjorn')
    d.dweller(14, -9, 1, 'npc_bjorn_merchant', 'host', 1.0, 0, 'R')
    d.dweller(19, 9, 1, 'npc_bjorn_smith', 'stroll', 1.0, 3, 'L')
    d.dweller(24, -8, 1, 'npc_bjorn_scholar', 'sit', 1.0, 0, 'F')
    d.dweller(7, 10, 1, 'minion_pine_bear', 'sit', 1.0, 0, 'L')
    d.emit(16, 0, 10, 'dust:ffa94a:0.6', 4, (12, 12, 5), 0, 8)
    d.sound(14, -6, 2, 'entity.villager.ambient', 190, .4, .6)
    d.react('approach', 29, 0, 5, 'flame', 70, (3, 5, 1), .06, sound='item.goat_horn.sound.0' if False else 'event.raid.horn', volume=20, pitch=1.0)
    d.react('approach', 15, 0, 3, 'lava', 30, (8, .5, .5))
    d.react('swear', 29, 0, 8, 'flame', 300, (3, 7, 6), .15, sound='event.raid.horn', volume=40, pitch=.8)
    d.react('swear', 15, 0, 4, 'firework', 90, (10, 10, 4), .1, sound='entity.player.levelup', volume=2, pitch=.6)
