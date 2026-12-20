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

# small notices hung at eye height in every room of a theme (tools/dungeon_rich.wall_notes); the castle's own voices: the steward's counting, the Marshal's
# orders, the cook, the seamstresses, the plaster-room (docs/LORE.md: four hundred and seventeen faces)
SIGNS.update({
    'n_417': (['Cast no. 417', 'dried well.', 'Dust on Friday.'], ['Molde n.º 417', 'secou bem.', 'Espane na sexta.']),
    'n_face': (['Do not look', 'a mask in', 'the eyes.'], ['Não encare', 'uma máscara', 'nos olhos.']),
    'n_plaster': (['Plaster: nine', 'barrels. Again.'], ['Gesso: nove', 'tonéis. De novo.']),
    'n_knock': (['Knock twice.', 'Then wait.'], ['Bata duas vezes.', 'Depois espere.']),
    'n_dusk': (['Dinner at', 'dusk. Be', 'seated.'], ['Jantar ao', 'anoitecer. Esteja', 'sentado.']),
    'n_wine': (['41 casks.', 'Who counted?'], ['41 barris.', 'Quem contou?']),
    'n_candle': (['Candles: 300.', 'Not one more.'], ['Velas: 300.', 'Nem uma a mais.']),
    'n_june': (['The sums have', 'not closed', 'since June.'], ['As contas não', 'fecham desde', 'junho.']),
    'n_copy': (['One key, one', 'copy. Ask', 'neither.'], ['Uma chave, uma', 'cópia. Não', 'pergunte.']),
    'n_rooks': (['Rooks hold', 'the wall.', 'Wolves, the road.'], ['Torres seguram', 'a muralha.', 'Lobos, a estrada.']),
    'n_post': (['Post relief', 'at the bell.'], ['Troca de posto', 'ao sino.']),
    'n_silver': (['No silver', 'past this', 'line.'], ['Sem prata', 'além desta', 'linha.']),
    'n_whet': (['Whet your', 'own blade.'], ['Afie sua', 'própria lâmina.']),
    'n_names': (['Give your name', 'at the gate.', 'It is kept.'], ['Dê seu nome', 'no portão.', 'Ele é guardado.']),
    'n_cook': (['Do not ask', 'the cook', 'what is in it.'], ['Não pergunte', 'à cozinheira', 'o que leva.']),
    'n_linen': (['Linen and', 'shrouds are', 'one order.'], ['Linho e', 'mortalhas são', 'uma encomenda.']),
    'n_hush': (['Quiet hours', 'begin at', 'sundown.'], ['Silêncio', 'começa ao', 'pôr do sol.']),
    'n_basin': (['Basin is for', 'hands. Only', 'hands.'], ['A bacia é para', 'mãos. Só', 'mãos.']),
    'n_cellar': (['Cellar key', 'stays with', 'the cook.'], ['A chave da adega', 'fica com a', 'cozinheira.']),
    'n_pray': (['She prays', 'to no one.', 'Do not ask.'], ['Ela reza', 'a ninguém.', 'Não pergunte.']),
    'n_vesper': (['Saint Vesper,', 'keep the', 'dark kind.'], ['São Vesper,', 'guarde a', 'escuridão gentil.']),
    'n_bones': (['They were', 'counted. They', 'are still ours.'], ['Foram', 'contados. Ainda', 'são nossos.']),
    'n_dive': (['Third dive.', 'Do not drink', 'the water.'], ['Terceiro mergulho.', 'Não beba', 'a água.']),
    'n_sit': (['Sit still.', 'The wax is', 'warm.'], ['Fique quieto.', 'A cera está', 'quente.']),
    'n_ink': (['Mind the ink.', 'Maps are not', 'toys.'], ['Cuidado com a', 'tinta. Mapas', 'não são brinquedo.']),
    'n_seal': (['Seals are', 'broken by', 'the owner.'], ['Selos só', 'quebram pelo', 'dono.']),
    'n_pick': (['A cracked wall', 'is only a', 'wall.'], ['Parede rachada', 'é só uma', 'parede.']),
    'n_empty': (['One frame is', 'still empty.'], ['Uma moldura', 'ainda está vazia.']),
    'n_ledger': (['Items, not', 'excuses.'], ['Itens, não', 'desculpas.']),
    'n_fire': (['Hearth out', 'before bed.'], ['Apague a lareira', 'antes de dormir.']),
})
notes = {
    'war': ['n_rooks', 'n_post', 'n_silver', 'n_whet', 'n_names', 'n_pick', 'n_copy'],
    'service': ['n_cook', 'n_linen', 'n_hush', 'n_basin', 'n_cellar', 'n_wine', 'n_candle', 'n_fire', 'n_plaster'],
    'holy': ['n_pray', 'n_vesper', 'n_bones', 'n_candle', 'n_417'],
    'crypt': ['n_bones', 'n_dive', 'n_417', 'n_vesper', 'n_face'],
    'living': ['n_417', 'n_face', 'n_plaster', 'n_knock', 'n_dusk', 'n_june', 'n_copy', 'n_ink', 'n_seal', 'n_sit', 'n_empty', 'n_ledger', 'n_wine'],
}

