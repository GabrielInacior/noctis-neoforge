"""Nemesis scenes in the voice of the hunter Orders: meet, taunt, beg, defect, captive."""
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
    'nem_order_named': 'The player gave their own name to an Order Nemesis, to be written in its book.',
    'nem_order_defied': 'The player refused to be written into an Order Nemesis\'s book.',
    'nem_order_spared': 'The player let a beaten Order Nemesis walk away.',
    'nem_order_finished': 'The player killed an Order Nemesis at its prayers.',
    'nem_order_letter': 'The player took a dying Order Nemesis\'s last letter to deliver.',
    'nem_order_turncoat': 'An Order Nemesis defected and serves the player.',
    'nem_order_absolved': 'The player sent a defecting Order Nemesis away from the war altogether.',
    'nem_order_thrall': 'A vampire player dominated a captive Order Nemesis into service.',
    'nem_order_ransomed': 'The player sold a captive Order Nemesis back to its Order.',
    'nem_order_broken': 'A werewolf player broke a captive Order Nemesis.',
    'nem_order_converted': 'A hunter player won a captive Order Nemesis over to their own banner.',
    'spared_nemesis': 'The player has spared a Nemesis at least once.',
}
RIPPLES = {}
RUMOURS = {}
K = ['kind:nemesis', 'tone:order', 'needs:nemesis:exists']

# ------------------------------------------------------------------ meet
SCENES.append(S('nem_meet_order', 'nemesis', {
    'start': n("{nemesis}, {rank}. I keep a book of everything I am sent to kill, with the date and whether it had a name, because afterwards nobody else remembers. Would you like to give me yours, spelled correctly?",
               "{nemesis}, {rank}. Mantenho um livro com tudo o que me mandam matar, com a data e se tinha nome, porque depois ninguém mais se lembra. Quer me dar o seu, com a grafia certa?", [
        o("{player}. Take care with it.", "{player}. Escreva com cuidado.", 'named', ['flag:nem_order_named']),
        o("You will not need the page.", "Você não vai precisar da página.", 'defied', ['flag:nem_order_defied', 'grudge:+1'], 'major'),
        g("[Devout] Which saint do you tell about them, at night?", "[Devoção] A que santo você conta sobre eles, de noite?", 'saint', 'trait:devout', "[Devout] this one does not pray", "[Devoção] este não reza"),
        g("[Known] Your book is missing a page. I know which.", "[Conhecido] Falta uma página no seu livro. Eu sei qual.", 'page', 'knowledge:nemesis>=2', "[Known] you do not know this one well enough", "[Conhecido] você não conhece este o bastante"),
    ]),
    'named': n("Thank you; most scream it, and then one is guessing at the vowels. There. I shall try to make it brief, and I ask the same courtesy if the pen changes hands.",
               "Obrigado; a maioria grita, e aí a gente fica adivinhando as vogais. Pronto. Vou tentar ser breve, e peço a mesma cortesia se a pena mudar de mão.", [
        o("You will have it.", "Terá.", 'end', ['esteem:+2', 'conscience:-1'], 'major'),
        o("I promise you nothing.", "Não prometo nada.", 'end', ['grudge:+1', 'conscience:+1'], 'major'),
    ]),
    'defied': n("They all say that on the left-hand pages. I will write unknown, then, and {faction} will pay me the same, and somewhere a person who waits up for you will never be told.",
                "Todos dizem isso nas páginas da esquerda. Vou escrever desconhecido, então, e {faction} me paga igual, e em algum lugar alguém que fica acordado esperando você nunca vai ser avisado."),
    'saint': n("{nemesis} touches the knot at the collar. Saint Odran, who was wrong about a great many people and is therefore easy to talk to. I will mention you tonight, whichever way this goes.",
               "{nemesis} toca o nó no colarinho. São Odran, que se enganou a respeito de muita gente e por isso é fácil de conversar. Vou falar de você hoje à noite, termine isto como terminar.", [
        o("Mention us both.", "Fale de nós dois.", 'end', ['esteem:+3', 'conscience:-1']),
        o("Tell him to expect you.", "Avise que você está a caminho.", 'defied', ['grudge:+2']),
    ], sp='narrator'),
    'page': n("The book closes on a thumb. Two hundred and fourteen, {nemesis} says. I cut it out myself, and I would be interested to learn who else is alive that knows why.",
              "O livro se fecha sobre um polegar. Duzentos e catorze, diz {nemesis}. Fui eu que cortei, e eu teria interesse em saber quem mais está vivo sabendo o motivo.", [
        o("Nobody, if we come to terms.", "Ninguém, se nos entendermos.", 'end', ['rumour:nemesis_secrets', 'grudge:-1', 'conscience:+2']),
        o("Everybody, by Sunday.", "Todo mundo, até domingo.", 'defied', ['rumour:nemesis_secrets', 'grudge:+3']),
    ], sp='narrator'),
}, tags=K + ['trigger:nemesis_meet']))

