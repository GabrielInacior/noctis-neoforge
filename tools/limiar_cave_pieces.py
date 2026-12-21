"""Set pieces of the Limiar's caves (docs/LIMIAR.md, "Caves"): the wolf warren nest, the spirit spring, the stone hollow and the hunter's camp, and since the second pass the moon shrine,
the hunter's mine and the spirit hollow.

    python tools/limiar_cave_pieces.py            build the seven templates (data/noctis/structure/cave/*.nbt) and write the books' words into en_us and pt_br
    python tools/limiar_cave_pieces.py --sheet    also draw docs/gallery/limiar-cave-pieces.png (renders through tools/structures.py)

They are not jigsaw structures. br.noctis.CaveWorks.piece stamps the template on a real cave floor (a placed feature of the cave biomes, tools/limiar_caves.py): it checks that the floor
is level enough and dry, clears the rock above the footprint, fills a dip under it and places the template with its air ignored. A jigsaw structure with a fixed height would, in a
cave, either sit in solid rock or float in a cavern; this one never does. Each template is an odd square (15 or 13 wide) with the floor layer at y 1 (y 0 is a solid base, so water
in the basin of the spring has stone under it) and every prop standing on a full block of that layer, never on a slab or a stair.

What each one is for (nothing here is a prop for its own sake):
  wolf_warren    the pups' nest of a pack in the Bone Warrens: peat floor, a bed of fur, four pallets, gnawed bones, a cache under a cairn, two rune stones that count who passes, glowing
                 mushrooms for light, the spawner of the wild ones, and the keeper's tally on a lectern. No fire: smoke gives the nest away.
  spirit_spring  a still pool in a basin of polished stone, a monolith on an islet, four spirit lamps, flowers left as offerings, reeds; a chest of offerings and a pilgrim's note.
  stone_hollow   the oath ring of a pack: six menhirs and a gate of two uprights and a lintel round a dais with an oath altar and four cold braziers; the oath on a lectern, a cache.
  hunter_camp    what a hunter of the Dawn left: cold campfire with log benches, a bedroll, a crate, a rifle rack, a supply chest, a skeleton by the rack, a journal on a barrel.
  moon_shrine    eight menhirs with lintels round a still pool and a monolith, crystal at the feet of the stones, an offering table with the rite on a lectern and two chests.
  hunter_mine    a collapsed silver working: timber gate and frames, one frame down, a rubble heap, the silver face with ore showing, a tool store, the foreman's ledger and chest.
  spirit_hollow  a room inside a dead giant: elderwood ring wall and dome, silver roots from the crown, a pool with four spirit lamps and the heart-sapling, a reading stone and a cache.
All the lore is in written books on lecterns (every page is a translation key, noctis.cave.<piece>.<n>), none on signs. Idempotent.
"""
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import structures as S  # noqa: E402
import limiar_structures as LS  # noqa: E402
from nbtlib import Compound, String, List, Int  # noqa: E402

D, ROOT = S.D, S.ROOT
st, n = S.st, S.n
L, spawn = LS.L, LS.spawn
A = ROOT / 'src/main/resources/assets/noctis/lang'

S.COL[:0] = [('moon_crystal_block', (150, 130, 230)), ('rooted_loam', (90, 76, 98)), ('moonlime', (190, 186, 206)), ('frost_fur_pallet', (130, 100, 76)), ('fur_block', (120, 96, 72)),
             ('bone_pile', (214, 206, 184)), ('frost_lamp_shroom', (120, 200, 190)), ('frost_rune_stone', (120, 150, 190)), ('mirror_monolith', (170, 190, 230)),
             ('spirit_lamp', (150, 240, 230)), ('moonhowl_oath_altar', (190, 200, 230)), ('moonhowl_brazier', (120, 120, 140)), ('scattered_bones', (200, 196, 176)),
             ('skeleton_remains', (200, 196, 176)), ('wisp_reed', (120, 200, 190)), ('silverbloom', (230, 230, 250)), ('dawn_ammunition_crates', (110, 84, 64)),
             ('dawn_rifle_rack', (110, 84, 64)), ('ashen_fur_bedroll', (130, 100, 76)), ('log_bench', (110, 84, 64)), ('hunter_brazier', (160, 120, 80)), ('ghostwood_log', (150, 150, 170)), ('ghostwood_planks', (160, 160, 180)),
             ('ghostwood_fence', (160, 160, 180)), ('elderwood_log', (80, 60, 50)), ('deep_moss', (70, 120, 100)), ('fungus_stalk', (210, 200, 190)), ('cap_pale', (120, 190, 230)),
             ('cap_dusk', (130, 100, 200)), ('silver_root', (160, 180, 190)), ('moon_crystal', (170, 140, 240)), ('mirror_silver_ore', (110, 120, 170)), ('spirit_quartz_ore', (200, 200, 240)),
             ('ghostwood_sapling', (150, 200, 190)), ('dawn_lantern', (240, 200, 120)), ('dawn_wares', (150, 120, 90)), ('dawn_desk', (110, 84, 64)), ('dawn_trunk', (110, 84, 64))]

