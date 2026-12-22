"""Hunter main-story chain, The Silver Rule, part 1: the oath, the first stake, Article Nine, the tainted friend."""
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
CAST = {
    'edric': ('Sergeant Edric Marsh', 'dawn', 'Gruff drill-master who swears by boots and porridge and is kind only where nobody can see it; believes in the Rule because he has nothing else left.'),
    'tomas': ('Tomas Calloway', 'dawn', 'Your fellow recruit: funny, warm, bad at Latin, keeps a list of dignified ways to die; he is bitten in the fourth chapter.'),
    'helena': ('Inquisitor Helena Voss', 'dawn', 'Courteous, tireless, pours her own tea; believes mercy is a leak in a ship and has drowned people to prove it.'),
}
FLAGS = {
    'hunt_sworn': 'The hunter swore the Silver Rule with a hand on their own coffin lid.',
    'chh_carved_date': 'The hunter carved a death date on their coffin lid at the oath, as Edric did at theirs.',
    'chh_named_first': 'The hunter learned the name of the first vampire they staked, Lottie Ames.',
    'chh_finished_hem': 'The hunter let Lottie Ames finish hemming her shroud before the stake.',
    'chh_article_nine_kept': 'The hunter burned the Weir house at dusk as Article Nine orders, with the family inside.',
    'chh_article_nine_broken': 'The hunter broke Article Nine and brought the Weir child out; Edric lost two fingers.',
    'chh_article_nine_lied': 'The hunter smuggled the Weir child out and reported the whole family burned.',
    'chh_tomas_staked': 'Tomas was bitten and the hunter staked him before he changed.',
    'chh_tomas_hidden': 'Tomas was bitten and the hunter hid him, muzzled, in the old mill.',
    'chh_tomas_sent': 'Tomas was bitten and the hunter put him on the north road under a false name.',
    'chh_tomas_cure': 'Tomas was bitten and the hunter is keeping him human with rosewater while looking for a cure.',
}
RIPPLES = {}
RUMOURS = {}

