"""Brazilian Portuguese for the strings of the story third round (Guidance, Prologue, Trials). Run after tools/i18n.py."""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools'))
import i18n  # noqa: E402

PT = {
    'A bell is ringing where there is no bell.': 'Um sino toca onde não há sino.',
    'A lost place': 'Um lugar perdido',
    'A town': 'Uma cidade',
    'A town of %s': 'Uma cidade de %s',
    'Beside you': 'Ao seu lado',
    'Close by': 'Perto daqui',
    "Choose a pact: make a Chalice, a Wolf's Fang or a Hunter's Medal and use it.": 'Escolha um pacto: faça um Cálice, uma Presa de Lobo ou uma Medalha de Caçador e use.',
    'Collector of the Cradle': 'Cobrador do Berço',
    'Gehena, beyond the Crimson Gate': 'Gehena, além do Portal Carmesim',
    'Hear Wenna out.': 'Ouça Wenna até o fim.',
    'Here, in Gehena: stand quietly and wait': 'Aqui, em Gehena: fique em silêncio e espere',
    'Here, in the Hall of Oaths': 'Aqui, no Salão dos Juramentos',
    'Here, in the Limiar: stand quietly and wait': 'Aqui, no Limiar: fique em silêncio e espere',
    'Listen to the bell.': 'Escute o sino.',
    'Nameless Drowned': 'Afogado sem Nome',
    '✦ Next: §f%s §8(%s)': '✦ Próximo: §f%s §8(%s)',
    'north': 'ao norte',
    'northeast': 'a nordeste',
    'northwest': 'a noroeste',
    'south': 'ao sul',
    'southeast': 'a sudeste',
    'southwest': 'a sudoeste',
    'east': 'a leste',
    'west': 'a oeste',
    '%s (at Blood Level %s)': '%s (no Nível de Sangue %s)',
    '%s, in the overworld': '%s, na superfície',
    '%s (not yet found)': '%s (ainda não encontrado)',
    '%s, %s blocks %s': '%s, %s blocos %s',
    'Something remembers you': 'Algo se lembra de você',
    'Speak with Wenna Sallow.': 'Fale com Wenna Sallow.',
    'Stand with Wenna against the Unremembered.': 'Lute ao lado de Wenna contra os Esquecidos.',
    'The Hall of Oaths (/noctis hall)': 'O Salão dos Juramentos (/noctis hall)',
    'The lamp is going out': 'A lamparina está apagando',
    'The lamp leans toward this place': 'A lamparina se inclina para este lugar',
    'The Limiar, through the Mirror': 'O Limiar, através do Espelho',
    'The moment passes. It will come again.': 'O momento passa. Ele vai voltar.',
    'The night gives ground': 'A noite recua',
    'The Night the Lamp Broke': 'A Noite em que a Lamparina Quebrou',
    'Unremembered': 'Esquecido',
    'Use the Chalice to take the blood.': 'Use o Cálice para tomar o sangue.',
    "Use the Hunter's Medal to take the silver.": 'Use a Medalha de Caçador para tomar a prata.',
    "Use the Wolf's Fang to take the moon.": 'Use a Presa de Lobo para tomar a lua.',
    'Wenna Sallow, Lamp-Warden': 'Wenna Sallow, Guardiã das Lamparinas',
    'Wenna Sallow§7: Use what I gave you when you are ready. The Hall will open.': 'Wenna Sallow§7: Use o que eu lhe dei quando quiser. O Salão vai abrir.',
    'Wenna Sallow§7: When you are ready, a chalice, a fang or a medal will open the Hall. Your Atlas knows how they are made.': 'Wenna Sallow§7: Quando quiser, um cálice, uma presa ou uma medalha abrem o Salão. O seu Atlas sabe como são feitos.',
    'Where: %s': 'Onde: %s',
    'anywhere': 'em qualquer lugar',
    'You are still standing': 'Você continua de pé',
}


def main():
    en = json.loads((root / 'src/main/resources/assets/noctis/lang/en_us.json').read_text(encoding='utf8'))
    pt = json.loads((root / 'src/main/resources/assets/noctis/lang/pt_br.json').read_text(encoding='utf8'))
    by_text = {}
    for k, v in en.items():
        if k.startswith('noctis.t.') and k not in pt:
            by_text.setdefault(v, []).append(k)
    part, missing = {}, []
    for text, keys in by_text.items():
        hit = None
        for src, tr in PT.items():
            if i18n.esc(src) == text:
                hit = i18n.esc(tr)
                break
        if hit is None:
            missing.append(text)
            continue
        for k in keys:
            part[k] = hit
    if missing:
        print('i18n_story3_pt: no Portuguese for %d strings:' % len(missing))
        for m in missing[:40]:
            print('  ', repr(m))
    out = root / 'build/story3_pt_part.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding='utf8')
    print('i18n_story3_pt: %d translations ready' % len(part))
    if part:
        subprocess.run([sys.executable, '-I', str(root / 'tools/i18n_check.py'), '--lang', 'pt_br', '--merge', str(out)], check=False)


if __name__ == '__main__':
    main()
