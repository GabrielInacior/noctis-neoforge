"""Nemesis scenes in the voice of the vampire Houses: meet, taunt, beg, defect, captive."""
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
CAST = {}
FLAGS = {
    'nem_house_courted': 'The player accepted a House Nemesis\'s invitation to be enemies on formal terms.',
    'nem_house_insulted': 'The player insulted a House Nemesis at their first meeting.',
    'nem_house_spared': 'The player let a beaten House Nemesis walk away.',
    'nem_house_finished': 'The player killed a House Nemesis while it was asking for its life.',
    'nem_house_patron': 'A House Nemesis defected and now informs for the player.',
    'nem_house_returned': 'The player sent a defecting House Nemesis back to its court as a double agent.',
    'nem_house_thrall': 'The player dominated a captive House Nemesis into service.',
    'nem_house_ransomed': 'The player sold a captive House Nemesis back to its House.',
    'nem_house_broken': 'A werewolf player broke a captive House Nemesis.',
    'nem_house_converted': 'A hunter player turned a captive House Nemesis into an agent of the Order.',
    'spared_nemesis': 'The player has spared a Nemesis at least once.',
}
RIPPLES = {}
RUMOURS = {}
K = ['kind:nemesis', 'tone:house', 'needs:nemesis:exists']

# ------------------------------------------------------------------ meet
SCENES.append(S('nem_meet_house', 'nemesis', {
    'start': n("So you are the noise I have been hearing about. {nemesis}, {rank}, at your service in every sense but the useful one. I came to look at you first; I find it rude to murder a stranger.",
               "Então você é o barulho de que tanto me falam. {nemesis}, {rank}, a seu serviço em todos os sentidos menos o útil. Vim olhar para você antes; acho uma grosseria assassinar quem não me foi apresentado.", [
        o("Then consider us introduced.", "Então considere-nos apresentados.", 'terms'),
        o("Look quickly. You have seconds.", "Olhe depressa. Você tem segundos.", 'insult', ['flag:nem_house_insulted', 'grudge:+1'], 'major'),
        g("[Known] I know what you are before you say it.", "[Conhecido] Sei o que você é antes que diga.", 'known', 'knowledge:nemesis>=2', "[Known] learn more about this one first", "[Conhecido] descubra mais sobre este antes"),
        g("[Proud] Say your name again. I did not trouble to hear it.", "[Orgulho] Repita o nome. Não me dei ao trabalho de ouvir.", 'proud', 'trait:proud', "[Proud] this one is not so easily stung", "[Orgulho] este não se ofende tão fácil"),
    ]),
    'terms': n("How civil. Then I propose terms: no poison, no children, no fighting in churches, which bores me, and whichever of us survives the other attends the funeral. Have you a black coat?",
               "Que civilizado. Então proponho os termos: nada de veneno, nada de crianças, nada de duelo em igreja, que me aborrece, e quem sobreviver ao outro comparece ao enterro. Você tem um casaco preto?", [
        o("I will buy one for yours.", "Vou comprar um para o seu.", 'done', ['flag:nem_house_courted', 'esteem:+2'], 'major'),
        o("I make no terms with leeches.", "Não faço acordo com sanguessuga.", 'insult', ['flag:nem_house_insulted', 'grudge:+2'], 'major'),
    ]),
    'known': n("Somebody has been talking. {nemesis} goes very still, the way a cat does when the furniture speaks. I shall have to find out who, and it will take me several pleasant evenings.",
               "Alguém andou falando. {nemesis} fica de uma imobilidade de gato que ouviu o móvel falar. Vou ter de descobrir quem foi, e isso vai me tomar várias noites agradáveis.", [
        o("Start with your own court.", "Comece pela sua própria corte.", 'done', ['rumour:nemesis_secrets', 'conscience:+1']),
        o("I learned it by watching you.", "Aprendi olhando para você.", 'done', ['esteem:+1']),
    ], sp='narrator'),
    'proud': n("The candle nearest you goes out, and then the one behind it, and the one behind that. My NAME, says {nemesis}, very quietly, is {nemesis}, and you will be able to spell it in your own blood.",
               "A vela mais próxima de você se apaga, depois a de trás, depois a de trás dessa. O meu NOME, diz {nemesis}, baixíssimo, é {nemesis}, e você vai aprender a escrevê-lo com o próprio sangue.", [
        o("Touchy.", "Que sensível.", 'insult', ['flag:nem_house_insulted', 'grudge:+2']),
    ]),
    'insult': n("Oh, good. I was so afraid you would be charming and I should have to feel something afterwards. Until we meet again, then, which will be once.",
                "Ah, ótimo. Eu tinha tanto medo de que você fosse encantador e eu precisasse sentir alguma coisa depois. Até o nosso próximo encontro, então, que vai ser um só."),
    'done': n("Until the funeral. Do dress warmly; the graveyards of {faction} are draughty, and I should hate you to catch cold before I can kill you.",
              "Até o enterro. Agasalhe-se; os cemitérios de {faction} têm uma corrente de ar terrível, e eu detestaria que você se resfriasse antes que eu pudesse matar você."),
}, tags=K + ['trigger:nemesis_meet']))

