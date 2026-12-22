"""Real-worldgen probe: how every structure sits in generated terrain (docs/TOOLS.md, src/probe/java/br/noctis/GroundProbe.java).

The lints read templates; this starts a dedicated server with real generators, finds instances of every noctis structure in every
dimension, generates them and measures the blocks. One server per seed, run directory run-probe/ (thrown away each time).

    python tools/ground_probe.py run --seeds 26012026,777 --per 2 --out build/probe/before     # needs JAVA_HOME; about 1 s per chunk-heavy instance
    python tools/ground_probe.py table build/probe/before                                      # per-structure table (markdown)
    python tools/ground_probe.py table build/probe/after --before build/probe/before           # before / after
    python tools/ground_probe.py run --ids gallows_fort,capela --seeds 5 --out build/probe/one

Columns: n instances; float% base columns (lowest template block at floor level or under it) with nothing solid right below, and the
deepest such gap; water% of those gaps that are water or lava; in% template air under a roof filled by terrain; open% the same without
a roof; tree template air holding tree trunks, leaves or liquid; bury% / perch% footprint edge where the ground outside is 3 or more above / below
the floor, with the worst height; tiles missing jigsaw pieces; reach containers a walker coming from outside gets to (breaking and
building nothing: designed secrets stay unreached); floor% of the template's standing spots the same walker gets to; overlap other
structures sharing blocks; lamp hanging lanterns at head height.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / 'run-probe'
PROPS = ['online-mode=false', 'view-distance=4', 'simulation-distance=4', 'spawn-protection=0', 'max-tick-time=-1', 'max-players=1',
         'server-port=25599', 'pause-when-empty-seconds=0', 'spawn-monsters=false']


def run(a):
    out = (ROOT / a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for seed in a.seeds.split(','):
        shutil.rmtree(RUN / 'world', ignore_errors=True)
        RUN.mkdir(exist_ok=True)
        (RUN / 'server.properties').write_text('\n'.join(PROPS + [f'level-seed={seed}']) + '\n')
        target = out / f'seed_{seed}.jsonl'
        cmd = [str(ROOT / ('gradlew.bat' if os.name == 'nt' else 'gradlew')), 'runServer', '--console=plain', f'-PnoctisProbe={target.as_posix()}',
               f'-PnoctisProbePer={a.per}', f'-PnoctisProbeRadius={a.radius}']
        if a.locate:
            cmd.append('-PnoctisProbeLocate')
        if a.ids:
            cmd.append(f'-PnoctisProbeIds={a.ids}')
        log = out / f'seed_{seed}.log'
        with log.open('w', encoding='utf-8', errors='replace') as f:
            code = subprocess.run(cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode
        done = 'NOCTIS PROBE DONE' in log.read_text(encoding='utf-8', errors='replace')
        print(f'seed {seed}: exit {code}, {"complete" if done else "INCOMPLETE"}, log {log}')
        if not done:
            sys.exit(1)
    shutil.rmtree(RUN / 'world', ignore_errors=True)


def load(folder):
    rows, located = {}, {}
    for f in sorted(Path(folder).glob('*.jsonl')):
        for line in f.read_text(encoding='utf-8').splitlines():
            r = json.loads(line)
            if r['kind'] == 'instance':
                rows.setdefault(r['id'], []).append(r)
            elif r['kind'] == 'located':
                located.setdefault(r['id'], []).append(r)
    return rows, located


def pct(a, b):
    return 100.0 * a / b if b else 0.0


def summary(v):
    s = lambda k: sum(r[k] for r in v)
    return dict(n=len(v), dim=v[0]['dim'],
                float_=pct(s('floating'), s('base')), gap=max(r['maxGap'] for r in v),
                water=pct(s('fWater') + s('fLava'), s('floating')), tree=s('fTree'), void=s('fVoid'),
                in_=pct(s('inTerrainRoofed'), s('roofed')), open_=pct(s('inTerrain') - s('inTerrainRoofed'), s('air') - s('roofed')),
                plant=sum(r.get('inTree', 0) + r['inFluid'] for r in v), bury=pct(s('buried'), s('ring')), burym=max(r['buryMax'] for r in v),
                perch=pct(s('perched'), s('ring')), perchm=max(r['dropMax'] for r in v),
                tiles=max(len(r.get('missing', [])) for r in v),
                reach=(s('chestsReached'), s('chests')), floor=pct(s('floorsReached'), s('floors')),
                overlap=sorted({o for r in v for o in r['overlap']}), lamp=s('lampHead'))


COLS = 'structure | dim | n | float% (gap) | water% | in% | open% | tree | bury% (max) | perch% (max) | tiles | reach | floor% | overlap | lamp'


def cells(x):
    return [str(x['n']), f"{x['float_']:.1f} ({x['gap']})", f"{x['water']:.0f}", f"{x['in_']:.1f}", f"{x['open_']:.1f}", str(x['plant']),
            f"{x['bury']:.0f} ({x['burym']})", f"{x['perch']:.0f} ({x['perchm']})", str(x['tiles']), f"{x['reach'][0]}/{x['reach'][1]}",
            f"{x['floor']:.0f}", ','.join(x['overlap']) or '-', str(x['lamp'])]


def table(a):
    rows, located = load(a.folder)
    before = load(a.before)[0] if a.before else {}
    print('| ' + COLS + ' |')
    print('|' + '---|' * (COLS.count('|') + 1))
    for sid in sorted(set(rows) | set(located), key=lambda s: ((rows.get(s) or located.get(s))[0]['dim'], s)):
        if sid not in rows:
            print(f"| {sid} | {located[sid][0]['dim']} | 0 (not generated) |" + ' |' * (COLS.count('|') - 2))
            continue
        x = summary(rows[sid])
        c = cells(x)
        if sid in before:
            c = [o if o == n else f'{o} -> {n}' for o, n in zip(cells(summary(before[sid])), c)]
        print('| ' + ' | '.join([sid, x['dim']] + c) + ' |')


def worst(a):
    """Instances to look at: per structure the one with the most trouble (chunk, dimension, seed) as JSON."""
    rows, _ = load(a.folder)
    for sid, v in sorted(rows.items()):
        r = max(v, key=lambda r: r['floating'] + r['inTerrainRoofed'] + 5 * r['perched'] + 5 * r['buried'])
        print(json.dumps({k: r[k] for k in ('id', 'dim', 'seed', 'chunk', 'box', 'floor')}))


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--seeds', default='26012026')
    r.add_argument('--per', type=int, default=2)
    r.add_argument('--radius', type=int, default=900)
    r.add_argument('--ids', default='')
    r.add_argument('--locate', action='store_true', help='only find each structure (the "located" lines, with the distance of the first one)')
    r.add_argument('--out', default='build/probe/run')
    t = sub.add_parser('table')
    t.add_argument('folder')
    t.add_argument('--before')
    w = sub.add_parser('worst')
    w.add_argument('folder')
    a = p.parse_args()
    {'run': run, 'table': table, 'worst': worst}[a.cmd](a)


if __name__ == '__main__':
    main()
