"""The Red Abbey (blood_citadel): the Nether house that kept Lysenne's tithe, furnished room by room.

Identity: red nether brick, crying obsidian and bloodfire; a hospice that stopped being one. Every room is a part of an old, orderly institution that
feeds on its donors: the Tithe-Guard's barracks, the cells of the Tithed (donors who came for the bread and stayed), the Sisters' crypt, the treasury
of the Tithe, the Bleeding Room, the Archive of the Plague Year, the Chapel of the Red Mass, the armoury of the keep and the antechamber before the
Abbess's hall. The lore is docs/LORE.md beat 2 (Lysenne the Red Abbess fed through a plague year and did not stop) told by the people who stayed to
keep the house open for her. Signs are brass-and-black notices in an institutional voice; nothing here is cruel for show, everything is on a rota.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dungeon_lore import Lore  # noqa: E402
from castle_loot import item, pool  # noqa: E402

SID = 'blood_citadel'
STYLE = 'vesper'
BARREL = ('v', 'barrel|facing=up')
BAN = ('banner', 4)
LANTERN_GAP = 6

LORE = Lore(SID, {
    'barracks': (['Tithe-Guard', 'Quarters', 'Veins closed.', 'Blades open.'], ['Guarda do Dízimo', 'Alojamento', 'Veias fechadas.', 'Lâminas abertas.']),
    'cells': (['The Tithed', 'Counted twice', 'daily'], ['Os Dizimados', 'Contados duas', 'vezes ao dia']),
    'crypt': (["Sisters' Crypt", 'They are only', 'resting'], ['Cripta das Irmãs', 'Elas apenas', 'descansam']),
    'treasury': (['The Tithe', 'Weighed,', 'not counted'], ['O Dízimo', 'Pesado,', 'não contado']),
    'bleeding': (['The Bleeding', 'Room', 'Hold still'], ['A Sala da', 'Sangria', 'Fique parado']),
    'archive': (['Archive of', 'the Plague Year', 'Gloves on'], ['Arquivo do', 'Ano da Peste', 'Use luvas']),
    'chapel': (['Chapel of', 'the Red Mass', 'Kneel at the', 'second bell'], ['Capela da', 'Missa Vermelha', 'Ajoelhe-se ao', 'segundo sino']),
    'armoury': (['Armoury', 'Steel is for', 'the doors'], ['Armaria', 'Aço é para', 'as portas']),
    'antechamber': (['Before the', 'Abbess', 'Kneel.', 'Do not speak.'], ['Diante da', 'Abadessa', 'Ajoelhe-se.', 'Não fale.']),
    'keep_stair': (['Up: the', "Abbess's hall"], ['Acima: o salão', 'da Abadessa']),
}, {
    'plague_year': ('The Plague Year', 'Sister Perpetua', [
        ('Day forty. The fever broke in the long ward at dawn. The Abbess had fed all night, and the sick lay quiet, and I said a thing about miracles. She did not correct me. That was the first thing I noticed.',
         'Quadragésimo dia. A febre cedeu na ala longa ao amanhecer. A Abadessa se alimentou a noite toda, os doentes ficaram quietos, e eu disse algo sobre milagres. Ela não me corrigiu. Foi a primeira coisa que notei.'),
        ('Day ninety. The fever is gone from the town and she has not stopped. The donors come for bread and are glad to give. I keep the ledger. I do not write down who is glad any longer.',
         'Nonagésimo dia. A febre sumiu da cidade e ela não parou. Os doadores vêm pelo pão e dão com alegria. Eu mantenho o registro. Já não anoto quem está alegre.'),
    ]),
    'bleeding_rota': ('The Bleeding Rota', 'Warden Oswin Hale', [
        ('Donor eleven asked whether it hurt. I told him the truth. He thanked me, which was worse. Rota: three a night, a cup each, bread after, nobody twice before the moon turns.',
         'O doador onze perguntou se doía. Disse a verdade. Ele agradeceu, o que foi pior. Escala: três por noite, um copo cada, pão depois, ninguém duas vezes antes de a lua virar.'),
        ('The cells are full and the doors are not locked. I have stopped understanding why they stay. I have also stopped asking. The Abbess says it is called faith. I call it rent.',
         'As celas estão cheias e as portas não estão trancadas. Deixei de entender por que ficam. Também deixei de perguntar. A Abadessa diz que se chama fé. Eu chamo de aluguel.'),
    ]),
    'red_mass': ('The Red Mass', 'Mother Agathe', [
        ('Let us give thanks for the cup. Let us give thanks for the hand that holds it. Let us give thanks for those who give without being asked, and for those who were asked once, kindly.',
         'Demos graças pelo cálice. Demos graças pela mão que o segura. Demos graças por quem dá sem que peçam, e por quem foi pedido uma vez, com gentileza.'),
    ]),
    'tithe_ledger': ("The Tithe Ledger", 'Treasurer Halloran', [
        ('Received this quarter: 410 vials, 38 ingots, one pair of spectacles (the owner is below, he asks for them). The vials are weighed. The ingots are weighed. The spectacles are not weighed.',
         'Recebido neste trimestre: 410 frascos, 38 barras, um par de óculos (o dono está lá embaixo, pede por eles). Os frascos são pesados. As barras são pesadas. Os óculos não são pesados.'),
        ('Item: the Abbess has not asked for an accounting since the winter. I keep one anyway. Somebody should be counting.',
         'Item: a Abadessa não pede prestação de contas desde o inverno. Eu mantenho uma mesmo assim. Alguém deve estar contando.'),
    ]),
    'sisters': ("Who Sleeps Where", 'Sister Imelda', [
        ('Third row, second niche: Sister Ruth, who nursed the long ward. Fourth row, empty: mine, I have measured it. Fifth row: the Abbess keeps hers open, with a fresh cloth, every Friday.',
         'Terceira fileira, segundo nicho: Irmã Ruth, que cuidou da ala longa. Quarta fileira, vazio: o meu, eu medi. Quinta fileira: a Abadessa mantém o dela aberto, com pano limpo, toda sexta.'),
    ]),
    'guard_orders': ("Orders of the Tithe-Guard", 'Captain Vesna Kroll', [
        ('Doors: two awake, two sleeping, never the same two. Cells: walk the row once an hour and say good evening. Say it to the quiet ones especially. Somebody in this house should still say good evening.',
         'Portas: dois acordados, dois dormindo, nunca os mesmos. Celas: percorra a fileira uma vez por hora e diga boa noite. Diga principalmente aos calados. Alguém nesta casa ainda deve dizer boa noite.'),
    ]),
    'abbess_letter': ("A Letter Left Open", 'Abbess Lysenne', [
        ('If you are reading this, I have not come back to the hall, and the house is still open. That was the whole of my instruction and I am sorry it was so little. Do not close the doors. Someone may need them.',
         'Se você lê isto, não voltei ao salão e a casa continua aberta. Essa foi toda a minha instrução, e lamento que tenha sido tão pouca. Não feche as portas. Alguém pode precisar delas.'),
        ('I fed through a plague year because the sick were dying and I could. I did not stop because I could. Both facts are true and neither is an excuse. Keep the rota. Keep the cups clean. Keep the door.',
         'Alimentei-me durante um ano de peste porque os doentes morriam e eu podia. Não parei porque podia. Os dois fatos são verdadeiros e nenhum é desculpa. Mantenham a escala. Mantenham os cálices limpos. Mantenham a porta.'),
    ]),
}, {}, notes={
    'war': ['b_guard', 'b_post', 'b_veins', 'b_blades', 'b_halls', 'b_evening', 'b_keys'],
    'service': ['b_cups', 'b_bread', 'b_rota', 'b_linen', 'b_wash', 'b_quiet'],
    'holy': ['b_bell', 'b_kneel', 'b_cup', 'b_gives', 'b_second'],
    'crypt': ['b_rest', 'b_niche', 'b_cloth', 'b_names', 'b_quiet'],
    'living': ['b_ledger', 'b_weigh', 'b_gloves', 'b_year', 'b_fever', 'b_door'],
})

LORE.signs.update({
    'b_guard': (['Say good', 'evening to', 'the quiet ones.'], ['Diga boa', 'noite aos', 'calados.']),
    'b_post': (['Doors: two', 'awake, two', 'asleep.'], ['Portas: dois', 'acordados, dois', 'dormindo.']),
    'b_veins': (['Veins closed', 'before drill.'], ['Veias fechadas', 'antes do treino.']),
    'b_blades': (['Blades are for', 'doors, not', 'donors.'], ['Lâminas são para', 'portas, não', 'doadores.']),
    'b_halls': (['Walk the row', 'once an hour.'], ['Percorra a fileira', 'uma vez por hora.']),
    'b_evening': (['Good evening is', 'an order.'], ['Boa noite é', 'uma ordem.']),
    'b_keys': (['No keys.', 'The doors', 'were never shut.'], ['Sem chaves.', 'As portas nunca', 'foram fechadas.']),
    'b_cups': (['Cups are boiled', 'after every', 'use.'], ['Cálices são fervidos', 'depois de', 'cada uso.']),
    'b_bread': (['Bread after.', 'Never before.'], ['Pão depois.', 'Nunca antes.']),
    'b_rota': (['Three a night.', 'Nobody twice', 'before the moon.'], ['Três por noite.', 'Ninguém duas vezes', 'antes da lua.']),
    'b_linen': (['Linen is red', 'so nobody', 'has to look.'], ['O linho é vermelho', 'para ninguém', 'precisar olhar.']),
    'b_wash': (['Wash. Then', 'wash again.', 'Then pray.'], ['Lave. Depois', 'lave de novo.', 'Depois reze.']),
    'b_quiet': (['Quiet. They', 'are sleeping.'], ['Silêncio. Eles', 'estão dormindo.']),
    'b_bell': (['First bell:', 'wake. Second:', 'kneel.'], ['Primeiro sino:', 'acordar. Segundo:', 'ajoelhar.']),
    'b_kneel': (['Kneel with', 'both knees.'], ['Ajoelhe-se com', 'os dois joelhos.']),
    'b_cup': (['The cup is', 'never empty.'], ['O cálice nunca', 'está vazio.']),
    'b_gives': (['Give freely.', 'Be asked', 'kindly.'], ['Dê livremente.', 'Seja pedido', 'com gentileza.']),
    'b_second': (['Second bell', 'is the real', 'one.'], ['O segundo sino', 'é o', 'verdadeiro.']),
    'b_rest': (['They are', 'only resting.'], ['Elas apenas', 'descansam.']),
    'b_niche': (['Fifth row:', 'kept open', 'for her.'], ['Quinta fileira:', 'mantida aberta', 'para ela.']),
    'b_cloth': (['Fresh cloth', 'every Friday.'], ['Pano limpo', 'toda sexta.']),
    'b_names': (['Names are cut', 'small. Read', 'slowly.'], ['Nomes são gravados', 'pequenos. Leia', 'devagar.']),
    'b_ledger': (['Somebody', 'should be', 'counting.'], ['Alguém', 'deve estar', 'contando.']),
    'b_weigh': (['Vials are', 'weighed. So are', 'ingots.'], ['Frascos são', 'pesados. Barras', 'também.']),
    'b_gloves': (['Gloves on.', 'The paper', 'is old.'], ['Luvas.', 'O papel', 'é velho.']),
    'b_year': (['The Plague Year,', 'day 40 to', 'day 90.'], ['O Ano da Peste,', 'dia 40 ao', 'dia 90.']),
    'b_fever': (['The fever broke.', 'She did not', 'stop.'], ['A febre cedeu.', 'Ela não', 'parou.']),
    'b_door': (['Keep the door.', 'Someone may', 'need it.'], ['Mantenha a porta.', 'Alguém pode', 'precisar.']),
})

LOOT = {
    'tithe': [pool([item('minecraft:gold_ingot', 8, 2, 6), item('minecraft:redstone', 8, 3, 9), item('noctis:blood_vial', 10, 1, 4), item('minecraft:emerald', 6, 1, 4),
                    item('minecraft:amethyst_shard', 6, 2, 6), item('noctis:vampire_fang', 4), item('minecraft:clock', 3), item('minecraft:spyglass', 2)], 3, 6)],
    'guard': [pool([item('minecraft:iron_sword', 6), item('minecraft:crossbow', 4), item('minecraft:arrow', 10, 8, 20), item('minecraft:chainmail_chestplate', 4),
                    item('minecraft:iron_helmet', 4), item('minecraft:shield', 5), item('noctis:sharpened_stake', 4, 1, 3), item('minecraft:cooked_beef', 8, 2, 5)], 3, 5)],
    'donor': [pool([item('minecraft:bread', 12, 2, 6), item('minecraft:wheat', 8, 2, 6), item('minecraft:glass_bottle', 8, 1, 4), item('noctis:blood_vial', 6, 1, 3),
                    item('minecraft:book', 5), item('minecraft:candle', 8, 2, 5), item('minecraft:bone', 6, 1, 4)], 2, 4)],
    'sisters': [pool([item('minecraft:bone', 10, 2, 6), item('minecraft:candle', 8, 2, 6), item('minecraft:amethyst_shard', 6, 1, 4), item('minecraft:gold_nugget', 8, 2, 8),
                      item('noctis:vampire_fang', 3), item('minecraft:book', 5), item('minecraft:paper', 8, 2, 6)], 3, 5)],
    'archive': [pool([item('minecraft:paper', 12, 3, 9), item('minecraft:book', 10, 1, 3), item('minecraft:ink_sac', 8, 1, 4), item('minecraft:writable_book', 5), item('minecraft:map', 4),
                      item('minecraft:enchanted_book', 4), item('minecraft:name_tag', 3), item('minecraft:compass', 3)], 3, 5)],
    'chapel': [pool([item('minecraft:candle', 10, 2, 6), item('noctis:blood_vial', 8, 1, 3), item('minecraft:gold_nugget', 8, 3, 8), item('minecraft:book', 5),
                     item('minecraft:experience_bottle', 5, 1, 2), item('minecraft:glass_bottle', 6, 1, 3), item('noctis:vampire_oil', 3)], 3, 5)],
    'bleeding': [pool([item('minecraft:glass_bottle', 10, 2, 6), item('noctis:blood_vial', 10, 1, 4), item('minecraft:iron_nugget', 6, 2, 7), item('minecraft:string', 6, 2, 6),
                       item('minecraft:leather', 6, 1, 4), item('minecraft:shears', 3), item('minecraft:honey_bottle', 3)], 3, 5)],
    'antechamber': [pool([item('minecraft:gold_ingot', 8, 2, 5), item('noctis:blood_vial', 8, 2, 5), item('noctis:vampire_fang', 6, 1, 2), item('minecraft:enchanted_book', 4),
                          item('minecraft:diamond', 2), item('minecraft:experience_bottle', 5, 1, 3)], 3, 5)],
}


def T(n):
    return 'rich/blood_citadel/' + n


NETHER = ('polished_blackstone_bricks', 'red_nether_bricks', 4)
BLOOD = ('red_nether_bricks', 'polished_blackstone', 4)

# rooms recorded by the generator: barracks (26,26,8), prison_block (70,26,8), crypt_hall (26,54,8), treasury (78,54,8), torture_chamber (78,82,8),
# library (38,38,18), chapel (66,38,18), armory (48,48,28), library (48,48,37), antechamber (48,48,46)
KINDS = {
    'barracks': dict(floor=NETHER, beams=True, walls=(['vesper_wardrobe', 'weapon_rack', BAN, 'vesper_settle', BARREL, 'dawn_armour_stand'], None, 2),
                     islands=(['table', 'bench', 'crates', 'bench'], 4, 3), chests=[T('guard')], sign='barracks', book=("Orders of the Tithe-Guard", 'Captain Vesna Kroll', 'guard_orders'),
                     carpet=('red_carpet', 'runner'), layers='war', density=.07, asked=16),
    'prison_block': dict(floor=BLOOD, walls=(['street_prisoner_cage', 'blood_basin', BARREL, 'vesper_trunk', 'blood_vine'], None, 3), islands=(['cage', 'bench', 'crates', 'blood_basin'], 4, 3),
                         chests=[(T('donor'), dict(barrel=True))], sign='cells', book=('The Bleeding Rota', 'Warden Oswin Hale', 'bleeding_rota'), layers='crypt', density=.06, asked=14),
    'crypt_hall': dict(floor=('polished_blackstone', 'deepslate_tiles', 4), walls=(['pale_ossuary_shelf', 'vesper_coffin', 'crypt_urn', 'pale_reliquary_niche', 'sarcophagus'], None, 2),
                       islands=(['grave', 'brazier', 'candelabra', 'brazier'], 4, 3), chests=[T('sisters')], sign='crypt', book=("Who Sleeps Where", 'Sister Imelda', 'sisters'),
                       layers='crypt', density=.06, asked=14),
    'treasury': dict(floor=('polished_blackstone_bricks', 'gold_block', 5), walls=(['vesper_trunk', 'vesper_plinth', 'vesper_hutch', 'weapon_rack', 'blood_basin'], None, 2),
                     islands=(['plinth', 'brazier', 'crates', 'plinth'], 4, 3), chests=[T('tithe'), T('tithe')], sign='treasury',
                     book=('The Tithe Ledger', 'Treasurer Halloran', 'tithe_ledger'), carpet=('red_carpet', 'runner'), layers='service', density=.05, asked=14),
    'torture_chamber': dict(floor=BLOOD, walls=(['blood_press', 'iron_maiden', 'torture_rack', 'blood_cauldron', 'blood_basin'], None, 3), islands=(['cauldron', 'anvil', 'cage', 'blood_basin'], 4, 3),
                            chests=[T('bleeding')], sign='bleeding', layers='crypt', density=.06, asked=14),
    'library@38,38,18': dict(floor=('dark_oak_planks', 'spruce_planks', 4), beams=True, shelves=(['north', 'south'], 6),
                             walls=(['vesper_bookcase', 'library_scroll_rack', 'vesper_desk', 'library_globe'], ('west', 'east'), 1), islands=(['desk', 'bench', 'lamp'], 4, 4),
                             chests=[T('archive')], sign='archive', book=('The Plague Year', 'Sister Perpetua', 'plague_year'), layers='living', density=.06, asked=16),
    'chapel': dict(walls=(['penitent_candle_rack', 'vesper_banner', 'vesper_votives', 'blood_basin', 'bloodied_altar'], ('west', 'east'), 3), islands=(['candelabra', 'brazier'], 5, 3),
                   chests=[T('chapel')], sign='chapel', book=('The Red Mass', 'Mother Agathe', 'red_mass'), carpet=('red_carpet', 'runner'), layers='holy', density=.04, asked=14),
    'armory': dict(floor=NETHER, beams=True, walls=(['weapon_rack', 'dawn_armour_stand', 'weapon_rack', BAN, BARREL], None, 2), islands=(['table', 'crates', 'brazier'], 4, 3),
                   chests=[T('guard')], sign='armoury', layers='war', density=.06, asked=12),
    'library@48,48,37': dict(floor=('dark_oak_planks', 'spruce_planks', 4), beams=True, shelves=(['north', 'south'], 5),
                             walls=(['vesper_bookcase', 'vesper_desk', 'library_scroll_rack', 'vesper_fireplace'], ('west', 'east'), 2), islands=(['desk', 'table', 'bench'], 4, 4),
                             chests=[T('archive')], sign='archive', book=('A Letter Left Open', 'Abbess Lysenne', 'abbess_letter'), carpet=('red_carpet', 'full'), layers='living', density=.05, asked=14),
    'antechamber': dict(floor=('polished_blackstone', 'gold_block', 5), walls=(['vesper_banner', 'vesper_plinth', 'blood_brazier', 'vesper_weeping_statue'], None, 3), islands=(['plinth', 'brazier', 'candelabra'], 5, 4),
                        chests=[T('antechamber')], sign='antechamber', carpet=('red_carpet', 'runner'), layers='holy', density=.04, asked=12),
}


def prepare(kit, P, lore):
    """The keep's two stair flights (dungeons.building puts one per storey on the inner wall, alternating sides) start inside the corner towers' rings,
    which are built afterwards and fill the first steps with obsidian: the second and the third storey of the keep could not be reached on foot
    (tools/walk_check.py). The first flights are laid again over the swallowed steps, with head room."""
    t = kit.t
    x1, z1, x2, z2, y0, fh = 48, 48, 76, 76, 28, 9
    for i in range(2):
        fy = y0 + i * fh
        sx = x1 + 1 if i % 2 == 0 else x2 - 2
        zs = z1 + 2
        ref = next((t.at(sx + w, fy + 1 + k, zs + k) for k in range(fh) for w in (0, 1) if '_stairs' in (t.at(sx + w, fy + 1 + k, zs + k) or '')), '')
        if not ref:
            continue
        base = ref.split('|')[0]
        solid = base.replace('_stairs', '')
        for k in range(fh):
            for w in (0, 1):
                x, y, z = sx + w, fy + 1 + k, zs + k
                t.b[(x, y, z)] = ref
                if k:
                    t.b[(x, fy + k, z)] = solid
                for hh in range(1, 4):
                    if fy + 1 + k + hh < fy + fh + 4:
                        t.b[(x, y + hh, z)] = 'air'


import lore_phase6  # noqa: E402  (phase 6: more distinct notices per theme)
lore_phase6.extend(LORE)
