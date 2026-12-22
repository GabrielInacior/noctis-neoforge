"""The thirteen domains, compact: each is a room fifteen wide and fifteen deep behind a door of the rotunda, with its altar ten
blocks in and its great set piece right behind it, so the whole identity is seen from the doorway. Positions are (u, v, y): u in from
the door, v across, y above the room's floor."""
import math

from hall_core import hang
from hall_lib import h, pick, noise


def cells(u0=1, u1=15, v=7):
    for u in range(u0, u1 + 1):
        for q in range(-v, v + 1):
            yield u, q


def shell(d, floor, wall, height, ceil=None):
    """Floor, side walls (v = +-8), back wall (u = 16) and, for a roofed room, the ceiling over local y = height + 1."""
    r = d.r
    for u in range(1, 17):
        for v in range(-8, 9):
            edge = abs(v) == 8 or u == 16
            r.set(u, v, 0, floor(u, v) if not edge else 'polished_blackstone_bricks')
            if edge:
                for y in range(1, height + 1):
                    r.set(u, v, y, wall(u, v, y))
            if ceil:
                r.set(u, v, height + 1, ceil(u, v))


def dais(d, top, step, trim=None):
    """Two steps up to the altar, the oath altar at u 10, the manifestation behind it."""
    r = d.r
    for u in range(9, 15):
        for v in range(-4, 5):
            r.set(u, v, 1, step + '[facing=F]' if u == 9 else (trim if trim and abs(v) == 4 else top))
    d.altar(10, 0, 2)
    d.manifest(12, 0, 2)


def column(r, u, v, y0, y1, block):
    for y in range(y0, y1 + 1):
        r.set(u, v, y, block)


def both(r, u, v, y, block_left, block_right=None):
    r.set(u, -v, y, block_left)
    r.set(u, v, y, block_right or block_left)


def chandelier(d, u, v, y, item, top):
    x, z = d.r.xz(u, v)
    hang(d.r.w, x, z, y, item, top)


def candles(d, u, v, y, colour='', n=4):
    d.r.set(u, v, y, f'{colour}candle[candles={n},lit=true]')


# =========================================================================== House Vesper: the midnight ballroom

