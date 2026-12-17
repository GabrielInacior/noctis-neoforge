"""Hunter main-story chain, The Silver Rule, part 2: the Inquisitor, the testimony, the choice, the aftermath."""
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
    'helena': ('Inquisitor Helena Voss', 'dawn', 'Courteous, tireless, pours her own tea; believes mercy is a leak in a ship and has drowned people to prove it.'),
    'edric': ('Sergeant Edric Marsh', 'dawn', 'Gruff drill-master, secretly kind.'),
}
FLAGS = {
    'chh_told_helena': 'The hunter told Inquisitor Voss the truth at the first interview.',
    'chh_lied_helena': 'The hunter lied to Inquisitor Voss at the first interview.',
    'chh_named_edric': 'The hunter pointed Inquisitor Voss at Sergeant Marsh to save themselves.',
    'chh_voss_marked': 'Delayed: Voss has started reading the hunter\'s post and keeping copies.',
    'chh_testified': 'The hunter has given testimony before the chapter; opens the final choice of The Silver Rule.',
    'chh_testimony_true': 'The testimony before the chapter was true.',
    'chh_testimony_false': 'The testimony before the chapter was perjury.',
    'hunt_ending_creed': 'Ending of The Silver Rule: the hunter signed Article Twelve and the Hospice ward was burned.',
    'hunt_ending_mercy': 'Ending of The Silver Rule: the hunter opened the Hospice ward and let the turned walk out.',
    'hunt_ending_results': 'Ending of The Silver Rule: the hunter kept the turned alive as registered informants of the Order.',
    'hunt_chain_done': 'The hunter main-story chain is finished.',
    'chh_edric_date': 'In the creed ending Edric asked the hunter to carve the date on his coffin lid.',
    'chh_edric_pension': 'In the mercy ending the hunter took Edric in; he runs the door of the safe house.',
}
RIPPLES = {}
RUMOURS = {
    'hunt_inquisitor_comes': ('Inquisitor Voss has come down to the barracks. She brought her own teapot, which is how you know she means to stay.', 'A Inquisidora Voss desceu ao quartel. Trouxe o próprio bule, e é assim que se sabe que ela veio para ficar.'),
}

# ------------------------------------------------------------------ 5. the Inquisitor
SCENES.append(S('chh_5', 'helena', {
    'start': n("Do sit. I pour my own tea, it saves wondering. There is a recruit called Calloway whose name has stopped appearing in the porridge accounts, and I am told that you were fond of him.",
               "Sente-se. Eu mesma sirvo o meu chá, poupa conjecturas. Há um recruta chamado Calloway cujo nome deixou de aparecer nas contas do mingau, e me disseram que você gostava dele.", [
        o("I was. Ask me what you came to ask.", "Gostava. Pergunte o que veio perguntar.", 'ask'),
        o("Men leave. It is a hard trade.", "Gente vai embora. O ofício é duro.", 'lie'),
        o("Sergeant Marsh keeps the rolls. Ask him.", "Quem cuida dos róis é o sargento Marsh. Pergunte a ele.", 'edric', ['flag:chh_named_edric', 'conscience:+2'], 'major'),
        g("[Smoke Bomb] Leave by the window before the tea cools.", "[Bomba de Fumaça] Sair pela janela antes que o chá esfrie.", 'smoke', 'art:smoke_bomb', "[Smoke Bomb] you need the art", "[Bomba de Fumaça] você precisa da arte", ['ripple:2d:set_chh_voss_marked']),
    ]),
    'smoke': n("When it clears you are halfway over the sill and she has not moved, except to put a hand over her cup. It is three storeys, she says, and I have men under all of them. Shall we try the question again?",
               "Quando a fumaça baixa você está com uma perna fora da janela e ela não se mexeu, a não ser para tampar a xícara com a mão. São três andares, ela diz, e tenho homens embaixo dos três. Tentamos a pergunta de novo?", [
        o("Climb back in and answer her.", "Entrar de volta e responder.", 'ask'),
        o("Climb back in and lie to her.", "Entrar de volta e mentir.", 'lie'),
    ]),
    'ask': n("Mercy is a leak in a ship. It is always small, it is always in a good cause, and it is always found by the people asleep below the waterline. So tell me where the water is coming in.",
             "A misericórdia é um rombo no casco. É sempre pequena, é sempre por uma boa causa, e quem a descobre são sempre os que dormiam abaixo da linha d'água. Então me diga por onde está entrando.", [
        o("All of it, then. From the stable onward.", "Tudo, então. Desde o estábulo.", 'told', ['flag:chh_told_helena', 'esteem:+2'], 'major'),
        o("There is no leak in my part of the ship.", "Na minha parte do navio não há rombo nenhum.", 'lie'),
        o("How many did you drown to learn that?", "Quantos você afogou para aprender isso?", 'how'),
    ]),
    'how': n("Forty-six, and then my husband. She adds sugar to her tea and stirs without letting the spoon touch the china. I am not asking you to like the answer; I am showing you that I can afford it.",
             "Quarenta e seis, e depois o meu marido. Ela põe açúcar no chá e mexe sem deixar a colher tocar a porcelana. Não estou pedindo que goste da resposta; estou mostrando que posso pagar por ela.", [
        o("Then I will tell you all of it.", "Então conto tudo.", 'told', ['flag:chh_told_helena', 'esteem:+2'], 'major'),
        o("Then you will learn nothing from me.", "Então comigo você não aprende nada.", 'lie'),
    ]),
    'lie': n("Good, a whole sentence without a tremor; who taught you that? I shall write down that I believe you, and you may spend the next month wondering what I write on the other page.",
             "Muito bem, uma frase inteira sem tremer; quem lhe ensinou? Vou anotar que acredito, e você pode passar o próximo mês pensando no que anoto na outra página.", [
        o("Finish your tea, Inquisitor.", "Termine o seu chá, Inquisidora.", 'lied', ['flag:chh_lied_helena', 'ripple:3d:set_chh_voss_marked'], 'major'),
        o("No. Tear it up. I will tell you.", "Não. Rasgue. Eu conto.", 'told', ['flag:chh_told_helena'], 'major'),
    ]),
    'edric': n("How quickly that came. She looks at you with real tenderness, the way a jeweller looks at a flaw he can use. We shall get on, you and I, and I shall never once turn my back on you.",
               "Que depressa saiu. Ela olha para você com ternura verdadeira, como um joalheiro olha para uma falha que pode aproveitar. Vamos nos dar bem, você e eu, e eu jamais vou lhe dar as costas."),
    'told': n("Thank you. It changes nothing about what must be done, but I find people sleep better for having said it. You will repeat that before the chapter on Friday, and take this rosary; your hands will want something.",
              "Obrigada. Não muda em nada o que precisa ser feito, mas noto que as pessoas dormem melhor depois de dizer. Na sexta você repete isso diante do capítulo, e leve este rosário; suas mãos vão querer alguma coisa.", [
        o("Take the rosary.", "Aceitar o rosário.", 'end', ['give:noctis:inquisitor_rosary*1', 'rumour:hunt_inquisitor_comes']),
        o("My hands are busy enough.", "Minhas mãos já têm o que fazer.", 'end', ['esteem:-1', 'rumour:hunt_inquisitor_comes']),
    ]),
    'lied': n("The chapter sits on Friday. She sees you to the door herself, and on the landing she straightens your collar, gently, taking a long look at your neck while she does it.",
              "O capítulo se reúne na sexta. Ela mesma leva você até a porta e, no patamar, ajeita a sua gola com delicadeza, demorando-se bastante no seu pescoço enquanto ajeita."),
}, tags=['char:helena', 'faction:dawn', 'arc:5', 'kind:chain', 'needs:pact:hunter', 'needs:flag:seen_chh_4']))

