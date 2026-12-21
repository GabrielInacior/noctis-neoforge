"""Brazilian Portuguese for the English strings that the Nemesis systems build in Java (T.tr / T.n).

The corpus of spoken lines (noctis.nem.*) is written by tools/nemesis_lines.py. These are the other texts: persona origins, wants and fears,
weapons, tics, chronicle entries, memory reasons. English is the key (the same hash as tools/i18n.py); run

  python tools/nemesis_pt.py          merge the translations into pt_br.json (existing translations are kept)
  python tools/nemesis_pt.py --list   print the English strings that are used in the Java sources and have no translation here or in pt_br.json
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import i18n

LANG = i18n.LANG
PT = {}
exec(compile(open(Path(__file__).with_name('nemesis_pt_data.py'), encoding='utf8').read(), 'nemesis_pt_data.py', 'exec'))

def main():
    p = LANG / 'pt_br.json'
    pt = json.loads(p.read_text(encoding='utf8'))
    en = json.loads((LANG / 'en_us.json').read_text(encoding='utf8'))
    added = 0
    for e, t in PT.items():
        k = i18n.key(e)
        if k not in en:
            print('unused:', e)
            continue
        # the English value in en_us.json has no leading colour codes (the code adds them); the translation must not either
        t = t[len(i18n.lead(t)):]
        if pt.get(k) != t:
            pt[k] = t
            added += 1
    p.write_text(json.dumps(pt, sort_keys=True, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print('pt_br: %d keys written or changed' % added)
    if '--list' in sys.argv:
        for k, v in en.items():
            if k.startswith('noctis.t.') and k not in pt:
                print(k, '=', v)

main()
