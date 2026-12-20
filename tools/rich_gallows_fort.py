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
    'barracks@38,26,22': dict(floor=STONE, beams=True, walls=(['street_crate_stack', 'dawn_wares', BARREL, 'dawn_trunk', 'dawn_hutch', 'street_sack_pile'], None, 2),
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
    'library@74,26,22': dict(floor=STONE, beams=True, walls=(['dawn_notice_board', 'library_map_table', 'dawn_bookcase', 'weapon_rack', 'dawn_desk'], None, 2),
                             islands=(['desk', 'table', 'bench'], 4, 3), chests=[T('armoury')], sign='muster', book=('Muster Orders', 'Captain Roan Ashby', 'muster'),
                             carpet=('red_carpet', 'runner'), layers='war', density=.06, asked=14),
    'laboratory': dict(floor=('polished_andesite', 'stone_bricks', 4), walls=(['library_alchemist_shelf', 'dawn_hutch', 'holy_water_font', 'library_scroll_rack'], None, 2),
                       islands=(['cauldron', 'desk', 'cauldron'], 4, 3), chests=[T('dispensary')], sign='dispensary', book=('Dispensary Notes', 'Sister Veda', 'dispenser'),
                       layers='living', density=.06, asked=10),
    'watch_room': dict(floor=STONE, walls=(['weapon_rack', 'dawn_rifle_rack', 'dawn_notice_board', 'dawn_armour_stand', BARREL], None, 2), islands=(['table', 'bench', 'brazier'], 4, 3),
                       chests=[T('watch')], sign='watch', book=('Orders of the Watch', 'Captain Roan Ashby', 'orders'), layers='war', density=.06, asked=10),
    'prison_block': dict(walls=(['street_prisoner_cage', 'hunter_head_pike', BARREL, 'bone_pile'], None, 3), islands=(['cage', 'bench', 'crates'], 4, 3), chests=[T('confiscated')],
                         sign='cells', book=("The Jailer's Tally", 'Hob Pell', 'jailer'), layers='crypt', density=.06, asked=12),
    'torture_chamber': dict(walls=(['iron_maiden', 'torture_rack', 'hunter_head_pike', 'weapon_rack'], None, 3), islands=(['cauldron', 'anvil', 'cage'], 4, 3), chests=[T('witchfinder')],
                            sign='interrogation', book=("A Witchfinder's Method", 'Inquisitor Calla Rook', 'witchfinder'), layers='crypt', density=.06, asked=12),
}

# ------------------------------------------------------------------ the towers (round towers on the curtain, the gatehouses)
TW_GUN = [
    dict(props=['dawn_rifle_rack', 'dawn_ammunition_crates', 'dawn_gunsmith_bench', BARREL, 'weapon_rack'], centre=['table'], chest=T('armoury'), sign='gunnery', layers='war'),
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


def extra(kit, P, lore):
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
