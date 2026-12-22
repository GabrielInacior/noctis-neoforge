"""The Quiet Rule, part two: the betrayal, the accounting in two shapes, the defining choice and three aftermaths."""
from dialogue_lib import S, N, O, T


def t(en, pt):
    return T((en, pt))


SCENES = []

CAST = {
    'lucan': ('Lucan Ravenscar, your sire', 'vesper', 'patient, witty and tired; jokes like a man balancing accounts; loves you and uses you, and admits both'),
    'seraphine': ('Prince Seraphine Black', 'vesper', 'young Prince of a Vesper city; precise, bright, terror dressed as law; quotes statutes she wrote herself'),
    'cassian': ('Cassian Thorne, Reeve', 'vesper', 'hearty, generous, a man who remembers your birthday; sells his own people to the Dawn Order'),
}
FLAGS = {
    'chv_has_proof': 'The player found the Reeve\'s seal on the Dawn writ and can prove Cassian Thorne sold the house.',
    'chv_trusted_cassian': 'After the raid the player accepted Cassian\'s help and his version of events.',
    'chv_framed_edmund': 'After the raid the player laid the betrayal on Edmund Pike.',
    'chv_accounted': 'The accounting for the betrayal has happened, in either of its two forms; opens the defining choice.',
    'chv_cassian_given': 'Cassian was handed to the Prince and burned by statute.',
    'chv_cassian_owned': 'Cassian lives as the player\'s creature, held by the proof.',
    'chv_cassian_dead': 'The player killed Cassian at his own birthday table.',
    'chv_cassian_ran': 'The player let Cassian run.',
    'chv_lucan_saved': 'The player stood surety for Lucan before the Prince and he lived.',
    'chv_lucan_condemned': 'The player let Lucan take the sentence for a betrayal he did not commit.',
    'vamp_ending_throne': 'Chain ending: the player serves the Prince and keeps the Masquerade by terror.',
    'vamp_ending_unmasked': 'Chain ending: the player broke the Masquerade and showed the city what rules it.',
    'vamp_ending_ashes': 'Chain ending: the player burned the court, its ledgers and its secrets.',
    'vamp_chain_done': 'The vampire main-story chain is finished, aftermath included.',
    'chv_throne_spared': 'Throne aftermath: the player refused to apply Article Two to a child witness.',
    'chv_throne_enforced': 'Throne aftermath: the player applied Article Two to a child witness.',
    'chv_unmasked_answered': 'Unmasked aftermath: the player answered the city in person and truthfully.',
    'chv_unmasked_ruled': 'Unmasked aftermath: the player let the city\'s fear do the governing.',
    'chv_ashes_names': 'Ashes aftermath: the player saved the register of every mortal the court had disappeared and gave it to the families.',
}
RIPPLES = {}
RUMOURS = {
    'vamp_prince_fell': ('They say the Prince of the city is ash, and that the one who did it walked out of the fire without hurrying.',
                         'Dizem que o Príncipe da cidade virou cinza, e que quem fez isso saiu do fogo sem apressar o passo.'),
}

