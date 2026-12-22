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
        start=("The Echo of your Elder keeps its distance, as a host does when the guest has not yet sat. \"You have an heir's name now, and an heir's debts. Nobody has told you the size of them. Go to your House: Lucan Ravenscar keeps a forge in the nearest Vesper town, and he will teach you the Quiet Rule before the Hunger teaches you its own. First, tell me how you mean to carry what you take.\"",
               "O Eco do seu Ancião mantém distância, como um anfitrião quando o hóspede ainda não se sentou. \"Você tem agora o nome de um herdeiro, e as dívidas de um herdeiro. Ninguém lhe disse o tamanho delas. Vá à sua Casa: Lucan Ravenscar mantém uma forja na cidade vesper mais próxima, e ele lhe ensinará a Regra Quieta antes que a Fome lhe ensine a dela. Primeiro, diga como pretende carregar o que tomar.\""),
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
        start=("The Echo of your Elder waits at the edge of the lantern light, the way a wolf waits at the edge of a fire. \"You have an heir's name now, and an heir's debts. Nobody has told you the size of them. Go to your Pack: Sigrun Redmaw keeps a forge in the nearest Frostfang hold, and she will teach you the Law of the Hunt before the Moon teaches you its own. First, tell me how you mean to carry what you do under it.\"",
               "O Eco do seu Ancião espera na borda da luz do lampião, como um lobo espera na borda de uma fogueira. \"Você tem agora o nome de um herdeiro, e as dívidas de um herdeiro. Ninguém lhe disse o tamanho delas. Vá à sua Matilha: Sigrun Boca-Rubra mantém uma forja no forte frostfang mais próximo, e ela lhe ensinará a Lei da Caça antes que a Lua lhe ensine a dela. Primeiro, diga como pretende carregar o que fizer sob ela.\""),
        remember=("Then the pack will call you slow, and the dead will call you kind. Both are true. Keep going.",
                  "Então a matilha vai chamá-lo de lento, e os mortos vão chamá-lo de gentil. As duas coisas são verdade. Siga em frente."),
        endure=("Endurance is a fine word for a thing that has not yet been tested. The moon is patient. It has all the time you do not.",
                "Suportar é uma boa palavra para algo que ainda não foi posto à prova. A lua é paciente. Tem todo o tempo que você não tem."),
        forget=("Many have tried it. The pack will help you, and call it mercy, and be right for a season.",
                "Muitos tentaram. A matilha vai ajudá-lo, e chamar isso de misericórdia, e acertar por uma estação."),
        names=("I will keep a count of everything I take.", "Vou manter a conta de tudo o que eu tomar."),
        bear=("I will bear it and ask nothing.", "Vou suportar e não pedir nada."),
        blind=("I will not look back at the kill.", "Não vou olhar para trás, para a presa."),
        later=("Ask me again after the first full moon.", "Pergunte de novo depois da primeira lua cheia.")),
    'hunter': dict(
        start=("The Echo of your Elder stands very straight, as if somebody had told it a sergeant was coming. \"You have an heir's name now, and an heir's debts. Nobody has told you the size of them. Go to your Order: Sergeant Edric Marsh keeps a forge in the nearest Dawn town, and he will teach you the Silver Rule before the Zeal teaches you its own. First, tell me how you mean to carry what you burn.\"",
               "O Eco do seu Ancião está muito ereto, como se lhe tivessem avisado que um sargento vinha. \"Você tem agora o nome de um herdeiro, e as dívidas de um herdeiro. Ninguém lhe disse o tamanho delas. Vá à sua Ordem: o Sargento Edric Marsh mantém uma forja na cidade da Aurora mais próxima, e ele lhe ensinará a Regra de Prata antes que o Zelo lhe ensine a dele. Primeiro, diga como pretende carregar o que queimar.\""),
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
                   "Então vá e se alimente, ou cace, ou queime, e volte mais sábio ou mais cansado. O Salão não mantém agenda.", end=True),
    }, tags=HALL + ['arc:1', 'thread:first_light', 'needs:pact:' + pact, 'needs:flag:story_sworn']))

