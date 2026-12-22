"""Brazilian Portuguese lint for pt_br.json (docs/PTBR_GLOSSARY.md).

  python tools/ptbr_lint.py              check the whole pt_br.json, print the problems, exit 1 on errors
  python tools/ptbr_lint.py --rules      print the rule table (what each check looks for)

tools/i18n_check.py already guards the machinery (placeholders, section codes, line breaks, mojibake, untranslated values). This lint guards the
language: the mistakes a native reader sees at once. It only reads `pt_br.json` and, for the overflow rule, the English in `AtlasOptionsScreen.java`.
It never writes anything. The result is the same for generated and hand-kept keys, so run it after any generator.

Rules (all are errors; a deliberate exception goes in ALLOW_KEYS or in the matching trigger list, with a reason):
  contraction   `de/em/por a|o|as|os` and `a o|os` that Portuguese contracts (da, no, pelas, ao). `de a|o` stays legal before the subject of a clause
                after antes, depois, apesar, em vez, ao invés, além, hora, tempo, motivo, razão, caso, ponto, fim (`antes de a lua nascer`)
  spacing       a double space between words (the HUD separators `  •  `, `  ·  ` and `  |  ` are deliberate), a space before `,;:.!?`, a trailing space
  english       a lower-case English function word (the, and, with, your ...) or `drop(s)` left in a Portuguese sentence; backticked text (commands, ids) and
                [[links]] are not read
  european      European Portuguese forms: ecra, ficheiro, tu-forms (estas, tens, es a ...), `estar a + infinitive`, vos/vosso, rapariga ...
  gender        a known noun with the wrong article or demonstrative (`uma Frasco`, `o Hoste`, `da Nemesis`); the noun lists are NOUN_F and NOUN_M
  terms         one name per concept: the table BANNED (Nemese, Registro de Lugares, Lanterna de Prata, Mundo Superior, Carne Bruta ...)
  hyphen        material compounds keep a lower-case second element (Ouro-geada, not Ouro-geada)
  overflow      the labels of the options screen against its columns (label 170 px, heading 266 px, choice 88 px at the narrowest layout it uses)
"""
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
LANG = ROOT / 'src/main/resources/assets/noctis/lang'

# ---------------------------------------------------------------- contractions
OK_DE = {'antes', 'depois', 'apesar', 'vez', 'invés', 'além', 'hora', 'tempo', 'motivo', 'razão', 'caso', 'ponto', 'fim', 'ao'}
RX_CONTR = re.compile(r'\b(de|em|por|a)\s+(a|o|as|os)\b(?!-)', re.I)
RX_PREV = re.compile(r'(\w+)\s+$')

# ---------------------------------------------------------------- english words that must not stay in a Portuguese sentence
ENGLISH = {'the', 'and', 'with', 'your', 'you', 'from', 'this', 'that', 'when', 'have', 'will', 'not', 'are', 'was', 'were', 'they', 'their', 'there',
           'which', 'into', 'then', 'than', 'been', 'would', 'could', 'should', 'its', 'drop', 'drops', 'loot', 'overview', 'whose', 'where', 'while'}
# words that are Portuguese or the mod's own spelling even though they look English
ENGLISH_OK = {'loot'}  # none yet; kept so a deliberate use has a place to go

# ---------------------------------------------------------------- european portuguese
EUROPEAN = [
    (r'\b(ecr[ãa]s?|ficheiros?|telem[óo]vel|autocarro|equipas?|rapariga|pequeno-almoço|casa de banho)\b', 'European word'),
    (r'\b(estás|tens|queres|podes|vais|fazes|sabes|deves)\b', 'tu-form'),
    (r'(^|[.!?:]\s+|\[[^\]]*\]\s*)És\b', 'tu-form (És)'),
    (r'\b(vós|vosso|vossa|vossos|vossas)\b', 'vós form'),
    (r'\b(estou|estás|está|estamos|estão|estava|estavam|estive|estiveram|estarei|estaria)\s+a\s+(?!ponto\b|salvo\b|cavalo\b|par\b|favor\b|serviço\b|caminho\b|frente\b|meio\b|lado\b|distância\b|vista\b|mercê\b|sós\b|sós\b)(\w+(?:ar|er|ir|or))\b', 'estar a + infinitive (use the gerund)'),
]

# ---------------------------------------------------------------- gender of nouns that appear in the mod, by the article or demonstrative before them
NOUN_F = ('hoste teia tessera runa relíquia arte linhagem alma matilha dinastia facção missão aliança sociedade ponte torre cripta fortaleza capela catedral '
          'lâmina erva flor raiz pedra prata gema armadura bússola pista guilda ordem casa vigília máscara coroa chave sombra').split()
NOUN_M = ('frasco juramento selo Nêmesis limiar pacto sangue ritual rito altar lampião braseiro estandarte lustre anel amuleto tônico elixir unguento molde lingote '
          'conjunto nível estágio mapa bastião palácio templo salão corpo cálice grimório espelho portal diário livro tomo códice poder veneno colar').split()
