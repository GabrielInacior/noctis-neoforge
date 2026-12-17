"""Frostfang: Aud Winterwort, herbalist and Brenna's sister. The moon madness is on her and she hides it."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def lock(text, go, cond, why, do=(), weight='minor', confirm=None):
    return O(text, go, if_=[cond], show=True, why=why, do=list(do), weight=weight, confirm=confirm)


SCENES = []
CAST = {'aud': ('Aud Winterwort, Herbalist', 'frostfang', 'Soft, talks in herbs, says steep it; the moon madness is on her and she is hiding it from her sister the Packleader.')}
FLAGS = {
    'aud_met': 'The player has sat in Aud\'s drying room.',
    'aud_moon_madness': 'The player knows the moon madness has taken Aud. Brenna reacts if it is named to her.',
    'aud_gathered': 'The player brought Aud the wolfsbane she asked for, knowing what the dose was for.',
    'aud_tea': 'Aud chose to live, on a thinning tea that keeps her human and takes her memories.',
    'aud_walked': 'Aud chose to walk north into the ice as a wolf before she could hurt anyone.',
}
RIPPLES = {}
RUMOURS = {'aud_mad': ('The Frostfang herbalist locks her own door from the inside at night. Ask yourself who a healer hides from.', 'A herbolária de Frostfang tranca a própria porta por dentro à noite. Pergunte-se de quem uma curandeira se esconde.')}

A = ['char:aud', 'faction:frostfang', 'kind:arc']
ALIVE = ['needs:!flag:brenna_player_hand', 'needs:!flag:brenna_law_kept']

SCENES.append(S('aud_1', 'aud', {
    'start': N(t('Mind your head, the yarrow bites. Aud is upside down to the elbows in a barrel of roots, and the rafters hang so thick with bunches that it smells like a summer shut in a box.',
                 'Cuidado com a cabeça, as mil-folhas mordem. Aud está enfiada até os cotovelos num barril de raízes, e as vigas estão tão cheias de maços que o cheiro é de um verão fechado numa caixa.'), [
        O(t('I have a wound that will not close.', 'Tenho uma ferida que não fecha.'), 'wound', do=['flag:aud_met']),
        O(t('What grows in a country like this?', 'O que cresce numa terra destas?'), 'grows', do=['flag:aud_met']),
        lock(t('[Werewolf] There is wolfsbane on your breath.', '[Lobisomem] O seu hálito tem cheiro de acônito.'), 'breath', 'pact:werewolf',
             t('[Werewolf] your nose is not good enough', '[Lobisomem] o seu faro não é bom o bastante'), do=['flag:aud_met']),
        lock(t('[Vampire] Your heart is running very fast for a woman sorting roots.', '[Vampiro] O seu coração bate depressa demais para quem está separando raízes.'), 'heart', 'pact:vampire',
             t('[Vampire] you cannot hear a pulse across a room', '[Vampiro] você não ouve um pulso do outro lado da sala'), do=['flag:aud_met']),
    ], speaker='narrator'),
    'wound': N(t('Honey first, then moss, then patience. Steep it, is what I say to most things, but a wound you only keep warm and stop picking at.',
                 'Primeiro mel, depois musgo, depois paciência. Deixe em infusão, é o que digo para quase tudo, mas ferida você só mantém quente e para de cutucar.'), [
        O(t('What do I owe you?', 'Quanto lhe devo?'), 'owe', do=['give:minecraft:honeycomb*2']),
        O(t('Are we still talking about the wound?', 'Ainda estamos falando da ferida?'), 'still'),
    ]),
    'grows': N(t('Ugly, stubborn things. Saxifrage splits a boulder over thirty years by refusing to stop, and my sister is a saxifrage. I am more of a mint, I get into everything.',
                 'Coisas feias e teimosas. A saxífraga racha um rochedo em trinta anos só por se recusar a parar, e a minha irmã é uma saxífraga. Eu sou mais uma hortelã, me meto em tudo.'), [
        O(t('I like mint.', 'Gosto de hortelã.'), 'owe', do=['esteem:+3']),
        O(t('Mint has to be kept in a pot, or it takes the garden.', 'Hortelã tem de ficar no vaso, senão toma o jardim.'), 'still'),
    ]),
    'breath': N(t('She laughs and covers her mouth, both at once. I taste what I brew, any herbalist does. Be a love and do not repeat that where it can echo.',
                  'Ela ri e tapa a boca, as duas coisas de uma vez. Eu provo o que preparo, toda herbolária prova. Faça a gentileza de não repetir isso onde faça eco.'), end=True),
    'heart': N(t('Then stop listening to it, darling, it is rude. She moves so the worktable is between you, and she does it very gracefully.',
                 'Então pare de escutar, meu bem, é falta de educação. Ela se move até a bancada ficar entre vocês dois, e faz isso com muita graça.'), end=True),
    'owe': N(t('Come back alive and complain about the taste. That is the whole fee.',
               'Volte com vida e reclame do gosto. É esse o preço inteiro.'), end=True),
    'still': N(t('For a moment her hands are perfectly still in the roots. Then she says steep it, to nobody, and goes to put the kettle on.',
                 'Por um momento as mãos dela ficam completamente paradas nas raízes. Depois ela diz deixe em infusão, para ninguém, e vai pôr a chaleira no fogo.'), end=True, speaker='narrator'),
}, tags=A + ['arc:1', 'trigger:talk']))

SCENES.append(S('aud_2', 'aud', {
    'start': N(t('I need wolfsbane. Six heads, the dark blue, and it must be you who cuts it, because if I ask one of the pack they will go home and count how much I have used since harvest.',
                 'Preciso de acônito. Seis flores, das azul-escuras, e tem de ser você a cortar, porque se eu pedir a alguém da matilha a pessoa vai para casa contar quanto gastei desde a colheita.'), [
        O(t('How much have you used?', 'Quanto você gastou?'), 'much'),
        lock(t('I have six here.', 'Tenho seis aqui.'), 'much', 'item:noctis:wolfsbane*6',
             t('[6 Wolfsbane] you carry none', '[6 Acônitos] você não traz nenhum'), do=['take:noctis:wolfsbane*6', 'flag:aud_gathered'], weight='major'),
        lock(t('[Hunter] That is a hunter\'s dose. It is what we give a turning prisoner.', '[Caçador] Essa é uma dose de caçador. É o que damos a um prisioneiro em transformação.'), 'door', 'pact:hunter',
             t('[Hunter] you were never taught the prison doses', '[Caçador] nunca lhe ensinaram as doses de cárcere'), do=['flag:aud_moon_madness']),
        O(t('I do not cut poison for people who whisper.', 'Não corto veneno para quem pede cochichando.'), 'no', do=['esteem:-2']),
    ]),
    'much': N(t('Enough to kill a horse, taken in teaspoons since midsummer. When she reaches for the kettle her sleeve rides up, and her arm is ringed with bites that match her own teeth.',
                'O bastante para matar um cavalo, em colherinhas, desde o verão. Quando ela estica o braço até a chaleira a manga sobe, e o braço está cercado de mordidas que batem com os dentes dela.'), [
        O(t('How long has the moon had you?', 'Há quanto tempo a lua tem você?'), 'door', do=['flag:aud_moon_madness', 'conscience:-1']),
        O(t('Who else have you bitten?', 'Quem mais você mordeu?'), 'door', do=['flag:aud_moon_madness', 'conscience:+1', 'esteem:-2']),
    ], speaker='narrator'),
    'door': N(t('Four moons. I bolt the door from the inside and throw the key into the snow, and in the morning I am clever enough to find it. One morning I will be clever enough at night.',
                'Quatro luas. Tranco a porta por dentro e jogo a chave na neve, e de manhã sou esperta o bastante para achá-la. Uma manhã dessas vou ser esperta o bastante de noite.'), [
        O(t('Then I will sit outside your door at the full moon.', 'Então eu fico do lado de fora da sua porta na lua cheia.'), 'sit', do=['flag:aud_moon_madness', 'quest.start:defence', 'esteem:+6', 'conscience:-1'], weight='major'),
        O(t('Brenna has a right to know.', 'Brenna tem o direito de saber.'), 'brenna', do=['flag:aud_moon_madness']),
        O(t('I will tell no one, and I want no part of it.', 'Não conto a ninguém, e não quero parte nisso.'), 'no', do=['flag:aud_moon_madness', 'rumour:aud_mad']),
    ]),
    'sit': N(t('Bring something to read aloud. It does not matter what, I hear it even then, a voice that is not frightened is a sort of rope.',
               'Traga alguma coisa para ler em voz alta. Não importa o quê, eu escuto mesmo assim, uma voz sem medo é uma espécie de corda.'), end=True),
    'brenna': N(t('She has a right to a great many things and she has paid for every one. Do not hand her this bill. Let me find a gentler way to be a problem.',
                  'Ela tem direito a muitas coisas e pagou por cada uma. Não entregue a ela mais esta conta. Deixe-me achar um jeito mais delicado de ser um problema.'), end=True),
    'no': N(t('That is fair. Most bitter things are. Steep it a while, and come back if the taste changes.',
              'É justo. Quase tudo que amarga é. Deixe em infusão um tempo, e volte se o gosto mudar.'), end=True),
}, tags=A + ['arc:2', 'needs:flag:seen_aud_1'] + ALIVE))

SCENES.append(S('aud_3', 'aud', {
    'start': N(t('There are two cups on the table tonight and she has labelled them, which would be funny. The label on the left says Stay. The label on the right says Go.',
                 'Há duas xícaras na mesa esta noite e ela pôs etiqueta nas duas, o que teria graça. A etiqueta da esquerda diz Ficar. A da direita diz Ir.'), [
        O(t('Aud, what are these?', 'Aud, o que é isto?'), 'cups'),
        O(t('Sit down first. You are shaking.', 'Sente-se primeiro. Você está tremendo.'), 'cups', do=['conscience:-1']),
        lock(t('[You cut the flowers] You told me what the dose was for.', '[Você cortou as flores] Você me disse para que era a dose.'), 'cups', 'flag:aud_gathered',
             t('[The six heads] you did not bring her the flowers', '[As seis flores] não foi você quem trouxe o acônito')),
    ], speaker='narrator'),
    'cups': N(t('Stay keeps me a woman. It thins the blood until the moon cannot find me, and it thins the memory with it, a year for every winter. Go opens me all the way, and I walk north as a wolf and never come back through the door.',
                'Ficar me mantém mulher. Afina o sangue até a lua não me achar, e afina a memória junto, um ano a cada inverno. Ir me abre de uma vez, e eu caminho para o norte como loba e nunca mais volto por aquela porta.'), [
        O(t('Stay. Forget what you must, we will tell it back to you.', 'Fique. Esqueça o que for preciso, a gente conta tudo de volta.'), 'stay', do=['flag:aud_tea', 'conscience:-1', 'esteem:+6'], weight='major'),
        O(t('Go. You should not have to be less than yourself to be allowed to live.', 'Vá. Você não devia ter de ser menos do que é para ter permissão de viver.'), 'go', do=['flag:aud_walked', 'esteem:+4'], weight='major'),
        lock(t('[Moonwell] There is a third cup. Let me try the water first.', '[Poço Lunar] Existe uma terceira xícara. Deixe-me tentar a água primeiro.'), 'well', 'art:moonwell',
             t('[Moonwell] you have no water the moon would answer', '[Poço Lunar] você não tem água a que a lua responda')),
        O(t('I will not choose this for you.', 'Não vou escolher isso por você.'), 'mine', do=['conscience:-1']),
    ]),
    'well': N(t('You pour and she drinks and for an hour her eyes are her own, entirely. It will not last past spring, she says. But I shall remember all of it until then, so give me the left-hand cup in April.',
                'Você serve, ela bebe e por uma hora os olhos são dela, inteiros. Não dura além da primavera, ela diz. Mas até lá vou me lembrar de tudo, então me dê a xícara da esquerda em abril.'), [
        O(t('April, then.', 'Em abril, então.'), 'stay', do=['flag:aud_tea', 'esteem:+10', 'conscience:-2'], weight='major'),
        O(t('And if in April you want the other one?', 'E se em abril você quiser a outra?'), 'mine'),
    ]),
    'stay': N(t('Then write down that I hate turnips, that my sister snores and that I was once very beautiful at a midsummer fire. Start there. If I lose those I want them read to me in that order.',
                'Então anote que eu detesto nabo, que a minha irmã ronca e que um dia fui lindíssima numa fogueira de verão. Comece por aí. Se eu perder essas, quero que leiam para mim nessa ordem.'), end=True),
    'go': N(t('She kisses your forehead and she smells of thyme. Do not look for me. If some winter a wolf leaves a hare on your step and is gone before you open the door, be rude about the hare.',
              'Ela beija a sua testa e cheira a tomilho. Não me procure. Se algum inverno uma loba deixar uma lebre na sua porta e sumir antes de você abrir, fale mal da lebre.'), end=True),
    'mine': N(t('She looks at the two cups a long time and then pushes the right one off the table with one finger. I want to be there for the turnips, she says. I want to be annoyed for years.',
                'Ela olha as duas xícaras por muito tempo e depois empurra a da direita para fora da mesa com um dedo. Quero estar aqui para os nabos, ela diz. Quero passar anos irritada.'), [
        O(t('Then drink.', 'Então beba.'), 'stay', do=['flag:aud_tea', 'esteem:+5']),
        O(t('That cup was not the only door north.', 'Aquela xícara não era a única porta para o norte.'), 'go', do=['flag:aud_walked', 'conscience:+1']),
    ], speaker='narrator'),
}, tags=A + ['arc:3', 'needs:flag:seen_aud_2'] + ALIVE))

SCENES.append(S('aud_4a', 'aud', {
    'start': N(t('Aud looks up from the mortar with perfect, friendly blankness. I am told we are friends, she says, and taps a card pinned above the bench in her own writing. It has your description on it, and the words be nice.',
                 'Aud ergue os olhos do pilão com um vazio perfeito e amável. Disseram que somos amigos, ela diz, e bate num cartão preso sobre a bancada, na letra dela. Traz a sua descrição e as palavras seja gentil.'), [
        O(t('We are. You once told me you were a mint.', 'Somos. Você uma vez me disse que era uma hortelã.'), 'mint', do=['conscience:-1', 'esteem:+4']),
        O(t('What else does the card say?', 'O que mais diz o cartão?'), 'card'),
        lock(t('[Esteem 40] Teach me one of yours, before it goes.', '[Estima 40] Ensine-me uma das suas, antes que ela se vá.'), 'teach', 'esteem>=40',
             t('[Esteem 40] she does not keep recipes for acquaintances', '[Estima 40] ela não guarda receitas para conhecidos'), do=['give:noctis:wildheart_salve*2'], weight='major'),
    ], speaker='narrator'),
    'mint': N(t('A mint? Her whole face opens. Oh, that is a good joke, was that mine? Tell it to me again tomorrow, I should like to hear it for the first time twice.',
                'Uma hortelã? O rosto inteiro dela se abre. Ah, essa é boa, era minha? Conte de novo amanhã, eu gostaria de ouvir pela primeira vez duas vezes.'), end=True),
    'card': N(t('It says: if this one looks sad it is not your fault. She studies you. You do look sad. Is it my fault?',
                'Diz: se esta pessoa parecer triste, a culpa não é sua. Ela estuda você. Você parece triste. A culpa é minha?'), [
        O(t('No. It says so right there.', 'Não. Está escrito bem aí.'), 'relief', do=['conscience:-1']),
        O(t('A little. It was worth it.', 'Um pouco. Valeu a pena.'), 'relief', do=['esteem:+3']),
    ]),
    'relief': N(t('Good. Then sit, I am making something and I have entirely forgotten what. We shall steep it and find out.',
                  'Ótimo. Então sente, estou fazendo alguma coisa e esqueci completamente o quê. A gente deixa em infusão e descobre.'), end=True),
    'teach': N(t('Her hands know it when she does not. You watch them measure and fold and seal two jars of salve while she chats about the weather, and she is astonished to find them finished.',
                 'As mãos sabem o que ela não sabe. Você as vê medir, dobrar e lacrar dois potes de unguento enquanto ela fala do tempo, e ela se espanta de encontrá-los prontos.'), end=True, speaker='narrator'),
}, tags=A + ['arc:4a', 'needs:flag:seen_aud_3', 'needs:flag:aud_tea'] + ALIVE))

SCENES.append(S('aud_4b', 'aud', {
    'start': N(t('The drying room is cold and very tidy. Every jar has been relabelled for whoever comes next, and the last one on the shelf is addressed to you.',
                 'A sala de secagem está fria e arrumadíssima. Todos os potes foram etiquetados de novo para quem vier depois, e o último da prateleira está endereçado a você.'), [
        O(t('Read the label.', 'Ler a etiqueta.'), 'label'),
        lock(t('[Werewolf] Put your face to the sill and find which way she went.', '[Lobisomem] Encostar o rosto no parapeito e achar para onde ela foi.'), 'trail', 'pact:werewolf',
             t('[Werewolf] to you the trail is only snow', '[Lobisomem] para você o rastro é só neve')),
        lock(t('[Hunter] A turned wolf is loose in the north. Post the bounty.', '[Caçador] Há uma loba perdida à solta no norte. Publicar a recompensa.'), 'bounty', 'pact:hunter',
             t('[Hunter] you hold no writ to post', '[Caçador] você não tem mandado para publicar'), do=['quest.start:bounty', 'conscience:+2', 'esteem:-10'], weight='major'),
        O(t('Close the door and leave it as she left it.', 'Fechar a porta e deixar tudo como ela deixou.'), 'close', do=['conscience:-1']),
    ], speaker='narrator'),
    'label': N(t('For grief. One pinch in hot water, as often as needed, and it is only chamomile, I am sorry, there is nothing that works. Steep it anyway.',
                 'Para o luto. Uma pitada em água quente, quantas vezes precisar, e é só camomila, desculpe, não existe nada que funcione. Deixe em infusão assim mesmo.'), end=True),
    'trail': N(t('North along the river, running, and then, a mile out, the stride changes. It lengthens and loops and doubles back on itself for no reason at all. She was playing.',
                 'Para o norte pelo rio, correndo, e então, uma milha adiante, a passada muda. Fica longa, faz voltas, dobra sobre si mesma sem motivo nenhum. Ela estava brincando.'), [
        O(t('Follow no further.', 'Não seguir adiante.'), 'close', do=['conscience:-1', 'esteem:+5']),
        O(t('Brush the tracks out so nobody else can follow.', 'Apagar as pegadas para que ninguém mais siga.'), 'close', do=['esteem:+8']),
    ], speaker='narrator'),
    'bounty': N(t('The notice goes up by noon. By evening someone has written underneath it, in a hand the whole of Fang Hold knows: the hunt does not lie, but you may find that I do. I saw no wolf.',
                  'O aviso sobe ao meio-dia. À tardinha alguém escreveu embaixo, numa letra que Fang Hold inteira conhece: a caçada não mente, mas você vai descobrir que eu minto. Não vi loba nenhuma.'), end=True, speaker='narrator'),
    'close': N(t('The latch drops behind you. Somewhere a long way north, something sings badly at the moon and does not care who hears.',
                 'O trinco cai às suas costas. Em algum lugar muito ao norte, alguma coisa canta mal para a lua e não se importa com quem ouve.'), end=True, speaker='narrator'),
}, tags=A + ['arc:4b', 'needs:flag:seen_aud_3', 'needs:flag:aud_walked', 'needs:!flag:aud_tea'] + ALIVE))
