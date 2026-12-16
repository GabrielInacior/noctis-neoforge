"""What furnishes which room: the programmes of tools/redress.py, by room function and by style.

A role is what a room is for (chapel, crypt, bedroom, library, forge, armoury, ...). redress.py decides the
role of every room from the blocks around it; this module says what each role holds in a given style (the
prefix of a faction's own pieces: vesper, thorn, pale, cinder, dawn, penitent, frost, ashen) and with which
coffin (pine, vesper, strigoi, lilin, draugr), then assigns a style and the fallback roles to every template.

Ops    ('rug',) ('runner', id, width) ('run', id, n) ('wall', id, n, where) ('free', id, n, near) ('hang', id, n)
       ('coffin', id, n, mode)   lying coffins, foot to the wall in rows (foot_wall) or loose (free)
       ('niche', id, n)          tall pieces in wall niches
Ids may use {s} (the style) and {c} (the coffin style); an op with {c} is dropped where the plan has no coffin.
"""
from collections import OrderedDict

LECTERN = dict(vesper='vesper_reading_lectern', thorn='thorn_reading_lectern', pale='pale_reading_lectern', penitent='penitent_chained_lectern')
LADDER = dict(vesper='vesper_library_ladder', dawn='dawn_library_ladder', penitent='penitent_library_ladder')
STATUE = dict(vesper='vesper_weeping_statue', pale='pale_angel_statue', penitent='penitent_monk_statue', frost='frost_wolf_statue', thorn='pale_angel_statue',
              dawn='penitent_monk_statue', cinder='pale_angel_statue', ashen='frost_wolf_statue')
MIRROR = dict(vesper='vesper_standing_mirror', pale='pale_wall_mirror', thorn='vesper_standing_mirror')
CLOCK = dict(vesper='vesper_grandfather_clock', pale='pale_ivory_clock')
FIRE = dict(vesper='vesper_fireplace', frost='frost_hearth', ashen='frost_hearth', cinder='cinder_forge_hearth', dawn='cinder_forge_hearth', penitent='cinder_forge_hearth')
CARPET = ('vesper', 'frost', 'dawn', 'thorn', 'pale', 'cinder', 'ashen', 'penitent')


def maybe(table, s, op):
    """The op with the style's piece, or nothing when the style has none."""
    return [op(table[s])] if s in table else []


def library(s):
    ops = [('run', '{s}_bookcase', 9), ('rug',), ('free', 'library_globe', 1, 'center')]
    ops += maybe(LECTERN, s, lambda i: ('wall', i, 2, 'any'))
    ops += maybe(LADDER, s, lambda i: ('wall', i, 1, 'any'))
    ops += [('wall', 'library_scroll_rack', 2, 'any'), ('free', 'library_map_table', 1, 'center'), ('wall', 'library_orrery', 1, 'any')]
    ops += maybe(MIRROR, s, lambda i: ('wall', i, 1, 'any'))
    if s == 'thorn':
        ops += [('wall', 'thorn_greenhouse_case', 2, 'any')]
    return ops


def study(s):
    ops = [('rug',), ('run', '{s}_bookcase', 5), ('free', 'library_map_table', 1, 'center'), ('wall', 'library_globe', 1, 'any'), ('wall', 'library_alchemist_shelf', 2, 'any')]
    ops += maybe(LECTERN, s, lambda i: ('wall', i, 1, 'any'))
    if s == 'penitent':
        ops.insert(1, ('free', 'penitent_scriptorium_desk', 3, 'center'))
    return ops


def observatory(s):
    return [('rug',), ('free', 'library_orrery', 1, 'center'), ('wall', 'library_globe', 1, 'any'), ('free', 'library_map_table', 1, 'center'), ('wall', 'library_scroll_rack', 3, 'any'),
            ('run', '{s}_bookcase', 6), ('wall', 'library_alchemist_shelf', 2, 'any')] + maybe(LECTERN, s, lambda i: ('wall', i, 1, 'any'))


