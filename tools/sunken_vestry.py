"""The dry vestry of the Sunken Cathedral (sunken_cathedral): the sanctuary's air pocket made into a sealed room.

    python tools/sunken_vestry.py        # idempotent; then python tools/story_pass.py sunken_cathedral

The template lists its nave as blood source blocks up to y 35 and its sanctuary as a 5 x 5 pocket of air (x 22 to 26, z 14 to 18, y 1 to 3) with the altar, the throne
and the lectern. The pocket touched blood on its sides, its roof and its floor cells, so a source block next to it would flow in as soon as a fluid tick ran. This pass
seals it: every blood or unlisted cell touching the pocket becomes vesper bricks, any blood inside it becomes air, and one crimson door in the south wall (the nave
side, x 23) is the way in. A door cannot hold fluid, so it works as an airlock: the vestry stays dry while the nave stays drowned (the structure's own JSON keeps the
default liquid settings). The nave notices are hung by tools/story_pass.py with `flooded=True` in `tools/rich_sunken_cathedral.py`.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import connect_floors as CF  # noqa: E402
import sgrid  # noqa: E402

SID = 'sunken_cathedral'
X1, X2, Z1, Z2, Y1, Y2 = 22, 26, 14, 18, 1, 3
DOOR = (23, 1, 19)
DIRS6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def main():
    size, pal, blocks = sgrid.load(CF.STRUCT / (SID + '.nbt'))

    def name(p):
        s = blocks.get(p)
        return None if s is None else pal[s][0].split(':')[-1]

    box = {(x, y, z) for x in range(X1, X2 + 1) for y in range(Y1, Y2 + 1) for z in range(Z1, Z2 + 1)}
    edits = {}
    for p in box:
        if name(p) == 'blood':
            edits[p] = 'air'
    shell = set()
    for p in box:
        for d in DIRS6:
            q = (p[0] + d[0], p[1] + d[1], p[2] + d[2])
            if q not in box:
                shell.add(q)
    for q in shell:
        if q in (DOOR, (DOOR[0], DOOR[1] + 1, DOOR[2])):
            continue
        if name(q) in ('blood', None):
            edits[q] = 'vesper_bricks'
    edits[DOOR] = 'crimson_door|facing=south,half=lower,hinge=left,open=false,powered=false'
    edits[(DOOR[0], DOOR[1] + 1, DOOR[2])] = 'crimson_door|facing=south,half=upper,hinge=left,open=false,powered=false'
    edits = {p: k for p, k in edits.items() if not (name(p) == k.split('|')[0] and k.startswith(('vesper_bricks', 'air')))}
    if edits:
        CF.write(SID, edits)
    print(f'{SID}: {len(edits)} cells changed (vestry x{X1}-{X2} z{Z1}-{Z2} y{Y1}-{Y2}, door at {DOOR})')


if __name__ == '__main__':
    main()
