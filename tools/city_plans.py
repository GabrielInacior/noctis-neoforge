"""The programme of every settlement: which Salon pieces furnish which rooms and streets.

A plan is a style (the prefix of the city's common pieces: carpet, rugs, library walls, bookcases, lamps,
stalls), a list of rules matched against the template name, and named room programmes. A rule gives the
programmes of the rooms of a piece (largest room first) and the ops for its streets and yards.

Interior ops    ('rug',) ('runner', id, width) ('wall', id, n, where) ('run', id, n) ('free', id, n, near)
                ('hang', id, n)
Exterior ops    ('lamps', id, spacing, max) ('open', id, n, kw) ('centre', id, n) ('edge', id, n, kw)
                ('span', id, n)
"""
import re

CARPET_COLOURS = {'black', 'red', 'white', 'yellow', 'orange', 'light_blue', 'brown', 'gray', 'light_gray', 'purple', 'magenta', 'pink', 'blue', 'green', 'lime',
                  'cyan'}


def S(style):
    """Ids of the common pieces of a style."""
    return {k: f'{style}_{k}' for k in ('library_wall', 'bookcase', 'street_lamp', 'carpet', 'market_stall', 'hanging_sign')}


# ------------------------------------------------------------------ Vesper
def vesper():
    s = 'vesper'
    rooms = dict(
        salon=[('rug',), ('runner', 'vesper_carpet', 1), ('wall', 'vesper_upright_piano', 1, 'mid'), ('wall', 'vesper_fireplace', 1, 'mid'), ('wall', 'vesper_grandfather_clock', 2, 'corner'),
               ('wall', 'vesper_standing_mirror', 1, 'any'), ('free', 'vesper_tea_table', 2, 'center'), ('wall', 'vesper_gramophone', 1, 'any'), ('wall', 'vesper_bookcase', 3, 'any'),
               ('wall', 'vesper_hanging_sign', 1, 'any')],
        library=[('run', 'vesper_bookcase', 9), ('rug',), ('free', 'library_globe', 1, 'center'), ('wall', 'vesper_reading_lectern', 2, 'any'), ('wall', 'vesper_library_ladder', 1, 'any'),
                 ('wall', 'library_scroll_rack', 2, 'any'), ('free', 'library_map_table', 1, 'center'), ('wall', 'library_orrery', 1, 'any'), ('wall', 'vesper_standing_mirror', 1, 'any')],
        bedroom=[('rug',), ('wall', 'vesper_canopy_bed', 1, 'mid'), ('wall', 'vesper_wardrobe', 2, 'corner'), ('wall', 'vesper_standing_mirror', 1, 'any'), ('wall', 'vesper_fireplace', 1, 'mid'),
                 ('free', 'vesper_tea_table', 1, 'center'), ('wall', 'vesper_grandfather_clock', 1, 'corner')],
        study=[('rug',), ('run', 'vesper_bookcase', 5), ('free', 'library_map_table', 1, 'center'), ('wall', 'library_globe', 1, 'any'), ('wall', 'library_alchemist_shelf', 3, 'any'),
               ('wall', 'vesper_reading_lectern', 1, 'any')],
        music=[('rug',), ('wall', 'vesper_upright_piano', 1, 'mid'), ('wall', 'vesper_harpsichord', 1, 'any'), ('wall', 'vesper_gramophone', 1, 'any'), ('free', 'vesper_tea_table', 2, 'center'),
               ('wall', 'vesper_grandfather_clock', 2, 'corner'), ('wall', 'vesper_standing_mirror', 2, 'any')],
        store=[('wall', 'street_barrel_stack', 3, 'any'), ('wall', 'street_crate_stack', 3, 'any'), ('wall', 'street_sack_pile', 2, 'any'), ('wall', 'vesper_wardrobe', 1, 'any')],
        barracks=[('rug',), ('wall', 'vesper_canopy_bed', 4, 'any'), ('wall', 'vesper_wardrobe', 3, 'any'), ('wall', 'street_crate_stack', 2, 'any'), ('free', 'vesper_tea_table', 1, 'center')],
        chapel=[('rug',), ('run', 'vesper_bookcase', 4), ('wall', 'vesper_reading_lectern', 2, 'any'), ('wall', 'vesper_grandfather_clock', 1, 'corner')],
    )
    street = [('lamps', 'vesper_street_lamp', 8, 14)]
    rules = [
        (r'^mono$|core_salon', ['salon', 'library', 'bedroom', 'music', 'study'], street + [('centre', 'vesper_well', 1), ('open', 'street_park_bench', 3, dict(spacing=6)), ('edge', 'vesper_notice_board', 1)]),
        (r'^salon', ['salon', 'library', 'music', 'bedroom', 'study'], street + [('open', 'street_park_bench', 2, dict(spacing=6)), ('edge', 'street_signpost', 1)]),
        (r'manor', ['salon', 'bedroom', 'library', 'bedroom', 'study', 'music'], street + [('open', 'vesper_weeping_statue', 1, {}), ('open', 'street_park_bench', 2, dict(spacing=6))]),
        (r'opera', ['music', 'salon', 'library'], street + [('edge', 'vesper_notice_board', 2), ('open', 'street_park_bench', 2, dict(spacing=6))]),
        (r'chapel', ['chapel', 'library', 'study'], street + [('open', 'vesper_cross_gravestone', 3, dict(spacing=4)), ('open', 'vesper_weeping_statue', 1, {})]),
        (r'market_arcade', ['store', 'library'], street + [('open', 'vesper_market_stall', 6, dict(spacing=4, radius=16)), ('edge', 'vesper_notice_board', 1), ('open', 'street_barrel_stack', 2, dict(spacing=5)),
                                                         ('open', 'street_crate_stack', 2, dict(spacing=5)), ('open', 'street_sack_pile', 2, dict(spacing=4))]),
        (r'market_fountain', ['store'], street + [('centre', 'vesper_well', 1), ('open', 'vesper_market_stall', 5, dict(spacing=4, radius=14)), ('open', 'street_barrel_stack', 2, dict(spacing=5)),
                                                ('edge', 'street_signpost', 1)]),
        (r'park', ['store'], street + [('open', 'street_park_bench', 5, dict(spacing=5)), ('centre', 'vesper_weeping_statue', 1), ('open', 'vesper_well', 1, dict(spacing=8)),
                                       ('open', 'vesper_cross_gravestone', 3, dict(spacing=5))]),
        (r'ward_garden', ['library', 'salon'], street + [('open', 'street_park_bench', 3, dict(spacing=6)), ('open', 'vesper_weeping_statue', 1, {}), ('open', 'vesper_well', 1, dict(spacing=8))]),
        (r'grave', ['chapel'], street + [('open', 'vesper_cross_gravestone', 10, dict(spacing=3)), ('open', 'vesper_weeping_statue', 2, dict(spacing=7)), ('open', 'street_prisoner_cage', 1, {})]),
        (r'terraces', ['salon', 'bedroom', 'library', 'music'], street + [('open', 'street_park_bench', 2, dict(spacing=6)), ('edge', 'street_signpost', 1)]),
        (r'wing_library', ['library', 'library', 'study', 'salon'], street + [('open', 'vesper_weeping_statue', 1, {})]),
        (r'wing_hall', ['salon', 'music', 'library', 'bedroom'], street),
        (r'wing_chapel', ['chapel', 'library'], street + [('open', 'vesper_weeping_statue', 2, dict(spacing=6)), ('open', 'vesper_cross_gravestone', 3, dict(spacing=4))]),
        (r'barracks', ['barracks', 'barracks', 'store'], street + [('open', 'street_crate_stack', 2, dict(spacing=5)), ('open', 'street_barrel_stack', 2, dict(spacing=5))]),
        (r'yard|gate', ['barracks', 'store'], street + [('centre', 'vesper_well', 1), ('open', 'street_barrel_stack', 2, dict(spacing=5)), ('open', 'street_crate_stack', 2, dict(spacing=5)),
                                                        ('open', 'street_prisoner_cage', 1, {}), ('edge', 'vesper_notice_board', 1)]),
        (r'.*', ['salon', 'library', 'bedroom', 'study'], street + [('open', 'street_park_bench', 2, dict(spacing=6)), ('edge', 'street_signpost', 1), ('centre', 'vesper_well', 1)]),
    ]
    return dict(style=s, rooms=rooms, rules=rules)