DONE = ['flag:chh_testified']
TRUE = ['flag:chh_testified', 'flag:chh_testimony_true']
FALSE = ['flag:chh_testified', 'flag:chh_testimony_false']

# ------------------------------------------------------------------ 6a. the staked friend
SCENES.append(S('chh_6a', 'helena', {
    'start': n("Entered into evidence: one sheet of paper from the coat of the deceased, headed Ways To Die With Dignity, sixty-one items. Item sixty-two is in a different ink and reads, At the hand of a friend who waited for the punchline. Explain it to the chapter.",
               "Juntada aos autos: uma folha achada no casaco do falecido, intitulada Maneiras de Morrer com Dignidade, sessenta e um itens. O item sessenta e dois está em outra tinta e diz: Pela mão de quem me quis bem e esperou o fim da piada. Explique ao capítulo.", [
        o("He was bitten. I killed him while he was still Tomas.", "Ele foi mordido. Matei-o enquanto ainda era Tomas.", 'truth', ['flag:chh_testimony_true'], 'major'),
        o("He fell on patrol. The paper is a joke.", "Ele caiu em patrulha. O papel é uma brincadeira.", 'lie', ['flag:chh_testimony_false'], 'major'),
        o("May I read the other sixty-one aloud?", "Posso ler em voz alta os outros sessenta e um?", 'list'),
        g("[Rosary] I will swear it on her own beads.", "[Rosário] Juro sobre as contas dela.", 'beads', 'item:noctis:inquisitor_rosary*1', "[Rosary] you did not take hers", "[Rosário] você não aceitou o dela", ['esteem:+2']),
    ]),
    'list': n("Number four, crushed by a bishop. Number nineteen, correcting a werewolf's grammar. By number thirty there are old men on the benches weeping with laughter, and the clerk has put down his pen because he cannot see the page.",
              "Número quatro, esmagado por um bispo. Número dezenove, corrigindo a gramática de um lobisomem. No trinta já há velhos nos bancos chorando de rir, e o escrivão largou a pena porque não enxerga o papel.", [
        o("And then tell them how he died.", "E então contar como ele morreu.", 'truth', ['flag:chh_testimony_true', 'conscience:-1'], 'major'),
        o("And then sit down and say nothing else.", "E então sentar e não dizer mais nada.", 'silent'),
    ], sp='narrator'),
    'beads': n("It is noted that the witness swears on the property of the prosecution. Voss very nearly smiles. Proceed; I should hate to waste such theatre on a lie.",
               "Fique registrado que a testemunha jura sobre um bem da acusação. Voss quase sorri. Prossiga; eu detestaria desperdiçar tamanho teatro numa mentira.", [
        o("He was bitten, and I killed him.", "Ele foi mordido, e eu o matei.", 'truth', ['flag:chh_testimony_true'], 'major'),
        o("He fell on patrol.", "Ele caiu em patrulha.", 'lie', ['flag:chh_testimony_false'], 'major'),
    ]),
    'truth': n("Then the Rule was kept, and the chapter records its gratitude. She lays a silver coin on the table, the customary fee for a clean unmaking. You may count it; they always count it, and then they hate that they counted.",
               "Então a Regra foi cumprida, e o capítulo registra a sua gratidão. Ela põe uma moeda de prata na mesa, a paga de praxe por um desfazer limpo. Pode contar; todos contam, e depois se odeiam por ter contado.", [
        o("Leave the chamber.", "Sair da sala.", 'end', DONE + ['esteem:+4']),
        o("I want him buried as Tomsa.", "Quero que o enterrem como Tomsa.", 'tomsa', DONE),
    ]),
    'lie': n("On patrol. Then he will have a brass plate, a pension for his mother and a neck nobody will ever be permitted to examine. You have bought a dead man a good name, and I have bought you.",
             "Em patrulha. Então ele terá uma placa de latão, uma pensão para a mãe e um pescoço que ninguém jamais poderá examinar. Você comprou um bom nome para um morto, e eu comprei você.", [
        o("For his mother, then.", "Pela mãe dele, então.", 'end', FALSE + ['conscience:-1']),
        o("Name your price later.", "Diga o preço depois.", 'end', FALSE + ['conscience:+1']),
    ]),
    'silent': n("The witness declines to continue. Voss turns the sheet over and, after a moment, does not ask again. It is the only mercy anyone will ever be able to prove against her.",
                "A testemunha se recusa a prosseguir. Voss vira a folha e, passado um instante, não torna a perguntar. É a única misericórdia que alguém um dia poderá provar contra ela.", [
        o("Leave the chamber.", "Sair da sala.", 'end', DONE),
    ], sp='narrator'),
    'tomsa': n("Misspelled. She considers the request from several angles, looking for the leak, and finds none. Granted.",
               "Com o nome errado. Ela examina o pedido por vários lados, à procura do rombo, e não acha nenhum. Deferido."),
}, tags=['char:helena', 'faction:dawn', 'arc:6a', 'kind:chain', 'needs:pact:hunter', 'needs:flag:seen_chh_5', 'needs:flag:chh_tomas_staked']))

