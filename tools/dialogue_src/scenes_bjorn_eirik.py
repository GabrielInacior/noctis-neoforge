"""Bjornheim Hold: Eirik Honeybeard, mead-brewer, who keeps a bear asleep one spoonful at a time."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def o(en, pt, go, if_=(), do=(), weight='minor', why=None, confirm=None):
    return O(t(en, pt), go, if_=list(if_), do=list(do), weight=weight, show=why is not None, why=t(*why) if why else None, confirm=t(*confirm) if confirm else None)


def n(en, pt, opts=(), speaker=None):
    return N(t(en, pt), list(opts), end=not opts, speaker=speaker)


SCENES = []
CAST = {'eirik': ('Eirik Honeybeard, Mead-brewer', 'bjorn', 'jolly, toasts everything, drink first and talk after; the mead he sends under the hall keeps a mad bear asleep, and the dose is running out')}
FLAGS = {
    'eirik_third_cup': 'The player noticed the third barrel that Eirik never pours for guests.',
    'eirik_brew_known': 'The player brought Eirik nightshade knowing it was bound for a mead.',
    'eirik_last_cup': 'The player had Eirik brew a last cup that let the bear under the hall die in his sleep.',
    'eirik_woke_him': 'The player had Eirik stop the draught so that the bear would wake for one winter.',
    'eirik_keeps_dosing': 'The player helped Eirik keep the bear asleep with a gentler draught.',
}
RIPPLES = {}
RUMOURS = {
    'mead_sleep': ('Never ask Eirik for a cup from the barrel with the black bung; a dog licked the spigot once and slept until Easter.', 'Nunca peça ao Eirik uma caneca do barril de batoque preto; um cachorro lambeu a torneira uma vez e dormiu até a Páscoa.'),
}

T1 = ['char:eirik', 'faction:bjorn', 'kind:arc']

SCENES.append(S('eirik_1', 'eirik', {
    'start': n("Drink first, talk after! This one is heather, this one is pine, and this one killed a bishop, though he was very old and extremely pleased about it. To whom are we drinking?",
               "Beba primeiro, fale depois! Esse é de urze, esse é de pinho, e esse aqui matou um bispo, se bem que ele era muito velho e ficou contentíssimo. A quem bebemos?", [
        o("To the living.", "Aos vivos.", 'living', do=['give:minecraft:honey_bottle*2', 'esteem:bjorn:+2']),
        o("To the dead.", "Aos mortos.", 'dead'),
        o("To whoever that third barrel is for. You have not tapped it for anyone.", "A quem for esse terceiro barril. Você não serviu dele a ninguém.", 'third', do=['flag:eirik_third_cup']),
        o("[Arcanum] To the alchemist. I can smell your still.", "[Arcanum] Ao alquimista. Sinto o cheiro do seu alambique.", 'still', if_=['line:arcanum'], do=['esteem:bjorn:+4'], why=("[Arcanum] only that craft has the nose", "[Arcanum] só esse ofício tem o faro")),
    ]),
    'living': n("The living! An unreliable lot, always getting up and leaving. Take two bottles for the road, and if anyone asks, you were never sober in this house.",
                "Aos vivos! Gente pouco confiável, vivem se levantando e indo embora. Leve duas garrafas para a estrada e, se perguntarem, você nunca esteve sóbrio nesta casa."),
    'dead': n("The dead, who never once complained of the head on a pour. My wife is among them; she would have told you this needs another year, and then she would have finished your cup.",
              "Aos mortos, que nunca reclamaram de espuma. Minha mulher está entre eles; ela diria que isso precisa de mais um ano, e depois terminaria a sua caneca."),
    'third': n("That? Vinegar, a tragedy, a whole summer's bees wasted, I keep it to remind me of humility. You have sharp eyes for a guest, so drink until they are duller.",
               "Esse? Vinagre, uma tragédia, um verão inteiro de abelha jogado fora, guardo para me lembrar da humildade. Você tem olho vivo para um hóspede, então beba até ele embaçar."),
    'still': n("A colleague! Then you know the first law, that everything is a medicine at one spoon and a widow at three. Come and argue with me when you are bored of being healthy.",
               "Colega! Então conhece a primeira lei: tudo é remédio com uma colher e viúva com três. Venha discutir comigo quando se cansar de ter saúde."),
}, tags=T1 + ['arc:1']))

SCENES.append(S('eirik_2', 'eirik', {
    'start': n("Drink first, talk after. Good. I am brewing a winter mead for a customer of delicate nerves and I need nightshade, three good heads of it, and I need the herb-wife not to hear who bought it.",
               "Beba primeiro, fale depois. Isso. Estou fazendo um hidromel de inverno para um freguês de nervos delicados e preciso de beladona, três ramos dos bons, e preciso que a ervanária não saiba quem comprou.", [
        o("I have them on me.", "Trago comigo.", 'paid', if_=['item:noctis:nightshade*3'], do=['take:noctis:nightshade*3', 'give:minecraft:emerald*9', 'flag:eirik_brew_known', 'esteem:bjorn:+6'], why=("[Item] you carry fewer than three nightshade", "[Item] você não traz três de beladona")),
        o("I will find them.", "Eu arrumo.", 'find', do=['quest.start:supply', 'flag:eirik_brew_known']),
        o("Nobody puts nightshade in mead.", "Ninguém põe beladona em hidromel.", 'ask'),
        o("I do not fetch poison for smiling men.", "Não busco veneno para homem sorridente.", 'refuse', do=['esteem:bjorn:-2']),
    ]),
    'ask': n("Nobody puts it in twice, certainly. It is for the colour. You are about to ask what colour, and I am about to pour you something so large that you forget.",
             "Ninguém põe duas vezes, com certeza. É pela cor. Você vai me perguntar que cor, e eu vou lhe servir uma coisa tão grande que você vai esquecer.", [
        o("For the colour, then. I will fetch it.", "Pela cor, então. Eu busco.", 'find', do=['quest.start:supply', 'flag:eirik_brew_known']),
        o("How heavy is this customer?", "Quanto pesa esse freguês?", 'weight'),
        o("Find another fool.", "Arrume outro trouxa.", 'refuse'),
    ]),
    'weight': n("For the first time his hands stop moving. Heavier every year, he says, and then he laughs so that you may pretend he did not say it.",
                "Pela primeira vez as mãos dele param. Mais a cada ano, ele diz, e depois ri para que você possa fingir que ele não disse.", [
        o("Pretend. Agree to fetch it.", "Fingir. Aceitar a encomenda.", 'find', do=['quest.start:supply', 'flag:eirik_brew_known', 'esteem:bjorn:+3']),
        o("Do not pretend. Walk out.", "Não fingir. Ir embora.", 'refuse', do=['rumour:mead_sleep']),
    ], speaker='narrator'),
    'paid': n("Still with the dew on. Nine emeralds, and if anybody ever asks what you sold me, it was parsley, you are a parsley person, I have always said so.",
              "Ainda com orvalho. Nove esmeraldas e, se um dia perguntarem o que você me vendeu, foi salsinha, você tem cara de salsinha, eu sempre disse."),
    'find': n("Under north walls, where nothing healthy would stand. Pick it gloved, carry it downwind, and do not lick your thumb until Sunday.",
              "Debaixo dos muros do norte, onde nada saudável ficaria em pé. Colha de luvas, carregue a favor do vento e não lamba o dedão até domingo."),
    'refuse': n("Then we are friends who have never had this conversation, which is my favourite kind. To your health, and I mean that more than most men do.",
                "Então somos amigos que nunca tiveram essa conversa, que é o meu tipo predileto. À sua saúde, e desejo isso com mais sinceridade do que a maioria."),
}, tags=T1 + ['arc:2', 'needs:flag:seen_eirik_1']))

SCENES.append(S('eirik_3', 'eirik', {
    'start': n("No toast tonight. The third barrel goes under the hall and it puts a thing down there to sleep, and each winter it takes more to do it, and by my sums the dose that holds him through this Yule is the dose that stops his heart. Sit, I want to be told what to do by someone I can blame.",
               "Hoje não tem brinde. O terceiro barril desce para debaixo do salão e põe uma coisa lá embaixo para dormir, a cada inverno precisa de mais e, pelas minhas contas, a dose que o segura até o fim deste Natal é a dose que para o coração. Sente, quero que me diga o que fazer alguém em quem eu possa pôr a culpa.", [
        o("Brew it strong. Let him not wake up.", "Faça forte. Deixe que ele não acorde.", 'last', do=['flag:eirik_last_cup', 'conscience:+2'], weight='defining',
          confirm=("You will have chosen the hour of a man's death while he slept, and nobody will have asked him. This cannot be undone.", "Você terá escolhido a hora da morte de um homem enquanto ele dormia, sem que ninguém perguntasse a ele. Isso não pode ser desfeito.")),
        o("Stop the draught. Let him wake for one winter.", "Pare a poção. Deixe que ele acorde por um inverno.", 'wake', do=['flag:eirik_woke_him', 'quest.start:defence', 'ripple:5d:set_eirik_bear_loud'], weight='major'),
        o("[Item] Cut it with mandrake. It will hold at half the dose.", "[Item] Corte com mandrágora. Segura com metade da dose.", 'gentle', if_=['item:noctis:mandrake*2'], do=['take:noctis:mandrake*2', 'flag:eirik_keeps_dosing', 'conscience:-1'], weight='major', why=("[Item] you carry fewer than two mandrakes", "[Item] você não traz duas mandrágoras")),
        o("[The bear below] Does Ragnvald know what you pour his father?", "[O urso lá embaixo] Ragnvald sabe o que você serve ao pai dele?", 'son', if_=['flag:bjarnulf_is_his_father'], why=("[The bear below] you do not know who sleeps there", "[O urso lá embaixo] você não sabe quem dorme lá")),
    ]),
    'son': n("He carries it down with his own hands and thinks it is honey, because his father always slept well on honey. Seven years he has tucked that bear in, and I will not be the man who tells him what was in the cup.",
             "Ele desce com o barril nas próprias mãos e acha que é mel, porque o pai sempre dormiu bem com mel. Faz sete anos que ele põe aquele urso para dormir, e não vou ser eu a contar o que tinha na caneca.", [
        o("Then spare him the choosing. Make it the last cup.", "Então poupe-o de escolher. Faça dela a última caneca.", 'last', do=['flag:eirik_last_cup', 'conscience:+1'], weight='major'),
        o("It is his father. Stop, and let him have one winter awake.", "O pai é dele. Pare, e dê a ele um inverno acordado.", 'wake', do=['flag:eirik_woke_him', 'quest.start:defence', 'conscience:-1'], weight='major'),
        o("Keep him asleep. I will find you a gentler recipe.", "Mantenha o sono. Eu acho uma receita mais branda.", 'gentle', do=['flag:eirik_keeps_dosing', 'quest.start:supply']),
    ]),
    'last': n("Then I will use the good heather honey, the last my wife strained. A man should not leave on a bad vintage.",
              "Então uso o mel de urze bom, o último que a minha mulher coou. Ninguém devia partir com uma safra ruim."),
    'wake': n("Three days for it to leave his blood, five perhaps. Bar your door, buy wax for your ears, and when you hear him, try to remember that he is only asking where everybody went.",
              "Três dias para sair do sangue dele, cinco talvez. Tranque a porta, compre cera para os ouvidos e, quando o ouvir, tente se lembrar de que ele só está perguntando para onde foi todo mundo."),
    'gentle': n("Mandrake, to carry the weight... yes, and he would dream. I never once thought to give him dreams, what a miserable physician I have been.",
                "Mandrágora, para levar o peso... sim, e ele sonharia. Nunca me ocorreu dar sonhos a ele, que médico miserável eu tenho sido."),
}, tags=T1 + ['arc:3', 'needs:flag:seen_eirik_2']))

SCENES.append(S('eirik_4a', 'eirik', {
    'start': n("He went on the longest night, snoring, and then not snoring, and I sat with him until the second part was certain. Drink first. I find there is nothing to say after.",
               "Ele foi na noite mais longa, roncando, e depois sem roncar, e fiquei com ele até ter certeza da segunda parte. Beba primeiro. Descobri que depois não tem o que falar.", [
        o("Drink with him. In silence.", "Beber com ele. Em silêncio.", 'silent', do=['esteem:bjorn:+8', 'conscience:-1', 'give:noctis:rosewater_vial*3']),
        o("Then we bury him as a jarl.", "Então o enterramos como jarl.", 'bury', do=['quest.start:funeral', 'esteem:bjorn:+5'], weight='major'),
        o("[Esteem 25] Teach me the good one. The one she strained.", "[Estima 25] Me ensine o bom. O que ela coava.", 'recipe', if_=['esteem>=25', '!flag:ragnvald_exposed'], do=['teach:honeyed_mead'], weight='major', why=("[Esteem 25] and only while the Hold keeps its peace", "[Estima 25] e só enquanto o Forte estiver em paz")),
    ]),
    'silent': n("After the fourth cup he puts three vials of his wife's rosewater in front of you, one at a time, very carefully. For the living, he says. An unreliable lot.",
                "Depois da quarta caneca, ele põe na sua frente três frasquinhos da água de rosas da mulher, um por vez, com muito cuidado. Para os vivos, diz. Gente pouco confiável.", speaker='narrator'),
    'bury': n("With the axe, and the ring, and a barrel. Not that barrel. A better one.",
              "Com o machado, o anel e um barril. Não aquele barril. Um melhor."),
    'recipe': n("Heather, well water, patience, and you sing while it boils so the bees do not feel robbed. She had a terrible voice. You must try to sing terribly.",
                "Urze, água de poço, paciência, e você canta enquanto ferve para as abelhas não se sentirem roubadas. Ela tinha uma voz pavorosa. Faça o possível para cantar mal."),
}, tags=T1 + ['arc:4a', 'needs:flag:seen_eirik_3', 'needs:flag:eirik_last_cup']))

SCENES.append(S('eirik_4b', 'eirik', {
    'start': n("Drink first, talk after! He is alive, curse him and bless him, and I have not slept properly since you gave your opinion. What do I owe a person who made my life longer and worse?",
               "Beba primeiro, fale depois! Ele está vivo, maldito e abençoado seja, e eu não durmo direito desde que você deu a sua opinião. O que se deve a quem tornou a nossa vida mais comprida e pior?", [
        o("[He woke] Tell me how the winter went.", "[Ele acordou] Me conte como foi o inverno.", 'woke', if_=['flag:eirik_woke_him'], do=['esteem:bjorn:+6', 'give:noctis:rune_ward*1'], why=("[He woke] the bear was never let wake", "[Ele acordou] o urso não chegou a acordar")),
        o("Silver is customary.", "O costume é prata.", 'silver', do=['give:noctis:silver_ingot*4', 'esteem:bjorn:-2', 'conscience:+1']),
        o("Nothing. Keep him dreaming.", "Nada. Cuide para que ele sonhe.", 'dream', do=['conscience:-1', 'ripple:4d:set_eirik_bear_dreams']),
    ]),
    'woke': n("He broke two chains and then he heard his son singing on the stair, and he lay down to listen, and every night after he lay down to listen. All those years of nightshade, and what he wanted was a bad tenor.",
              "Arrebentou duas correntes, aí ouviu o filho cantando na escada e se deitou para escutar, e toda noite depois se deitou para escutar. Todos esses anos de beladona, e o que ele queria era um tenor ruim."),
    'silver': n("Customary, yes. Four bars, and you will forgive me if I do not make a toast of it.",
                "É o costume, sim. Quatro barras, e você me perdoe se eu não fizer brinde disso."),
    'dream': n("His paws move now. Ragnvald says he is running, and asked me where I think he is running to, and I told him: uphill, my lord, in summer, after someone he likes.",
               "As patas dele se mexem agora. Ragnvald diz que ele está correndo e me perguntou para onde eu acho, e eu disse: morro acima, meu senhor, no verão, atrás de alguém de quem ele gosta."),
}, tags=T1 + ['arc:4b', 'needs:flag:seen_eirik_3', 'needs:!flag:eirik_last_cup']))

FLAGS['eirik_bear_loud'] = 'Set five days after Eirik stopped the draught: the bear under the Mead Hall is awake and the Hold can hear him.'
FLAGS['eirik_bear_dreams'] = 'Set four days after the player told Eirik to keep the bear dreaming: the bear runs in his sleep.'
