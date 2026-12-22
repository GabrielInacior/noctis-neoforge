"""Countess Maren, Elder of House Vesper: the gallery audience, the Challenge, and what she leaves behind."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'maren': ('Countess Maren, Elder of House Vesper', 'vesper', 'patient, courtly, keeps a plaster cast of every face that ever mattered to her; the one empty frame is her own')}
FLAGS = {
    'maren_pledged': 'the player gave Countess Maren their face and their service in her gallery',
    'maren_refused': 'the player refused to sit for Maren, or broke the sitting',
    'maren_knows_frame': 'the player learned that the empty frame in Maren\'s gallery is for her own face',
    'maren_parley': 'before the Challenge the player promised Maren her face would be kept',
    'maren_scorned': 'before the Challenge the player told Maren her face would be broken',
    'maren_face_kept': 'after the Challenge the player took Maren\'s death mask and hung it in the empty frame',
    'maren_face_broken': 'after the Challenge the player broke Maren\'s death mask',
    'compact_vesper_bond1': 'engine: the player described Maren to herself (Bond 1 of the Compact with Vesper); also raised by the bond: effect',
    'compact_vesper_bond2': 'engine: the player set a Mirror Monolith before Maren\'s empty frame (Bond 2)',
    'compact_vesper_bond3': 'engine: the player answered what Maren looks like and was given her Tessera (Bond 3)',
}
RIPPLES = {}
RUMOURS = {
    'maren_pledge': ('There is a new face in the Countess\'s gallery, they say, and the one it belongs to is still walking about.', 'Dizem que há um rosto novo na galeria da Condessa, e que o dono dele continua andando por aí.'),
    'player_mercy': ('There is one who kills the great ones and then stays to close their eyes.', 'Há alguém que mata os grandes e depois fica para lhes fechar os olhos.'),
    'player_cruel': ('There is one for whom killing is not enough; they break what is left afterwards.', 'Há alguém a quem matar não basta; depois ainda quebra o que sobrou.'),
}

SCENES.append(S('maren_audience', 'maren', {
    'start': N(t("Come closer, into the lamp. Four hundred and sixteen faces hang on these walls, each cast in plaster on the last night its owner was interesting, and I have been standing here deciding whether yours would be an addition or an expense.",
                 "Aproxime-se, para a luz. Há quatrocentos e dezesseis rostos nestas paredes, cada um moldado em gesso na última noite em que o dono foi interessante, e eu estava aqui decidindo se o seu seria uma aquisição ou uma despesa."), [
        O(t("Then decide. I will sit for the plaster.", "Então decida. Eu poso para o gesso."), 'sitting'),
        O(t("Who were they?", "Quem eram eles?"), 'faces'),
        O(t("The empty frame. I came back for it.", "A moldura vazia. Voltei por ela."), 'frame', if_=['flag:compact_vesper_bond1'], show=True,
          why=t("[Bond] describe her to herself first", "[Laço] descreva-a para ela mesma primeiro")),
        O(t("I did not come for a portrait. Draw.", "Não vim por um retrato. Desembainhe."), 'draw', weight='major'),
    ]),
    'draw': N(t("Then you came for the other thing, and I would rather it were done on the carpet than on the stairs. My Court will come when I ring; it always does. Mind the lamp.",
                "Então veio pela outra coisa, e eu preferiria que fosse feito no tapete e não na escada. A minha Corte vem quando eu toco; sempre vem. Cuidado com o lampião."), [
        O(t("[Draw your blade.]", "[Desembainhar a lâmina.]"), 'end', do=['fight'], weight='major'),
        O(t("Not yet. I have more to ask.", "Ainda não. Tenho mais a perguntar."), 'start'),
    ]),
    'faces': N(t("A bishop who blessed the wine before he learned what was in it. Twin sisters who poisoned each other on the same evening, out of pure sympathy. A boy who played the harpsichord for me one winter and asked, at the end of it, to be allowed to grow old. I allowed it, and that is his face at seventy-nine.",
                 "Um bispo que abençoou o vinho antes de saber o que havia nele. Irmãs gêmeas que se envenenaram na mesma noite, por pura simpatia. Um menino que tocou cravo para mim durante um inverno e me pediu, no fim, licença para envelhecer. Eu dei, e aquele é o rosto dele aos setenta e nove."), [
        O(t("And the empty frame by the window?", "E a moldura vazia junto à janela?"), 'frame'),
        O(t("What does the house owe you, after all this time?", "O que a casa lhe deve, depois de tanto tempo?"), 'debt'),
        O(t("Cast mine, then.", "Molde o meu, então."), 'sitting'),
        O(t("Elder. My blood knows your house.", "Anciã. O meu sangue conhece a sua casa."), 'kin', if_=['line:vesper'], show=True,
          why=t("[House Vesper] only her own blood may claim her", "[Casa Vesper] só o sangue dela pode reclamá-la")),
    ]),
    'kin': N(t("So it does; you hold your glass by the stem, which is something I did to this family in 1611 and have never been thanked for. Lysenne taught me that blood is breeding, on her knees in a cloister with her mouth still red. I am all that is left of her manners, child, and you are a little of what is left of mine.",
               "Conhece, sim; você segura a taça pela haste, coisa que impus a esta família em 1611 e pela qual nunca me agradeceram. Lysenne me ensinou que sangue é berço, de joelhos num claustro, com a boca ainda vermelha. Eu sou o que resta dos modos dela, criança, e você é um pouco do que resta dos meus."), [
        O(t("Tell me about Lysenne.", "Fale-me de Lysenne."), 'lysenne'),
        O(t("What does the house expect of me?", "O que a casa espera de mim?"), 'debt'),
        O(t("Then let your gallery have me.", "Então que a sua galeria fique comigo."), 'sitting'),
    ]),
    'frame': N(t("For the only face in this house I have never seen. We do not keep our reflections, as you may have noticed, and it has been three hundred and eighty years since anyone described me without being afraid. When I end, somebody will lay the plaster on me, and I should very much like it not to be a fool.",
                 "É para o único rosto desta casa que eu nunca vi. Nós não ficamos com o próprio reflexo, como talvez tenha notado, e há trezentos e oitenta anos ninguém me descreve sem estar com medo. Quando eu acabar, alguém vai deitar o gesso sobre mim, e eu gostaria muito que não fosse um tolo."), [
        O(t("I could describe you now, and I am not afraid.", "Eu poderia descrevê-la agora, e não tenho medo."), 'described', do=['flag:maren_knows_frame', 'esteem:vesper:+4']),
        O(t("You expect to lose a challenge someday.", "A senhora espera perder um desafio, um dia."), 'debt', do=['flag:maren_knows_frame']),
        O(t("[Set a Mirror Monolith before the empty frame.]", "[Pôr um Monólito Espelhado diante da moldura vazia.]"), 'monolith',
          if_=['flag:compact_vesper_bond1'], show=True, do=['take:noctis:mirror_monolith*1', 'bond:vesper:2'], weight='major',
          why=t("[Bond] you must have described her, and carry a Mirror Monolith", "[Laço] é preciso tê-la descrito e trazer um Monólito Espelhado")),
        O(t("A sad hobby for an immortal.", "Um passatempo triste para uma imortal."), 'insult'),
    ]),
    'monolith': N(t("A mirror, standing, tall as a door and very quiet, and it shows me the room with nobody in it, which is exactly what I look like. I had forgotten. Leave it by the window; no, there, where the empty frame can see it.",
                    "Um espelho, de pé, alto como uma porta e muito quieto, e ele me mostra o salão sem ninguém, que é exatamente o que eu pareço. Eu tinha esquecido. Deixe junto à janela; não, ali, onde a moldura vazia possa vê-lo."), [
        O(t("Then tell me what you see in it.", "Então diga o que vê nele."), 'look'),
    ]),
    'look': N(t("I see a room. You have given me a mirror, so I may as well ask the one thing it cannot tell me, and you will answer with some care, because I have saved it for nearly four centuries. What do I look like?",
                "Vejo um salão. Você me deu um espelho, então posso perguntar a única coisa que ele não sabe dizer, e você vai responder com cuidado, porque eu a guardei por quase quatro séculos. Como eu pareço?"), [
        O(t("Like someone's mother, waiting up.", "Parece a mãe de alguém, esperando acordada."), 'gift', do=['bond:vesper:3', 'tessera:vesper:given'], weight='major'),
        O(t("Young. Absurdly young.", "Jovem. Absurdamente jovem."), 'gift', do=['bond:vesper:3', 'tessera:vesper:given'], weight='major'),
        O(t("Like nothing at all.", "Não parece nada."), 'nothing', do=['esteem:vesper:-8']),
    ]),
    'gift': N(t("Waiting up. How dreadful, and how likely. Take it from the dish: a tile of the mosaic in the Hall of Oaths, one of thirteen the First laid and the houses kept. I have held this one four hundred years and it has been cracked the whole time. Put it where it belongs, and tell the Hall that Maren gave it and was not asked.",
                "Esperando acordada. Que horror, e que provável. Pegue da salva: uma pedra do mosaico do Salão dos Juramentos, uma das treze que o Primeiro assentou e as casas guardaram. Guardo esta há quatrocentos anos e ela esteve rachada o tempo todo. Ponha-a onde é o lugar dela, e diga ao Salão que Maren a deu e que ninguém pediu."), [
        O(t("Take the glass from the dish.", "Pegar o vidro da salva."), 'end', do=['heir']),
    ]),
    'nothing': N(t("Then nobody will have to grieve for it. You have been most economical. Come back when you have found a kinder word, or a duller mirror.",
                   "Então ninguém precisará chorar por ele. Você foi muitíssimo econômico. Volte quando tiver achado uma palavra mais gentil, ou um espelho menos nítido."), end=True),
    'described': N(t("Be careful. The last man who told me I had kind eyes is number ninety-three.",
                     "Cuidado. O último homem que me disse que eu tinha olhos bondosos é o número noventa e três."), [
        O(t("You have patient ones.", "A senhora tem olhos pacientes."), 'favoured', do=['esteem:vesper:+6', 'give:noctis:fang_pendant*1', 'bond:vesper:1']),
        O(t("Then I will keep the rest to myself.", "Então guardo o resto para mim."), 'debt'),
    ]),
    'favoured': N(t("Patient. Yes, I can live with patient; I have been doing so for some time. Take the pendant from the dish as you leave, and when you come to kill me, wear it, so that I may look at something of mine.",
                    "Pacientes. Sim, posso viver com pacientes; venho fazendo isso há algum tempo. Leve o pingente da salva ao sair e, quando vier me matar, use-o, para que eu tenha algo meu para olhar."), end=True),
    'lysenne': N(t("She was an abbess before she was anything worse, and she ran a house of forty women through a plague year by feeding only on those the fever had already chosen. They called it mercy until the fever ended and she did not. She sits in the Threshold now, on a dais, waiting for someone rude enough to summon her. If you go, address her as Mother; she kills the polite ones more slowly.",
                   "Foi abadessa antes de ser coisa pior, e conduziu uma casa de quarenta mulheres por um ano de peste alimentando-se só das que a febre já tinha escolhido. Chamaram aquilo de misericórdia, até que a febre acabou e ela não. Hoje está sentada no Limiar, num estrado, à espera de alguém mal-educado o bastante para invocá-la. Se for, chame-a de Madre; os corteses ela mata mais devagar."), [
        O(t("I will remember the form of address.", "Vou me lembrar do tratamento."), 'debt', do=['esteem:vesper:+2']),
        O(t("Teach me something of hers.", "Ensine-me algo que era dela."), 'lesson', if_=['esteem>=25'], show=True,
          why=t("[Esteem 25] she does not teach acquaintances", "[Estima 25] ela não ensina meros conhecidos")),
        O(t("And the plaster?", "E o gesso?"), 'sitting'),
    ]),
    'lesson': N(t("Straighten your back. Old blood answers to posture before it answers to thirst, and it will not rise for anyone who stands as if asking pardon. There; you felt that, and Vesper will collect for it in due course.",
                  "Endireite as costas. Sangue antigo atende à postura antes de atender à sede, e não se levanta por quem fica de pé como se pedisse perdão. Pronto; você sentiu, e Vesper vai cobrar por isso no devido tempo."), [
        O(t("Thank you, Countess.", "Agradeço, Condessa."), 'end', do=['teach:noble_blood', 'esteem:vesper:-5']),
        O(t("What does Vesper collect?", "E o que Vesper cobra?"), 'debt'),
    ]),
    'debt': N(t("The Prince holds the city and I hold the Prince, much as one holds a candle: upright, and some distance from the face. A house is a long chain of people who were spared on a condition. My condition for you is simple, namely that on the night I ask for a name you will bring me the person attached to it, and you will not ask what they did.",
                "O Príncipe segura a cidade e eu seguro o Príncipe, como se segura uma vela: em pé, e a certa distância do rosto. Uma casa é uma longa corrente de gente poupada sob uma condição. A minha, para você, é simples: na noite em que eu pedir um nome, você me traz a pessoa presa a ele, e não pergunta o que ela fez."), [
        O(t("You will have your names.", "A senhora terá os seus nomes."), 'sitting'),
        O(t("[Dominate] Release me from any such condition.", "[Dominar] Liberte-me de qualquer condição dessas."), 'dominated', if_=['art:dominate'], show=True,
          why=t("[Dominate] you need the art", "[Dominar] você precisa da arte")),
        O(t("I will owe no one a stranger's life.", "Não vou dever a ninguém a vida de um estranho."), 'refused', do=['flag:maren_refused', 'conscience:-1']),
    ]),
    'sitting': N(t("Lie back. The plaster goes on cold and sets warm, you will breathe through two quills, and for eight minutes you will be entirely blind with your throat toward me. Most people discover what they think of me in the fourth minute.",
                   "Deite-se. O gesso entra frio e endurece morno, você vai respirar por duas penas de ganso e, por oito minutos, ficará completamente cego, com a garganta voltada para mim. A maioria descobre o que pensa de mim lá pelo quarto minuto."), [
        O(t("[Lie still to the end, and pledge.]", "[Ficar imóvel até o fim, e jurar.]"), 'pledged', weight='defining',
          do=['flag:maren_pledged', 'esteem:vesper:+15', 'esteem:frostfang:-8', 'rumour:maren_pledge', 'give:noctis:blood_vial*4', 'conscience:+1'],
          confirm=t("Your face will hang in her gallery and your name in her debt, and the wolves will hear of it. This cannot be undone.",
                    "O seu rosto vai ficar na galeria dela e o seu nome, na dívida dela, e os lobos vão saber. Isso não pode ser desfeito.")),
        O(t("[Tear the plaster off in the fourth minute.]", "[Arrancar o gesso no quarto minuto.]"), 'torn', do=['flag:maren_refused', 'esteem:vesper:-6']),
        O(t("Not tonight. Ask me again when I am less alive.", "Hoje não. Pergunte de novo quando eu estiver menos vivo."), 'deferred', do=['esteem:vesper:+1']),
    ]),
    'pledged': N(t("You did not move once, not even when I laid two fingers on the artery to see whether you would. Number four hundred and seventeen: eyes closed, jaw set, an expression of expensive trust. Welcome to the house, and do try to deserve the frame.",
                   "Você não se mexeu nem uma vez, nem quando pus dois dedos na artéria para ver se se mexeria. Número quatrocentos e dezessete: olhos fechados, maxilar firme, uma expressão de confiança caríssima. Bem-vindo à casa, e procure merecer a moldura."), end=True),
    'torn': N(t("A pity. It has caught you halfway, one eye open and the mouth of someone about to run, and I shall hang it exactly so. Posterity will form its opinion.",
                "Uma pena. Ele o pegou pela metade, um olho aberto e a boca de quem vai fugir, e eu vou pendurá-lo exatamente assim. A posteridade que tire as suas conclusões."), end=True),
    'deferred': N(t("Less alive. How very kind of you to give me something to look forward to.",
                    "Menos vivo. Quanta gentileza a sua, dar-me algo por que esperar."), end=True),
    'dominated': N(t("I felt it arrive, like a child's hand on the latch of a cathedral. It was nicely done and I shall tell no one, which means you now owe me for my silence as well. Go home before I become fond of you.",
                     "Eu senti chegar, como a mão de uma criança no trinco de uma catedral. Foi bem feito e não contarei a ninguém, o que significa que agora você também me deve o meu silêncio. Vá para casa antes que eu me afeiçoe."), end=True),
    'insult': N(t("It is. You will find that immortality is made almost entirely of sad hobbies, and that the alternative is making other people into them. The footman will show you out by the longer corridor.",
                  "É, sim. Você vai descobrir que a imortalidade é feita quase só de passatempos tristes, e que a alternativa é fazer das outras pessoas um deles. O lacaio vai levar você até a saída pelo corredor mais comprido."), [
        O(t("Forgive me, Countess. I spoke cheaply.", "Perdoe-me, Condessa. Falei barato."), 'debt'),
        O(t("I know the way out.", "Conheço o caminho."), 'end', do=['esteem:vesper:-4', 'grudge:+4']),
    ]),
    'refused': N(t("Then keep it, and keep it well, for I am told they spoil. Should you one day come to me with a challenge instead of a courtesy, I shall have to take the likeness afterwards, and the dead are so difficult to pose.",
                   "Então fique com ele, e cuide bem, que me dizem que estragam. Se um dia vier a mim com um desafio em vez de uma cortesia, terei de tirar o retrato depois, e os mortos são tão difíceis de posicionar."), end=True),
}, tags=['char:maren', 'faction:vesper', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('maren_pre', 'maren', {
    'start': N(t("You walked in through the front, past the footman, with your hand where I could see it. You have set the table very correctly for murder, and I am touched that somebody still reads the forms.",
                 "Você entrou pela frente, passou pelo lacaio, com a mão onde eu pudesse ver. Pôs a mesa do assassinato com toda a correção, e me comove que alguém ainda leia o protocolo."), [
        O(t("Countess, I have come to end you.", "Condessa, vim acabar com a senhora."), 'form'),
        O(t("I swore to you once, on my back and blind.", "Eu lhe jurei uma vez, deitado e cego."), 'sworn', if_=['flag:maren_pledged'], show=True,
          why=t("[Pledged] only one who sat for her plaster", "[Juramento] só quem posou para o gesso dela")),
        O(t("When you fall, I will see your face is kept.", "Quando a senhora cair, o seu rosto será guardado."), 'kept', do=['flag:maren_parley', 'esteem:vesper:+3', 'conscience:-1'], weight='major'),
        O(t("When you fall, I will put my heel through your face.", "Quando a senhora cair, vou afundar o seu rosto com o calcanhar."), 'scorn', do=['flag:maren_scorned', 'conscience:+1', 'grudge:+3'], weight='major'),
    ]),
    'form': N(t("Then stand a little to the left; that carpet was woven for a queen and I should hate for it to be you who ruins it. Shall we?",
                "Então fique um pouco mais à esquerda; esse tapete foi tecido para uma rainha e eu detestaria que fosse você a estragá-lo. Vamos?"), end=True),
    'sworn': N(t("Of course you have come. Every face on that wall that I loved tried this once, it is how one knows the cast was accurate. I shall not hold it against you for more than a century.",
                 "É claro que veio. Todo rosto daquela parede que eu amei tentou isso uma vez; é assim que se sabe que o molde saiu fiel. Não vou guardar mágoa por mais de um século."), end=True),
    'kept': N(t("Ah. Now I shall have to try properly to kill you, because if I lose to someone with manners I will be unbearable about it in Gehena.",
                "Ah. Agora terei de me esforçar de verdade para matar você, porque, se eu perder para alguém bem-educado, ficarei insuportável por causa disso em Gehena."), end=True),
    'scorn': N(t("How very kind, to tell me in advance what sort of person I am about to drink.",
                 "Quanta gentileza, avisar de antemão que tipo de pessoa eu estou prestes a beber."), end=True),
}, tags=['faction:vesper', 'boss:maren', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('maren_post', 'maren', {
    'start': N(t("The Countess lies against the foot of her own staircase, going to ash from the fingers upward. A basin of wet plaster stands on the side table; she had it mixed before you arrived.",
                 "A Condessa está caída ao pé da própria escadaria, desfazendo-se em cinza dos dedos para cima. Sobre o aparador há uma bacia de gesso fresco; ela mandou prepará-lo antes de você chegar."), [
        O(t("[Lay the plaster on her face.]", "[Deitar o gesso sobre o rosto dela.]"), 'cast', do=['flag:maren_face_kept', 'conscience:-1', 'esteem:vesper:+10', 'rumour:player_mercy'], weight='major'),
        O(t("[Put your heel through the basin.]", "[Meter o calcanhar na bacia.]"), 'broken', do=['flag:maren_face_broken', 'conscience:+2', 'esteem:vesper:-15', 'grudge:+10', 'rumour:player_cruel'], weight='major'),
        O(t("You said you would wear me well if I swore.", "A senhora disse que eu devia merecer a moldura."), 'heir', if_=['flag:maren_pledged'], show=True,
          why=t("[Pledged] she leaves nothing to strangers", "[Juramento] ela não deixa nada a estranhos")),
        O(t("Any last words, Countess?", "Alguma última palavra, Condessa?"), 'words'),
    ], speaker='narrator'),
    'words': N(t("Only a question, and I have saved it for nearly four centuries so do answer with some care. What do I look like?",
                 "Só uma pergunta, e venho guardando há quase quatro séculos, então responda com algum cuidado. Como eu sou?"), [
        O(t("Like someone's mother, waiting up.", "Parece a mãe de alguém, esperando acordada."), 'mother', do=['conscience:-1', 'flag:maren_face_kept']),
        O(t("Young. You look absurdly young.", "Jovem. A senhora parece absurdamente jovem."), 'young', do=['flag:maren_face_kept', 'give:noctis:fang_pendant*1']),
        O(t("Like nothing at all.", "Não parece nada."), 'nothing', do=['flag:maren_face_broken', 'conscience:+1']),
    ]),
    'mother': N(t("Waiting up. How dreadful, and how likely.", "Esperando acordada. Que horror, e que provável."), end=True),
    'young': N(t("Liar. Take the pendant from my throat before it falls in with the rest of me; good lying should be paid.",
                 "Mentira. Tire o pingente do meu pescoço antes que ele caia junto com o resto de mim; mentira bem contada se paga."), end=True),
    'nothing': N(t("Then nobody will have to grieve for it. You have been most economical.",
                   "Então ninguém precisará chorar por ele. Você foi de uma economia admirável."), end=True),
    'cast': N(t("The plaster sets warm. When you lift it away there is only ash beneath, and in your hands a woman of perhaps twenty-four with a chipped front tooth, laughing at something. By morning the empty frame is full, and nobody in the house admits to hanging it.",
                "O gesso endurece morno. Quando você o levanta, só há cinza por baixo, e nas suas mãos uma moça de uns vinte e quatro anos, com um dente da frente lascado, rindo de alguma coisa. De manhã a moldura vazia está ocupada, e ninguém na casa admite tê-la pendurado."), end=True, speaker='narrator'),
    'broken': N(t("White slurry runs across the parquet and into her hair. She watches it go without complaint, and the last part of her to become ash is the eyes, which are memorising you.",
                  "A massa branca escorre pelo assoalho e entra no cabelo dela. Ela a vê ir sem se queixar, e a última parte dela a virar cinza são os olhos, que estão decorando você."), end=True, speaker='narrator'),
    'heir': N(t("I did. Then you shall have the gallery, all four hundred and seventeen, and the burden of remembering which of them were funny. Dust them on Fridays, child, the bishop sulks.",
                "Disse. Então fique com a galeria, os quatrocentos e dezessete, e com o fardo de lembrar quais deles eram engraçados. Tire o pó às sextas, criança; o bispo fica amuado."), [
        O(t("On Fridays. I promise.", "Às sextas. Prometo."), 'end', do=['give:noctis:elder_heart*1', 'flag:maren_face_kept', 'esteem:vesper:+12']),
        O(t("I am going to burn every one of them.", "Vou queimar todos eles."), 'end', do=['flag:maren_face_broken', 'conscience:+2', 'esteem:vesper:-20', 'give:noctis:bloodstone*8']),
    ]),
}, tags=['faction:vesper', 'boss:maren', 'phase:post', 'kind:boss', 'needs:flag:boss_maren_slain', 'trigger:boss_post']))

# The heist (docs/PLAN_NEMESIS_CORE.md, Phase 2): the Seat opened by the player's own Mole. She sleeps; the Tessera is in her hand.
SCENES.append(S('maren_heist', 'maren', {
    'start': N(t("She sleeps upright, as the old do, one hand open on the arm of the chair. In the palm lies a tile of dull red glass, and her lips are moving. Describe me, she says, to nobody. Describe me, and be kind about it. The chairs of her Court are empty, and your Prince's lamp is burning on the stair.",
                 "Ela dorme sentada, como os velhos, com uma das mãos aberta no braço da cadeira. Na palma jaz uma pedra de vidro vermelho fosco, e os lábios dela se mexem. Descreva-me, diz, para ninguém. Descreva-me, e com bondade. As cadeiras da Corte estão vazias, e o lampião do seu Príncipe arde na escada."), [
        O(t("[Lift the Tessera from her hand.]", "[Tirar a Tessera da mão dela.]"), 'lifted', do=['heist'], weight='defining',
          confirm=t("She will wake in ninety seconds and hunt you for seven nights. Your Prince's Order is spent. This cannot be undone.",
                    "Ela acordará em noventa segundos e vai caçar você por sete noites. A Ordem do seu Príncipe se gasta. Isso não pode ser desfeito.")),
        O(t("[Draw the shawl over her knees, and go.]", "[Cobrir os joelhos dela com o xale, e ir embora.]"), 'tucked', do=['esteem:vesper:+2', 'conscience:+1']),
    ]),
    'lifted': N(t("The glass is warm, and lighter than glass should be. Somewhere under the floor a bell begins, very slowly, as if it had been waiting years to be rung. In her sleep the Countess closes her hand on nothing and says, quite clearly, There you are.",
                  "O vidro está morno, e mais leve do que vidro deveria ser. Em algum lugar sob o chão um sino começa, muito devagar, como se esperasse anos para ser tocado. Dormindo, a Condessa fecha a mão sobre o nada e diz, com toda a clareza: Aí está você."), end=True),
    'tucked': N(t("She smiles in her sleep, which the plaster faces on the wall behind her never do. Your Prince will say nothing of this. You will not be so lucky the next time the door stands open.",
                  "Ela sorri dormindo, coisa que os rostos de gesso na parede atrás dela nunca fazem. O seu Príncipe não dirá nada. Você não terá a mesma sorte na próxima vez que a porta estiver aberta."), end=True),
}, tags=['char:maren', 'faction:vesper', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))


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


_gate('maren_heist', 'start', ('[Hum in a borrowed voice until her lips rest, and go.]', '[Cantarolar com uma voz emprestada até os lábios dela sossegarem, e sair.]'),
      'tucked', 'art:masquerade', ('[Masquerade] you have not learned it', '[Disfarce] você não aprendeu essa arte'), do=['esteem:vesper:+2', 'conscience:+1'])
