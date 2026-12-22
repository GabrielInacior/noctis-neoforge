"""Volumes: the notices of a structure, bound into short books that stand on lecterns (docs/INTERIORS_STRUCTURES.md, phase 7).

Phases 4 to 6 hung 100 to 190 wall signs in each large building. The owner asked for books instead (20/12/2026). This module is the text side of that rework:

    src = Src('ember_bastion')            # a Lore (or the castle's module) read through one interface
    labels(src)                           # the few sign ids that stay on walls: a room name, a door label, a warning
    volumes(src)                          # every other notice of the structure, grouped by set (a purpose such as war or sleep, or a numbered family such as pew0..pew13)
                                          # and bound into books of three to seven pages: one title page and two to six pages of entries
    keys(src)                             # {translation key: (English, Portuguese)} of every page, `<prefix>vol.<volume id>.<page>`

Sets: the notices of `lore.notes[theme]` are a set per theme; unpooled sign ids that end in a number (`pw0`, `seat12`) are a set per stem; the other unpooled ids are room labels.
A structure that has only themed notices (the single templates of tools/story_pass.py) keeps `LABEL_K[sid]` of them as labels: the shortest of each theme in turn, so there is about one
per room or door. A set of fewer than four notices joins the structure's `misc` volume ("Loose Notes"). Entries of a themed set are prose and are joined into running lines
with a dash in front; entries of a numbered family (pew registers, tomb inscriptions) keep the line breaks of their sign, one blank line between entries.

The English and Portuguese texts are the ones of the signs (already paired and checked by `story_lore.even`); only the titles, the title-page text and the authors are written here.
The lectern's `title` and `author` fields are plain strings and cannot be translated: they show only on the item when a reader lifts the book, so the title page repeats them as
translated text and is what the reader sees first.
"""
import importlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from story_lore import pxwrap  # noqa: E402

PAGE_W = 114          # pixels of a book page's text
PAGE_LINES = 14       # lines used per page (a book page shows 14)
MAX_BODY = 6          # entry pages in a volume (plus the title page)
# the dungeon-engine buildings have a dozen or more tiles of many rooms each: their pools are bound into thinner volumes so that a lectern can stand every few rooms
PAGE_LINES_OF = {'plague_asylum': 9, 'blood_citadel': 9, 'black_cathedral': 9, 'crimson_castle': 9, 'gallows_fort': 9}
BODY_CAP = {'plague_asylum': 2, 'blood_citadel': 2, 'black_cathedral': 2, 'crimson_castle': 2, 'gallows_fort': 2, 'werewolf_den': 3}
MIN_BODY = 2
MIN_SET = 4           # a set with fewer notices joins the misc volume

