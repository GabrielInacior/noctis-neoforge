"""Ashen Pack: Hush, the Seer, who only writes. Last of a pack the Ashen wiped out, and she has seen how Skarn ends."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def lock(text, go, cond, why, do=(), weight='minor', confirm=None):
    return O(text, go, if_=[cond], show=True, why=why, do=list(do), weight=weight, confirm=confirm)


SCENES = []
CAST = {'hush': ('Hush, the Seer', 'ashen', 'Never speaks, writes in frost and ash in lower-case fragments; the last of a pack the Ashen ate, and she has seen how Skarn dies.')}
FLAGS = {
    'hush_met': 'Hush has written to the player.',
    'hush_read_own_end': 'The player asked Hush to write how the player dies.',
    'hush_carried_names': 'The player gathered and carried the names of Hush\'s dead pack.',
    'hush_warned_skarn': 'The player knows how Skarn ends and chose to carry him the warning.',
    'hush_let_it_come': 'The player knows how Skarn ends and agreed to let it happen.',
}
RIPPLES = {}
RUMOURS = {'blood_moon_omen': ('The seer of the Ashen wrote a date on the Warren door and somebody scrubbed it off. By morning it was back.', 'A vidente dos Cinzentos escreveu uma data na porta da Toca e alguém esfregou até apagar. De manhã ela estava lá de novo.')}

A = ['char:hush', 'faction:ashen', 'kind:arc']

SCENES.append(S('hush_1', 'hush', {
    'start': N(t('A woman sits with her back to you at a window furred with frost. As you watch, her finger moves on the glass: you are late. i wrote this yesterday.',
                 'Uma mulher está sentada de costas para você, diante de uma janela coberta de geada. Enquanto você olha, o dedo dela anda no vidro: está atrasado. escrevi isto ontem.'), [
        O(t('Who were you expecting?', 'Quem você estava esperando?'), 'who', do=['flag:hush_met']),
        O(t('Write how I die.', 'Escreva como eu morro.'), 'die', do=['flag:hush_met', 'flag:hush_read_own_end']),
        lock(t('[Werewolf] You do not smell of the Ashen.', '[Lobisomem] Você não tem o cheiro dos Cinzentos.'), 'smell', 'pact:werewolf',
             t('[Werewolf] every wolf here smells the same to you', '[Lobisomem] para você todo lobo aqui cheira igual'), do=['flag:hush_met']),
        lock(t('[Vampire] Turn round and look at me.', '[Vampiro] Vire-se e olhe para mim.'), 'eyes', 'pact:vampire',
             t('[Vampire] you have no command she would feel', '[Vampiro] você não tem comando que ela sinta'), do=['flag:hush_met', 'conscience:+1', 'esteem:-4']),
    ], speaker='narrator'),
    'who': N(t('you. or the other one. the other one was worse company',
               'você. ou o outro. o outro era pior companhia'), [
        O(t('What became of the other one?', 'O que foi feito do outro?'), 'other'),
        O(t('Then I am glad it is me.', 'Então fico feliz de ser eu.'), 'glad', do=['esteem:+3', 'conscience:-1']),
    ]),
    'other': N(t('nothing yet. he is still deciding whether to be born',
                 'nada ainda. ele continua decidindo se vai nascer'), end=True),
    'glad': N(t('a long pause, the finger resting until the glass melts under it. then: nobody says that',
                'uma pausa longa, o dedo parado até o vidro derreter embaixo dele. depois: ninguém diz isso'), end=True),
    'die': N(t('She writes it at once, a single line, and breathes on the pane before you can read it. When the fog clears it says: old. annoyed about a door.',
               'Ela escreve na hora, uma linha só, e sopra no vidro antes que você leia. Quando o embaço passa está escrito: velhice. reclamando de uma porta.'), end=True, speaker='narrator'),
    'smell': N(t('no. tell no one that you noticed',
                 'não. não conte a ninguém que notou'), end=True),
    'eyes': N(t('She turns round. Where her eyes were there is healed skin, smooth as the inside of a shell, and she holds up a palm blackened with ash: after you.',
                'Ela se vira. Onde eram os olhos há pele cicatrizada, lisa como o dentro de uma concha, e ela mostra a palma preta de cinza: depois de você.'), end=True, speaker='narrator'),
}, tags=A + ['arc:1', 'trigger:talk', 'needs:level>=55']))

SCENES.append(S('hush_2', 'hush', {
    'start': N(t('Ash has been swept flat across her floor and written over, edge to edge. bring me six bones from the charnel fields. any six. they are all mine',
                 'O chão dela foi coberto de cinza alisada e escrito de ponta a ponta. traga seis ossos dos campos de ossada. quaisquer seis. são todos meus'), [
        O(t('What do you mean, yours?', 'Como assim, seus?'), 'mine'),
        lock(t('I have six here.', 'Tenho seis aqui.'), 'names', 'item:minecraft:bone*6',
             t('[6 bones] your hands are empty', '[6 ossos] as suas mãos estão vazias'), do=['take:minecraft:bone*6', 'flag:hush_carried_names', 'esteem:+8'], weight='major'),
        lock(t('[Hunter] The Order has a file on those fields. It says plague.', '[Caçador] A Ordem tem um registro sobre esses campos. Diz que foi peste.'), 'plague', 'pact:hunter',
             t('[Hunter] you have read no such file', '[Caçador] você nunca leu registro nenhum')),
        O(t('I do not rob graves for poetry.', 'Não saqueio túmulo por causa de poesia.'), 'no', do=['esteem:-2']),
    ], speaker='narrator'),
    'mine': N(t('mother. aunt. brother. the man who sang flat. my other brother. a baby we had not named',
                'mãe. tia. irmão. o homem que desafinava. meu outro irmão. um bebê que ainda não tinha nome'), [
        O(t('I will bring them.', 'Eu trago.'), 'names', do=['flag:hush_carried_names', 'quest.start:funeral', 'conscience:-1', 'esteem:+6'], weight='major'),
        O(t('Who killed them?', 'Quem matou essa gente?'), 'plague'),
    ]),
    'plague': N(t('winter. and a pack that had no food. and then had food',
                  'o inverno. e uma matilha que não tinha comida. e depois teve comida'), [
        O(t('And you live among them.', 'E você vive entre eles.'), 'live'),
        O(t('Then I will bring you your dead.', 'Então eu trago os seus mortos.'), 'names', do=['flag:hush_carried_names', 'quest.start:funeral', 'conscience:-1'], weight='major'),
    ]),
    'live': N(t('where else would i get to watch',
                'e de onde mais eu ia poder assistir'), end=True),
    'names': N(t('She touches each bone to her forehead and writes a name under it without hesitating. At the sixth she stops for a long time, and then writes: little one, and draws a circle round it so it will not be cold.',
                 'Ela encosta cada osso na testa e escreve um nome embaixo sem hesitar. No sexto ela para por muito tempo, e então escreve: pequeno, e desenha um círculo em volta para ele não sentir frio.'), end=True, speaker='narrator'),
    'no': N(t('then they will wait. they have become very good at it',
              'então eles esperam. ficaram muito bons nisso'), end=True),
}, tags=A + ['arc:2', 'needs:flag:seen_hush_1']))

SCENES.append(S('hush_3', 'hush', {
    'start': N(t('The whole wall of her room is written tonight, floor to rafters, one scene told over and over in frost. A man at a long table. A plate. In every version the plate is full.',
                 'A parede inteira do quarto está escrita esta noite, do chão às vigas, uma cena contada e recontada em geada. Um homem numa mesa comprida. Um prato. Em todas as versões o prato está cheio.'), [
        O(t('This is Skarn.', 'Esse é Skarn.'), 'end_of'),
        lock(t('[You told the pack] They know about the king now.', '[Você contou à matilha] Eles já sabem do rei.'), 'open', 'flag:skarn_king_lie_exposed',
             t('[You told the pack] the Ashen still believe in their king', '[Você contou à matilha] os Cinzentos ainda acreditam no rei')),
        O(t('Come away from the wall. You have not slept.', 'Saia de perto da parede. Você não dormiu.'), 'end_of', do=['conscience:-1', 'esteem:+3']),
    ], speaker='narrator'),
    'end_of': N(t('the first winter there is enough, he will sit down and eat his fill. his body has forgotten how. he dies of the meal, and i have seen it forty times, and he is happy in all of them',
                  'no primeiro inverno em que houver bastante, ele vai se sentar e comer até se fartar. o corpo dele desaprendeu. ele morre da refeição, e eu vi quarenta vezes, e em todas ele está feliz'), [
        O(t('Then he has to be warned.', 'Então ele precisa ser avisado.'), 'warn', do=['flag:hush_warned_skarn', 'quest.start:amends', 'conscience:-1'], weight='major'),
        O(t('He ate your family. Let it come.', 'Ele comeu a sua família. Deixe vir.'), 'come', do=['flag:hush_let_it_come', 'conscience:+2', 'rumour:blood_moon_omen'], weight='major'),
        O(t('What do you want, Hush?', 'O que você quer, Hush?'), 'want'),
    ]),
    'open': N(t('yes. so the song has stopped, and hunters who are not singing go hunting. you have brought the full winter closer. it is this one',
                'sim. então a cantoria parou, e caçador que não está cantando sai para caçar. você trouxe para perto o inverno farto. é este'), [
        O(t('The full winter. What happens in it?', 'O inverno farto. O que acontece nele?'), 'end_of'),
        O(t('Then there is still time to stop it.', 'Então ainda dá tempo de impedir.'), 'warn', do=['flag:hush_warned_skarn', 'quest.start:amends', 'conscience:-1'], weight='major'),
    ]),
    'want': N(t('i wanted to hate him to the end, but at the end he breaks the bread in two and sets half across from him for nobody. it is for mine. every time, it is for mine',
                'eu queria odiar ele até o fim, mas no fim ele parte o pão em dois e põe metade do outro lado para ninguém. é para os meus. toda vez, é para os meus'), [
        O(t('I will warn him.', 'Vou avisar a ele.'), 'warn', do=['flag:hush_warned_skarn', 'quest.start:amends', 'conscience:-2', 'esteem:+10'], weight='major'),
        O(t('Then let him have his meal.', 'Então deixe ele ter a refeição.'), 'come', do=['flag:hush_let_it_come', 'esteem:+6'], weight='major'),
    ]),
    'warn': N(t('tell him small portions. tell him slowly. do not tell him who asked',
                'diga a ele porções pequenas. diga devagar. não diga quem pediu'), end=True),
    'come': N(t('She wipes the wall clean with both sleeves, all forty, and in the middle of the bare boards writes one word. good. After a while she rubs that out too.',
                'Ela limpa a parede com as duas mangas, todas as quarenta, e no meio das tábuas nuas escreve uma palavra. bom. Depois de um tempo apaga essa também.'), end=True, speaker='narrator'),
}, tags=A + ['arc:3', 'needs:flag:seen_hush_2']))

SCENES.append(S('hush_4a', 'hush', {
    'start': N(t('There is a new line on the window, and under it, in heavy clumsy strokes that are not hers, an answer. she wrote: eat slowly. someone with big hands has written: who is this',
                 'Há uma linha nova na janela e, embaixo, em traços grossos e desajeitados que não são dela, uma resposta. ela escreveu: coma devagar. alguém de mãos grandes escreveu: quem é'), [
        O(t('Will you tell him?', 'Você vai contar a ele?'), 'tell'),
        lock(t('[You carried the names] Write them for him. All six.', '[Você trouxe os nomes] Escreva para ele. Os seis.'), 'six', 'flag:hush_carried_names',
             t('[You carried the names] the bones are still in the field', '[Você trouxe os nomes] os ossos continuam no campo'), do=['conscience:-2', 'esteem:+12'], weight='major'),
        O(t('Leave his question unanswered.', 'Deixar a pergunta dele sem resposta.'), 'silent', do=['conscience:+1']),
    ], speaker='narrator'),
    'tell': N(t('no. let him be looked after by nobody in particular. it will drive him mad',
                'não. que ele seja cuidado por ninguém em especial. vai deixar ele louco'), [
        O(t('That is a very gentle revenge.', 'É uma vingança muito delicada.'), 'gentle', do=['esteem:+5']),
        O(t('And if he finds you?', 'E se ele encontrar você?'), 'silent'),
    ]),
    'six': N(t('In the morning six names are on the glass. By noon the big handwriting has copied each one out again, carefully, lower down, and under the last: i did not know the baby.',
               'De manhã há seis nomes no vidro. Ao meio-dia a letra grande copiou cada um de novo, com cuidado, mais abaixo, e sob o último: eu não sabia do bebê.'), end=True, speaker='narrator'),
    'gentle': N(t('it is going to take thirty years. i have cleared my evenings',
                  'vai levar trinta anos. liberei as minhas noites'), end=True),
    'silent': N(t('then he will ask again tomorrow. i should like that',
                  'então amanhã ele pergunta de novo. eu ia gostar disso'), end=True),
}, tags=A + ['arc:4a', 'needs:flag:seen_hush_3', 'needs:flag:hush_warned_skarn']))

SCENES.append(S('hush_4b', 'hush', {
    'start': N(t('For the first time the window is clear, no frost and no writing, and she is sitting looking out of it as if she could see. The ash on the floor has one line in it: i do not know what happens next',
                 'Pela primeira vez a janela está limpa, sem geada e sem escrita, e ela está sentada olhando para fora como se enxergasse. Na cinza do chão há uma linha: eu não sei o que acontece depois'), [
        O(t('Nobody does. It is most of the fun.', 'Ninguém sabe. É boa parte da graça.'), 'fun', do=['conscience:-1', 'esteem:+6']),
        O(t('You could leave. There is nothing left to watch.', 'Você podia ir embora. Não sobrou o que assistir.'), 'leave', do=['quest.start:escort', 'esteem:+4'], weight='major'),
        lock(t('[You asked how you die] Am I still going to be annoyed about a door?', '[Você perguntou como morre] Eu ainda vou reclamar de uma porta?'), 'door', 'flag:hush_read_own_end',
             t('[You asked how you die] you never asked her that', '[Você perguntou como morre] você nunca perguntou isso a ela')),
    ], speaker='narrator'),
    'fun': N(t('it is terrible. how do you all bear it',
               'é horrível. como vocês aguentam'), [
        O(t('Badly. Together.', 'Mal. Juntos.'), 'bear', do=['esteem:+4']),
        O(t('We lie to each other about spring.', 'A gente mente uns para os outros sobre a primavera.'), 'bear', do=['conscience:+1']),
    ]),
    'bear': N(t('She considers this for a long time. Then her finger goes into the ash and writes, with enormous care, the first thing you have ever seen her get wrong on purpose: tomorrow it will be warm.',
                'Ela pensa nisso por muito tempo. Depois o dedo entra na cinza e escreve, com um cuidado enorme, a primeira coisa que você a vê errar de propósito: amanhã vai fazer calor.'), end=True, speaker='narrator'),
    'leave': N(t('south. where the ground takes a spade. i have six people to put in it',
                 'para o sul. onde a terra aceita pá. tenho seis pessoas para pôr nela'), end=True),
    'door': N(t('She laughs. It makes no sound at all and it goes on and on, her shoulders shaking, and when she can write again it is only: it sticks.',
                'Ela ri. Não faz som nenhum e não acaba mais, os ombros sacudindo, e quando consegue escrever de novo é só: emperra.'), end=True, speaker='narrator'),
}, tags=A + ['arc:4b', 'needs:flag:seen_hush_3', 'needs:!flag:hush_warned_skarn']))