# ------------------------------------------------------------------ 6b. the hidden friend
SCENES.append(S('chh_6b', 'helena', {
    'start': n("We searched a mill. She has the porters set a crate on the chapter floor and lift the lid, and Tomas looks up at you over the muzzle you buckled on him yourself. Tell the chapter whether you know this creature.",
               "Revistamos um moinho. Ela manda os carregadores porem um caixote no chão do capítulo e erguerem a tampa, e Tomas olha para você por cima da focinheira que você mesmo afivelou. Diga ao capítulo se conhece esta criatura.", [
        o("That is Tomas Calloway. He is my friend.", "Esse é Tomas Calloway. É meu amigo.", 'truth', ['flag:chh_testimony_true', 'conscience:-1'], 'major'),
        o("I have never seen it before.", "Nunca vi essa coisa.", 'deny', ['flag:chh_testimony_false', 'conscience:+1'], 'major'),
        o("Take the muzzle off and let him answer.", "Tirem a focinheira e deixem que ele responda.", 'speak'),
        g("[Flash Powder] Blind the room and run with the crate.", "[Pó de Clarão] Cegar a sala e fugir com o caixote.", 'flash', 'art:flash_powder', "[Flash Powder] you need the art", "[Pó de Clarão] você precisa da arte"),
    ]),
    'speak': n("A porter does it with tongs. Tomas works his jaw, looks round at sixty armed men and clears his throat. Item sixty-two, he says: surrounded by bores.",
               "Um carregador tira com uma tenaz. Tomas mexe o maxilar, olha em volta para sessenta homens armados e pigarreia. Item sessenta e dois, ele diz: cercado de gente sem graça.", [
        o("That is my friend. You all heard him.", "Esse é o meu amigo. Vocês o ouviram.", 'truth', ['flag:chh_testimony_true', 'conscience:-1'], 'major'),
        o("It mimics him. I do not know it.", "Está imitando. Não conheço.", 'deny', ['flag:chh_testimony_false', 'conscience:+1'], 'major'),
    ]),
    'flash': n("White light, sixty men cursing, and you with both arms round a crate that says for God's sake lift with your knees. You make it as far as the porch, where Sergeant Marsh is standing, and where Sergeant Marsh discovers a pressing need to look at the sky.",
               "Luz branca, sessenta homens praguejando, e você abraçando um caixote que diz pelo amor de Deus, força nas pernas. Você chega até o pórtico, onde está o sargento Marsh, e onde o sargento Marsh descobre uma necessidade urgente de olhar para o céu.", [
        o("Come back alone, and testify.", "Voltar só, e testemunhar.", 'truth', ['flag:chh_testimony_true', 'esteem:-3'], 'major'),
        o("Come back alone, and deny all of it.", "Voltar só, e negar tudo.", 'deny', ['flag:chh_testimony_false', 'esteem:-3'], 'major'),
    ], sp='narrator'),
    'truth': n("Then you hid the turned under the roof of the Order and fed it with your own wages. She closes the file almost fondly. He goes to the Hospice ward with the others, pending Article Twelve, and you will learn what that is.",
               "Então você escondeu um virado debaixo do teto da Ordem e o alimentou com o próprio soldo. Ela fecha a pasta quase com carinho. Ele vai para a enfermaria do Hospício com os outros, até que se decida o Artigo Doze, e você vai descobrir o que é isso.", [
        o("Walk beside the crate as far as they allow.", "Acompanhar o caixote até onde deixarem.", 'end', DONE + ['esteem:-2']),
        o("Do not watch them carry him out.", "Não olhar enquanto o levam.", 'end', DONE + ['esteem:+1']),
    ]),
    'deny': n("Nothing moves in the crate. After a moment he nods, very slightly, the nod of a man telling you that was the right answer. You will be able to see that nod with your eyes shut for forty years.",
              "Nada se mexe no caixote. Depois de um momento ele faz que sim, bem de leve, o aceno de quem diz a você que a resposta foi a certa. Você vai enxergar esse aceno de olhos fechados por quarenta anos.", [
        o("Sit down.", "Sentar.", 'end', FALSE),
        o("Ask where they are taking it.", "Perguntar para onde vão levar.", 'ward'),
    ], sp='narrator'),
    'ward': n("To the Hospice ward, with the other unclaimed. You need not trouble yourself; you have just told sixty witnesses that it is nobody.",
              "Para a enfermaria do Hospício, com os outros que ninguém reclamou. Não se incomode; você acabou de dizer a sessenta testemunhas que não é ninguém.", [
        o("Sit down.", "Sentar.", 'end', FALSE + ['conscience:+1']),
    ]),
}, tags=['char:helena', 'faction:dawn', 'arc:6b', 'kind:chain', 'needs:pact:hunter', 'needs:flag:seen_chh_5', 'needs:flag:chh_tomas_hidden']))