# ------------------------------------------------------------------ Frostfang
def frost():
    street = [('lamps', 'frost_street_lamp', 8, 12)]
    rooms = dict(
        longhouse=[('rug',), ('free', 'frost_hearth', 1, 'center'), ('wall', 'frost_pelt_rack', 3, 'any'), ('wall', 'frost_fur_pallet', 5, 'any'), ('wall', 'frost_drying_rack', 2, 'any'),
                   ('wall', 'frost_stew_cauldron', 1, 'any'), ('wall', 'frost_totem_pole', 2, 'corner')],
        moot=[('rug',), ('free', 'frost_hearth', 1, 'center'), ('wall', 'frost_totem_pole', 2, 'corner'), ('wall', 'frost_pelt_rack', 3, 'any'), ('wall', 'frost_rune_stone', 2, 'any'),
              ('wall', 'frost_bookcase', 3, 'any'), ('wall', 'frost_fur_pallet', 3, 'any')],
        cabin=[('rug',), ('wall', 'frost_fur_pallet', 2, 'any'), ('wall', 'frost_pelt_rack', 1, 'any'), ('free', 'frost_hearth', 1, 'center'), ('wall', 'frost_drying_rack', 1, 'any'),
               ('wall', 'frost_bookcase', 1, 'any')],
        smithy=[('free', 'frost_stew_cauldron', 1, 'center'), ('wall', 'cinder_anvil_stand', 1, 'any'), ('wall', 'cinder_tool_wall', 2, 'any'), ('wall', 'cinder_coal_bin', 1, 'any'),
                ('wall', 'frost_pelt_rack', 1, 'any')],
        kennel=[('wall', 'frost_fur_pallet', 4, 'any'), ('wall', 'frost_pelt_rack', 2, 'any'), ('wall', 'street_crate_stack', 1, 'any')],
        tent=[('free', 'frost_hearth', 1, 'center'), ('wall', 'frost_fur_pallet', 3, 'any'), ('wall', 'frost_pelt_rack', 1, 'any')],
    )
    rules = [
        (r'^mono$|core_stones', ['moot', 'longhouse'], street + [('centre', 'frost_hearth', 1), ('open', 'frost_totem_pole', 2, dict(spacing=8, radius=12)), ('open', 'frost_hide_tent', 3, dict(spacing=5)),
                                                                  ('open', 'frost_wolf_statue', 1, dict(spacing=8)), ('open', 'frost_rune_stone', 2, dict(spacing=6))]),
        (r'moot_hall', ['moot', 'longhouse'], street + [('centre', 'frost_hearth', 1), ('open', 'frost_totem_pole', 2, dict(spacing=7)), ('open', 'frost_wolf_statue', 1, dict(spacing=8)),
                                                          ('open', 'frost_hide_tent', 2, dict(spacing=5))]),
        (r'longhouses', ['longhouse', 'longhouse', 'cabin'], street + [('open', 'frost_hide_tent', 3, dict(spacing=5)), ('open', 'frost_hearth', 2, dict(spacing=7)), ('open', 'frost_pelt_rack', 3, dict(spacing=5)),
                                                                      ('open', 'frost_drying_rack', 2, dict(spacing=5)), ('open', 'frost_well', 1, dict(spacing=8))]),
        (r'cabins', ['cabin', 'cabin', 'cabin'], street + [('open', 'frost_hide_tent', 2, dict(spacing=5)), ('open', 'frost_drying_rack', 3, dict(spacing=4)), ('open', 'frost_pelt_rack', 2, dict(spacing=5)),
                                                          ('open', 'frost_hearth', 1, dict(spacing=6))]),
        (r'kennels', ['kennel', 'kennel', 'cabin'], street + [('open', 'street_prisoner_cage', 3, dict(spacing=5)), ('open', 'frost_fur_pallet', 3, dict(spacing=4)), ('open', 'frost_pelt_rack', 2, dict(spacing=5))]),
        (r'smithies', ['smithy', 'smithy', 'cabin'], street + [('open', 'cinder_anvil_stand', 2, dict(spacing=5)), ('open', 'cinder_coal_bin', 2, dict(spacing=4)), ('open', 'frost_stew_cauldron', 1, dict(spacing=6)),
                                                                ('open', 'frost_well', 1, dict(spacing=8))]),
        (r'market', ['cabin'], street + [('open', 'frost_market_stall', 6, dict(spacing=4, radius=16)), ('centre', 'frost_well', 1), ('open', 'frost_pelt_rack', 2, dict(spacing=5)),
                                         ('open', 'frost_drying_rack', 3, dict(spacing=4)), ('open', 'street_barrel_stack', 2, dict(spacing=5)), ('open', 'frost_hearth', 1, dict(spacing=8))]),
        (r'shrine', ['moot'], street + [('centre', 'frost_totem_pole', 1), ('open', 'frost_rune_stone', 5, dict(spacing=4)), ('open', 'frost_wolf_statue', 2, dict(spacing=8)), ('open', 'frost_hearth', 1, dict(spacing=7))]),
        (r'.*', ['cabin', 'longhouse'], street + [('open', 'frost_hide_tent', 2, dict(spacing=5)), ('open', 'frost_drying_rack', 2, dict(spacing=5)), ('open', 'frost_hearth', 1, dict(spacing=7))]),
    ]
    return dict(style='frost', rooms=rooms, rules=rules)