DIRS = ['north', 'east', 'south', 'west']
PIECES = ['wolf_warren', 'spirit_spring', 'stone_hollow', 'hunter_camp', 'moon_shrine', 'hunter_mine', 'spirit_hollow']


def prop(name, facing='north', **extra):
    return st(n(name), facing=facing, **extra)


def disc(t, c, y, r, block):
    for x in range(t.sx):
        for z in range(t.sz):
            if math.hypot(x - c, z - c) <= r + .5:
                t.put(x, y, z, block(x, z) if callable(block) else block)


def lectern(t, x, y, z, facing, title, author, keys):
    """A lectern with a written book on it, made like every other book of the mod (tools/book_items.py, phase 7b): every page is a translation key, the item name is a
    translatable component and the byline is a lore line, so a Portuguese client reads a Portuguese title and byline (`author` is only the English source of the byline;
    tools/check_books.py reads the cave pieces too)."""
    import book_items as BI
    t.put(x, y, z, st('lectern', facing=facing))
    t.tiles[(x, y, z)] = Compound(id=String('minecraft:lectern'), Book=BI.stack(title, keys), Page=Int(0))


# ---------------------------------------------------------------- the words (English is the source, Brazilian Portuguese follows)
BOOKS = {
    'wolf_warren': ('The Warren Tally', 'Hild', [
        ("Warren tally, the third thaw.\n\nSix pups born in the dark. Hakon the smallest, Bran the loudest. We keep the nest on fur and peat. Stone is too cold for the weak.",
         "Contagem da toca, terceiro degelo.\n\nSeis filhotes nasceram no escuro. Hakon o menor, Bran o mais barulhento. Mantemos o ninho sobre pele e turfa. Pedra é fria demais para os fracos."),
        ("Rules of the warren.\n\nNo fire in the nest. Smoke finds the hunters faster than scent does. Bones stay where the pups can reach them. They cut their teeth on them.",
         "Regras da toca.\n\nNada de fogo no ninho. A fumaça leva os caçadores mais rápido que o cheiro. Os ossos ficam ao alcance dos filhotes. É neles que nascem os dentes."),
        ("The runes at the mouth of the tunnel are Ingrun's. They do not keep strangers out. They tell us who passed, and how many.",
         "As runas na boca do túnel são de Ingrun. Elas não afastam estranhos. Elas nos dizem quem passou, e quantos."),
        ("If you read this you are standing where the pups sleep. Walk softly. Take only what is left in the cache and leave the rest.",
         "Se você lê isto, está onde os filhotes dormem. Pise com cuidado. Leve só o que sobrou no esconderijo e deixe o resto."),
    ]),
    'spirit_spring': ("A Pilgrim's Note", 'unsigned', [
        ("The water here does not move and does not drink the light. It gives it back.\n\nI came down with one lantern and I will leave with two.",
         "A água aqui não se move e não bebe a luz. Ela a devolve.\n\nDesci com uma lanterna e vou embora com duas."),
        ("The old ones say the spring is a door that opens only inward. Look into it at the full moon and something looks back, patient, wearing your face.",
         "Os antigos dizem que a fonte é uma porta que só abre para dentro. Olhe nela na lua cheia e algo olha de volta, paciente, com o seu rosto."),
        ("I left a silverbloom at the stone, as is done. Do the same. The spring remembers who is polite.",
         "Deixei uma flor-de-prata na pedra, como se faz. Faça o mesmo. A fonte lembra quem teve educação."),
    ]),
    'stone_hollow': ('The Oath of the Hollow', 'the eldest', [
        ("Under the hill the stones keep the oath the pack swore before the Moot had a roof.\n\nWhoever speaks at the altar speaks for the whole pack. Whoever lies at it does not leave.",
         "Sob a colina as pedras guardam o juramento que a matilha fez antes de a Assembleia ter teto.\n\nQuem fala no altar fala por toda a matilha. Quem mente nele não sai."),
        ("The braziers are lit once a year, on the longest night, by the eldest. They are cold now. Someone has not come.",
         "Os braseiros são acesos uma vez por ano, na noite mais longa, pela mais velha. Estão frios. Alguém não veio."),
        ("The cache at the foot of the stone is for the one who comes to swear after us. Do not take it unless you mean to.",
         "O esconderijo ao pé da pedra é de quem vier jurar depois de nós. Não leve, a menos que pretenda jurar."),
    ]),
    'moon_shrine': ('The Moon Rite', 'the Keeper of Stones', [
        ("Eight stones, one pool, one door that is not a door.\n\nThe rite is older than the pack. The first of us came down here to see the moon without being seen by it.",
         "Oito pedras, um poço, uma porta que não é porta.\n\nO rito é mais antigo que a matilha. Os primeiros de nós desceram aqui para ver a lua sem serem vistos por ela."),
        ("When the light comes down the shaft the pool answers. Walk the ring against the sun and name the ones who did not come back. The water remembers them for you.",
         "Quando a luz desce pelo poço, a água responde. Caminhe pelo círculo contra o sol e diga o nome de quem não voltou. A água se lembra deles por você."),
        ("Do not drink. Do not drop anything bright into it. What the pool takes it keeps. Someone lost a purse here once. It is still down there, and so is the one who went after it.",
         "Não beba. Não jogue nada brilhante nela. O que a água toma, ela guarda. Alguém perdeu uma bolsa aqui. Ela ainda está lá embaixo, e quem foi buscá-la também."),
    ]),
    'hunter_mine': ("The Foreman's Ledger", 'Osric', [
        ("Shaft three, Silver Reach. Eleven hands, two ponies, one lamp to every four men. The silver runs in threads as thin as hair, but it runs pure. The pay is fair. Nobody asks what the wolves think of it.",
         "Poço três, Alcance de Prata. Onze braços, dois pôneis, uma lamparina para cada quatro homens. A prata corre em fios finos como cabelo, mas corre pura. O pagamento é justo. Ninguém pergunta o que os lobos pensam disso."),
        ("Day forty. The face rings hollow behind the third frame. We hear breathing in the stone. Brun says it is the roof settling. Brun is not a miner.",
         "Dia quarenta. A frente soa oca atrás do terceiro quadro. Ouvimos respiração na pedra. Brun diz que é o teto assentando. Brun não é mineiro."),
        ("Day forty-one. We propped the roof twice and the roof does not care. If you read this from the far side of the rubble, the lanterns are still lit, which means somebody is still down here.",
         "Dia quarenta e um. Escoramos o teto duas vezes e o teto não liga. Se você lê isto do outro lado do entulho, os lampiões ainda estão acesos, o que quer dizer que alguém ainda está aqui embaixo."),
        ("Take the ore if you can carry it. Leave the lamps. The wolves have been kind to us so far, and that is the thing I trust least.",
         "Leve o minério se puder carregar. Deixe as lamparinas. Os lobos têm sido gentis conosco até agora, e é nisso que menos confio."),
    ]),
    'spirit_hollow': ('The Hollow Keeper', 'unsigned', [
        ("A tree this size does not die. It goes inward. The bark closes over a room, and the room remembers who sat in it.",
         "Uma árvore deste tamanho não morre. Ela vai para dentro. A casca se fecha sobre uma sala, e a sala se lembra de quem sentou nela."),
        ("The spirits keep their lamps here. They do not need the light. They keep it because we do, and they have watched us long enough to be polite.",
         "Os espíritos mantêm suas lâmpadas aqui. Não precisam da luz. Mantêm porque nós precisamos, e nos observam há tempo suficiente para serem educados."),
        ("Sit under the heart-sapling and the silver will come to you in the dark. Take one root, no more. The tree counts.",
         "Sente-se sob a muda do coração e a prata virá até você no escuro. Leve uma raiz, não mais. A árvore conta."),
    ]),
    'hunter_camp': ("A Hunter's Journal", 'Anselm', [
        ("Third night under the hill. I followed pale lights down a shaft, thinking they were lanterns. They were not.",
         "Terceira noite sob a colina. Segui luzes pálidas por um poço, achando que eram lanternas. Não eram."),
        ("The wolves do not come near the camp. They watch from the dark and keep count. I have eleven silver rounds and I have stopped counting the eyes.",
         "Os lobos não chegam perto do acampamento. Observam do escuro e contam. Tenho onze balas de prata e parei de contar os olhos."),
        ("If I do not climb out, the cache is for whoever finds it. Burn the bedroll. Tell my sister the lights were beautiful.",
         "Se eu não conseguir subir, o esconderijo é de quem achar. Queimem o saco de dormir. Digam à minha irmã que as luzes eram lindas."),
    ]),
}


