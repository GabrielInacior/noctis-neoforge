"""Bjornheim Hold: Gunnhild Oathsinger, skald and teacher, who improves the dead."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def o(en, pt, go, if_=(), do=(), weight='minor', why=None, confirm=None):
    return O(t(en, pt), go, if_=list(if_), do=list(do), weight=weight, show=why is not None, why=t(*why) if why else None, confirm=t(*confirm) if confirm else None)


def n(en, pt, opts=(), speaker=None):
    return N(t(en, pt), list(opts), end=not opts, speaker=speaker)


SCENES = []
CAST = {'gunnhild': ('Gunnhild Oathsinger, Skald', 'bjorn', 'kennings and alliteration, hear it as it was sung; she improves the sagas, and the founder of the Hold died running away; teaches Gehena and the Nemesis')}
FLAGS = {
    'gunnhild_has_truth': 'The player gave Gunnhild a true and unflattering deed to sing.',
    'gunnhild_has_lie': 'The player gave Gunnhild an invented deed, and she took it gladly.',
    'gunnhild_shield_turned': 'The player turned Hallvard\'s shield over and saw the arrow scars on its back.',
    'gunnhild_sang_true': 'The player had Gunnhild sing that the founder Hallvard died running.',
    'gunnhild_kept_saga': 'The player left the saga of Hallvard as Gunnhild had improved it.',
}
RIPPLES = {}
RUMOURS = {
    'player_feared': ('There is a name the young ones will not say after dark, in case its owner is counting.', 'Há um nome que os mais novos não dizem depois de escurecer, caso o dono esteja contando.'),
    'player_mercy': ('There is one who kills the great ones and then stays to close their eyes.', 'Há alguém que mata os grandes e depois fica para lhes fechar os olhos.'),
    'bjorn_saga_false': ('They say the first jarl of Bjornheim took his arrows from behind, and that the skald has always known it.', 'Dizem que o primeiro jarl de Bjornheim levou as flechas pelas costas, e que a escalda sempre soube.'),
}

T1 = ['char:gunnhild', 'faction:bjorn', 'kind:arc']

SCENES.append(S('gunnhild_1', 'gunnhild', {
    'start': n("Hush a moment, I have a drowned man half dressed in verse and if I let go of him he will sink twice. There. Now, wound-bringer, give me something you have done, and hear it as it will be sung.",
               "Silêncio um instante, estou com um afogado meio vestido de verso e, se eu o soltar, ele afunda duas vezes. Pronto. Agora, semeador de feridas, me dê uma coisa que você tenha feito, e ouça como vai ser cantada.", [
        o("I ran from my first fight and was sick in a ditch.", "Fugi da minha primeira briga e vomitei numa vala.", 'truth', do=['flag:gunnhild_has_truth']),
        o("I strangled a troll with its own beard.", "Estrangulei um troll com a própria barba dele.", 'lie', do=['flag:gunnhild_has_lie']),
        o("[Nemesis] There is someone out there who has my death in their songs.", "[Nêmesis] Tem alguém lá fora que já me matou nas canções dele.", 'foe', if_=['nemesis:exists'], why=("[Nemesis] you have no named enemy yet", "[Nêmesis] você ainda não tem inimigo com nome")),
        o("I am not material.", "Não sou matéria de canção.", 'refuse'),
    ]),
    'truth': n("On the ebb of the elk-road, in the ale-dark of a ditch, a stripling gave the soil its due of supper. Terrible! I adore it; nobody ever brings me a true one, they spoil so quickly.",
               "Na vazante da senda dos alces, no breu de cerveja de uma vala, um fedelho pagou à terra o tributo da ceia. Horrível! Adorei; ninguém me traz uma verdadeira, estragam tão depressa.", [
        o("You will leave it as it is?", "Vai deixar como está?", 'leave', do=['esteem:bjorn:+3']),
        o("Give me the version where I win.", "Me dê a versão em que eu venço.", 'improve'),
    ]),
    'lie': n("Beard-bound, breath-bereft, the bridge-brute bowed. I shall make it two trolls, a man will believe two sooner than one.",
             "Barba na goela, bafo sem brio, o bruto da ponte baqueou. Vou pôr dois trolls, as pessoas acreditam em dois mais depressa do que em um."),
    'leave': n("For a week, perhaps. By midsummer the ditch will be a river and by Yule the supper will be an army, for songs are like children and will not stay the size you made them.",
               "Por uma semana, talvez. Em junho a vala será um rio e no Natal a ceia será um exército, porque canção é feito criança, não fica do tamanho em que a gente fez."),
    'improve': n("Then you ran toward the fight and the ditch was full of the fallen. You see how little it takes? Ask me some night how little it took for Hallvard, who founded this hall, and I will change the subject beautifully.",
                 "Então você correu na direção da briga e a vala estava cheia de caídos. Viu como custa pouco? Pergunte uma noite dessas quanto custou para Hallvard, que fundou este salão, e eu vou mudar de assunto lindamente."),
    'foe': n("Then you are already literature. Come to me when you want to know how such people rise, for there is a ladder they climb and every rung of it has a name.",
             "Então você já é literatura. Venha a mim quando quiser saber como essa gente sobe, porque há uma escada e cada degrau dela tem nome."),
    'refuse': n("So said a man in the fourth stanza of the Drowning of Ketil. He is in there for twenty lines, being modest, and then an eel has him.",
                "Foi o que disse um homem na quarta estrofe do Afogamento de Ketil. Ele fica lá vinte versos, sendo modesto, e depois uma enguia o leva."),
}, tags=T1 + ['arc:1']))

SCENES.append(S('gunnhild_2', 'gunnhild', {
    'start': n("At Yule I sing Hallvard First-Jarl, who held the ford alone against ninety with his face to the foe, and his shield has lain three hundred years in the barrow on the point. I want it over the high seat while I sing. Fetch it, barrow-breaker, and carry it face out and do not turn it over.",
               "No Natal eu canto Hallvard Primeiro-Jarl, que guardou o vau sozinho contra noventa, de cara para o inimigo, e o escudo dele está há trezentos anos no túmulo da ponta. Quero esse escudo sobre o assento alto enquanto canto. Traga, arrombador de túmulos, com a face para fora, e não o vire.", [
        o("Face out. I will fetch it.", "Face para fora. Eu trago.", 'barrow', do=['quest.start:relic']),
        o("Why may I not turn it over?", "Por que não posso virar?", 'why'),
        o("[Draugr] The dead answer to me. I will ask him for it.", "[Draugr] Os mortos me respondem. Vou pedir a ele.", 'asked', if_=['line:draugr'], do=['quest.start:relic', 'esteem:bjorn:+4'], why=("[Draugr] only that blood can ask a barrow", "[Draugr] só esse sangue pede algo a um túmulo")),
        o("Rob your own graves.", "Saqueie os seus próprios túmulos.", 'refused', do=['esteem:bjorn:-3']),
    ]),
    'why': n("Because the back of a shield is straps and sweat and no business of poetry. Fetch it, and keep your curiosity on the same side of it as I keep mine.",
             "Porque o avesso de um escudo é correia e suor, e a poesia não tem nada com isso. Traga, e mantenha a sua curiosidade do mesmo lado em que eu mantenho a minha.", [
        o("As you like.", "Como quiser.", 'barrow', do=['quest.start:relic']),
        o("No. I do not carry things I may not look at.", "Não. Não carrego o que não posso olhar.", 'refused'),
    ]),
    'barrow': n("The shield comes off the dead man's chest with a sound like a boot out of mud. The face of it is clean, painted, unmarked by so much as a knife, and it is lighter than it should be, as if something had been at it from behind.",
                "O escudo sai do peito do morto com o som de uma bota saindo da lama. A face está limpa, pintada, sem um risco de faca, e ele pesa menos do que deveria, como se alguma coisa o tivesse roído por trás.", [
        o("Turn it over.", "Virar o escudo.", 'turned', do=['flag:gunnhild_shield_turned'], weight='major'),
        o("Carry it face out, as promised.", "Levar com a face para fora, como prometido.", 'faithful', do=['esteem:bjorn:+6', 'give:noctis:skald_roundshield*1']),
    ], speaker='narrator'),
    'asked': n("He gave it up? And did he say anything? No, do not tell me; a man three centuries dead is under no obligation to scan.",
               "Ele entregou? E disse alguma coisa? Não, não me conte; um homem morto há trezentos anos não tem obrigação de rimar."),
    'turned': n("Eleven arrowheads, rusted into the back of the boards, their broken shafts all pointing the same way. A man who holds a ford with his face to the foe does not carry his shield behind him, unless he is running.",
                "Onze pontas de flecha, enferrujadas no avesso das tábuas, as hastes partidas todas apontando para o mesmo lado. Quem guarda um vau de cara para o inimigo não leva o escudo nas costas, a menos que esteja correndo.", speaker='narrator'),
    'faithful': n("Face out, and not a question behind the eyes. Take this one for your own arm, it has no history at all, which is the most comfortable kind.",
                  "Face para fora, e nenhuma pergunta atrás dos olhos. Fique com este para o seu braço, não tem história nenhuma, que é o tipo mais confortável."),
    'refused': n("Then it will lie there another century, being heroic in the dark. I shall sing at a bare wall.",
                 "Então vai ficar lá mais um século, sendo valente no escuro. Canto para uma parede nua."),
}, tags=T1 + ['arc:2', 'needs:flag:seen_gunnhild_1']))

SCENES.append(S('gunnhild_3', 'gunnhild', {
    'start': n("It is Yule eve and the shield hangs where I wanted it, and you have been looking at it like a man who can count arrows. So. Hallvard ran, he left ninety farmers at the ford and ran, and every child in this hall learned courage from a lie I polish once a year.",
               "É véspera de Natal, o escudo está onde eu queria, e você olha para ele como quem sabe contar flechas. Pois bem. Hallvard fugiu, largou noventa lavradores no vau e fugiu, e toda criança deste salão aprendeu coragem com uma mentira que eu lustro uma vez por ano.", [
        o("Then sing him as he was. Tonight.", "Então cante como ele foi. Hoje.", 'true', do=['flag:gunnhild_sang_true', 'rumour:bjorn_saga_false', 'esteem:bjorn:-5', 'conscience:+1'], weight='major'),
        o("Keep it. They turned out brave.", "Fique com ela. Eles cresceram valentes.", 'kept', do=['flag:gunnhild_kept_saga', 'esteem:bjorn:+4'], weight='major'),
        o("[The bear below] And what do you sing about Bjarnulf?", "[O urso lá embaixo] E o que você canta sobre Bjarnulf?", 'bear', if_=['flag:bjarnulf_is_his_father'], why=("[The bear below] you have not been down that stair", "[O urso lá embaixo] você nunca desceu aquela escada")),
        o("[Frostfang] You are not the only one in the north hiding a sickness.", "[Frostfang] Você não é a única no norte escondendo uma doença.", 'aud', if_=['flag:aud_moon_madness'], why=("[Aud's secret] you know of no other hidden sickness", "[Segredo de Aud] você não sabe de outra doença escondida")),
    ]),
    'bear': n("That he sits in council, grey and great, and that his word is winter law. Seven years of new verses for a man who eats with his face, and they are the best work I have ever done, which is the part I cannot forgive.",
              "Que ele se senta em conselho, grande e grisalho, e que a palavra dele é lei de inverno. Sete anos de versos novos para um homem que come com a cara, e são o melhor trabalho que já fiz, que é a parte que não perdoo.", [
        o("Then stop. Sing both of them true.", "Então pare. Cante os dois de verdade.", 'true', do=['flag:gunnhild_sang_true', 'rumour:bjorn_saga_false', 'ripple:3d:set_gunnhild_hall_asks'], weight='major'),
        o("Then keep singing. The son needs the roof.", "Então continue cantando. O filho precisa do telhado.", 'kept', do=['flag:gunnhild_kept_saga', 'esteem:bjorn:+6'], weight='major'),
    ]),
    'aud': n("Winterwort, in Frostfang? I bought verbs from her once, she pays in words she is afraid of losing. Then you know what a people will do to the thing that shames them, and you may tell me whether I should hand them one.",
             "A Winterwort, em Frostfang? Comprei verbos dela uma vez, ela paga com as palavras que tem medo de perder. Então você sabe o que um povo faz com aquilo que o envergonha, e pode me dizer se devo entregar isso a eles.", [
        o("They can bear more than you think.", "Eles aguentam mais do que você pensa.", 'true', do=['flag:gunnhild_sang_true', 'rumour:bjorn_saga_false', 'conscience:-1'], weight='major'),
        o("They would tear it apart, and you with it.", "Iam despedaçar a verdade, e você junto.", 'kept', do=['flag:gunnhild_kept_saga', 'conscience:-1'], weight='major'),
    ]),
    'true': n("Then hear it as it was. Hallvard ran, oath-heavy, heart-light, and the arrows found the one brave part of him, which was his shield. In the silence afterwards a small girl asks, loudly, what the farmers were called, and I do not know, and I will spend the rest of my life finding out.",
              "Então ouça como foi. Hallvard fugiu, grave de juras, leve de peito, e as flechas acharam a única parte valente dele, que era o escudo. No silêncio depois, uma menina pergunta bem alto como se chamavam os lavradores, e eu não sei, e vou passar o resto da vida descobrindo."),
    'kept': n("Then he holds the ford another winter. I will sing him with his face to the ninety, and at the line about his wounds I will look at you, and you will be the only person alive who hears where I breathe.",
              "Então ele guarda o vau por mais um inverno. Vou cantá-lo de cara para os noventa e, no verso das feridas, vou olhar para você, e você será a única pessoa viva a ouvir onde eu respiro."),
}, tags=T1 + ['arc:3', 'needs:flag:seen_gunnhild_2']))

SCENES.append(S('gunnhild_4a', 'gunnhild', {
    'start': n("Come and see what you have done. The children have a new sport: one plays Hallvard and runs, and the other ninety stand in the snow shouting their names, and they fight over who gets to stay. I have forty-one names so far, out of kitchens and grandmothers.",
               "Venha ver o que você fez. As crianças têm uma brincadeira nova: uma faz o Hallvard e corre, as outras noventa ficam na neve gritando os próprios nomes, e elas brigam para ver quem fica. Já juntei quarenta e um nomes, de cozinhas e de avós.", [
        o("Let me carry word for the rest.", "Deixe que eu vá atrás dos outros.", 'carry', do=['quest.start:funeral', 'esteem:bjorn:+8', 'conscience:-1'], weight='major'),
        o("[Esteem 30] Then teach me the spear-song.", "[Estima 30] Então me ensine o canto da lança.", 'spear', if_=['esteem>=30'], do=['teach:valkyrie_spear'], weight='major', why=("[Esteem 30] the Hold must trust you first", "[Estima 30] primeiro o Forte precisa confiar em você")),
        o("Forty-one is enough for a song.", "Quarenta e um dá uma canção.", 'enough'),
    ]),
    'carry': n("Then knock at the poor doors first, they keep their dead better. Every name you bring me I will give a whole line to itself, with no kenning on it at all, naked as they were born.",
               "Então bata primeiro nas portas pobres, elas guardam melhor os seus mortos. Cada nome que você trouxer ganha um verso inteiro, sem kenning nenhum, nu como nasceu."),
    'spear': n("It is sung over those who stayed when staying was stupid. Plant your feet, find the line where the breath breaks, and throw on the word after it.",
               "É o canto dos que ficaram quando ficar era burrice. Firme os pés, ache o verso onde o fôlego quebra e arremesse na palavra seguinte."),
    'enough': n("For a song, yes. For forty-nine grandmothers, no. Go on, you have done your damage.",
                "Para uma canção, sim. Para quarenta e nove avós, não. Vá, o seu estrago está feito."),
}, tags=T1 + ['arc:4a', 'needs:flag:seen_gunnhild_3', 'needs:flag:gunnhild_sang_true']))

SCENES.append(S('gunnhild_4b', 'gunnhild', {
    'start': n("Accomplice. I find I write faster since there are two of us who know, so I have put you in the Hallvard saga, a stranger who kept the door at his back. Tell me how large you would like to be.",
               "Cúmplice. Descobri que escrevo mais depressa desde que somos dois a saber, então pus você na saga de Hallvard: alguém de fora que guardou a porta às costas dele. Me diga de que tamanho você quer ser.", [
        o("Enormous. Frightening.", "Enorme. De dar medo.", 'big', do=['rumour:player_feared', 'esteem:bjorn:+5', 'conscience:+1'], weight='major'),
        o("Small, and kind to a dog.", "Pequeno, e bom com um cachorro.", 'small', do=['rumour:player_mercy', 'conscience:-1'], weight='major'),
        o("[You gave her the truth] The size of a man being sick in a ditch.", "[Você deu a verdade] Do tamanho de alguém vomitando numa vala.", 'ditch', if_=['flag:gunnhild_has_truth'], do=['esteem:bjorn:+8', 'give:noctis:rune_aegis*1'], why=("[The ditch] you never gave her a true deed", "[A vala] você nunca lhe deu um feito verdadeiro")),
        o("Take me out of it.", "Me tire daí.", 'out'),
    ]),
    'big': n("Gate-shouldered, grave-glutting, a winter with hands. In fifty years some poor devil will have to live up to you.",
             "Ombros de portão, fartura de covas, um inverno com mãos. Daqui a cinquenta anos algum infeliz vai ter de estar à sua altura."),
    'small': n("There is no harder thing to scan than a kind man. I shall give the dog three stanzas and you one.",
               "Não há nada mais difícil de metrificar do que um homem bom. Vou dar três estrofes ao cachorro e uma a você."),
    'ditch': n("Yes. One true stone in the foundation, so that when the rest falls down there is something left to stand on. Take this rune, I cut it for whoever would ask me that.",
               "Sim. Uma pedra verdadeira no alicerce, para que, quando o resto cair, sobre onde pisar. Leve esta runa, talhei para quem me pedisse isso."),
    'out': n("Then there will be a gap in the fourth stanza about your height. People will ask who stood there, and I will enjoy not saying.",
             "Então vai ficar um buraco na quarta estrofe mais ou menos da sua altura. Vão perguntar quem estava ali, e eu vou ter o prazer de não dizer."),
}, tags=T1 + ['arc:4b', 'needs:flag:seen_gunnhild_3', 'needs:flag:gunnhild_kept_saga']))

SCENES.append(S('gunnhild_teach', 'gunnhild', {
    'start': n("Sit on the low bench, ignorance likes to be close to the fire. What would you know: the lords of the red country, the road into it, or the ones who remember your face?",
               "Sente no banco baixo, a ignorância gosta de ficar perto do fogo. O que quer saber: dos senhores do país vermelho, da estrada até lá, ou dos que se lembram do seu rosto?", [
        o("The houses of Gehena.", "As casas de Gehena.", 'houses'),
        o("The road into Gehena.", "A estrada para Gehena.", 'road'),
        o("The ones who remember me.", "Os que se lembram de mim.", 'ladder'),
        o("Another night.", "Outra noite.", 'out'),
    ]),
    'houses': n("Hear it as it was sung: five houses share the blood-land. Court of Thorns, rose-rotten, holds the thorn woods and the red sea; the Pale Dynasty, mirror-misers, hold the ivory wastes; the Cinder Pact holds ember fen and black spire. Those three drink. The Ashen Pack runs on the glacier with fang and hunger, and the Penitent Order kneels in the salt with silver, and neither of those two has a king.",
                "Ouça como foi cantado: cinco casas dividem a terra de sangue. A Corte dos Espinhos, podre de rosas, tem os espinheiros e o mar vermelho; a Dinastia Pálida, avara de espelhos, tem os ermos de marfim; o Pacto de Cinzas tem o brejo ardente e os pináculos negros. Essas três bebem. A Matilha Cinzenta corre na geleira com presa e fome, a Ordem Penitente se ajoelha no sal com prata, e nenhuma dessas duas tem rei.", [
        o("Tell me of the three kings.", "Me fale dos três reis.", 'kings'),
        o("Something else.", "Outra coisa.", 'start'),
        o("That is enough.", "É o bastante.", 'out'),
    ]),
    'kings': n("Ilyra the First wears thorns, and her stone is Royal Garnet. Vael of the Hollow wears nothing you can see twice, and his is Veil Silver. Sareth the Unburnt wears ash, and his is Cinder Opal. To call one, stand at a Pact Altar in that country with the house stone in your off hand. When all three relics make one crown, listen for the wings of the Hollow Seraph.",
               "Ilyra a Primeira veste espinhos, e a pedra dela é a Granada Real. Vael do Oco não veste nada que se veja duas vezes, e a dele é a Prata do Véu. Sareth, o Incombusto, veste cinza, e a dele é a Opala de Cinzas. Para chamar um, pare num Altar do Pacto daquela terra com a pedra da casa na outra mão. Quando as três relíquias virarem uma coroa, escute as asas do Serafim Oco.", [
        o("Something else.", "Outra coisa.", 'start'),
        o("That is enough.", "É o bastante.", 'out'),
    ]),
    'road': n("There is one road and it is a key, the Pilgrim Key, born in two pieces of grief. Kill Vharn the Cinder Tyrant in the Nether, hold his Cinder Heart in your off hand and turn the key there; the heart is eaten. Kill Nyx in the End, hold her Void Eye the same way and turn it again. Then the key is whole, and it wants a door.",
              "A estrada é uma só, e é uma chave: a Chave do Peregrino, nascida de dois lutos. Mate Vharn, o Tirano das Cinzas, no Nether, segure o Coração de Cinzas dele na mão secundária e gire a chave lá; o coração é devorado. Mate Nyx no End, segure o Olho do Vazio do mesmo jeito e gire outra vez. Então a chave está inteira, e quer uma porta.", [
        o("And the door?", "E a porta?", 'door'),
        o("Something else.", "Outra coisa.", 'start'),
    ]),
    'door': n("You build it here, under the honest sky: a standing frame of Profane Obsidian around empty air, two wide and three tall at the least. Touch the key to the frame and count six breaths while the blood climbs. In the red country there is no water, only blood, and no lava, only hellfire, so pack your courage dry. Come back by the same door or by the same key; the Threshold will not answer it.",
              "Você a constrói aqui, debaixo do céu honesto: uma moldura em pé de Obsidiana Profana em volta de ar vazio, com dois de largura e três de altura no mínimo. Encoste a chave na moldura e conte seis fôlegos enquanto o sangue sobe. No país vermelho não há água, só sangue, nem lava, só fogo infernal, então leve a coragem embrulhada. Volte pela mesma porta ou pela mesma chave; o Limiar não responde a ela.", [
        o("Something else.", "Outra coisa.", 'start'),
        o("That is enough.", "É o bastante.", 'out'),
    ]),
    'ladder': n("Whoever kills you earns a name, and then there are six rungs. Fledgling to Prince in the houses, Cub to Ancestor in the packs, Initiate to Grand Master in the orders. There are only so many benches at each height: one at the top, then two, four, six, eight. Kill a man on his bench and another sits down before the cushion is cold.",
                "Quem mata você ganha um nome, e daí são seis degraus. De Neófito a Príncipe nas casas, de Filhote a Ancestral nas matilhas, de Iniciado a Grão-Mestre nas ordens. Há só tantos bancos em cada altura: um no topo, depois dois, quatro, seis, oito. Mate alguém no seu banco e outro se senta antes de a almofada esfriar.", [
        o("What makes each one different?", "O que torna cada um diferente?", 'traits'),
        o("And if they begin to fear me?", "E se começarem a ter medo de mim?", 'fear'),
        o("Something else.", "Outra coisa.", 'start'),
    ]),
    'traits': n("Each has two or three natures, and a nature is a gift, a crack and a tell. The Unburnt walks through fire and weeps at silver; the Coward runs bloodied and comes back whole in two days; the Proud goes mad to hear their name in your mouth. Meet them and you learn the name, survive them and you learn a nature. Ask the gossips too: rumour is only scouting done by old women.",
                "Cada um tem duas ou três naturezas, e natureza é dom, rachadura e sinal. O Incombusto atravessa o fogo e chora diante da prata; o Covarde foge sangrando e volta inteiro em dois dias; o Orgulhoso enlouquece ao ouvir o próprio nome na sua boca. Encontre-os e saberá o nome, sobreviva e saberá uma natureza. Pergunte às faladeiras: boato não passa de espionagem feita por velhas.", [
        o("And if they begin to fear me?", "E se começarem a ter medo de mim?", 'fear'),
        o("Something else.", "Outra coisa.", 'start'),
    ]),
    'fear': n("Beat them, leave them breathing, and fear goes in like frost into a wall. With much of it they hide from the raids, with more they flee their own clan. Some you spare come back with a favour and some with a knife. From the dead, keep the trophy: a named token buys peace from a house or proves a bounty, and it rhymes with nearly everything.",
              "Vença-os, deixe-os respirando, e o medo entra como geada numa parede. Com muito eles se escondem das incursões, com mais fogem do próprio clã. Alguns que você poupa voltam com um favor e outros com uma faca. Dos mortos, guarde o troféu: a lembrança de um nome compra paz de uma casa ou prova uma recompensa, e rima com quase tudo.", [
        o("[Esteem 25] You have a horn on the wall. Teach me to use it.", "[Estima 25] Tem uma trompa na parede. Me ensine a usar.", 'horn', if_=['esteem>=25'], do=['teach:war_horn'], weight='major', why=("[Esteem 25] the skald teaches only friends", "[Estima 25] a escalda só ensina a amigos")),
        o("Something else.", "Outra coisa.", 'start'),
        o("That is enough.", "É o bastante.", 'out'),
    ]),
    'horn': n("Blow from the belly and think of someone who owes you money. When it sounds, the frightened remember which side they are on, and that is the whole of generalship.",
              "Sopre com a barriga e pense em alguém que lhe deve dinheiro. Quando ela soa, os assustados se lembram de que lado estão, e nisso consiste toda a arte da guerra."),
    'out': n("Go then, half-taught. If it kills you, try to do it in a place with good acoustics.",
             "Vá, meio instruído. Se isso matar você, procure morrer num lugar de boa acústica."),
}, tags=['char:gunnhild', 'faction:bjorn', 'arc:9', 'kind:teacher', 'lore', 'needs:flag:seen_gunnhild_1']))

FLAGS['gunnhild_hall_asks'] = 'Set three days after Gunnhild agreed to sing both founder and jarl truly: the Hold has begun asking where its jarl is.'