# book id -> (title, author, [(English page, Portuguese page)])
BOOKS = {
    'ledger': ("The Steward's Ledger", 'Osric Vane', [
        ('Candles, 300. Wine, 41 casks. Plaster of Paris, 9 barrels, again. The Countess asks no price for her hobbies and the town pays it anyway.',
         'Velas, 300. Vinho, 41 barris. Gesso de Paris, 9 tonéis, de novo. A Condessa não pergunta o preço de seus passatempos e a cidade paga mesmo assim.'),
        ('Item: the study behind the map room has no door, because the Countess does not want one. The wall at the second window is only cracked brick. Knock, then use a pick.',
         'Item: o gabinete atrás da sala dos mapas não tem porta, porque a Condessa não quer uma. A parede na segunda janela é só tijolo rachado. Bata, depois use uma picareta.'),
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

# the towers, the barbican and the cistern (castle_towers.py)
SIGNS.update({
    'watch_post': (['North Tower', 'Watch Post', 'Report at dusk'], ['Torre Norte', 'Posto de Guarda', 'Reporte ao anoitecer']),
    'archers': (["Archers' Loft", 'Count your', 'arrows twice'], ['Sótão dos Arqueiros', 'Conte suas', 'flechas duas vezes']),
    'beacon': (['Beacon Room', 'Lit only on', "the Marshal's word"], ['Sala do Farol', 'Acesa só com a', 'palavra do Marechal']),
    'lookout': (['Lookout', 'Do not lean', 'out'], ['Vigia', 'Não se', 'debruce']),
    'observatory': (['Observatory', 'Mind the', 'lens'], ['Observatório', 'Cuidado com', 'a lente']),
    'orrery': (['Orrery', 'Do not touch', 'the red planet'], ['Planetário', 'Não toque', 'no planeta vermelho']),
    'mask_archive': (['Mask Archive', 'Four hundred', 'and seventeen'], ['Arquivo de Máscaras', 'Quatrocentas', 'e dezessete']),
    'ossuary': (['Ossuary Tower', 'Bring your', 'own candle'], ['Torre do Ossuário', 'Traga sua', 'própria vela']),
    'gatehouse': (['Gatehouse', 'Name, house,', 'and purpose'], ['Guarita', 'Nome, casa', 'e propósito']),
    'winch': (['Winch Room', 'Oil to the left,', 'chains to the right'], ['Sala do Guincho', 'Óleo à esquerda,', 'correntes à direita']),
    'sluice': (['Sluice', 'Keep it', 'closed'], ['Comporta', 'Mantenha', 'fechada']),
    'cistern': (['The Cistern', 'Water level', 'is marked in', 'blood'], ['A Cisterna', 'O nível da água', 'é marcado em', 'sangue']),
    'stacks': (['Stacks', 'Return what you', 'borrow'], ['Estantes', 'Devolva o que', 'tomar emprestado']),
})
BOOKS.update({
    'beacon': ("Beacon Orders", 'Marshal Caius Vell', [
        ('One fire for riders, two for the Hunters, three for the Countess herself. Nobody lights three. Nobody has lit three since the night the bell tower fell.',
         'Uma fogueira para cavaleiros, duas para os Caçadores, três para a própria Condessa. Ninguém acende três. Ninguém acende três desde a noite em que o campanário caiu.'),
    ]),
    'watch': ("The Sergeant's Watch Log", 'Sergeant Pell', [
        ('Dusk: nothing. Midnight: wolves on the ridge, forty at least, sitting. They do not howl. That is what I do not like.',
         'Anoitecer: nada. Meia-noite: lobos na crista, quarenta ao menos, sentados. Não uivam. É isso que não me agrada.'),
        ('Dawn: the wolves are gone and the snow under the north wall is trampled flat. Somebody has been counting our windows. I counted theirs back.',
         'Amanhecer: os lobos se foram e a neve sob a muralha norte está pisoteada. Alguém tem contado nossas janelas. Contei as deles também.'),
    ]),
    'lens': ("Star Charts, Vol. IX", 'Lysander Crowe', [
        ('Chart nine: the red star has left its house. I have drawn it three times and it is never where the third drawing puts it. The Countess has asked me to stop drawing.',
         'Carta nove: a estrela vermelha deixou sua casa. Desenhei-a três vezes e ela nunca está onde o terceiro desenho a põe. A Condessa me pediu para parar de desenhar.'),
        ('The lens fogs from the inside. I have wiped it with my sleeve every night for a year. It does not fog when she stands beside me.',
         'A lente embaça por dentro. Limpei-a com a manga toda noite durante um ano. Ela não embaça quando ela está ao meu lado.'),
    ]),
    'archive': ("The Archive Index", 'Ines Marrow', [
        ('Row one: the Mourners. Row two: the Magistrates. Row three: the ones who said no. Row four is empty. She says it is not empty, it is reserved.',
         'Fileira um: os Enlutados. Fileira dois: os Magistrados. Fileira três: os que disseram não. A fileira quatro está vazia. Ela diz que não está vazia, está reservada.'),
        ('Every mask is labelled with a name and a day. Mine is labelled with a name and no day. I have decided not to ask.',
         'Cada máscara tem um nome e um dia. A minha tem um nome e nenhum dia. Decidi não perguntar.'),
    ]),
    'bones': ("The Ossuary Ledger", 'Brother Anselm', [
        ('Shelf one: the servants who left. Shelf two: the guests who stayed. Shelf three: those who were not listed anywhere. I light a candle for each shelf and for none of the names.',
         'Prateleira um: os criados que partiram. Prateleira dois: os convidados que ficaram. Prateleira três: os que não estavam listados em lugar nenhum. Acendo uma vela por prateleira e por nenhum dos nomes.'),
    ]),
    'gate': ("The Gatekeeper's Record", 'Dunmore the Younger', [
        ('Admitted: a tinker, a priest, a girl who said she was lost. Refused: a tinker, a priest, a girl who said she was lost. They are the same people. I admit them in the morning and refuse them at night.',
         'Admitidos: um funileiro, um padre, uma moça que disse estar perdida. Recusados: um funileiro, um padre, uma moça que disse estar perdida. São as mesmas pessoas. Admito-os de manhã e recuso-os à noite.'),
    ]),
    'winch': ("Notes on the Portcullis", 'Brenna Ashfall', [
        ('The chain is good. The winch is good. The oil is for the murder holes and the lamp oil is for the lamps, and whoever mixed them up is welcome to the consequences.',
         'A corrente é boa. O guincho é bom. O óleo é para os buracos de matar e o óleo de lamparina é para as lamparinas, e quem os misturou é bem-vindo às consequências.'),
    ]),
    'cistern': ("A Cistern Keeper's Notes", 'Hob Tillet', [
        ('The water rises one hand a year and I do not know where it comes from. The sluice keeps it off the cells. The lanterns keep it off my mind.',
         'A água sobe um palmo por ano e não sei de onde vem. A comporta a mantém longe das celas. As lanternas a mantêm longe da minha cabeça.'),
        ('Something has been knocking on the east wall from the other side, twice, then once. I knocked back. It stopped. I am not sure that was the right answer.',
         'Algo tem batido na parede leste, do outro lado, duas vezes, depois uma. Bati de volta. Parou. Não tenho certeza de que foi a resposta certa.'),
    ]),
    'diver': ("A Diver's Last Page", 'Unsigned', [
        ('Third dive. The floor is not stone, it is brick, and under the brick there is a door. I have left my purse on the landing in case I do not come up. Whoever reads this: do not drink the water.',
         'Terceiro mergulho. O fundo não é pedra, é tijolo, e sob o tijolo há uma porta. Deixei minha bolsa no cais caso eu não volte. Quem ler isto: não beba a água.'),
    ]),
})


def keys():
    """{key: (en, pt)} for everything above: the signs that stay on walls, the authored books, the lines and the pages of the volumes (tools/book_lore.py)."""
    import book_lore
    src = book_lore.Src('crimson_castle')
    keep = set(book_lore.labels(src)) if 'crimson_castle' in book_lore.CONVERTED else set(SIGNS)
    out = {}
    for sid, (en, pt) in SIGNS.items():
        if sid not in keep:
            continue
        for i, (a, b) in enumerate(zip(en, pt), 1):
            out[f'{PREFIX}sign.{sid}.{i}'] = (a, b)
    for bid, (title, author, pages) in BOOKS.items():
        for i, (a, b) in enumerate(pages, 1):
            out[f'{PREFIX}book.{bid}.{i}'] = (a, b)
    for k, (a, b) in LINES.items():
        out[PREFIX + k] = (a, b)
    if 'crimson_castle' in book_lore.CONVERTED:
        out.update(book_lore.keys(src))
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


class _Shim:
    """A Lore-like view of this module for tools/lore_phase6.extend (phase 6: more distinct notices per theme)."""
    sid, signs = 'crimson_castle', SIGNS


_Shim.notes = notes
import sys  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lore_phase6  # noqa: E402
lore_phase6.extend(_Shim)


if __name__ == '__main__':
    main()
