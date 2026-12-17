"""Court of Thorns: the arc of Fenwick Thistledown, hemomancer, who keeps six hundred nobles agreeable one bottle at a time. Also the alchemy teacher."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'fenwick': ('Fenwick Thistledown, Hemomancer', 'thorns', 'alchemist; gleeful, sing-song, gives poisons pet names, promises a tiny, tiny sting; doses the Court wine on the queen\'s order')}
FLAGS = {
    'fenwick_met': 'The player has visited Fenwick\'s stillroom in Thorn Capital.',
    'fenwick_tested': 'The player let Fenwick test a poison on them at the first meeting.',
    'fenwick_supplied': 'The player brought or agreed to bring Fenwick nightshade for an order with no name on it.',
    'fenwick_read_ledger': 'The player read Fenwick\'s delivery ledger without permission.',
    'fenwick_wine_docile': 'The player knows that Fenwick doses the Court wine on Ilyra\'s order to keep the nobles docile.',
    'fenwick_dose_kept': 'The player told Fenwick to keep dosing the Court wine.',
    'fenwick_dose_tapered': 'The player told Fenwick to thin the dose slowly, a drop a week.',
    'fenwick_dose_broken': 'The player had Fenwick pour clean wine at the great feast; the Court woke up all at once.',
    'fenwick_partner': 'The player takes a share of the dosed wine trade.',
}
RIPPLES = {}
RUMOURS = {
    'court_wine_numb': ("Nobody in Thorn Court has lost their temper in thirty years, and some of us have started looking at the wine.", "Ninguém na Corte de Espinhos perde a calma há trinta anos, e tem gente começando a olhar para o vinho."),
}

# ------------------------------------------------------------------ 1: the stillroom
SCENES.append(S('fenwick_1', 'fenwick', {
    'start': N(t("Careful of the step, careful of the jars, careful of Clementine, she is the green one and she bites through glass. Now, I test every new friend once, it saves such grief later. A tiny, tiny sting?",
                 "Cuidado com o degrau, cuidado com os potes, cuidado com a Clementina, ela é a verde e morde através do vidro. Olhe, eu testo toda amizade nova uma vez, poupa tanto desgosto depois. Uma picadinha de nada?"), [
        O(t("Hold out your arm.", "Estender o braço."), 'sting', do=['flag:fenwick_met', 'flag:fenwick_tested', 'esteem:+4']),
        O(t("Sting Clementine.", "Pique a Clementina."), 'clem', do=['flag:fenwick_met']),
        O(t("I brought my own antidote. Proceed.", "Trouxe o meu próprio antídoto. Pode vir."), 'antidote', if_=['item:noctis:antivenom_vial*1'], show=True,
          why=t("[Item] you carry no Antivenom Vial", "[Item] você não traz um Frasco de Antiveneno"), do=['flag:fenwick_met', 'flag:fenwick_tested', 'take:noctis:antivenom_vial*1', 'esteem:+6']),
    ]),
    'sting': N(t("That was Little Agatha. For the next minute you will love me unreservedly, and after that we shall see which parts of it stay. Oh, you are turning the most marvellous colour.",
                 "Essa foi a Agatinha. Pelo próximo minuto você vai me amar sem reservas, e depois a gente vê que partes ficam. Ah, você está ficando de uma cor maravilhosa."), [
        O(t("What would have happened if I had failed?", "O que aconteceria se eu reprovasse?"), 'failed'),
        O(t("Which colour?", "Que cor?"), 'colour'),
    ]),
    'clem': N(t("Sting Clementine! Sting a lady, in her own jar! I have known you nine seconds and you are already the worst person in the building, and I am delighted.",
                "Picar a Clementina! Picar uma dama, dentro do pote dela! Faz nove segundos que conheço você e você já é a pior criatura do prédio, e eu estou em êxtase."), end=True),
    'antidote': N(t("It came prepared! It reads, it plans, it carries a little bottle. I shall have to invent things for you specially, and do you know how long it has been since anyone made me work?",
                    "Trouxe preparo! Lê, planeja, anda com um frasquinho. Vou ter de inventar coisas só para você, e sabe há quanto tempo ninguém me faz trabalhar?"), end=True),
    'failed': N(t("Then I would have had a lovely new label to write and a small sad song to sing. I am very good at both, so really nobody loses but you.",
                  "Aí eu teria uma etiqueta nova e linda para escrever e uma cançãozinha triste para cantar. Sou ótimo nas duas coisas, então ninguém perde nada além de você."), end=True),
    'colour': N(t("Funeral lilac. I have been trying to bottle it for the Court's curtains since spring, so please stand by the window and suffer slowly.",
                  "Lilás de velório. Tento engarrafar essa cor para as cortinas da Corte desde a primavera, então por favor fique perto da janela e sofra devagar."), end=True),
}, tags=['char:fenwick', 'faction:thorns', 'arc:1', 'kind:arc', 'needs:level>=55']))

# ------------------------------------------------------------------ 2: nightshade for nobody
SCENES.append(S('fenwick_2', 'fenwick', {
    'start': N(t("I am short of my darling Bella, which is to say nightshade, and I have an order due that has no name on it, no price on it and a very short temper behind it. Six berries, pet, before the new moon.",
                 "Estou sem a minha querida Bela, ou seja, beladona, e tenho uma encomenda que não traz nome, não traz preço e traz um gênio péssimo por trás. Seis bagas, meu bem, antes da lua nova."), [
        O(t("I have six on me.", "Tenho seis comigo."), 'paid', if_=['item:noctis:nightshade*6'], show=True,
          why=t("[Item] you need 6 Nightshade", "[Item] você precisa de 6 Beladonas"), do=['take:noctis:nightshade*6', 'flag:fenwick_supplied', 'give:noctis:vintage_noble*2', 'esteem:+6'], weight='major'),
        O(t("I will go and pick them.", "Vou colher."), 'pick', do=['flag:fenwick_supplied', 'quest.start:supply', 'esteem:+3']),
        O(t("Nobody orders without a name. I want to see the ledger.", "Ninguém encomenda sem nome. Quero ver o livro de contas."), 'ledger'),
    ]),
    'paid': N(t("Fat, black, slightly smug. You have the hands of a poisoner and nobody ever told you. Take two of the Noble, they are good, I only dropped one.",
                "Gordas, pretas, um pouco convencidas. Você tem mãos de quem envenena e ninguém nunca lhe contou. Leve duas da Nobre, estão boas, só deixei cair uma."), end=True),
    'pick': N(t("They grow best over things that were buried in a hurry. If a patch looks unusually happy, do not dig, just be polite to it.",
                "Crescem melhor em cima do que foi enterrado às pressas. Se uma moita parecer feliz demais, não cave, só seja gentil com ela."), end=True),
    'ledger': N(t("The ledger is private, the ledger is shy, the ledger has a lock shaped like a little mouth. I am going to turn around now and hum for a while about something else.",
                  "O livro é particular, o livro é tímido, o livro tem um cadeado em forma de boquinha. Agora eu vou me virar de costas e cantarolar um tempo sobre outro assunto."), [
        O(t("Read it while Fenwick hums.", "Ler enquanto Fenwick cantarola."), 'read', do=['flag:fenwick_read_ledger', 'conscience:+1']),
        O(t("Leave it shut. That was an offer I do not trust.", "Deixar fechado. Não confio nessa oferta."), 'shut', do=['esteem:+4']),
    ]),
    'read': N(t("Every page is the same entry: forty casks, to the palace cellars, on the first of the month, going back thirty-one years. In the margin of each, in violet ink, is a drawing of a small sleeping face.",
                "Todas as páginas trazem o mesmo lançamento: quarenta barris, para as adegas do palácio, no dia primeiro, há trinta e um anos. Na margem de cada uma, em tinta violeta, há o desenho de um rostinho dormindo."), end=True, speaker='narrator'),
    'shut': N(t("...You did not. Nobody has ever not. I had a whole frightening speech ready and now I shall have to say it to Clementine.",
                "...Você não leu. Ninguém nunca não leu. Eu tinha um discurso assustador inteiro pronto e agora vou ter de fazer para a Clementina."), end=True),
}, tags=['char:fenwick', 'faction:thorns', 'arc:2', 'kind:arc', 'needs:level>=55', 'needs:flag:seen_fenwick_1']))

# ------------------------------------------------------------------ 3: what is in the wine
SCENES.append(S('fenwick_3', 'fenwick', {
    'start': N(t("The stillroom is dark and Fenwick is sitting on the floor among the casks, not singing. A countess opened her own wrist at supper last night, out of boredom, pet, and then asked somebody to pass the salt. I did that to her.",
                 "A destilaria está escura e Fenwick está no chão, entre os barris, sem cantar. Uma condessa abriu o próprio pulso no jantar de ontem, de tédio, meu bem, e depois pediu que lhe passassem o sal. Fui eu que fiz aquilo com ela."), [
        O(t("The forty casks. It is in the wine.", "Os quarenta barris. Está no vinho."), 'ledger', if_=['flag:fenwick_read_ledger'], show=True,
          why=t("[Knows the ledger] you never read the delivery book", "[Conhece o livro] você nunca leu o livro de entregas"), do=['flag:fenwick_wine_docile']),
        O(t("What did you do to her?", "O que você fez com ela?"), 'told', do=['flag:fenwick_wine_docile']),
        O(t("Whatever this is, I do not want it in my head.", "Seja o que for, não quero isso na minha cabeça."), 'deaf', do=['esteem:-3']),
    ]),
    'deaf': N(t("Too late, I am afraid, I am a terrible keeper of anything that is not in a jar. It is in the wine. It has been in the wine for thirty-one years.",
                "Tarde demais, receio, não sei guardar nada que não caiba num pote. Está no vinho. Está no vinho há trinta e um anos."), [
        O(t("Go on.", "Continue."), 'told', do=['flag:fenwick_wine_docile']),
    ]),
    'ledger': N(t("So you did read it, you lovely rat. Good, then I am spared the beginning. Ask me the question after that one.",
                  "Então você leu, sua ratazana adorável. Ótimo, me poupa o começo. Faça a pergunta seguinte."), [
        O(t("Who told you to?", "Quem mandou?"), 'told'),
    ]),
    'told': N(t("Her Majesty. Six hundred vampires who remember every insult since the plague, shut in one city forever, so I mix them a drop of Little Lethe and they never get angry enough to reach for a throne. It works. They also never get angry enough to want anything at all.",
                "Sua Majestade. Seiscentos vampiros que lembram cada ofensa desde a peste, presos numa cidade só para sempre, então ponho no vinho uma gota do Pequeno Letes e ninguém fica com raiva o bastante para cobiçar um trono. Funciona. Também ninguém fica com raiva o bastante para querer coisa alguma."), [
        O(t("Then tell me why you are telling me.", "Então me diga por que está me contando."), 'choose'),
    ]),
    'choose': N(t("Because I want somebody else to decide, I am that sort of coward. Next month's casks are behind you. What goes in them?",
                  "Porque quero que outra pessoa decida, é esse o meu tipo de covardia. Os barris do mês que vem estão atrás de você. O que vai dentro deles?"), [
        O(t("Nothing. Clean wine at the great feast, all six hundred, the same night.", "Nada. Vinho limpo na grande festa, os seiscentos, na mesma noite."), 'broken', weight='defining',
          confirm=t("Six hundred immortals will wake to thirty-one years of grudges at once, and some will not see morning. This cannot be undone.", "Seiscentos imortais vão acordar com trinta e um anos de rancores de uma vez, e alguns não verão a manhã. Isso não pode ser desfeito."),
          do=['flag:fenwick_dose_broken', 'conscience:-1', 'esteem:thorns:-8', 'rumour:court_wine_numb']),
        O(t("A drop less each week. Let them come back slowly.", "Uma gota a menos por semana. Deixe que voltem devagar."), 'taper', do=['flag:fenwick_dose_tapered', 'conscience:-1', 'esteem:+6'], weight='major'),
        O(t("The usual. A quiet Court is worth a few salt cellars.", "O de sempre. Uma Corte quieta vale alguns saleiros."), 'keep', do=['flag:fenwick_dose_kept', 'conscience:+2', 'esteem:thorns:+5'], weight='major'),
    ]),
    'broken': N(t("Oh. Oh, it is going to be the best party anybody has ever died at. I shall wear the yellow.",
                  "Ah. Ah, vai ser a melhor festa em que alguém já morreu. Vou de amarelo."), end=True),
    'taper': N(t("Like weaning a baby off a bottle, except the baby has a rapier. I shall keep a chart, with little faces that wake up one eyelash at a time.",
                 "É como desmamar um bebê, só que o bebê tem um florete. Vou fazer um gráfico, com rostinhos que acordam um cílio de cada vez."), end=True),
    'keep': N(t("Yes. That is what she said too, in nearly those words, and she was so much prettier when she said it. A tiny, tiny sting, and then nothing, for everybody, always.",
                "Pois é. Foi o que ela disse também, quase com essas palavras, e ficava tão mais bonita dizendo. Uma picadinha de nada, e depois nada, para todo mundo, sempre."), end=True),
}, tags=['char:fenwick', 'faction:thorns', 'arc:3', 'kind:arc', 'needs:level>=55', 'needs:flag:seen_fenwick_2']))

# ------------------------------------------------------------------ 4a: business as usual
SCENES.append(S('fenwick_4a', 'fenwick', {
    'start': N(t("Forty casks out, forty casks in, and not one duel since you and I had our little think. I have named the new batch after you. It is bland, agreeable and impossible to remember.",
                 "Quarenta barris saem, quarenta barris voltam, e nenhum duelo desde a nossa conversinha. Batizei a safra nova com o seu nome. É insossa, simpática e impossível de lembrar."), [
        O(t("I want a share of it.", "Quero uma parte nisso."), 'share', do=['flag:fenwick_partner', 'give:noctis:royal_garnet*2', 'conscience:+1'], weight='major'),
        O(t("Do you ever drink it yourself?", "Você bebe disso alguma vez?"), 'drink'),
        O(t("[Gaze of Command] You will remember this month. All of it, sober.", "[Olhar de Comando] Você vai se lembrar deste mês. Inteiro, em sobriedade."), 'sober', if_=['art:gaze_of_command'], show=True,
          why=t("[Gaze of Command] you need the art", "[Olhar de Comando] você precisa da arte"), do=['conscience:-1', 'esteem:-4'], weight='major'),
    ]),
    'share': N(t("Partners! You will find a garnet in your pocket every so often and you will not ask it where it has been. That is the whole of the contract.",
                 "Sociedade! De vez em quando você vai achar uma granada no bolso e não vai perguntar por onde ela andou. O contrato inteiro é esse."), end=True),
    'drink': N(t("Every night, a full glass, since the second year. How else do you suppose anybody could do this job and still sing?",
                 "Toda noite, uma taça cheia, desde o segundo ano. De que outro jeito você acha que alguém faria este trabalho e ainda cantaria?"), [
        O(t("Then stop. Just you.", "Então pare. Só você."), 'stop', do=['conscience:-1', 'quest.start:amends'], weight='major'),
        O(t("Then keep singing.", "Então continue cantando."), 'sing'),
    ]),
    'stop': N(t("Just me. One awake person in a city of sleepwalkers, how perfectly horrible. Come by in a week and see whether there is anybody left in here.",
                "Só eu. Uma pessoa acordada numa cidade de sonâmbulos, que coisa perfeitamente horrível. Passe aqui em uma semana e veja se sobrou alguém aqui dentro."), end=True),
    'sing': N(t("Fenwick sings. It is a counting song about jars, and it goes on long after you have reached the street.",
                "Fenwick canta. É uma canção de contar potes, e continua muito depois de você ter chegado à rua."), end=True, speaker='narrator'),
    'sober': N(t("The song stops in the middle of a word. Fenwick looks at the casks, one by one, all the way to the back wall, and is quietly sick on the floor.",
                 "A canção para no meio de uma palavra. Fenwick olha os barris, um por um, até a parede do fundo, e vomita baixinho no chão."), end=True, speaker='narrator'),
}, tags=['char:fenwick', 'faction:thorns', 'arc:4a', 'kind:arc', 'needs:flag:seen_fenwick_3', 'needs:flag:fenwick_dose_kept']))

# ------------------------------------------------------------------ 4b: waking up
SCENES.append(S('fenwick_4b', 'fenwick', {
    'start': N(t("They are waking up, pet. A baron remembered that he hates his brother and wept with joy. Also the queen's chamberlain has asked, very courteously, how long it takes a hemomancer to burn.",
                 "Estão acordando, meu bem. Um barão lembrou que odeia o irmão e chorou de alegria. Além disso, o camareiro da rainha perguntou, com muita cortesia, quanto tempo leva para um hemomante queimar."), [
        O(t("Then we get you out of the city.", "Então vamos tirar você da cidade."), 'flee', do=['quest.start:escort', 'esteem:+6'], weight='major'),
        O(t("They woke too fast. Count the dead with me.", "Acordaram rápido demais. Conte os mortos comigo."), 'dead', if_=['flag:fenwick_dose_broken'], show=True,
          why=t("[Clean feast] there was no night of waking all at once", "[Festa limpa] não houve noite em que acordassem de uma vez"), do=['conscience:-1']),
        O(t("Your chart is working. Show me the little faces.", "O seu gráfico está funcionando. Mostre os rostinhos."), 'chart', if_=['flag:fenwick_dose_tapered'], show=True,
          why=t("[Slow dose] you never chose to thin the wine", "[Dose lenta] você nunca escolheu afinar o vinho"), do=['esteem:+4']),
        O(t("Then burn prettily.", "Então queime bonito."), 'burn', do=['conscience:+2', 'esteem:-10']),
    ]),
    'flee': N(t("Out, then, with sixty jars, no friends and Clementine in a hatbox. Walk on my left, I am much braver on the left.",
                "Embora, então, com sessenta potes, nenhum amigo e a Clementina numa caixa de chapéu. Ande à minha esquerda, sou muito mais valente pela esquerda."), end=True),
    'dead': N(t("Seventeen. I made each of them a label, name and date and what they were finally angry about. It is the only batch I have ever been proud of and I should like to be hanged for it.",
                "Dezessete. Fiz uma etiqueta para cada um, nome, data e do que finalmente tiveram raiva. É a única safra de que já me orgulhei e eu gostaria de ir à forca por ela."), end=True),
    'chart': N(t("This one opened an eye in week three. This one wrote a poem, a bad one, a furiously bad one. I have never been so happy to read such filth.",
                 "Este abriu um olho na terceira semana. Este escreveu um poema, ruim, furiosamente ruim. Nunca fiquei tão feliz de ler uma porcaria dessas."), end=True),
    'burn': N(t("I shall do my best. Lilac flame, I think, with a green edge, and you will come and tell me afterwards whether I got the green.",
                "Vou me esforçar. Chama lilás, acho, com a borda verde, e você vem me dizer depois se acertei o verde."), end=True),
}, tags=['char:fenwick', 'faction:thorns', 'arc:4b', 'kind:arc', 'needs:flag:seen_fenwick_3', 'needs:!flag:fenwick_dose_kept']))

# ------------------------------------------------------------------ teacher hub
SCENES.append(S('fenwick_teach', 'fenwick', {
    'start': N(t("A pupil! Sit, touch nothing, lick nothing. What shall we ruin our health with today?",
                 "Alguém para ensinar! Sente, não toque em nada, não lamba nada. Com o que vamos estragar a saúde hoje?"), [
        O(t("Vintages, and the table they come from.", "As Safras, e a mesa de onde elas saem."), 'vintage'),
        O(t("Decoctions, and the bench.", "As decocções, e a bancada."), 'decoct'),
        O(t("How blood becomes Ichor.", "Como o sangue vira Ícor."), 'ichor'),
        O(t("Nothing today. I value my skin.", "Nada hoje. Prezo a minha pele."), 'bye'),
    ]),
    'vintage': N(t("A Hemomancy Table, and you must be a vampire, it sulks at anybody else. Drop the exact ingredients on top, nothing extra, then use it with an empty hand, because a full hand means you want an infusion. The living cannot stomach a Vintage, so do not be generous with your warm friends.",
                   "Uma Mesa de Hemomancia, e você tem de ser vampiro, ela faz birra com o resto. Jogue os ingredientes exatos em cima, nada a mais, e use a mesa de mão vazia, porque mão cheia quer dizer que você quer uma infusão. Os vivos não seguram uma Safra no estômago, então não seja generoso com os seus amigos mornos."), [
        O(t("Which ones hurt other people?", "Quais machucam os outros?"), 'noble'),
        O(t("Which ones keep me alive?", "Quais me mantêm de pé?"), 'survive'),
        O(t("Back to the beginning.", "Voltar ao começo."), 'start'),
    ]),
    'noble': N(t("Noble is two Blood Vials, a Bloodrose Petal and a Vampire Fang, and for three minutes fifteen in every hundred of the harm you do comes home as health. Mist is a vial, Nightshade and Ectoplasm: half a minute unseen, fast and weightless. I call them Auntie and Whisper.",
                 "A Nobre leva dois Frascos de Sangue, uma Pétala de Rosa-sangue e uma Presa de Vampiro, e por três minutos quinze por cento do dano que você causa volta como vida. A da Névoa leva um frasco, Beladona e Ectoplasma: meio minuto sem ser visto, veloz e sem peso. Chamo as duas de Titia e Sussurro."), [
        O(t("And the ones that keep me alive?", "E as que me mantêm de pé?"), 'survive'),
        O(t("Back to the beginning.", "Voltar ao começo."), 'start'),
    ]),
    'survive': N(t("Eclipse is a Blood Vial, Nightshade, a Sunstone and glowstone dust, and the sun cannot burn you for five minutes, so learn to count to five minutes. Sire wants two vials, Ichor and a golden apple, and lends you four extra hearts for five. Drink Sire before the fight, pet, the dead are so bad at drinking it after.",
                   "A do Eclipse leva um Frasco de Sangue, Beladona, uma Pedra Solar e pó de pedra luminosa, e o sol não queima você por cinco minutos, então aprenda a contar até cinco minutos. A do Progenitor pede dois frascos, Ícor e uma maçã dourada, e empresta quatro corações a mais por cinco. Beba antes da luta, meu bem, os mortos são péssimos em beber depois."), [
        O(t("And the ones that hurt other people?", "E as que machucam os outros?"), 'noble'),
        O(t("Back to the beginning.", "Voltar ao começo."), 'start'),
    ]),
    'decoct': N(t("Those are hunters' work, brewed at an Alchemist's Bench, which will not open for you or me unless one of us takes up a very ugly hat. Same manners: exact ingredients on top, empty hand, and most want a bottled potion as the base. You get the bottle back, which is the only kind part.",
                  "Isso é trabalho de caçador, feito numa Bancada do Alquimista, que não abre para você nem para mim a menos que um de nós adote um chapéu medonho. Mesmos modos: ingredientes exatos em cima, mão vazia, e a maioria pede uma poção engarrafada de base. A garrafa volta, e é a única parte gentil."), [
        O(t("What do they do?", "O que elas fazem?"), 'brews'),
        O(t("What is toxicity?", "O que é toxicidade?"), 'tox'),
        O(t("Back to the beginning.", "Voltar ao começo."), 'start'),
    ]),
    'brews': N(t("Mender closes wounds fast for twenty seconds. Owlsight gives four minutes of night sight and a meaner critical blow. Stormheart is a quarter more damage for two minutes, and Garlic Ward burns any vampire rude enough to strike you, which I take personally.",
                 "A Curativa fecha feridas depressa por vinte segundos. A da Visão de Coruja dá quatro minutos de visão noturna e um golpe crítico mais malvado. A do Coração da Tempestade é um quarto a mais de dano por dois minutos, e a de Alho queima qualquer vampiro mal-educado que bata em você, o que eu levo para o lado pessoal."), [
        O(t("And what do they cost the body?", "E o que custam ao corpo?"), 'tox'),
        O(t("Back to the beginning.", "Voltar ao começo."), 'start'),
    ]),
    'tox': N(t("Every decoction leaves toxicity: Garlic fifteen, Owlsight twenty, Mender twenty-five, Stormheart thirty-five. A hunter holds a hundred, an Arcanum hunter a hundred and forty, everyone else a sad little forty, and a bottle that would pass your limit simply refuses. It drains about a point a second, and above eighty the room starts to spin.",
               "Toda decocção deixa toxicidade: a de Alho quinze, a da Coruja vinte, a Curativa vinte e cinco, a da Tempestade trinta e cinco. Um caçador aguenta cem, um caçador do Arcanum cento e quarenta, o resto uns tristes quarenta, e a garrafa que passaria do seu limite simplesmente se recusa. Ela escoa mais ou menos um ponto por segundo, e acima de oitenta a sala começa a girar."), [
        O(t("Back to the beginning.", "Voltar ao começo."), 'start'),
        O(t("That will do for one day.", "Por hoje chega."), 'bye'),
    ]),
    'ichor': N(t("Build a Blood Basin and let things die within four blocks of it, it drinks up to four measures and is never embarrassed. Bottle a measure and you have a Blood Vial. Squeamish pupils may use three Bloodrose Petals and a glass bottle instead, and nobody dies but the roses.",
                 "Monte uma Bacia de Sangue e deixe as coisas morrerem a até quatro blocos dela, ela bebe até quatro medidas e nunca se envergonha. Engarrafe uma medida e você tem um Frasco de Sangue. Alunos de estômago fraco podem usar três Pétalas de Rosa-sangue e uma garrafa de vidro, e ninguém morre além das rosas."), [
        O(t("And the press?", "E a prensa?"), 'press'),
        O(t("Back to the beginning.", "Voltar ao começo."), 'start'),
    ]),
    'press': N(t("Set a Blood Press beside the basin and pulse redstone into the basin. One pulse, one measure, one Ichor, and it drops into a chest or hopper if you put one under the press. Ichor pays for rites and feeds half the gear worth wearing, so build the chest first and weep later.",
                 "Ponha uma Prensa de Sangue ao lado da bacia e mande um pulso de redstone para a bacia. Um pulso, uma medida, um Ícor, que cai num baú ou funil se houver um debaixo da prensa. O Ícor paga os ritos e alimenta metade do equipamento que vale vestir, então faça o baú primeiro e chore depois."), [
        O(t("Show me what a master does with blood.", "Mostre o que um mestre faz com sangue."), 'master', if_=['line:lilin', 'esteem>=35', '!flag:fenwick_tested'], show=True,
          why=t("[Lilin, Esteem 35] and only for one Fenwick has never poisoned", "[Lilin, Estima 35] e só para quem Fenwick nunca envenenou"), do=['teach:boiling_blood', 'esteem:+2'], weight='major'),
        O(t("Do I get a sample?", "Ganho uma amostra?"), 'sample', if_=['flag:fenwick_tested']),
        O(t("Back to the beginning.", "Voltar ao começo."), 'start'),
    ]),
    'master': N(t("Blood boils lower than water if you insult it correctly. Hold the pulse in your mind, find the one sore memory in it, and lean. There, now you are unbearable at parties.",
                  "O sangue ferve antes da água se você souber insultá-lo. Segure o pulso na cabeça, ache a única lembrança dolorida dele, e aperte. Pronto, agora você é insuportável em festas."), end=True),
    'sample': N(t("You survived Little Agatha, so you may meet her sister. A tiny, tiny sting, and go and practise on somebody I dislike.",
                  "Você sobreviveu à Agatinha, então pode conhecer a irmã dela. Uma picadinha de nada, e vá treinar em alguém de quem eu não goste."), end=True),
    'bye': N(t("Then run along and keep your skin. It suits you, for now.",
               "Então vá, e fique com a sua pele. Por enquanto ela cai bem em você."), end=True),
}, tags=['char:fenwick', 'faction:thorns', 'kind:teacher', 'lore']))