# ------------------------------------------------------------------ 5. the betrayal
SCENES.append(S('chv_5', 'lucan', {
    'start': N(t("They came at noon, which tells you they knew. Six Dawn brothers, a cart of oil and the address of a house that four living souls could name; I spent the afternoon in a coal chute losing most of my face.",
                 "Vieram ao meio-dia, o que mostra que sabiam. Seis irmãos da Aurora, uma carroça de óleo e o endereço de uma casa que quatro almas sabiam dizer; passei a tarde numa calha de carvão perdendo a maior parte do rosto."), [
        O(t("Who were the four?", "Quem eram os quatro?"), 'four'),
        O(t("Was it you? A burned man is a very good alibi.", "Foi você? Um homem queimado é um ótimo álibi."), 'accused', do=['conscience:+1']),
        O(t("Drink first. Questions after.", "Beba primeiro. Perguntas depois."), 'drink', do=['esteem:+2']),
    ]),
    'drink': N(t("He takes your wrist in both hands, carefully, as if it were lent. There are perhaps three people in four centuries, he says, who would have said those two sentences in that order.",
                 "Ele toma o seu pulso com as duas mãos, com cuidado, como coisa emprestada. Há talvez três pessoas em quatro séculos, diz, que teriam dito essas duas frases nessa ordem."), [
        O(t("Now. Who knew the house?", "Agora. Quem sabia da casa?"), 'four'),
    ], speaker='narrator'),
    'accused': N(t("I am delighted; I feared I had raised a trusting one. No, it was not me, and you should not believe that either.",
                   "Fico encantado; temia ter criado alguém confiante. Não, não fui eu, e você também não deve acreditar nisso."), [
        O(t("Then give me the names.", "Então me dê os nomes."), 'four'),
    ]),
    'four': N(t("You. Me. Cassian Thorne, who sent flowers within the hour. And a lamplighter whose round goes past my door, about whom I have been tactful for some weeks now.",
                "Você. Eu. Cassian Thorne, que mandou flores em menos de uma hora. E um acendedor de lampiões cuja ronda passa à minha porta, a respeito de quem tenho sido discreto há algumas semanas."), [
        O(t("I will search the house before anyone tidies it.", "Vou revistar a casa antes que alguém a arrume."), 'ashes'),
        O(t("It was Edmund. It has to have been the mortal.", "Foi Edmund. Só pode ter sido o mortal."), 'edmund', do=['flag:chv_framed_edmund', 'conscience:+2'], weight='major'),
        O(t("I will go to Cassian. He will know what to do.", "Vou até Cassian. Ele vai saber o que fazer."), 'cassian', do=['flag:chv_trusted_cassian'], weight='major'),
    ]),
    'ashes': N(t("Wet soot, a melted clock, a brother of the Dawn face down on the stairs. His satchel has burned to the buckle, and the floor under him is still too hot for anything with skin to kneel on.",
                 "Fuligem molhada, um relógio derretido, um irmão da Aurora de bruços na escada. A sacola dele queimou até a fivela, e o chão embaixo ainda está quente demais para qualquer coisa com pele se ajoelhar."), [
        O(t("[Mist Form] Go under him as smoke and read what he fell on.", "[Forma de Névoa] Passar por baixo dele como fumaça e ler o que está ali."), 'proof',
          if_=['art:mist_form'], show=True, why=t("[Mist Form] you have not learned it", "[Forma de Névoa] você ainda não aprendeu"), do=['flag:chv_has_proof'], weight='major'),
        O(t("Kneel anyway and turn him over.", "Ajoelhar assim mesmo e virá-lo."), 'proof', do=['flag:chv_has_proof', 'esteem:+1'], weight='major'),
        O(t("There is nothing here worth my hands.", "Não há nada aqui que valha as minhas mãos."), 'cassian', do=['flag:chv_trusted_cassian']),
    ], speaker='narrator'),
    'proof': N(t("Under his chest, kept dry by his own blood, is a writ of entry for noon. The Dawn paid for it with a receipt, the receipt wants a countersignature, and it is sealed in green wax with a stag: a Reeve's seal.",
                 "Sob o peito dele, seco por causa do próprio sangue, está um mandado de entrada para o meio-dia. A Aurora pagou com recibo, o recibo pede contra-assinatura, e está lacrado em cera verde com um cervo: o selo de um Reeve."), end=True, speaker='narrator'),
    'edmund': N(t("Then it is settled in the way you wished it settled, and I shall not ask what you do about it. I will only observe that guilty men rarely keep the same round the night after.",
                  "Então está resolvido do jeito que você queria que estivesse, e não vou perguntar o que fará. Só observo que um culpado raramente mantém a mesma ronda na noite seguinte."), end=True),
    'cassian': N(t("Cassian pours for you himself and weeps in the right places. Leave everything to me, he says, you have been through enough, and it is the last part that ought to have frightened you.",
                   "Cassian serve você com as próprias mãos e chora nos lugares certos. Deixe tudo comigo, diz, você já passou por muito, e é essa última parte que devia ter lhe dado medo."), end=True, speaker='narrator'),
}, tags=['kind:chain', 'faction:vesper', 'char:lucan', 'arc:5', 'needs:pact:vampire', 'needs:flag:seen_chv_4']))

