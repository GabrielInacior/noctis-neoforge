"""The spoken lines of the Nemesis system: taunts, memories, in-fight barks, gloats, pleas, bribes, challenges, catchphrases.

    python tools/nemesis_lines.py [--check]

Sources: tools/nemesis_lines_house.py, _pack.py, _order.py (one bloc each: vampire Houses, werewolf Packs, hunter Orders) and
tools/nemesis_lines_flavor.py (a handful of lines for each of the nine factions). Every source is a dict category -> list of (English,
Brazilian Portuguese). Writes data/noctis/nemesis/lines.json (bloc -> category -> keys, read by NemesisLines.java) and the
noctis.nem.* keys of en_us.json and pt_br.json. It checks: both languages for every line, the same %N$s placeholders in both,
no line over 230 characters, at least the number of lines per category that NemesisLines.NEED asks for.

Placeholders (always passed, any may be unused): %1$s the player, %2$s when (today, yesterday, N days ago), %3$s what the player held,
%4$s the Nemesis' home, %5$s a companion or another name, %6$s the Nemesis' own weapon.
Categories ending +w need %3$s and are used only when the Nemesis knows what the player held.
"""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
LANG = root / 'src/main/resources/assets/noctis/lang'
OUT = root / 'src/main/resources/data/noctis/nemesis/lines.json'
BLOCS = ['house', 'pack', 'order']
PH = re.compile(r'%(\d)\$s')

# categories every bloc must have, with the least number of lines (see NemesisLines.use)
NEED = {
    'first': 10, 'catch': 24,
    'again.KILLED_YOU': 4, 'again.KILLED_YOU+w': 2, 'again.YOU_FLED': 4, 'again.YOU_FLED+w': 2, 'again.SPARED': 4, 'again.HUMILIATED': 4,
    'again.YOU_KILLED_KIN': 4, 'again.BETRAYED': 3, 'again.FAVOUR': 3, 'again.STOLE_FROM': 3, 'again.KILLED_FRIEND': 3,
    'again.BROKE_PROMISE': 3, 'again.USED_SILVER': 3, 'again.USED_FIRE': 3, 'again.USED_GARLIC': 3, 'again.DECLINED': 3,
    'again.HONOURED': 3, 'again.BRIBED': 3, 'again.BLACKMAILED': 3,
    'bark.hurt_low': 5, 'bark.hurt_high': 5, 'bark.vampire': 3, 'bark.wolf': 3, 'bark.hunter': 3, 'bark.mortal': 3,
    'bark.sword': 2, 'bark.axe': 2, 'bark.bow': 2, 'bark.silver': 2, 'bark.fire': 2, 'bark.bare': 2, 'bark.self_low': 5,
    'bark.minions': 3, 'bark.shield': 2, 'bark.armour': 2, 'bark.night': 2, 'bark.day': 2,
    'gloat': 6, 'respect': 5, 'last': 6, 'plea': 6, 'bribe.yes': 3, 'bribe.no': 3, 'surrender': 3, 'betrayal': 4,
    'challenge': 5, 'ambush': 5, 'hostage': 5, 'trap': 5, 'exec': 5, 'interrogate': 5, 'blackmail': 5, 'chase': 4,
    'rematch.KILLED_YOU': 3, 'rematch.YOU_FLED': 3, 'rematch.SPARED': 3,
    'deal': 5, 'duel.accept': 3, 'duel.decline': 3, 'paid': 3, 'freed': 3,
    # the depth round (tools/nemesis_lines_depth.py)
    'again.TOOK_FROM_YOU': 4, 'again.TOOK_FROM_YOU+w': 2, 'honour': 4, 'return': 4, 'bounty': 5, 'vengeance': 5, 'traitor': 4, 'ghost': 4,
}
FLAVOR_NEED = 8


def load(name):
    import importlib
    return importlib.import_module(name).LINES


