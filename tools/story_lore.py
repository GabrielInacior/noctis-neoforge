"""Builds the Lore and the STORY table of a tools/rich_<id>.py profile for tools/story_pass.py from compact tables.

    NOTES = {'sleep': [(['Bed 14.', 'Do not wake.'], ['Cama 14.', 'Não acorde.']), ...], 'hall': [...]}
    BOOKS = [('founding', 'study', 'Title', 'Author', [(english page, portuguese page), ...]), ...]
    LORE, STORY = build('vesper_manor', NOTES, BOOKS, notes=40)

Sign ids are the purpose and a number (`sleep0`, `hall3`); every line is at most about 16 characters (a sign line is 90 pixels).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dungeon_lore import Lore  # noqa: E402


NARROW = {'i': 1, '.': 1, ',': 1, ':': 1, ';': 1, '!': 1, '|': 1, "'": 1, 'l': 2, '`': 2, 't': 3, ' ': 3, 'I': 3, '[': 3, ']': 3, '"': 3, '(': 3, ')': 3, '*': 3, '{': 3, '}': 3, 'f': 4, 'k': 4, '<': 4, '>': 4, '@': 6, '~': 6}
LIMIT = 88        # a sign line is 90 pixels; each character is 5 pixels (see NARROW) plus one of spacing


def px(line):
    """The width of a line of sign text in pixels (the default font's glyph widths, plus 1 between glyphs)."""
    return sum(NARROW.get(c, 5) + 1 for c in line) - 1 if line else 0


def pxwrap(text, limit=LIMIT):
    """Greedy word wrap to the sign width."""
    lines, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w) if cur else w
        if px(t) <= limit or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def wrap(text, n):
    """Split text into n lines of near equal length at word boundaries."""
    words = text.split()
    if n <= 1 or len(words) <= 1:
        return [text]
    n = min(n, len(words))
    best = None
    # try every way to cut the words into n groups with a greedy target, keep the one with the shortest longest line
    target = len(text) / n
    lines, cur = [], ''
    for i, w in enumerate(words):
        left = len(words) - i
        need = n - len(lines) - 1
        if cur and (len(cur) + 1 + len(w) > target * 1.12 and need > 0 or left <= need):
            lines.append(cur)
            cur = w
        else:
            cur = (cur + ' ' + w) if cur else w
    lines.append(cur)
    return lines


def even(en, pt):
    """The English and Portuguese line lists with the same number of lines, every line within the sign width (a sign shows both with one layout)."""
    if len(en) == len(pt) and max(map(px, en + pt)) <= LIMIT:
        return en, pt
    te, tp = ' '.join(en), ' '.join(pt)
    for n in (2, 3, 4):                       # the fewest lines both texts fit into at the sign width
        a, b = balanced(te, n), balanced(tp, n)
        if a and b:
            return a, b
    raise ValueError(('does not fit a sign', en, pt))


def balanced(text, n):
    """The text in exactly n lines, each within the sign width, as even as the words allow (None when it cannot be done)."""
    words = text.split()
    if len(words) < n:
        return None
    best = None
    def go(i, k, acc):
        nonlocal best
        if k == 1:
            line = ' '.join(words[i:])
            if px(line) <= LIMIT:
                cand = acc + [line]
                score = max(map(px, cand))
                if best is None or score < best[0]:
                    best = (score, cand)
            return
        for j in range(i + 1, len(words) - k + 2):
            line = ' '.join(words[i:j])
            if px(line) > LIMIT:
                break
            go(j, k - 1, acc + [line])
    go(0, n, [])
    return best[1] if best else None


def build(sid, table, books, **story):
    import lore_phase6                                      # phase 6: more distinct notices per structure (tools/lore_phase6.py, lore_phase6b.py)
    table = {k: list(v) for k, v in table.items()}
    for purpose, rows in lore_phase6.extra(sid).items():
        for r in rows:
            en, pt = r.split('|')
            table.setdefault(purpose, []).append((en.split('/'), pt.split('/')))
    signs, by_purpose = {}, {}
    for purpose, items in table.items():
        for i, (en, pt) in enumerate(items):
            en, pt = even(en, pt)
            assert len(en) == len(pt) <= 4, (sid, purpose, i, en, pt)
            signs[f'{purpose}{i}'] = (en, pt)
            by_purpose.setdefault(purpose, []).append(f'{purpose}{i}')
    bk = {b[0]: (b[2], b[3], b[4]) for b in books}
    lore = Lore(sid, signs, bk, {}, notes=by_purpose)
    story.setdefault('books', [(b[0], b[1]) for b in books])
    return lore, story


def fit_signs(lore):
    """Re-wraps every sign text of a Lore whose lines are wider than the sign (90 pixels) so that no line is cut off in the world."""
    for k, (en, pt) in list(lore.signs.items()):
        if max(map(px, list(en) + list(pt))) > 90:
            try:
                lore.signs[k] = even(list(en), list(pt))
            except ValueError as e:
                print('  sign does not fit:', lore.sid, k, e.args[1:])
