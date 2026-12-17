"""Nemesis scenes in the voice of the werewolf Packs: meet, taunt, beg, defect, captive."""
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
    'nem_pack_scented': 'The player let a Pack Nemesis take their scent at the first meeting, by the old custom.',
    'nem_pack_challenged': 'The player answered a Pack Nemesis\'s first meeting with a challenge.',
    'nem_pack_spared': 'The player let a beaten Pack Nemesis walk away.',
    'nem_pack_finished': 'The player killed a Pack Nemesis while it lay with its throat offered.',
    'nem_pack_cubs': 'The player promised a dying Pack Nemesis that its cubs would not be hunted.',
    'nem_pack_runner': 'A Pack Nemesis defected and now runs beside the player.',
    'nem_pack_refused': 'The player turned a defecting Pack Nemesis away.',
    'nem_pack_thrall': 'A vampire player dominated a captive Pack Nemesis into service.',
    'nem_pack_ransomed': 'The player sold a captive Pack Nemesis back to its Pack.',
    'nem_pack_broken': 'A werewolf player broke a captive Pack Nemesis and took its place in its eyes.',
    'nem_pack_converted': 'A hunter player turned a captive Pack Nemesis into a tracker for the Order.',
    'spared_nemesis': 'The player has spared a Nemesis at least once.',
}
RIPPLES = {}
RUMOURS = {}
K = ['kind:nemesis', 'tone:pack', 'needs:nemesis:exists']

# ------------------------------------------------------------------ meet
SCENES.append(S('nem_meet_pack', 'nemesis', {
    'start': n("Stand still. I am {nemesis}, {rank}, and before we fight I smell you, because that is how it is done. If I kill you I want to know whom to howl for.",
               "Fique parado. Sou {nemesis}, {rank}, e antes de lutar eu cheiro você, porque é assim que se faz. Se eu matar você, quero saber por quem uivar.", [
        o("Hold still and be smelled.", "Ficar imóvel e deixar-se farejar.", 'scent', ['flag:nem_pack_scented']),
        o("Come closer and lose the nose.", "Chegue mais perto e perde o focinho.", 'dare', ['flag:nem_pack_challenged', 'grudge:+1'], 'major'),
        g("[Honour-bound] Single combat, then. Send yours away.", "[Honra] Combate singular, então. Mande os seus embora.", 'honour', 'trait:honourbound', "[Honour-bound] this one keeps no such law", "[Honra] este não guarda essa lei"),
        g("[Known] I have walked your trail already, {nemesis}.", "[Conhecido] Já andei no seu rastro, {nemesis}.", 'trail', 'knowledge:nemesis>=2', "[Known] you have not tracked this one yet", "[Conhecido] você ainda não rastreou este"),
    ]),
    'scent': n("A long breath against your neck. Smoke, iron, bad sleep, somebody you buried. You are lonelier than you walk, says {nemesis}, and steps back looking almost offended to have found it out.",
               "Um fôlego comprido no seu pescoço. Fumaça, ferro, noites mal dormidas, alguém que você enterrou. Você é mais só do que o seu passo deixa ver, diz {nemesis}, e recua quase com raiva de ter descoberto.", [
        o("So howl well, when the time comes.", "Então uive bonito, quando chegar a hora.", 'gone', ['esteem:+2', 'conscience:-1'], 'major'),
        o("Smell it again when I am done with you.", "Cheire de novo quando eu acabar com você.", 'dare', ['grudge:+1'], 'major'),
    ], sp='narrator'),
    'honour': n("The shapes in the trees stay where they are for a long moment, and then there are no shapes in the trees. It has been eight winters since anyone asked me properly, {nemesis} says. Next moon, at the ford, teeth only.",
                "Os vultos entre as árvores ficam onde estão por um bom tempo, e então não há vulto nenhum entre as árvores. Faz oito invernos que ninguém me pede do jeito certo, diz {nemesis}. Na próxima lua, no vau, só dentes.", [
        o("At the ford.", "No vau.", 'end', ['flag:nem_pack_challenged', 'esteem:+4', 'ripple:8d:nemesis_returns'], 'major'),
        o("I lied. Now.", "Menti. Agora.", 'dare', ['conscience:+3', 'grudge:+3', 'rumour:nemesis_secrets'], 'major'),
    ]),
    'trail': n("Then you know where I sleep, and I woke up every morning with my throat. {nemesis} turns this over for a long while. That is either the kindest thing done to me this year or the worst insult of my life.",
               "Então você sabe onde eu durmo, e eu acordei todas as manhãs com a garganta no lugar. {nemesis} fica um bom tempo remoendo isso. Ou é a maior gentileza que me fizeram este ano, ou é a pior ofensa da minha vida.", [
        o("Be insulted. It will keep you warm.", "Ofenda-se. Vai manter você quente.", 'dare', ['grudge:+1']),
        o("I do not kill the sleeping.", "Não mato quem dorme.", 'gone', ['esteem:+3', 'conscience:-1']),
    ]),
    'dare': n("Good. There is blood in you. {faction} will have a song about this by midwinter, and I will see that you get one verse.",
              "Bom. Tem sangue em você. {faction} vai ter uma canção sobre isto até o meio do inverno, e eu faço questão de que você ganhe uma estrofe."),
    'gone': n("I will. Low and long, the one we keep for people we would have liked. Go now, before I like you more.",
              "Vou uivar. Grave e comprido, o que guardamos para quem teria sido amigo. Vá agora, antes que eu goste mais de você."),
}, tags=K + ['trigger:nemesis_meet']))

