"""The Seats of the hunters (Phase 6): Grandmaster Aldric of the Dawn Order (his audience and pre-fight are in scenes_elder_aldric.py; the
quiet lift is here), Marshal Dorcas Reed of the Gunwardens, Magister Quell of the Arcanum and Mister Lamb of the Nightblades.

The four ask for different things on the road of friendship. Aldric wants a sentence read twice and the name that was read once; Dorcas wants
hands that can wait and a shot that is not fired; Quell wants a student who notices the word that fits him and can say what to do with it; Lamb
wants somebody who can pass the potatoes to a man they may have to judge. The Gunwardens and the Nightblades have no clan on the Nemesis
chart: their Betray road is a lull, a small gift that puts the Elder to sleep, after which the Tessera is lifted like the others.
"""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {}
FLAGS = {
    'compact_gunwarden_bond1': 'engine: the player sat out a long silence with Dorcas on the north watch (Bond 1 of the Compact with the Gunwardens)',
    'compact_gunwarden_bond2': 'engine: the player left an arrow unfired on the sill (Bond 2)',
    'compact_gunwarden_bond3': 'engine: the player answered what a deputy is owed and was given Dorcas\'s Tessera (Bond 3)',
    'compact_arcanum_bond1': 'engine: the player took Quell\'s one-question examination (Bond 1 of the Compact with the Arcanum)',
    'compact_arcanum_bond2': 'engine: the player brought Quell a word that fits him (Bond 2)',
    'compact_arcanum_bond3': 'engine: the player answered what a teacher is owed and was given Quell\'s Tessera (Bond 3)',
    'compact_nightblade_bond1': 'engine: the player passed Mister Lamb the potatoes and said nothing (Bond 1 of the Compact with the Nightblades)',
    'compact_nightblade_bond2': 'engine: the player told Lamb honestly whether he seems to enjoy it (Bond 2)',
    'compact_nightblade_bond3': 'engine: the player answered what a man like Lamb is owed and was given his Tessera (Bond 3)',
    'gunwarden_owed': 'the player said what a deputy is owed and was given Dorcas\'s Tessera (Bond 3)',
    'quell_owed': 'the player said what a teacher is owed and was given Quell\'s Tessera (Bond 3)',
    'lamb_owed': 'the player said what a man like Lamb is owed and was given his Tessera (Bond 3)',
    'dorcas_parley': 'before the siege the player promised Dorcas one clean shot at the end',
    'quell_parley': 'before the siege the player told Quell the answer to his one question',
    'lamb_parley': 'before the siege the player told Lamb that his contract on himself stands',
}
RIPPLES = {}
RUMOURS = {}

# ================================================================ Aldric: the lift