# ------------------------------------------------------------------ 6c. the friend on the north road
SCENES.append(S('chh_6c', 'helena', {
    'start': n("A letter came to the barracks, unsigned. It contains a drawing of a horse, a request that the horse be given an apple and a pun on the ablative case so vile that two clerks asked to be excused. Do you know this hand?",
               "Chegou uma carta ao quartel, sem assinatura. Traz o desenho de uma égua, o pedido de que deem uma maçã à égua e um trocadilho com o ablativo tão infame que dois escrivães pediram para se retirar. Você conhece esta letra?", [
        o("Yes. It is Calloway's. He is alive.", "Conheço. É do Calloway. Ele está vivo.", 'truth', ['flag:chh_testimony_true'], 'major'),
        o("It is a stranger's hand.", "É a letra de um estranho.", 'deny', ['flag:chh_testimony_false', 'conscience:-1'], 'major'),
        o("What is the postmark?", "De onde é o carimbo?", 'mark'),
        g("[Deadeye] Put a ball through the letter before the clerk copies it.", "[Olho Certeiro] Furar a carta antes que o escrivão a copie.", 'shot', 'art:deadeye', "[Deadeye] only a Gunwarden would risk it", "[Olho Certeiro] só um Gunwarden arriscaria"),
    ]),
    'mark': n("A ferry town on the north road, nine days ago, a week after a drover was found there white as milk. He may have nothing to do with it. Would you like to stake a village on may?",
              "Uma vila de balsa na estrada do norte, há nove dias, uma semana depois de acharem lá um boiadeiro branco feito leite. Pode ser que ele não tenha nada com isso. Você apostaria uma vila num pode ser?", [
        o("No. It is his hand. Go and find him.", "Não. A letra é dele. Vão atrás dele.", 'truth', ['flag:chh_testimony_true', 'conscience:+1'], 'major'),
        o("I would. I do not know the hand.", "Apostaria. Não conheço a letra.", 'deny', ['flag:chh_testimony_false', 'conscience:-1'], 'major'),
    ]),
    'shot': n("The report deafens the room and the postmark is now a hole you could pass a finger through. Voss brushes plaster from her sleeve. Noted, she says, that the witness has answered the question.",
              "O disparo ensurdece a sala, e onde havia o carimbo agora cabe um dedo. Voss tira o reboco da manga. Fique registrado, ela diz, que a testemunha respondeu à pergunta.", [
        o("I have answered nothing.", "Não respondi nada.", 'deny', ['flag:chh_testimony_false', 'esteem:-4'], 'major'),
        o("I have. It is his hand.", "Respondi. A letra é dele.", 'truth', ['flag:chh_testimony_true', 'esteem:-2'], 'major'),
    ], sp='narrator'),
    'truth': n("Thank you. Riders will leave tonight, and he will be brought to the Hospice ward with the rest, alive if he is reasonable. Has he ever, in your experience, been reasonable?",
               "Obrigada. Os cavaleiros saem hoje à noite, e ele será trazido à enfermaria do Hospício com os outros, vivo se for razoável. Na sua experiência, ele alguma vez foi razoável?", [
        o("Not once.", "Nem uma vez.", 'end', DONE + ['esteem:+3']),
        o("Let me ride with them.", "Deixe-me ir com eles.", 'end', DONE + ['esteem:+1', 'conscience:-1']),
    ]),
    'deny': n("Then it is a letter from nobody, and it may be burned as such. She holds it to the candle herself and watches your face instead of the flame, the whole way down to her fingers.",
              "Então é uma carta de ninguém, e pode ser queimada como tal. Ela mesma a encosta na vela e olha para o seu rosto em vez de olhar para a chama, até o fogo chegar aos dedos.", [
        o("Give the horse the apple.", "Dar a maçã à égua.", 'apple', FALSE),
        o("Leave the chamber.", "Sair da sala.", 'end', FALSE),
    ], sp='narrator'),
    'apple': n("Duchess takes it from your palm and then stands for a long time with her head against your chest. She has never liked you. She appears to have decided to make an exception.",
               "A Duquesa come da sua mão e depois fica um tempo comprido com a cabeça encostada no seu peito. Ela nunca gostou de você. Parece ter resolvido abrir uma exceção.", sp='narrator'),
}, tags=['char:helena', 'faction:dawn', 'arc:6c', 'kind:chain', 'needs:pact:hunter', 'needs:flag:seen_chh_5', 'needs:flag:chh_tomas_sent']))

