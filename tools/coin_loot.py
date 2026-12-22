"""Chest loot pays in the mod's silver, not in emeralds (docs/TRADE.md). `python tools/coin_loot.py` rewrites every emerald entry of the
chest loot tables into coins (one emerald is 20 pennies); run it after any loot generator. `--check` (part of tools/check.py) fails if
an emerald is left. Ore drops are not touched: the emerald is still a gemstone."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHESTS = ROOT / 'src/main/resources/data/noctis/loot_table/chests'
PENNIES = 20


def span(entry):
    for f in entry.get('functions', []):
        if f.get('function') == 'minecraft:set_count':
            c = f['count']
            if isinstance(c, dict):
                return int(c['min']), int(c['max']), f
            return int(c), int(c), f
    return 1, 1, None


def convert(entry):
    lo, hi, f = span(entry)
    if hi * PENNIES <= 64:
        coin, a, b = 'noctis:silver_penny', lo * PENNIES, hi * PENNIES
    else:
        coin = 'noctis:silver_crown'
        a, b = max(1, round(lo * PENNIES / 100)), max(1, round(hi * PENNIES / 100))
    entry['name'] = coin
    count = a if a == b else {'type': 'minecraft:uniform', 'min': float(a), 'max': float(b)}
    if f is None:
        entry.setdefault('functions', []).append({'function': 'minecraft:set_count', 'count': count})
    else:
        f['count'] = count


def walk(node):
    found = 0
    if isinstance(node, dict):
        if node.get('type') == 'minecraft:item' and node.get('name') == 'minecraft:emerald':
            convert(node)
            found = 1
        for v in node.values():
            found += walk(v)
    elif isinstance(node, list):
        for v in node:
            found += walk(v)
    return found


def main():
    check = '--check' in sys.argv
    total, stale = 0, []
    for p in sorted(CHESTS.rglob('*.json')):
        raw = p.read_bytes()
        data = json.loads(raw)
        n = walk(data)
        if not n:
            continue
        total += n
        stale.append(p.relative_to(ROOT).as_posix())
        if not check:
            # keep the file's own layout: indentation, line endings and the final newline
            text = raw.decode('utf8')
            nl = '\r\n' if '\r\n' in text else '\n'
            lines = text.split(nl)
            indent = len(lines[1]) - len(lines[1].lstrip(' ')) if len(lines) > 1 else 0
            out = json.dumps(data, indent=indent or None, ensure_ascii=False, separators=None if indent else (',', ':'))
            if text.endswith(nl):
                out += '\n'
            p.write_bytes(out.replace('\n', nl).encode('utf8'))
    if check and stale:
        print(f'emeralds left in {len(stale)} chest tables, e.g. {stale[0]}: run python tools/coin_loot.py')
        sys.exit(1)
    print(f'coin loot: {total} emerald entries in {len(stale)} tables' + (' converted' if not check else ''))


if __name__ == '__main__':
    main()
