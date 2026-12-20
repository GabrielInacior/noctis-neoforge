"""The words of Hrodulf's Den beyond the five caverns' own notices (tools/rich_werewolf_den.py): name stakes, tallies, tags and the extra books.

Every entry is (English lines, Portuguese lines) of at most four lines, 15 characters each so a standing sign shows them whole. Names are the pack's own and are
not translated. Pure data: the profile turns the lists below into Lore signs and places them beside the things they describe.
"""

# ---- the Moot: a seat plaque beside each log bench ------------------------------------------------------------------------------------------------
SEATS = [  # (name, role EN, role PT)
    ('Marit', 'eldest', 'a mais velha'), ('Ingrun', 'skald', 'escaldo'), ('Torvald', 'north ridge', 'crista norte'),
    ('Hild', 'keeps tally', 'guarda a conta'), ('Eirik', 'scout', 'batedor'), ('Dagny', 'pelts', 'peles'),
    ('Njal', 'watches pass', 'vigia a passagem'), ('Sigrid', 'healer', 'curandeira'), ('Orm', 'hauls', 'carrega'),
    ('Fenja', 'the quiet one', 'a calada'), ('Ulf', 'has no vote', 'sem voto'), ('Runa', 'speaks last', 'fala por último'),
]
# the speaking post: what the pack voted, scratched on stakes by the post
VOTES = [
    (['Vote, frost 1:', 'for nine,', 'against three.'], ['Voto, geada 1:', 'nove a favor,', 'três contra.']),
    (['Vote: send', 'Eirik south.', 'Passed. He went.'], ['Voto: mandar', 'Eirik ao sul.', 'Aprovado. Foi.']),
    (['Vote: burn the', 'hunters\' cart.', 'Passed, 11 to 1.'], ['Voto: queimar a', 'carroça.', 'Aprovado, 11 a 1.']),
    (['Vote: spare the', 'boy at the ford.', 'Passed by a howl.'], ['Voto: poupar o', 'menino do vau.', 'Aprovado: um uivo.']),
    (['Vote: war on the', 'longhouse.', 'Hrodulf: no.'], ['Voto: guerra à', 'casa grande.', 'Hrodulf: não.']),
    (['Vote: winter', 'rations by half.', 'Passed. Nobody', 'was happy.'], ['Voto: ração de', 'inverno cortada.', 'Aprovado. Ninguém', 'gostou.']),
]
# a tag beside each trophy skull: what it was and where
TROPHIES = [
    (['Taken at the', 'ford. A big', 'one.'], ['Tomado no', 'vau. Um', 'grande.']),
    (['Taken at', 'night. Did not', 'see us.'], ['Tomado à noite.', 'Não nos', 'viu.']),
    (['This one', 'started it. The', 'second war.'], ['Este começou.', 'A segunda', 'guerra.']),
    (['Taken by Orm.', 'Orm will tell', 'you.'], ['Tomado por Orm.', 'Orm vai', 'contar.']),
    (['Too old to', 'run. We let', 'him try.'], ['Velho demais', 'para correr.', 'Deixamos tentar.']),
    (['Brought home', 'by his own', 'hounds.'], ['Trazido para', 'casa pelos', 'próprios cães.']),
    (['Silver blade.', 'Taken with a', 'gloved hand.'], ['Lâmina de prata.', 'Tomado com', 'luva.']),
    (['Brave. We', 'say so on', 'every one.'], ['Corajoso. Dizemos', 'isso de', 'todos.']),
]
SCROLL_RACKS = [  # a rack of rolled hides beside the post
    (['Hides of the', 'Moot, rolled.', 'Ask Ingrun.'], ['Peles da', 'Assembleia,', 'enroladas.']),
]