# ------------------------------------------------------------------ 6a. the accounting, with proof
SCENES.append(S('chv_6a', 'cassian', {
    'start': N(t("You came to my birthday. Sit by me, I had them save you the chair with arms; two hundred and six today, and you are the only one at this table who has not asked me for anything.",
                 "Você veio ao meu aniversário. Sente-se comigo, mandei guardar a cadeira de braços; duzentos e seis hoje, e só você nesta mesa não me pediu nada."), [
        O(t("Put the writ on his plate.", "Pôr o mandado no prato dele."), 'writ'),
        O(t("Ask him why, quietly, before anyone hears.", "Perguntar por quê, baixinho, antes que alguém ouça."), 'why'),
        O(t("Come round the table and open his throat.", "Dar a volta na mesa e abrir a garganta dele."), 'dead', do=['flag:chv_cassian_dead', 'flag:chv_accounted', 'conscience:+2', 'grudge:+3'], weight='major'),
    ]),
    'why': N(t("In 1807 I had a wife. Lucan needed the Dawn looking east for one week while he moved the court's children out of a siege, so he gave them an address, and it was hers; ask him, he never lies when it is finished.",
               "Em 1807 eu tinha uma esposa. Lucan precisava que a Aurora olhasse para o leste por uma semana enquanto tirava as crianças da corte de um cerco, então deu a eles um endereço, e era o dela; pergunte, ele nunca mente depois que acabou."), [
        O(t("Lucan. Is it true?", "Lucan. É verdade?"), 'confess'),
        O(t("It changes nothing. The writ.", "Não muda nada. O mandado."), 'writ'),
    ]),
    'confess': N(t("Yes. Forty-one children for one woman, and I would do the sum again tonight; she sang while she mended, and I have not been able to stay in a room with a woman sewing since.",
                   "É. Quarenta e uma crianças por uma mulher, e eu faria a conta de novo hoje; ela cantava enquanto remendava, e desde então não consigo ficar numa sala com uma mulher costurando."), [
        O(t("Then both of you owe. The writ goes to the Prince.", "Então os dois devem. O mandado vai ao Príncipe."), 'given', do=['flag:chv_cassian_given', 'flag:chv_accounted', 'esteem:vesper:+5'], weight='major'),
        O(t("Run, Cassian. Somebody in this room should get to.", "Corra, Cassian. Alguém nesta sala tem de poder."), 'ran', do=['flag:chv_cassian_ran', 'flag:chv_accounted', 'conscience:-2', 'esteem:vesper:-3'], weight='major'),
    ], speaker='lucan'),
    'writ': N(t("He looks at the green wax for a long time, then cuts his cake around it. Well, he says, what does a clever young thing want for this?",
                "Ele olha a cera verde por muito tempo, depois corta o bolo em volta dela. Bem, diz, o que uma coisinha esperta quer por isto?"), [
        O(t("The Prince's justice. Article by article.", "A justiça do Príncipe. Artigo por artigo."), 'given', do=['flag:chv_cassian_given', 'flag:chv_accounted', 'esteem:vesper:+5'], weight='major'),
        O(t("You. Alive, and mine, for as long as I keep this dry.", "Você. Com vida, e sob a minha posse, enquanto eu mantiver isto seco."), 'owned', do=['flag:chv_cassian_owned', 'flag:chv_accounted', 'conscience:+1'], weight='major'),
        O(t("[Dominate] Read it aloud to your guests.", "[Dominar] Leia em voz alta para os convidados."), 'aloud',
          if_=['art:dominate'], show=True, why=t("[Dominate] you need the art", "[Dominar] você precisa da arte"), do=['flag:chv_cassian_given', 'flag:chv_accounted', 'esteem:vesper:+7'], weight='major'),
    ], speaker='cassian'),
    'aloud': N(t("He stands and reads it in his after-dinner voice, price included, while the string quartet falters one instrument at a time. At the end, from habit, he thanks them all for coming.",
                 "Ele se levanta e lê com a voz dos brindes, preço incluído, enquanto o quarteto de cordas vai parando um instrumento por vez. No fim, por hábito, agradece a todos a presença."), end=True, speaker='narrator'),
    'given': N(t("They take him before the candles are blown out, so he blows them out first. I hope, he says to you at the door, that you are never loved by a man who is good at arithmetic.",
                 "Levam-no antes que soprem as velas, então ele as sopra antes. Espero, diz a você na porta, que nenhum homem bom de aritmética jamais ame você."), end=True),
    'owned': N(t("Every Reeve's key, every letter, every whisper in his district, yours by breakfast. He raises his glass to you, and his hand is perfectly steady, and that is the part to worry about.",
                 "Cada chave de Reeve, cada carta, cada sussurro do distrito, seus até o café da manhã. Ele ergue a taça a você, a mão perfeitamente firme, e é essa a parte com que se preocupar."), end=True, speaker='narrator'),
    'ran': N(t("He goes without his coat. Lucan watches the door for some time after it has shut, and then asks a footman, very politely, to take away the chair with arms.",
               "Ele vai sem o casaco. Lucan olha para a porta um bom tempo depois de ela se fechar, e então pede a um lacaio, com toda a educação, que leve embora a cadeira de braços."), end=True, speaker='narrator'),
    'dead': N(t("It takes less time than the toast would have. Across the table Lucan folds his napkin and says to nobody: there was a reason, you know, he had a reason, and now you will have to wonder.",
                "Leva menos tempo do que levaria o brinde. Do outro lado, Lucan dobra o guardanapo e diz para ninguém: havia um motivo, sabe, ele tinha um motivo, e agora você vai ter de ficar imaginando."), end=True, speaker='narrator'),
}, tags=['kind:chain', 'faction:vesper', 'char:cassian', 'arc:6a', 'needs:pact:vampire', 'needs:flag:seen_chv_5', 'needs:flag:chv_has_proof', 'needs:!flag:chv_accounted']))

