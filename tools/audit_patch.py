"""One-off repairs of the findings of tools/audit_structures.py that no generator owns (phase 9): a barrel that stands in front of a door, a block that closes the front of a
ladder, a slab over the lid of a chest, a stair that ends in a wall. Each patch names the block it expects (a substring of its name) and is applied only when that block is
there, so it is idempotent and harmless after a regeneration that already fixed the cause.

    python tools/audit_patch.py [--dry]

The positions are in the stitched frame of tools/audit_structures.py (the same as its findings). The file that owns the block is found like tools/coherence_fix.py does.
"""
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_structures as AS  # noqa: E402
import coherence_fix as CF  # noqa: E402

# (structure, position, expected block, why)
PATCHES = [
    ('sovereign_dais', (16, 5, 4), 'slab', 'a slab over the lid of the dais chest closed it (blocked_chest, chest_shut)'),
    ('vharn_citadel', (19, 23, 19), 'blackstone', 'the front of the ladder at (20,23,19) faced a wall (foot_blocked): the cell beside it joins the corridor'),
    ('vharn_citadel', (19, 24, 19), 'polished', 'the same, upper cell'),
    ('vharn_citadel', (21, 23, 44), 'stone', 'the front of the ladder at (20,23,44) faced a wall (foot_blocked)'),
    ('vharn_citadel', (21, 24, 44), 'stone', 'the same, upper cell'),
    ('blood_cathedral', (12, 25, 48), 'vesper_bookcase', 'a tall prop stood in front of the ladder foot (foot_blocked)'),
    ('blood_cathedral', (12, 26, 48), 'vesper_bookcase', 'the same, upper half'),
    ('ivory_keep', (34, 46, 39), 'stairs', 'a stair that ended in the wall of the keep (dead_stair)'),
    ('crimson_castle', (97, 31, 83), 'barrel', 'a barrel of the kitchen stood in front of the door at (97,31,84) (blocked_door)'),
    ('crimson_castle', (86, 31, 79), 'barrel', 'a barrel stood in front of the door at (85,31,79) (blocked_door)'),
]


def main():
    dry = '--dry' in sys.argv
    by_sid = defaultdict(list)
    for sid, pos, want, why in PATCHES:
        by_sid[sid].append((pos, want, why))
    for sid, items in by_sid.items():
        sc = AS.Scene(sid)
        ox, oy, oz = sc.origin
        names = sc.names + ['air']
        by_file = defaultdict(dict)
        done = []
        for pos, want, why in items:
            lx, ly, lz = pos[0] - ox, pos[1] - oy, pos[2] - oz
            if not (0 <= lx < sc.size[0] and 0 <= ly < sc.size[1] and 0 <= lz < sc.size[2]):
                continue
            if want not in names[sc.g[lx, ly, lz]]:
                continue
            for o, path, size in sc.pieces:
                if all(o[i] <= pos[i] < o[i] + size[i] for i in range(3)):
                    by_file[path][(pos[0] - o[0], pos[1] - o[1], pos[2] - o[2])] = ('remove', None)
                    done.append((pos, names[sc.g[lx, ly, lz]], why))
                    break
        for path, patches in by_file.items():
            if not dry:
                CF.apply(path, patches)
        for pos, nm, why in done:
            print(f'{sid:16} {pos} {nm}: {why}')
    print('dry run' if dry else 'done')


if __name__ == '__main__':
    main()
