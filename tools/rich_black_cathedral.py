"""The Black Cathedral (black_cathedral): what the stones of House Vesper's public church say, laid over the rooms tools/dungeon_dress.black_cathedral builds.

The nave, the stalls, the side chapels, the scriptorium, the baptistery, the ossuary and the two bell towers are the generator's and the zone recipes' (see
dungeon_dress.black_cathedral). This profile adds the part the cathedral lacked: people. Every room is a department of the church of Saint Vesper the Unlit,
which the Masquerade keeps open so that the pale can be seen to pray: the Quiet Rule (docs/LORE.md beat 5) is read from the pulpit, confessed in the
booths and entered in the vestry's Book of Feedings. Notices are in the voice of a diocesan office: polite, repetitive, careful what they say aloud.
Books sit on lecterns in the scriptorium, the vestry, the baptistery, the ossuary and the crossing.
"""
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dungeon_lore import Lore  # noqa: E402
from castle_loot import item, pool  # noqa: E402
import cathedral_tales as CT  # noqa: E402
import castle_kit as K  # noqa: E402
import rooms as R  # noqa: E402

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


def _split(line):
    return re.split(r'(?<=\.) ', line)


def _register():
    """The pew plaques, stall labels, booth hours, tombs, desks, vestry presses, font entries, ossuary rows and chapel dedications of cathedral_tales."""
    S = LORE.signs
    for i, (fam, en, pt) in enumerate(CT.PEWS):
        S[f'pw{i}'] = ([f'{fam} pew.'] + _split(en), [f'Banco {fam}.'] + _split(pt))
    for i, (en, pt) in enumerate(CT.STALLS):
        S[f'st{i}'] = (['Stall:', en], ['Cadeira:', pt])
    for i, (n, en, pt, he, hp) in enumerate(CT.CONFESS):
        S[f'cf{i}'] = ([f'Booth {n}', en, he], [f'Cabine {n}', pt, hp])
    for i, (en, pt) in enumerate(CT.TOMBS):
        S[f'tb{i}'] = (en, pt)
    for i, (en, pt, we, wp) in enumerate(CT.DESKS):
        S[f'dk{i}'] = ([en, we], [pt, wp])
    for i, (en, pt) in enumerate(CT.VESTS):
        S[f'vs{i}'] = (en, pt)
    for i, (en, pt) in enumerate(CT.FONT):
        S[f'fn{i}'] = (en, pt)
    for i, (en, pt) in enumerate(CT.OSSUARY):
        S[f'os{i}'] = (en, pt)
    for cid, en, pt, title, author in CT.CHAPELS:
        S['ch_' + cid] = (en, pt)
        LORE.books['lit_' + cid] = (title, author, [CT.LITANIES[cid]])
    LORE.note_div, LORE.note_cap, LORE.placard_div = 80, 3, 160   # phase 7: the pews and stalls are in the books, not on 100 signs
    from story_lore import fit_signs
    fit_signs(LORE)


_register()
N_PEW, N_STALL, N_CONF, N_TOMB, N_DESK, N_VEST, N_FONT, N_OSS = (len(x) for x in (CT.PEWS, CT.STALLS, CT.CONFESS, CT.TOMBS, CT.DESKS, CT.VESTS, CT.FONT, CT.OSSUARY))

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


OPPD = {'north': 'south', 'south': 'north', 'west': 'east', 'east': 'west'}


def _sign_over(kit, z, x, zz, f, sid, wood, dys=(3, 2, 4)):
    for dy in dys:
        if kit.sign(x, z.y + dy, zz, f, LORE.sign_keys(sid), wood):
            return True
    return False


def near_chest(kit, z, x, zz, r=2):
    """A chest or barrel within r cells: its front and sides stay clear (rooms.settle_chests moves a chest whose front is taken)."""
    for dx in range(-r, r + 1):
        for dz in range(-r, r + 1):
            if abs(dx) + abs(dz) <= r and re.search(r'(chest|barrel)', kit.t.at(x + dx, z.y + 1, zz + dz) or ''):
                return True
    return False


GROW = 2