# ------------------------------------------------------------------ taunt
SCENES.append(S('nem_taunt_pack', 'nemesis', {
    'start': n("I know that walk. I had my jaws round that walk. I howled for you, a whole night, the good howl, and now here you are on your feet and do you know how that makes me look?",
               "Eu conheço esse andar. Já tive esse andar entre os dentes. Uivei por você uma noite inteira, o uivo bom, e agora você me aparece de pé, e você tem ideia da cara com que eu fico?", [
        o("Sorry to waste the song.", "Lamento ter desperdiçado a canção.", 'song'),
        o("I came back for your throat.", "Voltei pela sua garganta.", 'throat'),
        g("[Berserker] Come on, lose your temper. You always do.", "[Fúria] Vamos, perca a cabeça. Você sempre perde.", 'rage', 'trait:berserker', "[Berserker] this one keeps its head", "[Fúria] este não perde a cabeça"),
        g("[Full moon] Look up. It is my night too.", "[Lua cheia] Olhe para cima. A noite também é minha.", 'moon', 'moon:full', "[Full moon] wait for the moon to fill", "[Lua cheia] espere a lua encher"),
    ]),
    'song': n("It was a very good song! My mother wept. I had to tell the cubs you died bravely and now I must go home and tell them you did it badly.",
              "Era uma canção muito boa! A minha mãe chorou. Tive de contar aos filhotes que você morreu com bravura, e agora vou ter de voltar e contar que você morreu mal feito.", [
        o("Tell them I will do better next time.", "Diga a eles que na próxima faço melhor.", 'laugh', ['esteem:+3', 'conscience:-1']),
        o("You will not be going home.", "Você não vai voltar para casa.", 'throat', ['grudge:+2']),
    ]),
    'laugh': n("The laugh goes on long enough to become a cough. Damn you, {nemesis} says, damn you, I will have to learn another howl. Three nights; go and get stronger, this is embarrassing for both of us.",
               "A risada dura o bastante para virar tosse. Maldito seja, diz {nemesis}, maldito seja, vou ter de aprender outro uivo. Três noites; vá ficar mais forte, isto está uma vergonha para nós dois.", [
        o("Three nights.", "Três noites.", 'end', ['ripple:3d:nemesis_returns']),
    ]),
    'throat': n("Then come and take it up. It is where you left it, a little above where I opened yours.",
                "Então venha buscar. Está onde você deixou, um pouco acima de onde eu abri a sua."),
    'rage': n("You watch it happen in the shoulders first, then the hands. Whatever {nemesis} was going to say comes out without any words in it, and the first three swings will hit only the place where you are expected to be.",
              "Você vê acontecer primeiro nos ombros, depois nas mãos. O que quer que {nemesis} fosse dizer sai sem palavra nenhuma dentro, e os três primeiros golpes vão acertar só o lugar onde esperam que você esteja.", [
        o("Step off the line.", "Sair da linha.", 'end', ['grudge:+2', 'rumour:nemesis_secrets']),
        o("Meet it head on.", "Encarar de frente.", 'throat', ['conscience:+1']),
    ], sp='narrator'),
    'moon': n("{nemesis} looks up, and the face that comes back down is younger and frightened. They say the moon keeps count of who kills the same one twice. My grandmother says. Do you think she does?",
              "{nemesis} olha para cima, e o rosto que torna a descer é mais jovem e tem medo. Dizem que a lua conta quem mata duas vezes a mesma pessoa. A minha avó diz. Você acha que ela conta?", [
        o("I think she is counting now.", "Acho que ela está contando agora.", 'leave', ['conscience:+1', 'grudge:-1']),
        o("No. I think it is only us.", "Não. Acho que somos só nós.", 'throat', ['conscience:-1']),
    ], sp='narrator'),
    'leave': n("Not under that, then. {nemesis} backs into the dark without turning round, and you hear it running long after it can possibly need to.",
               "Debaixo dela, não, então. {nemesis} recua para o escuro sem dar as costas, e você ainda escuta a corrida muito depois de não haver mais motivo para correr.", sp='narrator'),
}, tags=K + ['trigger:nemesis_taunt']))

