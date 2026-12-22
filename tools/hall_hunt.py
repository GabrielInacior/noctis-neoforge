"""The hunter wing: the chapel of the Dawn Order, the Gunwarden fort, the Arcanum's orrery library, the Nightblade alley."""
import math

from hall_core import hang, arch_top
from hall_lib import h, pick, noise


def box_cells():
    for u in range(1, 31):
        for v in range(-15, 16):
            yield u, v


# =========================================================================== Dawn Order: the chapel of first light

def dawn(d):
    r = d.r
    SU = 27
    for u, v in box_cells():                                              # white floor, gold rays running from the altar
        ang = math.degrees(math.atan2(v, SU - u))
        dist = math.hypot(SU - u, v)
        ray = abs(((ang + 9) % 18) - 9) < 2.2 and 5 < dist < 27
        r.set(u, v, 0, 'gold_block' if ray and abs(v) < 8 else 'cut_sandstone' if ray else 'smooth_quartz' if (u + v) % 2 else 'calcite')
    for u in range(0, 31):
        for v in (-15, 15):
            for y in range(1, 13):
                m = u % 6
                b = 'quartz_bricks' if y in (1, 12) else 'calcite'
                if m == 0:
                    b = 'quartz_pillar[axis=y]'
                elif 2 <= m <= 4 and 4 <= y <= 10 and not (y == 10 and m != 3):
                    b = 'yellow_stained_glass' if m == 3 else 'white_stained_glass'
                r.set(u, v, y, b)
                if 'glass' in b:
                    r.set(u, v + (1 if v > 0 else -1), y, 'ochre_froglight' if (u + y) % 3 == 0 else 'smooth_sandstone')
    # tall nave on quartz columns, clerestory above the aisles, pointed vault with gold ribs
    top = lambda v: 17 + int(round(6 * math.sqrt(max(0, 1 - (abs(v) / 9.5) ** 1.6))))
    for u in range(1, 30):
        for s in (-1, 1):
            for v in range(9, 15):
                r.set(u, s * v, 12 + (14 - v) // 3, 'smooth_sandstone' if u % 6 else 'quartz_bricks')
                r.set(u, s * v, 13 + (14 - v) // 3, 'waxed_cut_copper')
            for y in range(13, 18):
                m = u % 6
                r.set(u, s * 9, y, 'yellow_stained_glass' if 2 <= m <= 4 and 14 <= y <= 16 else 'quartz_bricks')
        for v in range(-9, 10):
            y1 = top(v)
            y0 = min(y1, top(min(9, abs(v) + 1)) + 1)
            rib = u % 6 == 0
            for y in range(y0, y1 + 1):
                r.set(u, v, y, 'gold_block' if rib else 'calcite' if abs(v) < 8 else 'smooth_quartz')
            if rib:
                r.set(u, v, y0 - 1, 'smooth_quartz')
    for v in range(-9, 10):                                               # the lower vault ends on the front gable
        for y in range(13, top(v) + 1):
            r.set(0, v, y, 'quartz_bricks')
    for u in (6, 12, 18, 24):
        for s in (-1, 1):
            r.set(u, s * 9, 1, 'chiseled_quartz_block')
            for y in range(2, 13):
                r.set(u, s * 9, y, 'quartz_pillar[axis=y]')
            r.set(u, s * 9, 13, 'chiseled_quartz_block')
            r.set(u, s * 8, 7, 'lantern[hanging=true]')
            r.set(u, s * 8, 8, 'smooth_quartz_slab[type=top]')
    for u in (9, 18):
        x, z = r.xz(u, 0)
        hang(r.w, x, z, 13, 'dawn_grand_chandelier')
    # the sunburst behind the altar, and the dome of light above it
    for v in range(-15, 16):
        for y in range(1, 26):
            if y > max(13 + (15 - abs(v)) // 2, top(v) if abs(v) <= 9 else 0):
                continue
            rr = math.hypot(v, y - 11)
            ang = math.degrees(math.atan2(y - 11, v)) % 22.5
            b = 'quartz_bricks' if y in (1,) or abs(v) == 9 else 'calcite'
            if rr < 2.4:
                b = 'ochre_froglight'
            elif rr < 3.6:
                b = 'gold_block'
            elif rr < 10.5 and (ang < 3.4 or ang > 19.1):
                b = 'gold_block' if rr < 8.5 else 'raw_gold_block'
            elif rr < 8.5 and abs(ang - 11.25) < 2.2:
                b = 'yellow_concrete'
            elif 3.6 <= rr < 5:
                b = 'yellow_stained_glass'
                r.set(31, v, y, 'ochre_froglight')
            r.set(30, v, y, b)
    d.emit(27, 0, 11, 'end_rod', 4, (.3, 5, 5), .01, 5)
    for u in (16, 22):                                                    # shafts of first light through the vault
        for dv in (-4, 4):
            for y in range(2, 20, 2):
                d.emit(u + (20 - y) / 6, dv * y / 20, y, 'dust:ffe9a0:1.0', 1, (.5, .5, .8), 0, 11)
    # pews, font, kneelers, the training corner and the armour of the fallen
    for u in (6, 8, 10, 12, 14, 16):
        for s in (-1, 1):
            r.set(u, s * 3, 1, 'dawn_pew_%s[facing=F]' % ('right' if s > 0 else 'left'))
            r.set(u, s * 4, 1, 'dawn_pew_middle[facing=F]')
            r.set(u, s * 5, 1, 'dawn_pew_middle[facing=F]')
            r.set(u, s * 6, 1, 'dawn_pew_%s[facing=F]' % ('left' if s > 0 else 'right'))
    for u in range(2, 21):
        for v in (-1, 0, 1):
            r.set(u, v, 1, 'yellow_carpet' if v == 0 else 'white_carpet')
    r.set(4, -4, 1, 'holy_water_font')
    r.set(4, 4, 1, 'holy_water_font')
    d.emit(4, -4, 2.2, 'bubble_pop', 2, (.3, .3, .1), 0, 12)
    for u, v, b in ((5, 12, 'dawn_training_dummy[facing=L]'), (8, 13, 'dawn_training_dummy[facing=L]'), (11, 12, 'dawn_training_dummy[facing=L]'),
                    (15, 13, 'dawn_rifle_rack[facing=L]'), (5, -13, 'dawn_armour_stand[facing=R]'), (8, -13, 'dawn_armour_stand[facing=R]'),
                    (11, -13, 'dawn_armour_stand[facing=R]'), (14, -13, 'dawn_trunk[facing=R]'), (16, -12, 'penitent_kneeler[facing=F]'),
                    (18, -12, 'penitent_kneeler[facing=F]'), (21, 12, 'penitent_candle_rack[facing=L]'), (21, -12, 'penitent_candle_rack[facing=R]'),
                    (19, 13, 'dawn_desk[facing=L]'), (23, 13, 'reliquary'), (23, -13, 'reliquary'), (26, 12, 'pale_angel_statue'), (26, -12, 'pale_angel_statue')):
        if b == 'pale_angel_statue':
            r.tall(u, v, 1, 'pale_angel_statue', 'B')
        else:
            r.set(u, v, 1, b)
    for u in (6, 12, 18):
        for s in (-1, 1):
            r.set(u + 2, s * 14, 3, 'dawn_banner[facing=%s]' % ('L' if s > 0 else 'R')) if False else r.set(u, s * 14, 8, 'dawn_banner[facing=%s]' % ('L' if s > 0 else 'R'))
    for u in range(22, 30):
        for v in range(-7, 8):
            r.set(u, v, 1, 'quartz_stairs[facing=F]' if u == 22 else 'smooth_quartz')
            if u >= 24 and abs(v) <= 5:
                r.set(u, v, 2, 'quartz_stairs[facing=F]' if u == 24 else 'gold_block' if abs(v) == 5 else 'smooth_quartz')
    d.altar(25, 0, 3)
    d.manifest(27, 0, 3)
    for v in (-4, 4):
        r.set(25, v, 3, 'hunter_brazier[lit=true]')
        for y in range(2, 6):
            r.set(28, v + (2 if v > 0 else -2), y, 'quartz_pillar[axis=y]')
        r.set(28, v + (2 if v > 0 else -2), 6, 'sun_lectern' if False else 'sunstone_lamp')
    d.lectern(3, 6, 1, 'dawn')
    d.dweller(17, -3, 1, 'npc_dawn_noble', 'kneel', 1.0, 0, 'F')
    d.dweller(17, 3, 1, 'npc_dawn', 'kneel', 1.0, 0, 'F')
    d.dweller(8, 11, 1, 'dawnwarden_guard0', 'work', 1.0, 0, 'R')
    d.dweller(22, -9, 1, 'npc_dawn_scholar', 'stroll', 1.0, 2, 'B')
    d.emit(14, 0, 9, 'end_rod', 3, (10, 7, 6), .003, 8)
    d.sound(25, 0, 5, 'block.bell.resonate', 300, .5, 1.3)
    d.sound(14, 0, 4, 'block.beacon.ambient', 90, .5, 1.5)
    d.react('approach', 25, 0, 8, 'end_rod', 120, (1, 2, 8), .02, sound='block.bell.use', volume=1.2, pitch=1.2)
    d.react('approach', 30, 0, 11, 'dust:fff0b0:1.6', 120, (.5, 8, 8), sound='block.beacon.power_select', volume=1, pitch=1.2)
    d.react('swear', 25, 0, 10, 'flash' if False else 'end_rod', 300, (1.5, 1.5, 10), .08, sound='block.bell.use', volume=3, pitch=.8)
    d.react('swear', 25, 0, 6, 'dust:ffd84a:2.0', 200, (6, 8, 5), sound='block.beacon.activate', volume=2, pitch=1)


# =========================================================================== Gunwardens: the fort on the frontier

def gunwarden(d):
    r = d.r
    for u, v in box_cells():
        n = noise(u, v, 4, 131)
        r.set(u, v, 0, 'coarse_dirt' if n > .55 else 'dirt_path' if n > .42 else 'packed_mud' if n > .25 else 'gravel')
    # palisade of sharpened logs on three sides
    for u in range(0, 31):
        for v in range(-15, 16):
            side = abs(v) == 15
            back = u == 30
            if not (side or back):
                continue
            top = 8 + ((u if side else v) % 2) + (2 if (u if side else v) % 6 == 0 else 0)
            for y in range(1, top):
                r.set(u, v, y, 'spruce_log[axis=y]' if (u + v) % 6 else 'stripped_spruce_log[axis=y]')
            r.set(u, v, top, 'spruce_fence' if (u + v) % 2 else 'spruce_slab')
    # catwalks along both walls, up by ladders
    for s in (-1, 1):
        for u in range(3, 27):
            for v in (13, 14):
                r.set(u, s * v, 5, 'spruce_planks')
            r.set(u, s * 13, 6, 'spruce_fence') if u % 8 != 4 else None
        for u in (3, 11, 19, 26):
            for y in range(1, 5):
                r.set(u, s * 13, y, 'spruce_fence')
        for y in range(1, 6):
            r.set(4, s * 12, y, 'ladder[facing=%s]' % ('R' if s > 0 else 'L')) if False else None
        for u in (7, 15, 23):
            r.set(u, s * 14, 7, 'wall_torch[facing=%s]' % ('L' if s > 0 else 'R'))
        for y in range(1, 6):
            r.set(9, s * 12, y, 'spruce_log[axis=y]') if y < 5 else r.set(9, s * 12, y, 'spruce_planks')
            r.set(9, s * 11, y, 'ladder[facing=%s]' % ('L' if s > 0 else 'R'))
        r.set(17, s * 14, 6, 'barrel[facing=up]')
        r.set(22, s * 14, 6, 'dawn_ammunition_crates[facing=%s]' % ('L' if s > 0 else 'R'))
    # the watchtower over the altar: four legs, a deck, a roof, a lantern that is never put out
    legs = [(23, -6), (23, 6), (29, -6), (29, 6)]
    for u, v in legs:
        for y in range(1, 15):
            r.set(u, v, y, 'stripped_spruce_log[axis=y]')
    for u, v in ((23, -5), (23, 5), (29, -5), (29, 5), (24, -6), (28, -6), (24, 6), (28, 6)):
        r.set(u, v, 8, 'spruce_stairs[facing=%s,half=top]' % ('F' if u <= 24 else 'B') if abs(v) == 6 else 'spruce_stairs[facing=%s,half=top]' % ('L' if v > 0 else 'R'))
    for u in range(22, 31):
        for v in range(-7, 8):
            r.set(u, v, 9, 'spruce_planks' if 23 <= u <= 29 and abs(v) <= 6 else 'spruce_slab[type=top]')
            if (u in (22, 30) or abs(v) == 7):
                r.set(u, v, 10, 'spruce_fence')
    for u, v in legs:
        for y in range(10, 14):
            r.set(u, v, y, 'spruce_fence')
    for k in range(5):
        for u in range(22 + k, 31 - k):
            for v in range(-7 + k, 8 - k):
                if u in (22 + k, 30 - k) or abs(v) == 7 - k:
                    face = 'F' if u == 22 + k else 'B' if u == 30 - k else 'R' if v < 0 else 'L'
                    r.set(u, v, 15 + k, 'dark_oak_stairs[facing=%s]' % face)
                    r.set(u, v, 14 + k, 'dark_oak_planks') if k else None
    for u, v in legs:
        r.set(u, v, 14, 'stripped_spruce_log[axis=y]')
    r.fill(26, 0, 19, 26, 0, 19, 'dark_oak_planks')
    for u in range(22, 31):
        r.set(u, 0, 20, 'dark_oak_slab')
    for y in (15, 16, 17, 18):
        r.set(26, 0, y, 'iron_chain')
    r.set(26, 0, 14, 'lantern[hanging=true]')
    for u, v in ((25, -1), (25, 1), (27, -1), (27, 1)):
        r.set(u, v, 10, 'campfire[lit=true]') if u == 27 else None
    r.set(23, -3, 10, 'dawn_bastion_cannon[facing=B]')
    r.set(23, 3, 10, 'dawn_bastion_cannon[facing=B]')
    r.set(22, -5, 11, 'brown_wool') if False else None
    for v, fl in ((-2, 'potted_cornflower'), (0, 'potted_poppy'), (2, 'potted_dandelion')):      # wildflowers on the sill
        r.set(22, v, 10, 'spruce_planks')
        r.set(22, v, 11, fl)
    for v in (-6, 6):
        r.set(29, v, 12, 'gunwarden_banner[facing=%s]' % 'B') if False else r.set(28, v, 12, 'gunwarden_banner[facing=B]')
    d.altar(24, 0, 1)
    d.manifest(27, 0, 1)
    for v in (-4, 4):
        r.set(23, v, 1, 'barrel[facing=up]')
        r.set(23, v, 2, 'lantern[hanging=false]')
    # the firing range down the right side: stalls, straw, targets that have been hit
    for v in (7, 9, 11):
        for y in (1, 2):
            r.set(20, v, y, 'hay_block[axis=y]' if y == 1 else 'target')
        r.set(5, v, 1, 'spruce_fence')
        r.set(5, v, 2, 'spruce_pressure_plate') if False else None
        d.emit(20, v, 3, 'smoke', 1, (.2, .2, .1), .01, 70)
    for v in (6, 8, 10):
        r.set(6, v, 1, 'mud_brick_wall')
        r.set(5, v, 1, 'mud_brick_wall')
    for u in (13, 14, 15):
        r.set(u, 8, 1, 'mud_brick_slab')
    # the armoury side: bench, anvil, racks, crates, powder, a map on the table
    for u, v, b in ((6, -10, 'dawn_gunsmith_bench[facing=R]'), (8, -10, 'anvil[facing=west]'), (10, -12, 'grindstone[facing=west,face=floor]'),
                    (12, -11, 'dawn_rifle_rack[facing=R]'), (14, -11, 'dawn_rifle_rack[facing=R]'), (17, -11, 'dawn_ammunition_crates[facing=R]'),
                    (18, -11, 'street_crate_stack[facing=R]'), (19, -12, 'street_barrel_stack[facing=R]'), (4, -11, 'street_sack_pile[facing=R]'),
                    (16, 4, 'library_map_table[facing=B]'), (4, 5, 'street_signpost[facing=B]'), (20, -8, 'blast_furnace[facing=west,lit=true]'),
                    (12, 13, 'weapon_rack[facing=L]'), (18, 12, 'street_crate_stack[facing=L]'), (3, 12, 'barrel[facing=up]')):
        r.set(u, v, 1, b)
    r.set(20, -8, 2, 'cobblestone_wall')
    r.set(20, -8, 3, 'cobblestone_wall')
    d.emit(20, -8, 4.2, 'campfire_cosy_smoke', 1, (.1, .1, 0), 0, 14)
    r.set(11, -5, 1, 'campfire[lit=true]')
    for u, v in ((11, -7), (13, -5), (9, -5)):
        r.set(u, v, 1, 'spruce_log[axis=%s]' % ('U' if u != 11 else 'V'))
    d.emit(11, -5, 2, 'campfire_cosy_smoke', 1, (.2, .2, 0), 0, 16)
    for u, v in ((3, -5), (3, 5), (20, -4), (20, 4)):
        r.tall(u, v, 1, 'dawn_street_lamp', 'B', ',lit=true')
    d.lectern(3, 8, 1, 'gunwarden')
    d.dweller(25, 2, 10, 'dawnwarden_guard1', 'watch', 1.0, 0, 'B')
    d.dweller(7, -9, 1, 'npc_dawn_smith', 'work', 1.0, 0, 'L')
    d.dweller(8, 9, 1, 'dawnwarden_guard2', 'aim', 1.0, 0, 'F')
    d.dweller(12, 13, 6, 'dawnwarden_guard0', 'stroll', 1.0, 4, 'L')
    d.dweller(11, -3, 1, 'npc_penitent', 'sit', 1.0, 0, 'L')
    d.emit(14, 0, 3, 'dust:8a7060:1.2', 6, (12, 12, 2), 0, 7)
    d.sound(8, -10, 2, 'block.anvil.land', 85, .15, 1.6)
    d.sound(20, 9, 2, 'entity.firework_rocket.blast', 110, .5, .7)
    d.sound(11, -5, 1, 'block.campfire.crackle', 32, .8)
    d.react('approach', 20, 9, 2, 'large_smoke', 30, (1, 3, 1), .02, sound='entity.generic.explode', volume=.35, pitch=1.6)
    d.react('approach', 24, -3, 10.5, 'campfire_signal_smoke', 8, (.3, .3, .2), .01, sound='item.crossbow.loading_end', volume=2, pitch=.7)
    d.react('swear', 23, -3, 10.6, 'explosion', 2, (.3, .3, .2), sound='entity.generic.explode', volume=1.5, pitch=.7)
    d.react('swear', 23, 3, 10.6, 'explosion', 2, (.3, .3, .2), sound='entity.firework_rocket.large_blast', volume=2, pitch=.6, delay=8)
    d.react('swear', 24, 0, 6, 'firework', 120, (4, 6, 5), .12)


# =========================================================================== Arcanum: the orrery library

def arcanum(d):
    r = d.r
    CU, R = 15, 14.4

    def octa(u, v):
        a, b = abs(u - CU), abs(v)
        return max(a, b, (a + b) * .72)

    for u, v in box_cells():
        o = octa(u, v)
        rr = math.hypot(u - CU, v)
        ang = math.degrees(math.atan2(v, u - CU))
        f = 'polished_blackstone_bricks'
        if o <= R:
            f = 'black_concrete' if rr < 10 else 'dark_prismarine'
            if 3.4 < rr < 4.2 or 6.6 < rr < 7.3 or 9.6 < rr < 10.4:
                f = 'waxed_cut_copper'
            elif rr < 9.6 and abs(((ang + 15) % 30) - 15) * math.pi / 180 * rr < .5 and rr > 4.2:
                f = 'waxed_copper_block'
            elif rr < 9.6 and h(u, v, 5) < .08:
                f = 'pearlescent_froglight'
        r.set(u, v, 0, f)
    for u in range(0, 31):
        for v in range(-15, 16):
            o = octa(u, v)
            if not R - .6 < o <= R + .75:
                continue
            for y in range(1, 17):
                if u <= 3 and abs(v) <= 4 and y <= arch_top(v, 4, 6, 4):
                    continue
                pier = abs(abs(u - CU) - abs(v)) <= 2.2 and min(abs(u - CU), abs(v)) > 5
                if y in (1, 8, 16):
                    b = 'waxed_cut_copper' if y > 1 else 'dark_prismarine'
                elif pier:
                    b = 'dark_prismarine'
                else:
                    b = 'arcanum_stained_glass' if (abs(v) <= 2 or abs(u - CU) <= 2) and 10 <= y <= 14 else 'bookshelf'
                r.set(u, v, y, b)
    for v in range(-4, 5):                                                # window backing and the back wall's glow
        for y in range(10, 15):
            r.set(31, v, y, 'pearlescent_froglight') if abs(v) <= 2 else None
    for u, v in box_cells():
        o = octa(u, v)
        if R - 3.2 < o <= R - .6 and not (u < 5 and abs(v) < 6):
            r.set(u, v, 8, 'dark_oak_planks')
            if o <= R - 2.2:
                r.set(u, v, 9, 'iron_bars')
        if o <= R + .75:                                                  # the dome with its painted heaven
            rr = math.hypot(u - CU, v)
            top = lambda q: 17 + int(round(10 * math.sqrt(max(0, 1 - (q / 15.6) ** 2))))
            y1 = top(min(15.5, rr))
            y0 = min(y1, top(min(15.6, rr + 1.1)) + 1)
            if o > R - 1:
                y0 = 17
            for y in range(y0, y1 + 1):
                r.set(u, v, y, 'waxed_cut_copper' if abs(u - CU) <= 0 or v == 0 else 'deepslate_tiles')
            if h(u, v, 77) < .075 and abs(v) > 0 and u != CU:
                r.set(u, v, y0, 'pearlescent_froglight' if h(u, v, 78) < .5 else 'pearlescent_froglight')
    # the orrery: a sun on a chain, two brass rings, planets riding them
    x, z = r.xz(CU, 0)
    hang(r.w, x, z, 14, 'shroomlight')
    for du, dv, dy in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, -1)):
        r.set(CU + du, dv, 14 + dy, 'ochre_froglight')
    for rad, y, block in ((4.6, 13, 'waxed_cut_copper_slab[type=top]'), (8.2, 12, 'waxed_weathered_cut_copper_slab[type=top]')):
        for u, v in box_cells():
            if rad - .55 <= math.hypot(u - CU, v) < rad + .55:
                r.set(u, v, y, block)
        for k in range(4):
            a = math.radians(k * 90 + (45 if rad > 6 else 0) + 20)
            u, v = round(CU + rad * math.cos(a)), round(rad * math.sin(a))
            xx, zz = r.xz(u, v)
            yy = y + 1
            while yy < 40 and not r.w.has(xx, yy, zz):
                r.w.set(xx, yy, zz, 'iron_chain')
                yy += 1
    for i, (rad, deg, y, b) in enumerate(((4.6, 60, 13, 'lapis_block'), (4.6, 235, 13, 'raw_copper_block'), (8.2, 100, 12, 'prismarine_bricks'),
                                          (8.2, 215, 12, 'redstone_block'), (8.2, 320, 12, 'amethyst_block'))):
        a = math.radians(deg)
        u, v = round(CU + rad * math.cos(a)), round(rad * math.sin(a))
        for du in (-1, 0, 1):                                              # a ball, not a cross: the corners come off
            for dv in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if abs(du) + abs(dv) + abs(dy) < 3:
                        shell = {'lapis_block': 'blue', 'raw_copper_block': 'orange', 'prismarine_bricks': 'cyan', 'redstone_block': 'red', 'amethyst_block': 'purple'}[b]
                        r.set(u + du, v + dv, y - 1 + dy, b if (du, dv, dy) == (0, 0, 0) else f'{shell}_stained_glass')
    d.emit(CU, 0, 14, 'orbit:end_rod:6.4', 5, (0, 0, 0), .05, 2)
    d.emit(CU, 0, 11, 'orbit:enchant:9.6', 6, (0, 0, 0), -.03, 2)
    d.emit(CU, 0, 2, 'enchant', 12, (3, 3, .5), 1.0, 4)
    r.set(CU, 0, 1, 'library_globe[facing=B]')
    # instruments and study: the great telescope, desks, shelves of scrolls, a mapping table
    for k in range(10):
        u, v, y = 20 + k // 2, 9 + k // 3, 3 + k
        if octa(u, v) < R - .8:
            r.set(u, v, y, 'waxed_copper_block' if k % 3 else 'gold_block')
            r.set(u, v, y - 1, 'waxed_copper_block') if k else None
    for y in range(1, 3):
        r.set(20, 9, y, 'dark_oak_fence')
    for u, v, b in ((8, -10, 'library_map_table[facing=R]'), (8, 10, 'library_orrery[facing=L]'), (6, -8, 'library_scroll_rack[facing=R]'),
                    (11, -12, 'library_alchemist_shelf[facing=R]'), (13, -12, 'library_scroll_rack[facing=R]'), (16, -12, 'library_alchemist_shelf[facing=R]'),
                    (11, 12, 'library_globe[facing=L]'), (14, 12, 'enchanting_table'), (17, 11, 'penitent_scriptorium_desk[facing=L]'),
                    (20, -10, 'penitent_scriptorium_desk[facing=R]'), (22, -7, 'penitent_chained_lectern[facing=R]'), (6, 8, 'chiseled_bookshelf[facing=west]')):
        r.set(u, v, 1, b)
    r.set(9, -9, 1, 'vesper_armchair[facing=F]')
    for u, v in ((4, -6), (4, 6), (10, -7), (10, 7), (22, -5), (22, 5)):
        r.set(u, v, 1, 'gothic_candelabra[facing=B]')
    for k in range(8):
        a = math.radians(k * 45 + 22.5)
        u, v = round(CU + 11.8 * math.cos(a)), round(11.8 * math.sin(a))
        if u < 6:
            continue
        r.set(u, v, 9, 'soul_lantern[hanging=false]')
    for u, v in ((9, -11), (9, 11), (21, -10), (21, 10)):
        r.set(u, v, 9, 'arcanum_lantern')
    for u in range(21, 29):
        for v in range(-5, 6):
            if octa(u, v) < R - .5:
                r.set(u, v, 1, 'dark_prismarine_stairs[facing=F]' if u == 21 else 'prismarine_bricks')
    d.altar(24, 0, 2)
    d.manifest(27, 0, 2)
    for v in (-3, 3):
        r.set(24, v, 2, 'waxed_copper_block')
        r.set(24, v, 3, 'end_rod[facing=up]')
    d.lectern(4, 6, 1, 'arcanum')
    d.dweller(10, -9, 1, 'npc_penitent_scholar', 'work', 1.0, 0, 'R')
    d.dweller(13, 8, 1, 'minion_homunculus', 'stroll', 1.0, 3, 'L')
    d.dweller(19, -6, 1, 'minion_homunculus', 'stroll', .8, 2.5, 'F')
    d.dweller(12, -11, 9, 'npc_pale_scholar', 'stroll', 1.0, 2, 'R')
    d.emit(CU, 0, 20, 'glow', 4, (8, 8, 4), 0, 12)
    d.sound(CU, 0, 10, 'block.beacon.ambient', 80, .6, 1.8)
    d.sound(CU, 0, 4, 'block.enchantment_table.use', 210, .4, .8)
    d.react('approach', CU, 0, 14, 'end_rod', 150, (2, 2, 2), .25, sound='block.beacon.power_select', volume=1.5, pitch=1.7)
    d.react('approach', 24, 0, 4, 'enchant', 150, (2, 4, 3), 2.0, sound='block.enchantment_table.use', volume=1.5, pitch=1.2)
    d.react('swear', CU, 0, 14, 'flash' if False else 'firework', 200, (1, 1, 1), .45, sound='entity.illusioner.cast_spell', volume=2, pitch=1.2)
    d.react('swear', 24, 0, 5, 'dust:4affe8:2.0', 200, (5, 7, 5), sound='block.beacon.activate', volume=2, pitch=1.6)


# =========================================================================== Nightblades: the alley under the clock

def house(d, u0, u1, v0, v1, height, wall, roof, lit, side):
    r = d.r
    face = 'R' if side < 0 else 'L'
    inner = v1 if side < 0 else v0
    for u in range(u0, u1 + 1):
        for v in range(v0, v1 + 1):
            edge = u in (u0, u1) or v in (v0, v1)
            for y in range(1, height):
                if not edge:
                    continue
                b = wall
                if u in (u0, u1) and v == inner:
                    b = 'stripped_dark_oak_log[axis=y]'
                elif v == inner and y % 4 in (2, 3) and (u - u0) % 3 == 1:
                    b = lit if h(u, y, v) < .62 else 'gray_stained_glass'
                elif y % 4 == 0:
                    b = 'dark_oak_planks'
                r.set(u, v, y, b)
                if b.endswith('stained_glass'):
                    r.set(u, v + side, y, 'ochre_froglight' if b == lit and y % 4 == 2 else 'black_concrete')
    half = (u1 - u0) / 2.0
    full = {'dark_oak': 'dark_oak_planks', 'deepslate_tile': 'deepslate_tiles'}.get(roof, roof + 's')
    for k in range(int(half) + 1):                                        # gables facing across the alley
        for v in range(v0, v1 + 1):
            r.set(u0 + k, v, height + k, roof + '_stairs[facing=F]')
            r.set(u1 - k, v, height + k, roof + '_stairs[facing=B]')
            if k:
                r.set(u0 + k, v, height + k - 1, full)
                r.set(u1 - k, v, height + k - 1, full)
        for u in range(u0 + k + 1, u1 - k):
            r.set(u, inner, height + k, wall)
    door = (u0 + u1) // 2
    r.set(door, inner, 1, 'dark_oak_door[facing=%s,half=lower]' % face)
    r.set(door, inner, 2, 'dark_oak_door[facing=%s,half=upper]' % face)


def nightblade(d):
    r = d.r
    for u, v in box_cells():
        f = pick(('cobbled_deepslate', 'deepslate_tiles', 'cobbled_deepslate', 'mud_bricks', 'polished_blackstone_bricks'), u, v)
        r.set(u, v, 0, f)
        if 2 < u < 20 and abs(v) < 7 and noise(u, v, 2, 141) > .74 and abs(v) > 1:
            r.set(u, v, -1, 'deepslate')
            r.set(u, v, 0, 'water[level=0]')
    for u in range(0, 31):                                                # the walls behind the houses
        for v in (-15, 15):
            for y in range(1, 10):
                r.set(u, v, y, 'deepslate_bricks' if y % 5 else 'polished_blackstone')
    for v in range(-15, 16):
        for y in range(1, 12):
            r.set(30, v, y, 'deepslate_bricks' if y % 5 else 'polished_blackstone')
    lots = [(-1, 1, 7, 9, 'bricks', 'deepslate_tile', 'orange_stained_glass'), (-1, 9, 15, 13, 'deepslate_bricks', 'polished_blackstone_brick', 'purple_stained_glass'),
            (-1, 17, 22, 8, 'mud_bricks', 'dark_oak', 'orange_stained_glass'), (1, 1, 6, 12, 'polished_blackstone_bricks', 'dark_oak', 'purple_stained_glass'),
            (1, 14, 20, 10, 'bricks', 'deepslate_tile', 'orange_stained_glass'), (1, 22, 28, 14, 'deepslate_bricks', 'polished_blackstone_brick', 'purple_stained_glass')]
    for side, u0, u1, height, wall, roof, lit in lots:
        v0, v1 = (-14, -9) if side < 0 else (9, 14)
        house(d, u0, u1, v0, v1, height, wall, roof, lit, side)
    # lines and ropes strung over the alley, lanterns on them
    for u, y in ((4, 8), (11, 10), (18, 7)):
        for v in range(-8, 9):
            r.set(u, v, y, 'iron_chain[axis=V]')
        for v in (-6, -1, 4):
            r.set(u, v, y - 1, 'soul_lantern[hanging=true]')
        for s in (-1, 1):
            for yy in range(1, y + 1):
                if not r.has(u, s * 8, yy):
                    r.set(u, s * 9, yy, r.get(u, s * 9, yy) or 'dark_oak_fence')
                    break
    # the tavern front: a table with a hand of cards, stools, barrels, a throwing board
    r.set(9, 6, 1, 'dark_oak_fence')
    r.set(9, 6, 2, 'green_carpet')
    r.set(9, 5, 1, 'dark_oak_stairs[facing=L]')
    r.set(9, 7, 1, 'dark_oak_stairs[facing=R]')
    r.set(8, 6, 1, 'dark_oak_stairs[facing=B]')
    r.set(10, 6, 1, 'barrel[facing=up]')
    r.set(10, 6, 2, 'candle[candles=2,lit=true]')
    for u, v, b in ((3, 8, 'barrel[facing=up]'), (5, 8, 'street_barrel_stack[facing=L]'), (12, 8, 'wine_rack[facing=L]'), (13, -8, 'street_crate_stack[facing=R]'),
                    (16, -8, 'barrel[facing=up]'), (7, -8, 'street_sack_pile[facing=R]'), (21, -8, 'street_prisoner_cage[facing=R]'),
                    (19, 8, 'street_crate_stack[facing=L]'), (16, 6, 'street_park_bench[facing=L]'), (5, -5, 'cauldron')):
        r.set(u, v, 1, b)
    r.set(13, -8, 2, 'candle[candles=1,lit=true]') if False else None
    for y in (2, 3, 4):
        for u in (17, 18, 19):
            r.set(u, -8, y, 'target' if (u, y) == (18, 3) else 'hay_block[axis=U]')
    r.set(18, -8, 1, 'hay_block[axis=U]')
    r.set(17, -8, 1, 'hay_block[axis=U]')
    r.set(19, -8, 1, 'hay_block[axis=U]')
    for u, v in ((3, -5), (14, 4), (14, -4), (21, 6)):
        r.tall(u, v, 1, 'thorn_street_lamp', 'B', '') if False else None
        for y in (1, 2, 3):
            r.set(u, v, y, 'polished_blackstone_wall')
        r.set(u, v, 4, 'soul_lantern[hanging=false]')
    # the clock that has stopped at a quarter to, and the altar at its foot
    for u in range(27, 31):
        for v in range(-6, 7):
            for y in range(1, 24):
                if y > 20 and abs(v) > 23 - y + 3:
                    continue
                corner = abs(v) == 6
                r.set(u, v, y, 'polished_blackstone' if corner else 'deepslate_tiles' if y % 6 == 0 else 'deepslate_bricks')
    for v in range(-5, 6):
        for y in range(11, 22):
            rr = math.hypot(v, y - 16)
            if rr <= 5.2:
                b = 'polished_blackstone' if rr > 4.3 else 'pearlescent_froglight' if rr > .8 else 'gold_block'
                if (v == 0 and 16 < y <= 20) or (y == 16 and -3 <= v < 0):
                    b = 'black_concrete'
                elif 3.2 < rr <= 4.3 and (v == 0 or y == 16 or abs(abs(v) - abs(y - 16)) == 0):
                    b = 'black_concrete'
                r.set(27, v, y, b)
    for k in range(7):
        for v in range(-6 + k, 7 - k):
            for u in range(27, 31):
                r.set(u, v, 24 + k, 'deepslate_tiles')
    for y in range(31, 34):
        r.set(28, 0, y, 'polished_blackstone_wall')
    for y in range(1, 6):
        for v in range(-2, 3):
            if y < 5 or abs(v) < 2:
                r.set(27, v, y, 'air')
                r.set(28, v, y, 'air')
                r.set(29, v, y, 'purple_concrete' if (v + y) % 3 else 'black_concrete')
    r.set(28, -2, 4, 'soul_lantern[hanging=true]')
    r.set(28, 2, 4, 'soul_lantern[hanging=true]')
    for u in range(23, 27):
        for v in range(-6, 7):
            r.set(u, v, 1, 'polished_blackstone_brick_stairs[facing=F]' if u == 23 else 'polished_blackstone')
    for v in range(-2, 3):
        r.set(27, v, 1, 'polished_blackstone')
        r.set(28, v, 1, 'polished_blackstone')
    d.altar(25, 0, 2)
    d.manifest(28, 0, 2)
    for v in (-4, 4):
        r.set(25, v, 2, 'skull_candles')
    d.lectern(3, 5, 1, 'nightblade')
    d.dweller(9, 7, 1, 'npc_penitent_merchant', 'sit', 1.0, 0, 'R')
    d.dweller(4, -11, 17, 'minion_shadow_clone', 'vanish', 1.0, 0, 'R')
    d.dweller(17, 11, 16, 'minion_shadow_clone', 'vanish', 1.0, 0, 'L')
    d.dweller(20, -4, 1, 'fiend_mirror_double', 'stroll', .9, 3, 'B')
    d.dweller(14, -6, 1, 'npc_cinder_merchant', 'stand', 1.0, 0, 'R')
    d.emit(13, 0, 15, 'falling_water', 26, (12, 11, 2), 0, 2)
    d.emit(13, 0, 1.1, 'splash', 12, (10, 7, 0), 0, 3)
    d.emit(18, 0, 2, 'smoke', 10, (8, 6, .3), .004, 7)
    d.sound(13, 0, 6, 'weather.rain', 45, .35, 1.0)
    d.sound(27, 0, 14, 'block.note_block.hat', 20, .7, .5)
    d.react('approach', 25, 0, 3, 'large_smoke', 90, (2, 5, 1), .03, sound='entity.enderman.teleport', volume=.8, pitch=.5)
    d.react('approach', 27, 0, 16, 'dust:6a5cff:1.4', 100, (.5, 6, 6), sound='block.bell.use', volume=1.5, pitch=.5)
    d.react('swear', 25, 0, 4, 'squid_ink', 120, (2, 4, 2), .2, sound='entity.phantom.swoop', volume=2, pitch=.5)
    d.react('swear', 25, 0, 8, 'dust:b0182a:1.8', 200, (6, 7, 6), sound='block.bell.use', volume=3, pitch=.4)
