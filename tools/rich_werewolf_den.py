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
import den_tales as DT  # noqa: E402
from nbtlib import Compound, String  # noqa: E402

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

# ---- the extra words (tools/den_tales.py): one sign id per entry, grouped so the recipes can ask for a group by prefix
def _sg(prefix, rows):
    ids = []
    for i, (en, pt) in enumerate(rows, 1):
        LORE.signs[f'{prefix}{i}'] = (en, pt)
        ids.append(f'{prefix}{i}')
    return ids


SEAT_IDS = []
for _i, (_n, _re, _rp) in enumerate(DT.SEATS, 1):
    LORE.signs[f'seat{_i}'] = (['Seat of', _n, _re], ['Assento de', _n, _rp])
    SEAT_IDS.append(f'seat{_i}')
VOTE_IDS = _sg('vote', DT.VOTES)
TROPHY_IDS = _sg('troph', DT.TROPHIES)
RACK_IDS = _sg('scroll', DT.SCROLL_RACKS)
PUP_IDS = []
for _i, (_n, _le, _lp) in enumerate(DT.PUPS, 1):
    LORE.signs[f'pup{_i}'] = (['Pup:', _n, _le], ['Filhote:', _n, _lp])
    PUP_IDS.append(f'pup{_i}')
RULE_IDS = _sg('rule', DT.WHELP_RULES)
LIV_IDS = _sg('livtok', DT.LIV_TOKENS)
LARDER_IDS = _sg('hang', DT.LARDER)
BARREL_IDS = _sg('cask', DT.BARRELS)
SMOKER_IDS = _sg('smoke', DT.SMOKER_TAGS)
RUNE_IDS = _sg('rune', DT.RUNES)
OFFER_IDS = _sg('offer', DT.OFFERINGS)
HUNTER_IDS = []
for _i, (_n, _we, _wp, _pe, _pp) in enumerate(DT.HUNTERS, 1):
    LORE.signs[f'hunter{_i}'] = ([_n, _we, 'Lost at', _pe], [_n, _wp, 'Perdido em', _pp])
    HUNTER_IDS.append(f'hunter{_i}')
KIN_IDS = _sg('kin', DT.TAKEN_EXTRA)
TUNNEL_IDS = _sg('tun', DT.TUNNEL)
LORE.books.update(DT.BOOKS)
for _k, (_en, _pt) in DT.CHEST_NAMES.items():
    LORE.lines['chest_' + _k] = (_en, _pt)

