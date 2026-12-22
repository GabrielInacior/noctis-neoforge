"""House Vesper: the arc of Bellamy Crowe, a blood merchant whose best vintages have surnames."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'bellamy': ('Bellamy Crowe, Blood Merchant of Vesper Town', 'vesper',
                    'Honeyed salesman who prices everything aloud. His vintages are bought from the dying in the house infirmary, and not all of them agreed.')}
FLAGS = {
    'bellamy_asked_labels': 'The player asked Bellamy why his bottles carry names.',
    'bellamy_leverage': 'The player used Ulf\'s moonsteel trade to squeeze Bellamy for a better price.',
    'bellamy_carried_crates': 'The player agreed to bring Bellamy\'s shipment through, knowing what was in it or not.',
    'bellamy_infirmary_truth': 'The player knows that Bellamy buys blood from the dying of the Vesper infirmary, and that some never consented.',
    'bellamy_cellar_closed': 'The player shut down Bellamy\'s trade in infirmary blood.',
    'bellamy_made_honest': 'The player forced Bellamy to buy only from the willing, at a full price paid to the families.',
    'bellamy_partner': 'The player took a share of Bellamy\'s infirmary trade.',
    'bellamy_bread_paid': 'After closing the cellar, the player paid the bread money of the families themselves.',
}
RIPPLES = {}
RUMOURS = {'bellamy_cellar': ('Crowe the blood merchant writes a name on every bottle, and the names are the same as the ones on the new graves.',
                              'O Crowe, o mercador de sangue, escreve um nome em cada garrafa, e os nomes são os mesmos das covas novas.')}

SCENES.append(S('bellamy_1', 'bellamy', {
    'start': N(t("Ah, a discerning throat. We have a Widow Amsel, October, faintly peppery, six emeralds; a young Mister Fenby, four; and for a patron of your bearing, a Canon Oakes at twelve, which is robbery and I shall deny saying it.",
                 "Ah, uma garganta de bom gosto. Temos uma Viúva Amsel, de outubro, levemente apimentada, seis esmeraldas; um jovem senhor Fenby, quatro; e, para um cliente do seu porte, um Cônego Oakes por doze, que é um roubo e vou negar que disse isso."), [
        O(t("Let me see what you have.", "Mostre o que tem."), 'wares'),
        O(t("Why do the bottles have names?", "Por que as garrafas têm nomes?"), 'labels', do=['flag:bellamy_asked_labels']),
        O(t("[Strigoi] Laudanum. Every one of these was drawn from the sick.", "[Strigoi] Láudano. Todas estas foram tiradas de doentes."), 'nose', if_=['line:strigoi'], show=True,
          why=t("[Strigoi Brood] only a carrion nose would catch it", "[Ninhada Strigoi] só um faro de carniça perceberia")),
        O(t("I do not buy from men who smile like that.", "Não compro de homens que sorriem assim."), 'door', do=['esteem:vesper:-1']),
    ]),
    'wares': N(t("A patron of action. Every bottle sourced locally, decanted at body heat, sealed in red for the gentle and black for the stubborn. The black is a half emerald more; stubbornness costs.",
                 "Um cliente de ação. Cada garrafa obtida na região, decantada à temperatura do corpo, lacrada de vermelho para os mansos e de preto para os teimosos. A preta custa meia esmeralda a mais; teimosia é cara."), [
        O(t("I will browse.", "Vou olhar."), 'end', do=['trade']),
        O(t("Sourced from where, exactly?", "Obtida onde, exatamente?"), 'labels', do=['flag:bellamy_asked_labels']),
    ]),
    'labels': N(t("Provenance, my dear patron. A wine without a village is vinegar, and a vintage without a name is merely an accident someone had.",
                  "Procedência, minha cara clientela. Vinho sem aldeia é vinagre, e safra sem nome é só um acidente que alguém sofreu."), [
        O(t("And Widow Amsel approves of being drunk?", "E a viúva Amsel aprova ser bebida?"), 'amsel'),
        O(t("Then pour me the cheapest accident.", "Então me sirva o acidente mais barato."), 'end', do=['give:noctis:blood_vial*1', 'conscience:+1']),
    ]),
    'amsel': N(t("Widow Amsel is beyond approving of anything, God rest her, which is why October is a limited run. Buy two and I shall throw in a Mister Fenby for your trouble.",
                 "A viúva Amsel já não está em condições de aprovar coisa alguma, Deus a tenha, e é por isso que outubro é edição limitada. Leve duas e eu dou um senhor Fenby de brinde."), [
        O(t("Another night.", "Outra noite."), 'door', do=['rumour:bellamy_cellar']),
    ]),
    'nose': N(t("What a palate. Laudanum lends a roundness that health simply cannot, and I will give you a tenth off everything if that observation never leaves the premises.",
                "Que paladar. O láudano dá uma redondeza que a saúde simplesmente não alcança, e faço um décimo de desconto em tudo se essa observação nunca sair daqui."), [
        O(t("A tenth, and I keep my mouth shut.", "Um décimo, e fico de boca fechada."), 'end', do=['trade', 'conscience:+1', 'esteem:vesper:+2'], weight='major'),
        O(t("I promise nothing.", "Não prometo nada."), 'door', do=['rumour:bellamy_cellar', 'flag:bellamy_asked_labels']),
    ]),
    'door': N(t("Then go with God and come back with money. Mind the step, it is included in the price.",
                "Então vá com Deus e volte com dinheiro. Cuidado com o degrau, está incluído no preço."), end=True),
}, tags=['char:bellamy', 'faction:vesper', 'arc:1', 'kind:arc', 'trigger:talk']))

SCENES.append(S('bellamy_2', 'bellamy', {
    'start': N(t("Dear patron, a catastrophe of logistics. Forty bottles of new stock are sitting in a cart on the Cathedral road, and the carter has been eaten by something with poor manners. I will pay eighteen emeralds for those bottles to sleep in my cellar tonight.",
                 "Caro cliente, uma catástrofe logística. Quarenta garrafas de estoque novo estão numa carroça na estrada da Catedral, e o carroceiro foi comido por alguma coisa sem modos. Pago dezoito esmeraldas para que essas garrafas durmam na minha adega hoje."), [
        O(t("I will bring them in.", "Eu trago."), 'agree'),
        O(t("Open one crate first.", "Abra uma caixa antes."), 'crate'),
        O(t("I hear your house buys moonsteel from Frostfang. Double it.", "Ouvi dizer que a sua casa compra aço-lunar de Frostfang. Dobre."), 'ulf', if_=['flag:ulf_sells_to_vesper'], show=True,
          why=t("[Ulf's trade] you know nothing about his other suppliers", "[O negócio de Ulf] você não sabe nada dos outros fornecedores")),
        O(t("Fetch them yourself.", "Busque você."), 'refuse', do=['esteem:vesper:-2']),
    ]),
    'crate': N(t("He lifts the lid a hand's width, no more. The first label reads Little Susan Gale, nine years, April, and under it in another pen someone has written a price.",
                 "Ele levanta a tampa um palmo, não mais. A primeira etiqueta diz Susaninha Gale, nove anos, abril, e embaixo, com outra pena, alguém escreveu um preço."), [
        O(t("She was nine, Bellamy.", "Ela tinha nove anos, Bellamy."), 'nine'),
        O(t("A good price. I will carry them.", "Um bom preço. Eu levo."), 'agree', do=['conscience:+2']),
        O(t("I am not touching that cart.", "Não encosto nessa carroça."), 'refuse', do=['conscience:-1', 'rumour:bellamy_cellar']),
    ]),
    'nine': N(t("Consumption. She had three weeks and a mother with four others to feed, and the three weeks fetched a winter of bread. You may judge the arithmetic, patron, but you may not say it was wrong.",
                "Tísica. Ela tinha três semanas e uma mãe com outros quatro para alimentar, e as três semanas renderam um inverno de pão. Pode julgar a conta, cliente, mas não pode dizer que ela estava errada."), [
        O(t("I will carry them, and I will ask that mother.", "Eu levo, e vou perguntar a essa mãe."), 'agree', do=['conscience:-1']),
        O(t("Then I will not be part of the arithmetic.", "Então não vou fazer parte da conta."), 'refuse', do=['conscience:-1']),
    ]),
    'ulf': N(t("Moonsteel? From wolves? My dear patron, I have never heard of moonsteel, wolves, or double. Thirty-six emeralds, and I should like you to forget the alphabet.",
               "Aço-lunar? De lobos? Meu caro cliente, nunca ouvi falar de aço-lunar, de lobos, nem de dobro. Trinta e seis esmeraldas, e eu agradeceria se você esquecesse o alfabeto."), [
        O(t("Already forgetting. Point me at the cart.", "Já estou esquecendo. Mostre a carroça."), 'agree', do=['flag:bellamy_leverage', 'give:minecraft:emerald*6', 'conscience:+1'], weight='major'),
    ]),
    'agree': N(t("Splendid. Keep them upright and out of the light, as they bruise. And if the thing with poor manners is still on the road, do encourage it to reconsider.",
                 "Esplêndido. Mantenha-as em pé e longe da luz, que elas se magoam. E se a coisa sem modos ainda estiver na estrada, convença-a a repensar."), [
        O(t("I am going.", "Estou indo."), 'end', do=['quest.start:supply', 'flag:bellamy_carried_crates'], weight='major'),
    ]),
    'refuse': N(t("Principles. A lovely luxury, patron, and very dear this season; I price them at roughly forty bottles.",
                  "Princípios. Um luxo adorável, cliente, e caríssimo nesta estação; eu os avalio em cerca de quarenta garrafas."), end=True),
}, tags=['char:bellamy', 'faction:vesper', 'arc:2', 'kind:arc', 'trigger:talk', 'needs:flag:seen_bellamy_1']))

SCENES.append(S('bellamy_3', 'bellamy', {
    'start': N(t("The door behind his counter opens onto the back ward of the Vesper infirmary, twelve beds and a smell of camphor and pennies. A woman holds a man's arm with a needle mark in the crook of it and says, he never signed, he could not hold a pen for a month.",
                 "A porta atrás do balcão dá para a ala dos fundos da enfermaria Vesper, doze leitos e um cheiro de cânfora e moeda. Uma mulher segura o braço de um homem com uma marca de agulha na dobra e diz: ele nunca assinou, faz um mês que não segura uma pena."), [
        O(t("Bellamy. Come here and explain this.", "Bellamy. Venha cá explicar isto."), 'explain', do=['flag:bellamy_infirmary_truth']),
        O(t("Who signed for him, madam?", "Quem assinou por ele, senhora?"), 'agathe', do=['flag:bellamy_infirmary_truth']),
        O(t("[Gaze of Command] Every nurse in this room, tell me how many.", "[Olhar de Comando] Todas as enfermeiras desta sala, digam quantos."), 'count', if_=['art:gaze_of_command'], show=True,
          why=t("[Gaze of Command] you need the art", "[Olhar de Comando] você precisa da arte"), do=['flag:bellamy_infirmary_truth', 'conscience:+1']),
    ]),
    'agathe': N(t("The porter signed, she says, with an X, for a shilling. She is Agathe Coyle, and she would like to know which bottle is her husband, so that nobody drinks him at a party.",
                  "O porteiro assinou, ela diz, com um xis, por uma moeda. Chama-se Agathe Coyle, e gostaria de saber qual garrafa é o marido, para que ninguém o beba numa festa."), [
        O(t("Bring me Bellamy.", "Tragam o Bellamy."), 'explain'),
    ]),
    'count': N(t("Forty-one since Easter, the eldest nurse says in the flat voice of the held. Twenty-nine signed. Twelve were signed for.",
                 "Quarenta e um desde a Páscoa, diz a enfermeira mais velha, na voz chapada de quem está preso ao olhar. Vinte e nove assinaram. Por doze, assinaram."), [
        O(t("Bring me Bellamy.", "Tragam o Bellamy."), 'explain'),
    ]),
    'explain': N(t("They are dying anyway, patron, and I am the only man in Vesper who pays them for it. Close me and the twenty-nine who chose lose their bread along with the twelve who did not. So, what shall it be, and shall I wrap it?",
                   "Eles morrem de qualquer jeito, cliente, e eu sou o único homem em Vesper que lhes paga por isso. Feche-me e os vinte e nove que escolheram perdem o pão junto com os doze que não escolheram. Então, o que vai ser, e quer que embrulhe?"), [
        O(t("It closes. Tonight.", "Fecha. Esta noite."), 'closed', do=['flag:bellamy_cellar_closed', 'conscience:-1', 'esteem:vesper:-4', 'rumour:bellamy_cellar'], weight='major'),
        O(t("It stays open. Only the willing, and full price to the families.", "Fica aberto. Só os que querem, e preço cheio às famílias."), 'honest', do=['flag:bellamy_made_honest', 'esteem:vesper:+2'], weight='major'),
        O(t("It stays open, and a third of it is mine.", "Fica aberto, e um terço é meu."), 'partner', do=['flag:bellamy_partner', 'conscience:+2', 'esteem:vesper:+5'], weight='defining',
          confirm=t("You will profit from the twelve who never consented, and every bottle afterwards will know it. This cannot be undone.", "Você vai lucrar com os doze que nunca consentiram, e toda garrafa daqui em diante saberá disso. Isso não pode ser desfeito.")),
    ]),
    'closed': N(t("He takes the keys off his watch chain one at a time and lays them on Agathe Coyle's blanket, as if he were paying her. I hope you bake, patron, he says. There will be twenty-nine families at your door by Sunday.",
                  "Ele tira as chaves da corrente do relógio uma a uma e as põe sobre o cobertor de Agathe Coyle, como se estivesse pagando a ela. Espero que você saiba fazer pão, cliente, diz. No domingo haverá vinte e nove famílias na sua porta."), end=True),
    'honest': N(t("Full price. You will ruin me into respectability, and I want it on record that I find the sensation disgusting.",
                  "Preço cheio. Você vai me arruinar até eu virar respeitável, e quero que conste que acho a sensação repugnante."), end=True),
    'partner': N(t("A third, partner. You will find the money extremely clean, because I have it washed. Do not visit this ward again; it unsettles the product.",
                   "Um terço, sócio. Vai achar o dinheiro muito limpo, porque eu mando lavar. Não volte a esta ala; incomoda o produto."), end=True),
}, tags=['char:bellamy', 'faction:vesper', 'arc:3', 'kind:arc', 'trigger:talk', 'needs:flag:seen_bellamy_2']))

SCENES.append(S('bellamy_4a', 'bellamy', {
    'start': N(t("The shop is boarded, and Bellamy sits on the step in a coat with no watch chain. Behind you a boy of seven has been waiting an hour to ask why the bread stopped coming, now that his father is dying for free.",
                 "A loja está pregada com tábuas, e o Bellamy está sentado no degrau, de casaco sem corrente de relógio. Atrás de você, um menino de sete anos espera há uma hora para perguntar por que o pão parou de vir, agora que o pai dele está morrendo de graça."), [
        O(t("The bread will come. From me.", "O pão vai vir. De mim."), 'bread', if_=['item:minecraft:emerald*16'], show=True,
          why=t("[16 emeralds] a winter of bread is not cheap", "[16 esmeraldas] um inverno de pão não sai barato")),
        O(t("Because the price was a child.", "Porque o preço era uma criança."), 'truth'),
        O(t("Bellamy. Answer the boy.", "Bellamy. Responda ao menino."), 'answer', do=['conscience:+1']),
    ]),
    'bread': N(t("Bellamy watches the emeralds go into the baker's hand and for once does not price anything aloud. Then he says, quietly, the Gales take rye, and the Coyle woman will not eat crust.",
                 "Bellamy vê as esmeraldas irem para a mão do padeiro e, pela primeira vez, não diz o preço de nada em voz alta. Depois fala, baixinho: os Gale comem centeio, e a Coyle não come a casca."), [
        O(t("Then you will deliver it.", "Então você entrega."), 'end', do=['take:minecraft:emerald*16', 'flag:bellamy_bread_paid', 'conscience:-2', 'esteem:vesper:+3'], weight='major'),
    ]),
    'truth': N(t("The boy considers this with terrible patience. Would my father have been a good price, he asks, and nobody on the street has an answer for him.",
                 "O menino considera isso com uma paciência terrível. O meu pai teria dado um bom preço, pergunta, e ninguém na rua tem resposta para ele."), end=True),
    'answer': N(t("It stopped, young man, because someone decided your father should keep all of himself. He takes off his coat and puts it around the boy, and says it is worth three emeralds, so do not let anyone give you less.",
                  "Parou, meu bem, porque alguém decidiu que o seu pai devia ficar inteiro. Ele tira o casaco, põe no menino e diz: vale três esmeraldas, então não deixe ninguém lhe dar menos."), end=True),
}, tags=['char:bellamy', 'faction:vesper', 'arc:4a', 'kind:arc', 'trigger:talk', 'needs:flag:seen_bellamy_3', 'needs:flag:bellamy_cellar_closed']))

SCENES.append(S('bellamy_4b', 'bellamy', {
    'start': N(t("Every label is written by the hand it came from now, shaky capitals and all, and it has been appalling for margins. This one came in yesterday, patron. It is addressed to you.",
                 "Agora cada etiqueta é escrita pela mão de onde veio, com maiúsculas tremidas e tudo, e tem sido um horror para a margem de lucro. Esta chegou ontem, cliente. Está endereçada a você."), [
        O(t("Read it to me.", "Leia para mim."), 'letter'),
        O(t("I do not want it.", "Não quero."), 'unread', do=['conscience:+1']),
        O(t("[Merciful] Let me take it to the family myself.", "[Piedoso] Deixe que eu leve à família."), 'family', if_=['conscience<=-1'], show=True,
          why=t("[Merciful] they would not open the door to you", "[Piedoso] eles não abririam a porta para você")),
    ]),
    'letter': N(t("He clears his throat. To the one who made the man pay. I was Elias Penn, a cooper, and this bottle bought my Jenny a sewing machine, so pull up a chair, drink it slowly and think of something decent.",
                  "Ele pigarreia. A quem fez o homem pagar. Eu fui Elias Penn, tanoeiro, e esta garrafa comprou uma máquina de costura para a minha Jenny, então puxe uma cadeira, beba devagar e pense em alguma coisa decente."), [
        O(t("Then I will pull up a chair.", "Então vou puxar uma cadeira."), 'end', do=['give:noctis:vintage_noble*1', 'conscience:-1'], weight='major'),
        O(t("Sell it again. Give Jenny the second price too.", "Venda de novo. Dê à Jenny o segundo preço também."), 'end', do=['esteem:vesper:+3', 'conscience:-1']),
    ]),
    'unread': N(t("Then it goes on the top shelf with the others nobody wants to know. You would be amazed how well they keep.",
                  "Então vai para a prateleira de cima, com as outras que ninguém quer conhecer. Você ficaria espantado com o quanto elas duram."), end=True),
    'family': N(t("He wraps it in brown paper himself and will not charge for the paper. It is the first free thing in the history of this establishment, he says, and you are to tell nobody.",
                  "Ele mesmo embrulha em papel pardo e não cobra o papel. É a primeira coisa de graça na história deste estabelecimento, diz, e você não deve contar a ninguém."), [
        O(t("Your secret is safe.", "O seu segredo está seguro."), 'end', do=['quest.start:funeral', 'esteem:vesper:+4'], weight='major'),
    ]),
}, tags=['char:bellamy', 'faction:vesper', 'arc:4b', 'kind:arc', 'trigger:talk', 'needs:flag:seen_bellamy_3', 'needs:flag:bellamy_made_honest']))

SCENES.append(S('bellamy_4c', 'bellamy', {
    'start': N(t("Your third, partner, in a velvet bag, and to celebrate the quarter a special bottle. An Agathe Coyle. She took ill after her husband, such a loyal woman.",
                 "O seu terço, sócio, num saco de veludo, e para celebrar o trimestre uma garrafa especial. Uma Agathe Coyle. Adoeceu depois do marido, mulher tão leal."), [
        O(t("Pour it.", "Sirva."), 'poured', do=['conscience:+2', 'give:noctis:vintage_noble*1'], weight='major'),
        O(t("This partnership is over.", "A sociedade acabou."), 'over', do=['flag:bellamy_cellar_closed', 'conscience:-1', 'esteem:vesper:-6'], weight='major'),
        O(t("[Ruthless] Find out who made her ill.", "[Implacável] Descubra quem a fez adoecer."), 'who', if_=['conscience>=2'], show=True,
          why=t("[Ruthless] you would have to already think that way", "[Implacável] você precisaria já pensar assim")),
    ]),
    'poured': N(t("It is very good. That is the worst thing about it, and he watches you learn it with the patience of a man who learned it long before you.",
                  "É muito bom. É a pior coisa a respeito dele, e o Bellamy observa você aprender isso com a paciência de quem aprendeu muito antes."), end=True),
    'over': N(t("As you like, partner-that-was. The dead have an excellent memory for shareholders, and I should not walk past that ward alone for a while.",
                "Como quiser, ex-sócio. Os mortos têm ótima memória para acionistas, e eu não passaria sozinho por aquela ala por uns tempos."), end=True),
    'who': N(t("He does not pretend to be offended, which is how you know. A porter with a talent for tea, he says, and if you would like him removed it can be done at cost.",
               "Ele não finge ofensa, e é assim que você sabe. Um porteiro com talento para o chá, diz, e se quiser que seja removido, dá para fazer a preço de custo."), [
        O(t("At cost, then.", "A preço de custo, então."), 'end', do=['quest.start:bounty', 'conscience:+1'], weight='major'),
    ]),
}, tags=['char:bellamy', 'faction:vesper', 'arc:4c', 'kind:arc', 'trigger:talk', 'needs:flag:seen_bellamy_3', 'needs:flag:bellamy_partner']))
