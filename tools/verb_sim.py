"""What the verbs of the doctrines are worth (docs/PROGRESSION.md "Verbs"), with the numbers of tools/verb_data.py on the players of
tools/might_sim.py. A ruler, not a promise: each verb has an explicit USE, the share of its chances a player takes (a dodge verb needs the
dodge, a stance needs standing still in a fight that asks for movement).

Two columns: the boss (one target that does not die until the end: kill triggers are worth nothing) and the pack (six ordinary bodies, one
dying every few seconds: what the kill verbs are for).

  python tools/verb_sim.py            print the table
  python tools/verb_sim.py --check    exit 1 when a band is left (also run by might_sim.py --check)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import might_sim as M
from verb_data import V

LEVELS = [52, 78, 100]
TIER2 = {1: ['sanguine_tyrant', 'immortal_husk', 'dominion'], 2: ['bloodmoon_frenzy', 'lunar_warden', 'howl_of_storms'],
         3: ['deadeye_doctrine', 'silver_bulwark', 'artificer']}
TIER3 = {1: ['crimson_sovereign', 'eternal_night', 'elder_mind'], 2: ['primal_apex', 'unbroken', 'spirit_of_the_pack'],
         3: ['hand_of_the_order', 'last_watch', 'master_of_traps']}
# share of its chances a player takes in a boss fight
USE = {'eternal_night': .6, 'primal_apex': .6, 'artificer': .5, 'silver_bulwark': .3, 'last_watch': .25, 'lunar_warden': .3,
       'hand_of_the_order': .7, 'master_of_traps': .5}
BAND_BOSS = (.99, 1.40)      # one verb: boss margin against none
BAND_PAIR = (1.0, 1.60)      # a tier II and a tier III verb together
BAND_PACK = (.04, .90)       # one verb: extra pack output (damage, or staying power turned into damage time), share of the weapon
PACK_BODIES, PACK_KILL = 4, 3.0   # bodies an area hit finds in a pack, seconds a body
MINION_DPS = {'shadow_clone': .25, 'spirit_wolf': .15}   # share of the weapon a summoned body adds while it lives


def terms(vid, p, level, pack):
    """(extra damage a second, multiplier on damage taken, health a second, extra health, multiplier on damage dealt)"""
    n = V[vid][7]
    use = min(1.0, USE.get(vid, 1.0) * 2) if pack else USE.get(vid, 1.0)   # a pack asks for less movement than a boss
    crit = 1 + p.crit * (.5 + p.critDmg)
    spell = M.spell_mult(p.pact, level, p.stage) * (1 + p.t.get('ART_POWER', 0) / 100) * crit
    cap = M.boss_hit_cap()
    base = lambda b: min(b * spell, cap)
    weapon = p.dps_raw() * M.UPTIME
    hits = p.swings * M.UPTIME
    blow = p.hit * crit
    rot = M.rotation(p.pact, level)
    casts = rot[3] / M.ARTS_SECONDS
    every = lambda cd: max(cd / 20.0, 1.0 / casts)          # an art-triggered verb: its cooldown or the next cast
    many = lambda cap_: min(cap_, PACK_BODIES) if pack else 1
    add, take, heal, ehp, mult = 0.0, 1.0, 0.0, 0.0, 1.0
    if vid == 'sanguine_tyrant':
        if pack:
            mult = 1 / (1 - n['below'] * .8)                 # the last fifth of every body is skipped, less the overkill
        else:
            mult = 1 / ((1 - n['bossBelow']) + n['bossBelow'] / (1 + n['bossBonus']))
    elif vid == 'immortal_husk':
        gap = max(n['cooldown'] / 20.0, 10.0)                # blows heavy enough to answer come with the telegraphed specials
        add = base(n['base']) * many(8) / gap
        ehp = n['shield'] * p.hp * 2 / 3                     # two of the absorptions are used in a fight's length
    elif vid == 'dominion':
        if pack:
            add = weapon * MINION_DPS['shadow_clone'] * min(1, n['life'] / max(n['cooldown'], PACK_KILL * 20))
    elif vid == 'crimson_sovereign':
        if pack:
            gap = n['every'] * PACK_KILL
            add = base(n['base']) * many(n['max']) / gap
            heal = n['heal'] * p.hp / gap
    elif vid == 'eternal_night':
        add = blow * n['bonus'] * use / (n['cooldown'] / 20.0)
    elif vid == 'elder_mind':
        add = base(n['base'] + n['perCost'] * 30) * many(n['max']) / every(n['cooldown'])
    elif vid == 'bloodmoon_frenzy':
        if pack:
            add = weapon * n['share'] * (many(n['targets'] + 1) - 1) * .7
            mult = 1.08                                       # the haste of a held frenzy
    elif vid == 'lunar_warden':
        heal = n['heal'] * p.hp * (n['life'] / n['cooldown']) * use
    elif vid == 'howl_of_storms':
        add = base(n['base']) * many(n['targets']) / every(n['cooldown'])
    elif vid == 'primal_apex':
        add = base(n['base']) * many(n['max']) * use / (n['cooldown'] / 20.0)
    elif vid == 'unbroken':
        ehp = (n['health'] + n['shield']) * p.hp
    elif vid == 'spirit_of_the_pack':
        if pack:
            add = weapon * MINION_DPS['spirit_wolf'] * n['count'] * min(1, n['life'] / (n['every'] * PACK_KILL * 20))
    elif vid == 'deadeye_doctrine':
        add = base(n['base']) / (n['hits'] / hits)
    elif vid == 'silver_bulwark':
        add = base(n['base']) * use / (n['cooldown'] / 20.0)
        take = 1 - n['reduce'] * use * .6                    # one blow in the cooldown is parried
    elif vid == 'artificer':
        add = base(n['base']) * many(3) * use / (n['cooldown'] / 20.0)
    elif vid == 'hand_of_the_order':
        gap = 8.0 / use                                      # four weapon swaps and the smite
        add = base(n['base']) / gap
        heal = n['heal'] * p.hp / gap
    elif vid == 'last_watch':
        add = base(n['base']) * many(n['targets']) * use
        take = 1 - n['reduce'] * use
    elif vid == 'master_of_traps':
        add = base(n['base']) * min(n['count'], many(3)) * use / every(n['cooldown'])
    return add, take, heal, ehp, mult


def margins(pact, level, verbs):
    """Boss margin with these verbs over the margin with none."""
    p = M.Player(pact, level, 'Bruiser')
    name, hp, armor, blv, dmg, king = M.stage_boss(level)
    fight, survive, margin, _ = M.boss_fight(p, name, hp, armor, dmg, level, king)
    dps0 = hp / (1 - M.mitigation(armor, 0, p.hit)) / fight
    per = p.hp * M.SUSTAIN / survive + p.heal_rel()          # damage a second that reaches the health bar (approximate under the floor)
    add = heal = ehp = 0.0
    take = mult = 1.0
    for v in verbs:
        a, t, h, e, m = terms(v, p, level, False)
        add, take, heal, ehp, mult = add + a, take * t, heal + h, ehp + e, mult * m
    f2 = fight * dps0 / (dps0 * mult + add)
    s2 = (p.hp * M.SUSTAIN + ehp) / max(per * take * .2, per * take - p.heal_rel() - heal)
    return (s2 / f2) / margin


def pack_value(vid, level, pact):
    p = M.Player(pact, level, 'Bruiser')
    a, t, h, e, m = terms(vid, p, level, True)
    weapon = p.dps_raw() * M.UPTIME
    incoming = p.hp * .02                                     # a pack that costs about half the bar over half a minute
    stay = (1 / max(.3, t) - 1) + h / incoming * .5 + e / p.hp * .3
    return a / weapon + (m - 1) + stay


# ----------------------------------------------------------------------------------------- glyphs
BAND_GLYPH_ONE = 1.20        # one glyph: total output (weapon and arts) against none, on a boss
BAND_GLYPH_TWO = 1.35        # the two best together
BAND_GLYPH_PACK = (.3, 1.1)  # an attack glyph that spreads damage: extra art damage on a pack of PACK_BODIES


def glyph_values():
    """id -> (extra art damage on a boss, extra art damage on a pack)."""
    g = {x['id']: x for x in json.load(open(os.path.join(M.ROOT, 'src/main/resources/data/noctis/progression/glyphs.json'), encoding='utf8'))['list']}
    others = PACK_BODIES - 1
    ticks = min(g['embers']['life'] / g['embers']['every'], 4)        # the next cast moves the field
    embers = g['embers']['share'] * ticks
    out = {'pierce': (0, g['pierce']['share']), 'arc': (0, g['arc']['share'] * min(g['arc']['count'], others)),
           'burst': (0, g['burst']['share'] * min(g['burst']['count'], others)), 'embers': (embers, embers * PACK_BODIES),
           'surge': (1 / (1 - g['surge']['refund']) - 1,) * 2, 'focus': (1 / (1 - g['focus']['cost']) - 1,) * 2,
           'quicken': ((1 / (1 - g['quicken']['cooldown']) - 1) * .5,) * 2}       # half the casts wait for energy, not for the clock
    return out


def glyph_check():
    problems, rows = [], []
    values = glyph_values()
    share = max(M.arts_share(pact, level) for level in LEVELS for pact in (1, 2, 3))     # arts over weapon
    total = lambda extra: 1 + extra * share / (1 + share)
    for gid, (boss, pack) in values.items():
        rows.append((gid, total(boss), pack))
        if total(boss) > BAND_GLYPH_ONE:
            problems.append('glyph %s: boss output x%.2f (band: at most x%.2f)' % (gid, total(boss), BAND_GLYPH_ONE))
        if gid in ('pierce', 'arc', 'burst', 'embers') and not BAND_GLYPH_PACK[0] <= pack <= BAND_GLYPH_PACK[1]:
            problems.append('glyph %s: +%.0f%% art damage on a pack (band %.0f to %.0f%%)' % (gid, pack * 100, BAND_GLYPH_PACK[0] * 100, BAND_GLYPH_PACK[1] * 100))
    best = sorted((v[0] for v in values.values()), reverse=True)[:2]
    two = total((1 + best[0]) * (1 + best[1]) - 1)
    if two > BAND_GLYPH_TWO:
        problems.append('two glyphs: boss output x%.2f (band: at most x%.2f)' % (two, BAND_GLYPH_TWO))
    rows.append(('two best', two, 0))
    return rows, problems


def evaluate():
    problems, rows = [], []
    problems += glyph_check()[1]
    for level in LEVELS:
        for pact in (1, 2, 3):
            for vid in TIER2[pact] + TIER3[pact]:
                boss = margins(pact, level, [vid])
                pack = pack_value(vid, level, pact)
                rows.append((level, pact, vid, boss, pack))
                if not BAND_BOSS[0] <= boss <= BAND_BOSS[1]:
                    problems.append('verb %s at level %d: boss margin x%.2f (band x%.2f to x%.2f)' % (vid, level, boss, *BAND_BOSS))
                if pack > BAND_PACK[1] or pack < BAND_PACK[0] and boss < 1.08:
                    problems.append('verb %s at level %d: pack %.0f%% and boss x%.2f, worth too little or too much (band %.0f to %.0f%%)' % (vid, level, pack * 100, boss, BAND_PACK[0] * 100, BAND_PACK[1] * 100))
            pairs = [margins(pact, level, [a, b]) for a in TIER2[pact] for b in TIER3[pact]]
            rows.append((level, pact, 'pairs', min(pairs), max(pairs)))
            if min(pairs) < BAND_PAIR[0] - .01 or max(pairs) > BAND_PAIR[1]:
                problems.append('two verbs, %s level %d: boss margin x%.2f to x%.2f (band x%.2f to x%.2f)' % (M.PACTS[pact], level, min(pairs), max(pairs), *BAND_PAIR))
    return rows, problems


def main():
    rows, problems = evaluate()
    if '--check' not in sys.argv:
        for level, pact, vid, boss, pack in rows:
            if vid == 'pairs':
                print('%3d %-9s two verbs together: boss x%.2f to x%.2f' % (level, M.PACTS[pact], boss, pack))
            else:
                print('%3d %-9s %-20s boss x%.2f   pack +%.0f%%' % (level, M.PACTS[pact], vid, boss, pack * 100))
        for gid, boss, pack in glyph_check()[0]:
            print('glyph %-9s boss x%.2f   pack +%.0f%% art damage' % (gid, boss, pack * 100))
        print('%d problems' % len(problems))
    for p in problems:
        print('FAIL:', p)
    sys.exit(1 if problems and '--check' in sys.argv else 0)


if __name__ == '__main__':
    main()
