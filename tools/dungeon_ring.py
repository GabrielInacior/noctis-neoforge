"""Cell wedges of the Pillar of Chains (tools/dungeons.py basalt_prison): every storey is a ring of fourteen wedge-shaped cells behind iron bars round the
well, with the stair chord cut out of the ring. Each storey has a purpose and every cell has a door in the bars (the cells used to be sealed):

  0  guard barracks  bunks, weapon racks, a mess barrel, the guards' brazier
  1  cell block     a cot, a chained prisoner and a bucket; every third door stands open on straw (a loose prisoner, the spawner)
  2  cell block     as 1
  3  interrogation  rack, iron maiden, a brazier of soul fire, blood on the flags, a chained skeleton
  4  warden's wing  offices (desk, chairs, shelves), the armoury (racks, the strongbox chest), the records room (map table, scroll racks)
  5  cell block     as 1, the cells of the condemned (candle racks, a statue of the Judge at the end)
  6  death row      candles and banners, skeletons in chains, the last cell holds the chapel of the condemned
"""
import math
import rooms as R
from structures import st

DIRS = R.DIRS
OPP = R.OPP
THEMES = ['barracks', 'cells', 'cells', 'interrogation', 'wardens', 'cells', 'deathrow']


def _card(ux, uz):
    """The cardinal direction of a radial unit vector."""
    if abs(ux) >= abs(uz):
        return 'east' if ux > 0 else 'west'
    return 'south' if uz > 0 else 'north'


def _air(t, x, y, z, h=2):
    return all(R.isair(t.at(x, y + k, z)) for k in range(h))


def _floor(t, x, y, z):
    b = t.at(x, y, z)
    return b is not None and R.SK.full_cube(b)


