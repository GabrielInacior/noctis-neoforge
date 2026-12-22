"""Brazilian Portuguese for the verbs, trials, tempering and grafts (docs/PROGRESSION.md "Verbs"). Run `python tools/i18n.py` first, then

  python tools/i18n_verbs_pt.py          merge the missing translations through tools/i18n_check.py and report any English string with no entry
"""
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]

PT = {
    '%s §7• §c%s': '%s §7• §c%s',
    '%s: charge %s%%, rest %s s': '%s: carga %s%%, descanso %s s',
    '10%% faster stride': 'passo 10%% mais rápido',
    '12%% less damage from blows': '12%% menos de dano de golpes',
    '12%% less damage with your blade': '12%% menos de dano com a lâmina',
    '12%% more damage from magic': '12%% mais de dano mágico recebido',
    '15%% less damage in open daylight': '15%% menos de dano à luz do dia',
    '15%% more damage to foes less hale than you': '15%% mais de dano em quem está mais ferido que você',
    '20%% more damage below half health': '20%% mais de dano abaixo de metade da vida',
    '20%% more damage in the dark': '20%% mais de dano no escuro',
    '20%% more damage when a single foe stands near': '20%% mais de dano quando há só um inimigo perto',
    '25%% more damage with bolts and arrows': '25%% mais de dano com virotes e flechas',
    '30%% more damage from fire': '30%% mais de dano de fogo',
    '40%% more damage from cold': '40%% mais de dano de frio',
    '8%% slower stride': 'passo 8%% mais lento',
    'Blows charge it. Sneak and swap hands to unleash it.': 'Golpes a carregam. Agache e troque as mãos para soltá-la.',
    'Braziers %s of 4': 'Braseiros %s de 4',
    'Dawn Judgement': 'Juízo da Alvorada',
    'Fight inside the moonbeam. Outside it you bleed and the alpha mends. Step off marked ground.': 'Lute dentro do facho de luar. Fora dele você sangra e o alfa se cura. Saia do chão marcado.',
    'Grit at its height': 'Tenacidade no auge',
    'Its clan will smell it on you.': 'O clã dele vai sentir o cheiro em você.',
    'No trial can begin here and now.': 'Nenhuma provação pode começar aqui e agora.',
    'Order hunters cut you 25%% deeper': 'caçadores da Ordem ferem você 25%% mais',
    'Primal Moon': 'Lua Primordial',
    'Red Eclipse': 'Eclipse Rubro',
    'Return to the ring': 'Volte para o anel',
    'Stand on the four braziers to light them, then strike while the ash is bright. Step off marked ground.': 'Fique sobre os quatro braseiros para acendê-los e ataque enquanto a cinza brilha. Saia do chão marcado.',
    'Tempered %s': 'Temperado %s',
    'The Mirror of Thirst': 'O Espelho da Sede',
    'The Moon Alpha': 'O Alfa Lunar',
    'The Order is ready: your next hit smites': 'A Ordem está pronta: o próximo golpe castiga',
    'The Warden of Ash': 'O Guardião das Cinzas',
    'The ash is bright: strike': 'A cinza brilha: ataque',
    'The graft is torn out.': 'O enxerto foi arrancado.',
    'The grafted blood calls the pack': 'O sangue enxertado chama a matilha',
    'The next trial asks for Blood Level %s.': 'A próxima provação pede o Nível de Sangue %s.',
    'The trial is lost. The ring will wait a little before it opens again.': 'A provação foi perdida. O anel espera um pouco antes de se abrir de novo.',
    'There is no such blood left to take.': 'Não há esse sangue para tomar.',
    'Trial won': 'Provação vencida',
    'Trials won: %s of 3': 'Provações vencidas: %s de 3',
    'Ultimate Art rank %s': 'Arte Suprema posto %s',
    'Ultimate Art: %s': 'Arte Suprema: %s',
    'Win a Capstone Trial to learn an Ultimate Art.': 'Vença uma provação final para aprender uma Arte Suprema.',
    'You carry no graft. Fell a Nemesis and take one.': 'Você não tem enxerto. Derrube um Nêmesis e tome um.',
    'You have won every Capstone Trial.': 'Você venceu todas as provações finais.',
    'Your blood drains: bite back. Kill the bats that ward the champion. Step off marked ground.': 'Seu sangue se esvai: morda de volta. Mate os morcegos que protegem o campeão. Saia do chão marcado.',
    'Your blood resonates: strike with the blade': 'Seu sangue ressoa: golpeie com a lâmina',
    '[Accept the trial]': '[Aceitar a provação]',
    '[Graft %s] ': '[Enxertar %s] ',
    'each kill adds 4%% damage for 20 s, up to 20%%': 'cada morte soma 4%% de dano por 20 s, até 20%%',
    'heal 5%% of your blade damage': 'cura 5%% do dano da sua lâmina',
    'no graft healing while poisoned or withering': 'sem cura do enxerto envenenado ou definhando',
    'poison cannot hold you': 'veneno não pega em você',
    'shrug off most fire': 'resiste a quase todo o fogo',
    'slipping leaves you slow for a moment': 'o deslize deixa você lento por um instante',
    'slow in the Nether and in deserts': 'lento no Nether e em desertos',
    'slowly mend while in the dark': 'cura-se devagar no escuro',
    'sneak while sprinting to slip forward': 'agache correndo para deslizar adiante',
    'take half knockback': 'sofre metade do recuo',
    'two spirit wolves answer when you drop below 40%% health': 'dois lobos espirituais atendem quando sua vida cai abaixo de 40%%',
    'your blade leaves a bleeding wound': 'sua lâmina deixa uma ferida que sangra',
    'your blade sets the foe alight': 'sua lâmina incendeia o inimigo',
    '✦ %s is ready: sneak and swap hands': '✦ %s está pronta: agache e troque as mãos',
    '✦ %s rises to rank %s': '✦ %s sobe para o posto %s',
    '✦ A Capstone Trial waits: §f%s§6. Find open ground.': '✦ Uma provação final espera: §f%s§6. Procure terreno aberto.',
    '✦ Frenzy %s': '✦ Frenesi %s',
    '✦ New verb §f%s§7: %s': '✦ Novo verbo §f%s§7: %s',
    '✦ The blood of %s is still warm. Take one of its strengths, flaw and all?': '✦ O sangue de %s ainda está quente. Tomar uma das forças dele, com a fraqueza junto?',
    '✦ Ultimate Art learned: §f%s': '✦ Arte Suprema aprendida: §f%s',
    '✦ You carry the %s of %s now: %s': '✦ Você agora carrega o traço %s de %s: %s',
}


def main():
    lang = root / 'src/main/resources/assets/noctis/lang'
    en = json.loads((lang / 'en_us.json').read_text(encoding='utf8'))
    pt = json.loads((lang / 'pt_br.json').read_text(encoding='utf8'))
    part, missing = {}, []
    for key, text in en.items():
        if key in pt:
            continue
        if text in PT:
            part[key] = PT[text]
        else:
            missing.append(text)
    for text in missing:
        print('i18n_verbs_pt: no Portuguese for', repr(text))
    print('i18n_verbs_pt: %d translations ready' % len(part))
    if part:
        out = root / 'build/verbs_pt_part.json'
        out.parent.mkdir(exist_ok=True)
        out.write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding='utf8')
        subprocess.run([sys.executable, '-I', str(root / 'tools/i18n_check.py'), '--lang', 'pt_br', '--merge', str(out)], check=False)


if __name__ == '__main__':
    main()