# ---- the whelping cavern ------------------------------------------------------------------------------------------------------------------------
PUPS = [  # (name, line EN, line PT)
    ('Aska', 'first born', 'primeira a nascer'), ('Bran', 'bites boots', 'morde botas'), ('Dagrun', 'loud', 'barulhenta'),
    ('Eyvind', 'afraid of snow', 'medo de neve'), ('Gisla', 'steals bones', 'rouba ossos'), ('Hakon', 'the smallest', 'o menor'),
    ('Ivar', 'sleeps first', 'dorme primeiro'), ('Jorun', 'climbs', 'escala'), ('Kolbein', 'howls early', 'uiva cedo'),
]
WHELP_RULES = [
    (['Milk ledger:', 'Gisla 3, Aska 3,', 'Hakon 4. Fair.'], ['Livro do leite:', 'Gisla 3, Aska 3,', 'Hakon 4. Justo.']),
    (['Wet nurse:', 'Sigrid, until', 'the next thaw.'], ['Ama: Sigrid,', 'até o próximo', 'degelo.']),
    (['Who bit Bran?', 'Bran did. Do not', 'ask again.'], ['Quem mordeu Bran?', 'Bran. Não', 'pergunte de novo.']),
    (['Lullaby rota:', 'Runa, Hild,', 'Runa, Ingrun.'], ['Escala de ninar:', 'Runa, Hild,', 'Runa, Ingrun.']),
    (['Do not carry a', 'pup by the neck', 'past the pool.'], ['Não leve filhote', 'pelo cangote', 'perto do poço.']),
    (['Count them in.', 'Count them out.', 'Count again.'], ['Conte na ida.', 'Conte na volta.', 'Conte de novo.']),
]
LIV_TOKENS = [
    (['Liv. Four months.', 'She smelled of', 'milk and smoke.'], ['Liv. Quatro meses.', 'Cheirava a leite', 'e fumaça.']),
    (['One flower a', 'year, never', 'two.'], ['Uma flor por', 'ano, nunca', 'duas.']),
    (['Hrodulf lifts', 'her cairn each', 'spring. Once.'], ['Hrodulf ergue o', 'monte a cada', 'primavera.']),
]

# ---- the larder: a tag on every hanging side --------------------------------------------------------------------------------------------------
LARDER = [
    (['Deer. Hung', 'nine days.'], ['Cervo. Pendurado', 'nove dias.']), (['Boar. Hung', 'six days. Fat.'], ['Javali. Seis', 'dias. Gordo.']),
    (['Hare. Hung', 'two days. Eat', 'now.'], ['Lebre. Dois', 'dias. Coma', 'já.']), (['Elk. The', 'good one. Ask', 'Ingrun.'], ['Alce. O bom.', 'Pergunte a', 'Ingrun.']),
    (['Goose. Hung', 'by the feet.'], ['Ganso. Pelos', 'pés.']), (['Salted. Do not', 'rinse.'], ['Salgado. Não', 'lave.']),
    (['Smoked. Three', 'nights more.'], ['Defumado. Mais', 'três noites.']), (['Cured. Counted', 'at frost.'], ['Curado. Contado', 'na geada.']),
    (['Trout. The', 'river was kind.'], ['Truta. O rio', 'foi gentil.']), (['Mutton. We paid', 'the shepherd.'], ['Carneiro. Pagamos', 'o pastor.']),
    (['Bear. Do not', 'ask who.'], ['Urso. Não', 'pergunte quem.']), (['Rabbit. Pups', 'only.'], ['Coelho. Só', 'filhotes.']),
    (['Heart. For', 'the hunter', 'who led.'], ['Coração. Para', 'o caçador que', 'liderou.']), (['Marrow. For the', 'ill and the', 'old.'], ['Tutano. Para', 'doentes e', 'velhos.']),
]
BARRELS = [
    (['Salt.', 'Wet. Dry. Wet.'], ['Sal. Molhado.', 'Seco. Molhado.']), (['Brine. Cover', 'the lid.'], ['Salmoura. Cubra', 'a tampa.']),
    (['Lard. Stirred', 'at dawn.'], ['Banha. Mexida', 'ao amanhecer.']), (['Berries. Last', 'year\'s.'], ['Frutas. Do ano', 'passado.']),
    (['Fish oil. It', 'smells. It heals.'], ['Óleo de peixe.', 'Fede. Cura.']), (['Meal. The rats', 'know. Count.'], ['Farinha. Os ratos', 'sabem. Conte.']),
    (['Ale. Moot', 'nights only.'], ['Cerveja. Só em', 'Assembleia.']), (['Water. Boil', 'it first.'], ['Água. Ferva', 'primeiro.']),
]
SMOKER_TAGS = [
    (['Smoker one:', 'birch. Slow.'], ['Defumador um:', 'bétula. Lento.']),
    (['Smoker two:', 'juniper. For', 'the elk.'], ['Defumador dois:', 'zimbro. Para', 'o alce.']),
    (['Smoker three:', 'do not open.', 'Ingrun is in.'], ['Defumador três:', 'não abra.', 'Ingrun está.']),
]

