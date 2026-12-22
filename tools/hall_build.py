"""The Hall of Oaths: deterministic generator of the whole dimension (docs/HALL.md).

    python tools/hall_build.py            build, check (walk, floating, support), write templates and plan.json
    python tools/hall_build.py --render   also write top views to run/hall/

Writes data/noctis/structure/hall/*.nbt and data/noctis/hall/plan.json. The Java side (HallPlan, HallBuilder, HallLife)
reads only those files: every altar, particle, sound, resident and lore lectern comes from here.
"""
import json
import math
import sys
from collections import Counter

import hall_lib as L
from hall_lib import World, Room, h, pick, noise
import hall_core
import hall_vamp
import hall_wolf
import hall_hunt

DOMAINS = {'vesper': hall_vamp.vesper, 'strigoi': hall_vamp.strigoi, 'lilin': hall_vamp.lilin, 'draugr': hall_vamp.draugr,
           'frost': hall_wolf.frost, 'moonhowl': hall_wolf.moonhowl, 'bloodmaw': hall_wolf.bloodmaw, 'thornhide': hall_wolf.thornhide,
           'bjorn': hall_wolf.bjorn,
           'dawn': hall_hunt.dawn, 'gunwarden': hall_hunt.gunwarden, 'arcanum': hall_hunt.arcanum, 'nightblade': hall_hunt.nightblade}


def build():
    w = World()
    plan = {'domains': {}, 'lecterns': []}
    hall_core.core(w, plan)
    for line, fn in DOMAINS.items():
        own = World()
        d = hall_core.Domain(line, hall_core.room(own, line))
        fn(d)
        shape(own, d)
        up = hall_core.HEIGHT[line]
        for (x, y, z), state in own.b.items():
            w.b[(x, y + up, z)] = state
        skirt(w, own, up)
        hall_core.threshold(w, line, hall_core.room(w, line))
        plan['domains'][line] = raised(d.plan(), up)
        for l in d.lecterns:
            l['pos'][1] += up
        plan['lecterns'] += d.lecterns
    hall_core.seal(w)
    for comp in L.floating(w):                       # sprigs of leaves left in the air where a corner was cut
        if all('leaves' in w.b[p] for p in comp):
            for p in comp:
                del w.b[p]
    for (x, y, z), state in list(w.b.items()):       # nothing that falls is left over a void
        if L.base(state) in ('sand', 'red_sand', 'gravel') and not w.has(x, y - 1, z):
            w.set(x, y - 1, z, 'deepslate')
    L.connect(w)
    return w, plan


def shape(own, d):
    """Cuts the corners off a domain: the side wall's own column is carried across each cut, so the new wall is of the same stuff."""
    r, depth = d.r, d.depth
    back, front = hall_core.CUTS[d.line]
    columns = {}
    for (x, y, z), state in own.b.items():
        dx, dz = x - r.ox, z - r.oz
        u, v = dx * r.f[0] + dz * r.f[1], dx * r.r[0] + dz * r.r[1]
        columns.setdefault((u, v), []).append((x, y, z, state))
    keep = {d.r.pos(*d.altar_at)[0::2].__str__()}
    moves = []
    for (u, v), cells in columns.items():
        a = abs(v)
        over = max(u + a - (depth + 15 - back), (a - u) - (15 - front) if front else -99)
        if abs(v) > 15 or u > depth + 2:
            moves.append(((u, v), None))
        elif over > 0 and str(list(r.xz(u, v))) not in keep:
            ref = (max(front + 1, min(u, depth - back - 1)), 15 if v > 0 else -15)
            moves.append(((u, v), ref if over <= 2 else None))
    source = {k: list(c) for k, c in columns.items()}
    for (u, v), ref in moves:
        for x, y, z, _ in source[(u, v)]:
            del own.b[(x, y, z)]
        if ref:
            x, z = r.xz(u, v)
            floor = [c for c in source[(u, v)] if c[1] <= 0]
            for _, y, _, state in floor:
                own.b[(x, y, z)] = state
            for _, y, _, state in source.get(ref, []):
                if y > 0:
                    own.b[(x, y, z)] = state


def skirt(w, own, up):
    """A raised domain stands on a plinth: its rim is carried down to the level of the galleries."""
    cols = {(x, z) for (x, y, z) in own.b if y <= 0}
    for x, z in cols:
        rim = any(n not in cols for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)))
        if up > 0 and (rim or (x % 6 == 0 and z % 6 == 0)):
            for y in range(0, up):
                if not w.has(x, y, z):
                    w.set(x, y, z, 'deepslate_bricks' if y % 3 else 'polished_blackstone_bricks')


