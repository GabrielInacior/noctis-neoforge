"""Brazilian Portuguese for the progression layer's screen and messages (docs/PROGRESSION.md "Depth round").

English in the Java sources is the source of truth (tools/i18n.py merges it into en_us.json). This tool looks up every English text below,
computes the key the game computes and sets the pt_br line. The names and texts of doctrines, glyphs, feats and ranks come from
tools/prog_data.py. Safe to run again.

  python tools/prog_pt.py
"""
from pathlib import Path
import json, sys
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools'))
import i18n
LANG = root / 'src/main/resources/assets/noctis/lang'

PT = {
'✦ A doctrine waits: choose one in the Path screen': '✦ Uma doutrina espera: escolha uma na tela do Caminho',
'A free respec was spent (%s left).': 'Uma redistribuição grátis foi usada (restam %s).',
'a rank': 'por posto',
'A respec costs %s Renown. You have %s.': 'Redistribuir custa %s de Renome. Você tem %s.',
'A respec now costs %s Renown': 'Redistribuir agora custa %s de Renome',
'Any art': 'Qualquer arte',
'Arts, Callings and worn sets of one spoke. The best two spokes pay.': 'Artes, Chamados e conjuntos vestidos de um mesmo raio. Os dois melhores raios pagam.',
'At Blood Level %s all experience turns to Paragon ranks. Each rank is one point for the tracks below, small and capped.': 'No Nível de Sangue %s toda a experiência vira postos de Paragon. Cada posto é um ponto para as trilhas abaixo, pequeno e limitado.',
'Attacks only': 'Só ataques',
'Blood Level %s': 'Nível de Sangue %s',
'Blows turned away': 'Golpes desviados',
'Bosses: %s%% health': 'Chefes: %s%% de vida',
'Cast an art a few times and it will show up here.': 'Lance uma arte algumas vezes e ela aparecerá aqui.',
'Change: %s Renown': 'Trocar: %s de Renome',
'Choose how hard the world fights you. A tier opens when you fell a boss or a Nemesis in the one below, and each five Blood Levels lift the ceiling.': 'Escolha o quanto o mundo luta contra você. Um nível abre quando você derruba um chefe ou um Nêmesis no anterior, e a cada cinco Níveis de Sangue o teto sobe.',
'Click a glyph to set it in the chosen slot. Right-click a slot to empty it. Changing a filled slot costs %s Renown a rank.': 'Clique em um glifo para colocá-lo no espaço escolhido. Clique com o botão direito num espaço para esvaziá-lo. Trocar um espaço cheio custa %s de Renome por posto.',
'Damage a hit': 'Dano por golpe',
'Damage you take from monsters: %s%%': 'Dano que você recebe dos monstros: %s%%',
'Doctrine': 'Doutrina',
'✦ Doctrine %s §7sworn': '✦ Doutrina %s §7jurada',
'Doctrines are for a character with a pact.': 'Doutrinas são para quem tem um pacto.',
'Elites among natives: +%s%% a tier': 'Elites entre os nativos: +%s%% por nível',
'✦ Feat §f%s §7• %s': '✦ Façanha §f%s §7• %s',
'Feats': 'Façanhas',
'✦ Glyph %s §7set on %s': '✦ Glifo %s §7colocado em %s',
'Glyphs': 'Glifos',
'Glyphs are written by use: rank %s of an art opens a slot, rank %s a second.': 'Glifos nascem do uso: o posto %s de uma arte abre um espaço, o posto %s um segundo.',
'Green: growth since your last milestone': 'Verde: crescimento desde o último marco',
'Mastery rank %s of %s': 'Posto de maestria %s de %s',
'Monsters: %s%% health': 'Monstros: %s%% de vida',
'Not enough Renown to change a sworn doctrine.': 'Renome insuficiente para trocar uma doutrina jurada.',
'Not enough Renown to rebind the glyph.': 'Renome insuficiente para trocar o glifo.',
'Nothing yet. The first doctrine opens at Blood Level %s.': 'Nada ainda. A primeira doutrina abre no Nível de Sangue %s.',
'opens at Blood Level %s': 'abre no Nível de Sangue %s',
'✦ Paragon rank %s §7• %s points to spend (Path screen)': '✦ Posto de Paragon %s §7• %s pontos para gastar (tela do Caminho)',
'Paragon rank %s  •  %s of %s experience': 'Posto de Paragon %s  •  %s de %s de experiência',
'Path': 'Caminho',
'Points to spend: %s. Taking one back costs 5 Renown.': 'Pontos para gastar: %s. Tirar um de volta custa 5 de Renome.',
'Power by Blood Level': 'Poder por Nível de Sangue',
'Power Level': 'Nível de Poder',
'Power Level %s': 'Nível de Poder %s',
'Power Level %s → %s (+%s%%)': 'Nível de Poder %s → %s (+%s%%)',
'✦ Power spike §7• health %s → %s • damage a hit %s → %s • speed %s%% → %s%%': '✦ Salto de poder §7• vida %s → %s • dano por golpe %s → %s • velocidade %s%% → %s%%',
'Reach mastery rank %s with this art to open its first glyph slot.': 'Alcance o posto de maestria %s com esta arte para abrir o primeiro espaço de glifo.',
'Renown': 'Renome',
'Renown and Paragon from kills: %s%%': 'Renome e Paragon das mortes: %s%%',
'Renown rank': 'Posto de Renome',
'✦ Renown rank §f%s': '✦ Posto de Renome §f%s',
'Renown %s': 'Renome %s',
'Resonance': 'Ressonância',
'✦ +%s Blood Web point': '✦ +%s ponto da Teia de Sangue',
'%s earned': '%s ganhos',
'%s more Renown for %s': 'Mais %s de Renome para %s',
'%s of %s feats done': '%s de %s façanhas cumpridas',
'Sheet': 'Ficha',
'Slot %s: empty': 'Espaço %s: vazio',
'Slot %s: rank %s': 'Espaço %s: posto %s',
'Speed': 'Velocidade',
'Swear the earlier doctrine first.': 'Jure primeiro a doutrina anterior.',
'Swearing the first time is free. Changing a sworn doctrine costs Renown.': 'Jurar pela primeira vez é grátis. Trocar uma doutrina jurada custa Renome.',
'That art has not mastered enough for a second glyph.': 'Essa arte ainda não tem maestria para um segundo glifo.',
'That cannot be changed now.': 'Isso não pode ser mudado agora.',
'That doctrine tier is not open yet.': 'Esse nível de doutrina ainda não está aberto.',
'That glyph does not fit this art.': 'Esse glifo não serve a esta arte.',
'That title is not yours yet.': 'Esse título ainda não é seu.',
'That Torment is not open to you.': 'Esse Tormento não está aberto para você.',
'The art already carries that glyph.': 'A arte já leva esse glifo.',
'The respec cost %s Renown.': 'Redistribuir custou %s de Renome.',
'There is no such doctrine.': 'Essa doutrina não existe.',
'Three oaths of the blood, one at each age. Each gives and takes: pick the one that fits how you fight.': 'Três juramentos do sangue, um para cada idade. Cada um dá e tira: escolha o que combina com o seu jeito de lutar.',
'Tier %s: %s': 'Nível %s: %s',
'Title': 'Título',
'✦ Title earned: §f%s': '✦ Título conquistado: §f%s',
'Title worn: %s': 'Título em uso: %s',
'To spend: %s Renown  •  free respecs: %s': 'Para gastar: %s de Renome  •  redistribuições grátis: %s',
'Torment': 'Tormento',
'✦ Torment is open: harder foes, richer rewards (Path screen)': '✦ O Tormento está aberto: inimigos mais duros, recompensas maiores (tela do Caminho)',
'Torment lifted.': 'Tormento suspenso.',
'Torment opens at Blood Level %s. Foes grow tougher and pay more, tier by tier.': 'O Tormento abre no Nível de Sangue %s. Os inimigos ficam mais duros e pagam mais, nível a nível.',
'✦ Torment %s §7• Foes are tougher; kills, Renown and Paragon pay %s%% more': '✦ Tormento %s §7• Os inimigos são mais duros; mortes, Renome e Paragon pagam %s%% a mais',
'✦ Torment %s §7is open to you': '✦ O Tormento %s §7está aberto para você',
"Waiting for your character's records. Open the Pact Menu once if this stays empty.": 'Esperando os registros do seu personagem. Abra o Menu do Pacto uma vez se isto continuar vazio.',
'Wear the title %s': 'Usar o título %s',
'Web points from feats and ranks: %s of %s': 'Pontos da Teia por façanhas e postos: %s de %s',
'Worn': 'Em uso',
'You do not know that art.': 'Você não conhece essa arte.',
'Your numbers': 'Seus números',
'Your Power Level is now %s': 'Seu Nível de Poder agora é %s',
'Other': 'Outro',
}
KEYS = {'key.noctis.path': ('Open the Path screen', 'Abrir a tela do Caminho')}
OTHER = {  # the Controls entry in the other languages (the game falls back to English where a file lacks it)
 'es_es': 'Abrir la pantalla del Camino', 'fr_fr': "Ouvrir l'écran de la Voie", 'de_de': 'Pfad-Fenster öffnen', 'it_it': 'Apri la schermata del Cammino',
 'ru_ru': 'Открыть экран Пути', 'zh_cn': '打开道途界面', 'ja_jp': '道の画面を開く'}


def main():
    en = json.load(open(LANG / 'en_us.json', encoding='utf8'))
    pt = json.load(open(LANG / 'pt_br.json', encoding='utf8'))
    set_ = {}
    for text, tr in PT.items():
        found = False
        for lead in ('', '§6', '§c', '§d', '§7'):
            k = i18n.key(lead + text)
            if k in en:
                set_[k] = tr
                found = True
        if not found and text != 'Other':
            print('no English key for', repr(text))
    for k, (e, p) in KEYS.items():
        en[k] = e
        set_[k] = p
    (LANG / 'en_us.json').write_text(json.dumps(dict(sorted(en.items())), ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    n = 0
    for k, v in set_.items():
        if pt.get(k) != v:
            pt[k] = v
            n += 1
    (LANG / 'pt_br.json').write_text(json.dumps(dict(sorted(pt.items())), ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    for l, text in OTHER.items():
        d = json.load(open(LANG / (l + '.json'), encoding='utf8'))
        d['key.noctis.path'] = text
        (LANG / (l + '.json')).write_text(json.dumps(dict(sorted(d.items())), ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print('prog_pt: %d lines set' % n)


main()
