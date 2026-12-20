"""Water-proofing pass: sets `liquid_settings: ignore_waterlogging` on every Noctis structure except the ones that stand in water on purpose.

Why (docs/INTERIORS_STRUCTURES.md, "Water in the rooms"): a jigsaw structure defaults to `apply_waterlogging`. When a piece is placed over a cell that holds
water, every waterloggable block the template puts there (stairs, slabs, walls, chains, lanterns, candles, signs, chests, pots) comes out waterlogged, and a
waterlogged block is a water source that flows into the room beside it. Underground the world is full of water in exactly those cells: the Overworld's
flooded aquifers fill caves below sea level, and a structure carved into the ground (the werewolf den, the black cathedral's treasury and crypts, the catacombs)
is placed over them. The template has no water; the world gave it. Measured with a server probe (seed 26012026): the den had 20 flowing water cells in its air
at generation and 1756 after the chunks were reloaded, the black cathedral 7 and then 447; with `ignore_waterlogging` both are 0. Water the template wants
(pools, flooded rooms, waterlogged blocks written in the NBT) is not affected: the setting only stops the world's water from being applied to the blocks.

`AQUATIC` keeps the default: those structures stand in rivers, swamps, marshes and the sea, where a waterlogged fence or stair is what you want to see.
`liquid_settings` belongs to the structure JSON (it is a field of `minecraft:jigsaw`, also read by `noctis:grounded`). A field of the same name on a pool
element is silently ignored (the element's own key is `override_liquid_settings`), which is how a first attempt at this fix did nothing.

Run it after every generator that writes `worldgen/structure/*.json` (generate.py does, after grounding.py). Idempotent.

    python tools/waterproof.py            set the field and print the table
    python tools/waterproof.py --check    exit 1 when a structure is missing the field (the validator, also run by check.py)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / 'src/main/resources/data/noctis/worldgen/structure'
# stand in rivers, swamps, marshes and the sea on purpose: the world's water belongs on their fences, stairs and slabs
AQUATIC = {'bjorn_longship', 'ferry_landing', 'drowned_abbey', 'sunken_cathedral'}
KEY, VALUE = 'liquid_settings', 'ignore_waterlogging'


def main():
    check = '--check' in sys.argv
    changed, missing = 0, []
    files = sorted(DIR.glob('*.json'))
    for f in files:
        d = json.loads(f.read_text(encoding='utf-8'))
        want = None if f.stem in AQUATIC else VALUE
        if d.get(KEY) == want:
            continue
        missing.append(f.stem)
        if check:
            continue
        if want is None:
            d.pop(KEY, None)
        else:
            d[KEY] = want
        f.write_text(json.dumps(d, indent=2), encoding='utf-8')
        changed += 1
    if check:
        if missing:
            print('FAIL: structures without liquid_settings ignore_waterlogging (run tools/waterproof.py):', ', '.join(missing))
            sys.exit(1)
        print('ok: %d structures ignore the world\'s water when placed (%d aquatic keep the default)' % (len(files) - len(AQUATIC & {f.stem for f in files}), len(AQUATIC)))
        return
    print('%d structures, %d changed, aquatic kept: %s' % (len(files), changed, ', '.join(sorted(AQUATIC))))


if __name__ == '__main__':
    main()