# ------------------------------------------------------------------ Dawnwatch
def dawn():
    street = [('lamps', 'dawn_street_lamp', 8, 12)]
    rooms = dict(
        barracks=[('runner', 'dawn_carpet', 3), ('wall', 'dawn_bunk_bed', 6, 'any'), ('wall', 'dawn_armour_stand', 3, 'any'), ('wall', 'dawn_rifle_rack', 3, 'any'), ('free', 'dawn_ammunition_crates', 2, 'center'),
                  ('wall', 'dawn_gunsmith_bench', 1, 'any')],
        armoury=[('rug',), ('wall', 'dawn_armour_stand', 5, 'any'), ('wall', 'dawn_rifle_rack', 4, 'any'), ('free', 'dawn_gunsmith_bench', 2, 'center'), ('wall', 'dawn_ammunition_crates', 3, 'any'),
                 ('free', 'dawn_training_dummy', 1, 'center')],
        chapel=[('runner', 'dawn_carpet', 3), ('run', 'dawn_bookcase', 8), ('wall', 'dawn_library_ladder', 2, 'any'), ('free', 'library_globe', 1, 'center'),
                ('wall', 'dawn_armour_stand', 2, 'corner')],
        hall=[('rug',), ('runner', 'dawn_carpet', 3), ('wall', 'dawn_armour_stand', 4, 'any'), ('wall', 'dawn_bookcase', 3, 'any'), ('wall', 'library_scroll_rack', 2, 'any'), ('free', 'library_map_table', 1, 'center'),
              ('wall', 'dawn_bastion_cannon', 0, 'any')],
        house=[('rug',), ('wall', 'dawn_bunk_bed', 2, 'any'), ('wall', 'dawn_bookcase', 2, 'any'), ('wall', 'dawn_rifle_rack', 1, 'any'), ('wall', 'street_crate_stack', 1, 'any'), ('wall', 'dawn_armour_stand', 1, 'corner')],
    )
    rules = [
        (r'^mono$|core_chapel|^chapel', ['chapel', 'hall', 'armoury'], street + [('centre', 'dawn_well', 1), ('open', 'dawn_armour_stand', 2, dict(spacing=8, radius=14)), ('edge', 'dawn_notice_board', 2),
                                                                                ('open', 'street_park_bench', 2, dict(spacing=6)), ('open', 'dawn_training_dummy', 2, dict(spacing=6))]),
        (r'barracks', ['barracks', 'barracks', 'armoury'], street + [('open', 'dawn_training_dummy', 3, dict(spacing=4)), ('open', 'dawn_ammunition_crates', 2, dict(spacing=5)),
                                                                     ('open', 'dawn_bastion_cannon', 2, dict(spacing=6)), ('edge', 'dawn_notice_board', 1)]),
        (r'keep', ['hall', 'armoury', 'chapel', 'barracks'], street + [('open', 'dawn_bastion_cannon', 2, dict(spacing=6)), ('open', 'dawn_ammunition_crates', 2, dict(spacing=5)),
                                                                      ('open', 'dawn_armour_stand', 2, dict(spacing=6))]),
        (r'houses', ['house', 'house', 'house', 'house'], street + [('open', 'dawn_well', 1, dict(spacing=8)), ('edge', 'dawn_notice_board', 1), ('open', 'street_park_bench', 2, dict(spacing=6)),
                                                                   ('open', 'street_barrel_stack', 2, dict(spacing=5))]),
        (r'market', ['house'], street + [('open', 'dawn_market_stall', 6, dict(spacing=4, radius=16)), ('centre', 'dawn_well', 1), ('edge', 'dawn_notice_board', 2), ('open', 'street_crate_stack', 2, dict(spacing=5)),
                                         ('open', 'street_sack_pile', 2, dict(spacing=4)), ('open', 'dawn_ammunition_crates', 1, dict(spacing=6))]),
        (r'gallows', ['house'], street + [('open', 'dawn_training_dummy', 2, dict(spacing=5)), ('open', 'street_prisoner_cage', 2, dict(spacing=6)), ('edge', 'dawn_notice_board', 1)]),
        (r'yard', ['barracks', 'armoury'], street + [('open', 'dawn_training_dummy', 5, dict(spacing=3)), ('open', 'dawn_ammunition_crates', 3, dict(spacing=5)), ('open', 'dawn_bastion_cannon', 2, dict(spacing=7)),
                                                      ('centre', 'dawn_well', 1), ('edge', 'dawn_armour_stand', 2)]),
        (r'grave', ['house'], street + [('open', 'vesper_cross_gravestone', 8, dict(spacing=3)), ('open', 'penitent_monk_statue', 1, {})]),
        (r'.*', ['house', 'armoury'], street + [('open', 'dawn_training_dummy', 2, dict(spacing=5)), ('open', 'street_park_bench', 2, dict(spacing=6)), ('edge', 'dawn_notice_board', 1)]),
    ]
    return dict(style='dawn', rooms=rooms, rules=rules)


