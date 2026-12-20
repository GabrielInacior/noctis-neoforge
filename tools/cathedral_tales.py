"""The words of the Black Cathedral beyond its notices (tools/rich_black_cathedral.py): pew plaques, stall labels, confessional hours, tomb inscriptions,
desk names, chapel dedications and the litanies on their lecterns. Each entry is (English lines, Portuguese lines), at most four lines; names are not translated.
"""
PEWS = [  # (family, line EN, line PT)
    ('Vane', 'Kept.', 'Reservado.'), ('Pale', 'Kept. Paid.', 'Reservado. Pago.'), ('Reed', 'Kept.', 'Reservado.'), ('Corvin', 'Kept. Quiet.', 'Reservado. Quieto.'),
    ('Mourne', 'Kept.', 'Reservado.'), ('Ashby', 'Kept. Late.', 'Reservado. Atrasado.'), ('Isidore', 'Kept.', 'Reservado.'), ('Calloway', 'Kept. Hooded.', 'Reservado. Encapuzado.'),
    ('Thorn', 'Kept.', 'Reservado.'), ('Wick', 'Kept. Pale.', 'Reservado. Pálido.'), ('Rook', 'Kept.', 'Reservado.'), ('Hale', 'Kept. Unlit.', 'Reservado. Apagado.'),
    ('Quill', 'Kept.', 'Reservado.'), ('Marrow', 'Kept. Third.', 'Reservado. Terceiro.'),
]
STALLS = [  # (role EN, role PT)
    ('Cantor', 'O Cantor'), ('Succentor', 'O Subcantor'), ('Precentor', 'O Precentor'), ('Sub-deacon', 'Subdiácono'), ('Deacon', 'Diácono'), ('Reader', 'Leitor'),
    ('Acolyte', 'Acólito'), ('The one who hums', 'O que cantarola'), ('Page-turner', 'Virador de páginas'), ('The tone-deaf', 'O desafinado'),
]
CONFESS = [  # (booth, confessor EN, PT, hours EN, hours PT)
    ('1', 'Brother Tomas', 'Irmão Tomas', 'Tue and Thu', 'ter e qui'), ('2', 'Deacon Corvin', 'Diácono Corvin', 'Mon and Wed', 'seg e qua'),
    ('3', 'Sister Imelda', 'Irmã Imelda', 'Fri, after dusk', 'sex, à noite'), ('4', 'The Bishop', 'O Bispo', 'By request', 'Sob pedido'),
    ('5', 'Brother Anselm', 'Irmão Anselm', 'Never. Ask.', 'Nunca. Pergunte.'), ('6', 'Sacristan Isidore', 'Sacristão Isidore', 'Sundays', 'Domingos'),
]
TOMBS = [
    (['Here lies Abbot', 'Hale, who kept', 'the Rule and', 'the keys.'], ['Aqui jaz o abade', 'Hale, que guardou', 'a Regra e', 'as chaves.']),
    (['Sister Imelda.', 'She never', 'looked at', 'the font.'], ['Irmã Imelda.', 'Nunca olhou', 'para', 'a pia.']),
    (['Deacon Pale.', 'Named four', 'hundred. Was', 'named once.'], ['Diácono Pale.', 'Nomeou', 'quatrocentos. Foi', 'nomeado uma vez.']),
    (['Brother Edric.', 'He asked.', 'The answer', 'is below.'], ['Irmão Edric.', 'Perguntou.', 'A resposta', 'está abaixo.']),
    (['Here lies no', 'one. Do not', 'look under', 'the lid.'], ['Aqui não jaz', 'ninguém. Não', 'olhe sob', 'a tampa.']),
    (['Bishop Ambrose', 'the Elder. His', 'rule is read', 'still.'], ['Bispo Ambrósio', 'o Velho. Sua', 'regra ainda', 'é lida.']),
    (['A child of the', 'parish. Her', 'mother asked it', 'not hurt.'], ['Uma criança da', 'paróquia. A mãe', 'pediu que', 'não doesse.']),
    (['Saint Vesper', 'the Unlit.', 'Empty. By', 'design.'], ['São Vesper', 'o Apagado.', 'Vazio. De', 'propósito.']),
    (['Copyist Reed.', 'Corrected', 'once. Burned', 'for it.'], ['Copista Reed.', 'Corrigiu', 'uma vez. Queimado', 'por isso.']),
    (['Treasurer Vane.', 'Counted it', 'all. Missed', 'himself.'], ['Tesoureiro Vane.', 'Contou tudo.', 'Esqueceu', 'de si.']),
    (['The bell-ringer.', 'One toll', 'per sin.', 'He ran out.'], ['O sineiro.', 'Uma badalada', 'por pecado.', 'Acabaram.']),
    (['Unnamed.', 'Fed the', 'font. Rest.'], ['Sem nome.', 'Alimentou a', 'pia. Descanse.']),
]
DESKS = [  # (copyist EN, PT, work EN, PT)
    ('Brother Anselm', 'Irmão Anselm', 'Psalter, vol. 3', 'Saltério, vol. 3'), ('Brother Wick', 'Irmão Wick', 'Feast calendar', 'Festas do ano'),
    ('Sister Hale', 'Irmã Hale', 'Hymns, clean copy', 'Hinos, cópia limpa'), ('Brother Edric', 'Irmão Edric', 'The Quiet Rule', 'A Regra Silenciosa'),
    ('Brother Quill', 'Irmão Quill', 'Names of the Lit', 'Nomes dos Acesos'), ('Sister Ashby', 'Irmã Ashby', 'Marginalia (burn)', 'Notas (queimar)'),
    ('Brother Tomas', 'Irmão Tomas', 'Ledger, 3rd copy', 'Livro, 3ª cópia'), ('Deacon Corvin', 'Diácono Corvin', 'Naming rolls', 'Róis de nomeação'),
]
VESTS = [
    (['Bishop\'s', 'vestments.', 'Do not touch.'], ['Vestes do', 'Bispo.', 'Não toque.']), (['Choir robes.', 'Count them.'], ['Túnicas do coro.', 'Conte-as.']),
    (['Hoods, black.', 'Size: any.'], ['Capuzes pretos.', 'Tamanho: qualquer.']), (['Albs for the', 'Naming.'], ['Alvas para a', 'Nomeação.']),
    (['Mended by', 'Sister Imelda.'], ['Remendado pela', 'Irmã Imelda.']), (['Wine stains: cold', 'water, then', 'prayer.'], ['Manchas de vinho:', 'água fria,', 'depois reza.']),
    (['Stoles for the', 'dead and the', 'nearly.'], ['Estolas para os', 'mortos e os', 'quase.']), (['Surplices,', 'white.', 'Not for the', 'unlit.'], ['Sobrepelizes', 'brancas.', 'Não para os', 'apagados.']),
]
FONT = [
    (['Named: Edric', 'Wick. First', 'frost.'], ['Nomeado: Edric', 'Wick. Primeira', 'geada.']), (['Named: a girl.', 'Her mother', 'asked.'], ['Nomeada: uma', 'menina. A mãe', 'pediu.']),
    (['Named: Tomas.', 'He wept.'], ['Nomeado: Tomas.', 'Chorou.']), (['Named: none.', 'The water', 'refused.'], ['Nomeado: ninguém.', 'A água', 'recusou.']),
    (['Named: Ines', 'Calloway. Cold', 'water.'], ['Nomeada: Ines', 'Calloway. Água', 'fria.']), (['Named: the', 'ferryman.'], ['Nomeado: o', 'barqueiro.']),
    (['Named: a monk.', 'He had one', 'already.'], ['Nomeado: um monge.', 'Já tinha', 'um.']), (['Named: Ulla.', 'Her old name', 'is in the drain.'], ['Nomeada: Ulla.', 'O nome antigo', 'está no ralo.']),
]
OSSUARY = [
    (['Row 14: the', 'Quiet.'], ['Fileira 14: os', 'Quietos.']), (['Row 15: the', 'Louder.'], ['Fileira 15: os', 'Mais Altos.']), (['Skulls: left.', 'Long bones:', 'right.'], ['Crânios: esquerda.', 'Ossos longos:', 'direita.']),
    (['The small box', 'is by the door.'], ['A caixa pequena', 'está na porta.']), (['Row 3: the', 'unnamed.'], ['Fileira 3: os', 'sem nome.']), (['Dust here is', 'only dust.'], ['O pó aqui é', 'só pó.']),
    (['Row 9: those', 'who asked.'], ['Fileira 9: os', 'que perguntaram.']), (['Count: 4,112.', 'Recount: 4,113.'], ['Contagem: 4.112.', 'Recontagem: 4.113.']),
]
CHAPELS = [  # (id, dedication EN, PT, book title, author)
    ('veil', ['Chapel of', 'Saint Orsola', 'of the Veil'], ['Capela de', 'Santa Orsola', 'do Véu'], 'Litany of the Veil', 'Sister Imelda'),
    ('thorn', ['Chapel of', 'Saint Brannoc', 'of the Thorn'], ['Capela de', 'São Brannoc', 'do Espinho'], 'Litany of the Thorn', 'Brother Edric'),
    ('salt', ['Chapel of', 'Saint Ysolde', 'of the Salt'], ['Capela de', 'Santa Ysolde', 'do Sal'], 'Litany of the Salt', 'Deacon Corvin Pale'),
    ('lamp', ['Chapel of', 'Saint Quirin', 'of the Lamp'], ['Capela de', 'São Quirino', 'da Lâmpada'], 'Litany of the Lamp', 'Sacristan Isidore'),
    ('glass', ['Chapel of', 'Saint Merewen', 'of the Glass'], ['Capela de', 'Santa Merewen', 'do Vidro'], 'Litany of the Glass', 'Brother Anselm Reed'),
    ('bell', ['Chapel of', 'Saint Oswin', 'of the Bell'], ['Capela de', 'São Oswin', 'do Sino'], 'Litany of the Bell', 'The Bellringer'),
    ('rope', ['Chapel of', 'Saint Hild', 'of the Rope'], ['Capela de', 'Santa Hild', 'da Corda'], 'Litany of the Rope', 'Sister Imelda'),
]
LITANIES = {
    'veil': ('Saint Orsola, who hid the sick behind her own veil; pray for us who hide behind other people\'s. Saint Orsola, who was not seen; pray for those of us who prefer it.',
             'Santa Orsola, que escondeu os doentes atrás do próprio véu; rogai por nós que nos escondemos atrás do véu dos outros. Santa Orsola, que não foi vista; rogai pelos que preferem assim.'),
    'thorn': ('Saint Brannoc, who carried a thorn for forty years rather than ask for help; pray for us. Saint Brannoc, who was finally asked and said no; pray for us twice.',
              'São Brannoc, que carregou um espinho por quarenta anos para não pedir ajuda; rogai por nós. São Brannoc, a quem por fim perguntaram e disse não; rogai por nós duas vezes.'),
    'salt': ('Saint Ysolde, who salted the fields of those who owed her; pray for the fields. Saint Ysolde, who wept into the salt; pray for the debtors.',
             'Santa Ysolde, que salgou os campos de quem lhe devia; rogai pelos campos. Santa Ysolde, que chorou no sal; rogai pelos devedores.'),
    'lamp': ('Saint Quirin, who kept one lamp lit in a house of the unlit; pray for the lamp. Saint Quirin, who forgot to refill it; pray for the house.',
             'São Quirino, que manteve uma lâmpada acesa numa casa de apagados; rogai pela lâmpada. São Quirino, que esqueceu de enchê-la; rogai pela casa.'),
    'glass': ('Saint Merewen, who saw herself in a window and was not afraid; pray for those who are. Saint Merewen, who broke it; pray for the glaziers.',
              'Santa Merewen, que se viu numa janela e não teve medo; rogai por quem tem. Santa Merewen, que a quebrou; rogai pelos vidraceiros.'),
}
LITANIES['bell'] = ('Saint Oswin, who rang the bell for every death and was never thanked; pray for the ringers. Saint Oswin, who rang it once for himself; pray that someone heard.',
                    'São Oswin, que tocou o sino por cada morte e nunca foi agradecido; rogai pelos sineiros. São Oswin, que o tocou uma vez por si mesmo; rogai para que alguém tenha ouvido.')
LITANIES['rope'] = ('Saint Hild, who tied the bell rope in a knot nobody could undo; pray for the knot. Saint Hild, who is said to have undone it; pray for whoever is still holding the other end.',
                    'Santa Hild, que deu na corda do sino um nó que ninguém desfez; rogai pelo nó. Santa Hild, que dizem tê-lo desfeito; rogai por quem ainda segura a outra ponta.')
