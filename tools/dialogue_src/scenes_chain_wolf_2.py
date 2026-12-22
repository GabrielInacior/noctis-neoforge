"""The Law of the Hunt, part two: the wire, the guest's letter, the howl and three winters after it."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []

CAST = {
    'sigrun': ('Sigrun Redmaw, mentor', 'frostfang', 'rough, very funny, lost a litter of four to silver; teaches by insult and feeds you by hand'),
    'fenrik': ('Fenrik, cub', 'frostfang', 'ten winters old, asks everything, hears everything, desperate to be considered dangerous'),
    'hrodulf': ('Hrodulf, keeper of the Law', 'frostfang', 'old, slow, says little and only once; the moot waits for his breathing'),
    'ulfgar': ('Ulfgar Frostjaw', 'frostfang', 'the best hunter in the pack and the loudest; wants the old war with the Houses back and has a reason'),
    'maelis': ('Maelis Dusk, Vesper emissary', 'vesper', 'clever, frightened, funny under pressure; asks guest-right of wolves and is lying about at least one thing'),
}
FLAGS = {
    'chw_reckoned': 'The player has learned that Tove died in Ulfgar\'s snare and decided what to do with it; opens the howl.',
    'chw_ulfgar_challenged': 'The player named Ulfgar before the pack and fought him for it.',
    'chw_ulfgar_confessed': 'The player gave Ulfgar the night to confess himself, and he did.',
    'chw_ulfgar_quiet': 'The player kept the truth of Tove\'s death quiet to keep the pack whole.',
    'chw_truce_terms': 'The player agreed to carry Maelis Dusk\'s terms of truce to the moot.',
    'chw_terms_refused': 'The player refused to carry a Vesper truce to the moot.',
    'wolf_chain_done': 'The werewolf main-story chain has reached its howl and an ending has been chosen.',
    'wolf_ending_law': 'Chain ending: the player took up the Law as it is and keeps it.',
    'wolf_ending_mercy': 'Chain ending: the player howled a new clause into the Law, that a hunt may end in mercy.',
    'wolf_ending_exile': 'Chain ending: the player left the pack rather than keep or break its Law.',
    'chw_after_done': 'The aftermath scene of the werewolf chain has been played.',
}
RIPPLES = {}
RUMOURS = {
    'wolf_moot_law': ('They say the northern packs have a new keeper, and that the Law was howled back so loud it brought snow off the pass.',
                      'Dizem que as matilhas do norte têm um novo guardião, e que a Lei foi uivada de volta tão alto que derrubou neve do desfiladeiro.'),
}

# ------------------------------------------------------------------ 6a. the wire
SCENES.append(S('chw_6a', 'fenrik', {
    'start': N(t("I followed a smell, which is allowed. It went to the alder wood and it went under a log and it was this, and there is fur on it, and I think I know the knot because I was made to practise it until I cried.",
                 "Eu segui um cheiro, o que é permitido. Ele foi até o amieiral, foi para baixo de um tronco e era isto, e tem pelo nele, e eu acho que conheço o nó porque me fizeram treinar esse nó até eu chorar."), [
        O(t("Whose knot, Fenrik?", "De quem é o nó, Fenrik?"), 'knot'),
        O(t("Give it to me and forget you found it.", "Me dê isso e esqueça que achou."), 'forget'),
    ]),
    'forget': N(t("I can't. I tried all the way here, I ran it in a circle twice so I would get tired and forget, and it is still in my head exactly the same.",
                  "Não dá. Eu tentei o caminho todo, dei duas voltas correndo para cansar e esquecer, e continua na minha cabeça igualzinho."), [
        O(t("Then tell me whose knot.", "Então me diga de quem é o nó."), 'knot'),
    ]),
    'knot': N(t("Ulfgar's. He sets wire on the south paths for leech scouts, he shows us. So she ran into it, didn't she, and he found her in the morning, and then somebody made her smell of violets.",
                "De Ulfgar. Ele arma arame nas trilhas do sul para batedor sanguessuga, ele mostra pra gente. Então ela correu pra dentro, não foi, e ele achou ela de manhã, e aí alguém fez ela ficar com cheiro de violeta."), [
        O(t("Go to Sigrun's den and stay there. I will see him.", "Vá para a toca de Sigrun e fique lá. Eu falo com ele."), 'ulfgar', do=['conscience:-1']),
        O(t("You will tell the moot what you told me.", "Você vai contar à assembleia o que me contou."), 'pup', do=['conscience:+2']),
    ]),
    'pup': N(t("He goes grey. Then he stands up as tall as ten winters will go and says all right, and you understand that he would walk into a fire if you pointed at it.",
               "Ele fica cinza. Depois se levanta até onde dez invernos alcançam e diz está bem, e você entende que ele entraria numa fogueira se você apontasse para ela."), [
        O(t("No. This is not for a cub to carry.", "Não. Isso não é carga para um filhote."), 'ulfgar', do=['conscience:-1']),
        O(t("Come, then. Stand behind my leg.", "Venha, então. Fique atrás da minha perna."), 'challenge', do=['flag:chw_ulfgar_challenged', 'flag:chw_reckoned', 'conscience:+2', 'esteem:frostfang:+3'], weight='major'),
    ], speaker='narrator'),
    'ulfgar': N(t("He does not look at the wire, he knows its weight. She used to bring me beetles, he says, and I found her in my own noose, and I could not bear for it to have been for nothing; if a leech had done it, it would have been for something.",
                  "Ele não olha para o arame, conhece o peso. Ela me trazia besouros, diz, e eu a achei no meu próprio laço, e não suportei que tivesse sido por nada; se uma sanguessuga tivesse feito, teria sido por alguma coisa."), [
        O(t("You have until dawn to say that to her mother yourself.", "Você tem até o amanhecer para dizer isso à mãe dela com a própria boca."), 'confess', do=['flag:chw_ulfgar_confessed', 'flag:chw_reckoned', 'conscience:-2'], weight='major'),
        O(t("On your feet. We do this in front of everyone.", "De pé. Vamos fazer isso na frente de todos."), 'challenge', do=['flag:chw_ulfgar_challenged', 'flag:chw_reckoned', 'conscience:+2'], weight='major'),
        O(t("Bury the wire. The pack will not survive knowing.", "Enterre o arame. A matilha não sobrevive a saber."), 'quiet', do=['flag:chw_ulfgar_quiet', 'flag:chw_reckoned', 'conscience:+1', 'esteem:frostfang:+6'], weight='major'),
        O(t("[Entangling Roots] Stand in your own snare while you decide to lie to me.", "[Raízes Enredantes] Fique no seu próprio laço enquanto decide mentir para mim."), 'challenge',
          if_=['art:entangling_roots'], show=True, why=t("[Entangling Roots] you have not learned it", "[Raízes Enredantes] você ainda não aprendeu"), do=['flag:chw_ulfgar_challenged', 'flag:chw_reckoned', 'conscience:+3'], weight='major'),
    ], speaker='ulfgar'),
    'confess': N(t("At dawn the whole valley hears one door open and, a long time later, a woman howling and then two voices howling. Nobody asks Hrodulf for a ruling, and he does not offer one.",
                   "Ao amanhecer o vale inteiro ouve uma porta se abrir e, muito tempo depois, uma mulher uivando, e depois duas vozes uivando. Ninguém pede sentença a Hrodulf, e ele não oferece."), end=True, speaker='narrator'),
    'challenge': N(t("It is short and very ugly, and at the end of it the best hunter in the north is on his back with his throat open to the sky. He waits for your teeth, and when they do not come he begins, horribly, to weep.",
                     "É curto e muito feio, e no fim o melhor caçador do norte está de costas com a garganta aberta para o céu. Ele espera os seus dentes, e quando eles não vêm começa, de um jeito horrível, a chorar."), end=True, speaker='narrator'),
    'quiet': N(t("So Tove was killed by leeches, forever. You will hear it sung every midwinter, and you will have to know the words.",
                 "Então Tove foi morta por sanguessugas, para sempre. Você vai ouvir isso cantado todo solstício de inverno, e vai ter de saber a letra."), end=True, speaker='narrator'),
}, tags=['kind:chain', 'faction:frostfang', 'char:fenrik', 'arc:6a', 'needs:pact:werewolf', 'needs:flag:seen_chw_4', 'needs:flag:chw_judged', 'needs:!flag:chw_reckoned']))

# ------------------------------------------------------------------ 6b. the guest's letter
SCENES.append(S('chw_6b', 'maelis', {
    'start': N(t("Dear appalling animal, I am alive, which continues to surprise the people who sent me. I enclose terms for a truce: the south paths cleared of wire, the north roads cleared of hunters, and one night a year when any wolf may come into the city and look for somebody.",
                 "Caro bicho pavoroso, continuo viva, o que não para de surpreender quem me mandou. Envio em anexo os termos de uma trégua: as trilhas do sul sem arame, as estradas do norte sem caçadores e uma noite por ano em que qualquer lobo pode entrar na cidade e procurar alguém."), [
        O(t("Read on.", "Continuar lendo."), 'brother'),
        O(t("Feed it to the stove unread.", "Dar ao fogão sem ler o resto."), 'stove', do=['flag:chw_terms_refused', 'conscience:+2']),
    ]),
    'brother': N(t("The third clause is selfish and I would be obliged if you did not point this out. I never saw all the faces, I was busy being hunted, and I should like another chance to see all the faces.",
                   "A terceira cláusula é egoísta e eu agradeceria se você não apontasse isso. Não cheguei a ver todos os rostos, eu estava ocupada sendo caçada, e gostaria de outra chance de ver todos os rostos."), [
        O(t("Carry the terms to the moot.", "Levar os termos à assembleia."), 'moot'),
        O(t("Write back: the dead cub comes before the living brother.", "Responder: a filhote morta vem antes do irmão vivo."), 'not_yet'),
        O(t("[Trusted] Put my own name under hers before I carry it.", "[De confiança] Assinar embaixo do nome dela antes de levar."), 'signed',
          if_=['esteem>=20'], show=True, why=t("[Esteem 20] your name is not yet worth a truce", "[Estima 20] o seu nome ainda não vale uma trégua"), do=['flag:chw_truce_terms', 'esteem:vesper:+6'], weight='major'),
    ]),
    'moot': N(t("Hrodulf has Sigrun read it to him twice, and she does the voice. When she reaches appalling animal he laughs so long that two wolves get up to see whether he is dying.",
                "Hrodulf manda Sigrun ler duas vezes, e ela faz a voz. Quando ela chega a bicho pavoroso ele ri por tanto tempo que dois lobos se levantam para ver se está morrendo."), [
        O(t("And his answer?", "E a resposta dele?"), 'answer'),
    ], speaker='narrator'),
    'answer': N(t("Keep the paper dry. A truce is a thing a pack can only hear after it has howled for what it is; bring it to me again on that night.",
                  "Guarde o papel seco. Trégua é coisa que uma matilha só consegue ouvir depois de ter uivado o que ela é; traga de novo nessa noite."), [
        O(t("It will be dry.", "Vai estar seco."), 'kept', do=['flag:chw_truce_terms', 'esteem:frostfang:+2', 'esteem:vesper:+4']),
        O(t("If it takes that long, it is not worth carrying.", "Se é para demorar tanto, não vale carregar."), 'stove', do=['flag:chw_terms_refused', 'conscience:+1']),
    ], speaker='hrodulf'),
    'kept': N(t("You fold it into oilcloth and wear it against your ribs. Through every change that winter the wolf is, unaccountably, careful of its left side.",
                "Você dobra a carta em oleado e a leva junto às costelas. Em cada mudança daquele inverno o lobo toma, inexplicavelmente, cuidado com o lado esquerdo."), end=True, speaker='narrator'),
    'signed': N(t("Two names on one sheet, hers in violet ink and yours mostly thumbprint. Whatever happens at the moot now, happens to both of you.",
                  "Dois nomes numa folha só, o dela em tinta violeta e o seu quase todo impressão do polegar. O que acontecer na assembleia agora, acontece com os dois."), end=True, speaker='narrator'),
    'not_yet': N(t("Her reply takes a week and is one line long, under a drawing of a woman in court shoes sitting on a milestone. Find out who killed her, it says, I have brought a book.",
                   "A resposta leva uma semana e tem uma linha, debaixo do desenho de uma mulher de sapato de corte sentada num marco de estrada. Descubra quem a matou, diz, eu trouxe um livro."), end=True, speaker='narrator'),
    'stove': N(t("The violet ink burns green for a moment. Somewhere south a woman in new shoes will go on checking the post for longer than is dignified.",
                 "A tinta violeta queima verde por um instante. Em algum lugar ao sul, uma mulher de sapatos novos vai continuar olhando o correio por mais tempo do que manda a dignidade."), end=True, speaker='narrator'),
}, tags=['kind:chain', 'faction:frostfang', 'char:maelis', 'arc:6b', 'needs:pact:werewolf', 'needs:flag:seen_chw_4', 'needs:flag:chw_maelis_letter', 'needs:!flag:wolf_chain_done']))

# ------------------------------------------------------------------ 7. the howl
SCENES.append(S('chw_7', 'hrodulf', {
    'start': N(t("I will not see the thaw. When a keeper dies, one wolf howls what the Law is, and whatever the pack howls back is the Law until the next death; sit up here by me, it is your throat I want.",
                 "Não vou ver o degelo. Quando um guardião morre, um lobo uiva o que é a Lei, e o que a matilha uivar de volta é a Lei até a próxima morte; suba aqui ao meu lado, é a sua garganta que eu quero."), [
        O(t("Why not Sigrun?", "Por que não Sigrun?"), 'sigrun'),
        O(t("Why me? You know what I did.", "Por que eu? O senhor sabe o que eu fiz."), 'why'),
        O(t("[Truce in hand] I have a letter that has waited for this night.", "[Trégua em mãos] Tenho uma carta que esperou por esta noite."), 'letter',
          if_=['flag:chw_truce_terms'], show=True, why=t("[Truce] you carry no terms", "[Trégua] você não traz termo nenhum")),
    ]),
    'sigrun': N(t("Because I would howl something obscene and then it would be the Law for sixty years. Go on, puppy. I am right behind you, being extremely moved and denying it.",
                  "Porque eu ia uivar uma obscenidade e aquilo ia ser a Lei por sessenta anos. Vai, filhote. Estou logo atrás, profundamente comovida e negando tudo."), [
        O(t("Then I will howl.", "Então eu uivo."), 'howl'),
    ], speaker='sigrun'),
    'why': N(t("Because you have done something you must live with. A wolf who has never been wrong under the Law will make one that nobody can survive being wrong under.",
               "Porque você fez uma coisa com a qual tem de viver. Um lobo que nunca errou debaixo da Lei faz uma Lei debaixo da qual ninguém sobrevive a errar."), [
        O(t("Then I will howl.", "Então eu uivo."), 'howl'),
    ]),
    'letter': N(t("Then howl over it. Paper is for people who expect to forget.",
                  "Então uive por cima dela. Papel é para quem espera esquecer."), [
        O(t("I will.", "Vou uivar."), 'howl', do=['esteem:frostfang:+3']),
    ]),
    'howl': N(t("Every wolf in the valley has turned its face up to you, and the snow has stopped. What you send out now they will teach to cubs who are not born.",
                "Todos os lobos do vale viraram o rosto para você, e a neve parou. O que sair da sua garganta agora eles vão ensinar a filhotes que ainda não nasceram."), [
        O(t("Howl the Law as it stands, teeth and all.", "Uivar a Lei como ela é, com dentes e tudo."), 'law', do=['flag:wolf_ending_law', 'flag:wolf_chain_done', 'conscience:+2', 'esteem:frostfang:+15', 'rumour:wolf_moot_law'], weight='defining',
          confirm=t("The hunt will keep every one of its old prices, and you will be the one who collects them. This cannot be undone.",
                    "A caçada vai manter todos os seus preços antigos, e será você quem os cobra. Isso não pode ser desfeito.")),
        O(t("Howl a fourth rule: any hunt may end in mercy.", "Uivar uma quarta regra: toda caçada pode acabar em clemência."), 'mercy', do=['flag:wolf_ending_mercy', 'flag:wolf_chain_done', 'conscience:-3', 'esteem:frostfang:+5'], weight='defining',
          confirm=t("The pack will be bound to spare whoever asks to be spared, including those who will come back to kill it. This cannot be undone.",
                    "A matilha ficará obrigada a poupar quem pedir para ser poupado, inclusive os que vão voltar para matá-la. Isso não pode ser desfeito.")),
        O(t("Howl your own name, the way a wolf does when it is leaving.", "Uivar o próprio nome, como faz um lobo que está indo embora."), 'exile', do=['flag:wolf_ending_exile', 'flag:wolf_chain_done', 'esteem:frostfang:-10'], weight='defining',
          confirm=t("You will give up the pack, its fire and its Law, and no den in the north will be yours again. This cannot be undone.",
                    "Você vai abrir mão da matilha, da fogueira e da Lei, e nenhuma toca no norte voltará a ser sua. Isso não pode ser desfeito.")),
        O(t("Not while he is still breathing. Not tonight.", "Não enquanto ele ainda respira. Hoje não."), 'wait'),
    ], speaker='narrator'),
    'law': N(t("They give it back to you like thunder off rock. The old wolf beside you listens to the end of it, puts his head on your shoulder, and by the time the echo comes home he is heavy.",
               "Eles devolvem como trovão batendo na pedra. O velho lobo ao seu lado escuta até o fim, pousa a cabeça no seu ombro e, quando o eco volta para casa, já está pesado."), end=True, speaker='narrator'),
    'mercy': N(t("For three breaths nobody answers, and they are the longest of your life. Then a cub's voice goes up, cracked and much too high, then Sigrun's, and then the mountain.",
                 "Por três respirações ninguém responde, e são as mais longas da sua vida. Então sobe uma voz de filhote, rachada e aguda demais, depois a de Sigrun, e depois a montanha."), end=True, speaker='narrator'),
    'exile': N(t("They answer with your name, all of them, which is the courtesy done to the dead and the departing. Somebody has already put meat in a satchel for the road, and it is tied with a very bad knot.",
                 "Eles respondem com o seu nome, todos, que é a cortesia feita aos mortos e aos que partem. Alguém já pôs carne num embornal para a estrada, e ele está amarrado com um nó péssimo."), end=True, speaker='narrator'),
    'wait': N(t("Good. I had hoped for one more supper.",
                "Bom. Eu estava querendo mais uma ceia."), end=True),
}, tags=['kind:chain', 'faction:frostfang', 'char:hrodulf', 'arc:7', 'needs:pact:werewolf', 'needs:flag:seen_chw_6a', 'needs:flag:chw_reckoned', 'needs:!flag:wolf_chain_done']))

# ------------------------------------------------------------------ 7a. after: the Law
SCENES.append(S('chw_7a', 'fenrik', {
    'start': N(t("They caught a man on the south path. He ate with us last harvest and then he sold where we winter, so it's rule two backwards, and you keep the Law so it's you that says when the hunt starts. I came to tell you because nobody else wanted to.",
                 "Pegaram um homem na trilha do sul. Ele comeu com a gente na colheita e depois vendeu onde a gente passa o inverno, então é a segunda regra ao contrário, e é você que guarda a Lei, então é você que diz quando começa a caçada. Eu vim avisar porque ninguém mais quis."), [
        O(t("Moonrise. Give him his full hours.", "Ao nascer da lua. Deem a ele as horas inteiras."), 'hours', do=['flag:chw_after_done', 'conscience:+2', 'esteem:frostfang:+5'], weight='major'),
        O(t("Does he have anybody?", "Ele tem alguém?"), 'anybody'),
        O(t("[Feral Leap] No hunt. I finish it now, so he does not spend a night running.", "[Salto Feroz] Sem caçada. Termino agora, para ele não passar a noite correndo."), 'quick',
          if_=['art:feral_leap'], show=True, why=t("[Feral Leap] you could not make it quick", "[Salto Feroz] você não conseguiria que fosse rápido"), do=['flag:chw_after_done'], weight='major'),
    ]),
    'anybody': N(t("A girl. She's about my size. She keeps asking if she's allowed to run with him.",
                   "Uma menina. É mais ou menos do meu tamanho. Ela fica perguntando se pode correr junto com ele."), [
        O(t("The girl stays at my fire, which makes her unhuntable.", "A menina fica na minha fogueira, o que faz dela coisa que não se caça."), 'girl', do=['flag:chw_after_done', 'conscience:-1'], weight='major'),
        O(t("Moonrise. Keep her indoors.", "Ao nascer da lua. Mantenham a menina dentro de casa."), 'hours', do=['flag:chw_after_done', 'conscience:+3'], weight='major'),
    ]),
    'girl': N(t("That's rule two. You used rule two on her. Can you do that, is it allowed to use them for being nice?",
                "Essa é a segunda regra. Você usou a segunda regra nela. Pode isso, pode usar regra pra ser bonzinho?"), end=True),
    'hours': N(t("Right. I mean, yes, keeper. You sounded like Ulfgar just then, I don't know if you wanted to know that.",
                 "Tá. Quer dizer, sim, guardião. Você falou igual a Ulfgar agora, não sei se você queria saber disso."), end=True),
    'quick': N(t("It is done before the man has finished standing up. Fenrik walks home beside you and, for the first time since you have known him, asks no questions at all.",
                 "Termina antes de o homem acabar de se levantar. Fenrik volta para casa ao seu lado e, pela primeira vez desde que você o conhece, não faz pergunta nenhuma."), end=True, speaker='narrator'),
}, tags=['kind:chain', 'faction:frostfang', 'char:fenrik', 'arc:7a', 'needs:pact:werewolf', 'needs:flag:seen_chw_7', 'needs:flag:wolf_ending_law', 'needs:!flag:chw_after_done']))

# ------------------------------------------------------------------ 7b. after: mercy
SCENES.append(S('chw_7b', 'ulfgar', {
    'start': N(t("Come and look at what your fourth rule costs. A Dawn scout we spared in autumn came back in the snow with nine friends, and I have just carried two of ours down from the east den. Now he is on his knees asking to be spared again.",
                 "Venha ver quanto custa a sua quarta regra. Um batedor da Aurora que poupamos no outono voltou na neve com nove amigos, e eu acabei de descer com dois dos nossos da toca do leste. Agora ele está de joelhos pedindo para ser poupado de novo."), [
        O(t("Then he is spared again.", "Então está poupado de novo."), 'again'),
        O(t("Show me the two.", "Me mostre os dois."), 'two'),
        O(t("[Keeper's friend] Sigrun will take him as her own prisoner, for life.", "[Amizade] Sigrun fica com ele como prisioneiro, pela vida toda."), 'keep',
          if_=['esteem>=25'], show=True, why=t("[Esteem 25] they would not bear this for you yet", "[Estima 25] ainda não aguentariam isso por você"), do=['flag:chw_after_done', 'conscience:-1'], weight='major'),
    ]),
    'two': N(t("An old man and a girl who was going to be married. Say their names with me, and then say your rule, and see whether it fits in the same mouth.",
               "Um velho e uma moça que ia se casar. Diga os nomes deles comigo, depois diga a sua regra, e veja se cabe na mesma boca."), [
        O(t("It fits. Barely. He lives.", "Cabe. Por pouco. Ele vive."), 'again'),
        O(t("It does not fit. Take him outside.", "Não cabe. Leve-o lá para fora."), 'broke', do=['flag:chw_after_done', 'conscience:+4', 'esteem:frostfang:+3'], weight='major'),
    ]),
    'again': N(t("Then feed him, keeper. You do it, with your hands, every day; I will not let mercy be a thing you decide and other wolves perform.",
                 "Então dê de comer a ele, guardião. Você, com as suas mãos, todo dia; não vou deixar a clemência ser uma coisa que você decide e outros lobos executam."), [
        O(t("Every day.", "Todo dia."), 'feed', do=['flag:chw_after_done', 'conscience:-3'], weight='major'),
    ]),
    'feed': N(t("It takes fourteen months before he says thank you. In the fifteenth, a column of the Order comes up the valley and finds him standing in the road in front of the east den, shouting at them to go home.",
                "Passam catorze meses até ele dizer obrigado. No décimo quinto, uma coluna da Ordem sobe o vale e o encontra de pé na estrada, diante da toca do leste, gritando para que voltem para casa."), end=True, speaker='narrator'),
    'keep': N(t("He will split wood for her until one of them dies, and she will insult him daily. I have known worse marriages.",
                "Vai rachar lenha para ela até um dos dois morrer, e ela vai xingar você todos os dias. Conheci casamentos piores."), end=True),
    'broke': N(t("The first time the fourth rule is broken, it is broken by the wolf who howled it. After that, you notice, it is much easier for everybody.",
                 "A primeira vez que a quarta regra é quebrada, quem quebra é o lobo que a uivou. Depois disso, você repara, fica muito mais fácil para todo mundo."), end=True, speaker='narrator'),
}, tags=['kind:chain', 'faction:frostfang', 'char:ulfgar', 'arc:7b', 'needs:pact:werewolf', 'needs:flag:seen_chw_7', 'needs:flag:wolf_ending_mercy', 'needs:!flag:chw_after_done']))

# ------------------------------------------------------------------ 7c. after: exile
SCENES.append(S('chw_7c', 'sigrun', {
    'start': N(t("I am not here. This is a coincidence, I was taking a walk, it happens to be four days long and I happen to have brought a ham.",
                 "Eu não estou aqui. É coincidência, eu estava dando uma volta, por acaso ela tem quatro dias e por acaso eu trouxe um pernil."), [
        O(t("It is good to see you not here.", "Que bom ver você não estando aqui."), 'ham'),
        O(t("You should go back. They will mark you for this.", "Você devia voltar. Vão marcar você por isso."), 'back'),
        O(t("[Packmate] I kept the charm. It still smells of the den.", "[Matilha] Guardei o amuleto. Ainda tem cheiro da toca."), 'charm',
          if_=['item:noctis:packmate_charm*1'], show=True, why=t("[Packmate Charm] you carry none", "[Matilha] você não carrega o amuleto")),
    ]),
    'charm': N(t("Well, that is disgusting, throw it away. Do not throw it away.",
                 "Bom, isso é nojento, jogue fora. Não jogue fora."), [
        O(t("Sit down. Cut the ham.", "Sente. Corte o pernil."), 'ham', do=['esteem:+3']),
    ]),
    'back': N(t("They might. I am old, I am unpleasant and I bite, so the line of volunteers will be short.",
                "Pode ser. Sou velha, sou desagradável e mordo, então a fila de voluntários vai ser curta."), [
        O(t("Then sit down and cut the ham.", "Então sente e corte o pernil."), 'ham'),
    ]),
    'ham': N(t("The boy asks where you are every night, and I tell him you were eaten by a whale. He wants to know what to believe when he is grown, so you decide: what do I tell him when he stops believing in the whale?",
               "O menino pergunta por você toda noite, e eu digo que uma baleia comeu você. Ele quer saber no que acreditar quando crescer, então decida: o que eu digo a ele quando ele parar de acreditar na baleia?"), [
        O(t("Tell him I left so that he would know a wolf can.", "Diga que fui embora para ele saber que um lobo pode."), 'can', do=['flag:chw_after_done', 'conscience:-2'], weight='major'),
        O(t("Tell him I failed them, so that he does not follow.", "Diga que falhei com eles, para que não venha atrás."), 'fail', do=['flag:chw_after_done', 'conscience:+1'], weight='major'),
        O(t("Stick with the whale.", "Fique com a baleia."), 'whale', do=['flag:chw_after_done'], weight='major'),
    ]),
    'can': N(t("Then he will come looking, in six or seven winters, all elbows and opinions. Keep a second bowl.",
               "Então ele vai sair procurando, daqui a seis ou sete invernos, todo cotovelos e opiniões. Tenha uma segunda tigela."), end=True),
    'fail': N(t("No. I will lie to that child about marine animals until I am dead, but I will not lie to him about you.",
                "Não. Eu minto para essa criança sobre animais marinhos até morrer, mas sobre você eu não minto."), end=True),
    'whale': N(t("It was a very large whale. You were extremely brave, and it has never been the same since.",
                 "Era uma baleia enorme. Você foi de uma bravura extraordinária, e ela nunca mais foi a mesma."), end=True),
}, tags=['kind:chain', 'faction:frostfang', 'char:sigrun', 'arc:7c', 'needs:pact:werewolf', 'needs:flag:seen_chw_7', 'needs:flag:wolf_ending_exile', 'needs:!flag:chw_after_done']))
