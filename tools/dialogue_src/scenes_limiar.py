"""The Threshold: the Ferryman Wraith, the Mirror Double, Marigold Dunmore of the lantern moths, and the Silver Stag."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def o(en, pt, go, do=(), w='minor', c=None):
    return O(t(en, pt), go, do=list(do), weight=w, confirm=t(*c) if c else None)


def g(en, pt, go, cond, wen, wpt, do=(), w='minor'):
    return O(t(en, pt), go, if_=[cond] if isinstance(cond, str) else list(cond), do=list(do), weight=w, show=True, why=t(wen, wpt))


def n(en, pt, opts=None, sp=None):
    return N(t(en, pt), opts, speaker=sp) if opts else N(t(en, pt), end=True, speaker=sp)


SCENES = []
CAST = {
    'ferryman': ('The Ferryman Wraith', 'none', 'Hooded, patient, speaks like a clerk of probate; takes its toll in memories, names and regrets, and reads your life back to you without comment.'),
    'double': ('The Mirror Double', 'none', 'Speaks in your voice with your habits of speech; never lies and never stops being disappointed; wants the life you did not take.'),
    'mothkeeper': ('Marigold Dunmore', 'none', 'A dead lamplighter who keeps the lantern moths of the Threshold; kind, odd, relentlessly practical about grief and darning.'),
}
FLAGS = {
    'ferryman_paid_memory': 'The hunter of the Threshold paid the Ferryman with the memory of their first home.',
    'ferryman_paid_name': 'The player paid the Ferryman with a name and can no longer say it.',
    'ferryman_paid_regret': 'The player paid the Ferryman with a regret and no longer feels it.',
    'ferryman_refused': 'The player refused the Ferryman and walked the shallows instead.',
    'ferryman_bought_back': 'The player bought their toll back from the Ferryman at a heavier price.',
    'ferryman_took_oar': 'The player promised to hold the Ferryman\'s oar when their own time comes.',
    'double_refused_life': 'The player refused the unlived life the Mirror Double offered.',
    'double_looked': 'The player looked through the Mirror Double at the life they did not take.',
    'double_traded_hour': 'The player let the Mirror Double wear their face for one hour.',
    'double_reconciled': 'The player and their Mirror Double parted as friends.',
    'double_broken': 'The player broke the Mirror Double\'s glass.',
    'mothkeeper_helped': 'The player carried a lantern moth home to a living house for Marigold.',
    'mothkeeper_letter': 'The player agreed to deliver Marigold\'s letter to her living daughter.',
    'mothkeeper_read_letter': 'The player opened Marigold\'s letter before delivering it.',
    'mothkeeper_at_rest': 'Marigold Dunmore let her own lamp go out and passed on.',
    'mothkeeper_stays': 'Marigold Dunmore chose to keep the moths a while longer, at the player\'s asking.',
    'stag_followed': 'The player followed the Silver Stag to what it wanted them to see.',
    'stag_let_go': 'The player let the Silver Stag go and did not follow.',
}
RIPPLES = {}
RUMOURS = {
    'ferryman_toll': ('There is a boat on the far water that will take anybody across. My gran came back over it and could never again tell us her mother\'s name.', 'Tem um barco na água de lá que atravessa qualquer um. Minha avó voltou nele e nunca mais soube nos dizer o nome da mãe.'),
    'mirror_double_warns': ('If you meet yourself beyond the veil, be polite. It has had a long while to think about what you did with your life.', 'Se encontrar você mesmo do outro lado do véu, tenha modos. Ele teve muito tempo para pensar no que você fez da sua vida.'),
    'moths_lamp': ('Leave a lamp burning for your dead and count the moths. One more than yesterday means they got your message.', 'Deixe uma lamparina acesa para os seus mortos e conte as mariposas. Uma a mais do que ontem quer dizer que o recado chegou.'),
}

L = ['kind:limiar', 'trigger:enter_place', 'wired:place']  # SceneTalk.wander/linger opens them by biome (HAUNTS)

# ------------------------------------------------------------------ the Ferryman
SCENES.append(S('ferryman_1', 'ferryman', {
    'start': n("Passage across is one item of personal estate, non-refundable. I accept a memory, a name or a regret; coins only embarrass us both. Which will the deceased, or the merely premature, be surrendering?",
               "A travessia custa um bem de espólio pessoal, sem restituição. Aceito uma memória, um nome ou um arrependimento; moedas só constrangem a ambos. O que o falecido, ou o meramente antecipado, deseja entregar?", [
        o("A memory. The house I grew up in.", "Uma memória. A casa onde cresci.", 'memory'),
        o("A name. Someone who is already gone.", "Um nome. De alguém que já se foi.", 'name'),
        o("A regret. I have plenty.", "Um arrependimento. Tenho de sobra.", 'regret'),
        g("[Spirit Pearl] Would you take something that is not mine?", "[Pérola Espiritual] Aceitaria algo que não é meu?", 'pearl', 'item:noctis:spirit_pearl*1', "[Spirit Pearl] you carry none", "[Pérola Espiritual] você não tem nenhuma"),
    ]),
    'memory': n("You will keep the knowledge that you had a childhood. You will lose the sound of the third stair, the smell of the pantry, and which way the light came in when you were ill and somebody sat with you. Sign with your breath on the glass.",
                "Você conservará a informação de que teve uma infância. Perderá o rangido do terceiro degrau, o cheiro da despensa e o lado por onde entrava a luz quando você adoecia e alguém ficava ao seu lado. Assine com o hálito no vidro.", [
        o("Breathe on the lantern.", "Soprar na lanterna.", 'over', ['flag:ferryman_paid_memory'], 'major'),
        o("No. Not that one.", "Não. Essa não.", 'start'),
    ]),
    'name': n("You may remember the face, the laugh and the cause of death. Only the name is forfeit, so that when you come to pray for them you will kneel down and find you cannot begin.",
              "O rosto, a risada e a causa da morte ficam com você. Só o nome é confiscado, de modo que, quando for rezar por essa pessoa, você vai se ajoelhar e descobrir que não sabe por onde começar.", [
        o("Say it aloud, one last time.", "Dizê-lo em voz alta, uma última vez.", 'over', ['flag:ferryman_paid_name', 'conscience:+1', 'rumour:ferryman_toll'], 'major'),
        o("No. Not that one.", "Não. Esse não.", 'start'),
    ]),
    'regret': n("A popular choice. I am obliged to caution the client that a regret is load-bearing: remove it and whatever it was holding you back from becomes available again.",
                "Uma escolha popular. Sou obrigado a advertir o cliente de que um arrependimento é viga mestra: retire-o, e aquilo de que ele o segurava volta a estar ao seu alcance.", [
        o("Take it. I am tired of carrying it.", "Leve. Cansei de carregar.", 'over', ['flag:ferryman_paid_regret', 'conscience:+3'], 'major'),
        o("Then I had better keep it.", "Então é melhor eu ficar com ele.", 'start'),
        o("I refuse the toll. I will wade.", "Recuso o pedágio. Vou a pé pela água.", 'wade', ['flag:ferryman_refused', 'conscience:-1']),
    ]),
    'pearl': n("The wraith rolls the pearl under one long nail and holds it to its ear. A girl, it says, nine years old, the whole of an afternoon picking blackberries. It is more than the fare, and I shall owe you change.",
               "A aparição rola a pérola sob uma unha comprida e a leva ao ouvido. Uma menina, diz, nove anos, uma tarde inteira colhendo amoras. É mais do que a tarifa, e vou ficar lhe devendo o troco.", [
        o("Let her afternoon pay for it.", "Que a tarde dela pague.", 'over', ['take:noctis:spirit_pearl*1', 'conscience:+1', 'give:noctis:spirit_quartz*3'], 'major'),
        o("Give her back. I will pay my own way.", "Devolva a menina. Pago eu.", 'start', ['conscience:-1']),
    ], sp='narrator'),
    'wade': n("As the client wishes. It steps aside with great courtesy, and remarks that the shallows are shallow for about forty paces.",
              "Como o cliente desejar. Ela se afasta com toda a cortesia e observa que o raso é raso por cerca de quarenta passos."),
    'over': n("Received in full. Do not grieve for it on the far bank; you will feel for it now and then, the way the tongue goes looking for a tooth.",
              "Recebido e quitado. Não chore por isso na outra margem; de vez em quando você vai procurar, como a língua procura o lugar de um dente."),
}, tags=['char:ferryman', 'arc:1'] + L))

SCENES.append(S('ferryman_2', 'ferryman', {
    'start': n("A returning client. It is my custom on the second crossing to read the account aloud, so that nobody arrives on the far bank under a misapprehension about themselves. Shall I begin?",
               "Um cliente que retorna. É meu costume, na segunda travessia, ler a conta em voz alta, para que ninguém chegue à outra margem equivocado a respeito de si. Posso começar?", [
        g("[Witness] Read what you have under murder.", "[Testemunha] Leia o que consta em homicídio.", 'murder', 'flag:murdered_witness', "[Witness] that page of your account is blank", "[Testemunha] essa página da sua conta está em branco"),
        g("[Spared] Read what you have under mercy.", "[Poupou] Leia o que consta em misericórdia.", 'spared', 'flag:spared_nemesis', "[Spared] nothing is entered under mercy", "[Poupou] nada consta em misericórdia"),
        g("[Truth] Read what you have under honesty.", "[Verdade] Leia o que consta em honestidade.", 'truth', 'flag:told_truth', "[Truth] no entry has been made", "[Verdade] não há lançamento"),
        o("Spare me. Just row.", "Me poupe. Só reme.", 'row'),
    ]),
    'murder': n("Item: one witness, silenced. They had left bread proving under a cloth, intending to be home within the hour. It rose, spilled over the bowl and soured there for five days before anyone came to look.",
                "Item: uma testemunha, calada. Havia deixado massa de pão crescendo debaixo de um pano, na intenção de voltar em uma hora. A massa cresceu, transbordou da tigela e azedou ali cinco dias antes que alguém fosse ver.", [
        o("I did that. Row on.", "Fui eu. Continue remando.", 'row', ['conscience:+1']),
        o("Who came to look?", "Quem foi ver?", 'looked', ['conscience:-1']),
    ]),
    'looked': n("A son. He threw away the bread and washed the bowl, and he has kept the cloth. The wraith poles on for a while in silence, which is included in the fare.",
                "Um filho. Jogou o pão fora, lavou a tigela e guardou o pano. A aparição segue remando em silêncio por algum tempo, e o silêncio está incluído na tarifa.", [
        o("Put me ashore.", "Me deixe na margem.", 'end', ['quest.start:amends'], 'major'),
        o("Row on.", "Continue remando.", 'row'),
    ], sp='narrator'),
    'spared': n("Item: one enemy, on their knees, let up. I am required to note that the consequences of this entry are still accruing, and that I am not permitted to say in which column.",
                "Item: um inimigo, de joelhos, que você deixou levantar. Sou obrigado a anotar que os efeitos deste lançamento continuam rendendo, e que não me é permitido dizer em qual coluna.", [
        o("I would do it again.", "Eu faria de novo.", 'row', ['conscience:-1']),
        o("Then I have left work unfinished.", "Então deixei serviço por terminar.", 'row', ['conscience:+1', 'ripple:5d:nemesis_returns']),
    ]),
    'truth': n("Item: the truth, told at a time when a lie was cheaper and in stock. It was not thanked. It is, however, the only line in your account that several of my passengers have asked me to read twice.",
               "Item: a verdade, dita numa hora em que a mentira saía mais barata e havia em estoque. Ninguém agradeceu. É, no entanto, a única linha da sua conta que vários dos meus passageiros me pediram para ler de novo.", [
        o("Read it twice, then.", "Então leia de novo.", 'row', ['conscience:-1', 'give:noctis:ectoplasm*2']),
        o("Which passengers?", "Que passageiros?", 'who'),
    ]),
    'who': n("The ones you sent me. The lantern swings, and for a moment the boat behind you is much longer than it was, and every bench of it is full.",
             "Os que você me mandou. A lanterna balança e, por um instante, o barco às suas costas fica muito mais comprido do que era, e não há um banco vazio.", [
        o("Do not turn round.", "Não olhar para trás.", 'row'),
        o("Turn round, and look at each of them.", "Olhar para trás, e encarar um por um.", 'row', ['conscience:-2']),
    ], sp='narrator'),
    'row': n("Mind the step on leaving the vessel. Your account remains open, which is the kindest sentence I am permitted to say to anybody.",
             "Cuidado com o degrau ao desembarcar. A sua conta permanece em aberto, que é a frase mais bondosa que me permitem dizer a alguém."),
}, tags=['char:ferryman', 'arc:2', 'needs:flag:seen_ferryman_1'] + L))

SCENES.append(S('ferryman_3', 'ferryman', {
    'start': n("I have a personal matter to raise, which is irregular. I have held this oar for six hundred years because a man once offered to hold it for me while I rested my arms. He stepped out onto the bank, and I learned what I had agreed to.",
               "Tenho um assunto pessoal a tratar, o que é irregular. Seguro este remo há seiscentos anos porque um homem se ofereceu para segurá-lo enquanto eu descansava os braços. Ele pisou na margem, e eu descobri com o que tinha concordado.", [
        o("You are asking me to take it.", "Você está me pedindo para assumir.", 'ask'),
        o("What was your name, before?", "Qual era o seu nome, antes?", 'before'),
        g("[Paid a name] Tell me the name you took from me.", "[Pagou um nome] Diga o nome que você tomou de mim.", 'buy', 'flag:ferryman_paid_name', "[Paid a name] you never paid with one", "[Pagou um nome] você nunca pagou com um"),
    ]),
    'before': n("I spent it. It was the fare for my own first crossing, and there was nobody standing by to remember it for me. Hence the advice I give gratis: tell your name to as many people as will listen.",
                "Gastei. Foi a tarifa da minha primeira travessia, e não havia ninguém por perto para se lembrar dele por mim. Daí o conselho que dou de graça: diga o seu nome a quantas pessoas quiserem ouvir.", [
        o("And the oar?", "E o remo?", 'ask'),
        o("Then I will give you one. Jonah.", "Então lhe dou um. Jonas.", 'jonah', ['conscience:-2']),
    ]),
    'jonah': n("The wraith is motionless long enough for the boat to turn in the current. Jonah, it says, trying the weight of it. That will be entered as a gratuity.",
               "A aparição fica imóvel tempo suficiente para o barco girar na correnteza. Jonas, ela diz, sentindo o peso. Isso será lançado como gorjeta.", [
        o("Row me home, Jonah.", "Me leve para casa, Jonas.", 'end', ['give:noctis:spirit_pearl*2'], 'major'),
        o("And the oar?", "E o remo?", 'ask'),
    ], sp='narrator'),
    'buy': n("It may be repurchased. The price is a second name, of someone presently alive, who will wake tomorrow unable to remember yours. I am told it feels, to them, like having left a door unlocked.",
             "Pode ser recomprado. O preço é um segundo nome, o de alguém atualmente vivo, que amanhã acordará sem conseguir se lembrar do seu. Dizem que, para a pessoa, a sensação é a de ter deixado uma porta destrancada.", [
        o("Buy it back.", "Recomprar.", 'bought', ['flag:ferryman_bought_back', 'conscience:+3'], 'major'),
        o("Keep it. The dead can have the dead.", "Fique com ele. Os mortos que fiquem com os mortos.", 'ask', ['conscience:-1']),
    ]),
    'bought': n("The name comes back into your mouth whole, with all its vowels warm. Somewhere on the living side a friend of yours sits up in bed, frightened, and cannot think why.",
                "O nome volta inteiro à sua boca, com todas as vogais mornas. Em algum lugar do lado dos vivos, uma pessoa amiga sua se senta na cama, assustada, e não sabe por quê.", sp='narrator'),
    'ask': n("Not today. When your own crossing is the last one, I should like you to hold it, for one century, so that I may walk up that bank and see what is over the rise. You are free to refuse; I would want it to have been free.",
             "Hoje não. Quando a sua travessia for a última, eu gostaria que você o segurasse, por um século, para que eu possa subir aquela margem e ver o que há depois da colina. Você pode recusar; faço questão de que tenha sido livre.", [
        o("One century. You have my word.", "Um século. Tem a minha palavra.", 'sworn', ['flag:ferryman_took_oar'], 'defining',
          ("You will owe the Threshold a hundred years at the oar when your story ends. This cannot be undone.", "Você ficará devendo ao Limiar cem anos ao remo quando a sua história acabar. Isso não pode ser desfeito.")),
        o("I will not. I am sorry.", "Não posso. Lamento.", 'no', ['conscience:+1']),
    ]),
    'sworn': n("It laughs, a sound like a sluice gate that has not opened in an age. Six hundred years, it says, and I find I can wait for the rest with perfect composure.",
               "Ela ri, um som de comporta que não se abre há eras. Seiscentos anos, diz, e descubro que consigo esperar o resto com perfeita compostura."),
    'no': n("Do not be sorry. You are the first in two hundred years to refuse me without lying about why, and it was very nearly as good as resting.",
            "Não lamente. Em duzentos anos, você é a primeira pessoa a me recusar sem mentir sobre o motivo, e foi quase tão bom quanto descansar."),
}, tags=['char:ferryman', 'arc:3', 'needs:flag:seen_ferryman_2'] + L))

# ------------------------------------------------------------------ the Mirror Double
SCENES.append(S('double_1', 'double', {
    'start': n("Oh, do not do that with your shoulders, we both know you do it when you are deciding whether to hit something. Hello. I am the one who stayed home.",
               "Ah, não faça isso com os ombros, nós dois sabemos que você faz isso quando está decidindo se bate em alguma coisa. Olá. Eu sou quem ficou em casa.", [
        o("What do you mean, stayed home?", "Como assim, ficou em casa?", 'home'),
        o("You are a trick of the glass.", "Você é um truque do vidro.", 'trick'),
        g("[Ruthless] Say that again with my hands on your throat.", "[Implacável] Repita isso com as minhas mãos no seu pescoço.", 'throat', 'conscience>=10', "[Ruthless] you are not yet that person", "[Implacável] você ainda não é essa pessoa"),
    ]),
    'home': n("The night you took your Pact I said no. I have a bad knee, a garden that is mostly marrows and somebody who complains about my feet in bed. I am going to die at seventy-nine of something tedious.",
              "Na noite em que você aceitou o Pacto, eu disse não. Tenho um joelho ruim, uma horta que é quase só abóbora e alguém que reclama dos meus pés na cama. Vou morrer aos setenta e nove de alguma coisa enfadonha.", [
        o("Show me.", "Me mostre.", 'show', ['flag:double_looked']),
        o("And do you envy me?", "E você me inveja?", 'envy'),
        o("I do not want to see it.", "Não quero ver.", 'refuse', ['flag:double_refused_life']),
    ]),
    'trick': n("Yes. So is your face, every morning of your life, and you have always taken its word for things. Ask me something only you would know, if it helps; it will not help.",
               "Sou. O seu rosto também, todas as manhãs da sua vida, e você sempre acreditou nele. Me pergunte uma coisa que só você saberia, se ajudar; não vai ajudar.", [
        o("Then tell me what you want.", "Então diga o que quer.", 'home'),
        o("Break the glass.", "Quebrar o vidro.", 'broke', ['flag:double_broken', 'conscience:+2']),
    ]),
    'throat': n("It leans its neck into your hands, obligingly. There is our mother's temper, it says, delighted and very sad. I wondered which of us had got it.",
                "Ele encosta o pescoço nas suas mãos, prestativo. Aí está o gênio da nossa mãe, diz, encantado e muito triste. Eu me perguntava qual de nós tinha ficado com ele.", [
        o("Let go.", "Soltar.", 'envy', ['conscience:-1']),
        o("Do not let go.", "Não soltar.", 'broke', ['flag:double_broken', 'conscience:+3'], 'major'),
    ], sp='narrator'),
    'envy': n("On wet Novembers, enormously. You have seen things worth being terrified of, and the most frightening thing in my life is a goose. Do you envy me?",
              "Nos novembros chuvosos, uma barbaridade. Você viu coisas que valem o terror, e a coisa mais assustadora da minha vida é um ganso. E você, me inveja?", [
        o("Every day.", "Todos os dias.", 'show', ['conscience:-1', 'flag:double_looked']),
        o("Not once.", "Nem uma vez.", 'refuse', ['flag:double_refused_life', 'conscience:+1']),
    ]),
    'show': n("The glass clears onto a kitchen with a low window and a table laid for two. Someone with their back to you is reaching down plates. You watch for a long time, waiting for them to turn round, and they never do.",
              "O vidro clareia e mostra uma cozinha de janela baixa e uma mesa posta para dois. Alguém de costas está tirando os pratos do armário. Você fica olhando por muito tempo, esperando que se vire, e não se vira nunca.", sp='narrator'),
    'refuse': n("Good. I would have thought less of us. Come back when it has been a worse year; I will still be here, being insufferable.",
                "Ótimo. Eu teria pensado pior de nós. Volte quando o ano tiver sido pior; vou continuar aqui, sendo insuportável."),
    'broke': n("It comes apart in facets, and in every facet your face is finishing a different sentence. The last piece to fall says, quite calmly, you always do this.",
               "Ele se desfaz em facetas, e em cada faceta o seu rosto termina uma frase diferente. O último caco a cair diz, com toda a calma: você sempre faz isso.", sp='narrator'),
}, tags=['char:double', 'arc:1'] + L))

SCENES.append(S('double_2', 'double', {
    'start': n("I have a proposition and you are going to hate it. One hour: I wear your face on the living side and feel what it is to run without my knee, and you sit here and are nobody at all. When did you last get to be nobody?",
               "Tenho uma proposta, e você vai detestar. Uma hora: eu uso o seu rosto do lado dos vivos e descubro o que é correr sem o meu joelho, e você fica aqui sentado sendo ninguém. Quando foi a última vez que você pôde ser ninguém?", [
        o("One hour. Not a minute more.", "Uma hora. Nem um minuto a mais.", 'hour'),
        o("And what would you do with my face?", "E o que você faria com o meu rosto?", 'what'),
        o("Absolutely not.", "De jeito nenhum.", 'no'),
        g("[Gaze of Command] You will tell me what you are really planning.", "[Olhar de Comando] Você vai me dizer o que está planejando de verdade.", 'gaze', 'art:gaze_of_command', "[Gaze of Command] you need the art", "[Olhar de Comando] você precisa da arte"),
    ]),
    'what': n("Run up a hill. Eat a peach that tastes of something. And there is a person you have owed an apology for a very long time, and I know how you say sorry, and I know how you ought to.",
              "Subir um morro correndo. Comer um pêssego que tenha gosto. E tem uma pessoa a quem você deve desculpas há muito tempo, e eu sei como você pede perdão, e sei como devia pedir.", [
        o("Then go. Say it properly.", "Então vá. Peça direito.", 'hour'),
        o("That one is mine to say badly.", "Essa é minha, para eu pedir mal.", 'no', ['conscience:-1']),
    ]),
    'gaze': n("You turn the art on your own face and it works perfectly, which is the worst part. I am planning to come back, it hears itself say. I am planning to want to stay, and to come back anyway, and I am frightened that I will not.",
              "Você vira a arte contra o próprio rosto e ela funciona perfeitamente, e isso é o pior. Estou planejando voltar, ele se ouve dizer. Estou planejando querer ficar, e voltar mesmo assim, e tenho medo de não voltar.", [
        o("That is honest enough. One hour.", "É honesto o bastante. Uma hora.", 'hour', ['conscience:+1']),
        o("Then I will not put you to it.", "Então não vou fazer você passar por isso.", 'no', ['conscience:-1']),
    ], sp='narrator'),
    'hour': n("The hour is very long. You have no weight, no Blood, no debts and nobody's opinion of you, and somewhere past the half of it you understand with real alarm that you could get used to this.",
              "A hora é muito comprida. Você não tem peso, nem Sangue, nem dívidas, nem a opinião de ninguém a seu respeito, e em algum ponto depois da metade você compreende, com um susto de verdade, que poderia se acostumar.", [
        o("Call it back.", "Chamá-lo de volta.", 'back', ['flag:double_traded_hour'], 'major'),
        o("Give it a few minutes more.", "Dar a ele mais uns minutos.", 'late', ['flag:double_traded_hour', 'conscience:-1'], 'major'),
    ], sp='narrator'),
    'back': n("On the dot. It hands you your face with mud to the knees and a peach stone in the pocket. You have magnificent lungs, it says, and you waste them on sighing.",
              "Na hora certa. Ele devolve o seu rosto com lama até os joelhos e um caroço de pêssego no bolso. Você tem uns pulmões magníficos, diz, e desperdiça tudo suspirando."),
    'late': n("Fifty-one minutes late, and weeping. I nearly did not, it says, over and over, I nearly did not. It takes your hand and closes it round something: a letter in your handwriting, of which you wrote none.",
              "Cinquenta e um minutos atrasado, e chorando. Eu quase não volto, repete, eu quase não volto. Ele pega a sua mão e a fecha em volta de alguma coisa: uma carta na sua letra, da qual você não escreveu uma linha.", [
        o("Read it later, alone.", "Ler depois, a sós.", 'end', ['give:noctis:mirror_lotus*1']),
    ]),
    'no': n("Sensible. You have become sensible; it is the most horrible thing that has happened to us. Same time next death, then.",
            "Sensato. Você ficou sensato; é a coisa mais horrível que já nos aconteceu. Mesma hora na próxima morte, então."),
}, tags=['char:double', 'arc:2', 'needs:flag:seen_double_1', 'needs:!flag:double_broken'] + L))

SCENES.append(S('double_3a', 'double', {
    'start': n("I died. Seventy-nine, a chill, extremely tedious, just as advertised. I asked whether I might come by here on the way and tell you how it ends, the other one.",
               "Morri. Setenta e nove, um resfriado, enfadonhíssimo, conforme o anunciado. Perguntei se podia passar por aqui no caminho e contar a você como termina, a outra vida.", [
        o("How does it end?", "E como termina?", 'ends'),
        o("Were you afraid?", "Você teve medo?", 'afraid'),
        g("[Lantern] Then take a light with you. It is dark further on.", "[Lanterna] Então leve uma luz. Mais adiante é escuro.", 'light', 'item:minecraft:lantern*1', "[Lantern] you carry none", "[Lanterna] você não tem nenhuma", ['take:minecraft:lantern*1']),
    ]),
    'ends': n("Smaller than it started. The room, then the bed, then a hand, then only the warm part of the hand. I looked for something I regretted not having done and, do you know, all I could find was that I never asked you to supper.",
              "Menor do que começou. O quarto, depois a cama, depois uma mão, depois só a parte morna da mão. Procurei alguma coisa que me arrependesse de não ter feito e, sabe, só achei uma: nunca convidei você para jantar.", [
        o("Then stay and sit with me a while.", "Então fique e sente comigo um pouco.", 'sit', ['flag:double_reconciled', 'conscience:-2'], 'major'),
        o("Go on. They will be waiting for you.", "Vá. Devem estar esperando você.", 'go', ['flag:double_reconciled'], 'major'),
    ]),
    'afraid': n("Terrified. And then somebody complained about my feet being cold, right at the end, and I laughed so much I missed the frightening bit altogether. I recommend it.",
                "Apavorado. E aí alguém reclamou que os meus pés estavam gelados, bem no finzinho, e eu ri tanto que perdi a parte assustadora inteira. Recomendo.", [
        o("How does it end?", "E como termina?", 'ends'),
    ]),
    'light': n("It takes the lantern in both hands, ridiculously moved. You were always going to turn out kind in some inconvenient direction, it says, and you can hear that it is proud.",
               "Ele pega a lanterna com as duas mãos, comovido de um jeito ridículo. Você ia acabar saindo uma boa pessoa em alguma direção inconveniente, diz, e dá para ouvir o orgulho.", [
        o("Go well.", "Vá em paz.", 'go', ['flag:double_reconciled', 'conscience:-2', 'give:noctis:spirit_quartz*4'], 'major'),
    ]),
    'sit': n("Neither of you says anything of use. When the moon has moved a hand's width you realise that the face beside you has been an old one for some time, and then that it has been glass, and then that it is only the moon on the glass.",
             "Nenhum dos dois diz nada de útil. Quando a lua andou um palmo, você percebe que o rosto ao seu lado já faz tempo que está velho, depois que já faz tempo que é vidro, e depois que é só a lua no vidro.", sp='narrator'),
    'go': n("Eat your supper sitting down, it calls back over its shoulder. You never once, in all your life, sat down to eat. Start.",
            "Jante à mesa, grita por cima do ombro. Você nunca, nem uma vez na vida, se sentou para comer. Comece."),
}, tags=['char:double', 'arc:3a', 'needs:flag:seen_double_2', 'needs:flag:double_traded_hour', 'needs:!flag:double_broken'] + L))

SCENES.append(S('double_3b', 'double', {
    'start': n("The shrine glass has been mended badly, in lead, and the face in it is yours with seams. You broke the one who liked you, it says. I am what was made out of the pieces.",
               "O vidro do santuário foi remendado mal, com chumbo, e o rosto ali dentro é o seu, com costuras. Você quebrou aquele que gostava de você, ele diz. Eu sou o que fizeram com os cacos.", [
        o("And what do you want?", "E o que você quer?", 'want'),
        o("I can break you again.", "Posso quebrar você de novo.", 'again'),
        g("[Merciful] I came to say I was sorry to the first one.", "[Misericórdia] Vim pedir perdão ao primeiro.", 'sorry', 'conscience<=-5', "[Merciful] it would not believe that from you", "[Misericórdia] ele não acreditaria, vindo de você"),
    ]),
    'want': n("Practice. You drop every art you cast, like gloves, and I pick them up and learn the shape of your hand in them. One day somebody will have to know how to stop you, and it seems only polite that it should be you.",
              "Treino. Você larga cada arte que lança, feito luva, e eu as recolho e aprendo dentro delas o formato da sua mão. Um dia alguém vai ter de saber como parar você, e me parece de bom-tom que seja você.", [
        o("Then learn well.", "Então aprenda direito.", 'learn', ['conscience:-1'], 'major'),
        o("I will not be stopped by a window.", "Não vai ser uma vidraça que vai me parar.", 'again'),
    ]),
    'again': n("Of course you can. There is no number of times you cannot do it, and that is the whole of what I find sad about you.",
               "Claro que pode. Não existe número de vezes que você não consiga, e isso é tudo o que eu acho triste em você.", [
        o("Break it.", "Quebrar.", 'shards', ['conscience:+3', 'rumour:mirror_double_warns', 'give:noctis:espelho*1'], 'major'),
        o("Leave it standing.", "Deixar de pé.", 'learn', ['conscience:-1'], 'major'),
    ]),
    'sorry': n("For a while the glass only breathes. It heard you, it says at last, one of these pieces was an ear. You may put your hand here, on the lead, where it is warm.",
               "Por um tempo o vidro só respira. Ele ouviu, diz por fim, um destes cacos era uma orelha. Pode pôr a mão aqui, no chumbo, onde está morno.", [
        o("Put my hand there.", "Pôr a mão ali.", 'end', ['flag:double_reconciled', 'give:noctis:mirror_lotus*2'], 'major'),
    ]),
    'shards': n("There is no last word this time. You pick a sliver out of your sleeve on the walk back, and the eye in it follows you until you close your fist.",
                "Desta vez não há última palavra. No caminho de volta você tira uma lasca da manga, e o olho que está nela acompanha você até você fechar a mão.", sp='narrator'),
    'learn': n("Come again when you have learned something new. I should hate to fall behind.",
               "Volte quando tiver aprendido alguma coisa nova. Eu detestaria ficar para trás."),
}, tags=['char:double', 'arc:3b', 'needs:flag:seen_double_1', 'needs:flag:double_broken'] + L))

# ------------------------------------------------------------------ Marigold Dunmore
SCENES.append(S('mothkeeper_1', 'mothkeeper', {
    'start': n("Mind the moths, dear, that one by your foot was an alderman. Marigold Dunmore. I lit the street lamps in life and it turns out there is no retiring from it. Are you dead or only visiting, it changes what biscuits I offer.",
               "Cuidado com as mariposas, meu bem, essa aí perto do seu pé foi vereador. Marigold Dunmore. Eu acendia os lampiões em vida e, pelo visto, não existe aposentadoria. Você morreu ou está só de visita? Muda o biscoito que eu ofereço.", [
        o("Only visiting.", "Só de visita.", 'visit'),
        o("What are the moths?", "O que são as mariposas?", 'moths'),
        o("I honestly could not say.", "Sinceramente, eu não saberia dizer.", 'unsure'),
        g("[Strigoi] I have been dead for some time and it is going fine.", "[Strigoi] Faz um tempo que morri e está indo bem.", 'strigoi', 'line:strigoi', "[Strigoi] only the grave-born can say so", "[Strigoi] só quem nasceu da cova pode dizer isso"),
    ]),
    'visit': n("Then the ginger ones. The others are remembered biscuits and they are no good to you, you would chew for a week. Sit, sit, move that skull, he does not mind.",
               "Então os de gengibre. Os outros são biscoitos de memória e não servem para você, ia mastigar uma semana. Sente, sente, afaste essa caveira, ele não se importa.", [
        o("What are the moths?", "O que são as mariposas?", 'moths'),
    ]),
    'unsure': n("That is very common and nothing to be embarrassed about. Hold your hand over the lamp. There, it has gone pink, so you have prospects.",
                "Isso é muito comum e não é vergonha nenhuma. Ponha a mão sobre o lampião. Pronto, ficou rosada, então você tem futuro.", [
        o("What are the moths?", "O que são as mariposas?", 'moths'),
    ]),
    'strigoi': n("Well, good for you, I do like to hear of a person settling in. You will want darning wool. Nobody tells you about the socks, but eternity is terribly hard on a heel.",
                 "Ora, que bom, gosto de saber de gente que se adaptou. Você vai precisar de lã de cerzir. Ninguém avisa das meias, mas a eternidade acaba com um calcanhar.", [
        o("What are the moths?", "O que são as mariposas?", 'moths'),
    ]),
    'moths': n("People who cannot go on until they know a light is still lit for them at home. I mind them until somebody carries them to a window to look. This one only needs to see that his wife kept the lamp. Would you?",
               "Gente que não consegue seguir viagem enquanto não souber que ainda há uma luz acesa por ela em casa. Cuido deles até alguém levá-los a uma janela para olhar. Este aqui só precisa ver que a mulher manteve o lampião. Você levaria?", [
        o("Put him in my hand.", "Ponha-o na minha mão.", 'carry', ['flag:mothkeeper_helped', 'conscience:-2', 'rumour:moths_lamp'], 'major'),
        o("What if she did not keep it?", "E se ela não tiver mantido?", 'if'),
        o("I have dead enough of my own.", "Já tenho mortos meus de sobra.", 'no'),
    ]),
    'if': n("Then you light one before you open your fingers, dear. He is a moth, he is not going to check the receipts.",
            "Então você acende um antes de abrir os dedos, meu bem. Ele é uma mariposa, não vai conferir o recibo.", [
        o("Put him in my hand.", "Ponha-o na minha mão.", 'carry', ['flag:mothkeeper_helped', 'conscience:-1', 'rumour:moths_lamp'], 'major'),
        o("That is a lie I will not tell.", "Essa é uma mentira que eu não conto.", 'no'),
    ]),
    'carry': n("He weighs nothing and he will not keep still. Take a candle for the road, and walk slowly past anything that smells of supper, he likes that.",
               "Ele não pesa nada e não para quieto. Leve uma vela para o caminho, e passe devagar por tudo o que cheirar a jantar, ele gosta.", [
        o("Take the candle.", "Pegar a vela.", 'end', ['give:minecraft:candle*3']),
    ]),
    'no': n("Quite right, one must know the size of one's own arms. Take a biscuit anyway.",
            "Faz muito bem, cada um tem de saber o tamanho dos próprios braços. Leve um biscoito assim mesmo."),
}, tags=['char:mothkeeper', 'arc:1'] + L))

SCENES.append(S('mothkeeper_2', 'mothkeeper', {
    'start': n("I have written to my daughter. It took eight years, because the ink here forgets what it was saying halfway across the page. Effie Dunmore, the chandler's on the hill road, and I cannot take it myself on account of being dead.",
               "Escrevi para a minha filha. Levei oito anos, porque a tinta aqui esquece o que estava dizendo no meio da página. Effie Dunmore, na casa de velas da estrada do morro, e eu não posso levar pessoalmente por motivo de falecimento.", [
        o("I will take it to her.", "Eu levo.", 'take'),
        o("What does it say?", "O que diz a carta?", 'says'),
        g("[Carried one] I took your alderman home. I can take this.", "[Já levou um] Levei o seu vereador para casa. Levo isto também.", 'trust', 'flag:mothkeeper_helped', "[Carried one] she has not yet seen you carry anything", "[Já levou um] ela ainda não viu você levar nada"),
    ]),
    'says': n("Mostly where the good scissors are. There is one line near the bottom that I rewrote four hundred times and I would be obliged if you did not read it, it is the only private thing I have left.",
              "Basicamente, onde está a tesoura boa. Tem uma linha perto do fim que eu reescrevi quatrocentas vezes, e eu agradeceria se você não lesse, é a única coisa particular que me resta.", [
        o("It will reach her unread.", "Vai chegar a ela sem ser lida.", 'take'),
        o("I will have to know what I am carrying.", "Vou precisar saber o que estou levando.", 'read', ['flag:mothkeeper_letter', 'flag:mothkeeper_read_letter', 'conscience:+2'], 'major'),
        o("No. That is too much to be trusted with.", "Não. É confiança demais para mim.", 'no'),
    ]),
    'read': n("You unfold it, and the line near the bottom says: It was not your fault that you were asleep when I went. Marigold has become extremely busy with a lamp wick and keeps her back to you until you have folded it up again.",
              "Você desdobra a carta, e a linha perto do fim diz: Não foi culpa sua estar dormindo quando eu fui. Marigold ficou ocupadíssima com um pavio e continua de costas até você terminar de dobrar.", sp='narrator'),
    'trust': n("So you did. He came back through on his way up, unbearable about it, said she had kept two. Here then, and take these, a person on an errand ought to have something in their pockets.",
               "Levou mesmo. Ele passou por aqui subindo, insuportável, dizendo que ela mantinha dois acesos. Tome, então, e leve isto também, quem sai a recado tem de ter alguma coisa nos bolsos.", [
        o("Take the letter.", "Pegar a carta.", 'end', ['flag:mothkeeper_letter', 'give:noctis:silverbloom*3', 'quest.start:escort'], 'major'),
    ]),
    'take': n("Put it inside your shirt, it keeps better against somebody warm. And if she cries do not say there there, she hated there there as an infant. Ask her to show you the shop.",
              "Guarde por dentro da camisa, conserva melhor encostada em alguém quente. E se ela chorar, não diga pronto, pronto, ela detestava pronto, pronto desde o berço. Peça para ela lhe mostrar a loja.", [
        o("I will ask to see the shop.", "Vou pedir para ver a loja.", 'end', ['flag:mothkeeper_letter', 'conscience:-1', 'quest.start:escort'], 'major'),
    ]),
    'no': n("Then it will wait. I have become very good at waiting, it is mostly a matter of having something to darn.",
            "Então ela espera. Fiquei muito boa em esperar, é basicamente uma questão de ter o que cerzir."),
}, tags=['char:mothkeeper', 'arc:2', 'needs:flag:seen_mothkeeper_1'] + L))

SCENES.append(S('mothkeeper_3', 'mothkeeper', {
    'start': n("A moth came through on Sunday smelling of tallow. She found the scissors. And now I discover that I have nothing left that I am waiting for, which is a very peculiar feeling, rather like a tooth out.",
               "Passou uma mariposa por aqui no domingo, cheirando a sebo. Ela achou a tesoura. E agora descubro que não me resta nada por esperar, o que é uma sensação esquisitíssima, parecida com a de um dente arrancado.", [
        o("Then you can rest, Marigold.", "Então você pode descansar, Marigold.", 'rest'),
        o("Stay. They need somebody to mind them.", "Fique. Eles precisam de alguém que cuide deles.", 'stay'),
        g("[Read it] There is something I ought to confess about that letter.", "[Leu] Tem uma coisa sobre aquela carta que eu preciso confessar.", 'confess', 'flag:mothkeeper_read_letter', "[Read it] you have nothing to confess about it", "[Leu] você não tem nada a confessar sobre ela"),
    ]),
    'confess': n("I know, dear, I was standing right there. She pats your hand. I decided at the time that I was glad one other person in the world had read my best sentence.",
                 "Eu sei, meu bem, eu estava do seu lado. Ela dá uns tapinhas na sua mão. Decidi na hora que ficava contente por mais uma pessoa no mundo ter lido a minha melhor frase.", [
        o("Then rest. It was a good sentence.", "Então descanse. Era uma boa frase.", 'rest', ['conscience:-1']),
        o("Then stay, and write another.", "Então fique, e escreva outra.", 'stay'),
    ]),
    'rest': n("Would you turn my lamp down for me? One ought not to have to do one's own. Slowly, mind, it smokes if you rush it.",
              "Você abaixaria o meu lampião para mim? Ninguém devia ter de apagar o próprio. Devagar, hein, se tiver pressa ele fumega.", [
        o("Turn the wheel, slowly.", "Girar a rodela, devagar.", 'out', ['flag:mothkeeper_at_rest', 'conscience:-2', 'give:noctis:spirit_pearl*2'], 'major'),
        o("Not yet. One more biscuit first.", "Ainda não. Primeiro mais um biscoito.", 'stay'),
    ]),
    'out': n("The flame comes down to a blue seed and she tells you where she keeps the spare wicks, and that the alderman is not to be given airs, and that you are too thin. Then every moth in the ruin lifts at once, and the chair is empty.",
             "A chama desce até virar uma semente azul, e ela diz onde guarda os pavios de reserva, que não é para dar trela ao vereador e que você está magro demais. Então todas as mariposas da ruína levantam voo de uma vez, e a cadeira está vazia.", sp='narrator'),
    'stay': n("Do you know, I hoped somebody would ask. She is already looking for her spectacles. A decade or two, then, and you will come by and tell me the gossip, and leave out nothing on account of it being sordid.",
              "Sabe, eu torcia para alguém pedir. Ela já está procurando os óculos. Uma ou duas décadas, então, e você passa aqui para me contar as fofocas, sem omitir nada por ser sórdido.", [
        o("Every word of it.", "Palavra por palavra.", 'end', ['flag:mothkeeper_stays', 'ripple:12d:young_remember', 'give:minecraft:candle*6'], 'major'),
    ]),
}, tags=['char:mothkeeper', 'arc:3', 'needs:flag:seen_mothkeeper_2', 'needs:flag:mothkeeper_letter'] + L))

# ------------------------------------------------------------------ the Silver Stag
SCENES.append(S('stag_1', 'npc', {
    'start': n("The mist parts and there is a stag in it, silver to the eyelashes. It does not run. It looks at you, then over its shoulder at the dark between two standing stones, then at you again, with what in any other creature would be impatience.",
               "A névoa se abre e há um cervo dentro dela, prateado até os cílios. Não foge. Olha para você, depois por cima do ombro para o escuro entre duas pedras de pé, depois para você de novo, com o que em qualquer outra criatura seria impaciência.", [
        o("Follow it.", "Segui-lo.", 'follow'),
        o("Stand still and let it go.", "Ficar imóvel e deixá-lo ir.", 'stay'),
        g("[Hunter's Mark] Raise the mark. That pelt is worth a village.", "[Marca do Caçador] Erguer a marca. Esse couro vale uma vila.", 'mark', 'art:hunters_mark', "[Hunter's Mark] you need the art", "[Marca do Caçador] você precisa da arte", ['conscience:+1']),
    ]),
    'mark': n("Every light in the Threshold goes out at once. In the black you hear it breathing, very close to your face, unhurried, giving you all the time in the world to reconsider.",
              "Todas as luzes do Limiar se apagam de uma vez. No breu você o ouve respirando, muito perto do seu rosto, sem pressa, dando a você todo o tempo do mundo para pensar melhor.", [
        o("Lower the mark.", "Baixar a marca.", 'follow', ['conscience:-1']),
        o("Lower the mark, and do not move.", "Baixar a marca, e não se mexer.", 'stay'),
    ]),
    'follow': n("It walks slowly enough for someone on two legs. Past the stones there is a ring of flattened grass where something slept, and in the middle of it a child's shoe, placed side by side with its pair by somebody who expected to come back.",
                "Ele anda devagar o bastante para quem tem duas pernas. Depois das pedras há um círculo de capim amassado onde alguma coisa dormiu e, no meio dele, um sapatinho de criança, posto ao lado do par por alguém que pensava em voltar.", [
        o("Carry the shoes back to the living side.", "Levar os sapatos de volta ao lado dos vivos.", 'shoes', ['flag:stag_followed', 'conscience:-2', 'quest.start:funeral'], 'major'),
        o("Leave them as they were laid.", "Deixá-los como foram postos.", 'left', ['flag:stag_followed'], 'major'),
    ]),
    'stay': n("It holds your eyes until your heart has come down to the pace of its breathing. Then it goes, and for some hours afterwards nothing you remember is able to hurt you.",
              "Ele sustenta o seu olhar até o seu coração descer ao ritmo da respiração dele. Depois vai embora e, por algumas horas, nada de que você se lembre consegue machucar.", [
        o("Walk on.", "Seguir caminho.", 'end', ['flag:stag_let_go', 'give:noctis:silverbloom*2']),
    ]),
    'shoes': n("When you turn round the stag has not gone. It waits until both shoes are inside your coat, and then it bows its head, all the way, until the antlers touch the grass.",
               "Quando você se vira, o cervo não foi embora. Espera até os dois sapatos estarem dentro do seu casaco, e então baixa a cabeça, até o fim, até as galhadas tocarem o capim."),
    'left': n("You leave them. It seems to be the right answer, or at least an answer, and the stag lies down beside them with the air of one resuming a long watch.",
              "Você os deixa ali. Parece ser a resposta certa, ou pelo menos uma resposta, e o cervo se deita ao lado deles com o ar de quem retoma uma vigília antiga."),
}, tags=['arc:1'] + L))