# ------------------------------------------------------------------ beg
SCENES.append(S('nem_beg_pack', 'nemesis', {
    'start': n("There. You see it, the throat. I am showing it to you, which is all the begging we have; there is no word for it in the old tongue because nobody lived long enough to need the word twice.",
               "Pronto. Está vendo, a garganta. Estou mostrando a você, que é toda a súplica que nós temos; a língua antiga não tem palavra para isso, porque ninguém viveu o bastante para precisar da palavra duas vezes.", [
        o("Put it away. Get up.", "Guarde isso. Levante.", 'up', ['flag:nem_pack_spared', 'flag:spared_nemesis', 'conscience:-3', 'ripple:6d:nemesis_returns'], 'major'),
        o("I accept it.", "Aceito.", 'take', ['flag:nem_pack_finished', 'conscience:+2'], 'major'),
        o("Is there anyone waiting for you?", "Tem alguém esperando por você?", 'who'),
        g("[Cubguard] I know what you were standing in front of.", "[Guarda-filhotes] Sei na frente do que você estava.", 'cubs', 'trait:cubguard', "[Cubguard] this one guards nobody", "[Guarda-filhotes] este não guarda ninguém"),
    ]),
    'who': n("Four. The smallest bites my ear to wake me and has never once been told to stop. You did not need to know that; I do not know why I have given it to you.",
             "Quatro. O menor morde a minha orelha para me acordar e nunca, nem uma vez, mandaram parar. Você não precisava saber disso; não sei por que entreguei.", [
        o("Then go and be bitten.", "Então vá levar mordida.", 'up', ['flag:nem_pack_spared', 'flag:spared_nemesis', 'conscience:-4', 'ripple:6d:nemesis_returns'], 'major'),
        o("They will not be hunted. You still die.", "Eles não serão caçados. Você morre assim mesmo.", 'promise', ['flag:nem_pack_finished', 'flag:nem_pack_cubs', 'conscience:+1'], 'major'),
        o("Where is the den?", "Onde fica a toca?", 'den', ['conscience:+2']),
    ]),
    'den': n("The eyes change. Kill me, then, {nemesis} says, kill me quickly, because I have perhaps one minute left in which I am too weak to take your face off for asking.",
             "Os olhos mudam. Me mate, então, diz {nemesis}, me mate depressa, porque me resta talvez um minuto em que estou fraco demais para arrancar o seu rosto por ter perguntado.", [
        o("Take the minute.", "Aproveitar o minuto.", 'take', ['flag:nem_pack_finished', 'conscience:+3', 'grudge:+2'], 'major'),
        o("I withdraw the question. Go.", "Retiro a pergunta. Vá.", 'up', ['flag:nem_pack_spared', 'flag:spared_nemesis', 'conscience:-1', 'rumour:nemesis_secrets', 'ripple:6d:nemesis_returns'], 'major'),
    ]),
    'cubs': n("In front of a door. Twelve of them behind it, none older than a winter, and I could not move off the sill to fight you properly. Do you think I fight that badly?",
              "Na frente de uma porta. Doze deles atrás dela, nenhum com mais de um inverno, e eu não podia sair da soleira para lutar direito com você. Você acha que eu luto assim tão mal?", [
        o("I never saw a door. Get up.", "Não vi porta nenhuma. Levante.", 'up', ['flag:nem_pack_spared', 'flag:spared_nemesis', 'conscience:-5', 'esteem:+5', 'rumour:nemesis_secrets'], 'major'),
        o("No. You fight very well.", "Não. Você luta muito bem.", 'promise', ['flag:nem_pack_finished', 'flag:nem_pack_cubs'], 'major'),
    ]),
    'up': n("Then my life is a thing you own and have mislaid. We are particular about such debts in {faction}. I will pay it at the worst possible moment, for both of us.",
            "Então a minha vida é uma coisa sua que você perdeu por aí. Somos cuidadosos com esse tipo de dívida em {faction}. Vou pagar no pior momento possível, para nós dois."),
    'take': n("It does not struggle. Far off, after a while, one voice starts up in the hills, and then another, and they keep it going until it is light.",
              "Não se debate. Ao longe, passado um tempo, uma voz começa nos morros, depois outra, e elas seguem até clarear.", sp='narrator'),
    'promise': n("Say it again. You say it again, and {nemesis} listens with closed eyes to every word, the way a creature listens for rain, and then lifts the chin a little higher to make the work easier.",
                 "Diga de novo. Você diz de novo, e {nemesis} escuta de olhos fechados cada palavra, como um bicho escuta se vem chuva, e depois ergue um pouco mais o queixo para facilitar o serviço.", sp='narrator'),
}, tags=K + ['trigger:nemesis_downed']))

