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
    'start': n("Vesper Manor keeps a Register of Lamps: who held Compact glass, who cut it, who was paid to forget it. It sits in the chancery behind a clerk who dislikes me. I can get you in by the kitchen door. After that you are on your own, and you must look like somebody who has always been there.",
               "O Solar Vesper guarda um Registro de Lampiões: quem teve vidro do Pacto, quem o lapidou, quem foi pago para esquecer. Fica na chancelaria, atrás de uma escrivã que não gosta de mim. Posso levá-lo até a porta da cozinha. Depois disso você se vira, e precisa parecer alguém que sempre esteve ali.", [
        o("I will go in as one of the household. The Mask will hold.", "Entro como alguém da casa. A Máscara aguenta.", 'mask', 'flag:reg_in_mask', 'flag:reg_in', if_=['pact:vampire'], show=("[Vesper blood] only a vampire can wear the household's face", "[Sangue vesper] só um vampiro veste o rosto da casa")),
        o("I will go by the cellar. Nobody counts a wolf's footprints.", "Vou pela adega. Ninguém conta as pegadas de um lobo.", 'cellar', 'flag:reg_in_cellar', 'flag:reg_in', if_=['pact:werewolf'], show=("[Moon blood] only a wolf goes where the cellar goes", "[Sangue da lua] só um lobo vai por onde a adega leva")),
        o("I carry an Order seal. A clerk honours a writ.", "Levo o selo da Ordem. Escrivã respeita mandado.", 'writ', 'flag:reg_in_writ', 'flag:reg_in', if_=['pact:hunter'], show=("[Order seal] only a hunter carries one", "[Selo da Ordem] só um caçador carrega um")),
        o("Give me an apron and a plate to carry.", "Dê-me um avental e um prato para levar.", 'apron', 'flag:reg_in_apron', 'flag:reg_in'),
    ]),
    'mask': n("Then walk like the household walks: as if the corridor owed you an apology. Odile will look at your hands first. Keep them still.",
              "Então ande como a casa anda: como se o corredor lhe devesse desculpas. Odile vai olhar as suas mãos primeiro. Mantenha-as quietas.", end=True),
    'cellar': n("The cellar door has a bolt on the wrong side. Somebody once kept a wolf in it. They did not keep him long. Mind the third step; it complains.",
                "A porta da adega tem um ferrolho do lado errado. Alguém já guardou um lobo ali. Não o guardou por muito tempo. Cuidado com o terceiro degrau; ele reclama.", end=True),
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
    'recite': n("I know it by heart because nobody else can bear to. Eleven: one lamp, thirteen panes, ground by Wick and Sons of Candle Street, delivered under seal to the chair with no name, receipt signed by the bearer. Do not ask me who signed. I have read the signature a thousand times and it has never looked the same.",
                "Sei de cor porque ninguém mais suporta. Onze: um lampião, treze lâminas, lapidado por Wick e Filhos da Rua da Vela, entregue sob selo à cadeira sem nome, recibo assinado pela portadora. Não pergunte quem assinou. Li a assinatura mil vezes e nunca é igual.", [
        o("Show me the page.", "Mostre-me a página.", 'book'),
    ]),
    'book': n("The page is thin, brown, and has been turned so often it has a seam. Wick and Sons. A lamp of thirteen panes. Delivered, signed for: I. C. And below, in a different ink, as if added later by someone who could not bear to leave it: She asked for a window.",
              "A página é fina, marrom, de tanto virar tem uma dobra. Wick e Filhos. Um lampião de treze lâminas. Entregue, assinado: I. C. E abaixo, em outra tinta, como se acrescentado depois por alguém que não suportou deixar assim: Ela pediu uma janela.", [
        o("Copy the page, and leave the Register whole.", "Copiar a página e deixar o Registro inteiro.", 'copied', 'flag:w_register_read', 'flag:reg_copied', 'esteem:vesper:+4', w='major'),
        o("Tear the page out. It is evidence, and nobody should hold it.", "Arrancar a página. É prova, e ninguém deve guardá-la.", 'taken', 'flag:w_register_read', 'flag:reg_taken', 'esteem:vesper:-8', 'grudge:+8', w='major'),
        o("Burn the Register. Six hundred years of forgetting should end somewhere.", "Queimar o Registro. Seiscentos anos de esquecimento têm de acabar em algum lugar.", 'burned', 'flag:w_register_read', 'flag:reg_burned', 'esteem:vesper:-15', 'conscience:+2', 'rumour:register_burned', 'realm:vesper:dawn:-4', w='defining',
          confirm=("Odile will remember you, and so will the House.", "Odile se lembrará de você, e a Casa também.")),
    ]),
    'copied': n("You copy the page by candlelight, letter for letter, including the ink that changes. Odile watches you do it and says nothing, which is, from her, an opinion. Take it. And do not tell Calliope I let you.",
                "Você copia a página à luz de vela, letra por letra, inclusive a tinta que muda. Odile o observa e não diz nada, o que, vindo dela, é uma opinião. Leve. E não conte a Calliope que eu deixei.", end=True),
    'taken': n("The paper tears with a sound like a small animal. Odile stands very straight. I will be dismissed for this, she says, in a perfectly reasonable voice. I want you to know I noticed that you did not ask me whether I minded.",
               "O papel rasga com um som de bicho pequeno. Odile fica muito ereta. Serei demitida por isso, diz, com uma voz perfeitamente razoável. Quero que saiba que reparei que você não me perguntou se eu me importava.", end=True),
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
    'taken': n("A missing page is a louder thing than a burned book. A burned book is an accident; a missing page is an accusation. The House will look for you in the way it looks for a debt, and I will not be standing in the way. Mind the third step.",
               "Uma página faltando é mais barulhenta que um livro queimado. Livro queimado é acidente; página faltando é acusação. A Casa vai procurá-lo como procura uma dívida, e eu não vou ficar no caminho. Cuidado com o terceiro degrau.", end=True),
    'burned': n("You do not know what you have done. Neither do I, and I am a little in awe. The House will say it was a fire in the east wing. They will do it with straight faces. I am afraid I will have to start liking you.",
                "Você não sabe o que fez. Eu também não, e estou um pouco admirada. A Casa dirá que foi um incêndio na ala leste. Dirá de cara séria. Receio que vou ter de começar a gostar de você.", end=True),
}, tags=TOWN + ['char:calliope', 'where:site:vesper_manor', 'faction:vesper', 'arc:3', 'thread:register', 'needs:flag:w_register_read']))