MORE_NOTES = {
    'moot': {
        'm_late': (['Late to the', 'Moot? Sit by', 'the draught.'], ['Atrasado? Sente', 'perto da', 'corrente de ar.']),
        'm_eat': (['Nobody eats', 'until the last', 'vote is in.'], ['Ninguém come até', 'o último voto', 'ser dado.']),
        'm_knee': (['Marit did not', 'kneel. Nor', 'will you.'], ['Marit não se', 'ajoelhou. Você', 'também não.']),
        'm_horn': (['The horn is', 'for the dead.', 'Not for fun.'], ['O chifre é para', 'os mortos. Não', 'é brinquedo.']),
        'm_lie': (['Lie here and', 'the Moot hears', 'it.'], ['Minta aqui e a', 'Assembleia', 'ouve.']),
        'm_snow': (['Shake the snow', 'off outside.'], ['Sacuda a neve', 'lá fora.']),
    },
    'whelping': {
        'w_ear': (['Ears first.', 'Then the', 'eyes.'], ['Orelhas primeiro.', 'Depois os', 'olhos.']),
        'w_door': (['Keep the door', 'low. They are', 'learning.'], ['Mantenha a porta', 'baixa. Estão', 'aprendendo.']),
        'w_gift': (['Gifts for the', 'pups go in the', 'moss basket.'], ['Presentes vão', 'na cesta de', 'musgo.']),
        'w_fever': (['A warm nose is', 'a bad nose.'], ['Focinho quente', 'é mau sinal.']),
        'w_kiss': (['Everyone is', 'licked at least', 'once a day.'], ['Todos são lambidos', 'ao menos uma', 'vez por dia.']),
        'w_tail': (['Do not step', 'on tails. Ever.'], ['Não pise em', 'caudas. Nunca.']),
    },
    'larder': {
        'l_taste': (['One taste per', 'cook. Not', 'two.'], ['Uma prova por', 'cozinheiro. Não', 'duas.']),
        'l_knife': (['Knives go back', 'on their hook.'], ['Facas voltam', 'ao gancho.']),
        'l_ice': (['Ice from the', 'north spring,', 'in the hide.'], ['Gelo da nascente', 'norte, no', 'couro.']),
        'l_bone': (['The bones go to', 'the pups. All', 'of them.'], ['Os ossos vão', 'aos filhotes.', 'Todos.']),
        'l_fire': (['The fire stays', 'low. Smoke', 'carries.'], ['O fogo fica baixo.', 'Fumaça', 'viaja.']),
        'l_thief': (['A thief here is', 'fed, then', 'asked.'], ['Ladrão aqui é', 'alimentado e', 'depois perguntado.']),
    },
    'pool': {
        'p_bow': (['Bow once. The', 'pool is not', 'a god.'], ['Incline-se uma vez.', 'O poço não é', 'um deus.']),
        'p_ask': (['Ask one thing.', 'It will answer', 'another.'], ['Pergunte uma', 'coisa. Responderá', 'outra.']),
        'p_dry': (['It dried once.', 'We did not', 'speak of it.'], ['Secou uma vez.', 'Não falamos', 'disso.']),
        'p_lit': (['Candles stay lit', 'by themselves.', 'Do not ask.'], ['Velas ficam', 'acesas sozinhas.', 'Não pergunte.']),
        'p_stone': (['The tall stones', 'were here', 'first.'], ['As pedras altas', 'estavam aqui', 'antes.']),
        'p_none': (['Nothing is', 'buried here.', 'Nothing.'], ['Nada está', 'enterrado aqui.', 'Nada.']),
    },
    'hoard': {
        't_gloves': (['Wear gloves for', 'the silver.'], ['Use luvas para', 'a prata.']),
        't_rust': (['Rust is oiled.', 'Not scraped.'], ['Ferrugem leva óleo.', 'Não se raspa.']),
        't_nobody': (['Nobody is sold.', 'Nobody is', 'kept for show.'], ['Ninguém é vendido.', 'Ninguém é', 'exibido.']),
        't_ledger': (['See the ledger', 'for each name.'], ['Veja o livro', 'para cada nome.']),
        't_stakes': (['Wooden stakes:', 'burn them. They', 'are not ours.'], ['Estacas: queime.', 'Não são', 'nossas.']),
        't_bolt': (['Crossbow bolts', 'are kept for', 'the pups\' toys.'], ['Virotes são', 'guardados para os', 'brinquedos.']),
    },
}
for _theme, _d in MORE_NOTES.items():
    LORE.signs.update(_d)
    LORE.notes[_theme] = LORE.notes.get(_theme, []) + list(_d)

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
    placed = []
    for k in range(n):
        a = phase + k / n * math.tau
        x, z = round(c.cx + math.cos(a) * r), round(c.cz + math.sin(a) * r * squash)
        if not c.free(x, z, 1):
            x, z = c.near(x, z, rad=1)
            if not c.free(x, z, 1):
                continue
        f = facing_to(x, z, c.cx, c.cz) if face_in else c.r.choice(['north', 'east', 'south', 'west'])
        if c.prop(name, x, z, f):
            placed.append((x, z))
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