ART_M = 'o os um uns do dos no nos pelo pelos este esse aquele aquilo meu seu'.split()          # wrong before a feminine noun
ART_F = 'uma umas da das na nas pela pelas esta essa aquela minha sua'.split()                # wrong before a masculine noun (bare `a` is a preposition too often)
# a few legitimate collisions: `o seu` + noun is read by the noun after it, so only the word right before the noun counts
RX_GEN_F = re.compile(r'\b(%s)\s+(%s)\b' % ('|'.join(ART_M), '|'.join(NOUN_F)), re.I)
RX_GEN_M = re.compile(r'\b(%s)\s+(%s)\b' % ('|'.join(ART_F), '|'.join(NOUN_M)), re.I)
# adjectives and the like that can stand between a determiner and a noun without changing which noun agrees (not used: the check is adjacency only)

# ---------------------------------------------------------------- one name per concept
BANNED = [
    (r'N[êe]mese', 'Nêmesis (masculine, invariable plural)'),
    (r'\bNemeses\b', 'Nêmesis'),
    (r'\bNemesis\b', 'Nêmesis (accent)'),
    (r'\bnêmesis\b', 'Nêmesis (capital: it is a title)'),
    (r'Registro de Lugares|Gazetteiro|Gazetteer', 'Livro de Lugares'),
    (r'Lanterna de (Prata|Aço-lunar|Pedra-solar)', 'Lampião de ... (vanilla Lantern = Lampião)'),
    (r'Lanterna de Proteção', 'Lanterna de Resguardo'),
    (r'Persistente de', 'Poção Prolongada (vanilla lingering potion)'),
    (r'Carne Bruta', 'Carne Crua'),
    (r'\bMundo Superior\b', 'Superfície (the Overworld)'),
    (r'Ruínas do Bastião|Monumento Oceânico|Câmaras? de Provação', 'vanilla structure names: Bastião em Ruínas, Monumento do Oceano, Câmara do Desafio'),
    (r'Bola de Gosma|[Pp]érola do Ender', 'Bola de Slime, Pérola de Ender (vanilla)'),
    (r'resistência a(?:o)? (?:repulsão|empurrão)|\brobustez\b|velocidade agachad[oa]|altura de passo\b', 'vanilla attributes: resistência à repulsão, resistência da armadura, velocidade furtiva, altura dos passos'),
    (r'Loucura da [Ll]ua', 'Loucura Lunar (the effect name)'),
    (r'Envenenamento por Prata', 'Veneno de Prata (the effect name)'),
    (r'\bdo Hoste\b|\bo Hoste\b', 'a Hoste (feminine)'),
    (r'\bPor [AaOo]\b', 'Pela / Pelo (byline)'),
    (r'\bComa: ', 'Ao comer: (not the noun coma)'),
    (r'Poção (da Fera|do Ancião|Lunar|do Espectro)', 'Beberagem (the four draughts; a Poção is brewed)'),
    (r'[Pp]ináculos de obsidiana|Dunas penitentes|Sal das cinzas|Mar sanguíneo|Terras espinhosas|Cavernas venosas|Bosque chorão|Campos fúnebres|Ermos de marfim|Brejo ardente|Profundezas ocas|Catacumbas congeladas',
     'biome names are in Title Case (Pináculos de Obsidiana)'),
    (r'\bMoot\b|\b[Aa]lcateias?\b', 'Assembleia (the Moot), matilha (the pack)'),
]

# ---------------------------------------------------------------- hyphen compounds
RX_HYPHEN = re.compile(r'\b(Ouro|Ferro|Madeira|Pedra|Prata)-(?!Negra\b)([A-ZÁÉÍÓÚÂÊÔÇ])')

# keys that may break a rule on purpose (key: reason)
ALLOW_KEYS = {'noctis.t.capital_letters_own_a.9cfff739e3': 'the map legend names the symbol `.` on its own'}

# ---------------------------------------------------------------- text width (the default font, as tools/book_texts.py measures the book page)
WIDTH = {'i': 1, '.': 1, ',': 1, ':': 1, ';': 1, '!': 1, '|': 1, "'": 1, 'l': 2, '`': 2, 't': 3, ' ': 3, 'I': 3, '[': 3, ']': 3, '"': 3, '(': 3, ')': 3, '*': 3, '{': 3, '}': 3,
         'f': 4, 'k': 4, '<': 4, '>': 4, '@': 6, '~': 6, '\u00ed': 2, '\u00ec': 2, '\u00ee': 3, '\u00ef': 3}


def px(s):
    return sum(WIDTH.get(c, 5) + 1 for c in s) - 1 if s else 0


def plain(v):
    """Text without section codes, backticked code and [[links]] markup."""
    v = re.sub(r'§.', '', v)
    v = re.sub(r'`[^`]*`', ' ', v)
    v = re.sub(r'\[\[[^\]|]*\|([^\]]*)\]\]', r'\1', v)
    v = re.sub(r'\[\[[^\]]*\]\]', ' ', v)
    v = re.sub(r'\{[a-z_]+\}|%(?:\d+\$)?[sd]', '\u25ca', v)
    return v


