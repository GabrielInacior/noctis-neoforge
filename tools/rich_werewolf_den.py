"""The Moonfang Den (werewolf_den): a warren of five caverns under a rock outcrop, furnished cave by cave.

Identity: bone, fur, antler and tuff; everything the pack owns is something it hunted, cured or carried home. Nothing is straight and nothing is for show
except the Taken, the wall of what hunters left behind. The lore is Hrodulf's pack in the years before the longhouse (docs/LORE.md: he started three wars,
each just; the cairn he could lift in one hand was Liv's, four months old). The five caverns the generator carves are kept; this profile gives each a
job, a ring or a set piece, a carved sign in the pack's own voice, a book on a stump lectern, a themed chest, and light.

  moot      the gate cavern: the Moot, a ring of log benches round the fire, howl stones, the speaking post, trophy walls, an antler chandelier
  whelping  the pups' den: tents, pallets, bone toys, and Liv's cairn in the far corner
  larder    the hanging room: drying racks, smokers, hooks, pelts, barrels, the stew
  pool      the moon pool: rune stones, braziers, offerings and a watcher's book
  hoard     the Taken: racks of hunters' weapons and armour, the heap, the chests

The caverns are blobs, not rooms: every recipe works on the walkable floor cells of the ellipse (dungeon_caves.Cave) and places by rings, cells against the
cave wall and nests, never on a rectangle. Everything is seeded; every prop stands on cave floor with two free cells over it.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rooms as R  # noqa: E402
from dungeon_lore import Lore  # noqa: E402
from castle_loot import item, pool  # noqa: E402

SID = 'werewolf_den'
STYLE = 'frost'

LORE = Lore(SID, {
    'gate': (['Past this stone', 'the pack hears', 'you.'], ['Depois desta pedra', 'a matilha ouve', 'você.']),
    'moot': (['The Moot', 'Speak once.', 'Bite never.'], ['A Assembleia', 'Fale uma vez.', 'Morda nunca.']),
    'stick': (['Whoever holds', 'the stick', 'holds the floor.'], ['Quem segura', 'o bastão', 'tem a palavra.']),
    'friday': (['Insult him on', 'Monday. He is', 'kind on Friday.'], ['Insulte-o na', 'segunda. Ele é', 'gentil na sexta.']),
    'whelp': (['Pups sleep.', 'Mind the', 'teeth.'], ['Filhotes dormem.', 'Cuidado com', 'os dentes.']),
    'liv': (['Liv.', 'Four months.'], ['Aqui jaz Liv.', 'Quatro meses.']),
    'larder': (['Larder', 'Take what you', 'can carry.'], ['Despensa', 'Leve o que', 'puder carregar.']),
    'hung': (['Hung nine days.', 'Not before.'], ['Pendurado nove dias.', 'Nem antes.']),
    'pool': (['Moon Pool', 'Look, do not', 'drink.'], ['Poço da Lua', 'Olhe, não', 'beba.']),
    'taken': (['The Taken', 'Hunters came.', 'These stayed.'], ['Os Tomados', 'Caçadores vieram.', 'Estes ficaram.']),
    'silver': (['Silver in the', 'den? Leave it', 'at the stone.'], ['Prata na toca?', 'Deixe na', 'pedra.']),
    'tally': (['Winter tally:', 'eleven deer,', 'three hunters.'], ['Contagem do inverno:', 'onze cervos,', 'três caçadores.']),
    'bones': (['Clean bones', 'mean a clean', 'hunt.'], ['Ossos limpos', 'são caça', 'limpa.']),
    'stew': (['Stew is for', 'those who', 'came back.'], ['O ensopado é', 'de quem', 'voltou.']),
    'pelts': (['Pelts: cured,', 'counted, not', 'for sale.'], ['Peles: curtidas,', 'contadas, não', 'à venda.']),
    'law': (['One at a time.', 'Never the', 'young.'], ['Um de cada vez.', 'Nunca os', 'jovens.']),
    'throne': (['Hrodulf', 'listens on', 'Fridays.'], ['Hrodulf', 'escuta às', 'sextas.']),
    'tunnel': (['Mind your', 'head.', 'Mind your', 'tail.'], ['Cuidado com a', 'cabeça.', 'Cuidado com a', 'cauda.']),
}, {
    'moot_law': ("The Law of the Moot", 'Hrodulf', [
        ('One wolf holds the stick and speaks. The rest listen with their ears, not their teeth. If you must disagree, do it on a Monday, so we have the week to forget.',
         'Um lobo segura o bastão e fala. Os outros escutam com as orelhas, não com os dentes. Se precisar discordar, faça-o na segunda, para termos a semana inteira para esquecer.'),
        ('Three times the Moot ended in blood. Three times the blood was just. I do not say this to be proud. I say it so the fourth Moot is shorter.',
         'Três vezes a Assembleia terminou em sangue. Três vezes o sangue foi justo. Não digo isso com orgulho. Digo para que a quarta Assembleia seja mais curta.'),
    ]),
    'lifting_song': ("The Lifting Song", 'Unsigned', [
        ('We lift what is ours. A stone, a cub, a grudge. Count to three, bend the knee, and do not look at the one who cannot be lifted.',
         'Erguemos o que é nosso. Uma pedra, um filhote, um rancor. Conte até três, dobre o joelho, e não olhe para aquele que não se ergue.'),
        ('The small cairn by the wall is not for visitors. Whoever leaves a flower there does not need to say why.',
         'O pequeno monte de pedras junto à parede não é para visitantes. Quem deixa uma flor ali não precisa dizer por quê.'),
    ]),
    'hanging_book': ("The Hanging Book", 'Ingrun the Skald', [
        ('Deer, nine. Boar, two. A cow that was not ours and a farmer who asked politely afterwards. We paid him in hides. He said we were the first wolves who had ever paid.',
         'Cervos, nove. Javalis, dois. Uma vaca que não era nossa e um fazendeiro que perguntou com educação depois. Pagamos em peles. Ele disse que fomos os primeiros lobos a pagar.'),
    ]),
    'pool_watch': ("What the Pool Shows", 'Oona Who Answers', [
        ('Look at the water for as long as the moon allows. It will show you the one who is not here. Do not answer her. She will ask whether you are sure you want to leave.',
         'Olhe a água pelo tempo que a lua permitir. Ela mostrará quem não está aqui. Não responda. Ela perguntará se você tem certeza de que quer ir embora.'),
    ]),
    'the_taken': ("The Taken", 'Old Marit', [
        ('A hunter dies with his weapon in his hand and we hang it here, so his family will know he did not drop it. That is the whole of our cruelty. The rest is hunger.',
         'Um caçador morre com a arma na mão e nós a penduramos aqui, para a família saber que ele não a largou. Essa é toda a nossa crueldade. O resto é fome.'),
        ('One rack is empty. It is for the hunter who comes to take them back. We keep it clean.',
         'Um suporte está vazio. É para o caçador que vier buscá-las. Mantemos limpo.'),
    ]),
}, {}, notes={'war': ['bones', 'law', 'silver'], 'service': ['pelts', 'stew', 'tally'], 'crypt': ['bones', 'tally', 'silver'], 'holy': ['tunnel', 'law'], 'living': ['law', 'stick']})

# the pack's small notices, staked by the rim of each cavern (one theme per cavern: moot, pups, larder, pool, taken)
NOTES = {
    'moot': {
        'm_vote': (['A vote is a', 'howl. Count', 'the howls.'], ['Voto é um', 'uivo. Conte', 'os uivos.']),
        'm_old': (['Old Marit', 'speaks first.', 'Always.'], ['A velha Marit', 'fala primeiro.', 'Sempre.']),
        'm_grudge': (['Grudges go', 'in the fire,', 'not in the pack.'], ['Rancor vai', 'ao fogo, não', 'à matilha.']),
        'm_chair': (['The stump is', 'not a throne.', 'Sit on it.'], ['O toco não é', 'trono.', 'Sente-se.']),
        'm_names': (['Say your name.', 'Say who', 'taught you.'], ['Diga seu nome.', 'Diga quem', 'te ensinou.']),
        'm_wars': (['Three wars.', 'Three times', 'right.'], ['Três guerras.', 'Três vezes', 'com razão.']),
        'm_bench': (['Benches are', 'for elders.', 'Pups stand.'], ['Bancos são', 'dos anciãos.', 'Filhotes de pé.']),
        'm_howl': (['Two howls:', 'danger. Three:', 'come home.'], ['Dois uivos:', 'perigo. Três:', 'volte para casa.']),
        'm_blood': (['Blood stays', 'outside the', 'ring.'], ['Sangue fica', 'fora do', 'círculo.']),
        'm_ash': (['Burn what you', 'cannot carry.'], ['Queime o que', 'não puder levar.']),
    },
    'whelping': {
        'w_milk': (['Mothers eat', 'first.'], ['As mães', 'comem primeiro.']),
        'w_count': (['Pups counted:', 'nine. Keep it', 'nine.'], ['Filhotes: nove.', 'Mantenha', 'nove.']),
        'w_teeth': (['Teeth come in', 'at the third', 'moon.'], ['Os dentes nascem', 'na terceira', 'lua.']),
        'w_warm': (['Fur is warm.', 'Do not take', 'it.'], ['Pele é quente.', 'Não leve', 'embora.']),
        'w_sleep': (['Let them', 'sleep. They', 'will wake.'], ['Deixe dormir.', 'Eles', 'vão acordar.']),
        'w_bones': (['Bones for', 'chewing, not', 'for trophies.'], ['Ossos para', 'roer, não para', 'troféu.']),
        'w_story': (['A story each', 'night. The', 'same one.'], ['Uma história', 'por noite. A', 'mesma.']),
        'w_walk': (['First walk:', 'beside', 'an adult.'], ['Primeiro passeio:', 'ao lado de', 'um adulto.']),
        'w_name': (['Names are', 'given at the', 'first howl.'], ['Nomes se dão', 'no primeiro', 'uivo.']),
        'w_cold': (['Winter pups', 'sleep in the', 'middle.'], ['Filhotes de inverno', 'dormem no', 'meio.']),
    },
    'larder': {
        'l_nine': (['Hang nine days.', 'Then eat.'], ['Pendure nove dias.', 'Depois coma.']),
        'l_smoke': (['Smoke low.', 'Smoke long.'], ['Fumaça baixa.', 'Fumaça longa.']),
        'l_salt': (['Salt the hide', 'before the', 'frost.'], ['Salgue o couro', 'antes da', 'geada.']),
        'l_rats': (['Rats get a', 'tenth, no', 'more.'], ['Ratos levam', 'um décimo, não', 'mais.']),
        'l_share': (['Take only what', 'the pack can', 'eat by moon.'], ['Leve só o que', 'a matilha come', 'até a lua.']),
        'l_boar': (['Boar: left', 'rack. Deer:', 'right.'], ['Javali: rack', 'esquerdo. Cervo:', 'direito.']),
        'l_pelts': (['Pelts counted', 'on the first', 'frost.'], ['Peles contadas', 'na primeira', 'geada.']),
        'l_wash': (['Wash blood', 'off the hooks.'], ['Lave o sangue', 'dos ganchos.']),
        'l_ask': (['Ask Ingrun', 'before the', 'good cuts.'], ['Pergunte a Ingrun', 'antes dos', 'bons cortes.']),
        'l_cold': (['The back wall', 'stays cold.', 'Do not light it.'], ['O fundo fica', 'frio. Não', 'acenda.']),
    },
    'pool': {
        'p_look': (['Look. Do not', 'touch the', 'water.'], ['Olhe. Não', 'toque na', 'água.']),
        'p_oona': (['Oona listens.', 'She answers', 'late.'], ['Oona escuta.', 'Ela responde', 'tarde.']),
        'p_moon': (['Full moon:', 'the pool', 'is clearest.'], ['Lua cheia:', 'o poço está', 'mais claro.']),
        'p_leave': (['Leave a bone', 'for the one', 'you lost.'], ['Deixe um osso', 'por quem', 'você perdeu.']),
        'p_rune': (['Runes are not', 'for reading', 'aloud.'], ['Runas não são', 'para ler em', 'voz alta.']),
        'p_still': (['Stand still', 'until the', 'ripples stop.'], ['Fique parado', 'até as ondas', 'pararem.']),
        'p_silver': (['Silver sinks', 'here. Do not', 'ask why.'], ['Prata afunda', 'aqui. Não', 'pergunte por quê.']),
        'p_dream': (['What you see', 'here, you', 'keep.'], ['O que você vê', 'aqui, você', 'guarda.']),
        'p_cold': (['The water is', 'colder than it', 'looks.'], ['A água é mais', 'fria do que', 'parece.']),
        'p_wait': (['She will ask', 'if you are', 'sure.'], ['Ela vai', 'perguntar se', 'você tem certeza.']),
    },
    'hoard': {
        't_marit': (['Old Marit', 'hung these', 'herself.'], ['A velha Marit', 'pendurou isto', 'ela mesma.']),
        't_iron': (['Iron is not', 'ours. Do not', 'wear it.'], ['Ferro não é', 'nosso. Não', 'vista.']),
        't_empty': (['One rack is', 'empty. Leave', 'it.'], ['Um suporte', 'está vazio.', 'Deixe.']),
        't_names': (['Each had a', 'name. Ask', 'the archive.'], ['Cada um tinha', 'nome. Pergunte', 'ao arquivo.']),
        't_clean': (['Keep them', 'clean. Their', 'kin may come.'], ['Mantenha limpos.', 'A família', 'pode vir.']),
        't_boots': (['Boots at the', 'bottom rack.'], ['Botas no', 'suporte baixo.']),
        't_wolf': (['The pack took', 'back what was', 'taken first.'], ['A matilha tomou', 'de volta o que', 'foi tomado antes.']),
        't_pay': (['No hunter paid', 'with his life', 'twice.'], ['Nenhum caçador', 'pagou com a', 'vida duas vezes.']),
        't_lead': (['Lead balls,', 'sorted by', 'size.'], ['Balas de chumbo,', 'por', 'tamanho.']),
        't_lock': (['The big chests', 'were never', 'locked.'], ['Os baús grandes', 'nunca foram', 'trancados.']),
    },
}
for _theme, _d in NOTES.items():
    LORE.signs.update(_d)
    LORE.notes[_theme] = list(_d)

LANTERN_GAP = 5

LOOT = {
    'moot': [pool([item('minecraft:gold_nugget', 8, 3, 9), item('minecraft:emerald', 6, 1, 3), item('minecraft:amethyst_shard', 8, 2, 5), item('minecraft:name_tag', 4), item('minecraft:bone', 8, 2, 6),
                   item('noctis:moon_dust', 6, 1, 4), item('minecraft:lead', 5, 1, 3), item('minecraft:book', 5)], 3, 5)],
    'pups': [pool([item('minecraft:leather', 10, 2, 6), item('minecraft:white_wool', 8, 2, 6), item('minecraft:bone', 10, 2, 8), item('minecraft:cooked_porkchop', 8, 2, 5),
                   item('minecraft:string', 6, 2, 5), item('minecraft:rabbit_hide', 6, 1, 4), item('noctis:beast_pelt', 6, 1, 3)], 2, 4)],
    'larder': [pool([item('minecraft:cooked_beef', 10, 3, 8), item('minecraft:cooked_mutton', 10, 3, 8), item('minecraft:cooked_porkchop', 8, 2, 6), item('minecraft:bread', 6, 2, 4),
                     item('noctis:beast_pelt', 5, 1, 3), item('minecraft:sweet_berries', 6, 3, 8), item('minecraft:leather', 6, 2, 5), item('minecraft:bone', 6, 2, 5), item('noctis:wolfsbane', 3, 1, 2)], 3, 5)],
    'pool': [pool([item('minecraft:amethyst_shard', 10, 2, 7), item('noctis:moon_dust', 10, 2, 6), item('minecraft:glow_ink_sac', 5, 1, 3), item('minecraft:ender_pearl', 2), item('minecraft:prismarine_shard', 4, 1, 3),
                   item('minecraft:experience_bottle', 5, 1, 2), item('minecraft:spyglass', 2), item('noctis:wolfsbane', 4, 1, 3)], 3, 5)],
    'taken': [pool([item('minecraft:iron_sword', 6), item('minecraft:crossbow', 6), item('minecraft:arrow', 10, 8, 24), item('minecraft:chainmail_chestplate', 4), item('minecraft:chainmail_boots', 5),
                    item('minecraft:iron_axe', 4), item('noctis:silver_shot', 8, 2, 8), item('noctis:sharpened_stake', 6, 2, 6), item('minecraft:shield', 4), item('minecraft:iron_chestplate', 3)], 3, 5)],
}

CAVE_NAMES = ['moot', 'whelping', 'larder', 'pool', 'hoard']


def T(n):
    return 'rich/werewolf_den/' + n


# ------------------------------------------------------------------ helpers on a dungeon_caves.Cave
def facing_to(x, z, tx, tz):
    dx, dz = tx - x, tz - z
    if abs(dx) >= abs(dz):
        return 'east' if dx > 0 else 'west'
    return 'south' if dz > 0 else 'north'


def ring(c, name, n, r, phase=0.0, face_in=True, squash=1.0):
    """n copies of a Noctis prop on a ring of radius r (in cells; z scaled by `squash`) round the cavern centre, facing the centre."""
    placed = 0
    for k in range(n):
        a = phase + k / n * math.tau
        x, z = round(c.cx + math.cos(a) * r), round(c.cz + math.sin(a) * r * squash)
        if not c.free(x, z, 1):
            x, z = c.near(x, z, rad=1)
            if not c.free(x, z, 1):
                continue
        f = facing_to(x, z, c.cx, c.cz) if face_in else c.r.choice(['north', 'east', 'south', 'west'])
        if c.prop(name, x, z, f):
            placed += 1
    return placed


ROT = {'south': 0, 'west': 4, 'north': 8, 'east': 12}


def sign(kit, c, sid, lore, where=None, wood='spruce'):
    """A pack notice: a standing sign staked in the floor of a rim cell nearest `where`, turned to the middle of the cavern. (The walls of a blob lean out
    over the floor, widest above it, so nothing can hang at reading height; the pack stakes its notices.)"""
    where = where or (c.cx, c.cz)
    for x, z in sorted((q for q in c.cells if c.u(*q) > .55), key=lambda q: abs(q[0] - where[0]) + abs(q[1] - where[1])):
        if c.free(x, z, 2) and kit.post_sign(x, c.fy + 1, z, ROT[facing_to(x, z, c.cx, c.cz)], lore.sign_keys(sid), wood):
            c.taken.add((x, z))
            return True
    return False


def rim(c, name, n, min_gap=3, area=None, lo=.62):
    """Up to n props on the outer floor cells of the cavern (u from lo to 1), turned to face the middle, at least min_gap apart."""
    placed = []
    cells = [q for q in c.cells if c.u(*q) >= lo]
    c.r.shuffle(cells)
    for x, z in sorted(cells, key=lambda q: -c.u(*q) + c.r.random() * .25):
        if len(placed) >= n:
            break
        if area and not area(x, z):
            continue
        if any(abs(x - a) + abs(z - b) < min_gap for a, b in placed):
            continue
        if c.prop(name, x, z, facing_to(x, z, c.cx, c.cz)):
            placed.append((x, z))
    return placed


def lectern(kit, c, title, author, bid, lore, where):
    """A lectern on the floor cell nearest `where` that has a free front, facing the cavern centre."""
    for x, z in sorted(c.cells, key=lambda q: abs(q[0] - where[0]) + abs(q[1] - where[1])):
        if c.free(x, z, 1) and kit.lectern(x, c.fy + 1, z, facing_to(x, z, c.cx, c.cz), title, author, lore.book_keys(bid)):
            c.taken.add((x, z))
            return True
    return False


def post(c, x, z, soul=True):
    """A lamp post of cave stone: a wall block with a lantern on it."""
    x, z = c.near(x, z, h=2, rad=3)
    if c.free(x, z, 2):
        return c.put(x, z, 'cobbled_deepslate_wall', upper=('soul_lantern' if soul else 'lantern') + '|hanging=false')
    return False


def hang_over(c, x, z, kit_prop, chain=3):
    """A prop hung on iron chains from the cavern roof above (x, z) (an antler chandelier)."""
    t = c.t
    top = None
    for k in range(4, 16):
        if R_full(t.at(x, c.fy + k, z)):
            top = c.fy + k
            break
    if top is None or top - c.fy < chain + 3:
        return False
    if not all(c_isair(t.at(x, yy, z)) for yy in range(top - chain - 1, top)):
        return False
    for yy in range(top - 1, top - 1 - chain, -1):
        t.put(x, yy, z, 'iron_chain|axis=y')
    t.put(x, top - 1 - chain, z, kit_prop)
    return True


def R_full(k):
    import rooms as R
    return R.is_wall(k)


def c_isair(k):
    import rooms as R
    return R.isair(k)


def rch(c, table, near, barrel=False):
    """A themed chest on the free cell nearest `near`, turned to the middle of the cavern, with a free cell in front of it."""
    cells = sorted((q for q in c.cells if c.u(*q) > .45), key=lambda q: abs(q[0] - near[0]) + abs(q[1] - near[1]))
    for x, z in cells:
        if not c.free(x, z):
            continue
        f = facing_to(x, z, c.cx, c.cz)
        dx, dz = R.DIRS[f]
        if not c.ok(x + dx, z + dz) or (x + dx, z + dz) in c.taken:
            continue
        c.taken.add((x, z))
        c.t.chest(x, c.fy + 1, z, T(table), f, barrel=barrel)
        c.t.stats['chests'] += 1
        return True
    return False


def smoker(c, x, z, f):
    x, z = c.near(x, z, rad=2)
    return c.put(x, z, f'smoker|facing={f},lit=false')


# ------------------------------------------------------------------ the five caverns
def placards(kit, c, lore, theme, n):
    """Pack notices: standing signs on rim cells of the cavern, at least 4 cells apart (tools/dungeon_rich.floor_notes without a Zone)."""
    ids = list(lore.notes[theme])
    c.r.shuffle(ids)
    placed = []
    cells = [q for q in c.cells if c.u(*q) > .5]
    c.r.shuffle(cells)
    for x, z in cells:
        if len(placed) >= min(n, len(ids)):
            break
        if any(abs(x - a) + abs(z - b) < 4 for a, b in placed) or not c.free(x, z, 2):
            continue
        if kit.post_sign(x, c.fy + 1, z, ROT[facing_to(x, z, c.cx, c.cz)], lore.sign_keys(ids[len(placed)]), 'spruce'):
            c.taken.add((x, z))
            placed.append((x, z))
    return len(placed)


def moot(kit, c, lore):
    cx, cz, rx, rz = c.cx, c.cz, c.rx, c.rz
    ring(c, 'log_bench', 12, rx * .50, .2, squash=rz / rx)
    ring(c, 'howl_stone', 6, rx * .80, .5, squash=rz / rx)
    ring(c, 'hide_drum', 4, rx * .33, .8, squash=rz / rx)
    ring(c, 'moonfire_brazier', 6, rx * .70, .1, squash=rz / rx)
    rim(c, 'frost_totem_pole', 1, min_gap=2, area=lambda x, z: z < cz - 3)       # the speaking post
    rim(c, 'wolf_skull_trophy', 8, min_gap=2)
    rim(c, 'ashen_pelt_rack', 3, min_gap=3)
    rim(c, 'frost_pelt_rack', 2, min_gap=3)
    rim(c, 'moonhowl_banner', 4, min_gap=3)
    rim(c, 'werewolf_head_pike', 2, min_gap=4)
    for name in ('bone_pile', 'ribcage', 'skull_pile', 'bone_pile', 'ribcage'):
        rim(c, name, 1, min_gap=2)
    for dx, dz in ((0, -2), (0, 2), (-2, 0), (2, 0)):
        c.prop('fur_rug', *c.near(cx + dx, cz + dz, rad=1), 'north')
    hang_over(c, *c.near(cx, cz - 1, rad=2), 'noctis:antler_chandelier|facing=north', chain=3)
    hang_over(c, *c.near(cx + 6, cz + 3, rad=2), 'noctis:antler_chandelier|facing=north', chain=3)
    sign(kit, c, 'moot', lore, (cx, cz - rz))
    sign(kit, c, 'gate', lore, (cx, cz + rz))
    sign(kit, c, 'stick', lore, (cx - rx, cz))
    sign(kit, c, 'throne', lore, (cx + rx, cz))
    lectern(kit, c, 'The Law of the Moot', 'Hrodulf', 'moot_law', lore, (cx, cz - rz + 2))
    rch(c, 'moot', (cx + rx, cz - rz // 2))
    for x, z in c.ring(.3, .85, 5)[:10]:
        post(c, x, z)


def whelping(kit, c, lore):
    cx, cz, rx, rz = c.cx, c.cz, c.rx, c.rz
    ring(c, 'frost_hide_tent', 3, rx * .55, 1.0, squash=rz / rx)
    ring(c, 'ashen_fur_bedroll', 5, rx * .42, .4, squash=rz / rx)
    ring(c, 'bone_pile', 7, rx * .66, .9, face_in=False, squash=rz / rx)
    ring(c, 'fur_rug', 8, rx * .30, .2, face_in=False, squash=rz / rx)
    ring(c, 'moonfire_brazier', 4, rx * .72, 1.4, squash=rz / rx)
    rim(c, 'frost_pelt_rack', 3, min_gap=4)
    rim(c, 'hide_drum', 2, min_gap=4)
    rim(c, 'frost_drying_rack', 2, min_gap=4)
    # Liv's cairn: a small heap of river stone in the corner furthest from the way in, a candle, one flower, a stump lectern with the song
    x, z = c.near(cx - rx // 2, cz + rz // 2, rad=4)
    t = c.t
    if c.free(x, z, 3):
        t.put(x, c.fy + 1, z, 'mossy_cobblestone')
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if c.free(x + dx, z + dz, 1):
                t.put(x + dx, c.fy + 1, z + dz, 'cobblestone_slab|type=bottom')
                c.taken.add((x + dx, z + dz))
        t.put(x, c.fy + 2, z, 'cobblestone_slab|type=bottom')
        t.put(x, c.fy + 3, z, 'candle|candles=1,lit=true')
        c.taken.add((x, z))
        sign(kit, c, 'liv', lore, (x, z), 'spruce')
        lectern(kit, c, 'The Lifting Song', 'Unsigned', 'lifting_song', lore, (x + 2, z))
        for dx, dz in ((2, 1), (-2, 1), (1, -2)):
            if c.free(x + dx, z + dz, 1):
                t.put(x + dx, c.fy + 1, z + dz, 'potted_poppy' if (dx + dz) % 2 else 'potted_cornflower')
                c.taken.add((x + dx, z + dz))
    sign(kit, c, 'whelp', lore, (cx, cz - rz))
    sign(kit, c, 'bones', lore, (cx + rx, cz))
    rch(c, 'pups', (cx + rx // 2, cz - rz // 2))
    for x, z in c.ring(.3, .85, 6)[:8]:
        post(c, x, z)


def larder(kit, c, lore):
    cx, cz, rx, rz = c.cx, c.cz, c.rx, c.rz
    rim(c, 'frost_drying_rack', 8, min_gap=2)
    rim(c, 'frost_pelt_rack', 4, min_gap=3)
    rim(c, 'ashen_pelt_rack', 2, min_gap=3)
    rim(c, 'street_barrel_stack', 5, min_gap=2)
    rim(c, 'street_crate_stack', 4, min_gap=2)
    rim(c, 'street_sack_pile', 4, min_gap=2)
    for k, (dx, dz, f) in enumerate(((-4, 2, 'south'), (-2, 2, 'south'), (0, 2, 'south'))):
        smoker(c, cx + dx, cz + dz - 4, f)
    # a row of hooks over the butchering block, hung on chains from the roof
    n = 0
    for k in range(-3, 4):
        x, z = c.near(cx + k * 2, cz + 4, rad=1)
        if hang_over(c, x, z, 'noctis:meat_hook|facing=north', chain=2):
            n += 1
    ring(c, 'bone_pile', 5, rx * .7, .3, face_in=False, squash=rz / rx)
    ring(c, 'hide_drum', 2, rx * .45, 2.0, squash=rz / rx)
    ring(c, 'moonfire_brazier', 4, rx * .72, .8, squash=rz / rx)
    for x, z in c.ring(.3, .9, 9)[:6]:
        c.put(x, z, 'hay_block|axis=y')
    sign(kit, c, 'larder', lore, (cx, cz + rz))
    sign(kit, c, 'hung', lore, (cx, cz + 4))
    sign(kit, c, 'pelts', lore, (cx - rx, cz))
    sign(kit, c, 'stew', lore, (cx + 2, cz - 3))
    lectern(kit, c, 'The Hanging Book', 'Ingrun the Skald', 'hanging_book', lore, (cx - 4, cz - rz + 3))
    rch(c, 'larder', (cx - rx // 2, cz - rz // 2), barrel=True)
    rch(c, 'larder', (cx + rx // 2, cz - rz // 2), barrel=True)
    for x, z in c.ring(.3, .85, 6)[:8]:
        post(c, x, z)


def moon_pool(kit, c, lore):
    cx, cz, rx, rz = c.cx, c.cz, c.rx, c.rz
    ring(c, 'frost_rune_stone', 8, rx * .78, .3, squash=rz / rx)
    ring(c, 'moonfire_brazier', 6, rx * .60, .0, squash=rz / rx)
    ring(c, 'howl_stone', 3, rx * .88, 1.0, squash=rz / rx)
    ring(c, 'skull_candles', 5, rx * .50, .5, face_in=False, squash=rz / rx)
    ring(c, 'frost_wolf_statue', 2, rx * .85, 2.0, squash=rz / rx)
    rim(c, 'moonhowl_banner', 4, min_gap=3)
    rim(c, 'crypt_urn', 3, min_gap=3)
    for x, z in c.ring(.55, .9, 4)[:12]:
        c.put(x, z, 'candle|candles=%d,lit=true' % c.r.randint(1, 4))
    for x, z in c.ring(.4, .9, 7)[:6]:
        c.put(x, z, 'moss_carpet')
    sign(kit, c, 'pool', lore, (cx, cz - rz))
    sign(kit, c, 'silver', lore, (cx, cz + rz))
    lectern(kit, c, 'What the Pool Shows', 'Oona Who Answers', 'pool_watch', lore, (cx + 3, cz - rz + 3))
    rch(c, 'pool', (cx - rx // 2, cz - rz // 2))
    for x, z in c.ring(.3, .9, 8)[:6]:
        post(c, x, z)


def hoard(kit, c, lore):
    cx, cz, rx, rz = c.cx, c.cz, c.rx, c.rz
    rim(c, 'weapon_rack', 6, min_gap=2)
    rim(c, 'dawn_armour_stand', 5, min_gap=2)
    rim(c, 'dawn_rifle_rack', 3, min_gap=3)
    rim(c, 'dawn_ammunition_crates', 3, min_gap=3)
    rim(c, 'hunter_head_pike', 2, min_gap=4)
    rim(c, 'frost_pelt_rack', 3, min_gap=4)
    ring(c, 'skull_pile', 4, rx * .75, .4, face_in=False, squash=rz / rx)
    ring(c, 'ribcage', 3, rx * .55, 1.9, face_in=False, squash=rz / rx)
    ring(c, 'fang_cluster', 4, rx * .45, 1.1, face_in=False, squash=rz / rx)
    ring(c, 'moonfire_brazier', 5, rx * .68, .6, squash=rz / rx)
    sign(kit, c, 'taken', lore, (cx, cz - rz))
    sign(kit, c, 'tally', lore, (cx - rx, cz))
    lectern(kit, c, 'The Taken', 'Old Marit', 'the_taken', lore, (cx + 2, cz - rz + 3))
    rch(c, 'taken', (cx - rx // 2, cz + rz // 2))
    rch(c, 'taken', (cx + rx // 2, cz + rz // 2))
    for x, z in c.ring(.3, .9, 8)[:6]:
        post(c, x, z)


RECIPES = [moot, whelping, larder, moon_pool, hoard]


def dress(t, P):
    """Registered in tools/dungeon_dress.ZONES. t.caves is written by tools/dungeons.werewolf_den (cx, cy, cz, rx, ry, rz, fy, i)."""
    import dungeon_caves as DC
    import castle_kit as K
    kit = K.Kit(t, P, style=STYLE)
    zones = []
    for (cx, cy, cz, rx, ry, rz, fy, i) in getattr(t, 'caves', []):
        c = DC.Cave(t, cx, cz, rx - 1, rz - 1, fy, t.th, 9400 + i)
        RECIPES[i](kit, c, LORE)
        placards(kit, c, LORE, ['moot', 'whelping', 'larder', 'pool', 'hoard'][i], 12)
        z = kit.zone((cx - rx, cz - rz, cx + rx, cz + rz), fy, 'cave_' + CAVE_NAMES[i], h=max(5, int(ry)))
        kit.layers(z, ['crypt', 'living', 'service', 'holy', 'crypt'][i], density=.05, webs=True, frames=0, seed=i)
        zones.append(z)
    # Hrodulf's own hoard room behind the throne cavern (a rectangle, not a blob): notices on its walls, a lectern, the heap's racks
    import dungeon_rich as DR
    TY = t.G - 46                      # the floor of the throne cavern and of the vault, 6 for G 52
    z = kit.zone((53, 113, 71, 121), TY, 'hoard_vault', h=6)
    kit.scatter(z, ['weapon_rack', 'dawn_armour_stand', 'frost_pelt_rack', 'skull_pile', 'ribcage', 'bone_pile'], 8, seed=11)
    DR.wall_notes(kit, z, LORE, 'hoard', 8, 'spruce', seed=5)
    DR.floor_notes(kit, z, LORE, 'hoard', 3, 'spruce', seed=5)
    kit.layers(z, 'crypt', density=.06, webs=True, frames=0, seed=9)
    zones.append(z)
    for z in zones:
        z.finish()
    kit.unshut()
    t.kit = kit
    return zones