def rch(c, table, near, barrel=False, name=None):
    """A themed chest on the free cell nearest `near` that stands against the cave wall (rooms.settle_chests moves any chest that has no wall beside it, into
    whatever pocket of rock is nearest), turned away from the wall, with a free cell in front of it."""
    cells = sorted((q for q in c.cells if c.u(*q) > .3), key=lambda q: abs(q[0] - near[0]) + abs(q[1] - near[1]))
    for want_wall in (True, False):
        for x, z in cells:
            if not c.free(x, z):
                continue
            d = c.wall_side(x, z)
            if want_wall and d is None:
                continue
            f = R.OPP[d] if d else facing_to(x, z, c.cx, c.cz)
            dx, dz = R.DIRS[f]
            if not c.ok(x + dx, z + dz) or (x + dx, z + dz) in c.taken:
                continue
            c.taken.add((x, z))
            c.t.chest(x, c.fy + 1, z, T(table), f, barrel=barrel)
            c.t.stats['chests'] += 1
            if name:
                c.t.tiles[(x, c.fy + 1, z)]['components'] = Compound(**{'minecraft:custom_name': Compound(translate=String(LORE.line('chest_' + name)))})
            return True
    return False


def tag(kit, c, pos, sid, lore=None, rad=2, wood='spruce'):
    """A standing sign on the free floor cell nearest `pos` (within rad), turned to the cavern centre: the name stake of a bench, a bed, a rack."""
    lore = lore or LORE
    x0, z0 = pos
    cands = sorted(((x0 + dx, z0 + dz) for dx in range(-rad, rad + 1) for dz in range(-rad, rad + 1) if dx or dz),
                   key=lambda q: (abs(q[0] - x0) + abs(q[1] - z0), c.u(*q)))
    for x, z in cands:
        if c.free(x, z, 2) and kit.post_sign(x, c.fy + 1, z, ROT[facing_to(x, z, c.cx, c.cz)], lore.sign_keys(sid), wood):
            c.taken.add((x, z))
            return True
    return False


def tags(kit, c, spots, ids, lore=None, **kw):
    """One tag per spot with the ids in order; returns the number placed."""
    return sum(1 for pos, sid in zip(spots, ids) if tag(kit, c, pos, sid, lore, **kw))


def stakes(kit, c, ids, u0=.35, u1=.95, gap=3, lore=None, where=None):
    """Free-standing signs on floor cells of the cavern (u from u0 to u1), at least `gap` apart, in the order of ids; `where` biases towards a point."""
    lore = lore or LORE
    cells = [q for q in c.cells if u0 <= c.u(*q) <= u1]
    c.r.shuffle(cells)
    if where:
        cells.sort(key=lambda q: abs(q[0] - where[0]) + abs(q[1] - where[1]))
    placed = []
    for x, z in cells:
        if len(placed) >= len(ids):
            break
        if any(abs(x - a) + abs(z - b) < gap for a, b in placed) or not c.free(x, z, 2):
            continue
        if kit.post_sign(x, c.fy + 1, z, ROT[facing_to(x, z, c.cx, c.cz)], lore.sign_keys(ids[len(placed)]), 'spruce'):
            c.taken.add((x, z))
            placed.append((x, z))
    return placed


def scroll_racks(c, n, gap=4, area=None):
    """Free-standing racks of rolled hides: a two-high stack of chiseled bookshelves on the cave floor, turned to the middle of the cavern."""
    import castle_kit as K
    placed = []
    cells = sorted((q for q in c.cells if c.u(*q) > .55), key=lambda q: -c.u(*q) + c.r.random() * .5)
    for x, z in cells:
        if len(placed) >= n:
            break
        if area and not area(x, z):
            continue
        if any(abs(x - a) + abs(z - b) < gap for a, b in placed):
            continue
        f = facing_to(x, z, c.cx, c.cz)
        fx, fz = x + R.DIRS[f][0], z + R.DIRS[f][1]
        if not c.ok(fx, fz) or (fx, fz) in c.taken:
            continue
        if c.put(x, z, K.Kit.CHISEL.replace('{f}', f), upper=K.Kit.CHISEL.replace('{f}', f)):
            placed.append((x, z))
    return placed


FRAME_ITEMS = ['minecraft:bone', 'minecraft:feather', 'minecraft:paper', 'minecraft:leather', 'minecraft:rabbit_foot', 'minecraft:name_tag', 'minecraft:arrow', 'minecraft:flint',
               'minecraft:string', 'minecraft:rabbit_hide', 'minecraft:amethyst_shard', 'minecraft:compass']