# ------------------------------------------------------------------ taunt
SCENES.append(S('nem_taunt_house', 'nemesis', {
    'start': n("You look well, for someone I have already killed. I kept the glove I was wearing that night, you know; I have never been able to get you out of the kid leather.",
               "Você está com ótima aparência, para alguém que eu já matei. Guardei a luva que eu usava naquela noite, sabe; nunca consegui tirar você da pelica.", [
        o("I have come back for the glove.", "Voltei para buscar a luva.", 'glove'),
        o("And I will keep coming back.", "E vou continuar voltando.", 'back'),
        g("[Glutton] You talk the way you feed. Too long, and alone.", "[Gula] Você fala do jeito que se alimenta. Demais, e só.", 'glutton', 'trait:gluttonous', "[Glutton] that barb would miss this one", "[Gula] essa farpa não acertaria este"),
        g("[Known] You favour your left side when you are pleased.", "[Conhecido] Você descuida do lado esquerdo quando está contente.", 'left', 'knowledge:nemesis>=2', "[Known] you have not studied this one enough", "[Conhecido] você ainda não estudou este o bastante"),
    ]),
    'glove': n("Then come and take it, darling. You reached for me, last time, right at the end, the way they do. Would you like to know what you said?",
               "Então venha pegar, meu bem. Você estendeu a mão para mim da última vez, bem no fim, como todos fazem. Quer saber o que você disse?", [
        o("Tell me.", "Diga.", 'said'),
        o("No.", "Não.", 'back'),
    ]),
    'said': n("You said wait. Nothing more distinguished than that; a whole life, and the closing line was wait. I have thought of it at parties and had to leave the room.",
              "Você disse espera. Nada mais ilustre do que isso; uma vida inteira, e a última fala foi espera. Já me lembrei disso em festas e precisei sair da sala.", [
        o("You have waited long enough.", "Já esperou bastante.", 'back', ['grudge:+2']),
        o("Then it troubled you.", "Então aquilo mexeu com você.", 'troubled', ['conscience:-1']),
    ]),
    'troubled': n("For a moment there is nothing at all on that face, which is how you can tell it is a face. It amused me, says {nemesis}, a fraction late.",
                  "Por um momento não há absolutamente nada naquele rosto, e é assim que se percebe que é um rosto. Achei graça, diz {nemesis}, uma fração de segundo atrasado.", [
        o("Of course it did.", "Claro que achou.", 'back', ['rumour:nemesis_secrets']),
    ], sp='narrator'),
    'glutton': n("That lands. {nemesis} wipes a mouth that was already clean. I shall take you slowly this time, over several sittings, and there will be nobody at all to talk to.",
                 "Essa acerta. {nemesis} limpa uma boca que já estava limpa. Desta vez vou consumir você devagar, em várias sessões, e não vai haver ninguém com quem conversar.", [
        o("Set a place for me, then.", "Então ponha um lugar à mesa para mim.", 'fight', ['grudge:+2']),
    ], sp='narrator'),
    'left': n("The shoulder comes round a half inch before pride can stop it. How tiresome, {nemesis} says, to be read. I shall have to take up being unhappy.",
              "O ombro se vira um dedo antes que o orgulho consiga impedir. Que maçada, diz {nemesis}, ser lido. Vou ter de passar a ser infeliz.", [
        o("I can help with that.", "Nisso eu posso ajudar.", 'fight', ['esteem:+2', 'conscience:+1']),
    ], sp='narrator'),
    'back': n("I rather hope so. Do you know how few things recur, at my age, that one can look forward to? Christmas has become unbearable, and you have not.",
              "Espero que sim. Você faz ideia de quão poucas coisas se repetem, na minha idade, pelas quais valha esperar? O Natal se tornou insuportável, e você não.", [
        o("Then let us begin.", "Então vamos começar.", 'fight'),
        o("Not tonight. I choose the next one.", "Hoje não. O próximo quem escolhe sou eu.", 'later', ['ripple:3d:nemesis_returns']),
    ]),
    'fight': n("En garde, then, and do try to find better last words. I am collecting them.",
               "Em guarda, então, e veja se arranja últimas palavras melhores. Estou fazendo coleção."),
    'later': n("Withholding. I could grow to love you. Three nights, then, and I shall be unable to concentrate on anything.",
               "Que crueldade, me fazer esperar. Eu poderia vir a amar você. Três noites, então, e não vou conseguir me concentrar em nada."),
}, tags=K + ['trigger:nemesis_taunt']))

