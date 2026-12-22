"""Hrodulf, Alpha of Frostfang: the audience at the cairns, the Challenge, and what an old wolf hands on."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'hrodulf': ('Hrodulf, Alpha of Frostfang', 'frostfang', 'stern, tired, counts his dead in stones; has outlived every war he started and every son he sent to them')}
FLAGS = {
    'compact_frost_bond1': 'engine: the player said the name of Hrodulf\'s third son and promised to say it at the cairn (Bond 1 of the Compact with Frostfang)',
    'compact_frost_bond2': 'engine: the player agreed to carry the truth about the glove down to the longhouse (Bond 2)',
    'compact_frost_bond3': 'engine: the player answered what an alpha who is leaving is owed and was given his Tessera (Bond 3)',
    'hrodulf_owed': 'the player named what Hrodulf is owed: a stone laid flat, and the pack told the truth',
    'hrodulf_blooded': 'Hrodulf marked the player with his own blood at the cairns: the player owes Frostfang one winter',
    'hrodulf_truth': 'the player learned that Hrodulf started the war with House Vesper himself, over a lie he chose to believe',
    'hrodulf_stone_promised': 'before the Challenge the player promised to lay Hrodulf\'s cairn stone',
    'hrodulf_stone_laid': 'after the Challenge the player laid Hrodulf\'s stone beside his sons',
    'hrodulf_pelt_taken': 'after the Challenge the player skinned Hrodulf for a trophy',
}
RIPPLES = {}
RUMOURS = {
    'hrodulf_scar': ('Somebody sat among the old Alpha\'s cairns and came down the hill with his mark on their face.', 'Alguém se sentou entre os túmulos do velho Alfa e desceu o morro com a marca dele no rosto.'),
    'player_mercy': ('There is one who kills the great ones and then stays to close their eyes.', 'Há alguém que mata os grandes e depois fica para lhes fechar os olhos.'),
    'player_cruel': ('There is one for whom killing is not enough; they break what is left afterwards.', 'Há alguém a quem matar não basta; depois ainda quebra o que sobrou.'),
}

SCENES.append(S('hrodulf_audience', 'hrodulf', {
    'start': N(t("Sit on any stone but that one; that one is Eyvind. There are two hundred and six cairns on this hill, and I carried the top stone to every one. Say what you climbed up here to want.",
                 "Sente em qualquer pedra, menos nessa; essa é o Eyvind. Há duzentos e seis túmulos de pedra neste morro, e a pedra de cima de cada um fui eu que carreguei. Diga o que você subiu aqui para querer."), [
        O(t("Who was Eyvind?", "Quem era Eyvind?"), 'sons'),
        O(t("I am Frostfang. I came to see my alpha.", "Sou Frostfang. Vim ver o meu alfa."), 'kin', if_=['line:frost'], show=True,
          why=t("[Frostfang] he is alpha only to his own", "[Frostfang] ele só é alfa dos seus")),
        O(t("I came to measure you before I challenge you.", "Vim medir o senhor antes de desafiá-lo."), 'measure'),
        O(t("I carry no beast. I came to talk, under truce.", "Não carrego fera nenhuma. Vim conversar, sob trégua."), 'hunter', if_=['pact:hunter'], show=True,
          why=t("[Hunter] this is a hunter's question", "[Caçador] essa é pergunta de caçador")),
    ]),
    'sons': N(t("My third. He was fifteen, he had a gap in his teeth and he whistled through it on the trail, which is how the Vesper crossbows found him in the dark. I used to hate them for it. Some winters now I hate the whistling.",
                "O meu terceiro. Tinha quinze anos, uma falha nos dentes, e assobiava por ela na trilha, que foi como as bestas de Vesper o acharam no escuro. Eu odiava os vampiros por isso. Em certos invernos, hoje, eu odeio o assobio."), [
        O(t("How did the war with Vesper begin?", "Como começou a guerra com Vesper?"), 'war'),
        O(t("What do you want, at the end of all these stones?", "O que o senhor quer, no fim de todas essas pedras?"), 'want'),
        O(t("Then avenge him properly. Burn their city.", "Então vingue o menino direito. Queime a cidade deles."), 'burn'),
        O(t("Say his name again. I will say it at the cairn.", "Diga o nome dele de novo. Eu o direi no túmulo."), 'name', do=['bond:frost:1', 'esteem:frostfang:+5']),
    ]),
    'name': N(t("Eyvind. It goes in the snow, not in the ear; the snow keeps it. Say it with your back to the wind and nobody on the hill will turn round. Sit. That stone is the only one warm.",
                "Eyvind. Vai na neve, não no ouvido; a neve guarda. Diga com as costas para o vento e ninguém no morro vai se virar. Sente. Aquela pedra é a única quente."), [
        O(t("What do you want, at the end of all these stones?", "O que o senhor quer, no fim de todas essas pedras?"), 'want'),
        O(t("Thank you, Alpha.", "Agradeço, Alfa."), 'end'),
    ]),
    'kin': N(t("You smell of my snow, so I will speak to you as to a grandchild, meaning rudely. A Frostfang owes the pack three things: its share of the kill, its share of the cold, and its share of the blame. Young ones are always very eager for the first.",
               "Você cheira à minha neve, então vou falar com você como com um neto, quer dizer, sem modos. Um Frostfang deve três coisas à matilha: a parte dele da caça, a parte dele do frio e a parte dele da culpa. Os novos sempre têm muita pressa pela primeira."), [
        O(t("Then give me my share of the blame.", "Então me dê a minha parte da culpa."), 'war'),
        O(t("Teach me how you bear the cold.", "Ensine-me como o senhor aguenta o frio."), 'lesson', if_=['esteem>=25'], show=True,
          why=t("[Esteem 25] he does not waste winter on strangers", "[Estima 25] ele não gasta inverno com estranhos")),
        O(t("What would you have of me, Alpha?", "O que quer de mim, Alfa?"), 'want'),
    ]),
    'measure': N(t("Good. I am shorter than in the songs, my left hip is finished, and I favour the throat on a second lunge. I tell you this freely because every one of them out there on the hill knew it too.",
                   "Bom. Sou mais baixo do que nas canções, meu quadril esquerdo acabou e eu busco a garganta no segundo bote. Conto de graça porque cada um desses aí no morro também sabia."), [
        O(t("[Alpha Howl] Answer me as one alpha to another.", "[Uivo do Alfa] Responda-me de alfa para alfa."), 'howl', if_=['art:alpha_howl'], show=True,
          why=t("[Alpha Howl] you need the art", "[Uivo do Alfa] você precisa da arte")),
        O(t("You sound like a man who wants to lose.", "O senhor fala como quem quer perder."), 'want'),
        O(t("Then I will see you at the altar, old man.", "Então nos vemos no altar, velho."), 'dismissed', do=['esteem:frostfang:-4']),
    ]),
    'howl': N(t("For a while he does not move. Then he answers, low and long, and down in Fang Hold one door after another opens to listen, because nobody has howled back at him in thirty years.",
                "Por um tempo ele não se mexe. Depois responde, grave e comprido, e lá embaixo na Fortaleza uma porta atrás da outra se abre para escutar, porque há trinta anos ninguém uivava de volta para ele."), [
        O(t("Now tell me the truth of the war.", "Agora me conte a verdade sobre a guerra."), 'war'),
        O(t("Now mark me as worth the fight.", "Agora me marque como digno da luta."), 'blood'),
    ], speaker='narrator'),
    'hunter': N(t("Aldric's people. You may keep your silver on; I find it restful when a man's intentions make a noise as he walks. I will answer three questions, and you will carry the answers back to him without improving them.",
                  "Gente do Aldric. Pode ficar com a prata; acho repousante quando as intenções de um homem fazem barulho enquanto ele anda. Respondo três perguntas, e você leva as respostas até ele sem melhorá-las."), [
        O(t("Do your wolves eat children?", "Os seus lobos comem crianças?"), 'children'),
        O(t("Who started the war in the north?", "Quem começou a guerra no norte?"), 'war'),
        O(t("What would end it?", "O que acabaria com ela?"), 'want'),
    ]),
    'children': N(t("Twice in my time, both in famine years. I killed the two who did it with my own jaws and sent their heads to the mothers. Write that down whole, hunter, or do not write it.",
                    "Duas vezes no meu tempo, as duas em anos de fome. Matei os dois que fizeram com as minhas próprias presas e mandei as cabeças às mães. Escreva isso inteiro, caçador, ou não escreva."), [
        O(t("I will write it whole.", "Vou escrever inteiro."), 'end', do=['esteem:frostfang:+6', 'conscience:-1']),
        O(t("I will write the first sentence.", "Vou escrever a primeira frase."), 'end', do=['esteem:frostfang:-12', 'esteem:dawn:+8', 'grudge:+8', 'conscience:+2'], weight='major'),
    ]),
    'war': N(t("My brother was found drained in the Lodge well, with a Vesper glove in his fist. I marched on the strength of that glove. Twenty years later I learned he had bought it at a fair, for a girl, and fallen drunk down a well that was full of leeches. By then there were ninety stones on this hill, and tell me, which of them was I to go and apologise to?",
               "Acharam meu irmão exangue no poço da Casa, com uma luva de Vesper na mão fechada. Marchei por causa daquela luva. Vinte anos depois eu soube que ele a comprara numa feira, para uma moça, e caíra bêbado num poço cheio de sanguessugas. A essa altura já havia noventa túmulos neste morro, e me diga: a qual deles eu devia ir pedir desculpa?"), [
        O(t("To the living ones. Tell them.", "Aos vivos. Conte a eles."), 'tell', do=['flag:hrodulf_truth', 'conscience:-1']),
        O(t("To none. Let the lie hold them up.", "A nenhum. Deixe a mentira sustentá-los."), 'lie', do=['flag:hrodulf_truth', 'conscience:+1', 'esteem:frostfang:+5']),
        O(t("And after knowing, you went on fighting?", "E mesmo sabendo, o senhor continuou lutando?"), 'want', do=['flag:hrodulf_truth']),
    ]),
    'owed': N(t("Owed. The young ones bring me meat and I do not eat it. Say it plainly, as you would to a pup: what does the pack owe the one who walks out of it before he is put down?",
                "Devido. Os novos me trazem carne e eu não como. Diga claro, como a um filhote: o que a matilha deve àquele que sai dela antes de ser derrubado?"), [
        O(t("The top stone laid flat, and its name said once a winter.", "A pedra de cima assentada chata, e o nome dito uma vez a cada inverno."), 'gift', do=['flag:hrodulf_owed', 'bond:frost:3', 'tessera:frost:given'], weight='major'),
        O(t("A grave in Fang Hold, with a roof.", "Uma cova na Fortaleza, com telhado."), 'wrong', do=['esteem:frostfang:-4']),
        O(t("Nothing. A wolf is owed what he takes.", "Nada. Um lobo recebe o que toma."), 'wrong', do=['esteem:frostfang:-8']),
    ]),
    'gift': N(t("Flat side down. Yes. Nobody has ever said that part back to me, and I had begun to think it was only in my head. The glass is under the third cairn from the north, wrapped in Eyvind's scarf. Take it to the Hall, and tell them an alpha laid down his coat on purpose.",
                "Com o lado chato para baixo. Isso. Ninguém jamais me repetiu essa parte, e eu já começava a achar que só existia na minha cabeça. O vidro está debaixo do terceiro túmulo do norte, embrulhado no lenço do Eyvind. Leve ao Salão e diga que um alfa largou o casaco de propósito."), [
        O(t("Take the Tessera.", "Pegar a Tessera."), 'end', do=['heir']),
    ]),
    'wrong': N(t("No. Think about the stones. Nobody put a roof on any one of them. Go and look at the hill again, and come back when it makes sense.",
                 "Não. Pense nas pedras. Ninguém pôs telhado em nenhuma. Vá olhar o morro de novo e volte quando fizer sentido."), end=True),
    'burn': N(t("I have burned it twice. It grows back with better curtains. If that is all the wisdom you brought up the hill, carry it down again.",
                "Já queimei duas vezes. Cresce de novo, com cortinas melhores. Se essa é toda a sabedoria que você trouxe morro acima, leve-a morro abaixo."), end=True),
    'lesson': N(t("You do not bear it. You let it in as far as the ribs and there you stop arguing with it, and it makes a coat of itself. Stand out here with me until your teeth are quiet.",
                  "Não se aguenta. Você deixa o frio entrar até as costelas e ali para de discutir com ele, e ele vira casaco. Fique aqui fora comigo até os seus dentes sossegarem."), [
        O(t("[Stand until dawn.]", "[Ficar até o amanhecer.]"), 'end', do=['teach:ice_hide', 'esteem:frostfang:+4']),
        O(t("Another winter, Alpha.", "Outro inverno, Alfa."), 'want'),
    ]),
    'want': N(t("To be killed by somebody with a use for the pack afterwards. The Law does not let an alpha lie down, he must be put down, and the young ones love me too well to do it. So I ask strangers, I test them, and so far I have been disappointed by surviving.",
                "Ser morto por alguém que tenha o que fazer com a matilha depois. A Lei não deixa um alfa se deitar, ele tem de ser derrubado, e os novos me querem bem demais para isso. Então eu peço a estranhos, ponho-os à prova, e até hoje tive a decepção de sobreviver."), [
        O(t("Mark me. I will owe the pack a winter.", "Marque-me. Eu fico devendo um inverno à matilha."), 'blood'),
        O(t("Then live, and put it right while you can.", "Então viva, e conserte isso enquanto pode."), 'tell'),
        O(t("Tell me what an alpha is owed who is leaving.", "Diga-me o que se deve a um alfa que está indo embora."), 'owed', if_=['flag:compact_frost_bond2'], show=True,
          why=t("[Bond] tell the longhouse the truth first", "[Laço] conte primeiro a verdade à casa comprida")),
        O(t("I am nobody's mercy, old man.", "Não sou a misericórdia de ninguém, velho."), 'dismissed'),
    ]),
    'blood': N(t("He opens his palm on his own eyetooth and draws the thumb across your face from temple to jaw. Every wolf of Frostfang will smell it on you for a year, and will know what was asked of you.",
                 "Ele abre a palma no próprio canino e passa o polegar pelo seu rosto, da têmpora ao maxilar. Todo lobo de Frostfang vai farejar isso em você por um ano, e vai saber o que lhe foi pedido."), [
        O(t("[Keep the mark.]", "[Ficar com a marca.]"), 'end', weight='defining',
          do=['flag:hrodulf_blooded', 'esteem:frostfang:+15', 'esteem:vesper:-10', 'rumour:hrodulf_scar', 'give:noctis:moonsteel*4'],
          confirm=t("You will carry the alpha's blood debt and Vesper will count you among his. This cannot be undone.",
                    "Você vai carregar a dívida de sangue do alfa, e Vesper o contará entre os dele. Isso não pode ser desfeito.")),
        O(t("[Wash it off in the snow.]", "[Lavar na neve.]"), 'end', do=['esteem:frostfang:-6']),
    ], speaker='narrator'),
    'tell': N(t("Tell them. Stand in the longhouse and say that their fathers died of a glove. Come back when you have thought of the sentence that comes after that one; I have been looking for it for forty years.",
                "Contar a eles. Ficar de pé na casa comprida e dizer que os pais deles morreram por uma luva. Volte quando tiver pensado na frase que vem depois dessa; faz quarenta anos que eu a procuro."), [
        O(t("Then I will help you make a peace to say it in.", "Então eu ajudo o senhor a fazer uma paz onde dizê-la."), 'end', do=['quest.start:amends', 'bond:frost:2', 'flag:hrodulf_truth', 'esteem:frostfang:+8', 'conscience:-1'], weight='major'),
        O(t("I have no such sentence.", "Não tenho essa frase."), 'end', do=['esteem:frostfang:+1']),
    ]),
    'lie': N(t("Yes. A man can freeze to death holding up a roof and it is still a roof. You would have made a sorry priest and a serviceable alpha.",
               "É. Um homem pode morrer congelado segurando um telhado, e continua sendo um telhado. Você daria um péssimo padre e um alfa aproveitável."), end=True),
    'dismissed': N(t("Go down by the north path, then. The south one is for people I expect to see again.",
                     "Desça pelo caminho do norte, então. O do sul é para quem eu espero ver de novo."), end=True),
}, tags=['char:hrodulf', 'faction:frostfang', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('hrodulf_pre', 'hrodulf', {
    'start': N(t("Moonsteel on the altar. I heard it ring from the hill, and I put on the good coat. Before we begin, is there anything you want to say while I can still be bothered by it?",
                 "Aço-lunar no altar. Ouvi tinir lá do morro e vesti o casaco bom. Antes de começarmos, quer dizer alguma coisa enquanto ainda dá para me incomodar?"), [
        O(t("When it is done, I will carry your top stone.", "Quando acabar, eu carrego a sua pedra de cima."), 'stone', do=['flag:hrodulf_stone_promised', 'conscience:-1'], weight='major'),
        O(t("You asked me for this.", "Foi o senhor que me pediu isto."), 'asked', if_=['flag:hrodulf_blooded'], show=True,
          why=t("[Blooded] only one who took his mark", "[Marcado] só quem aceitou a marca dele")),
        O(t("I am going to wear you as a coat.", "Vou usar o senhor de casaco."), 'coat', do=['conscience:+1', 'grudge:+4']),
        O(t("Nothing. Come on.", "Nada. Venha."), 'come'),
    ]),
    'stone': N(t("It goes flat side down. They always put them on wrong and then the frost has them over by spring. Good, that was the last thing I was worried about.",
                 "Vai com o lado chato para baixo. Sempre põem errado, e aí a geada derruba antes da primavera. Bom, era a última coisa que me preocupava."), end=True),
    'asked': N(t("I did, and I will not make it easy, or the young ones will say you were given it. Forgive me in advance for your ribs.",
                 "Pedi, e não vou facilitar, ou os novos vão dizer que lhe deram de presente. Perdoe desde já pelas costelas."), end=True),
    'coat': N(t("It itches. My wife complained for fifty years.",
                "Pinica. Minha mulher reclamou por cinquenta anos."), end=True),
    'come': N(t("No words. Eyvind would have liked you; he never knew when to speak either.",
                "Sem palavras. O Eyvind ia gostar de você; ele também nunca sabia a hora de falar."), end=True),
}, tags=['faction:frostfang', 'boss:hrodulf', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('hrodulf_post', 'hrodulf', {
    'start': N(t("The bad hip gave first. He is on his back in the snow with his coat open, breathing steam at the sky and, unmistakably, laughing.",
                 "O quadril ruim cedeu primeiro. Ele está de costas na neve, o casaco aberto, soprando vapor para o céu e, sem sombra de dúvida, rindo."), [
        O(t("What is funny?", "Qual é a graça?"), 'funny'),
        O(t("I promised you a stone. Where does it go?", "Eu lhe prometi uma pedra. Onde ela fica?"), 'place', if_=['flag:hrodulf_stone_promised'], show=True,
          why=t("[Promise] you offered him nothing before the fight", "[Promessa] você não lhe ofereceu nada antes da luta")),
        O(t("[Take the pelt.]", "[Tirar a pele.]"), 'pelt', do=['flag:hrodulf_pelt_taken', 'conscience:+2', 'esteem:frostfang:-25', 'grudge:+15', 'give:noctis:beast_pelt*6', 'rumour:player_cruel'], weight='major'),
        O(t("[Wait with him until it is over.]", "[Esperar com ele até o fim.]"), 'wait', do=['conscience:-1', 'esteem:frostfang:+8']),
    ], speaker='narrator'),
    'funny': N(t("It does not hurt. Ninety years this hip has hurt, and it has stopped. Somebody might have told me how good dying was for it.",
                 "Não dói. Noventa anos esse quadril doeu, e parou. Alguém podia ter me avisado que morrer fazia tão bem para ele."), [
        O(t("What do I tell the pack?", "O que eu digo à matilha?"), 'pack'),
        O(t("[Say nothing. Hold his hand.]", "[Não dizer nada. Segurar a mão dele.]"), 'wait', do=['conscience:-1', 'esteem:frostfang:+8']),
    ]),
    'pack': N(t("That I lost fairly, that the winter remembers, and that whoever wants my chair must carry wood for it first. If they ask about the war with Vesper...",
                "Que perdi limpo, que o inverno lembra, e que quem quiser a minha cadeira vai ter de carregar lenha para ela primeiro. Se perguntarem da guerra com Vesper..."), [
        O(t("I will tell them about the glove.", "Vou contar a eles da luva."), 'glove', if_=['flag:hrodulf_truth'], show=True,
          why=t("[Knows the glove] he never told you how the war began", "[Sabe da luva] ele nunca lhe contou como a guerra começou")),
        O(t("I will tell them you were never wrong.", "Vou dizer que o senhor nunca errou."), 'myth', do=['conscience:+1', 'esteem:frostfang:+12', 'give:noctis:wolfking_torc*1']),
    ]),
    'glove': N(t("Good. Say it in spring, when they have eaten. No man should hear that he was orphaned for nothing on an empty stomach.",
                 "Bom. Diga na primavera, quando tiverem comido. Ninguém deve ouvir de barriga vazia que ficou órfão por nada."), [
        O(t("In spring, Alpha.", "Na primavera, Alfa."), 'end', do=['esteem:frostfang:+6', 'esteem:vesper:+10', 'quest.start:funeral', 'give:noctis:elder_heart*1'], weight='major'),
        O(t("Tonight. They have waited long enough.", "Hoje. Já esperaram demais."), 'end', do=['esteem:frostfang:-10', 'esteem:vesper:+15', 'grudge:+6'], weight='major'),
    ]),
    'myth': N(t("Liar. Good. Take the torc off me, it belongs on a neck that still turns.",
                "Mentiroso. Bom. Tire o torque de mim; o lugar dele é num pescoço que ainda vira."), end=True),
    'place': N(t("Next to Eyvind, on the windward side, so that he can stop being cold. You will carry it up yourself, and on the way down you will whistle, badly.",
                 "Ao lado do Eyvind, do lado do vento, para o menino parar de passar frio. Você sobe com ela nos braços e, na descida, assobia. Mal."), [
        O(t("[Carry the stone up the hill.]", "[Carregar a pedra morro acima.]"), 'end', do=['flag:hrodulf_stone_laid', 'quest.start:funeral', 'give:noctis:wolfking_torc*1', 'esteem:frostfang:+18', 'conscience:-1', 'rumour:player_mercy'], weight='major'),
        O(t("I said that to make you fight well.", "Eu disse aquilo para o senhor lutar bem."), 'end', do=['esteem:frostfang:-8', 'conscience:+1']),
    ]),
    'wait': N(t("It takes until the moon clears the ridge. Somewhere below, one wolf begins to howl, then the Lodge, then Fang Hold, and he is gone before they reach the end of his name.",
                "Demora até a lua passar da crista. Lá embaixo, um lobo começa a uivar, depois a Casa, depois a Fortaleza, e ele se vai antes que cheguem ao fim do nome dele."), end=True, speaker='narrator'),
    'pelt': N(t("It is long work, and the hide is so scarred that the knife keeps finding old wars. When you stand up, the treeline is full of eyes, and not one of them howls.",
                "É trabalho demorado, e o couro tem tantas cicatrizes que a faca vai topando com guerras antigas. Quando você se levanta, a orla do bosque está cheia de olhos, e nenhum deles uiva."), end=True, speaker='narrator'),
}, tags=['faction:frostfang', 'boss:hrodulf', 'phase:post', 'kind:boss', 'needs:flag:boss_hrodulf_slain', 'trigger:boss_post']))