# ---------------------------------------------------------------------------------------------------------- the Panes
PANE = {
    1: dict(
        start=("The Tessera is cold, and heavier than glass should be. Held to the lantern of the Hall it is not clear: inside it a room stands very small and very far, with thirteen chairs round a wall, and in the near foreground a woman's hand holding a lamp. The lamp is lit. It is lit for somebody who has not yet come in.",
               "A Tessera é fria, e mais pesada do que vidro deveria ser. Erguida contra o lampião do Salão não é límpida: dentro dela há uma sala muito pequena e muito longe, com treze cadeiras ao redor da parede, e em primeiro plano a mão de uma mulher segurando uma lamparina. A lamparina está acesa. Está acesa para alguém que ainda não entrou."),
        see=("The hand is not an Elder's. It is square, a worker's, with a rope-burn across the base of the thumb. Whoever she is, she has held that lamp a very long time without once setting it down. The glass is not showing you the Elders. It is showing you who was watching them.",
             "A mão não é de um Ancião. É quadrada, de quem trabalha, com uma queimadura de corda na base do polegar. Seja quem for, segurou essa lamparina por muito tempo sem pousá-la nem uma vez. O vidro não está mostrando os Anciões. Está mostrando quem os observava."),
        slain=("The pane is cracked across the lamp, and the hand flinches when the crack passes it.", "A lâmina está rachada sobre a lamparina, e a mão estremece quando a rachadura passa por ela."),
        stolen=("The pane is dark at the edges, and the hand turns the lamp away, as from a thief in the door.", "A lâmina está escura nas bordas, e a mão vira a lamparina para o outro lado, como diante de um ladrão na porta."),
        given=("The pane is clear, and the hand lifts the lamp a little, as if you had been expected.", "A lâmina está límpida, e a mão ergue um pouco a lamparina, como se você fosse esperado.")),
    2: dict(
        start=("The second Tessera sits beside the first in your hand and they ring, very faintly, like cups on a shelf in a house with a heavy step upstairs. Through it the lamp is closer. The flame is a small, steady, unlovely thing, and it is not feeding on oil.",
               "A segunda Tessera fica junto à primeira na sua mão e as duas tinem, muito de leve, como xícaras numa prateleira de casa onde alguém anda pesado no andar de cima. Através dela a lamparina está mais perto. A chama é uma coisa pequena, firme e feia, e não se alimenta de óleo."),
        see=("What it burns, a little at a time, is the end of each night: a woman's voice, very low, saying names. Not the Elders' names. The names of what they did. Benedetta, who snored. A shepherd's dog. A year of grain. Every sentence is put out as it is spoken, and the flame stands a little taller for it.",
             "O que ela queima, aos poucos, é o fim de cada noite: a voz de uma mulher, muito baixa, dizendo nomes. Não os nomes dos Anciões. Os nomes do que eles fizeram. Benedetta, que roncava. Um cão de pastor. Um ano de grão. Cada frase é apagada ao ser dita, e a chama fica um pouco mais alta por isso."),
        slain=("Your Tessera was broken from its keeper. This one shows the same scene with the voice stopped, mid-name.", "A sua Tessera foi arrancada do guardião. Esta mostra a mesma cena com a voz parada, no meio de um nome."),
        stolen=("Your Tessera was taken in the dark. In this one the voice drops lower, as in a house where someone is stealing.", "A sua Tessera foi tomada no escuro. Nesta, a voz desce mais, como numa casa onde alguém rouba."),
        given=("Your Tessera was given. In this one the voice goes on, and seems, for a moment, to say your name.", "A sua Tessera foi dada. Nesta, a voz continua, e parece, por um instante, dizer o seu nome.")),
    3: dict(
        start=("With the third Tessera the three of them make a small row of light along your palm. Through all three the same room is seen at three distances, and in the nearest one the lamp is no longer in the hand. It stands on the floor of the room with its flame low, and the thirteen chairs are all turned toward a door that is not in any plan of the Hall.",
               "Com a terceira Tessera as três fazem uma pequena fila de luz ao longo da sua palma. Por todas elas se vê a mesma sala em três distâncias, e na mais próxima a lamparina já não está na mão. Está no chão da sala com a chama baixa, e as treze cadeiras estão todas voltadas para uma porta que não consta de nenhuma planta do Salão."),
        see=("The door is ajar. Somebody knocked on it, a small, flat, unimportant knock, a child's, and a woman rose from the fourteenth chair to see about it, and in six hundred years nobody in the room has said that she did not come back. They are sitting very straight. They have begun, one by one, to remember things.",
             "A porta está entreaberta. Alguém bateu nela, uma batida pequena, chata, sem importância, de criança, e uma mulher se levantou da décima quarta cadeira para ver, e em seiscentos anos ninguém na sala disse que ela não voltou. Estão sentados muito eretos. Começaram, um a um, a lembrar coisas."),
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
    'see': n("He does not touch it. He tilts his head and reads it by the way it takes the light. This is a lamp pane. A very large lamp, thirteen faces, hand-ground. The ledgers of my family call the cut a Corrow. I think the lamp it came from was never meant to be read through. I think it was meant to be kept lit.",
             "Ele não toca nela. Inclina a cabeça e a lê pela maneira como recebe a luz. É uma lâmina de lampião. Um lampião muito grande, de treze faces, lapidado à mão. Os livros da minha família chamam esse corte de Corrow. Acho que o lampião de onde veio nunca foi feito para se olhar através dele. Acho que foi feito para ficar aceso.", [
        o("Who was a Corrow?", "Quem era uma Corrow?", 'ask', 'flag:w_hallam_asked', 'rumour:lampwright_asks', w='major'),
    ]),
    'ask': n("That is what I would like to know, and I am not allowed to ask in any of the places that would tell me. Three Houses kept registers in the old years: a hospice that lit lamps for the sick, a lady's manor, and a longhouse that keeps its tallies on posts. Read what they kept. Come back and tell me what you have learned. Be exact; a lampwright can tell a close spelling from the true one.",
             "É o que eu queria saber, e não tenho permissão para perguntar em nenhum dos lugares que me diriam. Três casas mantinham registros nos velhos anos: um hospício que acendia lamparinas pelos doentes, um solar de uma dama, e um salão que guarda as contas em postes. Leia o que eles guardaram. Volte e diga o que aprendeu. Seja exato; um lampista distingue uma grafia próxima da verdadeira.", end=True),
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
        text = ("You have been to the registers. I can tell by your boots. Three questions, asked the way a customer asks a price: once, and then I will know. " + qe,
                "Você foi aos registros. Percebo pelas botas. Três perguntas, feitas como um freguês pergunta o preço: uma vez, e depois eu saberei. " + qp) if i == 0 else (qe, qp)
        H2['start' if (path == 'c' and i == 0) else path + str(i + 1)] = n(*text, opts)
H2['c1'] = H2['start']
H2['m1'] = H2['start']
H2.update({
    'true': n("He sets down the oilcan and says nothing for a while. Then he reads off the base of a lamp: Isbet Corrow. Widow of a ferry-keeper on the Mere road. Chosen by lot at the Candlemas fair to hold a lamp of thirteen panes in a room with no windows. You spelled it as the registers have it. Nobody has, in six hundred years. I think that is why the glass has gone quiet in your coat.",
              "Ele pousa a almotolia e fica calado um bom tempo. Depois lê na base de um lampião: Isbet Corrow. Viúva de um guarda de balsa na estrada do Lago. Escolhida por sorteio na feira da Candelária para segurar um lampião de treze lâminas numa sala sem janelas. Você a soletrou como os registros trazem. Ninguém o fez em seiscentos anos. Acho que é por isso que o vidro silenciou no seu casaco.", [
        o("What happened to her?", "O que aconteceu com ela?", 'out', 'flag:w_name_true', w='major'),
    ]),
    'false': n("It is a near thing, and a near thing is the worst kind of wrong, because it is convincing. The registers disagree with you in one place or another. I will not correct you. A lamp lit from the wrong wick burns, but it does not shine on the right face. Carry what you have, and be ready to find it was a thin copy.",
               "Chega perto, e chegar perto é a pior espécie de erro, porque convence. Os registros discordam de você em um ponto ou outro. Não vou corrigi-lo. Um lampião aceso do pavio errado queima, mas não ilumina o rosto certo. Leve o que tem, e esteja pronto para descobrir que era uma cópia fraca.", [
        o("I will carry it.", "Vou levar assim mesmo.", 'out', 'flag:w_name_false', w='major'),
    ]),
    'out': n("Then you are ready for the second part, and it is harder than the first. A name is only what she was called. Come to me once more, when you have the evening for it, and I will tell you where the lamp has to be carried.",
             "Então você está pronto para a segunda parte, e é mais difícil que a primeira. Um nome é só como a chamavam. Volte a mim mais uma vez, quando tiver a noite livre, e direi para onde o lampião precisa ser levado.", end=True),
})
H2 = {k: v for k, v in H2.items() if k not in ('c1', 'm1')}
SCENES.append(S('w_hallam_2', 'hallam', H2,
                tags=ANY + ['char:hallam', 'arc:2', 'thread:pane', 'needs:flag:w_hallam_asked', 'needs:!flag:w_name_true', 'needs:!flag:w_name_false']))

SCENES.append(S('w_hallam_3', 'hallam', {
    'start': n("A lamp is not a lamp until somebody has lit it from a flame that mattered. Hers has been out since the night she left the chair. There are three flames in the world that remember her: one in the world of the day, one in the Limiar where the dead keep lights, one in Gehena where nobody has stopped being hungry. Light the wick from each, in any order, and bring it back.",
               "Um lampião não é lampião até alguém acendê-lo de uma chama que importou. O dela está apagado desde a noite em que saiu da cadeira. Há três chamas no mundo que se lembram dela: uma no mundo do dia, uma no Limiar onde os mortos guardam luzes, uma em Gehena onde ninguém deixou de ter fome. Acenda o pavio em cada uma, em qualquer ordem, e traga de volta.", [
        o("Take the lamp.", "Pegar o lampião.", 'take', 'flag:w_lamp_given', w='major'),
        o("Why me?", "Por que eu?", 'why'),
    ]),
    'why': n("Because you are the only person who has come through my door with a Tessera and not asked me what it was worth. Take it, and mind that every flame will ask you a question, and not in words.",
             "Porque você é a única pessoa que entrou pela minha porta com uma Tessera e não perguntou quanto valia. Pegue, e saiba que cada chama vai lhe fazer uma pergunta, e não em palavras.", [
        o("Take the lamp.", "Pegar o lampião.", 'take', 'flag:w_lamp_given', w='major'),
    ]),
    'take': n("It weighs almost nothing and it is very hard to hold. The first flame is the hospice, where they light a lantern for each who walks out. The second is wherever the Limiar keeps its moths. The third is a cup in Gehena. Do not tell the flames what you are. They are very good at finding out.",
              "Pesa quase nada e é muito difícil de segurar. A primeira chama é o hospício, onde acendem uma lanterna para cada um que sai andando. A segunda é onde o Limiar guarda as suas mariposas. A terceira é um cálice em Gehena. Não diga às chamas o que você é. Elas sabem descobrir muito bem.", end=True),
}, tags=ANY + ['char:hallam', 'arc:3', 'thread:witness_road', 'needs:flag:w_name_true', 'needs:level>=20']))

SCENES.append(S('w_hallam_4', 'hallam', {
    'start': n("You have the look of a person who has been asked three questions and answered each of them with their hands. Give me the lamp. No, let go first. Good.",
               "Você tem a cara de quem respondeu a três perguntas com as próprias mãos. Dê-me o lampião. Não, solte primeiro. Assim.", [
        o("Tell me what it said.", "Diga o que ela disse.", 'lit', 'flag:w_lamp_lit'),
        o("How many of the flames did you see?", "Quantas chamas você viu?", 'count'),
    ]),
    'count': n("I do not see flames. I see what they left in the wick. This one was a short, hard, upright flame: somebody stopped. This one has a little black at the edge: somebody did not. I can tell you which, but only after you tell me what you did.",
               "Não vejo chamas. Vejo o que elas deixaram no pavio. Esta foi uma chama curta, dura, reta: alguém parou. Esta tem um pouco de preto na borda: alguém não parou. Posso dizer qual, mas só depois de você contar o que fez.", [
        o("Tell me what it said.", "Diga o que ela disse.", 'lit', 'flag:w_lamp_lit'),
    ]),
    'lit': n("It is lit. It will shine on exactly one face, and I am told that face is in a room you will have to pay for. The Hall will answer when your Corona is whole. I do not know what she will say. I know that the lamp, for the first time since the night she left, is not afraid to be seen.",
             "Está acesa. Vai iluminar exatamente um rosto, e me dizem que esse rosto está numa sala que você terá de pagar para entrar. O Salão responderá quando a sua Corona estiver inteira. Não sei o que ela dirá. Sei que o lampião, pela primeira vez desde a noite em que ela saiu, não tem medo de ser visto.", end=True),
}, tags=ANY + ['char:hallam', 'arc:4', 'thread:witness_road', 'needs:flag:w_shard_over', 'needs:flag:w_shard_limiar', 'needs:flag:w_shard_gehena']))

# ---------------------------------------------------------------------------------------------------------- the three trials of enough
SCENES.append(S('w_trial_over', 'narrator', {
    'start': n("The Lantern Hospice keeps a lantern lit for each patient who has walked out of it alive. There are forty-one on the long wall, and a roll under glass that names them, with the day each one left. The sister at the desk has gone to get a fresh wick. You are alone with the roll, and a feeling that it has been placed very carefully at the height of your hand.",
               "O Hospício da Lanterna mantém uma lanterna acesa por cada paciente que saiu vivo. Há quarenta e uma na parede comprida, e um rol sob vidro que os nomeia, com o dia em que cada um saiu. A irmã da recepção foi buscar um pavio novo. Você está sozinho com o rol, e com a sensação de que ele foi posto com muito cuidado na altura da sua mão.", [
        o("Light the lamp from the nearest lantern.", "Acender o lampião na lanterna mais próxima.", 'light'),
        o("Take the roll. Forty-one names are forty-one leads.", "Levar o rol. Quarenta e um nomes são quarenta e uma pistas.", 'excess', 'flag:w_excess_over', 'flag:w_shard_over', 'conscience:+2', w='major'),
        o("Leave the roll alone. Light the wick, and go.", "Deixar o rol onde está. Acender o pavio, e ir embora.", 'enough', 'flag:w_enough_over', 'flag:w_shard_over', 'conscience:-2', w='major'),
    ], who='narrator'),
    'light': n("The flame takes. It is warm for a moment and then it asks, in no voice, whether this is all you came for. The roll lies under its glass. It does not look like a trap. It looks like a very good idea.",
               "A chama pega. Fica quente por um instante e então pergunta, sem voz, se foi só isso que você veio buscar. O rol está sob o vidro. Não parece uma armadilha. Parece uma ótima ideia.", [
        o("Take the roll.", "Levar o rol.", 'excess', 'flag:w_excess_over', 'flag:w_shard_over', 'conscience:+2', w='major'),
        o("Leave it. That is enough.", "Deixá-lo. Isso basta.", 'enough', 'flag:w_enough_over', 'flag:w_shard_over', 'conscience:-2', w='major'),
    ], who='narrator'),
    'excess': n("It is a short roll and a long list of people who will be found. You have a great deal now. The lamp, in your other hand, burns very steadily, and for the first time you are aware it is somebody else's.",
                "É um rol curto e uma longa lista de gente que será encontrada. Agora você tem muito. O lampião, na outra mão, queima com muita firmeza, e pela primeira vez você percebe que é de outra pessoa.", end=True, who='narrator'),
    'enough': n("The sister comes back with the wick and finds you at the door. She looks at the lantern in your hand, then at the roll under its glass, then at you, and she does not say anything, and she presses a ginger biscuit into your palm as if it were a receipt.",
                "A irmã volta com o pavio e encontra você na porta. Olha para a lanterna na sua mão, depois para o rol sob o vidro, depois para você, e não diz nada, e põe um biscoito de gengibre na sua palma como se fosse um recibo.", end=True, who='narrator'),
}, tags=['kind:story', 'trigger:story', 'wired:story', 'where:site:lantern_hospice', 'arc:1', 'thread:witness_road', 'needs:flag:w_lamp_given', 'needs:!flag:w_shard_over']))

SCENES.append(S('w_trial_limiar', 'narrator', {
    'start': n("A moth sits on your lamp and will not leave. It is a grey one, not a lovely thing, with a small wolf's ear of a mark on each wing. It is a good deal larger than moths ought to be. When you hold the lamp near, it trembles in the way of something that has been listening for its own name and has not heard it said right.",
               "Uma mariposa pousou no seu lampião e não sai. É cinzenta, nada bela, com uma marca de orelha de lobo em cada asa. É bem maior do que mariposas deveriam ser. Quando você aproxima o lampião, ela estremece como algo que escutou o próprio nome e não o ouviu dito direito.", [
        o("Give her your lamp's flame, and open your hand.", "Dar-lhe a chama do lampião e abrir a mão.", 'enough', 'flag:w_enough_limiar', 'flag:w_shard_limiar', 'conscience:-2', w='major'),
        o("Shut her in the lantern. A light that knows a wolf's name is worth having.", "Prendê-la na lanterna. Uma luz que sabe o nome de um lobo vale a pena.", 'excess', 'flag:w_excess_limiar', 'flag:w_shard_limiar', 'conscience:+2', w='major'),
        o("Ask Marigold's moths what she is.", "Perguntar às mariposas de Marigold o que ela é.", 'ask'),
    ], who='narrator'),
    'ask': n("The other moths turn their faces away, all at once, with great delicacy. One of them lands on your wrist and spells, in the damp of its small feet, a word. It is a cub's name. The name of one the moon took before the pack had finished counting it.",
             "As outras mariposas viram o rosto, todas ao mesmo tempo, com grande delicadeza. Uma pousa no seu pulso e escreve, na umidade dos pezinhos, uma palavra. É o nome de um filhote. O nome de um que a lua levou antes que a matilha terminasse de contá-lo.", [
        o("Give her your lamp's flame, and open your hand.", "Dar-lhe a chama do lampião e abrir a mão.", 'enough', 'flag:w_enough_limiar', 'flag:w_shard_limiar', 'conscience:-2', w='major'),
        o("Shut her in the lantern.", "Prendê-la na lanterna.", 'excess', 'flag:w_excess_limiar', 'flag:w_shard_limiar', 'conscience:+2', w='major'),
    ], who='narrator'),
    'enough': n("She goes up like ash that remembers being a flame, and the lamp takes the light she leaves. Behind you, in the dark of the trees, a voice says one syllable in a low, satisfied key, as of a mother turning over in bed.",
                "Ela sobe como cinza que se lembra de ter sido chama, e o lampião toma a luz que ela deixa. Atrás de você, no escuro das árvores, uma voz diz uma sílaba num tom baixo, satisfeito, como de uma mãe virando na cama.", end=True, who='narrator'),
    'excess': n("She beats once against the glass, and then lies down, which is worse. The lamp is brighter. A long way off, a pack that had begun to let go of a name stops howling, and starts again from the beginning.",
                "Ela bate uma vez no vidro, e depois se deita, o que é pior. O lampião está mais claro. Muito longe, uma matilha que começava a largar um nome para de uivar, e recomeça do início.", end=True, who='narrator'),
}, tags=['kind:story', 'trigger:story', 'wired:story', 'where:realm:limiar', 'arc:1', 'thread:witness_road', 'needs:flag:w_lamp_given', 'needs:!flag:w_shard_limiar', 'needs:level>=20']))

SCENES.append(S('w_trial_gehena', 'tansy', {
    'start': n("A page in thorn-green livery sets a cup in front of you at the edge of the Cradle's road, and does not look at it. Tansy, I am called. This is from a donor who asked to be here. She is awake, and she signed, and she will not be sorry. I count the petals while you drink. There is a great deal in the cup. It is a good deal more than a person ought to take at once.",
               "Um pajem de libré verde-espinho põe um cálice diante de você na beira da estrada do Berço, e não olha para ele. Tansy, é como me chamam. Isto é de uma doadora que pediu para estar aqui. Está acordada, e assinou, e não vai se arrepender. Eu conto as pétalas enquanto você bebe. Há muito no cálice. É bem mais do que alguém deveria tomar de uma vez.", [
        o("Take what the cup was filled for, and set it down.", "Tomar o que o cálice foi enchido para dar, e pousá-lo.", 'enough', 'flag:w_enough_gehena', 'flag:w_shard_gehena', 'conscience:-2', w='major'),
        o("Drain it. She signed.", "Esvaziá-lo. Ela assinou.", 'excess', 'flag:w_excess_gehena', 'flag:w_shard_gehena', 'conscience:+2', w='major'),
        o("Hold the lamp over the cup.", "Segurar o lampião sobre o cálice.", 'lamp'),
    ], who='tansy'),
    'lamp': n("The lamp takes the red in the cup and holds it, and for an instant you see through the red the shape of a girl standing on a stair, counting something on her fingers, and she is saying, very clearly, one word. You cannot hear it. You can see her lips make it. They close at the end of it, as on a sweet.",
              "O lampião toma o vermelho do cálice e o segura, e por um instante você vê através do vermelho a figura de uma moça numa escada, contando algo nos dedos, e ela diz, com toda clareza, uma palavra. Você não ouve. Vê os lábios dela formarem a palavra. Fecham-se no fim dela, como sobre um doce.", [
        o("Take what the cup was filled for, and set it down.", "Tomar o que o cálice foi enchido para dar, e pousá-lo.", 'enough', 'flag:w_enough_gehena', 'flag:w_shard_gehena', 'conscience:-2', 'flag:w_word_known', w='major'),
        o("Drain it.", "Esvaziá-lo.", 'excess', 'flag:w_excess_gehena', 'flag:w_shard_gehena', 'conscience:+2', w='major'),
    ], who='tansy'),
    'enough': n("Tansy takes the cup with both hands and looks into it for the first time. Most do not stop, my lady. It is a very small thing to stop. I will tell her that you did. She counts a fallen petal on her fingers, and starts again at one.",
                "Tansy pega o cálice com as duas mãos e olha dentro dele pela primeira vez. A maioria não para, minha senhora. É uma coisa muito pequena, parar. Vou dizer a ela que você parou. Conta uma pétala caída nos dedos, e recomeça do um.", end=True, who='tansy'),
    'excess': n("Tansy does not look at you. She counts the petals that fell while you drank, aloud, all of them, to the last one, and when the number is not finished she goes on. Somewhere behind the hedge somebody who signed turns a page and does not read it.",
                "Tansy não olha para você. Conta as pétalas que caíram enquanto você bebia, em voz alta, todas, até a última, e quando o número não termina ela continua. Em algum lugar atrás da cerca alguém que assinou vira uma página e não a lê.", end=True, who='tansy'),
}, tags=['kind:story', 'trigger:story', 'wired:story', 'where:realm:gehena', 'arc:1', 'thread:witness_road', 'needs:flag:w_lamp_given', 'needs:!flag:w_shard_gehena', 'needs:level>=55']))

# ---------------------------------------------------------------------------------------------------------- the Testimony of the Fourteenth
SCENES.append(S('w_testimony_a', 'isbet', {
    'start': n("The Corona answers before you reach the crossing. It is not a voice. It is the cracked ring of light over the Hall drawing in a breath through a hundred gaps. \"Isbet Corrow,\" you say, and the ring goes very still. \"Nobody has said it right in six hundred years. Sit down. You will want to sit down. I was a ferry-keeper's widow and I had the best feet on the Mere road, and I still sat down for this.\"",
               "A Corona responde antes que você chegue ao cruzamento. Não é uma voz. É o anel rachado de luz sobre o Salão puxando o ar por cem frestas. \"Isbet Corrow\", você diz, e o anel fica muito quieto. \"Ninguém disse direito em seiscentos anos. Sente-se. Você vai querer se sentar. Eu era viúva de um guarda de balsa e tinha os melhores pés da estrada do Lago, e mesmo assim me sentei para isto.\"", [
        o("What did they ask you to do?", "O que lhe pediram que fizesse?", 'asked'),
        o("Why did you leave the chair?", "Por que você deixou a cadeira?", 'why'),
        o("What is the word?", "Qual é a palavra?", 'word', if_=['flag:w_word_known'], show=("[The word] you saw her lips make it in Gehena", "[A palavra] você viu os lábios dela formá-la em Gehena")),
    ], who='isbet'),
    'asked': n("To remember. That was the whole office, and they put it very nicely. Thirteen people who had done terrible things, and meant to go on, and could not do both with the memory in. So each night they came and put the day down in front of me, and I remembered it, so they would not have to. I was good at it. I had a head for sums.",
               "Lembrar. Esse era o ofício inteiro, e o disseram muito bem. Treze pessoas que tinham feito coisas terríveis, e queriam continuar, e não podiam fazer as duas coisas com a memória dentro. Então a cada noite vinham e punham o dia diante de mim, e eu lembrava, para que eles não precisassem. Eu era boa nisso. Tinha cabeça para contas.", [
        o("And the curses?", "E as maldições?", 'curses'),
        o("Why did you leave the chair?", "Por que você deixou a cadeira?", 'why'),
    ], who='isbet'),
    'curses': n("They are not curses. They are three ways of not being able to say enough. Hunger, the moon, zeal. A person who cannot say it will go on until there is nothing left to go on to. The Compact never bound them. It lent them to me, a night at a time, and I said it for them. Once a night, at the end. Enough.",
                "Não são maldições. São três maneiras de não conseguir dizer basta. Fome, lua, zelo. Quem não consegue dizê-lo vai até não haver mais nada para onde ir. O Pacto nunca as prendeu. Emprestou-as a mim, uma noite de cada vez, e eu disse por eles. Uma vez por noite, no fim. Basta.", [
        o("Why did you leave the chair?", "Por que você deixou a cadeira?", 'why'),
    ], who='isbet'),
    'word': n("You say it. The Corona does not flinch. It leans, very gently, the way one leans to hear a child say something in a language only the two of you have. \"Good,\" she says. \"That is the word. It is not a spell. It is a thing a person can say if she has been taught it by somebody who loved her. Nobody has taught the thirteen. That was my mistake. I was too good at it.\"",
             "Você a diz. A Corona não se assusta. Inclina-se, com muita suavidade, como quem se inclina para ouvir uma criança dizer algo numa língua que só os dois conhecem. \"Bom\", ela diz. \"Essa é a palavra. Não é um feitiço. É algo que alguém pode dizer se foi ensinada por alguém que a amava. Ninguém ensinou os treze. Esse foi o meu erro. Eu era boa demais.\"", [
        o("Why did you leave the chair?", "Por que você deixou a cadeira?", 'why'),
    ], who='isbet'),
    'why': n("There was a knock at the mortal door, the one door in the Hall that opens only from outside. A small knock. A child, lost or selling matches, I never learned. Nobody in the room had cried in six hundred years, and the child was crying, and I got up. I meant to be a minute. I looked at the street, and it was noon, and I laughed, and I called one word back over my shoulder. I never went home. I only went out.",
             "Houve uma batida na porta mortal. Há uma porta no Salão que só abre por fora. Foi uma batida pequena. Uma criança, vendendo fósforos ou perdida, nunca soube. Ninguém na sala chorava havia seiscentos anos, e a criança chorava, e eu me levantei. Pretendia demorar um minuto. Olhei para a rua, e era meio-dia, e eu ri. Gritei uma palavra por cima do ombro. No fim, não voltei para casa. Só saí.", [
        o("What do you want me to do?", "O que você quer que eu faça?", 'ask'),
        o("They are remembering now. All thirteen.", "Eles estão lembrando agora. Os treze.", 'now'),
    ], who='isbet'),
    'now': n("Yes. And it is killing some of them, and curing one or two, and making the rest very dangerous. That is the Cracking. It is not a failure of the seal. It is the weight coming back to the shoulders it was lifted from. I was never holding the Compact together. I was holding the thirteen apart from themselves.",
             "Sim. E está matando alguns, curando um ou dois, e deixando o resto muito perigoso. Esse é o Rachar. Não é uma falha do selo. É o peso voltando aos ombros de onde foi tirado. Eu nunca estive mantendo o Pacto inteiro. Estava mantendo os treze afastados deles mesmos.", [
        o("What do you want me to do?", "O que você quer que eu faça?", 'ask'),
    ], who='isbet'),
    'ask': n("I do not want anything. I am dead, and I spent my death looking at the sky. But you have a Corona and a chair behind it, and you are going to have to do something with both. You will do it whether I advise you or not, so I may as well say what I would do. Sit in it. Or let them have it back. Or put out the light. Or teach them. Which?",
             "Eu não quero nada. Estou morta, e passei a morte olhando o céu. Mas você tem uma Corona e uma cadeira atrás dela, e vai ter de fazer algo com as duas. Vai fazê-lo quer eu aconselhe ou não, então posso dizer o que eu faria. Sentar-se nela. Ou devolvê-la a eles. Ou apagar a luz. Ou ensinar. Qual?", [
        o("I will sit in it, and say it for them.", "Vou me sentar nela, e dizer por eles.", 'reign', 'flag:w_stance_reign', 'flag:w_testimony_heard', w='major'),
        o("I will leave it empty. They can remember.", "Vou deixá-la vazia. Eles podem lembrar.", 'release', 'flag:w_stance_release', 'flag:w_testimony_heard', w='major'),
        o("I will put out the light and let them sleep.", "Vou apagar a luz e deixá-los dormir.", 'mend', 'flag:w_stance_mend', 'flag:w_testimony_heard', w='major'),
        o("I will teach the thirteen to say it.", "Vou ensinar os treze a dizê-lo.", 'teach', 'flag:w_stance_teach', 'flag:w_testimony_heard', w='major',
          if_=['flag:story_enough_2'], show=("[Enough] you stopped when it mattered, at least twice", "[Basta] você parou quando importava, ao menos duas vezes")),
    ], who='isbet'),
    'reign': n("Then you will be the thing I was, with better manners and a bigger room. Tell them what you saw. It is the only difference I can offer. Go well.",
               "Então você será o que eu fui, com melhores modos e uma sala maior. Conte a eles o que viu. É a única diferença que posso oferecer. Vá bem.", end=True, who='isbet'),
    'release': n("They will not thank you for it. They will not be able to. I would only ask that you stay for the first night. Somebody should be there who knows what it is.",
                 "Eles não vão agradecer. Não vão poder. Peço só que fique a primeira noite. Alguém deveria estar lá que saiba o que é.", end=True, who='isbet'),
    'mend': n("It is a gentle thing to do, and it is not nothing. They will sleep as I never did. I would only ask, when you cover the chair, that you not tuck it in too tight. It has been a long time since anyone sat in it for good reasons.",
              "É uma coisa gentil de fazer, e não é pouca. Vão dormir como eu nunca dormi. Peço só que, ao cobrir a cadeira, não a aperte demais. Faz muito tempo que ninguém se sentou nela por bons motivos.", end=True, who='isbet'),
    'teach': n("Oh. You are the first. I did not think that was a thing one could do. It will take longer than you have. Begin with the one who is most afraid to hear it, and be patient. They will say it badly. That is how I know it is theirs.",
               "Ah. Você é o primeiro. Não achei que fosse algo que se pudesse fazer. Vai demorar mais do que você tem. Comece pelo que mais tem medo de ouvi-lo, e tenha paciência. Eles vão dizê-lo mal. É assim que sei que é deles.", end=True, who='isbet'),
}, tags=HALL + ['char:isbet', 'arc:1', 'thread:door', 'needs:flag:story_corona', 'needs:flag:w_name_true']))

SCENES.append(S('w_testimony_b', 'isbet', {
    'start': n("The Corona answers when you reach the crossing. It does not know what to call you, and so it does not call you anything. \"You have the glass,\" it says, \"and you have not got my name, so I cannot see your face. That is how it works. I will say what a veiled thing may. There was a chair. I sat in it. I remembered, and I stopped. Go in.\"",
               "A Corona responde quando você chega ao cruzamento. Não sabe como chamá-lo, e por isso não o chama de nada. \"Você tem o vidro\", diz, \"e não tem o meu nome, então não consigo ver o seu rosto. É assim que funciona. Direi o que uma coisa velada pode dizer. Havia uma cadeira. Eu me sentei nela. Lembrei, e parei. Entre.\"", [
        o("Who are you?", "Quem é você?", 'who'),
        o("I will go in.", "Vou entrar.", 'go', 'flag:w_testimony_heard'),
    ], who='isbet'),
    'who': n("Somebody a lamp was lit for. I would tell you more, but the name is the key, and you tried the wrong one. It is not your fault. I had a very common name. Come back with the right one and I will tell you about the door.",
             "Alguém para quem um lampião foi aceso. Diria mais, mas o nome é a chave, e você tentou a errada. Não é culpa sua. Eu tinha um nome muito comum. Volte com o certo e lhe contarei da porta.", [
        o("I will go in.", "Vou entrar.", 'go', 'flag:w_testimony_heard'),
    ], who='isbet'),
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
        'book': n("A book of thirteen pages is on the table where there was no table. The first page is your name. It does not say who wrote it. It reads very like the hand of a woman who counts well.",
                  "Um livro de treze páginas está sobre a mesa onde não havia mesa. A primeira página traz o seu nome. Não diz quem o escreveu. Parece muito a letra de uma mulher que conta bem.", end=True, who='narrator'),
        'out': n("The Hall lets you go the way a house lets a guest go: courteously, and with the lamp left on.",
                 "O Salão o deixa ir como uma casa deixa um hóspede ir: com cortesia, e com a luz acesa.", end=True, who='narrator'),
    }, tags=ENDING + ['arc:9'] + needs))


epilogue('w_end_tyrant', ['needs:flag:vault_reign', 'needs:flag:story_epithet_tyrant'], 'The Tyrant', 'O Tirano',
         ("You sit, and the thirteen chairs turn to you, and the first morning of your reign comes up the colour of an old bruise. The Houses of your pact hear that the Judge of the Compact is the one who broke the Seats. They do not call it a monarchy. They call it a fact, and they bring their children indoors early.",
          "Você se senta, e as treze cadeiras se voltam para você, e a primeira manhã do seu reinado nasce da cor de um hematoma velho. As Casas do seu pacto ouvem que o Juiz do Pacto é quem quebrou os Assentos. Não chamam de monarquia. Chamam de fato, e recolhem as crianças cedo."),
         ("The Hall calls you the Tyrant, and does not mean it as an insult, which is the worst of it. You will be obeyed in everything and told nothing. Isbet Corrow's lamp stands on the arm of the chair, lit, and you cannot make it say a word to you. She would have said enough. You do not hear her say it.",
          "O Salão o chama de Tirano, e não é insulto, o que é o pior. Você será obedecido em tudo e não lhe dirão nada. O lampião de Isbet Corrow está no braço da cadeira, aceso, e você não consegue fazê-lo dizer palavra. Ela teria dito basta. Você não a ouve dizer."))
epilogue('w_end_hidden', ['needs:flag:vault_reign', 'needs:flag:story_epithet_hidden'], 'The Hidden Hand', 'A Mão Oculta',
         ("You sit, and nobody sees you do it. The chairs turn, and they turn quietly; the Houses of your pact find, one morning, that the quarrel they had last winter has been settled in somebody's favour, and that nobody is quite sure whose. Every thread leads to a chair in a room that does not exist.",
          "Você se senta, e ninguém vê. As cadeiras se voltam, e se voltam em silêncio; as Casas do seu pacto descobrem, certa manhã, que a querela do inverno passado foi resolvida em favor de alguém, e ninguém tem certeza de quem. Todo fio leva a uma cadeira numa sala que não existe."),
         ("The Hall calls you the Hidden Hand. It is not a compliment, and it is not a threat; it is a job description. You will be accurate and unseen. The lamp on the arm of the chair burns very small, as if somebody had taught it discretion. It remembers, for you, that you took what you needed in the dark. It does not say enough. It does not need to; you say it, to yourself, and nobody hears.",
          "O Salão o chama de Mão Oculta. Não é elogio, e não é ameaça; é descrição de cargo. Você será exato e invisível. O lampião no braço da cadeira queima bem pequeno, como se alguém lhe tivesse ensinado discrição. Lembra, por você, que você tomou o que precisava no escuro. Não diz basta. Não precisa; você o diz, para si, e ninguém ouve."))
epilogue('w_end_concord', ['needs:flag:vault_reign', 'needs:flag:story_epithet_concord'], 'The Concord', 'A Concórdia',
         ("You sit, and the chairs turn, and each Elder who is still awake takes the arm of theirs as one takes the arm of a stranger on a stair. The morning is the colour of bread. The Houses of your pact send no heralds. They send soup. It is the strangest thing the Compact has ever done, and it is done in all thirteen houses at once.",
          "Você se senta, e as cadeiras se voltam, e cada Ancião que ainda está desperto toma o braço da sua como se toma o braço de um estranho numa escada. A manhã é da cor do pão. As Casas do seu pacto não mandam arautos. Mandam sopa. É a coisa mais estranha que o Pacto já fez, e é feita nas treze casas ao mesmo tempo."),
         ("The Hall calls you the Concord. The lamp on the arm of the chair is lit, steady, and, for the first time since the night she left, it is not alone. Somewhere in the Mere road a woman with square hands laughs at nothing, at noon, and says one word to the sky. You hear it. It is the word you gave to the thirteen, and she is only repeating it.",
          "O Salão o chama de Concórdia. O lampião no braço da cadeira está aceso, firme, e, pela primeira vez desde a noite em que ela saiu, não está só. Em algum ponto da estrada do Lago uma mulher de mãos quadradas ri à toa, ao meio-dia, e diz uma palavra ao céu. Você a ouve. É a palavra que você deu aos treze, e ela só a repete."))
epilogue('w_end_release', ['needs:flag:vault_release'], 'The Unbound Night', 'A Noite Solta',
         ("You leave the chair empty, and the Compact comes undone like a coat with one thread pulled. The first morning is the colour of a held breath. In every house of your pact somebody wakes with their hand on a weapon, and then, and this is the part the stories leave out, they cry. It is the first time they remember.",
          "Você deixa a cadeira vazia, e o Pacto se desfaz como um casaco de que se puxou um fio. A primeira manhã tem a cor de um fôlego contido. Em cada casa do seu pacto alguém acorda com a mão numa arma, e depois, e esta é a parte que as histórias omitem, chora. É a primeira vez que lembram."),
         ("The Hall calls you the Unbound. It is neither praise nor blame; it is a date. The lamp on the arm of the chair is out. You hold it, still warm, and it does not say enough; it says nothing, which is a kind of mercy. Somewhere a ferry crosses a river at noon with nobody in it, and everyone on the bank hears the oar.",
          "O Salão o chama de Solto. Não é elogio nem culpa; é uma data. O lampião no braço da cadeira está apagado. Você o segura, ainda morno, e ele não diz basta; não diz nada, o que é uma espécie de misericórdia. Em algum lugar uma balsa cruza um rio ao meio-dia sem ninguém dentro, e todos na margem ouvem o remo."))
epilogue('w_end_mend', ['needs:flag:vault_mend'], 'The Long Sleep', 'O Longo Sono',
         ("You cover the chair, and thirteen old people turn over in their beds. The morning comes up the colour of a clean sheet. The Houses wake to a world in which their Elders do not call, and do not die, and do not need anything. It is a very quiet peace. It is bought with the thing the Compact has always bought peace with, which is somebody else's quiet.",
          "Você cobre a cadeira, e treze velhos viram na cama. A manhã nasce da cor de um lençol limpo. As Casas acordam num mundo em que os Anciões não chamam, não morrem, e não precisam de nada. É uma paz muito quieta. É comprada com o que o Pacto sempre comprou paz, que é o silêncio de outro alguém."),
         ("The Hall calls you the Warden. The lamp on the arm of the chair is turned down to a blue seed, not out, and you are told it will smoulder there for as long as someone remembers to trim it. It is a job, and you have taken it, and a ferry-keeper's widow who walked into noon laughing is, somewhere, relieved. She would have said enough. You said it for her.",
          "O Salão o chama de Guardião. O lampião no braço da cadeira está baixado a uma semente azul, não apagado, e dizem que arderá ali enquanto alguém se lembrar de aparar o pavio. É um trabalho, e você o aceitou, e uma viúva de guarda de balsa que saiu rindo para o meio-dia está, em algum lugar, aliviada. Ela teria dito basta. Você o disse por ela."))
