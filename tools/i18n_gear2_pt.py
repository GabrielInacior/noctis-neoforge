"""Brazilian Portuguese for the tooltip lines and messages of the second gear round (GearKit.java, the new Accessories rows, the three new armour set lines).

Run `python tools/i18n.py` first so that the English keys exist, then `python tools/i18n_gear2_pt.py`. Item, block, effect and potion names are written by
tools/gear2.py (both languages). The keys are matched by the English text exactly as stored in en_us.json (a literal percent sign is doubled there).
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PT = {
    '+0.5 damage; take 5%% less from monsters.': '+0,5 de dano; recebe 5%% menos de monstros.',
    '+1 armor, +10%% knockback resistance.': '+1 de armadura, +10%% de resistência à repulsão.',
    '+1 armor, +1 toughness.': '+1 de armadura, +1 de resistência da armadura.',
    '3%% chance to slip a blow; +4%% speed at night.': '3%% de chance de escapar de um golpe; +4%% de velocidade à noite.',
    'Take 6%% less from the undead; night vision in the dark.': 'Recebe 6%% menos dos mortos-vivos; visão noturna no escuro.',
    'Blessed': 'Abençoado', 'Bloodied': 'Sangrento', 'Keen': 'Afiado', 'Moonlit': 'Lunar', 'Silvered': 'Prateado', 'Sunlit': 'Solar', 'Searing': 'Abrasador',
    'Bone Ring': 'Anel de Osso', 'Chitin Clasp': 'Fecho de Quitina', 'Membrane Charm': 'Amuleto de Membrana', 'Shroud Pin': 'Broche de Mortalha', 'Wolfhide Belt': 'Cinto de Pele de Lobo',
    'Each piece: +0.5 luck.': 'Cada peça: +0,5 de sorte.',
    'Each piece: breathe longer and mine faster under water.': 'Cada peça: respira por mais tempo e minera mais rápido debaixo d\'água.',
    'Full set: Bleeding cannot take hold.': 'Conjunto completo: a Hemorragia não pega.',
    'Forge Bench • hold a whetstone, holy water or a Blood Vial in one hand and a weapon in the other.': 'Bancada de Forja • segure uma pedra de amolar, água benta ou um Frasco de Sangue numa mão e uma arma na outra.',
    'Hold a weapon in the other hand and use: %s edge, +%s%%, %s seconds.': 'Segure uma arma na outra mão e use: fio %s, +%s%%, %s segundos.',
    'Hold the weapon in your other hand, then use the whetstone.': 'Segure a arma na outra mão e use a pedra de amolar.',
    'Nothing you wear of hide, bone or shroud needs mending.': 'Nada do que você veste de couro, osso ou mortalha precisa de conserto.',
    'Nothing you wear of metal or gem needs mending.': 'Nada do que você veste de metal ou gema precisa de conserto.',
    '%s edge • %s s left': 'Fio %s • %s s restantes',
    '%s pieces mended': '%s peças consertadas',
    '%s • %s edge': '%s • fio %s',
    '%s • %s edge, honed at the bench': '%s • fio %s, afiado na bancada',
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
    out = ROOT / 'build/gear2_pt_part.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding='utf-8')
    print('i18n_gear2_pt: %d translations ready' % len(part))
    if part:
        subprocess.run([sys.executable, '-I', str(ROOT / 'tools/i18n_check.py'), '--lang', 'pt_br', '--merge', str(out)], check=False)


if __name__ == '__main__':
    main()
