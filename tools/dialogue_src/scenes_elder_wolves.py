"""The Seats of the wolves (Phase 5): Dagan the Lean of the Bloodmaw, Oona Who Answers of the Moonhowl and Hesper Rootbound of the Thornhide
(audience, siege and lift), and the quiet lifts of Hrodulf and Bjarnulf, whose audiences and sieges are in their own files.

The three Seats here differ from the vampires' in what the Befriend road asks. Dagan wants to be fed once and to be watched while he eats;
Oona wants her lost name said and the answers she gave sung back; Hesper wants water carried to her roots and nothing cut for a night.
Oona and Hesper have no clan on the Nemesis chart, so the Betray road is a lull: a gift (oil for the lamps, salve for the bark) that puts the Elder
to sleep, after which the Tessera is lifted the way the vampires' are.
"""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {
    'dagan': ('Dagan the Lean, Elder of the Bloodmaw', 'ashen', 'a lean old hunter who has not eaten for a year on purpose; courteous, patient, speaks only of food and distances'),
    'oona': ('Oona Who Answers, Elder of the Moonhowl', 'none', 'a seer who answers whatever is asked of her and has forgotten the one name nobody asked; soft, exact, never finishes the last word'),
    'hesper': ('Hesper Rootbound, Elder of the Thornhide', 'none', 'half tree, half woman, rooted a century in her grove; slow, dry, a gardener\'s humour, hates being called patient'),
}
FLAGS = {
    'dagan_fed': 'the player told Dagan the Lean that they came fed and would not eat his meat (Bond 1)',
    'dagan_owed': 'the player answered what a famine is owed and was given Dagan\'s Tessera (Bond 3)',
    'dagan_parley': 'before the siege the player promised Dagan that his Hunt would eat first',
    'compact_bloodmaw_bond1': 'engine: the player came to Dagan fed (Bond 1 of the Compact with the Bloodmaw)',
    'compact_bloodmaw_bond2': 'engine: the player fed Dagan\'s Hunt four haunches and watched (Bond 2)',
    'compact_bloodmaw_bond3': 'engine: the player answered what a famine is owed and was given Dagan\'s Tessera (Bond 3)',
    'oona_named': 'the player said the name Oona had lost, and was given her Tessera (Bond 3)',
    'compact_moonhowl_bond1': 'engine: the player answered Oona\'s first question (Bond 1 of the Compact with the Moonhowl)',
    'compact_moonhowl_bond2': 'engine: the player sang back Oona\'s answers (Bond 2)',
    'compact_moonhowl_bond3': 'engine: the player said the name Oona had lost and was given her Tessera (Bond 3)',
    'hesper_watered': 'the player carried water to Hesper\'s roots (Bond 2)',
    'compact_thornhide_bond1': 'engine: the player asked Hesper what she would do if she could move (Bond 1 of the Compact with the Thornhide)',
    'compact_thornhide_bond2': 'engine: the player carried water to the roots (Bond 2)',
    'compact_thornhide_bond3': 'engine: the player answered what a tree is owed and was given Hesper\'s Tessera (Bond 3)',
}
RIPPLES = {}
RUMOURS = {}

# ================================================================ Dagan the Lean