# ------------------------------------------------------------------ taunt
SCENES.append(S('nem_taunt_order', 'nemesis', {
    'start': n("This is administratively very awkward. I have you here in ink, deceased, countersigned, and a bounty drawn and partly spent on a roof for my mother. Would you have any objection to being dead again?",
               "Isto é administrativamente muito constrangedor. Tenho você aqui a tinta, falecido, com contrassinatura, e uma recompensa sacada e em parte gasta no telhado da minha mãe. Você teria alguma objeção a morrer de novo?", [
        o("Some.", "Alguma.", 'some'),
        o("How is the roof?", "E como ficou o telhado?", 'roof'),
        g("[Venal] How much for you to have never seen me?", "[Venal] Quanto custa você nunca ter me visto?", 'venal', 'trait:venal', "[Venal] this one cannot be bought", "[Venal] este não se compra"),
        g("[Zealot] Your God let me get up. Think about that.", "[Fanatismo] O seu Deus me deixou levantar. Pense nisso.", 'zealot', 'trait:zealot', "[Zealot] this one would only shrug", "[Fanatismo] este só daria de ombros"),
    ]),
    'some': n("Noted. {nemesis} actually notes it, in the margin, with a small tidy asterisk. You reached for your left side last time, when you were frightened; I mention it in fairness, as I intend to use it.",
              "Anotado. {nemesis} anota de fato, na margem, com um asterisquinho caprichado. Da última vez você levou a mão ao lado esquerdo quando teve medo; menciono por lealdade, já que pretendo usar.", [
        o("Then use it.", "Então use.", 'fight', ['grudge:+2']),
        o("Three nights. I will be harder to file.", "Três noites. Vou dar mais trabalho para arquivar.", 'later', ['ripple:3d:nemesis_returns']),
    ]),
    'roof': n("The question seems to do more damage than a blade would. Slate, {nemesis} says eventually, it is very good slate, she sends her regards to whoever paid for it. She does not know it was you.",
              "A pergunta parece fazer mais estrago do que uma lâmina faria. Ardósia, diz {nemesis} por fim, uma ardósia muito boa, ela manda lembranças a quem pagou. Ela não sabe que foi você.", [
        o("I am glad she is dry.", "Fico contente que ela esteja no seco.", 'later', ['conscience:-2', 'grudge:-1', 'ripple:6d:nemesis_returns']),
        o("I want it back, slate by slate.", "Quero de volta, telha por telha.", 'fight', ['conscience:+2', 'grudge:+2']),
    ]),
    'venal': n("Well, now. A figure is named, with a supplement for perjury and a smaller one for wear on the conscience. It is depressingly reasonable.",
               "Bom, veja bem. Sai um valor, com um adicional por perjúrio e outro menor por desgaste de consciência. É deprimente de tão razoável.", [
        o("Pay it.", "Pagar.", 'end', ['take:minecraft:emerald*16', 'grudge:-2', 'rumour:nemesis_secrets']),
        o("I wanted only to hear the price.", "Eu só queria ouvir o preço.", 'fight', ['rumour:nemesis_secrets', 'grudge:+2']),
    ], sp='narrator'),
    'zealot': n("Then you were raised for me to put down a second time, so that my faith might have exercise! {nemesis} is shining with it. It is impossible to insult anybody who has just been handed a miracle and a torch.",
                "Então você ressuscitou para eu derrubar uma segunda vez, para que a minha fé faça exercício! {nemesis} chega a brilhar. Não se ofende alguém que acabou de ganhar um milagre e uma tocha.", [
        o("Come and exercise.", "Venha se exercitar.", 'fight', ['conscience:+1', 'grudge:+3']),
    ], sp='narrator'),
    'fight': n("Very good. I shall amend the existing entry rather than open a new one; paper is dear.",
               "Muito bem. Vou retificar o lançamento existente em vez de abrir outro; o papel está caro."),
    'later': n("Then I did not see you, the light was poor and I have a cold. Three nights or so. Do try to look dead from a distance.",
               "Então não vi você, a luz estava ruim e eu ando resfriado. Umas três noites. Faça o favor de parecer morto de longe."),
}, tags=K + ['trigger:nemesis_taunt']))

