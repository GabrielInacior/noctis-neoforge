"""Court of Thorns: the arc of Isaure Quill, mortal-born bladewright, who says honoured guest, of course to everyone and cuts keys into their jewellery."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'isaure': ('Isaure Quill, Bladewright', 'thorns', 'mortal-born thrall smith; servile cheer over a steel core, honoured guest of course; forges keys into thorn brooches to free the garden thralls')}
FLAGS = {
    'isaure_met': 'The player has been served at Isaure\'s forge in Thorn Court.',
    'isaure_kind': 'The player spoke to Isaure as a person at the first meeting.',
    'isaure_frees_thralls': 'The player knows that Isaure\'s thorn brooches are keys for freeing the garden thralls.',
    'isaure_courier': 'The player agreed to carry Isaure\'s key brooches into the gardens.',
    'isaure_silent': 'The player learned about the keys and promised only silence.',
    'isaure_exodus': 'The player chose to walk the last garden thralls out of the city unseen.',
    'isaure_rising': 'The player chose to arm the garden thralls with silver and raise them against the Court.',
    'isaure_stays': 'The player told Isaure to stop while she is still alive, and she stayed at her bench.',
    'isaure_named_dead': 'The player read the names of the thralls who died in the rising.',
}
RIPPLES = {}
RUMOURS = {
    'thralls_keys': ("The brooches the garden thralls wear open locks, and the locks have started opening.", "Os broches dos servos do jardim abrem fechaduras, e as fechaduras começaram a abrir."),
    'court_wine_numb': ("Nobody in Thorn Court has lost their temper in thirty years, and some of us have started looking at the wine.", "Ninguém na Corte de Espinhos perde a calma há trinta anos, e tem gente começando a olhar para o vinho."),
    'player_mercy': ("There is somebody walking around Gehena who lets people live. Nobody knows what to charge them.", "Tem alguém andando por Gehena que deixa as pessoas vivas. Ninguém sabe quanto cobrar."),
}

# ------------------------------------------------------------------ 1: the fitting
SCENES.append(S('isaure_1', 'isaure', {
    'start': N(t("A blade for the hip, a blade for the boot, or a blade for a relative? Honoured guest, of course. I say honoured guest to everybody, it saves me finding out which of you flogs for a mistake.",
                 "Uma lâmina para a cintura, uma para a bota ou uma para um parente? Claro, visita ilustre. Chamo todo mundo de visita ilustre, assim não preciso descobrir qual de vocês manda açoitar por engano."), [
        O(t("I do not flog. What do they call you when nobody is listening?", "Eu não açoito. Como chamam você quando ninguém está ouvindo?"), 'name', do=['flag:isaure_met', 'flag:isaure_kind', 'conscience:-1', 'esteem:+3']),
        O(t("Then say it lower, and measure my hand.", "Então diga mais baixo, e meça a minha mão."), 'measure', do=['flag:isaure_met']),
        O(t("[Ruthless] Kneel while you take the order.", "[Implacável] De joelhos para anotar o pedido."), 'kneel', if_=['conscience>=2'], show=True,
          why=t("[Ruthless] it would not come naturally to you yet", "[Implacável] isso ainda não sairia natural de você"), do=['flag:isaure_met', 'conscience:+1', 'esteem:thorns:+2', 'grudge:+5']),
    ]),
    'name': N(t("Isaure. It was my mother's, and she was nobody's either. How strange, you have made me say it, and now I shall have to charge you more.",
                "Isaure. Era o nome da minha mãe, que também não era de ninguém. Que estranho, você me fez dizer, e agora vou ter de cobrar mais caro."), [
        O(t("Charge me.", "Pode cobrar."), 'brooch', do=['esteem:+2']),
        O(t("Nobody's? Who owns the forge?", "De ninguém? E a forja é de quem?"), 'forge'),
    ]),
    'measure': N(t("A good hand, it closes a little early. You strike before you have decided to, and I can weight a grip so it gives you half a second to change your mind. Most clients ask me to take the half second out.",
                   "Boa mão, fecha um pouco cedo. Você golpeia antes de ter decidido, e posso pôr peso no cabo para lhe dar meio segundo de mudar de ideia. A maioria pede que eu tire o meio segundo."), [
        O(t("Leave it in.", "Deixe o meio segundo."), 'brooch', do=['conscience:-1']),
        O(t("Take it out.", "Tire."), 'out', do=['conscience:+1']),
    ]),
    'kneel': N(t("Honoured guest, of course. From down here I can see the buckle on your left boot is about to give. I shall not mention it.",
                 "Claro, visita ilustre. Daqui de baixo dá para ver que a fivela da sua bota esquerda está para arrebentar. Não vou dizer nada."), end=True),
    'brooch': N(t("Come back when it is tempered. And take a thorn brooch for the collar, they are free with every blade, I make an enormous number of them.",
                  "Volte quando estiver temperada. E leve um broche de espinho para a gola, vão de brinde com toda lâmina, eu faço uma quantidade enorme deles."), end=True),
    'forge': N(t("The Countess owns the forge, the anvil, the coal and the two arms I work it with. I own the hour after the bell. You would be astonished what fits in an hour.",
                 "A Condessa é dona da forja, da bigorna, do carvão e dos dois braços com que trabalho. Eu sou dona da hora depois do sino. Você se espantaria com o que cabe numa hora."), end=True),
    'out': N(t("Honoured guest, of course. It will be a perfect sword, and I will not ask after whoever it meets.",
               "Claro, visita ilustre. Vai ser uma espada perfeita, e não vou perguntar por quem cruzar com ela."), end=True),
}, tags=['char:isaure', 'faction:thorns', 'arc:1', 'kind:arc', 'needs:level>=55']))

# ------------------------------------------------------------------ 2: the brooch
SCENES.append(S('isaure_2', 'isaure', {
    'start': N(t("You broke the pin on your brooch and it did not break, it unfolded, and now there are three neat teeth where the thorns were. You bring it back to the forge. Isaure looks at it for a long while and does not put the hammer down.",
                 "O alfinete do seu broche quebrou e não quebrou, se desdobrou, e agora há três dentes certinhos onde estavam os espinhos. Você leva o broche de volta à forja. Isaure olha para ele por muito tempo e não solta o martelo."), [
        O(t("This is a key.", "Isto é uma chave."), 'key', do=['flag:isaure_frees_thralls']),
        O(t("It seems to be faulty. I would like a duller one.", "Parece estar com defeito. Quero um mais sem graça."), 'faulty', do=['flag:isaure_frees_thralls', 'esteem:+4']),
        O(t("[Dominate] Tell me what it opens.", "[Dominar] Diga o que isto abre."), 'forced', if_=['art:dominate'], show=True,
          why=t("[Dominate] you need the art", "[Dominar] você precisa da arte"), do=['flag:isaure_frees_thralls', 'conscience:+1', 'grudge:+10']),
    ], speaker='narrator'),
    'key': N(t("It opens the dormitory in the east garden, where they lock the thralls at dawn so the roses have something warm to drink. Sixty-three have walked out in four years, wearing my work on their collars past a hundred guards. So now you decide whether I finish this sentence alive.",
               "Abre o dormitório do jardim leste, onde trancam os servos ao amanhecer para as rosas terem o que beber de morno. Sessenta e três saíram em quatro anos, com o meu trabalho na gola, passando por cem guardas. Então agora você decide se eu termino esta frase com vida."), [
        O(t("Give me a dozen. Nobody searches someone like me.", "Me dê uma dúzia. Ninguém revista alguém como eu."), 'courier', do=['flag:isaure_courier', 'quest.start:escort', 'conscience:-1', 'esteem:+8'], weight='major'),
        O(t("I never saw it. That is all you get from me.", "Eu nunca vi isso. É só o que você tem de mim."), 'silent', do=['flag:isaure_silent']),
        O(t("Metal costs. I have iron to spare.", "Metal custa. Tenho ferro sobrando."), 'iron', if_=['item:minecraft:iron_ingot*16'], show=True,
          why=t("[Item] you need 16 iron ingots", "[Item] você precisa de 16 lingotes de ferro"), do=['take:minecraft:iron_ingot*16', 'flag:isaure_courier', 'conscience:-1', 'esteem:+10', 'rumour:thralls_keys'], weight='major'),
    ]),
    'faulty': N(t("...Honoured guest, of course. A duller one. You are the first of them in four years to be stupid on purpose, and I could weep on the anvil.",
                  "...Claro, visita ilustre. Um mais sem graça. Em quatro anos você é a primeira criatura deles a se fazer de boba de propósito, e eu seria capaz de chorar em cima da bigorna."), [
        O(t("How many dull ones can you make by Sunday? I will deliver them.", "Quantos sem graça dá para fazer até domingo? Eu entrego."), 'courier', do=['flag:isaure_courier', 'quest.start:escort', 'conscience:-1'], weight='major'),
        O(t("Then stay dry. I was never here.", "Então fique de olho seco. Eu nunca estive aqui."), 'silent', do=['flag:isaure_silent']),
    ]),
    'forced': N(t("The dormitory in the east garden. The words come out of Isaure one at a time, like teeth, and when the last is out there is nothing cheerful left in the face at all. Honoured guest. Of course.",
                  "O dormitório do jardim leste. As palavras saem de Isaure uma a uma, feito dentes, e quando sai a última não resta nada de alegre naquele rosto. Visita ilustre. Claro."), end=True, speaker='narrator'),
    'courier': N(t("Wear one, carry the rest, and pay compliments to every guard you pass. Guilt walks quickly. Vanity stops to be admired, so be vain.",
                   "Use um, carregue o resto e elogie cada guarda por quem passar. A culpa anda depressa. A vaidade para para ser admirada, então tenha vaidade."), end=True),
    'silent': N(t("Silence is a fair price, it is what most of them paid for me. Your sword is ready. I left the half second in.",
                  "Silêncio é um preço justo, foi o que a maioria pagou por mim. A sua espada está pronta. Deixei o meio segundo."), end=True),
    'iron': N(t("Sixteen bars is a hundred and ninety doors. I want you to know that I did that sum before you had finished putting them down.",
                "Dezesseis barras são cento e noventa portas. Quero que saiba que fiz essa conta antes de você terminar de pôr no balcão."), end=True),
}, tags=['char:isaure', 'faction:thorns', 'arc:2', 'kind:arc', 'needs:level>=55', 'needs:flag:seen_isaure_1']))

# ------------------------------------------------------------------ 3: the last forty
SCENES.append(S('isaure_3', 'isaure', {
    'start': N(t("Forty left in the east garden, and a new padlock coming on Saturday that no brooch of mine will turn. So it is this week or it is never. Sit down, you are going to help me be very polite.",
                 "Restam quarenta no jardim leste, e no sábado chega um cadeado novo que nenhum broche meu vai girar. Então é esta semana ou é nunca. Sente, você vai me ajudar a ter muito bons modos."), [
        O(t("The nobles are dosed. On the first of the month they would not look up for a fire.", "Os nobres vivem dopados. No dia primeiro, não levantariam os olhos nem para um incêndio."), 'wine', if_=['flag:fenwick_wine_docile'], show=True,
          why=t("[Knows the wine] you do not know what keeps the Court so calm", "[Conhece o vinho] você não sabe o que mantém a Corte tão calma"), do=['esteem:+4']),
        O(t("Verbena knows about the keys. I told her.", "Verbena sabe das chaves. Fui eu que contei."), 'sold', if_=['flag:verbena_told_keys'], show=True,
          why=t("[Informer] you have told Verbena nothing", "[Delação] você não contou nada a Verbena"), do=['conscience:+1', 'grudge:+10']),
        O(t("What are the ways?", "Quais são os caminhos?"), 'ways'),
    ]),
    'wine': N(t("The first of the month, when the casks are fresh. I have lived under them all my life and I thought they were merely bored of me. That is our night, then.",
                "Dia primeiro, com os barris novos. Vivi a vida inteira debaixo dessa gente e achava que estavam só com tédio de mim. Então essa é a nossa noite."), [
        O(t("Then how do we use it?", "E como a gente usa a noite?"), 'ways', do=['rumour:court_wine_numb']),
    ]),
    'sold': N(t("Yes. There have been two new locksmiths buying their bread across the lane, and I wondered who I had to thank. Sit anyway, there is nobody else to ask.",
                "Sim. Apareceram dois serralheiros comprando pão aqui em frente, e eu me perguntava a quem agradecer. Sente assim mesmo, não tenho mais a quem pedir."), [
        O(t("Tell me the ways.", "Me diga os caminhos."), 'ways'),
    ]),
    'ways': N(t("Quietly, through the Vein Caverns, forty people and no one missed until supper. Or loudly, because I have also been making something that is not keys, it is silver and it is forty long. Or not at all, and I die old at this bench.",
                "Em silêncio, pelas Cavernas das Veias, quarenta pessoas e ninguém dando falta até o jantar. Ou com barulho, porque também andei fazendo uma coisa que não é chave, é de prata e são quarenta. Ou de jeito nenhum, e eu morro de velha nesta bancada."), [
        O(t("Give them the silver.", "Dê a prata a eles."), 'rising', weight='defining',
          confirm=t("Forty untrained mortals will go up against vampires, most will die, and the Court will answer on every thrall in the city. This cannot be undone.", "Quarenta mortais sem treino vão enfrentar vampiros, a maioria vai morrer, e a Corte vai cobrar de cada servo da cidade. Isso não pode ser desfeito."),
          do=['flag:isaure_rising', 'conscience:+1', 'esteem:thorns:-12', 'ripple:3d:set_isaure_named_dead']),
        O(t("Through the caverns. I will walk in front.", "Pelas cavernas. Eu vou na frente."), 'exodus', do=['flag:isaure_exodus', 'quest.start:escort', 'conscience:-1', 'rumour:player_mercy'], weight='major'),
        O(t("Not at all. You have done enough. Stay alive.", "De jeito nenhum. Você já fez o bastante. Fique viva."), 'stays', do=['flag:isaure_stays'], weight='major'),
    ]),
    'rising': N(t("Honoured guest, of course. I want you to understand that I have been waiting my entire life to say that and mean it.",
                  "Claro, visita ilustre. Quero que você entenda que esperei a vida inteira para dizer isso e estar falando sério."), end=True),
    'exodus': N(t("In front, where the things that live in the Veins will meet you first. That is the most romantic offer I have ever had, and a man once offered me a goose.",
                  "Na frente, onde as coisas que moram nas Veias encontram você primeiro. É a proposta mais romântica que já recebi, e olhe que uma vez me ofereceram um ganso."), end=True),
    'stays': N(t("Enough. There is a girl of nine in that dormitory who has learned to sleep with her arm already out for the roses. You go and tell her what the word means.",
                 "O bastante. Tem uma menina de nove anos naquele dormitório que aprendeu a dormir com o braço já estendido para as rosas. Vá você explicar a ela o que essa palavra quer dizer."), end=True),
}, tags=['char:isaure', 'faction:thorns', 'arc:3', 'kind:arc', 'needs:level>=55', 'needs:flag:seen_isaure_2']))

# ------------------------------------------------------------------ 4a: after the rising
SCENES.append(S('isaure_4a', 'isaure', {
    'start': N(t("Isaure is at the bench with one arm strapped to her chest, cutting letters into a strip of steel with the other. The east garden burned for two nights. She does not say honoured guest.",
                 "Isaure está na bancada com um braço amarrado ao peito, gravando letras numa tira de aço com o outro. O jardim leste queimou por duas noites. Ela não diz visita ilustre."), [
        O(t("What are you writing?", "O que você está gravando?"), 'names'),
        O(t("Read them to me. All of them.", "Leia para mim. Todos."), 'read', if_=['flag:isaure_named_dead'], show=True,
          why=t("[Wait] they are still counting the dead", "[Espere] ainda estão contando os mortos"), do=['conscience:-2', 'esteem:+6'], weight='major'),
        O(t("Was it worth it?", "Valeu a pena?"), 'worth'),
    ], speaker='narrator'),
    'names': N(t("Names. They never had them written anywhere, you see, the Court's books say east garden, warm, forty head. I am correcting an entry.",
                 "Nomes. Nunca estiveram escritos em lugar nenhum, entende, os livros da Corte dizem jardim leste, mornos, quarenta cabeças. Estou corrigindo um lançamento."), [
        O(t("Teach me the letters. I will cut some.", "Me mostre as letras. Gravo alguns."), 'cut', do=['conscience:-1', 'esteem:+4']),
        O(t("I will leave you to it.", "Vou deixar você trabalhar."), 'leave'),
    ]),
    'worth': N(t("Eleven are over the Sanguine Sea and twenty-nine are on this strip. Ask the eleven. I find I am not qualified.",
                 "Onze estão do outro lado do Mar Sanguíneo e vinte e nove estão nesta tira. Pergunte aos onze. Descobri que não sou qualificada."), end=True),
    'read': N(t("It takes a long time, because after each name she says what they were bad at: Hugo could not whistle, Anne burned every loaf she ever touched. By the twentieth there are thralls standing in the lane outside, listening, and no guard comes to move them.",
                "Demora, porque depois de cada nome ela diz em que a pessoa era ruim: Hugo não sabia assobiar, Anne queimava todo pão em que encostava. No vigésimo já há servos parados na viela, ouvindo, e nenhum guarda vem tirá-los dali."), end=True, speaker='narrator'),
    'cut': N(t("Your first letter is terrible. She leaves it exactly as it is. It belongs to Hugo, she says, and Hugo could not whistle either.",
               "A sua primeira letra sai horrível. Ela deixa exatamente como está. É a do Hugo, ela diz, e o Hugo também não sabia assobiar."), end=True, speaker='narrator'),
    'leave': N(t("You are at the end of the lane before the chisel starts again. It does not stop for as long as you can hear it.",
                 "Você chega ao fim da viela antes de o cinzel recomeçar. Ele não para enquanto dá para ouvir."), end=True, speaker='narrator'),
}, tags=['char:isaure', 'faction:thorns', 'arc:4a', 'kind:arc', 'needs:flag:seen_isaure_3', 'needs:flag:isaure_rising']))

# ------------------------------------------------------------------ 4b: the quiet endings
SCENES.append(S('isaure_4b', 'isaure', {
    'start': N(t("Honoured guest, of course. She says it brightly, over the noise of the grindstone, for the benefit of the two countesses choosing daggers. When they have gone she locks the door and waits for you to begin.",
                 "Claro, visita ilustre. Ela diz com alegria, por cima do barulho do rebolo, para as duas condessas que escolhem adagas. Quando elas saem, tranca a porta e espera você começar."), [
        O(t("A letter came from over the water. Forty signatures, most of them crosses.", "Chegou uma carta do outro lado da água. Quarenta assinaturas, quase todas em cruz."), 'letter', if_=['flag:isaure_exodus', '!flag:ilyra_keys_sold'], show=True,
          why=t("[Caverns] nobody crossed because of you", "[Cavernas] ninguém atravessou por sua causa"), do=['esteem:+8', 'give:noctis:royal_garnet*1']),
        O(t("And the girl who slept with her arm out?", "E a menina que dormia com o braço estendido?"), 'girl', if_=['flag:isaure_stays'], show=True,
          why=t("[Bench] you never told Isaure to stop", "[Bancada] você nunca mandou Isaure parar"), do=['conscience:+1']),
        O(t("The queen has your name. I gave it to her.", "A rainha sabe o seu nome. Fui eu que dei."), 'queen', if_=['flag:ilyra_keys_sold'], show=True,
          why=t("[Informer] you never gave Isaure up", "[Delação] você nunca entregou Isaure"), do=['conscience:+2'], weight='major'),
        O(t("Just the sword oiled, Isaure.", "Só a espada untada, Isaure."), 'oil'),
    ], speaker='narrator'),
    'letter': N(t("She reads it standing, then sitting, then on the floor with her back against the quench barrel. One of them has opened a bakery. She keeps repeating it, a bakery, a bakery, as though it were the obscenest thing she has ever heard.",
                  "Ela lê de pé, depois sentada, depois no chão com as costas no barril de têmpera. Um deles abriu uma padaria. Ela fica repetindo, uma padaria, uma padaria, como se fosse a coisa mais obscena que já ouviu."), end=True, speaker='narrator'),
    'girl': N(t("She died in the frost month, quietly, the way they prefer it. You asked me to stay alive and I have been extremely good at it. Is there anything else honoured guest would like me to be good at?",
                "Morreu no mês da geada, quietinha, do jeito que eles preferem. Você me pediu para ficar viva e eu tenho sido excelente nisso. Visita ilustre deseja que eu seja excelente em mais alguma coisa?"), [
        O(t("Yes. Make the keys again.", "Sim. Volte a fazer as chaves."), 'again', do=['flag:isaure_courier', 'conscience:-1', 'quest.start:amends'], weight='major'),
        O(t("No.", "Não."), 'no', do=['conscience:+1']),
    ], speaker='isaure'),
    'queen': N(t("I know. It is why I have finished all my commissions early. Do collect yours, I should hate to die owing a customer.",
                 "Eu sei. Por isso adiantei todas as encomendas. Passe para pegar a sua, eu detestaria morrer devendo a cliente."), end=True, speaker='isaure'),
    'oil': N(t("Honoured guest, of course. She oils it, and wipes it, and hands it back hilt first. The half second is still in there.",
               "Claro, visita ilustre. Ela unta, limpa e devolve a espada com o cabo para você. O meio segundo continua lá dentro."), end=True),
    'again': N(t("The padlock is new. Then I shall need to meet the padlock, take it to dinner, and learn what it likes.",
                 "O cadeado é novo. Então vou ter de conhecer o cadeado, levar para jantar e descobrir do que ele gosta."), end=True, speaker='isaure'),
    'no': N(t("Honoured guest, of course.",
              "Claro, visita ilustre."), end=True, speaker='isaure'),
}, tags=['char:isaure', 'faction:thorns', 'arc:4b', 'kind:arc', 'needs:flag:seen_isaure_3', 'needs:!flag:isaure_rising']))