# purpose -> (title, titulo, text of the title page, texto da pagina de titulo). Titles stay under 32 characters, with " II" when a set needs two volumes.
THEME = {
    'hall': ('House Notices', 'Avisos da Casa', 'What hung on the walls of this house, copied out before the paint took it.', 'O que pendia nas paredes desta casa, copiado antes que a tinta o levasse.'),
    'sleep': ('Dormitory Rota', 'Escala do Dormitório', 'Beds, hours and the rules of those who sleep here.', 'Camas, horários e as regras de quem dorme aqui.'),
    'store': ("Steward's Tally", 'Contagem do Despenseiro', 'What the stores hold, who may take it and what it costs.', 'O que os depósitos guardam, quem pode levar e quanto custa.'),
    'war': ('Orders of the Watch', 'Ordens da Guarda', 'Standing orders of the armoury and the yard, in the order they were posted.', 'Ordens permanentes da armaria e do pátio, na ordem em que foram afixadas.'),
    'holy': ('Book of Rubrics', 'Livro de Rubricas', 'The rules of the altar, kept for whoever kneels at it.', 'As regras do altar, guardadas para quem se ajoelha diante dele.'),
    'feast': ('Kitchen Slate', 'Lousa da Cozinha', 'The rules of the hall and the table, as the cook chalked them.', 'As regras do salão e da mesa, como a cozinha as riscou a giz.'),
    'study': ('Reading-Room Rules', 'Regras da Sala de Leitura', 'What the readers were told at the door, and what they were told twice.', 'O que se dizia aos leitores à porta, e o que se dizia duas vezes.'),
    'crypt': ("Gravekeeper's Count", 'Contagem do Coveiro', 'The count of the dead and the rules for visiting them.', 'A contagem dos mortos e as regras para visitá-los.'),
    'service': ('Household Orders', 'Ordens da Casa', 'How the house is kept: kitchens, laundries, stairs and stores.', 'Como a casa é mantida: cozinhas, lavanderias, escadas e depósitos.'),
    'living': ("Residents' Book", 'Livro dos Residentes', 'The rules of the rooms where people lived, and the habits they left behind.', 'As regras dos quartos onde se vivia, e os hábitos que deixaram.'),
    'moot': ('Words of the Moot', 'Palavras da Assembleia', 'What is said once, at the Moot, and what is never said.', 'O que se diz uma vez, na Assembleia, e o que nunca se diz.'),
    'whelping': ('Whelping-Hall Rules', 'Regras da Sala dos Filhotes', 'Rules for the hall where the pups sleep. Read them quietly.', 'Regras para a sala onde os filhotes dormem. Leia-as em voz baixa.'),
    'larder': ('Larder Tally', 'Contagem da Despensa', 'What hangs, what is salted and what is for the pups.', 'O que pende, o que é salgado e o que é para os filhotes.'),
    'pool': ('Watch of the Moon Pool', 'Vigília do Poço da Lua', 'What the pool is said to show, and what it was asked.', 'O que se diz que o poço mostra, e o que lhe foi perguntado.'),
    'hoard': ('The Hoard Count', 'Contagem do Tesouro', 'What was taken, from whom, and who may claim it back.', 'O que foi tomado, de quem, e quem pode reivindicá-lo.'),
    'vault': ('Vault Notes', 'Notas do Cofre', 'What is kept apart, and why it is kept with gloves.', 'O que se guarda à parte, e por que se guarda com luvas.'),
    'misc': ('Loose Notes', 'Notas Soltas', 'Small notices of this house, gathered into one cover.', 'Pequenos avisos desta casa, reunidos numa só capa.'),
}
# numbered families of the dungeon-engine buildings: stem -> (title, titulo, page text, texto)
GROUP = {
    'black_cathedral': {
        'pw': ('The Pew Register', 'Registro dos Bancos', 'Which family keeps which pew, and what is owed on it.', 'Qual família guarda qual banco, e o que se deve por ele.'),
        'st': ('Stall Assignments', 'Designação dos Assentos', 'Who sits where in the choir, and who is not to be asked to sing.', 'Quem se senta onde no coro, e quem não deve ser convidado a cantar.'),
        'cf': ('Confessional Rota', 'Escala dos Confessionários', 'Whose booth is open on which day.', 'Qual cabine está aberta em qual dia.'),
        'tb': ('Book of Tombs', 'Livro dos Túmulos', 'The inscriptions of the crypt, copied for those who cannot go down.', 'As inscrições da cripta, copiadas para quem não pode descer.'),
        'dk': ('Scriptorium Desks', 'Mesas do Scriptorium', 'Whose desk holds which work.', 'Qual mesa guarda qual obra.'),
        'vs': ('Vestry Press List', 'Lista do Armário da Sacristia', 'What is in the vestry press, and what is not to be touched.', 'O que há no armário da sacristia, e o que não se deve tocar.'),
        'fn': ('Book of the Font', 'Livro da Pia', 'The names given at the font, and what the water answered.', 'Os nomes dados na pia, e o que a água respondeu.'),
        'os': ('Ossuary Rows', 'Fileiras do Ossuário', 'The rows of the ossuary and their count, recounted.', 'As fileiras do ossuário e sua contagem, recontada.'),
    },
    'werewolf_den': {
        'seat': ('Seats of the Moot', 'Assentos da Assembleia', 'Whose seat is whose.', 'De quem é cada assento.'),
        'vote': ('Votes of the Moot', 'Votos da Assembleia', 'What the Moot decided, and by how many.', 'O que a Assembleia decidiu, e por quantos votos.'),
        'troph': ('The Trophy Tally', 'Contagem dos Troféus', 'What hangs on the Moot wall, and who took it.', 'O que pende na parede da Assembleia, e quem o tomou.'),
        'pup': ('Names of the Pups', 'Nomes dos Filhotes', 'Who is who in the whelping hall.', 'Quem é quem na sala dos filhotes.'),
        'rule': ('Rules of the Whelping Hall', 'Regras da Sala dos Filhotes', 'Milk, teeth and lullabies, in the order of the nights.', 'Leite, dentes e canções de ninar, na ordem das noites.'),
        'hang': ('The Hanging Tally', 'Contagem dos Pendurados', 'What hangs in the larder, and for how many days.', 'O que pende na despensa, e por quantos dias.'),
        'cask': ('Cask Marks', 'Marcas dos Barris', 'What is in each cask, and what to do before opening it.', 'O que há em cada barril, e o que fazer antes de abri-lo.'),
        'rune': ('Rune Hide', 'Couro das Runas', 'The runes scratched over the pool, and what each one means.', 'As runas riscadas sobre o poço, e o que cada uma significa.'),
        'offer': ('Offerings at the Pool', 'Oferendas no Poço', 'What was left at the pool, and for whom.', 'O que foi deixado no poço, e para quem.'),
        'hunter': ('The Taken: Their Names', 'Os Tomados: Seus Nomes', 'The hunters who did not go home, and what they left.', 'Os caçadores que não voltaram para casa, e o que deixaram.'),
        'tun': ('Tunnel Marks', 'Marcas dos Túneis', 'What is scratched in the tunnels, and what it means to turn back.', 'O que está riscado nos túneis, e o que significa voltar.'),
    },
}
# author of a set: AUTHOR[sid][set key or '*']; the single templates take the author of the book of the same purpose, or of their first book
AUTHOR = {
    'black_cathedral': {'*': 'Sacristan Isidore', 'tb': 'Brother Tomas the Quiet', 'os': 'Brother Tomas the Quiet', 'dk': 'Brother Anselm Reed', 'fn': 'Deacon Corvin Pale', 'cf': 'Deacon Corvin Pale'},
    'blood_citadel': {'*': 'Treasurer Halloran', 'war': 'Captain Vesna Kroll', 'holy': 'Mother Agathe', 'crypt': 'Sister Imelda', 'living': 'Sister Imelda', 'service': 'Warden Oswin Hale'},
    'plague_asylum': {'*': 'Matron Hester Vane', 'service': 'Orderly Brick', 'crypt': 'Orderly Brick', 'holy': 'Father Ambrose', 'living': 'Nurse Odile Crane'},
    'gallows_fort': {'*': 'Captain Roan Ashby', 'service': 'Edda Fenn', 'holy': 'Chaplain Odo', 'crypt': 'Hob Pell', 'living': 'Sergeant Ilse Marrow'},
    'werewolf_den': {'*': 'Ingrun the Skald', 'seat': 'Old Marit', 'vote': 'Hild', 'troph': 'Old Marit', 'pup': 'Sigrid', 'rule': 'Sigrid', 'offer': 'Oona Who Answers', 'pool': 'Oona Who Answers',
                     'hunter': 'Old Marit', 'tun': 'Eirik the Scout', 'moot': 'Hrodulf', 'whelping': 'Sigrid', 'hoard': 'Hrodulf', 'vault': 'Hrodulf'},
    'crimson_castle': {'*': 'Osric Vane', 'war': 'Marshal Caius Vell', 'service': 'Mother Hesk', 'crypt': 'Brother Anselm', 'living': 'Ines Marrow', 'holy': 'Brother Aldwin'},
}
# single templates: how many of their themed notices stay on the walls as labels (about one per room or door; the shortest of each theme in turn)
LABEL_K = {
    'ember_bastion': 18, 'ashen_warren': 15, 'blood_cathedral': 24, 'bloodmaw_camp': 4, 'cinder_palace': 24, 'dawn_bastion': 15, 'dawn_chapel': 13, 'frost_longhouse': 13,
    'gunwarden_watchtower': 8, 'ivory_keep': 20, 'lantern_hospice': 4, 'lilin_spire': 4, 'nightblade_hideout': 6, 'penitent_monastery': 24, 'seraph_gate': 15, 'sunken_cathedral': 6,
    'thorn_court': 24, 'thornhide_grove': 8, 'vesper_manor': 24, 'vharn_citadel': 13, 'vigil_chapel': 3, 'winter_lodge': 4, 'winter_moot': 4,
}
# structures whose templates went through tools/book_pass.py: their signs are the labels only and their lang keys are the labels and the volumes. A structure joins this set in the
# commit that converts its templates, so every commit is consistent (a template that still carries its old notices keeps their keys).
CONVERTED = {
    'ember_bastion', 'ashen_warren', 'bloodmaw_camp', 'dawn_bastion', 'dawn_chapel', 'frost_longhouse', 'gunwarden_watchtower', 'ivory_keep', 'lantern_hospice', 'lilin_spire', 'nightblade_hideout', 'vigil_chapel', 'winter_lodge', 'winter_moot', 'thornhide_grove', 'vesper_manor', 'vharn_citadel', 'seraph_gate', 'sunken_cathedral', 'blood_cathedral', 'cinder_palace', 'penitent_monastery', 'thorn_court',
    'plague_asylum', 'blood_citadel', 'black_cathedral', 'crimson_castle', 'gallows_fort', 'werewolf_den',   # part B: the dungeon-engine buildings
}
THEME_ORDER = ['war', 'store', 'sleep', 'holy', 'study', 'feast', 'crypt', 'hall', 'service', 'living']


