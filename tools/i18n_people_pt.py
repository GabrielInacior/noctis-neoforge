"""Brazilian Portuguese for the people of the towns (docs/POPULATION.md): English text -> pt_br, merged into pt_br.json. Run
`python tools/i18n.py` first so that the English keys exist, then `python tools/i18n_people_pt.py`. The English strings are the source
of truth (TownLook.Job, TownBarks).
"""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]

PT = {
    'Labourer': 'Peão',
    'Porter': 'Carregador',
    'Farmhand': 'Lavrador',
    'Artisan': 'Artesão',
    'Miner': 'Mineiro',
    'Water carrier': 'Aguadeiro',
    'Sweeper': 'Varredor',
    'Regular of the tavern': 'Freguês da taverna',
    'Clerk': 'Escrivão',
    'Lamplighter': 'Acendedor de lampiões',
    'Forager': 'Coletor',
    'Traveller': 'Viajante',
    'Get inside! Bar the door behind you!': 'Para dentro! Tranque a porta atrás de você!',
    'The alarm! Where are the guards?': 'O alarme! Onde estão os guardas?',
    'Not now. Run.': 'Agora não. Corra.',
    'They are camped outside the walls. Nobody comes or goes.': 'Acamparam do lado de fora dos muros. Ninguém entra nem sai.',
    'If the gate falls, we fall with it.': 'Se o portão cair, caímos junto.',
    'Count the bread. It has to last the siege.': 'Conte os pães. Têm de durar o cerco inteiro.',
    'We are still sweeping up the ash.': 'Ainda estamos varrendo as cinzas.',
    'Not all of us saw the end of that raid.': 'Nem todos nós vimos o fim daquele ataque.',
    'We will build it again. What else is there to do?': 'Vamos reconstruir. O que mais há para fazer?',
    'The stores are nearly bare.': 'Os armazéns estão quase vazios.',
    'No caravan in days. Somebody is cutting the road.': 'Nenhuma caravana há dias. Alguém está cortando a estrada.',
    'I would trade my best boots for a loaf.': 'Eu trocaria minhas melhores botas por um pão.',
    'New masters. Same taxes, worse manners.': 'Donos novos. Os mesmos impostos, modos piores.',
    'Keep your voice down. They listen.': 'Fale baixo. Eles escutam.',
    'This was ours, not long ago.': 'Isto era nosso, não faz muito tempo.',
    'My cousin marched with the last column. No word yet.': 'Meu primo marchou com a última coluna. Sem notícias até agora.',
    'War is good for smiths and nobody else.': 'A guerra é boa para os ferreiros e para mais ninguém.',
    'They say the enemy is nearer than the captains admit.': 'Dizem que o inimigo está mais perto do que os capitães admitem.',
    "Keep that shape away from the children's quarter.": 'Mantenha essa forma longe do bairro das crianças.',
    'By all that is left... what are you?': 'Por tudo o que ainda resta... o que é você?',
    'Put your skin back on, or take it elsewhere.': 'Vista a sua pele de volta, ou leve isso para outro lugar.',
    'We know what you did.': 'Sabemos o que você fez.',
    'You are not welcome here.': 'Você não é bem-vindo aqui.',
    'The guards have your description.': 'Os guardas têm a sua descrição.',
    'Stranger. Mind your hands.': 'Forasteiro. Cuidado com as mãos.',
    'I have nothing for you.': 'Não tenho nada para você.',
    'Move along.': 'Siga o seu caminho.',
    'Good to see you again, friend of the house.': 'Que bom ver você de novo, amigo da casa.',
    'They speak well of you at the tavern.': 'Falam bem de você na taverna.',
    'If you need anything, ask at the counters. Tell them I sent you.': 'Se precisar de algo, pergunte nos balcões. Diga que fui eu que mandei.',
    'Late to be out.': 'Tarde para estar na rua.',
    'The lamps are lit. Stay near them.': 'Os lampiões estão acesos. Fique perto deles.',
    'One more and then home.': 'Mais uma e depois para casa.',
    'Fair enough weather for work.': 'Tempo bom o bastante para trabalhar.',
    'The market is busy today.': 'O mercado está cheio hoje.',
    'Mind the cart.': 'Olha a carroça.',
    'The sun is a rumour I prefer not to check.': 'O sol é um boato que prefiro não conferir.',
    'The court keeps late hours, and so do we.': 'A corte vira a noite, e nós também.',
    'Draw the shutters before dawn.': 'Feche as venezianas antes do amanhecer.',
    'The moon is filling. You can feel it in the teeth.': 'A lua está enchendo. Dá para sentir nos dentes.',
    'The pack eats first, the rest of us after.': 'A matilha come primeiro, o resto de nós depois.',
    'Good hunting, traveller.': 'Boa caçada, viajante.',
    'Salt on the sill, silver by the bed.': 'Sal no parapeito, prata ao lado da cama.',
    'The bell rings and we answer.': 'O sino toca e nós respondemos.',
    'Light keep you.': 'Que a luz o guarde.',
    'Stone does not carry itself.': 'Pedra não se carrega sozinha.',
    'My back will remember this wall.': 'Minhas costas não vão esquecer esta parede.',
    'Make way, heavy load!': 'Abram caminho, carga pesada!',
    'Three more trips and I am done.': 'Mais três viagens e acabou.',
    'The soil is sour this year.': 'A terra está azeda este ano.',
    'Weeds do not fear anything.': 'Erva daninha não tem medo de nada.',
    'A good hinge lasts longer than the house.': 'Uma boa dobradiça dura mais que a casa.',
    'Who borrowed my chisel?': 'Quem pegou meu cinzel?',
    'The deep seams ring like bells.': 'Os veios do fundo soam como sinos.',
    'Dust gets into everything.': 'A poeira entra em tudo.',
    'Water for the pots, water for the forge.': 'Água para as panelas, água para a forja.',
    'The well is the only honest thing here.': 'O poço é a única coisa honesta por aqui.',
    'Boots. Always boots on my clean stones.': 'Botas. Sempre botas nas minhas pedras limpas.',
    'You would not believe what people drop.': 'Você não acreditaria no que as pessoas deixam cair.',
    'Sit! The first cup is the cheapest.': 'Sente-se! O primeiro copo é o mais barato.',
    'I heard it from a man who heard it from a caravan.': 'Ouvi de um homem que ouviu de uma caravana.',
    'Everything is written down somewhere.': 'Tudo está anotado em algum lugar.',
    'The accounts do not balance, again.': 'As contas não fecham, de novo.',
    'A dark lamp is an invitation.': 'Lampião apagado é um convite.',
    'I have lit every post twice tonight.': 'Acendi todos os postes duas vezes esta noite.',
    'Good roots near the old stones, if you dare.': 'Há boas raízes perto das pedras antigas, se tiver coragem.',
    'Never pick what grows on a grave. Mostly.': 'Nunca colha o que cresce num túmulo. Quase nunca.',
    'The roads are worse than last season.': 'As estradas estão piores que na estação passada.',
    'I am only passing through.': 'Estou só de passagem.',
}

KEYS = {'entity.noctis.townsfolk': 'Morador'}


def main():
    lang = root / 'src/main/resources/assets/noctis/lang'
    en = json.loads((lang / 'en_us.json').read_text(encoding='utf-8'))
    path = lang / 'pt_br.json'
    raw = path.read_bytes().decode('utf-8')
    nl = '\r\n' if '\r\n' in raw else '\n'
    data = json.loads(raw)
    missing = []
    for text, pt in PT.items():
        found = [k for k, v in en.items() if v == text]
        if not found:
            missing.append(text)
        for k in found:
            data.setdefault(k, pt)
    for k in ('noctis.ui.folk_name', 'noctis.ui.folk_says'):
        data.setdefault(k, en[k])
    data.update(KEYS)
    out = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
    path.write_bytes(out.replace('\n', nl).encode('utf-8'))
    for m in missing:
        print('not in en_us:', m)


if __name__ == '__main__':
    main()
