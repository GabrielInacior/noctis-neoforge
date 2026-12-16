"""Parser and emitter for the in-game Guide sources (tools/guide_src/*.txt). See docs/GUIDE.md.

A source file holds pages. Each text is written once in English and once in Brazilian Portuguese,
separated by ` ¦ ` (a broken bar). Lines:

  @page id | cat=<category> | icon=<item id> | unlock=<blood level> | see=a,b,c
  title: EN ¦ PT
  summary: EN ¦ PT
  # EN ¦ PT                     heading (large)
  ## EN ¦ PT                    sub heading
  EN ¦ PT                       paragraph (any line that starts with no directive)
  - EN ¦ PT                     bullet (consecutive bullets form one list)
  !tip EN ¦ PT                  callout; also !warn and !lore
  K| key | value                key/value row (consecutive rows form one block); a cell without ¦ is never translated
  T| head | head                table header, followed by R| rows
  R| cell | cell
  img: name | caption EN ¦ PT   picture textures/gui/guide/<name>.png (or oaths/<line> etc. with a slash)
  recipe: <result item id> [max]       recipe card(s) read from the shipped recipe JSON
  recipefile: <path under data/noctis/recipe>
  item: <item id> | EN ¦ PT     big rotating item card
  items: id id id               a row of item slots
  entity: <entity id> | EN ¦ PT live entity view
  boss: <kind 0..9>             boss card (numbers read from Dread)
  fiend: <fiend id>             bestiary card (numbers and drops read from Fiends and Spoils)
  arts: <pact 0..3> <common|bloodline id>
  bloodline: <id>
  rites: <id prefix>[,<id prefix>]
  alchemy: HEMOMANCY|CAULDRON|BENCH
  check: id id id               milestone checklist
  link: page                    a card that opens another page
  index: <category>             cards for every page of a category
  sep                           a gap

Inline: **bold**, `key`, [[page|label]] for a link. No percent specifiers (%s, %d). A leading = on a
text means "do not translate"."""
import json
import re
from pathlib import Path

SEP = ' ¦ '
ROOT = Path(__file__).resolve().parents[1]


class Block:
    def __init__(self, t, **kw):
        self.t = t
        self.kw = kw          # json fields that are not text
        self.texts = {}       # sub path -> (en, pt) ; '' is the main text


class Page:
    def __init__(self, id, cat):
        self.id = id
        self.cat = cat
        self.icon = 'grimorio'
        self.unlock = 0
        self.see = []
        self.title = None      # (en, pt)
        self.summary = ('', '')
        self.blocks = []
        self.banner = ''
        self.title_from = None  # (lang key prefix) when the title is another key copied per language


def split(text, strict=True, where=''):
    """'EN ¦ PT' to (en, pt). Without the bar: strict raises, otherwise the text is neutral (literal)."""
    if text.startswith('='):
        return ('=' + text[1:], '=' + text[1:])
    if SEP in text:
        en, pt = text.split(SEP, 1)
        return (en.strip(), pt.strip())
    if strict:
        raise ValueError('missing " ¦ " translation in %s: %r' % (where, text[:70]))
    return ('=' + text.strip(), '=' + text.strip())


