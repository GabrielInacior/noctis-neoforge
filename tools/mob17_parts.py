"""Lists the boxes of a rig with bone, nth box of that bone, material and size: the addresses mob17 marks use.
    python tools/mob17_parts.py boss_maren [fiend_ghoul ...]   (builds the rig in memory, writes nothing)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bosses as B
import mob17_build as MB
import mob17_paint as P


def parts(name):
    fns = {f.__name__: f for g in MB.groups().values() for f in g}
    n = name.replace('boss_', '').replace('fiend_', '')
    r = fns[n]()
    P.install()
    P.SS[r.name] = 1
    r.save(write=False)
    cnt = {}
    out = []
    for sp in r.specs:
        k = cnt.get(sp['bone'], 0); cnt[sp['bone']] = k + 1
        out.append((sp['bone'], k, sp['mat'].name, sp['mat'].pat, '#' + (sp['mat'].base if isinstance(sp['mat'].base, str) else '%02x%02x%02x' % tuple(sp['mat'].base[:3])), sp['size'], 'deco' if sp['deco'] else ''))
    return r.name, out


if __name__ == '__main__':
    for n in sys.argv[1:]:
        nm, out = parts(n)
        print('==', nm)
        for o in out: print('  %-10s #%d %-8s %-8s %s %s %s' % o)
