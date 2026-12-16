"""Round 11: themed spawner rooms for the hostile castles, keeps and cathedrals that had none (or one).

A spawner is not scattered: each one stands on a 3 x 3 plinth in the middle of a clear 5 x 5 floor patch of a room that can be walked to from the
entrance (same flood fill as audit_structures), with four lantern posts on the plinth corners, its own loot chest against the nearest wall of the room
(loot tables of `tools/room_loot.py` and the structure's own), and a small kit of props that tells why the mobs are there (a prison watch with
bars and chains, a barracks with bunks and a footlocker, an arsenal with an anvil and a grindstone, a crypt with candles and bones, a chapel
with a kneeler, a forge with a furnace). The mobs are Noctis fiends or vanilla undead of the structure's faction and level (the overworld
castles stay on ghouls, crypt archers, grave knights, feral vampires and vanilla skeletons and zombies; Gehena structures use their own fiends).
No spawner goes into a town, a street or a safe interior; no two spawners are closer than 14 blocks; a room never holds a bed for sleeping NPCs.

    python tools/spawn_rooms.py                   every structure in PLAN
    python tools/spawn_rooms.py vharn_citadel     only these
    python tools/spawn_rooms.py --list            report the patches that would be used, change nothing

Idempotent: a structure that already holds the planned number of spawners of this pass (marked by the plinth block under them) is left alone.
Order: castle_dress.py (or the generators), town_access.py --singles, spawn_rooms.py.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_structures as AS  # noqa: E402
import gore_dressing as GD  # noqa: E402
import lighting as LG  # noqa: E402
import town_access as TA  # noqa: E402
from nbtlib import Byte, Compound, Int, List, Short, String  # noqa: E402

HORIZ = AS.HORIZ
PLINTH = 'chiseled_polished_blackstone'

# structure -> number of spawners and the mobs of its faction and level. The kind of the room is read from the furniture round the patch (see kind_of);
# `mobs[kind]` falls back to `mobs['*']`. Overworld castles use only ghouls, crypt archers, grave knights, feral vampires, zealot hunters and vanilla undead.
UNDEAD = ['ghoul', 'crypt_archer', 'minecraft:skeleton']
PLAN = {
    # Nether citadel (Blood Level 40 tier): wither skeletons and Vharn's own knights
    'vharn_citadel': dict(n=3, mobs={'prison': ['minecraft:wither_skeleton', 'grave_knight'], 'barracks': ['grave_knight', 'minecraft:wither_skeleton'], 'arsenal': ['grave_knight', 'minecraft:blaze'],
                                     'forge': ['minecraft:blaze', 'minecraft:wither_skeleton'], '*': ['minecraft:wither_skeleton', 'grave_knight']}),
    # Overworld (Blood Level 0 to 30): undead of the crypts only
    'ember_bastion': dict(n=2, mobs={'barracks': ['zealot_hunter', 'minecraft:vindicator'], 'arsenal': ['zealot_hunter', 'crypt_archer'], '*': ['crypt_archer', 'ghoul']}),
    'blood_cathedral': dict(n=2, mobs={'crypt': ['ghoul', 'plague_zombie'], 'chapel': ['grave_knight', 'wailing_spirit'], '*': ['ghoul', 'grave_knight']}),
    # Gehena structures use the fiends of their own biome
    'ivory_keep': dict(n=3, mobs={'crypt': ['ivory_ghoul', 'glass_wraith'], 'barracks': ['ivory_ghoul', 'mourner'], 'chapel': ['glass_wraith', 'frost_wight'], '*': ['ivory_ghoul', 'glass_wraith']}),
    'ashen_warren': dict(n=3, mobs={'barracks': ['frost_wight', 'mourner'], 'arsenal': ['frost_wight', 'ivory_ghoul'], '*': ['frost_wight', 'mourner']}),
    'penitent_monastery': dict(n=3, mobs={'chapel': ['dune_flagellant', 'mourner'], 'crypt': ['dune_flagellant', 'ivory_ghoul'], 'prison': ['mourner', 'dune_flagellant'], '*': ['dune_flagellant', 'mourner']}),
    'sunken_cathedral': dict(n=3, mobs={'crypt': ['blood_leech', 'minecraft:drowned'], 'chapel': ['blood_leech', 'minecraft:drowned'], '*': ['blood_leech', 'minecraft:drowned']}),
    'thorn_court': dict(n=3, mobs={'prison': ['thorn_stalker', 'mourner'], 'barracks': ['thorn_stalker', 'blood_leech'], '*': ['thorn_stalker', 'mourner', 'blood_leech']}),
    'cinder_palace': dict(n=3, mobs={'forge': ['cinder_imp', 'ash_revenant'], '*': ['cinder_imp', 'ash_revenant']}),
    # the End
    'nyx_sanctum': dict(n=2, mobs={'*': ['minecraft:enderman', 'wailing_spirit']}),
}
LOOT = {'prison': 'room_armoury', 'barracks': 'room_larder', 'arsenal': 'room_armoury', 'forge': 'room_armoury', 'crypt': 'room_apothecary', 'chapel': 'room_library'}
KIND_WORDS = [('barracks', r'(_bed$|^[a-z]+_bed$|bunk|bedroll|pallet|cot$)'), ('crypt', r'(coffin|sarcoph|bone|skull|grave|tomb|ossuary|reliquar)'), ('forge', r'(furnace|forge|cauldron|bellows|ingot)'),
              ('arsenal', r'(anvil|grindstone|smithing|weapon_rack|sword_rack|rifle_rack|armour|armor|fletching)'), ('prison', r'(bars|chain|manacle|shackle|cage|cell)'),
              ('chapel', r'(lectern|altar|pew|kneeler|candle_rack|font|confession|chapel|votive|shrine|bookcase|bookshelf)')]


def kind_of(v, cx, y, cz):
    import re
    n = {}
    for dx in range(-7, 8):
        for dz in range(-7, 8):
            for k in (0, 1, 2):
                nm = v.sc.name_at(cx + dx, y + k, cz + dz)
                if nm != 'air':
                    n[nm] = n.get(nm, 0) + 1
    best, bs = 'crypt', 0
    for kind, rx in KIND_WORDS:
        c = sum(cnt for nm, cnt in n.items() if re.search(rx, nm))
        if c > bs:
            best, bs = kind, c
    return best


KINDS = {'prison': 'prison watch', 'barracks': 'barracks guard', 'arsenal': 'arsenal guard', 'crypt': 'crypt', 'chapel': 'chapel vigil', 'forge': 'forge crew'}


def rules():
    return Compound(block_light_limit=Compound(min_inclusive=Int(0), max_inclusive=Int(15)), sky_light_limit=Compound(min_inclusive=Int(0), max_inclusive=Int(15)))


def spawner_nbt(mobs):
    ids = [m if ':' in m else 'noctis:' + m for m in mobs]
    data = lambda m: Compound(entity=Compound(id=String(m)), custom_spawn_rules=rules())
    return Compound(id=String('minecraft:mob_spawner'), SpawnData=data(ids[0]),
                    SpawnPotentials=List[Compound]([Compound(weight=Int(1), data=data(m)) for m in ids]),
                    Delay=Short(20), MinSpawnDelay=Short(200), MaxSpawnDelay=Short(500), SpawnCount=Short(3),
                    MaxNearbyEntities=Short(5), RequiredPlayerRange=Short(16), SpawnRange=Short(4))


KEEP_BLOCK = r'(stairs|slab|ladder|door|pane|glass|_wall$|bars|chain|spawner|chest|barrel|jigsaw|lantern|pillar|column|fence|gate|window|portcullis)'


def movable(v, x, y, z):
    """Loose furniture that is not part of the building: a lectern, a wardrobe, a bed, an orrery, a clock, a shelf (the cell is not a full block)."""
    import re
    if v.full[x, y, z]:
        return False
    nm = v.sc.name_at(x, y, z)
    return nm != 'air' and not re.search(KEEP_BLOCK, nm)


def patches(v, R=2):
    """Clear (2R+1) x (2R+1) floor patches of rooms that are reached, roofed and walled: [(score, cx, y, cz, clears)], best first.
    Soft furniture (tables, chairs, rugs, candles, crates) inside the patch counts as clearable; chests, beds, stairs, doors and ladders do not."""
    sx, sy, sz = v.size
    out = []
    lo, hi = (3, 4) if R == 2 else (2, 3)
    for cx in range(4, sx - 4):
        for cz in range(4, sz - 4):
            for y in range(2, sy - 4):
                if not (v.stand[cx, y, cz] and v.seen[cx, y, cz] and v.roofed[cx, y, cz]):
                    continue
                ok, clears = True, []
                for dx in range(-R, R + 1):
                    for dz in range(-R, R + 1):
                        x, z = cx + dx, cz + dz
                        if v.air[x, y - 1, z] or (x, y - 1, z) in v.tiles or not v.roofed[x, y, z]:
                            ok = False
                            break
                        for yy in (y, y + 1, y + 2):
                            if (x, yy, z) in v.tiles:
                                ok = False
                            elif v.air[x, yy, z]:
                                continue
                            elif v.soft[x, yy, z] or movable(v, x, yy, z):
                                clears.append((x, yy, z))
                            else:
                                ok = False
                    if not ok:
                        break
                if not ok or len(clears) > 14:
                    continue
                ring = 0
                for dx in range(-hi, hi + 1):
                    for dz in range(-hi, hi + 1):
                        if lo <= max(abs(dx), abs(dz)) <= hi:
                            x, z = cx + dx, cz + dz
                            if 0 <= x < sx and 0 <= z < sz and v.full[x, y + 1, z]:
                                ring += 1
                if ring < 3:
                    continue
                bad = False
                for dx in range(-hi, hi + 1):
                    for dz in range(-hi, hi + 1):
                        nmz = v.sc.name_at(cx + dx, y, cz + dz)
                        if ('door' in nmz and 'trapdoor' not in nmz) or 'ladder' in nmz or nmz.endswith('_stairs'):
                            bad = True
                if bad:
                    continue
                out.append((ring - 2 * len(clears), cx, y, cz, clears))
    out.sort(reverse=True)
    return out


def pick(cands, n, taken=()):
    chosen = list(taken)
    out = []
    for sc_, x, y, z, cl in cands:
        if all(abs(x - a) + abs(z - c) + 2 * abs(y - b) >= 14 for a, b, c in chosen):
            chosen.append((x, y, z))
            out.append((sc_, x, y, z, cl))
            if len(out) == n:
                break
    return out


def wall_cell(v, cx, y, cz, taken, dmin=4, fmin=3):
    """A floor cell of the same room against a full wall, with free air over it and a free cell in front of it, outside the 5 x 5 patch
    (its props and the plinth) and at least two cells from any other chest: the chest of the room, nearest to the patch."""
    best = None
    sx, sy, sz = v.size
    for dx in range(-10, 11):
        for dz in range(-10, 11):
            x, z = cx + dx, cz + dz
            d = max(abs(dx), abs(dz))
            if d < dmin or not (1 <= x < sx - 1 and 1 <= z < sz - 1):
                continue
            if not (v.stand[x, y, z] and v.seen[x, y, z] and v.roofed[x, y, z] and v.air[x, y, z] and v.air[x, y + 1, z] and v.full[x, y - 1, z] and not v.furn[x, y - 1, z]):
                continue
            if (x, y, z) in v.tiles or any(abs(x - a) + abs(z - c) < 3 and y == b for a, b, c in taken):
                continue
            for f, (ddx, ddz) in TA.DIRV.items():
                wx, wz, fx, fz = x - ddx, z - ddz, x + ddx, z + ddz
                if not (v.full[wx, y, wz] and (wx, y, wz) not in v.tiles and v.stand[fx, y, fz] and v.air[fx, y, fz] and v.air[fx, y + 1, fz]):
                    continue
                if max(abs(fx - cx), abs(fz - cz)) < fmin:
                    continue
                cand = (d, x, z, f)
                if best is None or cand[0] < best[0]:
                    best = cand
    return best


def kit(kind, cx, y, cz, t, S, o):
    """The props that say why the mobs are here, on the outer ring (x or z at plus or minus 2) of the 5 x 5 patch."""
    ox, oy, oz = o
    put = lambda x, yy, z, k: t.b.__setitem__((x + ox, yy + oy, z + oz), k)
    ring = [(cx + a, cz + b) for a in range(-2, 3) for b in range(-2, 3) if max(abs(a), abs(b)) == 2]
    if kind == 'prison':
        for (x, z) in ring:
            if (x - cx) % 2 == 0 and (z - cz) % 2 == 0 and (x, z) not in ring[:0]:
                put(x, y, z, 'iron_bars')
                put(x, y + 1, z, 'iron_bars')
        put(cx - 1, y + 2, cz, 'iron_chain|axis=y')
        put(cx + 1, y + 2, cz, 'iron_chain|axis=y')
        put(cx, y, cz + 2, 'skeleton_skull|rotation=0')
    elif kind == 'barracks':
        for k, (x, z, f) in enumerate(((cx - 2, cz - 1, 'east'), (cx + 2, cz - 1, 'west'))):
            put(x, y, z, 'red_bed|facing=%s,part=foot,occupied=false' % ('north'))
            put(x, y, z - 1, 'red_bed|facing=%s,part=head,occupied=false' % ('north'))
        put(cx - 2, y, cz + 2, 'barrel|facing=up')
        put(cx + 2, y, cz + 2, 'barrel|facing=up')
    elif kind == 'arsenal':
        put(cx - 2, y, cz - 2, 'anvil|facing=east')
        put(cx + 2, y, cz - 2, 'grindstone|face=floor,facing=west')
        put(cx - 2, y, cz + 2, 'fletching_table')
        put(cx + 2, y, cz + 2, 'smithing_table')
    elif kind == 'crypt':
        for (x, z) in ((cx - 2, cz - 2), (cx + 2, cz - 2), (cx - 2, cz + 2), (cx + 2, cz + 2)):
            put(x, y, z, 'bone_block|axis=y')
            put(x, y + 1, z, 'candle|candles=3,lit=true,waterlogged=false')
        put(cx, y, cz - 2, 'skeleton_skull|rotation=8')
        put(cx, y, cz + 2, 'skeleton_skull|rotation=0')
    elif kind == 'chapel':
        for (x, z) in ((cx - 2, cz), (cx + 2, cz)):
            put(x, y, z, 'candle|candles=2,lit=true,waterlogged=false')
        put(cx, y, cz - 2, 'lectern|facing=south,has_book=false,powered=false')
        put(cx - 2, y, cz + 2, 'blackstone_slab|type=bottom')
        put(cx + 2, y, cz + 2, 'blackstone_slab|type=bottom')
    elif kind == 'forge':
        put(cx - 2, y, cz - 2, 'blast_furnace|facing=south,lit=false')
        put(cx + 2, y, cz - 2, 'anvil|facing=east')
        put(cx - 2, y, cz + 2, 'lava_cauldron')
        put(cx + 2, y, cz + 2, 'smithing_table')


def place(path, sid, plan, v, picks, S):
    f, t = GD.load(path, path.stem)
    o = v.sc.origin
    ox, oy, oz = o
    tiles = {}
    taken = set()
    for (kind, mobs, table), (score, cx, y, cz, clears) in zip(plan, picks):
        for (x, yy, z) in clears:
            t.b[(x + ox, yy + oy, z + oz)] = 'air'
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                t.b[(cx + a + ox, y - 1 + oy, cz + b + oz)] = PLINTH
        t.b[(cx + ox, y + oy, cz + oz)] = 'spawner'
        for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            t.b[(cx + a + ox, y + oy, cz + b + oz)] = 'polished_blackstone_brick_wall'
            t.b[(cx + a + ox, y + 1 + oy, cz + b + oz)] = 'soul_lantern|hanging=false'
        tiles[(cx + ox, y + oy, cz + oz)] = spawner_nbt(mobs)
        kit(kind, cx, y, cz, t, S, o)
        w = wall_cell(v, cx, y, cz, taken) or wall_cell(v, cx, y, cz, taken, 3, 3)
        if not w:                                            # a room too small for a wall chest: the chest stands at the plinth, on the free side of the 5 x 5 patch
            w = (0, cx + 2, cz + 1, 'west')
        if w:
            _, x, z, fc = w
            t.b[(x + ox, y + oy, z + oz)] = 'chest|facing=%s,type=single' % fc
            tiles[(x + ox, y + oy, z + oz)] = Compound(id=String('minecraft:chest'), LootTable=String('noctis:chests/' + table))
            taken.add((x, y, z))
    LG.write(f, t, {}, path)
    import nbtlib as nb
    f2 = nb.load(path)
    for b in f2['blocks']:
        pos = tuple(int(v_) for v_ in b['pos'])
        if pos in tiles:
            b['nbt'] = tiles.pop(pos)
    assert not tiles, tiles
    GD.save(f2, path)


def process(a):
    sid, listing = a
    path = AS.S / (sid + '.nbt')
    cfg = PLAN[sid]
    plan = [None] * cfg['n']
    v = TA.View(sid, town=False)
    have = sum(1 for p in v.tiles if v.sc.name_at(*p) == 'spawner' and v.sc.name_at(p[0], p[1] - 1, p[2]) == PLINTH)
    if have >= cfg['n']:
        return sid, [f'{have} spawner rooms already there']
    taken = [(p[0], p[1], p[2]) for p in v.tiles if v.sc.name_at(*p) == 'spawner']
    cands = patches(v, 2) or patches(v, 1)                     # a 5 x 5 patch, or a bare 3 x 3 plinth where no room has one
    # patches that sit at least 14 blocks from any existing spawner
    cands = [c for c in cands if all(abs(c[1] - a) + abs(c[3] - cc) + 2 * abs(c[2] - b) >= 14 for a, b, cc in taken)]
    picks = pick(cands, len(plan) - have)
    rooms = []
    for p in picks:
        kind = kind_of(v, p[1], p[2], p[3])
        rooms.append((kind, cfg['mobs'].get(kind, cfg['mobs']['*']), LOOT[kind]))
    log = [f'{len(cands)} patches, picked {[(p[1], p[2], p[3], len(p[4]), r[0]) for p, r in zip(picks, rooms)]}']
    if not listing and picks:
        place(path, sid, rooms, v, picks, TA.single_style(sid))
    return sid, log


# rooms of a safe structure that had no chest of their own: (rect x1, z1, x2, z2, loot table)
EXTRA_CHESTS = {'hunter_village': [((5, 9, 11, 15), 'room_apothecary')]}          # the alchemy lab found no wall slot in round 10


def add_chests(sid, listing=False):
    path = AS.S / (sid + '.nbt')
    v = TA.View(sid, town=False)
    log = []
    for (x1, z1, x2, z2), table in EXTRA_CHESTS[sid]:
        if any(x1 <= p[0] <= x2 and z1 <= p[2] <= z2 and 'chest' in v.sc.name_at(*p) for p in v.tiles):
            log.append('already has a chest')
            continue
        cells = [(x, y, z) for x in range(x1, x2 + 1) for z in range(z1, z2 + 1) for y in range(1, v.size[1] - 3) if v.stand[x, y, z] and v.seen[x, y, z] and v.roofed[x, y, z]]
        if not cells:
            log.append('no reached floor in the room')
            continue
        ys = max(set(c[1] for c in cells), key=lambda yy: sum(1 for c in cells if c[1] == yy))
        cx, cz = (x1 + x2) // 2, (z1 + z2) // 2
        w = wall_cell(v, cx, ys, cz, [], 0, 0)
        if not w:
            log.append('no wall cell')
            continue
        _, x, z, fc = w
        log.append(f'chest at {(x, ys, z)} facing {fc}')
        if listing:
            continue
        f, t = GD.load(path, path.stem)
        ox, oy, oz = v.sc.origin
        t.b[(x + ox, ys + oy, z + oz)] = 'chest|facing=%s,type=single' % fc
        LG.write(f, t, {}, path)
        import nbtlib as nb
        f2 = nb.load(path)
        for b in f2['blocks']:
            if tuple(int(q) for q in b['pos']) == (x + ox, ys + oy, z + oz):
                b['nbt'] = Compound(id=String('minecraft:chest'), LootTable=String('noctis:chests/' + table))
        GD.save(f2, path)
    return sid, log


def run(ids, listing=False):
    from multiprocessing import Pool
    with Pool(min(6, len(ids) or 1)) as pool:
        for sid, log in pool.imap_unordered(process, [(i, listing) for i in ids]):
            print(sid, log, flush=True)


if __name__ == '__main__':
    ids = [a for a in sys.argv[1:] if not a.startswith('--')]
    for sid in [i for i in (ids or sorted(EXTRA_CHESTS)) if i in EXTRA_CHESTS]:
        print(*add_chests(sid, '--list' in sys.argv))
    run([i for i in (ids or sorted(PLAN)) if i in PLAN], '--list' in sys.argv)
