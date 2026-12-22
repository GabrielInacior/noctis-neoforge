"""The spine of the campaign (docs/LORE.md, 'Story depth round'): the Vow, the three Panes, Hallam Wick's investigation, the Witness Road,
the Testimony of the Fourteenth, and the five endings. Opened by br.noctis.Story (trigger:story); the tags `where:` say where.

The secret that unites the three pacts: the Compact never bound the curses. It lent them. The fourteenth seat was held by a mortal, Isbet
Corrow, a ferry-keeper's widow chosen by lot, whose office was to remember for the thirteen what the curses made them do, so that each could
keep a mind. The word she said for them, once a night, was `enough`. One night she rose to answer a knock at the mortal door and did not come
back. The Cracking is the remembering returning to its owners.
"""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def o(en, pt, go, *do, w='minor', if_=(), show=None, confirm=None):
    return O(t(en, pt), go, if_=list(if_), do=list(do), weight=w, show=bool(show), why=t(*show) if show else None, confirm=t(*confirm) if confirm else None)


def n(en, pt, opts=(), end=False, who=None):
    return N(t(en, pt), list(opts), end=end, speaker=who)


SCENES = []
CAST = {
    'echo': ('The Echo of the Hall', 'none', 'the voice the Hall lends to your Elder: patient, courteous, and careful never to promise'),
    'hallam': ('Hallam Wick, Lampwright', 'none', 'a mortal lamp-mender who mends for every House and takes no side; dry, kind, and wary of anything that burns brighter than a lamp'),
    'isbet': ('Isbet Corrow, the Fourteenth', 'none', 'a ferry-keeper widow chosen by lot to remember for the Compact; blunt, practical, and tired in a way that has stopped asking to be noticed'),
}
FLAGS = {
    'vow_remember': 'In the Hall the player vowed to keep the names of those the curse takes.',
    'vow_endure': 'In the Hall the player vowed to endure the curse and ask nothing.',
    'vow_forget': 'In the Hall the player vowed not to look back at what the curse takes.',
    'vow_deferred': 'In the Hall the player would not vow yet.',
    'w_pane_1': 'The player looked through the first Tessera: a hand holding a lit lamp.',
    'w_pane_2': 'The player looked through the second Tessera: the lamp is fed with something that is not oil.',
    'w_pane_3': 'The player looked through the third Tessera: the lamp on the floor and a door ajar.',
    'w_hallam_met': 'The player showed a Tessera to Hallam Wick, who knew the cut of the glass.',
    'w_hallam_asked': 'Hallam Wick asked the player to find the three registers that name the woman.',
    'w_name_true': 'The player wrote the Fourteenth name correctly: Isbet Corrow.',
    'w_name_false': 'The player wrote the Fourteenth name wrongly and carries a false one.',
    'w_lamp_given': 'Hallam gave the player the Corrow lamp and named the three places it must be lit.',
    'w_enough_over': 'In the Lantern Hospice the player said enough and did not take the roll.',
    'w_excess_over': 'In the Lantern Hospice the player took the roll of the recovered.',
    'w_enough_limiar': 'In the Limiar the player gave the bound moth back to the dark.',
    'w_excess_limiar': 'In the Limiar the player kept the moth in their own lantern.',
    'w_enough_gehena': 'In Gehena the player took only what was offered.',
    'w_excess_gehena': 'In Gehena the player took all of what was offered.',
    'w_word_known': 'In Gehena the player saw the Fourteenth lips make the word she called back over her shoulder.',
    'w_shard_over': 'The Overworld shard of the Witness Road is done (the hospice).',
    'w_shard_limiar': 'The Limiar shard of the Witness Road is done (the moths).',
    'w_shard_gehena': 'The Gehena shard of the Witness Road is done (the cup).',
    'w_lamp_lit': 'Hallam relit the Corrow lamp from the three flames.',
    'w_testimony_heard': 'The player heard the Fourteenth testimony in the Hall.',
    'w_stance_reign': 'The player told the Fourteenth they mean to sit in the chair.',
    'w_stance_release': 'The player told the Fourteenth they mean to let the Compact remember.',
    'w_stance_mend': 'The player told the Fourteenth they mean to put the lamp out.',
    'w_stance_teach': 'The player told the Fourteenth they mean to teach the thirteen to say enough.',
    'w_chronicle_read': 'The player has taken the Chronicle of their reign.',
}
RIPPLES = {}
RUMOURS = {
    'lampwright_asks': ('A lampwright has been asking the Houses who cut the old Compact glass. He pays in oil, and he does not say why.',
                        'Um lampista anda perguntando às Casas quem lapidou o velho vidro do Pacto. Paga em óleo, e não diz por quê.'),
}

HALL = ['kind:story', 'trigger:story', 'where:hall', 'wired:story']
ANY = ['kind:story', 'trigger:story', 'where:town', 'wired:story']

# ---------------------------------------------------------------------------------------------------------- the Vow
PACTS = {
    'vampire': dict(
        start=("An heir's name and an heir's debts, says your Elder's Echo, keeping a host's distance, and nobody has told you the size of them. Lucan Ravenscar keeps a forge in the nearest Vesper town and will teach you the Quiet Rule before the Hunger teaches you its own. First, tell me how you mean to carry what you take.",
               "Nome de herdeiro e dívidas de herdeiro, diz o Eco do seu Ancião, com distância de anfitrião, e ninguém lhe disse o tamanho delas. Lucan Ravenscar mantém uma forja na cidade vesper mais próxima e lhe ensinará a Regra Quieta antes que a Fome lhe ensine a dela. Primeiro, diga como pretende carregar o que tomar."),
        remember=("Names are heavy, and most of the Compact put them down long ago. Keep a list somewhere you can find it in the dark.",
                  "Nomes pesam, e quase todo o Pacto os largou há muito. Guarde uma lista onde você a ache no escuro."),
        endure=("Endurance is a fine word for a thing that has not yet been tested. I will say it again when you have been hungry for a week.",
                "Suportar é uma boa palavra para algo que ainda não foi posto à prova. Direi de novo quando você tiver passado uma semana com fome."),
        forget=("Many have tried it. It works for a while, the way snow works on a grave.",
                "Muitos tentaram. Funciona por um tempo, como a neve funciona sobre uma cova."),
        names=("I will keep their names. Every one.", "Vou guardar os nomes deles. Todos."),
        bear=("I will bear it and ask nothing.", "Vou suportar e não pedir nada."),
        blind=("I will not look back at what I take.", "Não vou olhar para trás para o que eu tomar."),
        later=("Ask me again when I have fed.", "Pergunte de novo quando eu tiver me alimentado.")),
    'werewolf': dict(
        start=("An heir's name and an heir's debts, says your Elder's Echo from the edge of the lantern light, and nobody has told you the size of them. Sigrun Redmaw keeps a forge in the nearest Frostfang hold and will teach you the Law of the Hunt before the Moon teaches you its own. First, tell me how you mean to carry what you do under it.",
               "Nome de herdeiro e dívidas de herdeiro, diz o Eco do seu Ancião da borda da luz do lampião, e ninguém lhe disse o tamanho delas. Sigrun Boca-Rubra mantém uma forja no forte frostfang mais próximo e lhe ensinará a Lei da Caça antes que a Lua lhe ensine a dela. Primeiro, diga como pretende carregar o que fizer sob ela."),
        remember=("Then the pack will call you slow, and the dead will call you kind. Both are true. Keep going.",
                  "Então a matilha vai chamar isso de lentidão, e os mortos vão chamar de gentileza. As duas coisas são verdade. Siga em frente."),
        endure=("Endurance is a fine word for a thing that has not yet been tested. The moon is patient. It has all the time you do not.",
                "Suportar é uma boa palavra para algo que ainda não foi posto à prova. A lua é paciente. Tem todo o tempo que você não tem."),
        forget=("Many have tried it. The pack will help you, and call it mercy, and be right for a season.",
                "Muitos tentaram. A matilha vai lhe dar ajuda, e chamar isso de misericórdia, e acertar por uma estação."),
        names=("I will keep a count of everything I take.", "Vou manter a conta de tudo o que eu tomar."),
        bear=("I will bear it and ask nothing.", "Vou suportar e não pedir nada."),
        blind=("I will not look back at the kill.", "Não vou olhar para trás, para a presa."),
        later=("Ask me again after the first full moon.", "Pergunte de novo depois da primeira lua cheia.")),
    'hunter': dict(
        start=("An heir's name and an heir's debts, says your Elder's Echo, standing very straight, and nobody has told you the size of them. Sergeant Edric Marsh keeps a forge in the nearest Dawn town and will teach you the Silver Rule before the Zeal teaches you its own. First, tell me how you mean to carry what you burn.",
               "Nome de herdeiro e dívidas de herdeiro, diz o Eco do seu Ancião, muito ereto, e ninguém lhe disse o tamanho delas. O Sargento Edric Marsh mantém uma forja na cidade da Aurora mais próxima e lhe ensinará a Regra de Prata antes que o Zelo lhe ensine a dele. Primeiro, diga como pretende carregar o que queimar."),
        remember=("The Order keeps a roll of the burned. It is a very short roll. Yours will be longer, and more accurate.",
                  "A Ordem mantém um rol dos queimados. É um rol muito curto. O seu será mais longo, e mais exato."),
        endure=("Endurance is a fine word for a thing that has not yet been tested. Zeal does not tire. It only changes its object.",
                "Suportar é uma boa palavra para algo que ainda não foi posto à prova. O zelo não cansa. Só muda de objeto."),
        forget=("Many have tried it. The Order has a word for those who succeed, and it is a promotion.",
                "Muitos tentaram. A Ordem tem uma palavra para quem consegue, e é promoção."),
        names=("I will write down every name I put out.", "Vou escrever o nome de cada um que eu apagar."),
        bear=("I will bear it and ask nothing.", "Vou suportar e não pedir nada."),
        blind=("I will not look back at the fire.", "Não vou olhar para trás, para o fogo."),
        later=("Ask me again when I have lit one.", "Pergunte de novo quando eu tiver acendido uma.")),
}
for pact, x in PACTS.items():
    SCENES.append(S('w_vow_' + pact, 'echo', {
        'start': n(*x['start'], [
            o(*x['names'], 'remember', 'flag:vow_remember', 'conscience:-1', w='major'),
            o(*x['bear'], 'endure', 'flag:vow_endure', w='major'),
            o(*x['blind'], 'forget', 'flag:vow_forget', 'conscience:+1', w='major'),
            o(*x['later'], 'later', 'flag:vow_deferred'),
        ]),
        'remember': n(*x['remember'], end=True),
        'endure': n(*x['endure'], end=True),
        'forget': n(*x['forget'], end=True),
        'later': n("Then go and feed, or hunt, or burn, and come back wiser or more tired. The Hall does not keep an appointment book.",
                   "Então vá e se alimente, ou cace, ou queime, e volte com mais sabedoria ou mais cansaço. O Salão não mantém agenda.", end=True),
    }, tags=HALL + ['arc:1', 'thread:first_light', 'needs:pact:' + pact, 'needs:flag:story_sworn']))

