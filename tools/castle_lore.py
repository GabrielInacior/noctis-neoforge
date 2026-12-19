"""Text of the signs and books of Countess Maren's castle (the crimson_castle dungeon), English first, Portuguese beside it.

Every line the game shows is a translation key: signs and book pages carry {"translate": key}, so en_us is the source and pt_br is written from here by
`python tools/castle_lore.py` (the other languages fall back to English). `tools/i18n_tables_castle.py` hands the English to tools/i18n.py. Keys are
`noctis.misc.castle.<kind>.<id>.<n>`. Names match docs/DIALOGUE_FLAGS.md: Countess Maren keeps a plaster cast of every face that ever mattered to her
(four hundred and seventeen), and one empty frame in the Long Gallery is for her own face.

    python tools/castle_lore.py        merge the Portuguese into pt_br.json (idempotent)
"""
import json
from pathlib import Path

LANG = Path(__file__).resolve().parents[1] / 'src/main/resources/assets/noctis/lang'
PREFIX = 'noctis.misc.castle.'

# sign id -> ([English lines], [Portuguese lines]); four lines at most, about fourteen characters a line
SIGNS = {
    'chapel': (['Chapel of', 'Saint Vesper', 'Pray quietly'], ['Capela de', 'São Vesper', 'Reze baixo']),
    'guard_hall': (['Guard Hall', 'State your', 'name'], ['Sala da Guarda', 'Diga seu', 'nome']),
    'armoury': (['Armoury', 'No silver', 'in stock'], ['Armaria', 'Não há prata', 'em estoque']),
    'kitchen': (['Kitchen', 'Do not', 'ask what'], ['Cozinha', 'Não', 'pergunte o quê']),
    'barracks': (['Barracks', 'Lights out', 'at dawn'], ['Quartel', 'Luzes apagadas', 'ao amanhecer']),
    'dormitory': (['Servants', 'Dormitory', 'Quiet hours'], ['Dormitório', 'dos Criados', 'Silêncio']),
    'sewing': (['Sewing Room', 'Linen and', 'shrouds'], ['Costura', 'Linho e', 'mortalhas']),
    'infirmary': (['Infirmary', 'Bring your', 'own blood'], ['Enfermaria', 'Traga seu', 'próprio sangue']),
    'larder': (['Larder', 'Cellar key', 'with the cook'], ['Despensa', 'A chave da adega', 'fica com a cozinheira']),
    'gallery': (['The Long', 'Gallery', 'Faces that', 'mattered'], ['A Galeria', 'Longa', 'Rostos que', 'importaram']),
    'empty_frame': (['Reserved', 'for the last', 'sitting'], ['Reservado', 'para a última', 'pose']),
    'great_hall': (['The Great', 'Hall', 'Dinner at dusk'], ['O Grande', 'Salão', 'Jantar ao anoitecer']),
    'chancery': (['Chancery', 'Ledgers', 'and seals'], ['Chancelaria', 'Livros-razão', 'e selos']),
    'war_room': (['War Room', 'Rooks and', 'wolves'], ['Sala de Guerra', 'Torres e', 'lobos']),
    'library': (['Library', 'Silence,', 'please'], ['Biblioteca', 'Silêncio,', 'por favor']),
    'cartography': (['Map Room', 'Mind the', 'ink'], ['Sala dos Mapas', 'Cuidado', 'com a tinta']),
    'landing': (["The Countess's", 'wing', 'Knock twice'], ['Ala da', 'Condessa', 'Bata duas vezes']),
    'atelier': (['Atelier', 'of Casts', 'Plaster, wax', 'and patience'], ['Ateliê', 'de Moldes', 'Gesso, cera', 'e paciência']),
    'bedchamber': (['Private', 'Chambers'], ['Aposentos', 'Privados']),
    'dressing': (['Dressing', 'Room'], ['Camarim']),
    'oratory': (['Oratory', 'She prays', 'to no one'], ['Oratório', 'Ela reza', 'a ninguém']),
    'marshal': (["Marshal's", 'Quarters', 'No visitors'], ['Aposentos do', 'Marechal', 'Sem visitas']),
    'counting_house': (['Counting', 'House', 'Mind the sums'], ['Casa de', 'Contas', 'Atenção às somas']),
    'strongroom': (['Strongroom', 'The Countess', 'keeps the key'], ['Casa-forte', 'A Condessa', 'guarda a chave']),
    'treasury': (['Treasury', 'Touch', 'nothing'], ['Tesouro', 'Não toque', 'em nada']),
    'stair': (['Up: the', "Countess's", 'wing'], ['Acima: a ala', 'da Condessa']),
    'stair_down': (['Down: the', 'gallery'], ['Abaixo: a', 'galeria']),
    'hall_door': (['The Throne', 'Hall', 'Knock, then', 'kneel'], ['O Salão', 'do Trono', 'Bata, depois', 'ajoelhe-se']),
}

