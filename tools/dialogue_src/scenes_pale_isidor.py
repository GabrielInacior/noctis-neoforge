"""Pale Dynasty: the arc of Isidor Vell, Bladewright, and his teaching hub for runes and gear."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'isidor': ('Isidor Vell, Bladewright', 'pale', "Measured smith of the Pale Dynasty; says 'the grain says' and 'Again.' A curse from Vael's mirror is taking his hands, and he hides it from his apprentice.")}
FLAGS = {
    'isidor_accepted': 'Isidor has judged the player fit to stand at his bench.',
    'isidor_hands_known': 'The player has seen that Isidor can no longer close his hands.',
    'isidor_hands_hidden': 'The player agreed to be the hands Isidor works with, in secret from his apprentice.',
    'isidor_apprentice_told': 'The truth about Isidor\'s hands reached his apprentice, Jutka.',
    'isidor_cure_started': 'The player went after the mirror that cursed Isidor.',
    'isidor_cured': 'The player broke the curse of the mirror on Isidor\'s hands.',
    'isidor_jutka_master': 'The player chose that Jutka take the forge while Isidor lives to watch.',
    'isidor_last_blade': 'The player let Isidor make one last blade himself, at the price of his hands.',
}
RIPPLES = {}
RUMOURS = {}

SCENES.append(S('isidor_1', 'isidor', {
    'start': N(t("Strike the bar once. I do not care how hard; I want to hear what kind of person holds a hammer.",
                 "Bata na barra uma vez. Não me importa com que força; quero ouvir que espécie de gente segura o martelo."), [
        O(t("Strike it hard.", "Bater com força."), 'hard'),
        O(t("Look at the bar first, both sides.", "Antes, olhar a barra, dos dois lados."), 'look', do=['esteem:pale:+2']),
        O(t("[Iron Will] Strike it, and stop the hammer a hair above.", "[Vontade de Ferro] Bater, e parar o martelo a um fio do metal."), 'hair', if_=['art:iron_will'], show=True,
          why=t("[Iron Will] you need the art", "[Vontade de Ferro] você precisa da arte")),
        O(t("I came to buy, not to audition.", "Vim comprar, não fazer prova."), 'buy', do=['trade']),
    ]),
    'hard': N(t("Again. No. Again. You hit the way the young argue, all in the first word.",
                "De novo. Não. De novo. Você bate como os jovens discutem, tudo na primeira palavra."), [
        O(t("Strike again. And again, until he says stop.", "Bater de novo. E de novo, até ele mandar parar."), 'fit', do=['flag:isidor_accepted', 'conscience:-1']),
        O(t("I did not come to be counted at.", "Não vim aqui para ser contado."), 'out', do=['esteem:pale:-2']),
    ]),
    'look': N(t("The grain says it was folded in a hurry, on the left side, by a man thinking about supper. You were about to find the same flaw. Good.",
                "O veio diz que foi dobrada às pressas, do lado esquerdo, por um homem pensando na janta. Você estava a ponto de achar a mesma falha. Bom."), [
        O(t("Then teach me to hear it.", "Então me ensine a ouvir isso."), 'fit', do=['flag:isidor_accepted', 'esteem:pale:+2']),
        O(t("Then mend it. I will come back for the blade.", "Então conserte. Volto para buscar a lâmina."), 'buy'),
    ]),
    'hair': N(t("He says nothing for a while, and has his hands folded under his apron the whole of it. Anyone can strike, he says at last. I have waited ninety years for someone who could decline to.",
                "Ele fica um tempo calado, com as mãos o tempo todo cruzadas debaixo do avental. Bater, qualquer um bate, diz por fim. Espero há noventa anos por alguém capaz de não bater."), [
        O(t("Then I have a place at this bench.", "Então tenho lugar nesta bancada."), 'fit', do=['flag:isidor_accepted', 'esteem:pale:+4']),
        O(t("Wait ninety more. I only wanted to see your face.", "Espere outros noventa. Eu só queria ver a sua cara."), 'out', do=['esteem:pale:-3']),
    ], speaker='narrator'),
    'fit': N(t("Come when the girl Jutka has gone to bed. She does the striking now; I do the listening. It is a perfectly ordinary arrangement and you will not remark on it.",
               "Venha quando a menina Jutka já tiver ido dormir. Agora é ela que bate; eu escuto. É um arranjo perfeitamente comum e você não vai fazer comentários."), end=True),
    'buy': N(t("Then buy. A bought blade will keep you alive, and it will never once love you. Some people prefer that in a blade and in a spouse.",
               "Então compre. Uma lâmina comprada mantém você vivo e nunca vai gostar de você. Há quem prefira assim, nas lâminas e nos casamentos."), end=True),
    'out': N(t("Then go. The door sticks. Lift it as you pull, and notice that even the door wants technique.",
               "Então vá. A porta emperra. Levante enquanto puxa, e repare que até a porta exige técnica."), end=True),
}, tags=['char:isidor', 'faction:pale', 'arc:1', 'kind:arc', 'needs:level>=55']))

SCENES.append(S('isidor_2', 'isidor', {
    'start': N(t("A file clatters on the flags. He looks at it a long moment and does not bend for it, and then you see why: his fingers are locked half open, and the nails have turned to mirror.",
                 "Uma lima cai nas lajes. Ele olha para ela por um bom tempo e não se abaixa, e então você entende: os dedos estão travados meio abertos, e as unhas viraram espelho."), [
        O(t("Pick up the file and put it in his hand.", "Pegar a lima e pô-la na mão dele."), 'hand', do=['flag:isidor_hands_known', 'conscience:-1']),
        O(t("How long?", "Há quanto tempo?"), 'long', do=['flag:isidor_hands_known']),
        O(t("[Grave Dust] I know a poultice for dead joints.", "[Pó de Cova] Conheço um emplastro para juntas mortas."), 'poultice', if_=['item:noctis:grave_dust*4'], show=True,
          why=t("[Grave Dust] you need four measures", "[Pó de Cova] são precisas quatro medidas"), do=['flag:isidor_hands_known', 'take:noctis:grave_dust*4']),
    ], speaker='narrator'),
    'poultice': N(t("It will not work, and I will wear it anyway, because it has been two years since anyone tried anything. You may consider yourself thanked.",
                    "Não vai funcionar, e vou usar assim mesmo, porque faz dois anos que ninguém tenta coisa alguma. Considere-se agradecido."), [
        O(t("Tell me what did this.", "Diga o que fez isso."), 'long', do=['esteem:pale:+3']),
    ]),
    'hand': N(t("Thank you. It is falling out again. There, you see; it is a very stupid way for a man like me to end, and I would be obliged if you laughed now and got it over with.",
                "Obrigado. Está caindo de novo. Pronto, está vendo; é um jeito muito idiota de um homem como eu acabar, e eu agradeceria se você risse agora e resolvesse isso de uma vez."), [
        O(t("I am not going to laugh. What happened?", "Não vou rir. O que aconteceu?"), 'long'),
    ]),
    'long': N(t("Vael had me polish his mirror, and the mirror looked at my hands and wanted them. It takes a knuckle a season. Jutka believes I have become a great man who no longer needs to strike.",
                "Vael me mandou polir o espelho dele, e o espelho olhou para as minhas mãos e as quis. Leva uma junta por estação. Jutka acha que virei um grande homem, desses que já não precisam bater."), [
        O(t("Then I will be your hands, and she need not know.", "Então eu serei as suas mãos, e ela não precisa saber."), 'hide', do=['flag:isidor_hands_hidden', 'quest.start:supply', 'esteem:pale:+3'], weight='major'),
        O(t("She should hear it from you, tonight.", "Ela devia ouvir isso de você, hoje."), 'tell', do=['flag:isidor_apprentice_told', 'conscience:-2'], weight='major'),
        O(t("A smith without hands is a shelf to be cleared. The Keep should know.", "Ferreiro sem mãos é prateleira a desocupar. O Forte deve saber."), 'sell', do=['flag:isidor_apprentice_told', 'conscience:+3', 'esteem:pale:+4', 'grudge:+4'], weight='major'),
    ]),
    'hide': N(t("Then bring iron on the days I ask, and strike where I tell you, and when she praises the work you will look bored. That last part is the trade secret.",
                "Então traga ferro nos dias em que eu pedir, bata onde eu mandar e, quando ela elogiar o trabalho, faça cara de tédio. Essa última parte é o segredo do ofício."), end=True),
    'tell': N(t("He calls her down. She looks at his hands and says: you old fool, I have been finishing your welds since spring. He laughs until he has to sit.",
                "Ele a chama. Ela olha para as mãos dele e diz: velho bobo, eu termino as suas soldas desde a primavera. Ele ri até precisar se sentar."), end=True, speaker='narrator'),
    'sell': N(t("They take his seal by morning and leave him the stool. When you pass the window he is still sitting on it, telling the girl where to strike. Again, he is saying. Again.",
                "Pela manhã levam o selo dele e lhe deixam o banco. Quando você passa pela janela ele continua sentado ali, dizendo à menina onde bater. De novo, ele diz. De novo."), end=True, speaker='narrator'),
}, tags=['char:isidor', 'faction:pale', 'arc:2', 'kind:arc', 'needs:flag:seen_isidor_1', 'needs:flag:isidor_accepted']))

SCENES.append(S('isidor_3', 'isidor', {
    'start': N(t("A curse laid by a reflection has to be answered by one. There is a pane of mirror silver in the Hollow Deeps that has never been looked into, and if it sees my hands whole first, it may believe them.",
                 "Uma maldição posta por um reflexo tem de ser respondida por outro. Nas Profundezas Ocas há uma lâmina de prata-espelho em que ninguém nunca olhou, e se a primeira coisa que ela vir forem as minhas mãos inteiras, talvez acredite nelas."), [
        O(t("And how is it to see them whole?", "E como ela vai vê-las inteiras?"), 'how'),
        O(t("[Mirror Silver] I already carry some.", "[Prata-espelho] Já trago um pouco comigo."), 'have', if_=['item:noctis:mirror_silver*3'], show=True,
          why=t("[Mirror Silver] you need three pieces", "[Prata-espelho] são precisos três pedaços"), do=['take:noctis:mirror_silver*3']),
        O(t("Some things are not worth going down there for.", "Tem coisa que não vale descer até lá."), 'no', do=['esteem:pale:-2']),
    ]),
    'how': N(t("I lay mine over yours. It looks at your hands and takes them for mine. I should be honest with you: there is some small chance that it takes them in the other sense.",
               "Ponho as minhas sobre as suas. Ele olha as suas mãos e as toma por minhas. Devo ser franco: há uma pequena chance de que ele as tome no outro sentido."), [
        O(t("Then let us find your mirror.", "Então vamos achar o seu espelho."), 'go', do=['flag:isidor_cure_started', 'quest.start:relic', 'conscience:-1'], weight='major'),
        O(t("Use a prisoner's hands.", "Use as mãos de um prisioneiro."), 'prisoner', do=['flag:isidor_cure_started', 'quest.start:relic', 'conscience:+3'], weight='major'),
    ]),
    'have': N(t("He breathes out slowly. Then tonight, before I become sensible. Lay your palms up on the anvil and do not move them, whatever you see them do in the glass.",
                "Ele solta o ar devagar. Então hoje, antes que eu crie juízo. Ponha as palmas para cima na bigorna e não as mexa, faça o que você vir elas fazendo no vidro."), [
        O(t("Hold still to the end.", "Ficar imóvel até o fim."), 'cured', do=['flag:isidor_cured', 'esteem:pale:+6', 'conscience:-2'], weight='major'),
        O(t("Pull away when the reflection makes a fist.", "Recuar quando o reflexo fecha o punho."), 'broke', do=['grudge:+2']),
    ], speaker='narrator'),
    'go': N(t("Bring a lamp you do not love. And when you find the pane, carry it face down, like something that is asleep.",
              "Leve uma lamparina de que não goste. E quando achar a lâmina de espelho, carregue-a de rosto para baixo, como coisa que dorme."), end=True),
    'prisoner': N(t("He considers it for longer than you would want a good man to. Again, he says at last, very quietly. Say that to me again tomorrow, when I am less afraid, so that I can refuse it.",
                    "Ele pensa no assunto por mais tempo do que você gostaria que um homem bom pensasse. De novo, diz por fim, bem baixo. Diga isso de novo amanhã, com menos medo em mim, para que eu possa recusar."), end=True),
    'cured': N(t("The nails cloud over and are only nails. He picks up a hammer, holds it, and does not strike anything at all for a long time.",
                 "As unhas embaçam e voltam a ser só unhas. Ele pega um martelo, segura, e passa muito tempo sem bater em coisa nenhuma."), end=True, speaker='narrator'),
    'broke': N(t("The pane cracks from edge to edge. No matter, he says, and puts his hands back under the apron. No matter. That is what they are for, aprons.",
                 "O espelho racha de ponta a ponta. Não faz mal, ele diz, e torna a esconder as mãos debaixo do avental. Não faz mal. É para isso que servem os aventais."), end=True, speaker='narrator'),
    'no': N(t("No. Probably it is not. Come on Thursday, I will have decided to agree with you.",
              "Não. É provável que não valha. Venha na quinta, até lá terei decidido concordar com você."), end=True),
}, tags=['char:isidor', 'faction:pale', 'arc:3', 'kind:arc', 'needs:flag:seen_isidor_2', 'needs:flag:isidor_hands_known']))

SCENES.append(S('isidor_4a', 'isidor', {
    'start': N(t("Sixty-one blades have left this forge under my mark that I never touched. I would like there to be a sixty-second that I did. The question is only who it is for.",
                 "Sessenta e uma lâminas saíram desta forja com a minha marca sem que eu tocasse nelas. Queria que houvesse uma sexagésima segunda em que eu tocasse. A questão é só para quem."), [
        O(t("Make it for Jutka. Give her the forge with it.", "Faça para Jutka. E dê a forja junto."), 'jutka', do=['flag:isidor_jutka_master', 'conscience:-2', 'esteem:pale:+5'], weight='major'),
        O(t("Make it for me.", "Faça para mim."), 'mine', do=['flag:isidor_last_blade', 'give:noctis:rune_aegis*1', 'conscience:+1'], weight='major'),
        O(t("[Esteem] Make nothing. Come and sit in the warm.", "[Estima] Não faça nada. Venha se sentar no quente."), 'sit', if_=['esteem>=25'], show=True,
          why=t("[Esteem 25] he would not take that from a customer", "[Estima 25] ele não ouviria isso de um freguês")),
    ]),
    'jutka': N(t("He makes a small knife, the kind for cutting bread, and it takes him nine nights. When she asks what it is for he says: for cutting bread. Live a long time.",
                 "Ele faz uma faca pequena, dessas de cortar pão, e leva nove noites. Quando ela pergunta para que serve, ele diz: para cortar pão. Viva muito."), end=True, speaker='narrator'),
    'mine': N(t("Forty nights, and on the last the mirror reached my wrists, so it is not a blade, it is the rune that would have gone in one. You will not tell me it is beautiful. The grain says you will outlive it; it does not say you will deserve to.",
                "Quarenta noites, e na última o espelho chegou aos pulsos, então não é uma lâmina, é a runa que teria ido nela. Você não vai me dizer que é bonita. O veio diz que você vai durar mais do que ela; não diz que vai merecer."), end=True),
    'sit': N(t("Sit. I have been a pair of hands for four hundred years, and it had not occurred to me that I might be invited anywhere without them.",
               "Sentar. Fui um par de mãos por quatrocentos anos, e não tinha me ocorrido que alguém pudesse me convidar a algum lugar sem elas."), [
        O(t("Tell me about the first blade.", "Me conte da primeira lâmina."), 'first', do=['esteem:pale:+3']),
        O(t("Say nothing. Feed the fire.", "Não dizer nada. Alimentar o fogo."), 'end', do=['conscience:-2']),
    ]),
    'first': N(t("It was terrible. It bent on a goose. I have told no living soul that, and you will take it to your coffin.",
                 "Era péssima. Entortou num ganso. Nunca contei isso a vivalma, e você vai levar para o caixão."), end=True),
}, tags=['char:isidor', 'faction:pale', 'arc:4a', 'kind:arc', 'needs:flag:seen_isidor_3', 'needs:!flag:isidor_cured']))

SCENES.append(S('isidor_4b', 'isidor', {
    'start': N(t("Both hands. Ten fingers, every one of them insolent. Jutka says I have become unbearable, and I have, I strike things that do not need striking.",
                 "As duas mãos. Dez dedos, todos insolentes. Jutka diz que fiquei insuportável, e fiquei, bato em coisas que não precisam apanhar."), [
        O(t("Then make me something worth carrying.", "Então me faça uma coisa que valha carregar."), 'gift'),
        O(t("Vael will notice. What will you do when he does?", "Vael vai notar. O que você faz quando ele notar?"), 'vael'),
        O(t("[Draugr] In the north a healed smith owes a sword to the healer.", "[Draugr] No norte, o ferreiro curado deve uma espada a quem o curou."), 'north', if_=['line:draugr'], show=True,
          why=t("[Draugr] only the Barrow would claim that debt", "[Draugr] só o Túmulo cobraria essa dívida")),
    ]),
    'gift': N(t("Choose. A rune that keeps you standing, or the template my master gave me, which keeps you climbing. I notice that people reveal themselves at this counter.",
                "Escolha. Uma runa que mantém você de pé, ou o molde que o meu mestre me deu, que mantém você subindo. Reparei que as pessoas se revelam neste balcão."), [
        O(t("The rune.", "A runa."), 'rune', do=['give:noctis:rune_ward*1']),
        O(t("The template.", "O molde."), 'template', do=['give:noctis:pact_upgrade_template*2']),
    ]),
    'north': N(t("Then the north has excellent law. Take the opal and the rune blank both, and tell your dead I pay on time.",
                 "Então o norte tem leis excelentes. Leve a opala e também a runa em branco, e diga aos seus mortos que eu pago em dia."), [
        O(t("They will be told.", "Eles serão avisados."), 'end', do=['give:noctis:blank_rune*2', 'give:noctis:cinder_opal*2', 'esteem:pale:+3']),
        O(t("Keep them. The dead like being owed.", "Fique com elas. Os mortos gostam de ser credores."), 'end', do=['conscience:-2', 'esteem:pale:+5']),
    ]),
    'vael': N(t("Polish his mirror again, with these hands, and do it badly. A little worse every year, for as long as it takes him to stop liking his face.",
                "Polir o espelho dele de novo, com estas mãos, e polir mal. Um pouco pior a cada ano, pelo tempo que for preciso até ele deixar de gostar da própria cara."), end=True),
    'rune': N(t("A cautious customer. Good. The bold ones never come back for their second order.",
                "Freguês cauteloso. Bom. Os ousados nunca voltam para a segunda encomenda."), end=True),
    'template': N(t("Ambition. My master would have liked you, and he was a dreadful man.",
                    "Ambição. O meu mestre teria gostado de você, e ele era um homem horroroso."), end=True),
}, tags=['char:isidor', 'faction:pale', 'arc:4b', 'kind:arc', 'needs:flag:seen_isidor_3', 'needs:flag:isidor_cured']))

SCENES.append(S('isidor_teach', 'isidor', {
    'start': N(t("Questions about the work are free. Questions about me are not. Which part of the trade are you ruining at present?",
                 "Pergunta sobre o ofício é de graça. Pergunta sobre mim, não. Que parte do ofício você anda estragando no momento?"), [
        O(t("Runes and sockets.", "Runas e encaixes."), 'runes'),
        O(t("Raising armour and blades to the next tier.", "Levar armadura e lâminas ao nível seguinte."), 'tiers'),
        O(t("What a full set does.", "O que um conjunto completo faz."), 'sets'),
        O(t("Nothing today.", "Nada por hoje."), 'bye', do=['esteem:pale:+1']),
    ]),
    'runes': N(t("A rune begins as a Blank Rune, which smiths and scholars sell and grave knights drop. Marry it to a reagent and the reagent decides the kind: flint or bone for Fang, a feather for Gale, blaze powder for Ember, an ender pearl for Umbra. The grain says choose the reagent before you choose the fight.",
                 "Uma runa começa como Runa em Branco, que ferreiros e eruditos vendem e cavaleiros tumulares deixam cair. Case-a com um reagente e o reagente decide o tipo: sílex ou osso para Fang, uma pena para Gale, pó de blaze para Ember, pérola do Ender para Umbra. O veio diz para escolher o reagente antes de escolher a briga."), [
        O(t("And how does it get into the steel?", "E como ela entra no aço?"), 'sockets'),
        O(t("Can a poor rune become a good one?", "Uma runa ruim pode virar uma boa?"), 'quality'),
        O(t("Back to the other questions.", "Voltar às outras perguntas."), 'start'),
    ]),
    'sockets': N(t("At a Runeforge: the gear in your main hand, the rune in the other, and use the forge. Initiate and Adept pieces have one socket, Ascendant and Exalted two, Eternal three, and a signature weapon holds three. Flint in the off hand pries the last rune loose again, and it will cost you an Ichor.",
                   "Numa Forja de Runas: o equipamento na mão principal, a runa na outra, e use a forja. Peças de Iniciado e de Adepto têm um encaixe, Ascendente e Exaltado dois, Eterno três, e uma arma assinatura leva três. Sílex na mão secundária solta a última runa de novo, e isso vai lhe custar um Ícor."), [
        O(t("Can a poor rune become a good one?", "Uma runa ruim pode virar uma boa?"), 'quality'),
        O(t("Back to the other questions.", "Voltar às outras perguntas."), 'start'),
    ]),
    'quality': N(t("Cracked is half strength, Plain is honest, Flawless is half again, Radiant is double. Three of one kind and one quality become one of the next; Cracked to Plain is free and the two steps above it each want an Ichor. A clan rune will sulk in any gear but its own bloodline's.",
                   "Rachada tem metade da força, Simples é honesta, Impecável tem metade a mais, Radiante o dobro. Três do mesmo tipo e da mesma qualidade viram uma da seguinte; de Rachada para Simples é grátis e os dois degraus acima pedem um Ícor cada. Runa de clã emburra em qualquer equipamento que não seja o da linhagem dela."), [
        O(t("[Blank Rune] Cut one with me watching.", "[Runa em Branco] Entalhe uma, comigo olhando."), 'cut', if_=['item:noctis:blank_rune*1'], show=True,
          why=t("[Blank Rune] bring a blank and I will talk you through it", "[Runa em Branco] traga uma em branco e eu lhe mostro")),
        O(t("Back to the other questions.", "Voltar às outras perguntas."), 'start'),
    ]),
    'cut': N(t("Against the grain first, shallow. Again. Again. There: if you would rather leave the choosing to luck, the Rite of Inscription carves a kind at random, and I will pretend not to know you.",
               "Contra o veio primeiro, raso. De novo. De novo. Pronto: se preferir deixar a escolha à sorte, o Rito da Inscrição entalha um tipo ao acaso, e eu finjo que não conheço você."), end=True),
    'tiers': N(t("Only the first tier is made at a crafting table: an iron piece and your clan's mineral. After that it is the smithing table, always the same three things in order: a template, the piece you already own, one material. Runes, enchantments, the name and even the scars stay on it.",
                 "Só o primeiro nível se faz na mesa de trabalho: uma peça de ferro e o mineral do seu clã. Depois disso é a mesa de forja, sempre as mesmas três coisas em ordem: um molde, a peça que você já tem, um material. Runas, encantamentos, o nome e até as cicatrizes continuam nela."), [
        O(t("Which material for which tier?", "Que material para cada nível?"), 'minerals'),
        O(t("Where do the templates come from?", "De onde vêm os moldes?"), 'templates'),
        O(t("When can I wear what I have made?", "Quando posso vestir o que fiz?"), 'walls'),
        O(t("Back to the other questions.", "Voltar às outras perguntas."), 'start'),
    ]),
    'minerals': N(t("Adept takes your pact's stone: Bloodstone for vampires, Moonsteel for wolves, Sunstone for hunters. Ascendant takes a Vermilion Ingot, which is four cinnabar from the Nether and a bar of gold. Exalted takes a Gehenite Ingot from the slate under our feet, and Eternal a Primordial Core, which you will take off the Hollow Seraph or off a trader with no conscience.",
                    "Adepto pede a pedra do seu pacto: Pedra de Sangue para vampiros, Aço-lunar para lobos, Pedra-solar para caçadores. Ascendente pede um Lingote de Vermelhão, que são quatro cinábrios do Nether e uma barra de ouro. Exaltado pede um Lingote de Gehenita, da ardósia debaixo dos nossos pés, e Eterno um Núcleo Primordial, que você tira do Serafim Oco ou de um mercador sem consciência."), [
        O(t("And the templates?", "E os moldes?"), 'templates'),
        O(t("Back to the other questions.", "Voltar às outras perguntas."), 'start'),
    ]),
    'templates': N(t("The Pact template you can make cold: seven of your pact stone, a diamond, cobbled deepslate. Ascendant ones come off Elders and Overworld Sovereigns, Exalted off Nyx and the kings of Gehena or out of our chests, Eternal off the Seraph. Find one and it copies like a netherite template, so only the first is ever a tragedy.",
                     "O molde de Pacto você faz a frio: sete da pedra do seu pacto, um diamante, ardósia lapidada. Os de Ascendente vêm dos Anciãos e dos Soberanos do Mundo Superior, os de Exaltado de Nyx, dos reis de Gehena ou dos nossos baús, os de Eterno do Serafim. Ache um e ele se copia como um molde de netherite, então só o primeiro chega a ser uma tragédia."), [
        O(t("When can I wear what I have made?", "Quando posso vestir o que fiz?"), 'walls'),
        O(t("Back to the other questions.", "Voltar às outras perguntas."), 'start'),
    ]),
    'walls': N(t("When your blood can carry it: Initiate at Blood Level 1, Adept at 6, Ascendant at 18, Exalted at 40, Eternal at 70. You may own the piece long before. It will hang on the wall and think less of you every day.",
                 "Quando o seu sangue aguentar: Iniciado no Nível de Sangue 1, Adepto no 6, Ascendente no 18, Exaltado no 40, Eterno no 70. Você pode ter a peça muito antes. Ela vai ficar na parede, pensando cada dia menos de você."), [
        O(t("What does a full set do?", "O que faz um conjunto completo?"), 'sets'),
        O(t("Back to the other questions.", "Voltar às outras perguntas."), 'start'),
    ]),
    'sets': N(t("Wear all of one tier, from your own bloodline, and the set answers with that bloodline's bonus; mix the tiers or borrow a cousin's helmet and it is only metal. Your own bloodline's blade also gives you back energy when it kills. Gear is loyal, which is more than I can say for apprentices.",
                "Vista o conjunto inteiro de um nível, da sua própria linhagem, e ele responde com o bônus dessa linhagem; misture níveis ou pegue emprestado o elmo de um primo e vira só metal. A lâmina da sua linhagem também lhe devolve energia quando mata. Equipamento é leal, o que é mais do que posso dizer de aprendizes."), [
        O(t("Back to the other questions.", "Voltar às outras perguntas."), 'start'),
        O(t("That is enough for one night.", "Chega por uma noite."), 'bye'),
    ]),
    'bye': N(t("Then go and make something ugly. Come back and we will find out why it is ugly. Again, and again, and one day not.",
               "Então vá e faça uma coisa feia. Volte e a gente descobre por que ficou feia. De novo, e de novo, e um dia não."), end=True),
}, tags=['char:isidor', 'faction:pale', 'kind:teacher', 'lore']))
