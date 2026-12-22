"""Recipe book unlocks: data/noctis/advancement/recipes/<key>.json, one per key ingredient.

    python tools/recipe_unlocks.py           write the files (and drop stale ones)
    python tools/recipe_unlocks.py --check   fail if they are out of date (run by tools/check.py)

Run after any generator that adds or changes a recipe. A recipe unlocks when the player first holds its key ingredient:
the Noctis item in it that the fewest recipes share (so a recipe appears when its own material is found, not all at once);
the thing being upgraded for smithing; with vanilla ingredients only, the least common one that is not a stick or plain
stone or wood. One advancement rewards every recipe that shares a key, which keeps the file and listener count low.
Uses only the Python standard library.
"""
import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / 'src/main/resources/data/noctis'
OUT = DATA / 'advancement/recipes'
# too ordinary to announce anything
COMMON = {'minecraft:stick', 'minecraft:cobblestone', 'minecraft:stone', '#minecraft:planks', 'minecraft:oak_planks',
          'minecraft:spruce_planks', 'minecraft:dark_oak_planks', 'minecraft:string', 'minecraft:paper'}


def flat(x):
    if x is None:
        return []
    return [i for v in x for i in flat(v)] if isinstance(x, list) else [x]


def ingredients(r):
    kind = r['type'].split(':')[1]
    if kind == 'crafting_shaped':
        return [i for v in r['key'].values() for i in flat(v)]
    if kind == 'crafting_shapeless':
        return flat(r['ingredients'])
    if kind == 'smithing_transform':
        return flat(r['base'])
    if kind == 'smithing_trim':
        return []
    return flat(r['ingredient'])


def build():
    recipes = {}
    for f in sorted((DATA / 'recipe').rglob('*.json')):
        r = json.loads(f.read_text(encoding='utf-8'))
        found = [i for i in ingredients(r) if isinstance(i, str)]
        if found:
            recipes['noctis:' + f.relative_to(DATA / 'recipe').with_suffix('').as_posix()] = sorted(set(found))
        elif r['type'] != 'minecraft:smithing_trim':
            sys.exit(f'{f}: no ingredient this tool understands')
    uses = collections.Counter(i for found in recipes.values() for i in found)
    groups = collections.defaultdict(list)
    for rid, found in recipes.items():
        key = min(found, key=lambda i: (not i.lstrip('#').startswith('noctis:'), i in COMMON, uses[i], i))
        groups[key].append(rid)
    files = {}
    for key, ids in groups.items():
        name = ('tag_' if key.startswith('#') else '') + key.lstrip('#').replace(':', '_').replace('/', '_')
        files[name + '.json'] = json.dumps({
            'parent': 'minecraft:recipes/root',
            'criteria': {'has': {'trigger': 'minecraft:inventory_changed', 'conditions': {'items': [{'items': key}]}}},
            'requirements': [['has']],
            'rewards': {'recipes': sorted(ids)},
        }, indent=2) + '\n'
    return files, len(recipes)


def main():
    files, total = build()
    have = {p.name: p.read_text(encoding='utf-8') for p in OUT.glob('*.json')}
    if '--check' in sys.argv:
        assert have == files, 'recipe unlocks are out of date: run python tools/recipe_unlocks.py'
        print(f'recipe unlocks: {total} recipes in {len(files)} advancements')
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for name in set(have) - set(files):
        (OUT / name).unlink()
    for name, text in files.items():
        (OUT / name).write_text(text, encoding='utf-8', newline='\n')
    print(f'{total} recipes in {len(files)} advancements under {OUT}')


if __name__ == '__main__':
    main()