# ------------------------------------------------------------------ 6b. the accounting, without proof
SCENES.append(S('chv_6b', 'seraphine', {
    'start': N(t("A house was sold to the Dawn and somebody must have sold it. Your sire owned the house, survived the fire and has no witness but himself; Article Six finds that sufficient, and I wrote Article Six.",
                 "Uma casa foi vendida à Aurora e alguém a vendeu. O seu senhor era dono da casa, sobreviveu ao fogo e não tem testemunha além de si; o Artigo Seis considera isso suficiente, e o Artigo Seis fui eu que escrevi."), [
        O(t("Let me speak to him before you pass it.", "Deixe-me falar com ele antes da sentença."), 'cell'),
        O(t("Then stake my name beside his. If he lied, burn us both.", "Então ponha o meu nome junto do dele. Se mentiu, queime os dois."), 'surety', do=['flag:chv_lucan_saved', 'flag:chv_accounted', 'conscience:-1', 'esteem:vesper:-4'], weight='major'),
        O(t("Article Six is sufficient for me as well.", "O Artigo Seis também me basta."), 'condemn', do=['flag:chv_lucan_condemned', 'flag:chv_accounted', 'conscience:+2', 'esteem:vesper:+6'], weight='major'),
    ]),
    'cell': N(t("They have put him in a room with a shutter that does not quite close. Sit on the dark side, he says, and let me tell you something true while it is still unfashionable.",
                "Puseram-no num quarto com uma janela que não fecha direito. Sente-se do lado escuro, diz, e me deixe contar uma coisa verdadeira enquanto ainda não está na moda."), [
        O(t("Tell me.", "Conte."), 'confess'),
        O(t("[Sire's blood] You do not need to. I would know if it had been you.", "[Sangue do senhor] Não precisa. Eu saberia se tivesse sido você."), 'blood',
          if_=['flag:chv_fed_sire'], show=True, why=t("[Sire's blood] you never drank from him", "[Sangue do senhor] você nunca bebeu dele")),
    ], speaker='narrator'),
    'confess': N(t("I did not sell that house. But in 1807 I sold another, with Cassian Thorne's wife asleep in it, to buy forty-one children a week's start on the Dawn, so if they burn me for this they will merely have the date wrong.",
                   "Aquela casa eu não vendi. Mas em 1807 vendi outra, com a esposa de Cassian Thorne dormindo dentro, para comprar a quarenta e uma crianças uma semana de vantagem sobre a Aurora; se me queimarem por esta, só terão errado a data."), [
        O(t("You will not burn. I will stand surety.", "Você não vai queimar. Eu fico de fiador."), 'surety', do=['flag:chv_lucan_saved', 'flag:chv_accounted', 'conscience:-1', 'esteem:vesper:-4'], weight='major'),
        O(t("Then let the sentence find the right crime late.", "Então deixe a pena achar, tarde, o crime certo."), 'condemn', do=['flag:chv_lucan_condemned', 'flag:chv_accounted', 'conscience:+1', 'esteem:vesper:+6'], weight='major'),
    ]),
    'blood': N(t("For a moment he has no joke at all. Then he says: that is the first evidence offered for me in three centuries, and it is inadmissible, and I should like it on my headstone.",
                 "Por um instante ele não tem piada nenhuma. Depois diz: é a primeira prova a meu favor em três séculos, é inadmissível, e eu a quero na minha lápide."), [
        O(t("Come on. We are going to argue with a Prince.", "Vamos. Temos uma Príncipe com quem discutir."), 'surety', do=['flag:chv_lucan_saved', 'flag:chv_accounted', 'conscience:-2', 'esteem:+3'], weight='major'),
    ]),
    'surety': N(t("Granted. You are now liable for every lie he has ever told and every one he is saving, and I do hope, for the sake of my evening, that he is worth it.",
                  "Concedido. Você passa a responder por todas as mentiras que ele já contou e por todas as que está guardando, e espero sinceramente, pelo bem da minha noite, que ele valha."), end=True),
    'condemn': N(t("They open the shutter at seven. He asks only to face the window, because he has not seen the colour of a morning since the old king, and afterwards the clerk notes that he said oh.",
                   "Abrem a janela às sete. Ele pede apenas para ficar de frente, porque não via a cor de uma manhã desde o velho rei, e depois o escrivão anota que ele disse ah."), end=True, speaker='narrator'),
}, tags=['kind:chain', 'faction:vesper', 'char:seraphine', 'arc:6b', 'needs:pact:vampire', 'needs:flag:seen_chv_5', 'needs:!flag:chv_has_proof', 'needs:!flag:chv_accounted']))