# ---------------------------------------------------------------------------------------------------------- the Panes
PANE = {
    1: dict(
        start=("The Tessera is cold, and heavier than glass should be. Held to the lantern of the Hall, it shows a room very small and far, thirteen chairs round a wall, and close up a woman's hand holding a lamp. The lamp is lit for somebody who has not yet come in.",
               "A Tessera é fria, e mais pesada do que vidro deveria ser. Contra o lampião do Salão, mostra uma sala pequena e distante, treze cadeiras ao redor da parede, e bem perto a mão de uma mulher segurando uma lamparina. A lamparina está acesa para alguém que ainda não entrou."),
        see=("The hand is square, a worker's, with a rope-burn at the base of the thumb, not an Elder's. She has held that lamp a very long time without once setting it down. The glass is not showing you the Elders, but who was watching them.",
             "A mão é quadrada, de quem trabalha, com uma queimadura de corda na base do polegar, não a de um Ancião. Ela segurou essa lamparina por muito tempo sem pousá-la uma só vez. O vidro não está mostrando os Anciões, e sim quem os observava."),
        slain=("The pane is cracked across the lamp, and the hand flinches when the crack passes it.", "A lâmina está rachada sobre a lamparina, e a mão estremece quando a rachadura passa por ela."),
        stolen=("The pane is dark at the edges, and the hand turns the lamp away, as from a thief in the door.", "A lâmina está escura nas bordas, e a mão vira a lamparina para o outro lado, como diante de um ladrão na porta."),
        given=("The pane is clear, and the hand lifts the lamp a little, as if you had been expected.", "A lâmina está límpida, e a mão ergue um pouco a lamparina, como se você fosse esperado.")),
    2: dict(
        start=("The second Tessera sits beside the first in your hand and they ring, very faintly, like cups on a shelf in a house with a heavy step upstairs. Through it the lamp is closer. The flame is a small, steady, unlovely thing, and it is not feeding on oil.",
               "A segunda Tessera fica junto à primeira na sua mão e as duas tinem, muito de leve, como xícaras numa prateleira de casa onde alguém anda pesado no andar de cima. Através dela a lamparina está mais perto. A chama é uma coisa pequena, firme e feia, e não se alimenta de óleo."),
        see=("What it burns, a little at a time, is the end of each night: a woman's low voice naming what the Elders did. Benedetta, who snored; a shepherd's dog; a year of grain. Each is put out as it is spoken, and the flame stands a little taller.",
             "O que ela queima, aos poucos, é o fim de cada noite: a voz baixa de uma mulher nomeando o que os Anciões fizeram. Benedetta, que roncava; um cão de pastor; um ano de grão. Cada frase se apaga ao ser dita, e a chama fica um pouco mais alta."),
        slain=("Your Tessera was broken from its keeper. This one shows the same scene with the voice stopped, mid-name.", "A sua Tessera foi arrancada do guardião. Esta mostra a mesma cena com a voz parada, no meio de um nome."),
        stolen=("Your Tessera was taken in the dark. In this one the voice drops lower, as in a house where someone is stealing.", "A sua Tessera foi tomada no escuro. Nesta, a voz desce mais, como numa casa onde alguém rouba."),
        given=("Your Tessera was given. In this one the voice goes on, and seems, for a moment, to say your name.", "A sua Tessera foi dada. Nesta, a voz continua, e parece, por um instante, dizer o seu nome.")),
    3: dict(
        start=("With the third Tessera the three of them make a small row of light along your palm. Through all three the same room is seen at three distances, and in the nearest one the lamp is no longer in the hand. It stands on the floor of the room with its flame low, and the thirteen chairs are all turned toward a door that is not in any plan of the Hall.",
               "Com a terceira Tessera as três fazem uma pequena fila de luz ao longo da sua palma. Por todas elas se vê a mesma sala em três distâncias, e na mais próxima a lamparina já não está na mão. Está no chão da sala com a chama baixa, e as treze cadeiras estão todas voltadas para uma porta que não consta de nenhuma planta do Salão."),
        see=("The door is ajar, and after a small, flat child's knock a woman rose from the fourteenth chair to see about it. In six hundred years nobody in the room has said that she did not come back. Sitting very straight, they have begun, one by one, to remember things.",
             "A porta está entreaberta, e depois de uma batida pequena, de criança, uma mulher se levantou da décima quarta cadeira para ver. Em seiscentos anos ninguém na sala disse que ela não voltou. Muito eretos, começaram, um a um, a lembrar coisas."),
        slain=("Your road was a siege, and you can see it in the glass: the thirteen look up at the sound of it, like people at a sudden bell.", "O seu caminho foi um cerco, e se vê no vidro: os treze levantam a cabeça ao som, como gente diante de um sino súbito."),
        stolen=("Your road was a theft, and in the glass one chair has begun to count what is missing from the room.", "O seu caminho foi um furto, e no vidro uma cadeira começou a contar o que falta na sala."),
        given=("Your road was a gift, and in the glass one chair, only one, is turned to look at you instead of the door.", "O seu caminho foi uma dádiva, e no vidro uma cadeira, só uma, se virou para olhar para você em vez de para a porta.")),
}
for k, x in PANE.items():
    cond = {1: 'story_tess_1', 2: 'story_tess_2', 3: 'story_tess_3'}[k]
    look = ("Look at how your Tessera was won.", "Olhar como a sua Tessera foi conquistada.")
    SCENES.append(S('w_pane_%d' % k, 'narrator', {
        'start': n(*x['start'], [o("Look through the glass.", "Olhar através do vidro.", 'see')], who='narrator'),
        'see': n(*x['see'], [
            o(*look, 'slain', 'flag:w_pane_%d' % k, if_=['flag:story_major_slain']),
            o(*look, 'stolen', 'flag:w_pane_%d' % k, if_=['flag:story_major_stolen']),
            o(*look, 'given', 'flag:w_pane_%d' % k, if_=['flag:story_major_given']),
            o("Look away.", "Desviar o olhar.", 'start'),
        ], who='narrator'),
        'slain': n(*x['slain'], end=True, who='narrator'),
        'stolen': n(*x['stolen'], end=True, who='narrator'),
        'given': n(*x['given'], end=True, who='narrator'),
    }, tags=HALL + ['arc:%d' % (k + 1), 'thread:pane', 'needs:flag:' + cond]))