# ---- the moon pool: a rune beside each stone, an offering tag beside each candle -----------------------------------------------------------------
RUNES = [
    (['Rune of the', 'open door.'], ['Runa da porta', 'aberta.']), (['Rune of the', 'long road.'], ['Runa da', 'longa estrada.']),
    (['Rune of the', 'empty bowl.'], ['Runa da tigela', 'vazia.']), (['Rune of the', 'one who stays.'], ['Runa de quem', 'fica.']),
    (['Rune of the', 'first howl.'], ['Runa do', 'primeiro uivo.']), (['Rune of the', 'last howl.'], ['Runa do', 'último uivo.']),
    (['Rune of the', 'bitten hand.'], ['Runa da', 'mão mordida.']), (['Rune of the', 'quiet water.'], ['Runa da', 'água quieta.']),
    (['Rune of the', 'second moon.'], ['Runa da', 'segunda lua.']), (['Rune of the', 'wolf who', 'turned back.'], ['Runa do', 'lobo que', 'voltou.']),
]
OFFERINGS = [
    (['For Tove. Lost', 'at the ford.'], ['Para Tove. Perdida', 'no vau.']), (['For Arne. A', 'bone, as asked.'], ['Para Arne. Um', 'osso, como pediu.']),
    (['For the pup', 'who did not', 'wake.'], ['Para o filhote', 'que não', 'acordou.']), (['For Hallveig.', 'She hated', 'this pool.'], ['Para Hallveig.', 'Odiava', 'este poço.']),
    (['For a hunter.', 'He had a name.', 'We forget it.'], ['Para um caçador.', 'Tinha nome.', 'Esquecemos.']), (['For Oona\'s', 'wife. A candle', 'a year.'], ['Para a esposa de', 'Oona. Uma vela', 'por ano.']),
    (['For Siv. Her', 'knife. She left', 'it here.'], ['Para Siv. A faca.', 'Deixou', 'aqui.']), (['For whoever', 'is next.'], ['Para quem for', 'o próximo.']),
]
POOL_BOOK_NOTES = [
    (['The water is', 'cold because', 'it listens.'], ['A água é fria', 'porque', 'escuta.']),
    (['Do not count', 'the candles.', 'They count you.'], ['Não conte', 'as velas.', 'Elas contam você.']),
]

# ---- the Taken: a plaque on every rack ---------------------------------------------------------------------------------------------------------
HUNTERS = [  # (name, what EN, what PT, where EN, where PT)
    ('Piotr Vane', 'crossbow', 'besta', 'the ford', 'o vau'), ('Edda Wick', 'iron axe', 'machado de ferro', 'the ridge', 'a crista'),
    ('Tomas Aldren', 'boots', 'botas', 'the larder', 'a despensa'), ('Karl Ostrow', 'shield', 'escudo', 'the pass', 'a passagem'),
    ('Iris Penn', 'lead shot', 'balas de chumbo', 'the pine road', 'a trilha dos pinhos'), ('Garrick Moll', 'chain shirt', 'cota de malha', 'the bridge', 'a ponte'),
    ('Lena Ferrow', 'hunting sword', 'espada de caça', 'the snow', 'a neve'), ('Cob Haldane', 'a lantern', 'uma lanterna', 'the east door', 'a porta leste'),
    ('Wend Rusk', 'stakes', 'estacas', 'the moot', 'a assembleia'), ('Anselm Dray', 'a hound', 'um cão', 'the cold spring', 'a nascente fria'),
    ('Josefa Quill', 'silver shot', 'balas de prata', 'the pool', 'o poço'), ('Rurik Sand', 'nothing', 'nada', 'unknown', 'desconhecido'),
]
TAKEN_EXTRA = [
    (['Kin may claim', 'what is theirs.', 'Once.'], ['A família pode', 'reclamar o seu.', 'Uma vez.']),
    (['Oiled each', 'new moon by', 'Old Marit.'], ['Oleado a cada', 'lua nova pela', 'velha Marit.']),
    (['Nothing here', 'was bought.', 'Nothing was lost', 'without a fight.'], ['Nada aqui foi', 'comprado. Nada', 'se perdeu sem', 'luta.']),
    (['Silver is', 'kept apart.', 'Gloves.'], ['Prata fica à', 'parte.', 'Luvas.']),
]