def vesper(d):
    r = d.r
    def wall(u, v, y):
        if y <= 2:
            return 'dark_oak_planks'
        if u % 5 == 0:
            return 'gilded_blackstone' if y == 6 else 'polished_blackstone'
        return 'red_stained_glass' if u % 5 in (2, 3) and 3 <= y <= 5 and abs(v) == 8 else 'crimson_planks'
    shell(d, lambda u, v: 'polished_blackstone' if ((u // 2 + (v + 8) // 2) & 1) else 'quartz_bricks', wall, 6,
          lambda u, v: 'gilded_blackstone' if u % 5 == 0 and v % 4 == 0 else 'dark_oak_planks')
    for v in range(-6, 7):                                                # the rose of the House
        for y in range(1, 7):
            rr = math.hypot(v, (y - 4) * 1.4)
            if rr <= 5.2:
                r.set(15, v, y, 'gold_block' if rr < 1.2 else 'red_stained_glass' if rr < 3 else 'polished_blackstone' if rr < 3.8 else 'purple_stained_glass')
                r.set(16, v, y, 'pearlescent_froglight' if (v + y) % 2 else 'red_nether_bricks')
    for u in range(1, 9):
        both(r, u, 1, 1, 'red_carpet')
        r.set(u, 0, 1, 'red_carpet')
    for s in (-1, 1):                                                     # two tables laid for a meal nobody eats
        for u in range(3, 8):
            r.set(u, s * 4, 1, 'dark_oak_slab[type=top]')
            r.set(u, s * 4, 2, ('red_candle[candles=3,lit=true]', 'vesper_chalice', 'air', 'flower_pot')[u % 4])
            if u % 2:
                r.set(u, s * 3, 1, 'vesper_armchair[facing=%s]' % ('R' if s > 0 else 'L'))
        for u in (10, 13):
            column(r, u, s * 6, 1, 5, 'polished_blackstone')
            r.set(u, s * 6, 6, 'chiseled_polished_blackstone')
            r.set(u, s * 7, 3, 'vesper_curtain[facing=%s]' % ('L' if s > 0 else 'R'))
    r.set(6, -7, 1, 'vesper_fireplace[facing=R,lit=true]')
    r.set(6, 7, 1, 'vesper_harpsichord[facing=L]')
    r.bed(2, 7, 1, 'vesper_coffin', 'F')
    r.tall(3, -7, 1, 'vesper_standing_mirror', 'R')
    r.tall(9, -7, 1, 'vesper_grandfather_clock', 'R')
    r.tall(9, 7, 1, 'vesper_bookcase', 'L')
    chandelier(d, 6, 0, 5, 'vesper_grand_chandelier', 7)
    dais(d, 'quartz_bricks', 'polished_blackstone_brick_stairs', 'gilded_blackstone')
    both(r, 10, 3, 2, 'gothic_candelabra[facing=B]')
    both(r, 13, 4, 2, 'bloodfire_brazier[lit=true]')
    d.lectern(2, -4, 1, 'vesper')
    d.dweller(8, 3, 1, 'npc_vesper_noble', 'host', 1.0, 0, 'L')
    d.dweller(5, -6, 1, 'npc_vesper_scholar', 'stroll', 1.0, 2, 'R')
    d.dweller(8, 0, 5, 'fiend_vampire_bat', 'fly', .8, 3)
    d.emit(6, 0, 5, 'end_rod', 1, (1.2, 1.2, .4), .005, 16)
    d.emit(8, 0, 4, 'dust:c0182f:0.8', 2, (5, 6, 3), 0, 9)
    d.sound(6, -7, 1, 'block.fire.ambient', 80, .6)
    d.sound(6, 7, 2, 'block.note_block.guitar', 150, .5, .8)
    d.react('approach', 10, 0, 3, 'dust:ff2040:1.3', 50, (3, 4, 2), sound='block.note_block.bell', pitch=.6)
    d.react('swear', 10, 0, 4, 'dust:ff1030:2.0', 160, (4, 6, 3), sound='block.bell.use', volume=2, pitch=.5)
    d.react('swear', 10, 0, 5, 'cherry_leaves', 60, (4, 6, 1))


# =========================================================================== Strigoi Brood: the warren

def strigoi(d):
    r = d.r
    rock = lambda u, v, y: pick(('gravemire', 'gravemire', 'catacomb_slate', 'deepslate', 'tuff', 'cobbled_deepslate'), u // 2, v // 2, y // 2, 3)
    shell(d, lambda u, v: 'rooted_dirt' if abs(v) <= 1 or noise(u, v, 3, 4) > .68 else 'gravemire', rock, 6, lambda u, v: rock(u, v, 7))
    for u, v in cells():                                                  # the cave closes in along its edges
        edge = abs(v) - 4 - int(noise(u, v, 3, 7) * 3)
        if edge > 0 and u > 1:
            for y in range(1, min(3, edge) + 1):
                r.set(u, v, y, rock(u, v, y))
        hang_ = int(noise(u, v, 2, 9) * 3.4) - 1 + (1 if abs(v) > 3 else 0)
        for k in range(min(2, max(0, hang_))):
            r.set(u, v, 6 - k, rock(u, v, 6 - k))
    for v in range(-4, 5):                                                # black water and the bone causeway
        r.set(5, v, -1, 'mud')
        r.set(5, v, 0, 'bone_block[axis=U]' if abs(v) <= 1 else 'water[level=0]')
        r.set(5, v, -1, 'mud')
    for u in (8,):                                                        # ribs
        for s in (-1, 1):
            column(r, u, s * 4, 1, 3, 'bone_block[axis=y]')
            r.set(u, s * 3, 4, 'bone_block[axis=y]')
            r.set(u, s * 2, 5, 'bone_block[axis=V]')
    for v in range(-6, 7):                                                # the maw: a black throat, a brow and its fangs
        for y in range(1, 7):
            r.set(15, v, y, 'black_concrete')
        r.set(14, v, 6, 'bone_block[axis=V]')
        if v % 2 == 0 and abs(v) >= 2:
            for k in range(1, {2: 2, 4: 4, 6: 3}[abs(v)]):
                r.set(14, v, 6 - k, 'bone_block[axis=y]')
    for s in (-1, 1):
        for k, q in enumerate((6, 6, 7, 7, 6)):
            r.set(13, s * q, 1 + k, 'bone_block[axis=y]')
        r.set(15, s * 2, 5, 'ochre_froglight')
        d.emit(14, s * 3, 4, 'soul_fire_flame', 1, (.3, .3, .3), .005, 10)
    dais(d, 'catacomb_slate', 'cobbled_deepslate_stairs', 'deepslate_bricks')
    both(r, 10, 3, 2, 'skull_candles')
    r.bed(2, -5, 1, 'strigoi_coffin', 'F')
    r.bed(7, 6, 1, 'strigoi_coffin', 'B') if False else None
    r.set(7, -3, 1, 'bone_campfire')
    r.set(7, 3, 1, 'skull_pile')
    for u, v, b in ((2, 3, 'scattered_bones'), (4, -3, 'bone_pile'), (8, 2, 'brown_mushroom'), (6, -2, 'red_mushroom'), (3, 2, 'ribcage[facing=L]')):
        r.set(u, v, 1, b)
    chandelier(d, 6, -2, 4, 'soul_lantern[hanging=true]', 6)
    chandelier(d, 9, 3, 4, 'soul_lantern[hanging=true]', 6)
    d.lectern(2, 4, 1, 'strigoi')
    d.dweller(6, 2, 4, 'fiend_vampire_bat', 'fly', .8, 2.5)
    d.dweller(9, -3, 4, 'fiend_vampire_bat', 'fly', .7, 2)
    d.dweller(7, -2, 1, 'fiend_swamp_ghoul', 'crouch', .9, 0, 'R')
    d.dweller(4, 3, 1, 'fiend_ghoul', 'stroll', .85, 2, 'L')
    d.emit(8, 0, 4, 'ash', 8, (6, 8, 2), 0, 4)
    d.emit(5, 3, 1.1, 'bubble_pop', 1, (.6, .6, 0), 0, 40)
    d.sound(8, 0, 3, 'ambient.cave', 260, .7)
    d.sound(5, 3, 1, 'block.pointed_dripstone.drip_water', 45, .8)
    d.react('approach', 10, 0, 4, 'poof', 30, (3, 4, 2), .05, sound='entity.bat.takeoff', volume=1.5, pitch=.6)
    d.react('swear', 10, 0, 3, 'soul_fire_flame', 120, (2, 4, 3), .08, sound='entity.bat.death', volume=1.5, pitch=.4)
    d.react('swear', 10, 0, 4, 'sculk_soul', 50, (3, 5, 3), .03)


# =========================================================================== Lilin Coven: the round library of drops

def lilin(d):
    r = d.r
    def wall(u, v, y):
        return 'waxed_weathered_cut_copper' if y in (1, 6) else 'stripped_dark_oak_log[axis=y]' if (u + v) % 4 == 0 else 'bookshelf' if y < 6 else 'purple_stained_glass'
    shell(d, lambda u, v: 'polished_blackstone' if math.hypot(u - 8, v) > 6.6 else 'waxed_cut_copper' if 5.4 < math.hypot(u - 8, v) <= 6.6 else 'dark_oak_planks', wall, 8)
    for u, v in cells():                                                  # the walls curve: the corners are shelved over
        if math.hypot(u - 8, v * 1.06) > 8.6 and u > 2:
            for y in range(1, 9):
                r.set(u, v, y, wall(u, v, y))
    for u, v in cells(1, 15):
        m = math.hypot(u - 8, v * 1.06)
        if m <= 9.6:
            y = 9 + (2 if m < 3 else 1 if m < 6 else 0)
            r.set(u, v, y, 'pearlescent_froglight' if m < 1.2 else 'purple_stained_glass' if m < 3 else 'dark_oak_planks' if int(m) % 3 else 'waxed_cut_copper')
            for k in range(9, y):
                r.set(u, v, k, 'dark_oak_planks')
    for u, v in cells(2, 8, 3):                                           # the pool that reads you
        m = math.hypot(u - 5, v)
        if m < 2.8:
            r.set(u, v, 0, 'crying_obsidian' if m > 1.8 else 'blood[level=0]')
            r.set(u, v, -1, 'obsidian')
    for k in range(16):                                                   # the amethyst ring overhead
        a = math.radians(k * 22.5)
        u, v = 8 + int(round(4 * math.cos(a))), int(round(4 * math.sin(a)))
        r.set(u, v, 8, 'amethyst_block')
        if k % 4 == 0:
            r.set(u, v, 9, 'amethyst_block')
            r.set(u, v, 10, 'amethyst_block')
            r.set(u, v, 7, 'amethyst_cluster[facing=down]')
    for v in range(-3, 4):                                                # the great drop behind the altar
        for y in range(2, 8):
            wide = (0, 0, 2.6, 3.2, 2.8, 1.8, 1.0, .4)[y]
            if abs(v) <= wide:
                r.set(14, v, y, 'red_stained_glass' if abs(v) < wide - 1 else 'gilded_blackstone')
                r.set(15, v, y, 'shroomlight' if abs(v) < 2 else 'red_nether_bricks')
    dais(d, 'obsidian', 'dark_oak_stairs', 'crying_obsidian')
    both(r, 10, 3, 2, 'amethyst_cluster[facing=up]')
    for u, v, b in ((3, -6, 'penitent_scriptorium_desk[facing=R]'), (3, 6, 'library_alchemist_shelf[facing=L]'), (9, -6, 'brewing_stand'),
                    (9, 6, 'cauldron'), (12, -5, 'library_scroll_rack[facing=R]'), (12, 5, 'penitent_candle_rack[facing=L]')):
        r.set(u, v, 1, b)
    both(r, 2, 4, 1, 'purple_candle[candles=4,lit=true]')
    chandelier(d, 5, 0, 6, 'soul_lantern[hanging=true]', 11)
    d.lectern(2, -3, 1, 'lilin')
    d.dweller(8, -5, 1, 'fiend_mist_weaver', 'stroll', .8, 2, 'R')
    d.dweller(9, 5, 1, 'npc_thorns_alchemist', 'work', 1.0, 0, 'L')
    d.dweller(6, 3, 6, 'fiend_tear_moth', 'fly', .7, 3)
    d.emit(5, 0, 1.4, 'witch', 3, (.6, .6, .5), .02, 4)
    d.emit(5, 0, 2, 'enchant', 8, (.5, .5, .5), 1.2, 4)
    d.emit(8, 0, 7.5, 'orbit:dripping_obsidian_tear:4', 5, (0, 0, 0), .06, 3)
    d.sound(8, 0, 3, 'block.amethyst_block.chime', 55, .8, .7)
    d.sound(9, 6, 1, 'block.brewing_stand.brew', 130, .6)
    d.react('approach', 10, 0, 3, 'enchant', 100, (3, 4, 3), 1.5, sound='block.amethyst_cluster.break', pitch=.5)
    d.react('swear', 10, 0, 3, 'witch', 100, (3, 4, 3), .06, sound='entity.evoker.cast_spell', volume=1.5, pitch=.7)
    d.react('swear', 8, 0, 5, 'dust:b76bff:2.0', 160, (9, 9, 6))


# =========================================================================== Draugr Host: the open barrow

def draugr(d):
    r = d.r
    def wall(u, v, y):
        return 'polished_deepslate' if u % 4 == 1 or y == 7 else 'deepslate_bricks' if y < 7 else 'deepslate_tile_wall'
    shell(d, lambda u, v: 'ember_magma' if abs(v) == 3 and 1 < u < 9 else 'polished_deepslate' if abs(v) <= 1 else 'chiseled_deepslate' if u % 4 == 0 else 'deepslate_tiles', wall, 8)
    for s in (-1, 1):
        for u in (3, 7, 11):
            r.tall(u, s * 7, 1, 'draugr_standing_coffin', 'R' if s < 0 else 'L', ',occupied=false')
        for u in (5, 9):
            column(r, u, s * 7, 3, 7, 'red_wool')
            r.set(u, s * 7, 8, 'gold_block')
            r.set(u, s * 7, 2, 'gold_block')
    for v in range(-6, 7):                                                # the lit niche and the Host's great sword
        for y in range(1, 13):
            e = (v / 5.4) ** 2 + ((y - 6) / 6.2) ** 2
            if e <= 1:
                r.set(15, v, y, 'cyan_terracotta' if e > .55 else 'light_blue_concrete')
                r.set(16, v, y, 'deepslate_bricks')
            elif e <= 1.45:
                r.set(15, v, y, 'verdant_froglight' if (v + y) % 3 == 0 else 'polished_deepslate')
                r.set(16, v, y, 'deepslate_bricks')
    for y in range(2, 9):
        for v in (-1, 0, 1):
            r.set(14, v, y, 'iron_block' if v == 0 else 'quartz_block')
    for v in range(-4, 5):
        r.set(14, v, 9, 'gold_block')
    both(r, 14, 4, 8, 'gold_block')
    r.set(14, 0, 10, 'stripped_dark_oak_wood')
    r.set(14, 0, 11, 'brown_terracotta')
    r.set(14, 0, 12, 'gold_block')
    r.set(14, 0, 13, 'redstone_block')
    dais(d, 'deepslate_bricks', 'deepslate_brick_stairs', 'polished_deepslate')
    both(r, 10, 3, 2, 'skull_candles')
    both(r, 5, 5, 1, 'soul_campfire[lit=true]')
    for u in (3, 8):
        chandelier(d, u, 7, 5, 'soul_lantern[hanging=true]', 7) if False else both(r, u, 6, 1, 'soul_lantern[hanging=false]')
    d.lectern(2, 4, 1, 'draugr')
    d.dweller(4, -5, 1, 'minion_grave_thrall', 'muster', 1.0, 0, 'R')
    d.dweller(4, 5, 1, 'minion_grave_thrall', 'muster', 1.0, 0, 'L')
    d.dweller(8, -5, 1, 'minion_draugr_archer', 'muster', 1.0, 0, 'B')
    d.emit(7, 0, 4, 'white_ash', 12, (10, 12, 4), 0, 4)
    d.emit(5, -5, 2, 'soul', 1, (.2, .2, .5), .02, 18)
    d.sound(7, 0, 3, 'ambient.soul_sand_valley.mood', 200, .8)
    d.sound(5, 0, 1, 'block.chain.step', 90, .7, .6)
    d.react('approach', 10, 0, 4, 'soul', 40, (2, 5, 2), .05, sound='entity.skeleton.ambient', volume=1.2, pitch=.5)
    d.react('swear', 10, 0, 5, 'soul_fire_flame', 160, (3, 6, 4), .08, sound='entity.wither.ambient', volume=.8, pitch=.6)
    d.react('swear', 6, 0, 3, 'soul', 60, (8, 8, 2), .06, sound='event.raid.horn', volume=30, pitch=.7)


# =========================================================================== Frostfang: the winter yard

def frost(d):
    r = d.r
    def wall(u, v, y):
        return 'blue_ice' if noise(u + v, y, 3, 21) > .62 else 'packed_ice' if noise(u + v, y, 3, 22) > .4 else 'stone'
    shell(d, lambda u, v: 'spruce_planks' if abs(v) <= 1 and u < 9 else 'packed_ice' if 2.2 < math.hypot(u - 5, v - 4) < 3.4 else 'blue_ice' if math.hypot(u - 5, v - 4) <= 2.2 else 'snow_block',
          wall, 7)
    for u, v in cells():                                                  # ragged cliffs: deeper at the back and the sides
        rise = int(noise(u, v, 3, 25) * 4) + (u - 9 if u > 12 else 0)
        if (abs(v) == 7 or u == 15) and u > 2:
            for y in range(1, 3 + rise):
                r.set(u, v, y, wall(u, v, y))
            r.set(u, v, 3 + rise, 'snow_block')
    for v, top in ((-6, 9), (-4, 7), (-2, 10), (0, 12), (2, 9), (4, 11), (6, 8)):    # the fangs of winter
        for y in range(1, top + 1):
            r.set(15, v, y, 'blue_ice' if y > top - 3 else 'packed_ice')
            if y < top - 3:
                r.set(15, v + 1, y, 'packed_ice')
    for u in (5, 8):                                                      # the lodge: two low frames and their hides
        for k in range(3):
            r.set(u, -7 + k, 1 + k, 'stripped_spruce_log[axis=y]')
        r.set(u, -4, 3, 'stripped_spruce_log[axis=U]')
    for u in (6, 7):
        r.set(u, -5, 3, 'stripped_spruce_log[axis=U]')
        r.set(u, -7, 1, 'brown_wool')
        r.set(u, -6, 2, 'white_wool')
    dais(d, 'packed_ice', 'diorite_stairs', 'blue_ice')
    both(r, 10, 3, 2, 'soul_lantern[hanging=false]')
    r.set(4, -4, 1, 'frost_hearth[facing=B]')
    for u, v, b in ((2, -6, 'frost_fur_pallet[facing=F]'), (8, -6, 'frost_pelt_rack[facing=R]'), (7, -5, 'frost_stew_cauldron'),
                    (8, 6, 'frost_totem_pole[facing=B]'), (2, 6, 'frost_rune_stone[facing=B]'), (12, 6, 'frost_wolf_statue[facing=B]'),
                    (12, -6, 'frost_wolf_statue[facing=B]'), (3, 2, 'rime_crystal[facing=up]'), (9, 5, 'rime_crystal[facing=up]')):
        r.set(u, v, 1, b)
    d.lectern(2, 4, 1, 'frost')
    d.dweller(5, -6, 1, 'npc_frostfang_smith', 'work', 1.0, 0, 'F')
    d.dweller(7, 3, 1, 'minion_frost_wolf', 'stroll', 1.0, 3, 'F')
    d.dweller(8, -3, 1, 'minion_frost_wolf', 'sit', 1.0, 0, 'B')
    d.emit(8, 0, 9, 'snowflake', 16, (12, 13, 3), .02, 3)
    d.emit(4, -4, 2, 'campfire_cosy_smoke', 1, (.2, .2, 0), 0, 16)
    d.sound(4, -4, 1, 'block.campfire.crackle', 30, .8)
    d.sound(10, 0, 2, 'block.powder_snow.step', 100, .8)
    d.react('approach', 10, 0, 4, 'snowflake', 120, (3, 5, 3), .15, sound='noctis:art.howl', volume=1.5, pitch=.5)
    d.react('swear', 10, 0, 5, 'snowflake', 300, (5, 8, 4), .35, sound='entity.player.hurt_freeze', volume=1.5, pitch=.5)
    d.react('swear', 10, 0, 3, 'end_rod', 80, (4, 6, 2), .1, sound='noctis:art.howl', volume=3, pitch=.4)


# =========================================================================== Moonhowl: the meadow under the crescent

def moonhowl(d):
    r = d.r
    def wall(u, v, y):
        return 'mossy_cobblestone' if noise(u + v, y, 2, 31) > .5 else 'mossy_stone_bricks'
    shell(d, lambda u, v: 'calcite' if 2.4 < math.hypot(u - 5, v) < 3.6 else 'pale_moss_block' if math.hypot(u - 5, v) < 5.4 else 'grass_block' if noise(u, v, 4, 5) > .4 else 'moss_block',
          wall, 3)
    for u, v in cells(3, 7, 2):
        if math.hypot(u - 5, v) < 2.3:
            r.set(u, v, 0, 'water[level=0]')
            r.set(u, v, -1, 'calcite')
    for u, v, high in ((2, -6, 3), (6, -6, 4), (10, -6, 5), (2, 6, 4), (6, 6, 3), (10, 6, 5)):
        column(r, u, v, 1, high, 'stone')
        column(r, u, v - 1 if v > 0 else v + 1, 1, high - 2, 'mossy_cobblestone')
        r.set(u, v, high + 1, 'howl_stone' if high == 5 else 'stone_button[face=floor,facing=B]')
    for v in range(-8, 9):                                                # the crescent, taller than the walls
        for y in range(1, 16):
            outer = math.hypot(v, y - 8)
            inner = math.hypot(v - 3.2, y - 9.6)
            if outer <= 7.4 and inner > 5.6:
                r.set(15, v, y, 'pearlescent_froglight' if inner <= 6.6 else 'calcite')
            if y <= 2 and abs(v) <= 6:
                r.set(15, v, y, 'calcite')
    for u, v in ((13, -6), (13, 6), (4, -7), (12, -7), (4, 7), (12, 7)):   # pale trees along the walls
        column(r, u, v, 1, 4, 'stripped_pale_oak_log[axis=y]')
        for du in (-1, 0, 1):
            for dv in (-1, 0, 1):
                if 1 <= u + du <= 15 and abs(v + dv) <= 7:
                    r.set(u + du, v + dv, 5, 'pale_oak_leaves[persistent=true]')
        r.set(u, v, 6, 'pale_oak_leaves[persistent=true]')
    dais(d, 'calcite', 'diorite_stairs', 'quartz_bricks')
    both(r, 10, 3, 2, 'amethyst_cluster[facing=up]')
    for u, v in ((2, 2), (3, -3), (7, 4), (8, -4), (4, 5), (8, 2)):
        r.set(u, v, 1, 'oxeye_daisy')
    r.set(3, -5, 1, 'campfire[lit=true]')
    r.set(2, -4, 1, 'stripped_oak_log[axis=U]')
    d.lectern(2, 4, 1, 'moonhowl')
    d.dweller(8, 3, 1, 'minion_spirit_wolf', 'circle:5:0:4', .9, 4)
    d.dweller(3, -2, 1, 'minion_spirit_wolf', 'circle:5:0:4', .8, 4)
    d.dweller(3, -6, 1, 'npc_frostfang_scholar', 'sit', 1.0, 0, 'R')
    d.emit(5, 0, 1.2, 'end_rod', 1, (3, 3, 0), .002, 9)
    d.emit(8, 0, 3, 'firefly', 5, (12, 12, 3), 0, 6)
    d.emit(14, 0, 9, 'end_rod', 2, (.5, 7, 7), .004, 6)
    d.sound(8, 0, 3, 'noctis:art.howl', 280, .7, .5)
    d.sound(3, -5, 1, 'block.campfire.crackle', 35, .7)
    d.react('approach', 10, 0, 4, 'dust:ffffff:1.2', 60, (2, 3, 4), sound='noctis:art.howl', volume=2, pitch=.45)
    d.react('swear', 10, 0, 7, 'end_rod', 200, (2, 3, 8), .12, sound='block.beacon.activate', volume=1.5, pitch=1.2)


# =========================================================================== Bloodmaw Ravagers: the den under the door

def bloodmaw(d):
    r = d.r
    def wall(u, v, y):
        return ('red_sandstone', 'red_terracotta', 'terracotta', 'orange_terracotta', 'red_terracotta', 'brown_terracotta', 'red_sandstone')[y % 7]
    shell(d, lambda u, v: 'red_terracotta' if int(math.hypot(u - 5, v)) % 4 == 0 else 'red_sandstone', wall, 5, lambda u, v: 'brown_terracotta' if u % 4 else 'stripped_dark_oak_log[axis=V]')
    for u, v in cells(2, 8, 3):                                           # the pit of bones
        if math.hypot(u - 5, v) < 3.1:
            r.set(u, v, 0, 'air')
            r.set(u, v, -1, pick(('coarse_dirt', 'netherrack', 'coarse_dirt'), u, v))
            r.set(u, v, -2, 'stone')
            if h(u, v, 41) < .25:
                r.set(u, v, 0, pick(('scattered_bones', 'skull_pile', 'bone_pile'), u, v, 1))
    for u in (2, 8):
        for s in (-1, 1):
            column(r, u, s * 4, 1, 4, 'stripped_dark_oak_log[axis=y]')
            r.set(u, s * 4, 5, 'stripped_dark_oak_log[axis=U]')
    for v in range(-7, 8):                                                # the jaw
        for y in range(1, 6):
            rr = math.hypot(v / 1.25, y - 2.5)
            r.set(15, v, y, 'black_concrete' if rr < 3.9 else 'red_nether_bricks')
        r.set(14, v, 5, 'bone_block[axis=V]')
        if v % 2 == 0:
            r.set(14, v, 4, 'bone_block[axis=y]')
            if abs(v) >= 4:
                r.set(14, v, 3, 'bone_block[axis=y]')
    for v in (-5, -3, 3, 5):
        r.set(14, v, 1, 'bone_block[axis=y]')
    both(r, 14, 7, 1, 'bone_block[axis=y]')
    both(r, 14, 7, 2, 'bone_block[axis=y]')
    both(r, 14, 7, 3, 'bone_block[axis=y]')
    dais(d, 'red_nether_bricks', 'red_nether_brick_stairs', 'nether_wart_block')
    both(r, 10, 3, 2, 'skull_candles')
    for s in (-1, 1):
        r.set(11, s * 7, 0, 'magma_block')
        r.set(5, s * 7, 0, 'magma_block')
        r.set(8, s * 6, 1, 'campfire[lit=true]')
        for u in (4, 10, 12):
            r.set(u, s * 7, 1, 'sharpened_stake')
    r.set(3, -6, 1, 'skull_pike')
    r.set(3, 6, 1, 'skull_pike')
    d.lectern(2, -6, 1, 'bloodmaw')
    d.dweller(5, 0, -0, 'minion_ravager_wolf', 'stroll', .9, 2, 'R')
    d.dweller(7, -6, 1, 'fiend_feral_brute', 'work', .8, 0, 'R')
    d.dweller(10, 6, 1, 'npc_ashen', 'stand', 1.0, 0, 'L')
    d.emit(5, 0, 1, 'ash', 8, (5, 5, 2), 0, 4)
    d.emit(8, 6, 2, 'flame', 2, (.3, .3, .5), .04, 6)
    d.emit(8, -6, 2, 'flame', 2, (.3, .3, .5), .04, 6)
    d.emit(8, 0, 3, 'crimson_spore', 10, (12, 12, 4), 0, 4)
    d.sound(8, -6, 2, 'block.note_block.basedrum', 14, .5, .5)
    d.sound(5, 0, 0, 'noctis:art.howl', 170, .5, .4)
    d.react('approach', 10, 0, 3, 'flame', 50, (3, 5, .5), .08, sound='entity.ravager.roar', volume=.8, pitch=.7)
    d.react('swear', 12, 0, 3, 'flame', 200, (1, 6, 3), .12, sound='entity.ravager.roar', volume=2, pitch=.4)
    d.react('swear', 5, 0, 1, 'angry_villager', 30, (5, 5, 2), sound='noctis:art.howl', volume=3, pitch=.4)


# =========================================================================== Thornhide Circle: the grove of the Heart Tree

def thornhide(d):
    r = d.r
    def wall(u, v, y):
        n = noise(u + v, y, 2, 51)
        return 'mangrove_roots' if n > .66 else 'mossy_cobblestone' if y < 3 else 'dark_oak_wood' if n > .42 else 'oak_leaves[persistent=true]'
    shell(d, lambda u, v: 'rooted_dirt' if abs(v) <= 1 else 'grass_block' if noise(u, v, 3, 52) > .5 else 'moss_block', wall, 6,
          lambda u, v: 'flowering_azalea_leaves[persistent=true]' if h(u, v, 53) < .14 else 'oak_leaves[persistent=true]')
    for v in range(-7, 8):                                                # the brook
        u = 5 + int(round(math.sin(v / 2.2)))
        r.set(u, v, -1, 'mud')
        r.set(u, v, 0, 'dark_oak_planks' if abs(v) <= 1 else 'water[level=0]')
    for u, v in cells(12, 15, 4):                                         # the Heart Tree, hollow and lit
        m = math.hypot(u - 14.5, v)
        if m <= 3.6:
            for y in range(1, 8):
                if m > 2.0 - (y == 7):
                    r.set(u, v, y, 'oak_log[axis=y]' if (u + v) % 3 else 'dark_oak_wood')
    for y in range(2, 6):
        for v in (-1, 0, 1):
            r.set(15, v, y, 'verdant_froglight' if (y + v) % 2 else 'moss_block')
    for s in (-1, 1):                                                     # leaning trunks and lanterns
        for u in (3, 9):
            for k in range(6):
                r.set(u, s * (7 - k // 2), 1 + k, 'oak_log[axis=y]')
    dais(d, 'moss_block', 'mossy_cobblestone_stairs', 'mangrove_roots')
    both(r, 10, 3, 2, 'flowering_azalea')
    for u, v, b in ((2, 3, 'fern'), (3, -4, 'allium'), (7, 4, 'poppy'), (8, -3, 'blue_orchid'), (2, -5, 'fern'), (7, -6, 'flowering_azalea'), (8, 6, 'brown_mushroom')):
        r.set(u, v, 0, 'grass_block')
        r.set(u, v, 1, b)
    r.set(8, -5, 1, 'cauldron')
    r.set(3, 5, 1, 'composter')
    for u, v in ((3, -2), (8, 2), (12, -5), (12, 5)):
        chandelier(d, u, v, 5, 'lantern[hanging=true]', 7)
    d.lectern(2, -3, 1, 'thornhide')
    d.dweller(7, 3, 1, 'minion_thorn_stag', 'stroll', .9, 2.5, 'R')
    d.dweller(8, -3, 1, 'fiend_briar_hound', 'sit', 1.0, 0, 'L')
    d.dweller(7, -5, 1, 'npc_thorns_alchemist', 'work', 1.0, 0, 'R')
    d.emit(8, 0, 5, 'spore_blossom_air', 10, (10, 11, 3), 0, 4)
    d.emit(13, 0, 4, 'composter', 4, (2, 4, 3), 0, 7)
    d.sound(5, 5, 1, 'block.water.ambient', 40, .8)
    d.sound(8, 0, 4, 'block.azalea_leaves.step', 70, .7, .8)
    d.react('approach', 10, 0, 3, 'happy_villager', 100, (2, 5, 3), .1, sound='block.moss.break', volume=2, pitch=.5)
    d.react('swear', 10, 0, 4, 'cherry_leaves', 120, (5, 8, 4), sound='block.roots.break', volume=2, pitch=.4)
    d.react('swear', 10, 0, 3, 'happy_villager', 160, (4, 8, 4), .2, sound='entity.warden.heartbeat', volume=2, pitch=.5)


# =========================================================================== Bjornheim: the mead hall

def bjorn(d):
    r = d.r
    def wall(u, v, y):
        return 'cobblestone' if y == 1 else 'stripped_dark_oak_log[axis=y]' if u % 3 == 0 or (u == 16 and v % 3 == 0) else 'spruce_planks' if y < 5 else 'dark_oak_planks'
    shell(d, lambda u, v: 'spruce_planks' if abs(v) < 5 else 'stripped_spruce_wood', wall, 6,
          lambda u, v: 'stripped_dark_oak_log[axis=V]' if u % 3 == 0 else 'spruce_planks')
    for u in (3, 6, 9, 12):                                               # the roof frame
        for s in (-1, 1):
            column(r, u, s * 6, 1, 5, 'stripped_spruce_log[axis=y]')
            r.set(u, s * 5, 5, 'stripped_dark_oak_log[axis=V]')
            r.set(u, s * 4, 6, 'stripped_dark_oak_log[axis=V]')
    for u in range(3, 8):                                                 # the long fire
        r.set(u, 0, 0, 'cobblestone')
        both(r, u, 1, 1, 'cobblestone_slab')
        r.set(u, 0, 1, 'campfire[lit=true]')
    for s in (-1, 1):                                                     # boards and benches
        for u in range(3, 8):
            r.set(u, s * 4, 1, 'spruce_slab[type=top]')
            r.set(u, s * 5, 1, 'spruce_stairs[facing=%s]' % ('R' if s > 0 else 'L'))
        r.set(4, s * 4, 2, 'cake')
        r.set(6, s * 4, 2, 'candle[candles=3,lit=true]')
        for u, c in ((2, 'red'), (8, 'blue'), (11, 'red')):
            for y in range(2, 6):
                r.set(u, s * 7, y, c + '_wool' if y < 5 else 'yellow_wool')
    for v in range(-5, 6):                                                # the gable: shields and the dragon prow
        for y in range(1, 7):
            if y in (2, 3) and v % 3 == 0 and abs(v) >= 3:
                r.set(15, v, y, 'bjorn_crest[facing=B]')
    for y in range(1, 6):
        r.set(15, 0, y, 'stripped_dark_oak_log[axis=y]')
    r.set(14, 0, 5, 'stripped_dark_oak_log[axis=U]')
    r.set(14, 0, 6, 'dark_oak_planks')
    r.set(13, 0, 6, 'dark_oak_stairs[facing=F,half=top]')
    both(r, 15, 1, 5, 'gold_block')
    both(r, 15, 2, 4, 'white_wool')
    dais(d, 'spruce_planks', 'spruce_stairs', 'dark_oak_planks')
    both(r, 10, 3, 2, 'campfire[lit=true]')
    r.set(2, -6, 1, 'barrel[facing=up]')
    r.set(2, -7, 1, 'barrel[facing=up]')
    r.set(9, -7, 1, 'bjorn_hutch[facing=R]')
    r.set(9, 7, 1, 'bjorn_wares[facing=L]')
    r.set(10, 7, 1, 'bjorn_trunk[facing=L]')
    chandelier(d, 9, 0, 4, 'antler_chandelier[facing=north]', 7)
    d.lectern(2, 4, 1, 'bjorn')
    d.dweller(8, -3, 1, 'npc_bjorn_merchant', 'host', 1.0, 0, 'R')
    d.dweller(9, 3, 1, 'npc_bjorn_smith', 'stroll', 1.0, 2, 'L')
    d.dweller(5, -6, 1, 'npc_bjorn_scholar', 'sit', 1.0, 0, 'F')
    d.dweller(8, 6, 1, 'minion_pine_bear', 'sit', .9, 0, 'L')
    d.emit(5, 0, 2, 'flame', 3, (.4, .4, 2), .02, 5)
    d.emit(5, 0, 4, 'campfire_cosy_smoke', 2, (3, .5, 1), 0, 9)
    d.sound(5, 0, 1, 'block.campfire.crackle', 20, 1)
    d.sound(6, -5, 2, 'entity.villager.ambient', 190, .4, .6)
    d.react('approach', 10, 0, 3, 'flame', 50, (3, 5, 1), .06, sound='event.raid.horn', volume=20, pitch=1.0)
    d.react('swear', 10, 0, 4, 'flame', 200, (3, 6, 4), .15, sound='event.raid.horn', volume=40, pitch=.8)
    d.react('swear', 8, 0, 3, 'firework', 60, (8, 8, 2), .1, sound='entity.player.levelup', volume=2, pitch=.6)


# =========================================================================== Dawn Order: the chapel of the sun

def dawn(d):
    r = d.r
    def wall(u, v, y):
        return 'smooth_sandstone' if y <= 2 else 'quartz_pillar[axis=y]' if u % 4 == 1 else 'yellow_stained_glass' if u % 4 == 3 and 3 <= y <= 5 and abs(v) == 8 else 'calcite'
    shell(d, lambda u, v: 'gold_block' if abs(v) == 2 and u < 9 else 'cut_sandstone' if (u // 2 + (v + 8) // 2) % 2 else 'smooth_sandstone', wall, 6,
          lambda u, v: 'gold_block' if u % 4 == 1 and v % 4 == 0 else 'cut_sandstone')
    for s in (-1, 1):
        for u in (3, 7, 11):
            column(r, u, s * 6, 1, 5, 'quartz_pillar[axis=y]')
            r.set(u, s * 6, 6, 'chiseled_quartz_block')
        for u in (3, 5, 7):                                               # pews
            for q in (3, 4, 5):
                r.set(u, s * q, 1, 'dawn_pew_middle[facing=B]')
    for v in range(-6, 7):                                                # the sunburst
        for y in range(1, 7):
            m = math.hypot(v, y - 4)
            ang = math.degrees(math.atan2(y - 4, v)) % 30
            if m < 2.2:
                r.set(15, v, y, 'ochre_froglight' if m < 1.2 else 'gold_block')
            elif ang < 9 or ang > 27:
                r.set(15, v, y, 'gold_block')
            elif m < 6.4:
                r.set(15, v, y, 'orange_terracotta' if m > 4.4 else 'yellow_terracotta')
    dais(d, 'smooth_quartz', 'quartz_stairs', 'gold_block')
    both(r, 10, 3, 2, 'candle[candles=4,lit=true]')
    both(r, 13, 4, 2, 'hunter_brazier[lit=true]')
    r.set(9, -7, 1, 'dawn_armour_stand[facing=R]')
    r.set(9, 7, 1, 'dawn_rifle_rack[facing=L]')
    chandelier(d, 6, 0, 5, 'dawn_grand_chandelier', 7)
    d.lectern(2, -6, 1, 'dawn')
    d.dweller(8, -2, 1, 'npc_dawn_noble', 'kneel', 1.0, 0, 'F')
    d.dweller(8, 2, 1, 'npc_dawn', 'kneel', 1.0, 0, 'F')
    d.dweller(9, 6, 1, 'dawnwarden_guard0', 'work', 1.0, 0, 'R')
    d.emit(8, 0, 4, 'end_rod', 2, (10, 7, 4), .003, 8)
    d.emit(14, 0, 4, 'end_rod', 3, (.3, 5, 4), .01, 5)
    d.sound(10, 0, 4, 'block.bell.resonate', 300, .5, 1.3)
    d.sound(8, 0, 4, 'block.beacon.ambient', 90, .5, 1.5)
    d.react('approach', 10, 0, 4, 'end_rod', 100, (1, 2, 4), .02, sound='block.bell.use', volume=1.2, pitch=1.2)
    d.react('swear', 10, 0, 5, 'end_rod', 250, (1.5, 1.5, 8), .08, sound='block.bell.use', volume=3, pitch=.8)
    d.react('swear', 10, 0, 4, 'dust:ffd84a:2.0', 160, (5, 7, 4), sound='block.beacon.activate', volume=2, pitch=1)


# =========================================================================== Gunwardens: the muster yard

def gunwarden(d):
    r = d.r
    def wall(u, v, y):
        return 'spruce_log[axis=y]' if y < 5 + (u + v) % 2 else 'air'
    shell(d, lambda u, v: 'polished_andesite' if abs(v) <= 1 else 'spruce_planks' if abs(v) >= 5 else 'packed_mud', wall, 6)
    for s in (-1, 1):                                                     # the walk on the palisade
        for u in range(2, 15):
            r.set(u, s * 7, 4, 'spruce_slab[type=top]')
            r.set(u, s * 6, 4, 'spruce_slab[type=top]')
            if u % 4 == 2:
                column(r, u, s * 6, 1, 3, 'stripped_spruce_log[axis=y]')
                r.set(u, s * 6, 5, 'lantern[hanging=false]')
    for s in (-1, 1):                                                     # the watchtower over the altar
        column(r, 14, s * 4, 1, 9, 'stripped_spruce_log[axis=y]')
        column(r, 11, s * 4, 1, 9, 'stripped_spruce_log[axis=y]')
    for u in range(11, 15):
        for v in range(-4, 5):
            r.set(u, v, 7, 'spruce_planks')
            if u in (11, 14) or abs(v) == 4:
                r.set(u, v, 8, 'spruce_fence')
    for k in range(3):
        for u in range(11 + k // 2, 15 - (k + 1) // 2):
            for v in range(-4 + k, 5 - k):
                r.set(u, v, 10 + k, 'dark_oak_planks')
    both(r, 14, 6, 2, 'target')
    both(r, 14, 5, 2, 'target')
    both(r, 14, 6, 1, 'hay_block[axis=y]')
    both(r, 14, 5, 1, 'hay_block[axis=y]')
    dais(d, 'stone_bricks', 'stone_brick_stairs', 'spruce_log[axis=U]')
    both(r, 10, 3, 2, 'lantern[hanging=false]')
    r.set(3, -5, 1, 'dawn_gunsmith_bench[facing=R]')
    r.set(5, -5, 1, 'anvil[facing=east]')
    r.set(7, -5, 1, 'campfire[lit=true]')
    r.set(3, 5, 1, 'dawn_ammunition_crates[facing=L]')
    r.set(5, 5, 1, 'dawn_bastion_cannon[facing=B]')
    r.set(7, 5, 1, 'dawn_training_dummy[facing=B]')
    r.set(8, -6, 1, 'barrel[facing=up]')
    d.lectern(2, 4, 1, 'gunwarden')
    d.dweller(12, 0, 8, 'dawnwarden_guard1', 'watch', 1.0, 0, 'B')
    d.dweller(5, -4, 1, 'npc_dawn_smith', 'work', 1.0, 0, 'L')
    d.dweller(7, 3, 1, 'dawnwarden_guard2', 'aim', 1.0, 0, 'F')
    d.dweller(5, 7, 5, 'dawnwarden_guard0', 'stroll', 1.0, 3, 'F')
    d.emit(7, -5, 2, 'campfire_cosy_smoke', 1, (.2, .2, 0), 0, 16)
    d.emit(7, 0, 2, 'dust:8a7060:1.2', 4, (10, 10, 2), 0, 7)
    d.sound(5, -5, 2, 'block.anvil.land', 85, .15, 1.6)
    d.sound(7, -5, 1, 'block.campfire.crackle', 32, .8)
    d.react('approach', 7, 5, 2, 'large_smoke', 30, (1, 3, 1), .02, sound='entity.generic.explode', volume=.35, pitch=1.6)
    d.react('swear', 10, -3, 9, 'explosion', 2, (.3, .3, .2), sound='entity.generic.explode', volume=1.5, pitch=.7)
    d.react('swear', 10, 3, 9, 'explosion', 2, (.3, .3, .2), sound='entity.firework_rocket.large_blast', volume=2, pitch=.6, delay=8)
    d.react('swear', 10, 0, 5, 'firework', 100, (4, 6, 4), .12)


# =========================================================================== Arcanum: the observatory library

def arcanum(d):
    r = d.r
    def wall(u, v, y):
        return 'waxed_cut_copper' if y in (1, 6) else 'dark_prismarine' if u % 4 == 1 or (u == 16 and v % 4 == 0) else 'bookshelf'
    def floor(u, v):
        m = math.hypot(u - 6, v)
        return 'pearlescent_froglight' if m < .8 else 'waxed_cut_copper' if 4.6 < m < 5.4 else 'polished_blackstone' if m < 6 else 'dark_prismarine'
    shell(d, floor, wall, 6, lambda u, v: 'pearlescent_froglight' if h(u, v, 77) < .05 else 'deepslate_tiles')
    for v in range(-7, 8):                                                # the armillary, standing behind the altar
        for y in range(1, 7):
            m = math.hypot(v, (y - 3.6) * 1.55)
            r.set(15, v, y, 'black_concrete' if m < 6.6 else 'dark_prismarine')
            if 4.0 < m <= 5.0:
                r.set(14, v, y, 'gold_block')
            elif 2.2 < m <= 2.9:
                r.set(14, v, y, 'waxed_weathered_cut_copper')
            elif m <= 1.2:
                r.set(14, v, y, 'ochre_froglight')
    both(r, 14, 3, 4, 'iron_chain[axis=V]')
    both(r, 14, 2, 4, 'iron_chain[axis=V]')
    r.set(14, -7, 5, 'lapis_block')
    r.set(14, 7, 2, 'redstone_block')
    for s in (-1, 1):
        for u in (4, 8, 12):
            column(r, u, s * 7, 1, 5, 'bookshelf')
            r.set(u, s * 6, 1, 'waxed_copper_block') if u == 12 else None
    dais(d, 'prismarine_bricks', 'dark_prismarine_stairs', 'waxed_copper_block')
    both(r, 10, 3, 2, 'end_rod[facing=up]')
    r.set(3, -6, 1, 'penitent_scriptorium_desk[facing=R]')
    r.set(3, 6, 1, 'library_map_table[facing=L]')
    r.set(6, -6, 1, 'library_globe[facing=R]')
    r.set(6, 6, 1, 'library_orrery[facing=L]')
    r.set(9, -6, 1, 'library_scroll_rack[facing=R]')
    r.set(9, 6, 1, 'enchanting_table')
    both(r, 2, 3, 1, 'gothic_candelabra[facing=B]')
    chandelier(d, 6, 0, 4, 'lantern[hanging=true]', 7)
    d.lectern(2, 5, 1, 'arcanum')
    d.dweller(4, -5, 1, 'npc_penitent_scholar', 'work', 1.0, 0, 'R')
    d.dweller(8, 4, 1, 'minion_homunculus', 'stroll', 1.0, 2, 'L')
    d.dweller(7, -3, 1, 'minion_homunculus', 'stroll', .8, 2, 'F')
    d.emit(6, 0, 4, 'glow', 4, (8, 8, 3), 0, 12)
    d.sound(8, 0, 4, 'block.beacon.ambient', 80, .6, 1.8)
    d.sound(9, 6, 1, 'block.enchantment_table.use', 210, .4, .8)
    d.react('approach', 10, 0, 4, 'enchant', 120, (2, 4, 3), 2.0, sound='block.enchantment_table.use', volume=1.5, pitch=1.2)
    d.react('swear', 8, 0, 5, 'firework', 140, (1, 1, 1), .45, sound='entity.illusioner.cast_spell', volume=2, pitch=1.2)
    d.react('swear', 10, 0, 3, 'dust:4affe8:2.0', 160, (4, 6, 4), sound='block.beacon.activate', volume=2, pitch=1.6)


# =========================================================================== Nightblades: the alley under the clock

def nightblade(d):
    r = d.r
    def wall(u, v, y):
        bay = (u - 1) // 5
        if u == 16:
            return 'deepslate_bricks'
        if y in (2, 3, 6) and u % 5 in (2, 3):
            return 'purple_stained_glass' if bay % 2 else 'orange_stained_glass'
        if u % 5 == 0 or y == 4:
            return 'stripped_dark_oak_log[axis=y]'
        return ('bricks', 'deepslate_bricks', 'polished_blackstone_bricks')[(bay + (v > 0)) % 3]
    shell(d, lambda u, v: 'polished_blackstone' if abs(v) == 3 else 'cobbled_deepslate' if abs(v) < 3 else 'deepslate_tiles', wall, 8)
    for u in range(1, 16):
        for s in (-1, 1):
            r.set(u, s * 7, 9 + (u % 5 in (2, 3)), 'deepslate_tiles') if False else r.set(u, s * 8, 9, 'deepslate_tile_stairs[facing=%s]' % ('R' if s > 0 else 'L'))
    for u in range(2, 8):                                                 # the gutter
        r.set(u, 4, -1, 'deepslate')
        r.set(u, 4, 0, 'water[level=0]')
    for u, y in ((3, 6), (7, 6)):                                         # washing lines, lanterns on them
        for v in range(-7, 8):
            r.set(u, v, y, 'iron_chain[axis=V]')
        for v in (-5, 4):
            r.set(u, v, y - 1, 'soul_lantern[hanging=true]')
    for u in (14, 15):                                                    # the clock tower
        for v in range(-4, 5):
            for y in range(1, 16):
                if u == 15 or abs(v) == 4 or y > 7:
                    r.set(u, v, y, 'polished_blackstone_bricks' if abs(v) == 4 or y == 15 else 'deepslate_bricks')
    for v in range(-4, 5):
        for y in range(7, 16):
            m = math.hypot(v, y - 11)
            if m <= 4.2:
                b = 'black_concrete' if m > 3.4 else 'quartz_block'
                if (v == 0 and 11 <= y <= 13) or (y == 11 and 0 <= v <= 2):
                    b = 'black_concrete'
                r.set(14, v, y, b)
    for k in range(4):
        for v in range(-4 + k, 5 - k):
            r.set(14, v, 16 + k, 'deepslate_tiles')
            r.set(15, v, 16 + k, 'deepslate_tiles')
    dais(d, 'polished_blackstone', 'polished_blackstone_stairs', 'gilded_blackstone')
    both(r, 10, 3, 2, 'soul_lantern[hanging=false]')
    r.set(4, -6, 1, 'dark_oak_fence')
    r.set(4, -6, 2, 'dark_oak_pressure_plate')
    r.set(3, -6, 1, 'dark_oak_stairs[facing=R]')
    r.set(5, -6, 1, 'barrel[facing=up]')
    r.set(5, -6, 2, 'candle[candles=2,lit=true]')
    r.set(6, 6, 1, 'barrel[facing=up]')
    r.set(8, -7, 1, 'target')
    r.set(8, 6, 1, 'hay_block[axis=y]')
    d.lectern(2, -3, 1, 'nightblade')
    d.dweller(3, -5, 1, 'npc_penitent_merchant', 'sit', 1.0, 0, 'R')
    d.dweller(8, -5, 1, 'npc_cinder_merchant', 'stand', 1.0, 0, 'R')
    d.dweller(8, 4, 1, 'fiend_mirror_double', 'stroll', .9, 2, 'B')
    d.dweller(6, 7, 10, 'minion_shadow_clone', 'vanish', 1.0, 0, 'L')
    d.emit(7, 0, 10, 'falling_water', 14, (12, 12, 2), 0, 2)
    d.emit(7, 0, 1.1, 'splash', 8, (10, 7, 0), 0, 3)
    d.sound(7, 0, 6, 'weather.rain', 45, .35, 1.0)
    d.sound(13, 0, 11, 'block.note_block.hat', 20, .7, .5)
    d.react('approach', 10, 0, 3, 'large_smoke', 70, (2, 5, 1), .03, sound='entity.enderman.teleport', volume=.8, pitch=.5)
    d.react('swear', 10, 0, 4, 'squid_ink', 100, (2, 4, 2), .2, sound='entity.phantom.swoop', volume=2, pitch=.5)
    d.react('swear', 10, 0, 6, 'dust:b0182a:1.8', 160, (5, 6, 5), sound='block.bell.use', volume=3, pitch=.4)


DOMAINS = {f.__name__: f for f in (vesper, strigoi, lilin, draugr, frost, moonhowl, bloodmaw, thornhide, bjorn, dawn, gunwarden, arcanum, nightblade)}
