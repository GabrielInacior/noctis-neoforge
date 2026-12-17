"""Dawn Order: Quartermaster Anselm Draycott, who embezzles silver to buy thralls out of Vesper cellars."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'anselm': ('Quartermaster Anselm Draycott', 'dawn', 'Nitpicking, exasperated piety, makes everyone sign; skims Order silver to ransom thralls and buys their names from a Vesper clerk.')}
FLAGS = {
    'anselm_saw_candles': 'The player noticed that Draycott books four hundred candles a month to a chapel with nine.',
    'anselm_purse_carried': 'The player agreed to carry Draycott purse to the Vesper Belfry.',
    'anselm_helped': 'The player joined Draycott in buying thralls out of Vesper cellars.',
    'anselm_exposed': 'The player handed Draycott ledger to the Chapter auditors.',
    'anselm_cut': 'The player takes a share of Draycott skimmed silver as the price of silence.',
    'anselm_girl_named': 'The player asked the name of the thrall girl Draycott bought (Tilde) and wrote it down.',
    'anselm_second_cellar': 'Days later, a second Vesper cellar is ready to sell its thralls (set by ripple).',
}
RIPPLES = {}
RUMOURS = {
    'quartermaster_ransoms': ('The Dawn quartermaster buys a great many candles, and a great many girls with bitten necks have gone home to their mothers.',
                              'O intendente da Aurora compra velas demais, e moças demais de pescoço mordido voltaram para a casa das mães.'),
    'calliope_leaks': ('Somebody in House Vesper sells names by the line, and writes a very tidy hand.',
                       'Alguém na Casa Vesper vende nomes por linha, e tem uma letra muito bonita.'),
    'player_cruel': ('There is one who will sell a charity to its auditors and sleep soundly after.',
                     'Há quem venda uma obra de caridade aos auditores e durma bem depois.'),
}

SCENES.append(S('anselm_1', 'anselm', {
    'start': N(t('Name, purpose, and whether you intend to bleed on anything belonging to the Order. Sign here. No, here; that line is for the dead.',
                 'Nome, propósito e se pretende sangrar em alguma coisa pertencente à Ordem. Assine aqui. Não, aqui; essa linha é dos mortos.'), [
        O(t('I need supplies.', 'Preciso de suprimentos.'), 'supplies'),
        O(t('Four hundred candles a month? For one chapel?', 'Quatrocentas velas por mês? Para uma capela só?'), 'candles', if_=['conscience>=1'], show=True,
          why=t('[Ruthless] only a suspicious eye reads the ledger upside down', '[Impiedoso] só um olho desconfiado lê o livro de ponta-cabeça'), do=['flag:anselm_saw_candles']),
        O(t('God keep you, Quartermaster.', 'Deus o guarde, Intendente.'), 'bless'),
        O(t('I do not sign things.', 'Eu não assino coisas.'), 'nosign', do=['esteem:-1']),
    ]),
    'supplies': N(t('Silver shot by the dozen, bandages by the yard, and faith by the pint, which the Lord provides free and the men still manage to waste. You may trade, and you will count your change in front of me.',
                    'Balas de prata à dúzia, ataduras à jarda e fé à caneca, que o Senhor fornece de graça e os homens ainda assim desperdiçam. Pode comprar, e vai contar o troco na minha frente.'), [
        O(t('Show me.', 'Mostre.'), 'end', do=['trade']),
        O(t('And the candles?', 'E as velas?'), 'candles'),
    ]),
    'candles': N(t('The Lord is partial to candles. He is especially partial to them in months that end with a Vesper auction, which is a theological mystery I do not invite you to solve.',
                   'O Senhor tem predileção por velas. Tem predileção especial por elas nos meses que terminam em leilão de Vesper, mistério teológico que não o convido a resolver.'), [
        O(t('I will leave the mystery whole.', 'Deixo o mistério inteiro.'), 'bless', do=['esteem:+3']),
        O(t('I will solve it.', 'Vou resolver.'), 'nosign', do=['grudge:+1']),
    ]),
    'bless': N(t('And you, and may He keep a receipt. Come back if you want work that is dull, Christian and slightly criminal.',
                 'E a você, e que Ele guarde o recibo. Volte se quiser trabalho enfadonho, cristão e ligeiramente criminoso.'), end=True),
    'nosign': N(t('Then you do not exist, which spares me a form. Off you go, apparition.',
                  'Então você não existe, o que me poupa um formulário. Vá com Deus, aparição.'), end=True),
}, tags=['char:anselm', 'faction:dawn', 'arc:1', 'kind:arc']))

SCENES.append(S('anselm_2', 'anselm', {
    'start': N(t('I require a person with legs and no curiosity. This purse goes to the Vesper Belfry, third stair, under the loose board, before the night bell. Sign here.',
                 'Preciso de alguém com pernas e sem curiosidade. Esta bolsa vai para o Campanário de Vesper, terceiro degrau, debaixo da tábua solta, antes do sino da noite. Assine aqui.'), [
        O(t('Done. No questions.', 'Feito. Sem perguntas.'), 'carry', do=['quest.start:supply', 'flag:anselm_purse_carried', 'esteem:+3'], weight='major'),
        O(t('A Vesper clerk sells you names. Is that what this buys?', 'Um escrivão de Vesper lhe vende nomes. É isso que a bolsa compra?'), 'clerk', if_=['flag:calliope_sells_names'], show=True,
          why=t('[You know] you have not learned who sells names', '[Sabe] você ainda não descobriu quem vende nomes'), do=['rumour:calliope_leaks']),
        O(t('Why does the Order pay into a vampire tower?', 'Por que a Ordem paga para uma torre de vampiros?'), 'why'),
        O(t('No. Find another pair of legs.', 'Não. Arranje outro par de pernas.'), 'refuse', do=['esteem:-2']),
    ]),
    'why': N(t('The Order pays for rat traps, lamp oil and a Christmas goose. What I pay for is filed under lamp oil, and if you love me you will never say lamp again.',
               'A Ordem paga ratoeiras, óleo de lampião e um ganso de Natal. O que eu pago está lançado como óleo de lampião, e, se me quer bem, nunca mais diga lampião.'), [
        O(t('Then I will carry the lamp oil.', 'Então eu levo o óleo de lampião.'), 'carry', do=['quest.start:supply', 'flag:anselm_purse_carried']),
        O(t('I want no part of it.', 'Não quero parte nisso.'), 'refuse'),
    ]),
    'clerk': N(t('She sells me names of people kept for drinking, with the cellar and the price beside each. I have bought thirty-one of them. You will find that my contempt for her is exactly equal to my gratitude.',
                 'Ela me vende nomes de gente mantida para ser bebida, com o porão e o preço ao lado de cada um. Já comprei trinta e um. Você vai descobrir que o meu desprezo por ela é exatamente igual à minha gratidão.'), [
        O(t('Then let me carry the thirty-second.', 'Então me deixe levar o trigésimo segundo.'), 'carry', do=['quest.start:supply', 'flag:anselm_purse_carried', 'conscience:-1'], weight='major'),
        O(t('You feed a vampire house with Order silver.', 'Você engorda uma casa de vampiros com a prata da Ordem.'), 'fatten'),
    ]),
    'fatten': N(t('Yes. I have confessed it four times and the priest has begun to hide from me. Sign here or walk away; I do not have the hours for your horror as well as my own.',
                  'Sim. Confessei isso quatro vezes e o padre já se esconde de mim. Assine aqui ou vá embora; não tenho horas para o seu horror além do meu.'), [
        O(t('[Sign.]', '[Assinar.]'), 'carry', do=['quest.start:supply', 'flag:anselm_purse_carried']),
        O(t('Walk away.', 'Ir embora.'), 'refuse', do=['esteem:-3']),
    ]),
    'carry': N(t('Third stair, loose board, before the bell. If a gentleman in velvet thanks you, do not thank him back; manners are how they learn your name.',
                 'Terceiro degrau, tábua solta, antes do sino. Se um cavalheiro de veludo lhe agradecer, não agradeça de volta; é pela boa educação que eles aprendem o seu nome.'), end=True),
    'refuse': N(t('Then forget the board, the stair and the tower, in that order. Good day.',
                  'Então esqueça a tábua, o degrau e a torre, nessa ordem. Passe bem.'), end=True),
}, tags=['char:anselm', 'faction:dawn', 'arc:2', 'kind:arc', 'needs:flag:seen_anselm_1']))

SCENES.append(S('anselm_3', 'anselm', {
    'start': N(t('Your purse came back as a child. She is asleep behind the grain sacks, she has two marks on her throat and she will not let go of the blanket. Close the door, please.',
                 'A sua bolsa voltou em forma de criança. Está dormindo atrás dos sacos de grão, tem duas marcas na garganta e não larga o cobertor. Feche a porta, por favor.'), [
        O(t('What is her name?', 'Como ela se chama?'), 'tilde', do=['flag:anselm_girl_named', 'conscience:-1']),
        O(t('How much did she cost?', 'Quanto ela custou?'), 'price'),
        O(t('The auditors come at Candlemas.', 'Os auditores chegam na Candelária.'), 'audit'),
    ]),
    'tilde': N(t('Tilde. Her mother sells eels in the Hunter Village and has lit a candle for her every night for two years. You may now begin to suspect where the candles go.',
                 'Tilde. A mãe dela vende enguias na Aldeia dos Caçadores e acende uma vela por ela há dois anos, toda noite. Agora você pode começar a suspeitar para onde vão as velas.'), [
        O(t('Go on.', 'Continue.'), 'audit'),
    ]),
    'price': N(t('Fourteen silver marks, which is less than a warhorse and more than a bishop will pay for a soul. I have written it under lamp oil.',
                 'Catorze marcos de prata, menos que um cavalo de guerra e mais do que um bispo paga por uma alma. Lancei como óleo de lampião.'), [
        O(t('Go on.', 'Continue.'), 'audit'),
    ]),
    'audit': N(t('At Candlemas they will add four hundred candles and nine pews and find the difference is me. So you must decide, before I do, what kind of man I am.',
                 'Na Candelária vão somar quatrocentas velas e nove bancos, e descobrir que a diferença sou eu. Então você precisa decidir, antes de mim, que tipo de homem eu sou.'), [
        O(t('A good one. I will help you buy more.', 'Um bom. Vou ajudar você a comprar mais.'), 'help', do=['flag:anselm_helped', 'esteem:+6', 'conscience:-1', 'ripple:5d:set_anselm_second_cellar', 'rumour:quartermaster_ransoms'], weight='major'),
        O(t('A thief. A third of it is mine now.', 'Um ladrão. Um terço agora é meu.'), 'cut', do=['flag:anselm_cut', 'give:noctis:silver_ingot*4', 'conscience:+1', 'esteem:-4'], weight='major'),
        O(t('[Book] Let me redo the ledger. No one will find you.', '[Livro] Deixe-me refazer o livro. Ninguém vai achar você.'), 'forge', if_=['item:minecraft:book*1'], show=True,
          why=t('[Book] you need a clean ledger to copy into', '[Livro] você precisa de um livro limpo para copiar'), do=['take:minecraft:book*1', 'flag:anselm_helped', 'esteem:+10', 'ripple:5d:set_anselm_second_cellar'], weight='major'),
        O(t('A traitor. The auditors will have the book from me.', 'Um traidor. Os auditores vão receber o livro das minhas mãos.'), 'expose', do=['flag:anselm_exposed', 'conscience:+2', 'esteem:-10', 'rumour:player_cruel'], weight='defining',
          confirm=t('He will hang, and every cellar he meant to empty will stay full. This cannot be undone.', 'Ele vai para a forca, e todo porão que pretendia esvaziar continuará cheio. Isso não pode ser desfeito.')),
    ]),
    'help': N(t('Then God help us both, in triplicate. Come back in five days; there is a cellar on Lantern Lane with six in it and a landlord who owes money.',
                'Então que Deus nos ajude, em três vias. Volte em cinco dias; há um porão na Rua do Lampião com seis lá dentro e um senhorio atolado em dívidas.'), end=True),
    'cut': N(t('A third. So each third child will stay in the dark, and I will know which. I will write their names beside your name.',
               'Um terço. Então cada terceira criança vai ficar no escuro, e eu vou saber qual. Vou escrever o nome delas ao lado do seu.'), end=True),
    'forge': N(t('You write a beautiful lie. The nine pews become ninety, a flood eats the east transept, and somewhere the Lord is filling in an insurance claim.',
                 'Você mente com uma caligrafia linda. Os nove bancos viram noventa, uma enchente come o transepto leste e, em algum lugar, o Senhor está preenchendo um pedido de indenização.'), end=True),
    'expose': N(t('Very well. Sign here, so that they know it was you and do not thank the wrong man.',
                  'Muito bem. Assine aqui, para que saibam que foi você e não agradeçam ao homem errado.'), end=True),
}, tags=['char:anselm', 'faction:dawn', 'arc:3', 'kind:arc', 'needs:flag:seen_anselm_2']))

SCENES.append(S('anselm_4a', 'anselm', {
    'start': N(t('Tilde has grown an inch and bitten a deacon, an entirely secular bite, I am assured. We are now running a criminal enterprise of the first quality.',
                 'A Tilde cresceu um dedo e mordeu um diácono, uma mordida inteiramente secular, garantem-me. Administramos agora um empreendimento criminoso de primeira qualidade.'), [
        O(t('What does the next cellar need?', 'Do que precisa o próximo porão?'), 'next', if_=['flag:anselm_second_cellar'], show=True,
          why=t('[Too soon] the landlord has not named a price yet', '[Cedo demais] o senhorio ainda não deu preço'), do=['quest.start:escort']),
        O(t('Take this for the fund.', 'Tome, para o fundo.'), 'fund'),
        O(t('I am only here to sign.', 'Só vim assinar.'), 'sign'),
    ]),
    'next': N(t('Six people, one cart, and a coachman who will believe they have cholera. Walk beside the cart and cough convincingly.',
                'Seis pessoas, uma carroça e um cocheiro que vai acreditar que elas têm cólera. Caminhe ao lado da carroça e tussa com convicção.'), end=True),
    'fund': N(t('Put your silver on the table and your conscience back in your pocket. Every one that goes home will be told a stranger paid, and every one of them will pray for a face they invent.',
                'Ponha a prata na mesa e a consciência de volta no bolso. Cada um que volta para casa vai ouvir que um estranho pagou, e cada um vai rezar por um rosto que inventou.'), [
        O(t('[Silver x2] Here.', '[Prata x2] Aqui.'), 'paid', if_=['item:noctis:silver_ingot*2'], show=True,
          why=t('[Silver] you carry fewer than two ingots', '[Prata] você não traz dois lingotes'), do=['take:noctis:silver_ingot*2', 'esteem:+6', 'conscience:-1'], weight='major'),
        O(t('Another day.', 'Outro dia.'), 'sign'),
    ]),
    'paid': N(t('Received, with thanks, under lamp oil. Have this as well; it was on a man who will not need it.',
                'Recebido, com agradecimentos, sob a rubrica óleo de lampião. Leve isto também; estava com um homem que não vai precisar.'), end=True),
    'sign': N(t('Sign here. Then go and do something sinful and legal, for balance.',
                'Assine aqui. Depois vá fazer alguma coisa pecaminosa e legal, para equilibrar.'), end=True),
}, tags=['char:anselm', 'faction:dawn', 'arc:4a', 'kind:arc', 'needs:flag:seen_anselm_3', 'needs:flag:anselm_helped']))

SCENES.append(S('anselm_4b', 'anselm', {
    'start': N(t('I am permitted one visitor before the rope and they sent me you, which tells me God has a sense of humour and poor taste. Sit on the bucket.',
                 'Tenho direito a uma visita antes da corda e me mandaram você, o que prova que Deus tem senso de humor e mau gosto. Sente-se no balde.'), [
        O(t('Is there anyone you want told?', 'Há alguém que você queira avisar?'), 'told', do=['conscience:-1']),
        O(t('Give me the rest of the names.', 'Me dê o resto dos nomes.'), 'names', do=['quest.start:amends'], weight='major'),
        O(t('[Gaze] Tell me who else in the Order knew.', '[Olhar] Diga quem mais na Ordem sabia.'), 'gaze', if_=['art:gaze_of_command'], show=True,
          why=t('[Gaze of Command] you need the art', '[Olhar de Comando] você precisa da arte'), do=['grudge:+4']),
    ]),
    'told': N(t('An eel seller in the Hunter Village. Tell her the candles worked. She will not know what you mean, and she will keep lighting them, and that is all I ask.',
                'Uma vendedora de enguias na Aldeia dos Caçadores. Diga a ela que as velas funcionaram. Ela não vai entender e vai continuar acendendo, e é tudo o que peço.'), end=True),
    'names': N(t('Eighteen still below ground, in the lining of my left boot. You broke the only door they had. Be the next door, or be quiet about your conscience for the rest of your life.',
                 'Dezoito ainda debaixo da terra, no forro da minha bota esquerda. Você quebrou a única porta que eles tinham. Seja a próxima porta, ou cale a sua consciência pelo resto da vida.'), end=True),
    'gaze': N(t('Nobody. I kept them clean, every one, on purpose. Go and look your Chapter in the face and be disappointed in how innocent it is.',
                'Ninguém. Mantive todos limpos, de propósito. Vá olhar o seu Capítulo na cara e se decepcione com o quanto ele é inocente.'), end=True),
}, tags=['char:anselm', 'faction:dawn', 'arc:4b', 'kind:arc', 'needs:flag:seen_anselm_3', 'needs:flag:anselm_exposed']))

SCENES.append(S('anselm_4c', 'anselm', {
    'start': N(t('Your third, for the month. I have put it in a purse of its own so that it does not touch the rest; I am superstitious about contamination.',
                 'O seu terço, do mês. Pus numa bolsa à parte para não encostar no resto; sou supersticioso com contágio.'), [
        O(t('Take it back. All of it.', 'Fique com ele. Todo ele.'), 'returned', do=['unflag:anselm_cut', 'flag:anselm_helped', 'conscience:-2', 'esteem:+8'], weight='major'),
        O(t('Is it lighter than last month?', 'Está mais leve que no mês passado?'), 'lighter'),
        O(t('[Ruthless] Make it half.', '[Impiedoso] Passe a ser metade.'), 'half', if_=['conscience>=2'], show=True,
          why=t('[Ruthless] he would not believe the threat from you', '[Impiedoso] ele não acreditaria na ameaça vinda de você'), do=['give:noctis:silver_ingot*3', 'esteem:-8', 'conscience:+1'], weight='major'),
    ]),
    'returned': N(t('I had already mourned you, you understand. It is very inconvenient to be given a person back.',
                    'Eu já tinha feito o seu luto, entende? É muito inconveniente receber uma pessoa de volta.'), end=True),
    'lighter': N(t('By fourteen marks, which is the going rate for a girl from Cooper Street. I have written her name on the receipt, so that you will have read it. Sign here.',
                   'Catorze marcos, que é quanto custa hoje uma menina da Rua dos Tanoeiros. Escrevi o nome dela no recibo, para que você tenha de ler. Assine aqui.'), end=True),
    'half': N(t('Half. Then I will pray for you, and I want you to know that I mean it as a threat.',
                'Metade. Então vou rezar por você, e quero que saiba que digo isso como ameaça.'), end=True),
}, tags=['char:anselm', 'faction:dawn', 'arc:4c', 'kind:arc', 'needs:flag:seen_anselm_3', 'needs:flag:anselm_cut']))
