"""Progression layer data (docs/PROGRESSION.md "Depth round"): doctrines, glyphs, feats, titles, ranks, paragon, torment, resonance.

One source of truth, written twice:
  src/main/resources/data/noctis/progression/{doctrines,glyphs,feats,meta}.json   numbers and rules (read by ProgData.java and by tools/rpg_sim.py)
  the noctis.prog.* keys of en_us.json and pt_br.json                             names and texts (English and Brazilian Portuguese side by side)

    python tools/prog_data.py            write the JSON and the language keys
    python tools/prog_data.py --check    validate (budgets, caps, text in both languages); exit 1 on a problem

Stats use the names of Web.Stat. Doctrine values are what the Blood Web would give for the same stat (a minor node is worth about
2.8 percent Melee Damage, 1.4 Max Health, 1.05 Armor); a doctrine is a redistribution with a price, not free power: tools/rpg_sim.py
plays every option against the stage boss and fails when an option is dominated or moves a margin out of its band.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verb_data import V as VERBS

VERB_STATS = .5   # a doctrine that gives a verb keeps this share of its numbers (tools/verb_sim.py)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'src/main/resources/data/noctis/progression')
LANG = os.path.join(ROOT, 'src/main/resources/assets/noctis/lang')

# ------------------------------------------------------------------------------------------------ doctrines
DOCTRINE_LEVELS = [38, 52, 78]
DOCTRINE_COST = [40, 90, 160]        # Renown to change a choice of that tier (the first choice of a tier is free)

# pact -> tier -> option: (id, English name, pt_br name, English text, pt_br text, {stat: value})  negative values are the price
D = {
    1: [
        [('predators_thirst', "Predator's Thirst", 'Sede do Predador', 'You live on what you bite. Fast and brittle.', 'Você vive do que morde. Veloz e frágil.',
          {'LIFESTEAL': 3, 'DAMAGE': 6, 'HEALTH': -6}),
         ('veil_of_night', 'Veil of Night', 'Véu da Noite', 'Strike from the dark and be gone before it answers.', 'Ataque da escuridão e suma antes da resposta.',
          {'SPEED': 6, 'CRIT_CHANCE': 4, 'ARMOR': -2}),
         ('blood_scholar', 'Blood Scholar', 'Erudito do Sangue', 'The old words are sharper than any blade.', 'As palavras antigas cortam mais que qualquer lâmina.',
          {'ART_POWER': 22, 'ENERGY_CAP': 10, 'DAMAGE': -4})],
        [('sanguine_tyrant', 'Sanguine Tyrant', 'Tirano Sanguíneo', 'Every blow is a verdict. Armour is for the weak.', 'Cada golpe é um veredito. Armadura é coisa de fracos.',
          {'DAMAGE': 10, 'CRIT_DAMAGE': 20, 'ARMOR': -4}),
         ('immortal_husk', 'Immortal Husk', 'Casca Imortal', 'A body that will not stay dead, and does not hurry.', 'Um corpo que não fica morto, e não tem pressa.',
          {'HEALTH': 12, 'REGEN': 0.1, 'ARMOR': 3, 'ATTACK_SPEED': -6}),
         ('dominion', 'Dominion', 'Domínio', 'Command the blood of others and the world bends.', 'Comande o sangue alheio e o mundo se curva.',
          {'ART_POWER': 26, 'COOLDOWN': 8, 'ENERGY_REGEN': 12, 'HEALTH': -6, 'DAMAGE': -6})],
        [('crimson_sovereign', 'Crimson Sovereign', 'Soberano Carmesim', 'A throne of other people\'s blood.', 'Um trono feito do sangue dos outros.',
          {'LIFESTEAL': 3, 'DAMAGE': 14, 'CRIT_CHANCE': 5, 'HEALTH': -16}),
         ('eternal_night', 'Eternal Night', 'Noite Eterna', 'You are the dark between two heartbeats.', 'Você é a escuridão entre dois batimentos.',
          {'SPEED': 8, 'ATTACK_SPEED': 8, 'CRIT_CHANCE': 3, 'ARMOR': -6}),
         ('elder_mind', 'Elder Mind', 'Mente Ancestral', 'Centuries of study, spent in an instant.', 'Séculos de estudo, gastos num instante.',
          {'ART_POWER': 40, 'COOLDOWN': 14, 'ENERGY_CAP': 20, 'DAMAGE': -6})],
    ],
    2: [
        [('alphas_claim', "Alpha's Claim", 'Direito do Alfa', 'The pack follows whoever bleeds first.', 'A matilha segue quem sangra primeiro.',
          {'DAMAGE': 8, 'KNOCKBACK': 12, 'SPEED': -3}),
         ('pack_hunter', 'Pack Hunter', 'Caçador da Matilha', 'Run them down. Do not stop to be hurt.', 'Persiga até alcançar. Não pare para se ferir.',
          {'ATTACK_SPEED': 8, 'SPEED': 5, 'HEALTH': -6}),
         ('thick_hide', 'Thick Hide', 'Couro Grosso', 'Let them swing. You have all night.', 'Deixe que ataquem. Você tem a noite inteira.',
          {'ARMOR': 4, 'HEALTH': 8, 'ATTACK_SPEED': -5})],
        [('bloodmoon_frenzy', 'Bloodmoon Frenzy', 'Frenesi da Lua de Sangue', 'The moon asks, the claws answer.', 'A lua pergunta, as garras respondem.',
          {'DAMAGE': 12, 'ATTACK_SPEED': 8, 'ARMOR': -5}),
         ('lunar_warden', 'Lunar Warden', 'Guardião Lunar', 'Wounds close as fast as they open.', 'As feridas fecham tão rápido quanto abrem.',
          {'REGEN': 0.12, 'HEALTH': 10, 'TOUGHNESS': 1, 'DAMAGE': -8}),
         ('howl_of_storms', "Howl of Storms", 'Uivo das Tempestades', 'Your voice carries the weather.', 'Sua voz carrega o clima.',
          {'ART_POWER': 28, 'COOLDOWN': 8, 'ENERGY_REGEN': 10, 'DAMAGE': -8})],
        [('primal_apex', 'Primal Apex', 'Ápice Primordial', 'The first beast had no mercy to spare.', 'A primeira fera não tinha piedade de sobra.',
          {'DAMAGE': 16, 'CRIT_DAMAGE': 22, 'HEALTH': -14}),
         ('unbroken', 'Unbroken', 'Inquebrável', 'A wall with teeth.', 'Uma muralha com dentes.',
          {'HEALTH': 18, 'ARMOR': 4, 'REGEN': 0.12, 'SPEED': -8, 'ATTACK_SPEED': -10}),
         ('spirit_of_the_pack', 'Spirit of the Pack', 'Espírito da Matilha', 'Every wolf you ever led runs beside you.', 'Cada lobo que você liderou corre ao seu lado.',
          {'DAMAGE': 9, 'LIFESTEAL': 3, 'SPEED': 8, 'ART_POWER': 52, 'ARMOR': -3, 'HEALTH': -4})],
    ],
    3: [
        [('marksman', 'Marksman', 'Atirador', 'One shot, placed where it counts.', 'Um tiro, colocado onde importa.',
          {'RANGED': 10, 'CRIT_CHANCE': 4, 'ARMOR': -2}),
         ('trapper', 'Trapper', 'Armadilheiro', 'The hunt is won before it begins.', 'A caçada é vencida antes de começar.',
          {'ART_POWER': 18, 'COOLDOWN': 6, 'SPEED': -3}),
         ('inquisitor', 'Inquisitor', 'Inquisidor', 'The faith is an armour you wear.', 'A fé é uma armadura que se veste.',
          {'ARMOR': 4, 'TOUGHNESS': 1, 'HEALTH': 4, 'KNOCKBACK': 8, 'SPEED': -3, 'RANGED': -4})],
        [('deadeye_doctrine', 'Deadeye Doctrine', 'Doutrina do Olho Mortal', 'Patience, then a single clean line.', 'Paciência, depois uma única linha limpa.',
          {'RANGED': 14, 'CRIT_DAMAGE': 24, 'HEALTH': -8}),
         ('silver_bulwark', 'Silver Bulwark', 'Baluarte de Prata', 'Stand where the line must hold.', 'Fique onde a linha precisa resistir.',
          {'ARMOR': 5, 'TOUGHNESS': 2, 'HEALTH': 8, 'ATTACK_SPEED': -6}),
         ('artificer', 'Artificer', 'Artífice', 'Every gadget is a verdict in advance.', 'Cada engenhoca é um veredito antecipado.',
          {'ART_POWER': 26, 'ENERGY_CAP': 16, 'COOLDOWN': 10, 'DAMAGE': -6})],
        [('hand_of_the_order', 'Hand of the Order', 'Mão da Ordem', 'Blade and bolt, the same hand.', 'Lâmina e virote, a mesma mão.',
          {'DAMAGE': 10, 'RANGED': 10, 'CRIT_CHANCE': 6, 'ARMOR': -5}),
         ('last_watch', 'Last Watch', 'Última Vigília', 'Someone has to be standing at dawn.', 'Alguém precisa estar de pé ao amanhecer.',
          {'HEALTH': 16, 'ARMOR': 5, 'TOUGHNESS': 1, 'REGEN': 0.12, 'SPEED': -6}),
         ('master_of_traps', 'Master of Traps', 'Mestre das Armadilhas', 'The whole field is a weapon you have already fired.', 'O campo inteiro é uma arma que você já disparou.',
          {'ART_POWER': 34, 'COOLDOWN': 14, 'ENERGY_REGEN': 14, 'HEALTH': -10})],
    ],
}

# ------------------------------------------------------------------------------------------------ glyphs (mastery modifiers)
# id, English, pt_br, English text, pt_br text, kinds that may carry it (A attack, B anything), numbers
GLYPHS = [
    ('pierce', 'Piercing', 'Perfurante', 'The hit also strikes the nearest foe behind the target for 50% of the damage.', 'O golpe também atinge o inimigo mais próximo atrás do alvo com 50% do dano.', 'A', {'share': .5, 'reach': 6}),
    ('arc', 'Arc', 'Arco', 'The hit arcs to up to two foes within 6 blocks of the target for 35% of the damage.', 'O golpe salta para até dois inimigos a 6 blocos do alvo com 35% do dano.', 'A', {'share': .35, 'reach': 6, 'count': 2}),
    ('burst', 'Burst', 'Explosão', 'The target bursts: up to four foes within 2.5 blocks take 25% of the damage.', 'O alvo explode: até quatro inimigos a 2,5 blocos sofrem 25% do dano.', 'A', {'share': .25, 'reach': 2.5, 'count': 4}),
    ('embers', 'Embers', 'Brasas', 'Leaves a field for 3 seconds that burns foes within 2.5 blocks for 5% of the damage twice a second.', 'Deixa um campo por 3 segundos que queima inimigos a 2,5 blocos com 5% do dano duas vezes por segundo.', 'A', {'share': .05, 'reach': 2.5, 'life': 60, 'every': 10}),
    ('siphon', 'Siphon', 'Sifão', 'Heals you for 6% of the damage the art deals.', 'Cura você em 6% do dano que a arte causa.', 'A', {'heal': .06}),
    ('surge', 'Surge', 'Surto', 'Casting refunds 15% of the energy the art cost.', 'Lançar a arte devolve 15% da energia gasta.', 'B', {'refund': .15}),
    ('quicken', 'Quicken', 'Aceleração', 'The art recovers 15% faster.', 'A arte recarrega 15% mais rápido.', 'B', {'cooldown': .15}),
    ('focus', 'Focus', 'Foco', 'The art costs 20% less energy.', 'A arte custa 20% menos de energia.', 'B', {'cost': .2}),
    ('ward', 'Ward', 'Proteção', 'Casting wraps you in absorption worth 10% of your maximum health for 8 seconds.', 'Lançar a arte envolve você em absorção de 10% da vida máxima por 8 segundos.', 'B', {'absorb': .10, 'ticks': 160}),
]
GLYPH_RANKS = [2, 5]   # mastery rank that opens slot 1 and slot 2
GLYPH_REBIND = 3       # Renown per rank of the art to change a slot that is already set

# ------------------------------------------------------------------------------------------------ meta
RANKS = [  # lifetime Renown, English, pt_br, title colour, Web points paid on reaching it
    (0, 'Unknown', 'Desconhecido', 0x9a8f9a, 0), (40, 'Whispered', 'Sussurrado', 0xb8a6c8, 0), (150, 'Known', 'Conhecido', 0xe3ad66, 1),
    (450, 'Feared', 'Temido', 0xe0654f, 0), (1200, 'Legend', 'Lenda', 0xffd84a, 1), (3000, 'Mythic', 'Mítico', 0xff7ad9, 0)]

TRACKS = [  # Paragon: one track a spoke, ten ranks each; stat and value a rank (Web.Stat names)
    ('vitality', 'Vitality', 'Vitalidade', 'HEALTH', 0.5), ('might', 'Might', 'Força', 'DAMAGE', 0.8), ('precision', 'Precision', 'Precisão', 'CRIT_DAMAGE', 1.6),
    ('arcana', 'Arcana', 'Arcanos', 'ART_POWER', 1.2), ('guard', 'Guard', 'Guarda', 'ARMOR', 0.3), ('shadow', 'Shadow', 'Sombra', 'SPEED', 0.4)]
PARAGON = {'perTrack': 10, 'xpBase': 20000, 'xpStep': 600, 'tracks': 6}

TORMENT = {'max': 10, 'levelFrom': 55, 'levelStep': 5, 'mobHp': .15, 'bossHp': .10, 'dmg': .05, 'reward': .15, 'elite': .02}

RENOWN = {'bossFirst': 12, 'bossRepeat': 2, 'nemesis': 3, 'elite': 1, 'levelFive': 2, 'flawless': 5, 'respecFreeBelow': 10, 'respecBase': 6, 'freeEvery': 20,
          'freeMax': 3, 'cap': 999999, 'bonusPointCap': 10}

# spoke -> (stat, value at 2, 3, 4 points). Points: arts of that style in the five slots and the form slot, a Calling of tier 2 or 3 (1 or 2), two worn pieces of a set of that spoke (1) or four (2)
RESONANCE = {'threshold': [2, 3, 4], 'top': 2, 'spokes': [
    ('HEALTH', [2, 4, 7]), ('DAMAGE', [3, 6, 10]), ('CRIT_CHANCE', [2, 4, 6]), ('ART_POWER', [4, 8, 13]), ('ARMOR', [1.5, 3, 5]), ('SPEED', [2, 4, 6])]}
# worn plain-gear set prefix -> spoke (Vitality 0, Might 1, Precision 2, Arcana 3, Guard 4, Shadow 5)
GEAR_TAGS = {'frostgold': 4, 'silver': 2, 'spirit_iron': 3, 'moonsteel': 5, 'sunstone': 0, 'vermilion': 1, 'gehenite': 4, 'lapis': 3, 'emerald': 2,
             'bloodstone': 0, 'wolfhide': 1, 'batskin': 5, 'wraithshroud': 3, 'boneplate': 4, 'chitin': 1}

# ------------------------------------------------------------------------------------------------ feats
# id, English name, pt_br name, English text, pt_br text, kind, key, target, points, Renown, titled
F = [
    ('hundred_cuts', 'Hundred Cuts', 'Cem Cortes', 'Kill 100 monsters.', 'Mate 100 monstros.', 'kills', '', 100, 0, 5, 0),
    ('thousand_cuts', 'Thousand Cuts', 'Mil Cortes', 'Kill 1,000 monsters.', 'Mate 1.000 monstros.', 'kills', '', 1000, 1, 15, 1),
    ('ten_thousand_teeth', 'Ten Thousand Teeth', 'Dez Mil Presas', 'Kill 10,000 monsters.', 'Mate 10.000 monstros.', 'kills', '', 10000, 0, 40, 1),
    ('giant_killer', 'Giant-Killer', 'Matador de Gigantes', 'Fell five different bosses.', 'Derrube cinco chefes diferentes.', 'bosses', '', 5, 1, 12, 1),
    ('throne_breaker', 'Throne-Breaker', 'Quebra-Tronos', 'Fell twenty different bosses.', 'Derrube vinte chefes diferentes.', 'bosses', '', 20, 0, 40, 1),
    ('untouched', 'Untouched', 'Intocado', 'Kill a boss without taking a single hit.', 'Mate um chefe sem sofrer um único golpe.', 'flawless_boss', '', 1, 1, 15, 1),
    ('unscarred', 'Unscarred', 'Sem Cicatrizes', 'Kill a Nemesis without taking a single hit.', 'Mate um Nêmesis sem sofrer um único golpe.', 'flawless_nemesis', '', 1, 1, 15, 1),
    ('ghost_of_the_hunt', 'Ghost of the Hunt', 'Fantasma da Caçada', 'Kill five bosses without taking a single hit.', 'Mate cinco chefes sem sofrer um único golpe.', 'flawless_boss', '', 5, 0, 40, 1),
    ('named_and_slain', 'Named and Slain', 'Nomeado e Abatido', 'Kill ten Nemeses.', 'Mate dez Nêmesis.', 'nemesis', '', 10, 1, 20, 1),
    ('bane_of_names', 'Bane of Names', 'Flagelo dos Nomes', 'Kill twenty-five Nemeses.', 'Mate vinte e cinco Nêmesis.', 'nemesis', '', 25, 0, 40, 1),
    ('gehena_in_a_day', 'Gehena in a Day', 'Gehena em um Dia', 'Cross 1,200 blocks of Gehena within one day of entering it.', 'Atravesse 1.200 blocos de Gehena em um dia depois de entrar.', 'gehena_day', '', 1200, 1, 25, 1),
    ('by_a_thread', 'By a Thread', 'Por um Fio', 'Kill a boss while under a fifth of your health.', 'Mate um chefe com menos de um quinto da vida.', 'thread', '', 1, 0, 15, 1),
    ('rampage', 'Rampage', 'Frenesi', 'Kill eight monsters within fifteen seconds.', 'Mate oito monstros em quinze segundos.', 'streak', '', 8, 0, 10, 1),
    ('massacre', 'Massacre', 'Chacina', 'Kill twenty monsters within thirty seconds.', 'Mate vinte monstros em trinta segundos.', 'streak30', '', 20, 0, 20, 0),
    ('hellbound', 'Hellbound', 'Rumo ao Inferno', 'Kill a monster in the Nether.', 'Mate um monstro no Nether.', 'dim', 'nether', 1, 0, 5, 0),
    ('void_touched', 'Void-Touched', 'Tocado pelo Vazio', 'Kill a monster in the End.', 'Mate um monstro no End.', 'dim', 'end', 1, 0, 8, 0),
    ('gehena_walker', 'Gehena Walker', 'Andarilho de Gehena', 'Kill fifty monsters in Gehena.', 'Mate cinquenta monstros em Gehena.', 'dim', 'gehena', 50, 1, 20, 1),
    ('elite_hunter', 'Elite Hunter', 'Caçador de Elites', 'Kill ten Elites.', 'Mate dez Elites.', 'elites', '', 10, 0, 10, 0),
    ('elite_bane', 'Elite Bane', 'Flagelo das Elites', 'Kill one hundred Elites.', 'Mate cem Elites.', 'elites', '', 100, 0, 30, 1),
    ('level_25', 'Initiate of the Web', 'Iniciado da Teia', 'Reach Blood Level 25.', 'Alcance o Nível de Sangue 25.', 'level', '', 25, 0, 5, 0),
    ('level_50', 'Half a Legend', 'Meia Lenda', 'Reach Blood Level 50.', 'Alcance o Nível de Sangue 50.', 'level', '', 50, 1, 10, 0),
    ('level_75', 'Elder Blood', 'Sangue Ancião', 'Reach Blood Level 75.', 'Alcance o Nível de Sangue 75.', 'level', '', 75, 0, 15, 0),
    ('level_100', 'Apex', 'Ápice', 'Reach Blood Level 100.', 'Alcance o Nível de Sangue 100.', 'level', '', 100, 0, 25, 1),
    ('bloodbound', 'Bloodbound', 'Ligado ao Sangue', 'Reach the Power Level tier Bloodbound.', 'Alcance a faixa de Poder Ligado ao Sangue.', 'tier', '', 2, 0, 8, 0),
    ('calamity', 'Calamity', 'Calamidade', 'Reach the Power Level tier Calamity.', 'Alcance a faixa de Poder Calamidade.', 'tier', '', 4, 0, 20, 1),
    ('mythic', 'Mythic', 'Mítico', 'Reach the Power Level tier Mythic.', 'Alcance a faixa de Poder Mítico.', 'tier', '', 5, 0, 40, 1),
    ('apprentice_of_arts', 'Student of Arts', 'Estudante das Artes', 'Master one art to the Paragon rank.', 'Domine uma arte até o posto Paragon.', 'mastered', '', 1, 0, 8, 0),
    ('master_of_arts', 'Master of Arts', 'Mestre das Artes', 'Master five arts to the Paragon rank.', 'Domine cinco artes até o posto Paragon.', 'mastered', '', 5, 0, 20, 1),
    ('thousand_casts', 'Thousand Casts', 'Mil Lançamentos', 'Cast arts one thousand times.', 'Lance artes mil vezes.', 'casts', '', 1000, 0, 15, 0),
    ('glyphwright', 'Glyphwright', 'Escrivão de Glifos', 'Carry six glyphs on your arts at once.', 'Leve seis glifos nas suas artes ao mesmo tempo.', 'glyphs', '', 6, 0, 10, 1),
    ('doctrine_sworn', 'Doctrine Sworn', 'Doutrina Jurada', 'Choose a doctrine at every tier.', 'Escolha uma doutrina em cada faixa.', 'doctrine', '', 3, 0, 15, 1),
    ('perfect_pitch', 'Perfect Pitch', 'Ouvido Absoluto', 'Bring a spoke into full resonance (four points).', 'Leve uma linha à ressonância plena (quatro pontos).', 'resonance', '', 4, 0, 12, 1),
    ('paragon_ten', 'Paragon of Ten', 'Paragon de Dez', 'Reach Paragon rank 10.', 'Alcance o posto Paragon 10.', 'paragon', '', 10, 0, 15, 0),
    ('paragon_sixty', 'Paragon of Sixty', 'Paragon de Sessenta', 'Reach Paragon rank 60.', 'Alcance o posto Paragon 60.', 'paragon', '', 60, 0, 60, 1),
    ('torment_one', 'Into the Fire', 'No Fogo', 'Kill a boss or a Nemesis in Torment I.', 'Mate um chefe ou Nêmesis no Tormento I.', 'torment', '', 1, 0, 15, 0),
    ('torment_five', 'Tempered', 'Temperado', 'Kill a boss or a Nemesis in Torment V.', 'Mate um chefe ou Nêmesis no Tormento V.', 'torment', '', 5, 0, 30, 1),
    ('torment_ten', 'Unbroken in Fire', 'Intacto no Fogo', 'Kill a boss or a Nemesis in Torment X.', 'Mate um chefe ou Nêmesis no Tormento X.', 'torment', '', 10, 0, 80, 1),
]
KINDS = {'kills', 'bosses', 'flawless_boss', 'flawless_nemesis', 'nemesis', 'gehena_day', 'thread', 'streak', 'streak30', 'dim', 'elites', 'level', 'tier',
         'mastered', 'casts', 'glyphs', 'doctrine', 'resonance', 'paragon', 'torment'}

UI = [  # interface text of the Path screen: (English, pt_br); the keys are computed by tools/i18n.py from the Java source, these are only the data-side words
]


def stat_ok(name):
    return name in {'HEALTH', 'DAMAGE', 'RANGED', 'CRIT_CHANCE', 'CRIT_DAMAGE', 'ARMOR', 'TOUGHNESS', 'SPEED', 'ATTACK_SPEED', 'LIFESTEAL', 'ENERGY_CAP',
                    'ENERGY_REGEN', 'ART_POWER', 'COOLDOWN', 'REGEN', 'KNOCKBACK'}


def build():
    doctrines = {'levels': DOCTRINE_LEVELS, 'cost': DOCTRINE_COST, 'pacts': {}}
    en, pt = {}, {}
    for pact, tiers in D.items():
        out = []
        for t, opts in enumerate(tiers):
            row = []
            for (i, ne, np_, te, tp, stats) in opts:
                opt = {'id': i, 'stats': stats}
                en['noctis.prog.doc.%s.name' % i], pt['noctis.prog.doc.%s.name' % i] = ne, np_
                en['noctis.prog.doc.%s.text' % i], pt['noctis.prog.doc.%s.text' % i] = te, tp
                if t > 0:   # tiers II and III carry a verb: the card says what it does, and the numbers beside it are smaller
                    opt['stats'] = {k: int(v * VERB_STATS) if float(v * VERB_STATS).is_integer() else round(v * VERB_STATS, 1) for k, v in stats.items()}
                    vn, vnp, line, linep, full, fullp, trigger, num = VERBS[i]
                    opt['verb'] = {'trigger': trigger, **num}
                    en['noctis.prog.doc.%s.text' % i], pt['noctis.prog.doc.%s.text' % i] = line, linep
                    en['noctis.prog.verb.%s.name' % i], pt['noctis.prog.verb.%s.name' % i] = vn, vnp
                    en['noctis.prog.verb.%s.text' % i], pt['noctis.prog.verb.%s.text' % i] = full, fullp
                row.append(opt)
            out.append(row)
        doctrines['pacts'][str(pact)] = out
    glyphs = {'ranks': GLYPH_RANKS, 'rebind': GLYPH_REBIND, 'list': []}
    for (i, ne, np_, te, tp, kinds, num) in GLYPHS:
        glyphs['list'].append({'id': i, 'kinds': kinds, **num})
        en['noctis.prog.glyph.%s.name' % i], pt['noctis.prog.glyph.%s.name' % i] = ne, np_
        en['noctis.prog.glyph.%s.text' % i], pt['noctis.prog.glyph.%s.text' % i] = te, tp
    feats = []
    for (i, ne, np_, te, tp, kind, key, target, pts, ren, titled) in F:
        feats.append({'id': i, 'kind': kind, 'key': key, 'target': target, 'points': pts, 'renown': ren, 'title': bool(titled)})
        en['noctis.prog.feat.%s.name' % i], pt['noctis.prog.feat.%s.name' % i] = ne, np_
        en['noctis.prog.feat.%s.text' % i], pt['noctis.prog.feat.%s.text' % i] = te, tp
    ranks = []
    for n, (need, ne, np_, hue, pts) in enumerate(RANKS):
        ranks.append({'need': need, 'hue': hue, 'points': pts})
        en['noctis.prog.rank.%d' % n], pt['noctis.prog.rank.%d' % n] = ne, np_
    tracks = []
    for (i, ne, np_, stat, per) in TRACKS:
        tracks.append({'id': i, 'stat': stat, 'per': per})
        en['noctis.prog.track.%s' % i], pt['noctis.prog.track.%s' % i] = ne, np_
    meta = {'ranks': ranks, 'tracks': tracks, 'paragon': PARAGON, 'torment': TORMENT, 'renown': RENOWN,
            'resonance': {'threshold': RESONANCE['threshold'], 'top': RESONANCE['top'],
                          'spokes': [{'stat': s, 'values': v} for s, v in RESONANCE['spokes']]}, 'gearTags': GEAR_TAGS}
    return doctrines, glyphs, {'feats': feats}, meta, en, pt


def check(doctrines, glyphs, feats, meta):
    bad = []
    for pact, tiers in doctrines['pacts'].items():
        assert len(tiers) == 3
        for t, row in enumerate(tiers):
            assert len(row) == 3, (pact, t)
            for o in row:
                for s, v in o['stats'].items():
                    if not stat_ok(s):
                        bad.append('unknown stat %s in %s' % (s, o['id']))
                up = sum(1 for v in o['stats'].values() if v > 0)
                down = sum(1 for v in o['stats'].values() if v < 0)
                if down < 1:
                    bad.append('doctrine %s has no price' % o['id'])
                if up < 1:
                    bad.append('doctrine %s gives nothing' % o['id'])
    for tiers in doctrines['pacts'].values():
        for t, row in enumerate(tiers):
            for o in row:
                if (t > 0) != ('verb' in o):
                    bad.append('doctrine %s: a verb belongs to tiers II and III' % o['id'])
    for i, v in VERBS.items():
        for line in v[2:4]:
            if len(line) > 80:
                bad.append('verb %s: card line too long (%d)' % (i, len(line)))
    ids = [o['id'] for t in doctrines['pacts'].values() for r in t for o in r]
    if len(set(ids)) != len(ids):
        bad.append('duplicate doctrine id')
    fids = [f['id'] for f in feats['feats']]
    if len(set(fids)) != len(fids):
        bad.append('duplicate feat id')
    for f in feats['feats']:
        if f['kind'] not in KINDS:
            bad.append('feat %s: unknown kind %s' % (f['id'], f['kind']))
    pts = sum(f['points'] for f in feats['feats']) + sum(r['points'] for r in meta['ranks'])
    if pts > meta['renown']['bonusPointCap']:
        bad.append('feat and rank points %d exceed the cap %d' % (pts, meta['renown']['bonusPointCap']))
    for g in glyphs['list']:
        if g['kinds'] not in ('A', 'B'):
            bad.append('glyph %s kinds' % g['id'])
    return bad, pts


def write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=False)
        f.write('\n')


def merge_lang(code, add):
    path = os.path.join(LANG, code + '.json')
    with open(path, encoding='utf8') as f:
        d = json.load(f)
    d = {k: v for k, v in d.items() if not k.startswith('noctis.prog.')}
    d.update(add)
    with open(path, 'w', encoding='utf8', newline='\n') as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + '\n')


def main():
    doctrines, glyphs, feats, meta, en, pt = build()
    bad, pts = check(doctrines, glyphs, feats, meta)
    if bad:
        print('\n'.join(bad))
        sys.exit(1)
    if '--check' in sys.argv:
        print('prog_data: ok (%d doctrines, %d glyphs, %d feats paying %d Web points, %d keys)' % (27, len(glyphs['list']), len(feats['feats']), pts, len(en)))
        return
    write(os.path.join(OUT, 'doctrines.json'), doctrines)
    write(os.path.join(OUT, 'glyphs.json'), glyphs)
    write(os.path.join(OUT, 'feats.json'), feats)
    write(os.path.join(OUT, 'meta.json'), meta)
    merge_lang('en_us', en)
    merge_lang('pt_br', pt)
    print('prog_data: wrote %d files and %d keys per language (feat and rank points %d)' % (4, len(en), pts))


if __name__ == '__main__':
    main()
