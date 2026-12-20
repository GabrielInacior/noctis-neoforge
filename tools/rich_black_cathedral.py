"""The Black Cathedral (black_cathedral): what the stones of House Vesper's public church say, laid over the rooms tools/dungeon_dress.black_cathedral builds.

The nave, the stalls, the side chapels, the scriptorium, the baptistery, the ossuary and the two bell towers are the generator's and the zone recipes' (see
dungeon_dress.black_cathedral). This profile adds the part the cathedral lacked: people. Every room is a department of the church of Saint Vesper the Unlit,
which the Masquerade keeps open so that the pale can be seen to pray: the Quiet Rule (docs/LORE.md beat 5) is read from the pulpit, confessed in the
booths and entered in the vestry's Book of Feedings. Notices are in the voice of a diocesan office: polite, repetitive, careful what they say aloud.
Books sit on lecterns in the scriptorium, the vestry, the baptistery, the ossuary and the crossing.
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dungeon_lore import Lore  # noqa: E402
from castle_loot import item, pool  # noqa: E402

SID = 'black_cathedral'
STYLE = 'vesper'
LANTERN_GAP = 5

LORE = Lore(SID, {
    'quiet': (['The Quiet Rule', 'is read aloud', 'on Sundays'], ['A Regra Silenciosa', 'é lida em voz', 'alta aos domingos']),
    'feedings': (['Book of', 'Feedings', 'Enter it', 'before dawn'], ['Livro das', 'Alimentações', 'Registre antes', 'do amanhecer']),
    'font': (['The Naming', 'Font', 'One name only'], ['A Pia do', 'Batismo', 'Só um nome']),
    'ossuary': (['Ossuary', 'They kept', 'the Rule'], ['Ossário', 'Eles guardaram', 'a Regra']),
    'scriptorium': (['Scriptorium', 'Copy, do', 'not correct'], ['Sala dos Copistas', 'Copie, não', 'corrija']),
    'vestry': (['Vestry', 'Vestments', 'in the press'], ['Sacristia', 'Vestes', 'no armário']),
    'belfry': (['Belfry', 'One toll per', 'confession'], ['Campanário', 'Uma badalada', 'por confissão']),
    'confessional': (['Confession', 'You may', 'lie to God'], ['Confissão', 'Pode mentir', 'a Deus']),
    'crossing': (["The Founder's", 'tomb', 'Do not lean'], ['O túmulo do', 'Fundador', 'Não se apoie']),
}, {
    'quiet_rule': ('The Quiet Rule, read at Mass', 'Bishop Ambrose Vane', [
        ('First: you will not be seen to feed. Second: you will not be seen to be hungry. Third: if you are seen, you were never here, and neither were they. Let us pray.',
         'Primeiro: não serás visto a te alimentar. Segundo: não serás visto com fome. Terceiro: se fores visto, nunca estiveste aqui, e eles também não. Rezemos.'),
        ('I have read this rule for forty years and every Sunday someone in the third pew mouths the words with me. I have never asked how he learned them. Some questions keep a church standing.',
         'Li esta regra por quarenta anos e todo domingo alguém no terceiro banco move os lábios comigo. Nunca perguntei como as aprendeu. Algumas perguntas mantêm uma igreja de pé.'),
    ]),
    'feedings_book': ('The Book of Feedings', 'Sacristan Isidore', [
        ('Tuesday: two, a tinker and a widow, both willing. Wednesday: none. Thursday: a child of the parish, brought by her mother, who asked that it not hurt. I wrote "willing" and underlined it twice.',
         'Terça: dois, um funileiro e uma viúva, ambos dispostos. Quarta: nenhum. Quinta: uma criança da paróquia, trazida pela mãe, que pediu que não doesse. Escrevi "disposta" e sublinhei duas vezes.'),
    ]),
    'naming': ('On the Naming', 'Deacon Corvin Pale', [
        ('A fledgling is given one name at the font and keeps it until the Bishop says otherwise. The old name is poured out with the water. We do not keep the old names. It is kinder.',
         'Um filhote recebe um nome na pia e o guarda até o Bispo dizer o contrário. O nome antigo é derramado com a água. Não guardamos os nomes antigos. É mais gentil.'),
        ('Somebody has scratched a name on the inside of the basin. It is a child\'s name, and the date is last winter. I have not told the Bishop. I have not cleaned it either.',
         'Alguém arranhou um nome por dentro da bacia. É nome de criança, e a data é do inverno passado. Não contei ao Bispo. Também não limpei.'),
    ]),
    'ossuary_ledger': ('Who Kept the Rule', 'Brother Tomas the Quiet', [
        ('Here lie the ones who kept it. Skulls to the left, long bones to the right, and the little ones in the box by the door, because I could not make them lie in a row.',
         'Aqui jazem os que a guardaram. Crânios à esquerda, ossos longos à direita, e os pequenos na caixa junto à porta, porque não consegui deitá-los em fila.'),
    ]),
    'copyists': ('The Copyist\'s Complaint', 'Brother Anselm Reed', [
        ('We are told to copy, not to correct. This morning I copied a line three times and each time it said something kinder than the original. I have burned two of the pages.',
         'Mandam-nos copiar, não corrigir. Esta manhã copiei uma linha três vezes e todas as vezes dizia algo mais gentil que o original. Queimei duas das páginas.'),
    ]),
    'founder': ('Inscription on the Founder\'s Tomb', 'Unsigned', [
        ('Here lies the first of us to be ashamed. He built the church so that there would be a room where shame was allowed. He is not buried here. The Bishop knows where. Do not lean on the lid.',
         'Aqui jaz o primeiro de nós a ter vergonha. Construiu a igreja para haver um lugar onde a vergonha fosse permitida. Não está enterrado aqui. O Bispo sabe onde. Não se apoie na tampa.'),
    ]),
}, {}, notes={
    'holy': ['k_pew', 'k_hymn', 'k_candle', 'k_whisper', 'k_hat', 'k_third', 'k_amen'],
    'service': ['k_vestments', 'k_wine', 'k_keys', 'k_wash', 'k_book', 'k_bell'],
    'living': ['k_copy', 'k_ink', 'k_quiet', 'k_burn', 'k_correct', 'k_hours'],
    'crypt': ['k_rest', 'k_count', 'k_box', 'k_rule', 'k_dust'],
})
LORE.signs.update({
    'k_pew': (['Third pew is', 'kept for', 'the family.'], ['O terceiro banco é', 'reservado à', 'família.']),
    'k_hymn': (['Hymn 14.', 'Quietly.'], ['Hino 14.', 'Baixinho.']),
    'k_candle': (['Candles are', 'not to be', 'blown out.'], ['Velas não', 'devem ser', 'apagadas.']),
    'k_whisper': (['Whispers carry.', 'Choose them.'], ['Sussurros ecoam.', 'Escolha-os.']),
    'k_hat': (['Hats off.', 'Hoods stay.'], ['Chapéus fora.', 'Capuzes ficam.']),
    'k_third': (['Mouth the', 'words. Do not', 'say them.'], ['Mova os lábios.', 'Não diga', 'as palavras.']),
    'k_amen': (['Amen is said', 'once.'], ['Amém se diz', 'uma vez.']),
    'k_vestments': (['Vestments in', 'the press.', 'Hoods in the', 'basket.'], ['Vestes no', 'armário.', 'Capuzes na', 'cesta.']),
    'k_wine': (['The wine is', 'for the Mass.', 'Count it.'], ['O vinho é', 'da Missa.', 'Conte-o.']),
    'k_keys': (['Keys return', 'to the', 'sacristan.'], ['Chaves voltam', 'ao', 'sacristão.']),
    'k_wash': (['Wash before', 'vestments.'], ['Lave-se antes', 'das vestes.']),
    'k_book': (['Enter it in', 'the Book.'], ['Registre no', 'Livro.']),
    'k_bell': (['One toll per', 'confession.', 'No more.'], ['Uma badalada por', 'confissão.', 'Não mais.']),
    'k_copy': (['Copy. Do not', 'correct.'], ['Copie. Não', 'corrija.']),
    'k_ink': (['Ink dries', 'black. Let it.'], ['A tinta seca', 'preta. Deixe.']),
    'k_quiet': (['Silence in', 'the scriptorium.'], ['Silêncio no', 'scriptorium.']),
    'k_burn': (['Spoiled pages', 'are burned.', 'Not read.'], ['Páginas estragadas', 'são queimadas.', 'Não lidas.']),
    'k_correct': (['Corrections are', 'for the Bishop.'], ['Correções são', 'do Bispo.']),
    'k_hours': (['Hours: dusk', 'to the third', 'bell.'], ['Horas: do crepúsculo', 'ao terceiro', 'sino.']),
    'k_rest': (['Let them rest.'], ['Deixe-os descansar.']),
    'k_count': (['Counted at', 'All Souls.'], ['Contados no', 'Dia de Finados.']),
    'k_box': (['The small box', 'by the door', 'is not for gifts.'], ['A caixa pequena', 'junto à porta', 'não é para presentes.']),
    'k_rule': (['They kept', 'the Rule.', 'Be like them.'], ['Eles guardaram', 'a Regra.', 'Seja como eles.']),
    'k_dust': (['Dust is only', 'dust. Do not', 'speak to it.'], ['Pó é só pó.', 'Não fale', 'com ele.']),
})

LOOT = {
    'vestry': [pool([item('minecraft:candle', 10, 2, 6), item('minecraft:bread', 8, 1, 3), item('noctis:garlic_braid', 3), item('minecraft:book', 6), item('minecraft:glass_bottle', 6, 1, 3),
                     item('minecraft:gold_nugget', 8, 3, 8), item('noctis:blood_vial', 5, 1, 2), item('minecraft:amethyst_shard', 4, 1, 3)], 3, 5)],
    'scribe': [pool([item('minecraft:paper', 12, 3, 9), item('minecraft:ink_sac', 10, 1, 4), item('minecraft:book', 8, 1, 3), item('minecraft:writable_book', 5), item('minecraft:feather', 8, 2, 6),
                     item('minecraft:enchanted_book', 4), item('minecraft:name_tag', 3), item('minecraft:map', 3)], 3, 5)],
    'font': [pool([item('minecraft:glass_bottle', 10, 2, 5), item('minecraft:potion', 4), item('noctis:rosewater_vial', 6), item('minecraft:honey_bottle', 3), item('minecraft:candle', 8, 2, 5),
                   item('minecraft:experience_bottle', 4, 1, 2), item('minecraft:gold_nugget', 6, 2, 6)], 2, 4)],
    'bones': [pool([item('minecraft:bone', 12, 3, 9), item('minecraft:bone_meal', 8, 2, 6), item('minecraft:candle', 6, 1, 4), item('minecraft:gold_nugget', 8, 2, 8), item('minecraft:amethyst_shard', 5, 1, 4),
                    item('noctis:vampire_fang', 3), item('minecraft:book', 4), item('minecraft:skeleton_skull', 2)], 3, 5)],
    'tithe': [pool([item('minecraft:gold_ingot', 8, 2, 6), item('minecraft:emerald', 6, 1, 4), item('noctis:blood_vial', 8, 1, 3), item('minecraft:clock', 3), item('minecraft:enchanted_book', 4),
                    item('noctis:vampire_fang', 4), item('minecraft:diamond', 2), item('minecraft:experience_bottle', 5, 1, 3)], 3, 6)],
}
CHESTS = {'sacristy': ['vestry'], 'scriptorium': ['scribe', 'scribe'], 'baptistery': ['font'], 'ossuary_room': ['bones'], 'crypt_hall': ['bones', 'bones'], 'ossuary_hall': ['bones', 'bones'],
          'treasury': ['tithe', 'tithe', 'tithe'], 'library': ['scribe', 'scribe']}


def T(n):
    return 'rich/black_cathedral/' + n

# which theme a recorded zone gets (dungeon_dress.black_cathedral names its zones: nave, choir, crossing, sanctuary, sacristy, side_chapel, scriptorium,
# baptistery, belfry, ossuary_room, aisle)
THEME = dict(nave='holy', choir='holy', crossing='holy', sanctuary='holy', side_chapel='holy', baptistery='holy', aisle='holy', sacristy='service', belfry='service',
             scriptorium='living', ossuary_room='crypt', crypt_hall='crypt', ossuary_hall='crypt', treasury='service', library='living')
# one lectern and book per kind (the first zone of the kind that has a free edge cell; the nave's pulpit holds the Rule)
BOOKS = {
    'nave': ('The Quiet Rule, read at Mass', 'Bishop Ambrose Vane', 'quiet_rule'),
    'sacristy': ('The Book of Feedings', 'Sacristan Isidore', 'feedings_book'),
    'baptistery': ('On the Naming', 'Deacon Corvin Pale', 'naming'),
    'ossuary_room': ('Who Kept the Rule', 'Brother Tomas the Quiet', 'ossuary_ledger'),
    'scriptorium': ("The Copyist's Complaint", 'Brother Anselm Reed', 'copyists'),
    'crossing': ("Inscription on the Founder's Tomb", 'Unsigned', 'founder'),
    'crypt_hall': ('Who Kept the Rule', 'Brother Tomas the Quiet', 'ossuary_ledger'),
    'treasury': ('The Book of Feedings', 'Sacristan Isidore', 'feedings_book'),
    'library': ("The Copyist's Complaint", 'Brother Anselm Reed', 'copyists'),
}
SIGNS = dict(crypt_hall='ossuary', ossuary_hall='ossuary', treasury='vestry', library='scriptorium', nave='quiet', sacristy='vestry', baptistery='font', ossuary_room='ossuary', scriptorium='scriptorium', belfry='belfry', crossing='crossing', side_chapel='confessional')


def tower_doors(t):
    """The twin west towers (dungeons.black_cathedral: x 27..41 and x 63..77, z 118..132) were closed boxes: their ladders led to floors nobody could enter. A
    2 wide, 3 high doorway on the porch side of each lets the belfries be reached from the portal (tools/walk_check.py)."""
    for x in (41, 63):
        for z in (125, 126):
            for y in (25, 26, 27):
                t.b[(x, y, z)] = 'air'
    # the underground library (x 70..92, z 36..60) has an inner wall at z 56 that shuts off a strip with a chest in it: one doorway
    for x in (80, 81):
        for y in (7, 8, 9):
            t.b[(x, y, 56)] = 'air'


def post(t, P):
    """Run after dungeon_dress.black_cathedral: notices, placards, one book and one sign per kind, on the zones the pass recorded."""
    import castle_kit as K
    import dungeon_rich as DR
    import rooms as R
    tower_doors(t)
    kit = K.Kit(t, P, style=STYLE)
    done_book, done_sign = set(), set()
    for z in list(P.zones):
        kind = z.kind
        cells = len(z.cells())
        theme = THEME.get(kind, 'holy')
        wood = 'dark_oak' if theme != 'holy' else 'spruce'
        DR.wall_notes(kit, z, LORE, theme, max(3, min(30, cells // 9)), wood, seed=z.x1 + z.z1)
        if cells >= 60:
            DR.floor_notes(kit, z, LORE, theme, cells // 22, wood, seed=z.x1 + z.z1)
        for tbl in CHESTS.get(kind, []):
            kit.chest(z, T(tbl), near=(z.x2, z.z2), barrel=(tbl == 'font'))
        if kind in SIGNS and kind not in done_sign:
            if DR.sign_at_door(kit, z, LORE, SIGNS[kind], wood):
                done_sign.add(kind)
        if kind in BOOKS and kind not in done_book:
            title, author, bid = BOOKS[kind]
            edge = [(x, zz, f) for f in ('north', 'south', 'west', 'east') for x, zz in z.edge(R.OPP[f], 1)]
            random.Random(K.h3(z.x1, z.y, z.z1)).shuffle(edge)
            for x, zz, f in edge:
                if kit.lectern_in(z, x, zz, f, title, author, LORE.book_keys(bid)):
                    done_book.add(kind)
                    break
    kit.unshut()
    t.kit = kit