# ------------------------------------------------------------------ Thorn Court
def thorn():
    street = [('lamps', 'thorn_street_lamp', 8, 14)]
    rooms = dict(
        manor=[('rug',), ('wall', 'thorn_greenhouse_case', 2, 'any'), ('wall', 'thorn_bookcase', 3, 'any'), ('wall', 'thorn_reading_lectern', 1, 'any'), ('free', 'thorn_rose_planter', 2, 'center'),
               ('wall', 'vesper_canopy_bed', 1, 'mid'), ('wall', 'vesper_standing_mirror', 1, 'any'), ('wall', 'vesper_harpsichord', 1, 'any')],
        library=[('run', 'thorn_bookcase', 8), ('rug',), ('wall', 'thorn_reading_lectern', 2, 'any'), ('wall', 'thorn_greenhouse_case', 3, 'any'), ('free', 'library_globe', 1, 'center'),
                 ('free', 'thorn_rose_planter', 2, 'center')],
        glasshouse=[('wall', 'thorn_greenhouse_case', 6, 'any'), ('free', 'thorn_rose_planter', 5, 'center'), ('wall', 'thorn_rose_trellis', 4, 'any'), ('free', 'thorn_fountain', 1, 'center'),
                    ('wall', 'thorn_bookcase', 2, 'any')],
        opera=[('rug',), ('wall', 'vesper_harpsichord', 1, 'mid'), ('wall', 'thorn_bookcase', 2, 'any'), ('free', 'thorn_rose_planter', 2, 'center'), ('wall', 'vesper_standing_mirror', 2, 'any')],
    )
    rules = [
        (r'^mono$|core', ['library', 'manor', 'glasshouse'], street + [('centre', 'thorn_fountain', 1), ('open', 'thorn_blood_fountain', 1, dict(spacing=10, radius=18)), ('open', 'thorn_rose_planter', 5, dict(spacing=4)),
                                                                      ('edge', 'thorn_rose_trellis', 4), ('open', 'thorn_greenhouse_case', 2, dict(spacing=5))]),
        (r'garden', ['glasshouse', 'library'], street + [('centre', 'thorn_fountain', 1), ('open', 'thorn_rose_planter', 8, dict(spacing=3)), ('edge', 'thorn_rose_trellis', 6), ('open', 'thorn_blood_fountain', 1, dict(spacing=9)),
                                                         ('open', 'street_park_bench', 3, dict(spacing=5))]),
        (r'manor', ['manor', 'library', 'manor', 'glasshouse'], street + [('open', 'thorn_rose_planter', 4, dict(spacing=4)), ('edge', 'thorn_rose_trellis', 3), ('centre', 'thorn_blood_fountain', 1)]),
        (r'opera', ['opera', 'library'], street + [('centre', 'thorn_blood_fountain', 1), ('open', 'thorn_rose_planter', 4, dict(spacing=4)), ('edge', 'vesper_notice_board', 1)]),
        (r'chapel', ['library', 'manor'], street + [('open', 'thorn_rose_planter', 4, dict(spacing=4)), ('open', 'vesper_weeping_statue', 2, dict(spacing=6)), ('edge', 'thorn_rose_trellis', 3)]),
        (r'canals', ['manor'], street + [('open', 'thorn_rose_planter', 4, dict(spacing=4)), ('edge', 'thorn_rose_trellis', 3), ('open', 'street_park_bench', 2, dict(spacing=6)), ('open', 'thorn_fountain', 1, dict(spacing=9))]),
        (r'terraces', ['manor', 'glasshouse'], street + [('open', 'thorn_rose_planter', 6, dict(spacing=3)), ('open', 'thorn_fountain', 1, dict(spacing=9)), ('edge', 'thorn_rose_trellis', 4), ('open', 'street_park_bench', 2, dict(spacing=5))]),
        (r'catacombs', ['library'], street + [('open', 'vesper_cross_gravestone', 5, dict(spacing=4)), ('open', 'vesper_weeping_statue', 1, {}), ('open', 'thorn_rose_planter', 3, dict(spacing=4))]),
        (r'market', ['library'], street + [('open', 'thorn_market_stall', 6, dict(spacing=4, radius=16)), ('centre', 'thorn_fountain', 1), ('open', 'thorn_rose_planter', 3, dict(spacing=5)),
                                           ('edge', 'vesper_notice_board', 1), ('open', 'street_crate_stack', 2, dict(spacing=5))]),
        (r'grave', ['library'], street + [('open', 'vesper_cross_gravestone', 8, dict(spacing=3)), ('open', 'vesper_weeping_statue', 2, dict(spacing=7)), ('open', 'thorn_rose_planter', 4, dict(spacing=4))]),
        (r'fields|shanties', ['library'], street + [('open', 'thorn_rose_planter', 4, dict(spacing=5)), ('open', 'street_sack_pile', 3, dict(spacing=4)), ('open', 'street_barrel_stack', 2, dict(spacing=5)),
                                                    ('edge', 'thorn_rose_trellis', 2)]),
        (r'.*', ['manor', 'library'], street + [('open', 'thorn_rose_planter', 4, dict(spacing=4)), ('edge', 'thorn_rose_trellis', 3), ('open', 'thorn_fountain', 1, dict(spacing=9))]),
    ]
    return dict(style='thorn', rooms=rooms, rules=rules)