# ---------------------------------------------------------------------------------------------------------- Hallam Wick
SCENES.append(S('w_hallam_1', 'hallam', {
    'start': n("I mend lamps. I mend them for the Houses, the packs, the Order and the odd bishop, and I take no side, which is why all of them let me into the house. You have a pane of Compact glass in your coat. I can feel it from here, like a draught under a door. May I?",
               "Eu conserto lampiões. Conserto para as Casas, as matilhas, a Ordem e um ou outro bispo, e não tomo partido, e é por isso que todos me deixam entrar em casa. Você tem uma lâmina do vidro do Pacto no casaco. Sinto daqui, como uma corrente de ar sob a porta. Posso?", [
        o("Show him the Tessera.", "Mostrar-lhe a Tessera.", 'see', 'flag:w_hallam_met'),
        o("Who sent you?", "Quem mandou você?", 'who'),
        o("Not a word to anyone.", "Nem uma palavra a ninguém.", 'quiet', 'flag:w_hallam_met', 'conscience:+1'),
    ]),
    'who': n("Nobody. My grandmother's grandmother kept a shop on a ferry road, and she left us a rule: if a pane of the old cut ever comes through the door, ask to see it, and do not touch it with bare hands.",
             "Ninguém. A avó da minha avó teve uma loja numa estrada de balsa, e deixou uma regra para nós: se um dia uma lâmina do corte antigo entrar pela porta, peça para vê-la, e não toque nela de mão nua.", [
        o("Show him the Tessera.", "Mostrar-lhe a Tessera.", 'see', 'flag:w_hallam_met'),
    ]),
    'quiet': n("Of course. Lampwrights are the most discreet trade there is. We are the only ones who have seen everybody in their nightshirts.",
               "Claro. Lampistas são o ofício mais discreto que existe. Somos os únicos que viram todo mundo de camisola.", [
        o("Show him the Tessera.", "Mostrar-lhe a Tessera.", 'see'),
    ]),
    'see': n("He does not touch it, only reads it by the way it takes the light. A lamp pane, hand-ground, from a very large lamp of thirteen faces; my family's ledgers call the cut a Corrow. That lamp was never meant to be read through, I think, but to be kept lit.",
             "Ele não toca nela, só a lê pelo jeito como recebe a luz. Uma lâmina lapidada à mão, de um lampião enorme de treze faces; os livros da minha família chamam esse corte de Corrow. Acho que esse lampião nunca foi feito para se olhar através dele, e sim para ficar aceso.", [
        o("Who was a Corrow?", "Quem era uma Corrow?", 'ask', 'flag:w_hallam_asked', 'rumour:lampwright_asks', w='major'),
        o("Keep your guesses. I only wanted it looked at.", "Guarde os palpites. Eu só queria que olhassem.", 'shrug', 'flag:w_hallam_asked'),
    ]),
    'shrug': n("Suit yourself, I mend what is brought to me. But a lamp that size was meant to stay lit, and if you wonder who lit it, try the old registers.",
        "Como quiser, eu conserto o que me trazem. Mas um lampião desse tamanho foi feito para ficar aceso, e se quiser saber quem o acendia, procure nos velhos registros.", end=True),
    'ask': n("That is what I would like to know, and I may not ask where they would tell me. Three Houses kept registers in the old years: a hospice that lit lamps for the sick, a lady's manor, and a longhouse that keeps its tallies on posts. Read them and tell me what you learned, exactly; a lampwright can tell a close spelling from the true one.",
             "É o que eu queria saber, e não posso perguntar onde me diriam. Três casas mantinham registros nos velhos anos: um hospício que acendia lamparinas pelos doentes, um solar de uma dama e um salão que guarda as contas em postes. Leia o que guardaram e me conte com exatidão; um lampista distingue uma grafia próxima da verdadeira.", end=True),
}, tags=ANY + ['char:hallam', 'arc:1', 'thread:pane', 'needs:flag:w_pane_1', 'needs:level>=8']))

QS = [
    ("Write me her name.", "Escreva-me o nome dela.",
     [("Isbet Corrow.", "Isbet Corrow.", 1), ("Isabet Corrow.", "Isabet Corrow.", 0), ("Isbet Corrie.", "Isbet Corrie.", 0)]),
    ("Her trade. Her people's trade, I should say, since she was chosen away from it.", "O ofício dela. O ofício do povo dela, melhor dizendo, já que ela foi escolhida e tirada dele.",
     [("Ferry-keeping.", "Guarda de balsa.", 1), ("Chandlery.", "Velaria.", 0), ("Bell-founding.", "Fundição de sinos.", 0)]),
    ("Last. The lamp. How many panes did it carry?", "Por último. O lampião. Quantas lâminas tinha?",
     [("Thirteen.", "Treze.", 1), ("Fourteen, one for each chair.", "Catorze, uma para cada cadeira.", 0), ("Nine.", "Nove.", 0)]),
]
H2 = {}
for path in 'cm':
    for i, (qe, qp, answers) in enumerate(QS):
        last = i == len(QS) - 1
        opts = []
        for ae, ap, right in answers:
            nxt = ('true' if path == 'c' and right else 'false') if last else ('c' if path == 'c' and right else 'm') + str(i + 2)
            opts.append(o(ae, ap, nxt))
        text = ("Your boots say you have been to the registers, so: three questions, asked once, like a price. " + qe,
                "Suas botas dizem que você foi aos registros, então: três perguntas, feitas uma vez, como quem pergunta o preço. " + qp) if i == 0 else (qe, qp)
        H2['start' if (path == 'c' and i == 0) else path + str(i + 1)] = n(*text, opts)
H2['c1'] = H2['start']
H2['m1'] = H2['start']
H2.update({
    'true': n("He reads off the base of a lamp: Isbet Corrow, widow of a ferry-keeper on the Mere road. Chosen by lot at the Candlemas fair to hold a lamp of thirteen panes in a room with no windows. Nobody has spelled her right in six hundred years, which I think is why the glass has gone quiet in your coat.",
              "Ele lê na base de um lampião: Isbet Corrow, viúva de um guarda de balsa na estrada do Lago. Escolhida por sorteio na feira da Candelária para segurar um lampião de treze lâminas numa sala sem janelas. Ninguém a soletrou certo em seiscentos anos, e acho que por isso o vidro silenciou no seu casaco.", [
        o("What happened to her?", "O que aconteceu com ela?", 'out', 'flag:w_name_true', w='major'),
        o("[Say nothing, and let the name rest.]", "[Ficar em silêncio e deixar o nome descansar.]", 'hush', 'flag:w_name_true'),
    ]),
    'hush': n("He trims a wick in the quiet, and every lamp in the shop stands a little straighter. A name is only what she was called; come back when you have an evening, and I will tell you where the lamp must go.",
        "Ele apara um pavio em silêncio, e todo lampião da loja fica um pouco mais ereto. Um nome é só como a chamavam; volte quando tiver uma noite, e direi para onde o lampião precisa ir.", end=True),
    'false': n("A near thing is the worst kind of wrong, because it convinces, and the registers disagree with you somewhere. A lamp lit from the wrong wick burns, but not on the right face. Carry what you have, and be ready to find it a thin copy.",
               "Chegar perto é a pior espécie de erro, porque convence, e os registros discordam de você em algum ponto. Um lampião aceso do pavio errado queima, mas não no rosto certo. Leve o que tem, e esteja pronto para descobrir uma cópia fraca.", [
        o("I will carry it.", "Vou levar assim mesmo.", 'out', 'flag:w_name_false', w='major'),
    ]),
    'out': n("Then you are ready for the second part, and it is harder than the first. A name is only what she was called. Come to me once more, when you have the evening for it, and I will tell you where the lamp has to be carried.",
             "Então você está pronto para a segunda parte, e é mais difícil que a primeira. Um nome é só como a chamavam. Volte a mim mais uma vez, quando tiver a noite livre, e direi para onde o lampião precisa ser levado.", end=True),
})
H2 = {k: v for k, v in H2.items() if k not in ('c1', 'm1')}
SCENES.append(S('w_hallam_2', 'hallam', H2,
                tags=ANY + ['char:hallam', 'arc:2', 'thread:pane', 'needs:flag:w_hallam_asked', 'needs:!flag:w_name_true', 'needs:!flag:w_name_false']))