def key(piece, i):
    return f'noctis.cave.book.{piece}.{i}'


# the Portuguese title and the byline names of the seven books (the English ones are in BOOKS)
PT_TITLE = {'wolf_warren': 'A Contagem da Toca', 'spirit_spring': 'Bilhete de um Peregrino', 'stone_hollow': 'O Juramento da Cova', 'moon_shrine': 'O Rito da Lua',
            'hunter_mine': 'O Livro do Capataz', 'spirit_hollow': 'O Guardião da Gruta', 'hunter_camp': 'Diário de um Caçador'}
PT_AUTHOR = {'Hild': 'Hild', 'unsigned': None, 'the eldest': 'a anciã', 'the Keeper of Stones': 'a Guardiã das Pedras', 'Osric': 'Osric', 'Anselm': 'Anselm'}


def book(piece):
    title, author, pages = BOOKS[piece]
    return title, author, [key(piece, i + 1) for i in range(len(pages))]


def by_line(author, col):
    if author == 'unsigned':
        return ('Unsigned', 'Sem assinatura')[col]
    return ('By ' + author, 'Por ' + PT_AUTHOR[author])[col]


def write_lang():
    for col, loc in enumerate(('en_us', 'pt_br')):
        p = A / (loc + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        before = dict(d)
        for k in [k for k in d if re.match(r'noctis\.cave\.(?!book\.)[a-z_]+\.\d+$', k)]:      # the plain keys of the first version
            del d[k]
        for piece, (title, author, pages) in BOOKS.items():
            for i, pg in enumerate(pages):
                d[key(piece, i + 1)] = pg[col]
            d[f'noctis.cave.book.{piece}.title'] = (title, PT_TITLE[piece])[col]
            d[f'noctis.cave.book.{piece}.by'] = by_line(author, col)
        if d != before:
            p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + '\n', encoding='utf8')


