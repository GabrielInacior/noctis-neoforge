"""Gallows Hill (gallows_fort): the Dawn Order's hill fort, furnished as a place where hunters lived, armed themselves and judged.

Identity: austere stone, iron, spruce and sun-tile; everything is for use (racks, benches, ledgers, cells), nothing is for comfort. The lore is Grandmaster
Aldric's: three thousand and eight fires and one innocent (docs/LORE.md). The layout is the generator's: two barracks halls and the silverworks above them,
the archive, the chapel and the dispensary, the muster hall and watch room, the cells and the interrogation hall. This profile adds the floors, beams,
bays, sets, chests, signs and books of each, the four round towers, the two gatehouses and the three yards.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dungeon_lore import Lore  # noqa: E402
from castle_loot import item, pool  # noqa: E402

SID = 'gallows_fort'
STYLE = 'dawn'
G = 22
BAN = ('banner', 4)
BARREL = ('v', 'barrel|facing=up')
WALL_MIX = [('stone_bricks', 5), ('cobblestone', 3), ('mossy_cobblestone', 1), ('andesite', 1)]

LORE = Lore(SID, {
    'barracks': (['Barracks', 'Boots by the bed.', 'Silver by the door.'], ['Quartel', 'Botas junto à cama.', 'Prata junto à porta.']),
    'stores': (['Quartermaster', 'Sign for it.', 'Sign again.'], ['Intendência', 'Assine por isso.', 'Assine de novo.']),
    'silverworks': (['Silverworks', 'No smoking.', 'No jokes.'], ['Prataria', 'Proibido fumar.', 'Proibido piadas.']),
    'archive': (['Archive of', 'the Fires', 'Ledgers 1 to 3008'], ['Arquivo das', 'Fogueiras', 'Registros 1 a 3008']),
    'chapel': (['Chapel of', 'the Dawn', 'Kneel or leave'], ['Capela da', 'Aurora', 'Ajoelhe-se ou saia']),
    'muster': (['Muster Hall', 'Orders at', 'first light'], ['Salão de Revista', 'Ordens ao', 'primeiro raio']),
    'dispensary': (['Dispensary', 'Holy water on', 'the left shelf'], ['Dispensário', 'Água benta na', 'prateleira esquerda']),
    'watch': (['Watch Room', 'Report anything', 'that moves'], ['Sala da Vigília', 'Relate tudo', 'que se mexer']),
    'cells': (['Holding Cells', 'Not guilty', 'until counted'], ['Celas', 'Inocente até', 'ser contado']),
    'interrogation': (['Interrogation', 'The Order asks', 'twice'], ['Interrogatório', 'A Ordem pergunta', 'duas vezes']),
    'gunnery': (['Gunwardens', 'Keep powder', 'dry'], ['Artilheiros', 'Mantenham a pólvora', 'seca']),
    'powder': (['Powder Store', 'No flame', 'past this door'], ['Paiol', 'Nenhuma chama', 'além desta porta']),
    'sniper': (['Marksmen', 'One shot,', 'one name'], ['Atiradores', 'Um tiro,', 'um nome']),
    'bell': (['Bell Tower', 'It rings once', 'per fire'], ['Torre do Sino', 'Toca uma vez', 'por fogueira']),
    'witch_tower': (['Witchfinder', 'Tower', 'Ask politely'], ['Torre do', 'Caça-Bruxas', 'Pergunte com educação']),
    'silver_tower': (['Silver Vault', 'Counted every', 'dawn'], ['Cofre de Prata', 'Contada todo', 'amanhecer']),
    'gate_guard': (['Gatehouse', 'Names. Houses.', 'Business.'], ['Guarita', 'Nomes. Casas.', 'Assunto.']),
    'gate_winch': (['Portcullis', 'Winch', 'Two hands'], ['Grade', 'Guincho', 'Duas mãos']),
    'yard': (['Muster Ground', 'Drill at dawn', 'and dusk'], ['Campo de Revista', 'Treino ao amanhecer', 'e ao anoitecer']),
}, {
    'rota': ("The Barracks Rota", 'Sergeant Ilse Marrow', [
        ('Watch one: Pike, Hollis, the new boy. Watch two: me. Watch three: whoever is awake. Nobody sleeps in their boots. Nobody sleeps without them either.',
         'Primeira vigília: Pike, Hollis, o rapaz novo. Segunda: eu. Terceira: quem estiver acordado. Ninguém dorme de botas. Ninguém dorme sem elas também.'),
        ('Reminder from the Grandmaster: a hunter who flinches at the fire is not a coward, he is a man we have not finished teaching.',
         'Lembrete do Grão-Mestre: um caçador que recua diante da fogueira não é covarde, é um homem que ainda não terminamos de ensinar.'),
    ]),
    'quartermaster': ("Quartermaster's Count", 'Edda Fenn', [
        ('Rope, 40 coils. Oil, 12 barrels, and I will have words with whoever drinks it. Stakes, 300. Garlic, enough to make the walls weep.',
         'Corda, 40 rolos. Óleo, 12 barris, e terei palavras com quem o beber. Estacas, 300. Alho, o bastante para fazer as paredes chorarem.'),
    ]),
    'silver': ("On Casting Silver Shot", 'Brother Tomas Wick', [
        ('Pour at the colour of dawn, not before. A shot poured too hot will fly true and bite nothing. A shot poured too cold will bite and fly wrong. I have poured both.',
         'Derrame na cor da aurora, nem antes. Um tiro derramado quente demais voa reto e não morde nada. Um frio demais morde e voa torto. Já derramei ambos.'),
        ('Two shots in the Grandmaster\'s pouch are not silver. He knows. He says a man should always carry something he can doubt.',
         'Dois tiros na bolsa do Grão-Mestre não são de prata. Ele sabe. Diz que um homem deve sempre carregar algo de que possa duvidar.'),
    ]),
    'ledger': ("The Ledger of the Fires", 'Grandmaster Aldric', [
        ('Entry 3,001: a miller. Entry 3,002: his wife, who screamed that she was not a witch and was right about that, as it turned out, and wrong about the rest.',
         'Registro 3.001: um moleiro. Registro 3.002: sua esposa, que gritou não ser bruxa e estava certa nisso, como se viu, e errada quanto ao resto.'),
        ('Entry 3,008: a girl, eleven. I looked for the mark for an hour. There was no mark. I have not been able to write another line.',
         'Registro 3.008: uma menina, onze anos. Procurei a marca por uma hora. Não havia marca. Não consegui escrever outra linha.'),
    ]),
    'sermon': ("A Sermon on the Dawn", 'Chaplain Odo', [
        ('The sun forgives nothing, brothers. It simply arrives. We are not the sun. We are what stands between the dark and the morning until it does.',
         'O sol não perdoa nada, irmãos. Ele apenas chega. Não somos o sol. Somos o que fica entre a escuridão e a manhã até ele chegar.'),
    ]),
    'muster': ("Muster Orders", 'Captain Roan Ashby', [
        ('East wall: Gunwardens, four to a tower. South gate: two at the winch, two at the door, one asking questions. Yard: drill. The pyres are lit by order, not by mood.',
         'Muralha leste: Artilheiros, quatro por torre. Portão sul: dois no guincho, dois na porta, um fazendo perguntas. Pátio: treino. As piras acendem por ordem, não por humor.'),
    ]),
    'dispenser': ("Dispensary Notes", 'Sister Veda', [
        ('Holy water keeps for a season in glass and a week in a flask. Wolfsbane for the howlers, garlic for the pale, nothing at all for the ones who are only frightened.',
         'Água benta dura uma estação em vidro e uma semana em frasco. Acônito para os uivadores, alho para os pálidos, nada para os que apenas têm medo.'),
    ]),
    'orders': ("Orders of the Watch", 'Captain Roan Ashby', [
        ('Report: movement on the east road, two cloaks, no lantern. They walk like they know the wall is hollow at the north end. It is. Fill it.',
         'Relatório: movimento na estrada leste, duas capas, sem lanterna. Andam como quem sabe que a muralha é oca ao norte. E é. Preencham.'),
    ]),
    'jailer': ("The Jailer's Tally", 'Hob Pell', [
        ('Cell four has been quiet for six days. Cell four has also been empty for six days. I am not sure which fact is the troubling one.',
         'A cela quatro está quieta há seis dias. A cela quatro também está vazia há seis dias. Não sei qual dos fatos é o preocupante.'),
    ]),
    'witchfinder': ("A Witchfinder's Method", 'Inquisitor Calla Rook', [
        ('Step one: ask. Step two: ask again. Step three: believe the answer you did not want. The Grandmaster says only the third step is difficult, and he is right.',
         'Passo um: pergunte. Passo dois: pergunte de novo. Passo três: acredite na resposta que não queria. O Grão-Mestre diz que só o terceiro passo é difícil, e tem razão.'),
        ('I have a drawer of apologies I never sent. Hold the lantern lower when you read them.',
         'Tenho uma gaveta de pedidos de desculpas que nunca enviei. Segure a lanterna mais baixo quando os ler.'),
    ]),
    'gunwarden': ("A Gunwarden's Prayer", 'Marksman Teague', [
        ('Steady breath, steady hand. If the target is a person, God forgive me. If the target is not a person, God forgive me for being sure.',
         'Respiração calma, mão firme. Se o alvo for uma pessoa, que Deus me perdoe. Se não for uma pessoa, que Deus me perdoe por ter certeza.'),
    ]),
    'bell': ("The Bellringer's Log", 'Brother Anselm Voss', [
        ('Rung: thirty times this winter. Heard: twenty-nine. One fire was lit in the night and the bell was muffled. I know whose hand. I do not know whose order.',
         'Tocado: trinta vezes neste inverno. Ouvido: vinte e nove. Uma fogueira foi acesa à noite e o sino abafado. Sei de quem foi a mão. Não sei de quem foi a ordem.'),
    ]),
    'gate': ("The Gate Record", 'Corporal Dunn', [
        ('Admitted: a tinker, a tax man, a woman who said she was a widow and had the hands of a hunter. Refused: a priest. He smiled too much.',
         'Admitidos: um funileiro, um coletor, uma mulher que disse ser viúva e tinha mãos de caçadora. Recusado: um padre. Sorria demais.'),
    ]),
}, {})


# small notices hung on the walls of every room of a theme (tools/dungeon_rich.wall_notes)
LORE.signs.update({
    'n_duty': (['Duty roster', 'on the left.', 'Read it.'], ['Escala de serviço', 'à esquerda.', 'Leia.']),
    'n_oil': (['Oil is for', 'lamps only.'], ['Óleo é só', 'para lâmpadas.']),
    'n_boots': (['Boots by', 'the bed.'], ['Botas junto', 'à cama.']),
    'n_silver': (['Silver count:', 'ask Edda.'], ['Conta da prata:', 'fale com Edda.']),
    'n_drill': (['Drill at', 'first light.'], ['Treino ao', 'primeiro raio.']),
    'n_orders': (['Orders are', 'not opinions.'], ['Ordens não são', 'opiniões.']),
    'n_rack': (['Rack your', 'own arms.'], ['Guarde as', 'suas armas.']),
    'n_watch': (['No sleeping', 'on watch.'], ['Proibido dormir', 'de vigia.']),
    'n_sign': (['Sign for it.', 'Sign again.'], ['Assine por isso.', 'Assine de novo.']),
    'n_rats': (['Rats pay', 'rent in', 'traps.'], ['Ratos pagam', 'aluguel em', 'armadilhas.']),
    'n_stakes': (['Stakes: 300', 'Garlic: ask.'], ['Estacas: 300', 'Alho: pergunte.']),
    'n_kneel': (['Kneel,', 'then speak.'], ['Ajoelhe-se,', 'depois fale.']),
    'n_candle': (['One candle', 'per sin.'], ['Uma vela', 'por pecado.']),
    'n_names': (['Names of the', 'burned: see', 'the archive.'], ['Nomes dos', 'queimados: veja', 'o arquivo.']),
    'n_cell': (['Do not talk', 'to prisoners.'], ['Não fale com', 'os prisioneiros.']),
    'n_asks': (['The Order', 'asks twice.'], ['A Ordem', 'pergunta duas vezes.']),
    'n_dawn': (['Count them', 'at dawn.'], ['Conte-os', 'ao amanhecer.']),
    'n_quiet': (['Silence.', 'Ledgers', 'at work.'], ['Silêncio.', 'Registros', 'em andamento.']),
    'n_ink': (['Ink is not', 'for drinking.'], ['Tinta não é', 'para beber.']),
    'n_flame': (['No flame', 'near paper.'], ['Sem chama', 'perto do papel.']),
})
LORE.notes = {'war': ['n_duty', 'n_oil', 'n_boots', 'n_drill', 'n_orders', 'n_rack', 'n_watch'], 'service': ['n_silver', 'n_sign', 'n_rats', 'n_stakes', 'n_oil'],
              'holy': ['n_kneel', 'n_candle', 'n_names'], 'crypt': ['n_cell', 'n_asks', 'n_dawn'], 'living': ['n_quiet', 'n_ink', 'n_flame', 'n_silver']}

LORE.signs.update({
    'n_pyre': (['3,008 fires', 'lit. One', 'was wrong.'], ['3.008 fogueiras', 'acesas. Uma', 'estava errada.']),
    'n_ash': (['Ash goes in', 'the blue urn.'], ['Cinzas vão na', 'urna azul.']),
    'n_rope': (['Ropes are', 'counted at', 'dusk.'], ['Cordas são', 'contadas ao', 'anoitecer.']),
    'n_bell': (['One bell:', 'wolves. Two:', 'the Order.'], ['Um sino:', 'lobos. Dois:', 'a Ordem.']),
    'n_fast': (['Fast day.', 'Water and', 'doubt.'], ['Dia de jejum.', 'Água e', 'dúvida.']),
    'n_cart': (['Carts leave', 'before the', 'crowd wakes.'], ['Carroças saem', 'antes da', 'multidão acordar.']),
    'n_hang': (['Hangings at', 'noon. Wear', 'grey.'], ['Enforcamentos ao', 'meio-dia. Use', 'cinza.']),
    'n_pay': (['Pay the', 'hangman', 'first.'], ['Pague o', 'carrasco', 'primeiro.']),
    'n_lamp': (['Fill your', 'own lamp.'], ['Encha a sua', 'lâmpada.']),
    'n_mend': (['Mend before', 'you march.'], ['Remende antes', 'de marchar.']),
    'n_tithe': (['The tithe is', 'a tenth. Of', 'everything.'], ['O dízimo é', 'um décimo. De', 'tudo.']),
    'n_vial': (['Holy water:', 'one vial a', 'man.'], ['Água benta:', 'um frasco', 'por homem.']),
    'n_mark': (['Mark the', 'door of the', 'bitten.'], ['Marque a', 'porta dos', 'mordidos.']),
    'n_doubt': (['Doubt is', 'entered in', 'the ledger.'], ['A dúvida é', 'anotada no', 'livro.']),
    'n_salt': (['Salt the', 'sill. Every', 'night.'], ['Sal na', 'soleira. Toda', 'noite.']),
    'n_pen': (['Pens are', 'not weapons.', 'Mostly.'], ['Penas não são', 'armas.', 'Quase.']),
})
LORE.notes['war'] += ['n_bell', 'n_cart', 'n_mend', 'n_lamp', 'n_salt', 'n_mark']
LORE.notes['service'] += ['n_ash', 'n_fast', 'n_pay', 'n_lamp', 'n_tithe']
LORE.notes['holy'] += ['n_vial', 'n_fast', 'n_doubt', 'n_pyre', 'n_tithe']
LORE.notes['crypt'] += ['n_rope', 'n_hang', 'n_pyre', 'n_ash', 'n_mark']
LORE.notes['living'] += ['n_pen', 'n_doubt', 'n_tithe', 'n_vial', 'n_pyre']


# phase 4 (20/12/2026): a second wave of notices, and a higher density (a note every 8 cells of floor instead of every 12)
LORE.signs.update({
    'q_bunk': (['Bunk 14:', 'Pike. Snores.', 'Do not wake.'], ['Beliche 14:', 'Pike. Ronca.', 'Não acorde.']),
    'q_pay': (['Pay day is the', 'first of the', 'month. Not today.'], ['Dia de soldo:', 'primeiro do mês.', 'Hoje não.']),
    'q_powder': (['No flame', 'within ten', 'paces. Ten.'], ['Sem chama a', 'dez passos.', 'Dez.']),
    'q_count': (['Count the stakes', 'twice. Then', 'again.'], ['Conte as estacas', 'duas vezes. E', 'de novo.']),
    'q_scar': (['Show your scars', 'to the quarter-', 'master.'], ['Mostre as cicatrizes', 'ao', 'intendente.']),
    'q_cold': (['The stove is', 'for the sick.', 'Not for you.'], ['O fogão é para', 'os doentes.', 'Não para você.']),
    'q_ledger': (['Ledger closed', 'at dusk. No', 'exceptions.'], ['Livro fecha ao', 'anoitecer. Sem', 'exceção.']),
    'q_lime': (['Lime in the', 'ditch. Every', 'week.'], ['Cal na vala.', 'Toda', 'semana.']),
    'q_bread': (['Bread: two a', 'day. Hunters', 'three.'], ['Pão: dois por', 'dia. Caçadores', 'três.']),
    'q_shot': (['Silver shot', 'is counted', 'when fired.'], ['Bala de prata', 'é contada', 'ao disparar.']),
    'q_rope': (['Ropes are for', 'work. Not', 'for confessions.'], ['Cordas são para', 'trabalho. Não', 'para confissões.']),
    'q_pray': (['Pray at', 'dawn. Pray at', 'dusk. Eat.'], ['Reze ao', 'amanhecer. Reze ao', 'anoitecer. Coma.']),
    'q_vigil': (['Vigil: nine', 'candles. Not', 'ten.'], ['Vigília: nove', 'velas. Não', 'dez.']),
    'q_bible': (['The book on the', 'lectern is not', 'to be borrowed.'], ['O livro no', 'atril não se', 'empresta.']),
    'q_font': (['Holy water is', 'blessed on', 'Sundays.'], ['Água benta é', 'abençoada', 'aos domingos.']),
    'q_unwell': (['Unwell? See', 'Sister Veda.', 'Not the cook.'], ['Doente? Procure', 'a Irmã Veda.', 'Não o cozinheiro.']),
    'q_keys': (['Keys return to', 'the hook. The', 'hook is watched.'], ['Chaves voltam ao', 'gancho. O gancho', 'é vigiado.']),
    'q_cry': (['Crying is not', 'evidence.'], ['Choro não é', 'prova.']),
    'q_water': (['One bucket a', 'prisoner. No', 'more.'], ['Um balde por', 'prisioneiro.', 'Não mais.']),
    'q_confess': (['Confess early.', 'The line grows', 'by noon.'], ['Confesse cedo.', 'A fila cresce', 'ao meio-dia.']),
    'q_quill': (['Quills are', 'sharpened on', 'Thursdays.'], ['Penas se afiam', 'às', 'quintas.']),
    'q_dust': (['Dust the 1,000s', 'first. They are', 'oldest.'], ['Tire o pó dos', 'milhares primeiro.', 'São os mais velhos.']),
    'q_copy': (['Copies are made.', 'Originals are', 'burned. Ask why.'], ['Faz-se cópia.', 'Originais são', 'queimados.']),
    'q_map': (['The map is', 'not to scale.', 'The hills are.'], ['O mapa não está', 'em escala.', 'Os morros, sim.']),
})
LORE.notes['war'] += ['q_bunk', 'q_pay', 'q_powder', 'q_count', 'q_shot', 'q_rope']
LORE.notes['service'] += ['q_scar', 'q_cold', 'q_bread', 'q_count', 'q_keys', 'q_lime']
LORE.notes['holy'] += ['q_pray', 'q_vigil', 'q_bible', 'q_font', 'q_unwell', 'q_confess']
LORE.notes['crypt'] += ['q_cry', 'q_water', 'q_keys', 'q_lime', 'q_rope', 'q_confess']
LORE.notes['living'] += ['q_ledger', 'q_quill', 'q_dust', 'q_copy', 'q_map', 'q_unwell']
LORE.note_div, LORE.note_cap, LORE.placard_div = 80, 3, 160   # phase 7: lore in books, see tools/book_pass.py


LOOT = {
    'armoury': [pool([item('minecraft:iron_sword', 6), item('minecraft:iron_axe', 4), item('minecraft:crossbow', 6), item('minecraft:arrow', 12, 8, 24), item('minecraft:shield', 5),
                      item('minecraft:chainmail_chestplate', 4), item('minecraft:chainmail_helmet', 5), item('minecraft:chainmail_boots', 5), item('noctis:silver_shot', 8, 2, 8),
                      item('noctis:sharpened_stake', 6, 2, 6), item('minecraft:iron_chestplate', 3)], 3, 5)],
    'stores': [pool([item('minecraft:bread', 10, 2, 6), item('minecraft:cooked_beef', 8, 2, 5), item('minecraft:lead', 6, 1, 3), item('minecraft:string', 8, 2, 8), item('minecraft:coal', 8, 3, 8),
                     item('minecraft:torch', 8, 6, 16), item('minecraft:hay_block', 5, 1, 3), item('noctis:garlic', 8, 1, 4), item('noctis:stake_bundle', 5, 1, 2)], 3, 5)],
    'silver': [pool([item('noctis:silver_ingot', 10, 1, 4), item('noctis:silver_nugget', 12, 3, 9), item('noctis:silver_shot', 10, 3, 9), item('minecraft:iron_ingot', 8, 2, 5),
                     item('minecraft:coal', 8, 2, 6), item('noctis:silver_dust_bomb', 3), item('minecraft:flint', 6, 2, 5), item('noctis:rune_powder', 4, 1, 3)], 3, 5)],
    'archive': [pool([item('minecraft:paper', 12, 3, 9), item('minecraft:book', 10, 1, 3), item('minecraft:ink_sac', 8, 1, 4), item('minecraft:writable_book', 5), item('minecraft:map', 4),
                      item('minecraft:enchanted_book', 3), item('minecraft:name_tag', 3), item('minecraft:compass', 3)], 3, 5)],
    'chaplain': [pool([item('minecraft:candle', 10, 2, 6), item('noctis:garlic_braid', 6), item('minecraft:bread', 8, 1, 3), item('minecraft:experience_bottle', 5, 1, 2), item('noctis:sunstone', 3),
                       item('minecraft:gold_nugget', 8, 3, 8), item('minecraft:book', 6), item('minecraft:glass_bottle', 6, 1, 3)], 3, 5)],
    'dispensary': [pool([item('minecraft:glass_bottle', 12, 2, 6), item('noctis:garlic', 8, 2, 5), item('noctis:wolfsbane', 8, 2, 5), item('noctis:wolfsbane_flask', 4), item('noctis:garlic_flask', 4),
                         item('minecraft:potion', 5), item('minecraft:glowstone_dust', 6, 2, 5), item('minecraft:golden_carrot', 4, 1, 3), item('minecraft:honey_bottle', 4, 1, 2)], 3, 5)],
    'watch': [pool([item('minecraft:arrow', 12, 8, 20), item('minecraft:spyglass', 3), item('minecraft:iron_helmet', 3), item('minecraft:cooked_mutton', 8, 2, 4), item('minecraft:coal', 6, 2, 5),
                    item('minecraft:map', 4), item('minecraft:clock', 3), item('minecraft:bell', 2), item('noctis:silver_shot', 6, 2, 6)], 3, 4)],
    'confiscated': [pool([item('minecraft:gold_nugget', 8, 3, 9), item('minecraft:bone', 8, 2, 5), item('minecraft:iron_nugget', 8, 2, 6), item('minecraft:book', 5), item('minecraft:amethyst_shard', 4, 1, 4),
                          item('minecraft:emerald', 4, 1, 3), item('noctis:vampire_fang', 3), item('noctis:moon_dust', 3, 1, 3), item('minecraft:rotten_flesh', 6, 2, 5)], 2, 4)],
    'witchfinder': [pool([item('minecraft:paper', 8, 2, 6), item('minecraft:iron_nugget', 8, 3, 9), item('noctis:sharpened_stake', 8, 2, 5), item('minecraft:flint_and_steel', 3), item('minecraft:book', 6),
                          item('noctis:silver_nugget', 6, 2, 6), item('minecraft:lead', 5, 1, 3), item('minecraft:enchanted_book', 3)], 3, 5)],
}


def T(n):
    return 'rich/gallows_fort/' + n


# ------------------------------------------------------------------ rooms
STONE = ('stone_bricks', 'cobblestone', 4)
KINDS = {
    'barracks@26,26,22': dict(floor=STONE, beams=True, walls=(['dawn_armour_stand', 'weapon_rack', BAN, 'dawn_rifle_rack', BARREL, 'dawn_ammunition_crates'], None, 2),
                              islands=(['table', 'bench', 'crates', 'bench'], 4, 3), chests=[T('armoury')], sign='barracks', book=('The Barracks Rota', 'Sergeant Ilse Marrow', 'rota'),
                              carpet=('red_carpet', 'runner'), layers='war', density=.07, asked=14),
    'barracks@38,26,22': dict(function='store', floor=STONE, beams=True, walls=(['street_crate_stack', 'dawn_wares', BARREL, 'dawn_trunk', 'dawn_hutch', 'street_sack_pile'], None, 2),
                              islands=(['crates', 'barrels', 'crates', 'table'], 3, 2), chests=[(T('stores'), dict(barrel=True)), T('armoury')], sign='stores',
                              book=("Quartermaster's Count", 'Edda Fenn', 'quartermaster'), layers='service', density=.08, asked=14),
    'forge_hall': dict(floor=('polished_andesite', 'stone_bricks', 4), beams=True, walls=(['cinder_anvil_stand', 'dawn_gunsmith_bench', ('v', 'grindstone|face=floor,facing={f}'), BARREL, 'weapon_rack'], None, 2),
                       islands=(['anvil', 'cauldron', 'crates', 'anvil'], 4, 3), chests=[T('silver')], sign='silverworks', book=('On Casting Silver Shot', 'Brother Tomas Wick', 'silver'),
                       layers='war', density=.06, asked=12),
    'library@38,26,29': dict(floor=('spruce_planks', 'dark_oak_planks', 4), beams=True, shelves=(['north', 'south'], 6), walls=(['dawn_bookcase', 'library_scroll_rack', 'dawn_desk', 'library_globe'], ('west', 'east'), 1),
                             islands=(['desk', 'bench', 'lamp'], 4, 4), chests=[T('archive')], sign='archive', book=('The Ledger of the Fires', 'Grandmaster Aldric', 'ledger'),
                             layers='living', density=.06, asked=16),
    'chapel': dict(walls=(['penitent_candle_rack', 'dawn_banner', 'iron_crucifix', 'dawn_votives'], ('west', 'east'), 3), islands=(['candelabra', 'brazier'], 5, 3),
                   chests=[T('chaplain')], sign='chapel', book=('A Sermon on the Dawn', 'Chaplain Odo', 'sermon'), layers='holy', density=.04, asked=14),
    'library@74,26,22': dict(function='war_room', floor=STONE, beams=True, walls=(['dawn_notice_board', 'library_map_table', 'dawn_bookcase', 'weapon_rack', 'dawn_desk'], None, 2),
                             islands=(['desk', 'table', 'bench'], 4, 3), chests=[T('armoury')], sign='muster', book=('Muster Orders', 'Captain Roan Ashby', 'muster'),
                             carpet=('red_carpet', 'runner'), layers='war', density=.06, asked=14),
    'laboratory': dict(clear=True, floor=('polished_andesite', 'stone_bricks', 4), beams=True,
                       walls=(['library_alchemist_shelf', ('v', 'brewing_stand'), 'alchemists_bench', 'dawn_hutch', ('v', 'cauldron'), 'library_scroll_rack'], ('west', 'east'), 1),
                       walls2=(['holy_water_font', 'library_alchemist_shelf', 'dawn_hutch', ('v', 'brewing_stand')], ('north', 'south'), 2),
                       islands=(['cauldron', 'desk', 'cauldron', 'bench', 'lamp'], 3, 3), scatter=([('v', 'decorated_pot|facing=north,cracked=false,waterlogged=false'), 'dawn_hutch', 'library_alchemist_shelf'], 5), function='lab',
                       chests=[T('dispensary'), T('dispensary')], sign='dispensary', book=('Dispensary Notes', 'Sister Veda', 'dispenser'),
                       carpet=('white_carpet', 'runner'), layers='living', density=.07, asked=16),
    'watch_room': dict(floor=STONE, walls=(['weapon_rack', 'dawn_rifle_rack', 'dawn_notice_board', 'dawn_armour_stand', BARREL], None, 2), islands=(['table', 'bench', 'brazier'], 4, 3),
                       chests=[T('watch')], sign='watch', book=('Orders of the Watch', 'Captain Roan Ashby', 'orders'), layers='war', density=.06, asked=10),
    'prison_block': dict(walls=(['street_prisoner_cage', 'hunter_head_pike', BARREL, 'bone_pile'], None, 3), islands=(['cage', 'bench', 'crates'], 4, 3), chests=[T('confiscated')],
                         sign='cells', book=("The Jailer's Tally", 'Hob Pell', 'jailer'), layers='crypt', density=.06, asked=12),
    'torture_chamber': dict(walls=(['iron_maiden', 'torture_rack', 'hunter_head_pike', 'weapon_rack'], None, 3), islands=(['cauldron', 'anvil', 'cage'], 4, 3), chests=[T('witchfinder')],
                            sign='interrogation', book=("A Witchfinder's Method", 'Inquisitor Calla Rook', 'witchfinder'), layers='crypt', density=.06, asked=12),
}

# ------------------------------------------------------------------ the towers (round towers on the curtain, the gatehouses)
TW_GUN = [
    dict(props=['dawn_rifle_rack', 'dawn_ammunition_crates', 'dawn_gunsmith_bench', BARREL, 'weapon_rack'], centre=['bench'], chest=T('armoury'), sign='gunnery', layers='war'),
    dict(props=[BARREL, 'dawn_ammunition_crates', BARREL, 'street_crate_stack', 'dawn_trunk'], centre=['barrels'], chest=T('stores'), sign='powder', layers='service'),
    dict(props=['dawn_rifle_rack', 'weapon_rack', 'dawn_armour_stand', 'dawn_ammunition_crates'], centre=['prop:dawn_training_dummy'], book=("A Gunwarden's Prayer", 'Marksman Teague', 'gunwarden'), sign='sniper', layers='war'),
    dict(props=['hunter_brazier', 'weapon_rack', 'dawn_armour_stand'], layers='war', density=.04),
]
TW_BELL = [
    dict(props=['dawn_oath_altar', 'penitent_candle_rack', 'dawn_votives', 'penitent_kneeler'], centre=['candelabra'], chest=T('chaplain'), sign='bell', layers='holy'),
    dict(props=['penitent_confessional', 'penitent_candle_rack', 'dawn_bookcase', 'dawn_votives'], centre=['candelabra'], layers='holy'),
    dict(props=['penitent_candle_rack', 'dawn_banner', 'dawn_votives'], book=("The Bellringer's Log", 'Brother Anselm Voss', 'bell'), layers='holy', density=.04),
    dict(props=['hunter_brazier', 'penitent_candle_rack'], layers='holy', density=.03),
]
TW_WITCH = [
    dict(props=['iron_maiden', 'torture_rack', 'hunter_head_pike', 'street_prisoner_cage'], centre=['cauldron'], chest=T('witchfinder'), sign='witch_tower', layers='crypt'),
    dict(props=['dawn_desk', 'dawn_bookcase', 'library_scroll_rack', 'dawn_hutch'], centre=['desk'], chest=T('archive'), layers='living'),
    dict(props=['street_prisoner_cage', 'hunter_head_pike', 'bone_pile', 'iron_maiden'], layers='crypt', density=.06),
    dict(props=['hunter_brazier', 'hunter_head_pike'], layers='crypt', density=.03),
]
TW_SILVER = [
    dict(props=['cinder_anvil_stand', 'dawn_gunsmith_bench', ('v', 'grindstone|face=floor,facing={f}'), BARREL], centre=['anvil'], chest=T('silver'), sign='silver_tower', layers='war'),
    dict(props=['dawn_armour_stand', 'weapon_rack', 'dawn_trunk', 'dawn_armour_stand'], centre=['plinth'], chest=(T('silver')), layers='war'),
    dict(props=['dawn_armour_stand', 'weapon_rack', 'dawn_trunk'], layers='war', density=.04),
    dict(props=['hunter_brazier', 'weapon_rack'], layers='war', density=.03),
]
TW_GATE = [
    dict(props=['weapon_rack', 'dawn_armour_stand', BARREL, 'dawn_bunk_bed', 'dawn_ammunition_crates'], centre=['table'], chest=T('armoury'), sign='gate_guard', book=('The Gate Record', 'Corporal Dunn', 'gate'), layers='war'),
    dict(props=[('v', 'grindstone|face=floor,facing={f}'), ('v', 'cauldron'), BARREL, 'weapon_rack', 'dawn_ammunition_crates'], centre=['cauldron'], sign='gate_winch', layers='war'),
    dict(props=['dawn_rifle_rack', 'weapon_rack', BARREL], layers='war', density=.04),
]
TOWERS = [
    ('gun', 20, 20, G + 1, G + 21, (56, 56), TW_GUN), ('bell', 92, 20, G + 1, G + 21, (56, 56), TW_BELL),
    ('witch', 20, 92, G + 1, G + 21, (56, 56), TW_WITCH), ('silver', 92, 92, G + 1, G + 21, (56, 56), TW_SILVER),
    ('gate_w', 49, 92, G + 1, G + 18, (50, 80), TW_GATE), ('gate_e', 63, 92, G + 1, G + 18, (62, 80), TW_GATE),
]


def prepare(kit, P, lore):
    """The gatehouses are hollow boxes: give them two planked floors so each has three rooms."""
    t = kit.t
    for gx in (49, 63):
        for y in (G + 6, G + 12):
            for x in range(gx - 2, gx + 3):
                for z in range(90, 96):
                    if t.at(x, y, z) in ('air', None):
                        t.put(x, y, z, 'spruce_planks' if (x + z) % 3 else 'dark_oak_planks')


# ------------------------------------------------------------------ the yards
YARDS = [
    ((52, 24, 60, 44), 'muster', ['prop:dawn_training_dummy', 'prop:weapon_rack', 'crates', 'prop:dawn_notice_board', 'barrels', 'bench', 'prop:dawn_training_dummy', 'prop:dawn_well'], 4, 1, 'yard'),
    ((42, 56, 52, 86), 'row', ['crates', 'barrels', 'prop:dawn_wares', 'prop:street_crate_stack', 'bench', 'prop:dawn_trunk', 'brazier', 'prop:street_signpost'], 3, 1, None),
    ((81, 48, 91, 88), 'range', ['prop:dawn_training_dummy', 'prop:dawn_ammunition_crates', 'prop:dawn_training_dummy', 'prop:weapon_rack', 'bench', 'prop:dawn_rifle_rack', 'brazier'], 3, 1, None),
    ((44, 80, 80, 88), 'south', ['crates', 'barrels', 'prop:hunter_head_pike', 'brazier', 'prop:gibbet_cage', 'bench', 'prop:dawn_notice_board', 'prop:street_signpost'], 4, 1, None),
]


def yard_doors(kit):
    """Walk test (tools/walk_check.py): the generator's find_door found no way into two corner towers and cut the other two onto the open hillside outside
    the curtain, so from the yard three of the four towers (and their four floors, ten chests) could not be entered. Each tower gets a doorway on its
    yard side, two wide and three high, through the one-block shell of the diagonal that faces the fort's centre."""
    t = kit.t
    for tx, zs in ((24, (22, 23)), (88, (22, 23)), (24, (89, 90)), (88, (89, 90))):
        for z in zs:
            for y in (G + 1, G + 2, G + 3):
                if t.at(tx, y, z) not in (None, 'air'):
                    t.put(tx, y, z, 'air')
    # the library's south strip (x 39..49, z 39..41, upper floor) was walled off by the generator's partition: a two-wide doorway in it
    for x in (44, 45):
        for y in (G + 8, G + 9, G + 10):
            if t.at(x, y, 38) not in (None, 'air'):
                t.put(x, y, 38, 'air')


def extra(kit, P, lore):
    yard_doors(kit)
    zones = []
    for rect, kind, items, pitch, inset, sid in YARDS:
        z = kit.zone(rect, G, 'yard_' + kind, h=8)
        kit.islands(z, items, pitch=pitch, inset=inset, seed=len(zones) + 5)
        if sid:
            import dungeon_rich as DR
            DR.sign_at_door(kit, z, lore, sid)
        kit.layers(z, 'war', density=.05, webs=False, frames=0, seed=len(zones))
        zones.append(z)
    return zones