SCENES.append(S('w_hallam_3', 'hallam', {
    'start': n("A lamp is no lamp until lit from a flame that mattered, and hers has been out since the night she left the chair. Three flames remember her: one in the world of the day, one in the Limiar where the dead keep lights, one in Gehena where nobody has stopped being hungry. Light the wick from each, in any order, and bring it back.",
               "Um lampião só é lampião quando aceso de uma chama que importou, e o dela está apagado desde a noite em que ela deixou a cadeira. Três chamas se lembram dela: uma no mundo do dia, uma no Limiar onde os mortos guardam luzes, uma em Gehena onde ninguém deixou de ter fome. Acenda o pavio em cada uma, em qualquer ordem, e traga de volta.", [
        o("Take the lamp.", "Pegar o lampião.", 'take', 'flag:w_lamp_given', w='major'),
        o("Why me?", "Por que eu?", 'why'),
    ]),
    'why': n("Because you are the only person who has come through my door with a Tessera and not asked me what it was worth. Take it, and mind that every flame will ask you a question, and not in words.",
             "Porque você é a única pessoa que entrou pela minha porta com uma Tessera e não perguntou quanto valia. Pegue, e saiba que cada chama vai lhe fazer uma pergunta, e não em palavras.", [
        o("Take the lamp.", "Pegar o lampião.", 'take', 'flag:w_lamp_given', w='major'),
        o("I will carry it, but I promise you nothing.", "Eu levo, mas não prometo nada.", 'wary', 'flag:w_lamp_given'),
    ]),
    'wary': n("A promise would only worry me. Light it at the hospice, where they hang a lantern for each who walks out, among the moths of the Limiar, and at a cup in Gehena. And do not tell the flames what you are.",
        "Uma promessa só me preocuparia. Acenda no hospício, onde penduram uma lanterna para cada um que sai andando, entre as mariposas do Limiar e num cálice em Gehena. E não diga às chamas o que você é.", end=True),
    'take': n("The first flame is the hospice, where they light a lantern for each who walks out. The second is wherever the Limiar keeps its moths, and the third is a cup in Gehena. Do not tell the flames what you are; they are very good at finding out.",
              "A primeira chama é o hospício, onde acendem uma lanterna para cada um que sai andando. A segunda é onde o Limiar guarda as mariposas, e a terceira é um cálice em Gehena. Não diga às chamas o que você é; elas sabem descobrir muito bem.", end=True),
}, tags=ANY + ['char:hallam', 'arc:3', 'thread:witness_road', 'needs:flag:w_name_true', 'needs:level>=20']))

SCENES.append(S('w_hallam_4', 'hallam', {
    'start': n("You have the look of a person who has been asked three questions and answered each of them with their hands. Give me the lamp. No, let go first. Good.",
               "Você tem a cara de quem respondeu a três perguntas com as próprias mãos. Dê-me o lampião. Não, solte primeiro. Assim.", [
        o("Tell me what it said.", "Diga o que ela disse.", 'lit', 'flag:w_lamp_lit'),
        o("How many of the flames did you see?", "Quantas chamas você viu?", 'count'),
    ]),
    'count': n("Not flames, only what they left in the wick. This short, hard, upright one means somebody stopped; this black at the edge means somebody did not. I can say which, but only after you tell me what you did.",
               "Não as chamas, só o que deixaram no pavio. Esta curta, dura e reta diz que alguém parou; este preto na borda diz que alguém não parou. Posso dizer qual, mas só depois de você contar o que fez.", [
        o("Tell me what it said.", "Diga o que ela disse.", 'lit', 'flag:w_lamp_lit'),
        o("Leave it unread. I know what I did.", "Deixe sem ler. Eu sei o que fiz.", 'unread', 'flag:w_lamp_lit'),
    ]),
    'unread': n("Then I will not read it to you. It is lit either way, and will shine on one face, in a room you will have to pay for. The Hall will answer when your Corona is whole.",
        "Então não vou ler para você. Está acesa de todo jeito, e vai iluminar um rosto, numa sala que você terá de pagar para entrar. O Salão responderá quando a sua Corona estiver inteira.", end=True),
    'lit': n("It is lit, and will shine on exactly one face, in a room I am told you will have to pay for. The Hall will answer when your Corona is whole. I know the lamp, for the first time since the night she left, is not afraid to be seen.",
             "Está acesa, e vai iluminar um único rosto, numa sala que me dizem que você terá de pagar para entrar. O Salão responderá quando a sua Corona estiver inteira. Sei que o lampião, pela primeira vez desde a noite em que ela saiu, não tem medo de ser visto.", end=True),
}, tags=ANY + ['char:hallam', 'arc:4', 'thread:witness_road', 'needs:flag:w_shard_over', 'needs:flag:w_shard_limiar', 'needs:flag:w_shard_gehena']))

# ---------------------------------------------------------------------------------------------------------- the three trials of enough
SCENES.append(S('w_trial_over', 'narrator', {
    'start': n("Forty-one lanterns burn on the long wall of the Lantern Hospice, one for each patient who walked out alive. Under glass lies the roll that names them, with the day each one left. The sister has gone for a fresh wick, and the roll seems placed very carefully at the height of your hand.",
               "Quarenta e uma lanternas ardem na parede comprida do Hospício da Lanterna, uma por paciente que saiu vivo. Sob vidro está o rol que os nomeia, com o dia em que cada um saiu. A irmã foi buscar um pavio novo, e o rol parece posto com muito cuidado na altura da sua mão.", [
        o("Light the lamp from the nearest lantern.", "Acender o lampião na lanterna mais próxima.", 'light'),
        o("Take the roll. Forty-one names are forty-one leads.", "Levar o rol. Quarenta e um nomes são quarenta e uma pistas.", 'excess', 'flag:w_excess_over', 'flag:w_shard_over', 'conscience:+2', w='major'),
        o("Leave the roll alone. Light the wick, and go.", "Deixar o rol onde está. Acender o pavio, e ir embora.", 'enough', 'flag:w_enough_over', 'flag:w_shard_over', 'conscience:-2', w='major'),
    ], who='narrator'),
    'light': n("The flame takes, warm for a moment, and then asks, in no voice, whether this is all you came for. The roll lies under its glass. It does not look like a trap; it looks like a very good idea.",
               "A chama pega, quente por um instante, e então pergunta, sem voz, se foi só isso que você veio buscar. O rol está sob o vidro. Não parece uma armadilha; parece uma ótima ideia.", [
        o("Take the roll.", "Levar o rol.", 'excess', 'flag:w_excess_over', 'flag:w_shard_over', 'conscience:+2', w='major'),
        o("Leave it. That is enough.", "Deixá-lo. Isso basta.", 'enough', 'flag:w_enough_over', 'flag:w_shard_over', 'conscience:-2', w='major'),
    ], who='narrator'),
    'excess': n("It is a short roll and a long list of people who will be found. You have a great deal now. The lamp, in your other hand, burns very steadily, and for the first time you are aware it is somebody else's.",
                "É um rol curto e uma longa lista de gente que será encontrada. Agora você tem muito. O lampião, na outra mão, queima com muita firmeza, e pela primeira vez você percebe que é de outra pessoa.", end=True, who='narrator'),
    'enough': n("The sister comes back with the wick and finds you at the door. She looks at the lantern in your hand, then at the roll under its glass, then at you, and she does not say anything, and she presses a ginger biscuit into your palm as if it were a receipt.",
                "A irmã volta com o pavio e encontra você na porta. Olha para a lanterna na sua mão, depois para o rol sob o vidro, depois para você, e não diz nada, e põe um biscoito de gengibre na sua palma como se fosse um recibo.", end=True, who='narrator'),
}, tags=['kind:story', 'trigger:story', 'wired:story', 'where:site:lantern_hospice', 'arc:1', 'thread:witness_road', 'needs:flag:w_lamp_given', 'needs:!flag:w_shard_over']))

