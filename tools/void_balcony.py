"""void_observatory: a door and a balcony to the chest on the dome's south wall (idempotent).

The chest at (14, 30, 19) stood outside the dome on a one-block pillar, with no floor to stand on: the audit's `unreach_chest`, and the dome had no way up from the shaft below
either (the plate at y 29 was the shaft's ceiling): a ladder now climbs the shaft's south wall at x 14, z 17 from the last step of the spiral stair (14, 27, 17) to a hole in the plate. This cuts a two-high door through the purpur
pillar of the south wall at x 14, lays a 5 x 3 balcony of end stone bricks (x 12..16, z 19..21, y 29) flush with the dome plate, rails it with end stone brick walls, and
moves the chest one block east so the door opens onto free floor.

    python tools/void_balcony.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gore_dressing as GD  # noqa: E402
import nbtlib as nb  # noqa: E402
from nbtlib import Compound, Int, List  # noqa: E402

PATH = HERE.parent / 'src/main/resources/data/noctis/structure/void_observatory.nbt'


def main():
    f = nb.load(PATH)
    pal = f['palette']
    index = {}
    for i, c in enumerate(pal):
        index.setdefault(GD.state_key(c), i)

    def state(key):
        if key not in index:
            pal.append(GD.state_compound(key))
            index[key] = len(pal) - 1
        return index[key]

    by_pos = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}

    def put(pos, key, nbt=None):
        b = by_pos.get(pos)
        if b is None:
            b = Compound(pos=List[Int]([Int(v) for v in pos]))
            f['blocks'].append(b)
            by_pos[pos] = b
        b['state'] = Int(state(key))
        if nbt is not None:
            b['nbt'] = nbt
        elif 'nbt' in b:
            del b['nbt']

    old = by_pos.get((14, 30, 19))
    chest_nbt = None
    if old is not None and 'chest' in GD.state_key(pal[int(old['state'])]):
        chest_nbt = old.get('nbt')
        put((14, 30, 19), 'air')
    elif by_pos.get((15, 30, 19)) is not None:
        print('already done')
        return
    put((14, 30, 18), 'air')
    put((14, 31, 18), 'air')
    for x in range(12, 17):
        for z in range(19, 22):
            if (x, z) != (14, 19):                         # the purpur pillar already under the old chest stays
                put((x, 29, z), 'end_stone_bricks')
    rail = {(x, 21) for x in range(12, 17)} | {(12, 19), (12, 20), (16, 19), (16, 20)}
    for (x, z) in sorted(rail):
        con = {d: ('low' if (x + dx, z + dz) in rail else 'none') for d, (dx, dz) in (('east', (1, 0)), ('west', (-1, 0)), ('north', (0, -1)), ('south', (0, 1)))}
        put((x, 30, z), 'end_stone_brick_wall|east=%(east)s,north=%(north)s,south=%(south)s,up=true,waterlogged=false,west=%(west)s' % con)
    # a ladder up the shaft to the dome: the plate over the shaft had no way up (the shaft is 7 x 7, walls on x 10 and 18, z 10 and 18)
    for y in range(27, 30):                                  # (14, 27, 17) was the last stair step of the spiral; the ladder takes over from there
        put((14, y, 17), 'ladder|facing=north,waterlogged=false')
    put((15, 30, 19), 'chest|facing=south,type=single', chest_nbt or Compound(id=nb.String('minecraft:chest'), LootTable=nb.String('noctis:chests/void_observatory')))
    GD.save(f, PATH)
    print('door cut, balcony laid, chest moved to (15, 30, 19)')


if __name__ == '__main__':
    main()