def against(kit, z, name, n, sids, wood, rng, gap=4, dys=(3, 2, 4)):
    """n copies of a prop against the walls of the zone, each with a notice over it (the next of sids). The transept rooms are slices of one open hall and the
    recorded rectangle stops a cell or two short of the real walls, so post() grows every such rectangle by GROW cells first (the same in every variant,
    because the audit reads one rooms log for all of them)."""
    placed = []
    slots = z.wall_slots(2 if name in TALL else 1, window_ok=False)
    for x, zz, d in slots:
        if len(placed) >= n:
            break
        if any(abs(x - a) + abs(zz - b) < gap for a, b in placed) or near_chest(kit, z, x, zz):
            continue
        f = OPPD[d]
        ax, az = z.ahead(x, zz, f)
        if (ax, az) in z.hard or not z.piece(x, zz, name, f, access=(ax, az)):
            continue
        placed.append((x, zz))
        if sids:
            _sign_over(kit, z, x, zz, f, sids[(len(placed) - 1) % len(sids)], wood, dys)
    return placed


TALL = ('penitent_confessional', 'vesper_wardrobe', 'pale_ossuary_shelf', 'vesper_bookcase', 'vesper_standing_coffin')


def label(kit, z, pat, sids, wood, gap=4, dys=(2, 3), n=99, key=lambda x, zz: (x, zz)):
    """A notice over every existing prop whose block name matches pat (it hangs on the wall behind, so only wall-backed ones count)."""
    rx = re.compile(pat)
    placed = []
    for x, zz in sorted(z.cells(), key=lambda c: (c[1], c[0])):
        if len(placed) >= n:
            break
        b = kit.t.at(x, z.y + 1, zz) or ''
        if not rx.search(b):
            continue
        m = re.search(r'facing=(\w+)', b)
        if any(abs(x - a) + abs(zz - c) < gap for a, c in placed):
            continue
        for f in ([m.group(1)] if m else ['north', 'south', 'west', 'east']):
            if _sign_over(kit, z, x, zz, f, sids[len(placed) % len(sids)], wood, dys):
                placed.append((x, zz))
                break
    return placed


def inlay(z, rng, block='polished_blackstone_bricks'):
    """A border one cell in from the walls and a lattice every 4 cells, laid in the floor where nothing stands."""
    cells = []
    for x, zz in z.cells():
        edge = min(x - z.x1, z.x2 - x, zz - z.z1, z.z2 - zz)
        if edge == 1 or ((x - z.x1) % 4 == 2 and (zz - z.z1) % 4 == 2) or edge == 3 and (x + zz) % 2 == 0:
            cells.append((x, zz))
    R.floor_inlay(z, cells, block)
    R.floor_inlay(z, [c for c in cells if rng.random() < .25], 'cracked_polished_blackstone_bricks')


