"""The Law of the Hunt, part one: the first change, Sigrun's rules, the moot, the hunt of the guest and its three judgements."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []

CAST = {
    'sigrun': ('Sigrun Redmaw, mentor', 'frostfang', 'rough, very funny, lost a litter of four to silver; teaches by insult and feeds you by hand'),
    'fenrik': ('Fenrik, cub', 'frostfang', 'ten winters old, asks everything, hears everything, desperate to be considered dangerous'),
    'hrodulf': ('Hrodulf, keeper of the Law', 'frostfang', 'old, slow, says little and only once; the moot waits for his breathing'),
    'ulfgar': ('Ulfgar Frostjaw', 'frostfang', 'the best hunter in the pack and the loudest; wants the old war with the Houses back and has a reason'),
    'maelis': ('Maelis Dusk, Vesper emissary', 'vesper', 'clever, frightened, funny under pressure; asks guest-right of wolves and is lying about at least one thing'),
}
FLAGS = {
    'wolf_changed': 'The player has survived their first change with the pack.',
    'chw_ran_first': 'On the first change the player ran until they dropped.',
    'chw_held_first': 'On the first change the player had themselves chained and held on.',
    'chw_blamed_self': 'The player took the blame for the ewe Fenrik killed.',
    'chw_fenrik_faced': 'The player made Fenrik face the farmer whose ewe he killed.',
    'chw_farmer_paid': 'The player paid the farmer for the ewe and said nothing of wolves.',
    'chw_spoke_war': 'At the moot the player spoke with Ulfgar against the Vesper guest.',
    'chw_spoke_guest': 'At the moot the player spoke for Maelis Dusk and her guest-right.',
    'chw_smelled_doubt': 'At the moot the player smelled pine tar on the dead cub and knows the evidence was dressed.',
    'chw_hunted': 'The player hunted the guest Maelis Dusk down and killed her.',
    'chw_warned': 'The player warned Maelis Dusk and broke the hunt so that she could live.',
    'chw_took_place': 'The player wore Maelis Dusk\'s coat and was hunted in her place.',
    'chw_maelis_letter': 'Maelis Dusk has written from safety (set days later by a ripple).',
    'chw_judged': 'Hrodulf has judged what the player did on the night of the hunt.',
    'chw_bore_scar': 'The player accepted the Law\'s scar as the price of what they did.',
    'chw_defied_law': 'The player told the moot that the Law was wrong.',
}
RIPPLES = {}
RUMOURS = {
    'chw_carried_death': ('They say a young wolf asked to be marked for a kill the Law had already forgiven.',
                          'Dizem que um lobo novo pediu para ser marcado por uma morte que a Lei já tinha perdoado.'),
}

# ------------------------------------------------------------------ 1. the first change
SCENES.append(S('chw_1', 'sigrun', {
    'start': N(t("Moon's up in an hour, so here is the good news: your spine will stop hurting by morning. The bad news is everything between now and morning, puppy.",
                 "A lua sobe daqui a uma hora, então a boa notícia: a sua coluna para de doer até de manhã. A má notícia é tudo que fica entre agora e de manhã, filhote."), [
        O(t("Chain me. I do not trust what I will do.", "Me acorrente. Não confio no que vou fazer."), 'chain', do=['flag:chw_held_first', 'conscience:-1']),
        O(t("Open the door. I want to run.", "Abra a porta. Eu quero correr."), 'run', do=['flag:chw_ran_first', 'conscience:+1']),
        O(t("Did it hurt you, the first time?", "Doeu em você, da primeira vez?"), 'first'),
        O(t("[Moonwell] I will take the moon in slowly, through water.", "[Poço Lunar] Vou receber a lua aos poucos, pela água."), 'water',
          if_=['art:moonwell'], show=True, why=t("[Moonwell] you have not learned it", "[Poço Lunar] você ainda não aprendeu")),
    ]),
    'first': N(t("I bit through a cast iron skillet and proposed marriage to a birch tree. We are still very happy, the tree and I, we never argue.",
                 "Atravessei uma frigideira de ferro com os dentes e pedi uma bétula em casamento. Continuamos muito felizes, a árvore e eu, nunca brigamos."), [
        O(t("Then chain me, before I meet a tree.", "Então me acorrente, antes que eu conheça uma árvore."), 'chain', do=['flag:chw_held_first']),
        O(t("Then I will run until I am too tired to propose.", "Então vou correr até ficar sem fôlego para pedir alguém."), 'run', do=['flag:chw_ran_first']),
    ]),
    'chain': N(t("Somewhere past midnight your jaw comes apart and builds itself again longer, and the chain sings. Through all of it there is a weight against your flank that does not move away: she has lain down beside you in the straw.",
                 "Em algum ponto depois da meia-noite o seu queixo se desfaz e se refaz mais comprido, e a corrente canta. Durante tudo isso há um peso contra o seu flanco que não se afasta: ela se deitou ao seu lado na palha."), [
        O(t("Stop pulling. Breathe when she breathes.", "Parar de puxar. Respirar quando ela respira."), 'dawn', do=['esteem:+3']),
        O(t("Pull until something gives.", "Puxar até alguma coisa ceder."), 'broke', do=['conscience:+1']),
    ], speaker='narrator'),
    'run': N(t("Snow, then ice, then a smell so loud it has colour: a hind with a bad leg, four hundred paces downwind. Behind you somebody large is running too, far enough back to let you choose and close enough to stop you.",
               "Neve, depois gelo, depois um cheiro tão alto que tem cor: uma corça de perna ruim, quatrocentos passos a sotavento. Atrás de você alguém grande também corre, longe o bastante para deixar você escolher e perto o bastante para deter você."), [
        O(t("Take the hind, cleanly.", "Pegar a corça, num golpe limpo."), 'dawn', do=['esteem:+2', 'give:minecraft:cooked_beef*3']),
        O(t("There are lights in the valley. Run at those.", "Há luzes no vale. Correr para elas."), 'broke', do=['conscience:+2']),
    ], speaker='narrator'),
    'water': N(t("You kneel at the trough and drink the moon out of it, and the change goes through you like a fever instead of an axe. Behind you Sigrun says a word that is not fit for birch trees.",
                 "Você se ajoelha no cocho e bebe a lua de dentro dele, e a mudança atravessa você como febre em vez de machado. Atrás, Sigrun diz uma palavra imprópria para bétulas."), [
        O(t("Was that not how it is done?", "Não é assim que se faz?"), 'dawn', do=['esteem:+4']),
    ], speaker='narrator'),
    'broke': N(t("No. She has you by the scruff before the thought is finished, all her weight on your neck until the wolf remembers there are bigger wolves. That was lesson one, she says into your ear, and you got it for free.",
                 "Não. Ela pega você pelo cangote antes de o pensamento terminar, o peso inteiro no seu pescoço até o lobo se lembrar de que existem lobos maiores. Essa foi a primeira lição, ela diz no seu ouvido, e saiu de graça."), [
        O(t("Lie still.", "Ficar quieto."), 'dawn'),
    ], speaker='narrator'),
    'dawn': N(t("There you are. Naked, ugly and alive, which is how all the best people arrive. Now, what do you remember?",
                "Aí está você. Pelado, feio e vivo, que é como chega toda a gente boa. Agora, do que você se lembra?"), [
        O(t("All of it.", "De tudo."), 'all', do=['flag:wolf_changed']),
        O(t("Somebody keeping me warm.", "De alguém me mantendo aquecido."), 'warm', do=['flag:wolf_changed', 'esteem:+2']),
    ]),
    'all': N(t("Good. The ones who forget are the ones we have to bury. Eat, sleep, and if a cub asks you whether it was glorious, lie to him beautifully.",
               "Bom. Os que esquecem são os que a gente tem de enterrar. Coma, durma e, se um filhote perguntar se foi glorioso, minta lindamente para ele."), end=True),
    'warm': N(t("Never happened. You hallucinated, it is very common, and if you repeat it at the moot I will eat you.",
                "Nunca aconteceu. Você delirou, é muito comum, e se repetir isso na assembleia eu como você."), end=True),
}, tags=['kind:chain', 'faction:frostfang', 'char:sigrun', 'arc:1', 'needs:pact:werewolf']))

# ------------------------------------------------------------------ 2. Sigrun's rules
SCENES.append(S('chw_2', 'sigrun', {
    'start': N(t("Three rules. Never eat what can say your name, never hunt what has sat at your fire, and whatever a cub breaks, the nearest grown wolf owns. That brings us to this sheep.",
                 "Três regras. Nunca coma o que sabe dizer o seu nome, nunca cace o que se sentou na sua fogueira e, o que um filhote quebrar, pertence ao lobo adulto mais próximo. O que nos traz a esta ovelha."), [
        O(t("What sheep?", "Que ovelha?"), 'sheep'),
        O(t("Who taught you the rules?", "Quem ensinou as regras a você?"), 'litter'),
    ]),
    'litter': N(t("Nobody, I made them out of mistakes. The second one has four names on it, very short names, they had not grown into long ones yet; ask me again when I am drunk and then do not.",
                  "Ninguém, fiz de erros. A segunda tem quatro nomes em cima, nomes bem curtos, eles ainda não tinham crescido até os compridos; me pergunte de novo quando eu estiver bêbada, e aí não pergunte."), [
        O(t("Sit beside her and say nothing.", "Sentar ao lado dela e não dizer nada."), 'sheep', do=['esteem:+4', 'conscience:-1']),
        O(t("Tell me about the sheep.", "Me fale da ovelha."), 'sheep'),
    ]),
    'sheep': N(t("It was me. I mean it was nobody, I mean it was a very old sheep and it looked at me first, and also it ran, which I think everybody will agree is provoking.",
                 "Fui eu. Quer dizer, não foi ninguém, quer dizer, era uma ovelha muito velha e ela olhou para mim primeiro, e além disso correu, o que acho que todo mundo concorda que é provocação."), [
        O(t("Then it was me, if anyone asks.", "Então fui eu, se alguém perguntar."), 'mine', do=['flag:chw_blamed_self', 'conscience:-1']),
        O(t("Then we go to the farmer and you tell him yourself.", "Então vamos ao fazendeiro e você mesmo conta a ele."), 'face', do=['flag:chw_fenrik_faced']),
        O(t("Twelve emeralds on his gatepost, and no story at all.", "Doze esmeraldas no mourão dele, e história nenhuma."), 'pay',
          if_=['item:minecraft:emerald*12'], show=True, why=t("[12 emeralds] you cannot cover a sheep", "[12 esmeraldas] você não paga uma ovelha"),
          do=['take:minecraft:emerald*12', 'flag:chw_farmer_paid']),
    ], speaker='fenrik'),
    'mine': N(t("Why would you do that? Nobody does that, I was going to blame a badger.",
                "Por que você faria isso? Ninguém faz isso, eu ia pôr a culpa num texugo."), [
        O(t("Because you are small and I am the nearest wolf.", "Porque você é pequeno e eu sou o lobo mais próximo."), 'mine_end', do=['esteem:+4']),
    ], speaker='fenrik'),
    'mine_end': N(t("A week mending that man's walls with your own two hands, and the cub carried stones beside you every day without being told. You will notice that I did not have to say a word, which nearly killed me.",
                    "Uma semana consertando os muros daquele homem com as próprias mãos, e o filhote carregou pedra ao seu lado todos os dias sem ninguém mandar. Repare que eu não precisei dizer uma palavra, o que quase me matou."), end=True),
    'face': N(t("The farmer is eighty and half blind. He hears the whole confession through, feels the boy's face with his thumbs and says: well, you've got teeth like your grandfather, he owed me a sheep as well.",
                "O fazendeiro tem oitenta anos e é meio cego. Ouve a confissão inteira, apalpa o rosto do menino com os polegares e diz: bom, você tem os dentes do seu avô, ele também me devia uma ovelha."), [
        O(t("Walk the cub home.", "Levar o filhote para casa."), 'face_end', do=['esteem:+2']),
    ], speaker='narrator'),
    'face_end': N(t("He has decided you are terrible and wants to be exactly like you. My condolences, there is no cure for that.",
                    "Ele decidiu que você é horrível e quer ser igualzinho a você. Meus pêsames, isso não tem cura."), end=True),
    'pay': N(t("Tidy, and it worked. This morning he came to ask me, very interested, how many emeralds for a goat, how many for a cow and whether there is a figure for a bishop.",
               "Arrumado, e funcionou. Hoje de manhã ele veio me perguntar, interessadíssimo, quantas esmeraldas por uma cabra, quantas por uma vaca e se existe tabela para bispo."), end=True),
}, tags=['kind:chain', 'faction:frostfang', 'char:sigrun', 'arc:2', 'needs:pact:werewolf', 'needs:flag:seen_chw_1']))

# ------------------------------------------------------------------ 3. the moot
SCENES.append(S('chw_3', 'ulfgar', {
    'start': N(t("Three nights ago a leech came to our fire and asked for guest-right. This morning we found Tove, seven winters old, dead in the alder wood with the leech's perfume in her fur; I ask the moot whether anyone here requires me to do sums.",
                 "Há três noites uma sanguessuga veio à nossa fogueira pedir direito de hóspede. Hoje de manhã achamos Tove, de sete invernos, morta no amieiral com o perfume da sanguessuga no pelo; pergunto à assembleia se alguém aqui precisa que eu faça a conta."), [
        O(t("Let the guest speak.", "Deixem a hóspede falar."), 'guest'),
        O(t("I want to see the cub.", "Quero ver a filhote."), 'body'),
        O(t("No sums. Blood for Tove.", "Conta nenhuma. Sangue por Tove."), 'war', do=['flag:chw_spoke_war', 'conscience:+2', 'esteem:frostfang:+4']),
    ]),
    'guest': N(t("I did not touch her. I appreciate that this is what I would say if I had touched her, and I would like it entered into the record that I find my own position extremely unconvincing.",
                 "Eu não encostei nela. Entendo que é o que eu diria se tivesse encostado, e gostaria que constasse em ata que acho a minha própria posição extremamente inconvincente."), [
        O(t("She ate at our fire. Rule two stands.", "Ela comeu na nossa fogueira. A segunda regra vale."), 'for', do=['flag:chw_spoke_guest', 'conscience:-2', 'esteem:frostfang:-3']),
        O(t("I want to see the cub before I believe either of them.", "Quero ver a filhote antes de acreditar em qualquer dos dois."), 'body'),
    ], speaker='maelis'),
    'body': N(t("They have laid her on fir boughs with her paws folded. The perfume is there, violets and clove, strong as a slap; stronger, you think, than three nights and a morning's snow ought to have left it.",
                "Deitaram-na sobre ramos de abeto, com as patas cruzadas. O perfume está lá, violeta e cravo, forte como um tapa; mais forte, você pensa, do que três noites e uma manhã de neve deviam ter deixado."), [
        O(t("[Rend] Part the fur at the leg. I want to know what killed her.", "[Rasgar] Abrir o pelo na perna. Quero saber o que a matou."), 'tar',
          if_=['art:rend'], show=True, why=t("[Rend] you do not yet know wounds by touch", "[Rasgar] você ainda não conhece ferida pelo tato"), do=['flag:chw_smelled_doubt']),
        O(t("Put my nose under the perfume and wait.", "Pôr o focinho por baixo do perfume e esperar."), 'tar', do=['flag:chw_smelled_doubt']),
        O(t("Leave her in peace.", "Deixá-la em paz."), 'ruling'),
    ], speaker='narrator'),
    'tar': N(t("Under the violets: pine tar, hemp and cold wire. A vampire kills at the throat, and this child's hind leg is cut to the bone in one clean ring.",
               "Por baixo das violetas: breu, cânhamo e arame frio. Vampiro mata na garganta, e a perna de trás dessa criança está cortada até o osso num anel limpo."), [
        O(t("Say it to the moot. This was a snare.", "Dizer à assembleia. Isto foi um laço."), 'snare', do=['esteem:frostfang:-2', 'conscience:-1']),
        O(t("Keep it behind my teeth until I know whose wire.", "Guardar atrás dos dentes até saber de quem é o arame."), 'ruling'),
    ], speaker='narrator'),
    'snare': N(t("A snare she was dragged to, then, or a snare she ran into fleeing. You have been four-footed for one moon, puppy, do not teach me how my dead smell.",
                 "Um laço até onde a arrastaram, então, ou um laço em que caiu fugindo. Você anda de quatro patas há uma lua, filhote, não venha me ensinar como cheiram os meus mortos."), [
        O(t("Then let the Law decide.", "Então que a Lei decida."), 'ruling'),
    ]),
    'for': N(t("Listen to it. One moon in the fur and it already begs for leeches; who is your sire, I should like to send my sympathies.",
               "Escutem só. Uma lua de pelo e já pede por sanguessuga; quem transformou você, eu gostaria de mandar os meus pêsames."), [
        O(t("Let Hrodulf answer. I have said mine.", "Que Hrodulf responda. Eu já disse o meu."), 'ruling'),
    ]),
    'war': N(t("Across the fire the guest looks at you and nods slightly, as one professional to another. Sigrun does not look at you at all.",
               "Do outro lado da fogueira, a hóspede olha para você e faz um leve aceno, de profissional para profissional. Sigrun não olha para você de jeito nenhum."), [
        O(t("Hear the ruling.", "Ouvir a sentença."), 'ruling'),
        O(t("Get up and sit beside Sigrun.", "Levantar e sentar ao lado de Sigrun."), 'sat', do=['conscience:-1']),
    ], speaker='narrator'),
    'sat': N(t("She does not turn her head. Rule two, she says, very quietly; I did not make it for guests you happen to like, puppy, any fool can keep it for those.",
               "Ela não vira a cabeça. Segunda regra, diz bem baixo; não fiz essa regra para os hóspedes de quem você por acaso gosta, filhote, para esses qualquer idiota cumpre."), end=True, speaker='sigrun'),
    'ruling': N(t("Guest-right cannot be broken, so she is no longer a guest at moonrise tomorrow. She will have from moonrise to moonset to reach the river, and the pack will have the same hours to reach her. That is the Law.",
                  "Direito de hóspede não se quebra, então ela deixa de ser hóspede ao nascer da lua amanhã. Terá do nascer ao pôr da lua para alcançar o rio, e a matilha terá as mesmas horas para alcançá-la. Essa é a Lei."), end=True, speaker='hrodulf'),
}, tags=['kind:chain', 'faction:frostfang', 'char:ulfgar', 'arc:3', 'needs:pact:werewolf', 'needs:flag:seen_chw_2']))

# ------------------------------------------------------------------ 4. the hunt of the guest
SCENES.append(S('chw_4', 'maelis', {
    'start': N(t("Oh, good, it is one of you. I have run nine miles in court shoes, the river is another three and I have worked out the arithmetic, so if you are here to do it I have a small request about the face.",
                 "Ah, ótimo, é um de vocês. Corri catorze quilômetros de sapato de corte, o rio fica a mais cinco e eu já fiz a conta, então se veio fazer o serviço tenho um pedidinho a respeito do rosto."), [
        O(t("Why did you really come to our fire?", "Por que você veio de verdade à nossa fogueira?"), 'why'),
        O(t("The pack is ten minutes behind me.", "A matilha está dez minutos atrás de mim."), 'choice'),
        O(t("[Sniff] You are lying about something. I can smell it.", "[Faro] Você está mentindo sobre alguma coisa. Dá para sentir o cheiro."), 'nose',
          if_=['flag:chw_smelled_doubt'], show=True, why=t("[Faro] you never put your nose to the evidence", "[Faro] você nunca pôs o focinho na prova")),
    ]),
    'why': N(t("To ask for a truce. That is the official reason, it is written on lovely paper.",
               "Para pedir uma trégua. É o motivo oficial, está escrito num papel lindo."), [
        O(t("And the unofficial one?", "E o não oficial?"), 'brother'),
        O(t("No time. They are coming.", "Não há tempo. Eles vêm vindo."), 'choice'),
    ]),
    'nose': N(t("About several things, it is a diplomatic posting. But not about the child; I heard her screaming in the alders and I did not go, because I was afraid of what I would do to something that was bleeding, and that is the worst true thing I own.",
                "Sobre várias coisas, é um cargo diplomático. Mas não sobre a criança; eu a ouvi gritando no amieiral e não fui, porque tive medo do que faria com uma coisa sangrando, e essa é a pior verdade que eu tenho."), [
        O(t("And why come at all?", "E por que veio?"), 'brother'),
    ]),
    'brother': N(t("I had a brother. He was bitten twelve years ago and I was told he ran north, and every truce in the world needs somebody to carry it north and look at all the wolves' faces.",
                   "Eu tinha um irmão. Foi mordido há doze anos e me disseram que fugiu para o norte, e toda trégua do mundo precisa de alguém que a leve ao norte e olhe o rosto de todos os lobos."), [
        O(t("Listen. You can hear them now.", "Escute. Já dá para ouvi-los."), 'choice'),
    ]),
    'choice': N(t("The first howl comes over the ridge and the second answers from your left, closer. She takes off her coat, folds it for no reason at all and waits to find out what sort of animal you are.",
                  "O primeiro uivo vem por cima da crista e o segundo responde à sua esquerda, mais perto. Ela tira o casaco, dobra-o sem motivo nenhum e espera para descobrir que tipo de bicho você é."), [
        O(t("Finish the hunt.", "Terminar a caçada."), 'hunt', do=['flag:chw_hunted', 'conscience:+3', 'esteem:frostfang:+8', 'esteem:vesper:-10'], weight='major'),
        O(t("The creek hides scent for a mile. Go now, I will howl them east.", "O riacho esconde o rastro por uma milha. Vá, eu uivo para levá-los ao leste."), 'warn', do=['flag:chw_warned', 'conscience:-2', 'esteem:frostfang:-8', 'esteem:vesper:+8', 'ripple:4d:set_chw_maelis_letter'], weight='major'),
        O(t("Give me the coat. They hunt the smell.", "Me dê o casaco. Eles caçam o cheiro."), 'place', do=['flag:chw_took_place', 'conscience:-3', 'esteem:vesper:+10', 'ripple:4d:set_chw_maelis_letter'], weight='major'),
    ], speaker='narrator'),
    'hunt': N(t("It is over quickly, and she keeps her word about not making it difficult. In the coat, when you pick it up, there is a locket with a boy's face in it, rubbed almost smooth by a thumb.",
                "Acaba depressa, e ela cumpre a palavra de não dificultar. No casaco, quando você o levanta, há um medalhão com o rosto de um menino, gasto quase até alisar por um polegar."), end=True, speaker='narrator'),
    'warn': N(t("She goes into the water to the knees, turns round and says: you realise this is an appalling career decision. Then she is gone, and you lift your head and lie to your entire family at the top of your lungs.",
                "Ela entra na água até os joelhos, se vira e diz: você sabe que isso é uma decisão de carreira pavorosa. Então some, e você levanta a cabeça e mente para a família inteira a plenos pulmões."), end=True, speaker='narrator'),
    'place': N(t("You run east in violets and clove, and behind you the best hunters in the north turn as one. It is the longest night of your life, and when Ulfgar finally has you by the shoulder and sees whose eyes are under the coat, you have the pleasure of watching him count the hours left.",
                 "Você corre para o leste vestido de violeta e cravo, e atrás os melhores caçadores do norte viram como um só. É a noite mais longa da sua vida, e quando Ulfgar enfim pega você pelo ombro e vê de quem são os olhos sob o casaco, você tem o prazer de vê-lo contar as horas que restam."), end=True, speaker='narrator'),
}, tags=['kind:chain', 'faction:frostfang', 'char:maelis', 'arc:4', 'needs:pact:werewolf', 'needs:flag:seen_chw_3']))

# ------------------------------------------------------------------ 5a. judged: the hunter
SCENES.append(S('chw_5a', 'hrodulf', {
    'start': N(t("You ran the Law to its end. Ulfgar wants your name sung at the fire tonight, with drums. I want to know what is in your hand.",
                 "Você correu a Lei até o fim. Ulfgar quer o seu nome cantado na fogueira hoje, com tambores. Eu quero saber o que você tem na mão."), [
        O(t("Show him the locket.", "Mostrar o medalhão."), 'locket'),
        O(t("Nothing. Sing.", "Nada. Cantem."), 'sing', do=['flag:chw_judged', 'conscience:+1', 'esteem:frostfang:+6'], weight='major'),
        O(t("[Feared] I do not explain my kills.", "[Temido] Eu não explico as minhas mortes."), 'feared',
          if_=['conscience>=5'], show=True, why=t("[Ruthless] the pack must already be a little afraid of you", "[Implacável] a matilha já precisa ter um pouco de medo de você"), do=['flag:chw_judged']),
    ]),
    'locket': N(t("He holds it close to his bad eye for a long time. This boy sleeps thirty paces from here; he is a grown man now, he shoes our ponies and he does not remember having a sister.",
                  "Ele segura o medalhão junto do olho ruim por muito tempo. Esse menino dorme a trinta passos daqui; hoje é homem feito, ferra os nossos pôneis e não se lembra de ter tido uma irmã."), [
        O(t("Then I will tell him what I did.", "Então vou contar a ele o que fiz."), 'tell'),
        O(t("Then he never hears of it.", "Então ele nunca vai saber."), 'bury', do=['flag:chw_judged', 'conscience:+1'], weight='major'),
    ]),
    'tell': N(t("The Law does not require it. That is why it will cost you; there is a mark we give to those who choose to carry a death where all can see it, and it does not heal pale.",
                "A Lei não exige. Por isso vai custar; há uma marca que damos a quem escolhe carregar uma morte onde todos veem, e ela não cicatriza clara."), [
        O(t("Make the mark.", "Faça a marca."), 'scar', do=['flag:chw_judged', 'flag:chw_bore_scar', 'conscience:-3', 'rumour:chw_carried_death'], weight='major'),
        O(t("A law that sent me after her should wear it instead.", "A lei que me mandou atrás dela é que devia usar essa marca."), 'defy', do=['flag:chw_judged', 'flag:chw_defied_law'], weight='major'),
    ]),
    'scar': N(t("The farrier hears you to the end and says nothing at all. In the morning there is a new shoe nailed over your door, for luck, and you will never know what it cost him.",
                "O ferrador ouve você até o fim e não diz absolutamente nada. De manhã há uma ferradura nova pregada sobre a sua porta, para dar sorte, e você nunca vai saber o que isso custou a ele."), end=True, speaker='narrator'),
    'defy': N(t("It may be. Say so again when you are old enough that they cannot hit you for it, and I will have died happy.",
                "Pode ser. Diga de novo quando tiver idade para que não possam bater em você por isso, e eu vou ter morrido contente."), end=True),
    'bury': N(t("Then it is buried in you, and you are the grave. Walk carefully; people will want to lie down near you.",
                "Então está enterrada em você, e a cova é você. Ande com cuidado; vão querer se deitar por perto."), end=True),
    'sing': N(t("They sing it with drums, and it is a good song. Sigrun is not at the fire, and there is meat left outside your door that nobody will admit to bringing.",
                "Cantam com tambores, e é uma boa canção. Sigrun não está na fogueira, e há carne deixada à sua porta que ninguém vai admitir ter levado."), end=True, speaker='narrator'),
    'feared': N(t("No. I see that you do not, and I see the young ones learning it from your back; go and sleep while I decide whether I have lived too long.",
                  "Não. Vejo que não explica, e vejo os jovens aprendendo isso pelas suas costas; vá dormir enquanto eu decido se já vivi demais."), end=True),
}, tags=['kind:chain', 'faction:frostfang', 'char:hrodulf', 'arc:5a', 'needs:pact:werewolf', 'needs:flag:seen_chw_4', 'needs:flag:chw_hunted', 'needs:!flag:chw_judged']))

# ------------------------------------------------------------------ 5b. judged: the warner
SCENES.append(S('chw_5b', 'hrodulf', {
    'start': N(t("Forty wolves ran east for five hours on the strength of one voice, and the guest is over the river. It was a very fine howl. Whose was it?",
                 "Quarenta lobos correram para o leste por cinco horas por causa de uma única voz, e a hóspede está do outro lado do rio. Foi um belíssimo uivo. De quem era?"), [
        O(t("Mine.", "Meu."), 'mine'),
        O(t("The wind does strange things in the passes.", "O vento faz coisas estranhas nos desfiladeiros."), 'wind', do=['conscience:+1']),
        O(t("[Alpha Howl] You know whose. No other throat here could turn forty.", "[Uivo do Alfa] O senhor sabe de quem. Nenhuma outra garganta aqui viraria quarenta."), 'alpha',
          if_=['art:alpha_howl'], show=True, why=t("[Alpha Howl] your voice cannot turn a pack yet", "[Uivo do Alfa] a sua voz ainda não vira uma matilha")),
    ]),
    'wind': N(t("The hunt does not lie, and neither does anybody standing this close to me. I will ask once more, because I am old and may not have heard you.",
                "A caçada não mente, nem ninguém que esteja parado tão perto de mim. Vou perguntar mais uma vez, porque sou velho e posso não ter ouvido."), [
        O(t("Mine.", "Meu."), 'mine'),
    ]),
    'alpha': N(t("I do. Which makes this worse, because what a cub does is mischief and what you do is precedent.",
                 "Sei. O que piora tudo, porque o que um filhote faz é travessura e o que você faz é precedente."), [
        O(t("Then judge it as precedent.", "Então julgue como precedente."), 'mine', do=['esteem:frostfang:+4']),
    ]),
    'mine': N(t("The price for spoiling a hunt is the hamstring. There is an older price, rarely asked for: you stand, the pack files past, and each wolf you wronged takes one bite of its own choosing.",
                "O preço por estragar uma caçada é o jarrete. Há um preço mais antigo, raramente pedido: você fica de pé, a matilha passa em fila, e cada lobo lesado dá uma mordida à sua escolha."), [
        O(t("I will stand.", "Eu fico de pé."), 'stand', do=['flag:chw_judged', 'flag:chw_bore_scar', 'conscience:-2'], weight='major'),
        O(t("I will pay nothing for refusing to kill a guest.", "Não vou pagar nada por me recusar a matar uma hóspede."), 'refuse', do=['flag:chw_judged', 'flag:chw_defied_law', 'esteem:frostfang:-6'], weight='major'),
    ]),
    'stand': N(t("It takes until noon. Ulfgar bites to the bone, most only close their teeth on your sleeve, and Sigrun, last of all, puts her mouth against your throat for a long moment and kisses it.",
                 "Leva até o meio-dia. Ulfgar morde até o osso, a maioria só fecha os dentes na sua manga, e Sigrun, por último, encosta a boca na sua garganta por um longo momento e dá um beijo."), end=True, speaker='narrator'),
    'refuse': N(t("Then you will live among them owing it. It is a heavier thing than teeth, and I am sorry that you are young enough to think otherwise.",
                  "Então vai viver entre eles devendo. É coisa mais pesada que dente, e eu lamento que você seja jovem o bastante para achar o contrário."), end=True),
}, tags=['kind:chain', 'faction:frostfang', 'char:hrodulf', 'arc:5b', 'needs:pact:werewolf', 'needs:flag:seen_chw_4', 'needs:flag:chw_warned', 'needs:!flag:chw_judged']))

# ------------------------------------------------------------------ 5c. judged: the decoy
SCENES.append(S('chw_5c', 'sigrun', {
    'start': N(t("Hold still, there is a piece of your ear in the wrong county. A leech's coat! You put on a leech's coat and let forty of us chase you, you absolute turnip.",
                 "Fique quieto, tem um pedaço da sua orelha em outro município. O casaco de uma sanguessuga! Você vestiu o casaco de uma sanguessuga e deixou quarenta de nós correrem atrás, seu nabo absoluto."), [
        O(t("It suited me.", "Me caía bem."), 'joke'),
        O(t("She had eaten at our fire.", "Ela tinha comido na nossa fogueira."), 'fire'),
        O(t("[Rejuvenate] Leave it. I can close these myself.", "[Rejuvenescer] Deixe. Eu mesmo fecho isso."), 'heal',
          if_=['art:rejuvenate'], show=True, why=t("[Rejuvenate] you have not learned it", "[Rejuvenescer] você ainda não aprendeu")),
    ]),
    'joke': N(t("It did not, it was cut for a woman with no shoulders. Now listen, because I am going to be serious once and it gives me a rash.",
                "Não caía, foi cortado para uma mulher sem ombros. Agora escute, porque vou falar sério uma vez e isso me dá urticária."), [
        O(t("I am listening.", "Estou ouvindo."), 'fire'),
    ]),
    'heal': N(t("No. You can, and you will not, because somebody is going to sit here and pick the gravel out of you and it is going to be me.",
                "Não. Você pode, e não vai, porque alguém vai se sentar aqui e catar o cascalho de dentro de você, e esse alguém vou ser eu."), [
        O(t("Let her.", "Deixar."), 'fire', do=['esteem:+3']),
    ]),
    'fire': N(t("My four came home in a sack because a man who had eaten at my fire sold the den. I wrote rule two afterwards, and last night is the first time I have ever seen anybody keep it when it was expensive.",
                "Os meus quatro voltaram num saco porque um homem que tinha comido na minha fogueira vendeu a toca. Escrevi a segunda regra depois disso, e ontem foi a primeira vez que vi alguém cumpri-la quando saía caro."), [
        O(t("Then tell Hrodulf that.", "Então diga isso a Hrodulf."), 'law', do=['flag:chw_judged', 'flag:chw_bore_scar', 'esteem:frostfang:+4'], weight='major'),
        O(t("Then the Law should have kept it, and it did not.", "Então a Lei é que devia ter cumprido, e não cumpriu."), 'wrong', do=['flag:chw_judged', 'flag:chw_defied_law'], weight='major'),
        O(t("I am sorry about your four.", "Sinto muito pelos seus quatro."), 'four', do=['flag:chw_judged', 'conscience:-2', 'esteem:+6'], weight='major'),
    ]),
    'law': N(t("Already did. He says the hunt ran, the hours ran out and nothing is owed, and the ear is to stay as it is, so that the young ones will ask.",
               "Já disse. Ele diz que a caçada correu, as horas acabaram e nada é devido, e que a orelha fica como está, para que os jovens perguntem."), end=True),
    'wrong': N(t("Careful. I agree with you, so you can imagine how dangerous an opinion it is.",
                 "Cuidado. Eu concordo com você, então pode imaginar como é uma opinião perigosa."), end=True),
    'four': N(t("For a while she only picks gravel. Then she says Ash, Burr, Little Liar and Soup, in that order, and tells you to remember them so that there are two of us who can.",
                "Por um tempo ela só cata cascalho. Depois diz Cinza, Carrapicho, Mentirosinha e Sopa, nessa ordem, e manda você decorar, para que sejamos dois a saber."), end=True, speaker='narrator'),
}, tags=['kind:chain', 'faction:frostfang', 'char:sigrun', 'arc:5c', 'needs:pact:werewolf', 'needs:flag:seen_chw_4', 'needs:flag:chw_took_place', 'needs:!flag:chw_judged']))