SCENES.append(S('w_trial_limiar', 'narrator', {
    'start': n("A grey moth, far larger than moths ought to be, sits on your lamp and will not leave. Each wing has a small mark like a wolf's ear. When you bring the lamp near, it trembles like something listening for its own name and never hearing it said right.",
               "Uma mariposa cinzenta, bem maior do que deveria, pousou no seu lampião e não sai. Cada asa tem uma marquinha em forma de orelha de lobo. Quando você aproxima o lampião, ela estremece como quem espera o próprio nome e nunca o ouve dito direito.", [
        o("Give her your lamp's flame, and open your hand.", "Dar-lhe a chama do lampião e abrir a mão.", 'enough', 'flag:w_enough_limiar', 'flag:w_shard_limiar', 'conscience:-2', w='major'),
        o("Shut her in the lantern. A light that knows a wolf's name is worth having.", "Prendê-la na lanterna. Uma luz que sabe o nome de um lobo vale a pena.", 'excess', 'flag:w_excess_limiar', 'flag:w_shard_limiar', 'conscience:+2', w='major'),
        o("Ask Marigold's moths what she is.", "Perguntar às mariposas de Marigold o que ela é.", 'ask'),
    ], who='narrator'),
    'ask': n("The other moths turn their faces away with great delicacy. One lands on your wrist and spells a word in the damp of its small feet. It is the name of a cub the moon took before the pack had finished counting it.",
             "As outras mariposas viram o rosto com grande delicadeza. Uma pousa no seu pulso e escreve uma palavra na umidade dos pezinhos. É o nome de um filhote que a lua levou antes que a matilha terminasse de contá-lo.", [
        o("Give her your lamp's flame, and open your hand.", "Dar-lhe a chama do lampião e abrir a mão.", 'enough', 'flag:w_enough_limiar', 'flag:w_shard_limiar', 'conscience:-2', w='major'),
        o("Shut her in the lantern.", "Prendê-la na lanterna.", 'excess', 'flag:w_excess_limiar', 'flag:w_shard_limiar', 'conscience:+2', w='major'),
    ], who='narrator'),
    'enough': n("She goes up like ash that remembers being a flame, and the lamp takes the light she leaves. Behind you, in the dark of the trees, a voice says one syllable in a low, satisfied key, as of a mother turning over in bed.",
                "Ela sobe como cinza que se lembra de ter sido chama, e o lampião toma a luz que ela deixa. Atrás de você, no escuro das árvores, uma voz diz uma sílaba num tom baixo, satisfeito, como de uma mãe virando na cama.", end=True, who='narrator'),
    'excess': n("She beats once against the glass, and then lies down, which is worse. The lamp is brighter. A long way off, a pack that had begun to let go of a name stops howling, and starts again from the beginning.",
                "Ela bate uma vez no vidro, e depois se deita, o que é pior. O lampião está mais claro. Muito longe, uma matilha que começava a largar um nome para de uivar, e recomeça do início.", end=True, who='narrator'),
}, tags=['kind:story', 'trigger:story', 'wired:story', 'where:realm:limiar', 'arc:1', 'thread:witness_road', 'needs:flag:w_lamp_given', 'needs:!flag:w_shard_limiar', 'needs:level>=20']))

SCENES.append(S('w_trial_gehena', 'tansy', {
    'start': n("A page in thorn-green livery, Tansy by name, sets a brimming cup before you on the Cradle's road without looking at it. It is from a donor who asked to be here; she is awake, she signed, and she will not be sorry. I count the petals while you drink, and there is more here than a person ought to take at once.",
               "Um pajem de libré verde-espinho, chamado Tansy, põe um cálice cheio diante de você na estrada do Berço sem olhar para ele. É de uma doadora que pediu para estar aqui; está acordada, assinou, e não vai se arrepender. Eu conto as pétalas enquanto você bebe, e há aqui mais do que alguém deveria tomar de uma vez.", [
        o("Take what the cup was filled for, and set it down.", "Tomar o que o cálice foi enchido para dar, e pousá-lo.", 'enough', 'flag:w_enough_gehena', 'flag:w_shard_gehena', 'conscience:-2', w='major'),
        o("Drain it. She signed.", "Esvaziá-lo. Ela assinou.", 'excess', 'flag:w_excess_gehena', 'flag:w_shard_gehena', 'conscience:+2', w='major'),
        o("Hold the lamp over the cup.", "Segurar o lampião sobre o cálice.", 'lamp'),
    ], who='tansy'),
    'lamp': n("The lamp takes the red in the cup, and through it you see a girl on a stair, counting on her fingers. She says one word, very clearly, that you cannot hear. Her lips close at the end of it, as on a sweet.",
              "O lampião toma o vermelho do cálice, e através dele você vê uma moça numa escada, contando nos dedos. Ela diz, com toda clareza, uma palavra que você não ouve. Os lábios se fecham no fim, como sobre um doce.", [
        o("Take what the cup was filled for, and set it down.", "Tomar o que o cálice foi enchido para dar, e pousá-lo.", 'enough', 'flag:w_enough_gehena', 'flag:w_shard_gehena', 'conscience:-2', 'flag:w_word_known', w='major'),
        o("Drain it.", "Esvaziá-lo.", 'excess', 'flag:w_excess_gehena', 'flag:w_shard_gehena', 'conscience:+2', w='major'),
    ], who='tansy'),
    'enough': n("Tansy takes the cup with both hands and looks into it for the first time. Most do not stop, honoured guest; it is a very small thing, and I will tell her that you did. She counts a fallen petal on her fingers, and starts again at one.",
                "Tansy pega o cálice com as duas mãos e olha dentro dele pela primeira vez. A maioria não para, visita ilustre; é uma coisa muito pequena, e vou dizer a ela que você parou. Conta uma pétala caída nos dedos, e recomeça do um.", end=True, who='tansy'),
    'excess': n("Tansy does not look at you. She counts the petals that fell while you drank, aloud, all of them, to the last one, and when the number is not finished she goes on. Somewhere behind the hedge somebody who signed turns a page and does not read it.",
                "Tansy não olha para você. Conta as pétalas que caíram enquanto você bebia, em voz alta, todas, até a última, e quando o número não termina ela continua. Em algum lugar atrás da cerca alguém que assinou vira uma página e não a lê.", end=True, who='tansy'),
}, tags=['kind:story', 'trigger:story', 'wired:story', 'where:realm:gehena', 'arc:1', 'thread:witness_road', 'needs:flag:w_lamp_given', 'needs:!flag:w_shard_gehena', 'needs:level>=55']))

