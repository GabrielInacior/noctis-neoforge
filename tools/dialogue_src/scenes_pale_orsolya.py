"""Pale Dynasty: the arc of Dowager Orsolya the Unhurried."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []
CAST = {'orsolya': ('Dowager Orsolya the Unhurried', 'pale', "Slow declaratives, no contractions, calls everyone child. Vael's mate and heir, drained and put to sleep; awake now, and patient.")}
FLAGS = {
    'orsolya_met': 'The player has sat in the room of stopped clocks with the Dowager.',
    'orsolya_presumed': 'The player named Vael at the first meeting before being invited to; she has not forgotten.',
    'orsolya_keeper_spared': 'The player robbed her tomb so that the blame could not fall on old Benedek, the keeper.',
    'orsolya_keeper_hanged': 'The player robbed her tomb the quick way and let old Benedek hang for it.',
    'orsolya_sworn': 'The player swore to help Orsolya take back what Vael took.',
    'orsolya_betrayed': 'The player sold the waking Dowager to Vael.',
    'orsolya_waiting': 'The player heard her secret and gave her neither an oath nor a betrayal.',
    'orsolya_knows_boats': 'The player told her about the ferrying of Pale deserters; she now counts the boats as hers.',
    'orsolya_buried': 'Days after the betrayal, Orsolya was put back in her tomb under iron.',
    'orsolya_scratching': 'Days after the player walked away from the sealed tomb, the keepers of the Necropolis hear scratching.',
    'orsolya_knows_debt': 'The player told her that House Vesper has sold its debts to the Cinder Pact.',
}
RIPPLES = {}
RUMOURS = {'orsolya_wakes': ("They say a clock is going again in the Ivory Keep, and that the Dowager ordered it wound.", "Dizem que há um relógio andando de novo na Fortaleza de Marfim, e que foi a Rainha-viúva quem mandou dar corda.")}

SCENES.append(S('orsolya_1', 'orsolya', {
    'start': N(t("Every clock in this room was stopped by my order, child, at the same minute. You may sit. You may not ask me the time.",
                 "Todos os relógios desta sala foram parados por ordem minha, criança, no mesmo minuto. Pode se sentar. Não pode me perguntar as horas."), [
        O(t("Then I will ask what happened at that minute.", "Então vou perguntar o que aconteceu naquele minuto."), 'minute'),
        O(t("Does Vael know you receive visitors?", "Vael sabe que a senhora recebe visitas?"), 'presume', do=['flag:orsolya_presumed', 'esteem:pale:-2'], weight='major'),
        O(t("[Gaze of Command] Meet her eyes and do not look away.", "[Olhar de Comando] Encará-la e não desviar."), 'gaze', if_=['art:gaze_of_command'], show=True,
          why=t("[Gaze of Command] you need the art", "[Olhar de Comando] você precisa da arte")),
        O(t("Sit, and say nothing at all.", "Sentar, e não dizer absolutamente nada."), 'silence', do=['esteem:pale:+2']),
    ]),
    'minute': N(t("Someone I loved finished a sentence. I have been considering my reply for two hundred and six years, and I should hate to be rushed.",
                  "Alguém que eu amava terminou uma frase. Há duzentos e seis anos estudo a resposta, e detestaria ser apressada."), [
        O(t("Then I hope it is a long reply.", "Então espero que seja uma resposta longa."), 'kept', do=['flag:orsolya_met', 'esteem:pale:+3']),
        O(t("Two centuries is a long time to lose an argument.", "Dois séculos é muito tempo para perder uma discussão."), 'barb', do=['flag:orsolya_met']),
    ]),
    'presume': N(t("You have said his name in my house before I said it. In a century you will understand why that was expensive, or you will be dust.",
                   "Você disse o nome dele na minha casa antes que eu o dissesse. Em um século vai entender por que isso saiu caro, ou será pó."), [
        O(t("Forgive the haste. I am young.", "Perdoe a pressa. Sou jovem."), 'kept', do=['flag:orsolya_met']),
        O(t("Put it on my account.", "Ponha na minha conta."), 'barb', do=['flag:orsolya_met', 'esteem:pale:-1']),
    ]),
    'gaze': N(t("A man tried that on me the year the Ivory Keep got its roof. He is the handle of the door you came in by. Try again when you are older than the door.",
                "Um homem tentou isso comigo no ano em que a Fortaleza de Marfim ganhou telhado. Ele é a maçaneta da porta por onde você entrou. Tente de novo quando for mais velho do que a porta."), [
        O(t("I will remember the door.", "Vou me lembrar da porta."), 'kept', do=['flag:orsolya_met', 'conscience:+1']),
        O(t("Leave while it is still a door.", "Sair enquanto ela ainda é porta."), 'end', do=['flag:orsolya_met', 'esteem:pale:-3']),
    ]),
    'silence': N(t("An hour. You sat an hour and offered me nothing, not even your opinion. It is the first gift anyone under three hundred has brought me.",
                   "Uma hora. Você ficou uma hora sentado e não me ofereceu nada, nem a sua opinião. É o primeiro presente que alguém com menos de trezentos anos me traz."), [
        O(t("I can bring another hour.", "Posso trazer outra hora."), 'kept', do=['flag:orsolya_met', 'esteem:pale:+2']),
        O(t("Then we are finished for today.", "Então terminamos por hoje."), 'end', do=['flag:orsolya_met']),
    ]),
    'kept': N(t("Come back when there is snow on the Mirror Lakes. I will have decided by then whether you are useful, which is kinder than deciding whether you are interesting.",
                "Volte quando houver neve nos Lagos-espelho. Até lá terei decidido se você é útil, o que é mais generoso do que decidir se é interessante."), end=True),
    'barb': N(t("Yes. A tongue on you. Keep it, child; I have a drawer of the ones that were not kept.",
                "Sim. Tem língua. Conserve-a, criança; guardo uma gaveta com as que não foram conservadas."), end=True),
}, tags=['char:orsolya', 'faction:pale', 'arc:1', 'kind:arc', 'needs:level>=55']))

SCENES.append(S('orsolya_2', 'orsolya', {
    'start': N(t("In the Pale Necropolis there is a tomb with my face on the lid. Under the pillow inside it there is a seal of white wax. I want it, child, and I cannot be seen visiting my own grave.",
                 "Na Necrópole Pálida há um túmulo com o meu rosto na tampa. Debaixo do travesseiro, lá dentro, há um selo de cera branca. Eu o quero, criança, e não posso ser vista visitando a minha própria cova."), [
        O(t("Who guards it?", "Quem o vigia?"), 'keeper'),
        O(t("Why is there a tomb if you are sitting here?", "Por que há um túmulo, se a senhora está sentada aqui?"), 'why'),
        O(t("I do not rob the dead. Not even talkative ones.", "Não roubo os mortos. Nem os que falam."), 'refused', do=['esteem:pale:-3']),
    ]),
    'why': N(t("It was thought convenient that I be mourned. The mourning was magnificent; I am told there were white horses.",
               "Julgou-se conveniente que eu fosse pranteada. O pranto foi magnífico; contam que havia cavalos brancos."), [
        O(t("And who guards it now?", "E quem o vigia agora?"), 'keeper'),
        O(t("I want no part of a lie that old.", "Não quero parte numa mentira tão velha."), 'refused', do=['esteem:pale:-2']),
    ]),
    'keeper': N(t("A mortal named Benedek. He has swept those steps for sixty-one years and brings my effigy violets on Sundays. If anything is missing in the morning, the Dynasty will hang him from the gate he oils.",
                  "Um mortal chamado Benedek. Varre aqueles degraus há sessenta e um anos e leva violetas à minha efígie aos domingos. Se faltar alguma coisa pela manhã, a Dinastia o enforcará no portão que ele mesmo lubrifica."), [
        O(t("I will make it look like grave robbers, while he drinks at his daughter's.", "Vai parecer coisa de ladrões, na noite em que ele bebe na casa da filha."), 'careful',
          do=['quest.start:relic', 'flag:orsolya_keeper_spared', 'conscience:-1'], weight='major'),
        O(t("Then Benedek hangs. You will have it tonight.", "Então Benedek vai à forca. A senhora o terá esta noite."), 'quick',
          do=['quest.start:relic', 'flag:orsolya_keeper_hanged', 'conscience:+2'], weight='major'),
        O(t("[Veil Silver] I will buy him a passage south first.", "[Prata do Véu] Antes, compro para ele uma passagem para o sul."), 'bought', if_=['item:noctis:veil_silver*6'], show=True,
          why=t("[Veil Silver] you need six to move an old man", "[Prata do Véu] são precisas seis para mover um velho"),
          do=['take:noctis:veil_silver*6', 'quest.start:relic', 'flag:orsolya_keeper_spared', 'esteem:pale:+2'], weight='major'),
    ]),
    'careful': N(t("You would spend a week to save a man who has perhaps four years left. How extravagant. I used to be extravagant.",
                   "Você gastaria uma semana para salvar um homem a quem restam, talvez, quatro anos. Que extravagância. Eu também já fui extravagante."), end=True),
    'quick': N(t("Efficient. When they cut him down, have someone take the violets out of his hand. I do not want to hear that he was holding them.",
                 "Eficiente. Quando o descerem da corda, mande alguém tirar as violetas da mão dele. Não quero ficar sabendo que ele as segurava."), end=True),
    'bought': N(t("Six coins of veil silver for a sweeper of steps. He will die in the sun, beside an orange tree, complaining. I find I am jealous.",
                  "Seis pratas do Véu por um varredor de degraus. Ele vai morrer ao sol, ao lado de uma laranjeira, reclamando. Descubro que tenho inveja."), end=True),
    'refused': N(t("Then you will not. I have waited two centuries for that seal. I can wait for someone with less conscience to be born.",
                   "Então não roubará. Espero por esse selo há dois séculos. Posso esperar que nasça alguém com menos consciência."), end=True),
}, tags=['char:orsolya', 'faction:pale', 'arc:2', 'kind:arc', 'needs:flag:seen_orsolya_1']))

SCENES.append(S('orsolya_3', 'orsolya', {
    'start': N(t("She breaks the white seal with her thumb, then unbuttons her collar. There are two marks on her throat, deep, and placed with the care of a man signing his name.",
                 "Ela quebra o selo branco com o polegar e desabotoa a gola. Há duas marcas no pescoço, fundas, postas com o cuidado de um homem assinando o próprio nome."), [
        O(t("Those are Vael's.", "São de Vael."), 'truth'),
        O(t("I did not ask to see that.", "Não pedi para ver isso."), 'truth', do=['conscience:-1']),
        O(t("[Strigoi] I know that bite. It is an heir's bite.", "[Strigoi] Conheço essa mordida. É mordida de herdeira."), 'truth', if_=['line:strigoi'], show=True,
          why=t("[Strigoi] only the Brood reads a bite like a letter", "[Strigoi] só a Ninhada lê uma mordida como se fosse carta"), do=['esteem:pale:+2']),
    ], speaker='narrator'),
    'truth': N(t("I was his wife and his named heir. On the night he feared I would outlive him he drank me to the last cup, very tenderly, and laid me down to sleep until he should have need of me. He has not needed me, child. I woke anyway.",
                 "Fui esposa dele e a herdeira que ele mesmo nomeou. Na noite em que temeu que eu lhe sobrevivesse, bebeu-me até o último cálice, com enorme ternura, e me pôs a dormir até que precisasse de mim. Ele não precisou, criança. Eu acordei mesmo assim."), [
        O(t("What do you want?", "O que a senhora quer?"), 'want'),
        O(t("Your people are leaving him already. Someone is rowing them out.", "O seu povo já o está abandonando. Alguém os tira daqui de barco."), 'boats', if_=['flag:thaddeus_ferries_pale'], show=True,
          why=t("[Deserters] you know nothing yet of who leaves the Dynasty", "[Desertores] você ainda não sabe nada de quem deixa a Dinastia"), do=['flag:orsolya_knows_boats', 'esteem:pale:+3']),
        O(t("Vesper has sold its debts to the Cinder. His flank is for sale.", "Vesper vendeu as dívidas às Cinzas. O flanco dele está à venda."), 'debt', if_=['flag:ottoline_debts_to_cinder'], show=True,
          why=t("[House Vesper] you have not seen the Seneschal's ledger", "[Casa Vesper] você não viu o livro da Senescal"), do=['flag:orsolya_knows_debt', 'esteem:pale:+3']),
    ]),
    'boats': N(t("Boats. How many in each, and on which nights, and do they weep. A woman may build a court out of people who have already chosen to leave another.",
                 "Barcos. Quantos em cada um, em que noites, e se choram. Uma mulher pode erguer uma corte com gente que já escolheu abandonar outra."), [
        O(t("Then tell me what you want of me.", "Então diga o que quer de mim."), 'want'),
    ]),
    'debt': N(t("So the velvet house is wearing borrowed velvet. When the Cinder calls in its paper, Vael will look west, and a man looking west does not count the coffins behind him.",
                "Então a casa de veludo anda de veludo emprestado. Quando as Cinzas cobrarem os papéis, Vael vai olhar para o oeste, e um homem que olha para o oeste não conta os caixões atrás de si."), [
        O(t("Then tell me what you want of me.", "Então diga o que quer de mim."), 'want'),
    ]),
    'want': N(t("I want to be in the room when he understands. It may take sixty years and it may take one, and I will need a friend with warm hands and a short memory. Choose what you are to me.",
                "Quero estar na sala quando ele entender. Pode levar sessenta anos, pode levar um, e vou precisar de um amigo de mãos quentes e memória curta. Escolha o que você será para mim."), [
        O(t("Yours. I swear it, for as long as it takes.", "Seu aliado. Eu juro, pelo tempo que levar."), 'sworn', do=['flag:orsolya_sworn', 'esteem:pale:+6', 'conscience:-1'], weight='major'),
        O(t("Neither friend nor enemy. I will keep the secret and nothing else.", "Nem amigo nem inimigo. Guardo o segredo, e só."), 'waiting', do=['flag:orsolya_waiting'], weight='major'),
        O(t("Vael's. He will pay more for this than you can.", "De Vael. Ele pagará por isto mais do que a senhora pode pagar."), 'sold', weight='defining',
          confirm=t("Orsolya will be put back in the dark by the man who killed her, on your word. This cannot be undone.",
                    "Orsolya será devolvida ao escuro pelo homem que a matou, por uma palavra sua. Isso não pode ser desfeito."),
          do=['flag:orsolya_betrayed', 'conscience:+3', 'esteem:pale:+4', 'give:noctis:veil_silver*12', 'ripple:2d:set_orsolya_buried']),
    ]),
    'sworn': N(t("Then we have begun. Go home and be unremarkable for a while. It is the most difficult thing I will ever ask of you.",
                 "Então começamos. Vá para casa e seja banal por uns tempos. É a coisa mais difícil que vou lhe pedir."), end=True),
    'waiting': N(t("A locked door that walks about. Very well. I shall ask again in a decade; do try to still be alive, it would be tiresome to repeat all this.",
                   "Uma porta trancada que anda por aí. Muito bem. Torno a perguntar numa década; procure continuar vivo, seria cansativo repetir tudo isto."), end=True),
    'sold': N(t("She does not raise her voice. She buttons her collar again, one button at a time, and when she has finished she says: I will remember you for exactly as long as he lives.",
                "Ela não levanta a voz. Abotoa a gola outra vez, um botão de cada vez, e quando termina diz: vou me lembrar de você exatamente enquanto ele viver."), end=True, speaker='narrator'),
}, tags=['char:orsolya', 'faction:pale', 'arc:3', 'kind:arc', 'needs:flag:seen_orsolya_2']))

SCENES.append(S('orsolya_4a', 'orsolya', {
    'start': N(t("One clock is going, child. You will have noticed it from the stairs. I allowed them to wind a single clock.",
                 "Um relógio está andando, criança. Você deve ter ouvido da escada. Permiti que dessem corda em um único relógio."), [
        O(t("What is it counting?", "O que ele está contando?"), 'count'),
        O(t("And Benedek?", "E Benedek?"), 'benedek', if_=['flag:orsolya_keeper_spared'], show=True,
          why=t("[Benedek] he was not there to be asked about", "[Benedek] já não há Benedek por quem perguntar")),
    ]),
    'benedek': N(t("He wrote. He has an orange tree and a grievance against it. He asks who will take the violets to the Dowager now, and I have sent a man, every Sunday, to take violets to me.",
                   "Ele escreveu. Tem uma laranjeira e uma queixa contra ela. Pergunta quem vai levar as violetas à Rainha-viúva, e eu mandei um homem, todos os domingos, levar violetas a mim."), [
        O(t("And the clock?", "E o relógio?"), 'count'),
    ]),
    'count': N(t("Forty-four houses of the Dynasty have sent me a glove, which is how we say yes. When the clock has gone round as many times as I slept, I will walk down to him. Name what you want for having been early.",
                 "Quarenta e quatro casas da Dinastia me mandaram uma luva, que é como dizemos sim. Quando o relógio tiver dado tantas voltas quantas eu dormi, desço até ele. Diga o que quer por ter chegado cedo."), [
        O(t("Something that will outlast me.", "Algo que dure mais do que eu."), 'ring', do=['give:noctis:veil_silver_ring*1', 'rumour:orsolya_wakes', 'esteem:pale:+5'], weight='major'),
        O(t("Teach me how you waited.", "Ensine-me como a senhora esperou."), 'lesson', do=['teach:deathless_sleep', 'rumour:orsolya_wakes'], weight='major'),
        O(t("Leave his people alive when it is over.", "Que o povo dele continue vivo quando acabar."), 'mercy', do=['conscience:-2', 'esteem:pale:+2', 'rumour:orsolya_wakes'], weight='major'),
    ]),
    'ring': N(t("Veil silver, from my wedding. It has already outlasted a marriage, a funeral and a king, although the king does not know it yet.",
                "Prata do Véu, do meu casamento. Já durou mais do que um matrimônio, um funeral e um rei, embora o rei ainda não saiba."), end=True),
    'lesson': N(t("Lie down. Let the heart go slower than your anger. When the anger has starved to death and you still remember why, you are ready to get up.",
                  "Deite-se. Deixe o coração bater mais devagar do que a raiva. Quando a raiva tiver morrido de fome e você ainda se lembrar do motivo, estará pronto para levantar."), end=True),
    'mercy': N(t("You ask for the only expensive thing in the room. Granted. I shall kill one man, child, and be thought weak for a hundred years.",
                 "Você pede a única coisa cara desta sala. Concedido. Matarei um homem só, criança, e passarei cem anos por fraca."), end=True),
}, tags=['char:orsolya', 'faction:pale', 'arc:4a', 'kind:arc', 'needs:flag:seen_orsolya_3', 'needs:flag:orsolya_sworn']))

SCENES.append(S('orsolya_4b', 'orsolya', {
    'start': N(t("The lid in the Necropolis has been closed with eight bands of iron, and the face carved on it has been recut to look more peaceful. From inside, unhurried, a voice says: you came to see if it held.",
                 "A tampa na Necrópole foi fechada com oito cintas de ferro, e o rosto esculpido nela foi retalhado para parecer mais sereno. De dentro, sem pressa, uma voz diz: você veio ver se aguentou."), [
        O(t("Does it hold?", "Aguenta?"), 'holds', do=['conscience:+1']),
        O(t("I am sorry.", "Eu sinto muito."), 'sorry'),
        O(t("[Mist Form] I could pass through that iron.", "[Forma de Névoa] Eu poderia atravessar esse ferro."), 'mist', if_=['art:mist_form'], show=True,
          why=t("[Mist Form] you need the art", "[Forma de Névoa] você precisa da arte")),
    ], speaker='narrator'),
    'holds': N(t("For now. Iron lasts three hundred years in a dry room. In a century you will understand, or you will be dust, and I confess that I have a preference.",
                 "Por enquanto. O ferro dura trezentos anos em sala seca. Em um século você vai entender, ou será pó, e confesso que tenho uma preferência."), end=True),
    'sorry': N(t("No. You are uneasy, which is cheaper. Come and be sorry again in fifty years, and I will tell you whether it has improved.",
                 "Não. Você está incomodado, o que sai mais barato. Venha sentir muito de novo daqui a cinquenta anos, e eu lhe digo se melhorou."), [
        O(t("Walk away.", "Ir embora."), 'end', do=['grudge:+3', 'ripple:5d:set_orsolya_scratching']),
        O(t("Then I will come in fifty years.", "Então venho daqui a cinquenta anos."), 'fifty'),
    ]),
    'mist': N(t("You could. And then you would be in here with me, and the dark is narrow, and I have not eaten since you sold me. Consider the offer at your leisure.",
                "Poderia. E então estaria aqui dentro comigo, e o escuro é estreito, e não como nada desde que você me vendeu. Considere a oferta com calma."), [
        O(t("Step back from the lid.", "Afastar-se da tampa."), 'end', do=['conscience:+1', 'grudge:+2']),
        O(t("Loosen one band of iron before you go.", "Afrouxar uma cinta de ferro antes de sair."), 'band', do=['conscience:-2', 'esteem:pale:-6'], weight='major'),
    ]),
    'band': N(t("One bolt turns under your fingers. From inside there is no thanks at all, only, after a long while, the sound of someone beginning to count.",
                "Um parafuso cede sob os seus dedos. De dentro não vem agradecimento algum, só, muito depois, o som de alguém começando a contar."), end=True, speaker='narrator'),
    'fifty': N(t("Then we have an appointment. Wear something you would like to be buried in.",
                 "Então temos hora marcada. Venha com a roupa com que gostaria de ser enterrado."), end=True),
}, tags=['char:orsolya', 'faction:pale', 'arc:4b', 'kind:arc', 'needs:flag:seen_orsolya_3', 'needs:flag:orsolya_betrayed']))

SCENES.append(S('orsolya_4c', 'orsolya', {
    'start': N(t("You kept it. I had spies listening for my name in nine taverns, child, and they have been profoundly bored. I am obliged to you, and I dislike the sensation.",
                 "Você guardou. Eu tinha espiões à escuta do meu nome em nove tavernas, criança, e eles passaram um tédio profundo. Estou em dívida com você, e a sensação me desagrada."), [
        O(t("Then pay it and be comfortable.", "Então pague e fique à vontade."), 'pay', do=['give:noctis:veil_silver*8', 'esteem:pale:+2']),
        O(t("I have changed my mind. I want in.", "Mudei de ideia. Quero entrar nisso."), 'join', if_=['esteem>=20'], show=True,
          why=t("[Esteem 20] she does not take oaths from strangers", "[Estima 20] ela não aceita juramento de estranhos"), do=['flag:orsolya_sworn', 'rumour:orsolya_wakes'], weight='major'),
        O(t("Owe me. I like you better that way.", "Fique devendo. Gosto mais da senhora assim."), 'owe', do=['conscience:+1', 'esteem:pale:+1']),
    ]),
    'pay': N(t("Eight. One for each tavern you did not speak in, less one for the evening you very nearly did.",
               "Oito. Uma por taverna em que você não falou, menos uma pela noite em que quase falou."), end=True),
    'join': N(t("Late, and by your own choosing. I was both, once. Sit down; we have a husband to outlive.",
                "Tarde, e por vontade própria. Já fui as duas coisas. Sente-se; temos um marido a quem sobreviver."), end=True),
    'owe': N(t("Then I shall owe you, and you shall have the singular misfortune of being the one person I must keep alive.",
               "Então ficarei devendo, e você terá o raro infortúnio de ser a única pessoa que sou obrigada a manter viva."), end=True),
}, tags=['char:orsolya', 'faction:pale', 'arc:4c', 'kind:arc', 'needs:flag:seen_orsolya_3', 'needs:flag:orsolya_waiting']))
