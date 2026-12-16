"""Zone tables of round 10: what every room of the big singles is for. Read by castle_rooms.furnish through castle_dress.

A zone is dict(rect=(x1, z1, x2, z2), y=floor block y, recipe, label, chest=loot table name under chests/ or None, spawner=mob id or None).
`rect` may be larger than the room: castle_rooms.fit() takes the largest clear rectangle of floor inside it.
"""

AUTHORED = ('thorn_court', 'vharn_citadel', 'fang_hold', 'hunter_village', 'vesper_city', 'nyx_sanctum')


def Z(rect, y, recipe, label, chest=None, spawner=None, **kw):
    d = dict(rect=rect, y=y, recipe=recipe, label=label, chest=chest, spawner=spawner)
    d.update(kw)
    return d


# ------------------------------------------------------------------------------------------------ thorn_court
THORN_PLOTS = [(9, 9, 10, 9), (20, 9, 9, 10), (60, 9, 9, 9), (70, 9, 11, 10), (9, 20, 9, 10), (74, 20, 9, 10),
               (9, 58, 10, 9), (20, 60, 9, 9), (60, 60, 9, 9), (71, 58, 10, 10), (9, 74, 11, 9), (66, 74, 10, 9)]
# per townhouse: (ground, first floor, second floor); a lady's house keeps its canopy beds and vanities above, the working houses keep their trade below
THORN_HOUSES = [
    ('kitchen', 'bedchamber', 'bedchamber'),          # the cook's house
    ('armory', 'guard_room', 'bedchamber'),           # the Court's armoury and watch
    ('library_hall', 'library_hall', 'bedchamber'),   # the scholar's house
    ('apothecary', 'apothecary', 'bedchamber'),       # the thorn apothecary
    ('side_chapel', 'library_hall', 'bedchamber'),    # the private chapel with stained glass
    ('rose_gallery', 'bedchamber', 'bedchamber'),     # the greenhouse of the rose ladies
    ('feast_hall', 'bedchamber', 'bedchamber'),       # a dining house
    ('kitchen', 'bedchamber', 'library_hall'),
    ('armory', 'war_room', 'bedchamber'),             # the marshal's house
    ('ballroom', 'bedchamber', 'bedchamber'),         # the small salon
    ('library_hall', 'apothecary', 'bedchamber'),
    ('feast_hall', 'bedchamber', 'bedchamber'),
]
HOUSE_LABEL = dict(kitchen='Kitchen', armory='Armoury', library_hall='Library', apothecary='Apothecary', side_chapel='Chapel', rose_gallery='Rose gallery',
                   feast_hall='Dining hall', ballroom='Salon', bedchamber="Ladies' chamber", guard_room='Watch room', war_room='Marshal\'s room')
HOUSE_CHEST = dict(armory='room_armoury', library_hall='room_library', apothecary='room_apothecary', kitchen='room_larder', war_room='room_armoury')


def thorn_court(t):
    zs = []
    for i, (px, pz, w, d) in enumerate(THORN_PLOTS):
        for s, recipe in enumerate(THORN_HOUSES[i]):
            y0 = 5 * s
            zs.append(Z((px + 1, pz + 1, px + w - 2, pz + d - 2), y0, recipe, HOUSE_LABEL[recipe], chest=HOUSE_CHEST.get(recipe) if s == 0 else None, clean=True, fit=False))
    # the south hall of the palace: the court's ballroom with chandeliers and a harpsichord
    zs.append(Z((34, 43, 54, 49), 1, 'ballroom', 'Ballroom'))
    return zs



# ------------------------------------------------------------------------------------------------ vharn_citadel
DOOR = 'dark_oak_door|facing=%s,half=%s,hinge=left,open=false'


def _wall(t, x1, z1, x2, z2, y1, y2, mat='polished_blackstone_bricks'):
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            for y in range(y1, y2 + 1):
                t.b[(x, y, z)] = mat