# ------------------------------------------------------------------ 1. the oath
SCENES.append(S('chh_1', 'edric', {
    'start': n("Every recruit carves their own name into their own coffin lid. That one is yours; it is pine, because nobody has decided yet that you are worth oak. Knife is on the bench.",
               "Todo recruta entalha o próprio nome na tampa do próprio caixão. Aquele é o seu; é de pinho, porque ninguém decidiu ainda que você vale carvalho. A faca está no banco.", [
        o("Carve the name, and nothing else.", "Entalhar o nome, e mais nada.", 'name'),
        o("And if I turn? Who goes in it then?", "E se eu virar um deles? Quem vai aí dentro?", 'turn'),
        o("Carve the name, then today's year, a dash and a blank.", "Entalhar o nome, o ano de hoje e um espaço em branco.", 'date', ['flag:chh_carved_date'], 'major'),
        g("[Creed] I already know what I hold to. Give me the words.", "[Credo] Já sei a que me agarro. Diga as palavras.", 'creed', 'flag:oath_creed', "[Creed] you never swore by the creed", "[Credo] você nunca jurou pelo credo", ['esteem:+2']),
    ]),
    'turn': n("Then whoever loved you best puts you in it, and drives the stake first so your mother does not have to. That is the whole of the Rule, recruit; everything else is commentary. Carve.",
              "Então quem mais gostava de você põe você aí dentro, e crava a estaca antes, para sua mãe não ter de cravar. A Regra é isso, recruta; o resto é comentário. Entalhe.", [
        o("Then I will carve it.", "Então eu entalho.", 'name'),
        o("Then I want it to be you.", "Então quero que seja você.", 'you', ['esteem:+1']),
    ]),
    'you': n("Edric studies you for longer than is comfortable. It has been asked of me three times, he says, and I have kept my word three times, and I would thank you not to make it four.",
             "Edric olha para você por mais tempo do que seria confortável. Já me pediram isso três vezes, diz ele, e cumpri as três, e eu agradeceria se você não fizesse a quarta.", [
        o("Pick up the knife.", "Pegar a faca.", 'name'),
    ], sp='narrator'),
    'date': n("Most of them do not think of the blank until they are thirty. Mine has had a blank for nineteen years and I dust it on Sundays. Leave room for two figures; do not be an optimist.",
              "A maioria só pensa no espaço em branco lá pelos trinta. O meu está em branco há dezenove anos e eu tiro o pó aos domingos. Deixe lugar para dois algarismos; nada de otimismo.", [
        o("Put my hand on the lid and swear.", "Pôr a mão na tampa e jurar.", 'oath'),
    ]),
    'creed': n("Then spare me the trembling and I will spare you the sermon. Half this intake swears to the sun; the sun has never once come down here to help me carry a body.",
               "Então me poupe do tremor que eu poupo você do sermão. Metade desta turma jura pelo sol; o sol nunca desceu aqui uma única vez para me ajudar a carregar um corpo.", [
        o("Put my hand on the lid and swear.", "Pôr a mão na tampa e jurar.", 'oath'),
    ]),
    'name': n("The recruit at the next bench leans over. I spelled mine wrong, he whispers, I am being buried as Tomsa, and I have decided Tomsa was a braver man than I am. Tomas Calloway. Do you want to be friends before one of us dies?",
              "O recruta do banco ao lado se inclina. Escrevi o meu errado, sussurra, vão me enterrar como Tomsa, e resolvi que Tomsa era um homem mais valente do que eu. Tomas Calloway. Quer ser meu amigo antes que um de nós morra?", [
        o("After. It will save time.", "Depois. Poupa tempo.", 'dry'),
        o("Before. Fix your lid, Tomsa.", "Antes. Conserte a sua tampa, Tomsa.", 'warm', ['conscience:-1']),
    ], sp='tomas'),
    'dry': n("Practical. I shall put you on my list, under Dignified, between Falls From A Belfry and Is Eaten While Saying Something Clever. Put your hand on the lid; Marsh is looking.",
             "Prático. Vou pôr você na minha lista, na parte das mortes dignas, entre Cai De Um Campanário e É Devorado Dizendo Algo Espirituoso. Mão na tampa; o Marsh está olhando.", [
        o("I swear the Silver Rule.", "Juro pela Regra de Prata.", 'sworn', ['flag:hunt_sworn', 'esteem:+2'], 'major'),
    ], sp='tomas'),
    'warm': n("I will not. A man should go into the ground with at least one mistake that was entirely his own. Hand on the lid, friend; Marsh is looking.",
              "Não conserto. Um homem deve descer à cova com ao menos um erro que tenha sido inteiramente seu. Mão na tampa, meu amigo; o Marsh está olhando.", [
        o("I swear the Silver Rule.", "Juro pela Regra de Prata.", 'sworn', ['flag:hunt_sworn', 'esteem:+2'], 'major'),
    ], sp='tomas'),
    'oath': n("Say it after me. What the night makes, I unmake; what I love, I unmake first; what I become, let another unmake. Most choke on the middle part.",
              "Repita comigo. O que a noite faz, eu desfaço; o que eu amo, desfaço primeiro; o que eu me tornar, que outro desfaça. A maioria engasga na parte do meio.", [
        o("Say all of it, without stopping.", "Dizer tudo, sem parar.", 'sworn', ['flag:hunt_sworn', 'esteem:+3'], 'major'),
        o("Stop at the middle. Then finish, quieter.", "Parar no meio. Depois terminar, mais baixo.", 'quiet', ['flag:hunt_sworn', 'conscience:-1'], 'major'),
    ]),
    'sworn': n("Good. Porridge at five, boots at six, and the first man who calls this a calling runs the wall until he stops. Sleep while you still sleep well.",
               "Bom. Mingau às cinco, botas às seis, e quem chamar isso de vocação primeiro corre na muralha até parar de chamar. Durma enquanto ainda dorme bem."),
    'quiet': n("He waits until the chapel has emptied. I stopped in the middle too, he says to the candles, and they made me a sergeant for how I finished. Boots at six.",
               "Ele espera a capela esvaziar. Eu também parei no meio, diz às velas, e me fizeram sargento pelo jeito como terminei. Botas às seis."),
}, tags=['char:edric', 'faction:dawn', 'arc:1', 'kind:chain', 'needs:pact:hunter']))

