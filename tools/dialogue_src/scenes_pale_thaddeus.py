"""Pale Dynasty: the arc of Thaddeus Mourne, the Quiet Merchant."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'thaddeus': ('Thaddeus Mourne, the Quiet Merchant', 'pale', 'Whispers, counts in years, writes his prices in breath on glass. He ferries deserters out of the Pale Dynasty.')}
FLAGS = {
    'thaddeus_owed_year': 'The player paid for his first ware with a remembered year instead of coin.',
    'thaddeus_ferries_pale': 'The player knows that Thaddeus rows Pale deserters across the Mirror Lakes and out of the Dynasty.',
    'thaddeus_partner': 'The player took an oar in the ferrying.',
    'thaddeus_extorted': 'The player sells silence about the boats back to Thaddeus.',
    'thaddeus_exposed': 'The player gave the boats to the Dynasty.',
    'thaddeus_last_boat_taken': 'The player brought the last full boat of deserters over the lake.',
    'thaddeus_name_kept': 'After the boats burned, the player took the list of the drowned from Thaddeus and kept it.',
}
RIPPLES = {}
RUMOURS = {'pale_deserters': ("They say fewer come to roll call in the Ivory Keep each winter, and that none of the missing have been found dead.", "Dizem que a cada inverno menos gente responde à chamada na Fortaleza de Marfim, e que nenhum dos ausentes foi achado morto.")}

SCENES.append(S('thaddeus_1', 'thaddeus', {
    'start': N(t("Softly, please. The mirrors here repeat things. I have what you want, and it will cost...",
                 "Baixo, por favor. Os espelhos daqui repetem as coisas. Tenho o que você quer, e vai custar...")
               , [
        O(t("Say the price.", "Diga o preço."), 'glass'),
        O(t("Never mind the price. Show me the wares.", "Esqueça o preço. Mostre a mercadoria."), 'wares', do=['trade', 'esteem:pale:+1']),
        O(t("[Arcanum] Read the price before he writes it.", "[Arcanum] Ler o preço antes que ele o escreva."), 'arcanum', if_=['line:arcanum'], show=True,
          why=t("[Arcanum] only the College reads breath", "[Arcanum] só o Colégio lê um sopro")),
    ]),
    'glass': N(t("He breathes on a pane and writes with one finger: ONE YEAR, NOT OF YOUR LIFE BUT OF YOUR MEMORY, A DULL ONE WILL DO. The letters are gone before you have finished reading.",
                 "Ele bafeja um vidro e escreve com o dedo: UM ANO, NÃO DA SUA VIDA MAS DA SUA MEMÓRIA, SERVE UM SEM GRAÇA. As letras somem antes de você terminar de ler."), [
        O(t("Take the year I was nine.", "Leve o ano em que eu tinha nove."), 'paid', do=['flag:thaddeus_owed_year', 'give:noctis:veil_silver*5', 'conscience:+1'], weight='major'),
        O(t("I will pay in emeralds, like a fool.", "Vou pagar em esmeraldas, como um tolo."), 'coin', if_=['item:minecraft:emerald*16'], show=True,
          why=t("[Emeralds] you need sixteen", "[Esmeraldas] são precisas dezesseis"), do=['take:minecraft:emerald*16', 'give:noctis:veil_silver*5', 'esteem:pale:+2']),
        O(t("I am keeping all my years.", "Vou ficar com todos os meus anos."), 'kept'),
    ], speaker='narrator'),
    'arcanum': N(t("You read it off the air. How rude, and how cheap for you; I cannot charge a man for what he already knows. Take one piece, and never do that in front of a customer.",
                   "Você leu no ar. Que grosseria, e como lhe saiu barato; não posso cobrar de alguém o que já sabe. Leve uma peça, e nunca faça isso diante de um freguês."), [
        O(t("A pleasure doing business.", "Foi um prazer negociar."), 'end', do=['give:noctis:veil_silver*2', 'esteem:pale:+2']),
        O(t("Keep it. I only wanted to know that I could.", "Fique com ela. Eu só queria saber se conseguia."), 'kept', do=['conscience:-1']),
    ]),
    'paid': N(t("Thank you. It had a dog in it, you know. I shall be good to the dog.",
                "Obrigado. Tinha um cachorro dentro, sabia. Vou tratar bem o cachorro."), end=True),
    'coin': N(t("Sixteen. They will be spent within the season and forgotten within three years. Most sensible people prefer to pay with something that stops existing.",
                "Dezesseis. Serão gastas nesta estação e esquecidas em três anos. A maioria das pessoas sensatas prefere pagar com algo que deixa de existir."), end=True),
    'kept': N(t("Then keep them. Come back at eighty, when you have some you would be glad to be rid of.",
                "Então fique com eles. Volte aos oitenta, quando tiver alguns de que se livrará com gosto."), end=True),
    'wares': N(t("A browser. I adore a browser. I have had one gentleman browsing since the reign before last, and he has almost decided.",
                 "Alguém que só olha. Adoro quem só olha. Tenho um cavalheiro olhando desde o reinado retrasado, e ele está quase se decidindo."), end=True),
}, tags=['char:thaddeus', 'faction:pale', 'arc:1', 'kind:arc', 'needs:level>=55']))

SCENES.append(S('thaddeus_2', 'thaddeus', {
    'start': N(t("Night, at the landing on the Mirror Lakes. A flat boat rides low under rolled carpets, and one of the carpets has just coughed. Thaddeus looks at you for a very long time.",
                 "Noite, no atracadouro dos Lagos-espelho. Uma barcaça vai funda sob tapetes enrolados, e um dos tapetes acabou de tossir. Thaddeus olha para você por muito tempo."), [
        O(t("Your carpet has a cold.", "O seu tapete está resfriado."), 'confess', do=['flag:thaddeus_ferries_pale']),
        O(t("I saw nothing and I am going home.", "Não vi nada e estou indo para casa."), 'confess', do=['flag:thaddeus_ferries_pale', 'conscience:-1']),
        O(t("[Night Veil] Go aboard unseen and count them.", "[Véu da Noite] Subir a bordo sem ser visto e contá-los."), 'count', if_=['art:night_veil'], show=True,
          why=t("[Night Veil] you need the art", "[Véu da Noite] você precisa da arte"), do=['flag:thaddeus_ferries_pale']),
    ], speaker='narrator'),
    'count': N(t("Seven. A cook, two archers, a girl of perhaps two hundred, and three who sold their names years ago. You counted them like a man deciding whether to care.",
                 "Sete. Um cozinheiro, dois arqueiros, uma menina de uns duzentos anos e três que venderam o nome há muito. Você os contou como quem decide se vai se importar."), [
        O(t("I have decided.", "Já decidi."), 'choose'),
    ]),
    'confess': N(t("They are tired. That is the whole crime. A person serves four centuries under Vael and one evening finds that they cannot do a fifth, so I take them across and I lose the receipt.",
                   "Eles estão cansados. O crime é só esse. Alguém serve quatro séculos a Vael e uma noite descobre que não aguenta o quinto, então eu atravesso essa gente e perco o recibo."), [
        O(t("How many years have you been doing this?", "Há quantos anos você faz isso?"), 'years'),
        O(t("What is it worth that I say nothing?", "Quanto vale o meu silêncio?"), 'choose'),
    ]),
    'years': N(t("Sixty-eight. Nine hundred and some passengers. I do not remember their faces, on purpose, in case I am ever asked.",
                 "Sessenta e oito. Novecentos e tantos passageiros. Não me lembro dos rostos, de propósito, para o caso de um dia me perguntarem."), [
        O(t("Then you will want another pair of hands.", "Então vai querer mais um par de braços."), 'choose'),
    ]),
    'choose': N(t("Now you know a thing that could hang me in nine different styles. It is customary, at this point, to tell me what sort of person I have been unlucky enough to meet.",
                  "Agora você sabe uma coisa que pode me enforcar de nove maneiras diferentes. É costume, a esta altura, me dizer que tipo de pessoa tive o azar de encontrar."), [
        O(t("The sort that rows. Give me an oar.", "O tipo que rema. Me dê um remo."), 'partner', do=['flag:thaddeus_partner', 'quest.start:escort', 'conscience:-2'], weight='major'),
        O(t("The expensive sort. A tenth of every boat.", "O tipo caro. Um décimo de cada barco."), 'extort', do=['flag:thaddeus_extorted', 'give:noctis:veil_silver*6', 'conscience:+2'], weight='major'),
        O(t("The loyal sort. The Keep will hear of this.", "O tipo leal. O Forte vai saber disto."), 'exposed', weight='defining',
          confirm=t("Thaddeus and everyone now waiting for a boat will be hunted down on your word. This cannot be undone.",
                    "Thaddeus e todos os que esperam por um barco serão caçados por uma palavra sua. Isso não pode ser desfeito."),
          do=['flag:thaddeus_exposed', 'esteem:pale:+10', 'conscience:+3', 'ripple:3d:set_thaddeus_boats_burned']),
    ]),
    'partner': N(t("Muffle the rowlocks with wool. Do not learn their names, and do not be kind to them until the far shore; kindness makes people cry, and crying carries over water.",
                   "Abafe as forquetas com lã. Não aprenda os nomes deles e não seja gentil antes da outra margem; gentileza faz as pessoas chorarem, e choro corre longe na água."), end=True),
    'extort': N(t("He breathes on the lantern glass and writes the sum, then lets you watch it fade. So a cook will wait another year for a seat. I thought you should see which thing you bought.",
                  "Ele bafeja o vidro da lanterna, escreve a quantia e deixa você vê-la sumir. Então um cozinheiro vai esperar mais um ano por um lugar. Achei que você devia ver o que comprou."), end=True),
    'exposed': N(t("Ah. He goes to the boat and begins, quietly, to wake them. When you look back from the path he is not running; he is handing each of them a blanket.",
                   "Ah. Ele vai até o barco e começa, em silêncio, a acordá-los. Quando você olha para trás, da trilha, ele não está fugindo; está entregando uma manta a cada um."), end=True, speaker='narrator'),
}, tags=['char:thaddeus', 'faction:pale', 'arc:2', 'kind:arc', 'needs:flag:seen_thaddeus_1']))

SCENES.append(S('thaddeus_3', 'thaddeus', {
    'start': N(t("A tracker has found the landing. She is young, she is Pale, she is asleep in my back room with a sleeping draught in her, and she wakes in an hour. I find I require a second opinion.",
                 "Uma rastreadora achou o atracadouro. É jovem, é Pálida, está dormindo no meu quarto dos fundos com um sonífero no sangue, e acorda em uma hora. Descubro que preciso de uma segunda opinião."), [
        O(t("The lake is deep. You know what I mean.", "O lago é fundo. Você sabe o que quero dizer."), 'deep', do=['conscience:+2']),
        O(t("Ask her how many years she has served.", "Pergunte a ela há quantos anos ela serve."), 'ask', do=['conscience:-1']),
        O(t("[Dominate] She will wake remembering a different shore.", "[Dominar] Ela vai acordar lembrando de outra margem."), 'dominate', if_=['art:dominate'], show=True,
          why=t("[Dominate] you need the art", "[Dominar] você precisa da arte")),
        O(t("[Partner] I will take her over myself, as cargo.", "[Sócio] Eu mesmo a levo, como carga."), 'cargo', if_=['flag:thaddeus_partner'], show=True,
          why=t("[Partner] you never took an oar", "[Sócio] você nunca pegou num remo"), do=['esteem:pale:+2']),
    ]),
    'deep': N(t("Very. Sixty-eight years and I have never put anyone under it. I had hoped to be talked out of that record ending tonight, and you have been no help at all.",
                "Muito. Sessenta e oito anos e nunca pus ninguém lá embaixo. Eu esperava que me convencessem a não acabar com essa marca hoje, e você não ajudou em nada."), [
        O(t("Then it ends tonight. I will do it.", "Então acaba hoje. Eu faço."), 'drowned', do=['conscience:+3', 'grudge:+4'], weight='major'),
        O(t("Then keep your record. Ask her first.", "Então fique com a sua marca. Antes, pergunte a ela."), 'ask'),
    ]),
    'ask': N(t("She wakes, and he asks. She takes so long to answer that the candle needs trimming. Then she says: three hundred and eighty-one, sir. Is there room?",
               "Ela acorda, e ele pergunta. Demora tanto para responder que é preciso aparar a vela. Então diz: trezentos e oitenta e um, senhor. Tem lugar?"), [
        O(t("There is room.", "Tem lugar."), 'room', do=['esteem:pale:+2', 'rumour:pale_deserters']),
        O(t("It could be a trick. Bind her hands for the crossing.", "Pode ser truque. Amarre as mãos dela na travessia."), 'bound', do=['rumour:pale_deserters']),
    ], speaker='narrator'),
    'dominate': N(t("Efficient. She will report an empty landing and feel vaguely proud of herself. I notice that we have just done to her what she is all day doing for Vael.",
                    "Eficiente. Ela vai relatar um atracadouro vazio e sentir um orgulho vago. Reparo que acabamos de fazer com ela o que ela passa o dia fazendo para Vael."), [
        O(t("It keeps the boats going.", "Mantém os barcos andando."), 'end', do=['conscience:+1', 'esteem:pale:+1']),
        O(t("Undo it, and ask her.", "Desfaça, e pergunte a ela."), 'ask', do=['conscience:-1']),
    ]),
    'cargo': N(t("Rolled in the good carpet, then. Be careful of the corners; the carpet is older than the Keep, and she is older than the carpet.",
                 "Enrolada no tapete bom, então. Cuidado com as pontas; o tapete é mais velho que o Forte, e ela é mais velha que o tapete."), end=True),
    'drowned': N(t("It takes less time than he had feared. Afterwards he breathes on the window and writes something, and for the first time it is not a price. He wipes it off before you can read it.",
                   "Leva menos tempo do que ele temia. Depois ele bafeja a janela e escreve alguma coisa, e pela primeira vez não é um preço. Apaga antes que você consiga ler."), end=True, speaker='narrator'),
    'room': N(t("There is always room. That is the one lie of my trade, and I have spent sixty-eight years making it true.",
                "Sempre tem lugar. É a única mentira do meu ofício, e passei sessenta e oito anos fazendo com que seja verdade."), end=True),
    'bound': N(t("Loosely, then. She holds out her wrists before you have found the cord, which tells you what the first three centuries were like.",
                 "Sem apertar, então. Ela estende os pulsos antes de você achar a corda, o que diz tudo sobre os três primeiros séculos."), end=True, speaker='narrator'),
}, tags=['char:thaddeus', 'faction:pale', 'arc:3', 'kind:arc', 'needs:flag:seen_thaddeus_2', 'needs:!flag:thaddeus_exposed']))

SCENES.append(S('thaddeus_4a', 'thaddeus', {
    'start': N(t("This is the last boat. Forty-one passengers, and after them the landing is known and finished. I am too well watched to row it. You are not.",
                 "Este é o último barco. Quarenta e um passageiros, e depois deles o atracadouro está descoberto e acabado. Sou vigiado demais para remar. Você não."), [
        O(t("I will take them over.", "Eu levo essa gente."), 'row'),
        O(t("Come with them.", "Venha com eles."), 'come', if_=['esteem>=25'], show=True,
          why=t("[Esteem 25] he does not take such advice from a customer", "[Estima 25] ele não aceita esse conselho de um freguês")),
        O(t("Not tonight. It smells like a trap.", "Hoje não. Isso cheira a armadilha."), 'wait', do=['esteem:pale:-2']),
    ]),
    'wait': N(t("It always smells like that; it is a lake. Come back when your nose has made up its mind. They have waited four hundred years and can manage a week.",
                "Sempre cheira assim; é um lago. Volte quando o seu nariz se decidir. Eles esperaram quatrocentos anos e aguentam uma semana."), end=True),
    'row': N(t("Halfway over, the ice starts to sing and the passengers go rigid. In the water under the boat your reflection has stopped rowing and is looking at them, one by one, as if taking names.",
               "No meio da travessia o gelo começa a cantar e os passageiros ficam rígidos. Na água sob o barco, o seu reflexo parou de remar e olha para eles, um por um, como quem anota nomes."), [
        O(t("Keep rowing and talk loudly about nothing.", "Continuar remando e falar alto de bobagens."), 'over', do=['flag:thaddeus_last_boat_taken', 'quest.complete:escort', 'conscience:-2', 'esteem:pale:+4'], weight='major'),
        O(t("Break the reflection with the oar.", "Quebrar o reflexo com o remo."), 'broke', do=['flag:thaddeus_last_boat_taken', 'quest.complete:escort', 'grudge:+3'], weight='major'),
    ], speaker='narrator'),
    'come': N(t("And go where nobody owes me anything? He breathes on the glass, writes what it would cost him to leave, and looks at the sum until it fades. It appears to have come down in price.",
                "E ir para onde ninguém me deve nada? Ele bafeja o vidro, escreve quanto lhe custaria partir e olha para a quantia até ela sumir. Parece que baixou de preço."), [
        O(t("Get in the boat, Thaddeus.", "Entre no barco, Thaddeus."), 'row'),
    ]),
    'over': N(t("On the far shore they do not cheer. A cook sits down on the stones and says his own name aloud, to hear whether it still works.",
                "Na outra margem ninguém festeja. Um cozinheiro se senta nas pedras e diz o próprio nome em voz alta, para ver se ainda funciona."), end=True, speaker='narrator'),
    'broke': N(t("The face in the water shatters and reassembles with its eyes on you instead. All forty-one get across. Something on the Ivory side now knows exactly whom to thank.",
                 "O rosto na água se estilhaça e se refaz com os olhos em você. Os quarenta e um atravessam. Alguma coisa do lado de Marfim agora sabe exatamente a quem agradecer."), end=True, speaker='narrator'),
}, tags=['char:thaddeus', 'faction:pale', 'arc:4a', 'kind:arc', 'needs:flag:seen_thaddeus_3', 'needs:!flag:thaddeus_extorted']))

SCENES.append(S('thaddeus_4b', 'thaddeus', {
    'start': N(t("The landing is black posts and boiled ice. Among the mirrors of the ruined shop one pane is still whole, and on it, when you breathe, old handwriting comes up: a column of prices, all paid.",
                 "O atracadouro são estacas pretas e gelo fervido. Entre os espelhos da loja em ruínas ainda há um vidro inteiro, e nele, quando você bafeja, sobe uma letra antiga: uma coluna de preços, todos pagos."), [
        O(t("Breathe on it again, lower down.", "Bafejar de novo, mais embaixo."), 'list'),
        O(t("Break the glass.", "Quebrar o vidro."), 'broken', do=['conscience:+2']),
        O(t("[Catacomb Shroud] Ask the dead under the ice who is owed.", "[Mortalha das Catacumbas] Perguntar aos mortos sob o gelo a quem se deve."), 'dead', if_=['art:catacomb_shroud'], show=True,
          why=t("[Catacomb Shroud] you need the art", "[Mortalha das Catacumbas] você precisa da arte")),
    ], speaker='narrator'),
    'list': N(t("Names. The man who refused to remember a single face wrote down all nine hundred and six, small, at the bottom of the pane. The last line says: and one customer, who knew the price.",
                "Nomes. O homem que se recusava a lembrar de um rosto que fosse anotou todos os novecentos e seis, miúdo, ao pé do vidro. A última linha diz: e um freguês, que sabia o preço."), [
        O(t("Copy them out and keep them.", "Copiá-los e guardá-los."), 'kept', do=['flag:thaddeus_name_kept', 'conscience:-2'], weight='major'),
        O(t("Sell the list to the Dynasty.", "Vender a lista à Dinastia."), 'sold', do=['give:noctis:veil_silver*10', 'esteem:pale:+5', 'conscience:+3', 'grudge:+5'], weight='major'),
    ], speaker='narrator'),
    'dead': N(t("The answer comes up through your feet in a whisper you know. Nobody is owed, he says. That was the point of the trade.",
                "A resposta sobe pelos seus pés num sussurro que você conhece. Não se deve nada a ninguém, diz ele. Era esse o sentido do negócio."), [
        O(t("Then let me at least keep the names.", "Então me deixe ao menos guardar os nomes."), 'kept', do=['flag:thaddeus_name_kept', 'conscience:-1']),
        O(t("Leave him to his lake.", "Deixá-lo com o lago dele."), 'end', do=['esteem:pale:+1']),
    ]),
    'broken': N(t("It comes apart easily. For a moment every shard fogs at once, from the inside.",
                  "Ele se desfaz com facilidade. Por um instante, todos os cacos embaçam ao mesmo tempo, por dentro."), end=True, speaker='narrator'),
    'kept': N(t("It takes until dawn. Nine hundred people are alive somewhere because of a man who never once raised his voice.",
                "Leva até o amanhecer. Novecentas pessoas estão vivas em algum lugar por causa de um homem que nunca levantou a voz."), end=True, speaker='narrator'),
    'sold': N(t("The Keep pays promptly and without haggling. You had not known until now how much you would have liked them to haggle.",
                "O Forte paga na hora e sem regatear. Até agora você não sabia o quanto gostaria que tivessem regateado."), end=True, speaker='narrator'),
}, tags=['char:thaddeus', 'faction:pale', 'arc:4b', 'kind:arc', 'needs:flag:seen_thaddeus_2', 'needs:flag:thaddeus_exposed']))

SCENES.append(S('thaddeus_4c', 'thaddeus', {
    'start': N(t("Your tenth. He slides a purse across without looking up. It has been two years; the cook died waiting, in the second winter. I mention it only so that the accounts are complete.",
                 "O seu décimo. Ele empurra uma bolsa sem levantar os olhos. Faz dois anos; o cozinheiro morreu esperando, no segundo inverno. Só menciono para que as contas fiquem completas."), [
        O(t("Take the purse.", "Pegar a bolsa."), 'took', do=['give:noctis:veil_silver*12', 'conscience:+2']),
        O(t("Put it toward seats.", "Ponha isso em lugares no barco."), 'seats', do=['unflag:thaddeus_extorted', 'conscience:-2', 'esteem:pale:+3'], weight='major'),
        O(t("[Conscience] Give back all of it, with interest.", "[Consciência] Devolver tudo, com juros."), 'all', if_=['conscience<=-10', 'item:noctis:veil_silver*12'], show=True,
          why=t("[Conscience] a kinder person, with twelve veil silver", "[Consciência] alguém mais brando, com doze pratas do Véu"), do=['take:noctis:veil_silver*12', 'unflag:thaddeus_extorted', 'esteem:pale:+6'], weight='major'),
    ]),
    'took': N(t("Of course. He breathes on the glass and writes your name, and under it, very neatly, the number of years he thinks you have left.",
                "Claro. Ele bafeja o vidro e escreve o seu nome e, embaixo, com muito capricho, o número de anos que acha que lhe restam."), end=True),
    'seats': N(t("Seven seats. I shall tell them a benefactor paid. I shall leave out the part where it was also the robber; people travel better with a simple story.",
                 "Sete lugares. Vou dizer que um benfeitor pagou. Vou omitir a parte em que ele era também o ladrão; as pessoas viajam melhor com uma história simples."), end=True),
    'all': N(t("Sixty-eight years in trade and I have never once received a refund. I do not know what form to use.",
               "Sessenta e oito anos de comércio e nunca recebi um reembolso. Não sei que formulário se usa."), end=True),
}, tags=['char:thaddeus', 'faction:pale', 'arc:4c', 'kind:arc', 'needs:flag:seen_thaddeus_3', 'needs:flag:thaddeus_extorted']))

FLAGS['thaddeus_boats_burned'] = 'Days after the player exposed him, the landing on the Mirror Lakes was burned with the boats and Thaddeus in it.'