# ---------------------------------------------------------------- the four pieces
def wolf_warren():
    t = S.T('cave/wolf_warren', 15, 6, 15, 1, 4301)
    r, c = t.r, 7
    disc(t, c, 0, 6, L('gloam_loam'))
    disc(t, c, 1, 6, lambda x, z: L('fur_block') if math.hypot(x - c, z - c) < 3.6 else L('gloam_peat'))
    for dx, dz, f in ((-2, -1, 'east'), (1, -2, 'south'), (2, 1, 'west'), (-1, 2, 'north')):
        t.put(c + dx, 2, c + dz, prop('frost_fur_pallet', f))
    for dx, dz in ((-5, 1), (-4, -3), (5, -2), (4, 4), (0, 5), (-3, 4)):                     # bones where the pups can reach them
        t.put(c + dx, 2, c + dz, prop('bone_pile', r.choice(DIRS)))
    for dx, dz in ((-4, 2), (3, -4), (4, 0), (-1, -5), (2, 4)):                              # gnawed ones
        t.put(c + dx, 2, c + dz, L(r.choice(['scattered_bones', 'scattered_bones', 'skeleton_remains'])))
    for dx, dz in ((-5, -1), (5, 2), (0, -5)):                                               # light: glowing mushrooms, no fire in a nest
        t.put(c + dx, 2, c + dz, L('frost_lamp_shroom'))
    for dx in (-2, 2):                                                                       # the runes that count who passes
        t.put(c + dx, 2, c + 5, prop('frost_rune_stone', 'south', lit='false'))
    for dx, dz in ((4, -4), (5, -4), (4, -5)):                                                # the cairn over the cache
        t.put(c + dx, 2, c + dz, L('cobbled_gloamstone'))
    t.chest(c + 3, 2, c - 4, 'dungeons/werewolf_den_common', 'west')
    t.put(c - 4, 2, c - 3, L('cobbled_gloamstone'))
    spawn(t, c - 4, 3, c - 3, 'wild_werewolf', count=2, nearby=3, rng=14)
    t.put(c + 5, 2, c + 3, L('cobbled_gloamstone'))                                           # the keeper's table
    lectern(t, c + 5, 3, c + 3, 'west', *book('wolf_warren'))
    return t