# ================================================================================================ the Hospice night (siege defence)
SCENES.append(S('hos_1', 'cecily', {
    'start': n("They will come at dusk. Not the turned; the others, the ones who think a ward of the sick is a pantry. I have nine beds and forty-one lanterns on the wall, and a sergeant who has decided to be elsewhere. Will you stand at the door tonight?",
               "Virão ao anoitecer. Não os transformados; os outros, os que acham que uma ala de doentes é uma despensa. Tenho nove leitos e quarenta e uma lanternas na parede, e um sargento que decidiu estar em outro lugar. Você fica na porta esta noite?", [
        o("I will stand at the door.", "Fico na porta.", 'yes', 'quest.start:defence', 'flag:hos_night_asked', 'esteem:dawn:+6', w='major'),
        o("It is not my war.", "Não é a minha guerra.", 'no', 'flag:hos_refused', 'conscience:-1', 'esteem:dawn:-3'),
        o("Why you? Why this ward?", "Por que você? Por que esta ala?", 'why'),
    ]),
    'why': n("Because nobody else will count them. A lantern for each who walks out alive. It is a very small thing to do, and I am the only person in three counties who does it. If I stop, the roll stops, and then it is as if none of them had ever left.",
             "Porque ninguém mais vai contá-los. Uma lanterna para cada um que sai vivo. É uma coisa pequena de se fazer, e sou a única em três condados que faz. Se eu parar, o rol para, e então é como se nenhum deles tivesse saído.", [
        o("I will stand at the door.", "Fico na porta.", 'yes', 'quest.start:defence', 'flag:hos_night_asked', 'esteem:dawn:+6', w='major'),
        o("I am sorry. No.", "Sinto muito. Não.", 'no', 'flag:hos_refused', 'conscience:-1', 'esteem:dawn:-3'),
    ]),
    'yes': n("Thank you. Take the lamp by the door. If it goes blue, they have entered the garden. If it goes out, you will have to leave it, and come in and sit with the beds. I have never needed to say that twice.",
             "Obrigada. Pegue o lampião da porta. Se ficar azul, entraram no jardim. Se apagar, você terá de largá-lo e entrar para ficar com os leitos. Nunca precisei dizer isso duas vezes.", end=True),
    'no': n("No. Of course. I will light one for you anyway, at the end of the wall, for the night you decide otherwise.",
            "Não. Claro. Acendo uma para você mesmo assim, no fim da parede, para a noite em que decidir diferente.", end=True),
}, tags=TOWN + ['char:cecily', 'where:site:lantern_hospice', 'faction:dawn', 'arc:1', 'thread:hospice_night', 'needs:flag:w_lamp_given', 'needs:!flag:hos_night_asked', 'needs:!flag:hos_refused']))

SCENES.append(S('hos_2', 'cecily', {
    'start': n("It is morning, and the wall is the same. Forty-one lanterns, nine beds, all breathing. Last night I was sure it would be forty. I counted the lamps twice because the first time I thought I had miscounted.",
               "É de manhã, e a parede é a mesma. Quarenta e uma lanternas, nove leitos, todos respirando. Ontem à noite eu tinha certeza de que seriam quarenta. Contei os lampiões duas vezes porque na primeira achei que tinha errado.", [
        o("The door held. We did not lose anyone.", "A porta aguentou. Não perdemos ninguém.", 'held', 'flag:hos_held'),
        o("Say the names of those the door held back.", "Diga os nomes dos que a porta deteve.", 'named', 'flag:hos_named', 'flag:hos_held', 'conscience:-1', w='major'),
    ]),
    'held': n("Then there is a lantern to light. Give me the wick. No; it is lit already. Somebody lit it from your lamp while you were looking at the door. You will understand, later, that this is the highest honour I know how to give.",
              "Então há uma lanterna para acender. Dê-me o pavio. Não; já está acesa. Alguém a acendeu do seu lampião enquanto você olhava para a porta. Você vai entender, depois, que é a maior honra que sei dar.", end=True),
    'named': n("You say them, and she writes. They were the ones who came in the dark and did not get through, and the ward was nine beds, and one of them is a child of seven who has not woken. I will light a lantern for each of them as if they had walked. It does no harm to be generous with light.",
               "Você diz os nomes, e ela escreve. Eram os que vieram no escuro e não passaram, e a ala era de nove leitos, e um deles é uma criança de sete anos que não acordou. Acenderei uma lanterna por cada um como se tivessem saído andando. Não faz mal ser generosa com a luz.", end=True),
}, tags=TOWN + ['char:cecily', 'where:site:lantern_hospice', 'faction:dawn', 'arc:2', 'thread:hospice_night', 'needs:flag:hos_night_asked', 'needs:quest:defence=COMPLETED', 'needs:!flag:hos_held']))

