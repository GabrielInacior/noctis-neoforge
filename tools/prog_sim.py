"""Calibrates the progression layer (docs/PROGRESSION.md "Depth round") against the boss margins of docs/BALANCE.md.

It plays every doctrine option, the Paragon ceiling, the resonance ceiling and the Torment tiers through tools/might_sim.py (the same Player and
boss_fight the bands of the three pacts are built on), with the numbers of data/noctis/progression/*.json (written by tools/prog_data.py), and
checks:

  * one doctrine option moves a boss margin by at most DOC_ONE (any of the five builds), a full set of three by at most DOC_SET;
  * no option is dominated for every build by a sibling of its tier (each is the best at fight time or margin for at least one build);
  * the ceilings of Paragon and resonance together never move a margin by more than CEILING;
  * Torment never makes the stage boss unbeatable for the strongest build (margin of Torment X over the stage boss at the cap, BAND_TORMENT),
    and every tier is harder than the one below.

  python tools/prog_sim.py            print the tables
  python tools/prog_sim.py --check    exit 1 on a problem (also run by might_sim.py --check)
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import might_sim as M

ROOT = M.ROOT
DATA = os.path.join(ROOT, 'src/main/resources/data/noctis/progression')
DOC_ONE = (.80, 1.30)       # one option against no doctrine, margin ratio, any build
DOC_SET = (.65, 1.65)       # three options (the best of the 27 and the worst) against none
CEILING = 1.30              # paragon + resonance at their ceilings, margin ratio at the cap
BAND_TORMENT = (.45, 3.2)   # margin of the strongest build against the stage boss in Torment X at its levels
TORMENT_STEPS_MIN = .985    # each tier's margin is at most this share of the one below (always harder)


def load(name):
    with open(os.path.join(DATA, name + '.json'), encoding='utf8') as f:
        return json.load(f)


def level_of(tier, doc):
    return doc['levels'][tier]


def fight(p, level, hp_mult=1.0, dmg_mult=1.0):
    name, hp, armor, blv, dmg, king = M.stage_boss(level)
    f, s, m, h = M.boss_fight(p, name, hp * hp_mult, armor, dmg * dmg_mult, level, king)
    return f, s, m


def overlay(opts):
    out = {}
    for o in opts:
        for k, v in o['stats'].items():
            out[k] = out.get(k, 0) + v
    return out


def evaluate():
    doc, meta = load('doctrines'), load('meta')
    problems, tables = [], []
    for pact in (1, 2, 3):
        tiers = doc['pacts'][str(pact)]
        for t in range(3):
            lv = max(level_of(t, doc), 30)
            base = {b: fight(M.Player(pact, lv, b), lv) for b in M.BUILDS}
            rows = []
            for o in tiers[t]:
                cells = {}
                for b in M.BUILDS:
                    f, s, m = fight(M.Player(pact, lv, b, prog=o['stats']), lv)
                    cells[b] = (f, s, m, m / base[b][2], f / base[b][0])
                rows.append((o['id'], cells))
                for b, c in cells.items():
                    if not DOC_ONE[0] <= c[3] <= DOC_ONE[1]:
                        problems.append('doctrine %s (%s, tier %d) moves the %s margin by x%.2f at level %d (band x%.2f to x%.2f)' % (o['id'], M.PACTS[pact], t + 1, b, c[3], lv, *DOC_ONE))
            # no option dominated for every build by a sibling: better = faster and safer
            for i, (oid, cells) in enumerate(rows):
                dominated = all(any(rows[j][1][b][0] <= cells[b][0] and rows[j][1][b][2] >= cells[b][2] and (rows[j][1][b][0] < cells[b][0] or rows[j][1][b][2] > cells[b][2])
                                    for j in range(3) if j != i) for b in M.BUILDS)
                if dominated:
                    problems.append('doctrine %s (%s, tier %d) is beaten by a sibling for every build' % (oid, M.PACTS[pact], t + 1))
                # best of its tier at something for some build: top margin or lowest fight time of the three for at least one build
            best_somewhere = {oid: False for oid, _ in rows}
            for b in M.BUILDS:
                top_m = max(rows, key=lambda r: r[1][b][2])[0]
                top_f = min(rows, key=lambda r: r[1][b][0])[0]
                top_s = max(rows, key=lambda r: r[1][b][2] / r[1][b][0] ** .5)[0]
                for x in (top_m, top_f, top_s):
                    best_somewhere[x] = True
            for oid, ok in best_somewhere.items():
                if not ok:
                    problems.append('doctrine %s (%s, tier %d) is not the best of its tier at anything for any build' % (oid, M.PACTS[pact], t + 1))
            tables.append((pact, t, lv, rows))
        # the sets: 27 combinations at the level the third tier opens (and 100)
        for lv in (doc['levels'][2], 100):
            base = {b: fight(M.Player(pact, lv, b), lv)[2] for b in M.BUILDS}
            ratios = []
            for a in tiers[0]:
                for b2 in tiers[1]:
                    for c in tiers[2]:
                        ov = overlay([a, b2, c])
                        for b in M.BUILDS:
                            ratios.append(fight(M.Player(pact, lv, b, prog=ov), lv)[2] / base[b])
            lo, hi = min(ratios), max(ratios)
            tables.append((pact, 'set', lv, (lo, hi)))
            if lo < DOC_SET[0] or hi > DOC_SET[1]:
                problems.append('three doctrines (%s, level %d) move a margin by x%.2f to x%.2f (band x%.2f to x%.2f)' % (M.PACTS[pact], lv, lo, hi, *DOC_SET))
    # ceilings: paragon (all tracks at their last rank) and resonance (the best two spokes at their top)
    par = {}
    for tr in meta['tracks']:
        par[tr['stat']] = par.get(tr['stat'], 0) + tr['per'] * meta['paragon']['perTrack']
    res = {}
    for sp in meta['resonance']['spokes'][:meta['resonance']['top']]:
        pass
    top2 = sorted(meta['resonance']['spokes'], key=lambda s: -s['values'][-1])[:meta['resonance']['top']]
    for sp in top2:
        res[sp['stat']] = res.get(sp['stat'], 0) + sp['values'][-1]
    ceil = dict(par)
    for k, v in res.items():
        ceil[k] = ceil.get(k, 0) + v
    ceilings = []
    for pact in (1, 2, 3):
        for b in M.BUILDS:
            base = fight(M.Player(pact, 100, b), 100)[2]
            r = fight(M.Player(pact, 100, b, prog=ceil), 100)[2] / base
            ceilings.append((pact, b, r))
            if r > CEILING:
                problems.append('paragon + resonance ceilings move the %s %s margin by x%.2f (band: at most x%.2f)' % (M.PACTS[pact], b, r, CEILING))
    tables.append(('ceiling', par, res, ceilings))
    # Torment
    tor = meta['torment']
    torment = []
    for pact in (1, 2, 3):
        for b in M.BUILDS:
            prev = None
            for t in range(0, tor['max'] + 1):
                lv = 100
                name, hp, armor, blv, dmg, king = M.stage_boss(lv)
                p = M.Player(pact, lv, b)
                f, s, m, h = M.boss_fight(p, name, hp * (1 + tor['bossHp'] * t), armor, dmg * (1 + tor['dmg'] * t), lv, king)
                torment.append((pact, b, t, f, m))
                if prev is not None and m > prev * TORMENT_STEPS_MIN + 1e-9:
                    problems.append('Torment %d is not harder than %d for the %s %s (margin %.2f vs %.2f)' % (t, t - 1, M.PACTS[pact], b, m, prev))
                prev = m
            top = [x for x in torment if x[0] == pact and x[1] == b and x[2] == tor['max']][0][4]
        best = max(x[4] for x in torment if x[0] == pact and x[2] == tor['max'])
        if not BAND_TORMENT[0] <= best <= BAND_TORMENT[1]:
            problems.append('Torment %d at level 100: the best %s build has margin %.2f against the stage boss (band %.2f to %.2f)' % (tor['max'], M.PACTS[pact], best, *BAND_TORMENT))
    tables.append(('torment', torment))
    return tables, problems


def report(tables):
    out = []
    for t in tables:
        if t[0] in (1, 2, 3) and t[1] != 'set':
            pact, tier, lv, rows = t
            out.append('%s tier %d (level %d): margin ratio against no doctrine, by build' % (M.PACTS[pact], tier + 1, lv))
            for oid, cells in rows:
                out.append('  %-18s %s' % (oid, '  '.join('%s %.2f' % (b[:3], c[3]) for b, c in cells.items())))
        elif t[0] in (1, 2, 3):
            out.append('%s three doctrines at level %d: margin ratio x%.2f to x%.2f over the 27 sets and five builds' % (M.PACTS[t[0]], t[2], *t[3]))
        elif t[0] == 'ceiling':
            out.append('ceilings (level 100): paragon %s, resonance %s' % ({k: round(v, 1) for k, v in t[1].items()}, {k: round(v, 1) for k, v in t[2].items()}))
            out.append('  margin ratio: ' + ', '.join('%s %s x%.2f' % (M.PACTS[p][:3], b[:3], r) for p, b, r in t[3] if b in ('Bruiser', 'Caster')))
        else:
            out.append('Torment against the stage boss at level 100 (fight s / margin), strongest build:')
            for pact in (1, 2, 3):
                row = []
                for tier in (0, 2, 4, 6, 8, 10):
                    best = max((x for x in t[1] if x[0] == pact and x[2] == tier), key=lambda x: x[4])
                    row.append('T%d %.0fs x%.2f' % (tier, best[3], best[4]))
                out.append('  %-9s %s' % (M.PACTS[pact], '   '.join(row)))
    return '\n'.join(out)


def main():
    tables, problems = evaluate()
    if '--check' in sys.argv:
        for p in problems:
            print('FAIL:', p)
        sys.exit(1 if problems else 0)
    print(report(tables))
    print('\n%d problems' % len(problems))
    for p in problems[:60]:
        print('  -', p)


if __name__ == '__main__':
    main()
