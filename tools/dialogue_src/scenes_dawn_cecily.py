"""Dawn Order: Sister Cecily Fenn, apothecary, who tests a cure for vampirism that does not exist."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'cecily': ('Sister Cecily Fenn, Apothecary', 'dawn', 'Gentle, clinical and bright, warns that it will sting; tests a false cure for vampirism on captives. Teaches hunter alchemy.')}
FLAGS = {
    'cecily_patient': 'The player let Sister Cecily bleed them for her records on first meeting.',
    'cecily_sample': 'The player brought Sister Cecily the blood she asked for.',
    'cecily_knows_bellamy': 'The player told Sister Cecily what Father Bellamy keeps in his infirmary.',
    'cecily_saw_ward': 'The player has seen the locked ward and knows the cure kills every patient.',
    'cecily_nathaniel': 'The player told Sister Cecily that Captain Hale hides a turned brother, the patient she most wants.',
    'cecily_ward_closed': 'The player closed the locked ward and made Sister Cecily turn to mercy instead of cures.',
    'cecily_cure_continues': 'The player let Sister Cecily keep testing her cure on captives.',
    'cecily_ward_burned': 'The player burned the locked ward and its records.',
    'cecily_lie_published': 'Days later, the false cure is being preached as real in Dawn chapels (set by ripple).',
}
RIPPLES = {}
RUMOURS = {
    'hospice_cure_lie': ('Turned folk walk into the Hospice for the cure. Nobody has ever been seen walking out of it.',
                         'Gente transformada entra no Hospício atrás da cura. Ninguém jamais foi visto saindo.'),
    'bellamy_cellar': ('Father Bellamy orders more bandages than he has beds, and more locks than he has doors.',
                       'O padre Bellamy encomenda mais ataduras do que tem leitos, e mais cadeados do que tem portas.'),
}

SCENES.append(S('cecily_1', 'cecily', {
    'start': N(t('Sit, sit, you are pale in an interesting way. I keep a record of everyone who comes through this Hospice, and I write it in blood because ink can be argued with. Your arm, please.',
                 'Sente, sente, você está pálido de um jeito interessante. Mantenho um registro de todos que passam por este Hospício, e escrevo em sangue porque com tinta dá para discutir. O braço, por favor.'), [
        O(t('Take what you need.', 'Tire o que precisar.'), 'sting', do=['flag:cecily_patient', 'esteem:+3']),
        O(t('What do you want with it?', 'Para que você quer?'), 'why'),
        O(t('[Vampire] You would not like what is in me.', '[Vampiro] Você não ia gostar do que há em mim.'), 'delight', if_=['pact:vampire'], show=True,
          why=t('[Vampire] your blood is still ordinary', '[Vampiro] o seu sangue ainda é comum'), do=['grudge:+1']),
        O(t('Not today, Sister.', 'Hoje não, Irmã.'), 'later', do=['esteem:-1']),
    ]),
    'sting': N(t('This will sting. It is meant to. A wound that does not sting is either healing or lying, and I have no patience for either before noon.',
                 'Isto vai arder. É para arder. Ferida que não arde está sarando ou mentindo, e não tenho paciência para nenhuma das duas antes do meio-dia.'), [
        O(t('What does my blood say?', 'O que o meu sangue diz?'), 'says'),
        O(t('Then I will leave you to it.', 'Então deixo você com ele.'), 'later'),
    ]),
    'why': N(t('Every curse of the night travels in the blood before it travels anywhere else. If it goes in by a road, it can be called back by the same road. I am looking for the road home.',
               'Toda maldição da noite viaja pelo sangue antes de viajar por qualquer outro lugar. Se entra por uma estrada, pode ser chamada de volta pela mesma estrada. Estou procurando a estrada de volta.'), [
        O(t('Then take it.', 'Então tire.'), 'sting', do=['flag:cecily_patient']),
        O(t('And has anyone come home?', 'E alguém já voltou?'), 'later', do=['rumour:hospice_cure_lie']),
    ]),
    'delight': N(t('Oh, but I would adore it. You are the first this month to say so while still polite. Come back when you want to be very useful to medicine and slightly less to yourself.',
                   'Ah, mas eu ia adorar. Você é a primeira pessoa este mês a dizer isso ainda com educação. Volte quando quiser ser muito útil à medicina e um pouco menos a si.'), end=True),
    'says': N(t('That you sleep badly, eat alone and have been frightened recently by something that knew your name. Most of that is free advice. Rest, and come back.',
                'Que você dorme mal, come só e foi assustado há pouco por uma coisa que sabia o seu nome. A maior parte disso é conselho grátis. Descanse, e volte.'), end=True),
    'later': N(t('As you like. The door is always open in a hospice. It is the windows we have to be careful about.',
                 'Como quiser. Num hospício a porta está sempre aberta. É com as janelas que precisamos ter cuidado.'), end=True),
}, tags=['char:cecily', 'faction:dawn', 'arc:1', 'kind:arc']))

SCENES.append(S('cecily_2', 'cecily', {
    'start': N(t('My work has reached the stage where it wants material. Three vials of blood, freshly drawn, from anyone who is willing to have given them. Notice my grammar; I chose it with care.',
                 'O meu trabalho chegou à fase em que pede matéria. Três frascos de sangue, tirados há pouco, de qualquer pessoa disposta a tê-los dado. Repare na minha gramática; escolhi com cuidado.'), [
        O(t('[3 Blood Vials] I have them.', '[3 Frascos de Sangue] Tenho aqui.'), 'given', if_=['item:noctis:blood_vial*3'], show=True,
          why=t('[Blood Vials] you carry fewer than three', '[Frascos de Sangue] você traz menos de três'), do=['take:noctis:blood_vial*3', 'flag:cecily_sample', 'quest.start:supply', 'esteem:+5'], weight='major'),
        O(t('Ask Father Bellamy. His infirmary is full.', 'Peça ao padre Bellamy. A enfermaria dele está cheia.'), 'bellamy', if_=['flag:bellamy_infirmary_truth'], show=True,
          why=t('[You know] you have not seen inside his infirmary', '[Sabe] você nunca viu por dentro a enfermaria dele'), do=['flag:cecily_knows_bellamy', 'rumour:bellamy_cellar'], weight='major'),
        O(t('Willing to have given them?', 'Disposta a tê-los dado?'), 'grammar'),
        O(t('Not from me, and not through me.', 'Nem de mim, nem por mim.'), 'refuse', do=['esteem:-4', 'conscience:-1']),
    ]),
    'grammar': N(t('Consent is so often retrospective in medicine. You would be astonished how many people thank me, afterward, for things they screamed about at the time.',
                   'O consentimento é tão frequentemente retroativo na medicina. Você ficaria impressionado com quanta gente me agradece, depois, por coisas contra as quais gritou na hora.'), [
        O(t('I will find you willing donors.', 'Vou achar doadores que queiram.'), 'given', do=['quest.start:supply', 'flag:cecily_sample']),
        O(t('Find another pair of hands.', 'Arranje outras mãos.'), 'refuse'),
    ]),
    'bellamy': N(t('So he keeps them alive for their blood and calls it last rites. How extraordinarily wasteful. A man with that many patients and not one of them controlled for diet.',
                   'Então ele os mantém vivos pelo sangue e chama isso de extrema-unção. Que desperdício extraordinário. Um homem com tantos pacientes e nenhum com a dieta controlada.'), [
        O(t('That is what offends you?', 'É isso que ofende você?'), 'offends', do=['conscience:-1']),
        O(t('Then help yourself to his cellar.', 'Então sirva-se no porão dele.'), 'given', do=['quest.start:supply', 'conscience:+2'], weight='major'),
    ]),
    'offends': N(t('Everything offends me. I have only learned to put it in order of size. Leave me the afternoon; I find I would like to write the bishop a very long letter.',
                   'Tudo me ofende. Só aprendi a pôr em ordem de tamanho. Me deixe a tarde; descobri que quero escrever ao bispo uma carta muito comprida.'), end=True),
    'given': N(t('Lovely. There is a door at the end of the east ward with a brass number seven on it. You will not go through it until I invite you, and you will want to be invited less than you think.',
                 'Que maravilha. No fim da ala leste há uma porta com um sete de latão. Você não vai passar por ela até eu convidar, e vai querer o convite menos do que imagina.'), end=True),
    'refuse': N(t('Then keep it, warm and private, where it is doing nobody any good. I do respect that. I simply cannot use it.',
                  'Então fique com ele, morno e particular, onde não faz bem a ninguém. Eu respeito, de verdade. Só não consigo usar.'), end=True),
}, tags=['char:cecily', 'faction:dawn', 'arc:2', 'kind:arc', 'needs:flag:seen_cecily_1']))

SCENES.append(S('cecily_3', 'cecily', {
    'start': N(t('Door seven, as promised. Twelve beds, each with a chart and a strap, and in each bed somebody who came here to stop being a vampire. Mind the step.',
                 'A porta sete, como prometido. Doze leitos, cada um com prontuário e correia, e em cada leito alguém que veio aqui para deixar de ser vampiro. Cuidado com o degrau.'), [
        O(t('How many has the cure cured?', 'Quantos a cura já curou?'), 'none', do=['flag:cecily_saw_ward']),
        O(t('They volunteered?', 'Eles se ofereceram?'), 'volunteer', do=['flag:cecily_saw_ward']),
        O(t('You would want a patient who is loved. I know of one.', 'Você ia querer um paciente amado. Eu sei de um.'), 'brother', if_=['flag:beatrix_hid_brother'], show=True,
          why=t('[You know] you know of no such patient', '[Sabe] você não conhece paciente assim'), do=['flag:cecily_saw_ward', 'flag:cecily_nathaniel']),
    ]),
    'volunteer': N(t('All of them. I put a notice in the chapels. There is nothing so obedient as a person who has been promised their own face back in a mirror.',
                     'Todos. Pus um aviso nas capelas. Não há nada tão obediente quanto alguém a quem prometeram o próprio rosto de volta no espelho.'), [
        O(t('And how many got it back?', 'E quantos o tiveram de volta?'), 'none'),
    ]),
    'brother': N(t('Hale. Oh, the pig blood, of course, I wondered about the pig blood. A patient whose sister would read to him, hold his hand, give me his childhood illnesses. You have no idea what that would do for the data.',
                   'A Hale. Ah, o sangue de porco, claro, eu me perguntava sobre o sangue de porco. Um paciente cuja irmã leria para ele, seguraria a mão, me contaria as doenças de infância. Você não faz ideia do que isso faria pelos dados.'), [
        O(t('I want to know what it would do to him.', 'Quero saber o que faria com ele.'), 'none'),
    ]),
    'none': N(t('None. They improve for nine days, their colour comes up, they ask for bread. On the tenth they burn from the inside, very quietly, and I write down how long. I have never told them.',
                'Nenhum. Melhoram por nove dias, a cor volta, pedem pão. No décimo queimam por dentro, bem quietos, e eu anoto quanto tempo levam. Nunca contei a eles.'), [
        O(t('Stop. Give them a gentle death, or a life as they are.', 'Pare. Dê a eles uma morte branda, ou uma vida como estão.'), 'close', do=['flag:cecily_ward_closed', 'conscience:-2', 'esteem:+4', 'quest.start:amends'], weight='major'),
        O(t('Carry on. One day it will work.', 'Continue. Um dia vai funcionar.'), 'continue', do=['flag:cecily_cure_continues', 'conscience:+2', 'esteem:+6', 'ripple:6d:set_cecily_lie_published'], weight='major'),
        O(t('[Holy Water] Then let the ward be cleansed.', '[Água Benta] Então que a ala seja purificada.'), 'mercy', if_=['art:holy_water'], show=True,
          why=t('[Holy Water] you need the art', '[Água Benta] você precisa da arte'), do=['flag:cecily_ward_closed', 'conscience:+1', 'esteem:+2'], weight='major'),
        O(t('Burn it. The beds, the charts, all of it.', 'Queime tudo. Os leitos, os prontuários, tudo.'), 'burn', do=['flag:cecily_ward_burned', 'esteem:-12', 'grudge:+10', 'rumour:hospice_cure_lie'], weight='defining',
          confirm=t('The patients go with the ward, and so does every note that might have led to a real cure. This cannot be undone.', 'Os pacientes vão com a ala, e também toda anotação que poderia levar a uma cura de verdade. Isso não pode ser desfeito.')),
    ], speaker='cecily'),
    'close': N(t('Then I will tell them tonight, one bed at a time, and ask each which they prefer. I have never once asked a patient a question whose answer I did not already want.',
                 'Então conto a eles esta noite, leito por leito, e pergunto a cada um o que prefere. Nunca fiz a um paciente uma pergunta cuja resposta eu já não quisesse.'), end=True),
    'continue': N(t('I knew you would understand. Bring me the strong ones, and the hopeful. Hope adds nearly two days, it is in the tables.',
                    'Eu sabia que você ia entender. Traga os fortes, e os esperançosos. A esperança acrescenta quase dois dias, está nas tabelas.'), end=True),
    'mercy': N(t('It will take them in a breath instead of ten days. This will sting. For once, I do not believe it is meant to.',
                 'Vai levá-los num suspiro em vez de dez dias. Isto vai arder. Pela primeira vez, não acredito que seja para arder.'), end=True),
    'burn': N(t('The man in bed four sits up as the oil goes down and asks, politely, whether this is the last part of the treatment. Cecily tells him yes.',
                'O homem do leito quatro se senta enquanto o óleo escorre e pergunta, com educação, se esta é a última parte do tratamento. Cecily responde que sim.'), end=True, speaker='narrator'),
}, tags=['char:cecily', 'faction:dawn', 'arc:3', 'kind:arc', 'needs:flag:seen_cecily_2']))

SCENES.append(S('cecily_4a', 'cecily', {
    'start': N(t('Seven chose to live as they are and five chose to go. I sit with the five at night. I had not known how long a person takes to say goodbye when nobody is timing them.',
                 'Sete escolheram viver como estão e cinco escolheram partir. Fico com os cinco à noite. Eu não sabia quanto tempo uma pessoa leva para se despedir quando ninguém está contando.'), [
        O(t('What do the seven need?', 'Do que os sete precisam?'), 'need', do=['quest.start:supply']),
        O(t('Do you still look for the road home?', 'Você ainda procura a estrada de volta?'), 'road'),
        O(t('[Kind] Let me sit with one of them tonight.', '[Bondoso] Deixe-me ficar com um deles esta noite.'), 'sit', if_=['conscience<=-2'], show=True,
          why=t('[Merciful] they would hear it in your voice', '[Misericordioso] eles ouviriam na sua voz'), do=['esteem:+6', 'conscience:-1'], weight='major'),
    ]),
    'need': N(t('Pig blood, heavy curtains and somebody to argue with about cards. The first I can requisition. Bring the other two yourself.',
                'Sangue de porco, cortinas pesadas e alguém para brigar no carteado. O primeiro eu requisito. Os outros dois você traz.'), end=True),
    'road': N(t('Yes. But now I test it on myself first, a drop at a time. It is remarkable how much more careful a method becomes when the subject can write a complaint.',
                'Procuro. Mas agora testo primeiro em mim, uma gota por vez. É notável quanto um método fica mais cuidadoso quando a cobaia pode registrar queixa.'), end=True),
    'sit': N(t('Bed two. She was a lacemaker. She will ask you whether it is light outside, and you are to describe the light, in detail, and take a long time doing it.',
               'Leito dois. Ela era rendeira. Vai perguntar se está claro lá fora, e você vai descrever a luz, com detalhes, e levar muito tempo fazendo isso.'), end=True),
}, tags=['char:cecily', 'faction:dawn', 'arc:4a', 'kind:arc', 'needs:flag:seen_cecily_3', 'needs:flag:cecily_ward_closed']))

SCENES.append(S('cecily_4b', 'cecily', {
    'start': N(t('We have a new record. Thirteen days. He walked in the garden on the twelfth and picked me a marigold, and I have pressed it in the chart beside the time of death.',
                 'Temos um recorde. Treze dias. No décimo segundo ele andou no jardim e me colheu um cravo-de-defunto, e prensei a flor no prontuário, ao lado da hora da morte.'), [
        O(t('Then it is working.', 'Então está funcionando.'), 'working', do=['conscience:+1', 'esteem:+4']),
        O(t('The chapels are preaching your cure as fact.', 'As capelas pregam a sua cura como fato.'), 'preached', if_=['flag:cecily_lie_published'], show=True,
          why=t('[Too soon] the word has not spread yet', '[Cedo demais] a notícia ainda não correu'), do=['rumour:hospice_cure_lie']),
        O(t('I will not bring you another one.', 'Não vou trazer mais nenhum.'), 'enough', do=['flag:cecily_ward_closed', 'unflag:cecily_cure_continues', 'esteem:-6', 'conscience:-1'], weight='major'),
    ]),
    'working': N(t('It is failing more slowly. In my profession we are permitted to call that progress, and we are permitted to sleep.',
                   'Está falhando mais devagar. Na minha profissão é permitido chamar isso de progresso, e é permitido dormir.'), end=True),
    'preached': N(t('Then they will come faster than I have beds. You see the difficulty: if I tell the truth now, they will stop hoping, and hope adds nearly two days.',
                    'Então virão mais depressa do que tenho leitos. Entende o problema: se eu disser a verdade agora, eles param de ter esperança, e a esperança acrescenta quase dois dias.'), end=True),
    'enough': N(t('Then I will close the door myself. How odd. I find I had been waiting for someone rude enough to say it.',
                  'Então eu mesma fecho a porta. Que curioso. Descubro que eu estava esperando alguém grosseiro o bastante para dizer isso.'), end=True),
}, tags=['char:cecily', 'faction:dawn', 'arc:4b', 'kind:arc', 'needs:flag:seen_cecily_3', 'needs:flag:cecily_cure_continues', 'needs:!flag:cecily_ward_closed']))

SCENES.append(S('cecily_4c', 'cecily', {
    'start': N(t('I rebuild from memory in the evenings. Twelve charts so far, and I find I remember their faces in better order than their doses. What do you want of me?',
                 'Reconstruo de memória à noite. Doze prontuários até agora, e descubro que me lembro dos rostos em melhor ordem do que das doses. O que você quer de mim?'), [
        O(t('Write their names at the top, this time.', 'Escreva o nome deles no alto, desta vez.'), 'names', do=['conscience:-1', 'quest.start:funeral'], weight='major'),
        O(t('I want to know you will not start again.', 'Quero saber que você não vai recomeçar.'), 'again'),
        O(t('[Dawn oath] Give me what you learned from them.', '[Juramento da Aurora] Dê-me o que aprendeu com eles.'), 'learned', if_=['line:dawn'], show=True,
          why=t('[Dawn Order] she owes outsiders nothing', '[Ordem da Aurora] ela não deve nada a quem é de fora'), do=['give:noctis:antivenom_vial*3', 'conscience:+1']),
    ]),
    'names': N(t('Names at the top. Then we will need a priest, and twelve plots, and one of us will have to read them aloud without stopping. I think it should be me.',
                 'Nomes no alto. Então vamos precisar de um padre, de doze covas, e um de nós vai ter de ler em voz alta sem parar. Acho que deve ser eu.'), end=True),
    'again': N(t('You cannot know that. Come every week and look in my eyes, and on the day they look interested, take the key.',
                 'Você não tem como saber. Venha toda semana e olhe nos meus olhos, e no dia em que eles parecerem interessados, tire a chave de mim.'), end=True),
    'learned': N(t('How to keep a poisoned man breathing for ten days, which in a soldier is nine more than he needs. It was bought very dearly. Spend it slowly.',
                   'Como manter respirando por dez dias um homem envenenado, o que num soldado são nove a mais do que precisa. Saiu muito caro. Gaste devagar.'), end=True),
}, tags=['char:cecily', 'faction:dawn', 'arc:4c', 'kind:arc', 'needs:flag:seen_cecily_3', 'needs:flag:cecily_ward_burned']))

SCENES.append(S('cecily_teach', 'cecily', {
    'start': N(t('A pupil. Wash your hands first, then tell me what is trying to kill you, and we will choose the lesson accordingly.',
                 'Um aluno. Lave as mãos primeiro, depois me diga o que está tentando matar você, e escolhemos a lição de acordo.'), [
        O(t('Silver, and what to put it in.', 'Prata, e onde colocá-la.'), 'silver'),
        O(t('Oils, bombs and the bench.', 'Óleos, bombas e a bancada.'), 'oils'),
        O(t('Sicknesses of the night.', 'As doenças da noite.'), 'sick'),
        O(t('Keeping a house safe, and paid.', 'Manter uma casa segura, e paga.'), 'house'),
    ]),
    'silver': N(t('Dig it anywhere under the open world and smelt it like any honest ore. A Silver Brand hurts a vampire half again as much as steel, a wolf nearly twice as much, and leaves both of them weak.',
                  'Cave em qualquer lugar do mundo de cima e funda como qualquer minério honesto. Uma Marca de Prata fere um vampiro uma vez e meia mais que o aço, um lobo quase o dobro, e deixa os dois fracos.'), [
        O(t('And firearms?', 'E as armas de fogo?'), 'shot'),
        O(t('What about holy water?', 'E a água benta?'), 'holy'),
        O(t('Another lesson.', 'Outra lição.'), 'start'),
    ]),
    'shot': N(t('A gun eats Silver Shot, and a creature of either pact eats it harder. If your aim is poor, take a blunderbuss: seven pellets, close range, and God forgives the rest.',
                'A arma come Bala de Prata, e uma criatura de qualquer dos dois pactos come pior ainda. Se a sua mira é ruim, leve um bacamarte: sete projéteis, à queima-roupa, e Deus perdoa o resto.'), [
        O(t('Another lesson.', 'Outra lição.'), 'start'),
        O(t('That will do for today.', 'Por hoje chega.'), 'end'),
    ]),
    'holy': N(t('Holy Water is an Art of the hunting oath, thrown and not poured. It is for the moment they are close enough that you can see which of their teeth is new.',
                'A Água Benta é uma Arte do juramento de caça, e se atira em vez de derramar. É para o momento em que estão tão perto que você enxerga qual dos dentes deles é novo.'), [
        O(t('[Dawn oath] Teach me to bless it.', '[Juramento da Aurora] Ensine-me a benzê-la.'), 'taught', if_=['line:dawn', 'esteem>=25'], show=True,
          why=t('[Dawn oath, Esteem 25] she teaches it only to the trusted', '[Juramento da Aurora, Estima 25] ela só ensina aos de confiança'), do=['teach:holy_water']),
        O(t('Another lesson.', 'Outra lição.'), 'start'),
    ]),
    'taught': N(t('Say the words over it as if you were apologising to someone you still intend to hurt. Yes, like that. You have a gift for it, which I find slightly worrying.',
                  'Diga as palavras sobre ela como se pedisse desculpa a alguém que você ainda pretende ferir. Isso, assim. Você leva jeito, o que me preocupa um pouco.'), end=True),
    'oils': N(t('At the Alchemist Bench you lay the exact ingredients down and finish with an empty hand. Vampire Oil takes garlic, Beast Oil takes wolfsbane; wipe the right one on the blade before the right thing comes through the door.',
                'Na Bancada do Alquimista você põe os ingredientes exatos e termina com a mão vazia. O Óleo de Vampiro leva alho, o Óleo da Fera leva acônito; passe o certo na lâmina antes que a coisa certa entre pela porta.'), [
        O(t('And the bombs?', 'E as bombas?'), 'bombs'),
        O(t('Another lesson.', 'Outra lição.'), 'start'),
    ]),
    'bombs': N(t('A Silver Dust Bomb turns a room into a confession. Throw it first and go in second. I have treated a great many men who got that order backwards.',
                 'A Bomba de Pó de Prata transforma uma sala em confissão. Atire primeiro e entre depois. Já tratei muitos homens que inverteram essa ordem.'), [
        O(t('Another lesson.', 'Outra lição.'), 'start'),
        O(t('That will do for today.', 'Por hoje chega.'), 'end'),
    ]),
    'sick': N(t('Five of them. Silver Poison and bleeding answer to Antivenom. Garlic Burn answers to Rosewater. Blood Fever and Moon Madness answer to Feverfew Tincture, and nothing at all answers to bravery.',
                'São cinco. Veneno de Prata e sangramento cedem ao Antiveneno. Queimadura de Alho cede à Água de Rosas. Febre de Sangue e Loucura Lunar cedem à Tintura de Matricária, e nenhuma cede à coragem.'), [
        O(t('[Feverfew] I brought you some to check.', '[Matricária] Trouxe um pouco para você conferir.'), 'checked', if_=['item:noctis:feverfew_tincture*1'], show=True,
          why=t('[Feverfew Tincture] you carry none', '[Tintura de Matricária] você não traz nenhuma'), do=['esteem:+3']),
        O(t('Another lesson.', 'Outra lição.'), 'start'),
    ]),
    'checked': N(t('Good colour, decent nose, strained twice. This will sting when you drink it. It is meant to, and I am very proud of you.',
                   'Boa cor, bom cheiro, coada duas vezes. Vai arder quando você beber. É para arder, e estou muito orgulhosa de você.'), end=True),
    'house': N(t('Two blocks for a hunter who means to grow old. One keeps things out, the other sends you out after them. Which worries you more?',
                 'Dois blocos para quem caça e pretende envelhecer. Um mantém as coisas fora, o outro manda você ir atrás delas. Qual preocupa mais?'), [
        O(t('Keeping them out.', 'Manter fora.'), 'lantern'),
        O(t('Going after them.', 'Ir atrás.'), 'bounty'),
        O(t('Another lesson.', 'Outra lição.'), 'start'),
    ]),
    'lantern': N(t('A Warding Lantern burns the dead and rival raiders within eight paces, every other breath, while somebody lives nearby. It will not trouble anything important enough to have a name, so keep a sword.',
                   'Um Lampião de Resguardo queima os mortos e os invasores rivais a oito passos, de dois em dois segundos, enquanto houver alguém por perto. Não incomoda nada importante o bastante para ter nome, então guarde uma espada.'), [
        O(t('Another lesson.', 'Outra lição.'), 'start'),
        O(t('That will do for today.', 'Por hoje chega.'), 'end'),
    ]),
    'bounty': N(t('The Bounty Board gives hunters one kill at a time, so many of a kind, and pays in emeralds and Ichor. Every third paper carries a Blank Rune. Do not take the ones for children.',
                  'O Quadro de Recompensas dá aos caçadores uma caçada por vez, tantos de uma espécie, e paga em esmeraldas e Ícor. A cada três papéis vem uma Runa em Branco. Não aceite os de crianças.'), [
        O(t('Another lesson.', 'Outra lição.'), 'start'),
        O(t('That will do for today.', 'Por hoje chega.'), 'end'),
    ]),
}, tags=['char:cecily', 'faction:dawn', 'kind:teacher', 'lore']))