class Src:
    """A Lore, or the castle's module, behind one interface: sid, prefix, signs {id: ([en lines], [pt lines])}, notes {theme: [ids]}, books {id: (title, author, pages)}, story."""

    def __init__(s, sid):
        s.sid = sid
        if sid == 'crimson_castle':
            import castle_lore as CL
            s.prefix, s.signs, s.notes, s.books, s.story = CL.PREFIX, CL.SIGNS, CL.notes, CL.BOOKS, None
        else:
            m = importlib.import_module('rich_' + sid)
            L = m.LORE
            s.prefix, s.signs, s.notes, s.books, s.story = L.prefix, L.signs, L.notes, L.books, getattr(m, 'STORY', None)
        # an id belongs to the first theme that lists it
        s.theme_of = {}
        for t, ids in s.notes.items():
            for i in ids:
                s.theme_of.setdefault(i, t)
        s.named = [i for i in s.signs if i not in s.theme_of]


def _family(i):
    m = re.match(r'^(.*?)(\d+)$', i)
    return m.group(1) if m and m.group(1) else None


def labels(src):
    """The sign ids that stay on walls."""
    cached = getattr(src, '_labels', None)
    if cached is not None:
        return cached
    out = [i for i in src.named if _family(i) is None]
    if not out and src.sid in LABEL_K:                       # a single template with themed notices only
        pool = sum(len(v) for v in src.notes.values())
        k = max(3, min(round(.75 * LABEL_K[src.sid]), round(.35 * pool)))      # most of the notices go into books; the rest stay on the walls as labels
        lists = {t: sorted([i for i in ids if src.theme_of.get(i) == t and len(src.signs[i][0]) <= 3],
                           key=lambda i: (sum(len(x) for x in src.signs[i][0]), i)) for t, ids in src.notes.items()}
        order = [t for t in THEME_ORDER if t in lists] + [t for t in lists if t not in THEME_ORDER]
        while len(out) < k and any(lists.values()):
            for t in order:
                if lists[t] and len(out) < k:
                    out.append(lists[t].pop(0))
    src._labels = out
    return out


