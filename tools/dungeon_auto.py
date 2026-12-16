"""Recipes for every room kind of the dungeons, applied to the rooms the generator builds (replaces the random scatter of deco_*).

A room is cut along interior wall lines (a spine, a long partition) into rectangles; each rectangle is a Zone that gets the recipe of the room's kind
(per-dungeon overrides in KIND_RECIPE, one antechamber per boss dungeon in ANTE). Chests go only where the kind says so, a spawner gets a base of its own,
and every zone is checked for reachability. Installed into dungeons.DECO by dungeon_dress.install().
"""
import rooms as R
import dungeon_dress as DD

# kind -> (recipe, chest tier or 0, chest is a barrel, spawner mob list or False for none)
KINDS = {
    'barracks': ('barracks', 1, True, None), 'kitchen': ('kitchen', 1, True, None), 'lab': ('laboratory', 2, False, None), 'guard': ('armory', 1, False, 'elite'),
    'crypt': ('crypt_hall', 2, False, None), 'ossuary': ('ossuary_hall', 1, False, None), 'treasury': ('treasury', 3, False, False),
    'vault': ('treasury', 3, False, False), 'prison': ('prison_block', 1, True, None), 'ritual': ('ritual_chamber', 1, False, None), 'torture': ('torture_chamber', 1, False, None), 'forge': ('forge_hall', 1, False, None), 'office': ('foreman_office', 2, False, False), 'orrery': ('orrery_room', 0, False, False),
}
FLAT = {'office', 'barracks', 'prison', 'torture', 'guard', 'kitchen', 'lab', 'forge'}   # kinds that want a flat wall face (the pilasters come off)
KIND_RECIPE = {   # (dungeon, kind) -> recipe
    ('plague_asylum', 'barracks'): 'ward', ('plague_asylum', 'lab'): 'surgery', ('plague_asylum', 'guard'): 'watch_room',
    ('bone_colosseum', 'prison'): 'beast_pen', ('astral_observatory', 'library'): 'star_library',
    ('gallows_fort', 'guard'): 'watch_room', ('gallows_fort', 'forge'): 'forge_hall', ('gallows_fort', 'barracks'): 'barracks',
}
ANTE = {   # dungeon -> (x1, z1, y1) of the room that leads to the arena
    'blood_citadel': (48, 48, 46), 'glacial_catacombs': (44, 98, 12), 'witchfinder_spire': (37, 37, 60), 'plague_asylum': (40, 12, 6), 'sunken_catacombs': (58, 8, 16), 'bone_colosseum': (44, 8, 4), 'end_ossuary': (38, 76, 14),
}

ANTE_EXTRA = {'witchfinder_spire': ['gibbet_cage', 'skull_candles'], 'blood_citadel': ['blood_basin', 'blood_brazier'], 'plague_asylum': ['pale_mortuary_slab', 'skull_candles'], 'glacial_catacombs': ['sarcophagus', 'crypt_urn'], 'bone_colosseum': ['dawn_training_dummy', 'weapon_rack'], 'end_ossuary': ['crypt_urn', 'skull_candles']}


def _toward(t, r):
    lairs = getattr(t, 'lairs', None) or []
    if not lairs:
        return 'north'
    _, lx, ly, lz = lairs[0]
    cx, cz = r.c
    dx, dz = lx - cx, lz - cz
    if abs(dx) >= abs(dz):
        return 'east' if dx > 0 else 'west'
    return 'south' if dz > 0 else 'north'


def auto(kind):
    spec = KINDS[kind]

    def fn(t, r, th):
        recipe, tier, barrel, mobs = spec
        recipe = KIND_RECIPE.get((t.id, kind), recipe)
        ante = ANTE.get(t.id) == (r.x1, r.z1, r.y1)
        if ante:
            recipe, tier, mobs = 'antechamber', 0, False
        x1, z1, x2, z2 = r.inner()
        if kind in FLAT or ante:
            R.flatten_walls(t, x1, z1, x2, z2, r.y1, r.y2 - r.y1)
        rects = R.split_by_walls(t, x1, z1, x2, z2, r.y1)
        P = DD.plan_of(t)
        big = max(rects, key=lambda b: (b[2] - b[0] + 1) * (b[3] - b[1] + 1)) if rects else None
        for box in rects:
            z = P.zone(box[0], box[1], box[2], box[3], r.y1, recipe, h=max(3, r.y2 - r.y1), seed=int(t.r.random() * 1e9), listed=False)
            DD.reserve_doors(z, t, r)
            if mobs is not False and box == big:
                DD.nest(z, t, th)
            kw = dict(toward=_toward(t, r), extra=ANTE_EXTRA.get(t.id)) if ante else {}
            R.RECIPES[recipe](z, **kw)
            if tier and box == big:
                DD.chest_here(z, tier, barrel=barrel)
                if kind in ('treasury', 'vault'):
                    DD.chest_here(z, tier)
            z.finish()
            if mobs is not False and box == big:
                DD.put_nest(z, t, th, None, elite=(mobs == 'elite'))
        r.authored = 'antechamber' if ante else recipe
    return fn


def install(DECO):
    for kind in KINDS:
        if kind in DECO:
            DD.D_old.setdefault(kind, DECO[kind])
        DECO[kind] = auto(kind)
