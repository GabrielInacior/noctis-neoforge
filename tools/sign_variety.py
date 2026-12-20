"""Variety pass: the repeated signs of a finished template are swapped for unused notices of the same theme (in place, no block moves).

    python tools/sign_variety.py blood_citadel plague_asylum

The dungeon engine (dungeon_rich.wall_notes) hangs notices from `LORE.notes[theme]`; a large building with a small pool shows the same sign many times. With the pool grown
(tools/lore_phase6d.py, `lore_phase6.extend`), this pass walks the signs of the template in a fixed random order and, wherever a text is used more often than another text
of the same theme, replaces the repeat by the least used one. Only signs whose first line is one of the profile's own keys (`noctis.misc.<id>.sign.<sign id>.<n>`) and whose
sign id is listed in a theme are touched. Idempotent: a second run finds nothing to swap. Run after tools/regen_structure.sh for the same structure.
"""
import importlib
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gore_dressing as GD  # noqa: E402
import nbtlib as nb  # noqa: E402
from nbtlib import Compound, String, List  # noqa: E402

STRUCT = HERE.parent / 'src/main/resources/data/noctis/structure'


def apply(sid, quiet=False):
    if sid == 'crimson_castle':                                      # the castle's lore is a module of functions, not a Lore object
        import castle_lore as CL

        class lore:
            prefix, notes = CL.PREFIX, CL.notes
            sign_keys = staticmethod(CL.sign_keys)
    else:
        lore = importlib.import_module('rich_' + sid).LORE
    head = lore.prefix + 'sign.'
    theme_of = {}
    for t, ids in lore.notes.items():
        for i in ids:
            theme_of.setdefault(i, t)
    path = STRUCT / (sid + '.nbt')
    f = nb.load(path)
    signs = []
    for b in f['blocks']:
        n = b.get('nbt')
        if n is None or str(n.get('id', '')) not in ('minecraft:sign', 'minecraft:hanging_sign'):
            continue
        ms = n['front_text']['messages']
        k = str(ms[0].get('translate', ''))
        if not k.startswith(head):
            continue
        ident = k[len(head):].rsplit('.', 1)[0]
        if ident in theme_of:
            signs.append((b, ident))
    use = Counter(i for _, i in signs)
    rng = random.Random(sum(map(ord, sid)) + 6)
    order = list(range(len(signs)))
    rng.shuffle(order)
    swapped = 0
    for idx in order:
        b, ident = signs[idx]
        if use[ident] <= 1:
            continue
        pool = lore.notes[theme_of[ident]]
        low = min(use[c] for c in pool)
        if low + 1 >= use[ident]:
            continue
        cand = rng.choice([c for c in pool if use[c] == low])
        use[ident] -= 1
        use[cand] += 1
        keys = lore.sign_keys(cand)
        msgs = [Compound(translate=String(k)) for k in keys] + [Compound(text=String('')) for _ in range(4 - len(keys))]
        b['nbt']['front_text']['messages'] = List[Compound](msgs[:4])
        signs[idx] = (b, cand)
        swapped += 1
    GD.save(f, path)
    distinct = len([c for c, v in use.items() if v])
    if not quiet:
        print(f'{sid:22s} {len(signs)} signs, {swapped} swapped, {distinct} distinct texts, most repeated {max(use.values())}x')
    return swapped


if __name__ == '__main__':
    for a in sys.argv[1:]:
        apply(a)