# ------------------------------------------------------------------ 7. the defining choice
SCENES.append(S('chv_7', 'seraphine', {
    'start': N(t("Walk with me; this is the room where the city is kept. Those drawers hold eleven thousand mortals who saw something, filed by street, with what was done to each, and I am offering you the key.",
                 "Venha comigo; esta é a sala onde a cidade é guardada. Essas gavetas têm onze mil mortais que viram alguma coisa, arquivados por rua, com o que foi feito a cada um, e estou oferecendo a você a chave."), [
        O(t("Look for a name I know.", "Procurar um nome conhecido."), 'drawer'),
        O(t("Why me?", "Por que eu?"), 'why'),
        O(t("[Feared] You are offering it because you cannot take me.", "[Temido] Você oferece porque não pode me dobrar."), 'feared',
          if_=['conscience>=4'], show=True, why=t("[Ruthless] the court must have learned to fear you", "[Implacável] a corte precisa ter aprendido a temê-lo")),
    ]),
    'drawer': N(t("Sayle, Lettie, chambermaid, Belfry. The card has your name on it, the date and one word in the Prince's own hand, and you discover that she keeps a card on you as well, directly behind it.",
                  "Sayle, Lettie, camareira, Campanário. A ficha traz o seu nome, a data e uma palavra na letra da própria Príncipe, e você descobre que ela mantém uma ficha sua também, logo atrás."), [
        O(t("Close the drawer.", "Fechar a gaveta."), 'choice'),
    ], speaker='narrator'),
    'why': N(t("Because you have now done the sum at least once: one life against the quiet of all the others. Most of my court can kill, fledgling; almost none of them can subtract.",
               "Porque você já fez a conta ao menos uma vez: uma vida contra o sossego de todas as outras. A maior parte da minha corte sabe matar, neófito; quase ninguém sabe subtrair."), [
        O(t("And the alternatives?", "E as alternativas?"), 'choice'),
    ]),
    'feared': N(t("Yes. How restful, to be understood. Take the key before I decide that being understood is a capital offence.",
                  "Sim. Que descanso, ser compreendida. Pegue a chave antes que eu decida que me compreender é crime capital."), [
        O(t("Let me think in front of your drawers.", "Deixe-me pensar diante das suas gavetas."), 'choice', do=['esteem:vesper:+2']),
    ]),
    'choice': N(t("There is a printer on Fish Street who would set these cards in type by morning, and there is a great deal of lamp oil in this building. I mention both, because I am fair and because I want to watch your face.",
                  "Há um tipógrafo na Rua do Peixe que comporia estas fichas até de manhã, e há bastante óleo de lampião neste prédio. Menciono as duas coisas porque sou justa e porque quero ver a sua cara."), [
        O(t("Give me the key. The quiet will hold.", "Dê-me a chave. O silêncio vai se manter."), 'throne', do=['flag:vamp_ending_throne', 'conscience:+3', 'esteem:vesper:+15', 'give:noctis:codex_vesper*1'], weight='defining',
          confirm=t("You will keep the Masquerade by terror, as the Prince's hand, and the drawers will be yours to fill. This cannot be undone.",
                    "Você guardará a Máscara pelo terror, como a mão da Príncipe, e caberá a você encher as gavetas. Isso não pode ser desfeito.")),
        O(t("Every card goes to Fish Street. Let them know.", "Todas as fichas vão para a Rua do Peixe. Que eles saibam."), 'unmask', do=['flag:vamp_ending_unmasked', 'conscience:-2', 'esteem:vesper:-25', 'grudge:+10'], weight='defining',
          confirm=t("The city will learn what rules it, and your own kind will never forgive you for it. This cannot be undone.",
                    "A cidade saberá o que a governa, e os seus jamais vão lhe perdoar isso. Isso não pode ser desfeito.")),
        O(t("Bring the oil.", "Tragam o óleo."), 'ashes', do=['flag:vamp_ending_ashes', 'conscience:+1', 'esteem:vesper:-15', 'rumour:vamp_prince_fell'], weight='defining',
          confirm=t("The court, its Prince and every secret in these drawers will burn, the merciful ones included. This cannot be undone.",
                    "A corte, a Príncipe e todos os segredos destas gavetas vão queimar, inclusive os misericordiosos. Isso não pode ser desfeito.")),
        O(t("Not tonight.", "Hoje não."), 'wait'),
    ]),
    'throne': N(t("Good. Your first statute may be anything you like; mine was that nobody should whistle on the stairs, and it is astonishing what one learns about a city from who still does.",
                  "Ótimo. O seu primeiro estatuto pode ser o que quiser; o meu foi que ninguém assobiasse na escada, e é espantoso o que se aprende sobre uma cidade por quem continua assobiando."), end=True),
    'unmask': N(t("By six the boys are crying it in the street, and by seven people are reading their own dead on the front page. The Prince sits very straight in her chair and says: you have no idea how frightened they can be.",
                  "Às seis os jornaleiros gritam a notícia na rua, e às sete as pessoas estão lendo os próprios mortos na primeira página. A Príncipe fica muito ereta na cadeira e diz: você não faz ideia do medo de que eles são capazes."), end=True, speaker='narrator'),
    'ashes': N(t("Paper burns upward, and for a while the air is full of names. She does not run, and you realise, too late to use it, that she had left the door unlocked for you.",
                 "Papel queima para cima, e por algum tempo o ar fica cheio de nomes. Ela não corre, e você percebe, tarde demais para que sirva de algo, que ela tinha deixado a porta destrancada para você."), end=True, speaker='narrator'),
    'wait': N(t("Then come back when you have a night you can spare for it. The drawers will keep; that is what they are for.",
                "Então volte quando tiver uma noite para gastar nisso. As gavetas esperam; é para isso que servem."), end=True),
}, tags=['kind:chain', 'faction:vesper', 'char:seraphine', 'arc:7', 'needs:pact:vampire', 'needs:flag:seen_chv_5', 'needs:flag:chv_accounted', 'needs:!flag:vamp_ending_throne', 'needs:!flag:vamp_ending_unmasked', 'needs:!flag:vamp_ending_ashes']))