def sets(src):
    """{set key: [ids]} of the notices that are not labels, in a stable order; the key is a theme or a family stem."""
    lab = set(labels(src))
    out = {}
    for i in src.signs:
        if i in lab:
            continue
        t = src.theme_of.get(i)
        k = t if t is not None else _family(i)
        if k is None:
            continue
        out.setdefault(k, []).append(i)
    return out


def set_of(src):
    """{sign id: set key} for every id a volume or a label covers (after the misc merge, the original key: a lectern is placed near the signs of the original set)."""
    m = {}
    for k, ids in sets(src).items():
        for i in ids:
            m[i] = k
    return m


def author(src, key):
    a = AUTHOR.get(src.sid, {})
    if key in a:
        return a[key]
    if src.story:
        for bid, purpose in src.story.get('books', []):
            if purpose == key and bid in src.books:
                return src.books[bid][1]
    if '*' in a:
        return a['*']
    return next(iter(src.books.values()))[1] if src.books else 'Unsigned'


def _titles(src, key):
    g = GROUP.get(src.sid, {})
    if key in g:
        return g[key]
    return THEME.get(key) or THEME['misc']


def _entry(src, i, mode):
    en, pt = src.signs[i]
    if mode == 'lines':
        return '\n'.join(en), '\n'.join(pt), len(en), len(pt)
    te, tp = ' '.join(en), ' '.join(pt)
    return '- ' + te, '- ' + tp, len(pxwrap('- ' + te, PAGE_W)), len(pxwrap('- ' + tp, PAGE_W))


