"""The full arcs of the two realms (docs/LORE.md, 'Story third round'): the Drowned Names of the Limiar (the Last Crossing) and the Donor's
Paper of Gehena (the Cradle's Rent). Every required answer moves the arc on; walking away (Esc) keeps the scene for later. Fights are the
effect trial:<id> (br.noctis.Trials), which sets won_<id> and comes back after a defeat."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def o(en, pt, go, *do, w='minor', if_=(), show=None, confirm=None):
    return O(t(en, pt), go, if_=list(if_), do=list(do), weight=w, show=bool(show), why=t(*show) if show else None, confirm=t(*confirm) if confirm else None)


def n(en, pt, opts=(), end=False, who=None):
    return N(t(en, pt), list(opts), end=end, speaker=who)


CAST = {'steward': ('Varo, Steward of the Cradle', 'thorns', 'collects what the donors owe; courteous, exact, never raises the voice')}
FLAGS = {
    'lim_asked': 'The Ferryman asked the player for glass for the drowned.',
    'lim_glass': 'The player brought the Ferryman glass for the drowned names.',
    'lim_named': 'The player gave the first drowned name back.',
    'lim_name_child': 'The first name the player returned was the child at the ford.',
    'lim_name_soldier': 'The first name the player returned was the soldier.',
    'lim_name_drowner': 'The first name the player returned was the man who drowned her.',
    'lim_toll': 'The player settled the toll of the Ferryman.',
    'lim_paid': 'The player paid the toll with a memory.',
    'lim_refused': 'The player refused the toll and crossed anyway.',
    'lim_haggled': 'The player talked the toll down to a promise.',
    'crd_ledger': 'The player read the ledger of the Cradle.',
    'crd_found': 'The player found the forged signature in the ledger.',
    'crd_wrong': 'The player named an honest signature as the forged one.',
    'crd_fed': 'The player carried food to the donor in hiding.',
    'crd_end': "The player settled the donor's paper.",
    'crd_burned': "The player burned the donor's paper.",
    'crd_bought': "The player bought the donor's paper.",
    'crd_stood': "The player signed in the donor's place.",
    'crd_said': 'The player heard from Tansy what came of the paper.',
}
STORY = ['kind:story', 'trigger:story', 'wired:story']
LIM = STORY + ['where:realm:limiar', 'thread:last_crossing']
GEH = STORY + ['where:realm:gehena', 'thread:cradle', 'faction:thorns']
SCENES = []

# ======================================================================================== the Drowned Names (Limiar)
SCENES.append(S('lim_1', 'ferryman', {
    'start': n("Irregular news. The ford is full of names that sank before anyone read them, and they cannot surface without something to look through. Four shards of amethyst would do.",
               "Notícia irregular. O vau está cheio de nomes que afundaram antes de alguém os ler, e não sobem sem algo por onde olhar. Quatro fragmentos de ametista bastam.", [
        o("I will find your glass.", "Vou achar o seu vidro.", 'yes', 'flag:lim_asked', 'conscience:-1'),
        o("What do I get for it?", "O que eu ganho com isso?", 'pay', 'flag:lim_asked'),
    ]),
    'yes': n("Noted, without a deposit. Bring it to any water of mine and I will find you.",
             "Anotado, sem caução. Traga a qualquer água minha e eu encontro você.", end=True),
    'pay': n("A crossing with no questions, once. I rarely offer it, and I will regret it. Bring the glass to any water of mine.",
             "Uma travessia sem perguntas, uma vez. Raramente ofereço, e vou me arrepender. Traga o vidro a qualquer água minha.", end=True),
}, tags=LIM + ['char:ferryman', 'arc:1', 'needs:flag:w_shard_limiar', 'needs:!flag:lim_asked']))

SCENES.append(S('lim_1b', 'ferryman', {
    'start': n("That is glass. Hold it over the water and do not look for your own face in it.",
               "Isso é vidro. Segure sobre a água e não procure o seu rosto nele.", [
        o("Give him the four shards.", "Entregar os quatro fragmentos.", 'given', 'take:minecraft:amethyst_shard*4', 'flag:lim_glass'),
        o("Give him the shards and ask him to be gentle.", "Entregar os fragmentos e pedir que seja delicado.", 'gentle', 'take:minecraft:amethyst_shard*4', 'flag:lim_glass', 'conscience:-1'),
    ]),
    'gentle': n("Gentle is not on my list of duties. I will write it in the margin, where it counts.",
                "Delicadeza não está na minha lista de deveres. Vou anotar na margem, onde vale.", end=True),
    'given': n("Under each shard a mouth opens and shuts. They can see the bank now, and so can what sank them.",
               "Sob cada fragmento uma boca abre e fecha. Agora enxergam a margem, e o que os afundou também.", end=True),
}, tags=LIM + ['char:ferryman', 'arc:2', 'needs:flag:lim_asked', 'needs:!flag:lim_glass', 'needs:item:minecraft:amethyst_shard*4']))

SCENES.append(S('lim_2', 'ferryman', {
    'start': n("They are coming up, and they are not coming up politely. Somebody has to stand on the ford until the last one has breathed. My arms are full of oar.",
               "Eles estão subindo, e não sobem com bons modos. Alguém precisa ficar no vau até o último respirar. Meus braços estão cheios de remo.", [
        o("I will stand the ford.", "Eu seguro o vau.", 'stand', 'trial:lim_vigil'),
        o("How long?", "Quanto tempo?", 'long'),
        o("Keep the boat back. They are mine.", "Afaste o barco. Eles são meus.", 'bold', 'trial:lim_vigil', 'conscience:+1'),
    ]),
    'long': n("Three waves of them. I have counted for six centuries and I have never been wrong by more than one.",
              "Três ondas. Conto há seis séculos e nunca errei por mais de uma.", [
        o("Then count with me.", "Então conte comigo.", 'stand', 'trial:lim_vigil'),
    ]),
    'bold': n("Yours until morning, then. I will not argue with anyone who says so in that voice.",
              "Seus até amanhecer, então. Não discuto com quem fala nesse tom.", end=True),
    'stand': n("One. Keep your feet where the stones are.", "Uma. Mantenha os pés onde há pedra.", end=True),
}, tags=LIM + ['char:ferryman', 'arc:3', 'needs:flag:lim_glass', 'needs:!flag:won_lim_vigil']))

SCENES.append(S('lim_3', 'ferryman', {
    'start': n("Three names are within reach, and the water closes after the first. A child who fell from this boat, a soldier who held the ford for strangers, and the man who held her under.",
               "Três nomes estão ao alcance, e a água fecha depois do primeiro. Uma criança que caiu deste barco, um soldado que segurou o vau por estranhos e o homem que a segurou debaixo da água.", [
        o("The child first.", "Primeiro a criança.", 'child', 'flag:lim_named', 'flag:lim_name_child', 'conscience:-2'),
        o("The soldier. That debt is older.", "O soldado. Essa dívida é mais velha.", 'soldier', 'flag:lim_named', 'flag:lim_name_soldier', 'realm:dawn:pale:+3'),
        o("The man. Let him hear what he did.", "O homem. Que ele ouça o que fez.", 'drowner', 'flag:lim_named', 'flag:lim_name_drowner', 'conscience:+2'),
    ]),
    'child': n("Elsbet, seven years old, afraid of geese. She says it twice to be sure, and goes up the bank without looking back.",
               "Elsbet, sete anos, com medo de gansos. Ela repete para ter certeza e sobe a margem sem olhar para trás.", end=True),
    'soldier': n("Ansel Reke, of nobody's army by the end. He asks whether the people got across. I tell him yes, and for once I checked.",
                 "Ansel Reke, no fim sem exército nenhum. Pergunta se o povo atravessou. Digo que sim, e desta vez eu conferi.", end=True),
    'drowner': n("He hears his name and then hers, which was not in the bargain. The other two sink without complaint. He stands on the bank a long while.",
                 "Ele ouve o próprio nome e depois o dela, que não estava no trato. Os outros dois afundam sem reclamar. Ele fica muito tempo na margem.", end=True),
}, tags=LIM + ['char:ferryman', 'arc:4', 'needs:flag:won_lim_vigil', 'needs:!flag:lim_named']))

SCENES.append(S('lim_4', 'ferryman', {
    'start': n("Every crossing has a toll, and the one you want is the last one. I take a memory, one you would miss. Regulations.",
               "Toda travessia tem pedágio, e a que você quer é a última. Cobro uma lembrança, uma que faça falta. Regulamento.", [
        o("Take one. A good one.", "Leve uma. Uma boa.", 'paid', 'flag:lim_toll', 'flag:lim_paid', w='defining',
          confirm=("The memory does not come back.", "A lembrança não volta.")),
        o("No. I have crossed enough for you.", "Não. Já atravessei o bastante por você.", 'refused', 'flag:lim_toll', 'flag:lim_refused'),
        o("Take a promise instead: I will come back for her.", "Leve uma promessa: eu volto por ela.", 'haggled', 'flag:lim_toll', 'flag:lim_haggled',
          if_=['level>=40'], show=("[Blood Level 40] a promise must weigh something", "[Nível de Sangue 40] promessa precisa ter peso")),
    ]),
    'paid': n("A kitchen, rain, somebody laughing at you fondly. You still know there was something. Thank you, it is filed.",
              "Uma cozinha, chuva, alguém rindo de você com carinho. Você ainda sabe que havia algo. Obrigado, está arquivado.", end=True),
    'refused': n("Then I will write that the toll was refused, which has happened twice. Your boat will be slower.",
                 "Então anoto que o pedágio foi recusado, o que aconteceu duas vezes. Seu barco vai andar mais devagar.", end=True),
    'haggled': n("Irregular. Acceptable. I have been given very few promises by people who looked as though they could keep one.",
                 "Irregular. Aceitável. Recebi poucas promessas de gente com cara de quem cumpre.", end=True),
}, tags=LIM + ['char:ferryman', 'arc:5', 'needs:flag:lim_named', 'needs:!flag:lim_toll']))

SCENES.append(S('lim_5', 'ferryman', {
    'start': n("You have heard her. I can tell, because the oar is heavier. Is there something you are bringing me?",
               "Você ouviu a voz dela. Eu percebo, porque o remo está mais pesado. Traz alguma coisa para mim?", [
        o("Isbet Corrow. She said enough, and she meant rest.", "Isbet Corrow. Ela disse basta, e queria dizer descanse.", 'free', 'flag:ferryman_released', 'conscience:-2', w='major'),
        o("Her name stays with me. You are needed here.", "O nome dela fica comigo. Precisam de você aqui.", 'keep', 'flag:ferryman_kept', w='major'),
    ]),
    'free': n("He lays the oar across his knees, which he has not done in six hundred years. Then he steps out of the boat, and leaves it tied for you.",
              "Ele deita o remo sobre os joelhos, o que não faz há seiscentos anos. Depois sai do barco e o deixa amarrado para você.", end=True),
    'keep': n("He nods, and it takes him a long time to finish. Somebody has to hold the oar, he says, and picks it up again.",
              "Ele faz que sim, e demora a terminar o gesto. Alguém precisa segurar o remo, diz, e o pega de volta.", end=True),
}, tags=LIM + ['char:ferryman', 'arc:6', 'needs:flag:lim_toll', 'needs:flag:w_testimony_heard', 'needs:!flag:ferryman_released', 'needs:!flag:ferryman_kept']))

# ======================================================================================== the Donor's Paper (Gehena)
SCENES.append(S('crd_2', 'tansy', {
    'start': n("One donor has not come down to the cup, and her paper says she owes it. Three signed this season. Ilse on the fourth night, Piet on the ninth, Wren on the second, and no cup is poured before the third.",
               "Uma doadora não desceu para o cálice, e o papel dela diz que deve. Três assinaram nesta estação: Ilse na quarta noite, Piet na nona, Wren na segunda, e nenhum cálice é servido antes da terceira.", [
        o("Wren never drank. That signature is forged.", "Wren nunca bebeu. Essa assinatura é falsa.", 'right', 'flag:crd_ledger', 'flag:crd_found', 'conscience:-1'),
        o("Ilse. The fourth is too early to remember signing.", "Ilse. A quarta é cedo demais para lembrar de assinar.", 'wrong', 'flag:crd_ledger', 'flag:crd_wrong'),
        o("Piet. The ninth is after the season closes.", "Piet. A nona é depois do fim da estação.", 'wrong', 'flag:crd_ledger', 'flag:crd_wrong'),
    ]),
    'right': n("Yes. Someone signed for her, and she ran. I will not say where, but the Steward's people are very good at counting doors.",
               "Sim. Alguém assinou por ela, e ela fugiu. Não vou dizer para onde, mas a gente do Intendente conta portas muito bem.", end=True),
    'wrong': n("No, the season runs to the twelfth. It was Wren, who was never poured for. I have told the Steward nothing, but he heard you guess.",
               "Não, a estação vai até a décima segunda. Foi Wren, para quem nunca serviram. Não contei nada ao Intendente, mas ele ouviu o seu palpite.", end=True),
}, tags=GEH + ['char:tansy', 'arc:2', 'needs:flag:seen_cradle_1', 'needs:!flag:crd_ledger', 'needs:level>=55']))

SCENES.append(S('crd_3', 'narrator', {
    'start': n("Two tall figures in the Court's red walk up the road, reading a paper as they come. Behind the wall beside you, somebody is trying very hard not to breathe.",
               "Duas figuras altas, no vermelho da Corte, sobem a estrada lendo um papel. Atrás do muro ao seu lado, alguém tenta com muita força não respirar.", [
        o("Stand in the road.", "Ficar no meio da estrada.", 'stand', 'trial:crd_collectors'),
        o("Ask to see the paper.", "Pedir para ver o papel.", 'paper'),
        o("Strike before they finish reading.", "Atacar antes que terminem de ler.", 'first', 'trial:crd_collectors', 'conscience:+2'),
    ]),
    'paper': n("The nearer one folds it away. The paper is for whoever owes, it says, and you do not. Yet.",
               "O mais próximo guarda o papel. O documento é para quem deve, diz, e você não deve. Ainda.", [
        o("Stand in the road.", "Ficar no meio da estrada.", 'stand', 'trial:crd_collectors'),
    ]),
    'first': n("The reader does not look up until the last line. Noted, it says, and closes the paper on your blade.",
               "Quem lê só levanta os olhos na última linha. Anotado, diz, e fecha o papel sobre a sua lâmina.", end=True),
    'stand': n("They do not argue. They put the paper away and take off their gloves.",
               "Eles não discutem. Guardam o papel e tiram as luvas.", end=True),
}, tags=GEH + ['arc:3', 'needs:flag:crd_ledger', 'needs:!flag:won_crd_collectors', 'needs:level>=55']))

SCENES.append(S('crd_4', 'tansy', {
    'start': n("She has not eaten in four days, and nothing that grows here will stay down. You carry something from above.",
               "Ela não come há quatro dias, e nada que cresce aqui fica no estômago. Você traz algo lá de cima.", [
        o("Give her the golden apple.", "Dar a ela a maçã dourada.", 'fed', 'take:minecraft:golden_apple*1', 'flag:crd_fed', 'esteem:thorns:-4', 'conscience:-2'),
        o("Give it, and tell her whose fault the hunger is.", "Dar a maçã e dizer de quem é a culpa da fome.", 'blame', 'take:minecraft:golden_apple*1', 'flag:crd_fed', 'esteem:thorns:-8'),
    ]),
    'blame': n("She stops chewing and looks at the Court's lamps for a long while. Then she finishes it, angrily, which is better.",
               "Ela para de mastigar e olha muito tempo para as luzes da Corte. Depois termina, com raiva, o que é melhor.", end=True),
    'fed': n("She eats it slowly, core and all, and remembers her mother's name. Now the Steward will want to speak with you.",
             "Ela come devagar, com caroço e tudo, e lembra o nome da mãe. Agora o Intendente vai querer falar com você.", end=True),
}, tags=GEH + ['char:tansy', 'arc:4', 'needs:flag:won_crd_collectors', 'needs:!flag:crd_fed', 'needs:item:minecraft:golden_apple*1', 'needs:level>=55']))

SCENES.append(S('crd_5', 'steward', {
    'start': n("You broke two of my collectors and fed my debtor, and I admire thoroughness. A paper is a paper. Tell me how this one ends.",
               "Você quebrou dois dos meus cobradores e alimentou minha devedora, e admiro o capricho. Papel é papel. Diga como este termina.", [
        o("In the fire.", "No fogo.", 'burn', 'flag:crd_end', 'flag:crd_burned', 'esteem:thorns:-15', 'esteem:pale:+8', 'realm:thorns:pale:-6', w='major'),
        o("I will buy it from you.", "Eu compro de você.", 'buy', 'take:minecraft:emerald*16', 'flag:crd_end', 'flag:crd_bought', 'esteem:thorns:+6', w='major'),
        o("Put my name where hers is.", "Ponha o meu nome no lugar do dela.", 'sign', 'flag:crd_end', 'flag:crd_stood', 'conscience:-3', 'esteem:thorns:+10', w='defining',
          confirm=("The Cradle keeps what is signed.", "O Berço guarda o que é assinado.")),
    ]),
    'burn': n("He watches it curl and does not reach for it. There are other papers, he says, and now there is one about you.",
              "Ele vê o papel se enrolar e não estende a mão. Há outros papéis, diz, e agora existe um sobre você.", end=True),
    'buy': n("Sixteen stones, counted twice. She is yours, he says, and waits to see what you think that means. You tell her to go home.",
             "Dezesseis pedras, contadas duas vezes. Ela é sua, diz, e espera para ver o que você entende por isso. Você manda ela ir para casa.", end=True),
    'sign': n("He turns the paper so you can sign it the right way up, which is a courtesy. She cries, and he offers her a handkerchief.",
              "Ele vira o papel para você assinar do lado certo, o que é uma cortesia. Ela chora, e ele oferece um lenço.", end=True),
}, tags=GEH + ['char:steward', 'arc:5', 'needs:flag:crd_fed', 'needs:!flag:crd_end', 'needs:level>=55']))

SCENES.append(S('crd_6', 'tansy', {
    'start': n("The Court talked about you through three whole cups. Some donors have started asking to have their papers read back. Nobody knows who taught them.",
               "A Corte falou de você por três cálices inteiros. Alguns doadores começaram a pedir que leiam os papéis de volta. Ninguém sabe quem ensinou.", [
        o("Did she get home?", "Ela chegou em casa?", 'home', 'flag:crd_said'),
        o("What does the Court owe me?", "O que a Corte me deve?", 'owe', 'flag:crd_said', 'give:noctis:spirit_pearl*2'),
        o("And the paper with my name on it?", "E o papel com o meu nome?", 'mine', 'flag:crd_said', if_=['flag:crd_stood'],
          show=("[Only if you signed] the paper must be yours", "[Só se você assinou] o papel precisa ser seu")),
    ]),
    'home': n("She sent one petal back with no name on it. I have decided that means yes, and I have stopped counting that one.",
              "Ela mandou de volta uma pétala sem nome. Decidi que isso quer dizer sim, e parei de contar essa.", end=True),
    'owe': n("Nothing it will admit. These fell out of the Steward's coat, and I am very clumsy today.",
             "Nada que admita. Isto caiu do casaco do Intendente, e hoje estou muito sem jeito.", end=True),
    'mine': n("It is in the top drawer, which sticks. I have checked that it sticks.",
              "Está na gaveta de cima, que emperra. Eu conferi que emperra.", end=True),
}, tags=GEH + ['char:tansy', 'arc:6', 'needs:flag:crd_end', 'needs:!flag:crd_said', 'needs:level>=55']))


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


_gate('lim_1', 'start', ('I already have glass on me. Tell me where to hold it.', 'Já trago vidro comigo. Diga onde devo segurar.'),
      'yes', 'item:minecraft:amethyst_shard*4', ('[Amethyst] you carry no glass yet', '[Ametista] você ainda não traz vidro'), do=['flag:lim_asked', 'conscience:-1'])
_gate('lim_1b', 'start', ('Give him the shards, and speak to the mouths yourself.', 'Entregar os cacos e falar com as bocas pessoalmente.'),
      'gentle', 'conscience<=-2', ('[Conscience] the drowned do not trust your hands yet', '[Consciência] os afogados ainda não confiam em você'), do=['take:minecraft:amethyst_shard*4', 'flag:lim_glass', 'conscience:-1'])
_gate('lim_2', 'start', ('I have held worse ground than a ford. Begin the count.', 'Já segurei chão pior que um vau. Comece a contar.'),
      'stand', 'level>=30', ('[Blood Level 30] you have not lived enough of it', '[Nível de Sangue 30] ainda falta viver mais disso'), do=['trial:lim_vigil'])
_gate('lim_3', 'start', ('The child first, and I will walk her up the bank myself.', 'A criança primeiro, e eu mesmo a levo margem acima.'),
      'child', 'conscience<=-3', ('[Conscience] the water will not take your word on this', '[Consciência] a água não aceita a sua palavra nisso'), do=['flag:lim_named', 'flag:lim_name_child', 'conscience:-2'])
_gate('lim_5', 'start', ('Isbet Corrow. I will row anyone still waiting.', 'Isbet Corrow. Eu remo quem ainda estiver esperando.'),
      'free', 'conscience<=-4', ('[Conscience] he does not trust you with that word', '[Consciência] ele ainda não confia essa palavra a você'), do=['flag:ferryman_released', 'conscience:-2'], weight='major')
_gate('crd_2', 'start', ('Show me the three signatures side by side.', 'Mostre as três assinaturas lado a lado.'),
      'right', 'esteem>=10', ('[Esteem 10] she will not open the book for a stranger', '[Estima 10] ela não abre o livro para quem não conhece'), do=['flag:crd_ledger', 'flag:crd_found', 'conscience:-1'])
_gate('crd_3', 'start', ('Read my name off your paper first, and see if you still want to.', 'Leiam o meu nome nesse papel e vejam se ainda querem.'),
      'stand', 'level>=70', ('[Blood Level 70] you have not lived enough of it', '[Nível de Sangue 70] ainda falta viver mais disso'), do=['trial:crd_collectors'])
_gate('crd_4', 'start', ('Give her the apple, and bread for the road.', 'Dar a maçã, e pão para a estrada.'),
      'fed', 'item:minecraft:bread*1', ('[Bread] you brought none', '[Pão] você não trouxe'), do=['take:minecraft:golden_apple*1', 'take:minecraft:bread*1', 'flag:crd_fed', 'esteem:thorns:-4', 'conscience:-2'])
_gate('crd_5', 'start', ('I brought my own fire. Hold the paper still.', 'Trouxe o meu próprio fogo. Segure firme o papel.'),
      'burn', 'item:minecraft:torch*1', ('[Torch] you have no flame', '[Tocha] você não tem fogo'), do=['flag:crd_end', 'flag:crd_burned', 'esteem:thorns:-15', 'esteem:pale:+8', 'realm:thorns:pale:-6'], weight='major')
