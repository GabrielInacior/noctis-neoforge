"""Ashen Pack: Rag-and-Bone Tallow, who sells fake relics out of a sack with one true shard of the Pale crown in it."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def lock(text, go, cond, why, do=(), weight='minor', confirm=None):
    return O(text, go, if_=[cond], show=True, why=why, do=list(do), weight=weight, confirm=confirm)


SCENES = []
CAST = {'tallow': ('Rag-and-Bone Tallow, trader', 'ashen', 'Hawker patter, half-sentences, a bad cough, says genuine; a sack of fake relics and one shard of the Pale crown that is real.')}
FLAGS = {
    'tallow_met': 'The player has been pitched to by Tallow.',
    'tallow_fake_bought': 'The player bought a relic from Tallow that is plainly a goat.',
    'tallow_widow_truth': 'The player told the widow Gerd that the finger bone Tallow sold her is a goat\'s.',
    'tallow_widow_lie': 'The player vouched for Tallow\'s false relic so a widow could keep it.',
    'tallow_shard_known': 'The player knows that the Pale crown shard in Tallow\'s sack is real.',
    'tallow_shard_sold': 'The player had Tallow sell the crown shard and split the price.',
    'tallow_shard_buried': 'The player and Tallow put the crown shard where nobody will wear it.',
    'tallow_shard_crown': 'The player gave the crown shard to the Ashen as their king\'s true relic.',
}
RIPPLES = {}
RUMOURS = {'ashen_relic': ('A rag-seller on the glacier has one hundred false relics and coughs blood. Nobody can explain why the frost never settles on his sack.', 'Um trapeiro na geleira tem cem relíquias falsas e tosse sangue. Ninguém sabe explicar por que a geada nunca assenta no saco dele.')}

A = ['char:tallow', 'faction:ashen', 'kind:arc']

SCENES.append(S('tallow_1', 'tallow', {
    'start': N(t('Saints, martyrs, assorted knees. Tooth of the first wolf, got three, he was blessed in the mouth. What can I put you into today, every piece, cough, every piece genuine.',
                 'Santos, mártires, joelhos variados. Dente do primeiro lobo, tenho três, era abençoado de boca. O que vai ser hoje, cada peça, cof, cada peça legítima.'), [
        lock(t('I will take a tooth.', 'Levo um dente.'), 'sold', 'item:minecraft:emerald*3',
             t('[3 emeralds] holiness is cash only', '[3 esmeraldas] santidade só à vista'), do=['take:minecraft:emerald*3', 'give:minecraft:bone*1', 'flag:tallow_met', 'flag:tallow_fake_bought']),
        O(t('That tooth came out of a goat.', 'Esse dente saiu de uma cabra.'), 'goat', do=['flag:tallow_met']),
        lock(t('[Hunter] I hold a licence to burn false relics.', '[Caçador] Tenho licença para queimar relíquias falsas.'), 'licence', 'pact:hunter',
             t('[Hunter] he can see that you hold no such thing', '[Caçador] ele está vendo que você não tem nada disso'), do=['flag:tallow_met', 'esteem:-2']),
        O(t('You should see someone about that cough.', 'Você devia ver alguém por causa dessa tosse.'), 'cough', do=['flag:tallow_met', 'conscience:-1']),
    ]),
    'sold': N(t('A discerning, a person of, look at that eye for quality. No returns. Should it bleat, that is a documented miracle and costs extra.',
                'Gente de gosto, uma pessoa de, olha esse olho para a qualidade. Não aceito devolução. Se balir, é milagre documentado e custa à parte.'), end=True),
    'goat': N(t('A holy goat. Companion of, present at several, you would be amazed who that goat knew. Genuine goat.',
                'Uma cabra santa. Companheira de, esteve em vários, você nem imagina quem essa cabra conhecia. Cabra legítima.'), [
        O(t('Show me something that is not a goat.', 'Mostre-me alguma coisa que não seja cabra.'), 'sack'),
        O(t('I like you. Let us do business.', 'Gostei de você. Vamos negociar.'), 'end', do=['trade', 'esteem:+3']),
    ]),
    'licence': N(t('Wonderful, a professional. As one professional to, I can offer a very reasonable rate on looking elsewhere. Also a genuine licence to burn relics, slightly used.',
                   'Maravilha, gente do ramo. De profissional para, posso oferecer um preço muito razoável para você olhar para o outro lado. E uma licença legítima para queimar relíquias, pouco usada.'), end=True),
    'cough': N(t('He stops. It is possible nobody has said this to him before. Had an offer of a cure once, he says, turned out to be fake, you cannot trust people.',
                 'Ele para. É possível que ninguém nunca tenha dito isso a ele. Me ofereceram uma cura uma vez, ele diz, era falsa, não se pode confiar nas pessoas.'), end=True, speaker='narrator'),
    'sack': N(t('His hand goes into the sack and comes past something at the bottom with great care, the way a man reaches past a sleeping dog. Then he brings out another tooth.',
                'A mão dele entra no saco e passa por alguma coisa no fundo com muito cuidado, como quem passa o braço por cima de um cachorro dormindo. Depois sai com outro dente.'), end=True, speaker='narrator'),
}, tags=A + ['arc:1', 'trigger:talk', 'needs:level>=55']))

SCENES.append(S('tallow_2', 'tallow', {
    'start': N(t('Small job. Widow Gerd, bought a finger of Saint Ansgar off me, sleeps with it, and now some, cough, some educated person says it is a goat. You go and look learned at it and say genuine.',
                 'Servicinho. A viúva Gerd comprou de mim um dedo de Santo Ansgar, dorme com ele, e agora um, cof, um sujeito estudado diz que é de cabra. Você vai lá, faz cara de entendido e diz legítimo.'), [
        O(t('Let me hear it from her first.', 'Quero ouvir dela primeiro.'), 'gerd'),
        lock(t('[Vampire] Give it here. I can taste what a bone used to be.', '[Vampiro] Dê aqui. Sei o gosto do que um osso já foi.'), 'gerd', 'pact:vampire',
             t('[Vampire] you would just be licking a bone', '[Vampiro] você só estaria lambendo um osso'), do=['esteem:+2']),
        O(t('No. You robbed a widow.', 'Não. Você roubou uma viúva.'), 'robbed', do=['esteem:-3']),
    ]),
    'robbed': N(t('She paid one egg. One. She had a son went through the ice and nothing to put in the ground, and she came asking did I have anything she could say goodnight to. What would you have sold her?',
                  'Ela pagou um ovo. Um. O filho afundou no gelo e não sobrou nada para enterrar, e ela veio perguntar se eu tinha alguma coisa a que ela pudesse dar boa-noite. Você teria vendido o quê?'), [
        O(t('I will go and see her.', 'Vou lá ver essa mulher.'), 'gerd'),
        O(t('Nothing. Some shelves should stay empty.', 'Nada. Há prateleiras que devem ficar vazias.'), 'end', do=['conscience:+1', 'esteem:-2']),
    ]),
    'gerd': N(t('Gerd is very small and holds the bone in both fists. I do not need to know if it is a saint, she says. I need to know whether, when I talk to it, I am being a fool.',
                'Gerd é miúda e segura o osso com os dois punhos. Não preciso saber se é de santo, ela diz. Preciso saber se, quando falo com ele, estou fazendo papel de boba.'), [
        O(t('You are not being a fool.', 'A senhora não está fazendo papel de boba.'), 'kindly', do=['flag:tallow_widow_lie', 'conscience:-1', 'esteem:+6'], weight='major'),
        O(t('It is a goat, Gerd. I am sorry.', 'É de cabra, Gerd. Sinto muito.'), 'goat', do=['flag:tallow_widow_truth', 'conscience:+1', 'esteem:+2'], weight='major'),
        O(t('Tell me his name. We will bury that instead.', 'Diga o nome dele. A gente enterra o nome.'), 'name', do=['quest.start:funeral', 'conscience:-2', 'esteem:+10'], weight='major'),
    ], speaker='narrator'),
    'kindly': N(t('You did not say the word, Tallow observes afterwards. Told her the only true thing in the room and never once said genuine. I could never work like that, I would starve.',
                  'Você não disse a palavra, Tallow comenta depois. Disse a única coisa verdadeira da sala e não falou legítimo nenhuma vez. Eu nunca conseguiria trabalhar assim, ia morrer de fome.'), end=True),
    'goat': N(t('She thinks about this for a long while. Then she says well, he always did like goats, and puts it back under her pillow.',
                'Ela pensa nisso por um bom tempo. Depois diz bom, ele sempre gostou de cabra, e guarda o osso de volta debaixo do travesseiro.'), end=True, speaker='narrator'),
    'name': N(t('Lief. You cut it into a slate and the ground will not take a spade, so the three of you set it standing in the snow. Tallow coughs through the whole service and charges nobody.',
                'Lief. Você risca o nome numa ardósia e a terra não aceita pá, então os três a põem de pé na neve. Tallow tosse o enterro inteiro e não cobra de ninguém.'), end=True, speaker='narrator'),
}, tags=A + ['arc:2', 'needs:flag:seen_tallow_1']))

SCENES.append(S('tallow_3', 'tallow', {
    'start': N(t('He is sitting with the sack open and there is blood on his sleeve. At the bottom, in a sock, is a curve of white metal as long as a thumb, and the frost is creeping away from it across the floor.',
                 'Ele está sentado com o saco aberto e há sangue na manga. No fundo, dentro de uma meia, está uma curva de metal branco do tamanho de um polegar, e a geada se afasta dela pelo chão.'), [
        O(t('Tallow. That one is real.', 'Tallow. Esse é de verdade.'), 'real', do=['flag:tallow_shard_known']),
        O(t('Let me guess. Genuine.', 'Deixe-me adivinhar. Legítimo.'), 'real', do=['flag:tallow_shard_known', 'esteem:+2']),
        lock(t('[Vampire] That is from the Pale crown. It is singing to me.', '[Vampiro] Isso é da coroa Pálida. Está cantando para mim.'), 'real', 'pact:vampire',
             t('[Vampire] to you it is a quiet piece of tin', '[Vampiro] para você é um pedaço de lata calado'), do=['flag:tallow_shard_known', 'rumour:ashen_relic']),
    ], speaker='narrator'),
    'real': N(t('Twenty-six years I have said that word over rubbish. Then I pull this off a dead man in a drift and it is, and there is not one living soul would believe me if I said so.',
                'Faz vinte e seis anos que digo essa palavra em cima de lixo. Aí tiro isto de um morto num monte de neve e é, e não existe uma alma viva que acreditaria se eu dissesse.'), [
        O(t('Sell it. Buy a physician and a warm room.', 'Venda. Compre um médico e um quarto quente.'), 'sell', do=['flag:tallow_shard_sold', 'give:minecraft:emerald*20', 'conscience:+1'], weight='major'),
        O(t('Bury it. The Pale should never get their crown back.', 'Enterre. Os Pálidos nunca deviam ter a coroa de volta.'), 'bury', do=['flag:tallow_shard_buried', 'conscience:-1', 'esteem:+4'], weight='major'),
        lock(t('Your pack just lost its king. Give them something that is true.', 'A sua matilha acabou de perder o rei. Dê a eles uma coisa verdadeira.'), 'crown', 'flag:skarn_king_lie_exposed',
             t('[The king\'s death] the Ashen still believe they have a king', '[A morte do rei] os Cinzentos ainda acham que têm rei'), do=['flag:tallow_shard_crown', 'conscience:-1', 'esteem:+12'], weight='major'),
        O(t('What do you want to do with it?', 'O que você quer fazer com ele?'), 'want'),
    ]),
    'want': N(t('Nobody asks the. He laughs until it turns into the cough. I want to sell it once, at full price, to a man who knows what it is, and watch his face. Just once I want to not be lying.',
                'Ninguém nunca pergunta ao. Ele ri até virar tosse. Quero vender uma vez, pelo preço cheio, a alguém que saiba o que é, e ver a cara dele. Só uma vez quero não estar mentindo.'), [
        O(t('Then let us find that man.', 'Então vamos achar esse alguém.'), 'sell', do=['flag:tallow_shard_sold', 'give:minecraft:emerald*20', 'esteem:+6'], weight='major'),
        O(t('It would put a king on somebody. Bury it.', 'Isso coroaria alguém. Enterre.'), 'bury', do=['flag:tallow_shard_buried', 'conscience:-1'], weight='major'),
    ]),
    'sell': N(t('Half each. He is already polishing it on his shirt, standing straighter than you have seen him stand. Watch how I do this, he says, I am going to tell the truth like an artist.',
                'Meio a meio. Ele já está polindo na camisa, mais ereto do que você jamais o viu. Olha como se faz, ele diz, vou dizer a verdade feito um artista.'), end=True),
    'bury': N(t('You put it under the glacier in a crack with no name. On the way back he sells a passing wolf the exact location for two coppers, and gives him the wrong one.',
                'Vocês o enfiam sob a geleira, numa fenda sem nome. Na volta ele vende a um lobo que passava a localização exata por dois cobres, e dá a localização errada.'), end=True, speaker='narrator'),
    'crown': N(t('He carries it into the Warren himself and holds it up, and the frost runs from his hand in a ring ten feet wide. For the first time in his life he says the word and four hundred people believe him.',
                 'Ele mesmo o leva para dentro da Toca e ergue, e a geada foge da mão dele num círculo de três metros. Pela primeira vez na vida ele diz a palavra e quatrocentas pessoas acreditam.'), end=True, speaker='narrator'),
}, tags=A + ['arc:3', 'needs:flag:seen_tallow_2']))

SCENES.append(S('tallow_4a', 'tallow', {
    'start': N(t('A coat with a fur collar. A stall with a roof. Tallow has a brass sign that says Antiquities, and he has discovered that he hates it.',
                 'Um casaco com gola de pele. Uma barraca com telhado. Tallow tem uma placa de latão que diz Antiguidades, e descobriu que odeia aquilo.'), [
        O(t('You look well.', 'Você está com boa cara.'), 'well', do=['esteem:+2']),
        O(t('Any regrets about the shard?', 'Algum arrependimento pelo fragmento?'), 'regret'),
        lock(t('[Merciful] Give the widows their eggs back.', '[Misericórdia] Devolva os ovos das viúvas.'), 'eggs', 'conscience<=-2',
             t('[Merciful] he would assume it was a trick', '[Misericórdia] vindo de você, ele acharia que é golpe'), do=['conscience:-1', 'esteem:+8'], weight='major'),
    ], speaker='narrator'),
    'well': N(t('I am cured, it is disgusting. Do you know how hard it is to get sympathy off a customer without a cough? I have had to hire one.',
                'Estou curado, é um nojo. Você sabe como é difícil arrancar pena de freguês sem tosse? Tive que contratar uma.'), end=True),
    'regret': N(t('A Pale lord has it now. Every so often a man in grey comes and asks me where I found it and whether there was, he chooses the word, more.',
                  'Agora está com um senhor Pálido. De vez em quando vem um homem de cinza e me pergunta onde achei e se havia, ele escolhe a palavra, mais.'), [
        O(t('Tell him it was a fake all along.', 'Diga a ele que era falso desde o começo.'), 'fake', do=['rumour:ashen_relic', 'conscience:+1']),
        O(t('If he comes again, send for me.', 'Se ele voltar, mande me chamar.'), 'fake', do=['quest.start:defence', 'esteem:+5'], weight='major'),
    ]),
    'fake': N(t('He writes it on a card before he answers. A genuine forgery, he says, trying the words out, and you watch a man fall in love.',
                'Ele anota num cartão antes de responder. Uma falsificação legítima, diz, provando as palavras, e você assiste a um homem se apaixonar.'), end=True),
    'eggs': N(t('All of them? He does the sum and ages a year. The next morning every door on the low side of the Warren has an egg on its step and a note reading genuine egg.',
                'Todos? Ele faz a conta e envelhece um ano. Na manhã seguinte toda porta do lado pobre da Toca tem um ovo no degrau e um bilhete dizendo ovo legítimo.'), end=True, speaker='narrator'),
}, tags=A + ['arc:4a', 'needs:flag:seen_tallow_3', 'needs:flag:tallow_shard_sold']))

SCENES.append(S('tallow_4b', 'tallow', {
    'start': N(t('The cough is worse. He has laid his whole stock out on a blanket, a hundred saints and most of a goat, and he wants you to help him write the labels.',
                 'A tosse piorou. Ele estendeu o estoque inteiro num cobertor, cem santos e a maior parte de uma cabra, e quer que você o ajude a escrever as etiquetas.'), [
        O(t('What should they say?', 'O que elas devem dizer?'), 'labels'),
        lock(t('[Rejuvenate] Sit still. Let me look at that chest.', '[Rejuvenescer] Fique quieto. Deixe-me ver esse peito.'), 'heal', 'art:rejuvenate',
             t('[Rejuvenate] you have nothing that reaches a lung', '[Rejuvenescer] você não tem nada que alcance um pulmão'), do=['conscience:-2', 'esteem:+12'], weight='major'),
        lock(t('[They crowned it] How does it feel to have sold one true thing?', '[Eles coroaram] Qual é a sensação de ter vendido uma coisa verdadeira?'), 'true', 'flag:tallow_shard_crown',
             t('[They crowned it] the shard never went to the Warren', '[Eles coroaram] o fragmento nunca foi para a Toca')),
    ], speaker='narrator'),
    'labels': N(t('What they are. Goat. Goat. Dog, a good one. So when I am gone nobody gets cheated by a dead man, it is unsporting.',
                  'O que elas são. Cabra. Cabra. Cachorro, dos bons. Assim, quando eu for, ninguém é passado para trás por um defunto, é antidesportivo.'), [
        O(t('And what goes on yours?', 'E na sua, o que vai?'), 'last', do=['conscience:-1']),
        O(t('Leave one unlabelled. Let somebody hope.', 'Deixe uma sem etiqueta. Deixe alguém ter esperança.'), 'last', do=['give:minecraft:bone*1', 'esteem:+6']),
    ]),
    'heal': N(t('He breathes in, and in, and keeps going, further than he has been able to in years. Then, hoarse with wonder: how much could I charge for that?',
                'Ele puxa o ar, e puxa, e continua, mais fundo do que consegue há anos. Depois, rouco de espanto: quanto você acha que dá para cobrar por isso?'), end=True, speaker='narrator'),
    'true': N(t('I did not sell it. That is the, that is what gets me. Finest piece I ever handled and I gave it away for nothing, do not let it get round.',
                'Eu não vendi. É isso que, é isso que me pega. A melhor peça que já passou pela minha mão e eu dei de graça, não deixa isso se espalhar.'), end=True),
    'last': N(t('He thinks, coughs, thinks again. Tallow, he says at last. Trader. He licks the pencil. Contents as described.',
                'Ele pensa, tosse, pensa de novo. Tallow, diz por fim. Mercador. Molha o lápis na língua. Conteúdo conforme o anúncio.'), end=True, speaker='narrator'),
}, tags=A + ['arc:4b', 'needs:flag:seen_tallow_3', 'needs:!flag:tallow_shard_sold']))
