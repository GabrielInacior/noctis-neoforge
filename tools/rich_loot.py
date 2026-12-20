"""Writes the chest loot tables of the enriched dungeons: every tools/rich_*.py profile may define LOOT = {name: [pools]}; they land in
data/noctis/loot_table/chests/rich/<structure>/<name>.json and are used as 'rich/<structure>/<name>' by tools/castle_kit.Kit.chest.

    python tools/rich_loot.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from castle_loot import item, pool, key_entry  # noqa: E402,F401
import importlib  # noqa: E402

OUT = HERE.parent / 'src/main/resources/data/noctis/loot_table/chests/rich'


def main():
    n = 0
    for p in sorted(HERE.glob('rich_*.py')):
        if p.stem == 'rich_loot':
            continue
        m = importlib.import_module(p.stem)
        loot = getattr(m, 'LOOT', None)
        if not loot:
            continue
        d = OUT / m.SID
        d.mkdir(parents=True, exist_ok=True)
        for name, pools in loot.items():
            (d / (name + '.json')).write_text(json.dumps({'type': 'minecraft:chest', 'pools': pools}, indent=2), encoding='utf-8')
            n += 1
    print('wrote', n, 'tables to', OUT)


if __name__ == '__main__':
    main()