def raised(p, up):
    for key in ('altar', 'manifest', 'door'):
        p[key][1] += up
    for key in ('emitters', 'sounds', 'approach', 'swear', 'dwellers'):
        for e in p[key]:
            e['at'][1] += up
    return p


def check(w, plan):
    errors = []
    spawn = tuple(plan['spawn'])
    seen = L.walk(w, (spawn[0], spawn[1], spawn[2]))

    def near(p, what, r=2):
        x, y, z = p
        if not any((x + dx, y + dy, z + dz) in seen for dx in range(-r, r + 1) for dz in range(-r, r + 1) for dy in (-1, 0, 1)
                   if abs(dx) + abs(dz) <= r):
            errors.append(f'unreachable: {what} at {p}')

    for line, d in plan['domains'].items():
        x, y, z = d['altar']
        fx, fz = d['front']
        if (x + fx, y, z + fz) not in seen and (x + fx, y - 1, z + fz) not in seen:
            errors.append(f'altar of {line} cannot be faced at {(x + fx, y, z + fz)}')
        if not w.get(x, y, z) or 'oath_altar' not in w.get(x, y, z):
            errors.append(f'altar of {line} was overwritten: {w.get(x, y, z)}')
    for l in plan['lecterns']:
        near(l['pos'], 'lectern ' + l['book'])
    near(plan['return'], 'return stone')
    for k, v in w.b.items():
        if L.is_fluid(v) and not w.has(k[0], k[1] - 1, k[2]):
            errors.append(f'fluid over air at {k}')
            break
    for comp in L.floating(w):
        errors.append(f'floating: {len(comp)} blocks near {comp[0]} {w.b[comp[0]]}')
    for line, d in plan['domains'].items():
        for r in d['dwellers']:
            if not (L.RES / f"assets/noctis/rigs/{r['rig']}.json").exists():
                errors.append(f"missing rig of {line}: {r['rig']}")
    sounds, particles = L.game_ids()
    own = set(json.loads((L.RES / 'assets/noctis/sounds.json').read_text(encoding='utf-8')))
    groups = [plan['core']] + list(plan['domains'].values())
    for g in groups:
        for e in [x for k in ('emitters', 'sounds', 'approach', 'swear') for x in g.get(k, [])]:
            p = e.get('p')
            if isinstance(p, str) and p and particles:
                p = p[6:].rsplit(':', 1)[0] if p.startswith('orbit:') else p
                if not p.startswith('dust:') and p not in particles:
                    errors.append(f'not a simple particle: {p}')
            sid = e.get('id')
            if sid and sounds and sid not in sounds and sid.removeprefix('noctis:') not in own:
                errors.append(f'unknown sound: {sid}')
    names = L.vanilla_states()
    if names:
        bad = sorted({L.base(s) for s in set(w.b.values()) if s.startswith('minecraft:') and L.base(s) not in names})
        if bad:
            errors.append(f'unknown blocks: {bad}')
    return errors, seen


def main():
    w, plan = build()
    errors, seen = check(w, plan)
    if '--render' in sys.argv:
        out = L.ROOT / 'run/hall'
        out.mkdir(parents=True, exist_ok=True)
        L.render(w, out / 'top_roof.png')
        L.render(w, out / 'cut.png', cut=6, scale=5)
    lv = L.light(w)
    dark = [p for p in seen if lv.get(p, 0) < 1]
    for p in sorted(dark):                       # invisible fill lights where nothing reaches: no black pockets
        if lv.get(p, 0) < 1 and not any(abs(p[0] - q[0]) + abs(p[2] - q[2]) < 5 for q in plan.setdefault('_fill', [])):
            top = (p[0], p[1] + 2, p[2])
            if not w.has(*top):
                w.set(*top, 'light[level=8]')
                plan['_fill'].append(top)
    plan.pop('_fill', None)
    print(f'blocks {len(w.b)}, walkable cells {len(seen)}, dark walkable cells before fill {len(dark)}')
    pieces = L.export(w, L.RES / 'data/noctis/structure/hall')
    plan['pieces'] = [{'id': n, 'at': [x, y, z], 'blocks': c} for n, x, y, z, c in pieces]
    (L.RES / 'data/noctis/hall').mkdir(parents=True, exist_ok=True)
    (L.RES / 'data/noctis/hall/plan.json').write_text(json.dumps(plan, separators=(',', ':'), sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    print(f'{len(pieces)} templates, largest {max(c for *_, c in pieces)} blocks')
    if errors:
        print('\n'.join(errors[:40]))
        print(f'{len(errors)} problems')
        return 1
    print('hall checks passed: every altar, lectern and the return stone reachable, nothing floats')
    return 0


if __name__ == '__main__':
    sys.exit(main())
