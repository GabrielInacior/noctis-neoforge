"""Brazilian Portuguese: take the preposition out of the templates that now put a place name in through PlaceNames.in() (docs/PLACE_NAMES.md).

A place used to arrive in a template as "%s" after the template's own "de", "em" or "a", which gave "perto de Castelo Vharndale". The Java side
now passes a wrapper that brings the preposition fused with the article of the descriptor ("perto do Castelo Vharndale", "na Capela de Santa
Orsa"), so the Portuguese template must not say it twice. This file lists those templates and the word that goes; it is idempotent.

  python tools/place_prep_pt.py          edit pt_br.json
  python tools/place_prep_pt.py --check  report templates that still carry the word (exit 1)
"""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools'))
import i18n  # noqa: E402

PT = root / 'src/main/resources/assets/noctis/lang/pt_br.json'

# (key or English text, number of the place placeholder among the %s of the template (1-based) or '3$' style, the preposition to remove)
OMEN = [
    ('%s: the sick are carried out of %s.', 'de'), ('%s: lanterns are strung through %s.', 'por'), ('%s: the fields near %s turn black.', 'de'),
    ('%s: the fields near %s are heavy with grain.', 'de'), ('%s: soldiers at %s whisper of leaving.', 'em'), ('%s: a black rider was seen leaving %s.', 'de'),
    ('%s: hounds and horns gather at %s.', 'em'), ('%s: the elders are riding to %s.', None), ('%s: the cellars of %s are opened for a feast.', 'de'),
    ('%s: swords are sharpened in the halls of %s.', 'de'), ('%s: howls answer one another around %s.', 'de'), ('%s: the pack of %s circles its alpha.', 'de'),
    ('%s: banners and wagons fill the yards of %s.', 'de'), ('%s: bells ring over %s. The inquest has come.', None), ('%s: messengers hurry out of %s with sealed letters.', 'de'),
]
EDITS = [(t, 2, p) for t, p in OMEN if p]
EDITS += [
    ('%s: %s at %s (%s)', 3, 'em'),
    ('§7The caravan reached %s. %s pays you %s silver.', 1, 'a'),
    ('§7Whispers run through %s. Doors are being barred.', 1, 'por'),
    ('§6The bell of %s tolls. Sentries are mustering.', 1, 'de'),
    ('noctis.quest.defence.title', 1, 'de'), ('noctis.quest.supply.title', 1, 'de'), ('noctis.quest.relic.title', 1, 'de'),
    ('noctis.quest.masquerade.title', 1, 'em'), ('noctis.quest.cull.title', 1, 'de'),
]
# the chronicle: the preposition of each template is the one Realm.prepOf() gives; %3$s is the place
for en, prep in [
    ('A caravan of %1$s was lost on the road near %3$s.', 'de'), ('Raiders of %2$s took a caravan of %1$s near %3$s.', 'de'),
    ('A caravan of %1$s was robbed near %3$s by a stranger.', 'de'), ('Relief reached %3$s: %1$s sent supplies.', 'a'),
    ('Border incident between %1$s and %2$s near %3$s.', 'de'), ('The siege of %3$s was broken.', 'de'), ('%2$s relieved the siege of %3$s.', 'de'),
    ('The orders of %1$s muster at %3$s.', 'em'), ('%1$s caught a spy of %2$s near %3$s.', 'de'), ('Soldiers of %1$s defected to %2$s at %3$s.', 'em'),
    ('%1$s held a blood feast at %3$s.', 'em'), ('%1$s held a hunt moot at %3$s.', 'em'), ('Plague broke out in %3$s (%1$s).', 'em'),
    ('The plague in %3$s has passed.', 'em'), ('%1$s kept a festival at %3$s.', 'em'), ('%1$s hunted monsters near %3$s.', 'de'),
    ('The elders of %1$s called a court at %3$s.', 'em'), ('A breach of the Masquerade near %3$s alarmed %1$s.', 'de'),
    ('%1$s took ground from %2$s near %3$s.', 'de'), ('A stranger killed a guard of %1$s near %3$s.', 'de'),
]:
    EDITS.append((en, '3$', prep))


def key_of(t):
    return t if t.startswith('noctis.') and ' ' not in t else i18n.key(t)


def placeholder_at(text, n):
    """The regex of the n-th plain %s, or of %3$s."""
    if n == '3$':
        return re.compile(r'%3\$s'), None
    found = [m for m in re.finditer(r'%s', text)]
    return None, (found[n - 1] if n <= len(found) else None)


def apply(text, n, prep):
    if n == '3$':
        m = re.search(r'\b%s %%3\$s' % prep, text)
        return text[:m.start()] + '%3$s' + text[m.end():] if m else text
    found = list(re.finditer(r'%s', text))
    if n > len(found):
        return text
    at = found[n - 1].start()
    m = re.search(r'\b%s $' % prep, text[:at])
    return text[:m.start()] + text[at:] if m else text


def main():
    check = '--check' in sys.argv
    pt = json.loads(PT.read_text(encoding='utf8'))
    changed, left = 0, []
    for t, n, prep in EDITS:
        k = key_of(t)
        v = pt.get(k)
        if v is None:
            left.append('no Portuguese for %r' % t)
            continue
        new = apply(v, n, prep)
        if new != v:
            changed += 1
            pt[k] = new
            left.append('%r still has "%s"' % (t, prep)) if check else None
    if check:
        for e in left:
            print('place_prep_pt:', e)
        return 1 if left else 0
    if changed:
        PT.write_text(json.dumps(pt, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf8')
    print('place_prep_pt: %d templates edited, %d already done' % (changed, len(EDITS) - changed - sum(1 for e in left if e.startswith('no '))))
    for e in left:
        print('place_prep_pt:', e)
    return 0


if __name__ == '__main__':
    sys.exit(main())
