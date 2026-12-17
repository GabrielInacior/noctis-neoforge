"""Masquerade: three people who saw something they cannot unsee, and what the player does about it."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {
    'witness_market': ('Marged Pike, fishwife', 'dawn', 'Blunt, funny, smells of herring; saw the player at their worst behind her stall and wants to know what it is worth.'),
    'witness_priest': ('Father Lucan Frye', 'dawn', 'A tired parish priest who saw what the player is and finds he would very much like to be wrong.'),
    'witness_child': ('Posy Amberly, aged nine', 'dawn', 'A literal, unafraid child who saw the player in the churchyard and has drawn a picture of it.'),
}
FLAGS = {
    'masq_witness_silenced': 'The player silenced a mortal who saw through the Masquerade (bribe by fear, art or worse).',
    'masq_witness_freed': 'The player let a mortal who saw through the Masquerade walk away with what they know.',
    'witness_market_freed': 'Marged Pike kept her memory of the player and her tongue.',
    'witness_market_silenced': 'Marged Pike was frightened or compelled out of speaking.',
    'witness_priest_freed': 'Father Frye was left with the truth and his own conscience.',
    'witness_priest_silenced': 'Father Frye was made to doubt or forget what he saw.',
    'witness_priest_broken': 'The player took the faith from Father Frye to keep him quiet.',
    'witness_child_freed': 'Posy Amberly kept her drawing and her memory of the player.',
    'witness_child_silenced': 'Posy Amberly was made to forget what she saw in the churchyard.',
    'witness_child_emptied': 'The player took from Posy everything about that night, including her last memory of her father.',
}
RIPPLES = {}
RUMOURS = {
    'masq_witness_talks': ('My cousin knows a woman who saw somebody drink behind the fish stalls. Not from a cup, she says. Not from a cup at all.',
                           'A minha prima conhece uma mulher que viu alguém beber atrás das bancas de peixe. Não era de caneca, diz ela. Caneca nenhuma.'),
    'player_feared': ('People go quiet when that one walks through. Even the dogs find something to do elsewhere.',
                      'As pessoas se calam quando aquela pessoa passa. Até os cachorros arranjam o que fazer noutro lugar.'),
}

SCENES.append(S('witness_market_1', 'witness_market', {
    'start': N(t('I gutted herring twenty-six years, love, I know what comes out of a throat. And I know what I saw coming out of that one behind my stall, and whose face was on top of it.',
                 'Destripei arenque vinte e seis anos, meu bem, sei o que sai de uma garganta. E sei o que vi sair daquela atrás da minha banca, e de quem era a cara por cima.'), [
        O(t('You saw a drunk man and poor light.', 'Você viu um bêbado e pouca luz.'), 'lamp'),
        O(t('[10 Emeralds] What does forgetting cost?', '[10 Esmeraldas] Quanto custa esquecer?'), 'bought', if_=['item:minecraft:emerald*10'], show=True,
          why=t('[Emeralds] you carry fewer than ten', '[Esmeraldas] você traz menos de dez'), do=['take:minecraft:emerald*10', 'flag:masq_witness_silenced', 'flag:witness_market_silenced'], weight='major'),
        O(t('[Dominate] You closed early that night.', '[Dominar] Você fechou cedo naquela noite.'), 'dominated', if_=['art:dominate'], show=True,
          why=t('[Dominate] you need the art', '[Dominar] você precisa da arte'), do=['flag:masq_witness_silenced', 'flag:witness_market_silenced', 'conscience:+1'], weight='major'),
        O(t('Then you saw it. Go home, Marged.', 'Então você viu. Vá para casa, Marged.'), 'freed', do=['flag:masq_witness_freed', 'flag:witness_market_freed', 'ripple:3d:witness_talks', 'conscience:-1'], weight='major'),
    ]),
    'lamp': N(t('The light was excellent. I pay for that lamp by the quarter and I will not have it slandered. Try again.',
                'A luz estava ótima. Pago aquele lampião por trimestre e não admito que falem mal dele. Tente de novo.'), [
        O(t('Then I will make you afraid instead.', 'Então vou fazer você ter medo.'), 'scared', do=['flag:masq_witness_silenced', 'flag:witness_market_silenced', 'conscience:+2', 'rumour:player_feared'], weight='major'),
        O(t('Then keep what you saw.', 'Então fique com o que viu.'), 'freed', do=['flag:masq_witness_freed', 'flag:witness_market_freed', 'ripple:3d:witness_talks']),
    ]),
    'bought': N(t('Ten? For that I will forget you, your mother and the Book of Numbers. Buy a fish on your way out, it looks better.',
                  'Dez? Por isso eu esqueço você, a sua mãe e o Livro dos Números. Compre um peixe na saída, fica menos suspeito.'), end=True),
    'dominated': N(t('I closed early. Yes. Funny, I never close early, and I cannot think why my hands will not stop shaking.',
                     'Fechei cedo. Foi. Engraçado, eu nunca fecho cedo, e não sei por que as minhas mãos não param de tremer.'), end=True),
    'scared': N(t('All right, love. All right. I will be quiet as the stock, and I will leave the lamp lit all night for the rest of my life.',
                  'Está bem, meu bem. Está bem. Fico quieta feito a mercadoria, e deixo o lampião aceso a noite toda pelo resto da vida.'), end=True),
    'freed': N(t('Just like that? Saints. I had a whole speech about my grandchildren prepared, and you have wasted it.',
                 'Assim, sem mais? Valha-me Deus. Eu tinha um discurso inteiro sobre os meus netos preparado, e você desperdiçou.'), end=True),
}, tags=['char:witness_market', 'faction:dawn', 'arc:1', 'kind:masq']))

SCENES.append(S('witness_market_2a', 'witness_market', {
    'start': N(t('I told one person. One. She told the baker, the baker told a sergeant, and the sergeant has asked me to point at somebody on Saturday.',
                 'Contei a uma pessoa. Uma. Ela contou ao padeiro, o padeiro contou a um sargento, e o sargento quer que eu aponte alguém no sábado.'), [
        O(t('And who will you point at?', 'E quem você vai apontar?'), 'point', do=['rumour:masq_witness_talks']),
        O(t('I could be a long way from here by Saturday.', 'Posso estar bem longe daqui até sábado.'), 'away', do=['quest.start:masquerade', 'esteem:+2']),
        O(t('[Veil Charm] Wear this on Saturday.', '[Amuleto do Véu] Use isto no sábado.'), 'charm', if_=['item:noctis:veil_charm*1'], show=True,
          why=t('[Veil Charm] you carry no such charm', '[Amuleto do Véu] você não traz o amuleto'), do=['take:noctis:veil_charm*1', 'flag:masq_witness_silenced']),
    ]),
    'point': N(t('A man from the excise office. He short-weighted my salt in ninety-one, and I am a patient woman.',
                 'Um fiscal da alfândega. Ele roubou no peso do meu sal em noventa e um, e eu sou uma mulher paciente.'), end=True),
    'away': N(t('Then be long and be far, love. I will point at the sky and weep about my eyesight.',
                'Então vá longe e demore, meu bem. Eu aponto para o céu e choro por causa da vista.'), end=True),
    'charm': N(t('Pretty. When the sergeant asks, I will look at every face in the row and see my late husband, and I will enjoy slapping each one.',
                 'Bonito. Quando o sargento perguntar, vou olhar cada cara da fila e enxergar o meu finado marido, e vou ter o prazer de estapear todas.'), end=True),
}, tags=['char:witness_market', 'faction:dawn', 'arc:2a', 'kind:masq', 'needs:flag:seen_witness_market_1', 'needs:flag:witness_market_freed']))

SCENES.append(S('witness_market_2b', 'witness_market', {
    'start': N(t('Herring, three a penny. Do I know you? My daughter says I drop the knife whenever somebody like you comes near, and I tell her it is the cold.',
                 'Arenque, três por um tostão. A gente se conhece? A minha filha diz que deixo cair a faca toda vez que alguém como você chega perto, e eu digo a ela que é o frio.'), [
        O(t('It is the cold.', 'É o frio.'), 'cold', do=['conscience:+1']),
        O(t('Buy the whole barrel. Take the day off.', 'Comprar o barril inteiro. Tire o dia de folga.'), 'barrel', if_=['item:minecraft:emerald*5'], show=True,
          why=t('[Emeralds] you carry fewer than five', '[Esmeraldas] você traz menos de cinco'), do=['take:minecraft:emerald*5', 'conscience:-1']),
        O(t('No. We have never met.', 'Não. Nunca nos vimos.'), 'never'),
    ]),
    'cold': N(t('It is the middle of July, love, and the ice on the fish is running. But yes. I expect it is the cold.',
                'Estamos em pleno julho, meu bem, e o gelo do peixe está escorrendo. Mas sim. Deve ser o frio.'), end=True),
    'barrel': N(t('Nobody buys the barrel. I will sit by the river with my girl and eat a pie, and I cannot tell you why that makes me want to cry.',
                  'Ninguém compra o barril. Vou me sentar no rio com a minha menina e comer uma torta, e não sei lhe dizer por que isso me dá vontade de chorar.'), end=True),
    'never': N(t('No. I would remember a face like that. I am very nearly sure I would remember.',
                 'Não. De uma cara dessas eu me lembraria. Tenho quase certeza de que me lembraria.'), end=True),
}, tags=['char:witness_market', 'faction:dawn', 'arc:2b', 'kind:masq', 'needs:flag:seen_witness_market_1', 'needs:flag:witness_market_silenced']))

SCENES.append(S('witness_priest_1', 'witness_priest', {
    'start': N(t('I was bringing the oils to Mistress Howe, and you were already at her window. She died an hour after, smiling, which she had not done in a year, and I have not slept since trying to decide what you were doing.',
                 'Eu levava os óleos à senhora Howe, e você já estava na janela dela. Ela morreu uma hora depois, sorrindo, coisa que não fazia havia um ano, e desde então não durmo tentando decidir o que você estava fazendo.'), [
        O(t('Taking her pain. She asked me to.', 'Tirando a dor dela. Ela me pediu.'), 'mercy'),
        O(t('Feeding, Father. Nothing holier.', 'Me alimentando, padre. Nada mais santo.'), 'feeding', do=['conscience:+1']),
        O(t('[Gaze] You were never in that street.', '[Olhar] O senhor nunca esteve naquela rua.'), 'gazed', if_=['art:gaze_of_command'], show=True,
          why=t('[Gaze of Command] you need the art', '[Olhar de Comando] você precisa da arte'), do=['flag:masq_witness_silenced', 'flag:witness_priest_silenced'], weight='major'),
        O(t('There is no God to report me to. I will prove it.', 'Não há Deus a quem me denunciar. Vou provar.'), 'broken', do=['flag:masq_witness_silenced', 'flag:witness_priest_silenced', 'flag:witness_priest_broken', 'conscience:+3', 'grudge:+5'], weight='defining',
          confirm=t('You will take apart the faith of a good man until nothing is left to kneel with. This cannot be undone.', 'Você vai desmontar a fé de um homem bom até não sobrar com o que se ajoelhar. Isso não pode ser desfeito.')),
    ]),
    'mercy': N(t('Then what am I for? I have carried oil and Latin to dying women for thirty-two years and not one of them ever smiled at me.',
                 'Então para que sirvo eu? Carrego óleo e latim a mulheres moribundas há trinta e dois anos e nenhuma delas jamais sorriu para mim.'), [
        O(t('For the hour after. Somebody has to be there.', 'Para a hora seguinte. Alguém tem de estar lá.'), 'freed', do=['flag:masq_witness_freed', 'flag:witness_priest_freed', 'conscience:-1', 'ripple:3d:witness_talks'], weight='major'),
        O(t('For forgetting this.', 'Para esquecer isto.'), 'doubt', do=['flag:masq_witness_silenced', 'flag:witness_priest_silenced']),
    ]),
    'feeding': N(t('Thank you. You cannot know what a relief it is to hear something monstrous said without ornament. I shall have to decide whether to hate you.',
                   'Obrigado. Você não imagina o alívio que é ouvir uma monstruosidade dita sem enfeite. Vou ter de decidir se odeio você.'), [
        O(t('Take your time deciding.', 'Decida com calma.'), 'freed', do=['flag:masq_witness_freed', 'flag:witness_priest_freed', 'ripple:3d:witness_talks']),
        O(t('Decide that you dreamed it.', 'Decida que foi um sonho.'), 'doubt', do=['flag:masq_witness_silenced', 'flag:witness_priest_silenced', 'conscience:+1']),
    ]),
    'gazed': N(t('No. I was in my bed, with a fever. It is strange how clearly I remember a window I have never stood under.',
                 'Não. Eu estava na cama, com febre. É estranho como me lembro com nitidez de uma janela debaixo da qual nunca estive.'), end=True),
    'doubt': N(t('I am old, and it was late, and grief paints faces on the dark. I will say that often enough and it will become a doctrine.',
                 'Sou velho, era tarde, e o luto pinta rostos no escuro. Vou repetir isso até virar doutrina.'), end=True),
    'broken': N(t('Three hours later he locks the church from the outside and walks away without the key. The candles burn down on their own, one by one, with nobody to trim them.',
                  'Três horas depois ele tranca a igreja por fora e vai embora sem a chave. As velas se gastam sozinhas, uma a uma, sem ninguém para espevitá-las.'), end=True, speaker='narrator'),
    'freed': N(t('I will pray for you by description, since I do not have your name. God is used to vague petitions.',
                 'Vou rezar por você pela descrição, já que não tenho o seu nome. Deus está habituado a pedidos vagos.'), end=True),
}, tags=['char:witness_priest', 'faction:dawn', 'arc:1', 'kind:masq']))

SCENES.append(S('witness_priest_2a', 'witness_priest', {
    'start': N(t('There is a man in Salter Row who has been dying since Advent and screams all night. I never thought I would hear myself say this in a church. Would you go to him?',
                 'Há um homem na Travessa do Sal que está morrendo desde o Advento e grita a noite inteira. Nunca pensei que me ouviria dizer isto numa igreja. Você iria vê-lo?'), [
        O(t('I will go. You sit with him after.', 'Eu vou. O senhor fica com ele depois.'), 'go', do=['quest.start:funeral', 'esteem:+4', 'conscience:-1'], weight='major'),
        O(t('I am not your sacrament.', 'Não sou o seu sacramento.'), 'notyours', do=['esteem:-2']),
        O(t('[Merciful] Come with me. Hold his hand while I do it.', '[Misericordioso] Venha comigo. Segure a mão dele enquanto eu faço.'), 'together', if_=['conscience<=-2'], show=True,
          why=t('[Merciful] he does not trust your hands yet', '[Misericordioso] ele ainda não confia nas suas mãos'), do=['quest.start:funeral', 'esteem:+8', 'conscience:-1'], weight='major'),
    ]),
    'go': N(t('Then I will owe God an explanation that will take most of eternity. Fortunately He has allotted it.',
              'Então vou dever a Deus uma explicação que vai levar quase a eternidade inteira. Por sorte Ele providenciou o tempo.'), end=True),
    'notyours': N(t('No. Forgive me, that was an ugly thing to ask, and I shall be asking it again by Candlemas.',
                    'Não. Perdoe-me, foi um pedido feio, e vou fazê-lo de novo antes da Candelária.'), end=True),
    'together': N(t('He gives the responses in Latin while you work, and his voice does not break until the amen. Afterwards he asks you, very quietly, whether it hurts you too.',
                    'Ele diz os responsos em latim enquanto você trabalha, e a voz só falha no amém. Depois pergunta, bem baixo, se dói em você também.'), end=True, speaker='narrator'),
}, tags=['char:witness_priest', 'faction:dawn', 'arc:2a', 'kind:masq', 'needs:flag:seen_witness_priest_1', 'needs:flag:witness_priest_freed']))

SCENES.append(S('witness_priest_2b', 'witness_priest', {
    'start': N(t('I have taken a position as a clerk at the corn exchange. Barley is very restful; it has never once asked me whether the soul survives.',
                 'Arranjei um lugar de escriturário na bolsa de cereais. A cevada é muito repousante; nunca me perguntou uma vez sequer se a alma sobrevive.'), [
        O(t('Go back to your church.', 'Volte para a sua igreja.'), 'church', do=['conscience:-1', 'quest.start:amends'], weight='major'),
        O(t('Does it, do you think?', 'E sobrevive, o senhor acha?'), 'soul'),
        O(t('[Ruthless] Good. Stay with the barley.', '[Impiedoso] Ótimo. Fique com a cevada.'), 'barley', if_=['conscience>=2'], show=True,
          why=t('[Ruthless] you would not mean it', '[Impiedoso] você não diria isso a sério'), do=['conscience:+1', 'grudge:+2']),
    ]),
    'church': N(t('With what? I would stand in front of them with nothing in my hands. Perhaps that is what they have in theirs, and we could be embarrassed together.',
                  'Com o quê? Eu ficaria diante deles de mãos vazias. Talvez eles também estejam de mãos vazias, e a gente possa passar vergonha juntos.'), end=True),
    'soul': N(t('I used to know. Now I would settle for the body surviving until Friday. Good night.',
                'Eu sabia. Hoje me contento com o corpo sobreviver até sexta. Boa noite.'), end=True),
    'barley': N(t('He nods, and goes on adding a column of figures that was finished some time ago.',
                  'Ele assente, e continua somando uma coluna de números que já estava terminada há algum tempo.'), end=True, speaker='narrator'),
}, tags=['char:witness_priest', 'faction:dawn', 'arc:2b', 'kind:masq', 'needs:flag:seen_witness_priest_1', 'needs:flag:witness_priest_silenced']))

SCENES.append(S('witness_child_1', 'witness_child', {
    'start': N(t('You were in the churchyard when we buried Papa. I drew you. I did the teeth too big because I only saw them once, so you can tell me if they are wrong.',
                 'Você estava no cemitério quando enterramos o papai. Eu desenhei você. Fiz os dentes grandes demais porque só vi uma vez, então pode me dizer se estão errados.'), [
        O(t('They are exactly right.', 'Estão perfeitos.'), 'right'),
        O(t('Who else has seen this, Posy?', 'Quem mais viu isso, Posy?'), 'who'),
        O(t('[Dominate] Go to sleep, and wake without tonight.', '[Dominar] Durma, e acorde sem esta noite.'), 'sleep', if_=['art:dominate'], show=True,
          why=t('[Dominate] you need the art', '[Dominar] você precisa da arte'), do=['flag:masq_witness_silenced', 'flag:witness_child_silenced'], weight='major'),
        O(t('[Gaze] Forget all of it. The grave too.', '[Olhar] Esqueça tudo. A cova também.'), 'emptied', if_=['art:gaze_of_command'], show=True,
          why=t('[Gaze of Command] you need the art', '[Olhar de Comando] você precisa da arte'), do=['flag:masq_witness_silenced', 'flag:witness_child_silenced', 'flag:witness_child_emptied', 'conscience:+3'], weight='defining',
          confirm=t('She will lose that whole day, and the last face of her father with it. This cannot be undone.', 'Ela vai perder o dia inteiro, e com ele o último rosto do pai. Isso não pode ser desfeito.')),
    ]),
    'right': N(t('I knew it. Mama says there are no such things, and I said then who was crying behind the yew tree, and she sent me to bed.',
                 'Eu sabia. A mamãe diz que essas coisas não existem, e eu perguntei então quem estava chorando atrás do teixo, e ela me mandou para a cama.'), [
        O(t('Keep the drawing. Keep it secret.', 'Fique com o desenho. Guarde em segredo.'), 'freed', do=['flag:masq_witness_freed', 'flag:witness_child_freed', 'conscience:-1', 'ripple:3d:witness_talks'], weight='major'),
        O(t('Give it to me. It was a bad dream.', 'Me dê aqui. Foi um sonho ruim.'), 'dream', do=['flag:masq_witness_silenced', 'flag:witness_child_silenced', 'give:minecraft:paper*1']),
    ]),
    'who': N(t('Only the cat, and Papa, because I showed it to the ground where he is. Is that allowed?',
               'Só o gato, e o papai, porque mostrei para a terra onde ele está. Pode?'), [
        O(t('That is allowed. It can stay between the three of you.', 'Pode. Pode ficar entre vocês três.'), 'freed', do=['flag:masq_witness_freed', 'flag:witness_child_freed', 'conscience:-1']),
        O(t('No. So we will pretend it never happened.', 'Não. Então vamos fingir que nunca aconteceu.'), 'dream', do=['flag:masq_witness_silenced', 'flag:witness_child_silenced']),
    ]),
    'freed': N(t('All right. Next time cry louder, I could not tell if you needed a handkerchief.',
                 'Está bem. Da próxima vez chore mais alto, eu não sabia se você precisava de um lenço.'), end=True),
    'dream': N(t('It was a very good drawing for a dream. I will do another one when I am older and better at teeth.',
                 'Era um desenho muito bom para um sonho. Faço outro quando eu for maior e souber fazer dentes.'), end=True),
    'sleep': N(t('She sleeps against the gatepost with charcoal on her fingers. In the morning she will wonder how she ruined her best pinafore.',
                 'Ela adormece encostada no portão, com carvão nos dedos. De manhã vai se perguntar como estragou o melhor avental.'), end=True, speaker='narrator'),
    'emptied': N(t('For a while she looks at the new grave with polite interest. Then she asks you, because you are a grown person and might know, who it is for.',
                   'Por um tempo ela olha a cova nova com um interesse educado. Depois pergunta a você, que é gente grande e talvez saiba, de quem é.'), end=True, speaker='narrator'),
}, tags=['char:witness_child', 'faction:dawn', 'arc:1', 'kind:masq']))

SCENES.append(S('witness_child_2a', 'witness_child', {
    'start': N(t('I kept it secret for a whole week, which is the longest I have ever. Now there is a man in a grey coat who gives out sugared almonds and asks children what they dream about.',
                 'Guardei o segredo uma semana inteira, o maior tempo da minha vida. Agora tem um homem de casaco cinza que dá amêndoas doces e pergunta às crianças com o que elas sonham.'), [
        O(t('What did you tell him?', 'O que você disse a ele?'), 'told'),
        O(t('Show me where he stands.', 'Me mostre onde ele fica.'), 'hunt', do=['quest.start:masquerade', 'esteem:+3'], weight='major'),
        O(t('[Garlic Charm] Wear this and take no almonds.', '[Amuleto de Alho] Use isto e não aceite amêndoa.'), 'charm', if_=['item:noctis:garlic_charm*1'], show=True,
          why=t('[Garlic Charm] you carry none', '[Amuleto de Alho] você não traz nenhum'), do=['take:noctis:garlic_charm*1', 'conscience:-1']),
    ]),
    'told': N(t('That I dream about a giraffe in a waistcoat who is a solicitor. He wrote it all down. I hope it takes him a very long time.',
                'Que sonho com uma girafa de colete que é advogada. Ele anotou tudinho. Espero que ele leve muito tempo para entender.'), end=True),
    'hunt': N(t('By the pump, after lessons. He has nice boots and he never eats the almonds himself, which I think is the suspicious part.',
                'Na bomba d\'água, depois da aula. Ele tem botas bonitas e nunca come as amêndoas, e acho que essa é a parte suspeita.'), end=True),
    'charm': N(t('It smells terrible. You are giving me a present against your own sort, which is very good manners.',
                 'Tem um cheiro horrível. Você está me dando um presente contra a sua própria gente, o que é muito bem-educado.'), end=True),
}, tags=['char:witness_child', 'faction:dawn', 'arc:2a', 'kind:masq', 'needs:flag:seen_witness_child_1', 'needs:flag:witness_child_freed']))

SCENES.append(S('witness_child_2b', 'witness_child', {
    'start': N(t('Excuse me, do you know how to draw teeth? I keep drawing them over and over, big ones, and I do not know whose they are.',
                 'Com licença, você sabe desenhar dentes? Fico desenhando dentes sem parar, uns bem grandes, e não sei de quem são.'), [
        O(t('Draw something else. Draw your father.', 'Desenhe outra coisa. Desenhe o seu pai.'), 'father', if_=['!flag:witness_child_emptied'], do=['conscience:-1']),
        O(t('Draw your father, Posy.', 'Desenhe o seu pai, Posy.'), 'blank', if_=['flag:witness_child_emptied'], show=True,
          why=t('[Too late] there is nothing of him to take back', '[Tarde demais] não há nada dele para devolver'), do=['quest.start:amends'], weight='major'),
        O(t('No. I never learned.', 'Não. Nunca aprendi.'), 'never'),
    ]),
    'father': N(t('I can do his moustache. It goes down at the sides when he is pretending to be cross. I think I will do him cross.',
                  'O bigode eu sei fazer. Cai dos lados quando ele finge que está bravo. Acho que vou fazer ele bravo.'), end=True),
    'blank': N(t('She holds the charcoal over the paper for a long time. Then she draws a coat, and hands, and stops politely at the collar.',
                 'Ela segura o carvão sobre o papel por muito tempo. Depois desenha um casaco, e as mãos, e para educadamente na gola.'), end=True, speaker='narrator'),
    'never': N(t('That is all right. You have the face of somebody who is bad at drawing.',
                 'Tudo bem. Você tem cara de quem desenha mal.'), end=True),
}, tags=['char:witness_child', 'faction:dawn', 'arc:2b', 'kind:masq', 'needs:flag:seen_witness_child_1', 'needs:flag:witness_child_silenced']))
