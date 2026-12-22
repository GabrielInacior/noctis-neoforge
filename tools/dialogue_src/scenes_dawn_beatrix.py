"""Dawn Order: Captain Beatrix Hale, who kept her turned brother alive under the Hospice."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'beatrix': ('Captain Beatrix Hale', 'dawn', 'Clipped orders and quoted Articles, demands plain speech; hides her turned brother alive in the Hospice cellar.')}
FLAGS = {
    'beatrix_met_as_equal': 'The player answered Captain Hale without flinching on first meeting.',
    'beatrix_hid_brother': 'The player knows Captain Hale hides her turned brother Nathaniel in the Hospice cellar (shared hook).',
    'beatrix_crate_unopened': 'The player carried the night crate for Hale without opening it, and saw only what the door showed.',
    'beatrix_brother_staked': 'The player gave Nathaniel Hale the death he asked for.',
    'beatrix_brother_kept': 'The player left Nathaniel Hale alive and swore to keep the cellar secret.',
    'beatrix_reported': 'The player reported Captain Hale and her brother to the Chapter.',
    'beatrix_name_carved': 'The player had Nathaniel Hale named on the Order wall among the dead of the watch.',
    'beatrix_watched': 'Days after the warning, someone in Hale\'s company is watching the Hospice cellar (set by ripple).',
    'beatrix_vengeance': 'Captain Hale has had time to decide what she owes the player for reporting her brother (set by ripple).',
}
RIPPLES = {}
RUMOURS = {
    'hale_hidden_brother': ('Captain Hale buys pig blood by the pint from the Bastion butcher, and she has never kept a dog.',
                            'A capitã Hale compra sangue de porco às canecas no açougue do Bastião, e nunca teve cachorro.'),
    'player_mercy': ('They say there is one among us who will not strike a thing that is already on its knees.',
                     'Dizem que há alguém entre nós que não golpeia o que já está de joelhos.'),
}

SCENES.append(S('beatrix_1', 'beatrix', {
    'start': N(t('Stand there, where the light is. Article Two: a stranger who speaks to the Watch before sunrise speaks with his hands open. Now say it plain, what do you want?',
                 'Fique ali, onde há luz. Artigo Segundo: o estranho que fala à Vigília antes do sol fala de mãos abertas. Agora fale sem rodeios, o que você quer?'), [
        O(t('Work. Honest, if you have any left.', 'Trabalho. Honesto, se ainda houver algum.'), 'work'),
        O(t('To see what kind of woman drills men in the dark.', 'Ver que tipo de mulher treina homens no escuro.'), 'blunt', do=['flag:beatrix_met_as_equal', 'esteem:+2']),
        O(t('[Vampire] There is something cold under your Hospice.', '[Vampiro] Há alguma coisa fria debaixo do seu Hospício.'), 'smell', if_=['pact:vampire'], show=True,
          why=t('[Vampire] only the dead can smell the dead', '[Vampiro] só os mortos farejam os mortos'), do=['grudge:+2']),
        O(t('Nothing. I will leave you to it.', 'Nada. Deixo você com os seus.'), 'end'),
    ]),
    'work': N(t('There is always work, because there is always night. The butcher is owed for two pints of pig blood a week; you will pay him and bring me the receipt.',
                'Trabalho sempre há, porque noite sempre há. Devemos ao açougueiro duas canecas de sangue de porco por semana; você vai pagar e me trazer o recibo.'), [
        O(t('What does a Bastion want with pig blood?', 'Para que um Bastião quer sangue de porco?'), 'pig', do=['rumour:hale_hidden_brother']),
        O(t('Understood, Captain.', 'Entendido, Capitã.'), 'obey', do=['esteem:+3']),
    ]),
    'blunt': N(t('The kind whose last lieutenant trained them by day and died by night. Scripture is very clear on the value of rehearsal; the dark was less clear on the value of him.',
                 'O tipo cujo último tenente os treinava de dia e morreu de noite. A Escritura é muito clara quanto ao valor do ensaio; o escuro foi menos claro quanto ao valor dele.'), [
        O(t('Then let me rehearse with them.', 'Então me deixe ensaiar com eles.'), 'obey', do=['esteem:+3']),
        O(t('And who trains you?', 'E quem treina você?'), 'family'),
    ]),
    'smell': N(t('It is a hospice. Men die in it, and the dead are cold. If you say that sentence again inside my walls, you will be the next proof of it.',
                 'É um hospício. Homens morrem nele, e mortos são frios. Repita essa frase dentro dos meus muros e você será a próxima prova disso.'), end=True),
    'pig': N(t('Sausages for the garrison. You will notice the garrison is very fond of sausages, and you will notice nothing else.',
               'Chouriço para a guarnição. Você vai reparar que a guarnição adora chouriço, e não vai reparar em mais nada.'), end=True),
    'family': N(t('My father, then the Rule. I had a brother who used to argue with both. He is on the wall of the chapel now, third row from the bottom.',
                  'Meu pai, depois a Regra. Eu tinha um irmão que discutia com os dois. Hoje ele está na parede da capela, terceira fileira de baixo para cima.'), [
        O(t('I am sorry for it.', 'Sinto muito.'), 'obey', do=['esteem:+2', 'conscience:-1']),
        O(t('There is no date under his name.', 'Não há data debaixo do nome dele.'), 'nodate', if_=['conscience<=-1'], show=True,
          why=t('[Merciful] only a soft eye reads gravestones closely', '[Misericordioso] só olhos brandos leem lápides de perto'), do=['rumour:hale_hidden_brother']),
    ]),
    'nodate': N(t('The mason is waiting for me to give him one. Come back at dusk, after prayer, and until then read fewer stones.',
                  'O canteiro está esperando que eu lhe dê uma. Volte ao anoitecer, depois da oração, e até lá leia menos lápides.'), end=True),
    'obey': N(t('Good. Come at dusk, after prayer. Say little, carry much, and if you must lie to me, lie well enough that I can pretend.',
                'Bom. Venha ao anoitecer, depois da oração. Fale pouco, carregue muito e, se tiver de mentir para mim, minta bem o bastante para eu fingir que acredito.'), end=True),
}, tags=['char:beatrix', 'faction:dawn', 'arc:1', 'kind:arc']))

SCENES.append(S('beatrix_2', 'beatrix', {
    'start': N(t('A crate goes from my quarters to the Hospice cellar tonight. It weighs as much as a week of bread and you will not ask what is in it. Say it plain: can you carry a thing without opening it?',
                 'Um caixote vai dos meus aposentos ao porão do Hospício esta noite. Pesa o mesmo que uma semana de pão e você não vai perguntar o que há dentro. Fale sem rodeios: sabe carregar sem abrir?'), [
        O(t('I can. Give it here.', 'Sei. Dê aqui.'), 'door', do=['quest.start:escort', 'flag:beatrix_crate_unopened', 'esteem:+4'], weight='major'),
        O(t('I open what I carry. Always.', 'Eu abro o que carrego. Sempre.'), 'open', do=['quest.start:escort'], weight='major'),
        O(t('[Silver] I want paying first. Two ingots.', '[Prata] Quero o pagamento antes. Dois lingotes.'), 'paid', if_=['esteem>=15'], show=True,
          why=t('[Esteem 15] she does not haggle with strangers', '[Estima 15] ela não regateia com estranhos'), do=['give:noctis:silver_ingot*2', 'quest.start:escort']),
        O(t('Find another mule.', 'Arranje outra mula.'), 'refused', do=['esteem:-3']),
    ]),
    'door': N(t('The cellar door has a bolt on the outside and a second bolt, newer, on the inside. From behind it a man says, in a voice scraped raw: is she eating, is Bea eating, make her eat.',
                'A porta do porão tem um ferrolho por fora e outro, mais novo, por dentro. De trás dela um homem diz, com a voz em carne viva: ela está comendo, a Bea está comendo, faça ela comer.'), [
        O(t('Answer him. She is eating.', 'Responder. Ela está comendo.'), 'kind', do=['flag:beatrix_hid_brother', 'conscience:-1'], weight='major'),
        O(t('Walk away and report that it is delivered.', 'Sair e informar que está entregue.'), 'silent', do=['flag:beatrix_hid_brother', 'esteem:+2']),
    ], speaker='narrator'),
    'open': N(t('Under the lid: pig blood in stoppered jars, a razor, a clean shirt and a hairbrush with her name burned into the handle. Below the floor someone begins, very quietly, to say grace.',
                'Sob a tampa: sangue de porco em potes arrolhados, uma navalha, uma camisa limpa e uma escova com o nome dela gravado a fogo no cabo. Debaixo do chão, alguém começa, bem baixinho, a dar graças.'), [
        O(t('Take it down and look at him.', 'Levar para baixo e olhar para ele.'), 'kind', do=['flag:beatrix_hid_brother']),
        O(t('Nail it shut and pretend.', 'Pregar a tampa e fingir.'), 'silent', do=['flag:beatrix_hid_brother', 'conscience:+1']),
    ], speaker='narrator'),
    'paid': N(t('There. Now you are bought, which is a relief, because I know what bought men do. At the bottom of the Hospice stairs you will hear a man ask after me, and you will not answer him.',
                'Tome. Agora você está comprado, o que é um alívio, porque sei o que fazem os comprados. No pé da escada do Hospício você vai ouvir um homem perguntar por mim, e não vai responder.'), [
        O(t('Who is he?', 'Quem é ele?'), 'kind', do=['flag:beatrix_hid_brother']),
        O(t('Who is who?', 'Quem é quem?'), 'silent', do=['flag:beatrix_hid_brother', 'esteem:+2']),
    ]),
    'kind': N(t('Nathaniel. He was taken at Eastertide and I found him before the Watch did. Article Seven says I owe him a stake, and I have owed it to him for fourteen months.',
                'Nathaniel. Foi levado na Páscoa e eu o achei antes da Vigília. O Artigo Sétimo diz que lhe devo uma estaca, e já faz catorze meses que devo.'), end=True),
    'silent': N(t('Good. A man who can not see is worth three who can shoot. Come back when I send for you; I will need that blindness again.',
                  'Bom. Quem sabe não ver vale por três que sabem atirar. Volte quando eu mandar chamar; vou precisar dessa cegueira de novo.'), end=True),
    'refused': N(t('Then I will carry it myself, and if I am seen on those stairs one more time, a great many people will suffer for your scruples.',
                   'Então carrego eu, e se me virem naquela escada mais uma vez, muita gente vai pagar pelos seus escrúpulos.'), end=True),
}, tags=['char:beatrix', 'faction:dawn', 'arc:2', 'kind:arc', 'needs:flag:seen_beatrix_1']))

SCENES.append(S('beatrix_3', 'beatrix', {
    'start': N(t('He has asked for you by description. He says the one who carries the jars walks like somebody who has made up their mind before. Come down, and keep your hands where Bea can see them.',
                 'Ele pediu por você pela descrição. Diz que quem traz os potes anda como alguém que já tomou uma decisão antes. Desça, e deixe as mãos onde a Bea possa vê-las.'), [
        O(t('Take me to him.', 'Leve-me até ele.'), 'cell'),
        O(t('You should not ask this of me.', 'Você não deveria me pedir isso.'), 'ask'),
    ]),
    'ask': N(t('I know. I have asked God, the Rule and a bottle of plum brandy, and you are fourth on the list. It is not a flattering list.',
               'Eu sei. Perguntei a Deus, à Regra e a uma garrafa de aguardente de ameixa, e você está em quarto lugar na lista. Não é uma lista lisonjeira.'), [
        O(t('Then take me to him.', 'Então me leve até ele.'), 'cell'),
    ]),
    'cell': N(t('Nathaniel has her jaw and none of her colour. He says: she will keep me until she is an old woman feeding pig to a young man, and then I will be alone with her body. End it while she can still bury me.',
                'Nathaniel tem o queixo dela e nada da cor. Ele diz: ela vai me guardar até virar uma velha dando porco a um moço, e aí vou ficar sozinho com o corpo dela. Acabe com isso enquanto ela ainda pode me enterrar.'), [
        O(t('Give him what he asks.', 'Dar a ele o que pede.'), 'stake', do=['flag:beatrix_brother_staked', 'conscience:-1', 'esteem:+6'], weight='major'),
        O(t('No. He lives, and I keep your secret.', 'Não. Ele vive, e eu guardo o seu segredo.'), 'keep', do=['flag:beatrix_brother_kept', 'esteem:+8', 'conscience:-1'], weight='major'),
        O(t('[Dominate] Sleep, Nathaniel, and be hungry no more.', '[Dominar] Durma, Nathaniel, e não tenha mais fome.'), 'sleep', if_=['art:dominate'], show=True,
          why=t('[Dominate] you need the art', '[Dominar] você precisa da arte'), do=['flag:beatrix_brother_kept', 'esteem:+10'], weight='major'),
        O(t('The Chapter will decide this, not a sister.', 'Quem decide isso é o Capítulo, não uma irmã.'), 'report', do=['flag:beatrix_reported', 'conscience:+2', 'esteem:-15', 'rumour:hale_hidden_brother'], weight='defining',
          confirm=t('The Order will burn him in the yard and break her in front of her company. This cannot be undone.', 'A Ordem vai queimá-lo no pátio e quebrá-la diante da própria companhia. Isso não pode ser desfeito.')),
    ]),
    'stake': N(t('She puts her hands over yours on the stake, so that afterward neither of you can say who did it. He says her name once, the childish way, with the t dropped.',
                 'Ela põe as mãos sobre as suas na estaca, para que depois nenhum dos dois possa dizer quem foi. Ele diz o nome dela uma vez, do jeito de criança, engolindo uma sílaba.'), end=True, speaker='narrator'),
    'keep': N(t('She does not thank you. She counts the jars on the shelf twice, and then she says: there are nine, come on Sundays, he likes being read to and I have run out of psalms.',
                'Ela não agradece. Conta os potes na prateleira duas vezes, e então diz: são nove, venha aos domingos, ele gosta que leiam para ele e os meus salmos acabaram.'), end=True),
    'sleep': N(t('His eyes close on your word like a shutter. Beatrix watches his chest, which does not move and never did, and whispers that he has not looked so young since he was living.',
                 'Os olhos dele se fecham à sua palavra como uma janela. Beatrix olha o peito dele, que não se move e nunca se moveu, e sussurra que ele não parecia tão moço desde que era vivo.'), end=True, speaker='narrator'),
    'report': N(t('Say it plain, then. Say it to me again, slowly, so that when they ask me what the last honest thing was that anyone did to me, I can quote you.',
                  'Então fale sem rodeios. Diga de novo, devagar, para que, quando me perguntarem qual foi a última coisa honesta que fizeram comigo, eu possa citar você.'), end=True),
}, tags=['char:beatrix', 'faction:dawn', 'arc:3', 'kind:arc', 'needs:flag:seen_beatrix_2']))

SCENES.append(S('beatrix_4a', 'beatrix', {
    'start': N(t('I slept seven hours last night. I had forgotten that a person can do that, and I hate you a little for reminding me.',
                 'Dormi sete horas ontem. Tinha esquecido que uma pessoa é capaz disso, e odeio você um pouco por me lembrar.'), [
        O(t('Is there anything you want done for him?', 'Há algo que você queira feito por ele?'), 'name'),
        O(t('You would have done it yourself.', 'Você teria feito sozinha.'), 'lie'),
        O(t('[Dawn oath] Teach me the Article he died by.', '[Juramento da Aurora] Ensine-me o Artigo pelo qual ele morreu.'), 'art', if_=['line:dawn'], show=True,
          why=t('[Dawn Order] the Articles are taught to the sworn', '[Ordem da Aurora] os Artigos se ensinam aos juramentados'), do=['teach:judgment']),
    ]),
    'name': N(t('Put him on the wall with a date this time. The Chapter will ask how he died; you were there, so you choose the verb.',
                'Ponha o nome dele na parede, desta vez com data. O Capítulo vai perguntar como ele morreu; você estava lá, então escolha o verbo.'), [
        O(t('He died keeping the watch.', 'Morreu de guarda.'), 'carved', do=['flag:beatrix_name_carved', 'esteem:+5', 'rumour:player_mercy'], weight='major'),
        O(t('He died as he asked to.', 'Morreu como pediu.'), 'truth', do=['conscience:-1', 'give:noctis:silver_ingot*3']),
    ]),
    'lie': N(t('No. I would have kept him until one of us rotted, and called it love. Article One: the Watch is for the living, and I had forgotten which of us qualified.',
               'Não. Eu o teria guardado até um de nós apodrecer, e chamaria isso de amor. Artigo Primeiro: a Vigília é para os vivos, e eu tinha esquecido qual dos dois se enquadrava.'), end=True),
    'art': N(t('Hold your hand open. Judgment is not anger, it is the last courtesy owed to something that cannot stop itself. If you ever enjoy it, come back and I will take it from you.',
               'Abra a mão. Julgar não é ter raiva, é a última cortesia devida a algo que não consegue parar. Se um dia você gostar disso, volte aqui que eu tomo de volta.'), end=True),
    'carved': N(t('Keeping the watch. A lie with a good backbone. I will have the mason cut it deep.',
                  'De guarda. Uma mentira de boa espinha. Vou mandar o canteiro gravar fundo.'), end=True),
    'truth': N(t('Then the stone will say nothing but his name and his years, and I will be the only one who knows what the blank means. Take the silver; it was for his jars.',
                 'Então a pedra vai dizer só o nome e os anos, e eu serei a única a saber o que o branco significa. Leve a prata; era para os potes dele.'), end=True),
}, tags=['char:beatrix', 'faction:dawn', 'arc:4a', 'kind:arc', 'needs:flag:seen_beatrix_3', 'needs:flag:beatrix_brother_staked']))

SCENES.append(S('beatrix_4b', 'beatrix', {
    'start': N(t('He has started asking me the date every morning. Today he asked how old I am, and when I told him, he wept until the jar fell off the shelf.',
                 'Ele começou a me perguntar a data todas as manhãs. Hoje perguntou quantos anos eu tenho e, quando respondi, chorou até o pote cair da prateleira.'), [
        O(t('Then keep lying to him kindly.', 'Então continue mentindo para ele com ternura.'), 'lie', do=['esteem:+3']),
        O(t('Let me take him to the Limiar. Nobody ages there.', 'Deixe-me levá-lo ao Limiar. Lá ninguém envelhece.'), 'limiar', if_=['item:noctis:espelho*1'], show=True,
          why=t('[Threshold Mirror] you need a way across', '[Espelho do Limiar] você precisa de uma passagem'), do=['quest.start:escort', 'esteem:+8'], weight='major'),
        O(t('Someone in your company is counting your jars.', 'Alguém da sua companhia anda contando os seus potes.'), 'warned', do=['ripple:4d:set_beatrix_watched']),
    ]),
    'lie': N(t('I am a soldier of the Dawn who lies to a vampire so that he will feel human. Somewhere in the Rule there is an Article against that, and I hope it is a long one.',
               'Sou um soldado da Aurora que mente para um vampiro a fim de que ele se sinta gente. Em algum lugar da Regra há um Artigo contra isso, e espero que seja comprido.'), end=True),
    'limiar': N(t('Permanent dusk. He would never have to watch the light come in under the door again. Take him, and if the Ferryman asks a toll, give him my name instead of his.',
                  'Crepúsculo eterno. Ele nunca mais teria de ver a luz entrar por baixo da porta. Leve-o, e se o Barqueiro cobrar pedágio, dê o meu nome em vez do dele.'), end=True),
    'warned': N(t('Then they will find nine jars of pig blood and a captain who likes black pudding. Give me four days to become very fond of black pudding.',
                  'Então vão encontrar nove potes de sangue de porco e uma capitã que adora chouriço. Me dê quatro dias para aprender a adorar chouriço.'), end=True),
}, tags=['char:beatrix', 'faction:dawn', 'arc:4b', 'kind:arc', 'needs:flag:seen_beatrix_3', 'needs:flag:beatrix_brother_kept']))

SCENES.append(S('beatrix_4c', 'beatrix', {
    'start': N(t('They took my sword and left me the sash, so that the recruits would know whom to spit at. You came to see it? Stand where the light is.',
                 'Levaram a espada e me deixaram a faixa, para os recrutas saberem em quem cuspir. Veio ver? Fique onde há luz.'), [
        O(t('I came to hear what he said, at the end.', 'Vim saber o que ele disse, no fim.'), 'end_words'),
        O(t('I came to say I would do it again.', 'Vim dizer que faria de novo.'), 'again', do=['conscience:+1', 'ripple:6d:set_beatrix_vengeance'], weight='major'),
        O(t('[Merciful] I came to take you out of here.', '[Misericordioso] Vim tirar você daqui.'), 'out', if_=['conscience<=-2'], show=True,
          why=t('[Merciful] she would not believe it from you', '[Misericordioso] de você, ela não acreditaria'), do=['quest.start:escort', 'esteem:+4']),
    ]),
    'end_words': N(t('He asked the men with the torches whether it was raining outside. They said no. He said good, she hates walking home in the rain.',
                     'Ele perguntou aos homens das tochas se chovia lá fora. Disseram que não. Ele disse: que bom, ela detesta voltar para casa na chuva.'), end=True),
    'again': N(t('I believe you. That is the only mercy left in this room, that I believe you. Sleep with your door barred for a season.',
                 'Acredito. É a última misericórdia que sobrou nesta sala: eu acredito em você. Passe uma estação dormindo de porta trancada.'), end=True),
    'out': N(t('To where? Every road in this country has a chapel on it. Then find one without a bell, and walk beside me until I stop looking for his door.',
               'Para onde? Toda estrada deste país tem uma capela. Então ache uma sem sino, e caminhe do meu lado até eu parar de procurar a porta dele.'), end=True),
}, tags=['char:beatrix', 'faction:dawn', 'arc:4c', 'kind:arc', 'needs:flag:seen_beatrix_3', 'needs:flag:beatrix_reported']))