# ---- tunnels ---------------------------------------------------------------------------------------------------------------------------------------
TUNNEL = [
    (['Left: the Moot.', 'Right: the', 'larder.'], ['Esquerda: a', 'Assembleia.', 'Direita: despensa.']),
    (['Quiet. Pups', 'sleep ahead.'], ['Silêncio. Filhotes', 'dormem à frente.']),
    (['Water ahead.', 'Do not drink.'], ['Água à frente.', 'Não beba.']),
    (['Two howls', 'means turn back.'], ['Dois uivos', 'é voltar.']),
    (['Wipe your', 'boots. We mean', 'it.'], ['Limpe as botas.', 'Falamos', 'sério.']),
    (['This way to', 'the Taken.', 'Hats off.'], ['Por aqui, os', 'Tomados.', 'Chapéus fora.']),
    (['Smoke ahead.', 'Somebody is', 'cooking.'], ['Fumaça à frente.', 'Alguém', 'cozinha.']),
    (['Mind your', 'head. Mind', 'your tail.'], ['Cuidado com a', 'cabeça. Com a', 'cauda.']),
    (['The deeper,', 'the older.'], ['Quanto mais fundo,', 'mais antigo.']),
    (['Marked by', 'Eirik: safe', 'to here.'], ['Marcado por', 'Eirik: seguro', 'até aqui.']),
    (['Silver has', 'been this way.', 'Stay low.'], ['Prata passou por', 'aqui. Fique', 'baixo.']),
    (['Tally, winter:', 'three hunters.'], ['Contagem, inverno:', 'três caçadores.']),
]

