"""Coherence lint: do the furniture and props of a structure make sense as rooms, or are they a pile of random props?

Ported from the owner's coherence audit (2026-12-20). Read only: it stitches a structure with audit_structures.Scene and reports, per structure:

  bed_open     a bed (head cell, both cells for a bed with no `part`) with no wall, block or furniture beside it: a bed floating in the middle of a room
  mount_air    a wall sign or banner whose backing cell is not a solid wall cube (a chain column, a campfire, air)
  faces_wall   a seat or a lectern whose front cell is a full wall cube
  rack_open    a wall furniture piece (weapon rack, wardrobe, shelf ...) with air behind it
  chair_orphan a chair that faces open air with no table, desk, lectern or slab within three cells
  loose_box    a chest or barrel touching no block on any side
  scattered    a floor piece with no wall beside it and no other piece within two cells (not an altar, throne, coffin, torture piece or litter)
  single_piece a room recorded in tools/rooms_log of 30 cells or more that holds one functional piece or none
  kind_mismatch a recorded room whose declared kind has no anchor piece while another function does (the label does not match what stands in it)
  signs / lecterns   count of signs against count of lecterns that hold a written book

    python tools/coherence_lint.py                  table of all structures outside the towns
    python tools/coherence_lint.py plague_asylum    one structure with coordinates (template space, same as tools/rooms_log)
    python tools/coherence_lint.py --check          exit 1 when a hard defect count rises above tools/coherence_baseline.json
    python tools/coherence_lint.py --write-baseline writes the baseline of the hard counts from the current templates
    python tools/coherence_lint.py --json out.json

The hard defects are bed_open, mount_air, faces_wall and rack_open (clear mistakes). Everything else is reported only.
"""
from pathlib import Path
import json, re, sys
from collections import Counter, defaultdict
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_structures as AS  # noqa: E402
import audit_interiors as AI  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
import os  # noqa: E402
ROOT_ASSETS = ROOT / 'src/main/resources/assets/noctis/blockstates'
LOGD = Path(os.environ.get('NOCTIS_ROOMS_LOG') or (ROOT / 'tools/rooms_log'))
BASELINE = ROOT / 'tools/coherence_baseline.json'
H4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
FACE = {'east': (1, 0), 'west': (-1, 0), 'south': (0, 1), 'north': (0, -1)}
OPP = {'east': 'west', 'west': 'east', 'south': 'north', 'north': 'south'}
FLUIDS = {'water', 'lava', 'blood', 'bubble_column', 'kelp', 'kelp_plant', 'seagrass', 'tall_seagrass'}      # no wall, no support: a flooded hall has no walls of water
HARD = ('bed_open', 'mount_air', 'faces_wall', 'rack_open')

# ordered, first match wins; names are block names without the namespace
CATS = [(c, re.compile(r)) for c, r in [
    ('sign', r'(_sign$|wall_sign|hanging_sign)'),
    ('lectern', r'lectern'),
    ('altar', r'(altar|crucifix|holy_water_font|(^|_)font$|blood_basin|censer|candle_rack|reliquary|shrine)'),
    ('statue', r'(statue|monolith)'),
    ('fire', r'campfire'),
    ('gore', r'(head_pike|skull_pike|trophy|trophy_wall|bone_totem)'),
    ('cauldron', r'(cauldron)'),
    ('shelf_ossuary', r'ossuary_shelf'),
    ('alchemy', r'(brewing_stand|alchemist|hemomancy|enchanting_table|library_alchemist_shelf|blood_cauldron|druids_cauldron|lava_cauldron)'),
    ('books', r'(bookcase|bookshelf|scroll_rack|globe|orrery|map_table|cartography_table|chiseled_bookshelf|scriptorium_desk)'),
    ('bed', r'((^|_)bed$|bunk_bed|canopy_bed|(^|_)cot$|monk_cot|pallet|bedroll|hammock)'),
    ('coffin', r'(coffin|sarcophag)'),
    ('litter', r'(skull_pile|ribcage|skull_candles|skeleton_remains|bone_pile|scattered_bones|rib_bones|spilled_blood|blood_pool|blood_splatter|cobweb)'),
    ('grave', r'(gravestone|crypt_urn|(^|_)urn$)'),
    ('torture', r'(torture_rack|iron_maiden|gibbet|prisoner_cage|(^|_)cage$)'),
    ('pew', r'(^|_)pew'),
    ('throne', r'throne'),
    ('seat', r'(chair|armchair|stool|(^|_)bench$|settle|sofa|couch)'),
    ('workbench', r'(alchemists_bench|gunsmith_bench|smithing_table|fletching_table|crafting_table|^loom$)'),
    ('table', r'(table|desk)'),
    ('forge', r'(anvil|forge|furnace|grindstone|bellows|ingot_rack|runeforge|_hearth$)'),
    ('kitchen', r'(smoker|drying_rack|smoke_rack|wine_rack|stew)'),
    ('war', r'(weapon_rack|armour_stand|armor_stand|rifle_rack|(^|_)target$|training_dummy|ammunition|pelt_rack|tool_wall)'),
    ('storage', r'((^|_)chest$|^barrel$|trunk|hutch|crate|sack|wardrobe|strongbox|shulker_box)'),
    ('light', r'(candle|brazier|lantern|torch|candelabr|chandelier|sconce|candlestick|lamp)'),
    ('banner', r'banner'),
    ('decor', r'(standing_mirror|wall_mirror|vanity_mirror|mirror_glass|clock|piano|harpsichord|fireplace|painting|flower_pot|potted|decorated_pot|(^|_)bell$|vanity|tapestry|drapery|curtain)'),
]]
FUNCTIONAL = {'cauldron', 'lectern', 'altar', 'shelf_ossuary', 'alchemy', 'books', 'bed', 'coffin', 'grave', 'torture', 'pew', 'throne', 'seat', 'workbench', 'table',
              'forge', 'kitchen', 'war', 'storage'}
