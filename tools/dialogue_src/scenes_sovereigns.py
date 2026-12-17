"""The three Sovereigns of the Threshold: before the fight, after it, and the last word before you go."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {
    'lysenne': ('Lysenne, the Red Abbess', 'vesper', 'first of Vesper, an abbess who fed through a plague year and did not stop when it ended; speaks as to a novice at confession'),
    'skoll': ('Skoll, the Winter King', 'frostfang', 'first of the wolves, waiting to eat a sun that never finishes setting; vast, amused, bored'),
    'morrow': ('Morrow, the Last Dawn', 'dawn', 'the promised morning of the Order; gentle, radiant and entirely without a concept of enough'),
}
FLAGS = {
    'lysenne_confessed': 'before the fight the player knelt and confessed to the Red Abbess',
    'lysenne_absolved': 'after the fight the player gave Lysenne the absolution she never received',
    'lysenne_condemned': 'after the fight the player refused Lysenne absolution',
    'skoll_riddled': 'before the fight the player told Skoll what winter is for',
    'skoll_sun_left': 'after the fight the player promised Skoll to leave the sun uneaten',
    'skoll_hunger_taken': 'after the fight the player accepted Skoll\'s hunger for themselves',
    'morrow_refused_light': 'before the fight the player told Morrow that the world needs its nights',
    'morrow_accepted_light': 'before the fight the player asked Morrow for the endless morning',
    'morrow_night_granted': 'after the fight the player taught Morrow how to set',
    'morrow_ember_kept': 'after the fight the player kept the last ember of Morrow',
}
RIPPLES = {}
RUMOURS = {
    'player_mercy': ('There is one who kills the great ones and then stays to close their eyes.', 'Há alguém que mata os grandes e depois fica para lhes fechar os olhos.'),
    'player_feared': ('People lower their voices now when that one comes down the road.', 'As pessoas baixam a voz, agora, quando aquela figura vem descendo a estrada.'),
}

# The Red Abbess

SCENES.append(S('lysenne_pre', 'lysenne', {
    'start': N(t("Kneel where the stone is worn, child, everyone does in the end. It has been a very long while since my last confessor and I have had to take up the other side of the grille. How long since your last confession?",
                 "Ajoelhe onde a pedra está gasta, criança, no fim todos ajoelham. Faz muito tempo desde o meu último confessor, e tive de passar para o outro lado da grade. Há quanto tempo você não se confessa?"), [
        O(t("[Kneel.] I have killed, Mother, and some of it I enjoyed.", "[Ajoelhar.] Eu matei, Madre, e de uma parte eu gostei."), 'confess', do=['flag:lysenne_confessed'], weight='major'),
        O(t("Countess Maren taught me how to address you.", "A Condessa Maren me ensinou como tratá-la."), 'maren', if_=['flag:maren_pledged'], show=True,
          why=t("[Pledged to Maren] none of her house vouches for you", "[Juramento a Maren] ninguém da casa dela responde por você")),
        O(t("I did not come to be shriven by you.", "Não vim receber absolvição da senhora."), 'proud'),
        O(t("Tell me first about the plague year.", "Antes me fale do ano da peste."), 'plague'),
    ]),
    'plague': N(t("Forty sisters, and the fever choosing. I sat with each one it chose and drank her the last quarter mile, so that she would not have to walk it. Then spring came, and nobody was chosen any more, and I discovered that I still wished to sit with people.",
                  "Quarenta irmãs, e a febre escolhendo. Eu me sentava com cada uma que ela escolhia e lhe bebia a última légua, para que não precisasse andá-la. Então veio a primavera, ninguém mais era escolhido, e eu descobri que continuava com vontade de fazer companhia às pessoas."), [
        O(t("That is the saddest lie I have ever heard.", "É a mentira mais triste que já ouvi."), 'proud', do=['conscience:-1']),
        O(t("[Kneel.] Then hear mine.", "[Ajoelhar.] Então ouça a minha."), 'confess', do=['flag:lysenne_confessed']),
    ]),
    'confess': N(t("Good. For your penance you will try to kill an old woman, and you will notice, while you do it, whether you enjoy that too. Come and tell me afterwards.",
                   "Bom. De penitência você vai tentar matar uma velha e vai reparar, enquanto isso, se também gosta. Depois venha me contar."), end=True),
    'maren': N(t("Little Maren, with her buckets of plaster. Did she tell you to call me Mother, because I kill the polite ones more slowly? It is perfectly true; I like to have time to talk.",
                 "A pequena Maren, com os seus baldes de gesso. Ela lhe disse para me chamar de Madre, porque os corteses eu mato mais devagar? É a mais pura verdade; gosto de ter tempo para conversar."), end=True),
    'proud': N(t("No? Pride, then. We will begin with that one and work down the list.",
                 "Não? Soberba, então. Começamos por essa e vamos descendo a lista."), end=True),
}, tags=['faction:vesper', 'boss:lysenne', 'phase:pre', 'kind:boss', 'trigger:boss_pre']))

SCENES.append(S('lysenne_post', 'lysenne', {
    'start': N(t("So. It is my turn for the other side of the grille again. Bless me, child, for I have sinned, and it has been six hundred years, and I cannot remember how the rest of it goes.",
                 "Pois bem. É a minha vez de voltar para o lado de cá da grade. Abençoe-me, criança, porque pequei, e faz seiscentos anos, e não me lembro de como continua."), [
        O(t("Then begin with a name.", "Então comece por um nome."), 'names'),
        O(t("You bade me come back and tell you whether I enjoyed it.", "A senhora me mandou voltar e contar se eu gostei."), 'penance', if_=['flag:lysenne_confessed'], show=True,
          why=t("[Confessed] she set you no penance", "[Confissão] ela não lhe deu penitência")),
        O(t("There is no rest of it. Not for you.", "Não continua. Não para a senhora."), 'refuse', do=['flag:lysenne_condemned', 'conscience:+2'], weight='major'),
    ]),
    'names': N(t("Benedetta, who snored. Luzia, who stole figs, Ana of the bad knee, Ana of the good voice, Perpétua who was frightened of geese. She goes on, without faltering, through all forty, and then through the ones who were not sick.",
                 "Benedita, que roncava. Luzia, que roubava figos, Ana do joelho ruim, Ana da voz boa, Perpétua, que tinha medo de gansos. Ela continua, sem tropeçar, pelas quarenta, e depois pelas que não estavam doentes."), [
        O(t("[Listen until the last name, and absolve her.]", "[Ouvir até o último nome, e absolvê-la.]"), 'absolve', do=['flag:lysenne_absolved', 'conscience:-2', 'esteem:vesper:+12', 'esteem:penitent:+10', 'rumour:player_mercy'], weight='major'),
        O(t("[Walk away in the middle of a name.]", "[Ir embora no meio de um nome.]"), 'refuse', do=['flag:lysenne_condemned', 'conscience:+2', 'rumour:player_feared']),
    ], speaker='narrator'),
    'penance': N(t("And? Be exact. The sin is always in the adverbs.",
                   "E então? Seja exato. O pecado está sempre nos advérbios."), [
        O(t("I enjoyed it, Mother.", "Gostei, Madre."), 'liked', do=['conscience:+2']),
        O(t("I took no pleasure in it.", "Não tive prazer nenhum."), 'absolve', do=['flag:lysenne_absolved', 'conscience:-2', 'esteem:vesper:+12', 'rumour:player_mercy']),
    ]),
    'liked': N(t("Then you are mine after all, and I need leave no other heir. Take the heart. It will not beat for anyone who is sorry.",
                 "Então você é dos meus, afinal, e não preciso deixar outro herdeiro. Leve o coração. Ele não bate para quem se arrepende."), end=True),
    'absolve': N(t("The last name is her own, and it takes her two tries to say it. After that there is a habit folded on the dais with nobody in it, and a smell of figs.",
                   "O último nome é o dela, e ela precisa de duas tentativas para dizê-lo. Depois há um hábito dobrado sobre o estrado, sem ninguém dentro, e um cheiro de figo."), end=True, speaker='narrator'),
    'refuse': N(t("Quite right, I should not have given it either. Will you do one smaller thing, then, which costs no forgiveness at all?",
                  "Muito bem, eu também não teria dado. Faria então uma coisa menor, que não custa perdão nenhum?"), [
        O(t("Name it.", "Diga."), 'candle'),
        O(t("Nothing. You get nothing.", "Nada. A senhora não leva nada."), 'nothing', do=['grudge:+4']),
    ]),
    'candle': N(t("Light a candle for Perpétua. She was frightened of geese and she was frightened of the dark, and I was the last thing she saw, and I should like the last thing to have been something else.",
                  "Acenda uma vela para Perpétua. Ela tinha medo de gansos e tinha medo do escuro, a última coisa que viu fui eu, e eu gostaria que a última coisa tivesse sido outra."), end=True),
    'nothing': N(t("How well you have been catechised.", "Que boa catequese a sua."), end=True),
}, tags=['faction:vesper', 'boss:lysenne', 'phase:post', 'kind:boss', 'needs:flag:boss_lysenne_slain', 'trigger:boss_post']))

SCENES.append(S('lysenne_leave', 'lysenne', {
    'start': N(t("Before you go. They will ask you, at home, what was waiting on the other side of the dusk.",
                 "Antes de ir. Vão lhe perguntar, em casa, o que havia à espera do outro lado do crepúsculo."), [
        O(t("I will tell them it was a woman who was lonely.", "Vou dizer que era uma mulher sozinha."), 'lonely', do=['conscience:-1']),
        O(t("I will tell them it was a monster.", "Vou dizer que era um monstro."), 'monster', do=['conscience:+1']),
        O(t("I will tell them it was my grandmother.", "Vou dizer que era a minha avó."), 'blood', if_=['line:vesper'], show=True,
          why=t("[House Vesper] she is no kin of yours", "[Casa Vesper] ela não é do seu sangue")),
    ]),
    'lonely': N(t("Yes. It is the same confession, told kindly.", "Sim. É a mesma confissão, contada com bondade."), end=True),
    'monster': N(t("Then they will sleep well, and so it is a charitable lie.", "Então vão dormir bem, e portanto é uma mentira caridosa."), end=True),
    'blood': N(t("Sit up straight when you say it.", "Endireite as costas quando disser."), end=True),
}, tags=['faction:vesper', 'boss:lysenne', 'phase:leave', 'kind:boss', 'needs:flag:boss_lysenne_slain', 'trigger:boss_leave']))

# The Winter King

SCENES.append(S('skoll_pre', 'skoll', {
    'start': N(t("Hush a moment. I have been watching that sun go down since before there were words for down, and I am to eat it when it touches the hill, and it has been about to touch the hill for nine thousand years. You may entertain me. What is winter for?",
                 "Quieto um momento. Vejo aquele sol se pôr desde antes de haver palavra para pôr, devo comê-lo quando ele tocar o morro, e faz nove mil anos que ele está quase tocando o morro. Pode me distrair. Para que serve o inverno?"), [
        O(t("For finding out who will share a fire.", "Para descobrir quem divide o fogo."), 'fire', do=['flag:skoll_riddled', 'conscience:-1']),
        O(t("For thinning the weak.", "Para ceifar os fracos."), 'weak', do=['flag:skoll_riddled', 'conscience:+1']),
        O(t("Hrodulf would have said: for carrying stones.", "Hrodulf teria dito: para carregar pedras."), 'stones', if_=['flag:hrodulf_truth'], show=True,
          why=t("[Hrodulf's truth] you never heard what the old Alpha learned", "[A verdade de Hrodulf] você nunca ouviu o que o velho Alfa aprendeu")),
        O(t("I did not come here for riddles.", "Não vim atrás de charadas."), 'dull'),
    ]),
    'fire': N(t("A den answer. I had a den once, it was very warm and I was never once magnificent in it. Come, let me see whether you can be both.",
                "Resposta de toca. Eu tive uma toca, era muito quente e eu não fui magnífico nela uma única vez. Venha, deixe-me ver se você consegue ser as duas coisas."), end=True),
    'weak': N(t("My answer, for the first four thousand years. Then I noticed that I had thinned everybody, and that there was no one left to be stronger than. You will enjoy that part less than you expect.",
                "A minha resposta, nos primeiros quatro mil anos. Depois reparei que tinha ceifado todo mundo, e que não restava de quem ser mais forte. Você vai gostar dessa parte menos do que imagina."), end=True),
    'stones': N(t("Hrodulf. The little grey one with the hip, I heard him counting. He carried every one of them up that hill and not once asked me to make them lighter, do you know how rare that is in a prayer?",
                  "Hrodulf. O cinzento miúdo do quadril, eu o ouvia contando. Carregou cada uma morro acima e nem uma vez me pediu que as fizesse mais leves; sabe como isso é raro numa oração?"), [
        O(t("Then fight me for his sake.", "Então lute comigo por ele."), 'end', do=['flag:skoll_riddled', 'esteem:frostfang:+8']),
        O(t("He deserved a better god.", "Ele merecia um deus melhor."), 'dull'),
    ]),
    'dull': N(t("No riddles. Then what did you come for, to a creature who owns nothing but time?",
                "Nada de charadas. Então veio buscar o quê, com uma criatura que não tem nada além de tempo?"), [
        O(t("Your crown.", "A sua coroa."), 'crown', do=['conscience:+1']),
        O(t("To give you something to do.", "Vim lhe dar o que fazer."), 'gift', do=['conscience:-1']),
    ]),
    'crown': N(t("Then you will be a short evening, in an evening that does not end. How disappointing for us both.",
                 "Então você será uma noite curta, num anoitecer que não acaba. Que decepção para nós dois."), end=True),
    'gift': N(t("Oh. Nobody has brought me a present since the mammoths. Come here, come here, I will try so hard not to finish it quickly.",
                "Ah. Ninguém me traz um presente desde os mamutes. Venha cá, venha cá, vou fazer um esforço enorme para não acabar com ele depressa."), end=True),
}, tags=['faction:frostfang', 'boss:skoll', 'phase:pre', 'kind:boss', 'trigger:boss_pre']))

SCENES.append(S('skoll_post', 'skoll', {
    'start': N(t("He falls as a hillside falls, for a long time, and when the snow settles the great head is level with yours. One eye finds you, and then looks past you, anxiously, at the sun.",
                 "Ele cai como cai uma encosta, demoradamente, e quando a neve assenta a cabeça enorme está na altura da sua. Um olho encontra você e depois olha além, aflito, para o sol."), [
        O(t("It is still there.", "Continua lá."), 'there'),
        O(t("You wanted to know what winter is for.", "O senhor queria saber para que serve o inverno."), 'answer', if_=['flag:skoll_riddled'], show=True,
          why=t("[Riddle] you gave him no answer before the fight", "[Charada] você não lhe deu resposta antes da luta")),
        O(t("[Put out the eye.]", "[Vazar o olho.]"), 'cruel', do=['conscience:+3', 'esteem:frostfang:-15', 'grudge:+10', 'rumour:player_feared']),
    ], speaker='narrator'),
    'there': N(t("I was made for one meal and I never had it. Somebody must be hungry at that sun or it will think it can do as it likes. Will you take the hunger, or will you let the thing set in peace?",
                 "Fui feito para uma refeição e nunca a comi. Alguém tem de ter fome daquele sol, ou ele vai achar que pode fazer o que quiser. Você fica com a fome, ou deixa a coisa se pôr em paz?"), [
        O(t("Let it set. You can stop now.", "Deixe que se ponha. O senhor pode parar."), 'peace', do=['flag:skoll_sun_left', 'conscience:-2', 'esteem:frostfang:+10', 'esteem:dawn:+6', 'rumour:player_mercy'], weight='major'),
        O(t("I will be hungry at it for you.", "Eu passo fome dele em seu lugar."), 'hunger', do=['flag:skoll_hunger_taken', 'conscience:+2', 'esteem:frostfang:+15', 'esteem:dawn:-15'], weight='major'),
    ]),
    'answer': N(t("I did. And having been thrown down in it by something so small, I believe I have it now myself: it is for being over.",
                  "Queria. E tendo sido derrubado nele por uma coisa tão pequena, acho que agora eu mesmo sei: serve para acabar."), [
        O(t("[Stay until his breath stops smoking.]", "[Ficar até o bafo dele parar de fumegar.]"), 'peace', do=['flag:skoll_sun_left', 'conscience:-1']),
    ]),
    'peace': N(t("The eye closes. On the horizon, for the first time in nine thousand years and by perhaps the width of a hair, the sun goes down a little.",
                 "O olho se fecha. No horizonte, pela primeira vez em nove mil anos e talvez pela largura de um fio de cabelo, o sol desce um pouco."), end=True, speaker='narrator'),
    'hunger': N(t("Then open your mouth. It goes in cold, like the first breath out of doors in January, and from now until you die you will find sunsets very slightly appetising.",
                  "Então abra a boca. Entra frio, feito o primeiro fôlego fora de casa no inverno, e daqui até morrer você vai achar o pôr do sol ligeiramente apetitoso."), end=True),
    'cruel': N(t("He does not make a sound. He turns his head, with enormous patience, so that he can go on watching with the other one.",
                 "Ele não solta um som. Vira a cabeça, com uma paciência imensa, para poder continuar olhando com o outro."), end=True, speaker='narrator'),
}, tags=['faction:frostfang', 'boss:skoll', 'phase:post', 'kind:boss', 'needs:flag:boss_skoll_slain', 'trigger:boss_post']))

SCENES.append(S('skoll_leave', 'skoll', {
    'start': N(t("A voice comes up through the snow as you turn away, very large and very drowsy. Little one. When you get home, is anybody waiting up for you?",
                 "Uma voz sobe pela neve quando você se vira, imensa e sonolenta. Pequeno. Quando chegar em casa, tem alguém esperando acordado?"), [
        O(t("Yes.", "Tem."), 'yes', do=['conscience:-1']),
        O(t("No.", "Não."), 'no'),
        O(t("A whole pack.", "Uma matilha inteira."), 'pack', if_=['pact:werewolf'], show=True,
          why=t("[Werewolf] you run with no pack", "[Lobisomem] você não corre com matilha nenhuma")),
    ], speaker='narrator'),
    'yes': N(t("Then walk faster.", "Então ande mais depressa."), end=True),
    'no': N(t("Then find somebody before you become impressive. Afterwards it is very difficult.", "Então arranje alguém antes de ficar impressionante. Depois é muito difícil."), end=True),
    'pack': N(t("Then be the last one through the door. That is all a king is.", "Então seja o último a passar pela porta. Ser rei é só isso."), end=True),
}, tags=['faction:frostfang', 'boss:skoll', 'phase:leave', 'kind:boss', 'needs:flag:boss_skoll_slain', 'trigger:boss_leave']))

# The Last Dawn

SCENES.append(S('morrow_pre', 'morrow', {
    'start': N(t("Oh, you are so tired. I can see all of it on you, every night you lay awake listening at the door, and I can make a morning that does not end; nothing will ever come out of the dark again because there will be no dark. Would you like that?",
                 "Ah, você está tão cansado. Vejo tudo em você, cada noite em claro escutando atrás da porta, e posso fazer uma manhã que não acaba; nada nunca mais vai sair do escuro porque não haverá escuro. Você gostaria?"), [
        O(t("And when do the children sleep?", "E quando é que as crianças dormem?"), 'sleep'),
        O(t("Yes. God help me, yes.", "Gostaria. Deus me perdoe, gostaria."), 'yes', do=['flag:morrow_accepted_light', 'conscience:+1'], weight='major'),
        O(t("Aldric knelt to you for thirty-one years, and doubted.", "Aldric se ajoelhou ao senhor por trinta e um anos, e duvidava."), 'aldric', if_=['flag:aldric_read_name'], show=True,
          why=t("[Aldric's ledger] you do not know what he doubted", "[Livro de Aldric] você não sabe do que ele duvidava")),
        O(t("No. The world needs its nights.", "Não. O mundo precisa das suas noites."), 'refuse', do=['flag:morrow_refused_light', 'conscience:-1'], weight='major'),
    ]),
    'sleep': N(t("I had not... they would be safe. The wheat would be gold forever and then white, and then very fine, like flour. They would be so safe.",
                 "Eu não tinha... elas estariam seguras. O trigo seria dourado para sempre, depois branco, depois muito fino, feito farinha. Elas estariam tão seguras."), [
        O(t("That is a desert.", "Isso é um deserto."), 'refuse', do=['flag:morrow_refused_light']),
        O(t("Safe is enough for me.", "Seguras me basta."), 'yes', do=['flag:morrow_accepted_light', 'conscience:+2']),
    ]),
    'aldric': N(t("Aldric. I heard him stop, some nights, in the middle of the word amen. I never understood what he was waiting for me to say.",
                  "Aldric. Em certas noites eu o ouvia parar no meio da palavra amém. Nunca entendi o que ele esperava que eu dissesse."), [
        O(t("Alys Marrable. He was waiting for you to say her name.", "Alys Marrable. Ele esperava que o senhor dissesse o nome dela."), 'refuse', do=['flag:morrow_refused_light', 'conscience:-2', 'esteem:dawn:+6']),
        O(t("Nothing. Finish his work.", "Nada. Termine o trabalho dele."), 'yes', do=['flag:morrow_accepted_light']),
    ]),
    'yes': N(t("Then hold still, beloved. It begins with you, and it will not hurt for very long.",
               "Então fique quieto, meu querido. Começa por você, e não vai doer por muito tempo."), end=True),
    'refuse': N(t("Then you are a part of the dark, and I am so sorry. I am going to love you until there is nothing left.",
                  "Então você é parte do escuro, e eu sinto tanto. Vou amar você até não sobrar nada."), end=True),
}, tags=['faction:dawn', 'boss:morrow', 'phase:pre', 'kind:boss', 'trigger:boss_pre']))

SCENES.append(S('morrow_post', 'morrow', {
    'start': N(t("I am going out. I do not know how it is done, nobody ever showed me, is it always this red at the edges? Please, you have seen it happen, tell me how one sets.",
                 "Estou me apagando. Não sei como se faz, ninguém nunca me mostrou, é sempre assim vermelho nas bordas? Por favor, você já viu acontecer, me ensine como é que se põe."), [
        O(t("Slowly. First you let go of the far hills.", "Devagar. Primeiro você solta os morros mais longe."), 'fields'),
        O(t("Leave something of yourself with me.", "Deixe alguma coisa sua comigo."), 'ember', do=['flag:morrow_ember_kept', 'conscience:+1'], weight='major'),
        O(t("You offered me your morning once.", "O senhor me ofereceu a sua manhã."), 'offer', if_=['flag:morrow_accepted_light'], show=True,
          why=t("[The morning] you never said yes to it", "[A manhã] você nunca disse sim a ela")),
    ]),
    'fields': N(t("The hills. There. And then the fields, and the roofs... and the last window, where somebody small is being told to go to bed?",
                  "Os morros. Pronto. E depois os campos, e os telhados... e a última janela, onde estão mandando alguém pequeno ir dormir?"), [
        O(t("Yes. That one last of all. Good night, Morrow.", "Isso. Essa por último. Boa noite, Morrow."), 'night', do=['flag:morrow_night_granted', 'conscience:-2', 'esteem:dawn:+10', 'esteem:pale:+6', 'rumour:player_mercy'], weight='major'),
        O(t("No. Stop. I want to keep a little.", "Não. Pare. Eu quero guardar um pouco."), 'ember', do=['flag:morrow_ember_kept', 'conscience:+1']),
    ]),
    'offer': N(t("I did, and you said yes, and I failed you. I am sorry you must go on being afraid at night like everybody else.",
                 "Ofereci, você aceitou, e eu falhei. Sinto muito que você tenha de continuar com medo de noite, como todo mundo."), [
        O(t("Then that is what I will have in common with them.", "Então é isso que vou ter em comum com eles."), 'fields', do=['conscience:-1']),
        O(t("Give me what is left of it.", "Dê-me o que sobrou dela."), 'ember', do=['flag:morrow_ember_kept', 'conscience:+1']),
    ]),
    'night': N(t("Good night. Is that all it is? All this time, and it is only like being tucked in.",
                 "Boa noite. É só isso? Esse tempo todo, e é só feito ser posto na cama."), end=True),
    'ember': N(t("What remains fits in your closed hand, and shows red through the fingers. It is warm, and in a voice hardly louder than the warmth it asks: is it morning yet?",
                 "O que resta cabe na sua mão fechada, e transparece vermelho entre os dedos. É quente e, numa voz pouco mais alta que o calor, pergunta: já amanheceu?"), [
        O(t("Not yet. Go back to sleep.", "Ainda não. Volte a dormir."), 'asleep', do=['conscience:-1']),
        O(t("It is morning when I say it is.", "Amanhece quando eu mandar."), 'owned', do=['conscience:+2', 'rumour:player_feared']),
    ], speaker='narrator'),
    'asleep': N(t("It dims, obediently. You will have to give that answer every night for the rest of your life, and you will find that you do not mind.",
                  "Ele se apaga um pouco, obediente. Você vai ter de dar essa resposta todas as noites pelo resto da vida, e vai descobrir que não se importa."), end=True, speaker='narrator'),
    'owned': N(t("It brightens at once, eager as a dog. Somewhere the wheat in a small field turns a shade too gold.",
                 "Ele se acende na hora, ansioso feito um cachorro. Em algum lugar, o trigo de um campo pequeno fica um tom dourado demais."), end=True, speaker='narrator'),
}, tags=['faction:dawn', 'boss:morrow', 'phase:post', 'kind:boss', 'needs:flag:boss_morrow_slain', 'trigger:boss_post']))

SCENES.append(S('morrow_leave', 'morrow', {
    'start': N(t("The dais has gone dim. Where the light stood, a few words are still hanging in the air, losing their heat: before you go, what was it like, the dark, to grow up in?",
                 "O estrado escureceu. Onde estava a luz, umas poucas palavras ainda pairam no ar, esfriando: antes de ir, como era o escuro, para crescer nele?"), [
        O(t("Frightening. There were stars.", "Dava medo. Tinha estrelas."), 'stars', do=['conscience:-1']),
        O(t("Frightening. That was all.", "Dava medo. Era só isso."), 'all', do=['conscience:+1']),
        O(t("It was home. I see better in it.", "Era casa. Eu enxergo melhor nele."), 'home', if_=['pact:vampire'], show=True,
          why=t("[Vampire] the dark was never your house", "[Vampiro] o escuro nunca foi a sua casa")),
    ], speaker='narrator'),
    'stars': N(t("Stars. I never once saw them. I was always in the way.", "Estrelas. Nunca vi nenhuma. Eu estava sempre na frente."), end=True),
    'all': N(t("Then I am sorry I was not enough.", "Então me perdoe por não ter bastado."), end=True),
    'home': N(t("Then somebody was happy in it. I wish I had been told.", "Então alguém foi feliz nele. Queria que tivessem me contado."), end=True),
}, tags=['faction:dawn', 'boss:morrow', 'phase:leave', 'kind:boss', 'needs:flag:boss_morrow_slain', 'trigger:boss_leave']))