# ------------------------------------------------------------------ Pale Dynasty
def pale():
    street = [('lamps', 'pale_street_lamp', 8, 14), ('span', 'pale_lantern_string', 4)]
    rooms = dict(
        ossuary=[('rug',), ('run', 'pale_ossuary_shelf', 8), ('wall', 'pale_reliquary_niche', 3, 'any'), ('wall', 'pale_ivory_clock', 2, 'corner'), ('free', 'pale_mortuary_slab', 2, 'center'),
                 ('wall', 'pale_reading_lectern', 1, 'any')],
        tomb=[('free', 'pale_mortuary_slab', 3, 'center'), ('wall', 'pale_ossuary_shelf', 4, 'any'), ('wall', 'pale_reliquary_niche', 2, 'any'), ('wall', 'pale_wall_mirror', 1, 'any')],
        mirror=[('rug',), ('wall', 'pale_wall_mirror', 6, 'any'), ('wall', 'pale_ivory_clock', 2, 'corner'), ('free', 'pale_angel_statue', 1, 'center'), ('wall', 'pale_bookcase', 2, 'any')],
        library=[('run', 'pale_bookcase', 8), ('rug',), ('wall', 'pale_reading_lectern', 2, 'any'), ('wall', 'pale_ivory_clock', 1, 'corner'), ('wall', 'pale_wall_mirror', 1, 'any'), ('free', 'library_orrery', 1, 'center')],
        house=[('rug',), ('wall', 'pale_bookcase', 2, 'any'), ('wall', 'pale_ivory_clock', 1, 'corner'), ('wall', 'pale_wall_mirror', 1, 'any'), ('wall', 'pale_reliquary_niche', 1, 'any'),
               ('wall', 'vesper_canopy_bed', 1, 'mid')],
    )
    rules = [
        (r'^mono$|core', ['library', 'ossuary', 'mirror'], street + [('centre', 'pale_angel_statue', 1), ('open', 'pale_arched_gravestone', 3, dict(spacing=6)), ('edge', 'pale_wall_mirror', 2),
                                                                       ('open', 'pale_mortuary_slab', 1, dict(spacing=8)), ('open', 'street_park_bench', 4, dict(spacing=5, radius=12)),
                                                                       ('edge', 'vesper_notice_board', 1)]),
        (r'ossuary|catacombs', ['ossuary', 'tomb', 'ossuary', 'library'], street + [('open', 'pale_arched_gravestone', 5, dict(spacing=4)), ('open', 'pale_angel_statue', 1, dict(spacing=9)), ('open', 'pale_mortuary_slab', 2, dict(spacing=5))]),
        (r'tombs', ['tomb', 'ossuary', 'tomb'], street + [('open', 'pale_arched_gravestone', 8, dict(spacing=3)), ('open', 'pale_angel_statue', 2, dict(spacing=8)), ('open', 'pale_mortuary_slab', 2, dict(spacing=6))]),
        (r'mirror', ['mirror', 'library'], street + [('edge', 'pale_wall_mirror', 4), ('centre', 'pale_angel_statue', 1), ('open', 'pale_ivory_clock', 2, dict(spacing=8))]),
        (r'houses', ['house', 'house', 'library'], street + [('open', 'pale_ivory_clock', 2, dict(spacing=8)), ('edge', 'pale_wall_mirror', 2), ('open', 'pale_arched_gravestone', 2, dict(spacing=6))]),
        (r'market', ['house'], street + [('open', 'pale_market_stall', 6, dict(spacing=4, radius=16)), ('centre', 'pale_angel_statue', 1), ('open', 'pale_ivory_clock', 1, dict(spacing=9)),
                                         ('open', 'street_crate_stack', 2, dict(spacing=5))]),
        (r'grave', ['tomb'], street + [('open', 'pale_arched_gravestone', 12, dict(spacing=3)), ('open', 'pale_angel_statue', 2, dict(spacing=8)), ('open', 'pale_mortuary_slab', 1, dict(spacing=8))]),
        (r'fields|shanties', ['house'], street + [('open', 'pale_arched_gravestone', 3, dict(spacing=5)), ('open', 'street_sack_pile', 2, dict(spacing=4)), ('open', 'street_barrel_stack', 2, dict(spacing=5))]),
        (r'.*', ['library', 'house', 'ossuary'], street + [('open', 'pale_arched_gravestone', 3, dict(spacing=6)), ('open', 'pale_ivory_clock', 1, dict(spacing=9)), ('edge', 'pale_wall_mirror', 1)]),
    ]
    return dict(style='pale', rooms=rooms, rules=rules)


