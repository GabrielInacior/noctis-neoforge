"""Set pieces of the Limiar's caves (docs/LIMIAR.md, "Caves"): the wolf warren nest, the spirit spring, the stone hollow and the hunter's camp.

    python tools/limiar_cave_pieces.py            build the four templates (data/noctis/structure/cave/*.nbt) and write the books' words into en_us and pt_br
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
All the lore is in written books on lecterns (every page is a translation key, noctis.cave.<piece>.<n>), none on signs. Idempotent.
"""
import json
import math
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
             ('dawn_rifle_rack', (110, 84, 64)), ('ashen_fur_bedroll', (130, 100, 76)), ('log_bench', (110, 84, 64)), ('hunter_brazier', (160, 120, 80))]

DIRS = ['north', 'east', 'south', 'west']
PIECES = ['wolf_warren', 'spirit_spring', 'stone_hollow', 'hunter_camp']


def prop(name, facing='north', **extra):
    return st(n(name), facing=facing, **extra)


def disc(t, c, y, r, block):
    for x in range(t.sx):
        for z in range(t.sz):
            if math.hypot(x - c, z - c) <= r + .5:
                t.put(x, y, z, block(x, z) if callable(block) else block)


def lectern(t, x, y, z, facing, title, author, keys):
    """A lectern with a written book on it; every page is a translation key (the title and the author are plain strings, a vanilla limit)."""
    t.put(x, y, z, st('lectern', facing=facing))
    pages = List[Compound]([Compound(raw=Compound(translate=String(k))) for k in keys])
    book = Compound(id=String('minecraft:written_book'), count=Int(1), components=Compound(**{
        'minecraft:written_book_content': Compound(title=Compound(raw=String(title)), author=String(author), pages=pages)}))
    t.tiles[(x, y, z)] = Compound(id=String('minecraft:lectern'), Book=book, Page=Int(0))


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
    return f'noctis.cave.{piece}.{i}'


def book(piece):
    title, author, pages = BOOKS[piece]
    return title, author, [key(piece, i + 1) for i in range(len(pages))]


def write_lang():
    for col, loc in enumerate(('en_us', 'pt_br')):
        p = A / (loc + '.json')
        d = json.loads(p.read_text(encoding='utf8'))
        before = dict(d)
        for piece, (_, _, pages) in BOOKS.items():
            for i, pg in enumerate(pages):
                d[key(piece, i + 1)] = pg[col]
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


BUILDERS = [wolf_warren, spirit_spring, stone_hollow, hunter_camp]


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
        out = Image.new('RGB', (w * 2, h * 2), (18, 16, 24))
        for k, im in enumerate(imgs):
            out.paste(im, ((k % 2) * w, (k // 2) * h))
        out.thumbnail((2400, 2400))
        p = ROOT / 'docs/gallery/limiar-cave-pieces.png'
        out.save(p)
        print('sheet', p, out.size)
    if S._unknown:
        print('unknown render colours:', sorted(S._unknown))


if __name__ == '__main__':
    main('--sheet' in sys.argv)