# book id -> (title, author, [(English page, Portuguese page)])
BOOKS = {
    'ledger': ("The Steward's Ledger", 'Osric Vane', [
        ('Candles, 300. Wine, 41 casks. Plaster of Paris, 9 barrels, again. The Countess asks no price for her hobbies and the town pays it anyway.',
         'Velas, 300. Vinho, 41 barris. Gesso de Paris, 9 tonéis, de novo. A Condessa não pergunta o preço de seus passatempos e a cidade paga mesmo assim.'),
        ('Item: one strongroom key, in my keeping. Item: one copy, in the Marshal\'s. The Countess does not know about the copy. Item: my own sum does not balance, and has not since June.',
         'Item: uma chave da casa-forte, comigo. Item: uma cópia, com o Marechal. A Condessa não sabe da cópia. Item: minha própria conta não fecha, e não fecha desde junho.'),
    ]),
    'sittings': ("The Sitting Book", 'Countess Maren', [
        ('Four hundred and seventeen sittings. Each face dried well, each mask is dusted on Fridays. I remember who laughed.',
         'Quatrocentas e dezessete poses. Cada rosto secou bem, cada máscara é espanada às sextas. Eu me lembro de quem riu.'),
        ('The empty frame is mine. I will not sit for a stranger, and there is no one left I trust to hold the plaster steady while I stop breathing.',
         'A moldura vazia é minha. Não posarei para um estranho, e não resta ninguém em quem eu confie para segurar o gesso firme enquanto eu paro de respirar.'),
    ]),
    'orders': ("The Marshal's Orders", 'Marshal Caius Vell', [
        ('Rooks on the north wall at dusk, wolves in the yard. Nobody takes the east stair without a lantern: the Hunters have been counting our windows.',
         'Corvos na muralha norte ao anoitecer, lobos no pátio. Ninguém sobe a escada leste sem lanterna: os Caçadores têm contado nossas janelas.'),
        ('If the Countess falls, the keep falls with her. If the keep falls, the cellar key is behind the hearth in my room. Burn this page.',
         'Se a Condessa cair, o torreão cai com ela. Se o torreão cair, a chave da adega está atrás da lareira do meu quarto. Queime esta página.'),
    ]),
    'sermon': ("Notes for a Sermon", 'Brother Aldwin', [
        ('Tonight I preach on mercy to a congregation that does not breathe. They listen well. The Countess sits in the front pew and corrects my Latin.',
         'Esta noite prego sobre a misericórdia a uma congregação que não respira. Ouvem bem. A Condessa se senta no primeiro banco e corrige meu latim.'),
    ]),
    'cook': ("The Cook's Book", 'Mother Hesk', [
        ('Roast for the household, blood pudding for the Countess, nothing at all for the guests who stay past the third course. Keep the cellar door locked.',
         'Assado para a casa, morcela para a Condessa, nada para os convidados que ficam além do terceiro prato. Mantenha a porta da adega trancada.'),
    ]),
    'jailer': ("The Jailer's Log", 'Tobias Grim', [
        ('Cell nine will not stay shut. The wall behind the cistern is hollow: I heard a draught and a footstep, and I am not paid to look.',
         'A cela nove não fica fechada. A parede atrás da cisterna é oca: ouvi uma corrente de ar e um passo, e não me pagam para olhar.'),
        ('The crypt wall is cracked at the south end, in the empty alcove between two coffins. The Countess had it so a dead man could be fetched in a hurry. A pick will do.',
         'A parede da cripta está rachada no extremo sul, no nicho vazio entre dois caixões. A Condessa a quis assim para buscar um morto às pressas. Uma picareta basta.'),
    ]),
    'astronomer': ("Observations", 'Lysander Crowe', [
        ('The red star has moved again. The Countess says that is what red stars do. I am no longer sure she means the star.',
         'A estrela vermelha se moveu de novo. A Condessa diz que é o que as estrelas vermelhas fazem. Já não tenho certeza de que ela fale da estrela.'),
    ]),
    'smith': ("The Smith's Tally", 'Brenna Ashfall', [
        ('Forty blades, sixty arrowheads, one very large set of tongs for something I was told not to ask about. Silver is not stocked. Nobody asked why.',
         'Quarenta lâminas, sessenta pontas de flecha, um par muito grande de tenazes para algo sobre o qual me disseram para não perguntar. Prata não há. Ninguém perguntou por quê.'),
    ]),
    'nurse': ("A Maid's Complaint", 'Ines Marrow', [
        ('The Countess sleeps by day, which is fine, and sits up by night in the atelier among the masks, which is not. One of them has started to look like me.',
         'A Condessa dorme de dia, o que está bem, e fica acordada à noite no ateliê entre as máscaras, o que não está. Uma delas começou a se parecer comigo.'),
    ]),
}