# ------------------------------------------------------------------ Cinder Pact
def cinder():
    street = [('lamps', 'cinder_street_lamp', 7, 16), ('open', 'cinder_rail_lamp_stand', 3, dict(spacing=9))]
    rooms = dict(
        forge=[('wall', 'cinder_forge_hearth', 2, 'any'), ('free', 'cinder_anvil_stand', 3, 'center'), ('wall', 'cinder_ingot_rack', 3, 'any'), ('wall', 'cinder_tool_wall', 3, 'any'), ('wall', 'cinder_bellows', 2, 'any'),
               ('wall', 'cinder_coal_bin', 2, 'any'), ('free', 'cinder_crucible', 2, 'center')],
        smelter=[('free', 'cinder_crucible', 3, 'center'), ('wall', 'cinder_forge_hearth', 3, 'any'), ('wall', 'cinder_coal_bin', 3, 'any'), ('wall', 'cinder_bellows', 2, 'any'), ('wall', 'cinder_ingot_rack', 2, 'any')],
        hall=[('rug',), ('wall', 'cinder_bookcase', 3, 'any'), ('wall', 'cinder_forge_hearth', 1, 'mid'), ('wall', 'cinder_ingot_rack', 2, 'any'), ('wall', 'cinder_tool_wall', 1, 'any'), ('free', 'library_globe', 1, 'center')],
        house=[('rug',), ('wall', 'cinder_forge_hearth', 1, 'any'), ('wall', 'cinder_bookcase', 2, 'any'), ('wall', 'cinder_tool_wall', 1, 'any'), ('wall', 'cinder_coal_bin', 1, 'any')],
    )
    rules = [
        (r'^mono$|core', ['hall', 'forge', 'smelter'], street + [('centre', 'cinder_crucible', 1), ('open', 'cinder_anvil_stand', 3, dict(spacing=6)), ('open', 'cinder_coal_bin', 3, dict(spacing=5)),
                                                                  ('open', 'cinder_ingot_rack', 2, dict(spacing=6)), ('open', 'street_park_bench', 4, dict(spacing=5, radius=12)),
                                                                  ('edge', 'vesper_notice_board', 1)]),
        (r'foundry', ['forge', 'smelter', 'forge', 'hall'], street + [('open', 'cinder_crucible', 3, dict(spacing=5)), ('open', 'cinder_anvil_stand', 4, dict(spacing=4)), ('open', 'cinder_bellows', 2, dict(spacing=6)),
                                                                       ('open', 'cinder_coal_bin', 3, dict(spacing=4)), ('open', 'cinder_forge_hearth', 2, dict(spacing=8))]),
        (r'smelters', ['smelter', 'forge', 'smelter'], street + [('open', 'cinder_crucible', 4, dict(spacing=5)), ('open', 'cinder_coal_bin', 4, dict(spacing=4)), ('open', 'cinder_ingot_rack', 3, dict(spacing=5)),
                                                                   ('open', 'cinder_forge_hearth', 2, dict(spacing=8))]),
        (r'pit', ['forge'], street + [('open', 'cinder_crucible', 3, dict(spacing=6)), ('open', 'cinder_bellows', 2, dict(spacing=6)), ('open', 'cinder_coal_bin', 3, dict(spacing=4))]),
        (r'forge', ['forge', 'smelter', 'house'], street + [('open', 'cinder_anvil_stand', 3, dict(spacing=5)), ('open', 'cinder_coal_bin', 3, dict(spacing=4)), ('open', 'cinder_forge_hearth', 1, dict(spacing=8)),
                                                           ('open', 'cinder_ingot_rack', 2, dict(spacing=6))]),
        (r'terraces', ['house', 'hall'], street + [('open', 'cinder_anvil_stand', 2, dict(spacing=6)), ('open', 'cinder_coal_bin', 2, dict(spacing=5)), ('open', 'street_crate_stack', 2, dict(spacing=5)),
                                                    ('open', 'cinder_bellows', 1, dict(spacing=7))]),
        (r'market', ['house'], street + [('open', 'cinder_market_stall', 6, dict(spacing=4, radius=16)), ('centre', 'cinder_crucible', 1), ('open', 'cinder_ingot_rack', 2, dict(spacing=5)),
                                         ('open', 'street_crate_stack', 2, dict(spacing=5)), ('open', 'cinder_coal_bin', 2, dict(spacing=5))]),
        (r'grave', ['house'], street + [('open', 'vesper_cross_gravestone', 6, dict(spacing=3)), ('open', 'cinder_coal_bin', 2, dict(spacing=5))]),
        (r'fields|shanties', ['house'], street + [('open', 'cinder_coal_bin', 3, dict(spacing=4)), ('open', 'street_sack_pile', 2, dict(spacing=4)), ('open', 'street_barrel_stack', 2, dict(spacing=5)),
                                                    ('open', 'cinder_anvil_stand', 1, dict(spacing=6))]),
        (r'.*', ['hall', 'house', 'forge'], street + [('open', 'cinder_anvil_stand', 2, dict(spacing=6)), ('open', 'cinder_coal_bin', 2, dict(spacing=5)), ('open', 'cinder_forge_hearth', 1, dict(spacing=8))]),
    ]
    return dict(style='cinder', rooms=rooms, rules=rules)