def bedroom(s):
    """A vampire bedchamber has a lying coffin with its foot to the wall; others sleep as their people do."""
    if s == 'vesper':
        return [('rug',), ('coffin', '{c}_coffin', 1, 'foot_wall'), ('wall', 'vesper_wardrobe', 2, 'corner'), ('wall', 'vesper_standing_mirror', 1, 'any'),
                ('wall', 'vesper_fireplace', 1, 'mid'), ('free', 'vesper_tea_table', 1, 'center'), ('wall', 'vesper_grandfather_clock', 1, 'corner')]
    if s == 'thorn':
        return [('rug',), ('coffin', '{c}_coffin', 1, 'foot_wall'), ('wall', 'thorn_rose_trellis', 2, 'any'), ('wall', 'vesper_standing_mirror', 1, 'any'),
                ('wall', 'thorn_greenhouse_case', 1, 'any'), ('free', 'thorn_rose_planter', 1, 'center')]
    if s == 'cinder':
        return [('rug',), ('coffin', '{c}_coffin', 1, 'foot_wall'), ('wall', 'cinder_forge_hearth', 1, 'mid'), ('wall', 'cinder_tool_wall', 1, 'any'), ('wall', 'cinder_ingot_rack', 1, 'any')]
    if s == 'pale':
        return [('rug',), ('wall', 'frost_fur_pallet', 2, 'any'), ('wall', 'pale_wall_mirror', 1, 'any'), ('wall', 'pale_ivory_clock', 1, 'corner'), ('wall', 'pale_bookcase', 1, 'any')]
    if s == 'dawn':
        return [('rug',), ('wall', 'dawn_bunk_bed', 2, 'any'), ('wall', 'dawn_armour_stand', 1, 'corner'), ('wall', 'dawn_rifle_rack', 1, 'any'), ('wall', 'street_crate_stack', 1, 'any'),
                ('wall', 'dawn_bookcase', 1, 'any')]
    if s == 'frost':
        return [('rug',), ('wall', 'frost_fur_pallet', 2, 'any'), ('wall', 'frost_pelt_rack', 1, 'any'), ('free', 'frost_hearth', 1, 'center'), ('wall', 'frost_drying_rack', 1, 'any')]
    if s == 'ashen':
        return [('wall', 'ashen_fur_bedroll', 3, 'any'), ('wall', 'ashen_pelt_rack', 1, 'any'), ('wall', 'ashen_trophy_wall', 1, 'any'), ('free', 'frost_hearth', 1, 'center')]
    return [('rug',), ('wall', 'penitent_monk_cot', 2, 'any'), ('wall', 'penitent_kneeler', 1, 'any'), ('wall', 'penitent_candle_rack', 1, 'any'), ('wall', 'penitent_bookcase', 1, 'any')]


def guest(s):
    if s in ('vesper', 'thorn'):
        return [('rug',), ('wall', 'vesper_canopy_bed', 1, 'mid'), ('wall', 'vesper_wardrobe', 1, 'corner'), ('wall', 'vesper_standing_mirror', 1, 'any'), ('free', 'vesper_tea_table', 1, 'center')]
    return bedroom(s)


def dormitory(s):
    if s in ('vesper',):
        return [('rug',), ('wall', 'vesper_canopy_bed', 4, 'any'), ('wall', 'vesper_wardrobe', 3, 'any'), ('wall', 'street_crate_stack', 1, 'any')]
    if s in ('cinder', 'thorn'):
        return [('coffin', '{c}_coffin', 6, 'foot_wall'), ('wall', 'cinder_tool_wall', 2, 'any'), ('wall', 'cinder_ingot_rack', 1, 'any'), ('wall', 'street_crate_stack', 1, 'any')]
    if s == 'dawn':
        return [('runner', 'dawn_carpet', 1), ('wall', 'dawn_bunk_bed', 6, 'any'), ('wall', 'dawn_armour_stand', 3, 'any'), ('wall', 'dawn_rifle_rack', 2, 'any'), ('free', 'dawn_ammunition_crates', 1, 'center')]
    if s == 'penitent':
        return [('wall', 'penitent_monk_cot', 6, 'any'), ('wall', 'penitent_candle_rack', 2, 'any'), ('free', 'penitent_kneeler', 2, 'center')]
    if s == 'ashen':
        return [('wall', 'ashen_fur_bedroll', 6, 'any'), ('wall', 'ashen_pelt_rack', 2, 'any'), ('free', 'frost_hearth', 1, 'center')]
    return [('wall', 'frost_fur_pallet', 6, 'any'), ('wall', 'frost_pelt_rack', 2, 'any'), ('free', 'frost_hearth', 1, 'center')]