def spirit_spring():
    t = S.T('cave/spirit_spring', 15, 5, 15, 1, 4302)
    r, c = t.r, 7
    disc(t, c, 0, 6, L('polished_gloamstone'))
    disc(t, c, 1, 6, L('mirror_sand'))
    for x in range(15):
        for z in range(15):
            d = math.hypot(x - c, z - c)
            if d <= 3.2:
                t.put(x, 1, z, 'water')                                                    # the pool: stone under it (y 0) and a rim all round (y 1)
            elif d <= 4.3:
                t.put(x, 1, z, L('polished_gloamstone'))
    t.put(c, 1, c, L('polished_gloamstone'))                                                      # the islet and the monolith on it
    t.put(c, 2, c, prop('mirror_monolith', r.choice(DIRS)))
    for dx, dz in ((4, 0), (-4, 0), (0, 4), (0, -4)):                                         # four spirit lamps on the rim
        t.put(c + dx, 2, c + dz, L('spirit_lamp'))
    for dx, dz in ((3, 3), (-3, 3), (3, -3), (-3, -3)):                                        # flowers left on the rim, as is done
        t.put(c + dx, 2, c + dz, L('silverbloom'))
    for dx, dz in ((-5, -2), (-5, 2), (5, -3), (5, 3), (-2, -5), (2, -5), (3, 5), (-3, 5)):
        t.put(c + dx, 2, c + dz, L('wisp_reed'))
    t.chest(c - 5, 2, c, 'mirror_shrine', 'east')
    t.put(c, 2, c + 5, L('polished_gloamstone'))
    lectern(t, c, 3, c + 5, 'north', *book('spirit_spring'))
    return t


def stone_hollow():
    t = S.T('cave/stone_hollow', 15, 7, 15, 1, 4303)
    r, c = t.r, 7
    disc(t, c, 0, 6, L('gloamstone'))

    def floor(x, z):
        d = math.hypot(x - c, z - c)
        return L('polished_gloamstone') if d < 3.4 else L('pale_gravel') if d < 5.4 or r.random() < .5 else L('cobbled_gloamstone')
    disc(t, c, 1, 6, floor)
    for dx in range(-1, 2):                                                                    # the dais: three by three, one step up
        for dz in range(-1, 2):
            t.put(c + dx, 2, c + dz, L('polished_gloamstone'))
    t.put(c, 3, c, prop('moonhowl_oath_altar', r.choice(DIRS)))
    for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):                                        # the four braziers, cold
        t.put(c + dx, 3, c + dz, prop('moonhowl_brazier', 'north', lit='false'))
    for k, h in enumerate((4, 5, 4, 5)):                                                      # menhirs round the dais (the gate is on the north side)
        a = math.radians(45 + 90 * k)
        x, z = c + round(math.cos(a) * 5.4), c + round(math.sin(a) * 5.4)
        for y in range(2, 2 + h):
            t.put(x, y, z, L('polished_gloamstone') if y == 1 + h else L('cobbled_gloamstone'))
    for dx in (-2, 2):                                                                         # the trilithon: two uprights and a lintel
        for y in range(2, 6):
            t.put(c + dx, y, c - 6, L('cobbled_gloamstone'))
    for dx in range(-2, 3):
        t.put(c + dx, 6, c - 6, L('gloamstone_bricks'))
    for dx, dz in ((-6, 1), (6, -1), (-4, 4), (4, 4), (0, 6)):                                # moss and flowers in the gravel
        t.put(c + dx, 2, c + dz, L(r.choice(['mist_moss', 'mist_moss', 'silverbloom'])))
    for dx, dz in ((-4, -4), (4, -4)):                                                         # a lantern at the foot of two stones
        t.put(c + dx, 2, c + dz, L('spirit_lantern'))
    t.put(c + 5, 2, c + 2, L('cobbled_gloamstone'))
    lectern(t, c + 5, 3, c + 2, 'west', *book('stone_hollow'))
    t.chest(c - 5, 2, c + 2, 'moonhowl_den', 'east')
    return t


def hunter_camp():
    t = S.T('cave/hunter_camp', 13, 5, 13, 1, 4304)
    r, c = t.r, 6
    # only the trampled ground of the camp is laid (the cave floor is the cave's own beyond it, so the camp has no hard edge); CaveWorks.piece makes the footprint level
    disc(t, c, 0, 4.9, L('gloam_loam'))
    disc(t, c, 1, 4.9, lambda x, z: L('gloam_peat') if math.hypot(x - c, z - c) < 2.4 else L('gloam_loam'))
    t.put(c, 2, c, st('campfire', facing='north', lit='false', signal_fire='false', waterlogged='false'))
    for dx, dz, f in ((-2, 0, 'east'), (2, 0, 'west'), (0, 2, 'north')):                         # benches round the cold fire, each facing it
        t.put(c + dx, 2, c + dz, prop('log_bench', f))
    t.put(c - 4, 2, c + 2, prop('ashen_fur_bedroll', 'east'))
    t.put(c + 4, 2, c - 2, prop('dawn_ammunition_crates', 'west'))
    t.put(c + 4, 2, c + 1, prop('dawn_rifle_rack', 'west'))
    t.put(c + 3, 2, c + 3, L('skeleton_remains'))
    t.put(c - 3, 2, c - 3, L('scattered_bones'))
    t.chest(c - 4, 2, c - 1, 'hunters_last_stand', 'east')
    t.put(c - 1, 2, c - 4, st('barrel', facing='up'))                                           # the journal lies on a supply barrel
    lectern(t, c - 1, 3, c - 4, 'south', *book('hunter_camp'))
    t.put(c + 2, 2, c - 4, prop('hunter_brazier', 'south', lit='false'))
    return t