# ------------------------------------------------------------------ 8a. aftermath: the throne
SCENES.append(S('chv_8a', 'ottoline', {
    'start': N(t("Would it be any trouble to sign. A boy of nine saw his nursemaid fed upon; he has drawn it, rather well, and Article Two waits only on your hand, how very kind.",
                 "Seria algum incômodo assinar. Um menino de nove anos viu a babá servir de ceia; ele desenhou a cena, até bastante bem, e o Artigo Dois só aguarda a sua mão, quanta gentileza."), [
        O(t("Sign.", "Assinar."), 'signed', do=['flag:chv_throne_enforced', 'flag:vamp_chain_done', 'conscience:+3', 'esteem:vesper:+6'], weight='major'),
        O(t("Let me see the drawing.", "Deixe-me ver o desenho."), 'drawing'),
        O(t("[Masquerade] Make him an orphan of a different city, under a different name.", "[Arte] Fazer dele um órfão de outra cidade, com outro nome."), 'vanish',
          if_=['art:masquerade'], show=True, why=t("[Masquerade] you need the art", "[Arte] você precisa da arte da Máscara"), do=['flag:chv_throne_spared', 'flag:vamp_chain_done', 'conscience:-2'], weight='major'),
        O(t("Come back tomorrow night.", "Volte amanhã à noite."), 'later'),
    ]),
    'drawing': N(t("Crayon on butcher's paper: the nursemaid, a tall man bent over her neck and, in the corner, very small, the boy himself, holding up a lamp so that she would not be in the dark for it.",
                   "Giz de cera em papel de açougue: a babá, um homem alto curvado sobre o pescoço dela e, no canto, bem pequeno, o próprio menino, erguendo uma lamparina para que ela não ficasse no escuro."), [
        O(t("Sign it anyway. That is what the key is for.", "Assinar assim mesmo. É para isso que serve a chave."), 'signed', do=['flag:chv_throne_enforced', 'flag:vamp_chain_done', 'conscience:+4', 'esteem:vesper:+6'], weight='major'),
        O(t("New statute. Children are not witnesses; they are children.", "Novo estatuto. Criança não é testemunha; é criança."), 'statute', do=['flag:chv_throne_spared', 'flag:vamp_chain_done', 'conscience:-2', 'esteem:vesper:-5'], weight='major'),
    ], speaker='narrator'),
    'signed': N(t("How very kind. I shall have the drawing filed with the card; we find it saves time if they are kept together.",
                  "Quanta gentileza. Mandarei arquivar o desenho com a ficha; achamos que poupa tempo quando ficam juntos."), end=True),
    'statute': N(t("How very brave, and before supper too. One will have it engrossed, and one will begin, with great regret, a list of those who now wish you dead.",
                   "Quanta coragem, e antes da ceia. Mandarei passar a limpo, e começarei, com imenso pesar, uma lista dos que agora o querem morto."), end=True),
    'vanish': N(t("So he does not exist, and he has a spaniel and is doing poorly at Latin. One has read Article Two nine hundred times and it had never occurred to one that it could be obeyed kindly.",
                  "De modo que ele não existe, tem um cocker e vai mal em latim. Li o Artigo Dois novecentas vezes e nunca me ocorreu que se pudesse cumpri-lo com bondade."), end=True),
    'later': N(t("Of course. Article Two has always been patient; it is the children who grow.",
                 "Naturalmente. O Artigo Dois sempre foi paciente; as crianças é que crescem."), end=True),
}, tags=['kind:chain', 'faction:vesper', 'char:ottoline', 'arc:8a', 'needs:pact:vampire', 'needs:flag:seen_chv_7', 'needs:flag:vamp_ending_throne', 'needs:!flag:vamp_chain_done']))