def vharn_citadel(t):
    """The keep hall (x17 to 46, z15 to 46, floor block y2, 19 blocks high) gets two wings of side rooms behind screen walls 4 high (open to the hall volume
    above, so the hall keeps its height): barracks, forge pit, prison and mess on the west, armoury, quarters and vault on the east, the war room and the
    arsenal in the two north alcoves; a ladder in each north alcove climbs to the roof deck through a hatch."""
    for wx, doorside in ((23, 'east'), (40, 'west')):                   # screen wall between the wing and the nave
        _wall(t, wx, 25, wx, 46, 3, 6)
        for zc in (28, 36, 43):
            for y, half in ((3, 'lower'), (4, 'upper')):
                t.b[(wx, y, zc)] = DOOR % (doorside, half)
            t.b[(wx, 5, zc)] = 'polished_blackstone_bricks'
            t.b[(wx, 6, zc)] = 'polished_blackstone_bricks'
    for x1, x2 in ((17, 22), (41, 46)):
        for zp in (32, 40):                                             # partitions between the wing rooms
            _wall(t, x1, zp, x2, zp, 3, 6)
    # a ladder up each north alcove to the roof deck, hatch through the roof
    for lx, face in ((17, 'east'), (46, 'west')):
        for y in range(3, 23):
            t.b[(lx, y, 18)] = 'ladder|facing=%s' % face
        t.b[(lx, 23, 18)] = 'ladder|facing=%s' % face       # through the turret wall: the shaft ends in the turret doorway
        t.b[(lx, 24, 18)] = 'air'
        t.b[(lx, 25, 18)] = 'air'
    HW = [(x, zc) for zc in (28, 36, 43) for x in (22, 21, 20)]
    HE = [(x, zc) for zc in (28, 36, 43) for x in (41, 42, 43)]
    zs = [Z((17, 15, 24, 23), 2, 'war_room', 'War room', clean=True, fit=False, hard=[(17, 18), (18, 18)]),
          Z((40, 15, 46, 23), 2, 'armory', 'Arsenal', chest='room_armoury', spawner='noctis:grave_knight', clean=True, fit=False, hard=[(46, 18), (45, 18)]),
          Z((17, 25, 22, 31), 2, 'barracks', 'Barracks', hard=HW, clean=True, fit=False),
          Z((17, 33, 22, 39), 2, 'foundry_hall', 'Forge pit', hard=HW, clean=True, fit=False),
          Z((17, 41, 22, 46), 2, 'prison_block', 'Prison', hard=HW, clean=True, fit=False),
          Z((41, 25, 46, 31), 2, 'armory', 'Armoury', hard=HE, chest='room_armoury', clean=True, fit=False),
          Z((41, 33, 46, 39), 2, 'kitchen', 'Mess', hard=HE, chest='room_larder', clean=True, fit=False),
          Z((41, 41, 46, 46), 2, 'treasury', 'Vault', hard=HE, chest='room_treasury', clean=True, fit=False)]
    return zs



def _boxes(table, label, chests, floors=3):
    """table: [(rect, (recipe per storey ...), name)] -> zones of every storey (floor block y 0, 5, 10, 15)."""
    zs = []
    for rect, recipes, nm in table:
        for i, rc in enumerate(recipes):
            lb = label.get(rc, rc.replace('_', ' ').capitalize())
            zs.append(Z(rect, 5 * i, rc, '%s (%s)' % (lb, nm) if nm else lb, chest=chests.get(rc) if i == 0 else None, clean=True, fit=False))
    return zs


# ------------------------------------------------------------------------------------------------ fang_hold (the Frostfang wolves)
def fang_hold(t):
    table = [((25, 47, 39, 57), ('pack_hall', 'trophy_hall', 'trophy_hall'), 'pack hall'),
             ((27, 7, 37, 15), ('trophy_hall', 'bedchamber', 'bedchamber'), "alpha's lodge"),
             ((6, 45, 16, 53), ('hide_workshop', 'hide_workshop', 'bedchamber'), 'tannery'),
             ((6, 8, 14, 16), ('beast_pen', 'barracks', 'bedchamber'), 'den'),
             ((49, 45, 57, 53), ('armory', 'barracks', 'bedchamber'), 'war den'),
             ((50, 8, 58, 16), ('feast_hall', 'barracks', 'bedchamber'), 'moot den'),
             ((55, 27, 63, 35), ('guard_room', 'armory', 'guard_room'), 'east tower'),
             ((1, 27, 9, 35), ('guard_room', 'armory', 'guard_room'), 'west tower')]
    label = dict(pack_hall='Pack hall', trophy_hall='Trophy hall', hide_workshop='Hide workshop', beast_pen='Beast pen', bedchamber='Bedchamber', barracks='Sleeping den',
                 armory='Armoury', feast_hall='Feast hall', guard_room='Lookout')
    zs = _boxes(table, label, dict(armory='room_armoury', feast_hall='room_larder'))
    for z in zs:
        if z['label'].startswith('Bedchamber') and "alpha" in z['label']:
            z['label'] = "Alpha's chamber"
    return zs


# ------------------------------------------------------------------------------------------------ hunter_village (the Dawn hunters)
def hunter_village(t):
    table = [((19, 48, 27, 56), ('barracks', 'barracks', 'bedchamber'), 'barracks'),
             ((5, 29, 13, 37), ('armory', 'war_room', 'war_room'), 'armoury'),
             ((17, 5, 27, 13), ('side_chapel', 'library_hall', 'bedchamber'), 'chapel'),
             ((46, 49, 54, 55), ('forge_hall', 'armory', 'armory'), 'silver forge'),
             ((5, 9, 11, 15), ('apothecary', 'apothecary', 'bedchamber'), 'alchemy lab'),
             ((50, 10, 56, 16), ('stable', 'bedchamber', 'bedchamber'), 'stable'),
             ((52, 32, 56, 36), ('hide_workshop', 'bedchamber'), 'workshop')]
    label = dict(barracks='Barracks', armory='Armoury', war_room='Command post', side_chapel='Chapel', library_hall='Archive', forge_hall='Silver forge',
                 apothecary='Alchemy lab', stable='Stable', bedchamber='Quarters', hide_workshop='Workshop')
    return _boxes(table, label, dict(armory='room_armoury', apothecary='room_apothecary', library_hall='room_library', war_room='room_armoury', forge_hall='room_armoury', stable='room_larder'))