# ------------------------------------------------------------------ 2. the first stake
SCENES.append(S('chh_2', 'edric', {
    'start': n("Cellar under the draper's on Cord Street. She was a seamstress, she has been dead eight days and she has taken one man, who beat his horses. You go down alone; I will sit on these steps and be bored.",
               "Porão da loja de panos na Rua da Corda. Era costureira, está morta há oito dias e levou um homem só, que batia nos cavalos. Você desce só; eu fico aqui nos degraus, me aborrecendo.", [
        o("Go down.", "Descer.", 'below'),
        o("Why give me one who killed a brute?", "Por que me dar uma que matou um bruto?", 'why'),
        g("[Hunter's Mark] Mark her from the stairs, before she can speak.", "[Marca do Caçador] Marcá-la da escada, antes que fale.", 'marked', 'art:hunters_mark', "[Hunter's Mark] you need the art", "[Marca do Caçador] você precisa da arte", ['conscience:+1']),
    ]),
    'why': n("Because the easy ones teach nothing. If your first is a horror with teeth like a harrow, you will spend your life believing they all are, and then one evening a pretty one will ask you the time.",
             "Porque as fáceis não ensinam nada. Se a primeira for um horror com dentes de arado, você passa a vida achando que todas são, e aí numa noite dessas uma bonita pergunta as horas a você.", [
        o("Go down.", "Descer.", 'below'),
    ]),
    'marked': n("She lights up like a church window, needle in hand, and only says oh. It takes four seconds. On the floor beside her is a shroud in good linen, hemmed on three sides.",
                "Ela se acende feito vitral de igreja, agulha na mão, e só diz ah. Leva quatro segundos. No chão ao lado dela há uma mortalha de linho bom, com a bainha feita em três lados.", [
        o("Climb back up.", "Subir de volta.", 'after_fast'),
        o("Sew the fourth side before I climb up.", "Costurar o quarto lado antes de subir.", 'after_hem', ['conscience:-1']),
    ], sp='narrator'),
    'below': n("You will be the hunter, then. Would you wait a little? I am hemming my own shroud, and the woman they will give it to afterwards sews like a butcher.",
               "Você deve ser quem vem me matar. Espera um pouco? Estou fazendo a bainha da minha mortalha, e a mulher a quem vão entregar o serviço depois costura feito um açougueiro.", [
        o("Sit on the barrel and wait until she bites the thread.", "Sentar no barril e esperar até ela cortar o fio com os dentes.", 'hem', ['flag:chh_finished_hem', 'conscience:-1'], 'major'),
        o("What is your name?", "Como você se chama?", 'named', ['flag:chh_named_first']),
        o("No. Now.", "Não. Agora.", 'now', ['conscience:+1'], 'major'),
    ], sp='npc'),
    'named': n("Lottie Ames. Nobody has asked since I died; it is astonishing how quickly one becomes an it. There, now it will be harder for you, and I am a little bit glad.",
               "Lottie Ames. Ninguém perguntou desde que morri; é espantoso como a gente vira coisa depressa. Pronto, agora vai ser mais difícil para você, e eu fico um pouquinho contente.", [
        o("Finish your hem, Lottie.", "Termine a bainha, Lottie.", 'hem', ['flag:chh_finished_hem', 'conscience:-1'], 'major'),
        o("It is harder. I am doing it anyway.", "É mais difícil. Faço assim mesmo.", 'now', ['conscience:+1'], 'major'),
    ], sp='npc'),
    'hem': n("Thirty-one minutes. She shows you a blind stitch, so it will not be seen from outside, then folds the linen over her arm and lifts her chin so that you will have a clear line to the ribs.",
             "Trinta e um minutos. Ela mostra a você um ponto invisível, desses que não aparecem por fora, depois dobra o linho no braço e ergue o queixo para que você veja bem onde ficam as costelas.", [
        o("Do it cleanly, and climb back up.", "Fazer limpo, e subir de volta.", 'after_hem'),
    ], sp='narrator'),
    'now': n("The stake goes in off the mark and you have to lean on it. She keeps hold of the needle the whole time, and afterwards you cannot get it out of her fingers.",
             "A estaca entra fora do lugar e você precisa jogar o peso do corpo. Ela não larga a agulha em nenhum momento, e depois você não consegue tirá-la dos dedos dela.", [
        o("Climb back up.", "Subir de volta.", 'after_fast'),
    ], sp='narrator'),
    'after_fast': n("There is a bucket by your left boot. Use it; I put it there before you went down. I used one at Ashcombe in front of a bishop, so you are already doing better than me.",
                    "Tem um balde do lado da sua bota esquerda. Use; botei ali antes de você descer. Eu usei um em Ashcombe na frente de um bispo, então você já está indo melhor do que eu.", [
        o("Does it get easier?", "Fica mais fácil?", 'easier'),
        o("Use the bucket.", "Usar o balde.", 'bucket', ['esteem:+2']),
    ]),
    'after_hem': n("You took a long while. Edric looks at the thread caught on your sleeve, picks it off and puts it in his own pocket. Report will say four minutes.",
                   "Você demorou. Edric olha para a linha presa na sua manga, tira-a dali e guarda no próprio bolso. No relatório vão ser quatro minutos.", [
        o("Does it get easier?", "Fica mais fácil?", 'easier'),
        o("Write the real time.", "Escreva o tempo verdadeiro.", 'bucket', ['esteem:-1', 'conscience:-1']),
    ]),
    'easier': n("Yes. That is the worst thing I will ever tell you, so take it now and do not ask me again. Here: a stake of your own, ash wood, and keep the point dry.",
                "Fica. É a pior coisa que eu vou lhe dizer na vida, então ouça agora e não me pergunte de novo. Tome: uma estaca sua, de freixo, e mantenha a ponta seca.", [
        o("Take the stake.", "Pegar a estaca.", 'end', ['give:noctis:sharpened_stake*1', 'esteem:+2'], 'major'),
        o("I do not want it to get easier.", "Não quero que fique mais fácil.", 'resist', ['give:noctis:sharpened_stake*1', 'conscience:-1'], 'major'),
    ]),
    'resist': n("Then keep a bucket, he says. The day you can do one of these and want your supper after, come and tell me, and I will take that thing off you and find you work with horses.",
                "Então guarde um balde, diz ele. No dia em que fizer uma dessas e tiver fome depois, venha me contar, que eu tiro isso de você e lhe arranjo serviço com cavalos."),
    'bucket': n("He holds your collar out of the way while you are sick, with the patience of a man holding a gate for cattle. Neither of you ever mentions it.",
                "Ele segura a sua gola enquanto você vomita, com a paciência de quem segura uma porteira para o gado passar. Nenhum dos dois jamais toca no assunto.", sp='narrator'),
}, tags=['char:edric', 'faction:dawn', 'arc:2', 'kind:chain', 'needs:pact:hunter', 'needs:flag:seen_chh_1']))

