"""Spell audit table (docs/POWERS.md): reads the grammar of the 144 bloodline arts out of Spellcraft.java and prints one row per art
with its shape, damage, range or size, cost, cooldown, statuses and two ratios (damage per energy, damage per second of cooldown).

  python tools/spell_table.py            print the markdown table of the bloodline arts to stdout
  python tools/spell_table.py --flags    print only the rows the audit flags (damage per energy far from its shape's norm)
  python tools/spell_table.py --write    rewrite the generated block between the markers in docs/POWERS.md
  python tools/spell_table.py --innate   print the damage table of the 15 innate powers at power multipliers 1.0, 1.5 and 3.0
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
# The innate powers (Innate.java): name, cost, cooldown in seconds, damage one foe takes in one cast at power 1.0, element, hits.
# Keep in step with the numbers in Innate.java; check_innate() below fails when a base number is missing from the source.
INNATE = [
    ('Vampire 1 Blood Tide', 10, 5, 9, 'BLOOD', '9 once (pierces, 16 foes)'),
    ('Vampire 2 Night Rush', 12, 7, 8, 'SHADOW', '8 once per foe passed'),
    ('Vampire 3 Gloom', 15, 13, 14, 'SHADOW', '2 a second for 7s'),
    ('Vampire 4 Crimson Ward', 20, 22, 3, 'BLOOD', '3 pulse; absorption 6'),
    ('Vampire 5 Soul Harvest', 32, 30, 12, 'BLOOD', '12 once (radius 9)'),
    ('Werewolf 1 Rending Howl', 10, 5, 7, 'PHYS', '7 once (cone)'),
    ('Werewolf 2 Pounce', 12, 7, 9, 'PHYS', '9 on landing'),
    ('Werewolf 3 Frost Roar', 15, 13, 5, 'FROST', '5 once (radius 8); freeze'),
    ('Werewolf 4 Iron Hide', 20, 22, 0, '-', 'ward: resistance II, absorption 6'),
    ('Werewolf 5 Moonquake', 32, 30, 12, 'PHYS', '10, 10 or 14 by ring: one shock per foe, 14 at the rim'),
    ('Hunter 1 Sunburst', 10, 5, 8, 'HOLY', '8 (x2 undead and vampires)'),
    ('Hunter 2 Wind Step', 12, 7, 8, 'SILVER', '8 from the snare (x1.5 cursed)'),
    ('Hunter 3 Inquest', 15, 13, 0, '-', 'reveal and mark'),
    ('Hunter 4 Sanctuary', 20, 22, 28, 'HOLY', '3.5 a second for 8s, unholy only'),
    ('Hunter 5 Judgment', 32, 30, 29, 'HOLY', '17 pillar + 3 a second for 4s'),
]
def innate_table():
    out = ['| Power | Cost / cd | Per cast at x1.0 | x1.5 | x3.0 | Per energy at x1.0 | What the number is |', '|---|---|---|---|---|---|---|']
    for n, c, cd, d, el, note in INNATE:
        out.append('| %s | %d / %ds | %s | %s | %s | %s | %s %s |' % (n, c, cd, ('%g' % d) if d else '-', ('%g' % (d * 1.5)) if d else '-', ('%g' % (d * 3)) if d else '-',
                   '%.2f' % (d / c) if d else '-', el, note))
    return '\n'.join(out)
def check_innate():
    src = (root / 'src/main/java/br/noctis/Innate.java').read_text(encoding='utf8')
    for need in ('hit(p, m, 9, Element.BLOOD)', 'hit(p, m, 8, Element.SHADOW)', 'hit(p, m, 12, Element.BLOOD)', 'hit(p, m, 7, Element.PHYS)', 'hit(p, m, 9, Element.PHYS)',
                 'hit(p, m, 5, Element.FROST)', '{10, 10, 14}', 'hit(p, m, 8, Element.HOLY)', 'hit(p, x, 8, Element.SILVER)', '3.5f, Element.HOLY', 'hit(p, m, 17, Element.HOLY)'):
        if need not in src: print('innate table out of step with Innate.java: missing', need, file=sys.stderr)
if __name__ == '__main__':
    if '--innate' in sys.argv:
        print(innate_table())
        check_innate()
        sys.exit(0)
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
