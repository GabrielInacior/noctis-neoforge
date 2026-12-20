"""gunwarden_watchtower: roof the yard's armoury shed (idempotent).

The shed in the south-west of the yard (x 3..9, z 20..24, y 1..2 of spruce planks, weapon racks and barrels inside) was a roofless ring. This raises its walls to three
blocks, closes it with a flat spruce plank roof, a lantern under the roof and a spruce door in the doorway (the old gap at x 6 is walled and the door moves to x 7, z 20), so it is a room the story pass can hang notices and
shelves in. Run before `python tools/story_pass.py gunwarden_watchtower`.

    python tools/gunwarden_hut.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gore_dressing as GD  # noqa: E402
import nbtlib as nb  # noqa: E402
from nbtlib import Compound, Int, List  # noqa: E402

PATH = HERE.parent / 'src/main/resources/data/noctis/structure/gunwarden_watchtower.nbt'
X0, X1, Z0, Z1 = 3, 9, 20, 24
DOOR_X = 7                              # the doorway of the north wall: the audit's ground model puts rock in front of x 4 and 6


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

    def put(pos, key):
        b = by_pos.get(pos)
        if b is None:
            b = Compound(pos=List[Int]([Int(v) for v in pos]))
            f['blocks'].append(b)
            by_pos[pos] = b
        b['state'] = Int(state(key))
        if 'nbt' in b:
            del b['nbt']

    def name(pos):
        b = by_pos.get(pos)
        return None if b is None else GD.state_key(pal[int(b['state'])])

    if (name((5, 4, 21)) or '').startswith('spruce_planks'):
        print('already done')
        return
    for x in range(X0, X1 + 1):
        for z in range(Z0, Z1 + 1):
            ring = x in (X0, X1) or z in (Z0, Z1)
            if ring and (x, z) != (DOOR_X, Z0):
                put((x, 3, z), 'spruce_planks')                       # the third wall course
            put((x, 4, z), 'spruce_planks')                           # the roof
    for y in (1, 2):                                                   # the old gap at x 6 is walled, the door goes where the ground in front is free
        put((6, y, Z0), 'spruce_planks')
        put((DOOR_X, y, Z0), 'air')
    put((DOOR_X, 1, Z0), 'spruce_door|facing=south,half=lower,hinge=left,open=false,powered=false')
    put((DOOR_X, 2, Z0), 'spruce_door|facing=south,half=upper,hinge=left,open=false,powered=false')
    put((DOOR_X, 3, Z0), 'spruce_planks')                             # the lintel
    for x in range(4, 10):                                            # the approach: explicit air under the main building's eave (an unwritten cell under a roof is modelled as rock by the audit)
        for z in range(17, 20):
            for y in (1, 2, 3):
                if name((x, y, z)) is None:
                    put((x, y, z), 'air')
    put((6, 3, 22), 'lantern|hanging=true,waterlogged=false')         # a lantern under the roof, centre of the room
    put((6, 4, 22), 'spruce_planks')
    GD.save(f, PATH)
    print('shed roofed')


if __name__ == '__main__':
    main()