# ------------------------------------------------------------------ 6d. the friend on rosewater
SCENES.append(S('chh_6d', 'helena', {
    'start': n("Calloway stands in the dock, pink as a choirboy, drinking rosewater on the hour. The Order would very much like to believe in a cure, she says, and it will believe you. Tell the chapter: is this man cured?",
               "Calloway está no banco dos réus, corado feito menino de coro, tomando água de rosas de hora em hora. A Ordem gostaria muitíssimo de acreditar numa cura, ela diz, e vai acreditar em você. Diga ao capítulo: este homem está curado?", [
        o("No. It delays him. Without it he turns.", "Não. Só adia. Sem o frasco, ele vira.", 'truth', ['flag:chh_testimony_true'], 'major'),
        o("Yes. He is cured.", "Sim. Está curado.", 'lie', ['flag:chh_testimony_false'], 'major'),
        o("Ask him. It is his neck.", "Pergunte a ele. O pescoço é dele.", 'ask'),
        g("[Holy Water] Break a flask over him and let the chapter watch.", "[Água Benta] Quebrar um frasco em cima dele, à vista do capítulo.", 'holy', 'art:holy_water', "[Holy Water] you need the art", "[Água Benta] você precisa da arte", ['conscience:+1']),
    ]),
    'ask': n("I am cured, Tomas tells sixty hunters, in the sense that a man falling from a belfry is, for the moment, flying. There is a silence, and somewhere at the back an old sergeant begins to laugh and cannot stop.",
             "Estou curado, diz Tomas a sessenta caçadores, no sentido em que um homem caindo de um campanário está, por enquanto, voando. Faz-se silêncio, e lá no fundo um sargento velho começa a rir e não consegue parar.", [
        o("You heard him. It is a delay.", "Vocês ouviram. É um adiamento.", 'truth', ['flag:chh_testimony_true', 'conscience:-1'], 'major'),
        o("He is joking. He is cured.", "É brincadeira dele. Está curado.", 'lie', ['flag:chh_testimony_false'], 'major'),
    ], sp='narrator'),
    'holy': n("Where it lands, his skin smokes like a wet log. He holds your eyes all the way through it and does not make a sound, and that is worse than any sound. The chapter has its answer.",
              "Onde a água cai, a pele fumega feito lenha verde. Ele sustenta o seu olhar o tempo todo e não emite um som, e isso é pior do que qualquer som. O capítulo tem a sua resposta.", [
        o("Now it is on the record.", "Agora está nos autos.", 'truth', ['flag:chh_testimony_true', 'esteem:+3'], 'major'),
    ], sp='narrator'),
    'truth': n("A delay. Then he joins the Hospice ward, with the others who are merely not monsters yet. You have cost the Order a miracle, and I confess I respect you for the expense.",
               "Um adiamento. Então ele vai para a enfermaria do Hospício, com os outros que apenas não são monstros ainda. Você custou à Ordem um milagre, e confesso que o respeito pela despesa.", [
        o("Who brings his vials in there?", "Quem vai levar os frascos dele lá dentro?", 'vials'),
        o("Leave the chamber.", "Sair da sala.", 'end', DONE + ['esteem:+2']),
    ]),
    'vials': n("You do, I imagine, every day, until you miss one. She writes out the pass in a beautiful hand. I have found that love is the cheapest gaoler the Order employs.",
               "Você, imagino, todos os dias, até falhar um. Ela escreve o salvo-conduto com uma caligrafia linda. Descobri que o amor é o carcereiro mais barato que a Ordem emprega.", [
        o("Take the pass.", "Pegar o salvo-conduto.", 'end', DONE),
    ]),
    'lie': n("Cured. The bells are rung that evening, and within a week eleven mothers have brought bitten children to our gate to be cured too. I want you to be the one who opens it to them.",
             "Curado. Os sinos tocam naquela noite, e em uma semana onze mães trouxeram filhos mordidos ao nosso portão para serem curados também. Quero que seja você a abrir para elas.", [
        o("God help me. I will open it.", "Deus me perdoe. Eu abro.", 'end', FALSE + ['conscience:+1']),
        o("Then I will find them a real cure.", "Então eu vou achar uma cura de verdade.", 'end', FALSE + ['quest.start:relic', 'conscience:-1']),
    ]),
}, tags=['char:helena', 'faction:dawn', 'arc:6d', 'kind:chain', 'needs:pact:hunter', 'needs:flag:seen_chh_5', 'needs:flag:chh_tomas_cure']))

