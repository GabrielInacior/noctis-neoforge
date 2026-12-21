"""Spell audit table (docs/POWERS.md): reads the grammar of the 144 bloodline arts out of Spellcraft.java and prints one row per art
with its shape, damage, range or size, cost, cooldown, statuses and two ratios (damage per energy, damage per second of cooldown).

  python tools/spell_table.py            print the markdown table of the bloodline arts to stdout
  python tools/spell_table.py --flags    print only the rows the audit flags (damage per energy far from its shape's norm)
  python tools/spell_table.py --write    rewrite the generated block between the markers in docs/POWERS.md
"""
import re, sys
from pathlib import Path
root = Path(__file__).resolve().parents[1]
SRC = (root / 'src/main/java/br/noctis/Spellcraft.java').read_text(encoding='utf8')
LINES = ['Vesper', 'Strigoi', 'Lilin', 'Draugr', 'Frostfang', 'Moonhowl', 'Bloodmaw', 'Thornhide', 'Dawn', 'Gunwardens', 'Arcanum', 'Nightblade', 'Bjornheim']
ROW = re.compile(r's\(L, "([a-z_]+)", "([^"]+)", T\.n\("([^"]+)"\), Shape\.([A-Z]+), ([\d.]+)f?, ([\d.]+)f?, (\d+), (\d+), (\d+), (\d+), (\d+), C, "([^"]*)", "([^"]*)", "([^"]*)", "([^"]*)", "([^"]*)", "([^"]*)"\);')
def rows():
    line = 0
    for ln in SRC.splitlines():
        m = re.match(r'\s*(?:int )?L = (\d+)(?:, C = |;)', ln)
        if m: line = int(m.group(1))
        m = ROW.search(ln)
        if m:
            g = m.groups()
            yield dict(line=line, id=g[0], name=g[1], kind=g[2], shape=g[3], dmg=float(g[4]), size=float(g[5]), count=int(g[6]), dur=int(g[7]),
                       cost=int(g[8]), cd=int(g[9]), level=int(g[10]), sound=g[11], fx=g[12], self=g[13], summon=g[14], mods=g[15], info=g[16])
def total(r):
    return r['dmg'] * (r['count'] if r['shape'] in ('BOLT', 'NOVA', 'BURST', 'CHAIN') else 1) * (r['dur'] / 20 if r['shape'] == 'ZONE' else 1)
def table(only_flags=False):
    rs = list(rows())
    norm = {}
    for r in rs:
        if total(r) > 0: norm.setdefault(r['shape'], []).append(total(r) / r['cost'])
    med = {k: sorted(v)[len(v) // 2] for k, v in norm.items()}
    out = ['| Bloodline | Level | Art | Shape | Damage (total) | Range / size | Cost | Cooldown | Foe status | Self | Per energy |', '|---|---|---|---|---|---|---|---|---|---|---|']
    for r in rs:
        t = total(r)
        per = t / r['cost'] if t else 0
        flag = t and (per > med[r['shape']] * 1.7 or per < med[r['shape']] * .55)
        if only_flags and not flag: continue
        out.append('| %s | %d | %s | %s | %s | %s | %d | %ds | %s | %s | %s%s |' % (LINES[r['line']], r['level'], r['name'], r['shape'].lower(),
                   ('%g' % t) if t else '-', '%g' % r['size'] if r['size'] else '-', r['cost'], r['cd'], r['fx'] or '-', r['self'] or ('summon ' + r['summon'] if r['summon'] else '-'),
                   '%.2f' % per if t else '-', ' (flag)' if flag else ''))
    return '\n'.join(out), rs
if __name__ == '__main__':
    text, rs = table('--flags' in sys.argv)
    if '--write' in sys.argv:
        doc = root / 'docs/POWERS.md'
        s = doc.read_text(encoding='utf8')
        a, b = '<!-- ARTS:BEGIN -->', '<!-- ARTS:END -->'
        s = s[:s.index(a) + len(a)] + '\n' + text + '\n' + s[s.index(b):]
        doc.write_text(s, encoding='utf8')
        print('wrote %d rows' % len(rs))
    else:
        print(text)
        print(len(rs), 'arts', file=sys.stderr)