# ------------------------------------------------------------------ 8b. aftermath: unmasked
SCENES.append(S('chv_8b', 'edmund', {
    'start': N(t("There is garlic nailed over half the doors on my round and a man selling holy water that I happen to know is from the horse trough. They have asked me to fetch one of you to Saint Audrey's, to answer them, and God help me I thought of you.",
                 "Tem alho pregado em metade das portas da minha ronda e um sujeito vendendo água benta que eu sei que é do cocho dos cavalos. Me pediram para levar um de vocês a Santa Audrey, para responder, e Deus me perdoe, pensei em você."), [
        O(t("I will come, and I will answer whatever they ask.", "Eu vou, e respondo o que perguntarem."), 'church'),
        O(t("Let them be afraid. Fear is quiet.", "Que tenham medo. O medo é quieto."), 'fear', do=['flag:chv_unmasked_ruled', 'flag:vamp_chain_done', 'conscience:+3'], weight='major'),
        O(t("[Broadsheet] They have had one version in print. Let them have mine.", "[Jornal] Eles já leram uma versão. Que leiam a minha."), 'paper',
          if_=['flag:masq_scribe_printed'], show=True, why=t("[Broadsheet] no paper has printed your face", "[Jornal] nenhum jornal imprimiu o seu rosto"), do=['flag:chv_unmasked_answered', 'flag:vamp_chain_done', 'conscience:-1'], weight='major'),
    ]),
    'church': N(t("Six hundred people and not one cough. An old woman stands up in the third pew, holds up a photograph in a black frame and asks: was it one of you, and did he suffer.",
                  "Seiscentas pessoas e nem uma tosse. Uma velha se levanta no terceiro banco, ergue um retrato de moldura preta e pergunta: foi um de vocês, e ele sofreu."), [
        O(t("Yes. And yes.", "Foi. E sofreu."), 'truth', do=['flag:chv_unmasked_answered', 'flag:vamp_chain_done', 'conscience:-2', 'esteem:vesper:-5'], weight='major'),
        O(t("Yes. And no, he felt nothing.", "Foi. E não, ele não sentiu nada."), 'lie', do=['flag:chv_unmasked_answered', 'flag:vamp_chain_done']),
        O(t("Ask your questions of the dead.", "Faça as suas perguntas aos mortos."), 'fear', do=['flag:chv_unmasked_ruled', 'flag:vamp_chain_done', 'conscience:+2'], weight='major'),
    ], speaker='narrator'),
    'truth': N(t("She nods, and sits, and the man beside her takes her hand. It is the ugliest sound in the world, six hundred people deciding to go on living next to you.",
                 "Ela assente, se senta, e o homem ao lado lhe toma a mão. É o som mais feio do mundo, seiscentas pessoas decidindo continuar a viver ao seu lado."), end=True, speaker='narrator'),
    'lie': N(t("On the steps afterwards Ned lights his pipe and does not look at you. First night of the new honest world, he says, and you managed nearly four minutes.",
               "Depois, nos degraus, Ned acende o cachimbo sem olhar para você. Primeira noite do novo mundo sincero, diz, e você aguentou quase quatro minutos."), end=True),
    'paper': N(t("It runs on the front page under your own name, with the price of bread on the back. By Sunday people are arguing with it, which is the most civil thing a city has ever done to a monster.",
                 "Sai na primeira página com o seu nome, e o preço do pão no verso. No domingo já tem gente discutindo com o texto, que é a coisa mais civilizada que uma cidade já fez com um monstro."), end=True, speaker='narrator'),
    'fear': N(t("Then I'll go on lighting them earlier every night. You know that's what they ask me for now, friend: earlier.",
                "Então vou continuar acendendo cada noite mais cedo. Sabe que é isso que me pedem agora, amigo: mais cedo."), end=True),
}, tags=['kind:chain', 'faction:vesper', 'char:edmund', 'arc:8b', 'needs:pact:vampire', 'needs:flag:seen_chv_7', 'needs:flag:vamp_ending_unmasked', 'needs:!flag:vamp_chain_done']))

