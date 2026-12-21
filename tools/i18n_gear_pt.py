"""Brazilian Portuguese for the gear layer's tooltip lines (docs/GEAR.md): English -> pt_br, merged with tools/i18n_check.py.
Run `python tools/i18n.py` first so that the English keys exist, then `python tools/i18n_gear_pt.py`.
Item and block names are written by tools/gear.py (both languages); guide pages by tools/guide_src/72_gear_plain.txt.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

PT = {
    'A strike that draws blood restores 1 health, once a second.': 'Um golpe que tira sangue restaura 1 de vida, uma vez por segundo.',
    'Digs 25% faster at night and in the Threshold.': 'Escava 25% mais rápido à noite e no Limiar.',
    'Digs 25% faster in daylight under the open sky.': 'Escava 25% mais rápido de dia, sob o céu aberto.',
    'Digs 30% faster in the Nether.': 'Escava 30% mais rápido no Nether.',
    'Each piece: attacks by vampires and werewolves hurt 4% less.': 'Cada peça: ataques de vampiros e lobisomens ferem 4% menos.',
    'Fireproof: it survives fire and lava.': 'À prova de fogo: sobrevive ao fogo e à lava.',
    'Full set: poison cannot take hold.': 'Conjunto completo: o veneno não faz efeito.',
    'Full set: sneak while falling to float down slowly.': 'Conjunto completo: agache ao cair para flutuar devagar.',
    'Full set: the undead strike 15% softer.': 'Conjunto completo: os mortos-vivos golpeiam 15% mais fraco.',
    'Powder snow cannot freeze the wearer.': 'A neve em pó não congela quem veste.',
    'Strikes 15% harder under the open night sky.': 'Golpeia 15% mais forte sob o céu noturno aberto.',
    'Strikes set the undead alight.': 'Golpes incendeiam os mortos-vivos.',
    'Full set: undead that strike you catch fire.': 'Conjunto completo: mortos-vivos que o golpeiam pegam fogo.',
    'Full set: Speed I under the open night sky.': 'Conjunto completo: Velocidade I sob o céu noturno aberto.',
    'Strikes vampires, werewolves and the undead 25% harder.': 'Golpeia vampiros, lobisomens e mortos-vivos 25% mais forte.',
}


def main():
    en = json.loads((ROOT / 'src/main/resources/assets/noctis/lang/en_us.json').read_text(encoding='utf-8'))
    pt = json.loads((ROOT / 'src/main/resources/assets/noctis/lang/pt_br.json').read_text(encoding='utf-8'))
    part, missing = {}, []
    by_en = {k.replace('%', '%%'): v for k, v in PT.items()}
    for k, v in en.items():
        if k.startswith('noctis.t.') and k not in pt and (v in by_en or v in PT):
            part[k] = by_en.get(v) or PT[v]
    for k, v in en.items():
        if k.startswith('noctis.t.') and k not in pt and k not in part:
            missing.append((k, v))
    for k, v in missing:
        if any(w in v for w in ('Digs', 'Strikes', 'Full set', 'Fireproof', 'Each piece', 'Powder snow', 'strike that')):
            print('missing', k, v)
    out = ROOT / 'build/gear_pt_part.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({k: v.replace('%', '%%') if '%%' in en[k] else v for k, v in part.items()}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('i18n_gear_pt: %d translations ready' % len(part))
    if part:
        subprocess.run([sys.executable, '-I', str(ROOT / 'tools/i18n_check.py'), '--lang', 'pt_br', '--merge', str(out)], check=False)


if __name__ == '__main__':
    main()
