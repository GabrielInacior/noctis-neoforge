"""Brazilian Portuguese for the Road of Realms (docs/PROGRESSION_REALMS.md). Run `python tools/i18n.py` first so that the English keys exist,
then `python tools/i18n_road_pt.py`. The English strings in Road, Gehena, Rites and Web are the source of truth."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]

PT = {
    'A Broken Dynasty': 'Uma dinastia quebrada',
    "Beyond every map of the Order. Nyx's eye opens the last lock.": 'Além de todos os mapas da Ordem. O olho de Nyx abre a última tranca.',
    'Cross the Threshold Mirror into the Limiar and fell a Sovereign at its dais.': 'Atravesse o Espelho do Limiar e derrote um Soberano no estrado dele.',
    'Defeat a King of Gehena at a Pact Altar with the gem of his house.': 'Derrote um Rei de Gehena em um Altar do Pacto com a gema da casa dele.',
    'Each day the Nether, the Limiar, the End and Gehena pay a tithe to whoever hunts there.': 'A cada dia o Nether, o Limiar, o End e Gehena pagam um tributo a quem caça neles.',
    'Fire is the one thing the night cannot make. Take it from them.': 'O fogo é a única coisa que a noite não sabe fazer. Tome-o deles.',
    'First crossing • Blood XP and silver for the journey.': 'Primeira travessia • XP de Sangue e prata para a jornada.',
    'Frame a Crimson Gate with Profane Obsidian, which drinks Mirror Silver from the Limiar, and step into Gehena.': 'Erga um Portal Carmesim de Obsidiana Profana, que bebe Prata Espelhada do Limiar, e entre em Gehena.',
    'Gehena, Blood Level 90. Wakes the Hollow Seraph. Needs a Spirit Pearl of the Limiar.': 'Gehena, Nível de Sangue 90. Desperta o Serafim Oco. Exige uma Pérola Espiritual do Limiar.',
    'Go to the Nether and bring back Blaze Rods: the Eyes of Ender that call a Sovereign are made of them.': 'Vá ao Nether e traga Varas de Blaze: os Olhos de Ender que chamam um Soberano são feitos delas.',
    'Here': 'Aqui',
    'Home, or the nearest thing to it. The packs are watching what you will take.': 'Sua casa, ou o mais perto disso. As matilhas observam o que você vai levar.',
    'No moon here. Take the fire and go back to the pack.': 'Aqui não há lua. Pegue o fogo e volte para a matilha.',
    "Nothing howls here. Nyx's eye opens the last lock.": 'Nada uiva aqui. O olho de Nyx abre a última tranca.',
    'Nyx keeps what the night forgot. Her eye opens the last lock.': 'Nyx guarda o que a noite esqueceu. O olho dela abre a última tranca.',
    'One road joins the realms. Each step opens the next.': 'Uma estrada une os reinos. Cada passo abre o próximo.',
    '☄ %s: §f%s': '☄ %s: §f%s',
    'Slay Nyx in the End and use the Pilgrim Key with her Void Eye in your offhand.': 'Derrote Nyx no End e use a Chave do Peregrino com o Olho do Vazio dela na mão secundária.',
    'Slay Vharn in the Nether and use the Pilgrim Key with his Cinder Heart in your offhand.': 'Derrote Vharn no Nether e use a Chave do Peregrino com o Coração de Cinzas dele na mão secundária.',
    'Step %s of %s': 'Passo %s de %s',
    'The Borrowed Fire': 'O fogo emprestado',
    'The Cinder Heart': 'O Coração de Cinzas',
    'The Country of the Night': 'A terra da noite',
    'The Country of Wolves': 'A terra dos lobos',
    'The crusade the Order never dared. Break the dynasties.': 'A cruzada que a Ordem nunca ousou. Quebre as dinastias.',
    'The First Blood': 'O primeiro sangue',
    'The heart alone will not wake it: first fell a Sovereign of the Limiar.': 'Só o coração não a desperta: antes, derrote um Soberano do Limiar.',
    'The key stays cold over the heart. No Sovereign of the Limiar has fallen to you: cross the Mirror, call one at the dais, and come back.': 'A chave continua fria sobre o coração. Nenhum Soberano do Limiar caiu diante de você: atravesse o Espelho, chame um no estrado e volte.',
    'The Limiar': 'O Limiar',
    'The Nether': 'O Nether',
    'The Nether, through a portal of obsidian': 'O Nether, por um portal de obsidiana',
    'The Order buys its powder here. Take the fire, keep your name.': 'A Ordem compra a pólvora aqui. Pegue o fogo, guarde o seu nome.',
    'The Order pays the bounty of this realm. Come back tomorrow.': 'A Ordem paga a recompensa deste reino. Volte amanhã.',
    "The Order's oldest warrant is for the three Sovereigns. Their trophies are the proof.": 'O mandado mais antigo da Ordem é contra os três Soberanos. Os troféus deles são a prova.',
    'The realm pays its tithe. Come back tomorrow.': 'O reino paga o seu tributo. Volte amanhã.',
    'The road is walked': 'A estrada foi percorrida',
    'The Road of Realms': 'A estrada dos reinos',
    'The Road %s: %s': 'A estrada %s: %s',
    '☄ The road still asks: §f%s': '☄ A estrada ainda pede: §f%s',
    'The Seraph also asks for a Spirit Pearl from the Limiar.': 'O Serafim também pede uma Pérola Espiritual do Limiar.',
    'The Sovereigns ignore anyone below Blood Level %s. Explore, mine Mirror Silver and come back.': 'Os Soberanos ignoram quem está abaixo do Nível de Sangue %s. Explore, minere Prata Espelhada e volte.',
    "The vampires' own country. Every den here is a wound you can close.": 'A terra dos vampiros. Cada covil aqui é uma ferida que você pode fechar.',
    'The Void Eye': 'O Olho do Vazio',
    "Today's tithe of this realm: %s of %s": 'Tributo de hoje neste reino: %s de %s',
    'Wake the Seraph in Gehena. The rite also asks for a Spirit Pearl from the Limiar.': 'Desperte o Serafim em Gehena. O rito também pede uma Pérola Espiritual do Limiar.',
    'Win the Trial of your pact at a Pact Altar.': 'Vença a Provação do seu pacto em um Altar do Pacto.',
    "You are a guest in the wolves' country. The Sovereigns still owe your House an answer.": 'Você é visita na terra dos lobos. Os Soberanos ainda devem uma resposta à sua Casa.',
    'Your blood is ripe • Fell the Sovereigns of the Limiar: one opens the road to Gehena, three give Stage III': 'Seu sangue está maduro • Derrote os Soberanos do Limiar: um abre o caminho para Gehena, três dão o Estágio III',
    'Your own country at last. A dynasty stands between you and the throne.': 'Enfim a sua terra. Uma dinastia está entre você e o trono.',
}


def main():
    en_path = root / 'src/main/resources/assets/noctis/lang/en_us.json'
    pt_path = root / 'src/main/resources/assets/noctis/lang/pt_br.json'
    en = json.loads(en_path.read_text(encoding='utf-8'))
    pt = json.loads(pt_path.read_text(encoding='utf-8'))
    strip = lambda s: s.replace('%%', '%')
    merged = 0
    for k, v in en.items():
        value = PT.get(v) or PT.get(strip(v))
        if k.startswith('noctis.t.') and value and pt.get(k) != value:
            pt[k] = value
            merged += 1
    pt_path.write_text(json.dumps(pt, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    print(f'pt_br: {merged} road strings merged')


if __name__ == '__main__':
    main()
