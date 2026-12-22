"""Hanging lamps at head height: a lantern hung on a chain so low that it fills the second cell above the floor is lifted up its chain.

Only the unambiguous case is changed: the cell under the lamp is air, the one below that is floor, and above the lamp there is a chain
link which itself hangs from something (more chain or a block). The lamp takes the chain link's place; nothing else moves. Lamps hung
straight from a two-block ceiling go up into it when there is a second full block above; the rest are reported and left.

    python tools/fix_lamps.py            lift them
    python tools/fix_lamps.py --dry      only count
"""
import sys
from pathlib import Path

import nbtlib

ROOT = Path(__file__).resolve().parents[1]
STRUCTURES = ROOT / 'src/main/resources/data/noctis/structure'
AIR = {'minecraft:air', 'minecraft:cave_air'}


NOT_FULL = ('slab', 'stairs', 'fence', 'wall', 'pane', 'bars', 'door', 'trapdoor', 'chain', 'lantern', 'torch', 'carpet', 'button', 'sign', 'banner',
            'rod', 'candle', 'pot', 'ladder', 'vine', 'leaves', 'water', 'lava', 'air', 'jigsaw', 'bed', 'chest', 'gate', 'head', 'skull', 'plate', 'layer', 'glass')


def full(name):
    return not any(w in name.split(':')[1] for w in NOT_FULL)


def lift(path, dry):
    f = nbtlib.load(path)
    if 'palette' not in f:
        return 0, 0
    pal = f['palette']
    names = [str(s['Name']) for s in pal]
    hanging = {i for i, s in enumerate(pal) if names[i].endswith('lantern') and str(s.get('Properties', {}).get('hanging', '')) == 'true'}
    if not hanging:
        return 0, 0
    cells = {tuple(int(v) for v in b['pos']): b for b in f['blocks']}
    moved = low = 0
    for (x, y, z), b in list(cells.items()):
        if int(b['state']) not in hanging:
            continue
        under, floor = cells.get((x, y - 1, z)), cells.get((x, y - 2, z))
        if under is None or floor is None or names[int(under['state'])] not in AIR or names[int(floor['state'])] in AIR:
            continue
        link, holder = cells.get((x, y + 1, z)), cells.get((x, y + 2, z))
        chained = link is not None and names[int(link['state'])].endswith('chain')
        # or recess it: the ceiling block above the lamp makes way for it, under a second full block that keeps the roof or floor closed
        recess = (not chained and link is not None and 'nbt' not in link and names[int(link['state'])] not in AIR
                  and holder is not None and full(names[int(holder['state'])]) and full(names[int(link['state'])]))
        if not recess and (not chained or holder is None or names[int(holder['state'])] in AIR):
            low += 1
            continue
        lamp = b['state']
        b['state'] = under['state']
        link['state'] = lamp
        if 'nbt' in b:
            link['nbt'] = b.pop('nbt')
        moved += 1
    if moved and not dry:
        f.save(path, gzipped=True)
    return moved, low


def main():
    dry = '--dry' in sys.argv
    moved = low = files = 0
    for p in sorted(STRUCTURES.rglob('*.nbt')):
        m, l = lift(p, dry)
        moved += m
        low += l
        files += bool(m)
    print(f'{moved} lamps lifted in {files} templates, {low} low lamps left (hung from a low ceiling)')


if __name__ == '__main__':
    main()