def _wrapped(text, mode):
    """Number of lines a page text takes."""
    return text.count('\n') + 1 if mode == 'lines' else len(pxwrap(text, PAGE_W))


def _pack(src, ids, mode):
    """Entries into pages: [(en text, pt text)], each page at most PAGE_LINES lines in both languages."""
    pages, cur_e, cur_p, ne, np_ = [], [], [], 0, 0
    gap = 1 if mode == 'lines' else 0
    PAGE_LINES = PAGE_LINES_OF.get(src.sid, globals()['PAGE_LINES'])
    for i in ids:
        e, p, le, lp = _entry(src, i, mode)
        add_e, add_p = le + (gap if cur_e else 0), lp + (gap if cur_p else 0)
        if cur_e and (ne + add_e > PAGE_LINES or np_ + add_p > PAGE_LINES):
            pages.append(('\n\n'.join(cur_e) if gap else '\n'.join(cur_e), '\n\n'.join(cur_p) if gap else '\n'.join(cur_p)))
            cur_e, cur_p, ne, np_ = [], [], 0, 0
            add_e, add_p = le, lp
        cur_e.append(e)
        cur_p.append(p)
        ne += add_e
        np_ += add_p
    if cur_e:
        pages.append(('\n\n'.join(cur_e) if gap else '\n'.join(cur_e), '\n\n'.join(cur_p) if gap else '\n'.join(cur_p)))
    if len(pages) < MIN_BODY and len(ids) >= 2:                 # a book has at least a title page and two pages: a short set is split in half
        h = len(ids) // 2
        pages = _pack(src, ids[:h], mode) + _pack(src, ids[h:], mode)
    return pages


ROMAN = ['', ' I', ' II', ' III', ' IV', ' V', ' VI', ' VII', ' VIII', ' IX', ' X', ' XI', ' XII']