# ------------------------------------------------------------------ beg
SCENES.append(S('nem_beg_house', 'nemesis', {
    'start': n("I find myself on the floor, which was not on the programme. There is a way one asks for this gracefully and I never learned it, having always been the one asked. Please.",
               "Encontro-me no chão, o que não constava do programa. Existe um jeito elegante de pedir isto, e eu nunca aprendi, porque sempre foi a mim que pediam. Por favor.", [
        o("Please what, {rank}?", "Por favor o quê, {rank}?", 'what'),
        o("Get up and go.", "Levante e vá.", 'go', ['flag:nem_house_spared', 'flag:spared_nemesis', 'conscience:-3', 'ripple:6d:nemesis_returns'], 'major'),
        o("How many asked you?", "Quantos pediram a você?", 'many'),
        g("[Coward] You will say anything at all, will you not?", "[Covardia] Você diria qualquer coisa, não é?", 'coward', 'trait:coward', "[Coward] this one does not break that way", "[Covardia] este não se quebra por aí"),
    ]),
    'what': n("Please do not put me in the sun. A stake, a blade, anything with an edge on it; I have watched the other thing done and it takes most of a morning, and they call for their mothers.",
              "Por favor, não me ponha no sol. Uma estaca, uma lâmina, qualquer coisa que tenha fio; já vi fazerem a outra coisa, leva quase a manhã inteira, e eles chamam pela mãe.", [
        o("The stake, then. Close your eyes.", "A estaca, então. Feche os olhos.", 'finish', ['flag:nem_house_finished', 'esteem:+2'], 'major'),
        o("Neither. Get out of my sight.", "Nem uma coisa nem outra. Suma da minha frente.", 'go', ['flag:nem_house_spared', 'flag:spared_nemesis', 'conscience:-3', 'ripple:6d:nemesis_returns'], 'major'),
        o("The sun.", "O sol.", 'sun', ['flag:nem_house_finished', 'conscience:+5', 'grudge:+4'], 'major'),
    ]),
    'many': n("Three hundred and six. I let four go, when I was young and it was spring, and I could give you all four names now and not one of the others. Make of that what you like.",
              "Trezentos e seis. Deixei quatro irem embora, quando eu era jovem e era primavera, e sei dizer agora o nome dos quatro e de nenhum dos outros. Tire disso o que quiser.", [
        o("Be the fifth, then.", "Então seja o quinto.", 'go', ['flag:nem_house_spared', 'flag:spared_nemesis', 'conscience:-4', 'rumour:nemesis_secrets', 'ripple:6d:nemesis_returns'], 'major'),
        o("I am not young, and it is not spring.", "Eu não sou jovem, e não é primavera.", 'finish', ['flag:nem_house_finished', 'conscience:+2'], 'major'),
    ]),
    'coward': n("Anything. Names, cellars, the Prince's daytime address, a lock of my hair. {nemesis} is talking faster than the wound is closing, and somewhere in the torrent is a door under a chandler's shop.",
                "Qualquer coisa. Nomes, adegas, o endereço diurno do Príncipe, uma mecha do meu cabelo. {nemesis} fala mais depressa do que a ferida fecha, e em algum ponto da enxurrada há uma porta debaixo de uma loja de velas.", [
        o("The door. Then crawl.", "A porta. Depois rasteje.", 'go', ['flag:nem_house_spared', 'flag:spared_nemesis', 'rumour:nemesis_secrets', 'quest.start:hunt', 'ripple:4d:nemesis_returns'], 'major'),
        o("Thank you. That will be all.", "Obrigado. É só isso.", 'finish', ['flag:nem_house_finished', 'rumour:nemesis_secrets', 'conscience:+3'], 'major'),
    ], sp='narrator'),
    'go': n("I shall repay this. I want you to understand that I do not know yet in which direction, and that the not knowing is the first interesting thing to happen to me in a century.",
            "Vou retribuir. Quero que você entenda que ainda não sei em qual sentido, e que não saber é a primeira coisa interessante que me acontece em um século."),
    'finish': n("{nemesis} straightens the lace at both cuffs, takes some care over the left, and then nods to you like someone who is ready to be photographed.",
                "{nemesis} ajeita a renda dos dois punhos, demora-se um pouco no esquerdo, e então faz que sim para você, como quem está pronto para o retrato.", sp='narrator'),
    'sun': n("You wait with it until dawn. It takes most of a morning. You had been told what they call for, and knowing beforehand turns out to be no help whatsoever.",
             "Você espera junto até amanhecer. Leva quase a manhã inteira. Tinham lhe dito por quem eles chamam, e saber de antemão não ajuda em absolutamente nada.", sp='narrator'),
}, tags=K + ['trigger:nemesis_downed']))

