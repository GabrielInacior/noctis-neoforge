"""Prints the tables of docs/PERFORMANCE.md from what the cost harness wrote, and checks the budgets.

The harness is src/gametest/java/br/noctis/PerfTest.java; it is off unless a -PnoctisPerf switch is given:

    ./gradlew.bat runGameTestServer -PnoctisPerf=live  -PnoctisPerfOut=build/perf/live.json  -PnoctisXmx=3G
    ./gradlew.bat runGameTestServer -PnoctisPerf=scale -PnoctisPerfOut=build/perf/scale.json -PnoctisXmx=4G
    ./gradlew.bat runGameTestServer -PnoctisPerf=gen   -PnoctisPerfOut=build/perf/gen.json   -PnoctisPerfRadius=100 -PnoctisPerfStructures=black_cathedral,vesper_city

Usage (no Minecraft needed for any of it):

    python tools/perf_report.py live  build/perf/live.json [--vs build/perf/live_base.json]
    python tools/perf_report.py scale build/perf/scale.json
    python tools/perf_report.py gen   build/perf/gen.json [--vs build/perf/gen_base.json]
    python tools/perf_report.py net   build/perf/live.json [--vs base.json]
    python tools/perf_report.py sizes [path to noctis jar]
    python tools/perf_report.py budget build/perf/live.json [build/perf/scale.json]    # exit 1 when a budget is broken

A machine note belongs with every table: the numbers move 30 percent between runs on a busy machine, so compare ratios and repeat before believing a change.
"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Budgets, in milliseconds of the server thread per tick unless the name says otherwise. They are the reference scenario of the live harness
# (30 players, 240 vanilla mobs, 200 residents, 20 guards, 48 parties, 40 Nemeses with 8 bodies) and are set about 2x above what was measured.
LIVE_BUDGETS = {
    'mod listeners p95 (ms/tick)': ('modListenersMs', 'p95', 5.0),
    'mod listeners mean (ms/tick)': ('modListenersMs', 'mean', 2.0),
}
SYSTEM_BUDGETS = {  # (system, stat): ms
    ('Noctis.tick', 'p95'): 1.5, ('Might.tick', 'p95'): 1.5, ('Spellcraft.tick', 'p95'): 2.0, ('NemesisNet.plates', 'p95'): 1.5,
    ('NemesisBody.onTick', 'p95'): 1.5, ('WorldBrain.onTick', 'p95'): 1.0, ('AtlasServer.tick', 'p95'): 0.5,
}
SCALE_BUDGETS = {
    'nemesis daily tick p95 (ms)': 3.0, 'nemesis check p95 (ms)': 0.05, 'brain influence cycle p95 at 512 settlements (ms)': 4.0,
    'realm economy cycle p95 at 512 settlements (ms)': 6.0, 'realm diplomacy cycle p95 at 512 settlements (ms)': 4.0,
}
NET_BUDGET_BYTES_PER_PLAYER_MINUTE = 20000     # all Noctis payloads together, in any phase


def load(p):
    return json.loads(Path(p).read_text(encoding='utf8'))


def arrow(a, b, digits=2):
    if a in (None, 0) or b is None:
        return ''
    return f'  ({b / a:.2f}x)'


def table(rows, head):
    w = [max(len(str(r[i])) for r in [head] + rows) for i in range(len(head))]
    print('| ' + ' | '.join(str(h).ljust(w[i]) for i, h in enumerate(head)) + ' |')
    print('|' + '|'.join('-' * (w[i] + 2) for i in range(len(head))) + '|')
    for r in rows:
        print('| ' + ' | '.join(str(c).ljust(w[i]) for i, c in enumerate(r)) + ' |')


def live(d, base=None):
    print(f"Java {d.get('javaVersion')}, heap {d.get('maxHeapMb')} MB, {d.get('players')} players, {d.get('vanillaMobs')} vanilla mobs, {d.get('noctisPopulation')}")
    rows = []
    for i, ph in enumerate(d['live']):
        b = base['live'][i] if base and i < len(base['live']) else None
        t, m = ph['tickMs'], ph['modListenersMs']
        rows.append([ph['phase'], f"{t['mean']} / {t['p95']} / {t['max']}", f"{m['mean']} / {m['p95']} / {m['max']}", f"{ph['allocKb']['mean']:.0f}"]
                    + ([f"{b['tickMs']['mean']} / {b['tickMs']['p95']}", f"{b['modListenersMs']['mean']} / {b['modListenersMs']['p95']}"] if b else []))
    table(rows, ['phase', 'server tick ms mean/p95/max', 'mod listeners ms mean/p95/max', 'alloc KB/tick'] + (['base tick mean/p95', 'base mod mean/p95'] if base else []))
    print()
    for i, ph in enumerate(d['live']):
        top = sorted(((k, v) for k, v in ph['systems'].items() if not k.startswith('>')), key=lambda kv: -kv[1]['mean'] * 1)[:8]
        print(f"{ph['phase']}: heaviest listeners (mean / p95 / max ms)")
        table([[k, v['mean'], v['p95'], v['max']] for k, v in top], ['system', 'mean', 'p95', 'max'])
        print()
    s = d.get('systems', {})
    if s:
        print('brain and residents:', json.dumps({k: v for k, v in s.items() if k != 'realmCycles'}))
        for k, v in s.get('realmCycles', {}).items():
            print(f'  realm {k}: {v}')


def net(d, base=None):
    rows = []
    for phase, ids in d['network'].items():
        ids = {k: v for k, v in ids.items() if isinstance(v, dict)}
        total = sum(v['bytesPerPlayerPerMinute'] for v in ids.values())
        bt = None
        if base and phase in base.get('network', {}):
            bt = sum(v['bytesPerPlayerPerMinute'] for v in base['network'][phase].values() if isinstance(v, dict))
        rows.append([phase, f'{total:.0f}'] + ([f'{bt:.0f}'] if bt is not None else []))
        for pid, v in sorted(ids.items(), key=lambda kv: -kv[1]['bytesPerPlayerPerMinute']):
            b = base['network'].get(phase, {}).get(pid) if base else None
            rows.append(['    ' + pid, f"{v['bytesPerPlayerPerMinute']:.0f}  ({v['packetsPerPlayerPerMinute']:.1f} pk, largest {v['largest']} B)"] + ([f"{b['bytesPerPlayerPerMinute']:.0f}" if b else '-'] if bt is not None else []))
    table(rows, ['phase / payload', 'bytes per player per minute'] + (['base'] if base else []))


def spread(s):
    return f"{s.get('meanMs')} / {s.get('p50Ms')} / {s.get('p95Ms')} / {s.get('maxMs')}"


def scale(d):
    sc = d['scale']
    if 'nemesis' in sc:
        print('Nemesis book (ms: mean / p50 / p95 / max)')
        table([[x['capPerFaction'], x['persons'], spread(x['dailyTick']), spread(x.get('dailyTickFullBook', {})), spread(x['check']), x['heapBytesPerPerson'], x['savedBytesCompressed'], x['pagesBytesLargest'], spread(x['pagesBuild'])]
               for x in sc['nemesis']['sizes']], ['cap/faction', 'persons', 'daily tick', 'daily tick, full book', 'check per tick', 'heap B/person', 'saved B', 'pages B (largest)', 'pages build'])
        print()
    if 'brain' in sc:
        print('World brain (ms: mean / p50 / p95 / max); influence runs every 100 ticks, economy and diplomacy every 1200')
        table([[x['settlements'], spread(x['cycles']['brain.influence']), spread(x['cycles']['economy']), spread(x['cycles']['diplomacy']), spread(x['cycles']['parties']), x['allocKbPerTick'], x['realmSavedBytes'], x['brainSavedBytes']]
               for x in sc['brain']['sizes']], ['settlements', 'influence', 'economy', 'diplomacy', 'parties', 'alloc KB/tick', 'realm saved B', 'brain saved B'])
        print()
    if 'growth' in sc:
        print('Saved data over 365 days (compressed NBT bytes)')
        table([[p['day'], p['realmBytes'], p['brainBytes'], p['nemesisBytes'], p['nemesisPersons'], p['nemesisChronicle'], p['realmChronicle']] for p in sc['growth']['points']],
              ['day', 'realm', 'brain', 'nemesis', 'persons', 'nemesis chronicle', 'realm chronicle'])
        print()
    if 'dimensions' in sc:
        print('Chunk generation per dimension, wall ms per chunk over 49 chunks with the worker threads busy (a throughput figure, not one thread)')
        stat = ['biomes', 'noise', 'surface', 'carvers', 'features', 'light']
        rows = []
        for l in sc['dimensions']['levels']:
            if 'msPerChunkTotal' in l:
                rows.append([l['dimension'], l['generator'], l['msPerChunkTotal']] + [l['msPerChunkByStatus'].get('minecraft:' + s) for s in stat])
        table(rows, ['dimension', 'generator', 'total'] + stat)


def gen(d, base=None):
    b = {r['structure']: r for r in base['locate']} if base else {}
    rows = []
    for r in d['locate']:
        o = b.get(r['structure'])
        rows.append([r['structure'], r['dimension'].split(':')[-1], r['cells'], r['found'], round(r['totalMs']), round(r['slowestChunkMs']), r.get('surveySamples'), r.get('jigsawStartMs')]
                    + ([round(o['totalMs']), f"{o['totalMs'] / max(r['totalMs'], 1):.1f}x"] if o else []))
    table(rows, ['structure', 'dimension', 'cells', 'found', 'total ms', 'slowest chunk ms', 'survey samples', 'jigsaw ms'] + (['base ms', 'speed-up'] if b else []))


def sizes(jar=None):
    res = ROOT / 'src/main/resources'
    tot = {}
    for p in res.rglob('*'):
        if p.is_file():
            rel = p.relative_to(res).parts
            k = '/'.join(rel[:3]) if rel[0] == 'data' and len(rel) > 3 else '/'.join(rel[:2]) if len(rel) > 2 else rel[0]
            tot[k] = tot.get(k, 0) + p.stat().st_size
    print('Source resources by folder (uncompressed MB)')
    table([[k, f'{v / 1e6:.2f}'] for k, v in sorted(tot.items(), key=lambda kv: -kv[1])[:14]], ['folder', 'MB'])
    big = [(p.stat().st_size, p) for p in res.rglob('*.png')]
    big.sort(reverse=True)
    print('\nlargest PNGs on disk:')
    for s, p in big[:5]:
        print(f'  {s / 1000:.0f} KB  {p.relative_to(res)}')
    jar = Path(jar) if jar else next(iter(sorted((ROOT / 'build/libs').glob('*.jar'))), None)
    if jar and jar.exists():
        z = zipfile.ZipFile(jar)
        comp = {}
        for i in z.infolist():
            k = '/'.join(i.filename.split('/')[:3 if i.filename.startswith('data/') else 2])
            comp[k] = comp.get(k, 0) + i.compress_size
        print(f'\n{jar.name}: {jar.stat().st_size / 1e6:.1f} MB; compressed by folder')
        table([[k, f'{v / 1e6:.2f}'] for k, v in sorted(comp.items(), key=lambda kv: -kv[1])[:10]], ['folder', 'MB'])
        bad = [n for n in z.namelist() if any(w in n for w in ('Showcase', 'Preview', 'CastleWalk', 'GenScan'))]
        print('preview classes in the jar:', len(bad))


def budget(live_d, scale_d=None):
    bad = []
    rows = []
    for name, (key, stat, limit) in LIVE_BUDGETS.items():
        for ph in live_d['live']:
            v = ph[key][stat]
            rows.append([name, ph['phase'], v, limit, 'ok' if v <= limit else 'OVER'])
            if v > limit:
                bad.append((name, ph['phase']))
    for (sysname, stat), limit in SYSTEM_BUDGETS.items():
        for ph in live_d['live']:
            v = ph['systems'].get(sysname, {}).get(stat)
            if v is None:
                continue
            rows.append([f'{sysname} {stat}', ph['phase'], v, limit, 'ok' if v <= limit else 'OVER'])
            if v > limit:
                bad.append((sysname, ph['phase']))
    for phase, ids in live_d.get('network', {}).items():
        ids = {k: x for k, x in ids.items() if isinstance(x, dict)}
        v = sum(x['bytesPerPlayerPerMinute'] for x in ids.values())
        rows.append(['network bytes/player/min', phase, round(v), NET_BUDGET_BYTES_PER_PLAYER_MINUTE, 'ok' if v <= NET_BUDGET_BYTES_PER_PLAYER_MINUTE else 'OVER'])
        if v > NET_BUDGET_BYTES_PER_PLAYER_MINUTE:
            bad.append(('network', phase))
    if scale_d:
        sc = scale_d['scale']
        got = {}
        if 'nemesis' in sc:
            got['nemesis daily tick p95 (ms)'] = max(x['dailyTickFullBook']['p95Ms'] for x in sc['nemesis']['sizes'])
            got['nemesis check p95 (ms)'] = max(x['check']['p95Ms'] for x in sc['nemesis']['sizes'])
        if 'brain' in sc:
            big = sc['brain']['sizes'][-1]['cycles']
            got['brain influence cycle p95 at 512 settlements (ms)'] = big['brain.influence']['p95Ms']
            got['realm economy cycle p95 at 512 settlements (ms)'] = big['economy']['p95Ms']
            got['realm diplomacy cycle p95 at 512 settlements (ms)'] = big['diplomacy']['p95Ms']
        for k, v in got.items():
            lim = SCALE_BUDGETS[k]
            rows.append([k, 'scale', v, lim, 'ok' if v <= lim else 'OVER'])
            if v > lim:
                bad.append((k, 'scale'))
    table(rows, ['budget', 'scenario', 'measured', 'limit', ''])
    print('\nbudgets broken:', len(bad))
    return 1 if bad else 0


def main(a):
    if len(a) < 1:
        print(__doc__)
        return 2
    mode = a[0]
    vs = load(a[a.index('--vs') + 1]) if '--vs' in a else None
    files = [x for x in a[1:] if not x.startswith('--') and (not vs or x != a[a.index('--vs') + 1])]
    if mode == 'live':
        live(load(files[0]), vs)
    elif mode == 'net':
        net(load(files[0]), vs)
    elif mode == 'scale':
        scale(load(files[0]))
    elif mode == 'gen':
        gen(load(files[0]), vs)
    elif mode == 'sizes':
        sizes(files[0] if files else None)
    elif mode == 'budget':
        return budget(load(files[0]), load(files[1]) if len(files) > 1 else None)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
