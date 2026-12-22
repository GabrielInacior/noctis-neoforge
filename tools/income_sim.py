"""Money earned per hour against what the shops ask (docs/TRADE.md, "Income against prices").

Reads the sums from the game itself: Rewards.java, Purses.java, Coins.java (treasure), loot_modifiers/coins.json and trade/trade.json.
What a player does in an hour is an assumption written below, not a measurement. `--check` fails when the time to afford a stage's set
leaves the band; `--table` prints the markdown table."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / 'src/main/java/br/noctis'
DATA = ROOT / 'src/main/resources/data/noctis'


def java(file, name):
    text = (JAVA / file).read_text(encoding='utf8')
    m = re.search(r'static final (?:int|int\[\]|int\[\]\[\]) %s = ([^;]+);' % name, text)
    assert m, (file, name)
    return json.loads(m.group(1).replace('{', '[').replace('}', ']'))


R = {n: java('Rewards.java', n) for n in ('QUEST', 'THREAD_STEP', 'THREAD_DONE', 'SCENE', 'CONTRACT', 'TRIAL', 'CAPSTONE', 'SOVEREIGN', 'NEMESIS',
                                          'RAID_EACH', 'ELDER')}
PURSE = [java('Purses.java', n) for n in ('COMMON', 'VETERAN', 'ELITE')]
HOLDS = dict(zip(('coin_purse', 'silver_strongbox', 'silver_hoard'), java('Coins.java', 'HOLDS')))
RULES = json.loads((DATA / 'loot_modifiers/coins.json').read_text(encoding='utf8'))['rules']
VALUES = json.loads((DATA / 'trade/trade.json').read_text(encoding='utf8'))['values']


def mean(pair):
    return sum(pair) / 2


def chest(table):
    for r in RULES:
        if re.fullmatch(r['match'], table):
            v = r['chance'] * mean((r['min'], r['max']))
            if 'treasure' in r:
                v += r['treasure_chance'] * mean(HOLDS[r['treasure'].split(':')[-1]])
            return v
    return 0


# what a player of each stage does in one hour (assumed)
STAGES = {
    'early (level 1-20)': dict(kills=(35, 4, 0), threat=1.1, chests={'noctis:chests/vesper_manor': 6, 'minecraft:chests/simple_dungeon': 3,
                               'noctis:chests/room_armoury': .5}, quests=(1, 2.0), contracts=(1, 1.0), threads=(1, 2.5), scenes=(1, 1.5),
                               nemesis=(2, .2), raids=(6, .1), trials=.2, sovereigns=0, loot_sales=150),
    'middle (level 20-60)': dict(kills=(55, 20, 3), threat=1.6, chests={'noctis:chests/dungeons/blood_citadel_common': 7,
                                 'noctis:chests/dungeons/blood_citadel_rich': 3, 'noctis:chests/dungeons/blood_citadel_vault': .7},
                                 quests=(3, 2.0), contracts=(2, 1.5), threads=(3, 2.0), scenes=(3, 1.0), nemesis=(3, .5), raids=(12, .3),
                                 trials=.3, sovereigns=.15, loot_sales=500),
    'late (level 60-100)': dict(kills=(70, 35, 8), threat=2.2, chests={'noctis:chests/dungeons/blood_citadel_common': 8,
                                'noctis:chests/dungeons/blood_citadel_rich': 4, 'noctis:chests/dungeons/blood_citadel_vault': 1.5},
                                quests=(5, 2.0), contracts=(4, 1.0), threads=(5, 1.0), scenes=(4, .5), nemesis=(4, .8), raids=(20, .4),
                                trials=.2, sovereigns=.3, loot_sales=900),
}


def v(item):
    return VALUES[item][0]


SET = ('helmet', 'chestplate', 'leggings', 'boots', 'blade')
# what a player of the stage wants to buy
GOALS = {
    'early (level 1-20)': ('the initiate set and blade', sum(v('initiate_vesper_' + p) for p in SET)),
    'middle (level 20-60)': ('the ascendant set and blade', sum(v('ascendant_vesper_' + p) for p in SET)),
    'late (level 60-100)': ('the exalted blade and all five lessons', v('exalted_vesper_blade') + 240 + 640 + 1440 + 2340 + 3600),
}
# hours of play that the goal should cost, at least and at most
BAND = {'early (level 1-20)': (.5, 2.5), 'middle (level 20-60)': (.8, 3), 'late (level 60-100)': (1.2, 5)}
# share of a purse left after the farm guard for a player who keeps moving
MOVING = .85


def income(s):
    parts = {}
    parts['purses'] = sum(n * mean(PURSE[i]) for i, n in enumerate(s['kills'])) * s['threat'] * MOVING
    parts['chests'] = sum(chest(t) * n for t, n in s['chests'].items())
    tier, n = s['quests']
    parts['journal quests'] = R['QUEST'][tier] * n * 1.1
    rank, n = s['contracts']
    parts['contracts'] = (3 + 2 * rank) * R['CONTRACT'] * n
    act, n = s['threads']
    chapter, m = s['scenes']
    parts['story'] = R['THREAD_STEP'] * act * n + R['THREAD_DONE'] * act * n / 4 + R['SCENE'][chapter] * m
    rank, n = s['nemesis']
    sent, r = s['raids']
    parts['nemesis, raids, trials, bosses'] = R['NEMESIS'] * rank * n + R['RAID_EACH'] * sent * r + R['TRIAL'] * s['trials'] + \
        (R['SOVEREIGN'] + mean(HOLDS['silver_strongbox'])) * s['sovereigns']
    parts['selling drops'] = s['loot_sales']
    return parts


def main():
    bad, rows = [], []
    for name, s in STAGES.items():
        parts = income(s)
        total = sum(parts.values())
        goal, price = GOALS[name]
        hours = price / total
        rows.append((name, parts, total, goal, price, hours))
        lo, hi = BAND[name]
        if not lo <= hours <= hi:
            bad.append('%s: %.0f pennies an hour, %s costs %d: %.1f h, wanted %.1f to %.1f' % (name, total, goal, price, hours, lo, hi))
    if '--table' in sys.argv:
        keys = list(rows[0][1])
        print('| Crowns an hour | ' + ' | '.join(r[0] for r in rows) + ' |')
        print('|---|' + '---|' * len(rows))
        for k in keys:
            print('| %s | ' % k + ' | '.join('%.1f' % (r[1][k] / 100) for r in rows) + ' |')
        print('| **total** | ' + ' | '.join('**%.0f**' % (r[2] / 100) for r in rows) + ' |')
        print('| goal | ' + ' | '.join(r[3] for r in rows) + ' |')
        print('| its price (crowns) | ' + ' | '.join('%.0f' % (r[4] / 100) for r in rows) + ' |')
        print('| hours to afford it | ' + ' | '.join('%.1f' % r[5] for r in rows) + ' |')
    else:
        for r in rows:
            print('%-22s %6.0f p/h  %-40s %6d p  %.1f h' % (r[0], r[2], r[3], r[4], r[5]), {k: round(x) for k, x in r[1].items()})
    if bad:
        print('\n'.join(bad))
        if '--check' in sys.argv:
            sys.exit(1)
    elif '--check' in sys.argv:
        print('income against prices: OK')


if __name__ == '__main__':
    main()