# ------------------------------------------------------------------ defect
SCENES.append(S('nem_defect_house', 'nemesis', {
    'start': n("I have come unarmed, which at my rank is a form of nudity. My House has decided that I am frightened of you, and a House does to the frightened what a kennel does to a lame hound. I should like to change employers.",
               "Vim sem armas, o que no meu grau é uma forma de nudez. A minha Casa decidiu que tenho medo de você, e uma Casa faz com quem tem medo o que um canil faz com um cão manco. Eu gostaria de mudar de patrão.", [
        o("And are you frightened of me?", "E você tem medo de mim?", 'afraid'),
        o("What do you bring?", "O que você traz?", 'bring'),
        o("Go back to them.", "Volte para eles.", 'back'),
        g("[Spymaster] You were their ears. Bring me the ledger of them.", "[Mestre espião] Você era o ouvido deles. Traga o livro de quem ouvia.", 'ledger', 'trait:spymaster', "[Spymaster] this one never held their secrets", "[Mestre espião] este nunca guardou os segredos deles"),
    ]),
    'afraid': n("Abjectly. It is the most invigorating sensation; I had forgotten one could have a pulse about something. I would prefer to be terrified at close range and on your side of the table.",
                "Abjetamente. É uma sensação revigorante; eu tinha esquecido que dava para ter pulso por causa de alguma coisa. Prefiro o meu pavor de perto, e do seu lado da mesa.", [
        o("Then tell me what you bring.", "Então diga o que traz.", 'bring'),
        o("Frightened things bite. No.", "Bicho com medo morde. Não.", 'back'),
    ]),
    'bring': n("Which nights the columns of {faction} march, who commands them and which of those commanders cannot abide the other. The third item is worth more than the first two, if you are the sort who reads.",
               "Em que noites marcham as colunas de {faction}, quem as comanda e quais desses comandantes não se suportam. O terceiro item vale mais do que os dois primeiros, se você for do tipo que lê.", [
        o("You have a patron. Do not make me regret it.", "Você tem um protetor. Não faça eu me arrepender.", 'patron', ['flag:nem_house_patron', 'rumour:nemesis_secrets', 'conscience:-1'], 'major'),
        o("Go home, and keep telling me from there.", "Volte para casa, e continue me contando de lá.", 'double', ['flag:nem_house_returned', 'conscience:+2'], 'major'),
        o("A traitor once is a traitor on credit. No.", "Quem traiu uma vez trai a prazo. Não.", 'back'),
    ]),
    'ledger': n("{nemesis} takes a small book from inside the coat and holds on to it for one second longer than is graceful. My mother is on page sixty. I should be grateful if page sixty were unlucky in the post.",
                "{nemesis} tira um caderninho de dentro do casaco e o segura um segundo a mais do que seria elegante. A minha mãe está na página sessenta. Eu agradeceria se a página sessenta se extraviasse no correio.", [
        o("Tear it out yourself. Keep her.", "Arranque você. Fique com ela.", 'patron', ['flag:nem_house_patron', 'rumour:nemesis_secrets', 'conscience:-3', 'esteem:+3'], 'major'),
        o("All the pages.", "Todas as páginas.", 'patron', ['flag:nem_house_patron', 'rumour:nemesis_secrets', 'quest.start:hunt', 'conscience:+3'], 'major'),
    ], sp='narrator'),
    'patron': n("Then I am yours until one of us becomes boring. You will find me punctual, venal and devoted, in that order, and the order may be improved by kindness.",
                "Então sou seu até que um de nós fique enfadonho. Você vai me achar pontual, venal e devotado, nessa ordem, e a ordem pode ser melhorada com gentileza."),
    'double': n("To sit at their table and smile, knowing. {nemesis} considers it with horror, and then with mounting professional delight. You have a filthy mind, and we shall get on.",
                "Sentar à mesa deles e sorrir, sabendo. {nemesis} considera a ideia com horror, e depois com um deleite profissional crescente. Você tem uma cabeça imunda, e vamos nos dar muito bem."),
    'back': n("Then I shall go back and be killed by people with worse manners than yours. Watch for me; I expect I shall return in a temper.",
              "Então volto, e serei morto por gente de piores modos do que os seus. Fique atento; imagino que eu retorne de péssimo humor.", [
        o("I will watch for you.", "Vou ficar atento.", 'end', ['ripple:8d:nemesis_returns']),
    ]),
}, tags=K + ['trigger:nemesis_defect']))