SCENES.append(S('hos_2b', 'cecily', {
    'start': n("The door fell at the third hour. Seven of the nine are alive, and the roll is shorter by two, and I have lit the lanterns for them anyway, because I have never learned how to stop. You do not owe me a debt. You owe yourself a morning. Go and have one.",
               "A porta caiu na terceira hora. Sete dos nove estão vivos, o rol ficou menor por dois, e acendi as lanternas deles mesmo assim, porque nunca aprendi a parar. Você não me deve uma dívida. Deve uma manhã a si mesmo. Vá ter uma.", [
        o("I will carry them too.", "Vou carregá-los também.", 'carry', 'flag:hos_named', 'conscience:-1'),
        o("I am sorry.", "Sinto muito.", 'carry'),
    ], who='cecily'),
    'carry': n("Then you will know what the lanterns are for. They are not for the living. They are a way of telling the dead they were counted.",
               "Então você saberá para que servem as lanternas. Não são para os vivos. São uma maneira de dizer aos mortos que foram contados.", end=True, who='cecily'),
}, tags=TOWN + ['char:cecily', 'where:site:lantern_hospice', 'faction:dawn', 'arc:2b', 'thread:hospice_night', 'needs:flag:hos_night_asked', 'needs:quest:defence=FAILED', 'needs:!flag:hos_held', 'needs:!flag:hos_named']))

