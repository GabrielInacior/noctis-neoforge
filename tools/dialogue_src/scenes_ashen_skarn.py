"""Ashen Pack: Skarn the Unfed, Packleader. His pack holds together on the promise of a king who will walk out of the ice."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def lock(text, go, cond, why, do=(), weight='minor', confirm=None):
    return O(text, go, if_=[cond], show=True, why=why, do=list(do), weight=weight, confirm=confirm)


SCENES = []
CAST = {'skarn': ('Skarn the Unfed, Packleader', 'ashen', 'Clipped, possessive, bangs a bone on the table; he holds a starving pack together with a king in the ice he knows is dead.')}
FLAGS = {
    'skarn_met': 'The player has stood at Skarn\'s table in the Ashen Warren.',
    'skarn_fed_pack': 'The player brought meat to the Ashen instead of to Skarn.',
    'skarn_went_down': 'The player carried Skarn\'s offering down to the king in the Frozen Catacombs.',
    'skarn_king_lie_exposed': 'The player told the Ashen Pack that their king in the ice is dead. Hush and Tallow read this.',
    'skarn_king_lie_kept': 'The player learned the king is a corpse and kept the lie for Skarn.',
    'skarn_king_lie_bought': 'The player learned the king is a corpse and made Skarn pay for their silence.',
}
RIPPLES = {}
RUMOURS = {'skarn_king_lie': ('The Ashen say their king sleeps in the glacier. A man who has seen him says nobody sleeps with that hole in their chest.', 'Os Cinzentos dizem que o rei deles dorme na geleira. Um homem que o viu diz que ninguém dorme com aquele buraco no peito.')}

A = ['char:skarn', 'faction:ashen', 'kind:arc']

SCENES.append(S('skarn_1', 'skarn', {
    'start': N(t('A thighbone hits the table and the Warren goes quiet. My ice. My smoke. My air, that you are breathing, so tell me what you brought to pay for it.',
                 'Um fêmur bate na mesa e a Toca se cala. Meu gelo. Minha fumaça. Meu ar, que você está respirando, então diga o que trouxe para pagar por ele.'), [
        lock(t('Meat. For your table.', 'Carne. Para a sua mesa.'), 'meat', 'item:minecraft:cooked_beef*8',
             t('[8 steak] you came to a hungry house empty', '[8 bifes] você veio de mãos vazias a uma casa com fome'), do=['take:minecraft:cooked_beef*8', 'flag:skarn_met', 'esteem:+6'], weight='major'),
        O(t('A pair of hands that can work.', 'Um par de mãos que sabem trabalhar.'), 'hands', do=['flag:skarn_met']),
        lock(t('[Werewolf] Nothing. A wolf does not pay for air.', '[Lobisomem] Nada. Lobo não paga pelo ar.'), 'teeth', 'pact:werewolf',
             t('[Werewolf] say that without fangs and they will eat you', '[Lobisomem] diga isso sem presas e eles comem você'), do=['flag:skarn_met', 'esteem:+4']),
        O(t('I brought nothing and I owe you less.', 'Não trouxe nada e devo menos ainda.'), 'out', do=['esteem:-6', 'grudge:+3']),
    ]),
    'meat': N(t('He counts it with his eyes and does not take one. Down the long table sixty faces watch the meat and not you, and you notice that the plate in front of him is clean and has been clean a long time.',
                'Ele conta com os olhos e não pega nenhum. Ao longo da mesa sessenta rostos olham a carne e não você, e você repara que o prato na frente dele está limpo e faz tempo que está limpo.'), [
        O(t('Why do they call you the Unfed?', 'Por que chamam você de Famélico?'), 'unfed'),
        O(t('Give it to the young ones, then.', 'Dê aos pequenos, então.'), 'unfed', do=['flag:skarn_fed_pack', 'conscience:-1', 'esteem:+4']),
    ], speaker='narrator'),
    'unfed': N(t('Because I eat last. After the last cub, after the lame, after the dog. Most nights there is no after.',
                 'Porque como por último. Depois do último filhote, depois do manco, depois do cachorro. Quase toda noite não existe depois.'), end=True),
    'hands': N(t('Hands. The bone comes down again, softer. Hands are mine once they work for me, and so is whatever they find in the snow.',
                 'Mãos. O osso desce de novo, mais manso. Mãos são minhas depois que trabalham para mim, e o que elas acharem na neve também.'), [
        O(t('Half of what they find.', 'Metade do que elas acharem.'), 'end', do=['esteem:-1', 'conscience:+1', 'trade']),
        O(t('Agreed. Set them to something.', 'Fechado. Ponha-as em alguma coisa.'), 'end', do=['quest.start:supply', 'esteem:+3'], weight='major'),
    ]),
    'teeth': N(t('He laughs with every tooth he has. No. It does not. Sit, cousin, and when the king walks out of the ice you may tell him you were rude to me.',
                 'Ele ri com todos os dentes que tem. Não. Não paga. Senta, primo, e quando o rei sair do gelo pode contar a ele que foi insolente comigo.'), end=True),
    'out': N(t('Then hold your breath as far as the door. I will know if you steal any.',
               'Então prende a respiração até a porta. Eu vou saber se roubar um pouco.'), end=True),
}, tags=A + ['arc:1', 'trigger:talk', 'needs:level>=55']))

SCENES.append(S('skarn_2', 'skarn', {
    'start': N(t('Midwinter the king is fed. A heart, carried down into the Catacombs and laid before him, so he wakes strong. My wolves weep when they see him and weeping wolves drop things, so you will carry it.',
                 'No solstício o rei come. Um coração, levado Catacumbas abaixo e posto diante dele, para que acorde forte. Os meus lobos choram quando o veem e lobo chorando derruba as coisas, então quem leva é você.'), [
        O(t('I will carry it down.', 'Eu levo lá embaixo.'), 'down', do=['quest.start:relic', 'flag:skarn_went_down'], weight='major'),
        lock(t('[Vampire] A heart that has stopped. Whom is it meant to nourish?', '[Vampiro] Um coração parado. A quem ele deveria alimentar?'), 'dead', 'pact:vampire',
             t('[Vampire] you would need to know what the dead eat', '[Vampiro] seria preciso saber o que os mortos comem')),
        O(t('Has he ever eaten one?', 'Ele já comeu algum?'), 'ever', do=['grudge:+2']),
        O(t('Feed your king yourself.', 'Alimente o seu rei você mesmo.'), 'no', do=['esteem:-4']),
    ]),
    'dead': N(t('The bone stops an inch above the table. It is the only time you have seen it not arrive. Carry it, leech, and look at your feet while you do.',
                'O osso para a um dedo da mesa. É a única vez que você o vê não chegar. Carregue, sanguessuga, e olhe para os pés enquanto carrega.'), [
        O(t('I will look at my feet.', 'Vou olhar para os pés.'), 'down', do=['quest.start:relic', 'flag:skarn_went_down', 'conscience:-1'], weight='major'),
        O(t('I rarely do what I am told.', 'Raramente faço o que me mandam.'), 'no'),
    ], speaker='narrator'),
    'ever': N(t('Every year the plate comes back empty. I bring it back myself. Do you want to ask me another question, in my house, in front of them?',
                'Todo ano o prato volta vazio. Eu mesmo o trago de volta. Quer me fazer outra pergunta, na minha casa, na frente deles?'), [
        O(t('No. Give me the heart.', 'Não. Me dê o coração.'), 'down', do=['quest.start:relic', 'flag:skarn_went_down'], weight='major'),
        O(t('One more, and I will save it.', 'Mais uma, e vou guardar para depois.'), 'no', do=['grudge:+3']),
    ]),
    'down': N(t('At the bottom a tall man in a crown of antlers sits behind a yard of blue ice, hands on his knees, patient as a church. At the foot of the wall there are thirty years of hearts, frozen in a heap, untouched.',
                'No fundo, um homem alto com uma coroa de galhadas está sentado atrás de um metro de gelo azul, mãos nos joelhos, paciente feito igreja. Ao pé da parede há trinta anos de corações, congelados num monte, intocados.'), end=True, speaker='narrator'),
    'no': N(t('Then go on being nothing of mine. It is cheaper.',
              'Então continue não sendo nada meu. Sai mais barato.'), end=True),
}, tags=A + ['arc:2', 'needs:flag:seen_skarn_1']))

SCENES.append(S('skarn_3', 'skarn', {
    'start': N(t('He has followed you down alone and without the bone. You are both looking at the king, and from this close the dark mark under his ribs is a spear hole, packed carefully with snow.',
                 'Ele desceu atrás de você, sozinho e sem o osso. Vocês dois olham o rei, e de perto assim a marca escura sob as costelas é um furo de lança, preenchido com neve, com todo o cuidado.'), [
        O(t('He is dead.', 'Ele está morto.'), 'truth'),
        O(t('Who packed the wound?', 'Quem tapou a ferida?'), 'truth', do=['conscience:-1']),
        lock(t('[Hunter] That is an Order spearhead. He died before he ever saw this ice.', '[Caçador] Isso é ponta de lança da Ordem. Ele morreu antes de ver este gelo.'), 'truth', 'pact:hunter',
             t('[Hunter] you would not know the Order\'s steel', '[Caçador] você não conhece o aço da Ordem'), do=['esteem:-2']),
    ], speaker='narrator'),
    'truth': N(t('I dragged him here. I sat him down and poured the water over him for two nights until the wall was thick enough. Four hundred wolves had no food and no reason, and I could only get them one of the two.',
                 'Eu o arrastei até aqui. Sentei-o e joguei água por cima duas noites, até a parede ficar grossa o bastante. Quatrocentos lobos não tinham comida nem motivo, e eu só conseguia arranjar uma das duas coisas.'), [
        O(t('Then he sleeps. I saw a sleeping king.', 'Então ele dorme. Eu vi um rei dormindo.'), 'kept', do=['flag:skarn_king_lie_kept', 'conscience:-1', 'esteem:+10'], weight='major'),
        O(t('Silence is a trade good. Make an offer.', 'Silêncio é mercadoria. Faça uma oferta.'), 'bought', do=['flag:skarn_king_lie_bought', 'give:noctis:moonsteel*6', 'conscience:+2', 'grudge:+10'], weight='major'),
        O(t('They will hear it from me at the Warren.', 'Eles vão ouvir de mim, na Toca.'), 'exposed', weight='defining',
          do=['flag:skarn_king_lie_exposed', 'rumour:skarn_king_lie', 'conscience:+1', 'grudge:+20'],
          confirm=t('You will tell a starving pack that the only thing they are waiting for is dead. This cannot be undone.', 'Você vai dizer a uma matilha faminta que a única coisa que ela espera está morta. Isso não pode ser desfeito.')),
        O(t('And what are you waiting for, Skarn?', 'E você, está esperando o quê, Skarn?'), 'you'),
    ]),
    'you': N(t('For someone else to know. He sits down on the heap of hearts as if his strings were cut. Thirty years. Do you know how heavy it is to be the only one who is not waiting?',
               'Que mais alguém soubesse. Ele se senta no monte de corações como se lhe tivessem cortado os fios. Trinta anos. Sabe o peso de ser o único que não está esperando?'), [
        O(t('Now there are two of us.', 'Agora somos dois.'), 'kept', do=['flag:skarn_king_lie_kept', 'conscience:-1', 'esteem:+12'], weight='major'),
        O(t('Then put it down. I will tell them for you.', 'Então ponha no chão. Eu conto a eles por você.'), 'exposed', do=['flag:skarn_king_lie_exposed', 'rumour:skarn_king_lie', 'grudge:+8'], weight='major'),
    ]),
    'kept': N(t('He picks up a heart that fell from the pile and sets it back in its place with both hands. Next midwinter you come down with me. I am tired of carrying the plate back alone.',
                'Ele pega um coração que caiu do monte e o devolve ao lugar com as duas mãos. No próximo solstício você desce comigo. Cansei de trazer o prato de volta sozinho.'), end=True),
    'bought': N(t('Six bars, out of the cubs\' winter. Mine, and now yours, and I want you to remember what it was made of when you wear it.',
                  'Seis barras, tiradas do inverno dos filhotes. Eram minhas, agora são suas, e quero que se lembre do que eram feitas quando vestir.'), end=True),
    'exposed': N(t('He does not reach for you. He nods, very slowly, like a man hearing what the weather will be. Say it kindly. That is all I will ever ask you for.',
                   'Ele não avança em você. Assente bem devagar, como quem ouve a previsão do tempo. Diga com delicadeza. É a única coisa que vou pedir a você na vida.'), end=True),
}, tags=A + ['arc:3', 'needs:flag:seen_skarn_2']))

SCENES.append(S('skarn_4a', 'skarn', {
    'start': N(t('Half the fires in the Warren are out. Skarn sits alone at the long table with a full plate of food in front of him, the first you have ever seen there, and he has not touched it.',
                 'Metade das fogueiras da Toca está apagada. Skarn está sozinho na mesa comprida com um prato cheio à frente, o primeiro que você já viu ali, e não tocou nele.'), [
        O(t('Where did they go?', 'Para onde eles foram?'), 'gone'),
        O(t('Eat, Skarn.', 'Coma, Skarn.'), 'eat', do=['conscience:-1', 'esteem:+6']),
        lock(t('[Level 70] Give the ones who stayed something alive to follow. Give them me.', '[Nível 70] Dê aos que ficaram alguma coisa viva para seguir. Dê-lhes a mim.'), 'me', 'level>=70',
             t('[Level 70] no wolf here would get up for you yet', '[Nível 70] nenhum lobo aqui se levantaria por você ainda'), do=['quest.start:succession', 'conscience:+1'], weight='major'),
    ], speaker='narrator'),
    'gone': N(t('Some to Frostfang, on their bellies. Some to the woods to die proud. Ninety stayed. I ask them what for and they say for the scraps, and I have never loved anything the way I love that answer.',
                'Uns para Frostfang, de barriga no chão. Uns para o mato, morrer com orgulho. Noventa ficaram. Pergunto por quê e eles dizem pelas sobras, e nunca amei nada como amo essa resposta.'), [
        O(t('Then feed the ninety.', 'Então alimente os noventa.'), 'eat', do=['quest.start:supply', 'esteem:+5'], weight='major'),
        O(t('Ninety is what a lie was hiding.', 'Noventa era o que a mentira escondia.'), 'hard', do=['conscience:+1']),
    ]),
    'eat': N(t('He picks up the meat and holds it a while. There is no one left to eat after, he says, and then he eats, badly, like somebody who has forgotten how it is done.',
               'Ele pega a carne e a segura um tempo. Não sobrou ninguém depois de quem comer, ele diz, e então come, mal, como quem esqueceu o jeito.'), end=True, speaker='narrator'),
    'me': N(t('He studies you until it hurts. Then he slides the thighbone across the table, handle first. Bang it softly. They startle.',
              'Ele estuda você até doer. Depois desliza o fêmur pela mesa, com o cabo virado para você. Bata de leve. Eles se assustam.'), end=True),
    'hard': N(t('Yes. And I would lie again tonight for the other three hundred. Get away from my table.',
                'Era. E eu mentiria de novo esta noite pelos outros trezentos. Sai da minha mesa.'), end=True),
}, tags=A + ['arc:4a', 'needs:flag:seen_skarn_3', 'needs:flag:skarn_king_lie_exposed']))

SCENES.append(S('skarn_4b', 'skarn', {
    'start': N(t('Midwinter again. The pack is singing the king awake, four hundred voices under the ice, and Skarn has saved you the place beside him where nobody can see his face.',
                 'Solstício outra vez. A matilha canta para acordar o rei, quatrocentas vozes sob o gelo, e Skarn guardou para você o lugar ao lado dele, onde ninguém vê a sua cara.'), [
        O(t('Sing with them.', 'Cantar com eles.'), 'sing', do=['conscience:-1', 'esteem:+8']),
        lock(t('[Silence paid for] Another year, another six bars.', '[Silêncio pago] Outro ano, outras seis barras.'), 'price', 'flag:skarn_king_lie_bought',
             t('[Silence paid for] you never put a price on it', '[Silêncio pago] você nunca pôs preço nisso'), do=['give:noctis:moonsteel*6', 'conscience:+2', 'grudge:+15'], weight='major'),
        lock(t('[Alpha Howl] Howl an answer from below, as if from behind the wall.', '[Uivo do Alfa] Uivar uma resposta lá de baixo, como se viesse de trás da parede.'), 'howl', 'art:alpha_howl',
             t('[Alpha Howl] your voice would not pass for a king\'s', '[Uivo do Alfa] a sua voz não passaria por voz de rei'), do=['conscience:+1', 'esteem:+12'], weight='major'),
        O(t('How long can you keep this up?', 'Até quando você aguenta isso?'), 'long'),
    ], speaker='narrator'),
    'sing': N(t('You do not know the words. It turns out there are none past the first line, only come back, come back, come back, and you manage.',
                'Você não sabe a letra. Acontece que não há letra depois do primeiro verso, só volta, volta, volta, e você dá conta.'), end=True, speaker='narrator'),
    'price': N(t('Mine, he says, handing them over, and for the first time the word sounds like a curse he is putting on you.',
                 'É meu, ele diz ao entregar, e pela primeira vez a palavra soa como uma praga que está rogando em você.'), end=True, speaker='narrator'),
    'howl': N(t('The singing stops. Then four hundred wolves answer at once and the glacier shakes. Skarn turns to you with his face wet and murder in it. What have you done, now that they will wait another hundred years?',
                'O canto para. Então quatrocentos lobos respondem de uma vez e a geleira treme. Skarn se vira para você com o rosto molhado e cheio de morte. O que foi que você fez, agora que eles vão esperar mais cem anos?'), end=True),
    'long': N(t('Until I die. Then they can put me in beside him, and some other hungry fool can carry the plate. I have picked out the ice.',
                'Até morrer. Aí me põem ao lado dele, e algum outro idiota com fome carrega o prato. Já escolhi o gelo.'), end=True),
}, tags=A + ['arc:4b', 'needs:flag:seen_skarn_3', 'needs:!flag:skarn_king_lie_exposed']))
