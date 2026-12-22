"""Cinder Pact: the arc of Pell the Chandler."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'pell': ('Pell the Chandler', 'cinder', 'A nervous candle-seller who talks weight and wick and counts under his breath. He looks twenty and is not; he lights the sacrificial pyres of the Cinder and wants out.')}
FLAGS = {
    'pell_wick_owed': 'The player let Pell give them a candle for nothing, which he says is how friends start.',
    'pell_pyres_known': 'The player knows that Pell is the one who lights the sacrificial pyres of the Cinder.',
    'pell_hidden': 'The player is hiding Pell from the Cinder Pact.',
    'pell_returned': 'The player sent Pell back to his torch.',
    'pell_free': 'Pell left the Cinder alive and lights nothing larger than a candle.',
    'pell_last_pyre': 'The player let Pell light his last pyre under the palace stores and nobody else.',
}
RIPPLES = {}
RUMOURS = {'cinder_pyres': ("They say the pyre-master of the Cinder has gone missing, and that three feast days running nobody could be found who was willing to hold the torch.", "Dizem que o mestre das piras das Cinzas sumiu, e que em três dias de festa seguidos não se achou ninguém disposto a segurar a tocha.")}

SCENES.append(S('pell_1', 'pell', {
    'start': N(t("Candles, good weight, honest wick, that one is a six-hour and that one tells people it is a six-hour. Sorry, I count them. Twenty-nine, thirty. You do not need to say anything while I count.",
                 "Velas, bom peso, pavio honesto, essa dura seis horas e aquela ali diz para as pessoas que dura seis horas. Desculpe, eu conto. Vinte e nove, trinta. Não precisa dizer nada enquanto eu conto."), [
        O(t("Let me see what you sell.", "Me mostre o que você vende."), 'sell', do=['trade']),
        O(t("You look young to have a stall.", "Você parece jovem para ter banca."), 'young'),
        O(t("[Honeycomb] I brought you wax.", "[Favo de mel] Trouxe cera para você."), 'wax', if_=['item:minecraft:honeycomb*8'], show=True,
          why=t("[Honeycomb] you need eight combs", "[Favo de mel] são precisos oito favos"), do=['take:minecraft:honeycomb*8', 'esteem:cinder:+3']),
    ]),
    'young': N(t("Ha. Yes. I have looked young for a hundred and forty years, it is terrible for credit, landlords ask after my mother. Thirty-one, thirty-two.",
                 "Há. É. Pareço jovem faz cento e quarenta anos, é péssimo para o crédito, senhorio pergunta pela minha mãe. Trinta e um, trinta e dois."), [
        O(t("What do you do when you are not selling?", "O que você faz quando não está vendendo?"), 'dodge'),
        O(t("I will leave you to your counting.", "Vou deixar você com a sua contagem."), 'sell'),
    ]),
    'dodge': N(t("Other lights. Larger orders. Have a candle, no charge, a short one, people should have something in the house that goes out when it is told to.",
                 "Outras luzes. Encomendas maiores. Leve uma vela, por conta da casa, uma curta, as pessoas deviam ter em casa alguma coisa que se apaga quando mandam."), [
        O(t("Thank you, Pell.", "Agradeço, Pell."), 'friend', do=['give:minecraft:candle*1', 'flag:pell_wick_owed', 'conscience:-1']),
        O(t("I pay for what I take.", "Eu pago pelo que levo."), 'sell', do=['esteem:cinder:+1']),
    ]),
    'wax': N(t("Oh, that is clean wax. That has only ever been flowers. Do you know how long it has been since I held something that had only ever been flowers?",
               "Ah, isso é cera limpa. Isso só foi flor na vida. Você sabe há quanto tempo eu não seguro uma coisa que só tenha sido flor?"), [
        O(t("How long?", "Há quanto tempo?"), 'dodge'),
        O(t("Enjoy it.", "Aproveite."), 'friend', do=['flag:pell_wick_owed']),
    ]),
    'friend': N(t("Come by again. I close late. I close very late on feast days, and on those you should not come by.",
                  "Apareça de novo. Fecho tarde. Em dia de festa fecho muito tarde, e nesses dias é melhor não aparecer."), end=True),
    'sell': N(t("Good weight, honest wick. Burn them from the top, everybody knows that, but you would be surprised. You would be so surprised.",
                "Bom peso, pavio honesto. Acenda por cima, todo mundo sabe disso, mas você ficaria espantado. Você ficaria tão espantado."), end=True),
}, tags=['char:pell', 'faction:cinder', 'arc:1', 'kind:arc', 'needs:level>=55']))

SCENES.append(S('pell_2', 'pell', {
    'start': N(t("Feast day in the Obsidian Spires. The crowd goes quiet for the man with the torch, who wears a hood and walks to the pyre carefully, and under his breath he is counting.",
                 "Dia de festa nos Pináculos de Obsidiana. A multidão se cala para o homem da tocha, que usa capuz e caminha até a pira com cuidado, e vai contando baixinho."), [
        O(t("Wait for him at his stall afterwards.", "Esperar por ele na banca, depois."), 'after', do=['flag:pell_pyres_known', 'conscience:-1']),
        O(t("Say his name, now, in front of them.", "Dizer o nome dele, agora, na frente de todos."), 'named', do=['flag:pell_pyres_known', 'conscience:+2']),
        O(t("[Grave Step] Get to the man on the pyre first.", "[Passo Sepulcral] Chegar antes ao homem na pira."), 'victim', if_=['art:grave_step'], show=True,
          why=t("[Grave Step] you need the art", "[Passo Sepulcral] você precisa da arte")),
    ], speaker='narrator'),
    'victim': N(t("He is old and tied well, and there is time to cut one rope or to ask one question. The torch is eight steps away.",
                  "É um velho, bem amarrado, e dá tempo de cortar uma corda ou de fazer uma pergunta. A tocha está a oito passos."), [
        O(t("Cut the rope.", "Cortar a corda."), 'after', do=['flag:pell_pyres_known', 'conscience:-3', 'esteem:cinder:-8'], weight='major'),
        O(t("Ask him what he did.", "Perguntar o que ele fez."), 'did', do=['flag:pell_pyres_known']),
    ], speaker='narrator'),
    'did': N(t("I was short on a quota of charcoal, he says. He seems embarrassed to be taking up so much of your evening. Then the torch arrives.",
               "Fiquei devendo uma cota de carvão, ele diz. Parece sem jeito de estar tomando tanto da sua noite. E então a tocha chega."), [
        O(t("Find the man who held it.", "Ir atrás de quem a segurava."), 'after'),
    ], speaker='narrator'),
    'named': N(t("The torch dips. Three thousand heads turn to find who spoke, and the hood turns last. He lights it anyway, because they are all watching now, and you made sure of that.",
                 "A tocha vacila. Três mil cabeças se viram para ver quem falou, e o capuz se vira por último. Ele acende assim mesmo, porque agora estão todos olhando, e disso você se encarregou."), [
        O(t("Find him afterwards.", "Procurá-lo depois."), 'after', do=['rumour:cinder_pyres', 'grudge:+3']),
    ], speaker='narrator'),
    'after': N(t("Four thousand and six. I count them, it is, you use less wood if you stack it open, it is quicker for them, I am very good at it, do you understand how awful it is to be good at it?",
                 "Quatro mil e seis. Eu conto, é que, gasta menos lenha se empilhar aberto, para eles é mais rápido, eu sou muito bom nisso, você entende o horror que é ser bom nisso?"), [
        O(t("Then stop. I will hide you.", "Então pare. Eu escondo você."), 'hide', do=['flag:pell_hidden', 'quest.start:escort', 'esteem:cinder:-4', 'conscience:-2'], weight='major'),
        O(t("Stay. The next man would stack it closed.", "Fique. O próximo empilharia fechado."), 'stay', do=['flag:pell_returned', 'esteem:cinder:+5', 'conscience:+2'], weight='major'),
    ]),
    'hide': N(t("Hide me. All right. I will need my scales, no, I will not need my scales, I do not need anything, is that what this feels like?",
                "Me esconder. Está bem. Vou precisar da balança, não, não vou precisar da balança, não preciso de nada, a sensação é essa?"), end=True),
    'stay': N(t("Yes. Yes, that is what I tell myself, it is very nice to hear it in another voice. It sounds much worse in another voice.",
                "É. É, é o que eu digo a mim mesmo, é muito bom ouvir na voz de outra pessoa. Na voz de outra pessoa soa muito pior."), end=True),
}, tags=['char:pell', 'faction:cinder', 'arc:2', 'kind:arc', 'needs:flag:seen_pell_1']))

SCENES.append(S('pell_3', 'pell', {
    'start': N(t("There is a caravan leaving for the Overworld on the new moon, salt and tallow, and they never weigh the tallow man. I could be the tallow man. I need someone to tell me it is allowed.",
                 "Tem uma caravana saindo para a Superfície na lua nova, sal e sebo, e ninguém nunca pesa o homem do sebo. Eu podia ser o homem do sebo. Preciso que alguém me diga que pode."), [
        O(t("It is allowed. Go.", "Pode. Vá."), 'go'),
        O(t("[New moon] It leaves tonight. I will walk you to it.", "[Lua nova] Ela sai hoje. Eu levo você até lá."), 'walk', if_=['moon:new'], show=True,
          why=t("[New moon] the caravan waits for a dark sky", "[Lua nova] a caravana espera um céu escuro"), do=['flag:pell_free', 'quest.complete:escort', 'rumour:cinder_pyres', 'esteem:cinder:-6', 'conscience:-3'], weight='major'),
        O(t("Four thousand people. I am not sure you get to leave.", "Quatro mil pessoas. Não sei se você tem o direito de ir embora."), 'owe'),
    ]),
    'go': N(t("It is allowed. Say it again, no, do not, once was, once was plenty. What do I owe you? I have to owe somebody, I do not know how to leave a room otherwise.",
              "Pode. Diga de novo, não, não diga, uma vez foi, uma vez bastou. O que eu lhe devo? Tenho que dever a alguém, não sei sair de um lugar de outro jeito."), [
        O(t("One candle a year, wherever you are.", "Uma vela por ano, esteja onde estiver."), 'candle', do=['flag:pell_free', 'give:minecraft:candle*4', 'rumour:cinder_pyres', 'conscience:-2'], weight='major'),
        O(t("Everything in the cash box.", "Tudo o que tem no cofre."), 'box', do=['flag:pell_free', 'give:noctis:cinder_opal*10', 'rumour:cinder_pyres', 'conscience:+2'], weight='major'),
    ]),
    'owe': N(t("No. No, I did not think so, I was hoping you would not think of that part. Then there is another way to leave, and it is under the palace, where they keep the oil.",
               "Não. Não, eu também achava que não, estava torcendo para você não pensar nessa parte. Então tem outro jeito de sair, e fica embaixo do palácio, onde guardam o óleo."), [
        O(t("The stores only. Nobody inside but you.", "Só o depósito. Ninguém lá dentro além de você."), 'last', do=['conscience:+2'], weight='major'),
        O(t("No. Live with it instead. That is the longer sentence.", "Não. Viva com isso. É a pena mais longa."), 'go'),
    ]),
    'walk': N(t("At the gate the guard asks what he is carrying and he says tallow, and his voice does not shake at all. Forty paces on he has to stop and be sick. Then he laughs for a mile.",
                "No portão o guarda pergunta o que ele leva e ele diz sebo, e a voz não treme nada. Quarenta passos adiante ele precisa parar para vomitar. Depois ri por uma légua."), end=True, speaker='narrator'),
    'candle': N(t("One a year. A six-hour, good weight. I will count it, one, and then I will be finished counting, imagine that.",
                  "Uma por ano. De seis horas, bom peso. Eu vou contar, uma, e aí vou ter acabado de contar, imagine só."), end=True),
    'box': N(t("All of it, yes, take it, it was pyre wages anyway. Count it in the other room, would you? I do not want to hear a number.",
               "Tudo, sim, leve, era salário de pira mesmo. Conte na outra sala, por favor? Não quero ouvir número nenhum."), end=True),
    'last': N(t("For a week nothing can be burned in the Obsidian Spires, because there is nothing to burn it with. They never find a body. They do find, swept into a neat row on the steps outside, every wick from his stall.",
                "Por uma semana não se queima nada nos Pináculos de Obsidiana, porque não há com que queimar. Nunca acham um corpo. Acham, sim, postos em fileira nos degraus lá fora, todos os pavios da banca dele."), end=True, speaker='narrator'),
}, tags=['char:pell', 'faction:cinder', 'arc:3', 'kind:arc', 'needs:flag:seen_pell_2', 'needs:flag:pell_pyres_known']))

SCENES.append(S('pell_4a', 'pell', {
    'start': N(t("A Cinder caravan camped off an Overworld road, and behind the last wagon a young man is selling candles by the piece. Good weight, honest wick, he is saying. Then he sees you and drops the lot.",
                 "Uma caravana das Cinzas acampada à beira de uma estrada da Superfície, e atrás da última carroça um rapaz vende velas por unidade. Bom peso, pavio honesto, ele vai dizendo. Então vê você e derruba tudo."), [
        O(t("Help him pick them up.", "Ajudar a catar as velas."), 'pick', do=['conscience:-1']),
        O(t("How many, Pell?", "Quantas são, Pell?"), 'many'),
        O(t("[Esteem] Come and eat with me.", "[Estima] Venha comer comigo."), 'eat', if_=['esteem>=15'], show=True,
          why=t("[Esteem 15] he is still frightened of you", "[Estima 15] ele ainda tem medo de você")),
    ], speaker='narrator'),
    'pick': N(t("They have rolled everywhere. You find the last one under an ox. He takes it from you and puts it, unlit, in your coat, and will not discuss it.",
                "Rolaram por toda parte. Você acha a última debaixo de um boi. Ele a pega de você, enfia apagada no seu casaco e se recusa a falar no assunto."), end=True, speaker='narrator'),
    'many': N(t("I do not know, I do not know! I stopped in the spring, I opened the box one morning and there were just some candles in it, and I sat on the floor until noon because it was so beautiful.",
                "Não sei, não sei! Parei na primavera, abri a caixa uma manhã e tinha só umas velas dentro, e fiquei sentado no chão até o meio-dia de tão bonito que era."), end=True),
    'eat': N(t("He eats like a man relearning it. Halfway through he says: I dream they come in to buy candles, all of them, in a line, and they are very polite about it. Is that bad?",
               "Ele come como quem está reaprendendo. No meio diz: sonho que eles entram para comprar velas, todos, em fila, e são muito educados. Isso é ruim?"), [
        O(t("Give them good weight.", "Venda a eles com bom peso."), 'end', do=['conscience:-2', 'esteem:cinder:+2']),
        O(t("Yes. It should be.", "É. Tem que ser."), 'should', do=['conscience:+1']),
    ]),
    'should': N(t("Yes. Good. I was afraid you would be kind about it, and then I would have had to do all of that part myself.",
                  "É. Bom. Eu estava com medo de você pegar leve comigo, e aí eu ia ter que fazer essa parte sem ajuda."), end=True),
}, tags=['char:pell', 'faction:cinder', 'arc:4a', 'kind:arc', 'needs:flag:seen_pell_3', 'needs:flag:pell_free']))

SCENES.append(S('pell_4b', 'pell', {
    'start': N(t("Another feast day, and the torchman's count has changed. He is counting down. He passes close enough to whisper: I am going to drop it, in front of everyone, I have decided, will you be standing near?",
                 "Outro dia de festa, e a contagem do homem da tocha mudou. Ele conta para trás. Passa perto o bastante para sussurrar: vou largar a tocha, na frente de todo mundo, decidi, você vai estar por perto?"), [
        O(t("Right beside you.", "Do seu lado."), 'beside'),
        O(t("Do your work, Pell.", "Faça o seu trabalho, Pell."), 'work', do=['conscience:+3']),
        O(t("[Charcoal] Trade the torch for a dead one as he passes.", "[Carvão vegetal] Trocar a tocha por uma apagada quando ele passar."), 'dud', if_=['item:minecraft:charcoal*4'], show=True,
          why=t("[Charcoal] you need four pieces to fake a torch", "[Carvão vegetal] são precisos quatro pedaços para forjar uma tocha"), do=['take:minecraft:charcoal*4']),
    ], speaker='narrator'),
    'beside': N(t("It hits the flagstones and rolls, and the square is silent enough to hear it roll. Guards start toward him from two sides. There is a gap on the third.",
                  "Ela bate nas lajes e rola, e a praça está calada o bastante para ouvir a tocha rolando. Guardas avançam por dois lados. No terceiro há uma brecha."), [
        O(t("Put him through the gap.", "Empurrá-lo pela brecha."), 'out', do=['unflag:pell_returned', 'flag:pell_free', 'rumour:cinder_pyres', 'esteem:cinder:-10', 'conscience:-3'], weight='major'),
        O(t("Stand still. Let him have his trial.", "Ficar parado. Deixar que ele tenha o julgamento dele."), 'trial', do=['flag:pell_last_pyre', 'grudge:+4'], weight='major'),
    ], speaker='narrator'),
    'dud': N(t("He puts it to the wood, and waits, and puts it to the wood again. It is three minutes before anyone laughs, and by then the thing cannot be made solemn again. They untie the woman out of sheer embarrassment.",
               "Ele encosta a tocha na lenha, espera, e encosta de novo. Passam três minutos até alguém rir, e a essa altura não há mais como tornar a coisa solene. Desamarram a mulher por pura vergonha."), end=True, speaker='narrator'),
    'work': N(t("Yes. All right. Four thousand and, all right. He walks on, stacks it open, and never looks for you in a crowd again.",
                "É. Está bem. Quatro mil e, está bem. Ele segue, empilha aberto, e nunca mais procura você no meio de uma multidão."), end=True, speaker='narrator'),
    'out': N(t("He runs badly, like somebody who has not run in a century. It does not matter. Hardly anyone in that square tries very hard to catch him.",
               "Ele corre mal, feito alguém que não corre há um século. Não faz diferença. Quase ninguém naquela praça se esforça muito para pegá-lo."), end=True, speaker='narrator'),
    'trial': N(t("They give him the pyre he was carrying the torch to. He inspects it on the way up, and the last thing he says is to the new man, kindly: no, look, stack it open.",
                 "Dão a ele a pira para a qual levava a tocha. Ele a inspeciona enquanto sobe, e a última coisa que diz é para o novato, com gentileza: não, olha, empilha aberto."), end=True, speaker='narrator'),
}, tags=['char:pell', 'faction:cinder', 'arc:4b', 'kind:arc', 'needs:flag:seen_pell_3', 'needs:flag:pell_returned']))