def parse(path):
    pages = []
    cur = None
    pending = None   # current list / kv / table being collected
    where = lambda n: '%s:%d' % (path.name, n)

    def flush():
        nonlocal pending
        if pending is not None:
            cur.blocks.append(pending)
            pending = None

    def add(b):
        flush()
        cur.blocks.append(b)

    for n, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith('//'):
            continue
        if line.startswith('@page'):
            flush()
            parts = [x.strip() for x in line[5:].split('|')]
            cur = Page(parts[0], None)
            for kv in parts[1:]:
                k, v = kv.split('=', 1)
                if k == 'cat':
                    cur.cat = v
                elif k == 'icon':
                    cur.icon = v
                elif k == 'unlock':
                    cur.unlock = int(v)
                elif k == 'see':
                    cur.see = [s.strip() for s in v.split(',') if s.strip()]
                elif k == 'banner':
                    cur.banner = v
                else:
                    raise ValueError('%s unknown page option %s' % (where(n), k))
            pages.append(cur)
            continue
        if cur is None:
            raise ValueError('%s text before @page' % where(n))
        if line.startswith('title:'):
            cur.title = split(line[6:].strip(), True, where(n))
            continue
        if line.startswith('summary:'):
            cur.summary = split(line[8:].strip(), True, where(n))
            continue
        w = where(n)
        if line.startswith('## '):
            b = Block('h3'); b.texts[''] = split(line[3:], True, w); add(b)
        elif line.startswith('# '):
            b = Block('h'); b.texts[''] = split(line[2:], True, w); add(b)
        elif line.startswith('- '):
            if pending is None or pending.t != 'ul':
                flush(); pending = Block('ul'); pending.items = []
            pending.items.append(split(line[2:], True, w))
        elif line.startswith('!'):
            m = re.match(r'!(tip|warn|lore)\s+(.*)', line)
            if not m:
                raise ValueError('%s bad callout' % w)
            b = Block('callout', kind=m.group(1)); b.texts[''] = split(m.group(2), True, w); add(b)
        elif line.startswith('K|'):
            if pending is None or pending.t != 'kv':
                flush(); pending = Block('kv'); pending.rows = []
            cells = [c.strip() for c in line[2:].split(' | ')]
            if len(cells) != 2:
                raise ValueError('%s kv row needs 2 cells' % w)
            pending.rows.append([split(c, False, w) for c in cells])
        elif line.startswith('T|'):
            flush(); pending = Block('table'); pending.rows = []
            pending.head = [split(c.strip(), False, w) for c in line[2:].split(' | ')]
        elif line.startswith('R|'):
            if pending is None or pending.t != 'table':
                raise ValueError('%s R| without T|' % w)
            cells = [c.strip() for c in line[2:].split(' | ')]
            if len(cells) != len(pending.head):
                raise ValueError('%s row has %d cells, header %d' % (w, len(cells), len(pending.head)))
            pending.rows.append([split(c, False, w) for c in cells])
        elif re.match(r'(img|recipe|recipefile|item|items|entity|boss|fiend|arts|bloodline|rites|alchemy|check|link|index|web):', line):
            kind, rest = line.split(':', 1)
            rest = rest.strip()
            if kind == 'img':
                name, cap = (rest.split('|', 1) + [''])[:2]
                b = Block('img', src=name.strip())
                if cap.strip():
                    b.texts['cap'] = split(cap.strip(), True, w)
            elif kind in ('recipe', 'recipefile'):
                bits = rest.split()
                b = Block('recipe', **({'result': bits[0]} if kind == 'recipe' else {'id': bits[0]}))
                if len(bits) > 1:
                    b.kw['max'] = int(bits[1])
            elif kind in ('item', 'entity'):
                ident, txt = (rest.split('|', 1) + [''])[:2]
                b = Block(kind, id=ident.strip())
                if txt.strip():
                    b.texts[''] = split(txt.strip(), True, w)
            elif kind == 'items':
                b = Block('items', ids=rest.split())
            elif kind == 'boss':
                b = Block('boss', boss=int(rest))
            elif kind == 'fiend':
                b = Block('fiend', id=rest)
            elif kind == 'arts':
                pact, ln = rest.split()
                b = Block('arts', pact=int(pact), line=ln)
            elif kind == 'bloodline':
                b = Block('bloodline', line=rest)
            elif kind == 'rites':
                b = Block('rites', filter=rest)
            elif kind == 'alchemy':
                b = Block('alchemy', station=rest)
            elif kind == 'check':
                b = Block('check', steps=[{'id': s} for s in rest.split()])
            elif kind == 'link':
                b = Block('link', page=rest)
            elif kind == 'web':
                bits = rest.split()
                b = Block('web', what=bits[0], **({'pact': int(bits[1])} if len(bits) > 1 else {}))
            else:
                b = Block('index', cat=rest)
            add(b)
        elif line.strip() == 'sep':
            add(Block('sep'))
        else:
            b = Block('p'); b.texts[''] = split(line, True, w); add(b)
    flush()
    for p in pages:
        if p.title is None:
            raise ValueError('%s: page %s has no title' % (path.name, p.id))
    return pages