# ------------------------------------------------------------------ 8c. aftermath: ashes
SCENES.append(S('chv_8c', 'seraphine', {
    'start': N(t("Ah. I had hoped it would be you who came to look. A beam has me from the ribs down and the roof is open to the east, so we have perhaps eight minutes, and I find I have never had a conversation that could not be used.",
                 "Ah. Eu esperava que fosse você a vir olhar. Uma viga me prende das costelas para baixo e o telhado está aberto para o leste, de modo que temos uns oito minutos, e descubro que nunca tive uma conversa que não pudesse ser usada."), [
        O(t("Is there anything you want done?", "Há alguma coisa que queira ver feita?"), 'ledger'),
        O(t("How many of those cards did you regret?", "De quantas daquelas fichas você se arrependeu?"), 'regret'),
        O(t("Walk out and leave her to the morning.", "Sair e deixá-la para a manhã."), 'leave', do=['flag:vamp_chain_done', 'conscience:+2'], weight='major'),
        O(t("[Sanguis] Press the rune to her chest and take what eight minutes are worth.", "[Sanguis] Encostar a runa no peito dela e tomar o que valem oito minutos."), 'rune',
          if_=['item:noctis:rune_sanguis*1'], show=True, why=t("[Rune of Sanguis] you carry none", "[Runa de Sanguis] você não carrega nenhuma"), do=['flag:vamp_chain_done', 'conscience:+3', 'give:noctis:vintage_sire*1'], weight='major'),
    ]),
    'regret': N(t("Three hundred and twelve. I counted, at night, which is all the time there is. One goes on signing because stopping would make the earlier signatures into murders.",
                  "Trezentas e doze. Eu contava, à noite, que é todo o tempo que existe. A gente continua assinando porque parar transformaria as primeiras assinaturas em assassinatos."), [
        O(t("And now?", "E agora?"), 'ledger'),
    ]),
    'ledger': N(t("Under the hearthstone there is a tin box that did not burn. It is the register of who they were before I made them nothing, with where they are buried; their mothers are still leaving suppers out.",
                  "Debaixo da pedra da lareira há uma caixa de lata que não queimou. É o registro de quem eles eram antes de eu os tornar nada, com o lugar onde estão enterrados; as mães ainda deixam o jantar posto."), [
        O(t("I will take it to the mothers. Every door.", "Levo às mães. Porta por porta."), 'names', do=['flag:chv_ashes_names', 'flag:vamp_chain_done', 'conscience:-3'], weight='major'),
        O(t("Let it stay buried. They have made their peace.", "Que fique enterrada. Elas já fizeram as pazes."), 'leave', do=['flag:vamp_chain_done']),
    ]),
    'names': N(t("It takes you all of one winter and most of another. The last door is opened by a woman of ninety who reads the line twice and then says: come in, then, it's been getting cold.",
                 "Leva um inverno inteiro e a maior parte de outro. A última porta é aberta por uma mulher de noventa anos, que lê a linha duas vezes e depois diz: entre, então, que estava esfriando."), end=True, speaker='narrator'),
    'leave': N(t("The light comes down the far wall at the speed of a slow reader. You are on the stairs when she begins, in a clear voice and without one mistake, to recite Article One.",
                 "A luz desce a parede do fundo na velocidade de um leitor lento. Você está na escada quando ela começa, com a voz clara e sem um único erro, a recitar o Artigo Um."), end=True, speaker='narrator'),
    'rune': N(t("She laughs while there is breath for it. Good, she says, good, I was so afraid that I had burned for somebody kind.",
                "Ela ri enquanto há fôlego. Ótimo, diz, ótimo, eu tive tanto medo de ter queimado por alguém bondoso."), end=True),
}, tags=['kind:chain', 'faction:vesper', 'char:seraphine', 'arc:8c', 'needs:pact:vampire', 'needs:flag:seen_chv_7', 'needs:flag:vamp_ending_ashes', 'needs:!flag:vamp_chain_done']))
