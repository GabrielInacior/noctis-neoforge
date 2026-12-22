"""Frostfang: Ulf Tally-Stick, the trader who counts everything, including what his pack costs."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def lock(text, go, cond, why, do=(), weight='minor', confirm=None):
    return O(text, go, if_=[cond], show=True, why=why, do=list(do), weight=weight, confirm=confirm)


SCENES = []
CAST = {'ulf': ('Ulf Tally-Stick, Trader', 'frostfang', 'Counts on notched sticks mid-sentence, dry; he sells moonsteel to House Vesper through a cutout so the cubs eat in winter.')}
FLAGS = {
    'ulf_met': 'The player has traded words with Ulf at the Longhouse.',
    'ulf_sells_to_vesper': 'The player knows Ulf sells Frostfang moonsteel to House Vesper to feed the pack.',
    'ulf_blind_run': 'The player drove Ulf\'s sledge to the landing without opening the barrels.',
    'ulf_kept': 'The player agreed to keep the Vesper trade a secret.',
    'ulf_bought_out': 'The player paid for Frostfang\'s winter grain so Ulf could stop selling to Vesper.',
    'ulf_cut': 'The player took a tenth of Ulf\'s Vesper trade for their silence.',
    'ulf_exposed': 'The player gave Ulf\'s ledger to Brenna and the trade was ended.',
}
RIPPLES = {}
RUMOURS = {'frost_tally_vesper': ('Frostfang hates Vesper to the bone, and yet there is Frostfang steel in Vesper drawing rooms.', 'Frostfang odeia Vesper até o osso, e mesmo assim há aço de Frostfang nos salões de Vesper.')}

A = ['char:ulf', 'faction:frostfang', 'kind:arc']

SCENES.append(S('ulf_1', 'ulf', {
    'start': N(t('Ulf cuts a notch in a stick without raising his head. Ninth stranger this winter: four bought, three lied, one died in my privy, which I still resent. Which column are you?',
                 'Ulf faz um entalhe numa vara sem erguer a cabeça. Nona visita de fora neste inverno: quatro compraram, três mentiram, um morreu na minha latrina, o que ainda me ofende. Em que coluna eu ponho você?'), [
        O(t('The first. Show me what you have.', 'Na primeira. Mostre o que tem.'), 'goods', do=['flag:ulf_met']),
        O(t('What are all the sticks for?', 'Para que todas essas varas?'), 'sticks', do=['flag:ulf_met']),
        lock(t('[Vampire] I am buying on behalf of a house in the south.', '[Vampiro] Estou comprando em nome de uma casa do sul.'), 'still', 'pact:vampire',
             t('[Vampire] no house would send someone with a pulse', '[Vampiro] nenhuma casa mandaria alguém com pulso'), do=['flag:ulf_met']),
        O(t('The fourth column sounded roomy.', 'A quarta coluna me pareceu espaçosa.'), 'privy', do=['flag:ulf_met', 'esteem:+2']),
    ]),
    'goods': N(t('Pelts, fish, a salt cod older than some marriages. Moonsteel nails, by the dozen, counted twice because you have that sort of face.',
                 'Peles, peixe, um bacalhau mais velho que certos casamentos. Pregos de aço-lunar, às dúzias, contados duas vezes porque você tem esse tipo de cara.'), [
        O(t('Let us trade.', 'Vamos negociar.'), 'end', do=['trade']),
        O(t('For a pack with so little, you keep a lot of moonsteel.', 'Para uma matilha que tem tão pouco, você guarda bastante aço-lunar.'), 'still'),
    ]),
    'sticks': N(t('This one is deaths by cold. This one is deaths by wolf, which we do not discuss. This one is cubs who saw their second spring, and it is the only one I like carving.',
                  'Esta é a das mortes de frio. Esta é a das mortes de lobo, das quais não falamos. Esta é a dos filhotes que viram a segunda primavera, e é a única que eu gosto de entalhar.'), [
        O(t('I hope it gets long.', 'Espero que fique comprida.'), 'end', do=['esteem:+3', 'conscience:-1']),
        O(t('And the one under the counter?', 'E a que está debaixo do balcão?'), 'still'),
    ]),
    'privy': N(t('It is very roomy now. He is out of it, we had a ceremony. Mind the step.',
                 'Agora está bem espaçosa. Já o tiramos de lá, teve cerimônia. Cuidado com o degrau.'), end=True),
    'still': N(t('The knife stops between one notch and the next. Then Ulf laughs a moment too late and offers you a fish on the house, and Ulf has never in his life offered anybody a fish on the house.',
                 'A faca para entre um entalhe e outro. Depois Ulf ri um segundo tarde demais e lhe oferece um peixe por conta da casa, e Ulf nunca na vida ofereceu um peixe por conta da casa a ninguém.'), end=True, speaker='narrator'),
}, tags=A + ['arc:1', 'trigger:talk']))

SCENES.append(S('ulf_2', 'ulf', {
    'start': N(t('A sledge. Twelve barrels of salt fish to the old landing on the fjord, before light, and a man there with a lantern will take them. Six emeralds, and you never developed a curiosity about fish.',
                 'Um trenó. Doze barris de peixe salgado até o velho embarcadouro do fiorde, antes de clarear, e lá um homem com uma lanterna fica com eles. Seis esmeraldas, e você nunca desenvolveu curiosidade por peixe.'), [
        O(t('Done. I find fish deeply dull.', 'Feito. Acho peixe profundamente tedioso.'), 'road', do=['quest.start:escort'], weight='major'),
        lock(t('[Hunter] Fish does not need a lantern man before dawn.', '[Caçador] Peixe não precisa de um homem com lanterna antes do amanhecer.'), 'barrel', 'pact:hunter',
             t('[Hunter] you were not trained to smell a smuggling run', '[Caçador] ninguém treinou você para farejar contrabando')),
        O(t('Make it twelve emeralds and I will be even less curious.', 'Faça doze esmeraldas e eu fico ainda menos curioso.'), 'haggle'),
        O(t('I do not carry what I cannot name.', 'Não carrego o que não sei nomear.'), 'no', do=['esteem:-2']),
    ]),
    'haggle': N(t('Seven. Eight if you stop looking at the barrels while we speak, because you are looking at them now.',
                  'Sete. Oito se parar de olhar para os barris enquanto falamos, porque você está olhando agora.'), [
        O(t('Eight. Eyes front.', 'Oito. Olhos à frente.'), 'road', do=['quest.start:escort', 'conscience:+1'], weight='major'),
        O(t('I am going to open one.', 'Vou abrir um.'), 'barrel'),
    ]),
    'road': N(t('At the third bend a runner breaks and one barrel rolls into the snow. The lid has sprung, and under a finger of cod something shines blue.',
                'Na terceira curva um patim quebra e um barril rola na neve. A tampa soltou, e debaixo de um dedo de bacalhau alguma coisa brilha azul.'), [
        O(t('Lift the fish.', 'Levantar o peixe.'), 'barrel'),
        O(t('Hammer the lid back on and keep walking.', 'Martelar a tampa e seguir andando.'), 'blind', do=['flag:ulf_blind_run', 'conscience:+1', 'esteem:+4']),
        lock(t('[Esteem 20] Go back and ask Ulf to tell you himself.', '[Estima 20] Voltar e pedir que Ulf conte ele mesmo.'), 'confess', 'esteem>=20',
             t('[Esteem 20] he does not trust you with the truth', '[Estima 20] ele não confia a verdade a você')),
    ], speaker='narrator'),
    'barrel': N(t('Moonsteel ingots, packed in brine so they will not ring. Each one is wrapped in a page of paper, and the paper is watermarked with the crest of House Vesper.',
                  'Lingotes de aço-lunar, na salmoura para não tilintar. Cada um está embrulhado numa folha de papel, e o papel traz a marca-d\'água do brasão da Casa Vesper.'), [
        O(t('Deliver it anyway. Ask Ulf why afterwards.', 'Entregar assim mesmo. Perguntar a Ulf por quê depois.'), 'confess', do=['flag:ulf_sells_to_vesper', 'quest.start:escort'], weight='major'),
        O(t('Take the sledge back to his door.', 'Levar o trenó de volta até a porta dele.'), 'confess', do=['flag:ulf_sells_to_vesper', 'esteem:-2']),
    ], speaker='narrator'),
    'confess': N(t('Yes. The vampires pay in grain and they pay in January, and no one else does either. I would sell the devil his own horns if it kept that third stick growing.',
                   'É. Os vampiros pagam em grão e pagam em janeiro, e mais ninguém faz nenhuma das duas coisas. Eu venderia ao diabo os chifres dele se isso fizesse aquela terceira vara crescer.'), [
        O(t('Then I saw fish.', 'Então eu vi peixe.'), 'end', do=['flag:ulf_sells_to_vesper', 'esteem:+5']),
        O(t('That steel will come back to you as arrowheads.', 'Esse aço vai voltar para você em forma de ponta de flecha.'), 'arrows', do=['flag:ulf_sells_to_vesper']),
    ]),
    'arrows': N(t('Very likely. I have a stick ready for them.',
                  'É bem provável. Já tenho uma vara separada para elas.'), end=True),
    'blind': N(t('The lantern man counts the barrels, counts them again and pays in coins that smell of lavender. You walk home not knowing something, which is heavier than it looks.',
                 'O homem da lanterna conta os barris, conta de novo e paga com moedas que cheiram a lavanda. Você volta sem saber de uma coisa, e isso pesa mais do que parece.'), end=True, speaker='narrator'),
    'no': N(t('A man of principle. I have a column for those, it is very short and most of them are under it.',
              'Gente de princípios. Tenho uma coluna para isso, é bem curta e a maioria está enterrada embaixo dela.'), end=True),
}, tags=A + ['arc:2', 'needs:flag:seen_ulf_1']))

SCENES.append(S('ulf_3', 'ulf', {
    'start': N(t('Ulf has laid two sticks on the counter, side by side. One is as long as your arm and black with notches, the other is the length of a finger.',
                 'Ulf pôs duas varas no balcão, lado a lado. Uma tem o comprimento do seu braço e está preta de entalhes, a outra tem o tamanho de um dedo.'), [
        O(t('What am I looking at?', 'O que estou vendo?'), 'count'),
        O(t('Whatever it is, you have decided to show me.', 'Seja o que for, você decidiu me mostrar.'), 'count'),
        lock(t('[You saw the barrels] The long one is before Vesper.', '[Você viu os barris] A comprida é de antes de Vesper.'), 'choice', 'flag:ulf_sells_to_vesper',
             t('[The barrels] you never looked under the fish', '[Os barris] você nunca olhou debaixo do peixe')),
    ], speaker='narrator'),
    'count': N(t('Cubs dead in the last winter before I sold to Vesper: thirty-one. Cubs dead in the winter after: six. Now tell me what my honour weighs, I have a scale right here.',
                 'Filhotes mortos no último inverno antes de eu vender a Vesper: trinta e um. Filhotes mortos no inverno seguinte: seis. Agora me diga quanto pesa a minha honra, tenho uma balança bem aqui.'), [
        O(t('Less than twenty-five cubs.', 'Menos do que vinte e cinco filhotes.'), 'choice', do=['flag:ulf_sells_to_vesper', 'conscience:-1']),
        O(t('More than you think. They are arming the thing that hunts you.', 'Mais do que você pensa. Você está armando aquilo que caça vocês.'), 'choice', do=['flag:ulf_sells_to_vesper', 'conscience:+1']),
    ]),
    'choice': N(t('Brenna will ask you what you know, she asks everybody who has drunk with me. So decide now what you are going to know.',
                  'Brenna vai perguntar o que você sabe, ela pergunta a todo mundo que bebeu comigo. Então decida agora o que você vai saber.'), [
        O(t('I know nothing but fish.', 'Não sei nada além de peixe.'), 'kept', do=['flag:ulf_kept', 'conscience:-1', 'esteem:+6'], weight='major'),
        lock(t('Stop selling. I will buy the winter grain myself.', 'Pare de vender. Eu compro o grão do inverno.'), 'bought', 'item:minecraft:emerald*16',
             t('[16 emeralds] a winter costs more than you carry', '[16 esmeraldas] um inverno custa mais do que você carrega'), do=['take:minecraft:emerald*16', 'flag:ulf_bought_out', 'conscience:-2', 'esteem:+10'], weight='major'),
        O(t('I want a tenth.', 'Quero um décimo.'), 'cut', do=['flag:ulf_cut', 'give:minecraft:emerald*6', 'conscience:+2', 'esteem:-6'], weight='major'),
        O(t('She will hear it from me tonight.', 'Ela vai ouvir de mim esta noite.'), 'told', weight='defining',
          do=['flag:ulf_exposed', 'conscience:+1', 'rumour:frost_tally_vesper', 'esteem:+2'],
          confirm=t('Exposing Ulf ends the trade that feeds the cubs, and winter is coming. This cannot be undone.', 'Entregar Ulf acaba com o comércio que alimenta os filhotes, e o inverno está chegando. Isso não pode ser desfeito.')),
    ]),
    'kept': N(t('He sweeps both sticks into a drawer and for a while can find nothing to count. You will eat free in this house, he says eventually, within reason, define reason.',
                'Ele varre as duas varas para dentro de uma gaveta e por um tempo não encontra nada para contar. Você come de graça nesta casa, diz por fim, dentro do razoável, defina razoável.'), end=True),
    'bought': N(t('Sixteen green stones for one January. He cuts a new stick, a clean one, and writes your name down the side of it before the first notch.',
                  'Dezesseis pedras verdes por um janeiro. Ele corta uma vara nova, limpa, e escreve o seu nome na lateral antes do primeiro entalhe.'), end=True),
    'cut': N(t('A tenth. That is half a cub, by my arithmetic, and I will think of you every time I carve the other half.',
               'Um décimo. É meio filhote, pelas minhas contas, e vou pensar em você toda vez que entalhar a outra metade.'), end=True),
    'told': N(t('Right. He puts on his coat slowly, button by button, counting them. I would have told her myself, one of these years, when the number got big enough to hide behind.',
                'Certo. Ele veste o casaco devagar, botão por botão, contando. Eu ia contar a ela eu mesmo, um ano desses, quando o número ficasse grande o bastante para eu me esconder atrás dele.'), end=True),
}, tags=A + ['arc:3', 'needs:flag:seen_ulf_2']))

SCENES.append(S('ulf_4a', 'ulf', {
    'start': N(t('Brenna took his sticks. Ulf walks the border now and counts the bodies the snow gives back, because a man who counts has to be given something.',
                 'Brenna tirou as varas dele. Ulf agora anda pela fronteira e conta os corpos que a neve devolve, porque a um homem que conta é preciso dar alguma coisa.'), [
        O(t('How many this winter?', 'Quantos neste inverno?'), 'count'),
        lock(t('Take this bread. Take it to the Longhouse.', 'Leve este pão. Leve à Casa Comprida.'), 'bread', 'item:minecraft:bread*6',
             t('[6 bread] your pack is as empty as his', '[6 pães] a sua mochila está tão vazia quanto a dele'), do=['take:minecraft:bread*6', 'conscience:-1', 'esteem:+6'], weight='major'),
        O(t('It was the Law, Ulf.', 'Era a Lei, Ulf.'), 'law'),
    ], speaker='narrator'),
    'count': N(t('Seventeen, and it is not yet the dark month. I used to count the living. Now they give me the dead, so that I stay useful.',
                 'Dezessete, e ainda nem chegou o mês escuro. Antes eu contava os vivos. Agora me dão os mortos, para eu continuar sendo útil.'), [
        O(t('Let me hunt for the Longhouse.', 'Deixe-me caçar para a Casa Comprida.'), 'hunt', do=['quest.start:supply', 'esteem:+4'], weight='major'),
        O(t('I am sorry.', 'Sinto muito.'), 'sorry', do=['conscience:-1']),
    ]),
    'bread': N(t('Six loaves. He does not thank you; he breaks each one in three, moving his lips. Eighteen, he says, eighteen is a number I can live with today.',
                 'Seis pães. Ele não agradece; parte cada um em três, mexendo os lábios. Dezoito, ele diz, dezoito é um número com que eu consigo viver hoje.'), end=True),
    'law': N(t('It was. A very good Law. It has never once been hungry.',
               'Era. Uma ótima Lei. Nunca, nem uma vez, sentiu fome.'), end=True),
    'hunt': N(t('Bring it unskinned and let me weigh it. I should like, once more before I die, to write down a number that goes up.',
                'Traga com pele e me deixe pesar. Eu queria, mais uma vez antes de morrer, anotar um número que sobe.'), end=True),
    'sorry': N(t('Everybody is. I have started a stick for it.',
                 'Todo mundo sente. Comecei uma vara só para isso.'), end=True),
}, tags=A + ['arc:4a', 'needs:flag:seen_ulf_3', 'needs:flag:ulf_exposed']))

SCENES.append(S('ulf_4b', 'ulf', {
    'start': N(t('The third stick has outgrown the counter and Ulf has propped it against the wall like a spear. There is a smaller one beside it with your mark cut into the top.',
                 'A terceira vara não cabe mais no balcão e Ulf a encostou na parede como uma lança. Ao lado há uma menor, com a sua marca entalhada no alto.'), [
        O(t('What does mine count?', 'O que a minha conta?'), 'mine'),
        lock(t('[You bought the winter] Is it still clean?', '[Você comprou o inverno] Ela continua limpa?'), 'clean', 'flag:ulf_bought_out',
             t('[The winter grain] you did not buy that January', '[O grão do inverno] não foi você quem comprou aquele janeiro')),
        lock(t('[Hunter] Who in Vesper takes delivery? I would like a name.', '[Caçador] Quem em Vesper recebe a carga? Quero um nome.'), 'name', 'pact:hunter',
             t('[Hunter] he would sell you fish and nothing else', '[Caçador] para você ele venderia peixe e mais nada'), do=['rumour:frost_tally_vesper', 'conscience:+1', 'esteem:-5'], weight='major'),
        O(t('I am only here to buy.', 'Só vim comprar.'), 'end', do=['trade']),
    ], speaker='narrator'),
    'mine': N(t('Times you could have made my life shorter and did not. It is slow work. I am hoping it becomes tedious.',
                'As vezes em que você podia ter encurtado a minha vida e não encurtou. É um trabalho lento. Tenho esperança de que fique monótono.'), [
        O(t('Cut another notch.', 'Faça mais um entalhe.'), 'gift', do=['give:noctis:moonsteel*4', 'esteem:+3'], weight='major'),
        O(t('Do not mistake patience for friendship.', 'Não confunda paciência com amizade.'), 'cold', do=['conscience:+1']),
    ]),
    'clean': N(t('Three cubs in it since midwinter, all living, one of them a biter. The one that bites I have named after you, and his mother has asked me to stop.',
                 'Três filhotes nela desde o solstício, todos vivos, um deles morde. Ao que morde dei o seu nome, e a mãe dele me pediu para parar.'), end=True),
    'name': N(t('He writes a name on a shaving, lets you read it and drops it into the stove. If Brenna asks, you guessed. If Vesper asks, I died last week.',
                'Ele escreve um nome numa lasca, deixa você ler e joga no fogão. Se Brenna perguntar, você adivinhou. Se Vesper perguntar, eu morri semana passada.'), end=True),
    'gift': N(t('Four ingots that fell off a sledge, in a metaphysical sense. Spend them on something that keeps you alive, I hate restarting a stick.',
                'Quatro lingotes que caíram de um trenó, num sentido metafísico. Gaste em alguma coisa que mantenha você vivo, odeio recomeçar uma vara.'), end=True),
    'cold': N(t('Never. Friendship I charge for.',
                'Jamais. Amizade eu cobro à parte.'), end=True),
}, tags=A + ['arc:4b', 'needs:flag:seen_ulf_3', 'needs:!flag:ulf_exposed']))
