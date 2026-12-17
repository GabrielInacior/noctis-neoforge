"""Masquerade: Ambrose Pennington of The Evening Lamp, and Old Barnaby Fitch, who is right about everything."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {
    'scribe': ('Ambrose Pennington of The Evening Lamp', 'dawn', 'A penny-paper man, ink to the elbows, who speaks in headlines and pays for his own funeral in instalments; he has a story that will get him killed.'),
    'drunk': ('Old Barnaby Fitch', 'dawn', 'The town drunk: courtly, rambling, exact. He is right about everything and nobody has believed him in forty years, and his wife was the first one taken.'),
}
FLAGS = {
    'masq_scribe_printed': 'The player let The Evening Lamp print the story that breaks the Masquerade open.',
    'masq_scribe_silenced': 'The player kept Ambrose Pennington story out of print.',
    'masq_drunk_believed': 'The player told Barnaby Fitch that he was right, out loud and in front of other people.',
    'scribe_fed_lies': 'The player fed Pennington a false lead to run him off the true one.',
    'scribe_saw_ledger': 'The player read Pennington list of the missing and saw the pattern in it.',
    'scribe_disgraced': 'The player ruined Pennington good name so that nothing he writes will be believed again.',
    'scribe_guarded': 'Days after the story ran, someone is keeping Pennington alive on the player account (set by ripple).',
    'drunk_bought_round': 'The player bought Barnaby a drink and listened to the whole of it.',
    'drunk_knows_wife': 'The player learned that Barnaby wife Alys was turned and still walks past his window.',
    'drunk_told_lie': 'The player told Barnaby he had imagined his wife.',
    'drunk_grave': 'Days after the player lied to him, Barnaby has gone down to the river (set by ripple).',
}
RIPPLES = {}
RUMOURS = {
    'masq_scribe_story': ('The Evening Lamp ran forty names on the front page, every one gone missing on a market night. They are selling it at twopence now.',
                          'O Evening Lamp pôs quarenta nomes na primeira página, todos sumidos em noite de feira. Já estão vendendo por dois tostões.'),
    'masq_drunk_tales': ('Old Barnaby says the dead keep appointments in this town. You laugh, and then you notice you have walked home the long way.',
                         'O velho Barnaby diz que os mortos têm hora marcada nesta cidade. A gente ri, e depois percebe que voltou para casa pelo caminho comprido.'),
}

SCENES.append(S('scribe_1', 'scribe', {
    'start': N(t('Pennington, Evening Lamp, one penny, two on Sundays. You have the look of a person who has either done something terrible or witnessed it, and I pay sixpence for either.',
                 'Pennington, do Evening Lamp, um tostão, dois aos domingos. Você tem cara de quem fez uma coisa terrível ou assistiu a uma, e eu pago seis vinténs por qualquer das duas.'), [
        O(t('What are you working on?', 'No que você está trabalhando?'), 'working'),
        O(t('Sixpence says there is a ghost at the tannery.', 'Por seis vinténs, há um fantasma no curtume.'), 'tannery', do=['flag:scribe_fed_lies', 'conscience:+1']),
        O(t('[Esteem] Show me the list in your coat.', '[Estima] Mostre a lista que está no seu casaco.'), 'list', if_=['esteem>=20'], show=True,
          why=t('[Esteem 20] he does not show strangers his real work', '[Estima 20] ele não mostra o trabalho de verdade a estranhos'), do=['flag:scribe_saw_ledger']),
        O(t('Nothing to sell, Mister Pennington.', 'Não tenho nada a vender, senhor Pennington.'), 'nothing'),
    ]),
    'working': N(t('Missing persons. Every town loses the odd apprentice to the sea or to gin, but this town loses them on market nights, alphabetically by street. I find that artistically offensive.',
                   'Desaparecidos. Toda cidade perde um aprendiz ou outro para o mar ou para o gim, mas esta perde em noite de feira, por rua, em ordem alfabética. Acho isso uma ofensa artística.'), [
        O(t('Let me see the list.', 'Deixe-me ver a lista.'), 'list', do=['flag:scribe_saw_ledger']),
        O(t('Look at the tannery instead.', 'Vá olhar o curtume.'), 'tannery', do=['flag:scribe_fed_lies']),
    ]),
    'tannery': N(t('A ghost. In a tannery. Headline: SPIRIT OBJECTS TO SMELL. Thank you, you have given me a week of my life I will never respect.',
                   'Um fantasma. Num curtume. Manchete: ALMA PENADA RECLAMA DO CHEIRO. Obrigado, você me deu uma semana de vida que jamais vou respeitar.'), end=True),
    'list': N(t('Forty-one names in eleven months, and beside every one I have written the nearest house with its shutters closed by day. Read the right-hand column, and then tell me I should drink less.',
                'Quarenta e um nomes em onze meses, e ao lado de cada um anotei a casa mais próxima que passa o dia de venezianas fechadas. Leia a coluna da direita, e depois me diga para beber menos.'), end=True),
    'nothing': N(t('Everybody has something to sell. Come back when yours has begun to keep you awake.',
                   'Todo mundo tem algo a vender. Volte quando o seu começar a tirar o seu sono.'), end=True),
}, tags=['char:scribe', 'faction:dawn', 'arc:1', 'kind:masq']))

SCENES.append(S('scribe_2', 'scribe', {
    'start': N(t('Somebody put a dead cat in my type case. Every capital S, full of fur. I think it is a review.',
                 'Puseram um gato morto na minha caixa de tipos. Todos os S maiúsculos cheios de pelo. Acho que é uma resenha.'), [
        O(t('It is a warning. Stop.', 'É um aviso. Pare.'), 'stop'),
        O(t('Let me walk you home for a week.', 'Deixe-me acompanhar você até em casa por uma semana.'), 'guard', do=['quest.start:escort', 'esteem:+4'], weight='major'),
        O(t('[Crossbow] Show me who delivered it.', '[Besta] Mostre quem entregou.'), 'hunt', if_=['item:noctis:hunters_crossbow*1'], show=True,
          why=t('[Crossbow] you are not armed for that conversation', '[Besta] você não está armado para essa conversa'), do=['quest.start:hunt', 'esteem:+3']),
        O(t('Then use lower case.', 'Então escreva em minúsculas.'), 'lower'),
    ]),
    'stop': N(t('I have a mother, a bad chest and a burial club I pay into at threepence a week. If I stop now, all three will have been wasted.',
                'Tenho mãe, peito fraco e uma irmandade funerária que pago a três vinténs por semana. Se eu parar agora, desperdicei as três.'), [
        O(t('Then let me walk with you.', 'Então deixe que eu ande com você.'), 'guard', do=['quest.start:escort']),
        O(t('Then you will have to use the club.', 'Então você vai ter de usar a irmandade.'), 'club', do=['conscience:+1', 'esteem:-3']),
    ]),
    'guard': N(t('A bodyguard. I shall put it under expenses, between lamp oil and cowardice. Walk on my left, I am deaf in the right and would like to hear myself murdered.',
                 'Um guarda-costas. Vou lançar nas despesas, entre o querosene e a covardia. Ande à minha esquerda, sou surdo do ouvido direito e gostaria de escutar o meu assassinato.'), end=True),
    'hunt': N(t('A boy, paid a shilling by a gentleman who did not fog the window he spoke through in January. I did not need you to tell me what that means. I wanted someone else to know it.',
                'Um menino, pago com um xelim por um cavalheiro que falou com ele por uma vidraça, em janeiro, sem embaçar o vidro. Não preciso que você me diga o que isso significa. Eu queria que mais alguém soubesse.'), end=True),
    'lower': N(t('lower case. they will find the body very understated. I like you, it is a pity.',
                 'em minúsculas. vão achar o cadáver muito discreto. gosto de você, é uma pena.'), end=True),
    'club': N(t('Very well. They do a decent hearse, with plumes. You may walk behind it and feel vindicated.',
                'Muito bem. Eles têm um carro fúnebre decente, com plumas. Você pode caminhar atrás dele e se sentir com a razão.'), end=True),
}, tags=['char:scribe', 'faction:dawn', 'arc:2', 'kind:masq', 'needs:flag:seen_scribe_1']))

SCENES.append(S('scribe_3', 'scribe', {
    'start': N(t('It is set. Forty-one names, the shuttered houses, the pig blood ordered by the barrel to addresses with no pigs. The press runs at midnight, and I want you to read it before the town does.',
                 'Está composto. Quarenta e um nomes, as casas fechadas, o sangue de porco encomendado aos barris para endereços sem porco. A prensa roda à meia-noite, e quero que você leia antes da cidade.'), [
        O(t('Read it aloud.', 'Leia em voz alta.'), 'aloud'),
        O(t('It will start a war.', 'Isso vai começar uma guerra.'), 'war'),
    ]),
    'aloud': N(t('He reads the names and nothing else, slowly, in the order they were lost. At the twenty-ninth his voice goes, because the twenty-ninth is his sister.',
                 'Ele lê os nomes e mais nada, devagar, na ordem em que se perderam. No vigésimo nono a voz falha, porque o vigésimo nono é a irmã dele.'), [
        O(t('Print it.', 'Imprima.'), 'print', do=['flag:masq_scribe_printed', 'conscience:-1', 'esteem:+5', 'rumour:masq_scribe_story', 'ripple:4d:set_scribe_guarded'], weight='major'),
        O(t('Give me the sister. Burn the rest.', 'Me dê a irmã. Queime o resto.'), 'burn', do=['flag:masq_scribe_silenced', 'quest.start:hunt'], weight='major'),
    ], speaker='narrator'),
    'war': N(t('There is a war. It is merely being conducted without the knowledge of one side, and I have always found that unsporting.',
               'Já há uma guerra. Acontece que é travada sem o conhecimento de um dos lados, e sempre achei isso pouco esportivo.'), [
        O(t('Then let them know it.', 'Então que saibam.'), 'print', do=['flag:masq_scribe_printed', 'rumour:masq_scribe_story', 'ripple:4d:set_scribe_guarded'], weight='major'),
        O(t('[Masquerade] Read it again. It is a serial. It was always a serial.', '[Máscara] Leia de novo. É um folhetim. Sempre foi um folhetim.'), 'serial', if_=['art:masquerade'], show=True,
          why=t('[Masquerade] you need the art', '[Máscara] você precisa da arte'), do=['flag:masq_scribe_silenced', 'esteem:+4'], weight='major'),
        O(t('By morning nobody will believe a word you write.', 'Pela manhã ninguém vai acreditar numa palavra sua.'), 'ruin', do=['flag:masq_scribe_silenced', 'flag:scribe_disgraced', 'conscience:+3', 'grudge:+4'], weight='defining',
          confirm=t('You will have him found drunk beside a girl he never touched, and he will lose his name, his paper and the key to his mother\'s house. This cannot be undone.', 'Você vai fazer com que o achem bêbado ao lado de uma moça em quem nunca tocou, e ele vai perder o nome, o jornal e a chave da casa da mãe. Isso não pode ser desfeito.')),
    ]),
    'print': N(t('He pulls the lever himself. The first sheet comes off wet, and he hangs it on the line with a clothes peg, as gently as a shirt belonging to someone coming home.',
                 'Ele mesmo puxa a alavanca. A primeira folha sai molhada, e ele a pendura no varal com um prendedor, com o cuidado de quem estende a camisa de alguém que vai voltar.'), end=True, speaker='narrator'),
    'burn': N(t('Forty names in the stove, one in my pocket. Find her. If she is dead I will write her obituary, and if she is not I suppose I will have to write it anyway.',
                'Quarenta nomes no fogão e um no meu bolso. Ache a minha irmã. Se ela estiver morta, escrevo o obituário, e se não estiver, suponho que vou ter de escrever do mesmo jeito.'), end=True),
    'serial': N(t('Of course it is. The Shuttered House, part one of twelve. God help me, it is the best thing I have ever invented.',
                  'Claro que é. A Casa das Venezianas, primeira parte de doze. Deus me perdoe, é a melhor coisa que já inventei.'), end=True),
    'ruin': N(t('By Sunday the boys are singing a rhyme about him outside the chapel. It scans beautifully, and he stands at his window correcting the metre under his breath.',
                'No domingo os meninos cantam uma quadrinha sobre ele na porta da capela. A rima é perfeita, e ele, na janela, corrige a métrica em voz baixa.'), end=True, speaker='narrator'),
}, tags=['char:scribe', 'faction:dawn', 'arc:3', 'kind:masq', 'needs:flag:seen_scribe_2']))

SCENES.append(S('scribe_4a', 'scribe', {
    'start': N(t('Three hundred people with torches outside a house on Candle Street, and it was the wrong house. It was a dentist. I want you to know that I know whose fault that is.',
                 'Trezentas pessoas com tochas diante de uma casa na Rua das Velas, e era a casa errada. Era um dentista. Quero que você saiba que eu sei de quem é a culpa.'), [
        O(t('Yours and mine.', 'Sua e minha.'), 'ours', do=['conscience:-1', 'quest.start:amends'], weight='major'),
        O(t('Is anyone still coming for you?', 'Ainda vêm atrás de você?'), 'guarded', if_=['flag:scribe_guarded'], show=True,
          why=t('[Too soon] the story is still too new', '[Cedo demais] a notícia ainda está fresca')),
        O(t('Then print the right house.', 'Então imprima a casa certa.'), 'right', do=['quest.start:masquerade']),
    ]),
    'ours': N(t('Then we will pay for his windows together. He has asked for them in advance, and for a discount on obituaries.',
                'Então vamos pagar as janelas dele juntos. Ele pediu adiantado, e um desconto nos obituários.'), end=True),
    'guarded': N(t('Somebody follows me home every night at twenty paces and never speaks. I leave a cup of tea on the step, and every morning it is exactly as full.',
                   'Alguém me segue até em casa toda noite, a vinte passos, e nunca fala. Deixo uma xícara de chá no degrau, e toda manhã ela está exatamente tão cheia quanto antes.'), end=True),
    'right': N(t('With an address, a floor and the colour of the door. This time you will check it with me twice. A newspaper is a very stupid kind of torch.',
                 'Com endereço, andar e a cor da porta. Desta vez você confere comigo duas vezes. Jornal é um tipo de tocha muito burro.'), end=True),
}, tags=['char:scribe', 'faction:dawn', 'arc:4a', 'kind:masq', 'needs:flag:seen_scribe_3', 'needs:flag:masq_scribe_printed']))

SCENES.append(S('scribe_4b', 'scribe', {
    'start': N(t('I write the shipping news now. Arrived, the Constance, with coal. Departed, the Mary Ellen, with everything I ever cared about, but they cut that line.',
                 'Agora escrevo as notícias do porto. Chegou o Constance, com carvão. Partiu o Mary Ellen, com tudo o que já me importou, mas cortaram essa linha.'), [
        O(t('You are alive.', 'Você está vivo.'), 'alive'),
        O(t('I am sorry for your name.', 'Sinto muito pelo seu nome.'), 'name', if_=['flag:scribe_disgraced'], show=True,
          why=t('[Nothing to mend] his name is still his own', '[Nada a remendar] o nome dele continua intacto'), do=['conscience:-1', 'ripple:7d:set_scribe_guarded']),
        O(t('[Silver x1] For the burial club.', '[Prata x1] Para a irmandade funerária.'), 'club', if_=['item:noctis:silver_ingot*1'], show=True,
          why=t('[Silver] you carry none', '[Prata] você não traz nenhuma'), do=['take:noctis:silver_ingot*1', 'esteem:+4']),
    ]),
    'alive': N(t('So I am informed. I read the shipping news every morning to see whether I have departed.',
                 'É o que me informam. Leio as notícias do porto toda manhã para conferir se já parti.'), end=True),
    'name': N(t('It was a good name. It had a double n and a certain carriage. Keep the apology, I am saving all of them for a book.',
                'Era um bom nome. Tinha dois enes e uma certa postura. Guarde o pedido de desculpa, estou juntando todos para um livro.'), end=True),
    'club': N(t('Plumes, then. Thank you. It is absurd how much better a man feels when he can afford to be dead.',
                'Com plumas, então. Obrigado. É absurdo como um homem se sente melhor quando pode arcar com a própria morte.'), end=True),
}, tags=['char:scribe', 'faction:dawn', 'arc:4b', 'kind:masq', 'needs:flag:seen_scribe_3', 'needs:flag:masq_scribe_silenced']))

SCENES.append(S('drunk_1', 'drunk', {
    'start': N(t('Good evening. Your shadow arrived a little after you did, which I mention only as one gentleman to another, so that you may have it seen to.',
                 'Boa noite. A sua sombra chegou um pouco depois de você, o que menciono apenas de cavalheiro para cavalheiro, para que mande ver isso.'), [
        O(t('You have had enough to drink.', 'Você já bebeu o bastante.'), 'enough'),
        O(t('[Bread] Eat something first.', '[Pão] Coma alguma coisa primeiro.'), 'bread', if_=['item:minecraft:bread*1'], show=True,
          why=t('[Bread] you carry none', '[Pão] você não traz nenhum'), do=['take:minecraft:bread*1', 'flag:drunk_bought_round', 'conscience:-1']),
        O(t('What else have you noticed?', 'O que mais você notou?'), 'noticed', do=['rumour:masq_drunk_tales']),
    ]),
    'enough': N(t('I have never once had enough. That is the clinical description of my condition, and also, I suspect, of yours.',
                  'Nunca, uma única vez, tive o bastante. É a descrição clínica da minha condição e também, suspeito, da sua.'), [
        O(t('Then let me buy you another.', 'Então deixe que eu pague outra.'), 'bread', do=['flag:drunk_bought_round']),
        O(t('Goodnight, old man.', 'Boa noite, velho.'), 'night'),
    ]),
    'noticed': N(t('The baker buys no garlic. The curate has no reflection in his spoon. And the lamplighter skips the fourth lamp on Widow Lane, because something under it asked him nicely.',
                   'O padeiro não compra alho. O coadjutor não tem reflexo na colher. E o acendedor pula o quarto lampião da Viela da Viúva, porque alguma coisa debaixo dele pediu com educação.'), [
        O(t('Sit down and tell me the rest.', 'Sente-se e me conte o resto.'), 'bread', do=['flag:drunk_bought_round']),
        O(t('Goodnight, Barnaby.', 'Boa noite, Barnaby.'), 'night'),
    ]),
    'bread': N(t('You are the first in nine years to sit down on purpose. Come again, then, and I shall be drunk in a more organised way.',
                 'Você é a primeira pessoa em nove anos a se sentar de propósito. Volte, então, e estarei bêbado de maneira mais organizada.'), end=True),
    'night': N(t('Goodnight. Do not go home by Widow Lane. You will go home by Widow Lane.',
                 'Boa noite. Não volte para casa pela Viela da Viúva. Você vai voltar pela Viela da Viúva.'), end=True),
}, tags=['char:drunk', 'faction:dawn', 'arc:1', 'kind:masq']))

SCENES.append(S('drunk_2', 'drunk', {
    'start': N(t('I require a witness with a steady hand. At one in the morning a lady will pass my window, and I need you to look out of it and tell me the colour of her ribbon.',
                 'Preciso de uma testemunha de mão firme. À uma da manhã uma senhora vai passar diante da minha janela, e preciso que você olhe por ela e me diga a cor da fita.'), [
        O(t('I will sit up with you.', 'Fico acordado com você.'), 'window', do=['quest.start:escort', 'esteem:+3'], weight='major'),
        O(t('Why the ribbon?', 'Por que a fita?'), 'why'),
        O(t('[Silver Brand] And if she knocks?', '[Marca de Prata] E se ela bater?'), 'knock', if_=['item:noctis:silver_brand*1'], show=True,
          why=t('[Silver Brand] you carry nothing that would answer the door', '[Marca de Prata] você não traz nada com que atender a porta'), do=['conscience:+1']),
        O(t('Find somebody sober.', 'Arranje alguém sóbrio.'), 'sober', do=['esteem:-2']),
    ]),
    'knock': N(t('Then you will put that under the table, where she cannot see it. She was always shy of company, and I will not have her last visit spoiled by cutlery.',
                 'Então você vai guardar isso debaixo da mesa, onde ela não veja. Ela sempre foi tímida com visitas, e não admito que estraguem a última com talheres.'), [
        O(t('Under the table it goes.', 'Fica debaixo da mesa.'), 'window', do=['quest.start:escort']),
    ]),
    'why': N(t('Because I see the lady every night and I am a drunk, so it proves nothing. But if a sober stranger sees green, then I was married to her for thirty-one years and I am not mad.',
               'Porque vejo a senhora toda noite e sou um bêbado, então não prova nada. Mas se um estranho sóbrio vir verde, então fui casado com ela trinta e um anos e não estou louco.'), [
        O(t('Then pour me nothing and wait with me.', 'Então não me sirva nada e espere comigo.'), 'window', do=['quest.start:escort']),
        O(t('I cannot do that to you.', 'Não posso fazer isso com você.'), 'sober'),
    ]),
    'window': N(t('She comes at one, barefoot on the frost, and leaves no prints. She stops under the glass and looks up, patient as a woman waiting for her husband to find his coat, and the ribbon in her hair is green.',
                  'Ela vem à uma, descalça na geada, sem deixar pegada. Para debaixo do vidro e olha para cima, paciente como quem espera o marido achar o casaco, e a fita no cabelo é verde.'), [
        O(t('Green, Barnaby. It is green.', 'Verde, Barnaby. É verde.'), 'green', do=['flag:drunk_knows_wife', 'conscience:-1']),
        O(t('There is nobody there.', 'Não tem ninguém ali.'), 'nobody', do=['flag:drunk_knows_wife', 'conscience:+1']),
    ], speaker='narrator'),
    'green': N(t('Alys. Oh, Alys. He puts both palms flat against the window and laughs until he is weeping, and then asks you, very formally, to see that he does not open it.',
                 'Alys. Ah, Alys. Ele encosta as duas mãos no vidro e ri até chorar, e depois pede a você, com toda a formalidade, que não o deixe abrir a janela.'), end=True, speaker='narrator'),
    'nobody': N(t('Of course not. Thank you for looking. You have a kind way of lying, she would have liked you.',
                  'Claro que não. Obrigado por olhar. Você mente com delicadeza, ela ia gostar de você.'), end=True),
    'sober': N(t('There is nobody sober in this town after midnight who is still alive. Think about that on your way home.',
                 'Depois da meia-noite não há ninguém sóbrio nesta cidade que continue vivo. Pense nisso no caminho de casa.'), end=True),
}, tags=['char:drunk', 'faction:dawn', 'arc:2', 'kind:masq', 'needs:flag:seen_drunk_1']))

SCENES.append(S('drunk_3', 'drunk', {
    'start': N(t('They are taking me to the asylum at Lower Stane on Friday. The magistrate asks whether anybody in this parish will say that I am of sound mind, and the room has become very interested in its boots.',
                 'Sexta me levam para o hospício de Stane de Baixo. O juiz pergunta se alguém nesta paróquia declara que estou em meu juízo, e a sala ficou interessadíssima nas próprias botas.'), [
        O(t('Stand up. He is right, and I have seen it.', 'Levantar. Ele tem razão, e eu vi.'), 'stand', do=['flag:masq_drunk_believed', 'esteem:+8', 'conscience:-2', 'rumour:masq_drunk_tales', 'ripple:3d:witness_talks'], weight='major'),
        O(t('Say nothing. Let the law have him.', 'Calar. Deixar que a lei fique com ele.'), 'silent', do=['conscience:+2']),
        O(t('Barnaby, you imagined her. All of it.', 'Barnaby, você a imaginou. Tudo.'), 'lie', do=['flag:drunk_told_lie', 'conscience:+3', 'ripple:5d:set_drunk_grave'], weight='defining',
          confirm=t('He will believe you, because you are the only one who ever sat with him. He will have nothing left after that. This cannot be undone.', 'Ele vai acreditar em você, porque você foi a única pessoa que se sentou com ele. Depois disso não vai lhe restar nada. Isso não pode ser desfeito.')),
        O(t('[Gaze] Magistrate, he is merely an old man. Send him home.', '[Olhar] Meritíssimo, é só um velho. Mande-o para casa.'), 'home', if_=['art:gaze_of_command'], show=True,
          why=t('[Gaze of Command] you need the art', '[Olhar de Comando] você precisa da arte'), do=['esteem:+4']),
    ]),
    'stand': N(t('The room turns to look at you, and you feel forty years of it land on your shoulders at once. Behind you Barnaby says, to nobody in particular, I did tell them.',
                 'A sala inteira se vira para você, e quarenta anos daquilo desabam nos seus ombros de uma vez. Atrás, Barnaby diz, a ninguém em particular: eu avisei.'), end=True, speaker='narrator'),
    'silent': N(t('He nods to you on the way out, as to a colleague. It was a very reasonable silence, he says. I have met a great many.',
                  'Ao sair ele acena para você, como a um colega. Foi um silêncio muito sensato, diz. Já conheci muitos.'), end=True),
    'lie': N(t('Imagined her. Yes. Well, that is a relief, he says, and he folds the green ribbon very small, and puts it in his mouth like a coin for the ferry.',
               'Imaginei. Sim. Bem, que alívio, ele diz, e dobra a fita verde bem pequena, e a põe na boca feito moeda para o barqueiro.'), end=True, speaker='narrator'),
    'home': N(t('The magistrate discovers he has always been fond of Barnaby. Barnaby regards you with profound disappointment and says: that was cheating, I wanted to be believed.',
                'O juiz descobre que sempre teve carinho por Barnaby. Barnaby olha para você com profunda decepção e diz: isso foi trapaça, eu queria que acreditassem.'), end=True),
}, tags=['char:drunk', 'faction:dawn', 'arc:3', 'kind:masq', 'needs:flag:seen_drunk_2']))

SCENES.append(S('drunk_4a', 'drunk', {
    'start': N(t('People bring me things now. Yesterday a washerwoman brought me a child with two marks on his neck and asked whether I thought so, and for the first time in my life I wished very badly to be wrong.',
                 'Agora me trazem coisas. Ontem uma lavadeira me trouxe um menino com duas marcas no pescoço e perguntou se eu achava que era, e pela primeira vez na vida desejei muito estar errado.'), [
        O(t('Send them to me.', 'Mande-os a mim.'), 'send', do=['quest.start:defence', 'esteem:+4'], weight='major'),
        O(t('Are you still drinking?', 'Você ainda bebe?'), 'drink'),
        O(t('[Garlic Charm] For the boy.', '[Amuleto de Alho] Para o menino.'), 'boy', if_=['item:noctis:garlic_charm*1'], show=True,
          why=t('[Garlic Charm] you carry none', '[Amuleto de Alho] você não traz nenhum'), do=['take:noctis:garlic_charm*1', 'conscience:-1']),
    ]),
    'send': N(t('I shall. I will tell them to ask for the one whose shadow runs late. You would be astonished how easily that narrows it down.',
                'Mando. Vou dizer que perguntem por quem tem a sombra atrasada. Você ficaria espantado com o quanto isso reduz os candidatos.'), end=True),
    'drink': N(t('Less. Being believed is a terrible cure, I do not recommend it. One needs to be clear-headed for other people.',
                 'Menos. Ser acreditado é uma cura terrível, não recomendo. É preciso ter a cabeça no lugar por causa dos outros.'), end=True),
    'boy': N(t('He ties it round the child himself, with a sailor knot, his hands perfectly steady. Alys always said I was good with small things, he says.',
               'Ele mesmo amarra no pescoço do menino, com nó de marinheiro, as mãos perfeitamente firmes. A Alys dizia que eu levava jeito com coisas pequenas, ele diz.'), end=True),
}, tags=['char:drunk', 'faction:dawn', 'arc:4a', 'kind:masq', 'needs:flag:seen_drunk_3', 'needs:flag:masq_drunk_believed']))

SCENES.append(S('drunk_4b', 'drunk', {
    'start': N(t('Barnaby\'s room is let to a tinsmith now. On the inside of the window there are two handprints in the grime, and on the outside, at the same height, there are two more.',
                 'O quarto de Barnaby está alugado a um funileiro. Do lado de dentro da janela há duas marcas de mão na fuligem e, do lado de fora, na mesma altura, há outras duas.'), [
        O(t('Ask the tinsmith where he went.', 'Perguntar ao funileiro para onde ele foi.'), 'river', if_=['flag:drunk_grave'], show=True,
          why=t('[Not yet] nobody has heard where he went', '[Ainda não] ninguém soube para onde ele foi'), do=['quest.start:funeral'], weight='major'),
        O(t('Ask about the outside prints.', 'Perguntar das marcas de fora.'), 'outside', do=['rumour:masq_drunk_tales']),
        O(t('Wipe the glass clean.', 'Limpar o vidro.'), 'wipe', do=['conscience:+1']),
    ], speaker='narrator'),
    'river': N(t('They took him out of the weir on Monday, with a green ribbon wound round his hand so tightly the coroner had to cut it. Two sets of fingers had tied the knot, he says, and will not say more.',
                 'Tiraram-no do açude na segunda, com uma fita verde enrolada na mão tão apertada que o legista precisou cortá-la. O nó foi dado por duas mãos diferentes, diz o homem, e não quer dizer mais nada.'), end=True, speaker='narrator'),
    'outside': N(t('Third floor, the tinsmith says, and no ledge. He has asked the landlord for curtains, and then for thicker curtains.',
                   'Terceiro andar, diz o funileiro, e sem parapeito. Ele já pediu cortinas ao senhorio, e depois cortinas mais grossas.'), end=True, speaker='narrator'),
    'wipe': N(t('The inside pair comes away on your sleeve. The outside pair stays where it is.',
                'As de dentro saem na sua manga. As de fora ficam onde estão.'), end=True, speaker='narrator'),
}, tags=['char:drunk', 'faction:dawn', 'arc:4b', 'kind:masq', 'needs:flag:seen_drunk_3', 'needs:!flag:masq_drunk_believed']))