# ------------------------------------------------------------------ beg
SCENES.append(S('nem_beg_order', 'nemesis', {
    'start': n("I will not beg for my life; we are drilled out of it in the first winter. I am asking for two minutes, which is a different petition, to say my prayers in the right order.",
               "Não vou suplicar pela minha vida; tiram isso de nós no primeiro inverno. Estou pedindo dois minutos, que é outra petição, para dizer as minhas orações na ordem certa.", [
        o("Take them.", "São seus.", 'pray'),
        o("You may have the rest of your life. Go.", "Fique com o resto da vida. Vá.", 'go', ['flag:nem_order_spared', 'flag:spared_nemesis', 'conscience:-3', 'ripple:6d:nemesis_returns'], 'major'),
        o("Did you give two minutes to any of mine?", "Você deu dois minutos a algum dos meus?", 'mine'),
        g("[Unyielding] You would get up again if I left you an arm.", "[Inflexível] Você levantaria de novo se eu lhe deixasse um braço.", 'unyield', 'trait:unyielding', "[Unyielding] this one knows when it is over", "[Inflexível] este sabe quando acabou"),
    ]),
    'pray': n("The prayers turn out to be a list. Names from the left-hand pages, one after another, each with may they not be angry, and it runs well past two minutes and {nemesis} begins to hurry, afraid of not reaching the end.",
              "As orações são uma lista. Os nomes das páginas da esquerda, um depois do outro, cada um com que não nos guarde raiva, e passa muito dos dois minutos, e {nemesis} começa a se apressar, com medo de não chegar ao fim.", [
        o("Wait until the last name. Then strike.", "Esperar o último nome. Depois golpear.", 'finish', ['flag:nem_order_finished', 'conscience:+1', 'esteem:+2'], 'major'),
        o("Leave while the list is still going.", "Ir embora com a lista ainda correndo.", 'go', ['flag:nem_order_spared', 'flag:spared_nemesis', 'conscience:-4', 'ripple:6d:nemesis_returns'], 'major'),
        o("Do not wait.", "Não esperar.", 'finish', ['flag:nem_order_finished', 'conscience:+5', 'grudge:+3'], 'major'),
    ], sp='narrator'),
    'mine': n("No. {nemesis} does not look away to say it. No, I never did, and I have no argument to offer you at all, which is why I asked for time and not for justice.",
              "Não. {nemesis} não desvia os olhos para dizer. Não, nunca dei, e não tenho argumento nenhum para lhe oferecer, e é por isso que pedi tempo e não justiça.", [
        o("Then take what you never gave.", "Então tome o que você nunca deu.", 'pray', ['conscience:-1']),
        o("Then I will not either.", "Então também não dou.", 'finish', ['flag:nem_order_finished', 'conscience:+4'], 'major'),
        o("There is a letter in your coat.", "Tem uma carta no seu casaco.", 'letter'),
    ]),
    'letter': n("To a child at the Order school. It says I am delayed; I wrote it years ago and only ever change the season. If somebody could put in that it is spring.",
                "Para uma criança na escola da Ordem. Diz que me atrasei; escrevi faz anos e só vou trocando a estação. Se alguém pudesse pôr ali que é primavera.", [
        o("Deliver it yourself. Get up.", "Entregue você. Levante.", 'go', ['flag:nem_order_spared', 'flag:spared_nemesis', 'conscience:-4', 'rumour:nemesis_secrets'], 'major'),
        o("I will write in the spring.", "Eu ponho a primavera.", 'finish', ['flag:nem_order_finished', 'flag:nem_order_letter', 'quest.start:funeral', 'conscience:-1'], 'major'),
    ]),
    'unyield': n("Yes. {nemesis} is already trying, one knee under, sliding in the wet, getting it under again. I am sorry, it says, I truly am, I do not know how to stop.",
                 "Levantaria. {nemesis} já está tentando, um joelho por baixo, escorregando no molhado, pondo o joelho de novo. Me desculpe, diz, de verdade, eu não sei como se para.", [
        o("Then I will stop you.", "Então eu paro você.", 'finish', ['flag:nem_order_finished', 'conscience:+2'], 'major'),
        o("Sit down. It is over. Nobody is grading you.", "Sente. Acabou. Ninguém está dando nota.", 'go', ['flag:nem_order_spared', 'flag:spared_nemesis', 'conscience:-3', 'ripple:10d:nemesis_returns'], 'major'),
    ], sp='narrator'),
    'go': n("This will have to go in the book, and I have no column for it. {nemesis} stands a long moment with the pen out, and at last rules a new one down the middle of the page.",
            "Isto vai ter de entrar no livro, e não tenho coluna para isso. {nemesis} fica um bom tempo de pena na mão, e por fim risca uma coluna nova no meio da página.", sp='narrator'),
    'finish': n("Afterwards the book has fallen open beside the body. The last line on the page is today's date and your description, written this morning, with the space for the outcome left blank.",
                "Depois, o livro ficou aberto ao lado do corpo. A última linha da página é a data de hoje e a sua descrição, escritas esta manhã, com o espaço do desfecho em branco.", sp='narrator'),
}, tags=K + ['trigger:nemesis_downed']))