def more(kit, z, ctx):
    """What the kinds of room still lacked: dedications, litany lecterns, tombs with inscriptions, confessional booths, scriptorium desks, pew plaques and
    stall labels, vestry presses, font entries and ossuary rows. Runs after the chests so nothing here takes their wall slot."""
    kind = z.kind
    wood = 'dark_oak' if THEME.get(kind, 'holy') != 'holy' else 'spruce'
    rng = random.Random(K.h3(z.x1, z.y, z.z1) + 4242)
    n0 = z.items
    keep = list(z.access)             # the chests of the first pass were never flood-checked: only this pass's pieces are
    z.access = []
    if kind in ('side_chapel', 'baptistery', 'ossuary_room', 'scriptorium', 'sacristy'):
        inlay(z, rng)
    if kind == 'side_chapel':
        ci = ctx['chapel']
        ctx['chapel'] += 1
        cid, *_ = CT.CHAPELS[ci % len(CT.CHAPELS)]
        # the altar: the dedication over it and the litany on a lectern beside
        alt = [(x, zz) for x, zz in z.cells() if 'altar' in (kit.t.at(x, z.y + 1, zz) or '')]
        if alt:
            ax, az = alt[0]
            f = re.search(r'facing=(\w+)', kit.t.at(ax, z.y + 1, az)).group(1)
            _sign_over(kit, z, ax, az, f, 'ch_' + cid, wood, (2, 4, 5))
            ox, oz = (0, 1) if f in ('west', 'east') else (1, 0)
            for k in (3, -3, 4, -4, 2, -2):
                x, zz = ax + ox * k + (DIRS_STEP[f][0]), az + oz * k + (DIRS_STEP[f][1])
                if not near_chest(kit, z, x, zz) and kit.lectern_in(z, x, zz, f, LORE.books['lit_' + cid][0], LORE.books['lit_' + cid][1], LORE.book_keys('lit_' + cid)):
                    break
        against(kit, z, 'sarcophagus', 3, [f'tb{(ci * 3 + k) % N_TOMB}' for k in range(3)], wood, rng, gap=5, dys=(2, 3, 4))
        if z.z1 >= 90 or ci % 2:
            against(kit, z, 'penitent_confessional', 2, [f'cf{(ci * 2 + k) % N_CONF}' for k in range(2)], wood, rng, gap=5)
    elif kind == 'baptistery':
        label(kit, z, r'holy_water_font', [f'fn{i}' for i in range(N_FONT)], wood, gap=2, dys=(2, 3, 4))
        against(kit, z, 'penitent_confessional', 3, [f'cf{i}' for i in range(3)], wood, rng, gap=5)
        against(kit, z, 'sarcophagus', 2, ['tb4', 'tb9'], wood, rng, gap=5, dys=(2, 3, 4))
        against(kit, z, 'vesper_wardrobe', 2, ['vs2', 'vs3'], wood, rng, gap=4)
        for k in range(N_FONT):
            ok = against(kit, z, 'penitent_candle_rack', 1, [f'fn{k}'], wood, rng, gap=3, dys=(2, 3))
    elif kind == 'ossuary_room':
        against(kit, z, 'pale_ossuary_shelf', 5, [f'os{i}' for i in range(N_OSS)], wood, rng, gap=3)
        against(kit, z, 'sarcophagus', 3, ['tb0', 'tb6', 'tb10'], wood, rng, gap=4, dys=(2, 3, 4))
    elif kind == 'scriptorium':
        against(kit, z, z.P['desk'], 5, [f'dk{i}' for i in range(N_DESK)], wood, rng, gap=3, dys=(2, 3))
        against(kit, z, 'penitent_scriptorium_desk', 2, ['dk5', 'dk6'], wood, rng, gap=3, dys=(2, 3))
        against(kit, z, 'library_scroll_rack', 2, ['dk7', 'dk3'], wood, rng, gap=3, dys=(2, 3))
    elif kind == 'sacristy':
        label(kit, z, r'vesper_wardrobe', [f'vs{i}' for i in range(N_VEST)], wood, gap=2, dys=(3, 4))
        against(kit, z, 'vesper_wardrobe', 3, [f'vs{i}' for i in range(N_VEST - 3, N_VEST)], wood, rng, gap=3, dys=(3, 4))
        against(kit, z, 'penitent_candle_rack', 2, ['cf1', 'cf3'], wood, rng, gap=3, dys=(2, 3))
        against(kit, z, 'vesper_bookcase', 2, ['dk0', 'dk4'], wood, rng, gap=3, dys=(3, 4))
    elif kind == 'nave':
        # pew plaques: a standing sign beside the outer end of every other pew row, in the strip between the pews and the arcade
        for zz in range(z.z1, z.z2 + 1):
            if (zz - z.z1) % 2:
                continue
            for x, rot in ((z.x1 - 1, 12), (z.x2 + 1, 4)):
                if 'pew' in (kit.t.at(x + (1 if rot == 12 else -1), z.y + 1, zz) or ''):
                    kit.post_sign(x, z.y + 1, zz, rot, LORE.sign_keys(f'pw{(zz + x) % N_PEW}'), wood)
    elif kind == 'choir':
        k = 0
        for zz in range(z.z1, z.z2 + 1):
            for x, rot in ((z.x1 - 1, 12), (z.x2 + 1, 4)):
                if 'pew' in (kit.t.at(x + (1 if rot == 12 else -1), z.y + 1, zz) or '') and kit.post_sign(x, z.y + 1, zz, rot, LORE.sign_keys(f'st{k % N_STALL}'), wood):
                    k += 1
    elif kind == 'crossing':
        against(kit, z, 'sarcophagus', 4, ['tb5', 'tb7', 'tb2', 'tb11'], wood, rng, gap=5, dys=(2, 3, 4))
    z.finish()
    z.access = keep + z.access
    return z.items - n0


DIRS_STEP = {'north': (0, -1), 'south': (0, 1), 'west': (-1, 0), 'east': (1, 0)}     # one step in the direction an altar faces


def post(t, P):
    """Run after dungeon_dress.black_cathedral: notices, placards, one book and one sign per kind, on the zones the pass recorded."""
    import castle_kit as K
    import dungeon_rich as DR
    import rooms as R
    tower_doors(t)
    kit = K.Kit(t, P, style=STYLE)
    done_book, done_sign = set(), set()
    ctx = {'chapel': 0}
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
    for z in list(P.zones):
        if z.kind not in ('nave', 'choir', 'sanctuary', 'belfry'):
            z.x1, z.z1, z.x2, z.z2 = z.x1 - GROW, z.z1 - GROW, z.x2 + GROW, z.z2 + GROW
    for z in list(P.zones):
        more(kit, z, ctx)
    kit.unshut()
    t.kit = kit
