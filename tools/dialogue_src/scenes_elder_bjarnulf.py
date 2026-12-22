"""Jarl Bjarnulf, the fourth elder: a mad noble bear-king chained under his own mead hall."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'bjarnulf': ('Jarl Bjarnulf, the Elder under the Hall', 'bjorn', 'a king in one breath and a bear in the next; chained beneath the mead hall where his people still drink his health')}
FLAGS = {
    'compact_bjorn_bond1': 'engine: the player raised an empty horn to the Jarl as the hall does overhead (Bond 1 of the Compact with the Bjorn)',
    'compact_bjorn_bond2': 'engine: the player sat out a night with the Jarl and the bear (Bond 2)',
    'compact_bjorn_bond3': 'engine: the player named the toast the Jarl asked for and was given his Tessera (Bond 3)',
    'bjarnulf_spared_speech': 'the player talked with Bjarnulf as with a king and heard him to the end of his one lucid speech',
    'bjarnulf_word_for_son': 'Bjarnulf gave the player a message to carry up to Ragnvald in the hall',
    'bjarnulf_mocked': 'the player baited or mocked the chained Jarl',
    'bjarnulf_asked_axe': 'before the fight the player promised Bjarnulf that he would die holding his axe',
    'bjarnulf_axe_given': 'after the fight the player closed Bjarnulf\'s hand on his axe',
    'bjarnulf_chain_kept': 'after the fight the player kept Bjarnulf\'s chain as a trophy',
}
RIPPLES = {}
RUMOURS = {
    'bjarnulf_chained': ('Something under the Bjornheim hall drinks along when the cups go up, and it is chained.', 'Alguma coisa debaixo do salão de Bjornheim bebe junto quando erguem os copos, e está acorrentada.'),
    'mead_sleep': ('They slept a whole night through in Bjornheim, the first in years: nothing roared under the floor.', 'Dormiram uma noite inteira em Bjornheim, a primeira em anos: nada rugiu debaixo do assoalho.'),
    'player_cruel': ('There is one for whom killing is not enough; they break what is left afterwards.', 'Há alguém a quem matar não basta; depois ainda quebra o que sobrou.'),
}

SCENES.append(S('bjarnulf_audience', 'bjarnulf', {
    'start': N(t("A guest! Somebody bring the guest a horn, somebody bring the guest a bench, somebody... there is nobody, is there. Come into what light there is and tell me whether I have hands or paws tonight, for I have lost the trick of checking.",
                 "Uma visita! Que tragam um corno para a visita, que tragam um banco para a visita, que alguém... não há ninguém, há? Venha para a luz que houver e me diga se hoje eu tenho mãos ou patas, porque perdi o jeito de conferir."), [
        O(t("Hands, lord.", "Mãos, senhor."), 'hands', do=['conscience:-1']),
        O(t("Paws. You are chained like a dancing bear.", "Patas. Está acorrentado feito urso de feira."), 'paws', do=['flag:bjarnulf_mocked']),
        O(t("Jarl. I am of your hall.", "Jarl. Sou do seu salão."), 'kin', if_=['line:bjorn'], show=True,
          why=t("[Bjornheim] he knows only the smell of his own", "[Bjornheim] ele só reconhece o cheiro dos seus")),
        O(t("Your son still rules in your name.", "O seu filho ainda governa em seu nome."), 'son', if_=['flag:bjarnulf_is_his_father'], show=True,
          why=t("[Knows the secret] nobody has told you who he is", "[Sabe o segredo] ninguém lhe contou quem ele é")),
    ]),
    'hands': N(t("Hands! Then it is a good night, a king's night, and I can tell you things in order. Listen quickly, for I have perhaps a horn's length of sense in me and it is already half drunk.",
                 "Mãos! Então é uma noite boa, noite de rei, e posso lhe contar as coisas em ordem. Escute depressa, que eu devo ter um corno de juízo e ele já está pela metade."), [
        O(t("Who chained you?", "Quem o acorrentou?"), 'chain'),
        O(t("What is it, the thing that takes you?", "O que é essa coisa que o toma?"), 'bear'),
        O(t("What do they do up there, over your head?", "O que eles fazem lá em cima, sobre a sua cabeça?"), 'hall'),
    ]),
    'paws': N(t("Paws. Yes. It is honest of you, and honest men taste of iron. Sing for me, little iron man, or run, or do both, I should love to see both.",
                "Patas. É. Você fala a verdade, e quem fala a verdade tem gosto de ferro. Cante para mim, coisinha de ferro, ou corra, ou faça os dois, eu adoraria ver os dois."), [
        O(t("Forgive me, Jarl. Come back and speak.", "Perdoe, Jarl. Volte e fale."), 'hands'),
        O(t("[Honeyed Mead] Drink first, lord.", "[Hidromel de Mel] Beba primeiro, senhor."), 'mead', if_=['art:honeyed_mead'], show=True,
          why=t("[Honeyed Mead] you need the art", "[Hidromel de Mel] você precisa da arte")),
        O(t("[Back away up the stair.]", "[Recuar escada acima.]"), 'flight'),
    ]),
    'kin': N(t("Ah, you smell of smoke and wet shields, you are one of my noisy children. Then you know the song of me: forty ships, the winter bridge, the giant at Hrafn whom I killed by being too drunk to notice he had killed me first. All true except the number of ships, which was nine.",
               "Ah, você cheira a fumaça e a escudo molhado, é um dos meus filhos barulhentos. Então conhece a minha canção: quarenta navios, a ponte de inverno, o gigante de Hrafn que eu matei por estar bêbado demais para notar que ele me matara antes. Tudo verdade, menos o número de navios, que era nove."), [
        O(t("The song does not say why you are down here.", "A canção não diz por que o senhor está aqui embaixo."), 'chain'),
        O(t("Teach me one verse that is not in it.", "Ensine-me um verso que não está nela."), 'lesson', if_=['esteem>=25'], show=True,
          why=t("[Esteem 25] he sings only for proven shield kin", "[Estima 25] ele só canta para irmãos de escudo provados")),
        O(t("What does it feel like, the bear?", "Como é, o urso?"), 'bear'),
    ]),
    'lesson': N(t("This one is not for singing, it is for breathing into a horn when the line is about to break. Three notes down and one up, and the last one is a lie, you play it as though help were coming. Men will stand a whole morning for that note.",
                  "Este não é de cantar, é de soprar num corno quando a linha vai romper. Três notas descendo e uma subindo, e a última é mentira, você toca como se o socorro viesse vindo. Há homens que ficam de pé uma manhã inteira por essa nota."), [
        O(t("[Learn the four notes.]", "[Aprender as quatro notas.]"), 'end', do=['teach:war_horn', 'esteem:bjorn:+4']),
        O(t("Did help ever come?", "O socorro alguma vez veio?"), 'speech'),
    ]),
    'bear': N(t("It is warm. That is what the songs leave out. When the bear comes there is no grief in the house of the skull, no debts, no dead wife, only the next smell and the one after, and every year it is a little harder to want my own name back. You who carry a beast, or a thirst, or a holy fire: do not ever let it be kinder to you than your life is.",
                "É quente. É isso que as canções não contam. Quando o urso vem não há luto na casa do crânio, nem dívida, nem mulher morta, só o próximo cheiro e o seguinte, e cada ano fica um pouco mais difícil querer o meu nome de volta. Você que carrega uma fera, ou uma sede, ou um fogo santo: nunca deixe que ele seja mais gentil com você do que a sua vida é."), [
        O(t("Say the rest of it. I am listening.", "Diga o resto. Estou ouvindo."), 'speech'),
        O(t("Then let me end it for you now.", "Então deixe que eu acabe com isso agora."), 'notyet'),
        O(t("Then I will sit the night out here with you, bear and all.", "Então passo a noite aqui com o senhor, urso e tudo."), 'sit', if_=['flag:compact_bjorn_bond1'], show=True,
          why=t("[Bond] raise the empty horn first", "[Laço] erga primeiro o corno vazio")),
    ]),
    'sit': N(t("All night. Nobody has sat the whole of one since my wife. When the bear comes he will go through you like a draught through a screen, and you will still be there at dawn, with your hands where I can see them. That is the toast I have been trying to ask for. Ask me what it is.",
               "A noite toda. Ninguém aguentou uma inteira desde a minha mulher. Quando o urso vier ele vai passar por você como vento por biombo, e você ainda estará aqui de manhã, com as mãos onde eu possa vê-las. É esse o brinde que tento pedir há tanto tempo. Pergunte qual é."), [
        O(t("[Sit the night out.]", "[Passar a noite.]"), 'dawn', do=['bond:bjorn:2', 'esteem:bjorn:+6']),
        O(t("Not tonight, Jarl.", "Hoje não, Jarl."), 'end'),
    ]),
    'dawn': N(t("There. Dawn, and a man at the foot of the stair with his hands where I can see them. Ask me the thing, then, now that there is light in it. I will tell you what a Jarl in a chain is owed.",
                "Pronto. Amanhecer, e um homem ao pé da escada com as mãos onde eu as vejo. Pergunte, então, agora que há luz nisso. Digo o que se deve a um Jarl acorrentado."), [
        O(t("What is a Jarl in a chain owed?", "O que se deve a um Jarl acorrentado?"), 'owed', do=['flag:bjarnulf_owed_asked']),
    ]),
    'owed': N(t("Ask it as a toast, with the horn up. I will not give the answer to anybody who forgets the horn.",
                "Pergunte como brinde, com o corno erguido. Não dou a resposta a quem esquece o corno."), [
        O(t("To the king in his chain: that somebody stands when the first cup rises.", "Ao rei acorrentado: que alguém se levante quando o primeiro copo subir."), 'gift', do=['bond:bjorn:3', 'tessera:bjorn:given'], weight='major'),
        O(t("To the king: a quick end.", "Ao rei: um fim rápido."), 'wrong', do=['esteem:bjorn:-5']),
        O(t("To the bear: a better cage.", "Ao urso: uma jaula melhor."), 'wrong', do=['esteem:bjorn:-8']),
    ]),
    'gift': N(t("Somebody stands. Yes. Four hundred do, every night, and not one of them has ever known why; you have just told the only man who did. The glass is in the dish under my bench. Take it up to the Hall, and let the one thing be true that was done at my board.",
                "Alguém se levanta. Sim. Quatrocentos o fazem toda noite, e nenhum jamais soube por quê; você acaba de contar justamente a quem sabia. O vidro está no prato debaixo do meu banco. Leve ao Salão, e que ao menos uma coisa feita à minha mesa seja verdade."), [
        O(t("Take the Tessera.", "Pegar a Tessera."), 'end', do=['heir']),
    ]),
    'wrong': N(t("No. Think about the horn, and who stands for it. Come back when you have remembered.",
                 "Não. Pense no corno, e em quem se levanta por ele. Volte quando tiver lembrado."), end=True),
    'chain': N(t("I did. I had them forge it while I could still count the links, and I walked down these steps on my feet and put my own leg in it, after I came to myself one morning at a long table with my wife's braid in my teeth. A king is allowed one good law. That was mine.",
                 "Eu. Mandei forjar enquanto ainda sabia contar os elos, desci estes degraus com os meus pés e pus a minha própria perna nela, depois que voltei a mim certa manhã, numa mesa comprida, com a trança da minha mulher entre os dentes. A um rei se permite uma lei boa. Essa foi a minha."), [
        O(t("It was a good law, Jarl.", "Foi uma boa lei, Jarl."), 'speech', do=['esteem:bjorn:+4']),
        O(t("I could strike it off you.", "Eu poderia arrancá-la."), 'loose'),
    ]),
    'loose': N(t("And go up those stairs to four hundred people at supper? Look at me while you offer that. Look longer.",
                 "E subir essa escada até quatrocentas pessoas jantando? Olhe para mim enquanto oferece isso. Olhe mais."), [
        O(t("I withdraw it.", "Retiro o que disse."), 'speech'),
        O(t("[Put your hand on the pin of the chain.]", "[Pôr a mão no pino da corrente.]"), 'flight', do=['flag:bjarnulf_mocked', 'conscience:+2', 'esteem:bjorn:-12', 'rumour:bjarnulf_chained']),
    ]),
    'hall': N(t("They drink to me. Every night the first cup goes up and I hear the benches scrape, four hundred people standing for a man they are told is at prayer, and I stand too, down here, as far as the chain allows. It is the best part of the day.",
                "Bebem à minha saúde. Toda noite sobe o primeiro copo e eu ouço os bancos arrastando, quatrocentas pessoas de pé por um homem que lhes dizem estar em oração, e eu fico de pé também, aqui embaixo, até onde a corrente deixa. É a melhor parte do dia."), [
        O(t("And the worst?", "E a pior?"), 'bear'),
        O(t("Is there anything you would have them told?", "Há algo que o senhor queira que lhes digam?"), 'speech'),
        O(t("[Raise an empty horn to him.]", "[Erguer um corno vazio para ele.]"), 'horn', do=['bond:bjorn:1', 'esteem:bjorn:+5']),
    ]),
    'horn': N(t("An empty one. Yes, that is the right horn; the full one is for the dead, and they have had enough. Sit, then. I will not say your name, I will say what you are: the one who drank with the king when it was not a feast.",
                "Um vazio. Isso, esse é o corno certo; o cheio é dos mortos, e eles já tiveram o bastante. Sente, então. Não direi o seu nome, direi o que você é: aquele que bebeu com o rei quando não era festa."), [
        O(t("And the worst of it?", "E o pior?"), 'bear'),
        O(t("Thank you, Jarl.", "Agradeço, Jarl."), 'end'),
    ]),
    'son': N(t("Ragnvald. Does he still slap the table when he lies? He had that from me, I used to do it so hard the lies could not be heard.",
               "Ragnvald. Ele ainda bate na mesa quando mente? Puxou a mim, eu batia tão forte que não se ouvia a mentira."), [
        O(t("He does, and he does it well.", "Bate, e bate bem."), 'speech', do=['conscience:-1']),
        O(t("He tells them you are dead to reason.", "Ele diz a todos que o senhor está morto para a razão."), 'paws'),
    ]),
    'mead': N(t("The head goes into the horn and stays there a long time. When it comes up the eyes are brown again, and there is foam in a beard that was fur. Oh, that is the meadow honey. I had forgotten there was a summer.",
                "A cabeça entra no corno e demora lá dentro. Quando sai, os olhos são castanhos de novo, e há espuma numa barba que era pelo. Ah, isso é mel do campo. Eu tinha esquecido que existia verão."), [
        O(t("Speak while it holds, lord.", "Fale enquanto dura, senhor."), 'speech', do=['esteem:bjorn:+6']),
    ], speaker='narrator'),
    'notyet': N(t("Not like this, not with me sitting. Make a proper war of it some night when I am all teeth and cannot be ashamed, and let them hear it upstairs.",
                  "Assim não, não comigo sentado. Faça disso uma guerra direita, numa noite em que eu for só dentes e não puder ter vergonha, e que ouçam lá em cima."), [
        O(t("I will come with steel.", "Virei com aço."), 'end', do=['esteem:bjorn:+2']),
        O(t("First say what you want remembered.", "Antes diga o que quer que seja lembrado."), 'speech'),
    ]),
    'speech': N(t("Then hear a king to the end. No help ever came, at Hrafn or anywhere, and we stood regardless, and that is the whole of the law of my people; everything else is drinking. Tell the boy the chain was my idea, so that he need never lie awake thinking it was his. Tell him his mother laughed like a gate in the wind, I am the last who knows it and by spring I will not be.",
                  "Então ouça um rei até o fim. Socorro nunca veio, nem em Hrafn nem em parte alguma, e ficamos de pé assim mesmo, e essa é a lei inteira do meu povo; o resto é bebida. Diga ao menino que a corrente foi ideia minha, para que nunca perca o sono achando que foi dele. Diga que a mãe dele ria feito portão ao vento, sou o último que sabe disso e na primavera já não serei."), [
        O(t("[Hear him to the end, and give your word.]", "[Ouvir até o fim, e dar a sua palavra.]"), 'end', weight='defining',
          do=['flag:bjarnulf_spared_speech', 'flag:bjarnulf_word_for_son', 'esteem:bjorn:+15', 'give:minecraft:honeycomb*12', 'conscience:-1'],
          confirm=t("You will be the keeper of a dying king's last sane words, and Bjornheim will hold you to them. This cannot be undone.",
                    "Você será o guardião das últimas palavras lúcidas de um rei, e Bjornheim vai cobrá-las de você. Isso não pode ser desfeito.")),
        O(t("Carry your own words, old bear.", "Leve você mesmo o seu recado, urso velho."), 'flight', do=['flag:bjarnulf_mocked', 'conscience:+1']),
    ]),
    'flight': N(t("The voice loses its words halfway up the stair and keeps going without them. Behind you every link of the chain comes taut at once, and overhead, in the hall, somebody strikes up a drinking song much louder than is needed.",
                  "A voz perde as palavras no meio da escada e continua sem elas. Atrás de você todos os elos da corrente se esticam de uma vez, e lá em cima, no salão, alguém puxa uma canção de bebedeira bem mais alto do que seria preciso."), end=True, speaker='narrator'),
}, tags=['char:bjarnulf', 'faction:bjorn', 'arc:1', 'kind:elder', 'lore', 'trigger:talk', 'wired:seat']))

SCENES.append(S('bjarnulf_pre', 'bjarnulf', {
    'start': N(t("Who walks in my house with their weapon out? Good. Good, it is so long since anybody was rude.",
                 "Quem anda na minha casa de arma na mão? Bom. Bom, faz tanto tempo que ninguém é mal-educado."), [
        O(t("You will die with your axe in your hand. I swear it.", "O senhor vai morrer de machado na mão. Eu juro."), 'axe', do=['flag:bjarnulf_asked_axe', 'conscience:-1', 'esteem:bjorn:+4'], weight='major'),
        O(t("I carry your words, Jarl. I have come for the rest.", "Levo as suas palavras, Jarl. Vim buscar o resto."), 'word', if_=['flag:bjarnulf_spared_speech'], show=True,
          why=t("[Heard him out] you never heard his last speech", "[Ouviu até o fim] você nunca ouviu a última fala dele")),
        O(t("[Shield Wall] Come and break on me, then.", "[Muralha de Escudos] Então venha se quebrar em mim."), 'wall', if_=['art:shield_wall'], show=True,
          why=t("[Shield Wall] you need the art", "[Muralha de Escudos] você precisa da arte")),
        O(t("Down, bear.", "Deita, urso."), 'down', do=['flag:bjarnulf_mocked', 'conscience:+1', 'grudge:+3']),
    ]),
    'axe': N(t("In my hand. You know the one thing to say. Then hurry, hurry, while there is a hand.",
               "Na mão. Você sabe a única coisa que se diz. Então depressa, depressa, enquanto há mão."), end=True),
    'word': N(t("Then I have nothing left in me worth keeping safe. What a relief that is. Raise your guard, child, this is going to be magnificent.",
                "Então não sobrou em mim nada que valha a pena proteger. Que alívio. Levante a guarda, criança, isto vai ser magnífico."), end=True),
    'wall': N(t("Ha! Somebody taught you properly. Who holds the man on your left, little wall?",
                "Ha! Alguém o ensinou direito. E quem segura o homem à sua esquerda, murinho?"), [
        O(t("Nobody. I came alone.", "Ninguém. Vim sem companhia."), 'around'),
        O(t("You do, lord. One last time.", "O senhor. Uma última vez."), 'axe', do=['flag:bjarnulf_asked_axe', 'conscience:-1']),
    ]),
    'around': N(t("Then it is not a wall, it is a door, and I shall go around it.",
                  "Então não é muralha, é porta, e eu vou dar a volta."), end=True),
    'down': N(t("For a moment the man looks out of the face, and he is embarrassed for you. Then there is only the bear.",
                "Por um instante o homem olha de dentro da cara, e sente vergonha por você. Depois só há o urso."), end=True, speaker='narrator'),
}, tags=['faction:bjorn', 'boss:bjarnulf', 'phase:pre', 'kind:boss', 'trigger:boss_pre', 'wired:seat']))

SCENES.append(S('bjarnulf_post', 'bjarnulf', {
    'start': N(t("Death does for him what nothing else could: the fur goes back. What lies across the straw is a very big old man with a grey plait and one iron cuff on his ankle, and his fingers are searching the floor for something.",
                 "A morte faz por ele o que nada mais fez: o pelo recua. O que está estirado na palha é um velho enorme, de trança grisalha e uma argola de ferro no tornozelo, e os dedos dele procuram alguma coisa no chão."), [
        O(t("[Bring his axe and close his hand on it.]", "[Trazer o machado e fechar a mão dele no cabo.]"), 'axe', do=['flag:bjarnulf_axe_given', 'conscience:-1', 'esteem:bjorn:+12', 'rumour:mead_sleep'], weight='major'),
        O(t("I swore you this.", "Eu lhe jurei isto."), 'sworn', if_=['flag:bjarnulf_asked_axe'], show=True,
          why=t("[Oath] you swore him nothing before the fight", "[Juramento] você não lhe jurou nada antes da luta")),
        O(t("[Strike off the chain and keep it.]", "[Arrancar a corrente e ficar com ela.]"), 'chain', do=['flag:bjarnulf_chain_kept', 'conscience:+2', 'esteem:bjorn:-20', 'give:minecraft:iron_ingot*16', 'rumour:player_cruel'], weight='major'),
        O(t("[Call the hall down to see him.]", "[Chamar o salão para descer e vê-lo.]"), 'hall'),
    ], speaker='narrator'),
    'axe': N(t("The fingers close. He breathes out once, at great length, like a man setting down something he has carried up a hill, and overhead the drinking stops bench by bench until the whole hall is listening to nothing.",
               "Os dedos se fecham. Ele solta o ar uma vez, comprido, feito quem pousa uma coisa que carregou morro acima, e lá em cima a bebedeira cala banco por banco, até o salão inteiro estar escutando o nada."), end=True, speaker='narrator'),
    'sworn': N(t("You did. Somebody keeps their word in my house. Put it on the stone: he was a bad bear and a fair king, and give them the ships as forty.",
                 "Jurou. Há quem cumpra a palavra na minha casa. Ponha na pedra: foi mau urso e rei justo, e diga a eles que os navios eram quarenta."), [
        O(t("Forty ships, lord.", "Quarenta navios, senhor."), 'end', do=['flag:bjarnulf_axe_given', 'quest.start:funeral', 'give:noctis:elder_heart*1', 'esteem:bjorn:+15', 'rumour:mead_sleep']),
        O(t("Nine. I will tell them nine, and that it was enough.", "Nove. Vou dizer a eles que eram nove, e que bastaram."), 'end', do=['flag:bjarnulf_axe_given', 'conscience:-1', 'give:noctis:elder_heart*1', 'give:noctis:rune_aegis*2', 'rumour:mead_sleep']),
    ]),
    'chain': N(t("The pin is stiff. He put it in himself, and drove it far. When it finally comes loose you notice that the inside of every link has been worn bright by twenty years of walking to the end of it at the hour of the first cup.",
                 "O pino está duro. Foi ele mesmo que o pôs, e bateu fundo. Quando enfim cede, você repara que cada elo está polido por dentro, de vinte anos andando até o fim dela na hora do primeiro copo."), end=True, speaker='narrator'),
    'hall': N(t("They come down with torches, expecting a monster, and it is worse for them: they know him. An old woman says his name, then a smith, then all of them, and somebody asks you how long he has been down here.",
                "Descem com tochas, esperando um monstro, e é pior: eles o conhecem. Uma velha diz o nome dele, depois um ferreiro, depois todos, e alguém pergunta a você há quanto tempo ele estava aqui embaixo."), [
        O(t("Since he chose to be, to keep you safe.", "Desde que ele escolheu ficar, para protegê-los."), 'end', do=['esteem:bjorn:+18', 'quest.start:funeral', 'conscience:-1'], weight='major'),
        O(t("Ask your Jarl. He has always known.", "Perguntem ao seu Jarl. Ele sempre soube."), 'end', do=['esteem:bjorn:-10', 'quest.start:succession', 'conscience:+1'], weight='major'),
    ], speaker='narrator'),
}, tags=['faction:bjorn', 'boss:bjarnulf', 'phase:post', 'kind:boss', 'needs:flag:boss_bjarnulf_slain', 'trigger:boss_post']))