# ------------------------------------------------------------------ captive
SCENES.append(S('nem_captive_house', 'nemesis', {
    'start': n("Silver on both wrists and a view of the wall. I have been imprisoned by two kings and a convent, and I must tell you that the convent set the standard. What is the programme?",
               "Prata nos dois pulsos e vista para a parede. Já estive em poder de dois reis e de um convento, e devo dizer que o convento estabeleceu o padrão. Qual é o programa?", [
        o("Your House pays, and you go home.", "A sua Casa paga, e você volta para casa.", 'ransom'),
        g("[Dominate] Look at me. You will find that you agree.", "[Dominar] Olhe para mim. Você vai descobrir que concorda.", 'dominate', 'art:dominate', "[Dominate] only one who holds the art may try", "[Dominar] só quem tem a arte pode tentar"),
        g("[Break] You will learn to flinch when I stand up.", "[Quebrar] Você vai aprender a se encolher quando eu me levantar.", 'break', 'pact:werewolf', "[Break] that is the way of the Packs", "[Quebrar] isso é coisa das Matilhas"),
        g("[Convert] You will hunt your own, for the Order.", "[Converter] Você vai caçar os seus, para a Ordem.", 'convert', 'pact:hunter', "[Convert] that is the way of the Orders", "[Converter] isso é coisa das Ordens"),
    ]),
    'ransom': n("They will haggle. It is the one humiliation I had hoped to die without, to learn my market price. Would you at least open high?",
                "Vão pechinchar. É a única humilhação sem a qual eu esperava morrer: descobrir o meu preço de mercado. Você poderia ao menos começar alto?", [
        o("I will open insultingly high.", "Vou começar num valor ofensivo.", 'sold', ['flag:nem_house_ransomed', 'give:noctis:silver_ingot*12', 'grudge:-2', 'ripple:7d:nemesis_returns'], 'major'),
        o("I will take the first offer.", "Aceito a primeira oferta.", 'cheap', ['flag:nem_house_ransomed', 'give:noctis:silver_ingot*5', 'grudge:-3', 'rumour:nemesis_secrets'], 'major'),
    ]),
    'sold': n("Bless you. I shall walk home through the snow of {faction} a ruinously expensive person, and hate you with a whole and grateful heart.",
              "Deus lhe pague. Vou voltar para casa pela neve de {faction} na condição de pessoa ruinosamente cara, e vou odiar você de coração inteiro e agradecido."),
    'cheap': n("The first offer is a case of claret and a cousin's apology. {nemesis} reads the letter twice and, for the rest of the evening, is perfectly silent.",
               "A primeira oferta é uma caixa de vinho e um pedido de desculpas de um primo. {nemesis} lê a carta duas vezes e, pelo resto da noite, não diz uma palavra.", sp='narrator'),
    'dominate': n("It is like pressing a seal into wax that remembers other seals. You feel the resistance give, layer on layer, down to something at the bottom that is very young and asks you, quite distinctly, whether it has been bad.",
                  "É como calcar um sinete em cera que se lembra de outros sinetes. Você sente a resistência ceder, camada por camada, até uma coisa lá no fundo, muito jovem, que pergunta a você, com toda a clareza, se ela se comportou mal.", [
        o("Finish it. Serve me.", "Terminar. Sirva-me.", 'thrall', ['flag:nem_house_thrall', 'conscience:+5', 'rumour:nemesis_secrets'], 'defining',
          ("You will hollow out a mind and keep what is left as your servant. This cannot be undone.", "Você vai esvaziar uma mente e ficar com o que sobrar como servo. Isso não pode ser desfeito.")),
        o("Let go. I will take the money.", "Soltar. Fico com o dinheiro.", 'ransom', ['conscience:-2']),
    ], sp='narrator'),
    'thrall': n("Good evening, says {nemesis}, in a voice with all the furniture taken out of it. Is there something I can do that would please you?",
                "Boa noite, diz {nemesis}, numa voz de onde levaram todos os móveis. Há alguma coisa que eu possa fazer que seja do seu agrado?"),
    'break': n("It takes nine nights. On the tenth you stand up to reach for your cup, and a creature older than the town outside throws both arms over its head, and neither of you says anything about it.",
               "Leva nove noites. Na décima você se levanta para alcançar o copo, e uma criatura mais velha do que a cidade lá fora cobre a cabeça com os dois braços, e nenhum dos dois comenta.", [
        o("It will do. Unchain it.", "Está bom. Soltar as correntes.", 'end', ['flag:nem_house_broken', 'conscience:+4', 'esteem:+3'], 'major'),
        o("This is enough. Sell it home.", "Já basta. Vender de volta à Casa.", 'ransom', ['conscience:-1']),
    ], sp='narrator'),
    'convert': n("To hunt my own. My dear, I have wanted to hunt my own since the reign of a king you have never heard of. I assume there is a form to sign, and I assume I may choose whom we begin with.",
                 "Caçar os meus. Meu bem, quero caçar os meus desde o reinado de um rei de quem você nunca ouviu falar. Suponho que haja um formulário para assinar, e suponho que eu possa escolher por quem começamos.", [
        o("You may choose. Sign.", "Pode escolher. Assine.", 'end', ['flag:nem_house_converted', 'quest.start:hunt', 'rumour:nemesis_secrets'], 'major'),
        o("I choose. You sign.", "Escolho eu. Você assina.", 'end', ['flag:nem_house_converted', 'quest.start:hunt', 'conscience:+2', 'ripple:10d:nemesis_returns'], 'major'),
    ]),
}, tags=K + ['trigger:nemesis_captive']))