def chapel(s):
    """The pews are already there; the chapel gets its aisle, lectern, candles and saints."""
    ops = [('runner', '{s}_carpet', 1)]
    ops += maybe(LECTERN, s, lambda i: ('wall', i, 1, 'mid')) or [('wall', 'penitent_chained_lectern', 1, 'mid')]
    ops += [('wall', 'penitent_candle_rack', 3, 'any')] if s in ('vesper', 'dawn', 'penitent', 'pale') else [('wall', 'thorn_rose_planter', 2, 'any')] if s == 'thorn' else []
    ops += [('wall', STATUE[s], 2, 'corner')]
    if s in ('dawn', 'penitent'):
        ops += [('wall', 'penitent_confessional', 1, 'corner'), ('wall', 'dawn_armour_stand', 2, 'corner')]
    elif s in ('vesper', 'thorn', 'cinder'):
        ops += [('niche', '{c}_standing_coffin', 2), ('wall', 'pale_reliquary_niche', 1, 'any')]
    elif s == 'pale':
        ops += [('wall', 'pale_reliquary_niche', 2, 'any'), ('wall', 'pale_ivory_clock', 1, 'corner')]
    return ops


def crypt(s):
    """Coffins in rows with their foot to the wall, standing coffins in the niches, bones on the shelves."""
    return [('coffin', '{c}_coffin', 5, 'foot_wall'), ('niche', '{c}_standing_coffin', 3), ('wall', 'pale_ossuary_shelf', 2, 'any'), ('wall', 'pale_reliquary_niche', 2, 'any'),
            ('wall', 'penitent_candle_rack', 2, 'any'), ('free', 'penitent_kneeler', 1, 'center'), ('free', 'pale_mortuary_slab', 1, 'center')]


def mortuary(s):
    return [('free', 'pale_mortuary_slab', 3, 'center'), ('run', 'pale_ossuary_shelf', 6), ('wall', 'pale_reliquary_niche', 2, 'any'), ('wall', 'pale_ivory_clock', 1, 'corner'),
            ('wall', 'penitent_candle_rack', 2, 'any'), ('niche', '{c}_standing_coffin', 2)]


def forge(s):
    return [('wall', 'cinder_forge_hearth', 2, 'mid'), ('free', 'cinder_anvil_stand', 2, 'center'), ('wall', 'cinder_ingot_rack', 3, 'any'), ('wall', 'cinder_tool_wall', 2, 'any'),
            ('wall', 'cinder_bellows', 1, 'any'), ('wall', 'cinder_coal_bin', 2, 'any'), ('free', 'cinder_crucible', 1, 'center')]


def armoury(s):
    """Hunters keep rifles and armour stands; the vampires and wolves arm themselves with what their trade makes."""
    if s in ('dawn', 'penitent'):
        return [('rug',), ('wall', 'dawn_armour_stand', 4, 'any'), ('wall', 'dawn_rifle_rack', 3, 'any'), ('free', 'dawn_gunsmith_bench', 1, 'center'), ('wall', 'dawn_ammunition_crates', 2, 'any'),
                ('free', 'dawn_training_dummy', 1, 'center')]
    if s == 'cinder':
        return [('wall', 'cinder_tool_wall', 4, 'any'), ('wall', 'cinder_ingot_rack', 3, 'any'), ('free', 'cinder_anvil_stand', 1, 'center'), ('wall', 'cinder_coal_bin', 1, 'any'),
                ('free', 'dawn_training_dummy', 1, 'center')]
    if s in ('ashen', 'frost'):
        return [('wall', f'{s}_pelt_rack' if s == 'frost' else 'ashen_trophy_wall', 4, 'any'), ('wall', 'frost_pelt_rack', 2, 'any'), ('free', 'dawn_training_dummy', 1, 'center'),
                ('wall', 'street_crate_stack', 1, 'any')]
    if s == 'pale':
        return [('wall', 'pale_reliquary_niche', 3, 'any'), ('wall', 'pale_ivory_clock', 1, 'corner'), ('free', 'dawn_training_dummy', 1, 'center')]
    return [('rug',), ('wall', 'vesper_wardrobe', 3, 'any'), ('wall', 'vesper_standing_mirror', 1, 'any'), ('wall', 'cinder_tool_wall', 2, 'any'), ('free', 'dawn_training_dummy', 1, 'center')]