HANGING = re.compile(r'(wall_|hanging|chandelier|sconce|eave|bracket|wall_skull|wall_mirror|wall_crucifix|_wall_sign)')
# racks whose model hangs on the wall (the back strip is at the rear of the cell). The frost drying and pelt racks are free-standing frames (their posts stand in the
# middle of the cell) and the wine rack is a full cube, so neither is listed.
BACK = re.compile(r'(weapon_rack|torture_rack|iron_maiden|cobwebbed_shelf|wardrobe|bookcase|library_alchemist_shelf|library_scroll_rack|ossuary_shelf|reliquary|'
                  r'fireplace|_hearth|ingot_rack|rifle_rack|armour_stand|penitent_candle_rack)')
SOFT = re.compile(r'(slab|stairs|fence|_wall$|pane|bars|trapdoor|chain|carpet|rug|ladder|vine)')
# function profiles of the rooms: anchor = what makes the room what it is
FUNCS = {
    'sleeping': {'bed'}, 'barracks': {'bed', 'war'}, 'dining': {'table', 'seat'}, 'kitchen': {'kitchen', 'cauldron'}, 'library': {'books', 'lectern'},
    'chapel': {'pew', 'altar'}, 'crypt': {'coffin', 'grave', 'shelf_ossuary'}, 'armory': {'war'}, 'forge': {'forge'}, 'lab': {'alchemy', 'workbench', 'cauldron'},
    'prison': {'torture', 'bed'}, 'infirmary': {'bed', 'alchemy'}, 'throne': {'throne'}, 'treasury': {'storage'},
}
KIND2F = {
    'barracks': 'barracks', 'bedchamber': 'sleeping', 'sleeping': 'sleeping', 'ward': 'infirmary', 'feast_hall': 'dining', 'dining': 'dining', 'kitchen': 'kitchen',
    'larder': 'kitchen', 'library': 'library', 'scriptorium': 'library', 'chapel': 'chapel', 'side_chapel': 'chapel', 'nave': 'chapel', 'crypt_hall': 'crypt',
    'ossuary_hall': 'crypt', 'crypt': 'crypt', 'armory': 'armory', 'forge_hall': 'forge', 'forge': 'forge', 'laboratory': 'lab', 'lab': 'lab', 'surgery': 'infirmary',
    'prison_block': 'prison', 'prison': 'prison', 'torture_chamber': 'prison', 'throne_hall': 'throne', 'treasury': 'treasury', 'hoard_vault': 'treasury',
    'refectory': 'dining', 'dayroom': 'dining', 'records': 'library', 'pharmacy': 'lab', 'bathhouse': 'lab', 'treatment_room': 'prison', 'restraint_room': 'prison',
    'morgue': 'crypt', 'strongroom': 'treasury', 'cell_hall': 'prison', 'ward_room': 'infirmary',
}