# ------------------------------------------------------------------ Ashen Pack
def ashen():
    street = [('lamps', 'ashen_street_lamp', 8, 14)]
    rooms = dict(
        packhall=[('rug',), ('wall', 'ashen_trophy_wall', 4, 'any'), ('free', 'ashen_bone_table', 3, 'center'), ('wall', 'ashen_pelt_rack', 3, 'any'), ('wall', 'ashen_smoke_rack', 2, 'any'),
                  ('wall', 'ashen_fur_bedroll', 4, 'any'), ('wall', 'frost_hearth', 1, 'mid')],
        den=[('wall', 'ashen_fur_bedroll', 5, 'any'), ('wall', 'ashen_pelt_rack', 2, 'any'), ('wall', 'ashen_trophy_wall', 2, 'any'), ('free', 'frost_hearth', 1, 'center'), ('wall', 'ashen_bookcase', 1, 'any')],
        tent=[('free', 'frost_hearth', 1, 'center'), ('wall', 'ashen_fur_bedroll', 3, 'any'), ('wall', 'ashen_pelt_rack', 1, 'any')],
    )
    rules = [
        (r'^mono$|camp$|core', ['packhall', 'den', 'den'], street + [('centre', 'frost_hearth', 1), ('open', 'ashen_bone_table', 2, dict(spacing=6)), ('open', 'frost_hide_tent', 3, dict(spacing=5)),
                                                                      ('open', 'ashen_smoke_rack', 2, dict(spacing=6)), ('open', 'frost_wolf_statue', 1, dict(spacing=9))]),
        (r'halls', ['packhall', 'packhall', 'den'], street + [('open', 'ashen_bone_table', 3, dict(spacing=5)), ('open', 'ashen_pelt_rack', 3, dict(spacing=5)), ('open', 'ashen_smoke_rack', 2, dict(spacing=6)),
                                                              ('open', 'frost_hearth', 1, dict(spacing=8))]),
        (r'tents', ['tent', 'tent'], street + [('open', 'frost_hide_tent', 5, dict(spacing=4)), ('open', 'ashen_fur_bedroll', 5, dict(spacing=3)), ('open', 'frost_hearth', 2, dict(spacing=6)),
                                                  ('open', 'ashen_pelt_rack', 2, dict(spacing=5))]),
        (r'rings', ['den'], street + [('centre', 'frost_wolf_statue', 1), ('open', 'frost_rune_stone', 4, dict(spacing=5)), ('open', 'frost_hearth', 1, dict(spacing=7))]),
        (r'market', ['den'], street + [('open', 'ashen_market_stall', 6, dict(spacing=4, radius=16)), ('open', 'ashen_smoke_rack', 3, dict(spacing=4)), ('open', 'ashen_pelt_rack', 3, dict(spacing=5)),
                                       ('centre', 'frost_hearth', 1), ('open', 'street_crate_stack', 2, dict(spacing=5))]),
        (r'grave', ['den'], street + [('open', 'penitent_cracked_gravestone', 8, dict(spacing=3)), ('open', 'frost_rune_stone', 3, dict(spacing=6)), ('open', 'frost_wolf_statue', 1, dict(spacing=9))]),
        (r'fields|shanties', ['den'], street + [('open', 'ashen_fur_bedroll', 3, dict(spacing=4)), ('open', 'ashen_smoke_rack', 2, dict(spacing=5)), ('open', 'street_sack_pile', 2, dict(spacing=4)),
                                                  ('open', 'frost_hearth', 1, dict(spacing=7))]),
        (r'.*', ['den', 'packhall'], street + [('open', 'frost_hide_tent', 2, dict(spacing=5)), ('open', 'ashen_pelt_rack', 2, dict(spacing=5)), ('open', 'ashen_smoke_rack', 1, dict(spacing=7)),
                                                 ('open', 'frost_hearth', 1, dict(spacing=7))]),
    ]
    return dict(style='ashen', rooms=rooms, rules=rules)


# ------------------------------------------------------------------ Penitent Order
def penitent():
    street = [('lamps', 'penitent_street_lamp', 8, 14)]
    rooms = dict(
        scriptorium=[('runner', 'penitent_carpet', 3), ('free', 'penitent_scriptorium_desk', 4, 'center'), ('run', 'penitent_bookcase', 8), ('wall', 'penitent_library_ladder', 2, 'any'), ('wall', 'penitent_chained_lectern', 2, 'any'),
                     ('hang', 'penitent_saffron_censer', 3), ('wall', 'penitent_candle_rack', 2, 'any')],
        chapel=[('runner', 'penitent_carpet', 3), ('free', 'penitent_kneeler', 4, 'center'), ('wall', 'penitent_confessional', 2, 'any'), ('wall', 'penitent_candle_rack', 3, 'any'), ('hang', 'penitent_saffron_censer', 3),
                ('wall', 'penitent_chained_lectern', 1, 'mid')],
        cell=[('rug',), ('wall', 'penitent_monk_cot', 2, 'any'), ('wall', 'penitent_kneeler', 1, 'any'), ('wall', 'penitent_candle_rack', 1, 'any'), ('wall', 'penitent_bookcase', 1, 'any')],
        barracks=[('wall', 'penitent_monk_cot', 6, 'any'), ('wall', 'penitent_candle_rack', 2, 'any'), ('wall', 'dawn_armour_stand', 2, 'any'), ('free', 'penitent_kneeler', 2, 'center')],
        hall=[('runner', 'penitent_carpet', 3), ('rug',), ('wall', 'penitent_bookcase', 3, 'any'), ('wall', 'penitent_candle_rack', 2, 'any'), ('hang', 'penitent_saffron_censer', 2),
              ('wall', 'penitent_confessional', 1, 'any')],
    )
    rules = [
        (r'^mono$|core', ['scriptorium', 'chapel', 'hall'], street + [('centre', 'penitent_fountain', 1), ('open', 'penitent_monk_statue', 2, dict(spacing=8)), ('open', 'penitent_well', 1, dict(spacing=9)),
                                                                      ('open', 'penitent_kneeler', 3, dict(spacing=5)), ('open', 'street_park_bench', 4, dict(spacing=5, radius=12)),
                                                                      ('edge', 'vesper_notice_board', 1)]),
        (r'cloister', ['chapel', 'scriptorium', 'hall'], street + [('centre', 'penitent_fountain', 1), ('open', 'penitent_well', 2, dict(spacing=8)), ('open', 'penitent_monk_statue', 4, dict(spacing=6)),
                                                                    ('open', 'penitent_kneeler', 4, dict(spacing=4)), ('open', 'penitent_candle_rack', 3, dict(spacing=5))]),
        (r'penance', ['chapel', 'cell'], street + [('open', 'penitent_confessional', 2, dict(spacing=6)), ('open', 'penitent_kneeler', 4, dict(spacing=4)), ('open', 'penitent_candle_rack', 3, dict(spacing=5)),
                                                   ('centre', 'penitent_monk_statue', 1), ('open', 'penitent_cracked_gravestone', 3, dict(spacing=5))]),
        (r'barracks', ['barracks', 'barracks', 'cell'], street + [('open', 'dawn_training_dummy', 2, dict(spacing=5)), ('open', 'penitent_kneeler', 3, dict(spacing=4)), ('open', 'penitent_well', 1, dict(spacing=9))]),
        (r'ossuary', ['chapel', 'cell'], street + [('open', 'penitent_cracked_gravestone', 5, dict(spacing=4)), ('open', 'penitent_monk_statue', 2, dict(spacing=7)), ('open', 'penitent_candle_rack', 3, dict(spacing=5))]),
        (r'houses', ['cell', 'cell', 'scriptorium'], street + [('open', 'penitent_well', 1, dict(spacing=9)), ('open', 'penitent_kneeler', 2, dict(spacing=5)), ('open', 'penitent_candle_rack', 2, dict(spacing=6))]),
        (r'market', ['cell'], street + [('open', 'penitent_market_stall', 6, dict(spacing=4, radius=16)), ('centre', 'penitent_well', 1), ('open', 'penitent_candle_rack', 2, dict(spacing=6)),
                                        ('open', 'street_sack_pile', 2, dict(spacing=4)), ('open', 'street_crate_stack', 2, dict(spacing=5))]),
        (r'yard', ['barracks', 'hall'], street + [('centre', 'penitent_fountain', 1), ('open', 'penitent_kneeler', 4, dict(spacing=4)), ('open', 'penitent_monk_statue', 2, dict(spacing=8)), ('open', 'dawn_training_dummy', 2, dict(spacing=5))]),
        (r'grave', ['cell'], street + [('open', 'penitent_cracked_gravestone', 10, dict(spacing=3)), ('open', 'penitent_monk_statue', 2, dict(spacing=8)), ('open', 'penitent_candle_rack', 2, dict(spacing=6))]),
        (r'fields|shanties', ['cell'], street + [('open', 'street_sack_pile', 3, dict(spacing=4)), ('open', 'penitent_kneeler', 2, dict(spacing=5)), ('open', 'penitent_well', 1, dict(spacing=9))]),
        (r'.*', ['scriptorium', 'cell', 'chapel'], street + [('open', 'penitent_well', 1, dict(spacing=9)), ('open', 'penitent_kneeler', 2, dict(spacing=5)), ('open', 'penitent_candle_rack', 2, dict(spacing=6))]),
    ]
    return dict(style='penitent', rooms=rooms, rules=rules)


