"""Bjornheim Hold: Jarl Ragnvald Bearclaw, who rules in the name of a father nobody has seen for seven winters."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def o(en, pt, go, if_=(), do=(), weight='minor', why=None, confirm=None):
    return O(t(en, pt), go, if_=list(if_), do=list(do), weight=weight, show=why is not None, why=t(*why) if why else None, confirm=t(*confirm) if confirm else None)


def n(en, pt, opts=(), speaker=None):
    return N(t(en, pt), list(opts), end=not opts, speaker=speaker)


SCENES = []
CAST = {'ragnvald': ('Jarl Ragnvald Bearclaw', 'bjorn', 'booming, warm, swears by his father\'s axe; his father is the mad bear chained under the Mead Hall, and he rules in that name')}
FLAGS = {
    'ragnvald_drank': 'The player drank the full horn at Ragnvald\'s table on first meeting.',
    'ragnvald_heard_knock': 'The player asked Ragnvald about the knocking under the hall floor.',
    'bjarnulf_is_his_father': 'Shared hook: the player knows that the chained bear under the Mead Hall is Bjarnulf the Elder, Ragnvald\'s father.',
    'ragnvald_sworn': 'The player swore silence to Ragnvald about the bear in the cellar.',
    'ragnvald_bought': 'The player sold Ragnvald their silence for silver.',
    'ragnvald_exposed': 'The player told the assembled Hold that Bjarnulf is mad and chained.',
    'ragnvald_lied': 'The player lied to the Hold, swearing that Bjarnulf is sane and rules.',
    'ragnvald_claims': 'The player persuaded Ragnvald to claim the high seat openly in his own name.',
}
RIPPLES = {}
RUMOURS = {
    'bjarnulf_chained': ('The old jarl never died and never ruled; he is under the Mead Hall on four chains, eating an ox every third night.', 'O velho jarl nunca morreu e nunca governou; está debaixo do Salão do Hidromel, em quatro correntes, comendo um boi de três em três noites.'),
    'player_cruel': ('There is one for whom killing is not enough; they break what is left afterwards.', 'Há alguém a quem matar não basta; depois ainda quebra o que sobrou.'),
}

T1 = ['char:ragnvald', 'faction:bjorn', 'kind:arc']

SCENES.append(S('ragnvald_1', 'ragnvald', {
    'start': n("Sit! I killed a bear at Yule with a ham bone, and by my father's axe the ham was the braver of us two. Here is a horn, and here is my table: what is your name worth?",
               "Sente-se! Matei um urso no Natal com um osso de pernil e, pelo machado do meu pai, o pernil foi o mais valente dos dois. Aqui está o chifre, aqui está a mesa: quanto vale o seu nome?", [
        o("Drink the horn to the bottom. Then ask for another.", "Beber o chifre até o fim. Depois pedir outro.", 'drank', do=['flag:ragnvald_drank', 'esteem:bjorn:+4']),
        o("Something is knocking under your floor.", "Tem alguma coisa batendo embaixo do seu assoalho.", 'knock', do=['flag:ragnvald_heard_knock']),
        o("[Bjornheim] The hall stands, cousin.", "[Bjornheim] O salão está de pé, primo.", 'kin', if_=['line:bjorn'], why=("[Bjornheim] only that oath is kin here", "[Bjornheim] só esse Juramento é parente aqui")),
        o("My name is worth more than your ham.", "Meu nome vale mais do que o seu pernil.", 'proud', do=['esteem:bjorn:-2']),
    ]),
    'drank': n("To the bottom, and without coughing! My housecarl Orm wept at his first horn and he is now the most terrible man on the fjord, so there is hope for you as well. Come back when the nights are longer; I will want a friend with a steady throat.",
               "Até o fundo, e sem tossir! Meu huscarl Orm chorou no primeiro chifre e hoje é o homem mais terrível do fiorde, então há esperança para você também. Volte quando as noites esticarem; vou precisar de um amigo de garganta firme."),
    'knock': n("Barrels. Eirik's mead, working in the dark like an ambitious cousin. You will hear it at night and you will think of barrels, and you will be a happier guest for it.",
               "Barris. O hidromel do Eirik, trabalhando no escuro feito primo ambicioso. Você vai ouvir de noite, vai pensar em barris, e vai ser um hóspede mais feliz por isso.", [
        o("Barrels do not rattle chains.", "Barril não arrasta corrente.", 'chains'),
        o("Barrels it is.", "Então são barris.", 'barrels', do=['esteem:bjorn:+2']),
    ]),
    'chains': n("He laughs for a long while, and nobody at the long tables laughs with him. A wise guest counts the laughing, he says at last, and then counts the doors.",
                "Ele ri por um bom tempo, e ninguém nas mesas compridas ri junto. Hóspede sábio conta quem está rindo, diz por fim, e depois conta as portas.", speaker='narrator'),
    'barrels': n("Good. I like a guest who can be told a thing once. There is meat on the second spit and a bench by the fire with your weight in it.",
                 "Ótimo. Gosto de hóspede a quem basta dizer uma vez. Tem carne no segundo espeto e um banco perto do fogo já com a forma do seu peso."),
    'kin': n("Then you know the law of the house: a kinsman eats first and is buried last. Take the place at my left, where my father used to sit when he still came up for supper.",
             "Então conhece a lei da casa: parente come primeiro e é enterrado por último. Fique à minha esquerda, onde o meu pai se sentava quando ainda subia para o jantar."),
    'proud': n("Ha! Then it is expensive, and expensive things are stolen first. Keep a hand on it while you are under my roof.",
               "Ha! Então é caro, e coisa cara é a primeira que roubam. Fique com a mão em cima dele enquanto estiver debaixo do meu teto."),
}, tags=T1 + ['arc:1']))

SCENES.append(S('ragnvald_2', 'ragnvald', {
    'start': n("I want a friend with strong arms and no cousins. Every third night a whole ox goes down the cellar stair at midnight, and the man who used to carry it has lost the use of his left side. Will you carry it?",
               "Quero um amigo de braço forte e sem primos. De três em três noites um boi inteiro desce a escada da adega à meia-noite, e o homem que o carregava perdeu o lado esquerdo do corpo. Você carrega?", [
        o("I will carry it.", "Eu carrego.", 'stair', do=['quest.start:supply']),
        o("What eats an ox in a cellar?", "O que come um boi dentro de uma adega?", 'ask'),
        o("[Bloodmaw] I can smell what is down there. Do not lie to me.", "[Bloodmaw] Sinto o cheiro do que está lá embaixo. Não minta para mim.", 'stair', if_=['line:bloodmaw'], do=['esteem:bjorn:+3'], why=("[Bloodmaw] only that nose could tell", "[Bloodmaw] só esse faro saberia")),
        o("Find another back to break.", "Arrume outras costas para quebrar.", 'refused', do=['esteem:bjorn:-4']),
    ]),
    'ask': n("A guest who asks before lifting. Then lift, and by the bottom step you will have your answer and I will not have had to say it aloud.",
             "Um hóspede que pergunta antes de levantar o peso. Pois levante; no último degrau você terá a resposta e eu não terei precisado dizê-la em voz alta.", [
        o("Shoulder the ox and go down.", "Pôr o boi nos ombros e descer.", 'stair', do=['quest.start:supply']),
        o("Then I would rather not know.", "Então prefiro não saber.", 'refused'),
    ]),
    'stair': n("At the foot of the stair a bear as long as a boat lifts its head against four chains, grey to the eyelids, a jarl's gold ring grown into the flesh of one claw. Ragnvald kneels, pushes the ox forward with his own hands and says, very softly: Good evening, father.",
               "No pé da escada, um urso do tamanho de um barco ergue a cabeça contra quatro correntes, grisalho até as pálpebras, um anel de jarl encravado na carne de uma garra. Ragnvald se ajoelha, empurra o boi com as próprias mãos e diz, baixinho: Boa noite, pai.", [
        o("That is Bjarnulf.", "Esse é Bjarnulf.", 'named', do=['flag:bjarnulf_is_his_father']),
        o("Say nothing. Help him push.", "Não dizer nada. Ajudá-lo a empurrar.", 'push', do=['flag:bjarnulf_is_his_father', 'conscience:-1']),
    ], speaker='narrator'),
    'named': n("That was Bjarnulf. Seven winters ago he came back from a war and could not come back from the bear, and every law I have given this Hold since then I have given in his voice. Swear to me that it stays on these stairs.",
               "Esse foi Bjarnulf. Faz sete invernos que ele voltou de uma guerra e não conseguiu voltar do urso, e toda lei que dei a este Forte desde então eu dei na voz dele. Jure que isso não sobe esta escada.", [
        o("I swear it.", "Eu juro.", 'sworn', do=['flag:ragnvald_sworn', 'esteem:bjorn:+6'], weight='major'),
        o("An oath like that has a price in silver.", "Um Juramento desses tem preço em prata.", 'bought', if_=['conscience>=1'], do=['flag:ragnvald_bought', 'give:noctis:silver_ingot*6', 'esteem:bjorn:-6', 'conscience:+1'], weight='major', why=("[Ruthless] you have not yet learned to sell that", "[Implacável] você ainda não aprendeu a vender isso")),
        o("I will not swear. I will not speak of it either.", "Não vou jurar. Também não vou falar.", 'unsworn'),
    ]),
    'push': n("He does not look at you until the bear has begun to eat. My mother used to say a man shows his house by who he lets see the worst room, he says; now you have seen it, so swear to me.",
              "Ele só olha para você quando o urso começa a comer. Minha mãe dizia que o homem mostra a casa por quem deixa entrar no pior cômodo, diz; você já viu, então jure.", [
        o("I swear it on your mother, then.", "Então juro pela sua mãe.", 'sworn', do=['flag:ragnvald_sworn', 'esteem:bjorn:+8'], weight='major'),
        o("I owe you nothing but the ox.", "Não lhe devo nada além do boi.", 'unsworn'),
    ]),
    'sworn': n("By my father's axe, and by my father. Come up and drink; the worst part of a secret is the first hour of carrying it with someone.",
               "Pelo machado do meu pai, e pelo meu pai. Suba e beba; o pior de um segredo é a primeira hora de carregá-lo a dois."),
    'bought': n("He counts the ingots into your hands one by one, and he does not slap the table. There, he says. Now I know what you weigh.",
                "Ele conta os lingotes na sua mão, um por um, e desta vez não bate na mesa. Pronto, diz. Agora sei quanto você pesa.", speaker='narrator'),
    'unsworn': n("Then I will sleep badly on your account, and I already sleep badly on his. Go up first, and laugh at something as you go, or they will wonder.",
                 "Então vou dormir mal por sua causa, e já durmo mal por causa dele. Suba primeiro, e ria de alguma coisa na subida, ou vão desconfiar."),
    'refused': n("So be it. I will carry it myself, and tomorrow I will tell the hall that I fell off a horse, which is the sort of lie a jarl is permitted.",
                 "Que seja. Carrego eu, e amanhã digo ao salão que caí do cavalo, que é o tipo de mentira permitida a um jarl."),
}, tags=T1 + ['arc:2', 'needs:flag:seen_ragnvald_1']))

SCENES.append(S('ragnvald_3', 'ragnvald', {
    'start': n("The Althing is in my hall tonight and Orm has stood up in front of two hundred people to ask why no man has seen his jarl's face in seven winters. They have turned to you, because you are a stranger and a stranger has no cousin to protect. Orm wants to know: does Bjarnulf rule?",
               "O Althing está no meu salão esta noite e Orm se levantou diante de duzentas pessoas para perguntar por que ninguém vê o rosto do seu jarl há sete invernos. Voltaram-se para você, porque você é de fora, e quem é de fora não tem primo a proteger. Orm quer saber: Bjarnulf governa?", [
        o("Bjarnulf is chained under this floor, and he is mad.", "Bjarnulf está acorrentado debaixo deste chão, e está louco.", 'exposed', do=['flag:bjarnulf_is_his_father', 'flag:ragnvald_exposed', 'esteem:bjorn:-10', 'rumour:bjarnulf_chained', 'grudge:+10'], weight='defining',
          confirm=("The Hold will know what its jarl has hidden for seven winters, and some of them will want the bear dead by morning. This cannot be undone.", "O Forte vai saber o que o seu jarl escondeu por sete invernos, e alguns vão querer o urso morto antes do amanhecer. Isso não pode ser desfeito.")),
        o("I have seen him. He is old, he is well, and he rules.", "Eu o vi. Está velho, está bem, e governa.", 'lie', do=['flag:ragnvald_lied', 'conscience:+1'], weight='major'),
        o("Ask the man who has been ruling.", "Pergunte a quem tem governado.", 'turn'),
        o("[War Cry] Silence them, so that he may speak first.", "[Grito de Guerra] Calar o salão, para que ele fale primeiro.", 'turn', if_=['art:war_cry'], do=['esteem:bjorn:+4'], why=("[War Cry] you need the art", "[Grito de Guerra] você precisa da arte")),
    ]),
    'exposed': n("Nobody shouts. An old woman near the fire takes off her headscarf, then the man beside her takes off his cap, and it goes along the benches like weather until the whole hall is bareheaded. Ragnvald sits down on the floor in front of his father's chair and does not get up.",
                 "Ninguém grita. Uma velha perto do fogo tira o lenço da cabeça, o homem ao lado dela tira o gorro, e aquilo corre pelos bancos feito mau tempo até o salão inteiro estar descoberto. Ragnvald se senta no chão diante da cadeira do pai e não se levanta.", speaker='narrator'),
    'lie': n("Then the hall stands, Orm says slowly, and he says it to you, and he keeps his eyes on you a while after. That night Ragnvald finds you at the well and grips your arm hard enough to bruise: you have made me a liar in two mouths now.",
             "Então o salão está de pé, diz Orm devagar, e diz isso para você, e continua olhando para você um tempo depois. De noite Ragnvald encontra você no poço e aperta o seu braço até marcar: agora eu minto com duas bocas.", [
        o("Then make sure both mouths agree.", "Então cuide para que as duas digam a mesma coisa.", 'liedend', do=['esteem:bjorn:+4']),
        o("Find a way to stop needing the lie.", "Ache um jeito de parar de precisar dela.", 'liedpush', do=['conscience:-1']),
    ]),
    'liedend': n("They will. A jarl's house is built of agreeing mouths, the living and the fed. Go on, the mead is getting old.",
                 "Vão dizer. Casa de jarl se faz de bocas de acordo, as vivas e as alimentadas. Vá, o hidromel está envelhecendo."),
    'liedpush': n("Some winter I will. Not this one; this one he still turns his head when I come down the stair, and I am not ready to be nobody's son.",
                  "Num inverno desses eu acho. Não neste; neste ele ainda vira a cabeça quando desço a escada, e eu ainda não estou pronto para não ser filho de ninguém."),
    'turn': n("Every face swings to him. Ragnvald stands with his hand on the back of the empty high seat, and for the first time since you have known him he has no joke at all: he looks at you the way a man looks at the ice before stepping on it.",
              "Todos os rostos se viram para ele. Ragnvald está de pé com a mão no encosto do assento vazio e, pela primeira vez desde que você o conhece, não tem piada nenhuma: olha para você como um homem olha para o gelo antes de pisar.", [
        o("Claim it in your own name. Tonight.", "Reivindique no seu próprio nome. Esta noite.", 'claims', do=['flag:ragnvald_claims', 'quest.start:succession', 'esteem:bjorn:+8'], weight='major'),
        o("Tell them he is ill and you speak for him.", "Diga que ele está doente e que você fala por ele.", 'lie', do=['flag:ragnvald_lied']),
    ], speaker='narrator'),
    'claims': n("Then hear me, by my father's axe and in no voice but mine! My father cannot sit, so I will, and any man who thinks another should may come and take it from my hands in the snow at dawn. He slaps the high seat so hard the dogs wake up.",
                "Então me ouçam, pelo machado do meu pai e em nenhuma voz que não seja a minha! Meu pai não pode se sentar, então sento eu, e quem achar que deve ser outro que venha tomar das minhas mãos na neve, ao amanhecer. Ele dá um tapa no assento tão forte que os cachorros acordam."),
}, tags=T1 + ['arc:3', 'needs:flag:seen_ragnvald_2']))

SCENES.append(S('ragnvald_4a', 'ragnvald', {
    'start': n("You. I have been a jarl of nothing for nine days and it is restful, a man offers me a horn and wants nothing for it but to watch me drink. They brought my father up into the yard yesterday, in the sun, and I want someone beside me when they decide what to do with him.",
               "Você. Sou jarl de coisa nenhuma há nove dias e é um descanso: um homem me oferece um chifre e só quer me ver beber. Ontem trouxeram o meu pai para o pátio, ao sol, e quero alguém ao meu lado quando decidirem o que fazer com ele.", [
        o("Ask them to let him die on his feet.", "Peça que o deixem morrer de pé.", 'feet', do=['quest.start:funeral', 'conscience:+1'], weight='major'),
        o("Ask them to let him live in the yard, unchained.", "Peça que o deixem viver no pátio, sem correntes.", 'yard', do=['conscience:-1', 'esteem:bjorn:+5'], weight='major'),
        o("[Honeyed Mead] I can make his last days quiet.", "[Hidromel de Mel] Posso deixar os últimos dias dele em paz.", 'yard', if_=['art:honeyed_mead'], do=['esteem:bjorn:+8'], why=("[Honeyed Mead] you need the art", "[Hidromel de Mel] você precisa da arte")),
        o("This is a matter for the Hold.", "Isso é assunto do Forte.", 'alone', do=['esteem:bjorn:-3']),
    ]),
    'feet': n("On his feet, with an axe leaned where he can see it. Carry his ashes to the grove after, friend; you are the only one in this country I have not lied to.",
              "De pé, com um machado encostado onde ele possa ver. Depois leve as cinzas dele ao bosque, amigo; você é a única pessoa nesta terra para quem eu não menti."),
    'yard': n("Then he will grow fat and sleep against the smithy wall, and children will dare each other to touch his paw. It is a poor saga, and I think it is the best one he ever got.",
              "Então ele vai engordar e dormir encostado na parede da ferraria, e as crianças vão apostar quem tem coragem de tocar na pata. É uma saga pobre, e acho que é a melhor que ele já teve."),
    'alone': n("So it is. You opened the door and now you do not care for the draught. Go in peace, there is no honey left for you here.",
               "É. Você abriu a porta e agora não gosta da corrente de ar. Vá em paz, aqui não sobrou mel para você."),
}, tags=T1 + ['arc:4a', 'needs:flag:seen_ragnvald_3', 'needs:flag:ragnvald_exposed']))

SCENES.append(S('ragnvald_4b', 'ragnvald', {
    'start': n("Sit, sit! Orm has been asking the thralls how much meat this house buys, and Orm can count. A man who can count is a great misfortune in a friend, so tell me how you would have me deal with him.",
               "Sente, sente! Orm anda perguntando aos servos quanta carne esta casa compra, e Orm sabe fazer conta. Amigo que sabe fazer conta é uma grande desgraça, então me diga como você lidaria com ele.", [
        o("Bring him down the stair. Let him see.", "Leve-o escada abaixo. Deixe que veja.", 'see', do=['conscience:-1', 'esteem:bjorn:+6', 'give:noctis:bjorn_pendant*1'], weight='major'),
        o("Send him raiding somewhere he will not come back from.", "Mande-o saquear um lugar de onde ele não volte.", 'raid', do=['conscience:+2', 'quest.start:escort', 'rumour:player_cruel'], weight='major'),
        o("[You were paid] Raise my price and I will frighten him.", "[Você foi pago] Aumente o meu preço e eu o assusto.", 'paid', if_=['flag:ragnvald_bought'], do=['give:noctis:silver_ingot*8', 'esteem:bjorn:-5'], why=("[Sold silence] he never bought your mouth", "[Silêncio vendido] ele nunca comprou a sua boca")),
        o("This lie is yours. Keep it.", "Essa mentira é sua. Fique com ela.", 'keep'),
    ]),
    'see': n("An hour later Orm comes back up the stair grey as porridge, and he is carrying the empty meat pan like a relic. Now there are three of us, Ragnvald says, and three men can hold up a roof.",
             "Uma hora depois Orm sobe a escada cinza feito mingau, carregando a gamela vazia como uma relíquia. Agora somos três, diz Ragnvald, e três homens seguram um telhado."),
    'raid': n("A long sea and a short boat, then. He held me over the font when I was named, so I will give him my best cloak to drown in.",
              "Mar comprido e barco curto, então. Foi ele quem me segurou na pia quando me deram o nome, então vou lhe dar a minha melhor capa para se afogar."),
    'paid': n("Eight more, then, and I will enter it in the house book as firewood. It is a terrible thing for a jarl to learn how warm he can be kept.",
              "Mais oito, então, e vou lançar no livro da casa como lenha. É uma coisa terrível um jarl descobrir por quanto consegue se manter aquecido."),
    'keep': n("It is mine. So is he. There are nights I cannot tell which of the two eats more.",
              "É minha. Ele também. Tem noite em que não sei qual dos dois come mais."),
}, tags=T1 + ['arc:4b', 'needs:flag:seen_ragnvald_3', 'needs:!flag:ragnvald_exposed', 'needs:!flag:ragnvald_claims']))

SCENES.append(S('ragnvald_4c', 'ragnvald', {
    'start': n("Jarl Ragnvald, under my own name, with a split lip and two teeth fewer than I had. A man always owes something to whoever told him to stand up, so ask: I am in the dangerous condition of being grateful.",
               "Jarl Ragnvald, com o meu próprio nome, o lábio partido e dois dentes a menos. Sempre se deve alguma coisa a quem nos mandou levantar, então peça: estou na perigosa condição de estar grato.", [
        o("Teach the young ones your horn-call, and me with them.", "Ensine o seu toque de trompa aos jovens, e a mim junto.", 'horn', do=['teach:war_horn', 'esteem:bjorn:+4'], weight='major'),
        o("Take your father out of the chains.", "Tire o seu pai das correntes.", 'father', do=['conscience:-1', 'ripple:7d:set_ragnvald_father_free'], weight='major'),
        o("[Esteem 40] Swear the Hold to my side in any war.", "[Estima 40] Jure o Forte ao meu lado em qualquer guerra.", 'war', if_=['esteem>=40'], do=['quest.start:defence', 'esteem:bjorn:+8'], weight='major', why=("[Esteem 40] the Hold must love you first", "[Estima 40] primeiro o Forte precisa gostar de você")),
        o("I want nothing. Drink your mead.", "Não quero nada. Beba o seu hidromel.", 'nothing'),
    ]),
    'horn': n("Two notes down and one long one up, so that a man lost in snow knows which way the fire is. My father taught it to me with his hand on my chest, and now I will break your ribs with it.",
              "Duas notas descendo e uma comprida subindo, para que o homem perdido na neve saiba de que lado está o fogo. Meu pai me ensinou com a mão no meu peito, e agora vou quebrar as suas costelas com ele."),
    'father': n("A week to build the walls high enough, and then the chains. If he kills me, tell the skald that I was smiling; she will say it whether it is true or not, but I would like it to be true.",
                "Uma semana para levantar os muros, e depois as correntes. Se ele me matar, diga à escalda que eu estava sorrindo; ela vai cantar isso de qualquer jeito, mas eu queria que fosse verdade."),
    'war': n("Any war, any weather, any reason, including bad ones. Bring me a bad one first so that I may practise.",
             "Qualquer guerra, qualquer tempo, qualquer motivo, inclusive os ruins. Traga um ruim primeiro, para eu ir treinando."),
    'nothing': n("A man who wants nothing from a jarl! I shall have you stuffed and set over the door as a marvel.",
                 "Alguém que não quer nada de um jarl! Vou mandar empalhar você e pôr em cima da porta, como prodígio."),
}, tags=T1 + ['arc:4c', 'needs:flag:seen_ragnvald_3', 'needs:flag:ragnvald_claims', 'needs:!flag:ragnvald_exposed']))

FLAGS['ragnvald_father_free'] = 'Set a week after the player asked Ragnvald to unchain his father: Bjarnulf has been taken out of the chains.'
