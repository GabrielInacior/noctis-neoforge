"""Bring a structure you built in the game into the mod.

Build it in a creative world, save it with a Structure Block (mode Save, a name such as `mything`, up to 48 x 48 x 48 blocks),
and take the file from  <world>/generated/minecraft/structures/mything.nbt  (the namespace is whatever you typed before the colon).
Then:

    python tools/import_structure.py path/to/mything.nbt mything --biomes "#minecraft:is_forest" --spacing 40 --separation 20
    python tools/import_structure.py path/to/mything.nbt mything --check          # only report, write nothing

What it does, in order:
  1. reads the file (gzip NBT) and refuses what the game would refuse (size, no blocks, broken palette);
  2. closes the panes and bars (tools/pane_fix.py), because jigsaw pieces keep the connection flags written in the file;
  3. reports what is inside: blocks that are not in the game, chests and spawners with no loot table or no mob, barrels,
     signs, lecterns and other containers that will be empty, and entities;
  4. writes src/main/resources/data/noctis/structure/<id>.nbt (use --force to replace an existing one);
  5. unless --no-register: writes the jigsaw structure, the template pool and a structure set of its own (worldgen/...), so the
     structure generates in the given biomes with the given spacing (in chunks), at the same rarity rules as the rest of the mod.

Not done for you: the structure's name in the Guide, loot tables (put `LootTable` in a chest with the loot table command or a data
pack), and the dimension. The registration is for the Overworld surface; a structure for the Nether, the End, Gehena or the Limiar
needs its biome list and, if it is underground, its start height written by hand (copy a neighbour in worldgen/structure).
After importing, run: python tools/check.py   and a GameTest run, then look at it with the preview client.
"""
import argparse
import gzip
import io
import json
import re
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nbtlib as nb  # noqa: E402

import pane_fix  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'src/main/resources/data/noctis'
STRUCT = DATA / 'structure'
WG = DATA / 'worldgen'
JIGSAW_LIMIT = 128   # a jigsaw piece may not be larger than this in any direction
BLOCK_LIMIT = 48     # the Structure Block of the game cannot save more than this

HOLDERS = ('chest', 'trapped_chest', 'barrel', 'shulker_box', 'hopper', 'dispenser', 'dropper', 'furnace', 'blast_furnace', 'smoker', 'brewing_stand')


def load(path):
    raw = Path(path).read_bytes()
    try:
        raw = gzip.decompress(raw)
    except (OSError, zlib.error):
        pass   # already plain NBT
    return nb.File.parse(io.BytesIO(raw))


def known_block_ids():
    """Every block id the mod registers, from the blockstate files, plus vanilla ids read from the patched jar if present."""
    ids = {p.stem for p in (ROOT / 'src/main/resources/assets/noctis/blockstates').glob('*.json')}
    return ids


def report(f, name):
    pal = f['palette']
    names = [str(c['Name']) for c in pal]
    counts = {}
    for b in f['blocks']:
        n = names[int(b['state'])]
        counts[n] = counts.get(n, 0) + 1
    mine = known_block_ids()
    unknown = sorted(n for n in counts if n.startswith('noctis:') and n.split(':')[1] not in mine)
    print(f'{name}: {sum(counts.values())} blocks, {len(counts)} kinds, size {[int(v) for v in f["size"]]}')
    if unknown:
        print('  NOT IN THE GAME (will place nothing):', ', '.join(unknown))
    empty = {}
    spawners = no_mob = 0
    for b in f['blocks']:
        n = names[int(b['state'])].split(':')[-1]
        tag = b.get('nbt')
        if n == 'spawner':
            spawners += 1
            if not tag or 'SpawnData' not in tag:
                no_mob += 1
        if n in HOLDERS or n in ('lectern',):
            has = bool(tag) and ('LootTable' in tag or ('Items' in tag and len(tag['Items'])))
            if not has:
                empty[n] = empty.get(n, 0) + 1
    if spawners:
        print(f'  spawners: {spawners}' + (f' ({no_mob} without a mob set: they will spawn pigs)' if no_mob else ''))
    if empty:
        print('  containers with no items and no loot table:', ', '.join(f'{k} x{v}' for k, v in sorted(empty.items())))
    ents = len(f.get('entities', []))
    if ents:
        print(f'  entities saved: {ents}')
    vanilla = sorted(n for n in counts if n in ('minecraft:structure_void', 'minecraft:jigsaw', 'minecraft:structure_block'))
    if vanilla:
        print('  technical blocks inside:', ', '.join(vanilla))