def category(name):
    for c, rx in CATS:
        if rx.search(name):
            return c
    return None


FAMILY = re.compile(r'^(vesper|frost|dawn|velvet|thorn|pale|penitent|ashen|cinder|bjorn)_')
_FAM = {'velvet': 'vesper'}


def family_of(name):
    m = FAMILY.match(name)
    f = m.group(1) if m else 'vesper'
    return _FAM.get(f, f)


def have_prop(name):
    return (ROOT_ASSETS / f'{name}.json').is_file()



def lint(sid):
    sc = AS.Scene(sid)
    sx, sy, sz = sc.size
    ox, oy, oz = sc.origin
    names = sc.names + ['air']
    n = len(names)
    catof = [category(nm) if nm not in AI.AIR else None for nm in names]
    props = sc.props + [{}]
    airish = np.array([nm in AI.AIR for nm in names])
    thin = np.array([bool(AI.THIN.search(nm)) or nm in FLUIDS for nm in names])
    hanging = np.array([bool(HANGING.search(nm)) for nm in names])
    isprop = np.array([catof[i] is not None and catof[i] not in ('light', 'banner', 'sign', 'decor', 'litter') for i in range(n)])
    g = sc.g
    A, T, FP = airish[g], thin[g], (isprop & ~hanging)[g]
    solidbase = ~(A | T) & ~FP
    soft = np.array([bool(SOFT.search(nm)) for nm in names])
    wallcube = solidbase & ~soft[g]
    solid_any = ~(A | T)

    def inb(x, y, z):
        return 0 <= x < sx and 0 <= y < sy and 0 <= z < sz

    def iswall(x, y, z):
        return True if not inb(x, y, z) else bool(wallcube[x, y, z])

    def anyblock(x, y, z):
        return True if not inb(x, y, z) else bool(solid_any[x, y, z])

    plist = []
    for idx in range(n):
        c = catof[idx]
        if c is None:
            continue
        for x, y, z in np.argwhere(g == idx):
            pr = props[idx]
            if pr.get('part') == 'foot' and c == 'bed':
                continue
            plist.append(dict(cat=c, name=names[idx], x=int(x), y=int(y), z=int(z), f=pr.get('facing'), pr=pr, hang=bool(HANGING.search(names[idx]))))
    fp = {(p['x'], p['y'], p['z']): p for p in plist if p['cat'] in FUNCTIONAL and not p['hang']}

    def near(p, r=2):
        x, y, z = p['x'], p['y'], p['z']
        return any((x + a, y + d, z + b) in fp and (a or b or d) for a in range(-r, r + 1) for b in range(-r, r + 1) for d in (0, 1, -1))

    issues = defaultdict(list)
    fixes = []

    def walk(x, y, z):
        """A standing cell: floor under it, two cells of air."""
        return inb(x, y, z) and inb(x, y - 1, z) and not anyblock(x, y, z) and not anyblock(x, y + 1, z) and bool(solidbase[x, y - 1, z])

    RING = [(-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)]

    def safe(cx, cz, y, extra=()):
        """Blocking the cell (cx, cz) leaves the walkable cells of its ring in one arc: it cannot cut a walkway (the simple-point rule of a grid)."""
        w = [walk(cx + a, y, cz + b) or (cx + a, cz + b) in extra for a, b in RING]
        if all(w):
            return True
        return sum(1 for i in range(8) if w[i] and not w[i - 1]) <= 1

    books_at = [pos for pos, nbt_ in sc.tiles.items() if sc.name_at(*pos) == 'lectern' and 'Book' in nbt_]


    def cat_at(x, y, z):
        return catof[g[x, y, z]] if inb(x, y, z) else None

    def find_wall_cell(x, y, z, rmax, avoid=None):
        """The nearest free floor cell of the same storey that has a full wall behind it and a free front with head room: (x, z, facing) or None."""
        for r in range(1, rmax + 1):
            for cx in range(x - r, x + r + 1):
                for cz in range(z - r, z + r + 1):
                    if max(abs(cx - x), abs(cz - z)) != r or not inb(cx, y, cz) or not inb(cx, y - 1, cz):
                        continue
                    if anyblock(cx, y, cz) or anyblock(cx, y + 1, cz) or not solidbase[cx, y - 1, cz]:
                        continue
                    for d, (dx, dz) in FACE.items():
                        fx2, fz2, bx2, bz2 = cx + dx, cz + dz, cx - dx, cz - dz
                        if inb(fx2, y, fz2) and not anyblock(fx2, y, fz2) and not anyblock(fx2, y + 1, fz2) and iswall(bx2, y, bz2) and iswall(bx2, y + 1, bz2) \
                                and not any(cat_at(cx + a, y, cz + b) in ('storage', avoid) and cat_at(cx + a, y, cz + b) for a, b in H4):
                            return (cx, cz, d)
        return None

    def decide(kind, p):
        """The repair of a hard defect, for tools/coherence_fix.py: turn the piece to a side where it works, or take it away when it has none."""
        x, y, z, nm = p['x'], p['y'], p['z'], p['name']
        best = None
        if kind == 'rack_open' and p['f'] in FACE:
            # a rack that stands a cell or two off its wall (the wall moved in a repair) slides back to it, keeping its facing
            bdx, bdz = FACE[OPP[p['f']]]
            two = inb(x, y + 1, z) and names[g[x, y + 1, z]] == nm
            for k in range(1, 4):
                cx, cz = x + bdx * k, z + bdz * k
                if not inb(cx, y, cz):
                    break
                if anyblock(cx, y, cz):
                    dx_, dz_ = x + bdx * (k - 1), z + bdz * (k - 1)
                    if k > 1 and not anyblock(dx_, y, dz_) and (not two or not anyblock(dx_, y + 1, dz_)):
                        fixes.append(dict(kind=kind, name=nm, pos=(x + ox, y + oy, z + oz), op='move', facing=p['f'], to=(dx_ + ox, y + oy, dz_ + oz), two=two))
                        return
                    break
        for d, (dx, dz) in FACE.items():
            fx, fz, bx, bz = x + dx, z + dz, x - dx, z - dz
            front_air = inb(fx, y, fz) and not anyblock(fx, y, fz)
            if kind == 'faces_wall':
                if iswall(fx, y, fz):
                    continue
                sc_ = .1 + 2 * front_air + iswall(bx, y, bz) + (1 if front_air and inb(fx + dx, y, fz + dz) and not anyblock(fx + dx, y, fz + dz) else 0)
            elif kind == 'rack_open':
                if not (front_air and (anyblock(bx, y, bz) or (bx, y, bz) in fp)):
                    continue
                sc_ = 1 + iswall(bx, y, bz)
            else:
                backok = iswall(bx, y, bz) or (inb(bx, y, bz) and solidbase[bx, y, bz]) if p['cat'] == 'sign' else anyblock(bx, y, bz)
                if not (front_air and backok):
                    continue
                sc_ = 1 + iswall(bx, y, bz)
            if sc_ > 0 and (best is None or sc_ > best[0]):
                best = (sc_, d)
        if not best and 'lectern' in nm:
            # a lectern holds a book of the lore: never taken away. One buried in rock or walled in on every side moves to the nearest wall cell of the same floor
            # that has a free front, head room and a floor, keeping its block entity (the book)
            cand = find_wall_cell(x, y, z, 14, avoid='lectern')
            if cand:
                fixes.append(dict(kind=kind, name=nm, pos=(x + ox, y + oy, z + oz), op='move', facing=cand[2], to=(cand[0] + ox, y + oy, cand[1] + oz), two=False))
            return
        fixes.append(dict(kind=kind, name=nm, pos=(x + ox, y + oy, z + oz), op='face' if best else 'remove', facing=best[1] if best else None))

    def flag(kind, p):
        issues[kind].append((p['name'], p['x'] + ox, p['y'] + oy, p['z'] + oz))
        if kind in ('faces_wall', 'rack_open', 'mount_air'):
            decide(kind, p)
        elif kind == 'loose_box':
            # a chest or barrel in the middle of a floor goes to the nearest wall of the same storey (the loot and its block entity travel with it)
            c = find_wall_cell(p['x'], p['y'], p['z'], 10)
            if c:
                above = inb(p['x'], p['y'] + 1, p['z']) and names[g[p['x'], p['y'] + 1, p['z']]] not in AI.AIR and props[g[p['x'], p['y'] + 1, p['z']]].get('hanging') != 'true'      # a lantern or candle stood on it: it goes along (one hung from above stays)
                fixes.append(dict(kind=kind, name=p['name'], pos=(p['x'] + ox, p['y'] + oy, p['z'] + oz), op='move', facing=c[2] if 'chest' in p['name'] else None,
                                  to=(c[0] + ox, p['y'] + oy, c[1] + oz), two=bool(above)))
        elif kind == 'bed_open':
            # a bed that touches nothing gets a bedside piece beside the head (the family's hutch, or its tea table); a bunk bed is read at the floor it stands on
            fdx, fdz = FACE.get(p['f'], FACE['north'])          # a bedroll has no facing: any side will do
            y = p['y'] - (1 if p['pr'].get('half') == 'upper' else 0)
            hx, hz = p['x'], p['z']
            fam = family_of(p['name'])
            cands = [(hx - fdz, hz + fdx), (hx + fdz, hz - fdx), (hx - fdx - fdz, hz - fdz + fdx), (hx - fdx + fdz, hz - fdz - fdx), (hx - 2 * fdx, hz - 2 * fdz), (hx + fdx, hz + fdz),
                     (hx - 2 * fdz, hz + 2 * fdx), (hx + 2 * fdz, hz - 2 * fdx)]
            # the ring rule first; in a cave, whose floor is ragged, any standing cell (the reach check of tools/coherence_fix.py still guards the structure)
            for rule in (True, False):
                if any(walk(cx, y, cz) and (not rule or safe(cx, cz, y, {(hx, hz)})) for cx, cz in cands):
                    break
            for cx, cz in cands:
                if walk(cx, y, cz) and (not rule or safe(cx, cz, y, {(hx, hz)})):
                    nm = next((h for h in (f'{fam}_hutch', 'frost_hutch' if fam == 'ashen' else None) if h and have_prop(h)), 'vesper_tea_table')
                    fixes.append(dict(kind=kind, name=p['name'], pos=(cx + ox, y + oy, cz + oz), op='put', block=nm, props={'facing': p['f'] if p['f'] in FACE else 'north'}, two=False))
                    break
        elif kind == 'chair_orphan' and p['f'] in FACE:
            # a seat that looks at an empty floor is paired with what a seat is for, by what fits: a reading lectern with a copy of a real volume, a small table in front of it
            # (a reading nook, a chair at a side table), or a bookcase against the wall beside it. Every candidate is tested with `safe`: it may not cut a walkway.
            dx, dz = FACE[p['f']]
            fx, fz, y = p['x'] + dx, p['z'] + dz, p['y']
            fam = family_of(p['name'])
            me = {(p['x'], p['z'])}
            table = f'{fam}_desk' if fam in ('frost', 'dawn', 'bjorn') and have_prop(f'{fam}_desk') else ('ashen_bone_table' if fam == 'ashen' else 'vesper_tea_table')
            front = walk(fx, y, fz) and safe(fx, fz, y, me)
            src = None
            if front and (p['x'] + p['z'] + y) % 2:
                best = None
                for q in books_at:
                    d = abs(q[0] - p['x']) + abs(q[2] - p['z']) + 4 * abs(q[1] - y)
                    if d >= 6 and (best is None or d < best[0]):
                        best = (d, q)
                src = best[1] if best else None
            if front and src:
                fixes.append(dict(kind=kind, name=p['name'], pos=(fx + ox, y + oy, fz + oz), op='put', block='minecraft:lectern', props={'facing': OPP[p['f']], 'has_book': 'true', 'powered': 'false'},
                                  two=False, book=(src[0] + ox, src[1] + oy, src[2] + oz)))
                return
            if front:
                fixes.append(dict(kind=kind, name=p['name'], pos=(fx + ox, y + oy, fz + oz), op='put', block=table, props={'facing': OPP[p['f']]}, two=False))
                return
            case = f'{fam}_bookcase' if have_prop(f'{fam}_bookcase') else 'vesper_bookcase'
            for sx, sz in ((p['x'] - dz, p['z'] + dx), (p['x'] + dz, p['z'] - dx)):
                # the bookcase stands against a wall, its front to the chair's side
                if not (walk(sx, y, sz) and safe(sx, sz, y, me)):
                    continue
                for d, (ax, az) in FACE.items():
                    if iswall(sx - ax, y, sz - az) and iswall(sx - ax, y + 1, sz - az) and not anyblock(sx + ax, y, sz + az):
                        fixes.append(dict(kind=kind, name=p['name'], pos=(sx + ox, y + oy, sz + oz), op='put', block=case, props={'facing': d, 'half': 'lower'}, two=True))
                        return
            if anyblock(p['x'], y + 1, p['z']):
                # a seat in a one-block slit under solid stone (a cavity the settlement fill left): nobody can sit there and no piece fits beside it
                fixes.append(dict(kind=kind, name=p['name'], pos=(p['x'] + ox, y + oy, p['z'] + oz), op='remove', facing=None))

    for p in plist:
        x, y, z, c, f = p['x'], p['y'], p['z'], p['cat'], p['f']
        if c in FUNCTIONAL and not p['hang'] and c not in ('altar', 'throne', 'coffin', 'torture', 'litter'):
            wall_touch = any((not inb(x + dx, y, z + dz)) or solidbase[x + dx, y, z + dz] or (inb(x + dx, y + 1, z + dz) and solidbase[x + dx, y + 1, z + dz])
                             for dx, dz in H4)
            if not wall_touch and not near(p):
                flag('scattered', p)
        if c == 'lectern' and f in FACE:
            dx, dz = FACE[f]
            if iswall(x + dx, y, z + dz):
                flag('faces_wall', p)
        if c == 'seat' and f in FACE and ('chair' in p['name'] or 'stool' in p['name']):
            dx, dz = FACE[f]
            fx, fz = x + dx, z + dz
            if inb(fx, y, fz):
                fc = catof[g[fx, y, fz]]
                if fc == 'table':
                    pass
                elif wallcube[fx, y, fz]:
                    flag('faces_wall', p)
                elif solidbase[fx, y, fz]:
                    pass
                elif fc is None:
                    ok = False
                    for a in range(-3, 4):
                        for b in range(-3, 4):
                            if inb(x + a, y, z + b):
                                nm = names[g[x + a, y, z + b]]
                                cc = catof[g[x + a, y, z + b]]
                                if cc in ('table', 'books', 'lectern', 'workbench') or re.search(r'(fireplace|piano|harpsichord|slab|trapdoor|barrel)', nm):
                                    ok = True
                    if not ok:
                        flag('chair_orphan', p)
        if c == 'bed':
            if p['pr'].get('part') == 'head' and f in FACE:
                fdx, fdz = FACE[f]
                cells = [(x, z), (x - fdx, z - fdz)]
                touch = any(anyblock(cx + dx, y, cz + dz) or anyblock(cx + dx, y + 1, cz + dz) or (cx + dx, y, cz + dz) in fp
                            for cx, cz in cells for dx, dz in H4 if (cx + dx, cz + dz) not in cells)
                if not touch:
                    flag('bed_open', p)
            elif 'part' not in p['pr']:
                ys = (y, y - 1) if p['pr'].get('half') == 'upper' else (y,)       # a bunk bed's two storeys: a piece beside the lower bunk counts
                if not any(anyblock(x + dx, yy, z + dz) or (x + dx, yy, z + dz) in fp for dx, dz in H4 for yy in ys):
                    flag('bed_open', p)
        if c in ('books', 'war', 'storage', 'kitchen') and f in FACE and 'half' not in p['pr'] and BACK.search(p['name']):
            dx, dz = FACE[OPP[f]]
            bx, bz = x + dx, z + dz
            if not (anyblock(bx, y, bz) or (bx, y, bz) in fp):
                flag('rack_open', p)
        if c == 'storage' and p['name'] in ('chest', 'barrel', 'trapped_chest'):
            if not any(anyblock(x + dx, y, z + dz) for dx, dz in H4):
                flag('loose_box', p)
        if c in ('sign', 'banner') and f in FACE and ('wall' in p['name'] or c == 'banner'):
            dx, dz = FACE[OPP[f]]
            bx, bz = x + dx, z + dz
            if c == 'sign' and not iswall(bx, y, bz) and not (inb(bx, y, bz) and solidbase[bx, y, bz]):
                flag('mount_air', p)
            elif c == 'banner' and not anyblock(bx, y, bz):
                flag('mount_air', p)

    # signs and lecterns that hold a written book
    signs = sum(1 for p in plist if p['cat'] == 'sign')
    books = 0
    for pos, nb in sc.tiles.items():
        if sc.name_at(*pos) == 'lectern':
            try:
                nb['Book']['components']['minecraft:written_book_content']
                books += 1
            except Exception:
                pass

    # recorded rooms: a big room with one piece, a declared kind that does not match what stands in it
    rooms = []
    seen = set()
    lp = LOGD / (sid.replace('/', '__') + '.json')
    if lp.is_file():
        dl = json.loads(lp.read_text())
        for r in (dl.get('rooms', []) if isinstance(dl, dict) else []):
            key = (r['kind'], r['x1'], r['z1'], r['x2'], r['z2'], r.get('y1'))
            if key in seen:
                continue
            seen.add(key)
            rooms.append(r)
    single, mismatch = [], []
    for r in rooms:
        x1, x2 = r['x1'] - ox, r['x2'] - ox
        z1, z2 = r['z1'] - oz, r['z2'] - oz
        y1, y2 = r['y1'] - oy, r['y2'] - oy
        area = (r['x2'] - r['x1'] + 1) * (r['z2'] - r['z1'] + 1)
        inside = [p for p in plist if x1 <= p['x'] <= x2 and z1 <= p['z'] <= z2 and y1 <= p['y'] <= y2 + 1 and p['cat'] in FUNCTIONAL and not p['hang']]
        cnt = Counter(p['cat'] for p in inside)
        if area >= 30 and len(inside) <= 1 and r['kind'] not in ('antechamber', 'crossing', 'aisle', 'corridor', 'hall', 'none'):
            single.append((r['kind'], r['x1'], r['y1'], r['z1'], area, len(inside)))
        fn = KIND2F.get(r['kind'])
        if fn and len(inside) >= 4 and not any(cnt[a] for a in FUNCS[fn]):
            best = max(FUNCS, key=lambda k: sum(cnt[a] for a in FUNCS[k]))
            if sum(cnt[a] for a in FUNCS[best]) >= 3:
                mismatch.append((r['kind'], r['x1'], r['y1'], r['z1'], 'reads ' + best))

    out = {k: len(v) for k, v in issues.items()}
    out.update(single_piece=len(single), kind_mismatch=len(mismatch), signs=signs, lecterns=books, rooms=len(rooms))
    detail = {k: v[:80] for k, v in issues.items()}
    detail['single_piece'] = single
    detail['kind_mismatch'] = mismatch
    return dict(sid=sid, counts=out, detail=detail, fixes=fixes, pieces=[(o, str(f), sz) for o, f, sz in sc.pieces])


