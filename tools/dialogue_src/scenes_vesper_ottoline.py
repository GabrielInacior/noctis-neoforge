"""House Vesper: the arc of Ottoline Vane, Seneschal of a house that has nothing left to pay with."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'ottoline': ('Ottoline Vane, Seneschal of House Vesper', 'vesper',
                     'Perfect courtesy, never asks, threats phrased as thanks. She has sold the debts of her House to the Cinder Pact.')}
FLAGS = {
    'ottoline_noticed_tallow': 'The player told Ottoline that her candles were tallow, and she knows they look closely.',
    'ottoline_promised_unread': 'The player gave Ottoline their word not to read the recovered ledger.',
    'ottoline_hard_terms': 'The player made Ottoline pay in advance for the ledger errand, from a House that could not afford it.',
    'ottoline_refused_errand': 'The player refused to recover the House ledger for Ottoline.',
    'ottoline_debts_to_cinder': 'The player knows that Ottoline sold the debts of House Vesper to the Cinder Pact.',
    'ottoline_secret_kept': 'The player chose to keep the bankruptcy of House Vesper secret.',
    'ottoline_ledger_burned': 'The player burned the ledger; the debts still exist but the proof in Vesper hands does not.',
    'ottoline_collector_due': 'Four days after the ledger was burned, a Cinder collector is waiting in Ottoline\'s hall.',
    'ottoline_exposed': 'The player sent the last page of the ledger to the Prince; Ottoline is finished.',
    'ottoline_sunrise_witnessed': 'The player agreed to stand with Ottoline at her last sunrise.',
    'ottoline_exiled': 'The player talked Ottoline out of the sunrise and into exile.',
    'ottoline_collector_refused': 'A Cinder collector will come back for what Ottoline owes, with company, because the player sent him away.',
}
RIPPLES = {}
RUMOURS = {'ottoline_bankrupt': ('House Vesper dines on tallow and pewter now; they say the Seneschal sold the debts to the Cinder years ago.',
                                 'A Casa Vesper janta com sebo e estanho agora; dizem que a Senescal vendeu as dívidas às Cinzas faz anos.')}

SCENES.append(S('ottoline_1', 'ottoline', {
    'start': N(t("How very kind of you to come when you were not invited. It saves one the postage. Sit; the tea is for your comfort, as neither of us can drink it.",
                 "Que gentileza a sua vir sem ser convidado. Poupa-se o selo da carta. Sente-se; o chá é para o seu conforto, já que nenhum de nós dois pode bebê-lo."), [
        O(t("Why am I here, Seneschal?", "Por que estou aqui, Senescal?"), 'purpose'),
        O(t("Your candles are tallow. A House like this burns beeswax.", "Suas velas são de sebo. Uma casa destas queima cera de abelha."), 'tallow', do=['flag:ottoline_noticed_tallow']),
        O(t("[Dominate] Tell me what you want from me.", "[Dominar] Diga-me o que quer de mim."), 'dominate', if_=['art:dominate'], show=True,
          why=t("[Dominate] you need the art", "[Dominar] você precisa da arte")),
        O(t("I will see myself out.", "Conheço o caminho da porta."), 'left', do=['esteem:vesper:-3']),
    ]),
    'purpose': N(t("You are here because your name has been said in this house three times this month, and twice without contempt. One likes to meet a statistical curiosity before it dies.",
                   "Está aqui porque o seu nome foi dito nesta casa três vezes este mês, e duas delas sem desprezo. É agradável conhecer uma raridade estatística antes que ela morra."), [
        O(t("And the third time?", "E a terceira vez?"), 'third'),
        O(t("Then you will want something done.", "Então há algo que a senhora quer que seja feito."), 'useful', do=['esteem:vesper:+2']),
    ]),
    'third': N(t("The third time was at dinner, by someone I had to have removed from the table. You will find him very improved. He no longer speaks during the fish.",
                 "A terceira foi no jantar, por alguém que precisei mandar retirar da mesa. Vai achá-lo muito melhorado. Já não fala durante o peixe."), [
        O(t("I will be careful what I say at dinner.", "Vou tomar cuidado com o que digo no jantar."), 'useful', do=['esteem:vesper:+2']),
        O(t("Is that a threat?", "Isso é uma ameaça?"), 'threat'),
    ]),
    'threat': N(t("How very kind of you to check. When it is a threat there will be flowers, and you will have every leisure to admire them lying down.",
                  "Que gentileza a sua em perguntar. Quando for uma ameaça haverá flores, e você terá todo o tempo para admirá-las na horizontal."), end=True),
    'useful': N(t("In a week or so it would not be any trouble at all if you called again. There is a small discretion this house would prefer not to perform with its own hands.",
                  "Daqui a uma semana, não seria incômodo algum se você voltasse. Há uma pequena discrição que esta casa preferiria não executar com as próprias mãos."), end=True),
    'tallow': N(t("So they are. One finds the smell of mutton fat keeps the young ones humble. How very kind of you to have looked so closely at something that is none of your concern.",
                  "São, de fato. O cheiro de sebo de carneiro mantém os jovens humildes. Que gentileza a sua ter olhado tão de perto para algo que não lhe diz respeito."), [
        O(t("The spoons are pewter as well.", "As colheres também são de estanho."), 'spoons'),
        O(t("Forgive me. I spoke out of turn.", "Perdoe-me. Falei fora de hora."), 'useful', do=['esteem:vesper:+1']),
    ]),
    'spoons': N(t("There are men buried under the east lawn who noticed less than you have. You will come back in a week, and by then you will have forgotten about spoons entirely.",
                  "Há homens enterrados sob o gramado leste que notaram menos do que você. Volte em uma semana, e até lá terá esquecido completamente o assunto das colheres."), end=True),
    'dominate': N(t("How charming. That trick was taught in this room, by me, to the man who taught it to the man who taught it to you. Try again when your grandsire is dust.",
                    "Que encanto. Esse truque foi ensinado nesta sala, por mim, ao homem que o ensinou ao homem que o ensinou a você. Tente de novo quando o avô do seu sangue for pó."), [
        O(t("It was worth the attempt.", "Valia a tentativa."), 'useful', do=['esteem:vesper:+1', 'conscience:+1']),
        O(t("Then I will not waste your evening.", "Então não vou gastar a sua noite."), 'left', do=['esteem:vesper:-2']),
    ]),
    'left': N(t("Of course. Do take an umbrella from the stand; it belonged to a man who also thought he could leave.",
                "Claro. Leve um guarda-chuva do cabide; pertenceu a um homem que também achava que podia ir embora."), end=True),
}, tags=['char:ottoline', 'faction:vesper', 'arc:1', 'kind:arc', 'trigger:talk']))

SCENES.append(S('ottoline_2', 'ottoline', {
    'start': N(t("A clerk of this house, a Mister Lisle, left our employment on Saturday and took with him a ledger bound in green calf. He is hiding in the Sunken Catacombs. It would not be any trouble, one hopes, for the ledger to come home.",
                 "Um escrevente desta casa, um senhor Lisle, deixou o nosso serviço no sábado levando um livro-razão encadernado em couro verde. Está escondido nas Catacumbas Afundadas. Não seria incômodo algum, espera-se, que o livro voltasse para casa."), [
        O(t("What happens to Lisle?", "O que acontece com o Lisle?"), 'lisle'),
        O(t("What is written in it?", "O que está escrito nele?"), 'contents'),
        O(t("Sixty emeralds, before I go down the stairs.", "Sessenta esmeraldas, antes de eu descer as escadas."), 'terms', if_=['esteem>=15'], show=True,
          why=t("[Esteem 15] the House must value you first", "[Estima 15] primeiro a Casa precisa valorizar você")),
        O(t("Find another pair of hands.", "Procure outro par de mãos."), 'refused', do=['flag:ottoline_refused_errand', 'esteem:vesper:-4'], weight='major'),
    ]),
    'lisle': N(t("Mister Lisle has a daughter at a school in Vesper City, which the house pays for. One imagines that will weigh on his decisions far more than anything you say to him.",
                 "O senhor Lisle tem uma filha num colégio em Vesper City, que a casa paga. Imagino que isso pese nas decisões dele muito mais do que qualquer coisa que você lhe diga."), [
        O(t("He walks out alive, or I do not go.", "Ele sai vivo, ou eu não vou."), 'alive', do=['conscience:-1']),
        O(t("Then he will not be a problem.", "Então ele não será um problema."), 'promise', do=['conscience:+1']),
    ]),
    'alive': N(t("How very kind, to spend your bargaining position on a clerk. He may walk as far as he likes, provided it is in a direction I do not have to look at.",
                 "Que gentileza, gastar o seu poder de barganha com um escrevente. Ele pode andar até onde quiser, contanto que seja numa direção para a qual eu não precise olhar."), [
        O(t("Then I will fetch your book.", "Então busco o seu livro."), 'promise'),
    ]),
    'contents': N(t("Laundry. The price of oysters. The names of persons who owe this house money, which is a subject of no interest to anybody of breeding.",
                    "Roupa lavada. O preço das ostras. Os nomes de pessoas que devem dinheiro a esta casa, assunto que não interessa a ninguém de boa criação."), [
        O(t("You have my word I will not read it.", "Tem a minha palavra de que não vou ler."), 'promise', do=['flag:ottoline_promised_unread', 'esteem:vesper:+3'], weight='major'),
        O(t("Laundry does not flee into a catacomb.", "Roupa lavada não foge para uma catacumba."), 'promise'),
    ]),
    'terms': N(t("Sixty. A figure which has been noted, and which will be remembered at a time when you have quite forgotten saying it. It will be brought to you in small coins, as that is what there is.",
                 "Sessenta. Um valor que foi anotado, e que será lembrado numa hora em que você já terá esquecido de tê-lo dito. Será entregue em moedas miúdas, pois é o que há."), [
        O(t("Small coins spend the same.", "Moeda miúda compra igual."), 'promise', do=['flag:ottoline_hard_terms', 'give:minecraft:emerald*6', 'esteem:vesper:-2'], weight='major'),
        O(t("Keep them. I will do it for the favour.", "Guarde. Faço pelo favor."), 'promise', do=['esteem:vesper:+4']),
    ]),
    'promise': N(t("Then take the lower stair past the third ossuary, where the water stands to the knee. Bring the book home dry, and do try not to bring home anything that talks.",
                   "Então desça pela escada de baixo, depois do terceiro ossuário, onde a água bate no joelho. Traga o livro para casa seco, e procure não trazer nada que fale."), [
        O(t("Consider it done.", "Considere feito."), 'end', do=['quest.start:relic'], weight='major'),
        O(t("On second thought, no.", "Pensando melhor, não."), 'refused', do=['flag:ottoline_refused_errand', 'esteem:vesper:-6']),
    ]),
    'refused': N(t("How very kind of you to have said so before it was inconvenient. The house will remember your scruples, and will know exactly where they are kept.",
                   "Que gentileza a sua ter dito antes que fosse inconveniente. A casa se lembrará dos seus escrúpulos, e saberá exatamente onde eles ficam guardados."), end=True),
}, tags=['char:ottoline', 'faction:vesper', 'arc:2', 'kind:arc', 'trigger:talk', 'needs:flag:seen_ottoline_1']))

SCENES.append(S('ottoline_3', 'ottoline', {
    'start': N(t("The green ledger lies open on her desk at the last page, and she has not turned up the lamp. One wonders, she says, how much of this you have read already.",
                 "O livro verde está aberto na última página sobre a mesa, e ela não aumentou a luz do lampião. Fica-se curioso, diz ela, para saber quanto disto você já leu."), [
        O(t("Enough. These are bills of sale.", "O bastante. Isto são recibos de venda."), 'bills'),
        O(t("Nothing. I gave you my word.", "Nada. Eu lhe dei a minha palavra."), 'word', if_=['flag:ottoline_promised_unread'], show=True,
          why=t("[Your word] you never promised her that", "[Sua palavra] você nunca lhe prometeu isso")),
        O(t("Your archivist sells names to the Dawn. Is this her doing?", "Sua arquivista vende nomes à Aurora. Isto é obra dela?"), 'calliope', if_=['flag:calliope_sells_names'], show=True,
          why=t("[Calliope's secret] you have nothing on the archivist", "[O segredo de Calliope] você não sabe nada da arquivista")),
    ]),
    'word': N(t("Then you are the first person in ninety years to keep one in this room, and it obliges me to be equally indecent. Read it now. I would rather it came from my hand than from a Cinder clerk.",
                "Então é a primeira pessoa em noventa anos a cumprir uma nesta sala, e isso me obriga a ser igualmente indecente. Leia agora. Prefiro que venha da minha mão a que venha de um escrevente das Cinzas."), [
        O(t("Read the last page.", "Ler a última página."), 'truth'),
    ]),
    'calliope': N(t("Calliope sells the living. I have merely sold the house. We are, one supposes, in complementary trades, and you will oblige me by reading what mine has produced.",
                    "Calliope vende os vivos. Eu apenas vendi a casa. Temos, suponho, ofícios complementares, e você me fará a bondade de ler o que o meu produziu."), [
        O(t("Read the last page.", "Ler a última página."), 'truth'),
    ]),
    'bills': N(t("Every debt owed to House Vesper for two centuries, sold to the Cinder Pact over six winters at eleven on the hundred. The roof, the Cathedral lease, the pensions of the thralls. The signature is mine, and I think it is a very good signature.",
                 "Toda dívida devida à Casa Vesper em dois séculos, vendida ao Pacto de Cinzas ao longo de seis invernos, a onze por cento do valor. O telhado, o arrendamento da Catedral, as pensões dos servos. A assinatura é minha, e acho uma assinatura muito boa."), [
        O(t("You sold them to keep the lights on.", "Você vendeu para manter as luzes acesas."), 'truth'),
    ]),
    'truth': N(t("House Vesper has been dead for six years, and I have been dressing the corpse for dinner. Tonight it will not be any trouble, I hope, to tell me what you intend to do with that.",
                 "A Casa Vesper está morta há seis anos, e eu venho vestindo o cadáver para o jantar. Esta noite não seria incômodo algum, espero, me dizer o que pretende fazer com isso."), [
        O(t("Nothing. Keep dressing it.", "Nada. Continue vestindo o cadáver."), 'kept', do=['flag:ottoline_debts_to_cinder', 'flag:ottoline_secret_kept', 'conscience:-1', 'esteem:vesper:+6'], weight='major'),
        O(t("Give me the page. It goes in the fire.", "Dê-me a página. Vai para o fogo."), 'burned', do=['flag:ottoline_debts_to_cinder', 'flag:ottoline_ledger_burned', 'esteem:vesper:+3', 'ripple:4d:set_ottoline_collector_due'], weight='major'),
        O(t("The Prince will read it before dawn.", "O Príncipe vai ler isto antes do amanhecer."), 'exposed', do=['flag:ottoline_debts_to_cinder', 'flag:ottoline_exposed', 'conscience:+2', 'esteem:vesper:-10', 'rumour:ottoline_bankrupt'], weight='defining',
          confirm=t("The Prince will have her head and remember who brought it. This cannot be undone.", "O Príncipe terá a cabeça dela e se lembrará de quem a trouxe. Isso não pode ser desfeito.")),
    ]),
    'kept': N(t("How very kind. I shall order more tallow, and I shall owe you, which in this house is the only form of wealth left that is still accepted at table.",
                "Que gentileza. Vou encomendar mais sebo, e vou lhe dever, que nesta casa é a única forma de riqueza ainda aceita à mesa."), end=True),
    'burned': N(t("It curls from the corner first, and she watches her own name go brown. The Cinder keep copies of everything they buy, she says, and they will not thank you for making ours the inferior one.",
                  "Enrola primeiro pelo canto, e ela vê o próprio nome escurecer. O Pacto guarda cópia de tudo o que compra, diz ela, e não vai lhe agradecer por ter feito da nossa a inferior."), end=True),
    'exposed': N(t("How very kind of you to have told me first. It gives a woman time to choose her earrings.",
                   "Que gentileza a sua ter me avisado antes. Dá tempo a uma mulher de escolher os brincos."), end=True),
}, tags=['char:ottoline', 'faction:vesper', 'arc:3', 'kind:arc', 'trigger:talk', 'needs:flag:seen_ottoline_2']))

SCENES.append(S('ottoline_4a', 'ottoline', {
    'start': N(t("There is beeswax in the sconces tonight. You will notice it because you notice things, and you will say nothing because you have been so very good at saying nothing.",
                 "Esta noite há cera de abelha nas arandelas. Você vai notar, porque nota as coisas, e não vai dizer nada, porque tem tido tanto talento para não dizer nada."), [
        O(t("How did you afford it?", "Como pagou por isso?"), 'afford'),
        O(t("I came for what I am owed.", "Vim buscar o que me é devido."), 'owed'),
        O(t("You called me once a curiosity.", "Uma vez a senhora me chamou de raridade."), 'curio', if_=['flag:ottoline_noticed_tallow'], show=True,
          why=t("[The tallow] you never remarked on her candles", "[O sebo] você nunca comentou sobre as velas dela")),
    ]),
    'afford': N(t("I sold my coffin. The good one, walnut, with the brass feet. I now sleep in pine like a parishioner, and I find that nobody has noticed.",
                  "Vendi o meu caixão. O bom, de nogueira, com os pés de latão. Agora durmo em pinho como uma paroquiana, e descobri que ninguém notou."), [
        O(t("Keep the candles. Owe me later.", "Fique com as velas. Me deva depois."), 'later', do=['esteem:vesper:+5', 'conscience:-1'], weight='major'),
        O(t("Then I will take what is left.", "Então levo o que sobrou."), 'owed'),
    ]),
    'owed': N(t("The signet of the Seneschals. It opens every door in the house and settles no bill whatever, which makes it the most honest thing I own.",
                "O sinete dos Senescais. Abre todas as portas da casa e não paga conta alguma, o que faz dele a coisa mais honesta que possuo."), [
        O(t("It will do.", "Serve."), 'taken', do=['give:noctis:sanguine_signet*1', 'esteem:vesper:-2'], weight='major'),
        O(t("Keep it. It suits you better.", "Fique com ele. Combina mais com a senhora."), 'later', do=['esteem:vesper:+6']),
    ]),
    'curio': N(t("I withdraw it. A curiosity is kept behind glass, and you knew what my candles cost and let me go on lighting them. A house in Vesper Town needs an escort for its last silver, and I would trust nobody else with it.",
                 "Retiro o que disse. Raridade se guarda atrás de vidro, e você sabia quanto custavam as minhas velas e me deixou continuar acendendo. Uma casa em Vesper Town precisa de escolta para a sua última prataria, e eu não a confiaria a mais ninguém."), [
        O(t("I will walk it there.", "Eu levo até lá."), 'end', do=['quest.start:escort', 'esteem:vesper:+3'], weight='major'),
        O(t("Not tonight.", "Esta noite, não."), 'later'),
    ]),
    'taken': N(t("Wear it on the left hand. On the right it means you intend to marry me, and I am in no position to support anybody.",
                 "Use na mão esquerda. Na direita significa que pretende se casar comigo, e não estou em condições de sustentar ninguém."), end=True),
    'later': N(t("How very kind. I shall enter it under debts, between the glazier and God. It is the only line on that page I hope never to strike through.",
                 "Que gentileza. Vou lançar nas dívidas, entre o vidraceiro e Deus. É a única linha dessa página que espero nunca riscar."), end=True),
}, tags=['char:ottoline', 'faction:vesper', 'arc:4a', 'kind:arc', 'trigger:talk', 'needs:flag:seen_ottoline_3', 'needs:flag:ottoline_secret_kept']))

SCENES.append(S('ottoline_4b', 'ottoline', {
    'start': N(t("The room has been stripped to the plaster, and she sits on the last chair in pearl earrings. The Prince has granted me the sunrise, she says. It is customary to have a witness, and nobody I know will come.",
                 "A sala foi despida até o reboco, e ela está sentada na última cadeira, com brincos de pérola. O Príncipe me concedeu o amanhecer, diz. É costume ter uma testemunha, e ninguém que eu conheça virá."), [
        O(t("I will stand with you.", "Fico com a senhora."), 'witness', do=['flag:ottoline_sunrise_witnessed', 'conscience:-1', 'quest.start:funeral'], weight='major'),
        O(t("You earned this alone.", "A senhora ganhou isto sozinha."), 'alone', do=['conscience:+1']),
        O(t("There is a ship at the coast that asks no names.", "Há um navio na costa que não pergunta nomes."), 'exile', if_=['item:minecraft:emerald*24'], show=True,
          why=t("[24 emeralds] passage is not free", "[24 esmeraldas] passagem não sai de graça")),
    ]),
    'witness': N(t("Then when it is done, take what remains to the east lawn and put it with the men who noticed things. Do not say anything gracious over me. I should hear it, and be mortified.",
                   "Então, quando terminar, leve o que sobrar para o gramado leste e ponha junto dos homens que notavam as coisas. Não diga nada bonito sobre mim. Eu ouviria, e morreria de vergonha."), end=True),
    'alone': N(t("Yes. I rather think I did. How very kind of you to say the one thing tonight that was not a lie.",
                 "Sim. Acho que ganhei. Que gentileza a sua dizer a única coisa esta noite que não foi mentira."), end=True),
    'exile': N(t("You would pay for the woman you destroyed. That is either the most Vesper thing I have ever heard or the least, and I cannot decide which would insult you more.",
                 "Você pagaria pela mulher que destruiu. É a coisa mais Vesper que já ouvi, ou a menos, e não consigo decidir qual das duas ofenderia mais."), [
        O(t("Pay the captain and go.", "Pague o capitão e vá."), 'sailed', do=['take:minecraft:emerald*24', 'flag:ottoline_exiled', 'conscience:-1'], weight='major'),
        O(t("I take it back.", "Retiro a oferta."), 'alone', do=['conscience:+1']),
    ]),
    'sailed': N(t("She takes off the pearl earrings and leaves them on the chair. One does not pay a debt that size, she says at the door; one simply lives a very long time in its direction.",
                  "Ela tira os brincos de pérola e os deixa sobre a cadeira. Não se paga uma dívida desse tamanho, diz já à porta; vive-se apenas muito tempo na direção dela."), end=True),
}, tags=['char:ottoline', 'faction:vesper', 'arc:4b', 'kind:arc', 'trigger:talk', 'needs:flag:seen_ottoline_3', 'needs:flag:ottoline_exposed']))

SCENES.append(S('ottoline_4c', 'ottoline', {
    'start': N(t("A gentleman from the Cinder Pact has been sitting in my hall since midnight, leaving soot on the upholstery. He would like to know who burned a page of his property, and I have told him it would not be any trouble to ask you.",
                 "Um cavalheiro do Pacto de Cinzas está sentado no meu saguão desde a meia-noite, sujando o estofado de fuligem. Gostaria de saber quem queimou uma página de propriedade dele, e eu lhe disse que não seria incômodo algum perguntar a você."), [
        O(t("Tell him it was me.", "Diga a ele que fui eu."), 'me', do=['esteem:vesper:+4', 'conscience:-1'], weight='major'),
        O(t("Tell him it was Lisle.", "Diga a ele que foi o Lisle."), 'lisle', do=['conscience:+2', 'esteem:vesper:+1'], weight='major'),
        O(t("[House Vesper] Let me receive him as family.", "[Casa Vesper] Deixe que eu o receba como alguém da família."), 'family', if_=['line:vesper'], show=True,
          why=t("[House Vesper] only your own blood may speak for the house", "[Casa Vesper] só o próprio sangue fala pela casa")),
    ]),
    'me': N(t("Then he will come back with friends and a receipt, and you will be at the gate when he does. Vesper pays for its friends in the only currency left to it, which is standing beside them.",
              "Então ele voltará com amigos e um recibo, e você estará no portão quando voltar. Vesper paga os seus amigos com a única moeda que lhe resta, que é ficar ao lado deles."), [
        O(t("I will be at the gate.", "Estarei no portão."), 'end', do=['quest.start:defence', 'flag:ottoline_collector_refused'], weight='major'),
        O(t("Then I will pay his receipt myself.", "Então pago o recibo do meu bolso."), 'paid', if_=['item:noctis:cinder_opal*3'], show=True,
          why=t("[3 cinder opals] the Pact takes no other coin", "[3 opalas de cinzas] o Pacto não aceita outra moeda")),
    ]),
    'paid': N(t("He weighs the opals in his palm, bites one, and leaves without wiping his feet. I have never seen this house bought back before. It is extremely vulgar, and I should like to watch it again.",
                "Ele pesa as opalas na palma, morde uma e sai sem limpar os pés. Nunca vi esta casa ser comprada de volta. É extremamente vulgar, e eu gostaria de assistir de novo."), [
        O(t("Another time.", "Outra hora."), 'end', do=['take:noctis:cinder_opal*3', 'esteem:vesper:+8']),
    ]),
    'lisle': N(t("Mister Lisle, whose daughter is at school in the city. How very kind of you to have chosen somebody who cannot argue back.",
                 "O senhor Lisle, cuja filha estuda na cidade. Que gentileza a sua ter escolhido alguém que não pode contestar."), end=True),
    'family': N(t("Spoken by the blood, a debt becomes a feud, and the Cinder do not buy feuds at any price. He will leave before the clock strikes. Do sit up straight; you are being magnificent in my hall.",
                  "Dita pelo sangue, uma dívida vira rixa, e o Pacto não compra rixas por preço nenhum. Ele vai embora antes que o relógio bata. Endireite as costas; você é a primeira coisa magnífica neste saguão em seis anos."), end=True),
}, tags=['char:ottoline', 'faction:vesper', 'arc:4c', 'kind:arc', 'trigger:talk', 'needs:flag:seen_ottoline_3', 'needs:flag:ottoline_ledger_burned', 'needs:flag:ottoline_collector_due']))