def ring_cells(t, cx, cz, y, k, in_sector, th, tier):
    theme = THEMES[k]
    placed = 0
    for i in range(14):
        a = (i + .5) / 14 * math.tau
        if in_sector(a, None):
            continue
        ux, uz = math.cos(a), math.sin(a)
        wx, wz = -uz, ux

        def P(rr, tt):
            return round(cx + ux * rr + wx * tt), round(cz + uz * rr + wz * tt)
        # the cell must exist (not the stair sector, not a wall): its centre is open floor
        mx, mz = P(16, 0)
        if not (_floor(t, mx, y, mz) and _air(t, mx, y + 1, mz)):
            continue
        inward = _card(-ux, -uz)
        outward = OPP[inward]
        # the door in the bars
        dx, dz = P(13, 0)
        broken = (theme in ('cells', 'deathrow')) and i % 3 == 2
        for yy in (y + 1, y + 2):
            t.put(dx, yy, dz, st('iron_door', half='lower' if yy == y + 1 else 'upper', facing=inward, hinge='left', open=broken))
        for rr in (12.0, 12.6):
            qx, qz = P(rr, 0)
            for yy in (y + 1, y + 2, y + 3):
                if R.SK.full_cube(t.at(qx, yy, qz) or 'air') or (t.at(qx, yy, qz) or '').startswith('iron_bars'):
                    t.put(qx, yy, qz, 'air')
        bx, bz = P(19, 0)
        head = outward
        foot_dx, foot_dz = DIRS[inward]
        if not broken:
            # phase 12: a closed iron door has no hand to open it. Every locked cell now has a stone pressure plate on the floor in front of the door (in the walkway) and one
            # behind it (in the cell), so a person walks in and out (an iron door opens for a plate beside it, as in the vanilla jail).
            for sgn in (1, -1):
                px, pz = dx + foot_dx * sgn, dz + foot_dz * sgn
                for yy in (y + 1, y + 2, y + 3):         # the bars of the ring that stand against the door on either side leave the way in and out
                    if (t.at(px, yy, pz) or '').startswith('iron_bars') or (sgn == 1 and R.SK.full_cube(t.at(px, yy, pz) or 'air')):
                        t.put(px, yy, pz, 'air')
                if _floor(t, px, y, pz) and R.isair(t.at(px, y + 1, pz)):
                    t.put(px, y + 1, pz, 'polished_blackstone_pressure_plate')

        def bed(tt, rr=19):
            hx, hz = P(rr, tt)
            fx, fz = hx + foot_dx, hz + foot_dz
            if _floor(t, hx, y, hz) and _floor(t, fx, y, fz) and _air(t, hx, y + 1, hz, 1) and _air(t, fx, y + 1, fz, 1):
                t.put(hx, y + 1, hz, st('gray_bed', facing=inward, part='head', occupied=False))
                t.put(fx, y + 1, fz, st('gray_bed', facing=inward, part='foot', occupied=False))
                return True
            return False

        def put(rr, tt, key):
            x, z = P(rr, tt)
            if _floor(t, x, y, z) and _air(t, x, y + 1, z, 1):
                t.put(x, y + 1, z, key)
                return True
            return False

        def prop(name, rr, tt, face):
            if not R.have(name):
                return False
            x, z = P(rr, tt)
            if not (_floor(t, x, y, z) and _air(t, x, y + 1, z, 2 if R.is_tall(name) else 1)):
                return False
            t.put(x, y + 1, z, R.B(name, face, False))
            if R.is_tall(name):
                t.put(x, y + 2, z, R.B(name, face, True))
            return True
        if theme == 'barracks':
            bed(-2.5)
            bed(2.5)
            prop('weapon_rack', 19.5, 0, inward)
            if i % 5 == 0:   # the guards' mess store
                x, z = P(17, 0)
                t.loot(x, y + 1, z, 1, inward, barrel=True)
            else:
                put(16, 0, 'barrel|facing=up') if i % 2 == 0 else prop('dawn_armour_stand', 17, 0, inward)
        elif theme == 'cells' or theme == 'deathrow':
            if broken:
                put(17, -1, 'hay_block|axis=x'); put(17, 1, 'hay_block|axis=x'); put(18, 0, 'hay_block|axis=x')
                sx, sz = P(17, 2)
                t.spawn(sx, y + 1, sz, count=2, near=4)
            else:
                v = (i * 3 + k) % 5      # the wedges are not clones: a cot and a chained prisoner, a straw pallet, a prisoner long dead, a cell with its bucket and nothing else
                if v == 1:
                    put(18, -1.5, 'hay_block|axis=x')
                    put(18, 1.5, 'hay_block|axis=x')
                    if not prop('chained_skeleton', 19, 2, inward):
                        put(19, 2, 'cauldron')
                    put(16, 2.5, 'cauldron')
                elif v == 3:
                    bed(-2)
                    put(19, 2, C_BONES)
                    put(17, 2.5, 'noctis:skull_pile') if R.have('skull_pile') else None
                elif v == 4:
                    bed(-2)
                    put(16, 2.5, 'cauldron')
                else:
                    bed(-2)
                    if not prop('chained_skeleton', 19, 2, inward):
                        put(19, 2, 'cauldron')
                    put(16, 2.5, 'cauldron')
            if theme == 'deathrow':
                prop('penitent_candle_rack', 19.5, 0, inward) if not broken else None
                if i % 6 == 3:   # the effects of the condemned, kept in the last cells
                    x, z = P(18, 0)
                    t.loot(x, y + 1, z, 2, inward, barrel=True)
                put(15, -2.5, C_BONES)
            if theme == 'cells' and k == 5 and i % 5 == 0:
                prop(R.pal('vesper')['statue'], 19.5, 0, inward)
        elif theme == 'interrogation':
            kinds = ['torture_rack', 'iron_maiden', 'torture_rack', 'iron_maiden']
            for tt, nm in ((-2.5, kinds[i % 4]), (2.5, kinds[(i + 1) % 4])):
                x, z = P(19, tt)
                if _floor(t, x, y, z) and _air(t, x, y + 1, z, 2):
                    t.put(x, y + 1, z, R.B(nm, inward) if R.have(nm) else 'cauldron')
            put(17, 0, 'soul_campfire|lit=true') if i % 2 == 0 else put(17, 0, 'noctis:spilled_blood')
            prop('chained_skeleton', 19, 0, inward)
        elif theme == 'wardens':
            role = ('office', 'office', 'armoury', 'records', 'office', 'armoury', 'records')[i % 7]
            if role == 'office':
                prop('vesper_desk', 18, 0, inward)
                prop('velvet_chair', 17, 0, outward)
                prop('vesper_bookcase', 19.5, -2.5, inward)
                prop('vesper_wardrobe', 19.5, 2.5, inward)
            elif role == 'armoury':
                for tt in (-2.5, 0, 2.5):
                    prop('weapon_rack', 19.5, tt, inward)
                if i == 5 or i == 2:
                    x, z = P(18, 0)
                    t.loot(x, y + 1, z, tier, inward, barrel=False)
            else:
                prop('library_map_table', 18, 0, inward)
                prop('library_scroll_rack', 19.5, -2.5, inward)
                prop('library_scroll_rack', 19.5, 2.5, inward)
        placed += 1
    return placed


C_BONES = 'noctis:scattered_bones'