# ---------------------------------------------------------------------------------------------------------- the Testimony of the Fourteenth
SCENES.append(S('w_testimony_a', 'isbet', {
    'start': n("The cracked ring of light over the Hall draws a breath through a hundred gaps. Isbet Corrow, you say, and it goes very still: nobody has said it right in six hundred years. Sit down; I was a ferry-keeper's widow with the best feet on the Mere road, and even I sat down for this.",
               "O anel rachado de luz sobre o Salão puxa o ar por cem frestas. Isbet Corrow, você diz, e ele fica muito quieto: ninguém dizia isso direito havia seiscentos anos. Sente-se; eu era viúva de um guarda de balsa, com os melhores pés da estrada do Lago, e até eu me sentei para isto.", [
        o("What did they ask you to do?", "O que lhe pediram que fizesse?", 'asked'),
        o("Why did you leave the chair?", "Por que você deixou a cadeira?", 'why'),
        o("What is the word?", "Qual é a palavra?", 'word', if_=['flag:w_word_known'], show=("[The word] you saw her lips make it in Gehena", "[A palavra] você viu os lábios dela formá-la em Gehena")),
    ], who='isbet'),
    'asked': n("To remember; that was the whole office, put very nicely. Thirteen people who had done terrible things, and meant to go on, could not do both with the memory in. So each night they set the day down before me and I remembered it for them, and I had a head for sums.",
               "Lembrar; esse era o ofício inteiro, dito muito bem. Treze pessoas que fizeram coisas terríveis, e queriam continuar, não podiam fazer as duas coisas com a memória dentro. Então cada noite punham o dia diante de mim e eu lembrava por elas, e eu tinha cabeça para contas.", [
        o("And the curses?", "E as maldições?", 'curses'),
        o("Why did you leave the chair?", "Por que você deixou a cadeira?", 'why'),
    ], who='isbet'),
    'curses': n("Not curses: hunger, moon and zeal are three ways of being unable to say enough, and go on until nothing is left. The Compact never bound them, only lent them to me, a night at a time. Once a night, at the end, I said it for them: enough.",
                "Não são maldições: fome, lua e zelo são três maneiras de não conseguir dizer basta, até não sobrar nada. O Pacto nunca as prendeu, só as emprestou a mim, uma noite de cada vez. Uma vez por noite, no fim, eu dizia por eles: basta.", [
        o("Why did you leave the chair?", "Por que você deixou a cadeira?", 'why'),
    ], who='isbet'),
    'word': n("You say it, and the Corona leans in, as one does to hear a child speak a language only you two share. Good, it is no spell, only a thing a person can say if someone who loved her taught it. Nobody taught the thirteen, and that was my mistake: I was too good at it.",
             "Você diz, e a Corona se inclina, como para ouvir uma criança falar numa língua que só os dois conhecem. Bom, não é feitiço, só algo que se consegue dizer quando alguém que nos amava ensinou. Ninguém ensinou os treze, e esse foi o meu erro: eu era boa demais nisso.", [
        o("Why did you leave the chair?", "Por que você deixou a cadeira?", 'why'),
    ], who='isbet'),
    'why': n("A small knock at the mortal door, the only one in the Hall that opens from outside: a child, lost or selling matches, crying, when nobody in that room had cried in six hundred years. I meant to be a minute, but it was noon in the street, and I laughed and called one word over my shoulder. I never went home; I only went out.",
             "Uma batida pequena na porta mortal, a única do Salão que abre por fora: uma criança, perdida ou vendendo fósforos, chorando, e ninguém ali chorava havia seiscentos anos. Pretendia demorar um minuto, mas era meio-dia na rua, e eu ri e gritei uma palavra por cima do ombro. Não voltei para casa; só saí.", [
        o("What do you want me to do?", "O que você quer que eu faça?", 'ask'),
        o("They are remembering now. All thirteen.", "Eles estão lembrando agora. Os treze.", 'now'),
    ], who='isbet'),
    'now': n("Yes, and it is killing some, curing one or two, and making the rest very dangerous. That Cracking is no failure of the seal, only the weight coming back to the shoulders it was lifted from. I never held the Compact together; I held the thirteen apart from themselves.",
             "Sim, e está matando alguns, curando um ou dois, e deixando o resto muito perigoso. Esse Rachar não é falha do selo, só o peso voltando aos ombros de onde foi tirado. Nunca mantive o Pacto inteiro; mantinha os treze afastados deles mesmos.", [
        o("What do you want me to do?", "O que você quer que eu faça?", 'ask'),
    ], who='isbet'),
    'ask': n("I want nothing; I am dead, and spent my death looking at the sky. But you have a Corona and a chair behind it, and whether I advise you or not, you must do something with both. Sit in it, give it back to them, put out the light, or teach them: which?",
             "Eu não quero nada; estou morta, e passei a morte olhando o céu. Mas você tem uma Corona e uma cadeira atrás dela, e, com ou sem conselho meu, vai ter de fazer algo com as duas. Sentar, devolver a eles, apagar a luz ou ensinar: qual?", [
        o("I will sit in it, and say it for them.", "Vou me sentar nela, e dizer por eles.", 'reign', 'flag:w_stance_reign', 'flag:w_testimony_heard', w='major'),
        o("I will leave it empty. They can remember.", "Vou deixá-la vazia. Eles podem lembrar.", 'release', 'flag:w_stance_release', 'flag:w_testimony_heard', w='major'),
        o("I will put out the light and let them sleep.", "Vou apagar a luz e deixá-los dormir.", 'mend', 'flag:w_stance_mend', 'flag:w_testimony_heard', w='major'),
        o("I will teach the thirteen to say it.", "Vou ensinar os treze a dizê-lo.", 'teach', 'flag:w_stance_teach', 'flag:w_testimony_heard', w='major',
          if_=['flag:story_enough_2'], show=("[Enough] you stopped when it mattered, at least twice", "[Basta] você parou quando importava, ao menos duas vezes")),
    ], who='isbet'),
    'reign': n("Then you will be the thing I was, with better manners and a bigger room. Tell them what you saw. It is the only difference I can offer. Go well.",
               "Então você será o que eu fui, com melhores modos e uma sala maior. Conte a eles o que viu. É a única diferença que posso oferecer. Vá bem.", end=True, who='isbet'),
    'release': n("They will not thank you; they will not be able to. I only ask that you stay for the first night. Somebody should be there who knows what it is.",
                 "Eles não vão agradecer; não vão poder. Peço só que fique a primeira noite. Alguém deveria estar lá que saiba o que é.", end=True, who='isbet'),
    'mend': n("A gentle thing to do, and not nothing: they will sleep as I never did. I only ask that you not tuck the cover in too tight. It has been a long time since anyone sat in that chair for good reasons.",
              "Uma coisa gentil de fazer, e não é pouca: vão dormir como eu nunca dormi. Peço só que, ao cobrir a cadeira, não a aperte demais. Faz muito tempo que ninguém se senta nela por bons motivos.", end=True, who='isbet'),
    'teach': n("Oh, nobody chose that before; I did not think it could be done. It will take longer than you have, so be patient and begin with whoever is most afraid to hear it. They will say it badly, which is how you will know it is theirs.",
               "Ah, ninguém tinha escolhido isso; não achei que desse para fazer. Vai demorar mais do que você tem, então paciência, e comece por quem mais tem medo de ouvir. Vão dizer mal, e é assim que se sabe que é deles.", end=True, who='isbet'),
}, tags=HALL + ['char:isbet', 'arc:1', 'thread:door', 'needs:flag:story_corona', 'needs:flag:w_name_true']))

SCENES.append(S('w_testimony_b', 'isbet', {
    'start': n("You have the glass but not my name, says the Corona at the crossing, so I cannot see your face, and I call you nothing. I will say what a veiled thing may. There was a chair, I sat in it, I remembered, and I stopped: go in.",
               "Você tem o vidro mas não o meu nome, diz a Corona no cruzamento, então não vejo o seu rosto e não lhe dou nome algum. Direi o que uma coisa velada pode dizer. Havia uma cadeira, eu me sentei, lembrei, e parei: entre.", [
        o("Who are you?", "Quem é você?", 'who'),
        o("I will go in.", "Vou entrar.", 'go', 'flag:w_testimony_heard'),
    ], who='isbet'),
    'who': n("Somebody a lamp was lit for, but the name is the key, and you tried the wrong one. It is not your fault; I had a very common name. Come back with the right one and I will tell you about the door.",
             "Alguém para quem um lampião foi aceso, mas o nome é a chave, e você tentou o errado. Não é culpa sua; meu nome era muito comum. Volte com o certo e lhe contarei da porta.", [
        o("I will go in.", "Vou entrar.", 'go', 'flag:w_testimony_heard'),
        o("Not yet. I will find the right name first.", "Ainda não. Primeiro vou achar o nome certo.", 'later', 'flag:w_testimony_heard'),
    ], who='isbet'),
    'later': n("Then go and find it. The chair will keep; it has kept for six hundred years, and it is only a chair.",
        "Então vá achá-lo. A cadeira espera; espera há seiscentos anos, e é só uma cadeira.", end=True, who='isbet'),
    'go': n("The chair is behind the ring, and it is only a chair. You will have to decide what it is for without knowing who it was for. People have done worse.",
            "A cadeira está atrás do anel, e é só uma cadeira. Você terá de decidir para que serve sem saber para quem servia. Gente já fez pior.", end=True, who='isbet'),
}, tags=HALL + ['char:isbet', 'arc:1', 'thread:door', 'needs:flag:story_corona', 'needs:!flag:w_name_true']))

