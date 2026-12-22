"""Brazilian Portuguese for the innate powers (docs/POWERS.md): English text -> pt_br, merged with tools/i18n_check.py.
Run `python tools/i18n.py` first so that the English keys exist, then

  python tools/i18n_spells_pt.py          write the translations that are missing and report any English string with no entry

The English strings are the source of truth (Powers.java INFO); a string that is not listed here is reported and not merged.
"""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools'))
import i18n  # noqa: E402

PT = {
    'A crest of blood sweeps 13 blocks, piercing everything for 9 damage and leaving it bleeding. Heal 1.5 per foe.':
        'Uma crista de sangue varre 13 blocos, atravessando tudo com 9 de dano e deixando sangramento. Cura 1,5 por inimigo.',
    'Dash 9 blocks through shadow, cutting everything in your path for 8 damage. Untouchable for a moment.':
        'Avance 9 blocos pela sombra, cortando tudo no caminho com 8 de dano. Intocável por um instante.',
    'A pool of shadow where you aim for 7s: foes inside are weakened, slowed and shrouded. Blood and shadow hit the shrouded for 40% more.':
        'Uma poça de sombra onde você mira por 7 s: inimigos dentro ficam enfraquecidos, lentos e encobertos. Sangue e sombra atingem os encobertos com 40% a mais.',
    'A shell of blood for 8s: absorption, regeneration and 15% lifesteal, and a pulse that throws back what touches you.':
        'Uma casca de sangue por 8 s: absorção, regeneração e 15% de roubo de vida, com um pulso que arremessa o que tocar em você.',
    'Souls rise in a wide circle, then tear free for 12 damage each. Heal, gain absorption and 3 energy per kill.':
        'Almas sobem em um círculo largo e depois se soltam com 12 de dano cada. Cure-se, ganhe absorção e 3 de energia por morte.',
    'A cone of sound for 7 damage that hurls monsters back, weakens them and makes them flee.':
        'Um cone de som com 7 de dano que arremessa os monstros para trás, os enfraquece e os faz fugir.',
    'Leap to where you aim and land in a shockwave for 9 damage. Strength II for 4s.':
        'Salte até onde você mira e caia em uma onda de choque de 9 de dano. Força II por 4 s.',
    'A roar of winter within 8 blocks: 5 damage and a deep freeze. Frozen foes shatter under heavy blows.':
        'Um rugido de inverno em 8 blocos: 5 de dano e um congelamento profundo. Inimigos congelados se estilhaçam com golpes pesados.',
    'Fur like iron for 8s: Resistance II, a ward, thorns and no knockback.':
        'Pelo de ferro por 8 s: Resistência II, uma proteção, espinhos e nenhuma repulsão.',
    'Mark the ground, then split it with three widening shocks, 10 to 14 damage by ring, that throw monsters skyward.':
        'Marque o chão e depois rache-o com três tremores crescentes de 10 a 14 de dano conforme o anel, que lançam os monstros ao céu.',
    'Hurl a ball of sunlight that bursts in holy fire for 8 damage, doubled against the undead.':
        'Arremesse uma bola de luz do sol que explode em fogo sagrado com 8 de dano, o dobro contra os mortos-vivos.',
    'Step through the air to where you aim, leaving a silver snare that bursts for 8 damage.':
        'Atravesse o ar até onde você mira, deixando uma armadilha de prata que explode com 8 de dano.',
    'A sweep of lantern light reveals, weakens and marks every monster within 14 blocks. Night vision for you.':
        'Uma varredura de luz de lanterna revela, enfraquece e marca todo monstro em 14 blocos. Visão noturna para você.',
    'Hallow the ground for 8s: you and your allies mend inside it, and the unholy burn.':
        'Consagre o chão por 8 s: você e seus aliados se curam dentro dele, e os profanos queimam.',
    'Draw a seal where you aim: a pillar of light falls on it for 17 damage and leaves the ground burning.':
        'Trace um selo onde você mira: um pilar de luz cai sobre ele com 17 de dano e deixa o chão em chamas.',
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
        print('i18n_spells_pt: no Portuguese for %d strings:' % len(missing))
        for m in missing[:40]:
            print('  ', repr(m))
    out = root / 'build/spells_pt_part.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding='utf8')
    print('i18n_spells_pt: %d translations ready' % len(part))
    if part:
        subprocess.run([sys.executable, '-I', str(root / 'tools/i18n_check.py'), '--lang', 'pt_br', '--merge', str(out)], check=False)


if __name__ == '__main__':
    main()