def frames(kit, c, n, items=None, gap=4):
    """Message stones: a two-high standing stone on the cave floor with an item frame on the side that faces the middle of the cavern (the cave walls lean
    out over the floor, so a frame has nothing to hang on there). The cell in front keeps its air, so it is taken."""
    items = items or FRAME_ITEMS
    cells = sorted((q for q in c.cells if c.u(*q) > .5), key=lambda q: -c.u(*q) + c.r.random() * .5)
    placed = []
    for x, z in cells:
        if len(placed) >= n:
            break
        if any(abs(x - a) + abs(z - b) < gap for a, b in placed) or not c.free(x, z, 2):
            continue
        f = facing_to(x, z, c.cx, c.cz)
        fx, fz = x + R.DIRS[f][0], z + R.DIRS[f][1]
        if not c.free(fx, fz, 2):
            continue
        c.t.put(x, c.fy + 1, z, 'cobbled_deepslate')
        c.t.put(x, c.fy + 2, z, 'mossy_cobblestone')
        if kit.frame(fx, c.fy + 2, fz, f, items[len(placed) % len(items)]):
            c.taken.add((x, z))
            c.taken.add((fx, fz))
            placed.append((x, z))
        else:
            c.t.put(x, c.fy + 1, z, 'air')
            c.t.put(x, c.fy + 2, z, 'air')
    return placed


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
    benches = ring(c, 'log_bench', 12, rx * .50, .2, squash=rz / rx)
    ring(c, 'howl_stone', 6, rx * .80, .5, squash=rz / rx)
    ring(c, 'hide_drum', 4, rx * .33, .8, squash=rz / rx)
    ring(c, 'moonfire_brazier', 6, rx * .70, .1, squash=rz / rx)
    post_at = rim(c, 'frost_totem_pole', 1, min_gap=2, area=lambda x, z: z < cz - 3)       # the speaking post
    skulls = rim(c, 'wolf_skull_trophy', 8, min_gap=2)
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
    lectern(kit, c, 'The Count of Howls', 'Hild', 'howl_count', lore, (cx - rx + 3, cz - 2))
    lectern(kit, c, 'The Three Wars', 'Hrodulf', 'three_wars', lore, (cx + 2, cz - rz + 3))
    # the pack's own record of itself: a seat plaque at each bench, the votes on stakes round the post, a tag on every skull, racks of rolled hides
    tags(kit, c, benches, SEAT_IDS)
    tags(kit, c, skulls, TROPHY_IDS)
    stakes(kit, c, VOTE_IDS, u0=.3, u1=.9, gap=3, where=post_at[0] if post_at else (cx, cz - rz))
    for x, z in c.ring(.3, .85, 5)[:10]:
        post(c, x, z)


