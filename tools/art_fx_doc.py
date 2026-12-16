"""Writes the art-by-art audit of docs/ART_FX.md from the Java sources (Spellcraft.java arts, ArtFx.java recipes).

    python tools/art_fx_doc.py

Deterministic and idempotent: it replaces the text between the AUDIT markers of docs/ART_FX.md.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JAVA = ROOT / 'src/main/java/br/noctis'
DOC = ROOT / 'docs/ART_FX.md'
LINES = ['House Vesper', 'Strigoi Brood', 'Lilin Coven', 'Draugr Host', 'Frostfang', 'Moonhowl Pack', 'Bloodmaw Ravagers',
         'Thornhide Circle', 'Dawn Order', 'Gunwardens', 'Arcanum', 'Nightblades', 'Bjornheim Hold']

# What the art looked like before ArtFx: only the shape decided it, tinted in the bloodline colour.
OLD = {
    'BOLT': 'tinted dust thread from the eyes to the hit, per-line mote',
    'LANCE': 'the same dust thread, pierce along a line',
    'CONE': 'fan of tinted dust and a sweep of dots',
    'NOVA': 'ring of tinted dots expanding (wave cue)',
    'BURST': 'the same ring cue at the aim point, with shard dots',
    'CHAIN': 'tinted dust arcs between foes',
    'DASH': 'dust along the path and a thread',
    'BLINK': 'two dust puffs and a gate cue',
    'TARGET': 'a dust thread to the foe and a dust puff on it',
    'SELF': 'a rising crown of tinted dots around the caster',
    'FORM': 'a rising crown of dots and a dust column',
    'ZONE': 'a ground ring of tinted dots pulsing each second',
    'SUMMON': 'a gate cue and dust, then the ally',
    'TRAP': 'three dust motes, then an explosion puff',
}

# Seen in game (preview scene `artfx`, two shots per art, off-axis camera, 17/12/2026). Everything not listed was judged readable;
# these were seen but are still weak. FORM arts are not in the scene.
WEAK = {
    'blood_rapier': 'small rapiers, short flight', 'star_shards': 'tiny shards, beam at the hit only',
    'eclipse_bite': 'small wolf and crescent', 'alpha_mark': 'only the paw glyph reads', 'hunters_pace': 'ground glyph and particles',
    'lunar_beam': 'beams read, crescent short', 'carrion_rain': 'bats high above the frame', 'rot_cloud': 'cloud far from the caster',
    'swarm_burst': 'small bats and eye far off', 'hex_of_frailty': 'brand floats high', 'iron_will': 'small tombstone',
    'avalanche': 'low slabs, far', 'icicle_lance': 'small, fast', 'consecrate': 'thin flat circle', 'holy_lance': 'small, fast',
    'caltrops': 'far from the caster', 'explosive_round': 'flash and shell small', 'fan_the_hammer': 'flash only', 'quickdraw': 'flash only',
    'ricochet': 'flash only', 'starfall': 'tiny crystals, far', 'elemental_vial': 'small flask', 'alchemical_flask': 'small flask',
    'smoke_veil': 'smoke far from the caster', 'poison_kiss': 'small dart', 'death_mark': 'small dagger over the outline', 'garrote': 'small X and mark',
    'thrown_axe': 'thin, short flight', 'thunder_strike': 'thin spears, small', 'valkyrie_spear': 'thin spear', 'fenrirs_chain': 'small chain stones',
    'chains_of_war': 'thin chain', 'gore': 'small fang', 'thorn_bolt': 'tiny dart', 'grasping_roots': 'small vines far away',
}

spells = []
line = 0
for raw in (JAVA / 'Spellcraft.java').read_text(encoding='utf8').splitlines():
    m = re.match(r'\s*int L = (\d+), C', raw) or re.match(r'\s*L = (\d+); C', raw)
    if m:
        line = int(m.group(1))
    m = re.match(r'\s*s\(L, "([a-z_]+)", "([^"]+)", T\.n\("([^"]+)"\), Shape\.([A-Z]+),', raw)
    if m:
        spells.append(dict(line=line, id=m.group(1), name=m.group(2), kind=m.group(3), shape=m.group(4)))

recipes = {}
for raw in (JAVA / 'ArtFx.java').read_text(encoding='utf8').splitlines():
    m = re.match(r'\s*recipe\("([a-z_]+)", "(.*)"\);', raw)
    if m:
        recipes[m.group(1)] = m.group(2)


def describe(text):
    parts = []
    for layer in text.split('|'):
        t = layer.split()
        prop = t[0].lstrip('@!*')
        phase = {'@': 'wind-up ', '!': 'each second ', '*': 'on trigger '}.get(t[0][0], '')
        extra = []
        for k in t[2:]:
            if k.startswith('more'): extra.append('+%s per 2 levels' % k[4:])
            elif k.startswith('from'): extra.append('from level %s' % k[4:])
            elif k.startswith('n') and k[1:].isdigit(): extra.append('x' + k[1:])
        parts.append(f"{phase}`{prop}` {t[1].lower()}" + (' (' + ', '.join(extra) + ')' if extra else ''))
    return '; '.join(parts)


rows = ['| # | art | bloodline | shape | before | now (props, pattern, mastery) | seen in game |', '|---|---|---|---|---|---|---|']
seen = {}
for i, s in enumerate(spells):
    key = (s['line'], s['shape'])
    dup = seen.get(key)
    seen.setdefault(key, s['name'])
    before = OLD[s['shape']] + (f" (**duplicate of {dup}**)" if dup else '')
    seen_in_game = 'no (form, not in the scene)' if s['shape'] == 'FORM' else ('yes, weak: ' + WEAK[s['id']] if s['id'] in WEAK else 'yes')
    rows.append(f"| {39 + i} | {s['name']} | {LINES[s['line']]} | {s['shape']} | {before} | {describe(recipes.get(s['id'], '(none)'))} | {seen_in_game} |")

text = DOC.read_text(encoding='utf8')
a, b = '<!-- AUDIT -->', '<!-- /AUDIT -->'
block = a + '\n' + '\n'.join(rows) + '\n' + b
if a in text:
    text = text[:text.index(a)] + block + text[text.index(b) + len(b):]
else:
    text = text.rstrip() + '\n\n' + block + '\n'
DOC.write_text(text, encoding='utf8')
print('audit rows:', len(spells), 'recipes:', len(recipes))
