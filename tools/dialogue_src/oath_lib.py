"""Shared shape of the conversations with the thirteen Elders of the Hall of Oaths.

Only the graph lives here; every word an Elder or the player says is written per Elder in oath_vampire.py,
oath_werewolf.py and oath_hunter.py. Each Elder gets three scripts:

    oath_<line>_first   a bound, unsworn player at the altar who has not turned this Elder down
    oath_<line>_return  the same player after walking away from this Elder once (flag oath_<line>_refused)
    oath_<line>_own     a player already sworn to this line, speaking to their own Elder

The only effect that swears is `oath:<line>`, always on a defining option with a confirmation. The runtime must
resolve it through Hall.choose / Bloodline.swear; the script carries no rule of its own.

The runtime side is br.noctis.Elders.
"""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def p(pair):
    return T(pair)


def elder(slug, line, d):
    def o(key, go, **kw):
        return O(p(d[key]), go, **kw)

    def n(key, options=(), end=False):
        return N(p(d[key]), options, end=end)

    def swear(go='sworn'):
        return o('swear', go, weight='defining', do=['oath:' + line, 'give:noctis:trial_writ*1'], confirm=p(d['confirm']))

    decide = lambda: o('q_decide', 'decide')
    gives = lambda: o('q_gives', 'gives')
    costs = lambda: o('q_costs', 'costs')
    wants = lambda: o('q_wants', 'wants')
    rivals = lambda: o('q_rivals', 'rivals')
    base = ['char:' + slug, 'line:' + line, 'kind:oath', 'trigger:oath', 'lore']

    first = S(f'oath_{line}_first', slug, {
        'start': n('greet', [gives(), costs(), wants(), decide()]),
        'gives': n('gives', [costs(), wants(), rivals(), decide()]),
        'costs': n('costs', [gives(), wants(), rivals(), decide()]),
        'wants': n('wants', [gives(), costs(), rivals(), decide()]),
        'rivals': n('rivals', [o('q_r1', 'r1'), o('q_r2', 'r2'), decide()]),
        'r1': n('r1', [o('q_r2', 'r2'), o('q_more', 'again'), decide()]),
        'r2': n('r2', [o('q_r1', 'r1'), o('q_more', 'again'), decide()]),
        'again': n('again', [gives(), costs(), wants(), decide()]),
        'decide': n('decide', [swear(), o('q_more', 'again'),
                               o('q_refuse', 'refused', do=[f'flag:oath_{line}_refused'])]),
        'sworn': n('sworn', end=True),
        'refused': n('refused', end=True),
    }, tags=base + ['phase:first'])

    back = S(f'oath_{line}_return', slug, {
        'start': n('back', [swear(), o('q_plea', 'plea'), o('q_heard', 'heard'), o('q_leave', 'left')]),
        'plea': n('plea', [swear(), o('q_heard', 'heard'), o('q_leave', 'left')]),
        'heard': n('heard', [swear(), o('q_plea', 'plea'), o('q_leave', 'left')]),
        'sworn': n('back_sworn', end=True),
        'left': n('left', end=True),
    }, tags=base + ['phase:return', f'needs:flag:oath_{line}_refused'])

    own = S(f'oath_{line}_own', slug, {
        'start': n('own', [o('q_task', 'task'), o('q_secret', 'secret'), o('q_bye', 'bye')]),
        'task': n('task', [o('q_secret', 'secret'), o('q_bye', 'bye')]),
        'secret': n('secret', [o('q_a', 'a'), o('q_b', 'b')]),
        'a': n('a', end=True),
        'b': n('b', end=True),
        'bye': n('bye', end=True),
    }, tags=base + ['phase:own', 'needs:line:' + line])
    return [first, back, own]


def flag(line, who):
    return {f'oath_{line}_refused': f'the player stood before {who} in the Hall of Oaths and walked away without swearing'}