def moon_shrine():
    """The moonlit shrine cavern: a ring of eight menhirs with lintels round a still pool on a plinth of polished stone, an islet with a monolith, crystal at the feet of the stones, an offering table
    on the north side with the rite on a lectern and a chest. The place a shaft of light falls on, in a cave that has one."""
    t = S.T('cave/moon_shrine', 17, 9, 17, 1, 4305)
    r, c = t.r, 8
    disc(t, c, 0, 7.6, L('polished_gloamstone'))
    disc(t, c, 1, 7.6, lambda x, z: L('polished_gloamstone') if math.hypot(x - c, z - c) < 5 or (x + z) % 2 else L('pale_gravel'))
    for x in range(17):
        for z in range(17):
            d = math.hypot(x - c, z - c)
            if d <= 2.6:
                t.put(x, 1, z, 'water')                                                       # the pool, stone under it
            elif d <= 3.7:
                t.put(x, 1, z, L('mirror_sand') if r.random() < .5 else L('polished_gloamstone'))
    t.put(c, 1, c, L('polished_gloamstone'))                                                      # the islet and the monolith
    t.put(c, 2, c, prop('mirror_monolith', 'south'))
    stones = []
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        x, z = c + round(math.cos(a) * 6.3), c + round(math.sin(a) * 6.3)
        h = (5, 4, 6, 4, 5, 4, 6, 4)[k]
        stones.append((x, z, h))
        for y in range(2, 2 + h):
            t.put(x, y, z, L('polished_gloamstone') if y == 1 + h else L('cobbled_gloamstone'))
        dx = 1 if x < c else -1 if x > c else 0                                              # crystal at the foot, facing up, and one lantern on the stones' inner side
        dz = 1 if z < c else -1 if z > c else 0
        t.put(x + dx, 2, z, st(n('moon_crystal'), facing='up', waterlogged='false') if k % 2 == 0 else L('silverbloom'))
        if k % 2 == 1:
            t.put(x, 2 + h, z, L('spirit_lamp'))
    for k in (0, 2, 4, 6):                                                                    # lintels between four pairs of neighbours (the shared height is the lower one)
        (x1, z1, h1), (x2, z2, h2) = stones[k], stones[(k + 1) % 8]
        if abs(h1 - h2) <= 1:
            steps = max(abs(x2 - x1), abs(z2 - z1))
            for q in range(1, steps):
                t.put(x1 + round((x2 - x1) * q / steps), 1 + min(h1, h2) + 1, z1 + round((z2 - z1) * q / steps), L('gloamstone_bricks'))
    for dx, dz in ((-4, -4), (4, -4), (-4, 4), (4, 4), (0, 5), (0, -5)):                      # reeds and flowers on the plinth
        t.put(c + dx, 2, c + dz, L(r.choice(['wisp_reed', 'silverbloom', 'mist_moss'])))
    t.put(c, 2, c + 5, L('polished_gloamstone'))                                              # the offering table, the south side, facing the pool
    lectern(t, c, 3, c + 5, 'north', *book('moon_shrine'))
    t.chest(c + 2, 2, c + 5, 'mirror_shrine', 'north')
    t.chest(c - 2, 2, c + 5, 'moonhowl_den', 'north')
    return t


