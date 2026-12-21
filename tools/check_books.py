"""Consistency of the books of phase 7b (run after tools/book_pass.py, tools/book_loot.py and the lang tools; exit 1 on errors).

    python tools/check_books.py [--quiet]

  1. every structure of book_lore.CONVERTED has a tools/book_texts/<id>.txt, parsed without problems (tools/book_texts.problems);
  2. every page, title and byline key of every volume and of every profile book is in en_us.json and pt_br.json, and the pt_br text differs from the English one;
  3. every lectern of every template holds a written book whose pages are keys of the structure, with a translatable name and byline and an empty author (no English string can show in pt_br);
  4. every volume has a lectern in some template, or is handed out by a loot wrapper (tools/book_loot.py), or has `loot: 0` and a lectern;
  5. every `noctis:chests/books/...` table named by a chest exists, and every key a wrapper uses exists in both languages;
  6. the lecterns of the seven Limiar cave pieces (`data/noctis/structure/cave/*.nbt`) follow rule 3 and have every page, title and byline key in both languages;
  7. English words inside Portuguese pages and Portuguese words inside English pages (a heuristic; reported as warnings).
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import book_items as BI  # noqa: E402
import book_lore as BL  # noqa: E402
import book_pass as BP  # noqa: E402
import book_texts as BT  # noqa: E402
import nbtlib as nb  # noqa: E402

ROOT = HERE.parent
LANG = ROOT / 'src/main/resources/assets/noctis/lang'
LOOT = ROOT / 'src/main/resources/data/noctis/loot_table/chests/books'
STRUCT = BP.STRUCT
EN_W = re.compile(r'\b(the|and|which|was|were|with|from|your|their|this|that)\b', re.I)
PT_W = re.compile(r'\b(uma|que|não|para|com|dos|das|você|nos|mais|pelo|pela|ele|ela)\b', re.I)


def main():
    en = json.loads((LANG / 'en_us.json').read_text(encoding='utf-8'))
    pt = json.loads((LANG / 'pt_br.json').read_text(encoding='utf-8'))
    errs, warns = [], []
    nv = npg = nlect = nloot = 0
    for sid in sorted(BL.CONVERTED):
        src = BL.Src(sid)
        for sev, t in BT.problems(sid, src):
            (errs if sev == 'error' else warns).append(f'{sid}: {t}')
        try:
            ks = BL.keys(src)
        except Exception as e:  # noqa: BLE001
            errs.append(f'{sid}: {type(e).__name__} {e}')
            continue
        for k, (a, b) in ks.items():
            if k not in en or k not in pt:
                errs.append(f'{k}: missing in {"en_us" if k not in en else "pt_br"}')
                continue
            if en[k] != a or pt[k] != b:
                errs.append(f'{k}: lang file differs from the source (run dungeon_lore.py, castle_lore.py and i18n.py)')
            if pt[k] == en[k] and len(en[k]) > 24:
                errs.append(f'{k}: pt_br equals en_us')
            if '.vol.' in k and k.rsplit('.', 1)[1].isdigit():
                if len(PT_W.findall(en[k])) >= 3:
                    warns.append(f'{k}: Portuguese words on an English page')
                if len(EN_W.findall(pt[k])) >= 3:
                    warns.append(f'{k}: English words on a Portuguese page')
        vols = BL.volumes(src)
        nv += len(vols)
        npg += sum(len(v['pages']) for v in vols)
        held = set()
        files = [p for _n, fs in BP.units(sid) for p in fs]
        for p in files:
            f = nb.load(p)
            for b in f['blocks']:
                n = b.get('nbt')
                if n is None:
                    continue
                if str(n.get('id')) == 'minecraft:lectern' and 'Book' in n:
                    nlect += 1
                    c = n['Book']['components']
                    cont = c['minecraft:written_book_content']
                    keys = [str(x['raw']['translate']) for x in cont['pages']]
                    if str(cont['author']) != '' or 'minecraft:custom_name' not in c or 'minecraft:lore' not in c:
                        errs.append(f'{p.name}: a lectern book with a plain author or no translatable name')
                    for k in keys + list(BI.name_keys(keys[0])):
                        if k not in en:
                            errs.append(f'{p.name}: lectern key {k} not in en_us')
                    m = re.search(r'\.vol\.([^.]+)\.\d+$', keys[0])
                    if m:
                        held.add(m.group(1))
                lt = str(n.get('LootTable', ''))
                if lt.startswith('noctis:chests/books/'):
                    w = LOOT / lt[len('noctis:chests/books/'):]
                    if not w.with_suffix('.json').exists():
                        errs.append(f'{p.name}: loot table {lt} has no file')
                    else:
                        nloot += 1
        wrapped = set()
        d = LOOT / sid
        if d.exists():
            for w in d.glob('*.json'):
                txt = w.read_text(encoding='utf-8')
                for k in re.findall(r'"translate": "([^"]+)"', txt):
                    if k not in en or k not in pt:
                        errs.append(f'{w.name}: key {k} missing')
                    m = re.search(r'\.vol\.([^.]+)\.\d+$', k)
                    if m:
                        wrapped.add(m.group(1))
        for v in vols:
            if v['id'] not in held and v['id'] not in wrapped:
                errs.append(f'{sid}/{v["id"]}: neither on a lectern nor in a loot wrapper')
    # the seven cave pieces of the Limiar (tools/limiar_cave_pieces.py) are not in book_lore.CONVERTED: their books are held to the same rule (item 3 above)
    for p in sorted((STRUCT / 'cave').glob('*.nbt')):
        f = nb.load(p)
        for b in f['blocks']:
            n = b.get('nbt')
            if n is None or str(n.get('id')) != 'minecraft:lectern' or 'Book' not in n:
                continue
            nlect += 1
            c = n['Book']['components']
            cont = c['minecraft:written_book_content']
            keys = [str(x['raw']['translate']) for x in cont['pages']]
            if str(cont['author']) != '' or 'minecraft:custom_name' not in c or 'minecraft:lore' not in c:
                errs.append(f'cave/{p.name}: a lectern book with a plain author or no translatable name')
                continue
            for k in keys + list(BI.name_keys(keys[0])):
                if k not in en or k not in pt:
                    errs.append(f'cave/{p.name}: lectern key {k} missing in {"en_us" if k not in en else "pt_br"}')
                elif pt[k] == en[k] and len(en[k]) > 24:
                    errs.append(f'cave/{p.name}: {k}: pt_br equals en_us')
            nv += 1
            npg += len(keys)
    for w in warns[:40]:
        print('warn', w)
    for e in errs[:80]:
        print('error', e)
    print(f'{nv} volumes, {npg} pages; {nlect} lecterns checked, {nloot} chests with book loot; {len(errs)} errors, {len(warns)} warnings')
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main()