# ------------------------------------------------------------------ defect
SCENES.append(S('nem_defect_pack', 'nemesis', {
    'start': n("They turned their backs. I came in to the fire after you beat me and one by one they turned their backs, and a wolf nobody will look at is meat by spring. So I have come to be looked at.",
               "Viraram as costas. Cheguei ao fogo depois que você me venceu e, um por um, viraram as costas, e lobo para quem ninguém olha é carne antes da primavera. Então vim para que olhem para mim.", [
        o("I am looking at you.", "Estou olhando para você.", 'look'),
        o("What can you do for me?", "O que você pode fazer por mim?", 'what'),
        o("Find another fire.", "Procure outro fogo.", 'no'),
        g("[Lone wolf] You were never theirs. Why grieve now?", "[Lobo solitário] Você nunca foi deles. Por que sofrer agora?", 'lone', 'trait:lonewolf', "[Lone wolf] this one belonged to them entirely", "[Lobo solitário] este pertencia a eles por inteiro"),
    ]),
    'look': n("{nemesis} holds there, under your eyes, shaking very slightly, like something thawing. After a time it says, hoarse, that will do, that is enough, I can stand now.",
              "{nemesis} fica ali, debaixo do seu olhar, tremendo de leve, feito coisa que descongela. Depois de um tempo diz, com a voz rouca: está bom, já chega, agora eu aguento de pé.", [
        o("Then run with me.", "Então corra comigo.", 'run', ['flag:nem_pack_runner', 'conscience:-3', 'esteem:+3'], 'major'),
        o("Then stand somewhere else.", "Então aguente de pé em outro lugar.", 'no'),
    ], sp='narrator'),
    'what': n("I know the winter paths of {faction}, the caches under the snow and which alpha is going blind and hiding it. That last one I was saving to sell dear; take it for nothing, I want it out of my mouth.",
              "Conheço as trilhas de inverno de {faction}, os esconderijos debaixo da neve e qual alfa está ficando cego e escondendo isso. Essa última eu guardava para vender caro; fique de graça, quero isso fora da minha boca.", [
        o("Then you run with me.", "Então você corre comigo.", 'run', ['flag:nem_pack_runner', 'rumour:nemesis_secrets', 'quest.start:hunt'], 'major'),
        o("I have what I wanted. Go.", "Já tenho o que queria. Vá.", 'no', ['flag:nem_pack_refused', 'rumour:nemesis_secrets', 'conscience:+4']),
    ]),
    'lone': n("Because I could leave the fire only so long as there was a fire to come back to. That is the whole trick of walking alone, and nobody tells the young.",
              "Porque eu só podia me afastar do fogo enquanto houvesse um fogo para onde voltar. É esse todo o truque de andar só, e ninguém conta aos jovens.", [
        o("Then come back to mine.", "Então volte para o meu.", 'run', ['flag:nem_pack_runner', 'conscience:-2', 'give:noctis:beast_pelt*4'], 'major'),
        o("I have no fire to lend.", "Não tenho fogo para emprestar.", 'no'),
    ]),
    'run': n("Then I sleep across your door, and whatever comes for you comes through me first. I snore. It is considered part of the oath.",
             "Então eu durmo atravessado na sua porta, e o que vier atrás de você passa por mim primeiro. Eu ronco. É considerado parte do juramento."),
    'no': n("{nemesis} nods and goes. The tracks lead away in a straight line for a while, then begin to circle, wider and slower, as if looking for something that was dropped.",
            "{nemesis} faz que sim e vai. As pegadas seguem em linha reta por um tempo, depois começam a andar em círculos, cada vez mais largos e mais lentos, como se procurassem alguma coisa que caiu.", [
        o("Let the tracks be.", "Deixar as pegadas em paz.", 'end', ['flag:nem_pack_refused', 'ripple:9d:nemesis_returns']),
    ], sp='narrator'),
}, tags=K + ['trigger:nemesis_defect']))