# ------------------------------------------------------------------ defect
SCENES.append(S('nem_defect_order', 'nemesis', {
    'start': n("They have convened a tribunal to establish why I keep surviving you. I have sat on those tribunals and I know the finding, because I used to write it up the night before.",
               "Convocaram um tribunal para apurar por que eu insisto em sobreviver a você. Já fui juiz nesses tribunais e conheço a sentença, porque eu costumava redigi-la na véspera.", [
        o("Then come over to me.", "Então passe para o meu lado.", 'over'),
        o("Then stop. Leave the war altogether.", "Então pare. Largue a guerra de vez.", 'leave'),
        g("[Oath-sworn] You took vows. What becomes of them?", "[Jurado] Você fez votos. O que é feito deles?", 'vows', 'trait:oathsworn', "[Oath-sworn] this one swore nothing binding", "[Jurado] este não jurou nada que prenda"),
        g("[Trust] Why should I believe one word?", "[Confiança] Por que eu acreditaria numa palavra?", 'proof', 'esteem>=20', "[Esteem 20] they must believe you would listen", "[Estima 20] ele precisa acreditar que você ouviria"),
    ]),
    'vows': n("I swore to stand between the dark and the sleeping. I have read it over every night for a month, looking for the clause that says by order of {faction}, and it is not in there.",
              "Jurei me pôr entre o escuro e os que dormem. Reli toda noite, por um mês, procurando a cláusula que diz por ordem de {faction}, e ela não está lá.", [
        o("Then keep them, with me.", "Então cumpra-os, comigo.", 'over'),
        o("Then keep them far from me.", "Então cumpra-os longe de mim.", 'leave'),
    ]),
    'proof': n("You should not. So here is something I cannot take back afterwards: the powder stores of {faction} are under the infirmary, deliberately, so that nobody will ever dare to fire them. Now I am hanged whatever you decide.",
               "Não deveria. Por isso aqui vai uma coisa que eu não posso desdizer depois: a pólvora de {faction} fica debaixo da enfermaria, de propósito, para que ninguém jamais ouse atear fogo. Agora me enforcam, decida você o que decidir.", [
        o("That will do. Come over.", "Isso basta. Venha.", 'over', ['rumour:nemesis_secrets', 'esteem:+2']),
        o("Then run, and do not stop.", "Então corra, e não pare.", 'leave', ['rumour:nemesis_secrets', 'conscience:-1']),
    ]),
    'over': n("On one condition, which I know I am in no position to set: I will give you officers, routes and ciphers, and I will not give you a single initiate. They are children in big coats.",
              "Com uma condição, que sei que não estou em posição de impor: entrego oficiais, rotas e cifras, e não entrego um único noviço. São crianças de casaco grande.", [
        o("Keep your children. Welcome.", "Fique com as suas crianças. Bem-vindo.", 'sworn', ['flag:nem_order_turncoat', 'conscience:-3', 'quest.start:hunt'], 'major'),
        o("Everything, or nothing.", "Tudo, ou nada.", 'all', ['flag:nem_order_turncoat', 'conscience:+4', 'rumour:nemesis_secrets', 'ripple:8d:nemesis_returns'], 'major'),
    ]),
    'sworn': n("{nemesis} unpins the badge and, having nowhere sensible to put it, holds it out to you. After a moment of nobody taking it, puts it in a pocket. Old habits are heavy.",
               "{nemesis} desprende a insígnia e, sem ter onde pôr, estende-a a você. Passado um momento sem que ninguém a pegue, guarda-a no bolso. Hábito velho pesa.", sp='narrator'),
    'all': n("Then everything. {nemesis} dictates for three hours in a voice with no weather in it at all, and at the end asks you, very politely, to be out of the room for a while.",
             "Então tudo. {nemesis} dita por três horas, numa voz sem clima nenhum, e no fim pede a você, com toda a educação, que saia da sala por um tempo.", sp='narrator'),
    'leave': n("Leave. I had not costed that. {nemesis} appears to be trying to imagine a morning with nothing in it to kill. Is it true that people keep bees?",
               "Largar. Essa hipótese eu não tinha orçado. {nemesis} parece tentar imaginar uma manhã sem nada para matar dentro. É verdade que tem gente que cria abelha?", [
        o("It is true. Go and keep bees.", "É verdade. Vá criar abelha.", 'end', ['flag:nem_order_absolved', 'conscience:-4', 'give:minecraft:honeycomb*3'], 'major'),
        o("Not people like us.", "Gente como nós, não.", 'over', ['conscience:+1']),
    ], sp='narrator'),
}, tags=K + ['trigger:nemesis_defect']))

