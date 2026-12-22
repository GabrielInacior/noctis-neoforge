"""Story threads of Acts III to V (docs/LORE.md, 'Story depth round'): the Register of Lamps (infiltration), the Hospice night (siege),
the Deserters (escort), the Last Boat (a moral choice that costs either way), the Bell That Rings Itself (a haunted-place mystery solved
from the books of the monastery), the Cradle's Rent (Gehena), the last crossing of the Ferryman (Limiar), and the five Reckonings
(the Dawn, the Packs, House Vesper, the Courts of Gehena, the Compact). Opened by br.noctis.Story (wired:story) or by the Limiar's
meetings (wired:place)."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


def o(en, pt, go, *do, w='minor', if_=(), show=None, confirm=None):
    return O(t(en, pt), go, if_=list(if_), do=list(do), weight=w, show=bool(show), why=t(*show) if show else None, confirm=t(*confirm) if confirm else None)


def n(en, pt, opts=(), end=False, who=None):
    return N(t(en, pt), list(opts), end=end, speaker=who)


SCENES = []
CAST = {
    'odile': ('Odile Pryce, chancery clerk', 'vesper', 'keeps the Register of Lamps at Vesper Manor; exact, tired, and loyal to the ledger rather than the House'),
    'wilf': ('Private Wilf Ashby', 'dawn', 'a deserter of the Order who is more frightened of his own conscience than of the rope'),
    'sabine': ('Mother Sabine', 'penitent', 'abbess of the Penitent Monastery; gentle, stubborn, and owed a great many silences'),
}
FLAGS = {
    'reg_in_mask': 'The player entered the Vesper chancery under the Mask.',
    'reg_in_cellar': 'The player entered the Vesper chancery by the cellar.',
    'reg_in_writ': 'The player entered the Vesper chancery on an Order writ.',
    'reg_in_apron': 'The player entered the Vesper chancery in a clerk apron.',
    'reg_in': 'The player is inside the chancery of Vesper Manor.',
    'w_register_read': 'The player read the Register of Lamps: a lamp of thirteen panes, ground by Wick and Sons.',
    'reg_copied': 'The player copied the page of the Register and left it whole.',
    'reg_taken': 'The player took the page out of the Register of Lamps.',
    'reg_burned': 'The player burned the Register of Lamps.',
    'hos_night_asked': 'The player agreed to guard the Lantern Hospice for a night.',
    'hos_refused': 'The player refused Sister Cecily a night of guard.',
    'hos_held': 'The hospice stood through the night the player guarded it.',
    'hos_named': 'The player named the dead of the hospice night aloud.',
    'des_hid': 'The player agreed to carry four deserters out of the Order.',
    'des_reported': 'The player reported Private Wilf Ashby to the Order.',
    'des_sent_away': 'The player turned the deserters away.',
    'des_delivered': 'The deserters reached the Penitent Monastery alive.',
    'des_lied': 'The player lied to the Order about the four men.',
    'des_told': 'The player told the Order where the four men went.',
    'lb_token': 'The player holds the ferry token that came after the Last Boat.',
    'lb_saved': 'The player saved the unregistered ferry at Seraph Gate and was marked by the Order for it.',
    'lb_burned': 'The player let the Order burn the unregistered ferry at Seraph Gate.',
    'lb_pole': 'The player took the ferry pole themselves and crossed the river with the turned.',
    'bell_heard': 'The player heard the bell of the Penitent Monastery ring with nobody at the rope.',
    'bell_solved': 'The player named the ringer of the Penitent Monastery bell correctly.',
    'bell_wrong': 'The player named the wrong ringer of the Penitent Monastery bell.',
    'bell_mercy': 'The player kept the ringer of the bell a secret.',
    'bell_told': 'The player told the abbess who the ringer was.',
    'cradle_told': 'The player told the donors of the Cradle what is taken from them.',
    'cradle_clause': 'The player wrote a reading-back clause into the donors contract in Gehena.',
    'cradle_left': 'The player left the donors of the Cradle as they were.',
    'ferryman_released': 'The player told the Ferryman of the Limiar the word, and he lowered the oar.',
    'ferryman_kept': 'The player did not tell the Ferryman of the Limiar the word.',
    'turn_dawn_open': 'The Dawn Order decided to open its gates to the player.',
    'turn_dawn_shut': 'The Dawn Order decided to close its gates to the player.',
    'turn_dawn_hunted': 'The Dawn Order decided to hunt the player.',
    'turn_pack_kin': 'The Packs call the player kin.',
    'turn_pack_guest': 'The Packs call the player a guest, and no more.',
    'turn_pack_outcast': 'The Packs call the player outcast.',
    'turn_vesper_ally': 'House Vesper decided to be the ally of the player.',
    'turn_vesper_debtor': 'House Vesper decided to treat the player as a debtor.',
    'turn_vesper_enemy': 'House Vesper decided to be the enemy of the player.',
    'turn_gehena_court': 'The Courts of Gehena seated the player at table.',
    'turn_gehena_tolerated': 'The Courts of Gehena tolerate the player.',
    'turn_gehena_banned': 'The Courts of Gehena closed their gates to the player.',
    'turn_compact_whole': 'The Compact answered the player before their Corona was whole, and kept faith.',
    'turn_compact_fear': 'The Compact answered the player before their Corona was whole, and was afraid.',
}
RIPPLES = {}
RUMOURS = {
    'register_burned': ('They say somebody burned the Register of Lamps in the chancery at Vesper Manor, and that the clerk was found sitting beside the ashes, calmly, with her pen.',
                        'Dizem que alguém queimou o Registro de Lampiões na chancelaria do Solar Vesper, e que a escrivã foi achada sentada ao lado das cinzas, calma, com a pena na mão.'),
    'last_boat_saved': ('A ferry that was meant to burn at Seraph Gate crossed in the night with all its passengers. The Order has a very long list of suspects, and they are all tall.',
                        'Uma balsa que devia queimar no Portão Seráfico atravessou de noite com todos os passageiros. A Ordem tem uma lista bem longa de suspeitos, e todos são altos.'),
    'last_boat_burned': ('The unregistered ferry at Seraph Gate burned at dawn. The Order says it was a lawful act. Nobody on the bank wanted to be the first to say it was not.',
                         'A balsa sem registro no Portão Seráfico queimou ao amanhecer. A Ordem diz que foi ato legal. Ninguém na margem quis ser o primeiro a dizer que não foi.'),
}

TOWN = ['kind:story', 'trigger:story', 'wired:story']

# ================================================================================================ the Register of Lamps
SCENES.append(S('reg_1', 'calliope', {
    'start': n("Vesper Manor keeps a Register of Lamps: who held Compact glass, who cut it, who was paid to forget it. It sits in the chancery, behind a clerk who dislikes me. I can get you in by the kitchen door, but after that you must look like somebody who has always been there.",
               "O Solar Vesper guarda um Registro de Lampiões: quem teve vidro do Pacto, quem o lapidou, quem foi pago para esquecer. Fica na chancelaria, atrás de uma escrivã que não gosta de mim. Ponho você para dentro pela porta da cozinha, mas depois precisa parecer alguém que sempre esteve ali.", [
        o("I will go in as one of the household. The Mask will hold.", "Entro como alguém da casa. A Máscara aguenta.", 'mask', 'flag:reg_in_mask', 'flag:reg_in', if_=['pact:vampire'], show=("[Vesper blood] only a vampire can wear the household's face", "[Sangue vesper] só um vampiro veste o rosto da casa")),
        o("I will go by the cellar. Nobody counts a wolf's footprints.", "Vou pela adega. Ninguém conta as pegadas de um lobo.", 'cellar', 'flag:reg_in_cellar', 'flag:reg_in', if_=['pact:werewolf'], show=("[Moon blood] only a wolf goes where the cellar goes", "[Sangue da lua] só um lobo vai por onde a adega leva")),
        o("I carry an Order seal. A clerk honours a writ.", "Levo o selo da Ordem. Escrivã respeita mandado.", 'writ', 'flag:reg_in_writ', 'flag:reg_in', if_=['pact:hunter'], show=("[Order seal] only a hunter carries one", "[Selo da Ordem] só um caçador carrega um")),
        o("Give me an apron and a plate to carry.", "Dê-me um avental e um prato para levar.", 'apron', 'flag:reg_in_apron', 'flag:reg_in'),
    ]),
    'mask': n("Then walk like the household walks: as if the corridor owed you an apology. Odile will look at your hands first. Keep them still.",
              "Então ande como a casa anda: como se o corredor lhe devesse desculpas. Odile vai olhar as suas mãos primeiro. Mantenha-as quietas.", end=True),
    'cellar': n("The cellar door has a bolt on the wrong side; somebody once kept a wolf in it, though not for long. Mind the third step, it complains.",
                "A porta da adega tem um ferrolho do lado errado; alguém já guardou um lobo ali, mas não por muito tempo. Cuidado com o terceiro degrau, ele reclama.", end=True),
    'writ': n("A writ from the Order, in a Vesper house. It is either very brave or very stupid, and Odile has never been able to tell those apart in a hunter.",
              "Um mandado da Ordem, numa casa vesper. Ou é muita coragem ou muita burrice, e Odile nunca soube distinguir uma da outra num caçador.", end=True),
    'apron': n("Take the left tray. It is always the left tray, and nobody has ever asked why. Do not speak unless somebody asks you the time.",
               "Pegue a bandeja da esquerda. É sempre a da esquerda, e ninguém nunca perguntou por quê. Não fale, a menos que perguntem as horas.", end=True),
}, tags=TOWN + ['char:calliope', 'where:site:vesper_manor', 'faction:vesper', 'arc:1', 'thread:register', 'needs:flag:w_hallam_asked', 'needs:!flag:w_register_read']))

SCENES.append(S('reg_2', 'odile', {
    'start': n("You are not on the rota. I have kept this rota for nineteen years, and the only person who has ever been on it who was not on it was the Prince's cat. State your business, and do not insult me with a plate.",
               "Você não está na escala. Mantenho esta escala há dezenove anos, e a única pessoa que já esteve nela sem estar foi o gato do Príncipe. Diga o que quer, e não me insulte com um prato.", [
        o("Calliope sent me about the lamp oil.", "Calliope me mandou por causa do óleo dos lampiões.", 'oil'),
        o("I am here to read the Register. Stand aside.", "Vim ler o Registro. Afaste-se.", 'stand', if_=['esteem>=25'], show=("[Standing] House Vesper must esteem you (25)", "[Prestígio] a Casa Vesper precisa estimar você (25)")),
        o("Read it to me, then. You must know it by heart.", "Leia-o para mim, então. Você deve saber de cor.", 'recite'),
    ]),
    'oil': n("Calliope does not buy lamp oil. Calliope buys things that burn quietly. But you are here, and I have eaten nothing since dawn, and one of us in this room should do something unwise. Page eleven. Be quick.",
             "Calliope não compra óleo de lampião. Calliope compra coisas que queimam em silêncio. Mas você está aqui, não comi nada desde o amanhecer, e alguém nesta sala deve fazer uma imprudência. Página onze. Seja rápido.", [
        o("Read page eleven.", "Ler a página onze.", 'book'),
    ]),
    'stand': n("The House esteems you, and the House is not here. I am. But I have also read what the Compact did to the Judges before they were the Judges, and I know when to look at the ceiling. Page eleven.",
               "A Casa o estima, e a Casa não está aqui. Eu estou. Mas também li o que o Pacto fez aos Juízes antes de serem Juízes, e sei quando olhar para o teto. Página onze.", [
        o("Read page eleven.", "Ler a página onze.", 'book'),
    ]),
    'recite': n("I know it by heart because nobody else can bear to. Eleven: one lamp, thirteen panes, ground by Wick and Sons of Candle Street, delivered under seal to the chair with no name, receipt signed by the bearer. Do not ask who signed; the signature has never looked the same twice.",
                "Sei de cor porque ninguém mais suporta. Onze: um lampião, treze lâminas, lapidado por Wick e Filhos da Rua da Vela, entregue sob selo à cadeira sem nome, recibo assinado pela portadora. Não pergunte quem assinou; a assinatura nunca é igual duas vezes.", [
        o("Show me the page.", "Mostre-me a página.", 'book'),
    ]),
    'book': n("The page is thin and brown, turned so often it has a seam: Wick and Sons, a lamp of thirteen panes, delivered, signed for: I. C. Below, in another ink, added by someone who could not bear to leave it: She asked for a window.",
              "A página é fina e marrom, dobrada de tanto virar: Wick e Filhos, um lampião de treze lâminas, entregue, assinado: I. C. Abaixo, em outra tinta, de alguém que não suportou deixar assim: Ela pediu uma janela.", [
        o("Copy the page, and leave the Register whole.", "Copiar a página e deixar o Registro inteiro.", 'copied', 'flag:w_register_read', 'flag:reg_copied', 'esteem:vesper:+4', w='major'),
        o("Tear the page out. It is evidence, and nobody should hold it.", "Arrancar a página. É prova, e ninguém deve guardá-la.", 'taken', 'flag:w_register_read', 'flag:reg_taken', 'esteem:vesper:-8', 'grudge:+8', w='major'),
        o("Burn the Register. Six hundred years of forgetting should end somewhere.", "Queimar o Registro. Seiscentos anos de esquecimento têm de acabar em algum lugar.", 'burned', 'flag:w_register_read', 'flag:reg_burned', 'esteem:vesper:-15', 'conscience:+2', 'rumour:register_burned', 'realm:vesper:dawn:-4', w='defining',
          confirm=("Odile will remember you, and so will the House.", "Odile se lembrará de você, e a Casa também.")),
    ]),
    'copied': n("You copy the page by candlelight, letter for letter, including the ink that changes. Odile watches you do it and says nothing, which is, from her, an opinion. Take it. And do not tell Calliope I let you.",
                "Você copia a página à luz de vela, letra por letra, inclusive a tinta que muda. Odile o observa e não diz nada, o que, vindo dela, é uma opinião. Leve. E não conte a Calliope que eu deixei.", end=True),
    'taken': n("The paper tears like a small animal crying, and Odile stands very straight. I will be dismissed for this, she says, in a perfectly reasonable voice. I noticed you did not ask whether I minded.",
               "O papel rasga como um bicho pequeno gritando, e Odile fica muito ereta. Serei demitida por isso, diz, com uma voz perfeitamente razoável. Reparei que você não perguntou se eu me importava.", end=True),
    'burned': n("The Register of Lamps burns slowly, the way thick paper does, with a smell of lavender and tallow. Odile does not stop you. She sits down beside it with her pen and writes, in the margin of the last unburned page, the date, and your height.",
                "O Registro de Lampiões queima devagar, como o papel grosso, com cheiro de lavanda e sebo. Odile não o impede. Senta-se ao lado dele com a pena e escreve, na margem da última página que sobrou, a data e a sua altura.", end=True),
}, tags=TOWN + ['char:odile', 'where:site:vesper_manor', 'faction:vesper', 'arc:2', 'thread:register', 'needs:flag:reg_in', 'needs:!flag:w_register_read']))

SCENES.append(S('reg_3', 'calliope', {
    'start': n("You have the look of somebody who has read a page they cannot unread. Tell me nothing. I deal in things that burn quietly, and I would prefer not to be asked to remember this in the morning.",
               "Você tem a cara de quem leu uma página que não pode des-ler. Não me conte nada. Eu negocio coisas que queimam em silêncio, e prefiro não ter de lembrar disto de manhã.", [
        o("I copied it and left it whole.", "Copiei e deixei inteiro.", 'copied', if_=['flag:reg_copied']),
        o("I took the page.", "Levei a página.", 'taken', if_=['flag:reg_taken']),
        o("I burned the Register.", "Queimei o Registro.", 'burned', if_=['flag:reg_burned']),
        o("Nothing. I was never here.", "Nada. Nunca estive aqui.", 'nothing'),
    ]),
    'nothing': n("Good. That is the only sentence anybody in this House has ever said with real conviction. I will write it in the book.",
                 "Bom. É a única frase que alguém nesta Casa já disse com convicção de verdade. Vou escrevê-la no livro.", end=True),
    'copied': n("Clean. Quiet. You will go far, or you will be poisoned by a very polite person. Both are the same career. The House owes you nothing, and does not mind.",
                "Limpo. Silencioso. Você vai longe, ou será envenenado por alguém muito educado. As duas coisas são a mesma carreira. A Casa não lhe deve nada, e não se importa.", end=True),
    'taken': n("A missing page is louder than a burned book: a burned book is an accident, a missing page an accusation. The House will hunt you as it hunts a debt, and I will not stand in the way. Mind the third step.",
               "Uma página faltando faz mais barulho que um livro queimado: livro queimado é acidente, página faltando é acusação. A Casa vai atrás de você como de uma dívida, e eu não vou ficar no caminho. Cuidado com o terceiro degrau.", end=True),
    'burned': n("You do not know what you have done; neither do I, and I am a little in awe. The House will call it a fire in the east wing, with straight faces. I am afraid I will have to start liking you.",
                "Você não sabe o que fez; eu também não, e estou um pouco admirada. A Casa vai dizer, de cara séria, que foi um incêndio na ala leste. Receio que vou ter de começar a gostar de você.", end=True),
}, tags=TOWN + ['char:calliope', 'where:site:vesper_manor', 'faction:vesper', 'arc:3', 'thread:register', 'needs:flag:w_register_read']))

# ================================================================================================ the Hospice night (siege defence)
SCENES.append(S('hos_1', 'cecily', {
    'start': n("At dusk the others will come, not the turned, the ones who think a ward of the sick is a pantry. I have nine beds, forty-one lanterns on the wall, and a sergeant who has decided to be elsewhere. Will you stand at the door tonight?",
               "Ao anoitecer virão os outros, não os transformados, os que acham que uma ala de doentes é uma despensa. Tenho nove leitos, quarenta e uma lanternas na parede e um sargento que decidiu estar em outro lugar. Você fica na porta esta noite?", [
        o("I will stand at the door.", "Fico na porta.", 'yes', 'quest.start:defence', 'flag:hos_night_asked', 'esteem:dawn:+6', w='major'),
        o("It is not my war.", "Não é a minha guerra.", 'no', 'flag:hos_refused', 'conscience:-1', 'esteem:dawn:-3'),
        o("Why you? Why this ward?", "Por que você? Por que esta ala?", 'why'),
    ]),
    'why': n("Because nobody else will count them, a lantern for each who walks out alive. It is a small thing, and I am the only one in three counties who does it. If I stop, the roll stops, and it is as if none of them ever left.",
             "Porque ninguém mais vai contá-los, uma lanterna para cada um que sai vivo. É uma coisa pequena, e sou a única em três condados que a faz. Se eu parar, o rol para, e é como se nenhum deles tivesse saído.", [
        o("I will stand at the door.", "Fico na porta.", 'yes', 'quest.start:defence', 'flag:hos_night_asked', 'esteem:dawn:+6', w='major'),
        o("I am sorry. No.", "Sinto muito. Não.", 'no', 'flag:hos_refused', 'conscience:-1', 'esteem:dawn:-3'),
    ]),
    'yes': n("Thank you; take the lamp by the door. Blue means they have entered the garden. If it goes out, leave it, come in and sit with the beds, and I have never needed to say that twice.",
             "Obrigada; pegue o lampião da porta. Azul quer dizer que entraram no jardim. Se apagar, largue-o, entre e fique com os leitos, e nunca precisei dizer isso duas vezes.", end=True),
    'no': n("No. Of course. I will light one for you anyway, at the end of the wall, for the night you decide otherwise.",
            "Não. Claro. Acendo uma para você mesmo assim, no fim da parede, para a noite em que decidir diferente.", end=True),
}, tags=TOWN + ['char:cecily', 'where:site:lantern_hospice', 'faction:dawn', 'arc:1', 'thread:hospice_night', 'needs:flag:w_lamp_given', 'needs:!flag:hos_night_asked', 'needs:!flag:hos_refused']))

SCENES.append(S('hos_2', 'cecily', {
    'start': n("It is morning, and the wall is the same: forty-one lanterns, nine beds, all breathing. Last night I was sure it would be forty. I counted the lamps twice, thinking I had miscounted.",
               "É de manhã, e a parede é a mesma: quarenta e uma lanternas, nove leitos, todos respirando. Ontem à noite eu tinha certeza de que seriam quarenta. Contei os lampiões duas vezes, achando que tinha errado.", [
        o("The door held. We did not lose anyone.", "A porta aguentou. Não perdemos ninguém.", 'held', 'flag:hos_held'),
        o("Say the names of those the door held back.", "Diga os nomes dos que a porta deteve.", 'named', 'flag:hos_named', 'flag:hos_held', 'conscience:-1', w='major'),
    ]),
    'held': n("Then there is a lantern to light; give me the wick. No, somebody lit it from your lamp while you watched the door. It is the highest honour I know how to give, and you will understand later.",
              "Então há uma lanterna para acender; dê-me o pavio. Não, alguém a acendeu do seu lampião enquanto você olhava a porta. É a maior honra que sei dar, e você vai entender depois.", end=True),
    'named': n("You say the names and she writes: they came in the dark and did not get through, the ward was nine beds, and one is a child of seven who has not woken. I will light a lantern for each as if they had walked. It does no harm to be generous with light.",
               "Você diz os nomes e ela escreve: vieram no escuro e não passaram, a ala era de nove leitos, e um é uma criança de sete anos que não acordou. Acenderei uma lanterna para cada um como se tivessem saído andando. Não faz mal ser generosa com a luz.", end=True),
}, tags=TOWN + ['char:cecily', 'where:site:lantern_hospice', 'faction:dawn', 'arc:2', 'thread:hospice_night', 'needs:flag:hos_night_asked', 'needs:quest:defence=COMPLETED', 'needs:!flag:hos_held']))

SCENES.append(S('hos_2b', 'cecily', {
    'start': n("The door fell at the third hour: seven of the nine are alive, and the roll is shorter by two. I lit their lanterns anyway, because I never learned how to stop. You owe me nothing, only yourself a morning, so go and have one.",
               "A porta caiu na terceira hora: sete dos nove estão vivos, e o rol ficou menor por dois. Acendi as lanternas deles mesmo assim, porque nunca aprendi a parar. Você não me deve nada, só uma manhã a si, então vá.", [
        o("I will carry them too.", "Vou carregá-los também.", 'carry', 'flag:hos_named', 'conscience:-1'),
        o("I am sorry.", "Sinto muito.", 'carry'),
        o("Put out their two lanterns. The roll should be true.", "Apague as duas lanternas. O rol precisa dizer a verdade.", 'true'),
    ], who='cecily'),
    'true': n("She holds the snuffer a long while before she uses it. It is true, she says, and I will not thank you for it tonight.",
        "Ela segura o apagador por muito tempo antes de usar. É verdade, diz, e não vou lhe agradecer por isso esta noite.", end=True, who='cecily'),
    'carry': n("Then you will know what the lanterns are for. They are not for the living. They are a way of telling the dead they were counted.",
               "Então você saberá para que servem as lanternas. Não são para os vivos. São uma maneira de dizer aos mortos que foram contados.", end=True, who='cecily'),
}, tags=TOWN + ['char:cecily', 'where:site:lantern_hospice', 'faction:dawn', 'arc:2b', 'thread:hospice_night', 'needs:flag:hos_night_asked', 'needs:quest:defence=FAILED', 'needs:!flag:hos_held', 'needs:!flag:hos_named']))

# ================================================================================================ the Deserters (escort)
SCENES.append(S('des_1', 'wilf', {
    'start': n("I am Private Ashby, about to commit an offence: four of us were told to burn a barn with people in it, and did not. On the penitent road there is a gate, and a woman who does not ask what you have done. Will you walk us to it?",
               "Sou o soldado Ashby, prestes a cometer uma infração: mandaram nós quatro queimar um celeiro com gente dentro, e não queimamos. Na estrada dos penitentes há um portão, e uma mulher que não pergunta o que se fez. Você nos acompanha até lá?", [
        o("I will walk you there.", "Eu levo vocês.", 'carry', 'quest.start:escort', 'flag:des_hid', 'esteem:dawn:-6', 'esteem:penitent:+6', 'realm:dawn:penitent:-3', w='major'),
        o("You are deserters. I will report you.", "Vocês são desertores. Vou denunciá-los.", 'report', 'flag:des_reported', 'esteem:dawn:+8', 'conscience:-2', 'grudge:+4', w='defining',
          confirm=("They will be taken before sundown.", "Eles serão levados antes do pôr do sol.")),
        o("Go. I did not see you.", "Vão. Eu não vi vocês.", 'away', 'flag:des_sent_away', 'conscience:-1'),
    ]),
    'carry': n("The road is two days if nobody looks at us. The sergeant has a list. I have taken the liberty of being on it already.",
               "A estrada leva dois dias se ninguém olhar para nós. O sargento tem uma lista. Tomei a liberdade de já estar nela.", end=True),
    'report': n("He does not argue. He takes off his gauntlets and puts them on the step, side by side, the way the Order teaches the recruits to leave their shoes. Thank you for being honest, he says, and for the first time he is not frightened at all.",
                "Ele não discute. Tira as manoplas e as põe no degrau, lado a lado, como a Ordem ensina os recrutas a deixar os sapatos. Obrigado por ser honesto, diz, e pela primeira vez não tem medo algum.", end=True),
    'away': n("Bless you, he says, and then, remembering where he is, Excuse me. He goes. There is a smell of woodsmoke where four men were, and the gate across the road has been left unlocked.",
              "Deus lhe pague, diz, e depois, lembrando onde está, Perdão. Ele vai. Há cheiro de lenha onde quatro homens estavam, e o portão da estrada foi deixado sem tranca.", end=True),
}, tags=TOWN + ['char:wilf', 'where:site:dawn_bastion', 'faction:dawn', 'arc:1', 'thread:deserters', 'needs:level>=18', 'needs:!flag:des_hid', 'needs:!flag:des_reported', 'needs:!flag:des_sent_away']))

SCENES.append(S('des_2', 'sabine', {
    'start': n("Four men, the youngest nineteen and two days without sleep. You brought them the long way, not by the road? Good, we have a cellar that has hidden worse than soldiers.",
               "Quatro homens, o mais novo com dezenove anos e há dois dias sem dormir. Trouxe-os pelo caminho longo, não pela estrada? Bom, temos uma adega que já escondeu coisa pior que soldados.", [
        o("They will need work. And a new name each.", "Vão precisar de trabalho. E um nome novo cada um.", 'work', 'flag:des_delivered', 'esteem:penitent:+8'),
        o("What does the monastery want in return?", "O que o mosteiro quer em troca?", 'price'),
        o("Where is the nineteen-year-old?", "Onde está o de dezenove anos?", 'boy', 'flag:des_delivered'),
    ], who='sabine'),
    'price': n("Silence, as every house of ours wants it: you will say you never saw them, to anyone who asks. It is hard to hear after doing something brave. But it is the only bargain we know.",
               "Silêncio, como toda casa nossa quer: você dirá que nunca os viu, a quem perguntar. É duro ouvir isso depois de um ato de coragem. Mas é o único trato que conhecemos.", [
        o("Done.", "Combinado.", 'work', 'flag:des_delivered', 'esteem:penitent:+8'),
    ], who='sabine'),
    'work': n("They will scrub the cloister, and learn to keep bees, and one of them will, in six years, be the best bellringer we have ever had. I do not say this to comfort you. I say it because the Order has never once counted what its deserters become.",
              "Vão esfregar o claustro, e aprender a cuidar de abelhas, e um deles será, daqui a seis anos, o melhor sineiro que já tivemos. Não digo por consolo. Digo porque a Ordem nunca contou o que os desertores se tornam.", end=True, who='sabine'),
    'boy': n("Asleep in the loft above the bakery, a loaf under each arm, and still asking whether he will be hanged. We tell him the bread is for that, the kindest lie we have.",
             "Dormindo no sótão sobre a padaria, um pão debaixo de cada braço, e ainda perguntando se vai ser enforcado. Dizemos que o pão é para isso, a mentira mais gentil que temos.", end=True, who='sabine'),
}, tags=TOWN + ['char:sabine', 'where:site:penitent_monastery', 'faction:penitent', 'arc:2', 'thread:deserters', 'needs:flag:des_hid', 'needs:quest:escort=COMPLETED']))

SCENES.append(S('des_3', 'wilf', {
    'start': n("The Captain wants a word, and I am in no position to want one. Four men did not come back to the bastion, and you were seen on the penitent road. I am to ask what you know and write it down.",
               "O Capitão quer uma palavra, e eu já não estou em posição de querer nada. Quatro homens não voltaram ao bastião, e viram você na estrada dos penitentes. Devo perguntar o que sabe e anotar.", [
        o("I know nothing. I never saw them.", "Não sei de nada. Nunca os vi.", 'lie', 'flag:des_lied', 'esteem:dawn:-2', 'conscience:-1', 'esteem:penitent:+2'),
        o("They went to the penitent monastery.", "Foram para o mosteiro dos penitentes.", 'told', 'flag:des_told', 'esteem:dawn:+10', 'esteem:penitent:-12', 'conscience:-3', 'realm:dawn:penitent:-8', w='major'),
        o("Four men did not come back because the Order did not deserve them.", "Quatro homens não voltaram porque a Ordem não os merecia.", 'defiant', 'esteem:dawn:-8', 'conscience:+1', 'flag:des_lied'),
    ], who='wilf'),
    'lie': n("I wrote down, He saw nothing, and looked at it for some time. It has a good sound. If anyone asks, I wrote it in a very fine hand.",
             "Anotei: Não viu nada, e fiquei olhando um tempo. Tem um bom som. Se alguém perguntar, escrevi com letra muito bonita.", end=True, who='wilf'),
    'told': n("I write it down with a very steady hand, which frightens me. By the end of the week the Order will ride on the penitents, Mother Sabine will open the gate to them as to everyone, and there will be an inquiry. You did this correctly, by the Rule; remember that afterward.",
              "Anoto com a mão muito firme, o que me assusta. Até o fim da semana a Ordem cavalgará contra os penitentes, Madre Sabine abrirá o portão como abre para todos, e haverá inquérito. Você fez isso corretamente, pela Regra; lembre disso depois.", end=True, who='wilf'),
    'defiant': n("He looks at the page, then at the Order's seal, and very slowly folds the page in half. I have never heard a private say that before, he says without looking up. I shall have to think of a reason why I did not hear it.",
                 "Ele olha a página, depois o selo da Ordem, e bem devagar dobra a folha ao meio. Nunca ouvi um soldado dizer isso, diz sem levantar os olhos. Terei de pensar num motivo para não ter ouvido.", end=True, who='wilf'),
}, tags=TOWN + ['char:wilf', 'where:site:dawn_bastion', 'faction:dawn', 'arc:3', 'thread:deserters', 'needs:flag:des_delivered', 'needs:!flag:des_lied', 'needs:!flag:des_told']))

# ================================================================================================ the Last Boat (moral choice)
SCENES.append(S('lb_1', 'narrator', {
    'start': n("At Seraph Gate one flat, tarred, unregistered ferry crosses the river, for the Order licenses no boat it did not build. Tonight it carries nineteen people, the turned, the sick and a child with a bandaged neck, and at dawn the Order will burn it with a short prayer. The stooped ferryman has not stopped looking at the water.",
               "No Portão Seráfico uma única balsa chata, calafetada e sem registro cruza o rio, pois a Ordem não licencia barco que não construiu. Esta noite leva dezenove pessoas, transformados, doentes e uma criança com o pescoço enfaixado, e ao amanhecer a Ordem a queimará com uma oração curta. O balseiro curvado não parou de olhar a água.", [
        o("Take the pole yourself and cross in the dark.", "Pegar o varejão e atravessar no escuro.", 'pole', 'flag:lb_pole', 'flag:lb_saved', 'esteem:dawn:-12', 'conscience:+3', 'rumour:last_boat_saved', 'realm:dawn:vesper:-5', w='defining',
          confirm=("The Order will know the shape of whoever did this.", "A Ordem conhecerá o vulto de quem fez isso.")),
        o("Swear to the Captain the boat is licensed, and buy the night.", "Jurar ao Capitão que a balsa é licenciada, e comprar a noite.", 'forge', 'flag:lb_saved', 'esteem:dawn:-6', 'conscience:-1', 'rumour:last_boat_saved', w='major', if_=['esteem>=25'], show=("[Standing] the Captain must esteem you (25)", "[Prestígio] o Capitão precisa estimar você (25)")),
        o("Let it burn. The Rule is the Rule.", "Deixar queimar. A Regra é a Regra.", 'burn', 'flag:lb_burned', 'esteem:dawn:+10', 'conscience:-4', 'rumour:last_boat_burned', w='defining',
          confirm=("You will stand on the bank and watch.", "Você ficará na margem e assistirá.")),
    ], who='narrator'),
    'pole': n("The river is wider in the dark than you had guessed, and colder, and the ferryman sits at the stern with his hands folded and does not say a word. On the far bank the child with the bandaged neck steps down, turns, and with great seriousness shakes your hand.",
              "O rio é mais largo no escuro do que você supunha, e mais frio, e o balseiro senta-se à popa com as mãos juntas e não diz uma palavra. Na outra margem a criança de pescoço enfaixado desce, se vira, e com grande seriedade aperta a sua mão.", end=True, who='narrator'),
    'forge': n("The Captain, a good reader, studies your face for a long time and decides to be a poor one. The boat sails at midnight. In the morning the Order wonders aloud why his inkwell was moved, and nobody can say.",
               "O Capitão, que lê bem, estuda o seu rosto por muito tempo e decide ler mal. A balsa parte à meia-noite. De manhã a Ordem se pergunta em voz alta por que o tinteiro dele mudou de lugar, e ninguém sabe dizer.", end=True, who='narrator'),
    'burn': n("It burns at dawn with a short prayer and a smell of tar. The ferryman stands waist-deep with open hands, and the Order lets him be, because a burning man need not be burned twice. Nobody on the bank can meet your eye, and you see that this is the Order's real discipline.",
              "Queima ao amanhecer com uma oração curta e cheiro de piche. O balseiro fica na água até a cintura, de mãos abertas, e a Ordem o deixa, porque um homem em chamas não precisa ser queimado duas vezes. Ninguém na margem aguenta encarar você, e você vê que essa é a verdadeira disciplina da Ordem.", end=True, who='narrator'),
}, tags=TOWN + ['where:site:seraph_gate', 'faction:dawn', 'arc:1', 'thread:last_boat', 'needs:level>=30', 'needs:!flag:lb_saved', 'needs:!flag:lb_burned']))

SCENES.append(S('lb_2', 'narrator', {
    'start': n("A week after the ferry, a ferry token you did not put there lies on your table, old, stamped, worn smooth by many palms. On one side is the woman's hand holding a lamp that you saw in the glass. On the other, scratched with a nail: It is not the boat they owe, it is the crossing.",
               "Uma semana depois da balsa há na sua mesa uma ficha de balsa que você não pôs ali, antiga, estampada, gasta por muitas palmas. De um lado, a mão de mulher com a lamparina que você viu no vidro. Do outro, riscado com uma unha: Não é o barco que devem, é a travessia.", [
        o("Keep the token.", "Guardar a ficha.", 'keep', 'give:minecraft:gold_ingot*1', 'flag:lb_token'),
        o("Leave it on the table.", "Deixá-la na mesa.", 'left', 'flag:lb_token'),
    ], who='narrator'),
    'left': n("You do not touch it. By morning it has not moved, and it is still warm, like a fare nobody has come to collect.",
        "Você não toca nela. De manhã ela não saiu do lugar, e continua quente, como uma passagem que ninguém veio cobrar.", end=True, who='narrator'),
    'keep': n("It is warm. It stays warm for a very long time. You do not know who left it, but you suspect it was left by somebody who has crossed more rivers than a river should be asked to carry.",
              "Está quente. Fica quente por muito tempo. Você não sabe quem a deixou, mas suspeita que foi alguém que cruzou mais rios do que um rio deveria ser obrigado a carregar.", end=True, who='narrator'),
}, tags=TOWN + ['where:site:seraph_gate', 'faction:dawn', 'arc:2', 'thread:last_boat', 'needs:flag:lb_saved', 'needs:!flag:lb_token']))

# ================================================================================================ the Bell That Rings Itself (haunted-place mystery)
SCENES.append(S('bell_1', 'gideon', {
    'start': n("You heard it, then, the great bell at three every night this month, with nobody at the rope. The brothers say it is the founder, rung back from the dead. But ghosts are not punctual, and somebody is.",
               "Então você ouviu, o sino grande às três, toda noite deste mês, sem ninguém na corda. Os irmãos dizem que é o fundador, tocando do além. Mas fantasma não é pontual, e alguém é.", [
        o("Tell me what you have seen.", "Diga o que você viu.", 'seen', 'flag:bell_heard'),
        o("I will read what the monastery keeps. Where are the books?", "Vou ler o que o mosteiro guarda. Onde estão os livros?", 'books', 'flag:bell_heard'),
    ], who='gideon'),
    'seen': n("The rope is dry, the tower door barred from inside, and I have counted the sleeping bellringer's breath. Yet every morning the belfry sill has candle-ends nobody in this house can afford to burn. Somebody is keeping a vigil there.",
              "A corda está seca, a porta da torre trancada por dentro, e contei a respiração do sineiro dormindo. Mas toda manhã há no parapeito tocos de vela que ninguém nesta casa pode pagar. Alguém faz vigília ali.", [
        o("Where are the books?", "Onde estão os livros?", 'books'),
        o("I will sit up in the tower tonight.", "Vou passar a noite na torre.", 'vigil'),
    ], who='gideon'),
    'vigil': n("Not before you know what you are waiting for. Read the bursar's candle ledger, the visitors' book in the guest-hall, then the founder's diary and the one-piece glass in the chapel, in that order.",
        "Não antes de saber o que está esperando. Leia o livro de velas do tesoureiro, o livro de visitas na hospedaria, depois o diário do fundador e o vitral de uma peça só na capela, nessa ordem.", end=True, who='gideon'),
    'books': n("A ledger of candles bought, kept by the bursar; the visitors' book in the guest-hall; then the founder's diary and the chapel's one-piece stained glass, which I never could read. Read them in that order. The answer is in the gaps.",
               "Um livro de velas compradas, do tesoureiro; o livro de visitas, na hospedaria; depois o diário do fundador e o vitral de uma peça só na capela, que nunca consegui ler. Leia nessa ordem. A resposta está nas lacunas.", end=True, who='gideon'),
}, tags=TOWN + ['char:gideon', 'where:site:penitent_monastery', 'faction:penitent', 'arc:1', 'thread:bell', 'needs:level>=20', 'needs:!flag:bell_solved', 'needs:!flag:bell_wrong']))

SCENES.append(S('bell_2', 'gideon', {
    'start': n("You have read them, so tell me who rings the bell at the third hour. I will not say whether you are right. Whoever is right has to live with it, and it will be you.",
               "Você leu, então me diga quem toca o sino na terceira hora. Não direi se acertou. Quem acertar terá de viver com isso, e será você.", [
        o("The bursar, who buys the candles and has the key to the tower.", "O tesoureiro, que compra as velas e tem a chave da torre.", 'wrong', 'flag:bell_wrong'),
        o("The founder, rung back from the dead.", "O fundador, tocado do além.", 'wrong', 'flag:bell_wrong'),
        o("The novice Piers. He signed the visitors' book as his own mother.", "O noviço Piers. Assinou o livro de visitas com o nome da própria mãe.", 'right', 'flag:bell_solved'),
    ], who='gideon'),
    'wrong': n("I do not say you are wrong, only that the bursar has been in the infirmary since Saint Aldis, and the founder keeps no hours. We shall go on hearing the bell. I am sorry; it is a hard puzzle, and I have had it a month.",
               "Não digo que errou, só que o tesoureiro está na enfermaria desde a festa de Santa Aldis, e o fundador não tem horário. Continuaremos ouvindo o sino. Sinto muito; é um enigma duro, e estou com ele há um mês.", end=True, who='gideon'),
    'right': n("Then you read the visitors' book as I did not: a child's unjoined letters writing a woman's name at the third hour. He comes at night to ring for her, who died in the winter infirmary, and nobody told him grief may be quiet. What will you do?",
               "Então você leu o livro de visitas como eu não li: letras soltas de criança escrevendo um nome de mulher, à terceira hora. Ele vem à noite tocar por ela, que morreu na enfermaria de inverno, e ninguém lhe disse que o luto pode ser silencioso. O que fará?", [
        o("Tell the abbess, and let her bring him in from the cold.", "Contar à abadessa, e deixar que ela o acolha.", 'told', 'flag:bell_told', 'esteem:penitent:+6', 'conscience:-1', w='major'),
        o("Say nothing. Let him ring, and ask the monks to leave the rope loose.", "Calar. Deixá-lo tocar, e pedir aos monges que deixem a corda frouxa.", 'mercy', 'flag:bell_mercy', 'conscience:+1', 'esteem:penitent:+4', w='major'),
    ], who='gideon'),
    'told': n("Mother Sabine sits with him on the belfry stair for an hour, and then they go down together, and nobody rings the bell again at the third hour. The monastery sleeps through the night for the first time in a month. It is a better outcome and a greater loss, and Gideon tells me, quietly, that he does not know which it is.",
              "Madre Sabine senta-se com ele na escada do campanário por uma hora, e depois descem juntos, e ninguém mais toca o sino à terceira hora. O mosteiro dorme a noite inteira pela primeira vez em um mês. É um desfecho melhor e uma perda maior, e Gideon me diz, baixinho, que não sabe qual dos dois.", end=True, who='gideon'),
    'mercy': n("The rope is left loose, with a small chair at the foot of the tower. The bell rings softly once a night, and the brothers say the founder is at peace. Gideon does not correct them; some mysteries are better solved than told.",
               "A corda fica frouxa, com uma cadeirinha ao pé da torre. O sino toca baixinho uma vez por noite, e os irmãos dizem que o fundador está em paz. Gideon não os corrige; alguns mistérios se guardam melhor resolvidos do que contados.", end=True, who='gideon'),
}, tags=TOWN + ['char:gideon', 'where:site:penitent_monastery', 'faction:penitent', 'arc:2', 'thread:bell', 'needs:flag:bell_heard', 'needs:!flag:bell_solved', 'needs:!flag:bell_wrong']))

# ================================================================================================ the Cradle's Rent (Gehena)
SCENES.append(S('cradle_1', 'tansy', {
    'start': n("Every season the donors sign a new paper, honoured guest, give, and by morning forget what the Court took; the Court calls it a courtesy. I count the petals, and there are more petals than donors. Somebody has been signing twice.",
               "Toda estação os doadores assinam um papel novo, visita ilustre, dão, e de manhã esquecem o que a Corte tomou; a Corte chama isso de cortesia. Eu conto as pétalas, e há mais pétalas do que doadores. Alguém tem assinado duas vezes.", [
        o("Tell the donors, in the morning, what was taken.", "Contar aos doadores, de manhã, o que foi tirado.", 'told', 'flag:cradle_told', 'esteem:thorns:-12', 'conscience:+3', 'realm:thorns:pale:-6', w='defining',
          confirm=("The Court will lose its willing, and it will remember who told them.", "A Corte perderá os dispostos, e se lembrará de quem lhes contou.")),
        o("Write a clause into the paper: the donor hears the sum read back before signing.", "Escrever uma cláusula no papel: o doador ouve a soma lida em voz alta antes de assinar.", 'clause', 'flag:cradle_clause', 'esteem:thorns:-4', 'esteem:pale:+6', 'realm:thorns:pale:+4', w='major'),
        o("It is the Court's custom. Let it stand.", "É o costume da Corte. Que fique.", 'leave', 'flag:cradle_left', 'esteem:thorns:+4', 'conscience:-2'),
    ], who='tansy'),
    'told': n("Tansy is silent a while, then lays on the table a petal with a name in a very small hand. It is my mother's, she says; she signed twice. I should like to be the one who tells her.",
              "Tansy fica calada um tempo, depois põe na mesa uma pétala com um nome em letra miúda. É o da minha mãe, diz; ela assinou duas vezes. Gostaria de ser eu a contar a ela.", end=True, who='tansy'),
    'clause': n("One sentence read aloud, the donor's name and the sum. Half will refuse, half will weep, and a few will thank you and sign anyway, which is what matters. The Court will call it an insult, the Pale will call it overdue.",
                "Uma frase lida em voz alta, o nome do doador e a soma. Metade recusará, metade chorará, e alguns agradecerão e assinarão mesmo assim, que é o que importa. A Corte chamará de insulto, os Pálidos, de atraso resolvido.", end=True, who='tansy'),
    'leave': n("Tansy puts the petals back in her pocket one at a time, with great precision, in the order she took them out. She does not look at you. I will keep counting, she says. Somebody should.",
               "Tansy guarda as pétalas de volta no bolso uma a uma, com muita precisão, na ordem em que as tirou. Não olha para você. Vou continuar contando, diz. Alguém deve.", end=True, who='tansy'),
}, tags=TOWN + ['char:tansy', 'where:realm:gehena', 'faction:thorns', 'arc:1', 'thread:cradle', 'needs:flag:w_shard_gehena', 'needs:level>=55', 'needs:!flag:cradle_told', 'needs:!flag:cradle_clause', 'needs:!flag:cradle_left']))

# ================================================================================================ the last crossing of the Ferryman (Limiar)
SCENES.append(S('ferryman_4', 'ferryman', {
    'start': n("You are carrying a name; I hear it as I hear a rope hum before it parts. I have asked every crossing since the world went to noon, and none has had it. Say it, if it is hers.",
               "Você carrega um nome; ouço como se ouve uma corda zumbir antes de arrebentar. Perguntei a cada travessia desde que o mundo foi para o meio-dia, e nenhuma o tinha. Diga, se for dela.", [
        o("Isbet Corrow. She sat in the chair, and she said enough.", "Isbet Corrow. Sentou-se na cadeira, e disse basta.", 'word', 'flag:ferryman_released', 'conscience:-2', w='major', if_=['flag:w_testimony_heard'], show=("[The testimony] you must have heard her in the Hall", "[O testemunho] você precisa tê-la ouvido no Salão")),
        o("I cannot say it yet.", "Ainda não posso dizer.", 'later', 'flag:ferryman_kept'),
    ], who='ferryman'),
    'word': n("He is silent a long time, then lays the oar across his knees, for the first time in six hundred years, and laughs softly, like a man told the joke was on him. She went out to see about a noise; she always said the door would be the last thing she answered. Thank you, the river is free.",
             "Ele fica em silêncio por muito tempo, depois pousa o remo sobre os joelhos, pela primeira vez em seiscentos anos, e ri baixinho, como quem descobre que a piada era com ele. Ela saiu para ver um barulho; sempre dizia que a porta seria a última coisa que atenderia. Obrigado, o rio está livre.", end=True, who='ferryman'),
    'later': n("Then say it when you can. The water is patient. It has only been waiting for six hundred years.",
               "Então diga quando puder. A água é paciente. Só esperou seiscentos anos.", end=True, who='ferryman'),
}, tags=['kind:limiar', 'trigger:enter_place', 'wired:place', 'char:ferryman', 'arc:4', 'needs:flag:seen_ferryman_3', 'needs:flag:w_name_true', 'needs:!flag:ferryman_released']))

# ================================================================================================ the five Reckonings
RECKONING = ['kind:story', 'trigger:story', 'wired:story', 'thread:turns']

SCENES.append(S('turn_dawn', 'beatrix', {
    'start': n("The Order has been talking about you, not in the way you would like. The Captain's ledger has given you a whole column instead of a line. I will read it, and you will tell me whether it is fair.",
               "A Ordem tem falado de você, e não do jeito que você gostaria. No livro-razão do Capitão, a sua linha virou uma coluna. Vou ler, e você me diz se é justa.", [
        o("The column is fair. Open the gate to me.", "A coluna é justa. Abra o portão para mim.", 'open', 'flag:turn_dawn_open', 'esteem:dawn:+10', if_=['esteem>=25'], show=("[Standing] the Order must esteem you (25)", "[Prestígio] a Ordem precisa estimar você (25)")),
        o("Close the gate. I will call when I need it.", "Feche o portão. Chamo quando precisar.", 'shut', 'flag:turn_dawn_shut', 'esteem:dawn:-4'),
        o("The Order may do as it likes.", "A Ordem que faça o que quiser.", 'hunted', 'flag:turn_dawn_hunted', 'esteem:dawn:-15', 'grudge:+10', 'realm:dawn:vesper:+4', w='major'),
    ], who='beatrix'),
    'open': n("Then the side gate is open to you, the one with the bell that does not ring. Carry the turned out of the Order's reach, or carry them in, and you will not be asked how. We keep our books clean by not looking at certain pages.",
              "Então o portão lateral está aberto para você, o do sino que não toca. Tire os transformados do alcance da Ordem, ou traga-os, e não perguntarão como. Mantemos nossos livros limpos não olhando certas páginas.", end=True, who='beatrix'),
    'shut': n("Then it is shut, politely: you may ask for what you need and we will refuse in writing. I was told to extend that courtesy to people the Order cannot decide about. Do not take it personally; it is a very long ledger.",
              "Então está fechado, com polidez: pode pedir o que precisar e recusaremos por escrito. Mandaram estender essa cortesia a quem a Ordem não consegue decidir. Não leve a mal; é um livro-razão muito longo.", end=True, who='beatrix'),
    'hunted': n("Then I am to tell you a hunt is ordered: nine nights, four hunters, none I would have chosen. I will not tell you where they will be. I once owed you a favour, and I have just spent it.",
                "Então devo avisar que uma caçada foi ordenada: nove noites, quatro caçadores, nenhum que eu escolheria. Não direi onde estarão. Eu lhe devia um favor, e acabo de gastá-lo.", end=True, who='beatrix'),
}, tags=RECKONING + ['char:beatrix', 'where:site:dawn_bastion', 'faction:dawn', 'arc:9', 'needs:level>=35', 'needs:flag:w_shard_over', 'needs:!flag:turn_dawn_open', 'needs:!flag:turn_dawn_shut', 'needs:!flag:turn_dawn_hunted']))

SCENES.append(S('turn_pack', 'sigrun', {
    'start': n("The moot met without you and voted, and I am to tell you the count before the moon is up. Seventeen wolves, thirty-one cubs, and an old woman who counts as three. It is not a close vote, only a heavy one.",
               "O moot se reuniu sem você e votou, e devo dizer a contagem antes de a lua subir. Dezessete lobos, trinta e um filhotes, e uma velha que conta por três. Não foi voto apertado, só pesado.", [
        o("Tell me. I will carry the count.", "Diga. Levo a contagem.", 'kin', 'flag:turn_pack_kin', 'esteem:frostfang:+12', if_=['esteem>=25'], show=("[Standing] the Packs must esteem you (25)", "[Prestígio] as Matilhas precisam estimar você (25)")),
        o("I want no place at the fire. A guest's place is enough.", "Não quero lugar na fogueira. Basta lugar de convidado.", 'guest', 'flag:turn_pack_guest', 'esteem:frostfang:+2'),
        o("Then it is war between us.", "Então é guerra entre nós.", 'outcast', 'flag:turn_pack_outcast', 'esteem:frostfang:-20', 'grudge:+12', 'realm:frostfang:vesper:+5', w='major'),
    ], who='sigrun'),
    'kin': n("Kin. They said it as a word, and then they said it as a count. You have a place at the fire, and a cub to answer for, and a name in the song, and the song is not kind to anybody. Mind the second verse.",
             "Parente. Disseram como palavra, e depois como contagem. Você tem lugar na fogueira, um filhote por quem responder, e um nome na canção, e a canção não é gentil com ninguém. Cuidado com a segunda estrofe.", end=True, who='sigrun'),
    'guest': n("A guest's place, then. You eat first and you sleep by the door and you do not speak at the moot. It is the oldest place the pack knows how to give, and it was made for exactly this: for somebody we do not yet know how to name.",
               "Lugar de convidado, então. Come primeiro, dorme perto da porta e não fala no moot. É o lugar mais antigo que a matilha sabe dar, e foi feito exatamente para isto: alguém que ainda não sabemos como nomear.", end=True, who='sigrun'),
    'outcast': n("She takes the pelt from her shoulders and lays it on the table, fur down, as one does for the dead. You will not be harmed on the road home, she says quietly, and that is the last courtesy. After that you are weather.",
                 "Ela tira a pele dos ombros e a põe na mesa, com o pelo para baixo, como se faz com os mortos. Você não será ferido no caminho de volta, diz baixo, e é a última cortesia. Depois disso você é tempo.", end=True, who='sigrun'),
}, tags=RECKONING + ['char:sigrun', 'where:town', 'faction:frostfang', 'arc:9', 'needs:level>=35', 'needs:flag:w_shard_limiar', 'needs:!flag:turn_pack_kin', 'needs:!flag:turn_pack_guest', 'needs:!flag:turn_pack_outcast']))

SCENES.append(S('turn_vesper', 'ottoline', {
    'start': n("The House has met, and you were third on the agenda, after the roof and the Prince's gout. The vote was close and well-mannered, and they will tell you in writing what you are to them. I will tell you first, because I prefer the sound of my own voice.",
               "A Casa se reuniu, e você foi o terceiro assunto da pauta, depois do telhado e da gota do Príncipe. A votação foi apertada e bem-educada, e vão lhe dizer por escrito o que você é para eles. Eu digo primeiro, porque prefiro o som da minha voz.", [
        o("An ally. The House has already written it.", "Aliado. A Casa já escreveu isso.", 'ally', 'flag:turn_vesper_ally', 'esteem:vesper:+10', if_=['esteem>=25'], show=("[Standing] the House must esteem you (25)", "[Prestígio] a Casa precisa estimar você (25)")),
        o("A debtor. Tell me the sum.", "Devedor. Diga-me a soma.", 'debtor', 'flag:turn_vesper_debtor', 'esteem:vesper:-2'),
        o("An enemy. I would rather know.", "Inimigo. Prefiro saber.", 'enemy', 'flag:turn_vesper_enemy', 'esteem:vesper:-18', 'grudge:+10', 'realm:vesper:dawn:-6', w='major'),
    ], who='ottoline'),
    'ally': n("An ally, which in this House means someone we will not poison without a very good reason and a second opinion. You will be seated at the high table, at the end, next to the draught. It is the seat they give those they trust and do not yet like.",
              "Aliado, que nesta Casa significa alguém que não envenenaremos sem uma boa razão e uma segunda opinião. Será sentado à mesa alta, na ponta, ao lado da corrente de ar. É o lugar que dão a quem confiam e ainda não gostam.", end=True, who='ottoline'),
    'debtor': n("The House keeps a ledger of everything, and you are in it as a debt. It will be called when it is useful. It is a very flexible kind of friendship; I do not recommend it, but I have grown fond of it.",
                "A Casa guarda um livro de tudo, e você está nele como dívida. Será cobrada quando for útil. É uma amizade muito flexível; não a recomendo, mas me afeiçoei a ela.", end=True, who='ottoline'),
    'enemy': n("An enemy, then. The House will be perfectly civil. It will send flowers to your funeral, and it will go on sending them for as long as you are dead. I want you to know that I voted against this, and that I do not expect it to make you feel any better.",
               "Inimigo, então. A Casa será perfeitamente civilizada. Mandará flores ao seu funeral, e continuará mandando enquanto você estiver morto. Quero que saiba que votei contra, e que não espero que isso o console.", end=True, who='ottoline'),
}, tags=RECKONING + ['char:ottoline', 'where:town', 'faction:vesper', 'arc:9', 'needs:level>=35', 'needs:flag:w_register_read', 'needs:!flag:turn_vesper_ally', 'needs:!flag:turn_vesper_debtor', 'needs:!flag:turn_vesper_enemy']))

SCENES.append(S('turn_gehena', 'tansy', {
    'start': n("The Courts have met in the Cradle, all of them, which has not happened since the last time somebody died. I am to tell you what they decided. I am small, and I carry things well, and I have been told not to cry in front of you. I shall try.",
               "As Cortes se reuniram no Berço, todas, o que não acontece desde a última vez que alguém morreu. Devo dizer o que decidiram. Sou pequena, e carrego bem as coisas, e me disseram para não chorar diante de você. Vou tentar.", [
        o("Tell me. I will sit at their table.", "Diga. Sento à mesa deles.", 'court', 'flag:turn_gehena_court', 'esteem:thorns:+10', 'esteem:pale:+10', if_=['esteem>=25'], show=("[Standing] the Courts must esteem you (25)", "[Prestígio] as Cortes precisam estimar você (25)")),
        o("Tell me. I will stand at the door.", "Diga. Fico na porta.", 'tolerated', 'flag:turn_gehena_tolerated'),
        o("Tell me. I will not stand at all.", "Diga. Não fico de pé em lugar nenhum.", 'banned', 'flag:turn_gehena_banned', 'esteem:thorns:-15', 'esteem:pale:-15', 'realm:thorns:pale:+6', w='major'),
    ], who='tansy'),
    'court': n("They said: let her sit. The Court of Thorns said it first, and then the Pale said it as though it had been their idea, and the Cinder said nothing, which is how the Cinder says yes. You are to sit at the end, by the door, where the draught keeps you honest.",
              "Disseram: que sente. A Corte de Espinhos disse primeiro, e depois os Pálidos disseram como se fosse ideia deles, e os Cinza não disseram nada, que é como os Cinza dizem sim. Você deve sentar no fim, perto da porta, onde a corrente de ar o mantém honesto.", end=True, who='tansy'),
    'tolerated': n("They said: let them stay, and let nobody ask what they are for. It is the kindest kind of tolerance, honoured guest. It is the kind you give a weather you cannot change.",
                   "Disseram: que fique, e que ninguém pergunte para que serve. É a mais gentil espécie de tolerância, visita ilustre. A que se dá a um tempo que não se pode mudar.", end=True, who='tansy'),
    'banned': n("They said together, in three voices, let her not come in, and the Pale lady's voice shook. The Cradle's gate is closed to you by unanimous vote, and I am to take the key from your hand. I am sorry, though I have not decided whether to say so out loud.",
                "Disseram juntos, em três vozes, que não entre, e a voz da dama Pálida tremeu. O portão do Berço se fechou para você por voto unânime, e devo tirar a chave da sua mão. Sinto muito, mas ainda não decidi se digo isso em voz alta.", end=True, who='tansy'),
}, tags=RECKONING + ['char:tansy', 'where:realm:gehena', 'faction:thorns', 'arc:9', 'needs:level>=55', 'needs:flag:w_shard_gehena', 'needs:!flag:turn_gehena_court', 'needs:!flag:turn_gehena_tolerated', 'needs:!flag:turn_gehena_banned']))

SCENES.append(S('turn_compact', 'echo', {
    'start': n("The Hall has noticed you, not the Elders, the way a house notices one step on the stair. I am to ask a single question and accept the answer without comment. Do you mean to finish what you started?",
               "O Salão reparou em você, não os Anciões, como uma casa repara num passo na escada. Mandaram fazer uma única pergunta e aceitar a resposta sem comentário. Você pretende terminar o que começou?", [
        o("Yes. All four of them. Whatever it costs.", "Sim. Os quatro. Custe o que custar.", 'whole', 'flag:turn_compact_whole', 'conscience:-1'),
        o("I do not know. I am afraid of what is under the glass.", "Não sei. Tenho medo do que há sob o vidro.", 'fear', 'flag:turn_compact_fear', 'conscience:+1'),
    ], who='echo'),
    'whole': n("Then the Hall will not be kind, but it will be fair. It has waited six hundred years for somebody to want the end of something. I will keep the lamps lit in the arms of the cross until you have done.",
               "Então o Salão não será gentil, mas será justo. Esperou seiscentos anos que alguém quisesse o fim de alguma coisa. Manterei os lampiões acesos nos braços da cruz até você terminar.", end=True, who='echo'),
    'fear': n("Good. It is the right answer, and the Hall has not heard it in so long that it does not know what to do. Take your time. Whatever is under the glass has been waiting longer than you have been afraid of it.",
              "Bom. É a resposta certa, e o Salão há tanto tempo não a ouve que não sabe o que fazer. Leve o tempo que precisar. O que está sob o vidro espera há mais tempo do que você tem medo dele.", end=True, who='echo'),
}, tags=RECKONING + ['where:hall', 'arc:9', 'needs:level>=20', 'needs:flag:w_pane_2', 'needs:!flag:turn_compact_whole', 'needs:!flag:turn_compact_fear']))

SCENES.append(S('ferryman_5', 'ferryman', {
    'start': n("You have sat in the Hall since I last asked, and the river is quieter when you stand on it. I will ask once more and never again, because I find I am afraid of the answer. Is it her name?",
               "Desde que perguntei, você se sentou no Salão, e o rio fica mais quieto quando você está nele. Pergunto mais uma vez e nunca mais, porque notei que tenho medo da resposta. É o nome dela?", [
        o("Isbet Corrow. She said enough, and she went out to see about a noise.", "Isbet Corrow. Ela disse basta, e saiu para ver um barulho.", 'word', 'flag:ferryman_released', 'conscience:-2', w='major'),
        o("I will not say it. Keep rowing.", "Não vou dizer. Continue remando.", 'silent'),
    ], who='ferryman'),
    'silent': n("He nods, not quite sorry, and takes up the oar. Then I will not ask again, he says, and the river goes on as it was.",
        "Ele assente, sem parecer de todo triste, e retoma o remo. Então não pergunto de novo, diz, e o rio segue como estava.", end=True, who='ferryman'),
    'word': n("He lays the oar across his knees, a thing he has not done in six hundred years, and he laughs, very softly. She always said the door would be the last thing she answered. Thank you. The river is free.",
              "Ele pousa o remo sobre os joelhos, coisa que não faz há seiscentos anos, e ri, bem baixinho. Ela sempre dizia que a porta seria a última coisa que atenderia. Obrigado. O rio está livre.", end=True, who='ferryman'),
}, tags=['kind:limiar', 'trigger:enter_place', 'wired:place', 'char:ferryman', 'arc:5', 'needs:flag:seen_ferryman_4', 'needs:flag:ferryman_kept', 'needs:flag:story_corona', 'needs:flag:w_name_true', 'needs:!flag:ferryman_released']))


# Gated choices: every scene shows at least one locked reply (docs/DIALOGUE.md). Appended, so option numbers above never move.
from dialogue_lib import N as _N, O as _O, T as _T  # noqa: E402


def _gate(sid, node, text, go, cond, why, do=(), weight='minor', reply=None, leave=None):
    nodes = next(s for s in SCENES if s['id'] == sid)['nodes']
    if leave:  # the node was an ending: it now waits for a last word
        nodes[node]['end'] = False
        nodes[node]['options'].append(_O(_T(leave), 'end'))
    if reply:
        nodes[go] = _N(_T(reply), end=True)
    nodes[node]['options'].append(_O(_T(text), go, if_=[cond], do=list(do), weight=weight, show=True, why=_T(why)))


_gate('reg_3', 'nothing', ('Except to kin: it is where it was, and only I have read it.', 'Menos entre parentes: está onde estava, e só eu li.'),
      'copied', 'line:vesper', ("[House Vesper] only a sworn Vesper speaks to her in kin's terms", '[Casa Vesper] só quem jurou à Casa fala como parente'), do=['flag:reg_copied'], leave=('[Leave.]', '[Sair.]'))
_gate('hos_1', 'start', ('I will bless the threshold and stand on it.', 'Vou benzer a soleira e ficar em cima dela.'),
      'yes', 'art:consecrate', ('[Consecrate] you have not learned it', '[Consagrar] você não aprendeu essa arte'), do=['quest.start:defence', 'flag:hos_night_asked', 'esteem:dawn:+6'], weight='major')
_gate('hos_2', 'start', ('And a lantern for the ones I put down at the door.', 'E uma lanterna para quem eu derrubei na porta.'),
      'named', 'conscience<=-3', ('[Conscience] you did not think to ask who was out there', '[Consciência] você nem pensou em quem estava lá fora'), do=['flag:hos_named', 'flag:hos_held', 'conscience:-1'], weight='major')
_gate('hos_2b', 'start', ('Hang mine for them, beside yours.', 'Pendurar a minha por eles, ao lado das suas.'),
      'carry', 'item:minecraft:lantern*1', ('[Lantern] you have none to hang', '[Lanterna] você não tem uma para pendurar'), do=['take:minecraft:lantern*1', 'flag:hos_named', 'conscience:-1'])
_gate('des_1', 'start', ("I know a way the sergeant's list does not cover. Walk behind me.", 'Sei um caminho fora da lista do sargento. Sigam atrás de mim.'),
      'carry', 'level>=30', ('[Blood Level 30] you have not lived enough of it', '[Nível de Sangue 30] ainda falta viver mais disso'), do=['quest.start:escort', 'flag:des_hid', 'esteem:dawn:-6', 'esteem:penitent:+6', 'realm:dawn:penitent:-3'], weight='major')
_gate('des_2', 'start', ('Bread for their first week. Put them to work.', 'Pão para a primeira semana. Ponha os quatro para trabalhar.'),
      'work', 'item:minecraft:bread*1', ('[Bread] you have nothing to leave with them', '[Pão] você não tem o que deixar com eles'), do=['take:minecraft:bread*1', 'flag:des_delivered', 'esteem:penitent:+8'])
_gate('des_3', 'start', ('Tell the Captain I vouch for the four, and will say no more.', 'Diga ao Capitão que respondo pelos quatro e não direi mais.'),
      'defiant', 'esteem>=25', ('[Esteem 25] the Order does not yet take your word as answer', '[Estima 25] a Ordem ainda não aceita a sua palavra'), do=['esteem:dawn:-8', 'conscience:+1', 'flag:des_lied'])
_gate('lb_2', 'start', ('Lay a fare of your own beside it, and leave both.', 'Pôr uma passagem sua ao lado e deixar as duas.'),
      'left', 'item:minecraft:gold_ingot*1', ('[Gold] you have no fare to set beside it', '[Ouro] você não tem passagem para pôr ao lado'), do=['take:minecraft:gold_ingot*1', 'flag:lb_token'])
_gate('bell_1', 'start', ('Bells do not ring themselves. Show me the sill.', 'Sino não toca sozinho. Mostre o parapeito.'),
      'seen', 'level>=30', ('[Blood Level 30] you have not lived enough of it', '[Nível de Sangue 30] ainda falta viver mais disso'), do=['flag:bell_heard'])
_gate('bell_2', 'start', ('Someone who misses her. The novice, Piers.', 'Alguém que sente falta dela. O noviço, Piers.'),
      'right', 'conscience<=-2', ('[Conscience] you have not learned to listen for who is grieving', '[Consciência] você ainda não aprendeu a ouvir quem está de luto'), do=['flag:bell_solved'])
_gate('cradle_1', 'start', ('Draft the clause with me. You know which line they skip.', 'Redija a cláusula comigo. Você sabe que linha pulam.'),
      'clause', 'esteem>=20', ('[Esteem 20] she would not trust you to draft it', '[Estima 20] ela não confiaria a redação a você'), do=['flag:cradle_clause', 'esteem:thorns:-4', 'esteem:pale:+6', 'realm:thorns:pale:+4'], weight='major')
_gate('turn_compact', 'start', ('I have seen what one costs. Ask it of all four, and yes.', 'Já vi o preço de um. Pergunte pelos quatro, e é sim.'),
      'whole', 'level>=45', ('[Blood Level 45] you have not lived enough of it', '[Nível de Sangue 45] ainda falta viver mais disso'), do=['flag:turn_compact_whole', 'conscience:-1'])
_gate('ferryman_5', 'start', ('Isbet Corrow. Go and see her; the river can wait for you.', 'Isbet Corrow. Vá vê-la; o rio pode esperar por você.'),
      'word', 'conscience<=-4', ('[Conscience] he would not believe you mean it kindly', '[Consciência] ele não acreditaria na sua boa intenção'), do=['flag:ferryman_released', 'conscience:-2'], weight='major')