# ------------------------------------------------------------------ 7. Article Twelve
SCENES.append(S('chh_7', 'edric', {
    'start': n("Article Twelve. Thirty-four bitten in the Hospice ward, some a day gone and some a year, and the Grandmaster has given the deciding seal to whoever brought the matter up, which Voss says is you. I have brought a bottle; there is no good version of tonight.",
               "Artigo Doze. Trinta e quatro mordidos na enfermaria do Hospício, uns há um dia, outros há um ano, e o Grão-Mestre deu o selo do desempate a quem levantou o caso, que a Voss diz ser você. Eu trouxe uma garrafa; não existe versão boa desta noite.", [
        o("What does Voss want?", "O que a Voss quer?", 'voss'),
        o("What do you want?", "O que você quer?", 'edric'),
        o("Take me to the ward. I want to see them.", "Me leve à enfermaria. Quero vê-los.", 'ward'),
    ]),
    'voss': n("The doors nailed and the ward burned at first light, with a priest, by the Rule, done well. Or, she says, being practical, you register them: they stay alive as long as each one gives up a nest a month. She would accept either, which should frighten you.",
              "As portas pregadas e a enfermaria queimada ao raiar do dia, com padre, pela Regra, coisa bem feita. Ou, diz ela, sendo prática, você os registra: continuam vivos enquanto cada um entregar um covil por mês. Ela aceita qualquer das duas, e é isso que devia assustar você.", [
        o("And you? What do you want?", "E você? O que você quer?", 'edric'),
        o("Take me to the ward.", "Me leve à enfermaria.", 'ward'),
    ]),
    'edric': n("I want to have died in my thirties, of something stupid, with all my fingers. He drinks. The Rule has kept ten thousand children alive and I cannot say that and then tell you to break it, and I cannot say the other thing either.",
               "Eu queria ter morrido aos trinta e poucos, de alguma besteira, com todos os dedos. Ele bebe. A Regra manteve dez mil crianças vivas, e eu não posso dizer isso e depois mandar você descumpri-la, e também não posso dizer o contrário.", [
        o("Take me to the ward.", "Me leve à enfermaria.", 'ward'),
    ]),
    'ward': n("They have chalked their own names over their beds so that whoever comes in the morning will know whom he is killing. A woman near the door asks if you are the one deciding. When you do not answer she says it is all right, she would not want to be you.",
              "Eles escreveram os próprios nomes a giz sobre as camas, para que quem vier de manhã saiba quem está matando. Uma mulher perto da porta pergunta se é você quem decide. Como você não responde, ela diz que não faz mal, ela não queria estar no seu lugar.", [
        o("Set the seal to Article Twelve. Burn it, by the Rule.", "Pôr o selo no Artigo Doze. Queimar, pela Regra.", 'creed', ['flag:hunt_ending_creed', 'conscience:+3', 'esteem:dawn:+10'], 'defining',
          ("Thirty-four people will burn on your seal, and the Order will call you righteous for the rest of your life. This cannot be undone.", "Trinta e quatro pessoas vão queimar sob o seu selo, e a Ordem vai chamar você de justo pelo resto da vida. Isso não pode ser desfeito.")),
        o("Draw the bolts. Every one of them walks out tonight.", "Puxar os ferrolhos. Todos eles saem andando esta noite.", 'mercy', ['flag:hunt_ending_mercy', 'conscience:-3', 'esteem:dawn:-15'], 'defining',
          ("You will loose thirty-four hungry people on the roads and answer for each one they kill, and the Order will never trust you again. This cannot be undone.", "Você vai soltar trinta e quatro famintos nas estradas e responder por cada morte que causarem, e a Ordem nunca mais vai confiar em você. Isso não pode ser desfeito.")),
        o("Register them. They live for as long as they are useful.", "Registrá-los. Vivem enquanto forem úteis.", 'results', ['flag:hunt_ending_results', 'conscience:+1', 'esteem:dawn:+4'], 'major'),
        g("I once brought a child out of a house the Rule had condemned. I know this road.", "Já tirei uma criança de uma casa que a Regra tinha condenado. Conheço esse caminho.", 'child', 'flag:chh_article_nine_broken', "[Article Nine] you never broke the Rule in daylight", "[Artigo Nono] você nunca descumpriu a Regra às claras"),
    ], sp='narrator'),
    'child': n("She has all her milk teeth out now; I went to see. Edric holds up the hand with three fingers on it. It cost this, recruit, and tonight will cost more than a hand, so do not choose it because it was beautiful once.",
               "Ela já trocou todos os dentes de leite; eu fui ver. Edric levanta a mão de três dedos. Custou isto, recruta, e hoje vai custar mais do que uma mão, então não escolha só porque um dia foi bonito.", [
        o("Back to the ward. I will decide in front of them.", "Voltar à enfermaria. Decido na frente deles.", 'ward'),
    ]),
    'creed': n("It is done properly, with a priest, and they sing for most of it. In the morning Edric is still sitting across from the ashes, and the bottle beside him is full; he never opened it.",
               "É feito como se deve, com padre, e eles cantam durante quase tudo. De manhã Edric continua sentado diante das cinzas, e a garrafa ao lado dele está cheia; ele nem a abriu."),
    'mercy': n("They go out past you in their nightshirts, and some of them touch your sleeve. The last is an old man who stops on the threshold to ask which way is away from people. Edric takes him by the arm and shows him.",
               "Passam por você de camisola, e alguns tocam a sua manga. O último é um velho que para na soleira para perguntar de que lado fica longe de gente. Edric o pega pelo braço e mostra."),
    'results': n("Thirty-four ledger numbers by dawn, and the first nest given up before breakfast, by a woman whose sister was in it. Edric reads the report twice. Well, he says, it works, and God forgive whoever it was that taught you that word.",
                 "Trinta e quatro números de registro até o amanhecer, e o primeiro covil entregue antes do café, por uma mulher cuja irmã estava lá dentro. Edric lê o relatório duas vezes. Bom, diz ele, funciona, e Deus perdoe quem ensinou essa palavra a você."),
}, tags=['char:edric', 'faction:dawn', 'arc:7', 'kind:chain', 'needs:pact:hunter', 'needs:flag:chh_testified']))

DONE8 = ['flag:hunt_chain_done']