SCENES.append(S('aldric_heist', 'aldric', {
    'start': N(t("He sleeps in the front pew with his chin on his chest and the great ledger open on his knees, one hand flat on the page as if to keep it from being turned. Between the leaves, where the spine is broken, lies a tile of grey glass. The knights are standing down along the walls with their swords sheathed and their eyes shut; the chapel clock, for once, is the loudest thing in the room.",
                 "Ele dorme no primeiro banco, com o queixo no peito e o grande livro aberto nos joelhos, uma das mãos espalmada na página como para impedi-la de ser virada. Entre as folhas, onde a lombada está partida, repousa uma pedra de vidro cinzento. Os cavaleiros descansam ao longo das paredes com as espadas embainhadas e os olhos fechados; o relógio da capela, desta vez, é a coisa mais alta da sala."), [
        O(t("[Slide the Tessera from the broken spine, and close the book on his hand.]", "[Tirar a Tessera da lombada partida e fechar o livro sobre a mão dele.]"), 'lift', do=['heist'], weight='defining',
          confirm=t("He wakes in ninety seconds and hunts you for seven nights. Your Prince's Order is spent.",
                    "Ele acorda em noventa segundos e o caça por sete noites. A Ordem do seu Príncipe se gasta.")),
        O(t("[Turn the page back to Marrable, leave a candle, and go.]", "[Virar a página de volta para Marrable, deixar uma vela e ir embora.]"), 'candle', do=['esteem:dawn:+2', 'conscience:+1']),
    ]),
    'lift': N(t("The book closes with a sound like a held breath let go. His hand does not follow it. Somewhere over the nave a single pigeon shifts, and the clock, which has been a second slow for thirty years, gets it exactly right.",
                "O livro se fecha com um som de fôlego solto. A mão dele não o acompanha. Em algum ponto sobre a nave um pombo se mexe, e o relógio, que atrasa um segundo há trinta anos, acerta a hora exata."), end=True),
    'candle': N(t("In the morning the book is found open at the page, and a candle is burning in front of it that nobody lit. The Grandmaster says no word about it, but he reads the day's sentences twice at breakfast, aloud.",
                  "De manhã o livro é achado aberto na página, e há uma vela acesa diante dele que ninguém acendeu. O Grão-Mestre nada diz, mas lê as sentenças do dia duas vezes no café, em voz alta."), end=True),
}, tags=['char:aldric', 'faction:dawn', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

# ================================================================ Dorcas Reed

SCENES.append(S('dorcas_audience', 'dorcas', {
    'start': N(t("Don't stand in the doorway, you'll make a shape. Come on up and sit on the sill, not that end, that end's got somebody's flowers on it. I've been watching you come up the road for about an hour. You walk like somebody who thinks he's late. Nobody up here is late for anything.",
                 "Não fique na porta, você faz silhueta. Suba e sente no parapeito, não naquela ponta, naquela ponta tem flor de alguém. Faz uma hora que estou vendo você subir a estrada. Anda como quem acha que está atrasado. Aqui em cima ninguém está atrasado para nada."), [
        O(t("[Sit on the sill, and say nothing until she does.]", "[Sentar no parapeito e não dizer nada até ela falar.]"), 'wait', do=['bond:gunwarden:1']),
        O(t("What do you want from me, Marshal?", "O que a senhora quer de mim, Marechal?"), 'want'),
        O(t("I left an arrow on your sill, unfired.", "Deixei uma flecha no seu parapeito, sem disparar."), 'arrow', if_=['flag:compact_gunwarden_bond1'], show=True,
          why=t("[Bond] sit out a long silence with her first", "[Laço] fique primeiro num longo silêncio com ela")),
        O(t("Tell me what a deputy is owed.", "Diga-me o que se deve a uma ajudante."), 'owed', if_=['flag:compact_gunwarden_bond2'], show=True,
          why=t("[Bond] leave an arrow unfired on her sill first", "[Laço] deixe primeiro uma flecha sem disparar no parapeito dela")),
    ]),
    'flowers': N(t("Come first frost, every year, thirty-one years. Somebody brings them up the north stair in the night and I never once hear the boots. There's claw marks in the stone under them. I got an idea who. I'd as soon you didn't tell me if you figure it out before I do.",
                   "Todo primeiro gelo, todo ano, faz trinta e um anos. Alguém sobe com elas pela escada norte de noite e eu nunca ouvi as botas. Tem marca de garra na pedra embaixo. Tenho uma ideia de quem. Prefiro que o senhor não me conte se descobrir antes de mim."), [
        O(t("What do you want from me, Marshal?", "O que a senhora quer de mim, Marechal?"), 'want'),
        O(t("[Sit on the sill, and say nothing until she does.]", "[Sentar no parapeito e não dizer nada até ela falar.]"), 'wait', do=['bond:gunwarden:1']),
    ]),
    'wait': N(t("The sun gets over the ridge a good while after you sat down. She hasn't spoken. You haven't. Down in the yard a Spotter coughs and thinks better of it. Well, says the Marshal at last, to the valley. You can wait. Don't tell the others. They'll want a medal.",
                "O sol passa da crista um bom tempo depois que você sentou. Ela não falou. Você também não. No pátio um Vigia tosse e pensa melhor. Bem, diz enfim a Marechal, para o vale. Você sabe esperar. Não conte aos outros. Vão querer medalha."), [
        O(t("What do you want from me, Marshal?", "O que a senhora quer de mim, Marechal?"), 'want'),
        O(t("Thank you for the silence.", "Agradeço pelo silêncio."), 'end'),
    ], speaker='narrator'),
    'want': N(t("Fewer widows made by bad shooting. A scared kid with a gun kills the miller, the dog and the church window before he gets round to the wolf. I want hands that can wait. One shot, at the right thing, after you're sure what it is. If you can't do that, go swear to somebody with a sword.",
                "Menos viúvas feitas por tiro ruim. Um garoto assustado com uma arma mata o moleiro, o cachorro e o vitral da igreja antes de chegar ao lobo. Quero mãos que saibam esperar. Um tiro só, na coisa certa, depois de ter certeza do que é. Se você não consegue, vá jurar a alguém que tenha espada."), [
        O(t("Whose flowers are those on the sill?", "De quem são essas flores no parapeito?"), 'flowers'),
        O(t("I did not come to wait. Raise the rifle.", "Não vim esperar. Levante o rifle."), 'draw', weight='major'),
        O(t("Let me bring you a cup of the sweet tea, Marshal. Long night.", "Deixe-me trazer uma xícara de chá doce, Marechal. Noite longa."), 'tea', do=['take:minecraft:honey_bottle*1', 'lull'], weight='major'),
        O(t("I will think of it.", "Vou pensar."), 'end'),
    ]),
    'draw': N(t("Well, that's the other answer. Fine by me. I've got a rail full of Spotters and a rifle that's been waiting thirty years for a decent target, and I'd as soon it was somebody who said it to my face. Mind the lamp, I'll see it. I see everything that's lit.",
                "Pois é a outra resposta. Por mim tudo bem. Tenho um parapeito cheio de Vigias e um rifle que espera há trinta anos por um alvo decente, e prefiro que seja alguém que me disse na cara. Cuidado com a lamparina, eu vejo. Vejo tudo que está aceso."), [
        O(t("[Draw your blade.]", "[Desembainhar a lâmina.]"), 'end', do=['fight'], weight='major'),
        O(t("Not yet.", "Ainda não."), 'start'),
    ]),
    'tea': N(t("Sweet tea. That's kind. That's real kind. I... don't remember the last time somebody... I'll just sit here with it a minute, and rest my eyes, and you go on and watch the road for me, hear? Just the road.",
               "Chá doce. Que gentileza. É uma gentileza de verdade. Eu... não lembro a última vez que alguém... vou ficar aqui com ela um minuto e descansar a vista, e você vá vigiando a estrada para mim, ouviu? Só a estrada."), end=True),
    'arrow': N(t("An arrow. On my sill. Unfired, and you put it down yourself. Plenty of folks have shot me a reason. Not one's ever left me a reason not to. All right, ask me the thing, you've earned the asking.",
                 "Uma flecha. No meu parapeito. Sem disparar, e quem a deixou foi você. Muita gente já me atirou um motivo. Nunca ninguém me deixou um motivo para não atirar. Muito bem, pergunte a coisa, você fez por merecer a pergunta."), [
        O(t("[Leave an arrow on the sill, point toward the valley.]", "[Deixar uma flecha no parapeito, a ponta para o vale.]"), 'owed', do=['take:minecraft:arrow*1', 'bond:gunwarden:2'], weight='major'),
        O(t("Not tonight.", "Hoje não."), 'end'),
    ]),
    'owed': N(t("A deputy. All right. Everybody says a badge, a horse, a fair wage. What's a deputy owed that you can't pay in a town? Say it straight, like to a mule.",
                "Uma ajudante. Certo. Todo mundo diz um distintivo, um cavalo, um salário justo. O que se deve a uma ajudante que não se paga numa cidade? Diga direto, como a uma mula."), [
        O(t("Somebody who'll stand the watch after she can't, and not fire until she says.", "Alguém que faça a ronda quando ela não puder mais, e não atire até ela mandar."), 'gift', do=['flag:gunwarden_owed', 'bond:gunwarden:3', 'tessera:gunwarden:given'], weight='major'),
        O(t("A good name on the board.", "Um bom nome no quadro."), 'wrong'),
        O(t("Revenge for what was done to her wife.", "Vingança pelo que fizeram à esposa dela."), 'wrong'),
    ]),
    'gift': N(t("Not until she says. Well, I'll be. That's the whole sentence and I never got it out in thirty-one years. The glass is on the chain at my belt, behind the silver ball. It's got Annie's name cut in the one and nothing on the other, and I figure that's about right. Take it to your Hall and tell 'em the Marshal put down the watch, on purpose, with company.",
               "Não até ela mandar. Veja só. É a sentença inteira e eu nunca consegui dizê-la em trinta e um anos. O vidro está na corrente do meu cinto, atrás da bola de prata. Tem o nome da Annie gravado numa e nada na outra, e acho que está certo assim. Leve ao seu Salão e diga que a Marechal largou a ronda, de propósito, com companhia."), [
        O(t("Take the Tessera.", "Pegar a Tessera."), 'end', do=['heir']),
    ]),
    'wrong': N(t("No. That's what you say to a lawman at his funeral. Sit out another dusk on the sill and ask me again.",
                 "Não. Isso é o que se diz a um xerife no enterro. Fique mais um crepúsculo no parapeito e me pergunte de novo."), end=True),
}, tags=['char:dorcas', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('dorcas_pre', 'dorcas', {
    'start': N(t("Lamp lit and blade out, so Spotters to the rails, and nobody fires till I say. Anything you want put in the record first, mister? I keep a short one, but it's honest.",
                 "Lamparina acesa e lâmina fora, então Vigias aos parapeitos, e ninguém atira até eu mandar. Quer registrar alguma coisa antes, hein? Meu registro é curto, mas é honesto."), [
        O(t("When it's over, I'll put the last shot where you can hear it.", "Quando acabar, eu ponho o último tiro onde a senhora possa ouvir."), 'shot', do=['flag:dorcas_parley', 'conscience:-1'], weight='major'),
        O(t("I'll try to be quick about it.", "Vou tentar ser rápido."), 'quick', do=['conscience:-1']),
        O(t("Nothing. Raise it.", "Nada. Levante-o."), 'come'),
    ]),
    'shot': N(t("A clean one. That's all anyone's ever asked of me, or of you. You'll know the one. I'll try to make it a thing worth hearing.",
                "Limpo. É só o que sempre pediram de mim, ou de você. Você saberá qual. Vou tentar que valha a pena ouvir."), end=True),
    'quick': N(t("Don't be. A quick one's a wasted one. Count your steps, and your breaths, and mind my lever, when it's down is when you go.",
                 "Não seja. Rápido é desperdício. Conte os seus passos e as suas respirações, e fique de olho na minha alavanca: quando ela baixa, é a sua hora."), end=True),
    'come': N(t("Good. Quiet is the other half of shooting.", "Bom. Calar é a outra metade de atirar."), end=True),
}, tags=['boss:dorcas', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('dorcas_heist', 'dorcas', {
    'start': N(t("She is asleep sitting up on the north sill with her hat tipped over her eyes and the rifle across her knees, a long woman gone loose at last, and the wildflowers beside her have not yet been moved. From the chain at her belt, behind a small silver ball with a name cut into it, hangs a tile of grey glass. Below, the Spotters are asleep in their chairs with their hands still on the rails.",
                 "Ela dorme sentada no parapeito norte, o chapéu sobre os olhos e o rifle atravessado nos joelhos, uma mulher comprida que enfim afrouxou, e as flores silvestres ao lado ainda não foram mexidas. Da corrente do cinto, atrás de uma pequena bola de prata com um nome gravado, pende uma pedra de vidro cinzento. Lá embaixo os Vigias dormem nas cadeiras, as mãos ainda nos parapeitos."), [
        O(t("[Unhook the Tessera from the chain, leaving the silver ball where it hangs.]", "[Soltar a Tessera da corrente, deixando a bola de prata onde está.]"), 'lift', do=['heist'], weight='defining',
          confirm=t("She wakes in ninety seconds and hunts you for seven nights. Her Spotters will know your step.",
                    "Ela acorda em noventa segundos e o caça por sete noites. Os Vigias vão conhecer o seu passo.")),
        O(t("[Straighten the wildflowers on the sill, and leave.]", "[Endireitar as flores silvestres no parapeito e ir embora.]"), 'flowers', do=['conscience:+1']),
    ]),
    'lift': N(t("The chain is warm and the tile comes off it with a snap you hear far too well. The silver ball swings once and is still. Do not touch it; there is a name on it, and she will know by morning whose hands have not.",
                "A corrente está morna, e a pedra sai dela com um estalo que se ouve bem demais. A bola de prata balança uma vez e para. Não toque nela; tem um nome, e de manhã ela saberá quais mãos não tocaram."), end=True),
    'flowers': N(t("In the morning the flowers are standing straight in a jar of water, which they were not. The Marshal looks at them for a long time and says nothing, and for a week she does not once check the north stair.",
                   "De manhã as flores estão retas num pote d'água, o que não estavam. A Marechal as olha por muito tempo e nada diz, e por uma semana não confere a escada norte nenhuma vez."), end=True),
}, tags=['char:dorcas', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

# ================================================================ Magister Quell

SCENES.append(S('quell_audience', 'quell', {
    'start': N(t("Ah, a visitor, and with the correct number of boots. Do sit; the stool is not as stable as it appears, which is a deliberate pedagogical choice. I should say at the outset that Quell is not my name. I hid my name, you see, extremely well, and I am obliged to the Arcanum for not having asked where.",
                 "Ah, uma visita, e com o número correto de botas. Sente-se; o banco não é tão estável quanto parece, o que é uma escolha pedagógica deliberada. Devo dizer de início que Quell não é meu nome. Escondi meu nome, veja bem, extremamente bem, e sou grato ao Arcanum por não ter perguntado onde."), [
        O(t("Set me the question, Magister.", "Faça-me a pergunta, Magister."), 'exam', do=['bond:arcanum:1', 'esteem:penitent:+5']),
        O(t("What do you want from me?", "O que o senhor quer de mim?"), 'want'),
        O(t("I found a word that fits you.", "Achei uma palavra que combina com o senhor."), 'word', if_=['flag:compact_arcanum_bond1'], show=True,
          why=t("[Bond] take his examination first", "[Laço] faça primeiro o exame dele")),
        O(t("Tell me what a teacher is owed.", "Diga-me o que se deve a um professor."), 'owed', if_=['flag:compact_arcanum_bond2'], show=True,
          why=t("[Bond] bring him the word that fits first", "[Laço] traga primeiro a palavra que combina com ele")),
    ]),
    'hid': N(t("In a word, in a book, in a library, and then I removed my memory of which library. Sound practice. [A footnote: it is.] The difficulty, which I confess I did not foresee, is that whoever finds it can make me kneel, and so I set every student I like a single examination.",
               "Numa palavra, num livro, numa biblioteca, e depois removi a lembrança de qual biblioteca. Prática sólida. [Nota de rodapé: é.] A dificuldade, que confesso não ter previsto, é que quem o achar pode me fazer ajoelhar, e por isso aplico a cada aluno de que gosto um único exame."), [
        O(t("Set me the question, Magister.", "Faça-me a pergunta, Magister."), 'exam', do=['bond:arcanum:1', 'esteem:penitent:+5']),
        O(t("What do you want from me?", "O que o senhor quer de mim?"), 'want'),
    ]),
    'exam': N(t("One question, and no time limit, and the stool, as I said, is deliberate. If you found out my name, what would you do with it? Take your time. Nobody has ever answered in under a month, which I mention only to be fair.",
                "Uma pergunta, sem limite de tempo, e o banco, como disse, é deliberado. Se descobrisse o meu nome, o que faria com ele? Pense à vontade. Ninguém jamais respondeu em menos de um mês, o que menciono apenas por justiça."), [
        O(t("I would put it back in the book, and keep the book safe.", "Eu o poria de volta no livro e guardaria o livro."), 'good', do=['esteem:penitent:+4']),
        O(t("I would make you kneel, and ask you for the Tessera.", "Eu o faria ajoelhar e pediria a Tessera."), 'bad', do=['esteem:penitent:-6', 'conscience:+1']),
        O(t("I would tell nobody, and not use it, ever.", "Não contaria a ninguém e jamais o usaria."), 'good', do=['esteem:penitent:+4']),
    ]),
    'good': N(t("Ah. You have just passed the examination with the answer I give to the dullest students, which tells you something about how rarely it is said sincerely. Continue to say it sincerely. Come back when you have found a word that fits me. I have been told one exists.",
                "Ah. Você acabou de passar no exame com a resposta que dou aos alunos mais enfadonhos, o que diz algo sobre quão raramente ela é dita com sinceridade. Continue a dizê-la com sinceridade. Volte quando tiver achado uma palavra que combine comigo. Disseram-me que existe uma."), end=True),
    'bad': N(t("Ah, a candid student. A candid student is the one I fear and the one I learn from. [A footnote: both are true.] You will not be dismissed. You will, however, be watched, by the rings.",
               "Ah, um aluno franco. O aluno franco é o que eu temo e o que me ensina. [Nota de rodapé: as duas coisas são verdade.] Ninguém vai dispensar você. Haverá, contudo, vigilância, pelos anéis."), end=True),
    'want': N(t("Students who read everything, go everywhere, and notice a word that fits me. And, from time to time, a visitor with a theory about my name, so that I may refute it. I would like it back, you understand. It was a good name. I remember that much.",
                "Alunos que leiam tudo, vão a toda parte e percebam uma palavra que combine comigo. E, de vez em quando, um visitante com uma teoria sobre o meu nome, para que eu possa refutá-la. Eu gostaria de tê-lo de volta, entenda. Era um bom nome. Disso eu me lembro."), [
        O(t("Where did you hide your name?", "Onde o senhor escondeu o seu nome?"), 'hid'),
        O(t("I did not come to be examined. Begin.", "Não vim para ser examinado. Comece."), 'draw', weight='major'),
        O(t("Let me bring you ink for the marking, Magister. You look tired.", "Deixe-me trazer tinta para a correção, Magister. O senhor parece cansado."), 'ink', do=['take:minecraft:ink_sac*2', 'lull'], weight='major'),
        O(t("I will think of it.", "Vou pensar."), 'end'),
    ]),
    'draw': N(t("Splendid, a practical. The rings will want a moment to complete their calculation of you. In the meantime, I do advise against striking me the same way twice. They do so enjoy being right.",
                "Esplêndido, um prático. Os anéis vão precisar de um momento para concluir o cálculo sobre você. Enquanto isso, aconselho a não me golpear duas vezes do mesmo jeito. Eles gostam tanto de estar certos."), [
        O(t("[Draw your blade.]", "[Desembainhar a lâmina.]"), 'end', do=['fight'], weight='major'),
        O(t("Not yet.", "Ainda não."), 'start'),
    ]),
    'ink': N(t("Ink. Goodness. Black, and the good sort, from the squid that is not offended. I think I shall just mark this one last script and then close my eyes for a moment. A moment. One must show the examinees that it is permitted to rest...",
               "Tinta. Meu Deus. Preta, e da boa, de lula que não se ofende. Acho que vou corrigir só esta última prova e depois fechar os olhos um momento. Um momento. É preciso mostrar aos examinandos que é permitido descansar..."), end=True),
    'word': N(t("A word. You say it with perfect composure, which suggests either that you have found it or that you are in the Nightblades. Offer it, then. I shall make no sound, and I shall deny everything.",
                "Uma palavra. Você a diz com perfeita compostura, o que sugere que a achou ou que é dos Nightblades. Ofereça-a, então. Não farei um som, e negarei tudo."), [
        O(t("[Say it quietly: Teacher. Leave a marked page in the margin of his ledger.]", "[Dizer baixinho: Mestre. Deixar uma folha marcada na margem do livro dele.]"), 'wordgood', do=['take:minecraft:book*1', 'bond:arcanum:2', 'esteem:penitent:+6'], weight='major'),
        O(t("Not tonight, Magister.", "Hoje não, Magister."), 'end'),
    ]),
    'wordgood': N(t("Not my name. Not even near my name. And yet the rings have all stopped to look at it, which I have not seen them do since the dedication. It is the first word anyone has found that fits and does not bind. I am obliged to you. I am extremely obliged.",
                    "Não é o meu nome. Nem perto do meu nome. E, no entanto, os anéis todos pararam para olhar, o que não os via fazer desde a dedicatória. É a primeira palavra que alguém acha que combina e não prende. Estou em dívida com você. Em enorme dívida."), end=True),
    'owed': N(t("Owed. A teacher is owed a salary, a quiet room, and a certain deference, which I have never wanted. Name what a teacher is owed that does not appear in a ledger, and I shall mark it. Fairly.",
                "Devido. Um professor merece um salário, uma sala quieta e certa deferência, que nunca quis. Diga o que se deve a um professor que não consta em livro-caixa, e eu o corrigirei. Com justiça."), [
        O(t("A question he cannot answer, asked by someone who stays to hear it fail.", "Uma pergunta sem resposta, feita por quem fica para ouvi-lo falhar."), 'gift', do=['flag:quell_owed', 'bond:arcanum:3', 'tessera:arcanum:given'], weight='major'),
        O(t("A student who surpasses him.", "Um aluno que o supere."), 'wrong', do=['esteem:penitent:-4']),
        O(t("His name, back.", "O nome dele de volta."), 'wrong', do=['esteem:penitent:-8']),
    ]),
    'gift': N(t("Stays to hear it fail. Oh. Oh, that is correct, and unbearable, and I shall have to rewrite my entire second monograph. The glass is in the margin of the unfinished script on the table; I put it there so that nothing could find it. Take it to the Hall, and say the Magister lost an argument on purpose.",
                "Fica para ouvir que ele falha. Ah. Ah, está correto, e é insuportável, e terei de reescrever toda a minha segunda monografia. O vidro está na margem da prova inacabada sobre a mesa; pus ali para que nada o achasse. Leve ao Salão e diga que o Magister perdeu uma discussão de propósito."), [
        O(t("Take the Tessera.", "Pegar a Tessera."), 'end', do=['heir']),
    ]),
    'wrong': N(t("No. A student who surpasses me is a bursary. Think about what I have never been given, and ask again, with citations.",
                 "Não. Um aluno que me supera é uma bolsa. Pense no que nunca me deram, e pergunte de novo, com citações."), end=True),
}, tags=['char:quell', 'faction:penitent', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('quell_pre', 'quell', {
    'start': N(t("The rings have begun, three of them, and the gaps turn. A record for the minutes, in case there are minutes: anything to say before we start?",
                 "Os anéis começaram, três, e as aberturas giram. Um registro para a ata, caso haja ata: algo a dizer antes de começarmos?"), [
        O(t("The answer to your question is that I would not use it.", "A resposta à sua pergunta é que eu não o usaria."), 'answer', do=['flag:quell_parley', 'conscience:-1'], weight='major'),
        O(t("I will vary my blows, Magister. They cannot learn all of me.", "Vou variar meus golpes, Magister. Eles não conseguem aprender tudo de mim."), 'vary', do=['conscience:-1']),
        O(t("Nothing. Begin.", "Nada. Comece."), 'come'),
    ]),
    'answer': N(t("Then you answer it better than I would have. Both of us will have to behave as though that does not matter. [A footnote: it matters.] The gaps are in the third ring, and I have chosen not to remind myself.",
                  "Então você a responde melhor do que eu teria feito. Ambos teremos de nos comportar como se isso não importasse. [Nota de rodapé: importa.] As aberturas estão no terceiro anel, e escolhi não me lembrar."), end=True),
    'vary': N(t("Quite right. A single method learned is a method dead. The rings are, I fear, extremely fast learners. You will want a sword, a bow, a fire, and a bad idea.",
                "Perfeitamente. Um único método aprendido é um método morto. Os anéis são, receio, aprendizes velocíssimos. Você vai querer espada, arco, fogo e uma má ideia."), end=True),
    'come': N(t("No words. A brevity I applaud, and it is on the record.", "Sem palavras. Uma brevidade que aplaudo, e está na ata."), end=True),
}, tags=['faction:penitent', 'boss:quell', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('quell_heist', 'quell', {
    'start': N(t("He has fallen asleep with his cheek on the final script and a long ribbon of ink running off the end of his pen. The three rings above his shoulders have slowed until they hardly turn. In the margin of the script, written very small, so that nothing could find it, there is the shadow of a tile of grey glass under a sheet of blotting paper. There are no students in the room.",
                 "Adormeceu com a face sobre a prova final, uma longa fita de tinta escorrendo da pena. Os três anéis sobre os ombros dele desaceleraram até quase não girar. Na margem da prova, escrita bem pequena, para que nada a achasse, há a sombra de uma pedra de vidro cinzento sob uma folha de mata-borrão. Não há aluno algum na sala."), [
        O(t("[Lift the blotting paper, and the Tessera under it.]", "[Erguer o mata-borrão e a Tessera sob ele.]"), 'lift', do=['heist'], weight='defining',
          confirm=t("He wakes in ninety seconds and hunts you for seven nights. The rings will already know your hands.",
                    "Ele acorda em noventa segundos e o caça por sete noites. Os anéis já conhecerão as suas mãos.")),
        O(t("[Mark the last answer correct, and leave.]", "[Marcar a última resposta como certa e ir embora.]"), 'mark', do=['conscience:+1']),
    ]),
    'lift': N(t("The blotting paper lifts like a lid. The glass is cold and perfectly dry. Above you the nearest ring pauses, mid-turn, and begins to count your fingers. Do not let it reach ten.",
                "O mata-borrão se ergue como uma tampa. O vidro está frio e perfeitamente seco. Acima de você o anel mais próximo para, no meio da volta, e começa a contar os seus dedos. Não o deixe chegar a dez."), end=True),
    'mark': N(t("In the morning the script has a tick on it in a hand he does not recognise, and a mark of eleven out of ten. He is seen to stare at it for the better part of a day, and the rings, for once, are in step.",
                "De manhã a prova tem um visto numa letra que ele não reconhece, e uma nota onze em dez. Vêem-no encará-la a maior parte do dia, e os anéis, por uma vez, estão em compasso."), end=True),
}, tags=['char:quell', 'faction:penitent', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

# ================================================================ Mister Lamb

SCENES.append(S('lamb_audience', 'lamb', {
    'start': N(t("Oh, hello. Do come in, it's a dreadful draught out there, my knees have been telling me since Tuesday. I've put the kettle on, I hope you don't mind. Lovely to see a new face. I'll be honest, I couldn't tell you what colour your coat is, I never can, it's a failing of mine.",
                 "Ah, olá. Entre, entre, está um vento horrível lá fora, meus joelhos avisam desde terça. Pus a chaleira no fogo, espero que não se importe. Que bom ver um rosto novo. Para ser sincero, não saberia dizer a cor do seu casaco, nunca sei, é defeito meu."), [
        O(t("[Take the dish he offers, and pass him the potatoes. Say nothing.]", "[Pegar o prato que ele oferece e passar-lhe as batatas. Não dizer nada.]"), 'potatoes', do=['bond:nightblade:1']),
        O(t("What do you want from me, Mister Lamb?", "O que o senhor quer de mim, Senhor Lamb?"), 'want'),
        O(t("Do I seem to you like someone who enjoys it?", "Eu pareço, para você, alguém que gosta?"), 'enjoy', if_=['flag:compact_nightblade_bond1'], show=True,
          why=t("[Bond] pass him the potatoes first", "[Laço] passe primeiro as batatas a ele")),
        O(t("Tell me what a man like you is owed.", "Diga-me o que se deve a um homem como o senhor."), 'owed', if_=['flag:compact_nightblade_bond2'], show=True,
          why=t("[Bond] answer his honest question first", "[Laço] responda primeiro à pergunta sincera dele")),
    ]),
    'what': N(t("Oh, this and that. I have dinner with people. Some of them are better for it and some of them are, ahem, not so lucky. I try to work out which before the pudding. It is very rarely a difficult decision, and it is always a difficult decision, if you follow me.",
                "Ah, isto e aquilo. Janto com as pessoas. Algumas ficam melhores por isso e outras, hum, não tanto. Tento descobrir qual é qual antes da sobremesa. Quase nunca é uma decisão difícil, e é sempre uma decisão difícil, se me acompanha."), [
        O(t("[Take the dish he offers, and pass him the potatoes. Say nothing.]", "[Pegar o prato que ele oferece e passar-lhe as batatas. Não dizer nada.]"), 'potatoes', do=['bond:nightblade:1']),
        O(t("What do you want from me, Mister Lamb?", "O que o senhor quer de mim, Senhor Lamb?"), 'want'),
    ]),
    'potatoes': N(t("There. Nobody has passed me the potatoes in about nine years without telling me what they thought I wanted to hear. You didn't say anything at all. It is the most restful dinner I've had since the winter before last. I shan't forget your coat, you know, even if I can't tell you what colour it is.",
                    "Pronto. Ninguém me passa as batatas há uns nove anos sem me dizer o que acha que eu quero ouvir. Você não disse nada. É o jantar mais sossegado que tenho desde o inverno retrasado. Não vou esquecer o seu casaco, sabe, mesmo sem saber dizer a cor."), [
        O(t("What do you want from me, Mister Lamb?", "O que o senhor quer de mim, Senhor Lamb?"), 'want'),
        O(t("Thank you for the dinner.", "Agradeço pelo jantar."), 'end'),
    ], speaker='narrator'),
    'want': N(t("Judgement, mostly. Killing's easy, any fool with a staircase can do it. I want somebody who can sit across from a man for a whole dinner, pass him the potatoes, like him, even, and work out correctly whether the world is better with him in it. And who'll go home hungry if the answer is yes.",
                "Julgamento, em geral. Matar é fácil, qualquer tolo com uma escada consegue. Quero alguém que sente diante de um homem um jantar inteiro, lhe passe as batatas, goste dele, até, e descubra corretamente se o mundo é melhor com ele nele. E que volte para casa com fome se a resposta for sim."), [
        O(t("What do you do here, exactly?", "O que o senhor faz aqui, exatamente?"), 'what'),
        O(t("I did not come to eat. I came to end your contract.", "Não vim comer. Vim encerrar o seu contrato."), 'draw', weight='major'),
        O(t("Let me pour your tea, Mister Lamb. Some bread too.", "Deixe-me servir o seu chá, Senhor Lamb. Com um pão."), 'tea', do=['take:minecraft:bread*1', 'lull'], weight='major'),
        O(t("I will think of it.", "Vou pensar."), 'end'),
    ]),
    'draw': N(t("Oh, is that all? How nice to have it said plainly. It is a courtesy, you know, to say so before. I'll have the Lookouts at the doors, and I shall simply stand here, being forgettable. You'll find the second blow much harder than the first. It always is.",
                "Ah, é só isso? Que bom ouvir dito com clareza. É uma cortesia, sabe, avisar antes. Mando as Sentinelas para as portas e fico aqui, simplesmente, sendo esquecível. Você vai achar o segundo golpe bem mais difícil que o primeiro. Sempre é."), [
        O(t("[Draw your blade.]", "[Desembainhar a lâmina.]"), 'end', do=['fight'], weight='major'),
        O(t("Not yet.", "Ainda não."), 'start'),
    ]),
    'tea': N(t("Bread! You are a thoughtful visitor. Do forgive me if I close my eyes a moment between mouthfuls, I find the warmth quite overwhelming. It's the knees. I'll be right as rain in a... in a moment. Just a moment.",
               "Pão! Que visita atenciosa. Perdoe-me se fechar os olhos um instante entre as mordidas, acho o calor avassalador. São os joelhos. Fico novo em folha num... num instante. Só um instante."), end=True),
    'enjoy': N(t("You're asking it back to me. Oh, that is very good manners. Last one gave me pause, you see: a man in a mill town, thoroughly deserved it, and on the walk home I caught myself whistling. A few bars. So tell me honestly, as a colleague. Do I seem to you like someone who enjoys it?",
                 "Você me devolve a pergunta. Ah, é muito boa educação. A última me deu o que pensar, veja: um homem numa cidade de moinho, merecia por inteiro, e a caminho de casa me peguei assobiando. Alguns compassos. Então me diga com franqueza, como colega. Eu pareço, para você, alguém que gosta?"), [
        O(t("No. You seem like someone who is very tired of it, and checks.", "Não. O senhor parece alguém muito cansado disso, e que confere."), 'honest', do=['bond:nightblade:2'], weight='major'),
        O(t("Yes. A little. You should put the contract on yourself.", "Sim. Um pouco. O senhor devia executar o contrato sobre si mesmo."), 'honest2', do=['conscience:+1'], weight='major'),
        O(t("I cannot tell. You are very easy to forget.", "Não sei dizer. O senhor é muito fácil de esquecer."), 'end'),
    ]),
    'honest': N(t("Tired and checks. Oh, that is exactly right, and I find I am very much relieved. A man should have a colleague who notices the checking. Come back when you've had time to think about what you'd say if you were me.",
                  "Cansado e que confere. Ah, é exatamente isso, e descubro que estou muito aliviado. Um homem deve ter um colega que note a conferência. Volte quando tiver pensado no que diria se fosse eu."), end=True),
    'honest2': N(t("Yes. Well. That is what the contract is for. I shall note that you said so, and the date, and that you did not flinch. It is the most useful sentence anyone has offered me this year, and I shall be thinking about it for a while.",
                   "Sim. Pois bem. É para isso que serve o contrato. Anotarei que você o disse, e a data, e que não se encolheu. É a frase mais útil que alguém me ofereceu neste ano, e vou pensar nela por algum tempo."), end=True),
    'owed': N(t("Owed. People always say a pension, or an apology, or a good funeral. None of which I'm in any position to enjoy. What is owed to a man like me that nobody thinks to give? Take your time. The kettle's on.",
                "Devido. Sempre dizem uma pensão, ou um pedido de desculpas, ou um bom funeral. Nada disso eu estou em posição de aproveitar. O que se deve a um homem como eu que ninguém pensa em dar? Leve o tempo que quiser. A chaleira está no fogo."), [
        O(t("Somebody who'll whistle back, and tell you when it stops being a tune.", "Alguém que assobie de volta e avise quando deixar de ser uma melodia."), 'gift', do=['flag:lamb_owed', 'bond:nightblade:3', 'tessera:nightblade:given'], weight='major'),
        O(t("A name that is remembered.", "Um nome que seja lembrado."), 'wrong'),
        O(t("A clean death at the end.", "Uma morte limpa no fim."), 'wrong'),
    ]),
    'gift': N(t("Whistle back. Oh. Yes. I'd rather like that, you know; I should know the tune. The glass is under the whistle, at my throat. I keep it where I'd notice if somebody took it. Take it to the Hall, and say that Lamb has made the one arrangement he never could by himself.",
                "Assobiar de volta. Ah. Sim. Eu até gostaria, sabe; eu reconheceria a melodia. O vidro está sob o apito, no meu pescoço. Guardo onde eu notaria se alguém o levasse. Leve ao Salão e diga que Lamb fez a única combinação que nunca soube fazer sozinho."), [
        O(t("Take the Tessera.", "Pegar a Tessera."), 'end', do=['heir']),
    ]),
    'wrong': N(t("A kind thought, and not the answer. Do have another slice and think about what a man is owed who makes his living being forgotten. Come back, and bring the potatoes.",
                 "Pensamento gentil, e não é a resposta. Aceite outra fatia e pense no que se deve a um homem que vive de ser esquecido. Volte, e traga as batatas."), end=True),
}, tags=['char:lamb', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('lamb_pre', 'lamb', {
    'start': N(t("Ah, so it is today, and how civilised of you to say so. The Lookouts at the doors were rather hoping to be introduced. Anything for the record first, so I have something nice to read afterwards?",
                 "Ah, então é hoje, e que civilizado da sua parte avisar. As Sentinelas nas portas esperavam ser apresentadas. Quer registrar algo antes, para eu ter uma leitura agradável depois?"), [
        O(t("Your contract on yourself stands. If it comes to it, I will honour it.", "O seu contrato sobre si mesmo continua. Se chegar a isso, eu o cumpro."), 'contract', do=['flag:lamb_parley', 'conscience:-1'], weight='major'),
        O(t("I will be quiet about it, Mister Lamb.", "Vou ser discreto, Senhor Lamb."), 'quiet', do=['conscience:-1']),
        O(t("Nothing. Come on.", "Nada. Venha."), 'come'),
    ]),
    'contract': N(t("Thank you. I do appreciate a person who reads the small print. We shan't need to speak of it again, and I shall be thinking of it the entire time, which may account for any lapse in my manners.",
                    "Obrigado. Aprecio quem lê as letras miúdas. Não precisaremos falar mais disso, e eu pensarei nisso o tempo todo, o que pode explicar qualquer lapso das minhas maneiras."), end=True),
    'quiet': N(t("Quiet is the whole trick, and the whole trick is that nobody is. Mind your feet and your breath, and, do forgive me, your haste. A run is very loud.",
                 "Discrição é o truque inteiro, e o truque inteiro é que ninguém a tem. Cuide dos pés e do fôlego, e, perdoe-me, da pressa. Correr é muito barulhento."), end=True),
    'come': N(t("No words. Very restful. I shall remember you fondly, in a general way.", "Sem palavras. Muito repousante. Lembrarei do senhor com carinho, de um modo geral."), end=True),
}, tags=['boss:lamb', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('lamb_heist', 'lamb', {
    'start': N(t("He is asleep in a chair by the window with his cap over his eyes and his hands folded on his knee, the very picture of a man you would not look at twice. A silver whistle hangs at his throat on a grey cord, and pinned under it is a tile of grey glass. The Lookouts sleep at their doors, one with a half-eaten crust in his fist.",
                 "Ele dorme numa cadeira junto à janela, o boné sobre os olhos e as mãos juntas no joelho, a imagem de um homem para quem ninguém olharia duas vezes. Um apito de prata pende do pescoço dele num cordão cinza, e preso sob ele há uma pedra de vidro cinzento. As Sentinelas dormem às portas, uma delas com um naco de pão mordido na mão."), [
        O(t("[Lift the whistle's cord an inch, and slide the Tessera from under it.]", "[Erguer um dedo o cordão do apito e deslizar a Tessera de baixo dele.]"), 'lift', do=['heist'], weight='defining',
          confirm=t("He wakes in ninety seconds and hunts you for seven nights. The Lookouts will remember your walk.",
                    "Ele acorda em noventa segundos e o caça por sete noites. As Sentinelas vão lembrar do seu andar.")),
        O(t("[Put a blanket over his knees, and leave.]", "[Pôr um cobertor nos joelhos dele e ir embora.]"), 'blanket', do=['conscience:+1']),
    ]),
    'lift': N(t("The cord is a little damp. The tile comes loose with no sound at all, which is a good thing, since the whistle is touching your wrist and you can feel it, very faintly, wanting to be blown. Do not.",
                "O cordão está um pouco úmido. A pedra se solta sem som algum, o que é bom, pois o apito toca o seu pulso e dá para sentir, de leve, que quer ser soprado. Não sopre."), end=True),
    'blanket': N(t("In the morning the blanket is folded on the chair, and on top of it a note, in a hand that is hard to remember: Thank you. The left knee, in fact. Do come to dinner. Nobody on the staff can say who delivered it.",
                   "De manhã o cobertor está dobrado na cadeira, e em cima dele um bilhete, numa letra difícil de lembrar: Obrigado. O joelho esquerdo, aliás. Venha jantar. Ninguém da equipe sabe dizer quem o entregou."), end=True),
}, tags=['char:lamb', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))


# Gated choices: every scene shows at least one locked reply (docs/DIALOGUE.md). Appended, so option numbers above never move.
from dialogue_lib import N as _N, O as _O, T as _T  # noqa: E402


def _gate(sid, node, text, go, cond, why, do=(), weight='minor', reply=None, leave=None):
    nodes = next(s for s in SCENES if s['id'] == sid)['nodes']
    if leave:  # the node was an ending: it now waits for a last word
        nodes[node]['end'] = False
        nodes[node]['options'].append(_O(_T(leave), 'end'))
    if reply:
        nodes[go] = _N(_T(reply), end=True)
    nodes[node]['options'].append(_O(_T(text), go, if_=[cond], do=list(do), weight=weight, show=True, why=_T(why)))


_gate('aldric_heist', 'start', ('[Consecrate the open page, so that no hand hurries over it, and go.]', '[Consagrar a página aberta, para que ninguém passe depressa por ela, e ir embora.]'),
      'candle', 'art:consecrate', ('[Consecrate] you have not learned it', '[Consagrar] você não aprendeu essa arte'), do=['esteem:dawn:+2', 'conscience:+1'])
_gate('dorcas_pre', 'start', ('Entry for your record: I learned the waiting from you.', 'Anote aí: foi com a senhora que aprendi a esperar.'),
      'shot', 'line:gunwarden', ('[Gunwardens] you never learned her shot book', '[Atiradores] você não aprendeu o livro de tiro dela'), do=['flag:dorcas_parley', 'conscience:-1'], weight='major')
_gate('dorcas_heist', 'start', ("[Turn her rifle's muzzle from the door with a steady hand, and leave.]", '[Virar o cano do rifle para longe da porta, com a mão firme, e sair.]'),
      'flowers', 'art:steady_aim', ('[Steady Aim] you have not learned it', '[Mira Firme] você não aprendeu essa arte'), do=['conscience:+1'])
_gate('quell_pre', 'start', ("A scholar's note, Magister: I will not use the name against you.", 'Nota acadêmica, Magíster: não vou usar o nome contra o senhor.'),
      'answer', 'line:arcanum', ('[Arcanum] only an enrolled scholar may cite it', '[Arcano] só quem tem matrícula pode citar'), do=['flag:quell_parley', 'conscience:-1'], weight='major')
_gate('quell_heist', 'start', ('[Trace a small binding to hold his page from the draught, and go.]', '[Traçar um pequeno glifo para o vento não levar a página, e sair.]'),
      'mark', 'art:glyph_of_binding', ('[Glyph of Binding] you have not learned it', '[Glifo de Prisão] você não aprendeu essa arte'), do=['conscience:+1'])
_gate('lamb_pre', 'start', ('I had dinner with you first, as you taught. I remember the clause.', 'Jantei com o senhor antes, como ensinou. Lembro a cláusula.'),
      'contract', 'line:nightblade', ('[Nightblades] you never shared his table', '[Lâminas Noturnas] você não se sentou à mesa dele'), do=['flag:lamb_parley', 'conscience:-1'], weight='major')
_gate('lamb_heist', 'start', ('[Vanish from the doorway, so that he wakes to an empty room.]', '[Sumir na soleira, para que ele acorde com o quarto vazio.]'),
      'blanket', 'art:vanish', ('[Vanish] you have not learned it', '[Sumir] você não aprendeu essa arte'), do=['conscience:+1'])