# ================================================================================================ the Deserters (escort)
SCENES.append(S('des_1', 'wilf', {
    'start': n("I am Private Ashby, and I am about to commit an offence. Four of us. We were told to burn a barn with people in it, and we did not. There is a gate at the penitent road, and a woman there who does not ask what you have done. Will you walk us to it?",
               "Sou o soldado Ashby, e estou prestes a cometer uma infração. Somos quatro. Mandaram queimar um celeiro com gente dentro, e não queimamos. Há um portão na estrada dos penitentes, e uma mulher lá que não pergunta o que você fez. Você nos acompanha até ele?", [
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
    'start': n("Four men, and the youngest is nineteen and has not slept for two days. You brought them the long way, did you? Not by the road. Good. We have a cellar that has hidden worse than soldiers.",
               "Quatro homens, e o mais novo tem dezenove anos e não dorme há dois dias. Trouxe-os pelo caminho longo, não foi? Não pela estrada. Bem. Temos uma adega que já escondeu coisa pior que soldados.", [
        o("They will need work. And a new name each.", "Vão precisar de trabalho. E um nome novo cada um.", 'work', 'flag:des_delivered', 'esteem:penitent:+8'),
        o("What does the monastery want in return?", "O que o mosteiro quer em troca?", 'price'),
        o("Where is the nineteen-year-old?", "Onde está o de dezenove anos?", 'boy', 'flag:des_delivered'),
    ], who='sabine'),
    'price': n("Silence, the way every house of ours wants silence. You will say you never saw them, to anyone who asks. That is a hard thing to be told when you have just done a brave thing. But it is the only bargain we know.",
               "Silêncio, como toda casa nossa quer silêncio. Você dirá que nunca os viu, a quem perguntar. É duro ouvir isso depois de ter feito algo corajoso. Mas é o único trato que conhecemos.", [
        o("Done.", "Combinado.", 'work', 'flag:des_delivered', 'esteem:penitent:+8'),
    ], who='sabine'),
    'work': n("They will scrub the cloister, and learn to keep bees, and one of them will, in six years, be the best bellringer we have ever had. I do not say this to comfort you. I say it because the Order has never once counted what its deserters become.",
              "Vão esfregar o claustro, e aprender a cuidar de abelhas, e um deles será, daqui a seis anos, o melhor sineiro que já tivemos. Não digo para consolá-lo. Digo porque a Ordem nunca contou o que os desertores se tornam.", end=True, who='sabine'),
    'boy': n("Asleep in the loft above the bakery, with a loaf under each arm. He keeps asking whether he will be hanged. We tell him the bread is for that. It is the kindest lie we have.",
             "Dormindo no sótão sobre a padaria, com um pão debaixo de cada braço. Fica perguntando se vai ser enforcado. Dizemos que o pão é para isso. É a mentira mais gentil que temos.", end=True, who='sabine'),
}, tags=TOWN + ['char:sabine', 'where:site:penitent_monastery', 'faction:penitent', 'arc:2', 'thread:deserters', 'needs:flag:des_hid', 'needs:quest:escort=COMPLETED']))

SCENES.append(S('des_3', 'wilf', {
    'start': n("The Captain wants a word, and so do I, and I am no longer in a position to want one. Four men did not come back to the bastion. You were seen on the penitent road. I am to ask what you know, and I am to write it down.",
               "O Capitão quer uma palavra, e eu também, e já não estou em posição de querer nada. Quatro homens não voltaram ao bastião. Viram você na estrada dos penitentes. Devo perguntar o que sabe, e anotar.", [
        o("I know nothing. I never saw them.", "Não sei de nada. Nunca os vi.", 'lie', 'flag:des_lied', 'esteem:dawn:-2', 'conscience:-1', 'esteem:penitent:+2'),
        o("They went to the penitent monastery.", "Foram para o mosteiro dos penitentes.", 'told', 'flag:des_told', 'esteem:dawn:+10', 'esteem:penitent:-12', 'conscience:-3', 'realm:dawn:penitent:-8', w='major'),
        o("Four men did not come back because the Order did not deserve them.", "Quatro homens não voltaram porque a Ordem não os merecia.", 'defiant', 'esteem:dawn:-8', 'conscience:+1', 'flag:des_lied'),
    ], who='wilf'),
    'lie': n("I wrote down, He saw nothing. I looked at it for some time. It has a good sound. If anyone asks, I wrote it in a very fine hand.",
             "Anotei: Não viu nada. Fiquei olhando um tempo. Tem um bom som. Se alguém perguntar, escrevi com letra muito bonita.", end=True, who='wilf'),
    'told': n("I write it down. My hand is very steady, which frightens me. The Order will ride on the penitents by the end of the week, and Mother Sabine will open the gate to them, as she opens it to everyone, and there will be an inquiry. You did this correctly, by the Rule. Remember that, afterward.",
              "Anoto. Minha mão está muito firme, o que me assusta. A Ordem cavalgará contra os penitentes até o fim da semana, e Madre Sabine abrirá o portão para eles, como abre para todos, e haverá inquérito. Você fez isso corretamente, pela Regra. Lembre disso depois.", end=True, who='wilf'),
    'defiant': n("He writes nothing. He looks at the page, and then at the Order's seal on the table, and then, very slowly, folds the page in half. He does not look up. I have never heard a private say that before, he says. I shall have to think of a reason why I did not hear it.",
                 "Ele não escreve nada. Olha a página, depois o selo da Ordem sobre a mesa, e então, bem devagar, dobra a folha ao meio. Não levanta os olhos. Nunca ouvi um soldado dizer isso, diz. Terei de pensar num motivo para não ter ouvido.", end=True, who='wilf'),
}, tags=TOWN + ['char:wilf', 'where:site:dawn_bastion', 'faction:dawn', 'arc:3', 'thread:deserters', 'needs:flag:des_delivered', 'needs:!flag:des_lied', 'needs:!flag:des_told']))

# ================================================================================================ the Last Boat (moral choice)
SCENES.append(S('lb_1', 'narrator', {
    'start': n("At Seraph Gate the river is crossed by one ferry, flat and tarred and unregistered, because the Order will not license a boat it did not build. Tonight it carries nineteen people: the turned, the sick, and a child with a bandaged neck. At dawn the Order will burn it, with a short prayer, as it burns all unlicensed things. The ferryman is a stooped man who has not stopped looking at the water.",
               "No Portão Seráfico o rio é cruzado por uma só balsa, chata, calafetada, sem registro, porque a Ordem não licencia barco que não construiu. Esta noite ela leva dezenove pessoas: transformados, doentes, e uma criança com o pescoço enfaixado. Ao amanhecer a Ordem a queimará, com uma oração curta, como queima tudo o que não é licenciado. O balseiro é um homem curvado que não parou de olhar a água.", [
        o("Take the pole yourself and cross in the dark.", "Pegar o varejão e atravessar no escuro.", 'pole', 'flag:lb_pole', 'flag:lb_saved', 'esteem:dawn:-12', 'conscience:+3', 'rumour:last_boat_saved', 'realm:dawn:vesper:-5', w='defining',
          confirm=("The Order will know the shape of whoever did this.", "A Ordem conhecerá o vulto de quem fez isso.")),
        o("Swear to the Captain the boat is licensed, and buy the night.", "Jurar ao Capitão que a balsa é licenciada, e comprar a noite.", 'forge', 'flag:lb_saved', 'esteem:dawn:-6', 'conscience:-1', 'rumour:last_boat_saved', w='major', if_=['esteem>=25'], show=("[Standing] the Captain must esteem you (25)", "[Prestígio] o Capitão precisa estimar você (25)")),
        o("Let it burn. The Rule is the Rule.", "Deixar queimar. A Regra é a Regra.", 'burn', 'flag:lb_burned', 'esteem:dawn:+10', 'conscience:-4', 'rumour:last_boat_burned', w='defining',
          confirm=("You will stand on the bank and watch.", "Você ficará na margem e assistirá.")),
    ], who='narrator'),
    'pole': n("The river is wider in the dark than you had guessed, and colder, and the ferryman sits at the stern with his hands folded and does not say a word. On the far bank the child with the bandaged neck steps down, turns, and with great seriousness shakes your hand.",
              "O rio é mais largo no escuro do que você supunha, e mais frio, e o balseiro senta-se à popa com as mãos juntas e não diz uma palavra. Na outra margem a criança de pescoço enfaixado desce, se vira, e com grande seriedade aperta a sua mão.", end=True, who='narrator'),
    'forge': n("The Captain reads your face for a long time. He is a good reader. He decides to be a poor one. The boat sails at midnight. In the morning the Order wonders aloud why the Captain's inkwell was moved, and nobody can say.",
               "O Capitão lê o seu rosto por muito tempo. Ele lê bem. Decide ler mal. A balsa parte à meia-noite. De manhã a Ordem se pergunta em voz alta por que o tinteiro do Capitão foi mudado de lugar, e ninguém sabe dizer.", end=True, who='narrator'),
    'burn': n("It burns at dawn with a short prayer and a smell of tar. The ferryman does not run. He stands in the water to his waist with his hands open, and the Order lets him be, because a burning man does not need to be burned twice. Nobody on the bank can bear to meet your eye, and you realise that this is the Order's real discipline.",
              "Queima ao amanhecer com uma oração curta e cheiro de piche. O balseiro não foge. Fica na água até a cintura com as mãos abertas, e a Ordem o deixa, porque um homem em chamas não precisa ser queimado duas vezes. Ninguém na margem aguenta encarar você, e você percebe que essa é a verdadeira disciplina da Ordem.", end=True, who='narrator'),
}, tags=TOWN + ['where:site:seraph_gate', 'faction:dawn', 'arc:1', 'thread:last_boat', 'needs:level>=30', 'needs:!flag:lb_saved', 'needs:!flag:lb_burned']))

SCENES.append(S('lb_2', 'narrator', {
    'start': n("A week after the ferry, there is a coin on your table that you did not put there. It is a ferry token, the old stamped kind, worn smooth by many palms. On one side a woman's hand holds a lamp. You have seen that hand before, in the glass. On the other, scratched with a nail: It is not the boat they owe, it is the crossing.",
               "Uma semana depois da balsa há uma moeda na sua mesa que você não pôs ali. É uma ficha de balsa, do tipo antigo, estampada, gasta por muitas palmas. De um lado uma mão de mulher segura uma lamparina. Você já viu essa mão, no vidro. Do outro, riscado com uma unha: Não é o barco que devem, é a travessia.", [
        o("Keep the token.", "Guardar a ficha.", 'keep', 'give:minecraft:gold_ingot*1', 'flag:lb_token'),
    ], who='narrator'),
    'keep': n("It is warm. It stays warm for a very long time. You do not know who left it, but you suspect it was left by somebody who has crossed more rivers than a river should be asked to carry.",
              "Está quente. Fica quente por muito tempo. Você não sabe quem a deixou, mas suspeita que foi alguém que cruzou mais rios do que um rio deveria ser obrigado a carregar.", end=True, who='narrator'),
}, tags=TOWN + ['where:site:seraph_gate', 'faction:dawn', 'arc:2', 'thread:last_boat', 'needs:flag:lb_saved', 'needs:!flag:lb_token']))

# ================================================================================================ the Bell That Rings Itself (haunted-place mystery)
SCENES.append(S('bell_1', 'gideon', {
    'start': n("You heard it, then. Three in the morning, every night this month, the great bell, and nobody at the rope. The brothers say it is the founder, rung back from the dead. I say a ghost would not wait for the third hour. Ghosts are not punctual. Somebody is.",
               "Então você ouviu. Três da manhã, toda noite deste mês, o sino grande, e ninguém na corda. Os irmãos dizem que é o fundador, tocado do além. Eu digo que um fantasma não esperaria a terceira hora. Fantasma não é pontual. Alguém é.", [
        o("Tell me what you have seen.", "Diga o que você viu.", 'seen', 'flag:bell_heard'),
        o("I will read what the monastery keeps. Where are the books?", "Vou ler o que o mosteiro guarda. Onde estão os livros?", 'books', 'flag:bell_heard'),
    ], who='gideon'),
    'seen': n("The rope is dry. The tower door is barred from inside. The bellringer is on his bed, and I have counted his breath. And on the sill of the belfry, every morning, a little pile of candle-ends that nobody in this house has the money to burn. Somebody is keeping a vigil there.",
              "A corda está seca. A porta da torre está trancada por dentro. O sineiro está na cama, e contei a respiração dele. E no parapeito do campanário, toda manhã, um montinho de tocos de vela que ninguém nesta casa tem dinheiro para queimar. Alguém faz vigília ali.", [
        o("Where are the books?", "Onde estão os livros?", 'books'),
    ], who='gideon'),
    'books': n("There are three. A ledger of candles bought, kept by the bursar. The visitors' book, in the guest-hall. And a diary the founder left, and a stained glass in the chapel I have never been able to read because it is made of one piece. Read them in that order. The answer is in the gaps.",
               "São três. Um livro de velas compradas, do tesoureiro. O livro de visitas, na hospedaria. E um diário do fundador, e um vitral na capela que nunca consegui ler porque é feito de uma peça só. Leia nessa ordem. A resposta está nas lacunas.", end=True, who='gideon'),
}, tags=TOWN + ['char:gideon', 'where:site:penitent_monastery', 'faction:penitent', 'arc:1', 'thread:bell', 'needs:level>=20', 'needs:!flag:bell_solved', 'needs:!flag:bell_wrong']))

SCENES.append(S('bell_2', 'gideon', {
    'start': n("You have read them. Tell me who rings the bell at the third hour. I will not say whether you are right. I will only say that whoever is right has to live with it, and it will be you.",
               "Você leu. Diga-me quem toca o sino na terceira hora. Não direi se acertou. Direi só que quem acertar terá de viver com isso, e será você.", [
        o("The bursar, who buys the candles and has the key to the tower.", "O tesoureiro, que compra as velas e tem a chave da torre.", 'wrong', 'flag:bell_wrong'),
        o("The founder, rung back from the dead.", "O fundador, tocado do além.", 'wrong', 'flag:bell_wrong'),
        o("The novice Piers. He signed the visitors' book as his own mother.", "O noviço Piers. Assinou o livro de visitas com o nome da própria mãe.", 'right', 'flag:bell_solved'),
    ], who='gideon'),
    'wrong': n("No. I do not say you are wrong. I say that the bursar has been in the infirmary since the feast of Saint Aldis, and the founder does not keep hours. We shall go on hearing the bell. I am sorry. It is a hard puzzle; I have had it a month.",
               "Não. Não digo que errou. Digo que o tesoureiro está na enfermaria desde a festa de Santa Aldis, e que o fundador não tem horário. Continuaremos ouvindo o sino. Sinto muito. É um enigma duro; estou com ele há um mês.", end=True, who='gideon'),
    'right': n("Then you read the visitors' book as I did not. A child who writes a woman's name in the book, at the third hour, in a hand that has not learned to join its letters. He comes at night to ring for her. She died in the winter infirmary, and nobody told him that grief is allowed to be quiet. What will you do?",
               "Então você leu o livro de visitas como eu não li. Um menino que escreve o nome de uma mulher no livro, à terceira hora, com uma letra que ainda não aprendeu a ligar. Vem à noite tocar por ela. Ela morreu na enfermaria de inverno, e ninguém lhe disse que o luto pode ser silencioso. O que fará?", [
        o("Tell the abbess, and let her bring him in from the cold.", "Contar à abadessa, e deixar que ela o acolha.", 'told', 'flag:bell_told', 'esteem:penitent:+6', 'conscience:-1', w='major'),
        o("Say nothing. Let him ring, and ask the monks to leave the rope loose.", "Calar. Deixá-lo tocar, e pedir aos monges que deixem a corda frouxa.", 'mercy', 'flag:bell_mercy', 'conscience:+1', 'esteem:penitent:+4', w='major'),
    ], who='gideon'),
    'told': n("Mother Sabine sits with him on the belfry stair for an hour, and then they go down together, and nobody rings the bell again at the third hour. The monastery sleeps through the night for the first time in a month. It is a better outcome and a greater loss, and Gideon tells me, quietly, that he does not know which it is.",
              "Madre Sabine senta-se com ele na escada do campanário por uma hora, e depois descem juntos, e ninguém mais toca o sino à terceira hora. O mosteiro dorme a noite inteira pela primeira vez em um mês. É um desfecho melhor e uma perda maior, e Gideon me diz, baixinho, que não sabe qual dos dois.", end=True, who='gideon'),
    'mercy': n("The rope is left loose, and a small chair is put at the foot of the tower. The bell rings once a night, softly, and the brothers say that the founder is at peace. Gideon does not correct them. Some mysteries are kept better solved than told.",
               "A corda é deixada frouxa, e uma cadeirinha é posta ao pé da torre. O sino toca uma vez por noite, baixinho, e os irmãos dizem que o fundador está em paz. Gideon não os corrige. Alguns mistérios se guardam melhor resolvidos do que contados.", end=True, who='gideon'),
}, tags=TOWN + ['char:gideon', 'where:site:penitent_monastery', 'faction:penitent', 'arc:2', 'thread:bell', 'needs:flag:bell_heard', 'needs:!flag:bell_solved', 'needs:!flag:bell_wrong']))

# ================================================================================================ the Cradle's Rent (Gehena)
SCENES.append(S('cradle_1', 'tansy', {
    'start': n("The donors sign a paper, my lady. Every season, a different paper, because the old one is forgotten. They sign, and they give, and in the morning they do not remember what the Court took. The Court calls it a courtesy. I count the petals. There are more petals than donors. Somebody has been signing twice.",
               "Os doadores assinam um papel, minha senhora. Toda estação, um papel diferente, porque o antigo é esquecido. Assinam, dão, e de manhã não lembram o que a Corte tomou. A Corte chama isso de cortesia. Eu conto as pétalas. Há mais pétalas do que doadores. Alguém tem assinado duas vezes.", [
        o("Tell the donors, in the morning, what was taken.", "Contar aos doadores, de manhã, o que foi tirado.", 'told', 'flag:cradle_told', 'esteem:thorns:-12', 'conscience:+3', 'realm:thorns:pale:-6', w='defining',
          confirm=("The Court will lose its willing, and it will remember who told them.", "A Corte perderá os dispostos, e se lembrará de quem lhes contou.")),
        o("Write a clause into the paper: the donor hears the sum read back before signing.", "Escrever uma cláusula no papel: o doador ouve a soma lida em voz alta antes de assinar.", 'clause', 'flag:cradle_clause', 'esteem:thorns:-4', 'esteem:pale:+6', 'realm:thorns:pale:+4', w='major'),
        o("It is the Court's custom. Let it stand.", "É o costume da Corte. Que fique.", 'leave', 'flag:cradle_left', 'esteem:thorns:+4', 'conscience:-2'),
    ], who='tansy'),
    'told': n("Tansy says nothing for a while. Then, very carefully, she takes a petal from her pocket and lays it on the table. It has a name written on it, in a very small hand. It is my mother's, she says. She signed twice. I should like to be the one who tells her.",
              "Tansy fica calada um tempo. Depois, com muito cuidado, tira uma pétala do bolso e a põe na mesa. Tem um nome escrito, em letra miúda. É o da minha mãe, diz. Ela assinou duas vezes. Gostaria de ser eu a contar a ela.", end=True, who='tansy'),
    'clause': n("It is a small thing: one sentence read aloud, the donor's name and the sum. Half the donors will refuse. Half will weep. A few will say, thank you, and sign anyway, and that is the part that matters. The Court will call it an insult. The Pale will call it overdue.",
                "É uma coisa pequena: uma frase lida em voz alta, o nome do doador e a soma. Metade dos doadores recusará. Metade chorará. Alguns dirão, obrigado, e assinarão mesmo assim, e é isso que importa. A Corte chamará de insulto. Os Pálidos chamarão de atrasado.", end=True, who='tansy'),
    'leave': n("Tansy puts the petals back in her pocket one at a time, with great precision, in the order she took them out. She does not look at you. I will keep counting, she says. Somebody should.",
               "Tansy guarda as pétalas de volta no bolso uma a uma, com muita precisão, na ordem em que as tirou. Não olha para você. Vou continuar contando, diz. Alguém deve.", end=True, who='tansy'),
}, tags=TOWN + ['char:tansy', 'where:realm:gehena', 'faction:thorns', 'arc:1', 'thread:cradle', 'needs:flag:w_shard_gehena', 'needs:level>=55', 'needs:!flag:cradle_told', 'needs:!flag:cradle_clause', 'needs:!flag:cradle_left']))

# ================================================================================================ the last crossing of the Ferryman (Limiar)
SCENES.append(S('ferryman_4', 'ferryman', {
    'start': n("You are carrying a name. I can hear it the way I hear a rope hum before it parts. I have asked every crossing since the world went to noon, and none of them has had it. Say it, if it is hers.",
               "Você carrega um nome. Ouço como se ouve uma corda zumbir antes de arrebentar. Perguntei a cada travessia desde que o mundo foi para o meio-dia, e nenhuma o tinha. Diga, se for dela.", [
        o("Isbet Corrow. She sat in the chair, and she said enough.", "Isbet Corrow. Sentou-se na cadeira, e disse basta.", 'word', 'flag:ferryman_released', 'conscience:-2', w='major', if_=['flag:w_testimony_heard'], show=("[The testimony] you must have heard her in the Hall", "[O testemunho] você precisa tê-la ouvido no Salão")),
        o("I cannot say it yet.", "Ainda não posso dizer.", 'later', 'flag:ferryman_kept'),
    ], who='ferryman'),
    'word': n("He is silent for a long time. Then he lays the oar across his knees, a thing he has not done in six hundred years, and he laughs, very softly, the way a man laughs who has been told the joke was on him. She went out to see about a noise, he says. I should have known. She always said the door would be the last thing she would answer. Thank you. The river is free.",
             "Ele fica em silêncio por muito tempo. Depois pousa o remo sobre os joelhos, coisa que não faz há seiscentos anos, e ri, bem baixinho, como ri quem acaba de ouvir que a piada era com ele. Ela saiu para ver um barulho, diz. Eu devia ter sabido. Sempre dizia que a porta seria a última coisa que atenderia. Obrigado. O rio está livre.", end=True, who='ferryman'),
    'later': n("Then say it when you can. The water is patient. It has only been waiting for six hundred years.",
               "Então diga quando puder. A água é paciente. Só esperou seiscentos anos.", end=True, who='ferryman'),
}, tags=['kind:limiar', 'trigger:enter_place', 'wired:place', 'char:ferryman', 'arc:4', 'needs:flag:seen_ferryman_3', 'needs:flag:w_name_true', 'needs:!flag:ferryman_released']))

# ================================================================================================ the five Reckonings
RECKONING = ['kind:story', 'trigger:story', 'wired:story', 'thread:turns']

SCENES.append(S('turn_dawn', 'beatrix', {
    'start': n("The Order has been talking about you. Not in the way you would like. The Captain keeps a ledger, and your page in it has gone from a line to a column. I will read it to you, and then you will tell me whether the column is fair.",
               "A Ordem tem falado de você. Não do jeito que você gostaria. O Capitão mantém um livro-razão, e a sua página nele passou de uma linha para uma coluna. Vou lê-la para você, e depois você me diz se a coluna é justa.", [
        o("The column is fair. Open the gate to me.", "A coluna é justa. Abra o portão para mim.", 'open', 'flag:turn_dawn_open', 'esteem:dawn:+10', if_=['esteem>=25'], show=("[Standing] the Order must esteem you (25)", "[Prestígio] a Ordem precisa estimar você (25)")),
        o("Close the gate. I will call when I need it.", "Feche o portão. Chamo quando precisar.", 'shut', 'flag:turn_dawn_shut', 'esteem:dawn:-4'),
        o("The Order may do as it likes.", "A Ordem que faça o que quiser.", 'hunted', 'flag:turn_dawn_hunted', 'esteem:dawn:-15', 'grudge:+10', 'realm:dawn:vesper:+4', w='major'),
    ], who='beatrix'),
    'open': n("Then the gate is open to you. Not the front gate. The one at the side, with the bell that does not ring. If you carry the turned out of the Order's reach, you will not be asked how. If you carry them in, you will not be asked either. We keep our books clean by not looking at certain pages.",
              "Então o portão está aberto para você. Não o da frente. O do lado, com o sino que não toca. Se tirar os transformados do alcance da Ordem, não lhe perguntarão como. Se os trouxer, também não. Mantemos nossos livros limpos não olhando certas páginas.", end=True, who='beatrix'),
    'shut': n("Then it is shut, and I will say it was shut politely. You may ask for what you need and we will refuse in writing. That is a courtesy I was told to extend to people the Order cannot decide about. Do not take it personally. It is a very long ledger.",
              "Então está fechado, e direi que foi fechado com polidez. Pode pedir o que precisar e recusaremos por escrito. É uma cortesia que mandaram estender a quem a Ordem não consegue decidir. Não leve a mal. É um livro-razão muito longo.", end=True, who='beatrix'),
    'hunted': n("Then I am told to tell you that a hunt has been ordered. Nine nights, four hunters, none of whom I would have chosen. I will not tell you where they will be. I will tell you that I once owed you a favour, and that I have just spent it.",
                "Então me mandaram dizer que uma caçada foi ordenada. Nove noites, quatro caçadores, nenhum que eu teria escolhido. Não direi onde estarão. Direi que uma vez lhe devi um favor, e que acabo de gastá-lo.", end=True, who='beatrix'),
}, tags=RECKONING + ['char:beatrix', 'where:site:dawn_bastion', 'faction:dawn', 'arc:9', 'needs:level>=35', 'needs:flag:w_shard_over', 'needs:!flag:turn_dawn_open', 'needs:!flag:turn_dawn_shut', 'needs:!flag:turn_dawn_hunted']))

SCENES.append(S('turn_pack', 'sigrun', {
    'start': n("The moot has met without you, and the moot has voted. I am to tell you the count before the moon is up. Seventeen wolves, thirty-one cubs, and an old woman who counts as three. It is not a close vote. It is only a heavy one.",
               "O moot se reuniu sem você, e o moot votou. Devo dizer a contagem antes de a lua subir. Dezessete lobos, trinta e um filhotes, e uma velha que conta por três. Não foi voto apertado. Foi só pesado.", [
        o("Tell me. I will carry the count.", "Diga. Levo a contagem.", 'kin', 'flag:turn_pack_kin', 'esteem:frostfang:+12', if_=['esteem>=25'], show=("[Standing] the Packs must esteem you (25)", "[Prestígio] as Matilhas precisam estimar você (25)")),
        o("I want no place at the fire. A guest's place is enough.", "Não quero lugar na fogueira. Basta lugar de convidado.", 'guest', 'flag:turn_pack_guest', 'esteem:frostfang:+2'),
        o("Then it is war between us.", "Então é guerra entre nós.", 'outcast', 'flag:turn_pack_outcast', 'esteem:frostfang:-20', 'grudge:+12', 'realm:frostfang:vesper:+5', w='major'),
    ], who='sigrun'),
    'kin': n("Kin. They said it as a word, and then they said it as a count. You have a place at the fire, and a cub to answer for, and a name in the song, and the song is not kind to anybody. Mind the second verse.",
             "Parente. Disseram como palavra, e depois como contagem. Você tem lugar na fogueira, um filhote por quem responder, e um nome na canção, e a canção não é gentil com ninguém. Cuidado com a segunda estrofe.", end=True, who='sigrun'),
    'guest': n("A guest's place, then. You eat first and you sleep by the door and you do not speak at the moot. It is the oldest place the pack knows how to give, and it was made for exactly this: for somebody we do not yet know how to name.",
               "Lugar de convidado, então. Come primeiro, dorme perto da porta e não fala no moot. É o lugar mais antigo que a matilha sabe dar, e foi feito exatamente para isto: alguém que ainda não sabemos como nomear.", end=True, who='sigrun'),
    'outcast': n("She does not raise her voice. She takes the pelt from her shoulders and lays it across the table, fur down, as one does for the dead. You will not be harmed on the road home, she says. That is the last courtesy. After that you are weather.",
                 "Ela não levanta a voz. Tira a pele dos ombros e a põe sobre a mesa, com o pelo para baixo, como se faz com os mortos. Você não será ferido no caminho de volta, diz. É a última cortesia. Depois disso você é tempo.", end=True, who='sigrun'),
}, tags=RECKONING + ['char:sigrun', 'where:town', 'faction:frostfang', 'arc:9', 'needs:level>=35', 'needs:flag:w_shard_limiar', 'needs:!flag:turn_pack_kin', 'needs:!flag:turn_pack_guest', 'needs:!flag:turn_pack_outcast']))

SCENES.append(S('turn_vesper', 'ottoline', {
    'start': n("The House has met, and you were the third item on the agenda, after the roof and the Prince's gout. I thought you would like to know that. The vote was close and well-mannered. They are going to tell you, in writing, what you are to them. I will tell you first, because I prefer the sound of my own voice.",
               "A Casa se reuniu, e você foi o terceiro assunto da pauta, depois do telhado e da gota do Príncipe. Achei que gostaria de saber. A votação foi apertada e bem-educada. Vão lhe dizer, por escrito, o que você é para eles. Eu digo primeiro, porque prefiro o som da minha própria voz.", [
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
    'tolerated': n("They said: let her stay, and let nobody ask what she is for. It is the kindest kind of tolerance, my lady. It is the kind you give a weather you cannot change.",
                   "Disseram: que fique, e que ninguém pergunte para que serve. É a mais gentil espécie de tolerância, minha senhora. A que se dá a um tempo que não se pode mudar.", end=True, who='tansy'),
    'banned': n("They said: let her not come in. They said it together, in three voices, and the Pale lady's voice shook. The gate of the Cradle has been closed to you by a unanimous vote. I have been told to take the key from your hand. I am sorry. I have not decided yet whether to be sorry out loud.",
                "Disseram: que não entre. Disseram juntos, em três vozes, e a voz da dama Pálida tremeu. O portão do Berço foi fechado para você por voto unânime. Mandaram-me tirar a chave da sua mão. Sinto muito. Ainda não decidi se sinto muito em voz alta.", end=True, who='tansy'),
}, tags=RECKONING + ['char:tansy', 'where:realm:gehena', 'faction:thorns', 'arc:9', 'needs:level>=55', 'needs:flag:w_shard_gehena', 'needs:!flag:turn_gehena_court', 'needs:!flag:turn_gehena_tolerated', 'needs:!flag:turn_gehena_banned']))

SCENES.append(S('turn_compact', 'echo', {
    'start': n("The Hall has noticed you. Not the Elders; the Hall, the way a house notices a particular step on the stair. I am told to ask a single question, and to accept the answer without comment. Do you mean to finish what you started?",
               "O Salão reparou em você. Não os Anciões; o Salão, como uma casa repara num passo particular na escada. Mandaram-me fazer uma única pergunta e aceitar a resposta sem comentário. Você pretende terminar o que começou?", [
        o("Yes. All four of them. Whatever it costs.", "Sim. Os quatro. Custe o que custar.", 'whole', 'flag:turn_compact_whole', 'conscience:-1'),
        o("I do not know. I am afraid of what is under the glass.", "Não sei. Tenho medo do que há sob o vidro.", 'fear', 'flag:turn_compact_fear', 'conscience:+1'),
    ], who='echo'),
    'whole': n("Then the Hall will not be kind, but it will be fair. It has waited six hundred years for somebody to want the end of something. I will keep the lamps lit in the arms of the cross until you have done.",
               "Então o Salão não será gentil, mas será justo. Esperou seiscentos anos que alguém quisesse o fim de alguma coisa. Manterei os lampiões acesos nos braços da cruz até você terminar.", end=True, who='echo'),
    'fear': n("Good. It is the right answer, and the Hall has not heard it in so long that it does not know what to do. Take your time. Whatever is under the glass has been waiting longer than you have been afraid of it.",
              "Bom. É a resposta certa, e o Salão há tanto tempo não a ouve que não sabe o que fazer. Leve o tempo que precisar. O que está sob o vidro espera há mais tempo do que você tem medo dele.", end=True, who='echo'),
}, tags=RECKONING + ['where:hall', 'arc:9', 'needs:level>=20', 'needs:flag:w_pane_2', 'needs:!flag:turn_compact_whole', 'needs:!flag:turn_compact_fear']))

SCENES.append(S('ferryman_5', 'ferryman', {
    'start': n("You have sat in the Hall since I last asked. The river is quieter when you stand on it. I will ask once more, and then I will not ask again, because I have noticed that I am afraid of the answer. Is it her name?",
               "Você sentou no Salão desde que perguntei. O rio fica mais quieto quando você está nele. Pergunto mais uma vez, e depois não pergunto de novo, porque notei que tenho medo da resposta. É o nome dela?", [
        o("Isbet Corrow. She said enough, and she went out to see about a noise.", "Isbet Corrow. Ela disse basta, e saiu para ver um barulho.", 'word', 'flag:ferryman_released', 'conscience:-2', w='major'),
    ], who='ferryman'),
    'word': n("He lays the oar across his knees, a thing he has not done in six hundred years, and he laughs, very softly. She always said the door would be the last thing she answered. Thank you. The river is free.",
              "Ele pousa o remo sobre os joelhos, coisa que não faz há seiscentos anos, e ri, bem baixinho. Ela sempre dizia que a porta seria a última coisa que atenderia. Obrigado. O rio está livre.", end=True, who='ferryman'),
}, tags=['kind:limiar', 'trigger:enter_place', 'wired:place', 'char:ferryman', 'arc:5', 'needs:flag:seen_ferryman_4', 'needs:flag:ferryman_kept', 'needs:flag:story_corona', 'needs:flag:w_name_true', 'needs:!flag:ferryman_released']))
