"""Brazilian Portuguese for the tooltip lines and messages of the third gear round (GearCraft.java: waterskin, Moon Farglass, boss trophies).

Run `python tools/i18n.py` first so that the English keys exist, then `python tools/i18n_gear3_pt.py`. Item, block, effect and potion names are written by
tools/gear3.py (both languages). The keys are matched by the English text exactly as stored in en_us.json (a literal percent sign is doubled there).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PT = {
    'The waterskin is full.': 'O odre está cheio.',
    'The waterskin is empty. Fill it at still water.': 'O odre está vazio. Encha-o em água parada.',
    '%s of %s swallows left. Use at still water to fill it; a swallow puts out fire and clears Hunger and Nausea.': '%s de %s goles restantes. Use em água parada para encher; um gole apaga o fogo e remove Fome e Náusea.',
    'Hold use to look through it: a fivefold zoom. Hostile creatures in the line of sight glow, and the dark gives way at night.': 'Segure o uso para olhar por ela: zoom de cinco vezes. Criaturas hostis na linha de visão brilham, e a escuridão cede à noite.',
    'Mounted by those who brought down an Alpha or an Elder of the wolves.': 'Montado por quem derrubou um Alfa ou um Ancião dos lobos.',
    'The mark of a Countess, a Mother, a Crone or a Gorged One put down.': 'A marca de uma Condessa, uma Mãe, uma Anciã ou um Empanturrado abatidos.',
    "Hung by a Grandmaster's, a Witchfinder's or a Marshal's own order.": 'Pendurado por ordem de um Grão-Mestre, de um Caça-Bruxas ou de um Marechal.',
    "Steinar's unpaid ledger, closed at last.": 'O livro-razão não pago de Steinar, enfim encerrado.',
    'A cinder from the throne of the Tyrant of the Nether.': 'Uma brasa do trono do Tirano do Nether.',
    'A star the Shepherd of the Void lost.': 'Uma estrela que o Pastor do Vazio perdeu.',
    'One broken wing of the Hollow Seraph.': 'Uma asa quebrada do Serafim Oco.',
}


def main():
    en = json.loads((ROOT / 'src/main/resources/assets/noctis/lang/en_us.json').read_text(encoding='utf-8'))
    pt = json.loads((ROOT / 'src/main/resources/assets/noctis/lang/pt_br.json').read_text(encoding='utf-8'))
    plain = {}
    for k, v in PT.items():
        plain[k] = v
    part = {}
    for k, v in en.items():
        if not k.startswith('noctis.t.') or k in pt:
            continue
        body = v.lstrip('§0123456789abcdefklmnor') if v.startswith('§') else v
        lead = v[:len(v) - len(body)]
        # the stored text has its leading colour codes; the table is written without them
        hit = plain.get(v) if v in plain else plain.get(body)
        if hit is not None:
            part[k] = hit if v in plain else lead + hit
    left = [(k, v) for k, v in en.items() if k.startswith('noctis.t.') and k not in pt and k not in part]
    for k, v in left:
        print('still missing', k, v)
    out = ROOT / 'build/gear3_pt_part.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding='utf-8')
    print('i18n_gear3_pt: %d translations ready' % len(part))
    if part:
        subprocess.run([sys.executable, '-I', str(ROOT / 'tools/i18n_check.py'), '--lang', 'pt_br', '--merge', str(out)], check=False)


if __name__ == '__main__':
    main()
