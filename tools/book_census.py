"""Counts of signs, lecterns and bookshelves per structure (phase 7: before and after the book pass).

    python tools/book_census.py [--root <folder with the structure .nbt tree>] [--md]

For a single template the numbers are those of its file. For a dungeon-engine building (tiles under dungeons/<id>/) one placement is made of one file per tile, so the numbers
are the sum over the base tiles, with the start file `<id>.nbt` standing in for the centre tile (the same rule as tools/book_pass.units): `per placement`; the totals over every
variant file are printed in brackets. `volumes` counts lecterns whose page keys contain `.vol.`; `other` the lecterns of authored books. Default root: the working tree.
"""
import gzip
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sgrid  # noqa: E402

ROOT = HERE.parent / 'src/main/resources/data/noctis/structure'


def count(p):
    root = sgrid.parse(gzip.decompress(p.read_bytes()))
    pal = [c['Name'].split(':')[-1] for c in root['palette']]
    n = dict(signs=0, vol=0, other=0, shelf=0, chiseled=0)
    for b in root['blocks']:
        nm = pal[b['state']]
        if nm.endswith('_sign'):
            n['signs'] += 1
        elif nm == 'lectern':
            nb = b.get('nbt')
            if nb is not None and '.vol.' in repr(nb):
                n['vol'] += 1
            else:
                n['other'] += 1
        elif nm == 'bookshelf':
            n['shelf'] += 1
        elif nm == 'chiseled_bookshelf':
            n['chiseled'] += 1
    return n


def placement(root, sid):
    """(per placement, all files) for a structure id."""
    dd = root / 'dungeons' / sid
    start = root / (sid + '.nbt')
    if not dd.is_dir():
        c = count(start)
        return c, c
    tiles = {}
    for p in sorted(dd.glob('t*.nbt')):
        tiles[p.stem] = p
    variants = sorted((dd / 'v').glob('t*_v*.nbt')) if (dd / 'v').is_dir() else []
    centre = {re.sub(r'_v\d+$', '', p.stem) for p in variants} - set(tiles)
    files = list(tiles.values()) + [start]
    per = {k: 0 for k in ('signs', 'vol', 'other', 'shelf', 'chiseled')}
    use = list(tiles.values())
    if centre or sid in ('crimson_castle', 'gallows_fort', 'werewolf_den'):
        use.append(start)
    for p in use:
        for k, v in count(p).items():
            per[k] += v
    tot = {k: 0 for k in per}
    for p in files + variants:
        for k, v in count(p).items():
            tot[k] += v
    return per, tot


def main():
    root = Path(sys.argv[sys.argv.index('--root') + 1]) if '--root' in sys.argv else ROOT
    ids = [p.stem for p in sorted(root.glob('*.nbt'))]
    out = []
    for sid in ids:
        per, tot = placement(root, sid)
        if per['signs'] or per['vol'] or per['other'] or per['shelf']:
            out.append((sid, per, tot))
    print(f"{'structure':24s} {'signs':>6s} {'vol':>4s} {'other':>5s} {'shelf':>5s} {'chisl':>5s}   [all files: signs, volume lecterns]")
    for sid, per, tot in out:
        print(f"{sid:24s} {per['signs']:6d} {per['vol']:4d} {per['other']:5d} {per['shelf']:5d} {per['chiseled']:5d}   [{tot['signs']}, {tot['vol']}]")
    print('total', sum(p['signs'] for _, p, _ in out), 'signs,', sum(p['vol'] for _, p, _ in out), 'volume lecterns,', sum(p['other'] for _, p, _ in out), 'other lecterns')


if __name__ == '__main__':
    main()