# ------------------------------------------------------------------------------------ emit

def tx(b, sub, en):
    """JSON text field value: the English text, or =text for a literal."""
    return en


def emit_page(p, keys):
    """Returns the page JSON dict. keys: collects {lang key: (en, pt)} for translatable text."""
    blocks = []
    for i, b in enumerate(p.blocks):
        o = {'t': b.t}
        o.update(b.kw)

        def put(sub, pair, field):
            en, pt = pair
            if en.startswith('=') or en == pt:
                o[field] = en if en.startswith('=') else '=' + en
                return
            keys['noctis.guide.%s.%d%s' % (p.id, i, '.' + sub if sub else '')] = pair
            o[field] = en

        if '' in b.texts:
            put('', b.texts[''], 'text')
        if 'cap' in b.texts:
            put('cap', b.texts['cap'], 'cap')
        if b.t == 'ul':
            items = []
            for j, pair in enumerate(b.items):
                en, pt = pair
                if en == pt:
                    items.append('=' + en)
                else:
                    keys['noctis.guide.%s.%d.%d' % (p.id, i, j)] = pair
                    items.append(en)
            o['items'] = items
        if b.t == 'kv':
            rows = []
            for r, row in enumerate(b.rows):
                cells = []
                for c, pair in enumerate(row):
                    en, pt = pair
                    if en.startswith('=') or en == pt:
                        cells.append(en if en.startswith('=') else '=' + en)
                    else:
                        keys['noctis.guide.%s.%d.%d.%d' % (p.id, i, r, c)] = pair
                        cells.append(en)
                rows.append(cells)
            o['rows'] = rows
        if b.t == 'table':
            head = []
            for c, pair in enumerate(b.head):
                en, pt = pair
                if en.startswith('=') or en == pt:
                    head.append(en if en.startswith('=') else '=' + en)
                else:
                    keys['noctis.guide.%s.%d.h%d' % (p.id, i, c)] = pair
                    head.append(en)
            o['head'] = head
            rows = []
            for r, row in enumerate(b.rows):
                cells = []
                for c, pair in enumerate(row):
                    en, pt = pair
                    if en.startswith('=') or en == pt:
                        cells.append(en if en.startswith('=') else '=' + en)
                    else:
                        keys['noctis.guide.%s.%d.%d.%d' % (p.id, i, r, c)] = pair
                        cells.append(en)
                rows.append(cells)
            o['rows'] = rows
        blocks.append(o)
    return {'blocks': blocks}


LINK = re.compile(r'\[\[([^\]|]*)(?:\|([^\]]*))?\]\]')


def links_of(text):
    return [m.group(1) for m in LINK.finditer(text)]


def check_markup(where, en, pt):
    """Cheap consistency checks between the two languages of one text."""
    errs = []
    if en.count('**') % 2 or pt.count('**') % 2:
        errs.append('%s: unbalanced ** (en %d, pt %d)' % (where, en.count('**'), pt.count('**')))
    if en.count('`') % 2 or pt.count('`') % 2:
        errs.append('%s: unbalanced backtick' % where)
    if sorted(links_of(en)) != sorted(links_of(pt)):
        errs.append('%s: link targets differ: %s vs %s' % (where, links_of(en), links_of(pt)))
    if re.search(r'%[sdf]', en + pt):
        errs.append('%s: contains a % format specifier' % where)
    if en.count('`') != pt.count('`'):
        errs.append('%s: keycap count differs' % where)
    return errs
