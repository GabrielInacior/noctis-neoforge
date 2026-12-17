"""Frostfang: Brenna Coldpaw, Packleader of Fang Hold. She fed the Law her son, and now it asks for her sister."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def lock(text, go, cond, why, do=(), weight='minor', confirm=None):
    return O(text, go, if_=[cond], show=True, why=why, do=list(do), weight=weight, confirm=confirm)


SCENES = []
CAST = {'brenna': ('Brenna Coldpaw, Packleader', 'frostfang', 'Stoic, short, quotes the Law of the Hunt; she left her lamed son in the snow and the Law now asks for her sister Aud.')}
FLAGS = {
    'brenna_met': 'The player has been received at Fang Hold by Brenna.',
    'brenna_saw_boot': 'The player asked Brenna about the child\'s boot nailed above her door.',
    'brenna_walked_orm': 'The player walked Orm the trapper to the ridge to serve his sentence in the snow.',
    'brenna_bought_orm': 'The player paid Orm\'s blood-price in pelts and he lived.',
    'brenna_law_broken': 'The player persuaded Brenna to break the Law and keep Aud alive in iron.',
    'brenna_law_kept': 'The Law was kept against Aud, by Brenna herself.',
    'brenna_player_hand': 'The player carried out the Law on Aud so Brenna would not have to.',
}
RIPPLES = {}
RUMOURS = {'frost_law_cub': ('They say the Packleader at Fang Hold once gave her own cub to the snow, because the Law asked for him.', 'Dizem que a líder de Fang Hold entregou o próprio filhote à neve, porque a Lei pediu por ele.')}

A = ['char:brenna', 'faction:frostfang', 'kind:arc']

SCENES.append(S('brenna_1', 'brenna', {
    'start': N(t("Brenna does not look up from the harness she is stitching. A child's boot is nailed over her door, heel out. You walked in from the east, and there is no food to the east.",
                 'Brenna não tira os olhos do arreio que está costurando. Uma bota de criança está pregada sobre a porta, com o calcanhar para fora. Você veio do leste, e não há comida no leste.'), [
        O(t('Whose boot is that?', 'De quem é essa bota?'), 'boot', do=['flag:brenna_saw_boot']),
        O(t('I came to trade work for a place by the fire.', 'Vim trocar trabalho por um lugar junto ao fogo.'), 'work'),
        lock(t('[Werewolf] Give the old greeting: the throat first, the name after.', '[Lobisomem] Dar a saudação antiga: primeiro a garganta, depois o nome.'), 'kin', 'pact:werewolf',
             t('[Werewolf] only a wolf knows how to show a throat', '[Lobisomem] só um lobo sabe mostrar a garganta'), do=['esteem:+4']),
        O(t('I came to see whether Frostfang is as hard as they say.', 'Vim ver se Frostfang é tão dura quanto dizem.'), 'hard', do=['esteem:-4']),
    ]),
    'boot': N(t('Mine to keep. You will not ask again in this house, and I will remember that you asked once.',
                'É minha para guardar. Você não vai perguntar de novo nesta casa, e eu vou lembrar que perguntou uma vez.'), [
        O(t('Forgive me. Is there work?', 'Perdão. Há trabalho?'), 'work', do=['flag:brenna_met']),
        O(t('Somebody small wore it.', 'Alguém pequeno a usava.'), 'small', do=['flag:brenna_met', 'esteem:-2']),
    ]),
    'small': N(t('The needle stops for the length of one breath. Then it goes on.',
                 'A agulha para pelo tempo de uma respiração. Depois continua.'), end=True, speaker='narrator'),
    'kin': N(t('She takes your jaw in one cold hand and turns it, the way a buyer turns a horse. Good teeth. Sit low at the fire until the pack knows your smell, and eat after the old.',
               'Ela segura o seu queixo com a mão fria e vira, como um comprador vira um cavalo. Bons dentes. Sente baixo junto ao fogo até a matilha conhecer o seu cheiro, e coma depois dos velhos.'), [
        O(t('After the old. I understand.', 'Depois dos velhos. Entendido.'), 'work', do=['flag:brenna_met']),
        O(t('And after the young?', 'E depois dos jovens?'), 'work', do=['flag:brenna_met', 'conscience:-1']),
    ]),
    'work': N(t('Every guest here hunts or is hunted. Bring back what you kill and say honestly how you killed it. The hunt does not lie.',
                'Aqui todo hóspede caça ou é caçado. Traga o que matar e diga com verdade como matou. A caçada não mente.'), [
        O(t('Point me at something with a pulse.', 'Aponte-me alguma coisa com pulso.'), 'end', do=['flag:brenna_met', 'esteem:+2', 'quest.start:hunt'], weight='major'),
        O(t('And if I lie about how I killed it?', 'E se eu mentir sobre como matei?'), 'lie', do=['flag:brenna_met']),
        O(t('I will rest first.', 'Vou descansar primeiro.'), 'end', do=['flag:brenna_met']),
    ]),
    'lie': N(t('Then the carcass will tell us, and then you will walk home without boots. Most winters we have more boots than feet.',
               'Então a carcaça nos conta, e então você volta para casa sem botas. Na maioria dos invernos temos mais botas do que pés.'), end=True),
    'hard': N(t('No. They exaggerate. Sleep in the dog shed tonight and judge for yourself by morning.',
                'Não. Eles exageram. Durma no canil esta noite e julgue você de manhã.'), end=True),
}, tags=A + ['arc:1', 'trigger:talk']))

SCENES.append(S('brenna_2', 'brenna', {
    'start': N(t('Orm the trapper took a cow elk with a calf at her side, in the closed month. The Law says he walks into the white without boots. He has three children, and I want you to walk him to the ridge.',
                 'Orm, o armadilheiro, matou uma alce com a cria ao lado, no mês proibido. A Lei manda que ele entre no branco sem botas. Ele tem três filhos, e eu quero que você o leve até a crista.'), [
        O(t('Why a stranger and not one of your own?', 'Por que um estranho e não alguém dos seus?'), 'why'),
        lock(t('I will pay his blood-price. Four pelts, on your table.', 'Eu pago o preço de sangue dele. Quatro peles, na sua mesa.'), 'bought', 'item:noctis:beast_pelt*4',
             t('[4 Beast Pelts] you have nothing to weigh against a man', '[4 Peles de Fera] você não tem o que pesar contra um homem'), do=['take:noctis:beast_pelt*4', 'flag:brenna_bought_orm', 'conscience:-1', 'esteem:+2'], weight='major'),
        lock(t('Your sister sleeps in irons some nights. What does the Law say of her?', 'A sua irmã dorme a ferros em certas noites. O que a Lei diz dela?'), 'aud', 'flag:aud_moon_madness',
             t('[You know nothing that would make her flinch]', '[Você não sabe nada que a faça estremecer]')),
        O(t('No. Find another pair of legs.', 'Não. Arranje outro par de pernas.'), 'refused', do=['esteem:-3']),
    ]),
    'why': N(t('Because he taught my people to set a snare. Whoever walks him will hear him beg, and I will not give that sound to anyone who must live beside me afterwards.',
               'Porque foi ele que ensinou o meu povo a armar um laço. Quem o levar vai ouvi-lo implorar, e não dou esse som a ninguém que tenha de viver ao meu lado depois.'), [
        O(t('Then I will walk him.', 'Então eu o levo.'), 'walk', do=['quest.start:escort', 'flag:brenna_walked_orm', 'conscience:+1', 'esteem:+6'], weight='major'),
        O(t('I will not carry your sentence for you.', 'Não vou carregar a sua sentença por você.'), 'refused', do=['esteem:-3']),
    ]),
    'aud': N(t('The fire cracks twice before she answers. The Law says nothing of rumours. Speak that name in this hall again and it will say something of you.',
               'O fogo estala duas vezes antes de ela responder. A Lei não diz nada sobre boatos. Diga esse nome de novo neste salão e ela vai dizer alguma coisa sobre você.'), [
        O(t('Then we will speak of Orm.', 'Então falemos de Orm.'), 'why'),
        O(t('I meant it as a kindness.', 'Eu disse por bondade.'), 'kind', do=['conscience:-1', 'esteem:+1']),
    ]),
    'kind': N(t('I know. That is why you still have a tongue. Walk Orm, or do not, and go.',
                'Eu sei. É por isso que você ainda tem língua. Leve Orm, ou não leve, e vá.'), end=True),
    'walk': N(t('At the ridge he will ask you to tell his youngest he died hunting. You may tell the child that. I will not ask whether you did.',
                'Na crista ele vai pedir que você diga ao caçula que morreu caçando. Pode dizer isso à criança. Eu não vou perguntar se disse.'), end=True),
    'bought': N(t('Four skins for a man. He will know the price of himself every winter he lives, and it will sit in him worse than the cold.',
                  'Quatro peles por um homem. Ele vai saber quanto custa a cada inverno que viver, e isso vai doer nele mais do que o frio.'), end=True),
    'refused': N(t('Then I will walk him myself. I have walked smaller.',
                   'Então levo eu mesma. Já levei menores.'), end=True),
}, tags=A + ['arc:2', 'needs:flag:seen_brenna_1']))

SCENES.append(S('brenna_3', 'brenna', {
    'start': N(t('You find her past midnight at a cairn no bigger than a dog. She is brushing snow off it with her bare hand, one stone at a time, and she does not send you away.',
                 'Você a encontra depois da meia-noite junto a um monte de pedras do tamanho de um cão. Ela tira a neve com a mão nua, pedra por pedra, e não manda você embora.'), [
        O(t('Who is under there?', 'Quem está aí embaixo?'), 'son'),
        lock(t('You already told me. It is nailed over your door.', 'Você já me contou. Está pregado sobre a sua porta.'), 'son', 'flag:brenna_saw_boot',
             t('[The boot] you never asked what hangs over her door', '[A bota] você nunca perguntou o que pende sobre a porta dela')),
        O(t('Keep your dead. I will go.', 'Fique com os seus mortos. Vou embora.'), 'stay'),
    ], speaker='narrator'),
    'stay': N(t('Stay. I have said this to the snow for six winters and it is a poor listener.',
                'Fique. Há seis invernos digo isto à neve, e ela ouve mal.'), [
        O(t('Then say it to me.', 'Então diga a mim.'), 'son'),
        O(t('Tell me what you need done.', 'Diga o que você precisa que seja feito.'), 'aud'),
    ]),
    'son': N(t('Eyvind. A trap took his foot in the hunger winter, and the Law says the pack does not carry what cannot run. I set him down under this pine with his boots on, then I came back for one of them.',
               'Eyvind. Uma armadilha levou o pé dele no inverno da fome, e a Lei diz que a matilha não carrega o que não corre. Deitei-o debaixo deste pinheiro, de botas, e depois voltei para buscar uma delas.'), [
        O(t('And the Law asks you again.', 'E a Lei está pedindo de novo.'), 'aud'),
        O(t('There is nothing I can say to that.', 'Não há o que eu possa dizer.'), 'aud', do=['conscience:-1']),
    ]),
    'aud': N(t('Aud. The moon has her, and last month it had her near the cubs. The Law says a wolf the moon owns is put down by her nearest blood, and her nearest blood is me.',
               'Aud. A lua tomou conta dela, e no mês passado a levou perto dos filhotes. A Lei diz que um lobo que pertence à lua é abatido pelo sangue mais próximo, e o sangue mais próximo sou eu.'), [
        O(t('Break it. Chain her through the moons and keep her.', 'Quebre a Lei. Acorrente-a nas luas cheias e fique com ela.'), 'plea'),
        O(t('Keep the Law. I will walk beside you, not for you.', 'Cumpra a Lei. Eu caminho ao seu lado, não no seu lugar.'), 'kept', do=['flag:brenna_law_kept', 'conscience:+1', 'esteem:+4', 'rumour:frost_law_cub'], weight='major'),
        O(t('Give me the knife. You will not bury a second one.', 'Dê-me a faca. Você não vai enterrar um segundo.'), 'hand', weight='defining',
          do=['flag:brenna_player_hand', 'conscience:+2', 'esteem:+8', 'rumour:frost_law_cub'],
          confirm=t('You will kill Aud yourself so that her sister never has to. This cannot be undone.', 'Você vai matar Aud com as próprias mãos para que a irmã dela nunca precise. Isso não pode ser desfeito.')),
        O(t('This is not mine to decide.', 'Isso não cabe a mim decidir.'), 'alone', do=['flag:brenna_law_kept', 'esteem:-2']),
    ]),
    'plea': N(t('Give me one reason a pack would not tear me apart for it. One that is not love, because I had love for Eyvind.',
                'Dê-me uma razão para a matilha não me despedaçar por isso. Uma que não seja amor, porque amor eu tinha por Eyvind.'), [
        lock(t('Ulf sells moonsteel to Vesper so your cubs eat. The pack already breaks it.', 'Ulf vende aço-lunar a Vesper para os filhotes comerem. A matilha já quebra a Lei.'), 'broken', 'flag:ulf_sells_to_vesper',
             t('[The trader\'s secret] you know of no Law already broken', '[O segredo do mercador] você não conhece nenhuma Lei já quebrada'), do=['flag:brenna_law_broken', 'conscience:-2', 'esteem:+6'], weight='major'),
        lock(t('Because they fear me more than they fear her.', 'Porque eles têm mais medo de mim do que dela.'), 'broken', 'level>=20',
             t('[Feared] the pack does not yet fear you', '[Temido] a matilha ainda não tem medo de você'), do=['flag:brenna_law_broken', 'conscience:-1'], weight='major'),
        O(t('Because you already know the other ending, and it is under your hand.', 'Porque você já conhece o outro fim, e ele está debaixo da sua mão.'), 'broken', do=['flag:brenna_law_broken', 'conscience:-1', 'esteem:-3'], weight='major'),
        O(t('I have none.', 'Não tenho nenhuma.'), 'kept', do=['flag:brenna_law_kept', 'rumour:frost_law_cub']),
    ]),
    'broken': N(t('She sits back on her heels for a long time. Then iron, and a door that bolts from the outside, and I will hold the key, and if she kills a cub I will say the name of every wolf who let me.',
                  'Ela fica muito tempo sentada sobre os calcanhares. Então ferro, e uma porta que tranca por fora, e a chave fica comigo, e se ela matar um filhote eu direi o nome de cada lobo que me deixou fazer isso.'), end=True),
    'kept': N(t('At the new moon, when she is herself and can look at me. The hunt does not lie, and I will not lie to her about what she is walking to.',
                'Na lua nova, quando ela for ela mesma e puder olhar para mim. A caçada não mente, e eu não vou mentir para ela sobre o lugar para onde caminha.'), end=True),
    'hand': N(t('She puts the knife in your palm and closes your fingers over it with both hands. Do it while she is talking about plants. She is happiest then.',
                'Ela põe a faca na sua palma e fecha os seus dedos em volta com as duas mãos. Faça enquanto ela estiver falando de plantas. É quando ela é mais feliz.'), end=True),
    'alone': N(t('No. It never is anybody\'s. That is how the Law keeps its hands clean.',
                 'Não. Nunca cabe a ninguém. É assim que a Lei mantém as mãos limpas.'), end=True),
}, tags=A + ['arc:3', 'needs:flag:seen_brenna_2']))

SCENES.append(S('brenna_4a', 'brenna', {
    'start': N(t('The Winter Lodge has a new door, oak, bolted from the outside. Brenna sits against it with a bowl of broth, and from the other side something is humming a child\'s counting song in a voice too low to be a woman\'s.',
                 'O Alojamento de Inverno tem uma porta nova, de carvalho, trancada por fora. Brenna está encostada nela com uma tigela de caldo, e do outro lado alguma coisa cantarola uma cantiga de contar, numa voz grave demais para ser de mulher.'), [
        O(t('How is she?', 'Como ela está?'), 'how'),
        O(t('What has it cost you?', 'O que isso custou a você?'), 'cost'),
        lock(t('[Frostfang] Teach me what you taught her to hold on with.', '[Frostfang] Ensine-me aquilo com que ela se segura.'), 'teach', 'line:frost',
             t('[Frostfang] that claw is taught only to the oath', '[Frostfang] essa garra só se ensina a quem fez o Juramento'), do=['teach:rime_claw'], weight='major'),
    ], speaker='narrator'),
    'how': N(t('Some nights she asks me to open it. Some nights she asks me not to. I have learned to tell which is which by how she says my name.',
               'Tem noites em que ela me pede para abrir. Tem noites em que me pede para não abrir. Aprendi a distinguir pelo jeito como diz o meu nome.'), [
        O(t('Then you chose well.', 'Então você escolheu bem.'), 'thanks', do=['conscience:-1', 'esteem:+5']),
        O(t('And when you guess wrong?', 'E quando você errar?'), 'wrong', do=['esteem:+1']),
    ]),
    'cost': N(t('Nine wolves went over to the Ashen rather than sleep under a broken Law. I counted them leaving and I did not call after one.',
                'Nove lobos foram para os Cinzentos para não dormir sob uma Lei quebrada. Contei cada um saindo e não chamei nenhum de volta.'), [
        O(t('Then I will hunt for the ones who stayed.', 'Então eu caço para os que ficaram.'), 'thanks', do=['esteem:+8']),
        O(t('You may yet regret it.', 'Você ainda pode se arrepender.'), 'wrong'),
    ]),
    'teach': N(t('She shows you on the doorpost: four grooves, slow, so the hand remembers it is a hand. Then she makes you do it until your nails bleed.',
                 'Ela mostra no batente: quatro sulcos, devagar, para a mão lembrar que é mão. Depois faz você repetir até as unhas sangrarem.'), end=True, speaker='narrator'),
    'thanks': N(t('The Law says a debt is paid in kind. You gave me a sister. When you want something from Frostfang that cannot be bought, come and say so.',
                  'A Lei diz que dívida se paga na mesma moeda. Você me deu uma irmã. Quando quiser de Frostfang algo que não se compra, venha e diga.'), end=True),
    'wrong': N(t('Then I will nail a third boot over my door, and it will be large enough for me.',
                 'Então prego uma terceira bota sobre a porta, e essa vai ser do meu tamanho.'), end=True),
}, tags=A + ['arc:4a', 'needs:flag:seen_brenna_3', 'needs:flag:brenna_law_broken']))

SCENES.append(S('brenna_4b', 'brenna', {
    'start': N(t('There are two boots over her door now. The second is a woman\'s, laced to the top, with dried wolfsbane stuffed in the toe.',
                 'Agora há duas botas sobre a porta dela. A segunda é de mulher, amarrada até em cima, com acônito seco enfiado na ponta.'), [
        O(t('Sit with her in silence.', 'Ficar com ela em silêncio.'), 'silence', do=['conscience:-1', 'esteem:+4']),
        O(t('Let me carry something of Aud to the grove.', 'Deixe-me levar alguma coisa de Aud até o bosque.'), 'rite', do=['quest.start:funeral', 'esteem:+2'], weight='major'),
        O(t('Was it right?', 'Foi o certo?'), 'right'),
        lock(t('[Ruthless] It was right. Do not waste it on grief.', '[Implacável] Foi o certo. Não desperdice isso com luto.'), 'cold', 'conscience>=2',
             t('[Ruthless] she would not hear it from someone soft', '[Implacável] ela não ouviria isso de alguém brando'), do=['grudge:+4', 'esteem:+2']),
    ], speaker='narrator'),
    'silence': N(t('An hour passes. Then she says: you are the first one who did not tell me she is running with the moon now. I wanted to break their jaws.',
                   'Passa uma hora. Então ela diz: você é a primeira pessoa que não veio me dizer que agora ela corre com a lua. Eu queria quebrar o maxilar de cada um.'), end=True),
    'rite': N(t('Her mortar. She ground the same stone for nineteen years, there is a hollow in it the shape of her thumb. Bury it where the ground is soft, if Frostfang has any.',
                'O pilão dela. Moeu na mesma pedra por dezenove anos, tem uma cova ali no formato do polegar dela. Enterre onde a terra for macia, se é que Frostfang tem terra macia.'), end=True),
    'right': N(t('The hunt does not lie. That is the cruelty of it.',
                 'A caçada não mente. É essa a crueldade dela.'), end=True),
    'cold': N(t('She looks at you a long while, committing your face to memory. Say that in my house once more and I will find a third nail.',
                'Ela olha você por muito tempo, guardando o seu rosto. Diga isso na minha casa mais uma vez e eu arranjo um terceiro prego.'), end=True),
}, tags=A + ['arc:4b', 'needs:flag:seen_brenna_3', 'needs:!flag:brenna_law_broken', 'needs:!flag:brenna_player_hand']))

SCENES.append(S('brenna_4c', 'brenna', {
    'start': N(t('She cannot look at your hands. She pours your drink, sets it down and finds something to do with the fire, and she does not look at your hands once.',
                 'Ela não consegue olhar para as suas mãos. Serve a sua bebida, pousa o copo e arruma alguma coisa para fazer com o fogo, e não olha para as suas mãos nem uma vez.'), [
        O(t('Her last words were about you.', 'As últimas palavras dela foram sobre você.'), 'words'),
        O(t('She was talking about yarrow. She did not feel it.', 'Ela estava falando de mil-folhas. Não sentiu nada.'), 'yarrow', do=['conscience:-1', 'esteem:+6']),
        lock(t('[Merciful] I would give it back if I could.', '[Misericórdia] Eu devolveria, se pudesse.'), 'back', 'conscience<=-1',
             t('[Merciful] she would not believe it from you', '[Misericórdia] de você, ela não acreditaria'), do=['give:noctis:packmate_charm*1', 'esteem:+10'], weight='major'),
    ], speaker='narrator'),
    'words': N(t('Do not. If they were kind I will not survive them, and if they were not I will believe them forever. Keep them.',
                 'Não. Se foram bondosas, não sobrevivo a elas, e se não foram, vou acreditar nelas para sempre. Guarde para você.'), [
        O(t('I will keep them.', 'Eu guardo.'), 'kept', do=['esteem:+4']),
        O(t('She said you were right.', 'Ela disse que você estava certa.'), 'liar', do=['grudge:+5']),
    ]),
    'yarrow': N(t('Yarrow. She closes her eyes and laughs without a sound until it turns into the other thing. Stupid girl. Always with the yarrow.',
                  'Mil-folhas. Ela fecha os olhos e ri sem fazer barulho, até virar a outra coisa. Menina boba. Sempre com as mil-folhas.'), end=True),
    'back': N(t('You cannot, so carry this instead. It was hers. A wolf who smells it will know a Frostfang debt walks under your coat.',
                'Não pode, então carregue isto no lugar. Era dela. Todo lobo que sentir o cheiro vai saber que há uma dívida de Frostfang debaixo do seu casaco.'), end=True),
    'kept': N(t('Good. Come in the spring. I will be able to hate you properly by then, and after that, perhaps, not.',
                'Bom. Venha na primavera. Até lá vou conseguir odiar você direito, e depois disso, talvez, não.'), end=True),
    'liar': N(t('She never once in her life told me I was right. Get out of my house.',
                'Ela nunca, nem uma vez na vida, me disse que eu estava certa. Saia da minha casa.'), end=True),
}, tags=A + ['arc:4c', 'needs:flag:seen_brenna_3', 'needs:flag:brenna_player_hand']))