SCENES.append(S('dagan_audience', 'dagan', {
    'start': N(t("Wipe your feet on the grass, not the stone; the stone is where we eat. There is a bowl for you. It is not for eating from, it is so that I can see what you do with your hands when there is a bowl. You came a long way. Say how far, and in what state.",
                 "Limpe os pés na grama, não na pedra; a pedra é onde se come. Há uma tigela para você. Não é para comer, é para eu ver o que você faz com as mãos quando há uma tigela. Veio de longe. Diga quanto, e em que estado."), [
        O(t("I came fed, and I will not eat yours.", "Vim alimentado, e não vou comer a sua."), 'fed', do=['flag:dagan_fed', 'bond:bloodmaw:1', 'esteem:ashen:+5']),
        O(t("What do you want from me?", "O que o senhor quer de mim?"), 'want'),
        O(t("I will bring the meat for your Hunt, Dagan.", "Trago a carne para a sua Caçada, Dagan."), 'haunch', if_=['flag:compact_bloodmaw_bond1'], show=True,
          why=t("[Bond] come fed first", "[Laço] venha primeiro alimentado")),
        O(t("Tell me what a famine is owed.", "Diga-me o que se deve a uma fome."), 'owed', if_=['flag:compact_bloodmaw_bond2'], show=True,
          why=t("[Bond] feed his Hunt first", "[Laço] alimente primeiro a Caçada dele")),
    ]),
    'fed': N(t("Fed. Good. A hungry man at my fire takes the first bite with his eyes. You have looked at the bowl as at a bowl. Sit, then. I have not eaten in a year, and it is going very well, and I should like somebody to know.",
               "Alimentado. Bom. Um homem com fome, no meu fogo, dá a primeira mordida com os olhos. Você olhou a tigela como se olha uma tigela. Sente, então. Faz um ano que não como, e vai muito bem, e eu gostaria que alguém soubesse."), [
        O(t("Why a year?", "Por que um ano?"), 'why'),
        O(t("What do you want from me?", "O que o senhor quer de mim?"), 'want'),
    ]),
    'why': N(t("Because the Maw is a thing that eats until there is nothing, and somebody must be shown not to. If the Elder of the Bloodmaw can go a year, a pup can go a night. It is not a lesson. It is only the one that works.",
               "Porque a Goela é coisa que come até não sobrar nada, e alguém precisa ser visto não comendo. Se o Ancião dos Bloodmaw aguenta um ano, um filhote aguenta uma noite. Não é lição. É só a única que funciona."), [
        O(t("What do you want from me?", "O que o senhor quer de mim?"), 'want'),
        O(t("Then I will say nothing more of it.", "Então não digo mais nada."), 'end'),
    ]),
    'want': N(t("Somebody to kill what comes at the Hunt while it hunts, and not eat it. No carcass, no heart. You stand at the edge with your hands full of nothing and let them have all of it. That is the rent. Everything else I can do.",
                "Alguém que mate o que ataca a Caçada enquanto ela caça, e não coma. Nem carcaça, nem coração. Você fica na beira com as mãos cheias de nada e deixa tudo com eles. Esse é o aluguel. O resto eu mesmo faço."), [
        O(t("I did not come to stand with my hands empty. Draw.", "Não vim ficar de mãos vazias. Desembainhe."), 'draw', weight='major'),
        O(t("What does the Hunt eat, then?", "O que a Caçada come, então?"), 'fed'),
        O(t("I will think of it.", "Vou pensar."), 'end'),
    ]),
    'draw': N(t("Then you are hungry, and I was wrong about the bowl. My Hunt will come when I howl, and they are all a good deal thinner than I am, and they have your smell. Mind your back; I will not mind it for you.",
                "Então você está com fome, e eu errei quanto à tigela. A minha Caçada vem quando eu uivar, e todos são bem mais magros do que eu, e já têm o seu cheiro. Cuide das costas; eu não cuido por você."), [
        O(t("[Draw your blade.]", "[Desembainhar a lâmina.]"), 'end', do=['fight'], weight='major'),
        O(t("Not yet.", "Ainda não."), 'start'),
    ]),
    'haunch': N(t("Four haunches, cooked, carried by somebody who does not touch them. I will not touch them either; the Hunt will. You hold the dish and watch every mouthful go down, and you say nothing, and you do not look away. It is the hardest thing a guest can do.",
                  "Quatro pernas, cozidas, levadas por alguém que não toca nelas. Eu também não toco; a Caçada toca. Você segura o prato e vê cada bocado descer, e não diz nada, e não desvia os olhos. É a coisa mais difícil que um convidado pode fazer."), [
        O(t("[Give the Hunt four haunches of beef, and watch.]", "[Dar quatro pernas de boi à Caçada e assistir.]"), 'watched', do=['take:minecraft:cooked_beef*4', 'bond:bloodmaw:2', 'esteem:ashen:+6'], weight='major'),
        O(t("Not tonight, Dagan.", "Hoje não, Dagan."), 'end'),
    ]),
    'watched': N(t("They have eaten it all. You did not look away. In a year of watching, nobody has watched the way you did. I will say what a famine is owed to someone who can ask it, and you can.",
                   "Comeram tudo. Você não desviou os olhos. Em um ano de vigília, ninguém olhou como você olhou. Digo o que se deve a uma fome a quem sabe perguntar, e você sabe."), end=True),
    'owed': N(t("Owed. Ask it like a hunter, not like a debtor. What does a famine want that is not food?",
                "Devido. Pergunte como caçador, não como devedor. O que uma fome quer que não seja comida?"), [
        O(t("To be seen eating by someone who does not flinch.", "Ser vista comendo por alguém que não se encolhe."), 'gift', do=['flag:dagan_owed', 'bond:bloodmaw:3', 'tessera:bloodmaw:given'], weight='major'),
        O(t("To be fed first, and thanked after.", "Ser alimentada primeiro e agradecida depois."), 'wrong', do=['esteem:ashen:-5']),
        O(t("To be put out of its misery.", "Ser poupada da própria miséria."), 'wrong', do=['esteem:ashen:-8']),
    ]),
    'gift': N(t("Without flinching. Yes. That is the whole of it, and not one of my Hunt has ever said it. The glass is in my belt, behind the knife. I have been a little afraid of its weight. Take it to the Hall, and say that Dagan ate at last, with company.",
                "Sem se encolher. Isso. É tudo, e nenhum da minha Caçada jamais disse. O vidro está no meu cinto, atrás da faca. Tive um pouco de medo do peso dele. Leve ao Salão e diga que Dagan comeu enfim, com companhia."), [
        O(t("Take the Tessera.", "Pegar a Tessera."), 'end', do=['heir']),
    ]),
    'wrong': N(t("No. A famine is not a debt, and you have answered as if it were. Watch another meal, and ask me again.",
                 "Não. Uma fome não é dívida, e você respondeu como se fosse. Assista a outra refeição e me pergunte de novo."), end=True),
}, tags=['char:dagan', 'faction:ashen', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('dagan_pre', 'dagan', {
    'start': N(t("You came with a blade drawn and a full stomach. I can smell the bread on you, the cruelest thing anyone has done to me in a month. Say your piece before they eat you; they have not had anyone in a good while.",
                 "Você veio de lâmina na mão e barriga cheia. Sinto o cheiro do pão, a coisa mais cruel que me fizeram em um mês. Diga o que tem a dizer antes que o comam; faz tempo que não têm ninguém."), [
        O(t("Your Hunt eats first, Dagan. That is my word.", "A sua Caçada come primeiro, Dagan. É a minha palavra."), 'word', do=['flag:dagan_parley', 'esteem:ashen:+3', 'conscience:-1'], weight='major'),
        O(t("I will eat the Maw's heart in front of them.", "Vou comer o coração da Goela diante deles."), 'heart', do=['conscience:+1', 'grudge:+3'], weight='major'),
        O(t("Nothing. Come on.", "Nada. Venha."), 'come'),
    ]),
    'word': N(t("Your word is bread. I will keep it at the edge of my mouth the whole time and try, with all my teeth, to kill you anyway.",
                "A sua palavra é pão. Vou mantê-la na ponta da boca o tempo todo e tentar, com todos os dentes, matar você assim mesmo."), end=True),
    'heart': N(t("Then you are the first to say it aloud. I have been waiting for somebody to say it aloud for ninety years. Come and try.",
                 "Então ninguém tinha dito isso em voz alta antes de você. Faz noventa anos que espero alguém dizer. Venha tentar."), end=True),
    'come': N(t("No words. A good hunter closes his mouth before the chase.", "Sem palavras. Bom caçador fecha a boca antes da perseguição."), end=True),
}, tags=['faction:ashen', 'boss:dagan', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('dagan_heist', 'dagan', {
    'start': N(t("He sleeps on his back by the cold hearth, an old lean wolf of a man with his ribs showing and his hands folded on his belly as if holding something warm in. Behind the knife in the belt there is a tile of grey glass. Somewhere in the warren the Hunt is out, and somebody, always, is chewing.",
                 "Ele dorme de costas junto à lareira fria, um velho lobo magro com as costelas à mostra e as mãos dobradas sobre a barriga como se guardasse algo quente. Atrás da faca do cinto há uma pedra de vidro cinzento. Em algum ponto do covil a Caçada saiu, e alguém, sempre, está mastigando."), [
        O(t("[Slide the Tessera from behind the knife.]", "[Tirar a Tessera de trás da faca.]"), 'lift', do=['heist'], weight='defining',
          confirm=t("He wakes in ninety seconds and hunts you for seven nights. Your Prince's Order is spent.",
                    "Ele acorda em noventa segundos e o caça por sete noites. A Ordem do seu Príncipe se gasta.")),
        O(t("[Leave a haunch on the stone, and go.]", "[Deixar uma perna na pedra e ir embora.]"), 'haunch', do=['esteem:ashen:+2', 'conscience:+1']),
    ]),
    'lift': N(t("The knife is warm and the glass is warm behind it. His breath does not change. Do not eat, do not so much as swallow; the whole warren can hear a throat.",
                "A faca está morna e o vidro está morno atrás dela. A respiração dele não muda. Não coma, nem engula; o covil inteiro ouve uma garganta."), end=True),
    'haunch': N(t("It is gone by morning, and the Hunt is quieter than it has been in a year. Dagan says nothing of it, but he lays his place with a second bowl for a week.",
                  "Sumiu de manhã, e a Caçada está mais quieta do que em um ano. Dagan nada diz, mas põe uma segunda tigela na mesa por uma semana."), end=True),
}, tags=['char:dagan', 'faction:ashen', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

# ================================================================ Oona Who Answers

SCENES.append(S('oona_audience', 'oona', {
    'start': N(t("Come in out of the dark, and do not step on the lamps; each one is a question that I have already answered. Sit by the ring. Ask me anything you like, and I will answer it. I always do. It is the one thing I have never been good at not doing.",
                 "Entre, saia do escuro, e não pise nas lamparinas; cada uma é uma pergunta que já respondi. Sente junto ao anel. Pergunte o que quiser, e eu respondo. Sempre respondo. É a única coisa que nunca consegui deixar de fazer."), [
        O(t("Who lit these lamps?", "Quem acendeu estas lamparinas?"), 'lamps'),
        O(t("What do you want from me?", "O que a senhora quer de mim?"), 'want'),
        O(t("I will sing your answers back to you, Oona.", "Vou lhe cantar as suas respostas de volta, Oona."), 'right', if_=['flag:compact_moonhowl_bond1'], show=True,
          why=t("[Bond] answer her question first", "[Laço] responda primeiro à pergunta dela")),
        O(t("Tell me what you have forgotten.", "Diga-me o que a senhora esqueceu."), 'forgot', if_=['flag:compact_moonhowl_bond2'], show=True,
          why=t("[Bond] sing back her answers first", "[Laço] devolva-lhe primeiro as respostas")),
    ]),
    'lamps': N(t("I did. Every one is for somebody who asked a question I could not stop answering, and each of them went home with the answer and not one has come back to say whether it was right. That is what the lamps are: I keep them lit in case.",
                 "Eu acendi. Cada uma é para quem fez uma pergunta que não consegui deixar de responder, e cada um foi para casa com a resposta e nenhum voltou para dizer se estava certa. É isso que são as lamparinas: eu as mantenho acesas, por via das dúvidas."), [
        O(t("I will say whether you were right. Ask me.", "Eu digo se acertou. Pergunte-me."), 'ask'),
        O(t("What do you want from me?", "O que a senhora quer de mim?"), 'want'),
    ]),
    'ask': N(t("Is it true that when the moon is full a wolf thinks it is his own idea? There. Nobody has answered me in eighty years. They have only answered what they thought I meant. Say it as you would say it to a child, and nothing more.",
               "É verdade que, quando a lua está cheia, o lobo acha que a ideia é dele? Pronto. Ninguém me responde há oitenta anos. Só respondem o que acham que quero dizer. Diga como diria a uma criança, e nada mais."), [
        O(t("Yes. And it feels the same either way.", "Sim. E a sensação é a mesma de qualquer modo."), 'first', do=['bond:moonhowl:1']),
        O(t("No. The moon does it, and the wolf lies about it.", "Não. A lua faz, e o lobo mente a respeito."), 'first', do=['bond:moonhowl:1']),
    ]),
    'first': N(t("Oh. Oh, that is an answer, and I like it. Nobody has ever given me one that was only an answer. Come back when you can sing me back three of mine, and I will tell you what I have forgotten.",
                 "Ah. Ah, isso é uma resposta, e gosto dela. Ninguém jamais me deu uma que fosse só resposta. Volte quando puder me cantar de volta três das minhas, e eu direi o que esqueci."), end=True),
    'right': N(t("Three of mine, then. The first was about the moon, the second about the dog, and the third I have not been able to say for a hundred years. Sing them in the right order, with the wrong words, and I shall know whether you were listening.",
                 "Três das minhas, então. A primeira era sobre a lua, a segunda sobre o cão, e a terceira não consigo dizer há cem anos. Cante na ordem certa, com as palavras erradas, e saberei se você escutava."), [
        O(t("[Sing back her three answers, a night's worth.]", "[Cantar de volta as três respostas dela, uma noite inteira.]"), 'sung', do=['bond:moonhowl:2'], weight='major'),
        O(t("Not tonight.", "Hoje não."), 'end'),
    ]),
    'sung': N(t("All three. In the right order, with the wrong words, and it was still the right song. I did not know I wanted to hear them. Stay till the lamps burn down. Then ask me what I have forgotten, because somebody has to hold the other end of it.",
                "As três. Na ordem certa, com as palavras erradas, e ainda assim a canção certa. Não sabia que queria ouvi-las. Fique até as lamparinas baixarem. Depois me pergunte o que esqueci, porque alguém tem de segurar a outra ponta."), end=True),
    'forgot': N(t("There was a name. It was mine; it was the first thing anybody ever said to me that I did not have to answer. I have kept every other word that was said in this ring, and that one has gone from the place where I put it. Say it, if you can, and the circle will close.",
                  "Havia um nome. Era o meu; foi a primeira coisa que alguém me disse a que eu não precisei responder. Guardei todas as outras palavras ditas neste anel, e essa sumiu do lugar onde a pus. Diga, se puder, e o círculo se fecha."), [
        O(t("Ysolt. You were called Ysolt.", "Ysolt. A senhora se chamava Ysolt."), 'gift', do=['flag:oona_named', 'bond:moonhowl:3', 'tessera:moonhowl:given'], weight='major'),
        O(t("Whatever you were called, you answered to it.", "Fosse qual fosse o nome, a senhora atendia."), 'wrong'),
        O(t("I do not know it.", "Não o sei."), 'wrong'),
    ]),
    'gift': N(t("Ysolt. Yes. It was the first word of a lullaby, and I had put it with the answers by mistake. I am Ysolt, and I am a little tired, and the glass is in the ring under the third lamp. Take it to the Hall, and let nobody else ask a question tonight.",
                "Ysolt. Sim. Era a primeira palavra de uma cantiga de ninar, e eu a pusera junto das respostas por engano. Sou Ysolt, e estou um pouco cansada, e o vidro está no anel sob a terceira lamparina. Leve ao Salão, e que ninguém mais pergunte nada esta noite."), [
        O(t("Take the Tessera.", "Pegar a Tessera."), 'end', do=['heir']),
    ]),
    'wrong': N(t("No, that is a good answer to a different question. The lamp does not lean. Think of what you would call somebody who was lost for a hundred years, and ask me again.",
                 "Não, é uma boa resposta para outra pergunta. A lamparina não se inclina. Pense em como chamaria alguém perdido por cem anos e pergunte de novo."), end=True),
    'want': N(t("Somebody to stand in the ring who will not be answered, and who will answer me. It is a small thing, and nobody has asked it. Or somebody to put out the lamps, if that is what you came for; I will not stop you. I will answer what you ask in the dark, too.",
                "Alguém que fique no anel sem ser respondido, e que me responda. É pouco, e ninguém jamais pediu. Ou alguém que apague as lamparinas, se for isso que veio fazer; não o impedirei. Respondo também o que me perguntarem no escuro."), [
        O(t("Then put out your lamps. I came to end you.", "Então apague as lamparinas. Vim acabar com a senhora."), 'draw', weight='major'),
        O(t("Let me pour oil on your lamps, Oona. Rest.", "Deixe-me pôr óleo nas suas lamparinas, Oona. Descanse."), 'oil', do=['take:noctis:beast_oil*1', 'lull'], weight='major'),
        O(t("Tell me about the lamps.", "Fale-me das lamparinas."), 'lamps'),
    ]),
    'oil': N(t("Oil. For me? It is thick; it smells of the kennel. I am very tired, I think. I had not noticed. The ring will keep the questions off while I... I will be right here. I am nearly always... here.",
              "Óleo. Para mim? É grosso; cheira a canil. Estou muito cansada, acho. Não tinha reparado. O anel segura as perguntas enquanto eu... Estarei bem aqui. Quase sempre estou... aqui."), end=True),
    'draw': N(t("Then it is dark, and the hounds will come when the moon says. The one thing I will tell you for free: nothing you do will touch me while it is veiled. Wait until it clears.",
                "Então é escuro, e os cães virão quando a lua disser. A única coisa que digo de graça: nada do que fizer me toca enquanto ela estiver velada. Espere até clarear."), [
        O(t("[Draw your blade.]", "[Desembainhar a lâmina.]"), 'end', do=['fight'], weight='major'),
        O(t("Not yet.", "Ainda não."), 'start'),
    ]),
}, tags=['char:oona', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('oona_pre', 'oona', {
    'start': N(t("Somebody has come to the ring who is not here to ask. I know the sound. Before you begin, I can answer one thing for you, since you are going to spend a good deal of the next few minutes waiting for the moon to clear.",
                 "Alguém veio ao anel que não veio perguntar. Conheço o som. Antes de começar, posso responder uma coisa para você, já que vai passar boa parte dos próximos minutos esperando a lua clarear."), [
        O(t("When does the moon clear?", "Quando a lua clareia?"), 'clear'),
        O(t("I will say it was a good song.", "Direi que foi uma bela canção."), 'song', do=['conscience:-1'], weight='major'),
        O(t("Nothing. Come on.", "Nada. Venha."), 'come'),
    ]),
    'clear': N(t("When the hounds get tired. Each one you put down makes it clear a little sooner. No trick; it is only how I have always counted.",
                 "Quando os cães se cansam. Cada um que você derruba a faz clarear um pouco mais cedo. Não é truque; é só como sempre contei."), end=True),
    'song': N(t("Oh. Well. That is the nicest thing anybody has said to a wolf in a good while. I shall try not to hurt you more than is polite.",
                "Ah. Bem. É a coisa mais gentil que alguém diz a um lobo em muito tempo. Vou tentar não machucar você mais do que é cortês."), end=True),
    'come': N(t("Yes. It is the right answer to nothing.", "Sim. É a resposta certa a nada."), end=True),
}, tags=['boss:oona', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('oona_heist', 'oona', {
    'start': N(t("She sits asleep inside the ring of lamps with her chin on her chest and a tile of grey glass in her lap, under her open hands. The lamps burn low and blue. Somewhere in the dark, very faintly, a hound is saying a word in its sleep, and the word is a question.",
                 "Ela dorme sentada dentro do anel de lamparinas, com o queixo no peito e uma pedra de vidro cinzento no colo, sob as mãos abertas. As lamparinas ardem baixas e azuis. Em algum lugar no escuro, bem de leve, um cão diz uma palavra dormindo, e a palavra é uma pergunta."), [
        O(t("[Lift the Tessera from her lap without making a sound.]", "[Erguer a Tessera do colo dela sem fazer ruído.]"), 'lift', do=['heist'], weight='defining',
          confirm=t("The lamps will wake her in ninety seconds and she will hunt you for seven nights. Hounds follow a question to its end.",
                    "As lamparinas a acordam em noventa segundos e ela o caçará por sete noites. Cães seguem uma pergunta até o fim.")),
        O(t("[Put a lamp back where it has gone out, and leave.]", "[Repor uma lamparina que se apagou, e ir embora.]"), 'lamp', do=['conscience:+1']),
    ]),
    'lift': N(t("Her hands do not close. The glass is warm from her, and as you lift it the lamp nearest her leans toward you, very slightly, as if to ask. Do not answer it.",
                "As mãos dela não se fecham. O vidro está morno dela, e ao erguê-lo a lamparina mais próxima se inclina para você, de leve, como que perguntando. Não responda."), end=True),
    'lamp': N(t("In the morning every lamp is lit, one more than there were. She says nothing of it, but she answers the next three questions a little slower, with her eyes shut.",
                "De manhã todas as lamparinas estão acesas, uma a mais do que havia. Ela nada diz, mas responde às três próximas perguntas um pouco mais devagar, de olhos fechados."), end=True),
}, tags=['char:oona', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

# ================================================================ Hesper Rootbound

SCENES.append(S('hesper_audience', 'hesper', {
    'start': N(t("There is a path, and you are not on it; that is all right, I have not used it since the apple trees were saplings. Watch your feet, because I cannot, and the roots rather like a boot. Sit, if you can find something that does not belong to me. Most things do.",
                 "Há um caminho, e você não está nele; tudo bem, não o uso desde que as macieiras eram mudas. Cuidado com os pés, porque eu não posso, e as raízes gostam de uma bota. Sente, se achar algo que não seja meu. A maioria das coisas é."), [
        O(t("What are you, exactly?", "O que a senhora é, exatamente?"), 'what'),
        O(t("What do you want from me?", "O que a senhora quer de mim?"), 'want'),
        O(t("I will carry water to your roots, Hesper.", "Levo água às suas raízes, Hesper."), 'water', if_=['flag:compact_thornhide_bond1'], show=True,
          why=t("[Bond] ask what she would do if she could move", "[Laço] pergunte o que ela faria se pudesse se mover")),
        O(t("Tell me what a tree is owed.", "Diga-me o que se deve a uma árvore."), 'owed', if_=['flag:compact_thornhide_bond2'], show=True,
          why=t("[Bond] carry water to her roots first", "[Laço] leve primeiro água às raízes dela")),
    ]),
    'what': N(t("I was a woman, and then I stood still at a grove for long enough to be mistaken for a tree, and then for long enough to be right. Do not call me patient. It is only that nothing else is available.",
                "Fui mulher, depois fiquei parada num bosque tempo bastante para me tomarem por árvore, e depois tempo bastante para estarem certos. Não me chame de paciente. É só que não há outra opção."), [
        O(t("What do you want from me?", "O que a senhora quer de mim?"), 'want'),
        O(t("What would you do, if you could move?", "O que a senhora faria, se pudesse se mover?"), 'move', do=['bond:thornhide:1']),
    ]),
    'move': N(t("Go and see whether the sea is where it was. Nobody has asked me that either. You asked before you took anything, and that is the whole of the courtesy a grove requires. Sit. There is a root you may have; it is the one that does not bite.",
                "Ir ver se o mar está onde estava. Isso também ninguém me perguntou. Você perguntou antes de levar qualquer coisa, e é toda a cortesia que um bosque pede. Sente. Há uma raiz que você pode usar; é a que não morde."), [
        O(t("What do you want from me?", "O que a senhora quer de mim?"), 'want'),
        O(t("Thank you.", "Agradeço."), 'end'),
    ]),
    'want': N(t("To be left standing. Somebody to carry water to the roots in a dry summer, and cut nothing for a night, not a twig, not a nail-paring. You would be astonished how few can do that. The rest I look after myself, mostly by not being killed.",
                "Ser deixada de pé. Alguém que leve água às raízes num verão seco e não corte nada por uma noite, nem um graveto, nem uma unha. Você ficaria espantado de ver quão poucos conseguem. O resto eu cuido sozinha, em geral não me deixando matar."), [
        O(t("I did not come to carry water. I brought a flame.", "Não vim levar água. Trouxe uma chama."), 'draw', weight='major'),
        O(t("Let me put salve on your bark. It will take the ache out.", "Deixe-me passar unguento na sua casca. Tira a dor."), 'salve', do=['take:noctis:barkskin_salve*1', 'lull'], weight='major'),
        O(t("I will think of it.", "Vou pensar."), 'end'),
    ]),
    'salve': N(t("Salve. On the north side, there, where the lichen has been at me. It is warm. It is very warm. I am... I think I am going to be quiet for a little. Do not cut anything. I will know. I will know in my sleep.",
                 "Unguento. No lado norte, aí, onde o líquen me roeu. Está morno. Está muito morno. Eu... acho que vou ficar quieta um pouco. Não corte nada. Eu saberei. Saberei dormindo."), end=True),
    'draw': N(t("A flame. Yes. It is what comes, in the end, and I have always liked it better than the axe. My wights will rise when I wake. I cannot walk to you; you will have to walk to me, and I will not make it comfortable.",
                "Uma chama. Sim. É o que vem, no fim, e sempre gostei mais dela que do machado. Os meus espectros se levantam quando eu acordar. Não posso andar até você; terá de andar até mim, e não farei isso confortável."), [
        O(t("[Draw your blade.]", "[Desembainhar a lâmina.]"), 'end', do=['fight'], weight='major'),
        O(t("Not yet.", "Ainda não."), 'start'),
    ]),
    'water': N(t("Three buckets, to the north roots first, then the long one that runs under the stream. A hand laid flat on the bark for as long as it takes to drink. Nothing is said. If you can do it, I will tell you what a tree is owed.",
                 "Três baldes, primeiro nas raízes do norte, depois na comprida que passa sob o riacho. A mão aberta sobre a casca pelo tempo que levar para beber. Nada se diz. Se conseguir, digo o que se deve a uma árvore."), [
        O(t("[Pour a bucket of water over her roots, and wait.]", "[Despejar um balde d'água nas raízes dela e esperar.]"), 'watered', do=['take:minecraft:water_bucket*1', 'flag:hesper_watered', 'bond:thornhide:2'], weight='major'),
        O(t("Not tonight, Hesper.", "Hoje não, Hesper."), 'end'),
    ]),
    'watered': N(t("It goes down slowly and the whole grove drinks. A leaf comes off the nearest oak and lands, very precisely, on your shoulder. It is the nearest she can come to a hand. You have not said a word, and it was exactly the right number.",
                   "Desce devagar e o bosque inteiro bebe. Uma folha se solta do carvalho mais próximo e pousa, com enorme precisão, no seu ombro. É o mais perto que ela chega de uma mão. Você não disse uma palavra, e foi exatamente o número certo."), end=True),
    'owed': N(t("Owed. A tree is owed three things, and the first two are rain and the dark. Name the third, and I will give you what you came for.",
                "Devido. Uma árvore deve receber três coisas, e as duas primeiras são chuva e escuro. Diga a terceira, e lhe dou o que veio buscar."), [
        O(t("That somebody should come back, in the winter, to see that it still stands.", "Que alguém volte, no inverno, para ver se ainda está de pé."), 'gift', do=['bond:thornhide:3', 'tessera:thornhide:given'], weight='major'),
        O(t("Sunlight.", "Luz do sol."), 'wrong'),
        O(t("A name.", "Um nome."), 'wrong'),
    ]),
    'gift': N(t("In winter. Yes; it is the only season in which nobody comes. Every other tree has had that, and I have been envious for a hundred years. The glass is in the crook of the oldest root. Take it to the Hall, and come in January, and bring a lantern.",
                "No inverno. Sim; é a única estação em que ninguém vem. Toda outra árvore já teve isso, e invejo há cem anos. O vidro está na curva da raiz mais velha. Leve ao Salão, e venha em janeiro, e traga uma lanterna."), [
        O(t("Take the Tessera.", "Pegar a Tessera."), 'end', do=['heir']),
    ]),
    'wrong': N(t("No. That is what everyone gives a tree. Think what is given to a thing that stands, and cannot be visited.",
                 "Não. É o que todo mundo dá a uma árvore. Pense no que se dá a uma coisa que fica de pé e não pode ser visitada."), end=True),
}, tags=['char:hesper', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('hesper_pre', 'hesper', {
    'start': N(t("You came with a lit torch and a reason, and I can smell both. A good gardener tells the blight: I do not mind that you are here. I mind how long you take.",
                 "Você veio com tocha acesa e um motivo, e sinto o cheiro dos dois. Um bom jardineiro diz à praga: não me importa que esteja aqui. Importa quanto você demora."), [
        O(t("Your wights are bound to you. Cut them first.", "Os seus espectros estão ligados à senhora. Corto-os primeiro."), 'wights'),
        O(t("I will be quick, Hesper.", "Serei rápido, Hesper."), 'quick', do=['conscience:-1'], weight='major'),
        O(t("Nothing. Come on.", "Nada. Venha."), 'come'),
    ]),
    'wights': N(t("Yes. Each one that stands is a little water for me, and each one that falls takes a little away. It is not a secret. I do not have the sort of heart that keeps them.",
                  "Sim. Cada um que se ergue é um pouco d'água para mim, e cada um que cai leva um pouco. Não é segredo. Não tenho o tipo de coração que os guarda."), end=True),
    'quick': N(t("Fire is quick. Bark is not. It will take a while, and you are a kind visitor to say you will try.",
                 "O fogo é rápido. A casca não. Vai levar um tempo, e é gentil da sua parte dizer que tentará."), end=True),
    'come': N(t("No words. The grove has heard enough of them.", "Sem palavras. O bosque já ouviu o bastante."), end=True),
}, tags=['boss:hesper', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('hesper_heist', 'hesper', {
    'start': N(t("She stands rooted in the middle of the clearing with her eyes closed and a thin ring of frost-white lichen growing slowly over her hands. The tile of grey glass sits in the crook of the oldest root, as an egg sits in a nest. The wights stand in a ring, not breathing.",
                 "Ela está enraizada no meio da clareira de olhos fechados, e um fino anel de líquen branco-gelo cresce devagar sobre as mãos. A pedra de vidro cinzento repousa na curva da raiz mais velha, como um ovo num ninho. Os espectros formam um círculo, sem respirar."), [
        O(t("[Reach into the crook of the root, and lift the Tessera.]", "[Alcançar a curva da raiz e erguer a Tessera.]"), 'lift', do=['heist'], weight='defining',
          confirm=t("The grove will wake her in ninety seconds and she will hunt you for seven nights. Roots remember every step.",
                    "O bosque a acorda em noventa segundos e ela o caçará por sete noites. Raízes lembram de cada passo.")),
        O(t("[Pour a little water on the root, and leave.]", "[Despejar um pouco d'água na raiz, e ir embora.]"), 'water', do=['conscience:+1']),
    ]),
    'lift': N(t("The root is cold and slick, and it gives a little as your fingers close, the way a hand gives when it has decided not to hold. Do not look up. She is not asleep so much as very far away.",
                "A raiz está fria e escorregadia, e cede um pouco quando seus dedos se fecham, do jeito que cede uma mão que decidiu não segurar. Não olhe para cima. Ela não dorme tanto quanto está muito longe."), end=True),
    'water': N(t("By morning there is a small green shoot at the foot of the oldest root. Hesper says nothing of it, and the wights stand a little less straight, as if somebody had told them they might.",
                 "De manhã há um pequeno broto verde ao pé da raiz mais velha. Hesper nada diz, e os espectros ficam um pouco menos eretos, como se alguém lhes tivesse dito que podiam."), end=True),
}, tags=['char:hesper', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

# ================================================================ the quiet lifts of the two who have their own files

SCENES.append(S('hrodulf_heist', 'hrodulf', {
    'start': N(t("He sleeps on his own cairn, a great grey old wolf of a man with a stone in his lap and his back to the wall of the hill. Under his hand, half buried in the snow, there is a tile of grey glass wrapped in a boy's scarf. The Pack is away, and the wind is the only thing that moves.",
                 "Ele dorme no próprio túmulo de pedra, um velho lobo grande e cinzento com uma pedra no colo e as costas contra a parede do morro. Sob a mão dele, meio enterrada na neve, há uma pedra de vidro cinzento embrulhada no lenço de um menino. A Matilha saiu, e o vento é a única coisa que se move."), [
        O(t("[Draw the scarf from under his hand, and lift the Tessera.]", "[Puxar o lenço de sob a mão dele e erguer a Tessera.]"), 'lift', do=['heist'], weight='defining',
          confirm=t("He wakes in ninety seconds and hunts you for seven nights. Your Prince's Order is spent.",
                    "Ele acorda em noventa segundos e o caça por sete noites. A Ordem do seu Príncipe se gasta.")),
        O(t("[Set a stone on the cairn, flat side down, and go.]", "[Pôr uma pedra no túmulo, com o lado chato para baixo, e ir.]"), 'stone', do=['esteem:frostfang:+2', 'conscience:+1']),
    ]),
    'lift': N(t("The scarf comes out like a snake from a drift. Do not look at his face. An alpha who is asleep is still the alpha, and the Pack will smell this on you for a year.",
                "O lenço sai como cobra de um monte de neve. Não olhe para o rosto dele. Um alfa que dorme continua sendo o alfa, e a Matilha vai sentir isso em você por um ano."), end=True),
    'stone': N(t("In the morning the stone is on the cairn, flat side down, and nobody on the hill will say how it got there. The young ones begin to say Eyvind's name again, quietly, with their backs to the wind.",
                 "De manhã a pedra está no túmulo, com o lado chato para baixo, e ninguém no morro diz como chegou ali. Os novos começam a dizer o nome do Eyvind de novo, baixinho, de costas para o vento."), end=True),
}, tags=['char:hrodulf', 'faction:frostfang', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('bjarnulf_heist', 'bjarnulf', {
    'start': N(t("He sleeps at the head of his own board, with his chin in his beard and his horn tipped over on its side, a king dead drunk or only very tired. In the dish before him, among the bones, lies a tile of grey glass. Overhead the hall drinks his health, four hundred of them, and does not hear you.",
                 "Ele dorme à cabeceira da própria mesa, com o queixo na barba e o corno tombado de lado, um rei bêbado de morrer ou só muito cansado. No prato diante dele, entre os ossos, jaz uma pedra de vidro cinzento. Lá em cima o salão bebe à saúde dele, quatrocentos, e não ouve você."), [
        O(t("[Lift the Tessera from the dish.]", "[Erguer a Tessera do prato.]"), 'lift', do=['heist'], weight='defining',
          confirm=t("He wakes in ninety seconds and hunts you for seven nights. Your Prince's Order is spent.",
                    "Ele acorda em noventa segundos e o caça por sete noites. A Ordem do seu Príncipe se gasta.")),
        O(t("[Set the horn upright, and go.]", "[Pôr o corno de pé e ir embora.]"), 'horn', do=['esteem:bjorn:+2', 'conscience:+1']),
    ]),
    'lift': N(t("The glass is cold among the bones and the dish is greasy. Overhead somebody laughs, and the benches shake dust onto your hair. He does not wake. A man who has slept chained for a century has learned not to.",
                "O vidro está frio entre os ossos e o prato é gorduroso. Lá em cima alguém ri, e os bancos fazem cair pó no seu cabelo. Ele não acorda. Quem dorme acorrentado há um século aprendeu a não acordar."), end=True),
    'horn': N(t("In the morning the horn is found standing, and every cup in the hall is turned the right way up. Nobody knows who did it. The Jarl says nothing, but he sleeps a little easier for a week.",
                "De manhã o corno é achado de pé, e todo copo do salão está virado para cima. Ninguém sabe quem foi. O Jarl nada diz, mas dorme um pouco mais tranquilo por uma semana."), end=True),
}, tags=['char:bjarnulf', 'faction:bjorn', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))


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


_gate('dagan_pre', 'start', ('When I find what you smell for, I will fetch you. My word.', 'Quando eu achar o cheiro que você procura, venho buscar você. Palavra.'),
      'word', 'art:bone_crusher', ('[Bone Crusher] you have not learned it', '[Quebra-Ossos] você não aprendeu essa arte'), do=['flag:dagan_parley', 'esteem:ashen:+3', 'conscience:-1'], weight='major')
_gate('dagan_heist', 'start', ('[Set a hot cut by his head, for when he breaks his fast, and go.]', '[Deixar um pedaço quente junto à cabeça, para o fim do jejum, e sair.]'),
      'haunch', 'item:minecraft:cooked_beef*1', ('[Steak] you carry no meat', '[Bife] você não traz carne'), do=['esteem:ashen:+2', 'conscience:+1'])
_gate('oona_pre', 'start', ('I will answer your song with one of mine first.', 'Antes, vou responder à sua canção com uma minha.'),
      'song', 'art:pack_call', ('[Pack Call] you have not learned it', '[Chamado da Matilha] você não aprendeu essa arte'), do=['conscience:-1'], weight='major')
_gate('oona_heist', 'start', ('[Relight the dead lamp from your torch, and leave.]', '[Reacender a lamparina apagada com a sua tocha e sair.]'),
      'lamp', 'item:minecraft:torch*1', ('[Torch] you have no flame to share', '[Tocha] você não tem chama para dar'), do=['conscience:+1'])
_gate('hesper_pre', 'start', ('Whatever falls here, I will plant over it afterward.', 'O que cair aqui, depois eu planto por cima.'),
      'quick', 'art:rejuvenate', ('[Rejuvenate] you have not learned it', '[Rejuvenescer] você não aprendeu essa arte'), do=['conscience:-1'], weight='major')
_gate('hesper_heist', 'start', ('[Bury a bone at the root for the soil, and leave.]', '[Enterrar um osso junto à raiz, para a terra, e sair.]'),
      'water', 'item:minecraft:bone*1', ('[Bone] you have nothing to feed the soil', '[Osso] você não tem com que nutrir a terra'), do=['conscience:+1'])
_gate('hrodulf_heist', 'start', ('[Keep watch on the cold side of the cairn until dawn, then go.]', '[Vigiar o lado frio do túmulo até o amanhecer e então partir.]'),
      'stone', 'art:ice_hide', ('[Ice Hide] you have not learned it', '[Pelagem de Gelo] você não aprendeu essa arte'), do=['esteem:frostfang:+2', 'conscience:+1'])
_gate('bjarnulf_heist', 'start', ('[Carry his horn out of reach of loud hands, set it upright, and go.]', '[Pôr o chifre em pé, longe de mãos barulhentas, e ir embora.]'),
      'horn', 'art:war_horn', ('[War Horn] you have not learned it', '[Trompa de Guerra] você não aprendeu essa arte'), do=['esteem:bjorn:+2', 'conscience:+1'])
