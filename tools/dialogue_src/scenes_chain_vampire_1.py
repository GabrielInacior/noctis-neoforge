"""The Quiet Rule, part one: the first night, the first feeding, the Prince's test, the lamplighter and his letter."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []

CAST = {
    'lucan': ('Lucan Ravenscar, your sire', 'vesper', 'patient, witty and tired; jokes like a man balancing accounts; loves you and uses you, and admits both'),
    'seraphine': ('Prince Seraphine Black', 'vesper', 'young Prince of a Vesper city; precise, bright, terror dressed as law; quotes statutes she wrote herself'),
    'edmund': ('Edmund Pike, lamplighter', 'none', 'your mortal friend; plain-spoken, stubborn, funny when frightened; lights ninety-one lamps a night'),
    'cassian': ('Cassian Thorne, Reeve', 'vesper', 'hearty, generous, a man who remembers your birthday; sells his own people to the Dawn Order'),
}
FLAGS = {
    'vamp_initiated': 'The player has passed the first night with their sire and accepted the Quiet Rule.',
    'chv_defiant_first': 'On the first night the player told Lucan they never asked for this.',
    'chv_grateful_first': 'On the first night the player thanked Lucan for the Embrace.',
    'chv_fed_stranger': 'The first feeding was an unwilling stranger.',
    'chv_fed_killed': 'The first feeding killed the one fed upon.',
    'chv_fed_criminal': 'The first feeding was a wife-beater chosen as deserving.',
    'chv_fed_volunteer': 'The first feeding was a consumptive seamstress who consented.',
    'chv_fed_animal': 'The player refused human blood on the first hunt and fed on a dray horse.',
    'chv_fed_sire': 'The first feeding was from Lucan, which binds the player closer to him.',
    'chv_breach_bought': 'The chambermaid who saw a feeding was paid and shipped to the coast alive.',
    'chv_breach_dead': 'The chambermaid who saw a feeding was killed for the Prince.',
    'chv_breach_dominated': 'The chambermaid who saw a feeding had the night taken out of her head.',
    'chv_breach_lied': 'The player told the Prince the chambermaid was dead while she lived.',
    'chv_edmund_cut': 'The player broke with Edmund cruelly so that he would stop looking for them.',
    'chv_edmund_hidden': 'The player told Edmund the truth and kept him as a secret friend.',
    'chv_edmund_turned': 'The player gave Edmund the Embrace without the Prince\'s leave.',
    'chv_edmund_freed': 'The player sent Edmund out of the city with money and no explanation.',
    'chv_edmund_letter': 'A letter from Edmund has arrived (set days later by a ripple).',
    'chv_letter_answered': 'The player wrote back to Edmund.',
    'chv_letter_burned': 'The player burned Edmund\'s letter unanswered.',
}
RIPPLES = {}
RUMOURS = {}

# ------------------------------------------------------------------ 1. the first night
SCENES.append(S('chv_1', 'lucan', {
    'start': N(t("You died on a Thursday, which I thought showed some restraint. Sit up slowly; the first hour, the body argues with its new landlord.",
                 "Você morreu numa quinta-feira, o que achei de bom tom. Sente-se devagar; na primeira hora o corpo discute com o novo inquilino."), [
        O(t("I did not ask for this.", "Eu não pedi isso."), 'unasked', do=['flag:chv_defiant_first']),
        O(t("What is that sound? It is coming from the walls.", "Que barulho é esse? Vem das paredes."), 'heart'),
        O(t("Thank you. I was dying anyway.", "Agradeço. Eu já estava morrendo."), 'thanks', do=['flag:chv_grateful_first', 'conscience:+1']),
        O(t("[Lilin] There is Blood on your words. You planned me for years.", "[Lilin] Há Sangue nas suas palavras. Você me planejou por anos."), 'planned',
          if_=['line:lilin'], show=True, why=t("[Lilin Coven] only the Coven hears intent in the blood", "[Sabá Lilin] só o Sabá ouve a intenção no sangue")),
    ]),
    'unasked': N(t("No one does. I did not ask either, and the woman who did it to me had the manners to be hanged before I could thank her.",
                   "Ninguém pede. Eu também não pedi, e a mulher que fez isso comigo teve a delicadeza de ser enforcada antes que eu pudesse agradecer."), [
        O(t("Then why do it to me?", "Então por que fez comigo?"), 'why'),
        O(t("I will hate you for this.", "Vou odiar você por isso."), 'hate'),
    ]),
    'heart': N(t("The scullery girl, two floors down. Eighty-four beats a minute, and a slight murmur on the left; by Sunday you will know her by ear, and by Monday you will want to.",
                 "A moça da copa, dois andares abaixo. Oitenta e quatro batidas por minuto e um sopro leve à esquerda; até domingo você a reconhecerá de ouvido, e na segunda vai querer."), [
        O(t("And if I go down there now?", "E se eu descer até lá agora?"), 'rules'),
        O(t("Why me? Why any of this?", "Por que eu? Por que tudo isso?"), 'why'),
    ]),
    'thanks': N(t("Consumption, yes. You coughed into a handkerchief at the opera and apologised to it. I have buried three hundred people and not one of them was polite to their own death.",
                  "Tísica, sim. Você tossiu num lenço na ópera e pediu desculpas a ele. Enterrei trezentas pessoas e nenhuma foi educada com a própria morte."), [
        O(t("So you took me because I was polite.", "Então me escolheu porque fui educado."), 'why'),
        O(t("Tell me what I owe.", "Diga o que eu devo."), 'rules'),
    ]),
    'planned': N(t("Four years. I paid your landlord, lost you two suitors and once, God forgive me, arranged for it to rain on your way home so you would take my carriage. You will find I am unbearably thorough.",
                   "Quatro anos. Paguei seu senhorio, afastei dois pretendentes e uma vez, Deus me perdoe, fiz chover no seu caminho para que aceitasse a minha carruagem. Vai descobrir que sou insuportavelmente minucioso."), [
        O(t("That is monstrous.", "Isso é monstruoso."), 'why'),
        O(t("Then tell me what you built me for.", "Então diga para que me construiu."), 'rules', do=['esteem:+2']),
    ]),
    'why': N(t("Because a house like ours rots from the top, and I want someone at my back who still flinches. I love you, which is inconvenient, and I intend to use you, which is not.",
               "Porque uma casa como a nossa apodrece pela cabeça, e eu quero às minhas costas alguém que ainda estremeça. Eu amo você, o que é inconveniente, e pretendo usar você, o que não é."), [
        O(t("At least you admit it.", "Pelo menos você admite."), 'rules'),
        O(t("Then tell me the rules, so I know which to break.", "Então me diga as regras, para eu saber quais quebrar."), 'rules', do=['conscience:+1']),
    ]),
    'hate': N(t("For forty years, perhaps sixty. Then one winter you will need someone who remembers your mother's voice, and there will be nobody left but me.",
                "Por quarenta anos, talvez sessenta. Então, num inverno, vai precisar de alguém que se lembre da voz da sua mãe, e não vai restar ninguém além de mim."), [
        O(t("The rules. Now.", "As regras. Agora."), 'rules'),
    ]),
    'rules': N(t("Three: mortals do not know, mortals do not see, and when one of them sees, you make it untrue before the Prince makes you untrue. Everything else in our law is commentary.",
                 "Três: os mortais não sabem, os mortais não veem, e quando um deles vê, você faz com que não seja verdade antes que o Príncipe faça com que você não seja. O resto da nossa lei é comentário."), [
        O(t("I can keep that.", "Posso cumprir isso."), 'sworn', do=['flag:vamp_initiated', 'esteem:vesper:+3', 'give:noctis:blood_vial*2']),
        O(t("And if the truth is worth more than the Masquerade?", "E se a verdade valer mais do que a Máscara?"), 'doubt', do=['flag:vamp_initiated', 'conscience:-1']),
    ]),
    'sworn': N(t("Good. Two vials; drink one before you meet anyone you like. Tomorrow you hunt, and tonight you may weep, which is traditional and entirely your own affair.",
                 "Ótimo. Dois frascos; beba um antes de encontrar alguém de quem goste. Amanhã você caça, e hoje pode chorar, o que é tradição e assunto inteiramente seu."), end=True),
    'doubt': N(t("Then you will be a very interesting fledgling for a very short time. Keep the question, child of mine; only do not say it above a whisper for the first hundred years.",
                 "Então você será um neófito muito interessante por muito pouco tempo. Guarde a pergunta, cria minha; só não a diga acima de um sussurro nos primeiros cem anos."), end=True),
}, tags=['kind:chain', 'faction:vesper', 'char:lucan', 'arc:1', 'needs:pact:vampire']))

# ------------------------------------------------------------------ 2. the first feeding
SCENES.append(S('chv_2', 'lucan', {
    'start': N(t("Four doors, and behind each a supper. A drunk porter on Gallows Lane, a man who breaks his wife's fingers, a seamstress coughing her life out, and in the stable a dray horse named Bishop. Choose.",
                 "Quatro portas, e atrás de cada uma uma ceia. Um carregador bêbado no Beco da Forca, um homem que quebra os dedos da esposa, uma costureira tossindo a vida fora e, na estrebaria, um cavalo de tração chamado Bispo. Escolha."), [
        O(t("The porter. A stranger is easiest.", "O carregador. Um estranho é mais fácil."), 'porter'),
        O(t("The man with the wife.", "O homem da esposa."), 'brute', do=['conscience:+1']),
        O(t("The seamstress, if she will have me.", "A costureira, se ela me aceitar."), 'seamstress', do=['conscience:-1']),
        O(t("None of them.", "Nenhum deles."), 'refuse'),
    ]),
    'porter': N(t("He smells of gin and a daughter's ribbon he keeps in his coat. Halfway through he says her name, and the heartbeat under your mouth begins to stumble.",
                  "Ele cheira a gim e a uma fita da filha que guarda no casaco. No meio ele diz o nome dela, e o coração sob a sua boca começa a tropeçar."), [
        O(t("Stop. Now, while I still can.", "Parar. Agora, enquanto ainda consigo."), 'porter_lives', do=['flag:chv_fed_stranger']),
        O(t("Finish.", "Terminar."), 'porter_dies', do=['flag:chv_fed_stranger', 'flag:chv_fed_killed', 'conscience:+2'], weight='major'),
        O(t("[Gaze of Command] Hold his heart steady until I am done.", "[Olhar de Comando] Manter o coração dele firme até eu terminar."), 'porter_lives',
          if_=['art:gaze_of_command'], show=True, why=t("[Gaze of Command] you have not learned it", "[Olhar de Comando] você ainda não aprendeu"), do=['flag:chv_fed_stranger', 'conscience:-1']),
    ], speaker='narrator'),
    'porter_lives': N(t("He wakes tomorrow with a headache and a bruise he will blame on a door. Well done; the hardest art we have is putting the cup down.",
                        "Amanhã ele acorda com dor de cabeça e uma mancha que vai culpar numa porta. Muito bem; a arte mais difícil que temos é largar o copo."), end=True),
    'porter_dies': N(t("Take the ribbon out of his coat and keep it. No, keep it; I want you to have to open a drawer on it every winter for two centuries.",
                       "Tire a fita do casaco dele e guarde. Não, guarde; quero que você tenha de abrir uma gaveta e dar com ela a cada inverno, por dois séculos."), end=True),
    'brute': N(t("He tastes of brandy and righteousness, his own. When you lift your head his wife is standing on the stairs with her splinted hand against her chest, and she says: more.",
                 "Ele tem gosto de conhaque e de razão, a dele. Quando você ergue a cabeça, a esposa está na escada com a mão entalada contra o peito, e diz: mais."), [
        O(t("Give her what she asks.", "Dar a ela o que pede."), 'brute_dead', do=['flag:chv_fed_criminal', 'flag:chv_fed_killed', 'conscience:+1', 'esteem:+1'], weight='major'),
        O(t("Leave him breathing and leave her a purse.", "Deixá-lo respirando e deixar a ela uma bolsa."), 'end', do=['flag:chv_fed_criminal']),
    ], speaker='narrator'),
    'brute_dead': N(t("A widow who owes you nothing and will never speak of you. I have known bishops with less to recommend them than that woman.",
                      "Uma viúva que não lhe deve nada e nunca falará de você. Conheci bispos com menos virtudes do que essa mulher."), end=True),
    'seamstress': N(t("She listens to all of it without surprise, then unpins her collar. Take it slowly, she says, I should like to finish the thought I was having.",
                      "Ela ouve tudo sem surpresa, depois desprende a gola. Vá devagar, diz, eu gostaria de terminar o pensamento que estava tendo."), [
        O(t("Drink a little and come back another night.", "Beber pouco e voltar outra noite."), 'sea_keep', do=['flag:chv_fed_volunteer', 'conscience:-1']),
        O(t("Drink until she has finished.", "Beber até ela terminar."), 'sea_end', do=['flag:chv_fed_volunteer', 'flag:chv_fed_killed'], weight='major'),
    ], speaker='narrator'),
    'sea_keep': N(t("So you have a standing appointment with a dying woman. Bring her oranges; the last weeks are very long, and nobody ever thinks to bring oranges.",
                    "Então você tem hora marcada com uma moribunda. Leve laranjas; as últimas semanas são longas demais, e ninguém se lembra de levar laranjas."), end=True),
    'sea_end': N(t("Did she finish it? Never mind, I do not want to know; some thoughts belong to the person who had them.",
                   "Ela terminou o pensamento? Deixe, não quero saber; alguns pensamentos pertencem a quem os teve."), end=True),
    'refuse': N(t("Then Bishop it is. You will smell of hay and the court will call you the Equerry for a decade, or you may take my wrist, which is older and much less sentimental.",
                  "Então fica o Bispo. Você vai cheirar a feno e a corte vai chamar você de Estribeiro por uma década, ou pode tomar o meu pulso, que é mais velho e bem menos sentimental."), [
        O(t("The horse.", "O cavalo."), 'horse', do=['flag:chv_fed_animal', 'conscience:-1', 'esteem:vesper:-2']),
        O(t("Your wrist.", "O seu pulso."), 'wrist', do=['flag:chv_fed_sire', 'esteem:+3'], weight='major'),
    ]),
    'horse': N(t("He lowers his great head against your shoulder while you do it. I have watched kings crowned with less dignity.",
                 "Ele encosta a cabeça enorme no seu ombro enquanto você bebe. Já vi reis coroados com menos dignidade."), end=True, speaker='narrator'),
    'wrist': N(t("There. Now part of you will always know which room I am in, and part of me will know when you lie. Every family is built on an arrangement like that; ours is merely honest about it.",
                 "Pronto. Agora uma parte de você saberá sempre em que sala eu estou, e uma parte de mim saberá quando você mente. Toda família se ergue sobre um arranjo assim; a nossa só é sincera a respeito."), end=True),
}, tags=['kind:chain', 'faction:vesper', 'char:lucan', 'arc:2', 'needs:pact:vampire', 'needs:flag:seen_chv_1']))

# ------------------------------------------------------------------ 3. the Prince's test
SCENES.append(S('chv_3', 'seraphine', {
    'start': N(t("A chambermaid at the Belfry saw one of mine feeding on a bell-ringer. Her name is Lettie Sayle, she is fifteen, and Article Two of the statutes I wrote says she does not exist by Friday. Make Article Two true.",
                 "Uma camareira do Campanário viu um dos meus se alimentar de um sineiro. Chama-se Lettie Sayle, tem quinze anos, e o Artigo Dois dos estatutos que eu escrevi diz que ela não existe na sexta. Faça o Artigo Dois ser verdade."), [
        O(t("And if I find another way to make it true?", "E se eu achar outro jeito de torná-lo verdade?"), 'loophole'),
        O(t("Why test a fledgling with a child?", "Por que testar um neófito com uma criança?"), 'why'),
        O(t("It will be done.", "Será feito."), 'room', do=['quest.start:masquerade'], weight='major'),
        O(t("[Vesper] Article Nine lets a witness be held by the House. I invoke it.", "[Vesper] O Artigo Nove permite que a Casa detenha a testemunha. Eu o invoco."), 'article',
          if_=['line:vesper'], show=True, why=t("[House Vesper] only a sworn Vesper may cite the statutes", "[Casa Vesper] só um Vesper juramentado cita os estatutos")),
    ]),
    'why': N(t("Because a grown man teaches you nothing about yourself. I was tested with my brother, if it comforts you; it does not comfort me.",
               "Porque um homem adulto não ensina nada sobre você. Eu fui testada com o meu irmão, se isso o consola; a mim não consola."), [
        O(t("I will go to her.", "Vou até ela."), 'room', do=['quest.start:masquerade'], weight='major'),
    ]),
    'loophole': N(t("Then I will admire it, and resent admiring it. I do not care how a thing ceases to exist, only that nobody can make me look at it again.",
                    "Então vou admirar, e ter raiva de admirar. Não me importa como uma coisa deixa de existir, só que ninguém possa me obrigar a olhar para ela de novo."), [
        O(t("Then you will not have to look at her.", "Então não terá de olhar para ela."), 'room', do=['quest.start:masquerade'], weight='major'),
    ]),
    'article': N(t("Article Nine. I wrote it drunk at twenty-two and nobody has ever read it back to me; very well, she is yours, and if she speaks one word, you are both Article Two.",
                   "Artigo Nove. Escrevi bêbada aos vinte e dois e ninguém nunca o leu de volta para mim; muito bem, ela é sua, e se disser uma palavra, vocês dois viram Artigo Dois."), [
        O(t("Then she will say none.", "Então ela não dirá nenhuma."), 'end', do=['quest.start:masquerade', 'flag:chv_breach_bought', 'esteem:+2'], weight='major'),
        O(t("I withdraw it. I want to see her first.", "Retiro o pedido. Quero vê-la primeiro."), 'room', do=['quest.start:masquerade']),
    ]),
    'room': N(t("An attic over the bell-ropes, smelling of tallow and mice. Lettie has pushed a washstand against the door and is holding a fire iron in both hands, and she says, very steadily: please do it from the front.",
                "Um sótão sobre as cordas dos sinos, com cheiro de sebo e de rato. Lettie empurrou o lavatório contra a porta, segura um atiçador com as duas mãos e diz, com a voz firme: por favor, faça de frente."), [
        O(t("Do it from the front.", "Fazer de frente."), 'kill', do=['flag:chv_breach_dead', 'conscience:+2', 'esteem:vesper:+4'], weight='major'),
        O(t("Give her thirty emeralds and a ticket to the coast.", "Dar a ela trinta esmeraldas e uma passagem para o litoral."), 'buy',
          if_=['item:minecraft:emerald*30'], show=True, why=t("[30 emeralds] your purse is too light", "[30 esmeraldas] a sua bolsa está leve demais"),
          do=['take:minecraft:emerald*30', 'flag:chv_breach_bought', 'conscience:-1', 'ripple:6d:witness_talks'], weight='major'),
        O(t("[Dominate] You slept through Wednesday, Lettie.", "[Dominar] Você dormiu a quarta-feira inteira, Lettie."), 'dominate',
          if_=['art:dominate'], show=True, why=t("[Dominate] you need the art", "[Dominar] você precisa da arte"),
          do=['flag:chv_breach_dominated'], weight='major'),
        O(t("Leave her alive and tell the Prince she is dead.", "Deixá-la viva e dizer ao Príncipe que ela morreu."), 'lie', do=['flag:chv_breach_lied', 'conscience:-2'], weight='major'),
    ], speaker='narrator'),
    'kill': N(t("From the front, then. Good; you will find the court far kinder to you now, and you will find, some nights, that you cannot bear kindness.",
                "De frente, então. Bom; você vai achar a corte muito mais gentil com você agora, e vai descobrir, em certas noites, que não suporta gentileza."), end=True),
    'buy': N(t("The coast. How merciful, and how expensive, and how very likely to write a letter to her aunt. I shall remember whose name goes on the envelope.",
               "O litoral. Que misericordioso, que caro e que propenso a escrever uma carta à tia. Vou me lembrar de qual nome vai no envelope."), end=True),
    'dominate': N(t("And she goes back to her brasses humming. You have committed a small murder of one Wednesday; I find that I approve of the scale.",
                    "E ela volta aos metais cantarolando. Você cometeu um pequeno assassinato de uma quarta-feira; descubro que aprovo a escala."), end=True),
    'lie': N(t("Dead. You say it very well; Lucan taught you the eyes. I will have the word on file, fledgling, so that it can hang you later.",
               "Morta. Você diz muito bem; o olhar foi o Lucan que ensinou. Vou arquivar a palavra, neófito, para que ela possa levar você à forca depois."), end=True),
}, tags=['kind:chain', 'faction:vesper', 'char:seraphine', 'arc:3', 'needs:pact:vampire', 'needs:flag:seen_chv_2']))

# ------------------------------------------------------------------ 4. the lamplighter
SCENES.append(S('chv_4', 'edmund', {
    'start': N(t("I light ninety-one lamps between the fish market and Saint Audrey's, and for six years you walked the last twelve with me and argued about God. Then you die, and then you are standing under lamp eighty. So which of us has gone mad?",
                 "Acendo noventa e um lampiões entre o mercado de peixe e Santa Audrey, e por seis anos você fez os últimos doze comigo, discutindo sobre Deus. Aí você morre, e aí está parado debaixo do octogésimo. Então qual de nós enlouqueceu?"), [
        O(t("You have. Go home, Ned, and stop looking for the dead.", "Você. Vá para casa, Ned, e pare de procurar os mortos."), 'cut'),
        O(t("Neither. Walk the last eleven with me and I will tell you.", "Nenhum dos dois. Faça os últimos onze comigo e eu conto."), 'truth'),
        O(t("Take this purse and a night train. Ask me nothing.", "Pegue esta bolsa e o trem da noite. Não me pergunte nada."), 'freed'),
        O(t("You are dying, Ned. I can smell it in your chest.", "Você está morrendo, Ned. Sinto o cheiro no seu peito."), 'sick'),
    ]),
    'cut': N(t("He does not believe it, so you must make him. You know what his father used to call him, and you know he told it to exactly one person in his life.",
               "Ele não acredita, então é preciso fazê-lo acreditar. Você sabe como o pai o chamava, e sabe que ele contou isso a uma única pessoa na vida."), [
        O(t("Say the word his father used.", "Dizer a palavra que o pai dele usava."), 'cut_done', do=['flag:chv_edmund_cut', 'conscience:+2', 'ripple:5d:set_chv_edmund_letter'], weight='major'),
        O(t("I cannot say that to him.", "Não consigo dizer isso a ele."), 'truth'),
    ], speaker='narrator'),
    'cut_done': N(t("Right. Right, then. Whatever is wearing that face, it can keep it, because my friend is in Saint Audrey's ground and he would never.",
                    "Certo. Certo, então. Seja o que for que está usando essa cara, pode ficar com ela, porque o meu amigo está no chão de Santa Audrey e ele nunca faria isso."), end=True),
    'truth': N(t("So you drink people. You drink people and you still owe me four shillings from the Derby, and I'll thank you to tell me which of those I am meant to be more upset about.",
                 "Então você bebe gente. Você bebe gente e ainda me deve quatro xelins do Derby, e eu agradeceria se me dissesse com qual das duas coisas devo ficar mais chateado."), [
        O(t("You tell no one. And we walk on Sundays.", "Não conte a ninguém. E caminhamos aos domingos."), 'hidden', do=['flag:chv_edmund_hidden', 'conscience:-1'], weight='major'),
        O(t("It was a mistake to tell you. Forget it for your own sake.", "Foi um erro contar. Esqueça, pelo seu próprio bem."), 'freed'),
        O(t("[Night Veil] Let me show you the city the way I see it now.", "[Véu da Noite] Deixe-me mostrar a cidade como eu a vejo agora."), 'veil',
          if_=['art:night_veil'], show=True, why=t("[Night Veil] you have not learned it", "[Véu da Noite] você ainda não aprendeu"), do=['flag:chv_edmund_hidden'], weight='major'),
    ]),
    'veil': N(t("All the lamps go out at once and he does not scream. After a while he says: you poor devil, you don't need me any more, do you, you can see without them.",
                "Todos os lampiões se apagam de uma vez e ele não grita. Depois de um tempo diz: coitado de você, nem precisa mais de mim, não é, enxerga sem eles."), end=True, speaker='narrator'),
    'hidden': N(t("Sundays, then. I'll bring the pipe and you bring the four shillings, and if anybody asks, you are my cousin from Hull who is shockingly pale.",
                  "Domingos, então. Eu levo o cachimbo e você traz os quatro xelins, e se alguém perguntar, você é da família, de Hull, com uma palidez escandalosa."), end=True),
    'freed': N(t("He weighs the purse in one hand and your face in the other, so to speak. Is it bad, he asks, whatever you are keeping me out of?",
                 "Ele pesa a bolsa numa mão e a sua cara na outra, por assim dizer. É ruim, pergunta, isso de que você está me tirando?"), [
        O(t("Worse. Go tonight.", "Pior. Vá hoje."), 'freed_go', do=['flag:chv_edmund_freed', 'conscience:-1', 'ripple:5d:set_chv_edmund_letter'], weight='major'),
        O(t("Then stay, and know what it is.", "Então fique, e saiba o que é."), 'truth'),
    ], speaker='narrator'),
    'freed_go': N(t("Lamp eighty-one sticks in the wet, so give it two turns. Somebody ought to know that when I'm gone.",
                    "O octogésimo primeiro emperra com a chuva, então dê duas voltas. Alguém tem de saber disso quando eu for embora."), end=True),
    'sick': N(t("Doctor says spring. I was saving it for a funny moment. So go on, friend; you have the look of someone with an offer in his mouth.",
                "O doutor diz que até a primavera. Eu estava guardando para um momento engraçado. Vá lá, amigo; você está com cara de quem traz uma proposta na boca."), [
        O(t("I can make you as I am.", "Posso fazer você igual a mim."), 'turn'),
        O(t("Then spend spring somewhere warm. Take the purse.", "Então passe a primavera num lugar quente. Leve a bolsa."), 'freed'),
        O(t("Then we walk until spring.", "Então caminhamos até a primavera."), 'hidden', do=['flag:chv_edmund_hidden', 'conscience:-1'], weight='major'),
    ]),
    'turn': N(t("The Prince grants the Embrace by writ, and you have no writ. He is looking at you with his whole life in his face, and he says: would I still be able to tell a joke?",
                "O Príncipe concede o Abraço por mandado, e você não tem mandado. Ele olha para você com a vida inteira na cara e diz: eu ainda ia saber contar uma piada?"), [
        O(t("Yes. Come here, Ned.", "Ia. Venha cá, Ned."), 'turned', do=['flag:chv_edmund_turned', 'conscience:+1', 'esteem:vesper:-5'], weight='major'),
        O(t("No. Not a good one.", "Não. Não uma boa."), 'hidden', do=['flag:chv_edmund_hidden'], weight='major'),
    ], speaker='narrator'),
    'turned': N(t("Lamp eighty stays unlit that night, and the next, and the district files a complaint. It is the first crime you commit for love, and it has a paper trail.",
                  "O octogésimo fica apagado naquela noite, e na seguinte, e o distrito registra uma queixa. É o primeiro crime que você comete por amor, e tem protocolo."), end=True, speaker='narrator'),
}, tags=['kind:chain', 'faction:vesper', 'char:edmund', 'arc:4', 'needs:pact:vampire', 'needs:flag:seen_chv_3']))

# ------------------------------------------------------------------ 4b. a letter, days later
SCENES.append(S('chv_4b', 'lucan', {
    'start': N(t("This came to my house addressed to the late, with a small drawing of a lamp where the surname should be. I have not read it; I mention this because it is the most virtuous thing I have done since 1791.",
                 "Isto chegou à minha casa endereçado ao falecido, com um lampiãozinho desenhado no lugar do sobrenome. Não li; menciono porque foi a coisa mais virtuosa que fiz desde 1791."), [
        O(t("Give it to me.", "Dê aqui."), 'read'),
        O(t("Burn it for me. I cannot.", "Queime por mim. Eu não consigo."), 'ask_burn'),
        O(t("You read it, Lucan. I know how you stand when you lie.", "Você leu, Lucan. Sei como fica de pé quando mente."), 'caught',
          if_=['flag:chv_fed_sire'], show=True, why=t("[Sire's blood] you never drank from him", "[Sangue do senhor] você nunca bebeu dele")),
    ]),
    'caught': N(t("Twice. The second time for the spelling. He says he is not angry with you, which is a dreadful thing to do to a person, and I thought you should be warned before you opened it.",
                  "Duas vezes. A segunda pela ortografia. Ele diz que não está com raiva de você, que é uma coisa horrível de se fazer com alguém, e achei que devia avisar antes de você abrir."), [
        O(t("Then let me read it alone.", "Então me deixe ler a sós."), 'read', do=['esteem:+1']),
    ]),
    'read': N(t("It is four lines. It says that the sea is loud, that a doctor has lied to him cheerfully, that he has thought about what you did at lamp eighty every night, and then: was it to keep me safe, yes or no.",
                "São quatro linhas. Dizem que o mar é barulhento, que um médico mentiu para ele com alegria, que ele pensa todas as noites no que você fez no octogésimo lampião, e então: foi para me proteger, sim ou não."), [
        O(t("Write one word: yes.", "Escrever uma palavra: sim."), 'yes', do=['flag:chv_letter_answered', 'conscience:-1']),
        O(t("Write one word: no.", "Escrever uma palavra: não."), 'no', do=['flag:chv_letter_answered', 'conscience:+1']),
        O(t("Write nothing. Put it in the fire.", "Não escrever nada. Jogar no fogo."), 'ask_burn'),
    ], speaker='narrator'),
    'ask_burn': N(t("Very well. You should know that he will write again, and then again, and that the fourth letter is the one that goes to a newspaper.",
                    "Pois bem. Saiba que ele vai escrever de novo, e de novo, e que a quarta carta é a que vai parar num jornal."), [
        O(t("Burn it.", "Queime."), 'burned', do=['flag:chv_letter_burned', 'conscience:+1'], weight='major'),
        O(t("Wait. I will read it.", "Espere. Vou ler."), 'read'),
    ]),
    'yes': N(t("I shall post it myself, from another city, in another hand. It costs a great deal to let a mortal be happy at a distance; consider it put on my account.",
               "Eu mesmo posto, de outra cidade, com outra letra. Custa caro deixar um mortal ser feliz de longe; considere lançado na minha conta."), end=True),
    'no': N(t("He will hate you now, which will keep him warm for years. It took me a century to learn that one can give a man a grudge the way one gives him a coat.",
              "Agora ele vai odiar você, o que o mantém aquecido por anos. Levei um século para aprender que se pode dar um rancor a um homem como se dá um casaco."), end=True),
    'burned': N(t("He holds it to the candle until it reaches his fingers, and past that, and you notice that he does not let go.",
                  "Ele segura o papel na vela até o fogo chegar aos dedos, e depois disso, e você repara que ele não solta."), end=True, speaker='narrator'),
}, tags=['kind:chain', 'faction:vesper', 'char:lucan', 'arc:4b', 'needs:pact:vampire', 'needs:flag:seen_chv_4', 'needs:flag:chv_edmund_letter']))
