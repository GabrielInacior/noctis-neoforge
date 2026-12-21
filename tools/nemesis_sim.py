"""Offline simulation of the Nemesis ecosystem, used to tune the constants in docs/NEMESIS.md before they are coded in Java.

    python tools/nemesis_sim.py [days] [seeds] [--nolife]

It plays nine factions for N in-game days: daily xp, raids (with losses and scars), the player's three signature events
(killed by a Nemesis, fled, won), weekly rival duels, fear and exile, and succession. It prints per rank: the share of
seats that are filled, the average tenure in days, deaths per 100 days; and the share of Nemeses that are scarred.
Targets (what feels alive): rank 3 to 6 seats 85 to 100 percent filled, no faction ever without a rank 6 or two
Elders at once, a rank 4+ Nemesis lives 40 to 150 days, a rank 2 or 3 lives 15 to 60, fewer than 12 percent of
Nemeses die in any week with no player action.

The life layer (NemesisLife.java, on by default, --nolife switches it off) adds mentoring, feuds to the death between the rivals of
a close contest, plots and coups, vengeance, retirement of scarred old captains, defection of exiles to a house of the same bloc, and
the recruits of the player (one at the start, two at Blood Level 20, three at 35) with their daily loyalty drift. It prints the rates
of each and the distribution of recruit loyalty; targets: no rank 3+ seat empty for more than 3 days on average, fewer than
12 percent weekly deaths, defections 0.05 to 0.6 per 100 days per faction, a recruit's loyalty stays above 20 for most of its first
30 days when it is supplied every second day.
"""
import random
import statistics
import sys
from collections import defaultdict

SEATS = {6: 1, 5: 2, 4: 4, 3: 6, 2: 8}
XPCOST = {2: 60, 3: 160, 4: 320, 5: 560, 6: 900}      # xp needed to stand in a seat of that rank
L = dict(mentor_day=.10, mentor_xp=6, feud_day=.20, feud_death=.65, plot_day=.004, coup_day=.08, retire_day=.02, retire_age=40,
         defect_day=.06, defect_after=2, vengeance_day=.15, recruit_drift=1, supply_every=4, supply_gain=15)
P = dict(daily_post=8, daily_settlement=20, raid_xp=60, raid_loss=20, raid_death=0.05, duel_week=0.35, fear_decay=2,
         player_events=0.4)                              # player_events: events per day for the whole world


class N:
    __slots__ = ('id', 'f', 'rank', 'xp', 'kills', 'scars', 'fear', 'alive', 'born', 'ranked', 'state', 'until', 'usurper', 'mentor', 'rival', 'plot', 'retired', 'turned', 'loyalty', 'bloc')
    _id = 0

    def __init__(self, f, rank, day):
        N._id += 1
        self.id, self.f, self.rank, self.xp, self.kills, self.scars, self.fear = N._id, f, rank, XPCOST.get(rank, 0), 0, 0, 0
        self.alive, self.born, self.ranked, self.state, self.until, self.usurper = True, day, day, 'ok', 0, False
        self.mentor = self.rival = self.plot = None
        self.retired, self.turned, self.loyalty, self.bloc = False, False, 0, 0

    def power(self):
        return 40 * self.rank + self.xp / 20 + 4 * self.scars + 8 * self.kills - self.fear


def fill(world, f, day, rng, stats):
    """Succession: top down so a vacancy pulls the chain up."""
    for r in (6, 5, 4, 3, 2):
        seat = [n for n in world[f] if n.alive and n.rank == r and n.state != 'exiled']
        while len(seat) < SEATS[r]:
            pool = [n for n in world[f] if n.alive and n.rank == r - 1 and n.state != 'exiled' and n.xp >= XPCOST[r]]
            step = 1
            if not pool:
                pool = [n for n in world[f] if n.alive and n.rank == r - 2 and n.state != 'exiled' and n.xp >= XPCOST[r] * .8]
                step = 2
            if not pool:
                if r > 2:
                    break
                pool = [n for n in world[f] if n.alive and n.rank == 1 and n.xp >= XPCOST[2]]
            if not pool:
                # a grunt who earned a name enters the roster
                if r == 2:
                    g = N(f, 2, day)
                    world[f].append(g)
                    seat.append(g)
                    continue
                break
            best = max(pool, key=lambda n: n.power())
            stats['tenure'][best.rank].append(day - best.ranked)
            best.rank = min(6, best.rank + step)
            best.ranked, best.usurper = day, step == 2
            seat.append(best)