# ------------------------------------------------------------------ captive
SCENES.append(S('nem_captive_order', 'nemesis', {
    'start': n("{nemesis}, {rank}, of {faction}. That is the whole of what I am permitted to say, and we are trained to repeat it for eleven days. I thought you might like to know the length of the programme.",
               "{nemesis}, {rank}, de {faction}. É tudo o que me é permitido dizer, e somos treinados para repetir por onze dias. Achei que você gostaria de saber a duração do programa.", [
        o("I will save us both the time. Ransom.", "Vou poupar o tempo de nós dois. Resgate.", 'ransom'),
        g("[Dominate] You were never ordered not to agree with me.", "[Dominar] Ninguém proibiu você de concordar comigo.", 'dominate', 'art:dominate', "[Dominate] only one who holds the art may try", "[Dominar] só quem tem a arte pode tentar"),
        g("[Break] Eleven days. I have the patience of a winter.", "[Quebrar] Onze dias. Tenho a paciência de um inverno.", 'break', 'pact:werewolf', "[Break] that is the way of the Packs", "[Quebrar] isso é coisa das Matilhas"),
        g("[Convert] Let me tell you who signed for your last mission.", "[Converter] Deixe eu lhe contar quem assinou a sua última missão.", 'convert', 'pact:hunter', "[Convert] that is the way of the Orders", "[Converter] isso é coisa das Ordens"),
    ]),
    'ransom': n("They will pay for me and then charge me for it, out of wages, over fourteen years. I should be obliged if you asked for a modest sum.",
                "Vão pagar por mim e depois me cobrar, descontado do soldo, ao longo de catorze anos. Eu agradeceria se você pedisse uma quantia modesta.", [
        o("A modest sum, then.", "Uma quantia modesta, então.", 'modest', ['flag:nem_order_ransomed', 'give:noctis:silver_ingot*5', 'grudge:-3', 'conscience:-2', 'ripple:7d:nemesis_returns'], 'major'),
        o("Make it twenty-eight years.", "Que sejam vinte e oito anos.", 'dear', ['flag:nem_order_ransomed', 'give:noctis:silver_ingot*14', 'conscience:+3', 'rumour:nemesis_secrets'], 'major'),
    ]),
    'modest': n("Decent of you. {nemesis} hesitates at the door with the guard already pulling. The north culvert floods on new moons; I would not sleep near it, if I were anybody, which I am not saying.",
                "É decente da sua parte. {nemesis} hesita à porta, com o guarda já puxando. A galeria norte alaga na lua nova; eu não dormiria perto dela, se eu fosse alguém, e não estou dizendo nada.", sp='narrator'),
    'dear': n("Twenty-eight. {nemesis} does the sum, silently, against the ages of certain children, and you watch the answer arrive.",
              "Vinte e oito. {nemesis} faz a conta em silêncio, contra a idade de certas crianças, e você vê o resultado chegar.", sp='narrator'),
    'dominate': n("The catechism comes first, name and rank, name and rank, held up against you like a door. Then, under it and in the same steady voice: name, rank, please, name, rank, somebody please.",
                  "Primeiro vem o catecismo, nome e posto, nome e posto, escorado contra você feito uma porta. Depois, por baixo dele e na mesma voz firme: nome, posto, por favor, nome, posto, alguém, por favor.", [
        o("Push until the door goes.", "Empurrar até a porta ceder.", 'thrall', ['flag:nem_order_thrall', 'conscience:+5', 'rumour:nemesis_secrets'], 'defining',
          ("You will break a disciplined mind that is asking for help, and keep it as your servant. This cannot be undone.", "Você vai quebrar uma mente disciplinada que está pedindo socorro, e ficar com ela como serva. Isso não pode ser desfeito.")),
        o("Stop. Sell them home.", "Parar. Vender de volta.", 'ransom', ['conscience:-2']),
    ], sp='narrator'),
    'thrall': n("{nemesis}, {rank}, of nowhere. That is the whole of what I am permitted to say, and you are the one who does the permitting now.",
                "{nemesis}, {rank}, de parte alguma. É tudo o que me é permitido dizer, e agora quem permite é você."),
    'break': n("It takes six. On the seventh morning you come in and the answer to good morning is a complete list of the watchposts on the eastern road, offered eagerly, with their reliefs, in case that is what you wanted.",
               "Leva seis. Na sétima manhã você entra e a resposta ao bom-dia é a lista completa dos postos de guarda da estrada leste, oferecida às pressas, com os turnos, caso fosse isso o que você queria.", [
        o("That is what I wanted.", "Era isso o que eu queria.", 'end', ['flag:nem_order_broken', 'conscience:+4', 'rumour:nemesis_secrets', 'quest.start:hunt'], 'major'),
        o("Stop talking. You are going home.", "Pare de falar. Você vai para casa.", 'ransom', ['conscience:-1']),
    ], sp='narrator'),
    'convert': n("The reconnaissance said nine and there were forty. Whoever signed it knew, and you have the paper, and {nemesis} reads the signature three times and then asks, in an ordinary voice, whether your side feeds its people.",
                 "O reconhecimento dizia nove, e eram quarenta. Quem assinou sabia, e você tem o papel, e {nemesis} lê a assinatura três vezes e depois pergunta, numa voz comum, se o seu lado dá de comer à gente dele.", [
        o("It does. Come and eat.", "Dá. Venha comer.", 'end', ['flag:nem_order_converted', 'conscience:-2', 'esteem:+4'], 'major'),
        o("It does, once you have brought me the signer.", "Dá, depois que você me trouxer quem assinou.", 'end', ['flag:nem_order_converted', 'conscience:+2', 'quest.start:bounty'], 'major'),
    ], sp='narrator'),
}, tags=K + ['trigger:nemesis_captive']))