# extra single lines (labels on the doors, the plaques of the gallery)
LINES = {
    'plaque.1': ('Lady Isolde, who sang.', 'Lady Isolde, que cantava.'),
    'plaque.2': ('The Bishop, who forgave.', 'O Bispo, que perdoava.'),
    'plaque.3': ('A Hunter, who did not.', 'Um Caçador, que não perdoava.'),
    'plaque.4': ('Maren herself: not yet.', 'A própria Maren: ainda não.'),
    'key.treasury': ('Strongroom Key', 'Chave da Casa-forte'),
    'key.treasury.lore': ("The Countess's chests answer to it.", 'Os baús da Condessa respondem a ela.'),
    'key.cellar': ('Cellar Key', 'Chave da Adega'),
    'key.cellar.lore': ('Opens what the cook keeps locked.', 'Abre o que a cozinheira mantém trancado.'),
    'key.vault': ('Crypt Key', 'Chave da Cripta'),
    'key.vault.lore': ('Cold to the touch. It was never meant for the living.', 'Fria ao toque. Nunca foi feita para os vivos.'),
}


def keys():
    """{key: (en, pt)} for everything above."""
    out = {}
    for sid, (en, pt) in SIGNS.items():
        for i, (a, b) in enumerate(zip(en, pt), 1):
            out[f'{PREFIX}sign.{sid}.{i}'] = (a, b)
    for bid, (title, author, pages) in BOOKS.items():
        for i, (a, b) in enumerate(pages, 1):
            out[f'{PREFIX}book.{bid}.{i}'] = (a, b)
    for k, (a, b) in LINES.items():
        out[PREFIX + k] = (a, b)
    return out


def sign_keys(sid):
    return [f'{PREFIX}sign.{sid}.{i}' for i in range(1, len(SIGNS[sid][0]) + 1)]


def book_keys(bid):
    return [f'{PREFIX}book.{bid}.{i}' for i in range(1, len(BOOKS[bid][2]) + 1)]


def main():
    p = LANG / 'pt_br.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    n = 0
    for k, (en, pt) in keys().items():
        if d.get(k) != pt:
            d[k] = pt
            n += 1
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(len(keys()), 'keys,', n, 'written to pt_br.json')


if __name__ == '__main__':
    main()