def key(prefix, cat, i):
    return 'noctis.nem.%s.%s.%d' % (prefix, re.sub(r'[^A-Za-z0-9]+', '_', cat).strip('_').lower(), i + 1)


def check(prefix, cat, i, en, pt, errors):
    if sorted(PH.findall(en)) != sorted(PH.findall(pt)):
        errors.append('%s %s #%d: placeholders differ: %r / %r' % (prefix, cat, i + 1, en, pt))
    if len(en) > 230 or len(pt) > 260:
        errors.append('%s %s #%d: too long' % (prefix, cat, i + 1))
    if cat.endswith('+w') and '%3$s' not in en:
        errors.append('%s %s #%d: a +w line must use %%3$s' % (prefix, cat, i + 1))
    if not cat.endswith('+w') and '%3$s' in en:
        errors.append('%s %s #%d: only +w lines may use %%3$s' % (prefix, cat, i + 1))
    if len(en.split()) > 4 and en == pt:
        errors.append('%s %s #%d: Portuguese equals English' % (prefix, cat, i + 1))
    if re.search(r'\b(the|you|your)\b', pt.lower()) and not re.search(r'[áéíóúãõçê]', pt.lower()) and len(pt.split()) > 4:
        errors.append('%s %s #%d: Portuguese looks English: %r' % (prefix, cat, i + 1, pt))


def main():
    errors = []
    index = {}
    en_keys, pt_keys = {}, {}
    total = 0
    for bloc in BLOCS:
        lines = dict(load('nemesis_lines_' + bloc))
        lines.update(load('nemesis_lines_scenes').get(bloc, {}))
        lines.update(load('nemesis_lines_depth').get(bloc, {}))
        index[bloc] = {}
        for cat, need in NEED.items():
            have = len(lines.get(cat, []))
            if have < need:
                errors.append('%s %s: %d lines, need %d' % (bloc, cat, have, need))
        for cat in lines:
            if cat not in NEED:
                errors.append('%s: unknown category %s' % (bloc, cat))
        for cat, pairs in lines.items():
            ks = []
            seen = set()
            for i, (en, pt) in enumerate(pairs):
                check(bloc, cat, i, en, pt, errors)
                if en in seen:
                    errors.append('%s %s #%d: duplicate' % (bloc, cat, i + 1))
                seen.add(en)
                k = key(bloc, cat, i)
                en_keys[k], pt_keys[k] = en, pt
                ks.append(k)
                total += 1
            index[bloc][cat] = ks
    flavor = load('nemesis_lines_flavor')
    index['faction'] = {}
    for f, pairs in sorted(flavor.items()):
        if len(pairs) < FLAVOR_NEED:
            errors.append('faction %s: %d lines, need %d' % (f, len(pairs), FLAVOR_NEED))
        ks = []
        for i, (en, pt) in enumerate(pairs):
            check('f' + str(f), 'flavor', i, en, pt, errors)
            k = key('f%s' % f, 'flavor', i)
            en_keys[k], pt_keys[k] = en, pt
            ks.append(k)
            total += 1
        index['faction'][str(f)] = ks
    if len(flavor) != 9:
        errors.append('flavor lines needed for 9 factions, have %d' % len(flavor))
    for e in errors:
        print('ERROR', e)
    print('%d lines (%d keys per language), %d errors' % (total, len(en_keys), len(errors)))
    if errors:
        sys.exit(1)
    if '--check' in sys.argv:
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(index, ensure_ascii=False, indent=1, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    for code, add in (('en_us', en_keys), ('pt_br', pt_keys)):
        p = LANG / (code + '.json')
        d = json.loads(p.read_text(encoding='utf-8'))
        for k in [k for k in d if k.startswith('noctis.nem.')]:
            del d[k]
        d.update(add)
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    print('wrote', OUT.relative_to(root), 'and the noctis.nem.* keys')


if __name__ == '__main__':
    main()