COLS = ('bed_open', 'mount_air', 'faces_wall', 'rack_open', 'chair_orphan', 'loose_box', 'scattered', 'single_piece', 'kind_mismatch')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    jsonout = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
    if jsonout:
        args = [a for a in args if a != jsonout]
    singles, dun = AS.structure_ids()
    ids = args or singles + dun
    from multiprocessing import Pool
    with Pool(min(6, len(ids))) as pool:
        res = pool.map(lint, ids, chunksize=1)
    print(f"{'structure':26}" + ''.join(f'{c[:9]:>10}' for c in COLS) + f"{'signs':>7}{'lect':>6}")
    tot = Counter()
    for r in sorted(res, key=lambda r: -sum(r['counts'].get(k, 0) for k in HARD)):
        c = r['counts']
        tot.update({k: c.get(k, 0) for k in COLS + ('signs', 'lecterns')})
        print(f"{r['sid']:26}" + ''.join(f'{c.get(k, 0):>10}' for k in COLS) + f"{c['signs']:>7}{c['lecterns']:>6}")
    print(f"{'TOTAL':26}" + ''.join(f'{tot[k]:>10}' for k in COLS) + f"{tot['signs']:>7}{tot['lecterns']:>6}")
    if len(ids) == 1:
        for k, v in res[0]['detail'].items():
            for t in v[:60]:
                print('  ', k, t)
    if jsonout:
        Path(jsonout).write_text(json.dumps({r['sid']: r for r in res}))
    hard = {r['sid']: {k: r['counts'].get(k, 0) for k in HARD} for r in res}
    if '--write-baseline' in sys.argv:
        old = json.loads(BASELINE.read_text()) if BASELINE.is_file() else {}
        old.update(hard)
        BASELINE.write_text(json.dumps(dict(sorted(old.items())), indent=1))
        print('baseline written for', len(hard), 'structures')
    if '--check' in sys.argv:
        base = json.loads(BASELINE.read_text()) if BASELINE.is_file() else {}
        bad = [(sid, k, v, base.get(sid, {}).get(k, 0)) for sid, d in hard.items() for k, v in d.items() if v > base.get(sid, {}).get(k, 0)]
        for sid, k, v, b in bad:
            print(f'COHERENCE REGRESSION {sid}: {k} {v} > baseline {b}')
        if bad:
            sys.exit(1)
        print('coherence: hard defects at or under the baseline')


if __name__ == '__main__':
    main()