# ---------------------------------------------------------------------------------------------------------- the five endings
ENDING = ['kind:ending', 'trigger:story', 'where:town', 'thread:door', 'wired:story']


def epilogue(sid, needs, title_en, title_pt, dawn, last, extra=None):
    SCENES.append(S(sid, 'narrator', {
        'start': n(*dawn, [
            o("Hear what the Hall says of you.", "Ouvir o que o Salão diz de você.", 'last'),
            o("Take the Chronicle of your reign.", "Pegar a Crônica do seu reinado.", 'book', 'chronicle', 'flag:w_chronicle_read'),
        ], who='narrator'),
        'last': n(*last, [
            o("Take the Chronicle of your reign.", "Pegar a Crônica do seu reinado.", 'book', 'chronicle', 'flag:w_chronicle_read'),
            o("Let it be written without me.", "Deixar que se escreva sem mim.", 'out'),
        ], who='narrator'),
        'book': n("A book of thirteen pages lies where there was no table, and the first page is your name. It does not say who wrote it, but the hand is like that of a woman who counts well.",
                  "Um livro de treze páginas está onde não havia mesa, e a primeira página traz o seu nome. Não diz quem o escreveu, mas a letra parece a de uma mulher que conta bem.", end=True, who='narrator'),
        'out': n("The Hall lets you go the way a house lets a guest go: courteously, and with the lamp left on.",
                 "O Salão o deixa ir como uma casa deixa um hóspede ir: com cortesia, e com a luz acesa.", end=True, who='narrator'),
    }, tags=ENDING + ['arc:9'] + needs))


epilogue('w_end_tyrant', ['needs:flag:vault_reign', 'needs:flag:story_epithet_tyrant'], 'The Tyrant', 'O Tirano',
         ("You sit, the thirteen chairs turn to you, and your first morning comes up the colour of an old bruise. The Houses of your pact hear that the Judge of the Compact is the one who broke the Seats. They do not call it a monarchy, only a fact, and bring their children indoors early.",
          "Você se senta, as treze cadeiras se voltam, e a primeira manhã do seu reinado nasce da cor de um hematoma velho. As Casas do seu pacto ouvem que o Juiz do Pacto é quem quebrou os Assentos. Não chamam de monarquia, só de fato, e recolhem as crianças cedo."),
         ("The Hall calls you the Tyrant and means no insult, which is the worst of it: you will be obeyed in everything and told nothing. Isbet Corrow's lamp stands lit on the arm of the chair and will not say a word to you. She would have said enough, but you do not hear her say it.",
          "O Salão o chama de Tirano, sem insulto, o que é o pior: você será obedecido em tudo e não lhe dirão nada. O lampião de Isbet Corrow arde no braço da cadeira e não lhe diz palavra. Ela teria dito basta, mas você não a ouve dizer."))
epilogue('w_end_hidden', ['needs:flag:vault_reign', 'needs:flag:story_epithet_hidden'], 'The Hidden Hand', 'A Mão Oculta',
         ("You sit, and nobody sees you do it. The chairs turn, and they turn quietly; the Houses of your pact find, one morning, that the quarrel they had last winter has been settled in somebody's favour, and that nobody is quite sure whose. Every thread leads to a chair in a room that does not exist.",
          "Você se senta, e ninguém vê. As cadeiras se voltam, e se voltam em silêncio; as Casas do seu pacto descobrem, certa manhã, que a querela do inverno passado foi resolvida em favor de alguém, e ninguém tem certeza de quem. Todo fio leva a uma cadeira numa sala que não existe."),
         ("The Hall calls you the Hidden Hand, which is neither compliment nor threat, only a job description: accurate and unseen. The lamp on the arm of the chair burns very small, remembering for you that you took what you needed in the dark. It does not say enough; you say it to yourself, and nobody hears.",
          "O Salão o chama de Mão Oculta, o que não é elogio nem ameaça, só descrição de cargo: exatidão sem ser visto. O lampião no braço da cadeira queima bem pequeno, lembrando por você que você tomou o que precisava no escuro. Ele não diz basta; você o diz para si, e ninguém ouve."))
epilogue('w_end_concord', ['needs:flag:vault_reign', 'needs:flag:story_epithet_concord'], 'The Concord', 'A Concórdia',
         ("You sit, the chairs turn, and each Elder still awake takes the arm of theirs like a stranger's arm on a stair. In a morning the colour of bread, the Houses of your pact send no heralds, they send soup. It is the strangest thing the Compact has ever done, in all thirteen houses at once.",
          "Você se senta, as cadeiras se voltam, e cada Ancião desperto toma o braço da sua como o de um estranho numa escada. Numa manhã cor de pão, as Casas do seu pacto não mandam arautos, mandam sopa. É a coisa mais estranha que o Pacto já fez, nas treze casas ao mesmo tempo."),
         ("The Hall calls you the Concord, and the lamp on the arm of the chair is steady and, for the first time since that night, not alone. Somewhere on the Mere road a woman with square hands laughs at noon and says one word to the sky. You hear it: the word you gave the thirteen, which she is only repeating.",
          "O Salão o chama de Concórdia, e o lampião no braço da cadeira arde firme e, pela primeira vez desde aquela noite, não está só. Na estrada do Lago uma mulher de mãos quadradas ri ao meio-dia e diz uma palavra ao céu. Você a ouve: é a palavra que deu aos treze, e ela só a repete."))
epilogue('w_end_release', ['needs:flag:vault_release'], 'The Unbound Night', 'A Noite Solta',
         ("You leave the chair empty, and the Compact comes undone like a coat with one thread pulled, in a morning the colour of a held breath. In every house of your pact somebody wakes with a hand on a weapon and then, the part the stories leave out, cries. It is the first time they remember.",
          "Você deixa a cadeira vazia, e o Pacto se desfaz como um casaco de que se puxou um fio, numa manhã cor de fôlego contido. Em cada casa do seu pacto alguém acorda com a mão numa arma e depois, a parte que as histórias omitem, chora. É a primeira vez que lembram."),
         ("The Hall calls you the Unbound, neither praise nor blame, only a date. The lamp on the arm of the chair is out, still warm in your hands, and says nothing, which is a kind of mercy. Somewhere an empty ferry crosses a river at noon, and everyone on the bank hears the oar.",
          "O Salão dá a você o nome de Liberdade, nem elogio nem culpa, só uma data. O lampião no braço da cadeira está apagado, ainda morno nas suas mãos, e não diz nada, o que é uma espécie de misericórdia. Uma balsa vazia cruza um rio ao meio-dia, e todos na margem ouvem o remo."))
epilogue('w_end_mend', ['needs:flag:vault_mend'], 'The Long Sleep', 'O Longo Sono',
         ("You cover the chair, thirteen old people turn over in their beds, and morning comes up the colour of a clean sheet. The Houses wake to Elders who do not call, do not die and need nothing. It is a very quiet peace, bought as the Compact always bought it, with somebody else's quiet.",
          "Você cobre a cadeira, treze velhos se viram na cama, e a manhã nasce cor de lençol limpo. As Casas acordam com Anciões que não chamam, não morrem e de nada precisam. É uma paz muito quieta, comprada como o Pacto sempre comprou: com o silêncio de outro alguém."),
         ("The Hall calls you the Warden: the lamp on the arm of the chair is turned down to a blue seed, to smoulder as long as someone remembers to trim it. You have taken the job, and somewhere a ferry-keeper's widow who walked into noon laughing is relieved. She would have said enough; you said it for her.",
          "O Salão dá a você a Guarda: o lampião no braço da cadeira baixa a uma semente azul, que arderá enquanto alguém se lembrar de aparar o pavio. Você aceitou o trabalho, e em algum lugar uma viúva de guarda de balsa que saiu rindo para o meio-dia está aliviada. Ela teria dito basta; você o disse por ela."))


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