def validate(f, name):
    for key in ('size', 'palette', 'blocks'):
        if key not in f:
            raise SystemExit(f'{name}: not a structure file (no "{key}")')
    size = [int(v) for v in f['size']]
    if not f['blocks']:
        raise SystemExit(f'{name}: no blocks')
    if max(size) > JIGSAW_LIMIT:
        raise SystemExit(f'{name}: {size} is larger than the {JIGSAW_LIMIT} blocks a jigsaw piece may have; split it into pieces')
    if max(size) > BLOCK_LIMIT:
        print(f'  note: {size} is more than a Structure Block can save by hand ({BLOCK_LIMIT}); fine for a file made some other way')
    n = len(f['palette'])
    bad = [int(b['state']) for b in f['blocks'] if int(b['state']) >= n]
    if bad:
        raise SystemExit(f'{name}: {len(bad)} blocks point outside the palette')


def write_nbt(f, path):
    buf = io.BytesIO()
    f.write(buf)
    path.write_bytes(gzip.compress(buf.getvalue(), mtime=0))


def register(sid, biomes, spacing, separation, sink, step):
    if biomes.startswith('#'):
        biome_value = biomes
    else:
        biome_value = [b if ':' in b else 'minecraft:' + b for b in biomes.split(',') if b]
    structure = {
        'type': 'minecraft:jigsaw',
        'biomes': biome_value,
        'max_distance_from_center': 80,
        'project_start_to_heightmap': 'WORLD_SURFACE_WG',
        'size': 1,
        'spawn_overrides': {},
        'start_height': {'absolute': -sink},
        'start_pool': f'noctis:{sid}',
        'step': step,
        'terrain_adaptation': 'beard_box',
        'use_expansion_hack': False,
    }
    pool = {
        'name': f'noctis:{sid}',
        'fallback': 'minecraft:empty',
        'elements': [{'weight': 1, 'element': {'element_type': 'minecraft:single_pool_element', 'location': f'noctis:{sid}',
                                              'processors': 'minecraft:empty', 'projection': 'rigid'}}],
    }
    salt = zlib.crc32(sid.encode()) & 0x7fffff
    sset = {
        'structures': [{'structure': f'noctis:{sid}', 'weight': 1}],
        'placement': {'type': 'noctis:spread', 'spacing': spacing, 'separation': separation, 'salt': salt,
                      'exclusion_zone': {'other_set': 'noctis:citadels', 'chunk_count': 5},
                      'exclusions': [{'other_set': 'noctis:dominions', 'chunk_count': 12}]},
    }
    for sub, doc in (('structure', structure), ('template_pool', pool), ('structure_set', sset)):
        out = WG / sub / f'{sid}.json'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, indent=2) + '\n', encoding='utf-8')
        print('  wrote', out.relative_to(ROOT))


def main():
    ap = argparse.ArgumentParser(description='Import a Structure Block save into the mod.')
    ap.add_argument('file')
    ap.add_argument('id', help='lowercase id, letters, digits and underscores')
    ap.add_argument('--biomes', default='#minecraft:is_overworld', help='comma list of biome ids, or one #tag (default: any Overworld biome)')
    ap.add_argument('--spacing', type=int, default=48, help='average distance between two of them, in chunks (default 48)')
    ap.add_argument('--separation', type=int, default=24, help='minimum distance, in chunks, smaller than spacing (default 24)')
    ap.add_argument('--sink', type=int, default=1, help='layers of the structure that go below the ground (default 1)')
    ap.add_argument('--step', default='surface_structures', choices=['surface_structures', 'underground_structures'])
    ap.add_argument('--force', action='store_true', help='replace an existing structure file')
    ap.add_argument('--no-register', action='store_true', help='only write the template, no worldgen files')
    ap.add_argument('--check', action='store_true', help='report only, write nothing')
    a = ap.parse_args()
    if not re.fullmatch(r'[a-z][a-z0-9_]*', a.id):
        raise SystemExit('the id must be lowercase letters, digits and underscores')
    if a.separation >= a.spacing:
        raise SystemExit('separation must be smaller than spacing')
    f = load(a.file)
    validate(f, a.id)
    report(f, a.id)
    if a.check:
        return
    out = STRUCT / f'{a.id}.nbt'
    if out.exists() and not a.force:
        raise SystemExit(f'{out.relative_to(ROOT)} exists; pass --force to replace it')
    write_nbt(f, out)
    total, changed = pane_fix.fix(out)
    print(f'  wrote {out.relative_to(ROOT)}; panes and bars closed: {changed} of {total}')
    if not a.no_register:
        register(a.id, a.biomes, a.spacing, a.separation, a.sink, a.step)
    print('Next: python tools/check.py, then the GameTest, then look at it with the preview client.')


if __name__ == '__main__':
    main()
