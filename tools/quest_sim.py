"""Offline tuning of quest rewards against the Blood Level curve (see docs/DIALOGUE.md section 7).

    python tools/quest_sim.py

The level curve is Web.need(level) = 40 + 20*level + 1.4*level^2 (XP to go from `level` to the next, level 1 to 100).
A contract pays a share of the XP of the level the player stands on, so quests keep their weight at every level. The
shares per tier, the daily cap and the repeat rule are the constants the Java engine will use. Targets:
  - a player who ONLY does contracts needs at least 50 percent more time than the same player killing (contracts
    must never replace play); two contracts a day give about 10 to 14 percent of a level at tiers 1 to 3 and 6 to 7
    percent at tiers 4 and 5;
  - ASSUMPTION to verify in game: a normal day of killing gives KILL_XP_PER_DAY of the level. Measure it (docs/TESTING.md)
    and rerun this tool before the constants go into Java;
  - the daily cap (a share of the level) binds only a player who farms more than four contracts a day.
"""
SHARE = {1: .052, 2: .060, 3: .068, 4: .032, 5: .028}       # share of need(level) per contract
DAILY_CAP = .20                                              # of need(level) from contracts per in-game day
REPEAT = .5                                                  # a repeat of the same template in a week pays half
KILL_XP_PER_DAY = {1: .20, 2: .18, 3: .16, 4: .12, 5: .09}   # a normal day of killing, as a share of need(level)


def need(level):
    return 40 + 20 * level + 1.4 * level * level


def tier(level, stage=3):
    return min(5, 1 + (level - 1) // 12, 1 + stage + 1)


def main():
    print(f'{"level":>5} {"tier":>4} {"need":>7} {"xp/contract":>11} {"2/day %":>8} {"days/level contracts only":>26} {"days/level kills only":>22}')
    total_c = total_k = 0
    for lv in range(1, 100):
        t = tier(lv)
        n = need(lv)
        per = n * SHARE[t]
        day = min(2 * per, n * DAILY_CAP)
        dc = n / day
        dk = n / (n * KILL_XP_PER_DAY[t])
        total_c += dc
        total_k += dk
        if lv in (1, 6, 12, 13, 25, 37, 49, 60, 80, 99):
            print(f'{lv:5d} {t:4d} {n:7.0f} {per:11.0f} {2 * SHARE[t] * 100:7.1f}% {dc:26.1f} {dk:22.1f}')
    print(f'\nlevel 1 to 100: contracts only {total_c:.0f} in-game days ({total_c / 3:.0f} real hours at 20 min a day); kills only {total_k:.0f} days')
    mix = 0
    for lv in range(1, 100):
        t = tier(lv)
        n = need(lv)
        d = 1.0
        # a normal day: a day of kills plus one contract
        got = n * KILL_XP_PER_DAY[t] + min(n * SHARE[t], n * DAILY_CAP)
        mix += n / got
    print(f'mixed play (a day of kills plus one contract a day): {mix:.0f} days, {total_k / mix * 100 - 100:.0f} percent faster than kills only')


if __name__ == '__main__':
    main()