def volumes(src):
    """[dict(id, sets, title, titulo, author, pages=[(en, pt)])]; page 1 is the title page."""
    cached = getattr(src, '_vols', None)
    if cached is not None:
        return cached
    import book_texts
    authored = book_texts.load(src.sid)             # phase 7b: the volumes are written by hand (tools/book_texts/<id>.txt); the packer below is the fallback of a structure with no text yet
    if authored is not None:
        src._vols = authored
        return authored
    groups = sets(src)
    big = {k: v for k, v in groups.items() if len(v) >= MIN_SET}
    small = {k: v for k, v in groups.items() if len(v) < MIN_SET}
    bound = []                                          # (key, ids, mode, member sets)
    for k, ids in big.items():
        bound.append((k, ids, 'lines' if k in GROUP.get(src.sid, {}) else 'join', [k]))
    rest = [i for ids in small.values() for i in ids]
    if rest:
        if len(rest) < 2 and bound:                     # one stray notice: it joins the smallest volume of the building
            k, ids, mode, mem = min(bound, key=lambda b: len(b[1]))
            bound[bound.index((k, ids, mode, mem))] = (k, ids + rest, mode, mem + [x for x in small])
        else:
            bound.append(('misc', rest, 'join', list(small)))
    out = []
    for key, ids, mode, members in bound:
        body = _pack(src, ids, mode)
        n_vol = max(1, -(-len(body) // BODY_CAP.get(src.sid, MAX_BODY)))
        per = -(-len(body) // n_vol)
        chunks = [body[i * per:(i + 1) * per] for i in range(n_vol)]
        if len(chunks) > 1 and len(chunks[-1]) < MIN_BODY:
            last = chunks.pop()
            chunks[-1] = chunks[-1] + last
        chunks = [c for c in chunks if c]
        t_en, t_pt, intro_en, intro_pt = _titles(src, key)
        who = author(src, key)
        for n, ch in enumerate(chunks):
            suffix = ROMAN[n + 1] if len(chunks) > 1 else ''
            title, titulo = t_en + suffix, t_pt + suffix
            assert len(title) <= 32 and len(titulo) <= 32, (src.sid, key, title, titulo)
            vid = f'{key}{n + 1}' if len(chunks) > 1 else key
            first = (f'{title}\n\n{intro_en}\n\nSet down by {who}.', f'{titulo}\n\n{intro_pt}\n\nRegistrado por {who}.')
            out.append(dict(id=vid, sets=list(members), title=title, titulo=titulo, author=who, pages=[first] + ch))
    src._vols = out
    return out


def vol_keys(src, v):
    return [f'{src.prefix}vol.{v["id"]}.{i}' for i in range(1, len(v['pages']) + 1)]


def by_line(author_en, author_pt):
    """The lore line under a book's name: 'By X' / 'Por X' (an unsigned book says so)."""
    if author_en == 'Unsigned':
        return ('Unsigned', 'Sem assinatura')
    # Portuguese contracts the article: "Por O Sineiro" is "Pelo Sineiro"
    head, _, rest = author_pt.partition(' ')
    by = {'O': 'Pelo', 'A': 'Pela', 'o': 'Pelo', 'a': 'Pela'}.get(head)
    return (f'By {author_en}', f'{by} {rest}' if by and rest else f'Por {author_pt}')


def keys(src):
    """{key: (en, pt)}: the pages of every volume, the name and byline of every volume, and the name and byline of every book the profile authors."""
    import book_names
    out = {}
    for v in volumes(src):
        for k, pg in zip(vol_keys(src, v), v['pages']):
            out[k] = pg
        base = f'{src.prefix}vol.{v["id"]}'
        out[base + '.title'] = (v['title'], v['titulo'])
        out[base + '.by'] = by_line(v['author'], v.get('autor') or book_names.AUTHOR.get(v['author'], v['author']))
    for bid, (title, author, _pages) in src.books.items():
        base = f'{src.prefix}book.{bid}'
        out[base + '.title'] = (title, book_names.TITLE[f'{src.sid}/{bid}'])
        out[base + '.by'] = by_line(author, book_names.AUTHOR[author])
    return out


def sign_keys_kept(src):
    """{key: (en, pt)} of the signs that stay on walls."""
    out = {}
    for i in labels(src):
        en, pt = src.signs[i]
        for n, (a, b) in enumerate(zip(en, pt), 1):
            out[f'{src.prefix}sign.{i}.{n}'] = (a, b)
    return out


if __name__ == '__main__':
    import dungeon_lore as DL
    ids = sys.argv[1:] or ['ember_bastion']
    tot = 0
    for sid in ids:
        s = Src(sid)
        vs = volumes(s)
        tot += len(vs)
        print(f'{sid:22s} labels {len(labels(s)):2d}  volumes {len(vs):2d}  pages {sum(len(v["pages"]) for v in vs):3d}  notices {sum(len(x) for x in sets(s).values()):3d}')
        if len(ids) == 1:
            for v in vs:
                print(' ', v['id'], '|', v['title'], '|', v['author'], '|', len(v['pages']), 'pages')