# ------------------------------------------------------------------ 3. Article Nine
SCENES.append(S('chh_3', 'edric', {
    'start': n("Weir house, green door: the father turned on Friday and barred it from inside with his wife and a girl of six. Article Nine: if the door is not open by dusk, the house burns. You have the torch and about half an hour of sun.",
               "Casa dos Weir, porta verde: o pai virou na sexta e trancou tudo por dentro com a mulher e uma menina de seis anos. Artigo Nono: se a porta não abrir até o anoitecer, a casa queima. A tocha é sua, e sobra meia hora de sol.", [
        o("Call to the girl through the shutters.", "Chamar a menina pelas venezianas.", 'call'),
        o("Read me the Article. All of it.", "Leia o Artigo para mim. Inteiro.", 'article'),
        o("Then we burn it now, while it is easy.", "Então queimamos já, enquanto é fácil.", 'burn'),
        g("[Net Launcher] I can pin him to the floor. Open a window.", "[Lançador de Rede] Consigo prendê-lo no chão. Abra uma janela.", 'net', 'art:net_launcher', "[Net Launcher] you need the art", "[Lançador de Rede] você precisa da arte"),
    ]),
    'article': n("That a house which shelters the turned is itself turned, and that pity for those within is paid for by the street without. It was written after Mallory Row, where a sergeant waited for dark and lost ninety-four people. It is a good law, and I hate it.",
                 "Que a casa que abriga o virado está ela mesma virada, e que a pena dos de dentro quem paga é a rua de fora. Foi escrito depois de Mallory Row, onde um sargento esperou escurecer e perdeu noventa e quatro pessoas. É uma boa lei, e eu a detesto.", [
        o("Call to the girl through the shutters.", "Chamar a menina pelas venezianas.", 'call'),
        o("A good law, then. Give me the flint.", "Uma boa lei, então. Me dê a pederneira.", 'burn'),
    ]),
    'call': n("After a long time a small voice answers. Mama says I am to be very quiet because Papa is hungry, she says. Is it supper soon?",
              "Depois de muito tempo, uma voz pequena responde. Mamãe disse que é para eu ficar bem quietinha porque o papai está com fome, ela diz. Já vai ser o jantar?", [
        o("Go in. After dark if I must.", "Entrar. No escuro, se for preciso.", 'inside', ['conscience:-1'], 'major'),
        o("Light the torch. Ninety-four people.", "Acender a tocha. Noventa e quatro pessoas.", 'burn'),
        o("Get her out the coal chute, and burn an empty room.", "Tirá-la pelo alçapão do carvão, e queimar uma casa sem ela.", 'chute'),
    ], sp='npc'),
    'net': n("The net takes him across the kitchen table and holds for exactly as long as it takes a man to lift a child over a sill. It does not hold for as long as it takes Edric to withdraw his hand.",
             "A rede o derruba sobre a mesa da cozinha e aguenta exatamente o tempo de passar uma criança por cima do parapeito. Não aguenta o tempo de Edric recolher a mão.", [
        o("Drag them both clear.", "Arrastar os dois para longe.", 'broken', ['flag:chh_article_nine_broken', 'conscience:-1', 'esteem:+1'], 'major'),
    ], sp='narrator'),
    'inside': n("Then you go in with me, on my order, so that it is my name they hang it on. Edric takes off his coat and folds it with great care on the step. Behind me, recruit, and stay behind me.",
                "Então você entra comigo, por ordem minha, para que seja no meu nome que pendurem a culpa. Edric tira o casaco e o dobra com todo o cuidado no degrau. Atrás de mim, recruta, e fique atrás de mim.", [
        o("Take the girl and do not look at the kitchen.", "Pegar a menina e não olhar para a cozinha.", 'broken', ['flag:chh_article_nine_broken', 'esteem:+1'], 'major'),
        o("Step in front of him.", "Passar à frente dele.", 'front', ['flag:chh_article_nine_broken', 'conscience:-1'], 'major'),
    ]),
    'front': n("He drags you back by the belt so hard the buckle breaks, and the father's teeth close on his hand where your throat had been. I said behind, he says, conversationally, while he drives the stake with the other.",
               "Ele puxa você para trás pelo cinto com tanta força que a fivela arrebenta, e os dentes do pai se fecham na mão dele, onde estava o seu pescoço. Eu disse atrás, fala ele, em tom de conversa, enquanto crava a estaca com a outra.", [
        o("Carry the girl out.", "Levar a menina para fora.", 'broken'),
    ], sp='narrator'),
    'broken': n("Two fingers, and I was not using them for anything clever. He is binding the hand with his teeth. The girl lives, so you will write that the Article was broken and by whom, and you will spell Marsh correctly.",
                "Dois dedos, e eu não fazia nada de inteligente com eles. Ele amarra a mão com os dentes. A menina vive, então você vai escrever que o Artigo foi descumprido e por quem, e vai escrever Marsh sem erro."),
    'chute': n("She comes down the chute black as a sweep and holding a wooden duck. Edric looks at her, then at the street, then anywhere else. I appear to have gone blind, he says; how many were in that house, recruit?",
               "Ela desce pelo alçapão preta feito limpa-chaminés, agarrada a um pato de madeira. Edric olha para ela, depois para a rua, depois para qualquer outro lado. Parece que fiquei cego, diz; quantos havia naquela casa, recruta?", [
        o("Three. All three burned.", "Três. Os três queimaram.", 'lied', ['flag:chh_article_nine_lied', 'conscience:-1'], 'major'),
        o("Three, and one came out alive. Write it.", "Três, e uma saiu viva. Escreva.", 'broken', ['flag:chh_article_nine_broken', 'esteem:+2'], 'major'),
    ]),
    'lied': n("Three, he repeats, writing. You will pay a baker's widow in the hill villages for her keep until she is grown, and every payment will be a confession with your name on it. Congratulations on your first child.",
              "Três, ele repete, escrevendo. Você vai pagar a uma viúva de padeiro, nas aldeias da serra, o sustento dela até crescer, e cada pagamento vai ser uma confissão com o seu nome. Meus parabéns pelo primeiro filho."),
    'burn': n("Thatch goes quickly. You will learn afterwards that the worst part is how little noise there is, and then you will learn that it was not the worst part. Edric stands beside you until the roof falls, so that you are not the only one who did it.",
              "Sapé queima depressa. Você vai aprender depois que o pior é o pouco barulho, e mais tarde vai aprender que isso não era o pior. Edric fica ao seu lado até o telhado cair, para que você não seja a única pessoa que fez aquilo.", [
        o("Stay until the last beam is down.", "Ficar até a última viga cair.", 'kept', ['flag:chh_article_nine_kept', 'conscience:+1', 'esteem:+2'], 'major'),
        o("Walk away before it is finished.", "Ir embora antes de acabar.", 'kept', ['flag:chh_article_nine_kept', 'conscience:+2'], 'major'),
    ], sp='narrator'),
    'kept': n("The Article was kept and the street is alive to complain about the smoke. There was a green door this morning. That is all the sermon I have.",
              "O Artigo foi cumprido e a rua está viva para reclamar da fumaça. Hoje de manhã havia uma porta verde. É todo o sermão que eu tenho."),
}, tags=['char:edric', 'faction:dawn', 'arc:3', 'kind:chain', 'needs:pact:hunter', 'needs:flag:seen_chh_2']))