# ------------------------------------------------------------------ 8a. after the fire
SCENES.append(S('chh_8a', 'edric', {
    'start': n("They have made you a portrait for the chapter house. The painter asked me what your face does when you are pleased, and I found I could not tell him. Sit down; I have a last piece of work for you.",
               "Encomendaram o seu retrato para a casa do capítulo. O pintor me perguntou como fica o seu rosto quando está contente, e descobri que eu não sabia dizer. Sente; tenho um último serviço para você.", [
        o("Name it.", "Diga.", 'lid'),
        o("I would do it again.", "Eu faria de novo.", 'again', ['conscience:+1']),
        g("[Carved] You told me to leave room for two figures.", "[Entalhe] Você me mandou deixar lugar para dois algarismos.", 'room', 'flag:chh_carved_date', "[Carved] you left no blank on your own lid", "[Entalhe] você não deixou espaço na sua tampa"),
    ]),
    'again': n("I know. That is what the portrait is for; they hang up the ones who would do it again, so the recruits can look at them and decide. Now come and help an old man.",
               "Eu sei. É para isso que serve o retrato; penduram os que fariam de novo, para os recrutas olharem e decidirem. Agora venha ajudar um velho.", [
        o("With what?", "Com quê?", 'lid'),
    ]),
    'room': n("So I did. It was the only advice I ever gave that nobody could argue with. He pushes a knife across the table, handle first.",
              "Mandei. Foi o único conselho que dei na vida com o qual ninguém pôde discutir. Ele empurra uma faca por cima da mesa, o cabo para o seu lado.", [
        o("And the knife?", "E a faca?", 'lid'),
    ]),
    'lid': n("My lid. Nineteen years of blank, and my eyes are no good for it now. I want this year on it, carved by somebody who will not misspell anything and will not ask me how I know.",
             "A minha tampa. Dezenove anos em branco, e os meus olhos já não servem para isso. Quero este ano ali, entalhado por alguém que não vá errar nada nem me perguntar como é que eu sei.", [
        o("Carve the year, and ask him nothing.", "Entalhar o ano, e não perguntar nada.", 'carved', DONE8 + ['flag:chh_edric_date', 'esteem:+5'], 'major'),
        o("No. Leave it blank one more winter, sergeant.", "Não. Deixe em branco mais um inverno, sargento.", 'winter', DONE8 + ['conscience:-1', 'esteem:+2'], 'major'),
    ]),
    'carved': n("He runs his thumb over the figures and nods. Good serifs, he says. It is the only praise he will ever give you, and he has nine days left to give it in.",
                "Ele passa o polegar pelos algarismos e faz que sim. Boas serifas, diz. É o único elogio que vai fazer a você na vida, e tem nove dias para fazê-lo."),
    'winter': n("Insubordination. He takes the knife back and takes a long time about putting it away. Porridge at five, then, and God help you if it is lumpy.",
                "Insubordinação. Ele pega a faca de volta e demora bastante para guardá-la. Mingau às cinco, então, e Deus ajude você se vier empelotado."),
}, tags=['char:edric', 'faction:dawn', 'arc:8a', 'kind:chain', 'needs:pact:hunter', 'needs:flag:seen_chh_7', 'needs:flag:hunt_ending_creed']))

# ------------------------------------------------------------------ 8b. after the open doors
SCENES.append(S('chh_8b', 'edric', {
    'start': n("They took my stripes, my pension and, out of what I can only call spite, my porridge ration. Twenty-six of your thirty-four are still themselves as of Sunday. Do you want to hear about the other eight?",
               "Tiraram as minhas divisas, a minha pensão e, pelo que só posso chamar de pirraça, o meu mingau. Vinte e seis dos seus trinta e quatro continuam sendo eles mesmos, pelo menos até domingo. Quer ouvir sobre os outros oito?", [
        o("All eight. By name.", "Os oito. Um por um, pelo nome.", 'eight', ['conscience:-1']),
        o("No.", "Não.", 'no', ['conscience:+1']),
        g("[Mercy sworn] I swore mercy where it was deserved. I never swore it was safe.", "[Jurou misericórdia] Jurei misericórdia onde fosse merecida. Nunca jurei que fosse segura.", 'sworn', 'flag:oath_mercy', "[Mercy sworn] your chapter oath was a different one", "[Jurou misericórdia] o seu juramento no capítulo foi outro"),
    ]),
    'eight': n("He tells you. Five walked into the sun on their own, two he staked himself, and one killed a carter called Abel Finch who had three girls. You will send those girls money until you die, and it will not be enough, and you will send it anyway.",
               "Ele conta. Cinco caminharam para o sol por conta própria, dois ele mesmo estaqueou, e um matou um carroceiro chamado Abel Finch, que tinha três meninas. Você vai mandar dinheiro a essas meninas até morrer, não vai bastar, e você vai mandar assim mesmo.", [
        o("Then help me with the twenty-six.", "Então me ajude com os vinte e seis.", 'house'),
    ]),
    'no': n("Then I will tell you one, because you do not get to open a door and not know what went through it. Abel Finch, carter, three girls. That is all; that is the only one you must carry.",
            "Então conto um, porque ninguém abre uma porta e fica sem saber o que passou por ela. Abel Finch, carroceiro, três meninas. É só; é o único que você tem a obrigação de carregar.", [
        o("Then help me with the twenty-six.", "Então me ajude com os vinte e seis.", 'house'),
    ]),
    'sworn': n("No, you did not, and I remember thinking at the time, there goes one who will cost me my pension. He sounds enormously pleased about it.",
               "Não jurou, e me lembro de ter pensado na hora: lá vai alguém que vai me custar a pensão. Ele parece imensamente satisfeito com isso.", [
        o("Then help me with the twenty-six.", "Então me ajude com os vinte e seis.", 'house'),
    ]),
    'house': n("They need a house with a deep cellar and somebody ugly on the door. I happen to be at liberty. What shall the sign say?",
               "Eles precisam de uma casa com porão fundo e de alguém feio na porta. Acontece que estou desocupado. O que vai escrito na tabuleta?", [
        o("Marsh's Lodgings. Quiet guests only.", "Pensão Marsh. Só hóspedes silenciosos.", 'open', DONE8 + ['flag:chh_edric_pension', 'quest.start:supply'], 'major'),
        o("No sign. Nobody must ever find it.", "Sem tabuleta. Ninguém pode achar essa casa.", 'hidden', DONE8 + ['flag:chh_edric_pension', 'ripple:7d:set_chh_voss_marked'], 'major'),
    ]),
    'open': n("They will need candles, bread for appearances and more blood than a butcher sells. He is already making a list. Do you know, I have not been this happy in nineteen years, and I would thank you never to repeat it.",
              "Vão precisar de velas, de pão para manter as aparências e de mais sangue do que um açougue vende. Ele já está fazendo uma lista. Sabe, faz dezenove anos que não fico tão contente, e eu agradeceria se você jamais repetisse isso."),
    'hidden': n("No sign. She will find it anyway, you know; Voss could find a sin in a snowfall. So we will keep it so clean that the day she walks in, there is nothing to do but offer her tea.",
                "Sem tabuleta. Ela vai achar do mesmo jeito, você sabe; a Voss acharia pecado numa nevasca. Então vamos manter a casa tão limpa que, no dia em que ela entrar, não reste nada a fazer além de lhe oferecer chá."),
}, tags=['char:edric', 'faction:dawn', 'arc:8b', 'kind:chain', 'needs:pact:hunter', 'needs:flag:seen_chh_7', 'needs:flag:hunt_ending_mercy']))

