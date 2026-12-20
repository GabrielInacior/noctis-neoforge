"""Story carriers per large building before and after the book pass (phase 7), in the units of tools/structure_benchmark.py.

    python tools/book_benchmark.py [--root <structure folder of another tree>] [--md]

One row per structure of the large-building list. A single template is measured alone. A dungeon-engine building is measured as one placement: the base tiles (`dungeons/<id>/t*.nbt`)
and the start file `<id>.nbt`, summed (the variants are alternatives of the same tile). Columns: indoor cells; signs; lecterns; bookshelves and chiseled bookshelves (`carriers` are
lecterns plus shelves: tools/emptiness.BOOKS, signs are not counted); carriers per 1000 indoor cells; and for comparison the carriers the OLD metric counted (signs included).
The honest reading is in docs/STRUCTURE_BENCHMARK.md: the new metric says what a player can READ; signs are reported apart.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import structure_benchmark as SB  # noqa: E402

ROOT = HERE.parent / 'src/main/resources/data/noctis/structure'
LARGE = ('ember_bastion ashen_warren bloodmaw_camp dawn_bastion dawn_chapel frost_longhouse gunwarden_watchtower ivory_keep lantern_hospice lilin_spire nightblade_hideout vigil_chapel '
         'winter_lodge winter_moot thornhide_grove vesper_manor vharn_citadel seraph_gate sunken_cathedral blood_cathedral cinder_palace penitent_monastery thorn_court '
         'plague_asylum blood_citadel black_cathedral crimson_castle gallows_fort werewolf_den').split()


def files_of(root, sid):
    dd = root / 'dungeons' / sid
    if not dd.is_dir():
        return [root / (sid + '.nbt')]
    return sorted(dd.glob('t*.nbt')) + [root / (sid + '.nbt')]


def measure(root, sid):
    rs = [SB.measure_file(p) for p in files_of(root, sid)]
    return {k: sum(r[k] for r in rs) for k in ('indoor', 'books', 'signs', 'lects', 'furn')}


def main():
    root = Path(sys.argv[sys.argv.index('--root') + 1]) if '--root' in sys.argv else ROOT
    rows = {sid: measure(root, sid) for sid in LARGE if (root / (sid + '.nbt')).is_file()}
    print(f"{'structure':22s} {'indoor':>7s} {'signs':>6s} {'lectrn':>6s} {'carriers':>8s} {'car/1000':>8s} {'old metric':>10s}")
    for sid, r in rows.items():
        n = max(r['indoor'], 1) / 1000
        print(f"{sid:22s} {r['indoor']:7d} {r['signs']:6d} {r['lects']:6d} {r['books']:8d} {r['books'] / n:8.1f} {(r['books'] + r['signs']) / n:10.1f}")
    tot = {k: sum(r[k] for r in rows.values()) for k in ('indoor', 'books', 'signs', 'lects')}
    n = tot['indoor'] / 1000
    print(f"{'ALL (' + str(len(rows)) + ')':22s} {tot['indoor']:7d} {tot['signs']:6d} {tot['lects']:6d} {tot['books']:8d} {tot['books'] / n:8.1f} {(tot['books'] + tot['signs']) / n:10.1f}")


if __name__ == '__main__':
    main()
