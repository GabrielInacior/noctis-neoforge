"""The Penitent Order: Brother Gideon Kestrel, Confessor, who never throws anything away."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def o(en, pt, go, if_=(), do=(), weight='minor', why=None, confirm=None):
    return O(t(en, pt), go, if_=list(if_), do=list(do), weight=weight, show=why is not None, why=t(*why) if why else None, confirm=t(*confirm) if confirm else None)


def n(en, pt, opts=(), speaker=None):
    return N(t(en, pt), list(opts), end=not opts, speaker=speaker)


SCENES = []
CAST = {'gideon': ('Brother Gideon Kestrel, Confessor', 'penitent', 'gentle questions, go on, a very comfortable chair; he writes down every confession he hears in a locked book that the Inquisition wants')}
FLAGS = {
    'gideon_ink_seen': 'The player noticed fresh ink on the cuff of a confessor who is forbidden to write.',
    'gideon_carried': 'The player carried Gideon\'s locked book out of the monastery during the Inquisition\'s visit.',
    'gideon_burned': 'The player had Gideon burn his book of confessions.',
    'gideon_sold': 'The player gave the book of confessions to the Inquisition.',
    'gideon_player_holds': 'The player keeps the book of confessions for themselves.',
}
RIPPLES = {}
RUMOURS = {
    'confessions_book': ('There is a book in the salt with everything anybody ever whispered through that grille, dated, with remarks on the tone of voice.', 'Há um livro no sal com tudo o que alguém já cochichou por aquela grade, com data e anotações sobre o tom de voz.'),
    'player_cruel': ('There is one for whom killing is not enough; they break what is left afterwards.', 'Há alguém a quem matar não basta; depois ainda quebra o que sobrou.'),
    'player_mercy': ('There is one who kills the great ones and then stays to close their eyes.', 'Há alguém que mata os grandes e depois fica para lhes fechar os olhos.'),
    'player_feared': ('There is a name the young ones will not say after dark, in case its owner is counting.', 'Há um nome que os mais novos não dizem depois de escurecer, caso o dono esteja contando.'),
}

T1 = ['char:gideon', 'faction:penitent', 'kind:arc', 'needs:level>=55']

SCENES.append(S('gideon_1', 'gideon', {
    'start': n("Take the good chair, I find people lie less when their back is comfortable. There is no hurry and nothing you can say that has not been said in it already. Go on.",
               "Fique com a cadeira boa, acho que as pessoas mentem menos quando as costas estão confortáveis. Não há pressa, nem nada que você possa dizer que já não tenha sido dito aí. Prossiga.", [
        o("I have nothing to confess.", "Não tenho nada a confessar.", 'nothing'),
        o("I sleep very well, and that worries me.", "Durmo muito bem, e isso me preocupa.", 'sleep', do=['esteem:penitent:+3']),
        o("A confessor under vow not to write should wash his cuffs.", "Um confessor com voto de não escrever devia lavar os punhos da camisa.", 'ink', do=['flag:gideon_ink_seen']),
        o("[Ruthless] I would rather hear yours.", "[Implacável] Prefiro ouvir a sua.", 'yours', if_=['conscience>=3'], do=['esteem:penitent:-3', 'conscience:+1'], why=("[Ruthless] you have not yet the appetite for it", "[Implacável] você ainda não tem apetite para isso")),
    ]),
    'nothing': n("How restful. And when you say nothing, do you hear it in your own voice, or in somebody else's?",
                 "Que descanso. E quando você diz nada, ouve na sua voz ou na de outra pessoa?", [
        o("My own.", "Na minha.", 'own'),
        o("Somebody else's.", "Na de outra pessoa.", 'other', do=['conscience:-1']),
    ]),
    'own': n("Then I believe you, for today. The chair will keep.",
             "Então acredito em você, por hoje. A cadeira espera."),
    'other': n("Yes. When you know whose, come back and go on.",
               "Sim. Quando souber de quem, volte e prossiga."),
    'sleep': n("It should. But notice that you brought the worry here and left the sleep at home; we generally carry in whichever of the two we would like taken from us.",
               "Deve preocupar. Mas repare que você trouxe a preocupação e deixou o sono em casa; em geral trazemos aquele dos dois que gostaríamos que nos tirassem."),
    'ink': n("He turns the cuff under with one finger, not at all quickly. Lamp black, he says, I trim my own wicks. And what sort of person, do you suppose, reads a man's cuffs before his face?",
             "Ele vira o punho para dentro com um dedo, sem pressa nenhuma. Fuligem, diz, eu mesmo aparo os meus pavios. E que tipo de pessoa, você diria, lê os punhos de um homem antes do rosto?", [
        o("A careful one.", "Uma pessoa cuidadosa.", 'careful', do=['esteem:penitent:+4']),
        o("One who will be back.", "Uma que vai voltar.", 'careful', do=['grudge:+3']),
    ], speaker='narrator'),
    'careful': n("Those are my favourites. They take years, and the company is so good.",
                 "São os meus prediletos. Levam anos, e a companhia é tão boa."),
    'yours': n("I listen to murderers for a living and I have come to prefer them to their judges. There, that is one. You see how little it hurts; go on.",
               "Vivo de ouvir assassinos e passei a preferi-los aos juízes deles. Pronto, aí está uma. Viu como dói pouco; prossiga."),
}, tags=T1 + ['arc:1']))

SCENES.append(S('gideon_2', 'gideon', {
    'start': n("Two Inquisitors will dine here on Sunday and afterwards they will search my cell, with apologies. I have a parcel, about the weight of a psalter, which would benefit from a week's holiday. What do you suppose I am asking?",
               "Dois inquisidores jantam aqui no domingo e depois vão revistar a minha cela, pedindo desculpas. Tenho um embrulho, mais ou menos do peso de um saltério, a quem faria bem uma semana de férias. O que você acha que estou pedindo?", [
        o("To carry it, and not to open it.", "Que eu carregue, e não abra.", 'carry', do=['flag:gideon_carried', 'quest.start:relic', 'esteem:penitent:+6'], weight='major'),
        o("What is in it, Brother?", "O que tem dentro, irmão?", 'what'),
        o("[The infirmary] I know what becomes of people once their names are on a list.", "[A enfermaria] Sei o que acontece com as pessoas depois que o nome entra numa lista.", 'list', if_=['flag:bellamy_infirmary_truth'], why=("[The infirmary] you have never seen such a list used", "[A enfermaria] você nunca viu uma lista dessas em uso")),
        o("That you want a fool.", "Que você quer um bobo.", 'fool', do=['esteem:penitent:-4']),
    ]),
    'what': n("Other people. Go on, ask me the better question.",
              "Outras pessoas. Prossiga, faça a pergunta melhor.", [
        o("Are they safer with it gone?", "Elas ficam mais seguras sem ele aqui?", 'safer'),
        o("Are you?", "E você fica?", 'you', do=['conscience:-1']),
        o("I have no better question. Find another porter.", "Não tenho pergunta melhor. Arrume outro carregador.", 'fool'),
    ]),
    'list': n("Ah. You have read Bellamy Crowe's ledger, then, with its neat column for consent. So you understand why a man might keep a list in order that nobody else should have to make one.",
              "Ah. Então você leu o livro-caixa de Bellamy Crowe, com aquela coluna caprichada para o consentimento. Entende, portanto, por que alguém guardaria uma lista para que ninguém mais precisasse fazer uma.", [
        o("I understand it. I will carry yours.", "Entendo. Eu carrego a sua.", 'carry', do=['flag:gideon_carried', 'quest.start:relic', 'esteem:penitent:+8'], weight='major'),
        o("He said it was for their families. They always have a reason.", "Ele dizia que era pelas famílias. Sempre existe um motivo.", 'fool', do=['conscience:+1', 'rumour:confessions_book'], weight='major'),
    ]),
    'safer': n("This week, yes. In the long run nobody is safer for having spoken, and they all go on speaking, it is the most touching thing about them. Will you take it?",
               "Esta semana, sim. No fim das contas ninguém fica mais seguro por ter falado, e todos continuam falando, é o que têm de mais comovente. Você leva?", [
        o("I will take it.", "Levo.", 'carry', do=['flag:gideon_carried', 'quest.start:relic'], weight='major'),
        o("No.", "Não.", 'fool'),
    ]),
    'you': n("He laughs, surprised, and has to take off his spectacles. Nobody has asked me that in this room since I was ordained, he says, it is the wrong side of the grille.",
             "Ele ri, surpreso, e precisa tirar os óculos. Ninguém me pergunta isso nesta sala desde que me ordenei, diz, é o lado errado da grade.", [
        o("Give me the parcel.", "Me dê o embrulho.", 'carry', do=['flag:gideon_carried', 'quest.start:relic', 'esteem:penitent:+10'], weight='major'),
        o("Then think about the answer. Without me.", "Então pense na resposta. Sem mim.", 'fool'),
    ], speaker='narrator'),
    'carry': n("It has a lock and I have the key, so that if you are taken you can be truthful about your ignorance. Sleep with it under your head; it mutters less.",
               "Ele tem fechadura e a chave fica comigo, para que, se prenderem você, possa ser sincero na sua ignorância. Durma com ele debaixo da cabeça; resmunga menos."),
    'fool': n("Then we have discussed the weather. It was dry.",
              "Então conversamos sobre o tempo. Estava seco."),
}, tags=T1 + ['arc:2', 'needs:flag:seen_gideon_1']))

SCENES.append(S('gideon_3', 'gideon', {
    'start': n("You may as well open it. Twenty-nine years, every confession made in that chair, with the date and the name and whether they wept, yours among them, because I could not bear that the worst thing a person ever said should simply stop existing. The Inquisition could hang a province with it, so tell me what I am to do.",
               "Pode abrir. Vinte e nove anos, cada confissão feita naquela cadeira, com data, nome e se houve choro, a sua entre elas, porque eu não suportava que a pior coisa que alguém já disse simplesmente deixasse de existir. A Inquisição enforcaria uma província com isso, então me diga o que devo fazer.", [
        o("Burn it, and I will sit with you while it burns.", "Queime, e eu fico com você enquanto queima.", 'burn', do=['flag:gideon_burned', 'conscience:-2', 'esteem:penitent:+8'], weight='major'),
        o("The Inquisition should have it.", "A Inquisição deve ficar com ele.", 'sold', do=['flag:gideon_sold', 'give:noctis:silver_ingot*12', 'rumour:confessions_book', 'conscience:+3', 'esteem:penitent:-15', 'grudge:+15'], weight='defining',
          confirm=("Every person who trusted that chair will be found, and you will have been paid for them. This cannot be undone.", "Cada pessoa que confiou naquela cadeira será encontrada, e você terá recebido por elas. Isso não pode ser desfeito.")),
        o("I will keep it. You are too good to use it.", "Fico com ele. Você é bom demais para usar.", 'hold', do=['flag:gideon_player_holds', 'conscience:+1'], weight='major'),
        o("Read me a page first.", "Antes, leia uma página para mim.", 'page'),
    ]),
    'page': n("He opens it where the ribbon is. Which of them would you like to have never known?",
              "Ele abre onde está a fita. Qual deles você gostaria de nunca ter sabido?", [
        o("[The salt cell] Roland.", "[A cela de sal] Roland.", 'roland', if_=['flag:roland_loves_captive'], why=("[The salt cell] you do not know what he confessed", "[A cela de sal] você não sabe o que ele confessou")),
        o("[The hospice] Captain Hale.", "[O hospício] A capitã Hale.", 'hale', if_=['flag:beatrix_hid_brother'], why=("[The hospice] you do not know what the captain hides", "[O hospício] você não sabe o que a capitã esconde")),
        o("Nobody. Shut it, and burn it.", "Ninguém. Feche, e queime.", 'burn', do=['flag:gideon_burned', 'conscience:-1'], weight='major'),
        o("All of them. It stays with me.", "Todos. Ele fica comigo.", 'hold', do=['flag:gideon_player_holds', 'conscience:+2'], weight='major'),
    ], speaker='narrator'),
    'roland': n("Third of Advent, he said: today I asked her what colour the sea is, for no reason except to hear her answer, and I want to know what penance there is for being happy. There is a space under it where I was supposed to have written the penance. Go on.",
                "Terceiro domingo do Advento, ele disse: hoje perguntei a ela de que cor é o mar, por nada, só para ouvir a resposta, e quero saber que penitência existe para ser feliz. Embaixo há um espaço onde eu devia ter escrito a penitência. Prossiga.", [
        o("Burn it. Leave him his happiness.", "Queime. Deixe a felicidade dele em paz.", 'burn', do=['flag:gideon_burned', 'conscience:-2'], weight='major'),
        o("That page is worth more in my coat.", "Essa página vale mais no meu casaco.", 'hold', do=['flag:gideon_player_holds', 'conscience:+2'], weight='major'),
    ]),
    'hale': n("A woman in a travelling cloak, no rank given, two winters ago: I was ordered to drive a stake through my brother and I have driven one through his mattress. She asked me whether God counts feathers, and I told her I believed that He does.",
              "Uma mulher de capa de viagem, sem posto declarado, dois invernos atrás: me mandaram cravar uma estaca no meu irmão e eu cravei uma no colchão dele. Ela me perguntou se Deus conta penas, e eu disse que acreditava que sim.", [
        o("Burn it, Brother, before anyone else learns to count.", "Queime, irmão, antes que mais alguém aprenda a contar.", 'burn', do=['flag:gideon_burned', 'conscience:-2', 'esteem:dawn:+6'], weight='major'),
        o("A Dawn captain on a string. I will keep that.", "Uma capitã da Aurora na coleira. Isso eu guardo.", 'hold', do=['flag:gideon_player_holds', 'conscience:+2', 'esteem:dawn:-6'], weight='major'),
    ]),
    'burn': n("It takes most of the night, the binding is stubborn. Toward morning the draught lifts a page whole out of the grate and it hangs there glowing, long enough to read one line, and it is only somebody saying: and I never thanked her.",
              "Leva quase a noite inteira, a encadernação é teimosa. Perto do amanhecer a corrente de ar ergue uma página inteira da lareira e ela fica ali em brasa, tempo bastante para se ler uma linha, e é só alguém dizendo: e eu nunca agradeci a ela.", speaker='narrator'),
    'sold': n("Yes. I had wondered which of them you would turn out to be. Sit a moment before you go; I should like to write this down.",
              "Sim. Eu me perguntava qual deles você viria a ser. Sente um instante antes de ir; eu gostaria de anotar isto."),
    'hold': n("Then you will discover what it weighs at about three in the morning. When it becomes too heavy, come and tell me about it; I shall have nowhere to write it down.",
              "Então você vai descobrir quanto ele pesa lá pelas três da manhã. Quando ficar pesado demais, venha me contar; não vou ter onde anotar."),
}, tags=T1 + ['arc:3', 'needs:flag:seen_gideon_2']))

SCENES.append(S('gideon_4a', 'gideon', {
    'start': n("I listen now and then it is gone, it is like pouring water into sand. A man told me on Monday that he had drowned his partner and by Saturday I could not recall his nose. What does one do with a memory that is allowed to fail?",
               "Agora eu escuto e depois passa, é como derramar água na areia. Um homem me disse na segunda que tinha afogado o sócio e no sábado eu já não me lembrava do nariz dele. O que se faz com uma memória que tem licença para falhar?", [
        o("Forgive faster.", "Perdoa mais depressa.", 'faster', do=['conscience:-1', 'esteem:penitent:+6', 'rumour:player_mercy'], weight='major'),
        o("Find the partner's widow, before you forget him too.", "Acha a viúva do sócio, antes de esquecer dele também.", 'widow', do=['quest.start:amends', 'esteem:penitent:+4'], weight='major'),
        o("[Merciful] Then let me remember one of them for you.", "[Misericordioso] Então deixe que eu me lembre de um deles por você.", 'share', if_=['conscience<=-3'], do=['give:noctis:spirit_pearl*2', 'conscience:-1'], why=("[Merciful] he would not trust you with a soul yet", "[Misericordioso] ele ainda não confiaria uma alma a você")),
    ]),
    'faster': n("Faster. I used to make them wait for absolution until I had got the sentence down neatly, and I see now that some of them aged.",
                "Mais depressa. Eu os fazia esperar pela absolvição até ter a frase passada a limpo, e vejo agora que alguns envelheceram."),
    'widow': n("Go on. No, that is all, I find I only wished to say it to somebody who was going to do it.",
               "Prossiga. Não, é só isso, descobri que eu só queria dizer a frase a alguém que fosse fazer."),
    'share': n("A girl who stole a comb for her mother's burial, so that the hair would lie straight. Keep her well. These were on the table when she left and I never learned whose they were.",
               "Uma menina que roubou um pente para o enterro da mãe, para o cabelo assentar. Cuide bem dela. Isto estava na mesa quando ela saiu, e nunca descobri de quem era."),
}, tags=T1 + ['arc:4a', 'needs:flag:seen_gideon_3', 'needs:flag:gideon_burned']))

SCENES.append(S('gideon_4b', 'gideon', {
    'start': n("They come to the chair less, and when they do they speak about their knees, their crops, a cousin's temper. Nobody has confessed to anything worse than gluttony since the spring. Go on, tell me what you have done to my trade.",
               "Vêm menos à cadeira e, quando vêm, falam do joelho, da colheita, do gênio de um primo. Desde a primavera ninguém confessa nada pior do que gula. Vamos, prossiga, me conte o que você fez com o meu ofício.", [
        o("[You sold it] I was paid fairly.", "[Você vendeu] Me pagaram bem.", 'sold', if_=['flag:gideon_sold'], do=['conscience:+1', 'quest.start:funeral', 'rumour:player_cruel'], weight='major', why=("[The book] the Inquisition never had it from you", "[O livro] a Inquisição não o recebeu de você")),
        o("[You hold it] Some of them have begun doing me favours.", "[Você guarda] Alguns começaram a me fazer favores.", 'favours', if_=['flag:gideon_player_holds'], do=['give:minecraft:emerald*24', 'rumour:player_feared', 'conscience:+2'], weight='major'),
        o("It can still be put right. Help me find them.", "Ainda dá para consertar. Me ajude a achá-los.", 'right', do=['quest.start:amends', 'conscience:-1'], weight='major'),
        o("Good day, Brother.", "Bom dia, irmão.", 'day'),
    ]),
    'sold': n("Forty-four of them, up to Easter. I have been permitted to walk beside each cart and hear their confession a second time, and not one has changed a word.",
              "Quarenta e quatro, até a Páscoa. Me permitiram caminhar ao lado de cada carroça e ouvir a confissão pela segunda vez, e nenhum mudou uma palavra."),
    'favours': n("Of course they have. You will find that you are never again told the truth by anyone, and that they will all be so very nice about it.",
                 "Claro que começaram. Você vai descobrir que ninguém nunca mais vai lhe dizer a verdade, e que todos vão ser tão gentis nisso."),
    'right': n("Then we begin with the frightened ones, and we knock softly. I know their doors. God help me, I know whether they weep.",
               "Então começamos pelos assustados, e batemos de leve. Conheço as portas deles. Deus me ajude, sei se choram."),
    'day': n("Is it? Go on.",
             "É mesmo? Prossiga."),
}, tags=T1 + ['arc:4b', 'needs:flag:seen_gideon_3', 'needs:!flag:gideon_burned']))

T2 = ['char:gideon', 'faction:penitent', 'kind:arc', 'needs:level>=55']

SCENES.append(S('gideon_confession', 'gideon', {
    'start': n("The chair again. I will not ask whether you have sinned, it wastes an evening, I will ask only whose mouth you think about. Go on.",
               "A cadeira de novo. Não vou perguntar se você pecou, isso desperdiça a noite; vou perguntar só em que boca você pensa. Prossiga.", [
        o("A witness. I made sure they would not speak.", "Uma testemunha. Fiz com que não falasse.", 'murder', if_=['flag:murdered_witness'], do=['take:minecraft:emerald*6', 'conscience:-1', 'quest.start:funeral'], weight='major'),
        o("A witness. I lied to them and they thanked me.", "Uma testemunha. Menti para ela e ela me agradeceu.", 'lie', if_=['flag:lied_witness'], do=['conscience:-1', 'esteem:penitent:+3']),
        o("A witness. I told them everything.", "Uma testemunha. Contei tudo.", 'truth', if_=['flag:told_truth'], do=['esteem:penitent:+5']),
        o("Another mouth.", "Outra boca.", 'more'),
    ]),
    'more': n("There is usually another. They queue, you know. Go on.",
              "Em geral há outra. Fazem fila, sabe. Prossiga.", [
        o("One whose mind I closed like a drawer.", "Uma cuja cabeça eu fechei feito uma gaveta.", 'dominate', if_=['flag:dominated_witness'], do=['conscience:-2', 'esteem:penitent:+2']),
        o("One who saw me, and is quiet now for the Masquerade.", "Uma que me viu, e agora cala pela Máscara.", 'masq', if_=['flag:masq_witness_silenced'], do=['quest.start:amends', 'conscience:-1'], weight='major'),
        o("One I let print what I am.", "Uma que eu deixei imprimir o que sou.", 'print', if_=['flag:masq_scribe_printed'], do=['rumour:confessions_book', 'esteem:penitent:+4']),
        o("Another still.", "Ainda outra.", 'last'),
    ]),
    'last': n("Take your time. I have buried three bishops by sitting quite still.",
              "Sem pressa. Já enterrei três bispos ficando bem quieto.", [
        o("The one who gave me bread, under a roof where I broke the peace.", "A de quem me deu pão, num teto onde quebrei a paz.", 'guest', if_=['flag:broke_guest'], do=['take:minecraft:bread*3', 'conscience:-1'], why=("[Guest-right] you have broken no host's peace", "[Lei do hóspede] você não quebrou a paz de anfitrião nenhum")),
        o("None that I will say aloud.", "Nenhuma que eu diga em voz alta.", 'none'),
    ]),
    'murder': n("Then six emeralds to whoever buys their bread now, left on the step, without a note. You will want to leave a note; the penance is that you do not get to.",
                "Então seis esmeraldas para quem compra o pão daquela casa agora, deixadas na soleira, sem bilhete. Você vai querer deixar um bilhete; a penitência é não poder."),
    'lie': n("And the thanks is the part that will not go down. For a month, each time somebody thanks you, ask them what for, and listen to the whole answer.",
             "E o agradecimento é a parte que não desce. Por um mês, toda vez que alguém lhe agradecer, pergunte por quê, e escute a resposta até o fim."),
    'truth': n("Why, then, have you brought it here? Ah. Because it did them no good; I am sorry, there is no absolution for having been right.",
               "Então por que trouxe isso aqui? Ah. Porque não adiantou nada para elas; lamento, não existe absolvição para quem teve razão."),
    'dominate': n("They will lose their keys all their life and stop in doorways and not know why they are sad. Your penance is to know why on their behalf. It has no end date.",
                  "Vai perder as chaves a vida inteira, parar no meio das portas e não saber por que está triste. A sua penitência é saber por ela. Não tem data para acabar."),
    'masq': n("A secret that costs a life is being paid for by the wrong party. Find what they left unfinished, a letter, a roof, a child's arithmetic, and finish it.",
              "Um segredo que custa uma vida está sendo pago pela parte errada. Ache o que ela deixou por acabar, uma carta, um telhado, a tabuada de um filho, e acabe."),
    'print': n("How curious, you have come to confess to being known. I set you no penance, but I confess in return that I envied you, reading it.",
               "Que curioso, você veio confessar que se deixou conhecer. Não lhe dou penitência, mas confesso em troca que senti inveja, quando li."),
    'guest': n("Three loaves, then, carried yourself, to three doors where you are not liked. Eat nothing inside, even if they offer.",
               "Três pães, então, levados por você, a três portas onde não gostam de você. Não coma nada lá dentro, mesmo que ofereçam."),
    'none': n("That is also a confession. I shall consider it made.",
              "Isso também é uma confissão. Dou por feita."),
}, tags=T2 + ['arc:6', 'needs:flag:seen_gideon_1']))

SCENES.append(S('gideon_confession_2', 'gideon', {
    'start': n("You sit differently tonight, like a person with a title. Tell me what you swore, or what you finished; it is remarkable how often the two are one sin. Go on.",
               "Você se senta diferente hoje, feito quem tem um título. Me conte o que jurou, ou o que terminou; é notável quantas vezes as duas coisas são o mesmo pecado. Prossiga.", [
        o("I swore to the creed, and the creed asked for bodies.", "Jurei pelo credo, e o credo pediu corpos.", 'creed', if_=['flag:oath_creed'], do=['conscience:-1', 'esteem:penitent:+3']),
        o("I swore to mercy, and someone I spared went on killing.", "Jurei pela misericórdia, e alguém que poupei continuou matando.", 'mercy', if_=['flag:oath_mercy'], do=['esteem:penitent:+5', 'quest.start:hunt'], weight='major'),
        o("I swore to results. I got them.", "Jurei por resultados. Consegui.", 'results', if_=['flag:oath_results'], do=['take:noctis:silver_ingot*2', 'conscience:-1'], why=("[Oath] you never swore to results", "[Juramento] você nunca jurou por resultados")),
        o("It is more what I finished.", "É mais o que eu terminei.", 'ends'),
    ]),
    'ends': n("Endings, then. They are heavier, one cannot promise to do better. Go on.",
              "Os fins, então. Pesam mais, não dá para prometer fazer melhor. Prossiga.", [
        o("I ended my House in ash.", "Acabei com a minha Casa em cinzas.", 'ashes', if_=['flag:vamp_ending_ashes'], do=['quest.start:funeral', 'conscience:-1'], weight='major'),
        o("I walked out of my pack and left them the winter.", "Saí da minha matilha e deixei o inverno com eles.", 'exile', if_=['flag:wolf_ending_exile'], do=['quest.start:supply', 'esteem:penitent:+3'], weight='major'),
        o("I ran the Order for what it could deliver, and it delivered.", "Conduzi a Ordem pelo que ela podia entregar, e ela entregou.", 'deliver', if_=['flag:hunt_ending_results'], do=['conscience:-2', 'rumour:player_feared']),
        o("Something smaller.", "Uma coisa menor.", 'small'),
    ]),
    'small': n("The small ones are generally the liars. Go on.",
               "As pequenas costumam ser as mentirosas. Prossiga.", [
        o("A throne was empty for a moment and I sat in it, to see.", "Um trono ficou vazio um instante e eu me sentei, para ver.", 'throne', if_=['flag:sat_throne'], do=['conscience:-1']),
        o("No. Not tonight.", "Não. Hoje não.", 'no'),
    ]),
    'creed': n("It is written that they asked, yes. Learn the name of one of those bodies, one is enough, and say it each time you recite the Articles until the Articles become difficult.",
               "Está escrito que pediu, sim. Descubra o nome de um desses corpos, um basta, e diga o nome cada vez que recitar os Artigos, até ficar difícil recitar os Artigos."),
    'mercy': n("Mercy is a loan made with other people's money. I do not ask you to stop lending; I ask you to go and collect this one yourself.",
               "Misericórdia é empréstimo feito com dinheiro alheio. Não peço que pare de emprestar; peço que vá você cobrar esse."),
    'results': n("Then pay in the coin you earned: two bars of silver into the burial box by the door. It is for the ones who appear nowhere in the results.",
                 "Então pague na moeda que ganhou: duas barras de prata na caixa de enterros ao lado da porta. É para os que não aparecem em resultado nenhum."),
    'ashes': n("And nobody to say the office over them, because everyone who knew the words was in the fire. You will learn the words, and you will say it, the whole of it, standing.",
               "E ninguém para rezar o ofício por eles, porque todos os que sabiam as palavras estavam no fogo. Você vai aprender as palavras, e vai rezar o ofício inteiro, de pé."),
    'exile': n("A wolf alone tells himself he has subtracted a mouth, when he has also subtracted a back to sleep against. Send them meat before the frost, and do not sign it.",
               "O lobo sozinho diz a si mesmo que tirou uma boca da conta, mas tirou também umas costas para alguém dormir encostado. Mande carne antes da geada, e não assine."),
    'deliver': n("What frightens me is how calmly you said it. Your penance is one decision this year made badly, inefficiently, because somebody cried.",
                 "O que me assusta é a calma com que você disse. A sua penitência é uma decisão este ano tomada mal, com desperdício, porque alguém chorou."),
    'throne': n("And was it comfortable? Do not answer; if it was, that is the sin, and if it was not, that is the penance.",
                "E era confortável? Não responda; se era, o pecado é esse e, se não era, essa é a penitência."),
    'no': n("Not tonight, then. It will keep, they are wonderfully durable.",
            "Hoje não, então. Ele espera, são de uma durabilidade admirável."),
}, tags=T2 + ['arc:7', 'needs:flag:seen_gideon_confession']))

SCENES.append(S('gideon_confession_3', 'gideon', {
    'start': n("Third time. The first two, people confess what they did to someone; by the third they have generally found the courage to confess whom they stood beside. Go on.",
               "Terceira vez. Nas duas primeiras as pessoas confessam o que fizeram a alguém; na terceira, em geral, já acharam coragem de confessar ao lado de quem ficaram. Prossiga.", [
        o("An enemy. I had them on the ground and I let them up.", "Um inimigo. Estava no chão e eu deixei levantar.", 'spared', if_=['flag:spared_nemesis'], do=['conscience:-1', 'esteem:penitent:+6', 'rumour:player_mercy'], why=("[Spared] you have let no named enemy up", "[Poupado] você nunca deixou um inimigo com nome se levantar")),
        o("I gave my word that someone deserved mercy.", "Dei a minha palavra de que alguém merecia misericórdia.", 'soft', if_=['flag:vouched_mercy'], do=['esteem:penitent:+4']),
        o("I gave my word that someone deserved none.", "Dei a minha palavra de que alguém não merecia nenhuma.", 'cold', if_=['flag:vouched_cold'], do=['take:minecraft:candle*1', 'conscience:-1']),
        o("It is who I chose.", "É quem eu escolhi.", 'chose'),
    ]),
    'chose': n("Ah, choosing. Everyone who is chosen leaves somebody standing in a corridor. Go on.",
               "Ah, escolher. Todo escolhido deixa alguém de pé num corredor. Prossiga.", [
        o("I vouched for a stranger I knew nothing about.", "Respondi por um estranho de quem eu não sabia nada.", 'stranger', if_=['flag:vouched_stranger'], do=['esteem:penitent:+5', 'conscience:-1']),
        o("I backed Elda.", "Fiquei do lado de Elda.", 'elda', if_=['flag:backed_elda'], do=['quest.start:amends']),
        o("I backed Marta.", "Fiquei do lado de Marta.", 'marta', if_=['flag:backed_marta'], do=['quest.start:escort']),
        o("Nobody. I have been careful to stand beside nobody.", "Ninguém. Tomei o cuidado de não ficar ao lado de ninguém.", 'nobody', do=['conscience:+1']),
    ]),
    'spared': n("That is no sin, and you know it, you came here to be told so. It was well done, and you will be punished for it, probably in the spring.",
                "Isso não é pecado, e você sabe, veio aqui para ouvir que não é. Foi bem feito, e você vai ser punido por isso, provavelmente na primavera."),
    'soft': n("Then you are surety for whatever they do next. Go and look at them once a season, so that they remember they were believed.",
              "Então você é fiador do que essa pessoa fizer daqui em diante. Vá vê-la uma vez por estação, para que se lembre de que acreditaram nela."),
    'cold': n("Perhaps you were right. Light one candle for them anyway, and stay until it has burned to the end; the staying is the penance.",
              "Talvez você tivesse razão. Acenda uma vela por ela assim mesmo, e fique até queimar toda; a penitência é ficar."),
    'stranger': n("The only rash act I have ever been unable to condemn. No penance; if you find one necessary, do it again.",
                  "A única imprudência que nunca consegui condenar. Sem penitência; se achar que precisa de uma, faça de novo."),
    'elda': n("Then there is a door where Marta's name is still said at supper. Knock on it, and let them be as rude to you as it takes.",
              "Então há uma porta onde ainda se diz o nome de Marta na ceia. Bata nela, e deixe que sejam grosseiros com você pelo tempo que for preciso."),
    'marta': n("Then somewhere Elda walks home alone by a road she used to share. Walk it with her once, and say nothing clever.",
               "Então em algum lugar Elda volta para casa sozinha por uma estrada que antes dividia. Faça o caminho com ela uma vez, e não diga nada inteligente."),
    'nobody': n("I believe that is the first thing you have told me that I would call grave. Go on. No, truly, go on living until you have something better to bring me.",
                "Acho que é a primeira coisa que você me conta que eu chamaria de grave. Prossiga. Não, de verdade, continue vivendo até ter coisa melhor para me trazer."),
}, tags=T2 + ['arc:8', 'needs:flag:seen_gideon_confession_2']))