# ------------------------------------------------------------------ 8c. after the register
SCENES.append(S('chh_8c', 'helena', {
    'start': n("Fifty-three nests in one season, each with a sister or a son who told us which door. They wish to make you a captain for it. Marsh declined to attend, and asked me to tell you that he has stopped being hungry.",
               "Cinquenta e três covis numa estação, cada um com uma irmã ou um filho que nos disse qual era a porta. Querem fazer de você Capitão por isso. Marsh se recusou a comparecer, e pediu que eu lhe dissesse que ele perdeu a fome.", [
        o("I will take the captaincy.", "Aceito o posto.", 'take'),
        o("What happens to an informant with nothing left to give?", "O que acontece com um informante que não tem mais o que entregar?", 'spent'),
        g("[Spared] I have let a monster live before. It is not this.", "[Poupou] Já deixei um monstro viver antes. Não era isto.", 'spared', 'flag:spared_nemesis', "[Spared] you have never spared one of them", "[Poupou] você nunca poupou nenhum deles"),
    ]),
    'spent': n("He is retired. She pours the tea to exactly the same height in both cups. You invented a lease on life, Captain, and were surprised to learn that leases end.",
               "É aposentado. Ela serve o chá exatamente na mesma altura nas duas xícaras. Você inventou um arrendamento da vida, Capitão, e se espanta de descobrir que arrendamento tem prazo.", [
        o("Then I will take the captaincy, and choose who retires.", "Então aceito o posto, e escolho quem se aposenta.", 'take'),
        o("Then give me the register. I will sign for every one.", "Então me dê o registro. Eu assino por cada um.", 'sign'),
    ]),
    'spared': n("No. That was a kindness, which ends when it is given. This is a policy, and a policy has to be committed again every morning.",
                "Não. Aquilo foi uma bondade, e bondade acaba na hora em que se faz. Isto é uma política, e uma política precisa ser cometida de novo todas as manhãs.", [
        o("I will take the captaincy.", "Aceito o posto.", 'take'),
        o("Then give me the register.", "Então me dê o registro.", 'sign'),
    ]),
    'take': n("Congratulations. You will be excellent, and I say that as the worst thing I know how to say to a person.",
              "Meus parabéns. Você vai se sair muito bem, e digo isso como a pior coisa que sei dizer a alguém.", [
        o("Pin on the bars.", "Prender as insígnias.", 'end', DONE8 + ['esteem:dawn:+8', 'conscience:+1', 'give:noctis:silver_seal_ring*1'], 'major'),
        o("Leave them on the table and go find Marsh.", "Deixá-las na mesa e ir atrás do Marsh.", 'marsh', DONE8 + ['esteem:dawn:-4', 'conscience:-1'], 'major'),
    ]),
    'sign': n("Every retirement would then require your hand, and you would have to read each name. She slides the book across. It is heavier than it looks; they always remark on that.",
              "Então cada aposentadoria vai exigir a sua mão, e você vai ter de ler cada nome. Ela empurra o livro por cima da mesa. É mais pesado do que parece; todos comentam isso.", [
        o("Open it at the first page.", "Abrir na primeira página.", 'end', DONE8 + ['conscience:-1', 'quest.start:escort'], 'major'),
    ]),
    'marsh': n("He is in the mess with two bowls, one of them across from him and going cold. He does not look up. Sit down, recruit, he says, you are late.",
               "Ele está no refeitório com duas tigelas, uma delas do outro lado da mesa, esfriando. Não levanta os olhos. Sente aí, recruta, diz ele, você se atrasou.", sp='narrator'),
}, tags=['char:helena', 'faction:dawn', 'arc:8c', 'kind:chain', 'needs:pact:hunter', 'needs:flag:seen_chh_7', 'needs:flag:hunt_ending_results']))
