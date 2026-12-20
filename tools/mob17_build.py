"""Mobs 17 build: rebuild creatures through the finer painter (tools/mob17_paint.py).

    python tools/mob17_build.py                           everything below (this is what generate.py runs)
    python tools/mob17_build.py bosses                    the 19 bosses on a 512 atlas
    python tools/mob17_build.py fiends [id ...]           the 72 fiends (1x)
    python tools/mob17_build.py guards|npcs|minions       (later commits)
    ... --out DIR       write bbmodel, PNG and glow under DIR instead of the repository (review without touching the assets)
    ... --ss N          override the supersampling of every selected rig (review knob)

Deterministic: two runs give identical files.  In generate.py it runs after tools/townsfolk.py (the generators that author the same rigs) and
before blockbench/export.py, which then re-exports the very same textures from the bbmodels this script wrote.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bosses as B
import mob17_paint as P


def groups():
    import fiends2_common as C
    import fiends2_thorns, fiends2_flesh, fiends2_spires, fiends2_cold, fiends2_kin, fiends2_undead, fiends2_hunters, fiends2_limiar
    g2 = [f for m in (fiends2_thorns, fiends2_flesh, fiends2_spires, fiends2_cold, fiends2_kin, fiends2_undead, fiends2_hunters, fiends2_limiar) for f in m.RIGS]
    return {'bosses': list(B.BOSSES), 'fiends': list(B.FIENDS) + g2, 'npcs': NPCS}


class _Named:
    """A builder with the name and the finishing step of a rig that does not come from bosses.BOSSES (townsfolk, minions)."""
    def __init__(self, name, make, finish):
        self.__name__, self.make, self.finish = name, make, finish

    def __call__(self):
        r = self.make()
        r.finish = self.finish
        return r


def _npcs():
    import townsfolk as TF
    out = []
    for n in TF.names_all():
        fid, role, var = TF.parse(n)
        if var and not (fid == 'bjorn' or n.startswith('npc_vesper_merchant')): continue   # the looks the repository ships; the other variants fall back to look 0
        out.append(_Named(n, (lambda fid=fid, role=role, var=var: TF.build(fid, role, var)), (lambda n=n: TF.export([n]))))
    return out


class _Lazy(list):
    def __iter__(self):
        if not len(self): self.extend(_npcs())
        return super().__iter__()


NPCS = _Lazy()


def main(argv):
    out = None
    ss = None
    if '--out' in argv:
        k = argv.index('--out')
        out = Path(argv[k + 1])
        del argv[k:k + 2]
    if '--ss' in argv:
        k = argv.index('--ss')
        ss = int(argv[k + 1])
        del argv[k:k + 2]
    which = argv[0] if argv else 'all'
    pick = set(argv[1:])
    if out:
        B.BB = out / 'blockbench'
        B.ASSETS = out / 'assets'
        import fiends2_common as C0
        C0.BB, C0.ASSETS = B.BB, B.ASSETS
        import townsfolk as TF0
        TF0.BB, TF0.ASSETS = B.BB, B.ASSETS
        (B.ASSETS / 'rigs').mkdir(parents=True, exist_ok=True)
        B.BB.mkdir(parents=True, exist_ok=True)
        (B.ASSETS / 'textures/entity').mkdir(parents=True, exist_ok=True)
    P.install()
    import mob17_marks_bosses
    import mob17_marks_fiends, mob17_marks_npcs
    G = groups()
    todo = [f for k in ('bosses', 'fiends', 'npcs') for f in G[k]] if which == 'all' else G[which]
    for fn in todo:
        n = fn.__name__
        if pick and n not in pick and ('fiend_' + n) not in pick and ('boss_' + n) not in pick and ('npc_' + n) not in pick: continue
        r = fn()
        if r.name.startswith('boss_'): P.SS[r.name] = 2
        if ss: P.SS[r.name] = ss
        r.save()
        if hasattr(r, 'finish'): r.finish()
        else:
            import fiends2_common as C1
            C1.export_rig(r.name)   # atlas layout can change when a marked box needs its own UV: the rig JSON follows the bbmodel


if __name__ == '__main__':
    main(sys.argv[1:])
