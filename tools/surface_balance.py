"""Turns the long strata sequences of a surface rule into binary decision trees, without changing what any block becomes.

A surface rule is walked for every block below the surface of every column of a chunk. The Limiar and Gehena rules band whole biomes by height with
sequences of 90 and more `y_above -> block` items, so a block deep in a band read ninety conditions before it found its own. This pass cuts such a sequence
to about seven (docs/PERFORMANCE.md). It is a pure rewrite: every sequence it touches is checked against the original for every y from -64 to 320.

    python tools/surface_balance.py            # rewrite limiar.json and gehena.json noise settings in place, idempotent
    python tools/surface_balance.py --check    # exit 1 when a file still holds an unbalanced sequence

The generators (limiar_world.py, gehena_world.py) call balance() on their rule before writing it.
"""
import json
import sys
from pathlib import Path

MIN_ITEMS = 8
Y_RANGE = range(-64, 321)


def _band(item):
    """(anchor, block rule) when the item is `y_above absolute anchor -> block`, else None."""
    if item.get('type') != 'minecraft:condition':
        return None
    c = item['if_true']
    if c.get('type') != 'minecraft:y_above' or c.get('surface_depth_multiplier', 0) != 0 or c.get('add_stone_depth', False):
        return None
    a = c['anchor']
    if set(a) != {'absolute'} or item['then_run'].get('type') != 'minecraft:block':
        return None
    return a['absolute'], item


def _first(items, y):
    for it in items:
        if it.get('type') == 'minecraft:block':
            return it
        a, _ = _band(it)
        if y >= a:
            return it['then_run']
    return None


def _tree(eff, c):
    """The rule of eff, bands of strictly falling anchors, as a balanced tree."""
    if len(eff) == 1:
        return eff[0][1]
    mid = (len(eff) - 1) // 2
    upper = _tree(eff[:mid + 1], c)
    lower = _tree(eff[mid + 1:], c)
    head = {'type': 'minecraft:condition', 'if_true': eff[mid][1]['if_true'], 'then_run': upper}
    return {'type': 'minecraft:sequence', 'sequence': [head, lower]}


def _flat(rule, y):
    """Evaluates the y-only subset of rules this pass creates: a block, a sequence, a y_above condition."""
    t = rule['type']
    if t == 'minecraft:block':
        return rule
    if t == 'minecraft:sequence':
        for r in rule['sequence']:
            v = _flat(r, y)
            if v is not None:
                return v
        return None
    if t == 'minecraft:condition':
        return _flat(rule['then_run'], y) if y >= rule['if_true']['anchor']['absolute'] else None
    raise ValueError(t)


def balance_sequence(seq):
    """The balanced form of one sequence rule, or the rule itself when it is not a pure band list."""
    items = seq['sequence']
    if len(items) < MIN_ITEMS:
        return seq
    tail = items[-1] if items[-1].get('type') == 'minecraft:block' else None
    body = items[:-1] if tail else items
    bands = [_band(i) for i in body]
    if any(b is None for b in bands):
        return seq
    eff, low = [], None
    for a, it in bands:
        if low is None or a < low:      # a band whose anchor is not below an earlier one can never be reached
            eff.append((a, it))
            low = a
    if len(eff) < MIN_ITEMS // 2:
        return seq
    tree = _tree(eff, None)
    out = {'type': 'minecraft:sequence', 'sequence': [tree] + ([tail] if tail else [])}
    for y in Y_RANGE:
        want = _first(items, y)
        got = _flat(out, y)
        if json.dumps(want, sort_keys=True) != json.dumps(got, sort_keys=True):
            raise AssertionError(f'balance changed the block at y={y}')
    return out


def balance(rule):
    """The rule with every pure band sequence balanced, depth first."""
    if isinstance(rule, list):
        return [balance(r) for r in rule]
    if not isinstance(rule, dict):
        return rule
    out = {k: balance(v) for k, v in rule.items()}
    if out.get('type') == 'minecraft:sequence':
        out = balance_sequence(out)
    return out


def depth_sum(rule):
    """(sequence items, deepest chain of y_above) for the report."""
    n = 0
    if isinstance(rule, list):
        return sum(depth_sum(r) for r in rule)
    if isinstance(rule, dict):
        if rule.get('type') == 'minecraft:y_above':
            n += 1
        return n + sum(depth_sum(v) for v in rule.values())
    return 0


def longest(rule):
    """Length of the longest sequence in a rule."""
    if isinstance(rule, list):
        return max([longest(r) for r in rule] + [0])
    if isinstance(rule, dict):
        m = len(rule['sequence']) if rule.get('type') == 'minecraft:sequence' else 0
        return max([m] + [longest(v) for v in rule.values()])
    return 0


FILES = ['limiar', 'gehena']


def main(argv):
    root = Path(__file__).resolve().parent.parent / 'src/main/resources/data/noctis/worldgen/noise_settings'
    bad = 0
    for name in FILES:
        p = root / (name + '.json')
        raw = p.read_bytes()
        crlf = b'\r\n' in raw
        ns = json.loads(raw.decode('utf8'))
        before = ns['surface_rule']
        after = balance(before)
        print(f'{name}: longest sequence {longest(before)} -> {longest(after)}, y_above conditions {depth_sum(before)} -> {depth_sum(after)}')
        if after != before:
            bad += 1
            if '--check' not in argv:
                ns['surface_rule'] = after
                text = json.dumps(ns, indent=2) + '\n'
                p.write_bytes((text.replace('\n', '\r\n') if crlf else text).encode('utf8'))
    return 1 if bad and '--check' in argv else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