# ------------------------------------------------------------------------------------------------ vesper_city (noble mansions)
def vesper_city(t):
    table = [((5, 25, 13, 35), ('feast_hall', 'library_hall', 'bedchamber'), 'Mansion of the Veils'),
             ((47, 49, 57, 57), ('ballroom', 'bedchamber', 'library_hall'), 'Mansion of Glass'),
             ((49, 28, 59, 36), ('apothecary', 'apothecary', 'bedchamber'), 'Apothecary'),
             ((38, 6, 48, 14), ('gallery', 'library_hall', 'bedchamber'), 'Gallery house'),
             ((5, 49, 15, 57), ('blood_cellar', 'feast_hall', 'bedchamber'), 'Blood house'),
             ((22, 49, 30, 57), ('kitchen', 'bedchamber', 'bedchamber'), 'Kitchen house'),
             ((5, 6, 13, 14), ('library_hall', 'library_hall', 'bedchamber'), 'Library house'),
             ((20, 6, 28, 12), ('ballroom', 'bedchamber', 'bedchamber'), 'Salon house'),
             ((37, 48, 43, 54), ('ballroom',), 'Grand hall'),
             ((54, 7, 58, 15), ('bedchamber', 'bedchamber', 'bedchamber'), 'Tower house')]
    label = dict(feast_hall='Dining room', library_hall='Library', bedchamber='Bedchamber', ballroom='Ballroom', apothecary='Apothecary', gallery='Gallery',
                 blood_cellar='Blood cellar', kitchen='Kitchen')
    return _boxes(table, label, dict(apothecary='room_apothecary', library_hall='room_library', kitchen='room_larder', blood_cellar='room_larder'))



# ------------------------------------------------------------------------------------------------ nyx_sanctum (the End nave)
def nyx_sanctum(t):
    """The nave (x18 to 38, z25 to 53, floor block y14) keeps its pews and carpet; added: crystal pillars (obsidian foot, amethyst shaft, end rod crown) down both
    side aisles, void braziers (soul fire on obsidian) between them, a stepped boss platform at the altar end and a reliquary alcove round the west chest."""
    import rooms as R
    for x in (19, 37):
        for z in (31, 35, 39, 43, 47):
            t.b[(x, 15, z)] = 'obsidian'
            for y in (16, 17, 18):
                t.b[(x, y, z)] = 'amethyst_block'
            t.b[(x, 19, z)] = 'crying_obsidian'
            t.b[(x, 20, z)] = 'end_rod|facing=up'
    for x in (20, 36):
        for z in (33, 37, 41, 45, 49):
            t.b[(x, 15, z)] = 'obsidian'
            t.b[(x, 16, z)] = 'soul_campfire|lit=true,facing=north'
    # boss platform: 11 x 4, two steps, the carpet runs over it; a rim of crying obsidian
    for x in range(23, 34):
        for z in range(25, 29):
            t.b[(x, 15, z)] = 'obsidian' if (x + z) % 3 else 'crying_obsidian'
    for x in range(22, 35):
        t.b[(x, 15, 29)] = 'purpur_stairs|facing=north,half=bottom,shape=straight'
    for z in range(25, 29):
        t.b[(22, 15, z)] = 'purpur_stairs|facing=east,half=bottom,shape=straight'
        t.b[(34, 15, z)] = 'purpur_stairs|facing=west,half=bottom,shape=straight'
    for x in range(27, 30):
        for z in range(25, 29):
            t.b[(x, 16, z)] = 'air'
    for x in (23, 33):
        t.b[(x, 16, 25)] = 'end_rod|facing=up'
    # soul lanterns on low obsidian posts down both sides of the aisle, and end rods on the pew ends: the nave reads as a lit procession
    for z in range(31, 52, 4):
        for x in (27, 29):
            t.b[(x, 15, z)] = 'obsidian'
            t.b[(x, 16, z)] = 'soul_lantern|hanging=false'
    for z in range(32, 52, 2):
        for x in (21, 36):
            if t.b.get((x, 16, z)) in (None, 'air'):
                t.b[(x, 16, z)] = 'end_rod|facing=up'
    # reliquary alcove round the chest at (18, 15, 28)
    for dz in (-1, 1):
        t.b[(18, 15, 28 + dz)] = R.B('pale_reliquary_niche', 'east')
        t.b[(19, 15, 28 + dz)] = 'obsidian'
        t.b[(19, 16, 28 + dz)] = 'end_rod|facing=up'
    t.b[(19, 15, 28)] = R.B('penitent_candle_rack', 'west') if R.have('penitent_candle_rack') else 'air'
    return []


PLANS = dict(thorn_court=thorn_court, nyx_sanctum=nyx_sanctum, vharn_citadel=vharn_citadel, fang_hold=fang_hold, hunter_village=hunter_village, vesper_city=vesper_city)


def zones(name, t):
    f = PLANS.get(name)
    return f(t) if f else []