def castle():
    p = vesper()
    return p


CITIES = {
    'vesper_town': vesper(),
    'vesper_castle': castle(),
    'frostfang_lodge': frost(),
    'dawn_bastion': dawn(),
    'thorn_capital': thorn(),
    'pale_necropolis': pale(),
    'cinder_forge_city': cinder(),
    'ashen_warcamp': ashen(),
    'penitent_fortress': penitent(),
}


# ------------------------------------------------------------------ the interpreter
def run_room(E, ctx, room, ops):
    s = ctx.plan['style']
    m = 1.0 if room.area < 80 else min(2.6, room.area / 80)
    for op in ops:
        kind = op[0]
        if kind in ('wall', 'free', 'hang') and op[2] > 0:
            op = op[:2] + (max(1, round(op[2] * m)),) + op[3:]
        if kind == 'rug':
            E.place_rug(ctx, room, s)
        elif kind == 'runner':
            E.place_runner(ctx, room, op[1], op[2])
        elif kind == 'wall' and op[2] > 0:
            E.place_wall(ctx, room, op[1], op[2], op[3])
        elif kind == 'run':
            E.place_run(ctx, room, op[1], op[2])
        elif kind == 'free':
            E.place_free(ctx, room, op[1], op[2], near=op[3])
        elif kind == 'hang':
            E.place_hang(ctx, room, op[1], op[2])


def run_outdoor(E, ctx, ops):
    for op in ops:
        kind = op[0]
        if kind == 'lamps':
            E.street_lamps(ctx, op[1], op[2], max_n=op[3])
        elif kind == 'open':
            E.place_outdoor(ctx, op[1], op[2], 'open', **(op[3] if len(op) > 3 else {}))
        elif kind == 'centre':
            E.place_outdoor(ctx, op[1], op[2], 'centre', radius=16)
        elif kind == 'edge':
            E.place_outdoor(ctx, op[1], op[2], 'wall', **(op[3] if len(op) > 3 and isinstance(op[3], dict) else {}))
        elif kind == 'span':
            E.place_span(ctx, op[1], op[2])


def dress(ctx, module, plan, E):
    for pat, progs, outdoor in plan['rules']:
        if re.search(pat, module):
            break
    # streets and yards first (lamps claim the road edges), then the rooms
    run_outdoor(E, ctx, outdoor)
    rooms = sorted(ctx.rooms, key=lambda r: (r.y > ctx.surface + 3, -r.area))
    # rooms the furnishing engine (tools/furnish.py) already furnished are not dressed a second time
    eng = getattr(ctx, 'engine_rooms', [])
    if eng:
        def covered(room):
            n = sum(1 for (x, y, z) in room.cells if any(a <= x <= c and b <= y <= b + 1 and d <= z <= e for (a, b, d, c, e) in eng))
            return n * 2 >= room.area
        rooms = [r for r in rooms if not covered(r)]
    for i, room in enumerate(rooms[:14]):
        run_room(E, ctx, room, plan['rooms'][progs[i % len(progs)]])


def check_ids(E):
    ids = set(E.KINDS)
    for name, plan in CITIES.items():
        for prog in plan['rooms'].values():
            for op in prog:
                for a in op[1:2]:
                    if isinstance(a, str) and a not in ids and a.endswith(tuple('abcdefghijklmnopqrstuvwxyz')) and '_' in a:
                        raise SystemExit(f'{name}: unknown piece {a}')
        for pat, progs, ext in plan['rules']:
            for p in progs:
                assert p in plan['rooms'], (name, p)
            for op in ext:
                if op[1] not in ids:
                    raise SystemExit(f'{name}: unknown piece {op[1]}')
