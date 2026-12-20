"""Grandmaster Aldric of the Dawn Order: a zealot with a crack in him, before and after the Challenge."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'aldric': ('Grandmaster Aldric of the Dawn Order', 'dawn', 'speaks in articles of the Rule; keeps a ledger of every burning and has found one name in it that was innocent')}
FLAGS = {
    'aldric_blessed': 'Grandmaster Aldric blessed the player and entered their name on the roll of the Dawn',
    'aldric_read_name': 'the player read the name of Alys Marrable, an innocent girl burned on Aldric\'s signature',
    'aldric_parley': 'before the Challenge the player promised Aldric that his ledger would be read aloud',
    'aldric_ledger_read': 'after the Challenge the player had Aldric\'s ledger of burnings read in the open',
    'aldric_martyr': 'after the Challenge the player let the Order keep Aldric as a spotless martyr',
    'aldric_owed': 'the player said which line of the ledger was wrong and was given Aldric\'s Tessera (Bond 3)',
    'compact_dawn_bond1': 'engine: the player read a sentence twice with Aldric (Bond 1 of the Compact with the Dawn Order)',
    'compact_dawn_bond2': 'engine: the player lit a candle for Alys Marrable in the chapel (Bond 2)',
    'compact_dawn_bond3': 'engine: the player answered what a Grandmaster is owed and was given Aldric\'s Tessera (Bond 3)',
}
RIPPLES = {}
RUMOURS = {
    'aldric_doubt': ('They say the Grandmaster has begun reading the sentences twice before he signs them.', 'Dizem que o Grão-Mestre deu para ler as sentenças duas vezes antes de assinar.'),
    'player_mercy': ('There is one who kills the great ones and then stays to close their eyes.', 'Há alguém que mata os grandes e depois fica para lhes fechar os olhos.'),
}

SCENES.append(S('aldric_audience', 'aldric', {
    'start': N(t("Article One: the Grandmaster shall receive any soul who asks, standing, and with his sword where the soul can see it. I am standing. There is the sword. You may ask.",
                 "Artigo Primeiro: o Grão-Mestre receberá qualquer alma que o peça, de pé, e com a espada onde a alma a possa ver. Estou de pé. Ali está a espada. Pode pedir."), [
        O(t("Why do you burn them?", "Por que o senhor os queima?"), 'why'),
        O(t("Grandmaster. I serve the Dawn.", "Grão-Mestre. Eu sirvo à Aurora."), 'kin', if_=['line:dawn'], show=True,
          why=t("[Dawn Order] only a sworn brother reports to him", "[Ordem da Aurora] só um irmão juramentado se reporta a ele")),
        O(t("You know what I am, and you have not drawn.", "O senhor sabe o que eu sou, e não sacou a espada."), 'beast'),
        O(t("A warrant lies on the table beside the book, face up.", "Um mandado jaz sobre a mesa ao lado do livro, de face para cima."), 'table'),
    ]),
    'table': N(t("He has laid it there for the clerk, three lines in the clerk's best hand, and the book beside it with a ribbon in the broken spine. \"Read what you like,\" he says. \"Article One.\"",
                 "Ele a pôs ali para o escrivão, três linhas na melhor letra do escrivão, e o livro ao lado com uma fita na lombada partida. \"Leia o que quiser\", diz. \"Artigo Primeiro.\""), [
        O(t("[Read the sentence aloud, and then read it again.]", "[Ler a sentença em voz alta, e depois lê-la de novo.]"), 'twice', do=['bond:dawn:1', 'esteem:dawn:+5']),
        O(t("I lit a candle in the chapel for Alys Marrable.", "Acendi uma vela na capela para Alys Marrable."), 'candle', if_=['flag:compact_dawn_bond1', 'flag:aldric_read_name'], show=True,
          why=t("[Bond] read a sentence twice with him, and know her name, first", "[Laço] leia primeiro uma sentença duas vezes com ele, e saiba o nome dela")),
        O(t("Tell me what a Grandmaster is owed.", "Diga-me o que se deve a um Grão-Mestre."), 'owed', if_=['flag:compact_dawn_bond2'], show=True,
          why=t("[Bond] light a candle for Alys Marrable first", "[Laço] acenda primeiro uma vela para Alys Marrable")),
        O(t("What is the book under your hand?", "Que livro é esse debaixo da sua mão?"), 'ledger'),
    ], speaker='narrator'),
    'twice': N(t("The sentence is a warrant, three lines, in the clerk's best hand: guilty of walking at night. You read it, and then you read it again, and on the second reading you stop at the word \"night\" and look up. He has been watching your face. \"Yes,\" he says. \"That. Nobody has ever stopped there. Sit.\"",
                 "A sentença é um mandado, três linhas, na melhor letra do escrivão: culpada de andar à noite. O senhor a lê, e então a lê de novo, e na segunda leitura para na palavra \"noite\" e ergue os olhos. Ele vinha observando o seu rosto. \"Sim\", diz. \"Isso. Ninguém jamais parou ali. Sente.\""), [
        O(t("Why do you burn them?", "Por que o senhor os queima?"), 'why'),
        O(t("What is the book under your hand?", "Que livro é esse debaixo da sua mão?"), 'ledger'),
    ], speaker='narrator'),
    'candle': N(t("A candle, in the chapel, where the draught takes it. That is not in any Article. I wrote the Articles; I would know. Go on; I can see there is a thing you wish to ask, and I can see you have earned the asking.",
                  "Uma vela, na capela, onde o vento a leva. Isso não está em Artigo algum. Eu escrevi os Artigos; saberia. Continue; vejo que há algo que quer perguntar, e vejo que mereceu perguntar."), [
        O(t("[Leave a candle at the foot of the pulpit, for Alys.]", "[Deixar uma vela ao pé do púlpito, para Alys.]"), 'owed', do=['take:noctis:sunstone*1', 'bond:dawn:2', 'esteem:dawn:+6'], weight='major'),
        O(t("Not tonight.", "Hoje não."), 'expelled'),
    ]),
    'owed': N(t("A Grandmaster. The Rule says obedience, a stipend and a stone in the crypt. I will tell you the fourth thing, if you can say it without looking at your hands: what is owed to the man who signed, from those who watched him sign?",
                "Um Grão-Mestre. A Regra diz obediência, um estipêndio e uma pedra na cripta. Digo-lhe a quarta coisa, se o senhor conseguir dizê-la sem olhar para as mãos: o que é devido a quem assinou, por parte de quem o viu assinar?"), [
        O(t("That somebody should read it twice, and then tell him which line was wrong.", "Que alguém o leia duas vezes e depois lhe diga qual linha estava errada."), 'gift', do=['flag:aldric_owed', 'bond:dawn:3', 'tessera:dawn:given'], weight='major'),
        O(t("A stone in the crypt, and a good funeral.", "Uma pedra na cripta e um bom funeral."), 'wrong', do=['esteem:dawn:-4']),
        O(t("Forgiveness.", "Perdão."), 'wrong', do=['esteem:dawn:-8']),
    ]),
    'gift': N(t("Which line was wrong. Yes. Nobody ever tells me which. They say I erred, in the mass, as if I were weather. The glass is in the ledger, in the broken spine, where I could not read it twice. Take it to the Hall, and say the Grandmaster was shown the line.",
                "Qual linha estava errada. Sim. Ninguém me diz qual. Dizem que errei, no conjunto, como se eu fosse o tempo. O vidro está no livro, na lombada partida, onde não pude lê-lo duas vezes. Leve ao Salão e diga que o Grão-Mestre foi mostrado à linha."), [
        O(t("Take the Tessera.", "Pegar a Tessera."), 'end', do=['heir']),
    ]),
    'wrong': N(t("No. That is what the Rule would have given me, and the Rule is why we are here. Read another page, and ask me again.",
                 "Não. É o que a Regra me teria dado, e a Regra é a razão de estarmos aqui. Leia outra página e me pergunte de novo."), end=True),
    'draw': N(t("Article Ten has been satisfied and Article Six has been heard. Then there is only the Light, and the Light has never once asked what I thought. The knights close the doors. Your name will be read twice, before you are.",
                "O Artigo Décimo foi cumprido e o Artigo Sexto foi ouvido. Resta apenas a Luz, e a Luz jamais perguntou o que eu pensava. Os cavaleiros fecham as portas. O seu nome será lido duas vezes, antes do senhor."), [
        O(t("[Draw your blade.]", "[Desembainhar a lâmina.]"), 'end', do=['fight'], weight='major'),
        O(t("Not yet.", "Ainda não."), 'start'),
    ]),
    'why': N(t("Because at nine years old I opened the door of my father's house to a woman who said she was cold. In the morning there were six of us on the floor and five did not get up. Since then I have held that a door is a moral instrument, and that the Order exists so that children need not be good judges of character.",
               "Porque aos nove anos abri a porta da casa do meu pai para uma mulher que disse estar com frio. De manhã éramos seis no chão, e cinco não se levantaram. Desde então sustento que uma porta é um instrumento moral, e que a Ordem existe para que uma criança não precise saber julgar caráter."), [
        O(t("And have you never burned the wrong one?", "E o senhor nunca queimou a pessoa errada?"), 'ledger'),
        O(t("Then teach me to keep a door.", "Então me ensine a guardar uma porta."), 'lesson', if_=['pact:hunter', 'esteem>=25'], show=True,
          why=t("[Hunter, Esteem 25] he arms only trusted hunters", "[Caçador, Estima 25] ele só arma caçadores de confiança")),
        O(t("The woman was one monster. You have made a trade of her.", "A mulher era um monstro. O senhor fez dela um ofício."), 'doubt'),
    ]),
    'kin': N(t("Then hear it as a brother. The Sovereign of our dead sits in the Threshold and is called Morrow, and we are taught that when the last beast falls he will rise and there will be one morning without end. I have preached that for thirty-one years. Lately, at prayer, I find myself wondering what grows in a country where it is always morning.",
               "Então ouça como irmão. O Soberano dos nossos mortos está no Limiar e se chama Morrow, e nos ensinam que, caída a última fera, ele se levantará e haverá uma manhã sem fim. Preguei isso por trinta e um anos. Ultimamente, na oração, me pego pensando no que é que cresce numa terra onde é sempre manhã."), [
        O(t("Nothing grows there, Grandmaster.", "Lá não cresce nada, Grão-Mestre."), 'doubt'),
        O(t("Bless me, and leave the doubting to weaker men.", "Abençoe-me, e deixe a dúvida para homens mais fracos."), 'oath'),
        O(t("What is in the book?", "O que há no livro?"), 'ledger'),
    ]),
    'beast': N(t("I smelled you from the stair. Article Ten grants safe conduct to any creature that comes unarmed to speak, and it has been invoked twice in two centuries, both times by idiots. You have until that candle reaches the brass.",
                 "Senti o seu cheiro ainda na escada. O Artigo Décimo dá salvo-conduto a qualquer criatura que venha desarmada para falar, e foi invocado duas vezes em dois séculos, ambas por idiotas. Você tem até essa vela chegar ao latão."), [
        O(t("I come to ask you to stop hunting those who have harmed no one.", "Vim pedir que pare de caçar quem não fez mal a ninguém."), 'doubt'),
        O(t("[Gaze of Command] Put your hand away from that sword.", "[Olhar de Comando] Tire a mão de perto dessa espada."), 'gaze', if_=['art:gaze_of_command'], show=True,
          why=t("[Gaze of Command] you need the art", "[Olhar de Comando] você precisa da arte")),
        O(t("I came to see how old you have become.", "Vim ver o quanto o senhor envelheceu."), 'expelled'),
        O(t("I did not come to talk. Draw.", "Não vim conversar. Saque."), 'draw', weight='major'),
    ]),
    'gaze': N(t("The hand comes away. He studies it for a long moment, as one studies a dog that has bitten a child, and then he lays it deliberately back on the hilt, a finger at a time, sweating.",
                "A mão se afasta. Ele a observa por um longo momento, como se observa um cão que mordeu uma criança, e então a pousa de volta no punho, de propósito, um dedo de cada vez, suando."), [
        O(t("Enough. I only wanted you to know I could.", "Basta. Eu só queria que o senhor soubesse que eu podia."), 'expelled'),
        O(t("Now open the book and read me the worst page.", "Agora abra o livro e leia para mim a pior página."), 'ledger'),
    ], speaker='narrator'),
    'ledger': N(t("Every sentence of fire I have signed, four hundred and thirty-nine, with the evidence written against each name. I read it on Fridays, to be sure of myself. You may read one page, and choose it.",
                  "Todas as sentenças de fogo que assinei, quatrocentas e trinta e nove, com a prova escrita diante de cada nome. Leio às sextas, para ter certeza de mim. Pode ler uma página, e escolha qual."), [
        O(t("[Open it where the spine is broken.]", "[Abrir onde a lombada está partida.]"), 'alys', do=['flag:aldric_read_name']),
        O(t("I know this kind of book. Captain Hale keeps one too.", "Conheço esse tipo de livro. A Capitã Hale também tem um."), 'hale', if_=['flag:beatrix_hid_brother'], show=True,
          why=t("[Knows the secret of Hale] nobody has told you yet", "[Sabe o segredo de Hale] ninguém lhe contou ainda")),
        O(t("Close it. I do not want your dead.", "Feche. Não quero os seus mortos."), 'oath'),
    ]),
    'hale': N(t("Beatrix. What does Beatrix keep that is written down nowhere? Think before you answer; a sentence spoken in this room is very nearly a sentence passed.",
                "Beatrix. O que é que Beatrix guarda e não está escrito em lugar nenhum? Pense antes de responder; uma frase dita nesta sala é quase uma sentença proferida."), [
        O(t("She keeps a brother, alive.", "Ela guarda um irmão, vivo."), 'informed', do=['esteem:dawn:+12', 'conscience:+2', 'grudge:-6', 'quest.start:hunt'], weight='major'),
        O(t("She keeps faith. That is all I meant.", "Ela guarda a fé. Foi só o que eu quis dizer."), 'doubt', do=['conscience:-1']),
    ]),
    'informed': N(t("He writes a short order, sands it and seals it, and his hand is perfectly steady. The Order thanks you. You will find, I think, that being thanked for this does not get easier.",
                    "Ele escreve uma ordem curta, põe areia, sela, e a mão está perfeitamente firme. A Ordem lhe agradece. Você vai descobrir, creio, que ser agradecido por isso não fica mais fácil."), end=True),
    'alys': N(t("Alys Marrable, fifteen, of Hunter Village. Evidence: she did not weep at her mother's burial and was seen walking at night. She walked at night because she baked for the watch. The man who accused her wanted her mother's field, he confessed it to me nine years ago, and I have told no living person until this candle.",
                "Alys Marrable, quinze anos, da Aldeia dos Caçadores. Prova: não chorou no enterro da mãe e foi vista andando de noite. Andava de noite porque fazia o pão da ronda. O homem que a acusou queria o terreno da mãe, confessou-me há nove anos, e eu não contei a vivalma até esta vela."), [
        O(t("Then read her name from the pulpit.", "Então leia o nome dela do púlpito."), 'doubt', do=['rumour:aldric_doubt', 'conscience:-1']),
        O(t("One in four hundred. It is a good ratio.", "Uma em quatrocentas. É uma boa proporção."), 'oath', do=['conscience:+2']),
        O(t("How do you know she is the only one?", "Como o senhor sabe que ela é a única?"), 'only'),
    ]),
    'only': N(t("I do not.",
                "Não sei."), [
        O(t("Then stop, until you do.", "Então pare, até saber."), 'doubt', do=['rumour:aldric_doubt', 'conscience:-1', 'esteem:dawn:-4']),
        O(t("Then carry it. Somebody has to hold the door.", "Então carregue. Alguém precisa segurar a porta."), 'oath', do=['conscience:+1']),
    ]),
    'doubt': N(t("You argue like the devil, by which I mean reasonably and after dark. I will not stop; if I stop, the next man in this chair has never doubted anything in his life. But I will read each sentence twice before I sign it, and some child you will never meet may owe you her old age.",
                 "Você argumenta como o diabo, quero dizer, com razão e depois do anoitecer. Não vou parar; se eu paro, o próximo homem nesta cadeira nunca duvidou de nada na vida. Mas vou ler cada sentença duas vezes antes de assinar, e alguma menina que você jamais conhecerá talvez lhe deva a velhice."), [
        O(t("Twice is something.", "Duas vezes já é alguma coisa."), 'end', do=['esteem:dawn:+6', 'rumour:aldric_doubt'], weight='major'),
        O(t("Twice is nothing. I will see you at the altar.", "Duas vezes não é nada. Nos vemos no altar."), 'expelled'),
    ]),
    'oath': N(t("Kneel, then. I will put your name on the roll of the Dawn, under the last man who held it, and from that line onward your failures are articles of my faith. Article Thirty: what the blessed do in darkness, the Grandmaster answers for at noon.",
                "Ajoelhe-se, então. Ponho o seu nome no rol da Aurora, abaixo do último homem que o teve, e dessa linha em diante os seus fracassos são artigos da minha fé. Artigo Trigésimo: o que os abençoados fazem nas trevas, por isso responde o Grão-Mestre ao meio-dia."), [
        O(t("[Kneel, and take the blessing.]", "[Ajoelhar-se e receber a bênção.]"), 'end', weight='defining',
          do=['flag:aldric_blessed', 'esteem:dawn:+15', 'esteem:vesper:-8', 'esteem:frostfang:-8', 'give:noctis:sunstone*6', 'conscience:+1'],
          confirm=t("Your name will stand on the roll of the Dawn, and the night's houses will read it there. This cannot be undone.",
                    "O seu nome vai constar no rol da Aurora, e as casas da noite vão lê-lo ali. Isso não pode ser desfeito.")),
        O(t("I do not kneel to a man who is unsure.", "Não me ajoelho diante de um homem sem certeza."), 'expelled'),
    ]),
    'lesson': N(t("Consecration is the simplest of the arts and the most abused. You do not ask the Light to hate what stands before you; you ask it to love the ground behind you. Say it wrong and you will burn your own village very beautifully.",
                  "Consagrar é a mais simples das artes e a mais abusada. Não se pede à Luz que odeie o que está à sua frente; pede-se que ame o chão atrás de você. Diga errado e vai queimar a própria aldeia com muita beleza."), [
        O(t("[Repeat the words until he nods.]", "[Repetir as palavras até ele assentir.]"), 'end', do=['teach:consecrate', 'esteem:dawn:+4']),
        O(t("And who taught Kael to say it?", "E quem ensinou o Kael a dizê-las?"), 'kael'),
    ]),
    'kael': N(t("I did. He was the best student I ever had, and that is in the ledger as well, on the inside of the back board, where there was room.",
                "Fui eu. Foi o melhor aluno que já tive, e isso também está no livro, na parte de dentro da contracapa, onde sobrava espaço."), end=True),
    'expelled': N(t("The candle has reached the brass. Article Ten is satisfied, the stair is behind you, and the next time I see your face I shall be permitted to be myself.",
                    "A vela chegou ao latão. O Artigo Décimo está cumprido, a escada fica atrás de você e, da próxima vez que eu vir o seu rosto, terei licença para ser quem sou."), end=True),
}, tags=['char:aldric', 'faction:dawn', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('aldric_pre', 'aldric', {
    'start': N(t("Article Six: a challenge to the Grandmaster is heard before it is answered. So I am hearing it. State your grievance for the record, and speak up, the clerk is deaf on that side.",
                 "Artigo Sexto: o desafio ao Grão-Mestre será ouvido antes de respondido. Estou ouvindo, pois. Declare o agravo para que conste, e fale alto, o escrivão é surdo desse lado."), [
        O(t("Alys Marrable.", "Alys Marrable."), 'name', if_=['flag:aldric_read_name'], show=True,
          why=t("[Read the ledger] you do not know the name to say", "[Leu o livro] você não conhece o nome a dizer")),
        O(t("When you fall, your ledger will be read aloud. All of it.", "Quando cair, o seu livro será lido em voz alta. Inteiro."), 'parley', do=['flag:aldric_parley', 'conscience:-1'], weight='major'),
        O(t("You blessed me once. I have outgrown it.", "O senhor me abençoou uma vez. Já não me serve."), 'apostate', if_=['flag:aldric_blessed'], show=True,
          why=t("[Blessed] only one on his roll can renounce it", "[Abençoado] só quem está no rol dele pode renegar")),
        O(t("No grievance. You are in my way.", "Nenhum agravo. O senhor está no meu caminho."), 'way', do=['conscience:+1']),
    ]),
    'name': N(t("The clerk asks him to spell it. Aldric takes the pen from the old man's hand and writes it himself, both words, and only then draws.",
                "O escrivão pede que soletrem. Aldric tira a pena da mão do velho e escreve ele mesmo, as duas palavras, e só então saca a espada."), end=True, speaker='narrator'),
    'parley': N(t("Then I must win, for I write a very dull book. May the better conscience keep its feet.",
                  "Então preciso vencer, porque escrevo um livro muito enfadonho. Que fique de pé a melhor consciência."), end=True),
    'apostate': N(t("Article Thirty, then; I answer for you, and it is nearly noon. Come here, my failure.",
                    "Artigo Trigésimo, então; respondo por você, e é quase meio-dia. Venha cá, meu fracasso."), end=True),
    'way': N(t("Write down that the accused was honest. It is so seldom we get to.",
               "Escreva que o acusado foi honesto. É tão raro podermos."), end=True),
}, tags=['faction:dawn', 'boss:aldric', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('aldric_post', 'aldric', {
    'start': N(t("Turn me round. I have always told the novices to die facing east, and I will look a perfect fool.",
                 "Vire-me. Sempre mandei os noviços morrerem voltados para o nascente, e vou fazer um papel ridículo."), [
        O(t("[Turn him toward the window.]", "[Virá-lo para a janela.]"), 'east', do=['conscience:-1']),
        O(t("Die as you fell.", "Morra como caiu."), 'west', do=['conscience:+1', 'esteem:dawn:-8']),
        O(t("Your Light did not come for you.", "A sua Luz não veio buscá-lo."), 'light', if_=['conscience>=2'], show=True,
          why=t("[Ruthless] you have not the stomach to say it", "[Implacável] você não tem estômago para dizer isso")),
    ]),
    'east': N(t("Thank you. They will come up those stairs in a minute wanting a saint, and whoever speaks first will decide what I was. The ledger is in my coat. What will you tell them?",
                "Obrigado. Daqui a pouco vão subir essa escada querendo um santo, e quem falar primeiro decide o que eu fui. O livro está no meu casaco. O que você vai contar a eles?"), [
        O(t("All of it. Four hundred and thirty-nine names.", "Tudo. Quatrocentos e trinta e nove nomes."), 'read', do=['flag:aldric_ledger_read', 'esteem:dawn:-10', 'esteem:penitent:+15', 'rumour:aldric_doubt', 'quest.start:amends'], weight='major'),
        O(t("That you died well. They need nothing else.", "Que o senhor morreu bem. Eles não precisam de mais nada."), 'martyr', do=['flag:aldric_martyr', 'esteem:dawn:+15', 'give:noctis:inquisitor_rosary*1', 'conscience:+1'], weight='major'),
        O(t("I promised you it would be read. It will be read.", "Prometi que seria lido. Vai ser lido."), 'kept', if_=['flag:aldric_parley'], show=True,
          why=t("[Promise] you made him no such promise", "[Promessa] você não lhe fez essa promessa")),
    ]),
    'west': N(t("So be it. Article Forty-Four: the Grandmaster shall have no preference in the manner of his death. I wrote that one as a younger man, and I see now it was bravado.",
                "Seja. Artigo Quadragésimo Quarto: o Grão-Mestre não terá preferência quanto ao modo da própria morte. Escrevi esse quando era moço, e vejo agora que era bravata."), end=True),
    'light': N(t("No. I used to say that to them, at the stake, in just that voice. How ugly it is from down here.",
                 "Não. Eu dizia isso a eles, na fogueira, exatamente com essa voz. Como é feia, ouvida daqui de baixo."), [
        O(t("[Leave him with that.]", "[Deixá-lo com isso.]"), 'end', do=['conscience:+1', 'esteem:dawn:-12', 'give:noctis:elder_heart*1']),
        O(t("[Turn him toward the window after all.]", "[Virá-lo para a janela, apesar de tudo.]"), 'east', do=['conscience:-2']),
    ]),
    'read': N(t("It takes the chaplain most of a day, from the chapel steps, and his voice gives out twice. At the name of Alys Marrable an old woman in the square sits down on the cobbles and cannot be made to get up.",
                "O capelão leva quase um dia inteiro, da escadaria da capela, e a voz lhe falta duas vezes. No nome de Alys Marrable uma velha senta no calçamento da praça e não há quem a faça levantar."), end=True, speaker='narrator'),
    'martyr': N(t("Yes. Perhaps. Take the rosary, the beads are worn flat on the last decade, and do not ask what I was praying for when I wore them.",
                  "Sim. Talvez. Leve o rosário, as contas da última dezena estão gastas e chatas, e não pergunte o que eu pedia quando as gastei."), end=True),
    'kept': N(t("Then begin in the middle, at Marrable, while they are still paying attention. I find I am not afraid. Article One: the Grandmaster shall receive any soul who asks.",
                "Então comece pelo meio, por Marrable, enquanto ainda estão prestando atenção. Descubro que não tenho medo. Artigo Primeiro: o Grão-Mestre receberá qualquer alma que o peça."), [
        O(t("[Stay until he is received.]", "[Ficar até que ele seja recebido.]"), 'read', do=['flag:aldric_ledger_read', 'esteem:dawn:+5', 'esteem:penitent:+15', 'give:noctis:elder_heart*1', 'conscience:-1', 'rumour:player_mercy'], weight='major'),
        O(t("[Burn the ledger in front of him.]", "[Queimar o livro diante dele.]"), 'end', do=['flag:aldric_martyr', 'conscience:+3', 'esteem:dawn:+8', 'esteem:penitent:-20']),
    ]),
}, tags=['faction:dawn', 'boss:aldric', 'phase:post', 'kind:boss', 'needs:flag:boss_aldric_slain', 'trigger:boss_post']))
