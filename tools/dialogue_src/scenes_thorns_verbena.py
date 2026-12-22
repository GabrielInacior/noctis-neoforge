"""Court of Thorns: the arc of Lady Verbena of the Seventh Petal, who is turning into roses and would rather die than be seen at it."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'verbena': ('Lady Verbena of the Seventh Petal', 'thorns', "noble; purring, sensory, calls everyone 'sweet thing', compliments with barbs; rose-rot is turning her to petals")}
FLAGS = {
    'verbena_met': 'The player has been received in Verbena\'s bathing garden.',
    'verbena_drank': 'The player drank the cup Verbena offered at the first meeting.',
    'verbena_named_girl': 'The player gave Verbena the name of the thrall girl who sold her petals; the girl was pruned.',
    'verbena_kept_girl': 'The player refused to give Verbena the name of the thrall girl, or gave her a false one.',
    'verbena_told_keys': 'The player told Verbena that someone is cutting keys for the garden thralls.',
    'verbena_mercy': 'The player ended Verbena at her own request, before the rot reached her face.',
    'verbena_lie': 'The player agreed to keep Verbena hidden and to lie for her until nothing is left.',
    'verbena_unveiled': 'The player persuaded Verbena to walk into the Court without her veil.',
    'verbena_wine_told': 'The player told Verbena that the Court wine is what kept her from feeling the rot.',
    'verbena_heir': 'The player accepted Verbena\'s last patronage: her seat in the Court in name, her enemies in fact.',
}
RIPPLES = {}
RUMOURS = {
    'thorns_rot': ("They say there is a lady in Thorn Court who sheds petals where other women shed hair.", "Dizem que há uma dama na Corte de Espinhos que solta pétalas onde as outras soltam cabelo."),
    'court_wine_numb': ("Nobody in Thorn Court has lost their temper in thirty years, and some of us have started looking at the wine.", "Ninguém na Corte de Espinhos perde a calma há trinta anos, e tem gente começando a olhar para o vinho."),
    'thralls_keys': ("The brooches the garden thralls wear open locks, and the locks have started opening.", "Os broches dos servos do jardim abrem fechaduras, e as fechaduras começaram a abrir."),
}

# ------------------------------------------------------------------ 1: the invitation
SCENES.append(S('verbena_1', 'verbena', {
    'start': N(t("You came. They usually send a cousin first, to see whether I bite. Sit where the light is bad, sweet thing, it does wonderful things for both of us. Do taste this.",
                 "Você veio. Costumam mandar um primo na frente, para ver se eu mordo. Sente onde a luz é ruim, doçura, ela faz maravilhas por nós. Prove isto, vá."), [
        O(t("Drink.", "Beber."), 'drank', do=['flag:verbena_drank', 'flag:verbena_met', 'esteem:+3']),
        O(t("Your servant has swept this floor twice since I came in. What is she sweeping?", "A sua criada varreu este chão duas vezes desde que entrei. O que ela varre?"), 'petals', do=['flag:verbena_met']),
        O(t("[Lilin] There is blood under the perfume. A great deal of perfume.", "[Lilin] Há sangue debaixo do perfume. E há muito perfume."), 'lilin', if_=['line:lilin'], show=True,
          why=t("[Lilin Coven] only that blood reads through attar of roses", "[Sabá Lilin] só esse sangue lê através da essência de rosas"), do=['flag:verbena_met', 'esteem:+2']),
        O(t("I do not drink what I did not see poured.", "Não bebo o que não vi servir."), 'refused', do=['flag:verbena_met', 'esteem:-2']),
    ]),
    'drank': N(t("Girl's blood, rose water, a clove, and one thing I will not name until you like me. You did not even look at the cup first. I shall have to decide whether that was courage or breeding.",
                 "Sangue de moça, água de rosas, um cravo, e uma coisa que só conto quando você gostar de mim. Você nem olhou para a taça. Vou ter de decidir se foi coragem ou berço."), [
        O(t("And which pleases you more?", "E qual dos dois agrada mais?"), 'breeding'),
        O(t("Why do you wear a veil indoors?", "Por que o véu, dentro de casa?"), 'veil'),
    ]),
    'petals': N(t("Petals. It is a garden, sweet thing, things fall off. That you watch floors instead of my throat is very nearly an insult.",
                  "Pétalas. É um jardim, doçura, as coisas caem. Que você olhe para o chão e não para o meu pescoço é quase uma ofensa."), [
        O(t("Nothing is planted in this room.", "Não há nada plantado nesta sala."), 'sharp', do=['rumour:thorns_rot']),
        O(t("Then forgive me. I shall attend to the throat.", "Então me perdoe. Vou me dedicar ao pescoço."), 'breeding', do=['esteem:+2']),
    ]),
    'lilin': N(t("Ah. One of the word-drinkers. You will have the grace to smell nothing at all for as long as we are friends, and I will have the grace to be very good to my friends.",
                 "Ah. Uma dessas criaturas que bebem palavras. Você terá a delicadeza de não sentir cheiro nenhum enquanto formos amigos, e eu terei a delicadeza de tratar muito bem os meus amigos."), end=True),
    'refused': N(t("How provincial. In this Court a poisoned cup is a compliment; it means somebody thought you worth the price of the poison. Come back when you feel expensive.",
                   "Que provinciano. Nesta Corte, uma taça envenenada é um elogio: quer dizer que alguém achou que você valia o preço do veneno. Volte quando tiver encarecido."), end=True),
    'breeding': N(t("Courage is for people who expect to lose something. Come again on a dark evening, sweet thing. I have a small need, and you have the face for it.",
                    "Coragem é para quem espera perder alguma coisa. Volte numa noite escura, doçura. Tenho uma pequena necessidade, e você tem cara de quem a resolve."), end=True),
    'veil': N(t("Because a woman of the Seventh Petal has six hundred enemies and one profile. Never give them both at once.",
                "Porque uma dama da Sétima Pétala tem seiscentos inimigos e um perfil só. Nunca se entrega os dois ao mesmo tempo."), end=True),
    'sharp': N(t("No. Nothing is. Observe how much I am beginning to like you, and observe how dangerous a position that is to occupy.",
                 "Não. Nada. Repare no quanto começo a gostar de você, e repare em que posição perigosa isso coloca você."), end=True),
}, tags=['char:verbena', 'faction:thorns', 'arc:1', 'kind:arc', 'needs:level>=55']))

# ------------------------------------------------------------------ 2: the lotus and the girl
SCENES.append(S('verbena_2', 'verbena', {
    'start': N(t("There is a flower on the Pale's mirror lakes that closes a skin the way a letter is sealed. I want one. I also want the name of the little thrall who has been selling my petals to the apothecaries, by the ounce, as mine.",
                 "Há uma flor nos Lagos-espelho dos Pálidos que fecha uma pele como se lacra uma carta. Quero uma. Quero também o nome da servinha que anda vendendo as minhas pétalas aos boticários, por onça, dizendo que são minhas."), [
        O(t("I will bring the flower. What happens to the thrall?", "Trago a flor. O que acontece com a serva?"), 'pruning'),
        O(t("I have a mirror lotus with me.", "Trouxe um lótus-espelho comigo."), 'handed', if_=['item:noctis:mirror_lotus*1'], show=True,
          why=t("[Item] you carry no mirror lotus", "[Item] você não traz um lótus-espelho"), do=['take:noctis:mirror_lotus*1', 'esteem:+5'], weight='major'),
        O(t("Your thralls have better things to steal. Someone is cutting them keys.", "Os seus servos têm coisa melhor para roubar. Alguém anda cortando chaves para eles."), 'keys', if_=['flag:isaure_frees_thralls'], show=True,
          why=t("[Knows the keys] you have learned nothing of the thralls' keys", "[Conhece as chaves] você nada sabe das chaves dos servos"), do=['flag:verbena_told_keys', 'esteem:+6', 'conscience:+1', 'rumour:thralls_keys'], weight='major'),
        O(t("Find another pair of hands.", "Arranje outro par de mãos."), 'refused', do=['esteem:-4']),
    ]),
    'pruning': N(t("She is pruned. It is a garden word, and it means what you fear it means, but it is done in the morning and there is music.",
                   "Será podada. É palavra de jardim, e quer dizer o que você teme, mas faz-se de manhã e há música."), [
        O(t("The one who sweeps with full pockets. Lise, on the east trellis.", "A que varre com os bolsos cheios. Lise, da treliça leste."), 'named', do=['flag:verbena_named_girl', 'quest.start:relic', 'conscience:+2', 'esteem:+4'], weight='major'),
        O(t("You get the flower. You do not get the girl.", "Você fica com a flor. Com a moça, não."), 'kept', do=['flag:verbena_kept_girl', 'quest.start:relic', 'conscience:-1', 'esteem:-2'], weight='major'),
        O(t("[Dominate] There never was a girl. The petals blew over the wall.", "[Dominar] Nunca houve moça nenhuma. O vento levou as pétalas por cima do muro."), 'wind', if_=['art:dominate'], show=True,
          why=t("[Dominate] you need the art", "[Dominar] você precisa da arte"), do=['flag:verbena_kept_girl', 'quest.start:relic', 'conscience:-1'], weight='major'),
    ]),
    'handed': N(t("Already. You have the vulgarity of competence, and I adore it. Put it on the tray; I would rather you did not see my hands take it.",
                  "Já. Você tem a vulgaridade dos competentes, e eu adoro. Ponha na bandeja; prefiro que não veja as minhas mãos pegando."), [
        O(t("What is wrong with your hands?", "O que há com as suas mãos?"), 'hands'),
        O(t("As you like.", "Como quiser."), 'end'),
    ]),
    'hands': N(t("They are older than the rest of me. Ask me again when you have earned the right to be sorry.",
                 "São mais velhas do que o resto de mim. Pergunte de novo quando tiver merecido o direito de sentir muito."), end=True),
    'keys': N(t("Keys. In my Court, under my nose, and you bring it to me wrapped like a present. I shall watch every locksmith in the capital, sweet thing, and I shall remember who taught me to.",
                "Chaves. Na minha Corte, debaixo do meu nariz, e você me traz isso embrulhado feito presente. Vou vigiar cada serralheiro da capital, doçura, e vou lembrar quem me ensinou."), end=True),
    'named': N(t("Lise. There will be music on Friday. You need not attend; most people find that the second one is easier.",
                 "Lise. Haverá música na sexta. Não precisa ir; a maioria acha que a segunda é mais fácil."), end=True),
    'kept': N(t("A conscience. How daring, to wear one in this climate. Bring me my flower, and when the girl sells you as well, come and tell me how it felt.",
                "Uma consciência. Que ousadia, usar isso neste clima. Traga a minha flor, e quando a moça vender você também, venha me contar o que sentiu."), end=True),
    'wind': N(t("...The wind. Yes. How silly of me, there has been such a wind. What were we saying?",
                "...O vento. Sim. Que tolice a minha, tem ventado tanto. Do que falávamos?"), end=True),
    'refused': N(t("Then run along and be virtuous somewhere with worse upholstery.",
                   "Então vá praticar a virtude em algum lugar com estofado pior."), end=True),
}, tags=['char:verbena', 'faction:thorns', 'arc:2', 'kind:arc', 'needs:level>=55', 'needs:flag:seen_verbena_1']))

# ------------------------------------------------------------------ 3: the veil comes off
SCENES.append(S('verbena_3', 'verbena', {
    'start': N(t("Shut the door. The lotus held for nine days. Look at me, and if you make a sound I will have your tongue pressed in a book.",
                 "Feche a porta. O lótus aguentou nove dias. Olhe para mim, e se fizer um ruído eu mando prensar a sua língua dentro de um livro."), [
        O(t("Look.", "Olhar."), 'seen'),
        O(t("I will not look until you ask it as a favour.", "Só olho se você me pedir como um favor."), 'favour'),
        O(t("Your wine has hidden this from you for years. It numbs the whole Court.", "O seu vinho escondeu isso de você por anos. Ele anestesia a Corte inteira."), 'wine', if_=['flag:fenwick_wine_docile'], show=True,
          why=t("[Knows the wine] you do not know what is in the Court's wine", "[Conhece o vinho] você não sabe o que há no vinho da Corte"), do=['flag:verbena_wine_told']),
    ]),
    'favour': N(t("...Please. I have not said that word since there was a Holy Roman Empire. Please look at me.",
                  "...Por favor. Não digo essa palavra desde que havia um Sacro Império. Por favor, olhe para mim."), [
        O(t("Look.", "Olhar."), 'seen', do=['esteem:+2']),
    ]),
    'wine': N(t("So I did not rot painlessly by the grace of my breeding. I was drugged into good manners. Then look at what the good manners were sitting on.",
                "Então não apodreci sem dor por graça do meu berço. Fui dopada até ter bons modos. Pois olhe em cima de que os bons modos estavam sentados."), [
        O(t("Look.", "Olhar."), 'seen', do=['rumour:court_wine_numb']),
    ]),
    'seen': N(t("The veil comes away with a sound like wet paper. From the cheekbone down there is no flesh, only roses, packed tight and red and breathing slightly, and when she blinks a petal leaves her eyelid and lands on the table between you.",
                "O véu sai com um som de papel molhado. Da maçã do rosto para baixo não há carne, só rosas, apertadas, vermelhas, respirando de leve, e quando ela pisca uma pétala se solta da pálpebra e pousa na mesa, entre vocês."), [
        O(t("How long do you have?", "Quanto tempo resta?"), 'time'),
        O(t("You are still the most frightening person in this city.", "Você continua sendo a pessoa mais assustadora desta cidade."), 'time', do=['esteem:+3']),
    ], speaker='narrator'),
    'time': N(t("Until the first frost on the Weeping Grove. Then I will be a bush, and some cousin will cut me for a centrepiece. So I have three proposals, sweet thing, and you will choose, because I find I cannot.",
                "Até a primeira geada no Bosque Chorão. Depois serei um arbusto, e algum primo vai me podar para enfeitar a mesa. Tenho três propostas, doçura, e quem escolhe é você, porque descobri que eu não consigo."), [
        O(t("End it tonight, while there is still a face to remember.", "Acabar esta noite, enquanto ainda há um rosto para lembrar."), 'mercy', weight='defining',
          confirm=t("You will kill her with your own hands, at her wish, and the Court will need a culprit. This cannot be undone.", "Você vai matá-la com as próprias mãos, a pedido dela, e a Corte vai precisar de um culpado. Isso não pode ser desfeito."),
          do=['flag:verbena_mercy', 'conscience:-1', 'esteem:-4', 'ripple:5d:set_verbena_heir']),
        O(t("Hide. I will lie for you until there is nothing left to lie about.", "Esconda-se. Eu minto por você até não sobrar nada sobre o que mentir."), 'lie', do=['flag:verbena_lie', 'quest.start:masquerade', 'esteem:+5'], weight='major'),
        O(t("Walk into the Court without the veil. Make them look.", "Entre na Corte sem o véu. Obrigue todos a olhar."), 'walk', do=['flag:verbena_unveiled', 'conscience:+1', 'rumour:thorns_rot'], weight='major'),
    ]),
    'mercy': N(t("Behind the left ear, then, where the roses have not reached. Put on something handsome first. I will not be killed by a person in travelling clothes.",
                 "Atrás da orelha esquerda, então, onde as rosas ainda não chegaram. Vista algo bonito antes. Recuso-me a ser morta por alguém em roupa de viagem."), end=True),
    'lie': N(t("I shall have a fever, then an affair, then a religious crisis, in that order, and you will confirm every one. It will be the best season of my life.",
               "Terei uma febre, depois um caso, depois uma crise religiosa, nessa ordem, e você vai confirmar todos. Vai ser a melhor temporada da minha vida."), end=True),
    'walk': N(t("Six hundred enemies. One profile, and half of it is compost. Give me your arm, and if I fall, catch the expensive side.",
                "Seiscentos inimigos. Um perfil, e metade dele é adubo. Dê-me o seu braço, e se eu cair, segure o lado caro."), end=True),
}, tags=['char:verbena', 'faction:thorns', 'arc:3', 'kind:arc', 'needs:level>=55', 'needs:flag:seen_verbena_2']))

# ------------------------------------------------------------------ 4a: mercy
SCENES.append(S('verbena_4a', 'verbena', {
    'start': N(t("A rosebush has come up through her mattress in five days, blood red to the root. Tied to the lowest cane with her own hair ribbon is a letter, addressed to sweet thing, in case there was any doubt.",
                 "Em cinco dias, uma roseira furou o colchão dela, vermelha até a raiz. Amarrada ao galho mais baixo com a fita do cabelo dela há uma carta, endereçada a doçura, caso houvesse alguma dúvida."), [
        O(t("Open the letter.", "Abrir a carta."), 'letter'),
        O(t("Cut one rose and leave the letter closed.", "Cortar uma rosa e deixar a carta fechada."), 'rose', do=['give:noctis:bloodrose_petal*3']),
        O(t("[Thornhide] Put a hand in the soil. Is she still in there?", "[Thornhide] Pôr a mão na terra. Ela ainda está aí?"), 'root', if_=['line:thornhide'], show=True,
          why=t("[Thornhide Circle] only that oath can ask a plant anything", "[Círculo Thornhide] só esse juramento sabe perguntar a uma planta")),
    ], speaker='narrator'),
    'letter': N(t("You were punctual and you dressed properly, for which I forgive you the rest. I leave you my seat on the Seventh Petal, which comes with a view and three cousins who will try to murder you. Do taste everything first.",
                  "Você chegou na hora e se vestiu direito, e por isso perdoo o resto. Deixo para você o meu assento na Sétima Pétala, que vem com vista e três primos que vão tentar matar você. Prove tudo antes."), [
        O(t("Accept the seat, cousins included.", "Aceitar o assento, com primos e tudo."), 'heir', if_=['flag:verbena_heir'], show=True,
          why=t("[Wait] the Court has not yet read her will", "[Espere] a Corte ainda não leu o testamento dela"), do=['esteem:thorns:+10', 'give:noctis:royal_garnet*2', 'quest.start:rivalry'], weight='major'),
        O(t("Burn the letter. Let them think she chose nobody.", "Queimar a carta. Que pensem que ela não escolheu ninguém."), 'burnt', do=['esteem:thorns:-3', 'conscience:-1']),
    ]),
    'heir': N(t("The first cousin sends flowers before the ink is dry. They are beautiful, and the water in the vase is faintly blue.",
                "O primeiro primo manda flores antes de a tinta secar. São lindas, e a água do vaso está levemente azul."), end=True),
    'burnt': N(t("The paper curls and smells, for a moment, of attar and clove. The Court will invent a lover for her by midweek, and he will be much worthier than you.",
                 "O papel se enrola e cheira, por um instante, a rosas e cravo. Até quarta a Corte terá inventado um amante para ela, e ele será muito mais digno do que você."), end=True),
    'rose': N(t("It comes away warm. There is a thorn on the stem shaped exactly like the edge of a fingernail.",
                "Ela se solta morna. No cabo há um espinho com o formato exato da borda de uma unha."), end=True),
    'root': N(t("Something in the dark under the roots closes gently around one of your fingers and holds it, the way a hand holds a hand at a deathbed. Then it lets go.",
                "Alguma coisa no escuro, debaixo das raízes, se fecha de leve em volta de um dedo seu e o segura, como se segura uma mão junto a um leito de morte. Depois solta."), end=True),
}, tags=['char:verbena', 'faction:thorns', 'arc:4a', 'kind:arc', 'needs:flag:seen_verbena_3', 'needs:flag:verbena_mercy']))

# ------------------------------------------------------------------ 4b: the lie
SCENES.append(S('verbena_4b', 'verbena', {
    'start': N(t("She receives behind a lacquered screen now, and the Court believes she has converted to something austere. Only her voice comes over the top, and now and then a petal underneath. Come, tell me what I am dying of this week.",
                 "Ela agora recebe atrás de um biombo de laca, e a Corte acredita que se converteu a alguma coisa austera. Por cima só passa a voz, e de vez em quando, por baixo, uma pétala. Venha, conte-me do que estou morrendo esta semana."), [
        O(t("A duellist from the Sanguine Sea broke your heart.", "Um duelista do Mar Sanguíneo partiu o seu coração."), 'duel', do=['esteem:thorns:+4']),
        O(t("Nothing. You are dying of nothing. I came to sit with you.", "De nada. Você não está morrendo de nada. Vim ficar com você."), 'sit', do=['conscience:-1']),
        O(t("[Esteem 40] Teach me something before the frost.", "[Estima 40] Ensine-me alguma coisa antes da geada."), 'lesson', if_=['esteem>=40'], show=True,
          why=t("[Esteem 40] she teaches only those she loves a little", "[Estima 40] ela só ensina a quem ama um pouco"), do=['teach:crimson_chain'], weight='major'),
    ]),
    'duel': N(t("A duellist. With a scar, I hope, and terrible prospects. Tell it to the ladies at the fountain exactly so, and weep when you reach the prospects.",
                "Um duelista. Com cicatriz, espero, e perspectivas péssimas. Conte às damas na fonte exatamente assim, e chore quando chegar às perspectivas."), end=True),
    'sit': N(t("Nobody has sat with me since I stopped being worth looking at. Stay until I have stopped talking, sweet thing. It will be a very long time, and then it will not.",
               "Ninguém se senta comigo desde que deixei de valer o olhar. Fique até eu parar de falar, doçura. Vai demorar muito, e depois não vai."), [
        O(t("Stay.", "Ficar."), 'silence', do=['esteem:thorns:+2']),
        O(t("I cannot watch this.", "Não consigo assistir a isso."), 'leave'),
    ]),
    'silence': N(t("Near dawn she is describing a dress she wore in Vienna, button by button. At the eleventh button the voice stops, and the screen smells very strongly of roses.",
                   "Perto do amanhecer ela descreve um vestido que usou em Viena, botão por botão. No décimo primeiro a voz para, e o biombo cheira muito forte a rosas."), end=True),
    'leave': N(t("No. Nobody can, that is what the screen is for. Go, and lie beautifully on your way out.",
                 "Não. Ninguém consegue, é para isso que serve o biombo. Vá, e minta bonito na saída."), end=True),
    'lesson': N(t("Give me your wrist through the gap. You do not bind a creature by pulling at it; you give it something it wants to be tied to. I learned that from three husbands.",
                  "Passe o pulso pela fresta. Não se prende uma criatura puxando; dá-se a ela alguma coisa a que ela queira estar amarrada. Aprendi isso com três maridos."), end=True),
}, tags=['char:verbena', 'faction:thorns', 'arc:4b', 'kind:arc', 'needs:flag:seen_verbena_3', 'needs:flag:verbena_lie']))

# ------------------------------------------------------------------ 4c: unveiled
SCENES.append(S('verbena_4c', 'verbena', {
    'start': N(t("Have you seen them? Eleven days, and there are countesses gluing petals to their jaws with honey. I walked in a corpse, sweet thing, and I have become the fashion.",
                 "Você viu? Onze dias, e há condessas colando pétalas no queixo com mel. Entrei um cadáver, doçura, e virei moda."), [
        O(t("Then enjoy it.", "Então aproveite."), 'enjoy', do=['esteem:thorns:+8', 'give:noctis:royal_garnet*1']),
        O(t("Some of them are infecting themselves to look like you.", "Algumas estão se infectando para ficar parecidas com você."), 'sick'),
        O(t("[Ruthless] Sell them the rot by the ounce. They will pay.", "[Implacável] Venda a podridão por onça. Elas pagam."), 'sell', if_=['conscience>=2'], show=True,
          why=t("[Ruthless] you have not the stomach for this trade yet", "[Implacável] você ainda não tem estômago para esse comércio"), do=['give:minecraft:emerald*24', 'conscience:+1', 'esteem:thorns:+3'], weight='major'),
    ]),
    'enjoy': N(t("I intend to be unbearable about it until the frost. Take the garnet from the left earring; I shall not have the ear by Sunday.",
                 "Pretendo ser insuportável até a geada. Leve a granada do brinco esquerdo; até domingo não terei mais a orelha."), end=True),
    'sick': N(t("Yes. Two girls of the Fourth Petal paid a hemomancer to give it to them. I laughed for an hour, and then I discovered that I was not laughing.",
                "Sim. Duas meninas da Quarta Pétala pagaram a um hemomante para pegar a doença. Ri por uma hora, e depois descobri que não estava rindo."), [
        O(t("Then tell them what it feels like at the end.", "Então conte a elas como é no fim."), 'truth', do=['conscience:-1', 'quest.start:amends'], weight='major'),
        O(t("They chose it. So did you, in your way.", "Elas escolheram. Você também, do seu jeito."), 'cold', do=['conscience:+1']),
    ]),
    'truth': N(t("I will tell them in the great hall, with the music stopped, and they will hate me for the rest of my month. Find me the two girls a physician before I change my mind.",
                 "Vou contar no salão grande, com a música parada, e elas vão me odiar pelo resto do meu mês. Arranje um médico para as duas antes que eu mude de ideia."), end=True),
    'cold': N(t("I chose nothing but the lighting. Still, it is kind of you to be vile to me; it is so hard to find anyone who will, now that I am an inspiration.",
                "Não escolhi nada além da iluminação. Ainda assim, é gentil da sua parte ser vil comigo; é tão difícil achar quem seja, agora que sou uma inspiração."), end=True),
    'sell': N(t("Sweet thing. Sweet, terrible thing. We will call it Essence of the Seventh Petal and put it in a very small bottle.",
                "Doçura. Doce, horrível criatura. Vamos chamar de Essência da Sétima Pétala e pôr num frasco bem pequeno."), end=True),
}, tags=['char:verbena', 'faction:thorns', 'arc:4c', 'kind:arc', 'needs:flag:seen_verbena_3', 'needs:flag:verbena_unveiled']))