def whelping(kit, c, lore):
    cx, cz, rx, rz = c.cx, c.cz, c.rx, c.rz
    tents = ring(c, 'frost_hide_tent', 3, rx * .55, 1.0, squash=rz / rx)
    beds = ring(c, 'ashen_fur_bedroll', 5, rx * .42, .4, squash=rz / rx)
    ring(c, 'bone_pile', 7, rx * .66, .9, face_in=False, squash=rz / rx)
    rugs = ring(c, 'fur_rug', 8, rx * .30, .2, face_in=False, squash=rz / rx)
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
    lectern(kit, c, 'The Count of Teeth', 'Sigrid', 'pup_chart', lore, (cx + 3, cz - rz + 3))
    lectern(kit, c, 'The Story Each Night', 'Runa', 'bedtime', lore, (cx - 3, cz + 1))
    # nine pups, nine names: a stake at each bed, tent and rug, then the rules of the nursery
    tags(kit, c, beds + tents + rugs, PUP_IDS)
    stakes(kit, c, RULE_IDS, u0=.4, u1=.95, gap=3)
    stakes(kit, c, LIV_IDS, u0=.3, u1=1.0, gap=2, where=c.near(cx - rx // 2, cz + rz // 2, rad=4))
    for x, z in c.ring(.3, .85, 6)[:8]:
        post(c, x, z)


def larder(kit, c, lore):
    cx, cz, rx, rz = c.cx, c.cz, c.rx, c.rz
    racks = rim(c, 'frost_drying_rack', 8, min_gap=2)
    pelts = rim(c, 'frost_pelt_rack', 4, min_gap=3)
    pelts += rim(c, 'ashen_pelt_rack', 2, min_gap=3)
    casks = rim(c, 'street_barrel_stack', 5, min_gap=2)
    rim(c, 'street_crate_stack', 4, min_gap=2)
    rim(c, 'street_sack_pile', 4, min_gap=2)
    smokers = []
    for k, (dx, dz, f) in enumerate(((-4, 2, 'south'), (-2, 2, 'south'), (0, 2, 'south'))):
        smoker(c, cx + dx, cz + dz - 4, f)
        smokers.append((cx + dx, cz + dz - 4))
    # a row of hooks over the butchering block, hung on chains from the roof
    n = 0
    hooks = []
    for k in range(-3, 4):
        x, z = c.near(cx + k * 2, cz + 4, rad=1)
        if hang_over(c, x, z, 'noctis:meat_hook|facing=north', chain=2):
            n += 1
            hooks.append((x, z))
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
    lectern(kit, c, 'The Tally of Meat', 'Ingrun the Skald', 'meat_tally', lore, (cx + 4, cz - rz + 3))
    # a tag on every hanging side, rack, cask and smoker: what it is and how long it has hung
    tags(kit, c, hooks + racks + pelts, LARDER_IDS)
    tags(kit, c, casks, BARREL_IDS)
    tags(kit, c, smokers, SMOKER_IDS, rad=2)
    stakes(kit, c, BARREL_IDS[len(casks):], u0=.5, u1=1.0, gap=3)
    for x, z in c.ring(.3, .85, 6)[:8]:
        post(c, x, z)


def moon_pool(kit, c, lore):
    cx, cz, rx, rz = c.cx, c.cz, c.rx, c.rz
    runes = ring(c, 'frost_rune_stone', 8, rx * .78, .3, squash=rz / rx)
    ring(c, 'moonfire_brazier', 6, rx * .60, .0, squash=rz / rx)
    ring(c, 'howl_stone', 3, rx * .88, 1.0, squash=rz / rx)
    candles = ring(c, 'skull_candles', 5, rx * .50, .5, face_in=False, squash=rz / rx)
    ring(c, 'frost_wolf_statue', 2, rx * .85, 2.0, squash=rz / rx)
    rim(c, 'moonhowl_banner', 4, min_gap=3)
    urns = rim(c, 'crypt_urn', 3, min_gap=3)
    for x, z in c.ring(.55, .9, 4)[:12]:
        c.put(x, z, 'candle|candles=%d,lit=true' % c.r.randint(1, 4))
    for x, z in c.ring(.4, .9, 7)[:6]:
        c.put(x, z, 'moss_carpet')
    sign(kit, c, 'pool', lore, (cx, cz - rz))
    sign(kit, c, 'silver', lore, (cx, cz + rz))
    lectern(kit, c, 'What the Pool Shows', 'Oona Who Answers', 'pool_watch', lore, (cx + 3, cz - rz + 3))
    lectern(kit, c, "The Pool's Last Answers", 'Oona Who Answers', 'last_answers', lore, (cx - 4, cz - rz + 3))
    lectern(kit, c, 'What We Leave', 'Old Marit', 'offerings', lore, (cx + rx - 3, cz + 1))
    # a rune beside each stone, a name beside each offering
    tags(kit, c, runes, RUNE_IDS)
    tags(kit, c, candles + urns, OFFER_IDS)
    stakes(kit, c, RUNE_IDS[len(runes):], u0=.55, u1=1.0, gap=3)
    for x, z in c.ring(.3, .9, 8)[:6]:
        post(c, x, z)


def line(c, name, target, step, n, facing, tall=False):
    """n props of one kind side by side from the free cell nearest `target`, one cell apart along `step` (a row of racks, a stack of trunks): the pieces that belong
    to one kind of loot stand together. Returns the cells placed."""
    x, z = c.near(int(round(target[0])), int(round(target[1])), h=2 if tall else 1, rad=6)
    placed = []
    miss = 0
    for _ in range(n + 4):
        if len(placed) >= n or miss > 1:
            break
        if c.free(x, z, 2 if tall else 1) and c.u(x, z) <= .97 and c.prop(name, x, z, facing):
            placed.append((x, z))
            miss = 0
        else:
            miss += 1
        x, z = x + step[0], z + step[1]
    return placed


def hoard(kit, c, lore):
    """The pack's hoard is a store with a keeper, not a heap: what was taken from hunters is sorted by kind and counted. The arms stand in a row of racks on the north
    rim, the armour of the fallen on a row of stands in front of the pikes, the pelts hang in a wall on the east rim, the chests and trunks are stacked by kind on the
    west rim (iron and silver, shot and powder, boots and gloves), and in the middle stands the counting table with the keeper's stool, a ledger and a lantern. No
    skull piles, no ribcages, no fang clusters: the bones of this cave were never a trophy."""
    cx, cz, rx, rz = c.cx, c.cz, c.rx, c.rz
    # the walls carry what hangs on a wall (a rack or a stand with air behind it is taken away by tools/coherence_fix.py): the arms along the north wall in a tight run,
    # the armour of the fallen with the pikes of the heads along the south wall, the pelts of the east wall
    north = lambda x, z: z < cz - rz * .25
    arms = c.at_wall('weapon_rack', 7, min_gap=1, area=north)
    arms += c.at_wall('dawn_rifle_rack', 3, min_gap=1, area=north)
    c.at_wall('dawn_ammunition_crates', 2, min_gap=1, area=north)
    stands = c.at_wall('dawn_armour_stand', 5, min_gap=1, area=lambda x, z: z > cz + rz * .25)
    c.at_wall('hunter_head_pike', 3, min_gap=3, area=lambda x, z: z > cz + rz * .25)
    c.at_wall('frost_pelt_rack', 5, min_gap=1, area=lambda x, z: x > cx + rx * .3)
    # the west rim: chests, trunks and crates stacked by kind in three blocks of two columns
    held = list(arms) + list(stands)
    for k, (name, n) in enumerate((('frost_trunk', 3), ('dawn_trunk', 3), ('dawn_ammunition_crates', 2), ('frost_hutch', 2))):
        z0 = cz - rz * .45 + k * 3
        held += line(c, name, (cx - rx * .72, z0), (0, 1), n, 'east')
        line(c, name, (cx - rx * .72 + 1, z0), (0, 1), n, 'east')
    # the counting table: a desk, the keeper's stool facing it, a lit candle on it, the ledger on a lectern beside it
    tx, tz = c.near(int(cx + 1), int(cz + rz * .35), h=1, rad=4)
    if c.prop('dawn_desk', tx, tz, 'south'):
        t = c.t
        if R.isair(t.at(tx, c.fy + 2, tz)):
            t.put(tx, c.fy + 2, tz, 'candle|candles=3,lit=true')
        sx, sz = c.near(tx, tz + 1, h=1, rad=2)
        c.prop('frost_settle', sx, sz, 'north')
    ring(c, 'moonfire_brazier', 5, rx * .68, .6, squash=rz / rx)
    sign(kit, c, 'taken', lore, (cx, cz - rz))
    sign(kit, c, 'tally', lore, (cx - rx, cz))
    lectern(kit, c, 'The Taken', 'Old Marit', 'the_taken', lore, (cx + 3, cz + int(rz * .35)))
    lectern(kit, c, 'What the Kin Ask', 'Old Marit', 'kin_ledger', lore, (cx - 3, cz + int(rz * .35)))
    # a plaque on every rack and stand: whose it was, what it was and where it was lost; then what the pack says about the wall
    tags(kit, c, held, HUNTER_IDS)
    stakes(kit, c, HUNTER_IDS[len(held):] + KIN_IDS, u0=.5, u1=1.0, gap=3)
    for x, z in c.ring(.3, .9, 8)[:6]:
        post(c, x, z)


RECIPES = [moot, whelping, larder, moon_pool, hoard]


VAULT_NOTES = {
    'v_mine': (['None of this is', 'mine.'], ['Nada disto é', 'meu.']),
    'v_count': (['Counted at', 'each frost.', 'Twice.'], ['Contado a cada', 'geada.', 'Duas vezes.']),
    'v_dust': (['Dust is allowed.', 'Rust is not.'], ['Poeira pode.', 'Ferrugem não.']),
    'v_kin': (['If you are kin,', 'ask. If you are', 'not, ask louder.'], ['Se é da família,', 'pergunte. Se não,', 'pergunte mais alto.']),
    'v_door': (['The door is not', 'locked. That is', 'the lock.'], ['A porta não está', 'trancada. Essa é', 'a tranca.']),
    'v_hands': (['Hands where', 'Marit can see them.'], ['Mãos onde Marit', 'possa ver.']),
    'v_silver': (['Silver goes in', 'the left chest.', 'With gloves.'], ['Prata vai no baú', 'da esquerda.', 'Com luvas.']),
    'v_quiet': (['Quiet. He is', 'thinking.'], ['Silêncio. Ele', 'está pensando.']),
}
LORE.signs.update(VAULT_NOTES)
LORE.notes['vault'] = list(VAULT_NOTES)


def tunnel_signs(kit, t, caves, ids, gap=7):
    """Signs on the floor of the tunnels (walkable cells outside every cavern ellipse and the vault, with a wall beside them and a roof over): the way to the Moot,
    the way to the Taken, a warning about the pool."""
    def incave(x, z):
        return any(math.hypot((x - cx) / (rx + 2), (z - cz) / (rz + 2)) <= 1.0 for (cx, cy, cz, rx, ry, rz, fy, i) in caves) or (51 <= x <= 73 and 111 <= z <= 123)
    cand = []
    for (x, y, z), k in t.b.items():
        if not (18 <= y <= 44) or not R.SK.full_cube(k) or incave(x, z):
            continue
        if not (R.isair(t.at(x, y + 1, z)) and R.isair(t.at(x, y + 2, z))):
            continue
        if not any(R.is_wall(t.at(x + dx, y + 1, z + dz) or 'air') and R.is_wall(t.at(x + dx, y + 2, z + dz) or 'air') for dx, dz in R.DIRS.values()):
            continue
        if not any(R.is_wall(t.at(x, y + h, z) or 'air') for h in range(3, 8)):
            continue
        cand.append((x, y, z))
    rng = random.Random(77)
    rng.shuffle(cand)
    placed = []
    for x, y, z in cand:
        if len(placed) >= len(ids):
            break
        if any(abs(x - a) + abs(z - b) < gap and abs(y - c) < 6 for a, c, b in [(p[0], p[1], p[2]) for p in placed]):
            continue
        f = rng.choice(['north', 'east', 'south', 'west'])
        if kit.post_sign(x, y + 1, z, ROT[f], LORE.sign_keys(ids[len(placed)]), 'spruce'):
            placed.append((x, y, z))
    return placed


def _first(n_frames, n_racks, items, chests):
    def go(kit, c):
        for table, (kx, kz), barrel, name in chests:        # chests first: rooms.settle_chests wants a cave wall beside each, and the rest of the dressing takes those cells
            rch(c, table, (c.cx + kx * c.rx, c.cz + kz * c.rz), barrel=barrel, name=name)
        frames(kit, c, n_frames, items)
        scroll_racks(c, n_racks)
    return go


FIRST = [
    _first(7, 3, ['minecraft:name_tag', 'minecraft:paper', 'minecraft:feather', 'minecraft:bone', 'minecraft:leather', 'minecraft:arrow'], [('moot', (1, -.5), False, 'moot')]),
    # the pups' stone: the things a pup is given to chew and to count with
    _first(6, 1, ['minecraft:bone', 'minecraft:string', 'minecraft:rabbit_foot', 'minecraft:leather', 'minecraft:feather', 'minecraft:bone'], [('pups', (.5, -.5), False, 'pups')]),
    # the larder's stones tell what hangs there; no rolled-hide shelves among the drying racks (the audit found bookshelves in a meat store)
    _first(6, 0, ['minecraft:bone', 'minecraft:cooked_beef', 'minecraft:leather', 'minecraft:cooked_mutton', 'minecraft:bread', 'minecraft:cooked_porkchop'],
           [('larder', (-.5, -.5), True, 'larder'), ('larder', (.5, -.5), True, 'larder2')]),
    _first(6, 2, ['minecraft:amethyst_shard', 'minecraft:glow_ink_sac', 'minecraft:feather', 'minecraft:clock', 'minecraft:glass_bottle', 'minecraft:amethyst_shard'], [('pool', (-.5, -.5), False, 'pool')]),
    # the hoard keeps what was taken from hunters: their arms, their compasses and clocks, their shields
    _first(7, 0, ['minecraft:iron_sword', 'minecraft:arrow', 'minecraft:compass', 'minecraft:spyglass', 'minecraft:clock', 'minecraft:shield'],
           [('taken', (-.5, .5), False, 'taken'), ('taken', (.5, .5), False, 'taken2')]),
]


def dress(t, P):
    """Registered in tools/dungeon_dress.ZONES. t.caves is written by tools/dungeons.werewolf_den (cx, cy, cz, rx, ry, rz, fy, i)."""
    import dungeon_caves as DC
    import castle_kit as K
    kit = K.Kit(t, P, style=STYLE)
    zones = []
    for (cx, cy, cz, rx, ry, rz, fy, i) in getattr(t, 'caves', []):
        c = DC.Cave(t, cx, cz, rx - 1, rz - 1, fy, t.th, 9400 + i)
        FIRST[i](kit, c)           # message stones and hide racks first: they need open floor, the recipes fill what is left
        RECIPES[i](kit, c, LORE)
        placards(kit, c, LORE, ['moot', 'whelping', 'larder', 'pool', 'hoard'][i], 16)
        z = kit.zone((cx - rx, cz - rz, cx + rx, cz + rz), fy, 'cave_' + CAVE_NAMES[i], h=max(5, int(ry)))
        kit.layers(z, ['crypt', 'living', 'service', 'holy', 'crypt'][i], density=.05, webs=True, frames=0, seed=i, function=['den', 'den', 'store', 'pool', 'hoard'][i])
        zones.append(z)
    # Hrodulf's own hoard room behind the throne cavern (a rectangle, not a blob): notices on its walls, a lectern, the heap's racks
    import dungeon_rich as DR
    TY = t.G - 46                      # the floor of the throne cavern and of the vault, 6 for G 52
    z = kit.zone((53, 113, 71, 121), TY, 'hoard_vault', h=6)
    # a hoard: trunks and hutches of what the pack took, a few racks of the hunters' arms, trophies on the floor; no pelt racks and no ribcage among the weapons
    kit.scatter(z, ['frost_trunk', 'weapon_rack', 'frost_hutch', 'dawn_armour_stand', 'frost_trunk', 'frost_trunk'], 8, seed=11, function='hoard')
    DR.wall_notes(kit, z, LORE, 'hoard', 8, 'spruce', seed=5)
    DR.wall_notes(kit, z, LORE, 'vault', 8, 'spruce', seed=6)
    DR.floor_notes(kit, z, LORE, 'hoard', 3, 'spruce', seed=5)
    kit.lectern_in(z, 62, 119, 'south', 'The Heap', 'Hrodulf', LORE.book_keys('vault_ledger'))
    kit.layers(z, 'crypt', density=.06, webs=True, frames=0, seed=9, function='hoard')
    zones.append(z)
    tunnel_signs(kit, t, getattr(t, 'caves', []), TUNNEL_IDS)
    for z in zones:
        z.finish()
    kit.unshut()
    t.kit = kit
    return zones