# ------------------------------------------------------------------ 4. the tainted friend
SCENES.append(S('chh_4', 'tomas', {
    'start': n("So. Amusing story. Tomas is sitting in the straw of the end stall with his collar pulled down, and the two holes under his ear have already stopped bleeding. It is going on the list under Undignified, and I would like a second opinion.",
               "Então. História engraçada. Tomas está sentado na palha da última baia com a gola puxada, e os dois furos embaixo da orelha já pararam de sangrar. Vai para a lista, na parte das mortes indignas, e eu queria uma segunda opinião.", [
        o("How long?", "Quanto tempo?", 'long'),
        o("What I love, I unmake first.", "O que eu amo, desfaço primeiro.", 'oath'),
    ]),
    'long': n("Three nights, if the books are right, and I never once finished a book. Today the horses will not let me touch them. I find that I mind that more than the dying.",
              "Três noites, se os livros estiverem certos, e eu nunca terminei um livro. Hoje os cavalos não me deixam encostar neles. Descobri que isso me dói mais do que morrer.", [
        o("We have three nights, then. Listen to me.", "Então temos três noites. Me escute.", 'ways'),
        o("Then let us not spend them.", "Então não vamos gastá-las.", 'oath'),
    ]),
    'oath': n("He laughs until he coughs. That is the part I choked on, you know, the middle part. If it is to be tonight, do it while I am still funny; I could not bear to be a dull monster.",
              "Ele ri até tossir. Foi nessa parte que eu engasguei, sabe, a do meio. Se for hoje, faça enquanto eu ainda tenho graça; eu não suportaria ser um monstro sem assunto.", [
        o("Put the stake to his ribs and let him finish the joke.", "Encostar a estaca nas costelas e deixar que termine a piada.", 'staked', ['flag:chh_tomas_staked', 'conscience:+2', 'esteem:+3'], 'defining',
          ("You will kill your friend while he is still himself, and no later choice can bring him back. This cannot be undone.", "Você vai matar o seu amigo enquanto ele ainda é ele mesmo, e nenhuma escolha futura o traz de volta. Isso não pode ser desfeito.")),
        o("Not tonight. There are other ways to read that line.", "Hoje não. Existem outros jeitos de ler esse verso.", 'ways'),
    ]),
    'ways': n("I am open to suggestions, up to and including miracles. He picks straw off his knees with great concentration, and will not look at you, in case the answer shows on your face first.",
              "Aceito sugestões, inclusive milagres. Ele cata palha dos joelhos com enorme concentração e não olha para você, para o caso de a resposta aparecer antes no seu rosto.", [
        o("The old mill. A chain, a muzzle and me every night.", "O moinho velho. Uma corrente, uma focinheira e eu, toda noite.", 'mill'),
        o("The north road. A false name. Never write to me.", "A estrada do norte. Um nome falso. Nunca me escreva.", 'road'),
        g("[Rosewater] It will hold the change back while I find a cure.", "[Água de Rosas] Ela segura a mudança enquanto procuro uma cura.", 'cure', 'item:noctis:rosewater_vial*1', "[Rosewater] you carry none", "[Água de Rosas] você não tem nenhuma", ['take:noctis:rosewater_vial*1']),
        o("I was wrong to wait. Close your eyes.", "Errei em esperar. Feche os olhos.", 'oath'),
    ], sp='narrator'),
    'mill': n("A muzzle. My mother always said I would come to it. And if the Captain finds out, or anyone does, they will put you in the box beside mine, the nicely carved one.",
              "Uma focinheira. Mamãe sempre disse que eu acabaria assim. E se a Capitã descobrir, ou qualquer um, botam você no caixão ao lado do meu, aquele bem entalhado.", [
        g("Captain Hale keeps her own brother alive. It can be done.", "A Capitã Hale mantém o próprio irmão vivo. Dá para fazer.", 'hale', 'flag:beatrix_hid_brother', "[Hale's secret] you know of nobody who has done it", "[Segredo de Hale] você não conhece ninguém que tenha feito isso", ['flag:chh_tomas_hidden', 'conscience:-1'], 'major'),
        o("Then we will be excellent liars. Get up.", "Então vamos mentir muito bem. Levante.", 'hidden', ['flag:chh_tomas_hidden', 'conscience:-1'], 'major'),
        o("No. I cannot feed you for forty years.", "Não. Não posso alimentar você por quarenta anos.", 'ways'),
    ]),
    'hale': n("The Captain. Scripture-at-breakfast Hale. He puts his face in his hands and you cannot tell which way he is crying. Then I should like a window, please, if it is to be years.",
              "A Capitã. Hale, a que cita as Escrituras no café. Ele esconde o rosto nas mãos e não dá para saber de que jeito está chorando. Então eu queria uma janela, por favor, se vão ser anos."),
    'hidden': n("He stands, and on the way past he stops at Duchess's stall without touching her. Goodbye, madam, he says to the horse. You were always too good for me.",
                "Ele se levanta e, ao passar, para diante da baia da Duquesa sem encostar nela. Adeus, visita ilustre, diz à égua. A senhora sempre foi muito para mim."),
    'road': n("Never write. You have met me; you know that is the cruellest term you could set. He takes your coat, your bread and, after some thought, your hat.",
              "Nunca escrever. Você me conhece; sabe que é a condição mais cruel que podia impor. Ele leva o seu casaco, o seu pão e, depois de pensar um pouco, o seu chapéu.", [
        o("Go, before I remember what I swore.", "Vá, antes que eu me lembre do que jurei.", 'gone', ['flag:chh_tomas_sent', 'conscience:-1'], 'major'),
        o("Wait. I cannot let you hunt strangers.", "Espere. Não posso soltar você em cima de desconhecidos.", 'ways'),
    ]),
    'gone': n("If you ever receive an unsigned letter containing a truly terrible Latin pun, it is from nobody at all. He goes up the north road whistling, badly, until the dark takes the tune.",
              "Se um dia você receber uma carta sem assinatura com um trocadilho em latim realmente infame, não é de ninguém. Ele sobe a estrada do norte assobiando, mal, até o escuro levar a melodia."),
    'cure': n("He drinks it and gags. It tastes like a bishop's handkerchief, he says, and for the first time today there is colour in him. One vial a day until you find something better, and we both know there may be nothing better.",
              "Ele bebe e engasga. Tem gosto de lenço de bispo, diz, e pela primeira vez hoje há cor no rosto dele. Um frasco por dia até você achar coisa melhor, e nós dois sabemos que pode não haver coisa melhor.", [
        o("The Sunken Catacombs have older books. I will go.", "As Catacumbas Submersas têm livros mais velhos. Eu vou.", 'staked_no', ['flag:chh_tomas_cure', 'quest.start:relic', 'conscience:-1'], 'major'),
        o("I promise you nothing but the next vial.", "Não prometo nada além do próximo frasco.", 'staked_no', ['flag:chh_tomas_cure'], 'major'),
    ]),
    'staked': n("A man walks into a chapel, he begins, and you let him get as far as the bishop. You never hear how it ends. For the rest of your life, in quiet rooms, you will try to finish it.",
                "Um homem entra numa capela, ele começa, e você o deixa chegar até o bispo. Você nunca fica sabendo como termina. Pelo resto da vida, em salas silenciosas, vai tentar terminar essa piada.", sp='narrator'),
    'staked_no': n("The next vial will do. Most of life is the next vial. Now go away and let me write this down, it is the first good line I have had since I died.",
                   "O próximo frasco está ótimo. A vida quase toda é o próximo frasco. Agora me deixe anotar isso, é a primeira frase boa que me sai desde que eu morri."),
}, tags=['char:tomas', 'faction:dawn', 'arc:4', 'kind:chain', 'needs:pact:hunter', 'needs:flag:seen_chh_3']))
