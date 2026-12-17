"""The Penitent Order: Mother Sabine, Prior of the Salt, who built a monastery out of what she owed."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def o(en, pt, go, if_=(), do=(), weight='minor', why=None, confirm=None):
    return O(t(en, pt), go, if_=list(if_), do=list(do), weight=weight, show=why is not None, why=t(*why) if why else None, confirm=t(*confirm) if confirm else None)


def n(en, pt, opts=(), speaker=None):
    return N(t(en, pt), list(opts), end=not opts, speaker=speaker)


SCENES = []
CAST = {'sabine': ('Mother Sabine, Prior of the Salt', 'penitent', 'soft, circling, calls everyone child, forgives like a sentence passed; she was a vampire\'s thrall for nine years and founded the Order as her penance')}
FLAGS = {
    'sabine_saw_neck': 'The player noticed how Mother Sabine turns her head to bare the side of her throat.',
    'sabine_cup_given': 'The player gave a condemned vampire a last drink at Sabine\'s request.',
    'sabine_cup_refused': 'The player let a condemned vampire die thirsty.',
    'sabine_kept': 'The player keeps the secret that Mother Sabine was a vampire\'s thrall.',
    'sabine_exposed': 'The player told the Penitent Order that its Prior was a vampire\'s thrall.',
}
RIPPLES = {}
RUMOURS = {
    'player_feared': ('There is a name the young ones will not say after dark, in case its owner is counting.', 'Há um nome que os mais novos não dizem depois de escurecer, caso o dono esteja contando.'),
    'player_mercy': ('There is one who kills the great ones and then stays to close their eyes.', 'Há alguém que mata os grandes e depois fica para lhes fechar os olhos.'),
    'salt_cell': ('A brother of the Salt buys lamp oil for two and bread for one; ask yourself who sits with him in the dark and does not eat.', 'Um irmão do Sal compra óleo de lamparina para dois e pão para um; pergunte-se quem fica com ele no escuro e não come.'),
    'prior_thrall': ('The Prior wears her wimple to the collarbone even in the baths, and an old sister says she counted the marks once: they go round like a rosary.', 'A Prioresa usa a touca até a clavícula, mesmo no banho, e uma irmã velha diz que contou as marcas uma vez: dão a volta feito um rosário.'),
}

T1 = ['char:sabine', 'faction:penitent', 'kind:arc', 'needs:level>=55']

SCENES.append(S('sabine_1', 'sabine', {
    'start': n("Sit, child, and give me your foot; we wash whoever comes out of the dunes before we ask their name, because a name can wait and the salt cannot. There. Now, while I have you at this disadvantage, what are you sorry for?",
               "Sente, minha criança, e me dê o pé; lavamos quem chega das dunas antes de perguntar o nome, porque o nome espera e o sal não. Pronto. Agora que tenho você em desvantagem, do que você se arrepende?", [
        o("Someone died because I was in a hurry.", "Alguém morreu porque eu estava com pressa.", 'hurry', do=['conscience:-1', 'esteem:penitent:+4']),
        o("Nothing I would undo.", "De nada que eu desfaria.", 'nothing', do=['conscience:+1']),
        o("[Vampire] You are not afraid to kneel this close to my teeth.", "[Vampiro] A senhora não tem medo de se ajoelhar tão perto dos meus dentes.", 'teeth', if_=['pact:vampire'], do=['flag:sabine_saw_neck'], why=("[Vampire] she would have nothing to fear from you", "[Vampiro] ela não teria o que temer de você")),
        o("That is between me and a priest.", "Isso é entre mim e um padre.", 'priest'),
    ]),
    'hurry': n("Yes, it is so often that. We imagine sin as a great dark animal and then it turns out to have been an appointment. You are forgiven; do not mistake that for a kindness.",
               "Sim, é tão comum ser isso. Imaginamos o pecado como um grande animal escuro e depois se descobre que era um compromisso com hora marcada. Você tem o meu perdão; não confunda isso com bondade."),
    'nothing': n("Then you are either a saint or very early in your life. We have beds for both, child, though the second kind stays longer.",
                 "Então ou é santo ou está bem no começo da vida. Temos cama para os dois, minha criança, mas o segundo tipo fica mais tempo."),
    'teeth': n("She goes on drying your heel. Only when she rises do you notice that all this while she has held her head a little to one side, offering the long side of her neck, the way a thing is done that was taught very early and very thoroughly.",
               "Ela continua secando o seu calcanhar. Só quando se levanta você percebe que o tempo todo ela manteve a cabeça um pouco de lado, oferecendo o lado comprido do pescoço, do jeito que se faz uma coisa ensinada muito cedo e muito bem.", [
        o("Mother, who taught you to sit like that?", "Madre, quem ensinou a senhora a se sentar assim?", 'taught', do=['esteem:penitent:-2']),
        o("Say nothing of it.", "Não dizer nada.", 'silent', do=['esteem:penitent:+5']),
    ], speaker='narrator'),
    'taught': n("A bad posture from a long illness. We all carry the shape of our sickbed, child, and it is considered ill-bred to measure it.",
                "Má postura de uma doença comprida. Todos levamos a forma do leito em que adoecemos, minha criança, e é falta de educação tirar as medidas."),
    'silent': n("You are courteous, for one of them. There will be broth at vespers, and in your case we will not ask you to pretend.",
                "Você tem modos, para um deles. Haverá caldo nas vésperas e, no seu caso, não vamos lhe pedir que finja."),
    'priest': n("So it shall be. Brother Gideon hears from the third bell, he is patient and he has a very comfortable chair, which is how he catches them.",
                "Pois que seja. O irmão Gideon atende a partir do terceiro sino, é paciente e tem uma cadeira muito confortável, que é como ele os apanha."),
}, tags=T1 + ['arc:1']))

SCENES.append(S('sabine_2', 'sabine', {
    'start': n("We burn a man at dawn, child, a vampire, he walked in and asked for it. He has one request besides, a last drink, and there is not a brother in this house who will carry blood to him. I wondered whether you were less clean than they are.",
               "Ao amanhecer queimamos um homem, minha criança, um vampiro; entrou aqui e pediu por isso. Ele tem só mais um pedido, um último gole, e não há um irmão nesta casa que leve sangue até ele. Fiquei pensando se você seria menos limpo do que eles.", [
        o("[Item] I have a vial. I will take it to him.", "[Item] Tenho um frasco. Eu levo.", 'cell', if_=['item:noctis:blood_vial*1'], do=['take:noctis:blood_vial*1'], why=("[Item] you carry no blood vial", "[Item] você não traz frasco de sangue")),
        o("Then he can have it from my wrist.", "Então ele bebe do meu pulso.", 'cell', do=['conscience:-2'], weight='major'),
        o("Why does it matter to you that he drinks?", "Por que importa à senhora que ele beba?", 'why'),
        o("Let him burn thirsty.", "Que queime com sede.", 'thirsty', do=['flag:sabine_cup_refused', 'conscience:+2', 'esteem:penitent:+3'], weight='major'),
    ]),
    'why': n("Because it is the hunger that shames them, at the end, more than the fire. One should not go before God embarrassed. This is a theological opinion, child, do not ask where I read it.",
             "Porque no fim é a fome que os envergonha, mais do que o fogo. Ninguém deveria comparecer diante de Deus constrangido. É uma opinião teológica, minha criança, não me pergunte onde li.", [
        o("I will carry it to him.", "Eu levo até ele.", 'cell'),
        o("I will have no part in this.", "Não vou tomar parte nisso.", 'thirsty', do=['flag:sabine_cup_refused']),
    ]),
    'cell': n("He drinks with his eyes shut, carefully, spilling nothing, and afterwards he says: tell the Prior that Emmerich kept a clean house too. When you repeat this to her she is pouring water, and she goes on pouring it long after the cup is full.",
              "Ele bebe de olhos fechados, com cuidado, sem derramar nada, e depois diz: diga à Prioresa que Emmerich também tinha uma casa limpa. Quando você repete isso, ela está servindo água, e continua servindo muito depois de o copo estar cheio.", [
        o("Who is Emmerich, Mother?", "Quem é Emmerich, Madre?", 'who', do=['flag:sabine_cup_given', 'quest.start:amends'], weight='major'),
        o("Take the jug from her hands, gently.", "Tirar a jarra das mãos dela, com cuidado.", 'jug', do=['flag:sabine_cup_given', 'esteem:penitent:+6', 'conscience:-1']),
    ], speaker='narrator'),
    'who': n("A creditor. There is a house of his still standing in the salt, and in it a book with names of people he kept, and I would like those names brought here so they may be prayed for. I would like it very much if you did not read them in order.",
             "Um credor. Há uma casa dele ainda de pé no sal e, nela, um livro com os nomes das pessoas que ele mantinha, e eu queria esses nomes aqui, para que se reze por elas. Eu gostaria muitíssimo que você não os lesse em ordem."),
    'jug': n("Thank you. My hands have opinions lately. Go to bed, child; whatever you have understood, understand it tomorrow.",
             "Obrigada. As minhas mãos andam com opiniões. Vá dormir, minha criança; o que quer que tenha entendido, entenda amanhã."),
    'thirsty': n("Then he will, and you will hear that he was quiet about it. You are forgiven. Do not mistake that for a kindness.",
                 "Então vai queimar, e você vai ouvir dizer que foi em silêncio. Você tem o meu perdão. Não confunda isso com bondade."),
}, tags=T1 + ['arc:2', 'needs:flag:seen_sabine_1']))

SCENES.append(S('sabine_3', 'sabine', {
    'start': n("You have found the first name in his book, I see it on your face. Nine years I was Emmerich's, child; I opened his shutters at dusk and brought him children from the fair, and I was so happy. Every stone of this house is one of those evenings, and now you must decide who is to know what it is built of.",
               "Você achou o primeiro nome no livro dele, está no seu rosto. Por nove anos fui de Emmerich, minha criança; eu abria as janelas dele ao anoitecer, levava crianças da feira, e era tão feliz. Cada pedra desta casa é uma daquelas noites, e agora cabe a você decidir quem vai saber de que ela é feita.", [
        o("It stays between us and the salt.", "Fica entre nós e o sal.", 'kept', do=['flag:sabine_kept', 'esteem:penitent:+8', 'conscience:-1'], weight='major'),
        o("They kneel to you every day. They will hear what they kneel to.", "Eles se ajoelham para você todo dia. Vão saber diante de quê.", 'exposed', do=['flag:sabine_exposed', 'rumour:prior_thrall', 'esteem:penitent:-12', 'grudge:+10'], weight='defining',
          confirm=("The Order will lose the woman it is built around, and some of its brothers will not survive losing her. This cannot be undone.", "A Ordem vai perder a mulher em torno da qual foi erguida, e alguns irmãos não vão sobreviver a perdê-la. Isso não pode ser desfeito.")),
        o("[The salt cell] One of your brothers is where Emmerich was.", "[A cela de sal] Um dos seus irmãos está onde Emmerich esteve.", 'mirror', if_=['flag:roland_loves_captive'], why=("[The salt cell] you know of no one else's chain", "[A cela de sal] você não sabe da corrente de mais ninguém")),
        o("Were you happy, or were you made to be?", "A senhora era feliz, ou fizeram a senhora ser?", 'happy'),
    ]),
    'happy': n("Forty years I have prayed for permission to say the second. I do not believe I have received it.",
               "Há quarenta anos rezo pedindo licença para responder a segunda. Não creio que a tenha recebido.", [
        o("Then I will keep it for you until you have.", "Então eu guardo para a senhora até receber.", 'kept', do=['flag:sabine_kept', 'conscience:-1'], weight='major'),
        o("Then ask your brothers for it, out loud.", "Então peça aos seus irmãos, em voz alta.", 'exposed', do=['flag:sabine_exposed', 'rumour:prior_thrall', 'esteem:penitent:-6'], weight='major'),
    ]),
    'mirror': n("Roland. I have known by the laundry for a year; a man does not come back from scourging with his collar pressed. Tell me, child, do I free her, or do I do to him what was never done for me?",
                "Roland. Sei há um ano, pela roupa lavada; ninguém volta da penitência com o colarinho passado a ferro. Diga, minha criança: eu a liberto, ou faço por ele o que nunca fizeram por mim?", [
        o("Free her. Say nothing to anyone, of either of you.", "Liberte-a. E não diga nada a ninguém, de nenhum dos dois.", 'kept', do=['flag:sabine_kept', 'ripple:3d:set_sabine_cell_opened', 'conscience:-2'], weight='major'),
        o("Judge him in chapter, and yourself beside him.", "Julgue-o em capítulo, e a si mesma ao lado dele.", 'exposed', do=['flag:sabine_exposed', 'rumour:salt_cell', 'conscience:+1'], weight='major'),
    ]),
    'kept': n("Then you have made yourself my confessor, and I am sorry for it, it is poor work and there is no pension. You are forgiven, for knowing. Do not mistake that for a kindness.",
              "Então você se fez meu confessor, e eu lamento, é um serviço ruim e não dá aposentadoria. Você tem o meu perdão por saber. Não confunda isso com bondade."),
    'exposed': n("She stands up in chapter before you have finished, and takes off the wimple herself. The scars go round her throat in rows, small and even as stitching, and in the back row an old brother begins to count them aloud and cannot stop.",
                 "Ela se levanta no capítulo antes de você terminar, e tira a touca com as próprias mãos. As cicatrizes dão a volta no pescoço em carreiras, miúdas e iguais feito costura, e lá atrás um irmão velho começa a contá-las em voz alta e não consegue parar.", speaker='narrator'),
}, tags=T1 + ['arc:3', 'needs:flag:seen_sabine_2']))

SCENES.append(S('sabine_4a', 'sabine', {
    'start': n("My keeper of secrets, I have had a candle lit for you in the side chapel, among the dead; I did not know where else one files a friend. What will you take, child? I am uneasy owing.",
               "Guardador dos meus segredos, mandei acender uma vela por você na capela lateral, entre os mortos; eu não sabia em que outro lugar se arquiva um amigo. O que vai levar, minha criança? Fico inquieta devendo.", [
        o("Bless the ground under me.", "Abençoe o chão debaixo de mim.", 'ground', if_=['pact:hunter'], do=['teach:consecrate'], weight='major', why=("[Hunter] the rite answers only to silver oaths", "[Caçador] o rito só responde a Juramentos de prata")),
        o("Give your brothers one night without the scourge.", "Dê aos seus irmãos uma noite sem a disciplina.", 'night', do=['conscience:-1', 'esteem:penitent:+6', 'rumour:player_mercy'], weight='major'),
        o("The next one who walks in asking to burn. Give them to me.", "O próximo que entrar pedindo para queimar. Entregue a mim.", 'next', do=['quest.start:escort', 'conscience:-1'], weight='major'),
        o("Keep owing.", "Continue devendo.", 'owe', do=['esteem:penitent:+2']),
    ]),
    'ground': n("Kneel with your palms in the salt and name what may not cross it. Name it honestly; the first time I did this I left out myself, and could not get back into my own cell until morning.",
                "Ajoelhe com as mãos no sal e diga o nome do que não pode atravessá-lo. Diga com honestidade; da primeira vez que fiz isso deixei a mim mesma de fora, e só consegui voltar para a minha cela de manhã."),
    'night': n("They will not know what to do with their hands. Very well, child, let them be bored and unpunished for one night, it may frighten them into goodness.",
               "Não vão saber o que fazer com as mãos. Muito bem, minha criança, que fiquem entediados e impunes por uma noite, pode ser que o susto os faça bons."),
    'next': n("There is a boy of fifteen in the gatehouse since Sunday. Take him somewhere it rains, and do not tell me where.",
              "Há um rapazinho de quinze anos na portaria desde domingo. Leve-o para algum lugar onde chova, e não me diga onde."),
    'owe': n("That is how it was done to me, child, years of being owed to. You have a gift for it and I wish very much that you did not.",
             "Foi assim que fizeram comigo, minha criança, anos me devendo coisas. Você leva jeito, e eu queria muito que não levasse."),
}, tags=T1 + ['arc:4a', 'needs:flag:seen_sabine_3', 'needs:flag:sabine_kept']))

SCENES.append(S('sabine_4b', 'sabine', {
    'start': n("I sweep the gate now; it was the lowest office they could find, and they debated it for two days. They have left the question of my death to you, child, on the grounds that you began it. Is the broom enough?",
               "Agora varro o portão; foi o ofício mais baixo que acharam, e debateram por dois dias. Deixaram a questão da minha morte para você, minha criança, já que foi você quem começou. A vassoura basta?", [
        o("The broom is enough.", "A vassoura basta.", 'broom', do=['conscience:-2', 'esteem:penitent:+6', 'give:noctis:rosewater_vial*3'], weight='major'),
        o("There were children from a fair. No, it is not enough.", "Havia crianças numa feira. Não, não basta.", 'salt', do=['conscience:+2', 'quest.start:funeral', 'rumour:player_feared'], weight='major'),
        o("[Esteem 30] I will not decide it. Let her name be read with theirs.", "[Estima 30] Não vou decidir. Que leiam o nome dela junto com os deles.", 'read', if_=['esteem>=30'], do=['ripple:5d:set_sabine_names_read', 'esteem:penitent:+10'], weight='major', why=("[Esteem 30] they would not take that from a stranger", "[Estima 30] eles não aceitariam isso de alguém de fora")),
        o("Keep sweeping. I have not decided.", "Continue varrendo. Ainda não decidi.", 'wait'),
    ]),
    'broom': n("Then I will be a long time at it, the desert brings it all back every night. I had hoped for a task with that property. You are forgiven, child, and this once you may mistake it.",
               "Então vou levar muito tempo, o deserto traz tudo de volta toda noite. Eu queria mesmo uma tarefa com essa propriedade. Você tem o meu perdão, minha criança, e desta vez pode confundir."),
    'salt': n("No. It is a relief to hear somebody say so, they have all been so reasonable. She walks out into the dunes before noon without her water, and the brothers follow at a distance to bring back what there is to bury.",
              "Não. É um alívio ouvir alguém dizer, todos têm sido tão razoáveis. Ela sai para as dunas antes do meio-dia, sem água, e os irmãos a seguem de longe para trazer de volta o que houver para enterrar."),
    'read': n("Among theirs. After the last child and before the dogs, if I may choose the place. That is more than I knew how to ask for.",
              "Entre os deles. Depois da última criança e antes dos cachorros, se me permitem escolher o lugar. É mais do que eu saberia pedir."),
    'wait': n("Take your time. I am told it is the principal torment.",
              "Não se apresse. Dizem que esse é o tormento principal."),
}, tags=T1 + ['arc:4b', 'needs:flag:seen_sabine_3', 'needs:flag:sabine_exposed']))

FLAGS['sabine_cell_opened'] = 'Set three days after the player told Sabine to free Roland\'s captive in silence: the salt cell has been opened.'
FLAGS['sabine_names_read'] = 'Set five days after the player had Sabine\'s name read with the names of Emmerich\'s victims.'