_gate('w_vow_vampire', 'later', ('Who else has asked you to ask again?', 'Quem mais pediu para você perguntar depois?'),
      'answer', 'level>=20', ('[Blood Level 20] you have not lived enough of it', '[Nível de Sangue 20] ainda falta viver mais disso'),
      reply=('More than I can count, and fewer than came back. Come back.', 'Mais gente do que sei contar, e menos gente voltou. Volte.'),
      leave=('[Leave.]', '[Sair.]'))
_gate('w_vow_werewolf', 'later', ('What did the last heir swear, from this spot?', 'O que o último herdeiro jurou, deste lugar?'),
      'answer', 'level>=20', ('[Blood Level 20] you have not lived enough of it', '[Nível de Sangue 20] ainda falta viver mais disso'),
      reply=('To remember. There is a list in a den somewhere that stops halfway down a page.', 'Lembrar. Há uma lista em alguma toca que para no meio da página.'),
      leave=('[Leave.]', '[Sair.]'))
_gate('w_vow_hunter', 'later', ('Does the Hall keep what I do not swear?', 'O Salão guarda o que eu não juro?'),
      'answer', 'level>=20', ('[Blood Level 20] you have not lived enough of it', '[Nível de Sangue 20] ainda falta viver mais disso'),
      reply=("It keeps what you do. The swearing is for your own benefit, and the sergeant's.", 'Guarda o que você faz. O juramento é para o seu próprio bem, e o do sargento.'),
      leave=('[Leave.]', '[Sair.]'))
_gate('w_pane_1', 'start', ('[Steady the glass and count the chairs.]', '[Firmar o vidro e contar as cadeiras.]'),
      'see', 'level>=14', ('[Blood Level 14] you have not lived enough of it', '[Nível de Sangue 14] ainda falta viver mais disso'))
_gate('w_pane_2', 'start', ('[Hold both panes to the lantern, edge to edge.]', '[Erguer os dois vidros à lanterna, borda com borda.]'),
      'see', 'level>=20', ('[Blood Level 20] you have not lived enough of it', '[Nível de Sangue 20] ainda falta viver mais disso'))
_gate('w_pane_3', 'start', ('[Line up the three panes and follow the door.]', '[Alinhar os três vidros e seguir a porta.]'),
      'see', 'level>=26', ('[Blood Level 26] you have not lived enough of it', '[Nível de Sangue 26] ainda falta viver mais disso'))
_gate('w_hallam_1', 'start', ('Lock the door first. Then look.', 'Tranque a porta primeiro. Depois olhe.'),
      'see', 'conscience<=-1', ('[Conscience] he has heard nothing that says to trust you', '[Consciência] ele não ouviu nada que recomende você'), do=['flag:w_hallam_met'])
_gate('w_hallam_2', 'start', ('[Read it from your own notes.] Isbet Corrow.', '[Ler nas suas anotações.] Isbet Corrow.'),
      'c2', 'item:minecraft:paper*1', ('[Paper] you took no notes to check against', '[Papel] você não anotou nada para conferir'))
_gate('w_hallam_3', 'start', ('I have carried heavier lights than that. Hand it over.', 'Já carreguei luzes mais pesadas que essa. Passe para cá.'),
      'take', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'), do=['flag:w_lamp_given'], weight='major')
_gate('w_hallam_4', 'start', ('Read it aloud. I have nothing in there to hide.', 'Leia em voz alta. Não há nada aí que eu esconda.'),
      'lit', 'conscience<=-2', ('[Conscience] you are not yet at ease with what it saw', '[Consciência] você ainda não está em paz com o que ela viu'), do=['flag:w_lamp_lit'])
_gate('w_trial_over', 'start', ('Turn the glass over so the names face down, and light the wick.', 'Virar o vidro com os nomes para baixo e acender o pavio.'),
      'enough', 'conscience<=-2', ('[Conscience] the roll still looks like leads to you', '[Consciência] o rol ainda lhe parece uma lista de pistas'), do=['flag:w_enough_over', 'flag:w_shard_over', 'conscience:-2'], weight='major')
_gate('w_trial_limiar', 'start', ('Howl the leaving song, and open your hand.', 'Uivar a canção da partida e abrir a mão.'),
      'enough', 'line:moonhowl', ('[Moonhowl Pack] only the Hounds know how to let a voice go', '[Matilha Moonhowl] só os Cães sabem deixar uma voz partir'), do=['flag:w_enough_limiar', 'flag:w_shard_limiar', 'conscience:-2'], weight='major')
_gate('w_trial_gehena', 'start', ('Leave her an apple beside the cup, and drink nothing.', 'Deixar uma maçã ao lado da taça e não beber nada.'),
      'enough', 'item:minecraft:golden_apple*1', ('[Golden apple] you have nothing sweet to offer back', '[Maçã dourada] você não tem nada doce para devolver'), do=['take:minecraft:golden_apple*1', 'flag:w_enough_gehena', 'flag:w_shard_gehena', 'conscience:-2'], weight='major')
_gate('w_testimony_b', 'start', ('I have gone through darker doors unnamed. Open it.', 'Já passei sem nome por portas mais escuras. Abra.'),
      'go', 'level>=40', ('[Blood Level 40] you have not lived enough of it', '[Nível de Sangue 40] ainda falta viver mais disso'), do=['flag:w_testimony_heard'])
_gate('w_end_tyrant', 'start', ('Does anyone here still dare to disagree with me?', 'Alguém aqui ainda ousa discordar de mim?'),
      'ask', 'level>=60', ('[Blood Level 60] you have not lived enough of it', '[Nível de Sangue 60] ainda falta viver mais disso'),
      reply=('One lamp, which gutters when you speak. You may have it trimmed, or you may listen to it.', 'Uma lamparina, que treme quando você fala. Pode mandar apará-la, ou pode escutar.'))
_gate('w_end_hidden', 'start', ('Does anyone know it was me?', 'Alguém sabe que fui eu?'),
      'ask', 'level>=60', ('[Blood Level 60] you have not lived enough of it', '[Nível de Sangue 60] ainda falta viver mais disso'),
      reply=('A woman who kept a lamp, and she is past telling. Otherwise the secret is perfectly safe, which is not the same as company.', 'Uma mulher que guardava uma lamparina, e ela já não pode contar. No mais o segredo está a salvo, o que não é o mesmo que companhia.'))
_gate('w_end_concord', 'start', ('Which of them took the arm last?', 'Quem foi o último a segurar o braço da cadeira?'),
      'ask', 'level>=60', ('[Blood Level 60] you have not lived enough of it', '[Nível de Sangue 60] ainda falta viver mais disso'),
      reply=('The one you would expect, and it held on longest. The Hall declines to name names on a good morning.', 'Quem você imagina, e foi quem segurou por mais tempo. O Salão prefere não citar nomes numa manhã boa.'))
_gate('w_end_release', 'start', ('Will any of them miss it?', 'Alguém vai sentir falta?'),
      'ask', 'level>=60', ('[Blood Level 60] you have not lived enough of it', '[Nível de Sangue 60] ainda falta viver mais disso'),
      reply=('Somebody is already setting thirteen cups out of habit, and putting twelve back.', 'Alguém já está pondo treze xícaras por costume, e guardando doze.'))
_gate('w_end_mend', 'start', ('Who trims the lamp when I am gone?', 'Quem apara a lamparina quando eu me for?'),
      'ask', 'level>=60', ('[Blood Level 60] you have not lived enough of it', '[Nível de Sangue 60] ainda falta viver mais disso'),
      reply=('Whoever you tell. Tell someone kind, and tell them where the scissors are.', 'Quem você avisar. Avise alguém gentil, e diga onde fica a tesoura.'))
