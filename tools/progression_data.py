"""Data the progression pass owns: the axe-stripping map for Noctis logs.

Run: python tools/progression_data.py
Writes src/main/resources/data/neoforge/data_maps/block/strippables.json. Every stripped_<x>_log item that has a
matching <x>_log is wired to it, so the stripped logs are obtainable in survival with an axe.
"""
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITEMS = os.path.join(ROOT, 'src/main/resources/assets/noctis/items')
OUT = os.path.join(ROOT, 'src/main/resources/data/neoforge/data_maps/block/strippables.json')


def main():
    names = {os.path.basename(f)[:-5] for f in glob.glob(ITEMS + '/*.json')}
    values = {}
    for n in sorted(names):
        if n.startswith('stripped_') and n.endswith('_log') and n[len('stripped_'):] in names:
            values['noctis:' + n[len('stripped_'):]] = {'stripped_block': 'noctis:' + n}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf8', newline='\n') as f:
        json.dump({'values': values}, f, indent=2)
        f.write('\n')
    print('strippables', len(values))


if __name__ == '__main__':
    main()