def hunter_mine():
    """What is left of a hunter's silver working that went too deep. A timber gate at the west, three timber frames (posts, a cap beam, a strut) and a fourth that has come down, a rubble heap
    across the tunnel, the silver face at the east with its ore showing, a tool store (crates, trunk), a table with the foreman's ledger, lanterns on the posts, and the foreman's own chest."""
    t = S.T('cave/hunter_mine', 17, 8, 17, 1, 4306)
    r, c = t.r, 8
    for x in range(17):                                                                         # the floor is a band along the tunnel, with the gate's feet on it
        for z in range(c - 6, c + 7):
            t.put(x, 0, z, L('gloam_loam'))
            t.put(x, 1, z, L('gloam_peat') if abs(z - c) <= 2 and r.random() < .5 else L('gloam_loam'))
    log = lambda ax: st(n('ghostwood_log'), axis=ax)
    # three timber frames across the tunnel (the tunnel runs east to west): posts at z 5 and 11, a cap beam over, a strut on one side
    for x in (3, 6, 9):
        for z in (c - 3, c + 3):
            for y in range(2, 6):
                t.put(x, y, z, log('y'))
        for z in range(c - 3, c + 4):
            t.put(x, 6, z, log('z'))
        t.put(x, 5, c - 2, st(n('ghostwood_stairs'), facing='south', half='top'))
        t.put(x, 5, c + 2, st(n('ghostwood_stairs'), facing='north', half='top'))
    for x in (3, 9):                                                                          # lanterns on the posts' inner side
        t.put(x, 2, c - 2, st(n('dawn_lantern'), facing='south'))
    # the frame that has come down: a cap beam on the floor, a post lying across it, planks, rubble over
    for z in range(c - 3, c + 4):
        t.put(12, 2, z, log('z'))
    for y in range(2, 5):
        t.put(12, y, c + 3, log('y'))
    t.put(12, 3, c - 2, L('ghostwood_planks'))
    t.put(11, 2, c, L('ghostwood_planks'))
    for x, z in ((12, c - 1), (12, c), (13, c - 1), (13, c), (13, c + 1), (11, c + 1), (11, c - 2), (14, c), (14, c - 1)):
        for y in range(2, 2 + r.choice((1, 2, 2, 3))):
            t.put(x, y, z, L(r.choice(['cobbled_gloamstone', 'cobbled_gloamstone', 'gloam_loam', 'gloamstone'])))
    # the face: a wall of rock with silver in it at the east end
    for z in range(c - 4, c + 5):
        for y in range(1, 7):
            t.put(15, y, z, L(r.choice(['gloamstone', 'gloamstone', 'cobbled_gloamstone'])))
    for z, y in ((c - 2, 2), (c - 1, 3), (c + 1, 2), (c + 2, 4), (c, 3), (c + 3, 3)):
        t.put(15, y, z, L(r.choice(['mirror_silver_ore', 'mirror_silver_ore', 'spirit_quartz_ore'])))
    # the tool store and the foreman's table by the gate
    t.put(1, 2, c + 3, prop('dawn_ammunition_crates', 'east'))
    t.put(1, 2, c + 2, prop('dawn_trunk', 'east'))
    t.put(1, 2, c - 3, prop('dawn_wares', 'east'))
    t.put(2, 2, c - 4, st('barrel', facing='up'))
    t.put(4, 2, c + 4, L('skeleton_remains'))
    t.put(5, 2, c - 4, L('scattered_bones'))
    for z in (c - 1, c + 1):                                                                    # a plank table with a bench each side
        t.put(5, 2, z, prop('log_bench', 'east'))
    t.put(5, 2, c, L('ghostwood_planks'))
    lectern(t, 5, 3, c, 'west', *book('hunter_mine'))
    t.chest(c - 6, 2, c + 4, 'hunters_last_stand', 'north')
    # the gate: two posts and a lintel at the west mouth
    for z in (c - 3, c + 3):
        for y in range(2, 6):
            t.put(0, y, z, log('y'))
    for z in range(c - 3, c + 4):
        t.put(0, 6, z, log('z'))
    t.put(0, 2, c - 2, st(n('dawn_lantern'), facing='east'))
    return t


