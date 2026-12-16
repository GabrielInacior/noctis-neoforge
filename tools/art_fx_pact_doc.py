"""Writes the audit table of the pact-level effects (36 common arts, 15 innate powers, transformations) into docs/ART_FX.md.

    python tools/art_fx_pact_doc.py

Reads the recipes of src/main/java/br/noctis/PactFx.java and the art names of Arts.java; replaces the text between the
PACT AUDIT markers of docs/ART_FX.md. Deterministic and idempotent. "before" is what the code did before PactFx (tinted vanilla
particles only); "seen" says what the preview scene `artcommon` showed.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JAVA = ROOT / 'src/main/java/br/noctis'
DOC = ROOT / 'docs/ART_FX.md'
PACTS = {1: 'Vampire', 2: 'Werewolf', 3: 'Hunter'}
PFX = {'v_': 'pact_vampire_', 'w_': 'pact_werewolf_', 'h_': 'pact_hunter_'}

OLD = {
    'hemorrhage_lance': 'blood dust along the line, wave cue', 'crimson_nova': 'wave cue only (tinted ring of dust)',
    'bat_form': '60 squid-ink puffs, crown cue', 'mist_form': '50 cloud puffs, crown cue',
    'sanguine_shield': 'three rings of blood dust, crown cue', 'blood_puppet': '30 blood dust on the foe, sigil cue',
    'exsanguinate': 'a line of blood dust each second', 'night_veil': 'four rings of squid ink, sigil cue',
    'blood_rain': 'dripping lava and blood dust above the aim', 'gaze_of_command': '6 blood dust over each frozen foe',
    'thrall_call': '30 blood dust on each thrall, gate cue', 'ancient_form': '120 blood dust round the body, crown cue',
    'maul': 'a sweep-attack puff on the target per blow', 'feral_leap': 'explosion puffs on landing',
    'wolf_form': 'a snowflake every 4 ticks, crown cue', 'entangling_roots': 'green dust and compost on each foe, ring of dust',
    'alpha_howl': 'rings of sonic booms, wave cue', 'thorn_volley': 'a fan of rays of green dust', 'moonwell': 'a ring of pale dust each second',
    'stormcaller': 'vanilla lightning (visual only)', 'bark_ward': '50 green dust, crown cue', 'rend': '30 blood dust on the foe',
    'spirit_pack': 'only the arrival of the moonhowl wolves', 'primal_form': 'a crown cue only',
    'bear_trap': 'gold dust twinkle, crit puff when it snaps', 'silver_mine': 'gold dust twinkle, explosion puff',
    'hunters_mark': '20 gold dust over the foe, glowing', 'smoke_bomb': '60 campfire smoke puffs', 'grapple': 'a line of crit particles',
    'sentry': 'gold dust twinkle, Gunwarden muzzle flash at each shot', 'flash_powder': '60 end-rod sparks',
    'volley': 'arrows only', 'holy_water': 'ring of 60 gold dust and 80 splash puffs', 'adrenaline': 'a crown cue only',
    'net_launcher': 'a line of white ash and a puff', 'witchfire': 'a ring of flame particles',
}
POWER_OLD = {1: 'one witch mote per target, sigil cue', 2: 'one snowflake per target, sigil cue', 3: 'one end-rod mote per target, sigil cue'}
FORM_OLD = 'a model change only (no arrival effect, no leaving effect)'
POWER = {1: ['Blood Tide', 'Night Rush', 'Gloom', 'Crimson Ward', 'Soul Harvest'], 2: ['Rending Howl', 'Pounce', 'Frost Roar', 'Iron Hide', 'Moonquake'],
         3: ['Sunburst', 'Wind Step', 'Inquest', 'Sanctuary', 'Judgment']}


def recipe_text(text):
    out = []
    for part in text.split('|'):
        t = part.strip()
        t2 = t.lstrip('@!*')
        mark = {'@': 'wind-up ', '!': 'each pulse ', '*': 'on trigger '}.get(t[:1], '') if t[:1] in '@!*' else ''
        tok = t2.split()
        for k, v in PFX.items():
            if tok[0].startswith(k): tok[0] = tok[0][len(k):]
        extra = ' '.join(tok[2:])
        out.append(f'{mark}`{tok[0]}` {tok[1].lower()}' + (f' ({extra})' if extra else ''))
    return '; '.join(out)


def main():
    arts = {m.group(2): (int(m.group(1)), m.group(3)) for m in re.finditer(r'a\((\d), "(\w+)", "([^"]+)"', (JAVA / 'Arts.java').read_text(encoding='utf-8'))}
    arts = {k: v for k, v in ((m.group(2), (int(m.group(1)), m.group(3))) for m in re.finditer(r'a\((\d), "(\w+)", "([^"]+)"', (JAVA / 'Arts.java').read_text(encoding='utf-8')))}
    src = (JAVA / 'PactFx.java').read_text(encoding='utf-8')
    rec = {m.group(1): m.group(2) for m in re.finditer(r'r\("([^"]+)", "([^"]+)"\);', src)}
    rows = ['| id | pact | kind | before | now (props, pattern, parameters) |', '|---|---|---|---|---|']
    for pact in (1, 2, 3):
        for aid, (pp, name) in arts.items():
            if pp != pact: continue
            if f'pact:{aid}' in rec:
                rows.append(f'| {name} (`{aid}`) | {PACTS[pact]} | art | {OLD.get(aid, FORM_OLD)} | {recipe_text(rec[f"pact:{aid}"])} |')
            elif f'pf-in:{aid}' in rec:
                rows.append(f'| {name} (`{aid}`) | {PACTS[pact]} | form arrives | {OLD.get(aid, FORM_OLD)} | {recipe_text(rec[f"pf-in:{aid}"])} |')
            if f'pf-out:{aid}' in rec:
                rows.append(f'| {name} (`{aid}`) | {PACTS[pact]} | form ends | nothing | {recipe_text(rec[f"pf-out:{aid}"])} |')
        for i in range(5):
            rows.append(f'| {POWER[pact][i]} | {PACTS[pact]} | innate power {i + 1} | {POWER_OLD[pact]} | {recipe_text(rec[f"power:{pact}:{i}"])} |')
        rows.append(f'| any bloodline form | {PACTS[pact]} | form ends | nothing | {recipe_text(rec[f"pf-out:pact{pact}"])} |')
    text = DOC.read_text(encoding='utf-8')
    a, b = '<!-- PACT AUDIT -->', '<!-- /PACT AUDIT -->'
    i, j = text.index(a), text.index(b)
    DOC.write_text(text[:i] + a + '\n' + '\n'.join(rows) + '\n' + text[j:], encoding='utf-8')
    print(len(rows) - 2, 'rows')


if __name__ == '__main__':
    main()
