"""The Penitent Order: Brother Roland the Scourged, armorer, who forged a chain smooth on the inside."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def o(en, pt, go, if_=(), do=(), weight='minor', why=None, confirm=None):
    return O(t(en, pt), go, if_=list(if_), do=list(do), weight=weight, show=why is not None, why=t(*why) if why else None, confirm=t(*confirm) if confirm else None)


def n(en, pt, opts=(), speaker=None):
    return N(t(en, pt), list(opts), end=not opts, speaker=speaker)


SCENES = []
CAST = {'roland': ('Brother Roland the Scourged, Armorer', 'penitent', 'terse, names his sin before he answers, measures everything by weight; he keeps a vampire woman called Livia in a salt cell and loves her')}
FLAGS = {
    'roland_saw_chain': 'The player noticed that the chain on Roland\'s bench is filed smooth on the inside.',
    'roland_loves_captive': 'Shared hook: the player knows Roland keeps a vampire woman, Livia, in a salt cell and loves her.',
    'roland_freed_her': 'The player opened the salt cell and Livia left alive.',
    'roland_ended_her': 'The player gave Livia the death she asked for.',
    'roland_reported': 'The player reported Roland and his captive to the chapter.',
}
RIPPLES = {}
RUMOURS = {
    'player_mercy': ('There is one who kills the great ones and then stays to close their eyes.', 'Há alguém que mata os grandes e depois fica para lhes fechar os olhos.'),
    'salt_cell': ('A brother of the Salt buys lamp oil for two and bread for one; ask yourself who sits with him in the dark and does not eat.', 'Um irmão do Sal compra óleo de lamparina para dois e pão para um; pergunte-se quem fica com ele no escuro e não come.'),
}

T1 = ['char:roland', 'faction:penitent', 'kind:arc', 'needs:level>=55']

SCENES.append(S('roland_1', 'roland', {
    'start': n("Curtness, my sin, and I confess it in advance. Put your blade on the scale. What have you come to have made heavier?",
               "Rispidez, o meu pecado, e já vou confessando. Ponha a lâmina na balança. O que veio tornar mais pesado?", [
        o("My armour. Something that will stop teeth.", "A armadura. Alguma coisa que pare dentes.", 'teeth', do=['esteem:penitent:+2']),
        o("Why do you wear forty pounds of chain to stand at a forge?", "Por que usa vinte quilos de corrente para ficar numa forja?", 'weight'),
        o("This chain on your bench is filed smooth on the inside.", "Essa corrente na bancada está limada por dentro.", 'smooth', do=['flag:roland_saw_chain']),
        o("[Gunwarden] Cast me shot in salt silver. You know the alloy.", "[Gunwardens] Me funda bala em prata de sal. Você conhece a liga.", 'shot', if_=['line:gunwarden'], do=['give:noctis:silver_shot*12'], why=("[Gunwardens] he casts for that oath only", "[Gunwardens] ele só funde para esse Juramento")),
    ]),
    'teeth': n("Pride: I am glad to be asked. Teeth go for the neck, the wrist, the inside of the elbow, in that order, so I put the weight there. When it starts to hurt to wear, it is finished.",
               "Orgulho: gosto que me perguntem. Dente procura o pescoço, o pulso, a dobra do braço, nessa ordem, então é ali que ponho o peso. Quando começar a doer de usar, está pronta."),
    'weight': n("Sloth. Without it I would sit down, and if I sat down I would think. A link for each name I put in the ground, brother's count, and I am still adding.",
                "Preguiça. Sem ela eu me sentaria e, se me sentasse, pensaria. Um elo por nome que pus debaixo da terra, conta de irmão, e continuo pondo."),
    'smooth': n("He takes a long time to name this sin. Falsehood, he says at last: it is for a dog.",
                "Ele demora para dar nome a esse pecado. Mentira, diz por fim: é para um cachorro.", [
        o("A fortunate dog.", "Cachorro de sorte.", 'dog', do=['esteem:penitent:+4']),
        o("The Order keeps no dogs.", "A Ordem não tem cachorros.", 'nodog', do=['esteem:penitent:-3']),
    ], speaker='narrator'),
    'dog': n("Gratitude, which for me is a sin of surprise. Bring me anything that needs mending and I will not charge for it this month.",
             "Gratidão, que no meu caso é pecado de susto. Traga o que precisar de conserto, este mês não cobro."),
    'nodog': n("Wrath. Take your blade off my scale.",
               "Ira. Tire a sua lâmina da minha balança."),
    'shot': n("Vanity, for I am the last man living who pours it clean. Twelve. Do not tell me afterwards what they were for.",
              "Vaidade, porque sou o último homem vivo que funde isso limpo. Doze. Não me conte depois para que serviram."),
}, tags=T1 + ['arc:1']))

SCENES.append(S('roland_2', 'roland', {
    'start': n("Fear, my sin today. They are sending me out with the dune patrol for nine days, and there is a door under this forge behind which something must be fed every third night. I am asking because you owe this house nothing, and so cannot be disappointed in me.",
               "Medo, o meu pecado de hoje. Vão me mandar por nove dias com a patrulha das dunas, e há uma porta debaixo desta forja atrás da qual alguma coisa precisa comer de três em três noites. Peço a você porque não deve nada a esta casa, e assim não pode se decepcionar comigo.", [
        o("Give me the key.", "Me dê a chave.", 'door', do=['quest.start:supply']),
        o("What is behind the door?", "O que tem atrás da porta?", 'what'),
        o("[Item] I have the blood already. How many nights?", "[Item] O sangue eu já tenho. Quantas noites?", 'door', if_=['item:noctis:blood_vial*3'], do=['take:noctis:blood_vial*3', 'esteem:penitent:+5'], why=("[Item] you carry fewer than three blood vials", "[Item] você não traz três frascos de sangue")),
        o("No. Whatever it is, it is yours.", "Não. Seja o que for, é seu.", 'no', do=['esteem:penitent:-3']),
    ]),
    'what': n("Falsehood, if I said a dog. She is called Livia, she was taken at the Pass two years ago, and I was ordered to burn her.",
              "Mentira, se eu dissesse um cachorro. Ela se chama Livia, foi presa no Desfiladeiro há dois anos, e me mandaram queimá-la.", [
        o("And instead you bring her candles.", "E em vez disso você leva velas para ela.", 'love', do=['flag:roland_loves_captive'], weight='major'),
        o("I did not hear that. Give me the key.", "Eu não ouvi isso. Me dê a chave.", 'door', do=['quest.start:supply']),
        o("Then finish your orders without me.", "Então cumpra as suas ordens sem mim.", 'no', do=['flag:roland_loves_captive', 'conscience:+1']),
    ]),
    'door': n("The cell is cut from rock salt and lit like a parlour: a chair, sixty books, a basin, fresh sand raked in a pattern. The woman on the silver chain looks past you at the stair, and then her face closes like a shop. Where is he, she says, is he hurt?",
              "A cela é talhada em sal-gema e iluminada feito uma sala de visitas: uma cadeira, sessenta livros, uma bacia, areia limpa rastelada em desenho. A mulher na corrente de prata olha além de você para a escada, e então o rosto dela fecha feito uma loja. Cadê ele, ela diz, está ferido?", [
        o("He is well. He was afraid for you.", "Está bem. Teve medo por você.", 'well', do=['flag:roland_loves_captive', 'conscience:-1', 'esteem:penitent:+3'], weight='major'),
        o("You are his prisoner and that is your first question?", "Você é prisioneira dele e essa é a sua primeira pergunta?", 'first', do=['flag:roland_loves_captive']),
    ], speaker='narrator'),
    'first': n("Yes, she says, I find it humiliating too.",
               "É, ela diz, eu também acho humilhante.", speaker='narrator'),
    'well': n("She eats with her back to you, out of manners. Afterwards she asks you to tell him that the man in chapter nine is an idiot, and that she has saved her opinion of chapter ten until he is home.",
              "Ela come de costas para você, por educação. Depois pede que diga a ele que o sujeito do capítulo nove é um idiota, e que guardou a opinião sobre o capítulo dez até ele voltar.", speaker='narrator'),
    'love': n("Love. I have tried it under every other name on the list, lust, pity, pride, and it does not fit them. Feed her while I am gone, and if I do not come back do not let it be a brother who opens that door.",
              "Amor. Tentei com todos os outros nomes da lista, luxúria, pena, soberba, e não cabe em nenhum. Dê de comer a ela enquanto eu estiver fora e, se eu não voltar, não deixe que seja um irmão a abrir aquela porta."),
    'no': n("Despair, which they tell me is the worst of them. I will find someone who hates me less or needs money more.",
            "Desespero, que me dizem ser o pior de todos. Vou achar alguém que me odeie menos ou precise mais de dinheiro."),
}, tags=T1 + ['arc:2', 'needs:flag:seen_roland_1']))

SCENES.append(S('roland_3', 'roland', {
    'start': n("The chapter inspects the cellars on Friday and they will find her, so I have run out of sins to postpone. She wants me to kill her rather than give her to them, and I have stood in front of her with the hammer since vespers and my arm will not do it. You choose, God forgive me the cowardice of asking.",
               "O capítulo inspeciona os porões na sexta e vão achá-la, então acabaram os pecados que eu podia adiar. Ela quer que eu a mate antes que me obriguem a entregá-la, e estou diante dela com o martelo desde as vésperas e o braço não vai. Escolha você, e que Deus me perdoe a covardia de pedir.", [
        o("Strike the chain instead. She walks out tonight.", "Bata na corrente. Ela sai daqui hoje.", 'freed', do=['flag:roland_loves_captive', 'flag:roland_freed_her', 'quest.start:escort', 'conscience:-2'], weight='major'),
        o("Give me the hammer. It should not be you.", "Me dê o martelo. Não pode ser você.", 'ended', do=['flag:roland_loves_captive', 'flag:roland_ended_her', 'conscience:+1'], weight='defining',
          confirm=("You will kill a woman at her own request so that the man who loves her does not have to. This cannot be undone.", "Você vai matar uma mulher, a pedido dela, para que o homem que a ama não precise. Isso não pode ser desfeito.")),
        o("Let the chapter come. I will send for them myself.", "Que o capítulo venha. Eu mesmo mando chamar.", 'reported', do=['flag:roland_loves_captive', 'flag:roland_reported', 'rumour:salt_cell', 'esteem:penitent:+6', 'conscience:+2'], weight='major'),
        o("Has anyone asked her what else she wants?", "Alguém perguntou a ela o que mais ela quer?", 'ask'),
    ]),
    'ask': n("The silence has some size to it. To see rain, Livia says from the floor, I would like to see rain once more, and I would like him to take that ridiculous chain off.",
             "O silêncio tem algum tamanho. Ver chover, diz Livia do chão, eu queria ver chover mais uma vez, e queria que ele tirasse aquela corrente ridícula.", [
        o("Then there is a road west and it is still dark.", "Então tem uma estrada para o oeste e ainda está escuro.", 'freed', do=['flag:roland_loves_captive', 'flag:roland_freed_her', 'quest.start:escort', 'conscience:-1'], weight='major'),
        o("[Vampire] She cannot cross the dunes starved. She drinks from me first.", "[Vampiro] Faminta ela não cruza as dunas. Antes, bebe de mim.", 'fed', if_=['pact:vampire'], do=['flag:roland_loves_captive', 'flag:roland_freed_her', 'esteem:penitent:+4', 'ripple:6d:set_roland_letter'], weight='major', why=("[Vampire] your blood would be no use to her", "[Vampiro] o seu sangue não serviria a ela")),
        o("She will not reach the rain. Give me the hammer.", "Ela não chega até a chuva. Me dê o martelo.", 'ended', do=['flag:roland_loves_captive', 'flag:roland_ended_her']),
    ], speaker='narrator'),
    'freed': n("The first blow misses, he is weeping too hard to see the link. The second takes it clean, and she does not run; she stops to unbuckle the forty pounds from his shoulders, one strap at a time, and he lets her.",
               "O primeiro golpe erra, ele chora demais para enxergar o elo. O segundo parte limpo, e ela não corre; para e desafivela os vinte quilos dos ombros dele, uma correia por vez, e ele deixa.", speaker='narrator'),
    'fed': n("She drinks as little as she can bear to and thanks you by your name. At the top of the stair she turns back for the book with chapter ten in it, and Roland makes a noise nobody in this house has heard from him, which turns out to be laughing.",
             "Ela bebe o mínimo que consegue suportar e agradece a você pelo nome. No alto da escada volta para buscar o livro do capítulo dez, e Roland faz um barulho que ninguém nesta casa jamais ouviu dele, e que vem a ser uma risada.", speaker='narrator'),
    'ended': n("He holds her face in both hands so that she is looking at him and not at you. She is telling him how chapter ten should end, and you wait until she has finished the sentence.",
               "Ele segura o rosto dela com as duas mãos, para que ela olhe para ele e não para você. Ela está contando como o capítulo dez deveria terminar, e você espera até ela acabar a frase.", speaker='narrator'),
    'reported': n("Justice, he says, naming yours for you. They take her up the stair at noon, into the full sun of the yard, and he asks to hold the other end of the chain and is allowed.",
                  "Justiça, ele diz, dando nome ao pecado por você. Levam-na escada acima ao meio-dia, para o sol inteiro do pátio, e ele pede para segurar a outra ponta da corrente, e deixam.", speaker='narrator'),
}, tags=T1 + ['arc:3', 'needs:flag:seen_roland_2']))

SCENES.append(S('roland_4a', 'roland', {
    'start': n("Joy, God help me, which I have looked up and it is not on the list. A letter came with the salt carters, no name on it, one line: it has rained eleven times and I have gone out in all of them. What do I owe you?",
               "Alegria, Deus me ajude, e fui conferir: não está na lista. Chegou uma carta com os salineiros, sem nome, uma linha: choveu onze vezes e saí em todas. O que lhe devo?", [
        o("Make me something light.", "Me faça alguma coisa leve.", 'light', do=['give:noctis:moonsteel*3', 'esteem:penitent:+6']),
        o("Go to her.", "Vá atrás dela.", 'go', do=['conscience:-1', 'quest.start:escort', 'rumour:player_mercy'], weight='major'),
        o("[Esteem 30] Teach me how a man holds with that weight on.", "[Estima 30] Me ensine como se aguenta em pé com aquele peso.", 'hold', if_=['esteem>=30'], do=['teach:shield_of_dawn'], weight='major', why=("[Esteem 30] he teaches that only to kin", "[Estima 30] isso ele só ensina aos seus")),
    ]),
    'light': n("For two years I made nothing that was not meant to hold something in. Take these while I remember how one makes a hinge.",
               "Por dois anos não fiz nada que não servisse para prender alguma coisa. Leve isto enquanto reaprendo a fazer uma dobradiça."),
    'go': n("Terror. Yes. He is already looking round the forge for the things a man packs, and there appear to be only two.",
            "Pavor. Sim. Ele já está olhando pela forja atrás das coisas que um homem põe na mala, e parece que são só duas."),
    'hold': n("Lower than you think, in the hips, and you decide beforehand whom you are standing in front of. The rest is only metal.",
              "Mais baixo do que você pensa, no quadril, e você decide antes na frente de quem está. O resto é só metal."),
}, tags=T1 + ['arc:4a', 'needs:flag:seen_roland_3', 'needs:flag:roland_freed_her']))

SCENES.append(S('roland_4b', 'roland', {
    'start': n("I have no sin to name before this answer, I used them all. I have added one link to the chain and it is heavier than the other two hundred and six. Say what you came to say.",
               "Não tenho pecado para nomear antes desta resposta, gastei todos. Pus mais um elo na corrente e ele pesa mais que os outros duzentos e seis. Diga o que veio dizer.", [
        o("[You held the hammer] She was not alone at the end. You saw to that.", "[Você segurou o martelo] Ela não estava só no fim. Você cuidou disso.", 'alone', if_=['flag:roland_ended_her'], do=['conscience:-1', 'esteem:penitent:+6', 'give:noctis:rune_umbra*1'], why=("[The hammer] it was not your hand that ended it", "[O martelo] não foi a sua mão que acabou com aquilo")),
        o("[You sent for them] It was the law.", "[Você mandou chamar] Era a lei.", 'law', if_=['flag:roland_reported'], do=['conscience:+1', 'grudge:+5'], why=("[The chapter] you sent for nobody", "[O capítulo] você não mandou chamar ninguém")),
        o("Read me chapter ten.", "Leia para mim o capítulo dez.", 'ten', do=['conscience:-1', 'ripple:7d:set_roland_reads']),
        o("Nothing. I will go.", "Nada. Vou embora.", 'go'),
    ]),
    'alone': n("No. He puts something small and dark on the scale and pushes the scale toward you, and after a while you understand that he cannot say the rest.",
               "Não estava. Ele põe uma coisa pequena e escura na balança e empurra a balança na sua direção, e depois de um tempo você entende que o resto ele não consegue dizer.", speaker='narrator'),
    'law': n("It was. I have forged for the law all my life and I know its weight to the grain. Do not bring me your armour again.",
             "Era. Forjei para a lei a vida inteira e sei quanto ela pesa, até o grão. Não me traga mais a sua armadura."),
    'ten': n("He reads badly, with a thick finger under the words. At the end of the first page he stops to argue with the margin, waits for an answer out of old habit, and then, when none comes, goes on reading.",
             "Ele lê mal, com o dedo grosso debaixo das palavras. No fim da primeira página para e discute com a margem, espera resposta por hábito antigo e depois, como não vem, continua lendo.", speaker='narrator'),
    'go': n("Then go lightly. One of us should.",
            "Então vá leve. Um de nós devia."),
}, tags=T1 + ['arc:4b', 'needs:flag:seen_roland_3', 'needs:!flag:roland_freed_her']))

FLAGS['roland_letter'] = 'Set six days after the player fed Livia and sent her west: a letter from her has reached the monastery.'
FLAGS['roland_reads'] = 'Set a week after the player asked Roland to read: he reads aloud in the forge at night.'