def kitchen(s):
    ops = [('free', 'frost_stew_cauldron', 1, 'center'), ('wall', 'street_barrel_stack', 2, 'any'), ('wall', 'street_crate_stack', 1, 'any'), ('wall', 'street_sack_pile', 2, 'any')]
    if s in ('frost', 'ashen', 'pale'):
        ops += [('wall', 'ashen_smoke_rack', 1, 'any'), ('wall', 'frost_drying_rack', 1, 'any')]
    elif s == 'vesper':
        ops += [('free', 'vesper_tea_table', 1, 'center'), ('wall', 'vesper_wardrobe', 1, 'any')]
    else:
        ops += [('wall', 'frost_drying_rack', 1, 'any'), ('wall', 'cinder_coal_bin', 1, 'any')]
    return ops


def store(s):
    return [('wall', 'street_barrel_stack', 3, 'any'), ('wall', 'street_crate_stack', 3, 'any'), ('wall', 'street_sack_pile', 2, 'any'), ('wall', 'library_scroll_rack', 1, 'any')]


def alchemy(s):
    ops = [('wall', 'library_alchemist_shelf', 3, 'any'), ('free', 'cinder_crucible', 1, 'center'), ('wall', 'library_scroll_rack', 1, 'any'), ('wall', 'street_barrel_stack', 1, 'any')]
    if s == 'thorn':
        ops += [('wall', 'thorn_greenhouse_case', 2, 'any')]
    return ops


def prison(s):
    return [('wall', 'street_prisoner_cage', 3, 'any'), ('free', 'pale_mortuary_slab', 1, 'center'), ('wall', 'cinder_tool_wall', 2, 'any'), ('wall', 'cinder_coal_bin', 1, 'any'),
            ('wall', 'street_barrel_stack', 1, 'any')]


def hall(s):
    if s == 'vesper':
        return [('rug',), ('runner', 'vesper_carpet', 1), ('wall', 'vesper_upright_piano', 1, 'mid'), ('wall', 'vesper_fireplace', 1, 'mid'), ('wall', 'vesper_grandfather_clock', 2, 'corner'),
                ('wall', 'vesper_standing_mirror', 1, 'any'), ('free', 'vesper_tea_table', 2, 'center'), ('wall', 'vesper_gramophone', 1, 'any')]
    if s == 'thorn':
        return [('rug',), ('runner', 'thorn_carpet', 1), ('wall', 'thorn_rose_trellis', 2, 'any'), ('free', 'thorn_fountain', 1, 'center'), ('wall', 'thorn_rose_planter', 3, 'any'),
                ('wall', 'thorn_reading_lectern', 1, 'any'), ('wall', 'vesper_harpsichord', 1, 'any')]
    if s == 'pale':
        return [('rug',), ('wall', 'pale_wall_mirror', 3, 'any'), ('wall', 'pale_ivory_clock', 2, 'corner'), ('free', 'pale_angel_statue', 1, 'center'), ('wall', 'pale_reliquary_niche', 2, 'any')]
    if s == 'cinder':
        return [('rug',), ('wall', 'cinder_forge_hearth', 1, 'mid'), ('wall', 'cinder_ingot_rack', 2, 'any'), ('wall', 'cinder_tool_wall', 2, 'any'), ('wall', 'cinder_bookcase', 2, 'any'),
                ('free', 'library_globe', 1, 'center')]
    if s == 'dawn':
        return [('rug',), ('runner', 'dawn_carpet', 1), ('wall', 'dawn_armour_stand', 4, 'any'), ('wall', 'dawn_bookcase', 3, 'any'), ('wall', 'library_scroll_rack', 2, 'any'),
                ('free', 'library_map_table', 1, 'center')]
    if s == 'penitent':
        return [('runner', 'penitent_carpet', 1), ('rug',), ('wall', 'penitent_bookcase', 3, 'any'), ('wall', 'penitent_candle_rack', 2, 'any'), ('hang', 'penitent_saffron_censer', 2),
                ('wall', 'penitent_confessional', 1, 'any')]
    if s == 'ashen':
        return [('rug',), ('wall', 'ashen_trophy_wall', 4, 'any'), ('free', 'ashen_bone_table', 3, 'center'), ('wall', 'ashen_pelt_rack', 3, 'any'), ('wall', 'ashen_smoke_rack', 2, 'any'),
                ('free', 'frost_hearth', 1, 'center')]
    return [('rug',), ('free', 'frost_hearth', 1, 'center'), ('wall', 'frost_totem_pole', 2, 'corner'), ('wall', 'frost_pelt_rack', 3, 'any'), ('wall', 'frost_rune_stone', 2, 'any'),
            ('wall', 'frost_fur_pallet', 3, 'any'), ('wall', 'frost_bookcase', 2, 'any')]


