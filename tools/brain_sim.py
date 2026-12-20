"""Headless simulation of the living world (docs/FACTION_AI.md section 14).

Runs the real Java realm (economy, parties, diplomacy, sieges, director, gossip) on a synthetic world of nine factions for
N in-game days per seed, with no player and no bodies, and judges the invariants of a healthy world: no faction extinct or
dominant, wars that start and end, an economy that neither starves everyone nor hoards, a bounded number of events and a
bounded ledger, no NaN, a realm that survives a round trip through NBT. The same seed always gives the same history.

  python tools/brain_sim.py                      365 days, seeds 7,11,23  (about 2 minutes: one Gradle start plus 10 s a run)
  python tools/brain_sim.py --days 100 --seeds 1,2,3,4,5
  python tools/brain_sim.py --report             also write docs/data/brain_sim.json (the numbers quoted in FACTION_AI.md)

Needs JAVA_HOME to point at a JDK 25 (the project's own build requirement). Exit 1 when an invariant fails.
Never run it at the same time as another Gradle in the same worktree.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
NAMES = ['vesper', 'frostfang', 'dawn', 'thorns', 'pale', 'cinder', 'ashen', 'penitent', 'bjorn']


def run_java(days, seeds, out):
    gradle = root / ('gradlew.bat' if os.name == 'nt' else 'gradlew')
    cmd = [str(gradle), 'runGameTestServer', '--console=plain', '-PnoctisSimOnly', '-PnoctisSimDays=%d' % days,
           '-PnoctisSimSeed=%s' % ','.join(str(s) for s in seeds), '-PnoctisSimOut=%s' % out.as_posix()]
    env = dict(os.environ)
    if 'JAVA_HOME' not in env:
        sys.exit('brain_sim: set JAVA_HOME to a JDK 25')
    print('brain_sim: running', ' '.join(cmd[1:]), flush=True)
    p = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if not out.exists():
        print(p.stdout[-3000:])
        sys.exit('brain_sim: the game test server wrote no report (exit %d)' % p.returncode)
    return p.stdout


def judge(run, days):
    """The same bounds the Java side checks, read again from the numbers, plus the ones that need several seeds."""
    bad = []
    c = run['counts']
    end = run['settlements_end']
    start = run['settlements_start']
    for f in range(9):
        if start[f] and not end[f]:
            bad.append('%s is extinct' % NAMES[f])
    total = sum(end)
    for f in range(9):
        if total and end[f] > 0.6 * total:
            bad.append('%s holds %d of %d settlements' % (NAMES[f], end[f], total))
        if run['food_short'][f] > 0.45:
            bad.append('%s lacked food on %.0f%% of the days' % (NAMES[f], 100 * run['food_short'][f]))
    if days >= 100:
        if c['wars'] < 3:
            bad.append('only %d wars' % c['wars'])
        if c['peaces'] < max(1, c['wars'] - 8):
            bad.append('wars start but do not end: %d against %d' % (c['wars'], c['peaces']))
        if c['sieges'] < 1:
            bad.append('no siege in %d days' % days)
        if c['trades'] < 1:
            bad.append('no trade caravan in %d days' % days)
    if days >= 30 and not 0.5 <= run['events_per_day'] <= 12:
        bad.append('events per day %.2f' % run['events_per_day'])
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', type=int, default=365)
    ap.add_argument('--seeds', default='7,11,23')
    ap.add_argument('--out', default=str(root / 'build/brain_sim/report.json'))
    ap.add_argument('--report', action='store_true')
    ap.add_argument('--no-run', action='store_true', help='read an existing report instead of running the game test server')
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in a.seeds.split(',')]
    if not a.no_run:
        if out.exists():
            out.unlink()
        run_java(a.days, seeds, out)
    data = json.loads(out.read_text(encoding='utf-8'))
    failed = 0
    print('\n%-6s %-9s %-26s %-9s %-10s %-9s %s' % ('seed', 'wars/peace', 'sieges/falls/incidents', 'treaties', 'events/day', 'trades', 'caravans home/lost/raided'))
    for run in data['runs']:
        c = run['counts']
        print('%-6d %3d/%-5d %9d/%d/%-12d %-9d %-10.2f %-9d %d/%d/%d' % (run['seed'], c['wars'], c['peaces'], c['sieges'], c['falls'], c['incidents'], c['treaties'], run['events_per_day'], c['trades'],
              c['caravans_home'], c['caravans_lost'], c['caravans_raided']))
    print('\nsettlements start -> end')
    print('%-6s %s' % ('seed', ' '.join('%-9s' % n for n in NAMES)))
    for run in data['runs']:
        print('%-6d %s' % (run['seed'], ' '.join('%-9s' % ('%d->%d' % (s, e)) for s, e in zip(run['settlements_start'], run['settlements_end']))))
    print('\ndays short of food, percent')
    for run in data['runs']:
        print('%-6d %s' % (run['seed'], ' '.join('%-9d' % round(100 * x) for x in run['food_short'])))
    print('\ncost, ms per tick (economy parties diplomacy director gossip)')
    for run in data['runs']:
        k = run['cost_ms_per_tick']
        print('%-6d %s  total %.5f' % (run['seed'], ' '.join('%.5f' % k[n] for n in ('economy', 'parties', 'diplomacy', 'director', 'gossip')), sum(k.values())))
    for run in data['runs']:
        problems = run['failures'] + judge(run, run['days'])
        for p in dict.fromkeys(problems):
            print('FAILED seed %d: %s' % (run['seed'], p))
            failed += 1
    same = [r['chronicle_hash'] for r in data['runs']]
    if len(set(same)) != len(same):
        print('FAILED: two seeds produced the same chronicle')
        failed += 1
    if a.report:
        dest = root / 'docs/data/brain_sim.json'
        dest.parent.mkdir(parents=True, exist_ok=True)
        keep = [{k: v for k, v in r.items() if k not in ('lines',)} for r in data['runs']]
        dest.write_text(json.dumps({'days': a.days, 'runs': keep}, indent=1) + '\n', encoding='utf-8')
        print('wrote', dest.relative_to(root))
    print('\nbrain_sim: %s' % ('OK, every invariant held' if not failed else '%d invariants broken' % failed))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
