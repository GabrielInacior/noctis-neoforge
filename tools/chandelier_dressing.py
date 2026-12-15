"""Swap the block-built chandeliers of great halls for the 3D grand chandeliers of a bloodline.

The dungeons' `great_chandelier` props and the crimson chandeliers of two cathedrals become
`<line>_grand_chandelier` (tools/chandeliers.py). Only the palette changes: positions, chains and
everything else stay, so a template that already holds grand chandeliers is untouched and the
script is safe to run twice or after a regeneration.

    python tools/chandelier_dressing.py            all mapped structures
    python tools/chandelier_dressing.py black_cathedral
"""
import sys
from pathlib import Path

import nbtlib as nb

ROOT = Path(__file__).resolve().parents[1]
STRUCT = ROOT / 'src/main/resources/data/noctis/structure'
# structure id (and its jigsaw pieces under dungeons/<id>/) -> the bloodline whose chandelier hangs there
LINE = {
    'black_cathedral': 'vesper', 'blood_citadel': 'vesper', 'crimson_castle': 'vesper', 'blood_cathedral': 'vesper', 'thorn_court': 'lilin',
    'bone_basilica': 'draugr', 'cinder_forge': 'draugr', 'sunken_catacombs': 'draugr', 'end_ossuary': 'draugr',
    'plague_asylum': 'strigoi', 'flesh_labyrinth': 'strigoi', 'void_cathedral': 'arcanum', 'werewolf_den': 'bloodmaw',
    'ivory_colossus': 'lilin', 'witchfinder_spire': 'dawn', 'gallows_fort': 'dawn', 'bone_colosseum': 'bloodmaw',
    'drowned_abbey': 'lilin', 'silver_mine': 'gunwarden', 'astral_observatory': 'arcanum', 'basalt_prison': 'nightblade',
    'glacial_catacombs': 'frost', 'dawn_chapel': 'dawn',
}
OLD = {'noctis:great_chandelier', 'noctis:crimson_chandelier'}


def files(sid):
    yield STRUCT / f'{sid}.nbt'
    yield from sorted((STRUCT / 'dungeons' / sid).glob('*.nbt')) if (STRUCT / 'dungeons' / sid).is_dir() else []


def dress(path, line):
    if not path.is_file():
        return 0
    t = nb.load(path)
    n = 0
    for entry in t['palette']:
        if str(entry['Name']) in OLD:
            entry['Name'] = nb.String(f'noctis:{line}_grand_chandelier')
            if 'Properties' in entry:
                del entry['Properties']
            n += 1
    if n:
        t.save(path, gzipped=True)
    return n


def main():
    only = [a for a in sys.argv[1:] if not a.startswith('-')]
    total = 0
    for sid, line in LINE.items():
        if only and sid not in only:
            continue
        for f in files(sid):
            c = dress(f, line)
            if c:
                print(f'{f.relative_to(STRUCT)}: {c} palette entries -> {line}')
            total += c
    print('chandeliers dressed:', total)


if __name__ == '__main__':
    main()