def music(s):
    return [('rug',), ('wall', 'vesper_upright_piano', 1, 'mid'), ('wall', 'vesper_harpsichord', 1, 'any'), ('wall', 'vesper_gramophone', 1, 'any'), ('free', 'vesper_tea_table', 2, 'center'),
            ('wall', 'vesper_grandfather_clock', 1, 'corner'), ('wall', 'vesper_standing_mirror', 1, 'any')]


def shrine(s):
    return [('wall', 'penitent_candle_rack', 3, 'any'), ('wall', STATUE[s], 1, 'mid'), ('free', 'penitent_kneeler', 2, 'center'), ('wall', 'pale_reliquary_niche', 1, 'any')] \
        + maybe(LECTERN, s, lambda i: ('wall', i, 1, 'any'))


def den(s):
    """A werewolf lodge: the hearth in the middle, pelts, bedding and bones."""
    if s in ('ashen', 'pale'):
        return hall('ashen')
    return [('rug',), ('free', 'frost_hearth', 1, 'center'), ('wall', 'frost_pelt_rack', 3, 'any'), ('wall', 'frost_fur_pallet', 5, 'any'), ('wall', 'frost_drying_rack', 2, 'any'),
            ('wall', 'frost_stew_cauldron', 1, 'any'), ('wall', 'frost_totem_pole', 2, 'corner')]


def watch(s):
    """A guard room: bunks and racks."""
    return [('wall', 'dawn_bunk_bed', 3, 'any'), ('wall', 'dawn_rifle_rack', 2, 'any'), ('wall', 'dawn_armour_stand', 2, 'any'), ('free', 'dawn_ammunition_crates', 1, 'center')]


ROLES = dict(library=library, study=study, observatory=observatory, bedroom=bedroom, guest=guest, dormitory=dormitory, chapel=chapel, crypt=crypt, mortuary=mortuary, forge=forge,
             armoury=armoury, kitchen=kitchen, store=store, alchemy=alchemy, prison=prison, hall=hall, music=music, shrine=shrine, den=den, watch=watch)


def plan(style, coffin=None, default=(), outdoor=(), swap=True, only=None, max_rooms=60, min_area=16, **extra):
    roles = OrderedDict((r, fn(style)) for r, fn in ROLES.items() if not only or r in only)
    listed = set(default) | set(extra.get('ground', ())) | set(extra.get('upper', ())) | set(extra.get('under', ()))
    ban = set(extra.pop('ban', ())) | ({'prison'} - listed)
    d = dict(ban=ban, style=style, coffin=coffin, roles=roles, default=list(default), outdoor=list(outdoor), swap=swap, max_rooms=max_rooms, min_area=min_area)
    d.update(extra)
    return d


# ------------------------------------------------------------------ the templates
LAMPS = lambda s, n=10: [('lamps', f'{s}_street_lamp', 8, n)]    # noqa: E731


