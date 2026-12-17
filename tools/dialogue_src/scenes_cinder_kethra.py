"""Cinder Pact: the arc of Kethra Ashfall, Forgemistress."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'kethra': ('Kethra Ashfall, Forgemistress', 'cinder', "Hoarse, spits in the coals before she answers, says 'What burns, remains.' Keeps a burnt-out king standing with Draugr rites and holds House Vesper's debts.")}
FLAGS = {
    'kethra_coal_carried': 'The player carried a live coal across the hall of the Cinder Palace in a bare hand.',
    'kethra_paper_bought': 'The player bought a note of House Vesper\'s debt from Kethra.',
    'kethra_paper_burnt': 'The player put House Vesper\'s debt into Kethra\'s coals.',
    'kethra_collector': 'The player collects House Vesper\'s debts for the Cinder Pact.',
    'kethra_sareth_burnt': 'The player ended the Draugr rites and let King Sareth, long hollow, finally burn down.',
    'kethra_sareth_propped': 'The player helps Kethra keep the hollow king standing.',
    'kethra_holds_pact': 'With Sareth gone, the player stood behind Kethra as the one who rules the Cinder in her own name.',
    'kethra_council': 'With Sareth gone, the player made the Cinder answer to a council of its smiths.',
}
RIPPLES = {}
RUMOURS = {'sareth_hollow': ("They say the king of the Cinder has not blinked at court in a year, and that the Forgemistress answers before he is asked.", "Dizem que o rei das Cinzas não pisca na corte há um ano, e que a Mestra da Forja responde antes de perguntarem a ele.")}

SCENES.append(S('kethra_1', 'kethra', {
    'start': N(t("She spits in the coals and waits for the hiss to finish. Then she takes one out with her fingers and holds it toward you. Carry that to the door, she says, and we will talk.",
                 "Ela cospe nas brasas e espera o chiado acabar. Depois tira uma com os dedos e a estende para você. Leve até a porta, diz, e a gente conversa."), [
        O(t("Take it in a bare hand.", "Pegar com a mão nua."), 'bare', do=['flag:kethra_coal_carried', 'esteem:cinder:+4']),
        O(t("Take it with the tongs.", "Pegar com a tenaz."), 'tongs'),
        O(t("[War Cry] Roar, and carry it in your teeth.", "[Grito de Guerra] Rugir, e levá-la nos dentes."), 'teeth', if_=['art:war_cry'], show=True,
          why=t("[War Cry] you need the art", "[Grito de Guerra] você precisa da arte")),
        O(t("Leave it in her hand.", "Deixá-la na mão dela."), 'refuse', do=['esteem:cinder:-3']),
    ], speaker='narrator'),
    'bare': N(t("Forty steps. You did not run at thirty. They all run at thirty.",
                "Quarenta passos. Você não correu no trinta. Todos correm no trinta."), [
        O(t("Will the hand heal?", "A mão vai sarar?"), 'scar'),
        O(t("Now we talk.", "Agora a gente conversa."), 'talk'),
    ]),
    'tongs': N(t("Tongs. She spits. A man with tongs lives long and is told nothing.",
                 "Tenaz. Ela cospe. Quem usa tenaz vive muito e não fica sabendo de nada."), [
        O(t("I can live with that.", "Posso viver com isso."), 'end', do=['conscience:-1']),
        O(t("Put the tongs down and do it properly.", "Largar a tenaz e fazer direito."), 'bare', do=['flag:kethra_coal_carried']),
    ]),
    'teeth': N(t("The hall has stopped working to look at you. She spits, and it may be a laugh. Get that animal a chair.",
                 "O salão parou o trabalho para olhar. Ela cospe, e talvez seja uma risada. Uma cadeira para esse bicho."), [
        O(t("Sit.", "Sentar."), 'talk', do=['flag:kethra_coal_carried', 'esteem:cinder:+6']),
        O(t("I will stand.", "Fico de pé."), 'talk', do=['flag:kethra_coal_carried', 'conscience:+1']),
    ]),
    'scar': N(t("No. It will close, which is another matter. What burns, remains.",
                "Não. Vai fechar, que é outra coisa. O que arde, permanece."), end=True),
    'talk': N(t("You want work and I want hands that do not shake. Come back with them.",
                "Você quer trabalho e eu quero mãos que não tremam. Volte com elas."), end=True),
    'refuse': N(t("She holds it until it is grey, watching you, then dusts her palm on her apron. Door is behind you.",
                  "Ela segura até a brasa ficar cinza, olhando para você, depois limpa a palma no avental. A porta está atrás de você."), end=True, speaker='narrator'),
}, tags=['char:kethra', 'faction:cinder', 'arc:1', 'kind:arc', 'needs:level>=55']))

SCENES.append(S('kethra_2', 'kethra', {
    'start': N(t("She spits. There is a drawer under the anvil, and it is full of paper with a rose pressed into the wax. House Vesper, she says. Sixty years of dinners, and every one of them is mine.",
                 "Ela cospe. Tem uma gaveta debaixo da bigorna, cheia de papel com uma rosa no lacre. Casa Vesper, diz. Sessenta anos de jantares, e todos são meus."), [
        O(t("I saw the other end of this, in their ledger.", "Eu vi a outra ponta disso, no livro deles."), 'knew', if_=['flag:ottoline_debts_to_cinder'], show=True,
          why=t("[House Vesper] you have not seen the Seneschal's ledger", "[Casa Vesper] você não viu o livro da Senescal"), do=['esteem:cinder:+3']),
        O(t("Why show me?", "Por que me mostrar?"), 'why'),
        O(t("I would sooner not know.", "Eu preferia não saber."), 'late', do=['esteem:cinder:-1']),
    ], speaker='narrator'),
    'knew': N(t("Then you know what a signature weighs. Good. It saves me the sermon. Pick what you do with one.",
                "Então sabe quanto pesa uma assinatura. Bom. Me poupa o sermão. Escolha o que faz com uma."), [
        O(t("Show me the choices.", "Mostre as escolhas."), 'why'),
    ]),
    'late': N(t("Everyone would. She spits. It is in your head now, and a head is collateral.",
                "Todo mundo preferia. Ela cospe. Agora está na sua cabeça, e cabeça serve de penhor."), [
        O(t("Then finish it.", "Então termine."), 'why'),
    ]),
    'why': N(t("Paper needs someone to carry it to a door, or to buy it, or a fool to burn it. I have not decided which you are.",
               "Papel precisa de alguém que o leve até uma porta, ou que o compre, ou de um tolo que o queime. Não decidi qual deles você é."), [
        O(t("I will collect for you.", "Eu cobro para você."), 'collect', do=['flag:kethra_collector', 'quest.start:bounty', 'esteem:cinder:+5', 'esteem:vesper:-6', 'conscience:+2'], weight='major'),
        O(t("[Cinder Opal] I will buy one note.", "[Opala de Cinzas] Compro um título."), 'buy', if_=['item:noctis:cinder_opal*8'], show=True,
          why=t("[Cinder Opal] you need eight", "[Opala de Cinzas] são precisas oito"), do=['take:noctis:cinder_opal*8', 'flag:kethra_paper_bought', 'esteem:vesper:+3'], weight='major'),
        O(t("Put one in the coals.", "Botar um nas brasas."), 'burn', do=['flag:kethra_paper_burnt', 'esteem:cinder:-5', 'esteem:vesper:+8', 'conscience:-2'], weight='major'),
    ]),
    'collect': N(t("First door is a widow on Lantern Row. She will offer you tea. Do not drink it; it is harder afterwards.",
                   "A primeira porta é de uma viúva na Rua das Lanternas. Ela vai lhe oferecer chá. Não beba; depois fica mais difícil."), end=True),
    'buy': N(t("You own a piece of a house. When it falls, some of it falls on you.",
               "Você é dono de um pedaço de uma casa. Quando ela cair, um pedaço cai em você."), end=True),
    'burn': N(t("She lets it curl and spits after it. That was a vineyard. What burns, remains; they owe you now, and you will be worse at collecting.",
                "Ela deixa o papel enrolar e cospe em cima. Isso era um vinhedo. O que arde, permanece; agora devem a você, e você vai cobrar pior do que eu."), end=True, speaker='narrator'),
}, tags=['char:kethra', 'faction:cinder', 'arc:2', 'kind:arc', 'needs:flag:seen_kethra_1']))

SCENES.append(S('kethra_3', 'kethra', {
    'start': N(t("Behind the throne, after court. King Sareth sits where he was left, and Kethra is painting runes of the north onto his chest with a brush. Through a split in his ribs you can see the back of the chair.",
                 "Atrás do trono, depois da audiência. O rei Sareth está sentado onde o deixaram, e Kethra pinta runas do norte no peito dele com um pincel. Por uma fenda nas costelas dá para ver o espaldar da cadeira."), [
        O(t("How long has he been dead?", "Há quanto tempo ele morreu?"), 'long'),
        O(t("Cormac has a book of the people he burned alive.", "Cormac tem um livro com a gente que ele queimou viva."), 'book', if_=['flag:cormac_ashbook_known'], show=True,
          why=t("[Ashbook] you do not know what the Archivist keeps", "[Livro de cinzas] você não sabe o que o Arquivista guarda"), do=['esteem:cinder:+2']),
        O(t("The Pale lose their people by boat. You will lose yours by the gate.", "Os Pálidos perdem gente de barco. Você vai perder a sua pelo portão."), 'boats', if_=['flag:thaddeus_ferries_pale'], show=True,
          why=t("[Deserters] you know nothing of who is leaving Vael", "[Desertores] você não sabe nada de quem está deixando Vael"), do=['esteem:cinder:+2']),
    ], speaker='narrator'),
    'book': N(t("She stops the brush. She spits, but there are no coals here, and it lands on the floor. Then you know what I am holding upright.",
                "Ela para o pincel. Cospe, mas aqui não tem brasa, e o cuspe cai no chão. Então sabe o que estou mantendo de pé."), [
        O(t("Tell me the rest.", "Conte o resto."), 'long'),
    ]),
    'boats': N(t("They will walk out in a week, the day they learn the chair is empty. That is why it is not empty.",
                 "Vão sair andando em uma semana, no dia em que souberem que a cadeira está vazia. É por isso que ela não está vazia."), [
        O(t("Tell me the rest.", "Conte o resto."), 'long'),
    ]),
    'long': N(t("Three years. He burned until there was nothing left to burn, and they called him Unburnt. I feed him draugr rites so he can nod. Some nights he says my name, and I do not know who taught him.",
                "Três anos. Ardeu até não sobrar o que arder, e chamam ele de Incombusto. Dou a ele ritos de draugr para que consiga assentir. Tem noite em que diz o meu nome, e não sei quem ensinou."), [
        O(t("I will help you keep him standing.", "Eu ajudo a manter ele de pé."), 'prop', do=['flag:kethra_sareth_propped', 'rumour:sareth_hollow', 'esteem:cinder:+6', 'conscience:+1'], weight='major'),
        O(t("Let him finish burning, Kethra.", "Deixe ele acabar de arder, Kethra."), 'ask'),
        O(t("Take the brush out of her hand and wipe the runes away.", "Tirar o pincel da mão dela e apagar as runas."), 'ash', weight='defining',
          confirm=t("King Sareth will crumble here and now, and the Cinder Pact will lose its king on your choice alone. This cannot be undone.",
                    "O rei Sareth vai se desfazer aqui e agora, e o Pacto das Cinzas perderá o rei por uma escolha só sua. Isso não pode ser desfeito."),
          do=['flag:kethra_sareth_burnt', 'esteem:cinder:-12', 'conscience:-1', 'grudge:+6', 'rumour:sareth_hollow']),
    ]),
    'prop': N(t("Then learn the brush. Left to right, and talk to him while you do it. He is easier when he is talked to.",
                "Então aprenda o pincel. Da esquerda para a direita, e converse com ele enquanto faz. Ele fica mais fácil quando conversam com ele."), end=True),
    'ask': N(t("She spits, and waits, and there is no hiss to wait for. Say it again, she says. Nobody has ever said it, and I want to hear how it sounds.",
               "Ela cospe, e espera, e não vem chiado nenhum. Diga de novo, ela fala. Ninguém nunca disse, e quero ouvir como soa."), [
        O(t("Let him finish.", "Deixe ele acabar."), 'ash', do=['flag:kethra_sareth_burnt', 'conscience:-3', 'esteem:cinder:-4', 'rumour:sareth_hollow'], weight='major'),
        O(t("No. Forget I spoke.", "Não. Esqueça que eu falei."), 'prop', do=['flag:kethra_sareth_propped']),
    ]),
    'ash': N(t("He comes down quietly, from the shoulders, the way a log settles in a grate. Kethra kneels and puts her hand in what is left, and it is still warm. What burns, she says, and cannot finish it.",
               "Ele desaba em silêncio, a partir dos ombros, como lenha assentando na grelha. Kethra se ajoelha e põe a mão no que sobrou, e ainda está morno. O que arde, ela diz, e não consegue terminar."), end=True, speaker='narrator'),
}, tags=['char:kethra', 'faction:cinder', 'arc:3', 'kind:arc', 'needs:flag:seen_kethra_2']))

SCENES.append(S('kethra_4a', 'kethra', {
    'start': N(t("The chair is empty and they have found out. Nine smithies want a king, four want my head, and one wants to know who gets paid on Friday. She spits. You broke it. You say how it is set.",
                 "A cadeira está vazia e eles descobriram. Nove forjas querem um rei, quatro querem a minha cabeça e uma quer saber quem recebe na sexta. Ela cospe. Você quebrou. Você diz como se encaixa."), [
        O(t("Rule them. In your own name.", "Governe. No seu nome."), 'crown', do=['flag:kethra_holds_pact', 'esteem:cinder:+6', 'conscience:+1'], weight='major'),
        O(t("Let the smithies choose, every one with a voice.", "Que as forjas escolham, cada uma com uma voz."), 'council', do=['flag:kethra_council', 'esteem:cinder:+3', 'conscience:-2'], weight='major'),
        O(t("[Esteem] Stop. When did you last sleep?", "[Estima] Pare. Quando você dormiu pela última vez?"), 'sleep', if_=['esteem>=25'], show=True,
          why=t("[Esteem 25] she does not take that question from just anyone", "[Estima 25] ela não aceita essa pergunta de qualquer um")),
    ]),
    'crown': N(t("Then no chair. I will rule standing. A person who sits there long enough gets propped.",
                 "Então sem cadeira. Governo de pé. Quem senta ali por tempo demais acaba escorado."), end=True),
    'council': N(t("They will argue for a century. She thinks about it. Good. A thing that argues is alive.",
                   "Vão discutir por um século. Ela pensa. Bom. Coisa que discute está viva."), end=True),
    'sleep': N(t("Three years. She does not spit. Somebody had to hear if he called.",
                 "Três anos. Ela não cospe. Alguém tinha que ouvir se ele chamasse."), [
        O(t("Sleep. I will watch the fire.", "Durma. Eu olho o fogo."), 'watch', do=['give:noctis:cinder_opal_band*1', 'conscience:-2', 'esteem:cinder:+5']),
        O(t("Nobody will call now. Get up and rule.", "Ninguém vai chamar agora. Levante e governe."), 'crown', do=['flag:kethra_holds_pact', 'conscience:+2']),
    ]),
    'watch': N(t("In the morning there is a band of opal beside you and no note. The coals have been banked by someone who knows how.",
                 "De manhã há uma aliança de opala ao seu lado e nenhum bilhete. As brasas foram abafadas por alguém que sabe como."), end=True, speaker='narrator'),
}, tags=['char:kethra', 'faction:cinder', 'arc:4a', 'kind:arc', 'needs:flag:seen_kethra_3', 'needs:flag:kethra_sareth_burnt']))

SCENES.append(S('kethra_4b', 'kethra', {
    'start': N(t("Feast of the Forges. You stand on his left and she on his right, and you each have a hand under an arm. Sareth is expected to raise a cup to the hall, and he has begun to shed.",
                 "Festa das Forjas. Você está à esquerda dele e ela à direita, cada um com uma mão debaixo de um braço. Esperam que Sareth erga um cálice ao salão, e ele começou a esfarelar."), [
        O(t("Raise his arm for him.", "Erguer o braço por ele."), 'raise', do=['conscience:+2', 'esteem:cinder:+4']),
        O(t("Raise your own cup first, loudly, and take every eye.", "Erguer antes o seu cálice, fazendo barulho, e roubar todos os olhares."), 'toast', do=['esteem:cinder:+2']),
        O(t("[Blood Puppet] Make him stand up by himself.", "[Marionete de Sangue] Fazer com que ele se levante sozinho."), 'puppet', if_=['art:blood_puppet'], show=True,
          why=t("[Blood Puppet] you need the art", "[Marionete de Sangue] você precisa da arte")),
    ], speaker='narrator'),
    'raise': N(t("Listen to them cheer. We are very good at this, you and I, and I would give a great deal to be worse at it.",
                 "Escute esse aplauso. Somos muito bons nisso, você e eu, e eu daria tanto para sermos piores."), end=True),
    'toast': N(t("They laugh at you and love it, and nobody sees the king lose two fingers into his lap. She has them in her sleeve before the song ends.",
                 "Riem de você e adoram, e ninguém vê o rei perder dois dedos no colo. Ela já os guardou na manga antes de a música acabar."), end=True, speaker='narrator'),
    'puppet': N(t("He stands. The hall roars. And in the roar, with his mouth against your ear, the king says one word, which is please.",
                  "Ele se levanta. O salão urra. E no meio do urro, com a boca colada no seu ouvido, o rei diz uma palavra, que é por favor."), [
        O(t("Sit him down again and say nothing.", "Sentá-lo de novo e não dizer nada."), 'raise', do=['conscience:+3', 'grudge:+3']),
        O(t("Tell Kethra what he said.", "Contar a Kethra o que ele disse."), 'told', do=['conscience:-2', 'esteem:cinder:-3']),
    ], speaker='narrator'),
    'told': N(t("So he has said it to you as well. He says it to me every week, while I wind him for court. I had so hoped it was a fault in the runes.",
                "Então disse a você também. Ele diz a mim toda semana, enquanto dou corda nele para a corte. Eu torcia tanto para ser defeito nas runas."), end=True),
}, tags=['char:kethra', 'faction:cinder', 'arc:4b', 'kind:arc', 'needs:flag:seen_kethra_3', 'needs:flag:kethra_sareth_propped']))