BLOC = {0: 0, 1: 1, 2: 2, 3: 0, 4: 0, 5: 0, 6: 1, 7: 2, 8: 1}


def life(world, f, day, rng, stats, recruits):
    """One day of NemesisLife for faction f (the same rules as the Java, with the same constants)."""
    ros = [n for n in world[f] if n.alive]
    # mentoring
    for m in ros:
        if m.rank >= 3 and m.state == 'ok' and not m.turned and sum(1 for o in ros if o.mentor == m.id) < 2 and rng.random() < L['mentor_day']:
            pool = [o for o in ros if o.rank <= 2 and o.mentor is None and o.state == 'ok' and not o.turned]
            if not pool:
                break
            max(pool, key=lambda o: o.power()).mentor = m.id
            stats['life']['mentored'] += 1
    for p in ros:
        if p.mentor is not None and p.state == 'ok':
            p.xp += L['mentor_xp']
    # feuds: a close contest sets two of the same rank against each other
    for a in ros:
        if a.rival is None or a.state != 'ok':
            continue
        b = next((o for o in ros if o.id == a.rival and o.alive and o.rival == a.id), None)
        if b is None:
            a.rival = None
            continue
        if a.id > b.id or rng.random() >= L['feud_day']:
            continue
        w, l = (a, b) if a.power() + rng.gauss(0, 25) >= b.power() + rng.gauss(0, 25) else (b, a)
        w.rival = l.rival = None
        w.xp += 60
        stats['life']['feuds'] += 1
        if rng.random() < L['feud_death']:
            l.alive = False
            stats['life']['feud_deaths'] += 1
        else:
            l.state, l.until = 'wounded', day + rng.randint(3, 6)
    # plots and coups
    for b in ros:
        if not b.alive or b.state != 'ok' or b.turned or b.rank < 2 or b.rank >= 6:
            continue
        sup = next((o for o in ros if o.id == b.plot and o.alive), None)
        if sup is None:
            b.plot = None
            if rng.random() < L['plot_day']:
                above = [o for o in ros if o.alive and o.rank == b.rank + 1 and o.state in ('ok', 'wounded')]
                if above and b.xp >= XPCOST.get(b.rank + 1, 9999) * .6 and b.mentor != min(above, key=lambda o: o.power()).id:
                    b.plot = min(above, key=lambda o: o.power()).id
            continue
        if rng.random() >= L['coup_day']:
            continue
        b.plot = None
        stats['life']['coups'] += 1
        if b.power() + 15 + rng.gauss(0, 25) > sup.power() + rng.gauss(0, 25):
            b.xp += 50
            sup.alive = False
            b.usurper = True
            stats['life']['coup_wins'] += 1
        elif rng.random() < .5:
            b.alive = False
        else:
            b.state, b.until = 'exiled', day
    # retirement of scarred, old captains
    for n in ros:
        if n.alive and n.state == 'ok' and not n.turned and 4 <= n.rank < 6 and n.scars >= 2 and day - n.born >= L['retire_age'] and rng.random() < L['retire_day']:
            n.alive = False
            n.retired = True
            stats['life']['retired'] += 1
    # defections of exiles to a house of the same bloc
    for n in ros:
        if n.alive and n.state == 'exiled' and not n.turned and day - n.until >= L['defect_after'] and rng.random() < L['defect_day']:
            homes = [g for g in range(9) if g != f and BLOC[g] == BLOC[f]]
            g = rng.choice(homes)
            n.alive = False
            m = N(g, 1, day)
            m.xp, m.scars, m.kills = n.xp // 2, n.scars, n.kills
            world[g].append(m)
            stats['life']['defected'] += 1
    # recruits: the player's, loyalty drifting down by 1 + rank/3 a day, topped up by supply
    for n in [o for o in world[f] if o.alive and o.turned]:
        n.loyalty = max(0, n.loyalty - (1 + n.rank // 3) * L['recruit_drift'])
        if n.id % 3 != 0 and day % L['supply_every'] == 0:   # one in three is never supplied (a neglected recruit)
            n.loyalty = min(100, n.loyalty + L['supply_gain'])
        stats['loyalty'].append(n.loyalty)
        if n.id % 3 == 0:
            stats['neglected'].append(n.loyalty)
        if n.loyalty < 20:
            n.alive = False
            stats['life']['sold'] += 1


def run(days, seed, with_life=True):
    rng = random.Random(seed)
    N._id = 0
    world = {f: [] for f in range(9)}
    for f in range(9):
        for r, c in SEATS.items():
            for _ in range(c):
                world[f].append(N(f, r, 0))
        for _ in range(6):
            world[f].append(N(f, 1, 0))
    stats = dict(deaths=defaultdict(int), tenure=defaultdict(list), vac=defaultdict(int), samples=0, rank6_gap_days=0, week_deaths=[],
                 life=defaultdict(int), loyalty=[], neglected=[], empty3=0)
    week_dead = 0
    for day in range(1, days + 1):
        for f in range(9):
            ros = world[f]
            alive = [n for n in ros if n.alive]
            for n in alive:
                if n.state in ('wounded', 'hiding') and day >= n.until:
                    n.state = 'ok'
                if n.state == 'ok':
                    n.xp += P['daily_post'] + (P['daily_settlement'] if n.rank >= 3 and rng.random() < .5 else 0)
                n.fear = max(0, n.fear - P['fear_decay'])
                if n.fear > 90 and n.state != 'exiled':
                    n.state = 'exiled'
                    stats['deaths']['exile'] += 1
            # a raid every ~4 days per faction: the commander is the strongest rank 3-5 available
            if rng.random() < .25:
                led = [n for n in alive if n.state == 'ok' and 3 <= n.rank <= 5]
                if led:
                    c = max(led, key=lambda n: n.power() + rng.random() * 30)
                    win = rng.random() < .6
                    if win:
                        c.xp += P['raid_xp']
                    else:
                        c.xp = max(0, c.xp - P['raid_loss'])
                        c.scars += 1 if rng.random() < .3 else 0
                    if rng.random() < (P['raid_death'] if win else P['raid_death'] * 2.5):
                        c.alive = False
                        stats['deaths'][c.rank] += 1
                        week_dead += 1
                    elif not win and rng.random() < .3:
                        c.state, c.until = 'wounded', day + rng.randint(1, 3)
                # lesser units fall too
                for n in rng.sample(alive, min(2, len(alive))):
                    if n.rank <= 2 and rng.random() < .04 and n.alive:
                        n.alive = False
                        stats['deaths'][n.rank] += 1
                        week_dead += 1
            # weekly duels between a rival pair of the same rank
            if day % 7 == 0:
                by = defaultdict(list)
                for n in ros:
                    if n.alive and n.state == 'ok' and n.rank >= 2:
                        by[n.rank].append(n)
                for r, pool in by.items():
                    if len(pool) >= 2 and rng.random() < P['duel_week']:
                        a, b = rng.sample(pool, 2)
                        if abs(a.power() - b.power()) > 60:
                            continue
                        w, l = (a, b) if a.power() + rng.gauss(0, 25) > b.power() + rng.gauss(0, 25) else (b, a)
                        w.xp += 40
                        w.scars += 1 if rng.random() < .4 else 0
                        if rng.random() < .35:
                            l.alive = False
                            stats['deaths'][l.rank] += 1
                            week_dead += 1
                        else:
                            l.state, l.until = 'wounded', day + rng.randint(2, 5)
                            l.fear += 10
            if with_life:
                if day == 15 or day == 40 or day == 80:       # the player turns one more captain (cap 1, 2 at level 20, 3 at 35)
                    pool = [n for n in ros if n.alive and n.rank in (2, 3) and not n.turned and n.state == 'ok']
                    if pool and sum(1 for g in world for n in world[g] if n.alive and n.turned) < (1 if day < 40 else 2 if day < 80 else 3):
                        r = rng.choice(pool)
                        r.turned, r.loyalty = True, 60
                        stats['life']['recruited'] += 1
                life(world, f, day, rng, stats, 0)
                for n in ros:
                    if n.rank == 6 and n.state == 'exiled' and False:
                        pass
            fill(world, f, day, rng, stats)
            # new fledglings join as the camp grows
            if sum(1 for n in ros if n.alive and n.rank == 1) < 6:
                ros.append(N(f, 1, day))
        # the player's signature events anywhere in the world
        for _ in range(int(P['player_events']) + (1 if rng.random() < P['player_events'] % 1 else 0)):
            f = rng.randrange(9)
            alive = [n for n in world[f] if n.alive and n.state == 'ok']
            if alive:
                n = rng.choice(alive)
                ev = rng.random()
                if ev < .45:                          # killed the player
                    n.xp += 80
                    n.kills += 1
                    n.scars += 1 if rng.random() < .3 else 0
                elif ev < .7:                         # player fled
                    n.xp += 25
                    n.fear = max(0, n.fear - 5)
                else:                                 # player won
                    if n.rank >= 2:
                        n.alive = False
                        stats['deaths'][n.rank] += 1
                        week_dead += 1
                        for o in world[f]:
                            if o.alive and o.rank >= 3:
                                o.fear += 10
                    else:
                        n.alive = False
        if day % 7 == 0:
            alive_n = sum(1 for f in world for n in world[f] if n.alive and n.rank >= 2)
            stats['week_deaths'].append(week_dead / max(1, alive_n))
            week_dead = 0
        if day > 20:
            stats['samples'] += 1
            for f in range(9):
                for r in (3, 4, 5):
                    if sum(1 for n in world[f] if n.alive and n.rank == r and n.state != 'exiled') == 0:
                        stats['empty3'] += 1
            for f in range(9):
                for r, c in SEATS.items():
                    stats['vac'][r] += c - sum(1 for n in world[f] if n.alive and n.rank == r and n.state != 'exiled')
                if not any(n.alive and n.rank == 6 for n in world[f]):
                    stats['rank6_gap_days'] += 1
        # prune the dead (the chronicle keeps them; the sim does not need them)
        if day % 30 == 0:
            for f in range(9):
                world[f] = [n for n in world[f] if n.alive]
    return world, stats


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    with_life = '--nolife' not in sys.argv
    days = int(args[0]) if len(args) > 0 else 300
    seeds = int(args[1]) if len(args) > 1 else 5
    agg = defaultdict(list)
    for s in range(seeds):
        world, st = run(days, s, with_life)
        for r in SEATS:
            filled = 1 - st['vac'][r] / (st['samples'] * 9 * SEATS[r])
            agg['fill%d' % r].append(filled * 100)
            if st['tenure'][r]:
                agg['tenure%d' % r].append(statistics.mean(st['tenure'][r]))
            agg['deaths%d' % r].append(st['deaths'][r] / days * 100 / 9)
        agg['r6gap'].append(st['rank6_gap_days'] / (st['samples'] * 9) * 100)
        agg['weekdeath'].append(statistics.mean(st['week_deaths']) * 100)
        agg['exiles'].append(st['deaths']['exile'] / days * 100 / 9)
        al = [n for f in world for n in world[f] if n.alive and n.rank >= 2]
        for k, v in st['life'].items():
            agg['life_' + k].append(v / days * 100 / 9)
        agg['loyalty'].extend(st['loyalty'])
        agg['neglected'].extend(st['neglected'])
        agg['empty3'].append(st['empty3'] / (st['samples'] * 9 * 3) * 100)
        agg['scarred'].append(100 * sum(1 for n in al if n.scars) / max(1, len(al)))
    print(f'{days} days, {seeds} seeds, nine factions; P={P}')
    for r in (6, 5, 4, 3, 2):
        t = statistics.mean(agg['tenure%d' % r]) if agg['tenure%d' % r] else float('nan')
        print(f'  rank {r}: seats filled {statistics.mean(agg["fill%d" % r]):5.1f}%  tenure {t:6.1f} d  deaths/100d/faction {statistics.mean(agg["deaths%d" % r]):5.2f}')
    print(f'  no Sovereign: {statistics.mean(agg["r6gap"]):.1f}% of faction-days; weekly deaths (rank 2+): {statistics.mean(agg["weekdeath"]):.1f}%; exiles/100d/faction {statistics.mean(agg["exiles"]):.2f}; scarred: {statistics.mean(agg["scarred"]):.0f}%')
    if with_life:
        print('  life, events per 100 days per faction: ' + ', '.join(f'{k[5:]} {statistics.mean(v):.2f}' for k, v in sorted(agg.items()) if k.startswith('life_')))
        print(f'  rank 3-5 seats empty after the daily refill: {statistics.mean(agg["empty3"]):.2f}% of seat-days')
        if agg['loyalty']:
            q = sorted(agg['loyalty'])
            print(f'  recruit loyalty over {len(q)} recruit-days: p10 {q[len(q) // 10]}, median {q[len(q) // 2]}, p90 {q[len(q) * 9 // 10]}, below 20: {100 * sum(1 for v in q if v < 20) / len(q):.1f}%')
        if agg['neglected']:
            q = sorted(agg['neglected'])
            print(f'  neglected recruits (never supplied), {len(q)} recruit-days: median {q[len(q) // 2]}, below 20 (sells the player out): {100 * sum(1 for v in q if v < 20) / len(q):.1f}%')


if __name__ == '__main__':
    main()
