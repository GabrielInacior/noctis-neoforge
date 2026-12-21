"""Brazilian Portuguese for the power fantasy (docs/MIGHT.md): English text -> pt_br, merged with
tools/i18n_check.py. Run `python tools/i18n.py` first so that the English keys exist, then

  python tools/i18n_might_pt.py          write the translations that are missing and report any English string with no entry

The English strings are the source of truth (Might.java, MightClient.java, WebScreen.java); a string that is not listed is reported and not merged.
"""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools'))
import i18n  # noqa: E402

PT = {
    'Elite %s': '%s de Elite',
    'Mortal': 'Mortal',
    'Awakened': 'Desperto',
    'Bloodbound': 'Ligado ao Sangue',
    'Dread': 'Terrível',
    'Calamity': 'Calamidade',
    'Mythic': 'Mítico',
    'Harmless': 'Inofensiva',
    'Weaker': 'Mais fraca',
    'Even': 'Igual',
    'Stronger': 'Mais forte',
    'Far stronger': 'Muito mais forte',
    'Power Level %s  \u2022  %s': 'Nível de Poder %s  \u2022  %s',
    '%s damage a hit  \u2022  %s swings a second  \u2022  %s health': 'dano por golpe %s  \u2022  %s golpes por segundo  \u2022  vida %s',
    'Speed %s%%  \u2022  damage taken -%s%%  \u2022  critical %s%%': 'Velocidade %s%%  \u2022  dano recebido -%s%%  \u2022  crítico %s%%',
    'Lifesteal %s%%  \u2022  regeneration %s a second': 'Roubo de vida %s%%  \u2022  regeneração %s por segundo',
}


def main():
    en = json.loads((root / 'src/main/resources/assets/noctis/lang/en_us.json').read_text(encoding='utf8'))
    pt = json.loads((root / 'src/main/resources/assets/noctis/lang/pt_br.json').read_text(encoding='utf8'))
    by_text = {}
    for k, v in en.items():
        if k.startswith('noctis.t.') and k not in pt:
            by_text.setdefault(v, []).append(k)
    part = {}
    missing = []
    for text, keys in by_text.items():
        # the English in en_us.json has its leading colour code removed and its percent signs unescaped; the table uses the source text
        hit = None
        for src, tr in PT.items():
            if i18n.esc(src) == text:
                hit = i18n.esc(tr) if i18n.lead(src) == '' else tr
                if i18n.lead(src):
                    hit = i18n.esc(tr)
                break
        if hit is None:
            missing.append(text)
            continue
        for k in keys:
            part[k] = hit
    if missing:
        print('i18n_realm_pt: no Portuguese for %d strings:' % len(missing))
        for m in missing[:40]:
            print('  ', repr(m))
    out = root / 'build/might_pt_part.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding='utf8')
    print('i18n_realm_pt: %d translations ready' % len(part))
    if part:
        subprocess.run([sys.executable, '-I', str(root / 'tools/i18n_check.py'), '--lang', 'pt_br', '--merge', str(out)], check=False)


if __name__ == '__main__':
    main()