# ------------------------------------------------------------------ captive
SCENES.append(S('nem_captive_pack', 'nemesis', {
    'start': n("I have counted the links. Two hundred and nine, and the eighty-seventh is soft; I am telling you so that you will understand that I am staying here out of manners.",
               "Contei os elos. Duzentos e nove, e o octogésimo sétimo está frouxo; digo isso para você entender que continuo aqui por educação.", [
        o("Your Pack will pay for you.", "A sua Matilha vai pagar por você.", 'ransom'),
        g("[Break] Look at me until you look away.", "[Quebrar] Olhe para mim até desviar o olhar.", 'break', 'pact:werewolf', "[Break] only a wolf can break a wolf", "[Quebrar] só um lobo quebra um lobo"),
        g("[Dominate] You are very tired, and I am very reasonable.", "[Dominar] Você está muito cansado, e eu sou muito razoável.", 'dominate', 'art:dominate', "[Dominate] only one who holds the art may try", "[Dominar] só quem tem a arte pode tentar"),
        g("[Convert] There are things worse than you. Track them for us.", "[Converter] Existem coisas piores do que você. Rastreie-as para nós.", 'convert', 'pact:hunter', "[Convert] that is the way of the Orders", "[Converter] isso é coisa das Ordens"),
    ]),
    'ransom': n("In pelts, probably, and one bad horse. Ask for the horse to be shown walking first, they will try to give you the one with the hip.",
                "Em peles, decerto, e um cavalo ruim. Exija ver o cavalo andando antes, vão tentar empurrar o manco.", [
        o("Take the pelts and open the chain.", "Ficar com as peles e abrir a corrente.", 'home', ['flag:nem_pack_ransomed', 'give:noctis:beast_pelt*10', 'grudge:-3', 'ripple:7d:nemesis_returns'], 'major'),
        o("Silver or nothing.", "Prata ou nada.", 'silver', ['flag:nem_pack_ransomed', 'give:noctis:silver_ingot*8', 'grudge:+2', 'conscience:+2'], 'major'),
    ]),
    'home': n("You asked about the horse. {nemesis} is still laughing about it on the way down the road, and turns at the bend to shout that it was the one with the hip.",
              "Você perguntou pelo cavalo. {nemesis} desce a estrada ainda rindo disso, e se vira na curva para gritar que era o manco.", sp='narrator'),
    'silver': n("You would make my people touch silver to buy me. {nemesis} does not raise the voice at all. I will remember the smell of their hands.",
                "Você faria a minha gente pôr a mão em prata para me comprar. {nemesis} não levanta a voz. Vou me lembrar do cheiro das mãos deles."),
    'break': n("A day and a night and most of another day, eye to eye. When it finally looks down there is no triumph in the room at all, only the sound of something very large deciding that you are its weather now.",
               "Um dia, uma noite e quase outro dia inteiro, olho no olho. Quando por fim desvia, não há triunfo nenhum na sala, só o barulho de uma coisa muito grande resolvendo que dali em diante você é o tempo que faz.", [
        o("Take the place it offers.", "Ocupar o lugar que lhe oferece.", 'broken', ['flag:nem_pack_broken', 'conscience:+4', 'rumour:nemesis_secrets'], 'defining',
          ("You will take a living creature's will by force of rank, and it will not be able to disobey you again. This cannot be undone.", "Você vai tomar pela força do posto a vontade de um ser vivo, e ele não poderá mais desobedecer a você. Isso não pode ser desfeito.")),
        o("Unchain it, and owe nothing.", "Soltar a corrente, e não ficar devendo nada.", 'home', ['flag:nem_pack_spared', 'flag:spared_nemesis', 'conscience:-4']),
    ], sp='narrator'),
    'broken': n("Where do we hunt, {nemesis} asks. It is the first time the word we has included you, and there will not be a second word for it.",
                "Onde caçamos, pergunta {nemesis}. É a primeira vez que o nós inclui você, e não vai haver outra palavra para isso."),
    'dominate': n("Wolves go under badly. It snaps at the edges of your will all the way down, and even when it says yes, master, its hands are still quietly working at the eighty-seventh link.",
                  "Lobo se submete mal. Vai mordendo as bordas da sua vontade até o fundo, e mesmo quando diz sim, mestre, as mãos continuam, quietinhas, mexendo no octogésimo sétimo elo.", [
        o("Good enough. Serve.", "Serve assim. Obedeça.", 'end', ['flag:nem_pack_thrall', 'conscience:+4', 'ripple:12d:nemesis_returns'], 'major'),
        o("Let go. I would never sleep again.", "Soltar. Eu nunca mais dormiria.", 'ransom', ['conscience:-1']),
    ], sp='narrator'),
    'convert': n("Worse than me. The rot-blind ones, the ones that dig up children; yes, I know them, we do not sing for those. I will track for your Order, and I will not wear its collar.",
                 "Piores do que eu. Os podres da cabeça, os que desenterram crianças; sim, conheço, por esses nós não uivamos. Rastreio para a sua Ordem, e não uso a coleira dela.", [
        o("No collar. You have my word.", "Sem coleira. Tem a minha palavra.", 'end', ['flag:nem_pack_converted', 'quest.start:cull', 'conscience:-2'], 'major'),
        o("The collar, or the chain.", "A coleira, ou a corrente.", 'end', ['flag:nem_pack_converted', 'quest.start:cull', 'conscience:+3', 'grudge:+2'], 'major'),
    ]),
}, tags=K + ['trigger:nemesis_captive']))