# ---- the extra books (title, author, pages) ----------------------------------------------------------------------------------------------------
BOOKS = {
    'howl_count': ("The Count of Howls", 'Hild', [
        ('One howl: here. Two: danger. Three: come home. Four was never agreed, and so when Eirik howled it the whole pack stood still and listened to the cave.',
         'Um uivo: aqui. Dois: perigo. Três: volte para casa. Nunca combinamos o quarto, e quando Eirik o uivou a matilha inteira parou para ouvir a caverna.'),
        ('Votes this winter: eleven. Votes won by the loudest: nine. Votes won by Marit saying nothing: two. I count the quiet ones as howls.',
         'Votos neste inverno: onze. Ganhos pelo mais alto: nove. Ganhos por Marit calada: dois. Conto os silêncios como uivos.'),
    ]),
    'three_wars': ("The Three Wars", 'Hrodulf', [
        ('The first war was for the river and we were right. The second was for a pup they took and we were right. The third was for nothing a wolf could name and I will not write who was right.',
         'A primeira guerra foi pelo rio e tínhamos razão. A segunda por um filhote que levaram e tínhamos razão. A terceira por nada que um lobo saiba nomear e não escreverei quem tinha razão.'),
        ('I am told that I am kind on a Friday. I am kind on Fridays because Monday I counted the dead.',
         'Dizem que sou gentil às sextas. Sou gentil às sextas porque na segunda contei os mortos.'),
    ]),
    'pup_chart': ("The Count of Teeth", 'Sigrid', [
        ('Aska has eleven teeth and bites like twenty. Bran has nine and a boot. Hakon has seven and the appetite of a bear; feed him last and he will not forgive it.',
         'Aska tem onze dentes e morde como vinte. Bran tem nove e uma bota. Hakon tem sete e o apetite de um urso; alimente-o por último e ele não perdoará.'),
        ('A pup that will not eat is not ill. A pup that will not sleep is not ill. A pup that will not look at the door is. Take that one to the fire.',
         'Filhote que não come não está doente. Filhote que não dorme não está doente. Filhote que não olha para a porta está. Leve esse ao fogo.'),
    ]),
    'bedtime': ("The Story Each Night", 'Runa', [
        ('Once there was a wolf who was not afraid of the hunters. Do not ask what happened to him. Once there was a wolf who was afraid, and he is the one telling you this.',
         'Era uma vez um lobo que não temia os caçadores. Não pergunte o que lhe aconteceu. Era uma vez um lobo que temia, e é ele quem conta isto.'),
    ]),
    'meat_tally': ("The Tally of Meat", 'Ingrun the Skald', [
        ('Larder, frost eleven: deer nine, boar four, elk one, hares past counting, and a hunter\'s ox that arrived on its own. We do not eat what walks in. We eat what we are given.',
         'Despensa, geada onze: cervos nove, javalis quatro, alce um, lebres sem conta e um boi de caçador que chegou sozinho. Não comemos o que entra. Comemos o que nos dão.'),
        ('Hung nine days: seven. Hung six: two. Not hung: none. Hrodulf asks every year and every year the answer is the same.',
         'Pendurados nove dias: sete. Seis: dois. Sem pendurar: nenhum. Hrodulf pergunta todo ano e todo ano a resposta é a mesma.'),
    ]),
    'last_answers': ("The Pool's Last Answers", 'Oona Who Answers', [
        ('Asked: will the hunters come back? The pool showed a lantern and a man not carrying it. Asked: will the pack? The pool showed the same lantern.',
         'Perguntei: os caçadores voltarão? O poço mostrou uma lanterna e um homem sem ela. Perguntei: a matilha? O poço mostrou a mesma lanterna.'),
    ]),
    'offerings': ("What We Leave", 'Old Marit', [
        ('A bone for the lost. A candle for the loved. A knife for the ones we should have stopped. The pool takes none of it; the pack does, in spring, when the water is low.',
         'Um osso para os perdidos. Uma vela para os amados. Uma faca para quem devíamos ter detido. O poço não leva nada; a matilha leva, na primavera, quando a água baixa.'),
    ]),
    'kin_ledger': ("What the Kin Ask", 'Old Marit', [
        ('Eleven came asking for what we hold. Four were given a name and a place. Seven left without a word, and I do not know which of them was right.',
         'Onze vieram pedir o que guardamos. Quatro receberam um nome e um lugar. Sete foram sem uma palavra, e não sei qual deles estava certo.'),
    ]),
    'vault_ledger': ("The Heap", 'Hrodulf', [
        ('What is in this room is not mine. It was the pack\'s and then it was the hunters\' and then, for a while, it was the Moot\'s. I keep it because nobody else will carry it.',
         'O que há nesta sala não é meu. Foi da matilha, depois dos caçadores e depois, por um tempo, da Assembleia. Eu guardo porque ninguém mais vai carregar.'),
    ]),
}

# ---- chest names --------------------------------------------------------------------------------------------------------------------------------
CHEST_NAMES = {
    'moot': ('The Moot Chest', 'O Baú da Assembleia'),
    'pups': ('The Pups\' Things', 'As Coisas dos Filhotes'),
    'larder': ('Cold Store', 'Depósito Frio'),
    'larder2': ('Ingrun\'s Salt', 'O Sal de Ingrun'),
    'pool': ('Left at the Pool', 'Deixado no Poço'),
    'taken': ('Kept for Their Kin', 'Guardado para a Família'),
    'taken2': ('Do Not Wear', 'Não Vista'),
}