def spirit_hollow():
    """A room inside a dead giant: a ring wall of elderwood logs two thick with two doorways and three slits, closed over in a dome of bark, silver roots hanging from its crown; inside, a floor of
    deep moss and glow caps, a still little pool with four lamps and the heart-sapling in the middle, a reading lectern and a cache. Nothing in it is a prop for its own sake: the lamps are the spirits'."""
    t = S.T('cave/spirit_hollow', 17, 12, 17, 1, 4307)
    r, c = t.r, 8
    ey = st(n('elderwood_log'), axis='y')
    disc(t, c, 0, 7.6, L('rooted_loam'))
    disc(t, c, 1, 7.6, lambda x, z: L('deep_moss') if math.hypot(x - c, z - c) < 6.2 else L('root_mat'))
    # the wall: radius 7.2 to 5.4, 8 high, then a dome in four layers
    for y in range(2, 11):
        outer = 7.2 if y <= 8 else 7.2 - (y - 8) * 1.7
        inner = 5.5 if y <= 8 else 5.5 - (y - 8) * 1.8
        for x in range(17):
            for z in range(17):
                d = math.hypot(x - c, z - c)
                if inner < d <= outer:
                    t.put(x, y, z, ey)
    for x in range(17):                                                                        # the crown: the top of the dome is closed
        for z in range(17):
            if math.hypot(x - c, z - c) <= 2.6:
                t.put(x, 11, z, ey)
    for dz in (-1, 1):                                                                          # two doorways (north and south), three high, two wide
        for y in range(2, 5):
            for w in (-1, 0):
                for k in range(5, 9):
                    t.put(c + w, y, c + dz * k, 'air')
    for ang in (45, 135, 225):                                                                  # three slits that let the lamps' light out
        a = math.radians(ang)
        for k in (6, 7):
            t.put(c + round(math.cos(a) * k), 5, c + round(math.sin(a) * k), 'air')
            t.put(c + round(math.cos(a) * k), 6, c + round(math.sin(a) * k), 'air')
    for x in range(17):                                                                        # silver roots hang from the dome and the lintels
        for z in range(17):
            d = math.hypot(x - c, z - c)
            if 2.7 < d < 5.3 and r.random() < .22:
                t.put(x, 10, z, L('silver_root'))
            elif d <= 2.6 and r.random() < .3:
                t.put(x, 10, z, L('silver_root'))
    # inside: the little pool, the sapling, four lamps, flowers and mushrooms
    for x in range(17):
        for z in range(17):
            d = math.hypot(x - c, z - c)
            if d <= 1.5:
                t.put(x, 1, z, 'water')
            elif d <= 2.5:
                t.put(x, 1, z, L('polished_gloamstone'))
    t.put(c, 1, c, L('deep_moss'))
    t.put(c, 2, c, L('ghostwood_sapling'))
    for dx, dz in ((3, 0), (-3, 0), (0, 3), (0, -3)):
        t.put(c + dx, 2, c + dz, L('spirit_lamp'))
    for dx, dz in ((2, 3), (-2, -3), (4, 2), (-4, -2), (3, -3), (-3, 3), (4, -1), (-4, 1)):
        t.put(c + dx, 2, c + dz, L(r.choice(['glow_caps', 'glow_caps', 'silverbloom', 'moon_fern'])))
    for dx, dz, k in ((-4, 3, 2), (4, -3, 3), (-4, -3, 2)):                                       # three small mushrooms by the wall
        for q in range(k):
            t.put(c + dx, 2 + q, c + dz, L('fungus_stalk'))
        for ax in (-1, 0, 1):
            for az in (-1, 0, 1):
                if abs(ax) + abs(az) < 2:
                    t.put(c + dx + ax, 2 + k, c + dz + az, L('cap_pale' if k == 2 else 'cap_dusk'))
    t.put(c - 4, 2, c - 1, L('polished_gloamstone'))                                           # the reading stone
    lectern(t, c - 4, 3, c - 1, 'east', *book('spirit_hollow'))
    t.chest(c + 4, 2, c + 1, 'mirror_shrine', 'west')
    return t


BUILDERS = [wolf_warren, spirit_spring, stone_hollow, hunter_camp, moon_shrine, hunter_mine, spirit_hollow]


def main(sheet=False):
    tiles = []
    for fn in BUILDERS:
        t = fn()
        size, count = t.save()
        for e in LS.validate(t)[:20]:
            print('  INVALID', t.id, e)
        real, t.id = t.id, t.id.replace('/', '_')          # the review writes scratch files named after the id
        tiles.append((t, S.review(t, (t.G + 2, t.G + 6))))
        t.id = real
        print(f'{t.id:20s} size={size} blocks={count}', flush=True)
    write_lang()
    if sheet:
        from PIL import Image
        imgs = [im.convert('RGB') for _, im in tiles]
        w, h = max(i.width for i in imgs), max(i.height for i in imgs)
        rows = (len(imgs) + 2) // 3
        out = Image.new('RGB', (w * 3, h * rows), (18, 16, 24))
        for k, im in enumerate(imgs):
            out.paste(im, ((k % 3) * w, (k // 3) * h))
        out.thumbnail((2400, 2400))
        p = ROOT / 'docs/gallery/limiar-cave-pieces.png'
        out.save(p)
        print('sheet', p, out.size)
    if S._unknown:
        print('unknown render colours:', sorted(S._unknown))


if __name__ == '__main__':
    main('--sheet' in sys.argv)