def plans():
    """key -> (path relative to the structure folder, plan)."""
    P = OrderedDict()

    def add(name, **kw):
        style = kw.pop('style')
        P[name] = (name + '.nbt', plan(style, **kw))
    # ---- vampires (Vesper, Lilin, Draugr, Strigoi)
    add('vesper_manor', style='vesper', coffin='vesper', ground=['hall','music','library'], upper=['bedroom','guest','study'], under=['crypt','store'], outdoor=LAMPS('vesper', 6))
    add('vesper_city', style='vesper', coffin='vesper', ground=['hall','library','store'], upper=['bedroom','study','guest'], under=['store'],
        outdoor=LAMPS('vesper') + [('open', 'vesper_cross_gravestone', 3, dict(spacing=4)), ('centre', 'vesper_well', 1)])
    add('vesper_blood_shrine', style='vesper', coffin='vesper', ground=['shrine','crypt'], upper=['shrine'], under=['crypt'])
    add('blood_cathedral', style='vesper', coffin='vesper', ground=['chapel','library'], upper=['library','study'], under=['crypt'])
    add('velvet_caravan', style='vesper', coffin='vesper', ground=['guest','hall'], upper=['guest'], under=[])
    add('scarlet_belfry', style='vesper', coffin='vesper', ground=['shrine'], upper=[], under=[])
    add('capela', style='vesper', coffin='pine', ground=['shrine'], upper=[], under=[])
    add('lilin_spire', style='thorn', coffin='lilin', ground=['hall','library'], upper=['study','bedroom','alchemy','library'], under=['crypt'])
    add('nyx_sanctum', style='thorn', coffin='lilin', ground=['chapel','library','hall'], upper=['study','library'], under=['crypt'])
    add('strigoi_crypt', style='pale', coffin='strigoi', ground=['crypt','mortuary'], upper=['mortuary'], under=['crypt','mortuary'])
    add('draugr_barrow', style='cinder', coffin='draugr', ban=('armoury',), ground=['crypt','dormitory'], upper=['dormitory'], under=['crypt'])
    add('vharn_citadel', style='cinder', coffin='draugr', ground=['hall','armoury','dormitory'], upper=['dormitory','bedroom','forge'], under=['forge','store'])
    # ---- hunters (Dawn Order, Gunwarden, Witchfinders)
    add('dawn_chapel', style='dawn', coffin='pine', ground=['chapel','library'], upper=['dormitory','library','study'], under=['crypt'])
    add('gunwarden_watchtower', style='dawn', coffin='pine', ground=['armoury','store'], upper=['watch','study'], under=['store'])
    add('hunters_last_stand', style='dawn', coffin='pine', ground=['watch','armoury'], upper=['watch'], under=[])
    add('hunter_village', style='dawn', coffin='pine', ground=['hall','kitchen','study'], upper=['bedroom'], under=['store'],
        outdoor=LAMPS('dawn', 8) + [('centre', 'dawn_well', 1), ('open', 'dawn_training_dummy', 2, dict(spacing=6))])
    add('lantern_hospice', style='dawn', coffin='pine', ground=['dormitory','alchemy','chapel'], upper=['dormitory'], under=[])
    add('witchfinder_pyre', style='dawn', coffin='pine', ground=['watch','store'], upper=['watch'], under=[])
    add('witchfinder_spire', style='dawn', coffin='pine', ground=['prison','armoury'], upper=['study','library','study'], under=['prison','store'])
    add('nightblade_hideout', style='dawn', coffin='pine', ground=['store','armoury'], upper=['dormitory','study'], under=['store'])
    add('arcanum_observatory', style='dawn', coffin='pine', ground=['library','study'], upper=['observatory','library'], under=[])
    # ember_bastion: its rooms are authored (tools/ember_bastion_build.py, tools/single_zones.py); no generic redress
    # ---- werewolves (Frostfang, Bloodmaw, Moonhowl, Thornhide)
    add('frost_longhouse', style='frost', coffin='pine', ground=['den','kitchen'], upper=['den'], under=[])
    add('winter_lodge', style='frost', coffin='pine', ground=['den'], upper=['den'], under=[])
    add('winter_moot', style='frost', coffin='pine', ground=['hall','den'], upper=['den'], under=[])
    add('fang_hold', style='frost', coffin='pine', ground=['hall','den','kitchen'], upper=['bedroom','den'], under=['store'], outdoor=LAMPS('frost', 8) + [('centre', 'frost_hearth', 1)])
    add('bloodmaw_camp', style='ashen', coffin='pine', ground=['hall','dormitory'], upper=['dormitory'], under=[])
    add('moonhowl_circle', style='pale', coffin='pine', ground=['shrine'], upper=[], under=[])
    add('thornhide_grove', style='frost', coffin='pine', ground=['den','shrine'], upper=['den'], under=[])
    # ---- Gehena
    add('thorn_court', style='thorn', coffin='vesper', ground=['hall','music','library','guest'], upper=['bedroom','library','study','guest','alchemy'], under=['crypt','store'], outdoor=LAMPS('thorn', 12))
    add('ivory_keep', style='pale', coffin='pine', ground=['hall','mortuary','library'], upper=['bedroom','library','study'], under=['mortuary'])
    add('cinder_palace', style='cinder', coffin='draugr', ground=['hall','armoury','forge'], upper=['bedroom','dormitory','hall'], under=['forge','store'], outdoor=LAMPS('cinder', 10))
    add('ashen_warren', style='ashen', coffin='pine', ground=['hall','kitchen','dormitory'], upper=['dormitory','hall'], under=['dormitory','kitchen'])
    # penitent_monastery: rooms come from monastery_build.py (the redress plan furnished the old sealed boxes)
    # add('penitent_monastery', style='penitent', coffin='pine', ground=['chapel','study','kitchen'], upper=['dormitory','study'], under=['crypt','store'], outdoor=LAMPS('penitent', 8))
    add('sunken_cathedral', style='vesper', coffin='vesper', ground=['chapel','crypt'], upper=['chapel'], under=['crypt'])
    # seraph_gate: its gatehouse rooms are authored (tools/seraph_gatehouse.py, tools/single_zones.py); no generic redress
    add('void_observatory', style='pale', coffin='pine', ground=['observatory','study'], upper=['study'], under=[])
    # ---- the wards of the three big houses: one template per function
    KIND = dict(archive=['library', 'study'], bazaar=['store', 'hall'], belfry=['shrine', 'watch'], cloister=['chapel', 'study', 'dormitory'], distillery=['alchemy', 'store', 'kitchen'],
                forge=['forge', 'store'], gate=['watch', 'armoury'], guildhall=['hall', 'library', 'study'], seat0=['hall', 'bedroom', 'study', 'guest'], seat1=['hall', 'bedroom', 'guest'],
                square0=[], square1=[])
    for house, coffin in (('vesper', 'vesper'), ('frost', 'pine'), ('dawn', 'pine')):
        for kind, default in KIND.items():
            out = []
            if kind == 'bazaar':
                out = LAMPS(house, 8) + [('open', f'{house}_market_stall', 4, dict(spacing=4, radius=14)), ('open', 'street_barrel_stack', 2, dict(spacing=5))]
            elif kind.startswith('square'):
                out = LAMPS(house, 10) + [('centre', f'{house}_well', 1), ('open', 'street_park_bench' if house == 'vesper' else f'{house}_hearth' if house == 'frost' else 'dawn_training_dummy', 3, dict(spacing=6))]
            elif kind in ('gate', 'forge', 'belfry'):
                out = LAMPS(house, 6)
            P[f'wards/{house}_{kind}'] = (f'wards/{house}_{kind}.nbt', plan(house, coffin=coffin, default=default, outdoor=out))
    return P


def check_ids(E):
    ids = set(E.KINDS)
    for key, (rel, plan_) in plans().items():
        for name, ops in plan_['roles'].items():
            for op in ops:
                if len(op) > 1 and isinstance(op[1], str):
                    i = op[1].replace('{s}', plan_['style']).replace('{c}', plan_['coffin'] or 'pine')
                    if op[0] in ('rug',):
                        continue
                    if i not in ids:
                        raise SystemExit(f'{key}: role {name}: unknown piece {i}')
        for op in plan_['outdoor']:
            if op[1] not in ids:
                raise SystemExit(f'{key}: unknown outdoor piece {op[1]}')
        for d in plan_['default']:
            assert d in plan_['roles'], (key, d)