def check_value(k, v, e=''):
    out = []
    t = plain(v)
    for m in RX_CONTR.finditer(t):
        a, b = m.group(1).lower(), m.group(2).lower()
        if a == 'a' and b in ('a', 'as'):  # `a a` / `uma a uma` / `dia a dia`: not a contraction case
            continue
        if a == 'a' and b in ('o', 'os'):
            prev = RX_PREV.search(t[:m.start()])
            if prev and prev.group(1).lower() in ('uma', 'um', 'um', 'dia', 'passo', 'frente'):
                continue
        if a == 'de' and b in ('a', 'o', 'as', 'os'):
            prev = RX_PREV.search(t[:m.start()])
            if prev and prev.group(1).lower() in OK_DE:
                continue
        if a == 'em' and b in ('a', 'as'):
            pass
        out.append(('contraction', t[max(0, m.start() - 20):m.end() + 20].replace('\n', '/')))
    # spacing: a run of spaces or a space before a mark is an error only where the English does not have it too (legends, aligned HUD columns, `K   Menu`)
    for pat, what in ((r'(?<=\S)  (?=\S)', 'double space'), (r'(?<=\w) [,;.!?](?=\s|$)', 'space before a mark')):
        if len(re.findall(pat, v)) > len(re.findall(pat, e)):
            m = re.search(pat, v)
            out.append(('spacing', what + ': ' + v[max(0, m.start() - 15):m.end() + 15].replace('\n', '/')))
    if v != v.rstrip(' ') and e == e.rstrip(' ') or v != v.lstrip(' ') and e == e.lstrip(' '):
        out.append(('spacing', 'leading or trailing space'))
    for w in re.findall(r'\b[a-z]{3,}\b', t):
        if w in ENGLISH and w not in ENGLISH_OK:
            out.append(('english', w + ' in ' + t[:70].replace('\n', '/')))
            break
    for rx, why in EUROPEAN:
        m = re.search(rx, t, re.M)
        if m:
            out.append(('european', why + ': ' + t[max(0, m.start() - 15):m.end() + 15].replace('\n', '/')))
    for m in RX_GEN_F.finditer(t):
        w = m.group(2)
        # `o arte` etc. A real masculine reading exists for `o prata`/`o pedra`? No: all listed nouns are feminine here.
        out.append(('gender', m.group(0)))
    for m in RX_GEN_M.finditer(t):
        out.append(('gender', m.group(0)))
    for rx, advice in BANNED:
        m = re.search(rx, t)
        if m:
            out.append(('terms', m.group(0) + '  ->  ' + advice))
    m = RX_HYPHEN.search(t)
    if m:
        out.append(('hyphen', m.group(0)))
    return out


def options_overflow(pt):
    """The options screen: label 170 px, heading 266, a choice button text 88 (AtlasOptionsScreen.java: cx - px - 14, pw - 24, CW - 8)."""
    en = json.loads((LANG / 'en_us.json').read_text(encoding='utf-8'))
    e2p = {}
    for k, v in en.items():
        if k.startswith('noctis.t.') and k in pt:
            e2p.setdefault(v, pt[k])
    src = (ROOT / 'src/main/java/br/noctis/AtlasOptionsScreen.java').read_text(encoding='utf-8')
    problems = []
    for kind, rest in re.findall(r'rows\.add\((head|sw|slider|choice|filterBit|key)\((.*)\)\);', src):
        strs = re.findall(r'T\.n\("([^"]+)"\)', rest)
        if not strs:
            continue
        lim = 266 if kind == 'head' else 170
        label = e2p.get(strs[0])
        if label and px(label) > lim:
            problems.append(('overflow', f'options label {px(label)} > {lim}px: {label}'))
        if kind == 'choice':
            for s in strs[1:]:
                p = e2p.get(s)
                if p and px(p) > 88:
                    problems.append(('overflow', f'options choice {px(p)} > 88px: {p}'))
    return problems


def main():
    if '--rules' in sys.argv:
        print(__doc__)
        return 0
    pt = json.loads((LANG / 'pt_br.json').read_text(encoding='utf-8'))
    en = json.loads((LANG / 'en_us.json').read_text(encoding='utf-8'))
    bad = []
    for k, v in pt.items():
        if k in ALLOW_KEYS:
            continue
        if k.startswith(('key.', 'commands.')) and False:
            continue
        for rule, msg in check_value(k, v, en.get(k, '')):
            bad.append((rule, k, msg))
    for rule, msg in options_overflow(pt):
        bad.append((rule, 'AtlasOptionsScreen', msg))
    counts = {}
    for rule, k, msg in bad:
        counts[rule] = counts.get(rule, 0) + 1
    for rule, k, msg in sorted(bad)[:400]:
        print(f'  {rule:11s} {k} | {msg}')
    if len(bad) > 400:
        print(f'  ... {len(bad) - 400} more')
    print('ptbr_lint: %d keys, %d problems %s' % (len(pt), len(bad), counts if counts else ''))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
