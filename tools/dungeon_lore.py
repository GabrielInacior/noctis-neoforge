"""Signs, books and plaques of the enriched dungeons (tools/dungeon_rich.py), English first, Portuguese beside it.

One `Lore` per structure. Every line the game shows is a translation key (`noctis.misc.<structure>.sign.<id>.<n>`, `.book.<id>.<n>`, `.line.<id>`): signs and
book pages carry {"translate": key}, so en_us is the source (tools/i18n.py reads it through tools/i18n_tables_rich.py) and pt_br is written here.

    python tools/dungeon_lore.py        merge the Portuguese of every rich_* profile into pt_br.json (idempotent)
"""
import importlib
import json
from pathlib import Path

LANG = Path(__file__).resolve().parents[1] / 'src/main/resources/assets/noctis/lang'
HERE = Path(__file__).resolve().parent


class Lore:
    def __init__(self, sid, signs, books, lines=None, notes=None):
        """notes: {layer theme: [sign ids]}: the small notices (bed numbers, orders, warnings) that run_spec hangs on the walls of every room of that theme."""
        self.sid, self.signs, self.books, self.lines = sid, signs, books, lines or {}
        self.notes = notes or {}
        self.prefix = f'noctis.misc.{sid}.'
        self.note_div, self.note_cap, self.placard_div = 12, 22, 30      # wall notes = area // note_div (at most note_cap), placards = area // placard_div; a profile may raise the density

    def sign_keys(self, sid):
        return [f'{self.prefix}sign.{sid}.{i}' for i in range(1, len(self.signs[sid][0]) + 1)]

    def book_keys(self, bid):
        return [f'{self.prefix}book.{bid}.{i}' for i in range(1, len(self.books[bid][2]) + 1)]

    def line(self, lid):
        return self.prefix + 'line.' + lid

    def keys(self):
        out = {}
        for sid, (en, pt) in self.signs.items():
            assert len(en) <= 4 and len(en) == len(pt), (self.sid, sid)
            for i, (a, b) in enumerate(zip(en, pt), 1):
                out[f'{self.prefix}sign.{sid}.{i}'] = (a, b)
        for bid, (title, author, pages) in self.books.items():
            for i, (a, b) in enumerate(pages, 1):
                out[f'{self.prefix}book.{bid}.{i}'] = (a, b)
        for lid, (a, b) in self.lines.items():
            out[self.prefix + 'line.' + lid] = (a, b)
        return out


def profiles():
    import sys
    sys.path.insert(0, str(HERE))
    for p in sorted(HERE.glob('rich_*.py')):
        m = importlib.import_module(p.stem)
        if hasattr(m, 'LORE'):
            from story_lore import fit_signs          # no sign line may be wider than the sign (90 pixels): it would be cut off in the world
            fit_signs(m.LORE)
            yield m


def all_keys():
    out = {}
    for m in profiles():
        out.update(m.LORE.keys())
    return out


def main():
    p = LANG / 'pt_br.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    n = 0
    ks = all_keys()
    for k, (en, pt) in ks.items():
        if d.get(k) != pt:
            d[k] = pt
            n += 1
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(len(ks), 'keys,', n, 'written to pt_br.json')


if __name__ == '__main__':
    main()
