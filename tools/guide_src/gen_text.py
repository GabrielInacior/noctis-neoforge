# Texts used by tools/guide_build.py for the categories, the checklist milestones and the generated pages
# (bloodlines, bestiary). Every text is (English, Brazilian Portuguese). Hand-written pages live in the .txt files.

CAT = {
    'start': ('Getting Started', 'Primeiros passos'),
    'pacts': ('The Three Pacts', 'Os três pactos'),
    'bloodlines': ('Bloodlines', 'Linhagens'),
    'lore': ('Lore: The Compact', 'Lore: o Pacto'),
    'progress': ('Progression', 'Progressão'),
    'web': ('The Blood Web', 'A Teia de Sangue'),
    'arts': ('Arts, Forms and Mastery', 'Artes, formas e maestria'),
    'rites': ('Rites and Alchemy', 'Ritos e alquimia'),
    'gear': ('Gear and Smithing', 'Equipamento e forja'),
    'ores': ('Ores and Materials', 'Minérios e materiais'),
    'world': ('Dimensions', 'Dimensões'),
    'structures': ('Structures', 'Estruturas'),
    'factions': ('Factions and Society', 'Facções e sociedade'),
    'bosses': ('Bosses', 'Chefes'),
    'bestiary_ow': ('Bestiary: Overworld', 'Bestiário: Superfície'),
    'bestiary_limiar': ('Bestiary: Threshold', 'Bestiário: Limiar'),
    'bestiary_gehena': ('Bestiary: Gehena', 'Bestiário: Gehena'),
    'building': ('Building and Decor', 'Construção e decoração'),
    'farming': ('Farming and Plants', 'Cultivo e plantas'),
    'reference': ('Commands, Controls and FAQ', 'Comandos, controles e perguntas'),
}

CAT_SUMMARY = {
    'start': ('Your first night, the controls and the first relic.', 'Sua primeira noite, os controles e a primeira relíquia.'),
    'pacts': ('Vampire, werewolf or hunter: what each one gives and costs.', 'Vampiro, lobisomem ou caçador: o que cada um dá e cobra.'),
    'bloodlines': ('The thirteen bloodlines sworn on top of a pact.', 'As treze linhagens juradas sobre um pacto.'),
    'lore': ('The story explained: the Firsts, the Compact, the Hall, the Elders and the Cracking, and where each shows in play.', 'A história explicada: os Primeiros, o Pacto, o Salão, os Anciãos e a Rachadura, e onde cada um aparece no jogo.'),
    'progress': ('Blood Levels, stages and the road from the first night to the Seraph.', 'Níveis de Sangue, estágios e o caminho da primeira noite até o Serafim.'),
    'web': ('Spend points on attributes, passives, arts and forms.', 'Gaste pontos em atributos, passivas, artes e formas.'),
    'arts': ('How arts are cast, the common arts of each pact, forms and mastery.', 'Como as artes são lançadas, as artes comuns de cada pacto, formas e maestria.'),
    'rites': ('Pact Altar rites, trials and the three alchemy stations.', 'Ritos do Altar do Pacto, provações e as três estações de alquimia.'),
    'gear': ('Five tiers, smithing, runes, sockets and amulets.', 'Cinco níveis, forja, runas, encaixes e amuletos.'),
    'ores': ('Where every ore and rare material comes from.', 'De onde vem cada minério e material raro.'),
    'world': ('The Overworld, the Threshold, the Nether, the End and Gehena.', 'A Superfície, o Limiar, o Nether, o End e Gehena.'),
    'structures': ('Every town, castle, crypt and dungeon worth finding.', 'Cada cidade, castelo, cripta e masmorra que vale encontrar.'),
    'factions': ('Nine factions, their people, grudges, bounties and peace.', 'Nove facções, sua gente, rancores, recompensas e paz.'),
    'bosses': ('Every boss: where, when, how to win and what it drops.', 'Cada chefe: onde, quando, como vencer e o que solta.'),
    'bestiary_ow': ('Creatures that stalk the Overworld.', 'Criaturas que rondam a Superfície.'),
    'bestiary_limiar': ('Spirits that live only in the Threshold.', 'Espíritos que vivem apenas no Limiar.'),
    'bestiary_gehena': ('The native horrors of Gehena.', 'Os horrores nativos de Gehena.'),
    'building': ('Furniture, lamps, stained glass and coffins.', 'Móveis, lâmpadas, vitrais e caixões.'),
    'farming': ('Crops, flowers and brewing plants of the night.', 'Plantações, flores e plantas de poções da noite.'),
    'reference': ('Keys, commands, settings and answers to common questions.', 'Teclas, comandos, ajustes e respostas às dúvidas comuns.'),
}

# Titles of the categories in the seven other languages (the rest of the Guide falls back to English there).
CAT_OTHER = {
    'start': {'es_es': 'Primeros pasos', 'fr_fr': 'Premiers pas', 'de_de': 'Erste Schritte', 'it_it': 'Primi passi', 'ru_ru': 'Первые шаги', 'zh_cn': '入门', 'ja_jp': 'はじめに'},
    'pacts': {'es_es': 'Los tres pactos', 'fr_fr': 'Les trois pactes', 'de_de': 'Die drei Pakte', 'it_it': 'I tre patti', 'ru_ru': 'Три пакта', 'zh_cn': '三大契约', 'ja_jp': '三つの契約'},
    'bloodlines': {'es_es': 'Linajes', 'fr_fr': 'Lignées', 'de_de': 'Blutlinien', 'it_it': 'Stirpi', 'ru_ru': 'Родословные', 'zh_cn': '血脉', 'ja_jp': '血統'},
    'lore': {'es_es': 'Lore: el Pacto', 'fr_fr': 'Histoire : le Pacte', 'de_de': 'Lore: der Pakt', 'it_it': 'Lore: il Patto', 'ru_ru': 'Предание: Договор', 'zh_cn': '背景：盟约', 'ja_jp': '伝承：盟約'},
    'progress': {'es_es': 'Progresión', 'fr_fr': 'Progression', 'de_de': 'Fortschritt', 'it_it': 'Progressione', 'ru_ru': 'Прогресс', 'zh_cn': '进度', 'ja_jp': '進行'},
    'web': {'es_es': 'La Red de Sangre', 'fr_fr': 'La Toile de sang', 'de_de': 'Das Blutnetz', 'it_it': 'La Rete di Sangue', 'ru_ru': 'Кровавая паутина', 'zh_cn': '血网', 'ja_jp': '血の網'},
    'arts': {'es_es': 'Artes, formas y maestría', 'fr_fr': 'Arts, formes et maîtrise', 'de_de': 'Künste, Formen und Meisterschaft', 'it_it': 'Arti, forme e maestria', 'ru_ru': 'Искусства, формы и мастерство', 'zh_cn': '秘术、形态与精通', 'ja_jp': '秘術・変身・熟練'},
    'rites': {'es_es': 'Ritos y alquimia', 'fr_fr': 'Rites et alchimie', 'de_de': 'Riten und Alchemie', 'it_it': 'Riti e alchimia', 'ru_ru': 'Обряды и алхимия', 'zh_cn': '仪式与炼金', 'ja_jp': '儀式と錬金術'},
    'gear': {'es_es': 'Equipo y forja', 'fr_fr': 'Équipement et forge', 'de_de': 'Ausrüstung und Schmiede', 'it_it': 'Equipaggiamento e forgia', 'ru_ru': 'Снаряжение и ковка', 'zh_cn': '装备与锻造', 'ja_jp': '装備と鍛冶'},
    'ores': {'es_es': 'Minerales y materiales', 'fr_fr': 'Minerais et matériaux', 'de_de': 'Erze und Materialien', 'it_it': 'Minerali e materiali', 'ru_ru': 'Руды и материалы', 'zh_cn': '矿石与材料', 'ja_jp': '鉱石と素材'},
    'world': {'es_es': 'Dimensiones', 'fr_fr': 'Dimensions', 'de_de': 'Dimensionen', 'it_it': 'Dimensioni', 'ru_ru': 'Измерения', 'zh_cn': '维度', 'ja_jp': 'ディメンション'},
    'structures': {'es_es': 'Estructuras', 'fr_fr': 'Structures', 'de_de': 'Bauwerke', 'it_it': 'Strutture', 'ru_ru': 'Постройки', 'zh_cn': '建筑', 'ja_jp': '建造物'},
    'factions': {'es_es': 'Facciones y sociedad', 'fr_fr': 'Factions et société', 'de_de': 'Fraktionen und Gesellschaft', 'it_it': 'Fazioni e società', 'ru_ru': 'Фракции и общество', 'zh_cn': '派系与社会', 'ja_jp': '勢力と社会'},
    'bosses': {'es_es': 'Jefes', 'fr_fr': 'Boss', 'de_de': 'Bosse', 'it_it': 'Boss', 'ru_ru': 'Боссы', 'zh_cn': '首领', 'ja_jp': 'ボス'},
    'bestiary_ow': {'es_es': 'Bestiario: Mundo Superior', 'fr_fr': 'Bestiaire : Overworld', 'de_de': 'Bestiarium: Oberwelt', 'it_it': 'Bestiario: Overworld', 'ru_ru': 'Бестиарий: Верхний мир', 'zh_cn': '图鉴：主世界', 'ja_jp': '図鑑：オーバーワールド'},
    'bestiary_limiar': {'es_es': 'Bestiario: Umbral', 'fr_fr': 'Bestiaire : Seuil', 'de_de': 'Bestiarium: Schwelle', 'it_it': 'Bestiario: Soglia', 'ru_ru': 'Бестиарий: Порог', 'zh_cn': '图鉴：界门', 'ja_jp': '図鑑：境界'},
    'bestiary_gehena': {'es_es': 'Bestiario: Gehena', 'fr_fr': 'Bestiaire : Géhenne', 'de_de': 'Bestiarium: Gehena', 'it_it': 'Bestiario: Gehena', 'ru_ru': 'Бестиарий: Геена', 'zh_cn': '图鉴：盖赫纳', 'ja_jp': '図鑑：ゲヘナ'},
    'building': {'es_es': 'Construcción y decoración', 'fr_fr': 'Construction et décoration', 'de_de': 'Bauen und Dekor', 'it_it': 'Costruzione e decorazione', 'ru_ru': 'Строительство и декор', 'zh_cn': '建造与装饰', 'ja_jp': '建築と装飾'},
    'farming': {'es_es': 'Cultivo y plantas', 'fr_fr': 'Culture et plantes', 'de_de': 'Anbau und Pflanzen', 'it_it': 'Coltivazione e piante', 'ru_ru': 'Земледелие и растения', 'zh_cn': '种植与植物', 'ja_jp': '栽培と植物'},
    'reference': {'es_es': 'Comandos, controles y FAQ', 'fr_fr': 'Commandes, touches et FAQ', 'de_de': 'Befehle, Steuerung und FAQ', 'it_it': 'Comandi, controlli e FAQ', 'ru_ru': 'Команды, управление и FAQ', 'zh_cn': '指令、按键与常见问题', 'ja_jp': 'コマンド・操作・FAQ'},
}
import titles_other as _t
UI_OTHER = {'noctis.guide.%s.title' % _id: _tr for _id, _tr in _t.TITLES.items()}

# Checklist milestones: label and the hint shown when it is the next step.
MILESTONES = {
    'atlas': (('Open the Noctis Atlas', 'Abrir o Atlas de Noctis'), ('You start with one. Right-click it to read the Guide.', 'Você começa com um. Clique com o botão direito para ler o Guia.')),
    'pact': (('Bind a pact', 'Firmar um pacto'), ('Craft a Crimson Chalice, a Moon Fang or a Dawn Medallion and use it.', 'Fabrique um Cálice Carmesim, uma Presa Lunar ou uma Medalha da Aurora e use-o.')),
    'oath': (('Swear a bloodline oath', 'Fazer o juramento de uma linhagem'), ('Walk the Hall of Oaths and use an altar, or craft and use an Oath.', 'Percorra o Salão dos Juramentos e use um altar, ou fabrique e use um Juramento.')),
    'seal': (('Take a Seal (Blood Level 2)', 'Obter um Selo (Nível de Sangue 2)'), ('Use the Atlas on the pattern at the Threshold chapel or stone circle.', 'Use o Atlas no padrão da capela ou do círculo de pedras do Limiar.')),
    'rite': (('Perform a rite at a Pact Altar', 'Realizar um rito em um Altar do Pacto'), ('Drop the offerings, light the candles and use the Atlas on the altar.', 'Jogue as oferendas, acenda as velas e use o Atlas no altar.')),
    'form': (('Transform for the first time', 'Transformar-se pela primeira vez'), ('Use the Transform key with 30 energy.', 'Use a tecla de transformar com 30 de energia.')),
    'signature': (('Use your bloodline signature art', 'Usar a arte assinatura da sua linhagem'), ('Equip it in the Art Library (K, Arts tab) and cast it from the wheel.', 'Equipe-a na Biblioteca de Artes (K, aba Artes) e lance-a pela roda.')),
    'trial': (('Win a Trial (Blood Level 6)', 'Vencer uma Provação (Nível de Sangue 6)'), ('Trial rites call the Gorged One, Fenrath or Kael.', 'Os ritos de Provação chamam o Empanturrado, Fenrath ou Kael.')),
    'stage2': (('Reach Stage II (Blood Level 8)', 'Alcançar o Estágio II (Nível de Sangue 8)'), ('Needs Blood Level 8 and one Trial victory.', 'Exige Nível de Sangue 8 e uma vitória em Provação.')),
    'elder': (('Defeat an Elder (Blood Level 18)', 'Derrotar um Ancião (Nível de Sangue 18)'), ('Challenge rites call Maren, Hrodulf or Aldric.', 'Os ritos de Desafio chamam Maren, Hrodulf ou Aldric.')),
    'sovereigns': (('Defeat the three Sovereigns (Blood Level 28)', 'Derrotar os três Soberanos (Nível de Sangue 28)'), ('Use an Eye of Ender on a Pact Altar in the Threshold with a clan mineral in your offhand.', 'Use um Olho de Ender em um Altar do Pacto no Limiar com um mineral do clã na mão secundária.')),
    'stage3': (('Reach Stage III', 'Alcançar o Estágio III'), ('Needs Blood Level 28 and all three Sovereigns.', 'Exige Nível de Sangue 28 e os três Soberanos.')),
    'vharn': (('Attune the key in the Nether (Vharn)', 'Sintonizar a chave no Nether (Vharn)'), ('Defeat Vharn with the Rite of Cinders, then use the Pilgrim Key with the Cinder Heart in your offhand.', 'Derrote Vharn com o Rito das Cinzas e use a Chave do Peregrino com o Coração de Cinzas na mão secundária.')),
    'nyx': (('Attune the key in the End (Nyx)', 'Sintonizar a chave no End (Nyx)'), ('Defeat Nyx with the Rite of the Void, then use the key with the Void Eye in your offhand.', 'Derrote Nyx com o Rito do Vazio e use a chave com o Olho do Vazio na mão secundária.')),
    'gehena': (('Cross the Crimson Gate (Blood Level 55)', 'Atravessar o Portal Carmesim (Nível de Sangue 55)'), ('Light a Profane Obsidian frame with the attuned key.', 'Acenda uma moldura de Obsidiana Profana com a chave sintonizada.')),
    'kings': (('Defeat the three Kings of Gehena (Blood Level 70)', 'Derrotar os três Reis de Gehena (Nível de Sangue 70)'), ('Offer an Eye of Ender at a Pact Altar in Gehena with the local gem in your offhand.', 'Ofereça um Olho de Ender em um Altar do Pacto em Gehena com a gema local na mão secundária.')),
    'seraph': (('Defeat the Hollow Seraph (Blood Level 90)', 'Derrotar o Serafim Oco (Nível de Sangue 90)'), ('Perform the Rite of Ascension in Gehena.', 'Realize o Rito da Ascensão em Gehena.')),
    'feed': (('Feed on a creature', 'Alimentar-se de uma criatura'), ('Vampires: sneak and use an animal or villager with an empty hand.', 'Vampiros: agache e use um animal ou aldeão com a mão vazia.')),
    'coffin': (('Sleep in a coffin', 'Dormir em um caixão'), ('Place a coffin and use it to sleep through the day.', 'Coloque um caixão e use-o para dormir durante o dia.')),
    'rune': (('Carve a rune', 'Entalhar uma runa'), ('Craft a Blank Rune and socket one into gear.', 'Fabrique uma Runa em Branco e encaixe uma em um equipamento.')),
    'alchemy': (('Brew at an alchemy station', 'Preparar algo em uma estação de alquimia'), ('Try the Blood Press, the cauldron or the bench.', 'Experimente a Prensa de Sangue, o caldeirão ou a bancada.')),
    'contract': (('Complete a contract', 'Cumprir um contrato'), ('Talk to a faction noble and take a contract.', 'Fale com um nobre de facção e aceite um contrato.')),
    'bounty': (('Claim a bounty', 'Receber uma recompensa'), ('Defeat a bounty hunter or a marked target.', 'Derrote um caçador de recompensas ou um alvo marcado.')),
    'thrall': (('Bind a Thrall', 'Prender um Servo'), ('Vampires: the Rite of Binding on a villager.', 'Vampiros: o Rito da Ligação em um aldeão.')),
    'anvil': (('Upgrade gear at the smithing table', 'Melhorar equipamento na mesa de forja'), ('Use an upgrade template, a piece and its material.', 'Use um molde de melhoria, uma peça e o material dela.')),
    'amulet': (('Wear an amulet', 'Usar um amuleto'), ('Equip a charm in a curio slot.', 'Equipe um amuleto em um espaço de curiosidade.')),
    'keystone': (('Learn a keystone in the Blood Web', 'Aprender uma pedra-chave na Teia de Sangue'), ('Reach the outer ring of a spoke in the Web.', 'Chegue ao anel externo de um raio da Teia.')),
}

SHOT_HOW = {
    'shot_altar': 'Place a Pact Altar with 4 candles on a flat world, run `./gradlew.bat runClient -PnoctisPreview` (flat architecture run) and crop the altar at F1 with the camera 3 blocks away.',
    'shot_crimson_frame': 'Build a frame of Profane Obsidian (2 wide, 3 tall) in a flat world with `/setblock` and capture with F1, camera 6 blocks away, at dusk (`/time set 13000`).',
}
for _n in ('gorged_one', 'fenrath', 'kael', 'maren', 'hrodulf', 'aldric', 'bjarnulf', 'vharn', 'nyx', 'seraph'):
    SHOT_HOW['shot_boss_' + _n] = 'Preview scene `arenas` (or `bossprops` for the attack props): `./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=arenas`; take the shot from `run/screenshots/` and crop to a 16:9 view of the arena with the boss in the middle.'

FIEND_SUMMARY = ('Where it lives, what it does, how hard it hits and what it drops.', 'Onde vive, o que faz, quanto bate e o que solta.')
BL_CAP = ('The oath portrait of the Hall of Oaths.', 'O retrato do juramento no Salão dos Juramentos.')
H_PLAY = ('How it plays', 'Como se joga')
H_ARTS = ('Arts of this bloodline', 'Artes desta linhagem')
H_GEAR = ('Oath, weapon and armour', 'Juramento, arma e armadura')
BL_GEAR = (
    'The Oath is a one-use book: craft it, use it as a bound member of the pact and the bloodline is yours (the Hall of Oaths does the same without the item). The armour set and the signature weapon climb five tiers, from Initiate to Eternal. See [[gear_ladder|the gear ladder]].',
    'O Juramento é um livro de uso único: fabrique-o e use-o como membro do pacto para ter a linhagem (o Salão dos Juramentos faz o mesmo sem o item). O conjunto de armadura e a arma assinatura sobem cinco níveis, de Iniciado a Eterno. Veja [[gear_ladder|a escada de equipamento]].',
)

BL_SUMMARY = {
    'vesper': ('The aristocrat duelist who heals by hurting.', 'O duelista aristocrata que se cura ferindo.'),
    'strigoi': ('The invisible ambusher of the swamps.', 'O emboscador invisível dos pântanos.'),
    'lilin': ('The blood sorceress with cheap arts and night sight.', 'A feiticeira de sangue com artes baratas e visão noturna.'),
    'draugr': ('The living wall that does not stay dead.', 'A muralha viva que não fica morta.'),
    'frost': ('The warrior wolf of the long winter.', 'O lobo guerreiro do longo inverno.'),
    'moonhowl': ('The pack runner that fights beside spirit wolves.', 'O corredor de matilha que luta ao lado de lobos espirituais.'),
    'bloodmaw': ('The berserker that feeds on kills.', 'O berserker que se alimenta de mortes.'),
    'thornhide': ('The druid who roots and heals.', 'O druida que prende e cura.'),
    'dawn': ('The knight of the sun, hard on the undead.', 'O cavaleiro do sol, duro com os mortos-vivos.'),
    'gunwarden': ('The silver marksman.', 'O atirador de prata.'),
    'arcanum': ('The hermetic caster with seeking sigils.', 'O conjurador hermético de sigilos teleguiados.'),
    'nightblade': ('The assassin who strikes from behind.', 'O assassino que ataca por trás.'),
    'bjorn': ('The Jarl of the hold, a bear among wolves.', 'O Jarl da fortaleza, um urso entre lobos.'),
}

BL_TEXT = {
    'vesper': [(
        'A melee duelist that heals by hurting. Every blow steals 5% of its damage as health, and the signature art, Reap, sweeps a 5-block arc for 6 damage and returns 1 HP for each foe it touches. A full armour set raises the lifesteal with the tier of the pieces. The weapon is the Crimson Scythe.',
        'Um duelista corpo a corpo que se cura ferindo. Cada golpe rouba 5% do dano como vida, e a arte assinatura, Ceifar, varre um arco de 5 blocos com 6 de dano e devolve 1 de vida por inimigo atingido. Um conjunto completo de armadura aumenta o roubo de vida conforme o nível das peças. A arma é a Crimson Scythe.')],
    'strigoi': [(
        'The ambusher. Sneak in darkness to turn invisible, wither whatever you hit and shrug off poison. Swarm bursts you into bats: it blinds and withers everything ahead, then hides you for 4 seconds. A full set lengthens the invisibility and deepens the wither. The weapon is the Carrion Sickle.',
        'O emboscador. Agache no escuro para ficar invisível, resseque tudo o que atingir e ignore o veneno. Enxame explode você em morcegos: cega e resseca tudo à frente e depois o esconde por 4 segundos. Um conjunto completo prolonga a invisibilidade e aprofunda o ressecamento. A arma é a Carrion Sickle.')],
    'lilin': [(
        'The blood sorceress. +20 Blood capacity, every art costs 3 less and night vision never fades. Blood Bolt hurls a bolt for 9 damage that returns 3 health to you, and a full set restores 2 Blood with each art. The weapon is the Hemomancer Staff.',
        'A feiticeira de sangue. +20 de capacidade de Sangue, toda arte custa 3 a menos e a visão noturna nunca some. Dardo de Sangue lança um projétil de 9 de dano que devolve 3 de vida a você, e um conjunto completo restaura 2 de Sangue a cada arte. A arma é a Hemomancer Staff.')],
    'draugr': [(
        'The living wall. +4 armor, +20% knockback resistance and half sun damage, at the price of being 5% slower. Grave Cleave drives a shockwave 8 blocks ahead for 8 damage and throws foes into the air. A full set adds more armor with every tier. The weapon is the Grave Greatsword.',
        'A muralha viva. +4 de armadura, +20% de resistência à repulsão e metade do dano do sol, ao custo de ser 5% mais lento. Corte Sepulcral lança uma onda de choque 8 blocos à frente com 8 de dano e arremessa os inimigos ao ar. Um conjunto completo soma mais armadura a cada nível. A arma é a Grave Greatsword.')],
    'frost': [(
        'The warrior wolf. Every hit slows the target and freezing cannot hurt you. Lunge dashes you forward and your next hit within 3 seconds deals 6 more. A full set adds damage while you are wounded. The weapon is the Moonclaw.',
        'O lobo guerreiro. Cada golpe retarda o alvo e o congelamento não o fere. Investida lança você para a frente e seu próximo golpe em até 3 segundos causa 6 a mais. Um conjunto completo soma dano enquanto você está ferido. A arma é a Moonclaw.')],
    'moonhowl': [(
        'The pack runner. At night you are 15% faster and jump higher. Spirit Pack calls two spirit wolves that fight beside you for 30 seconds, and a full set makes them last longer. The weapon is the Moonhowl Glaive.',
        'O corredor de matilha. À noite você é 15% mais rápido e pula mais alto. Matilha Espiritual chama dois lobos espirituais que lutam ao seu lado por 30 segundos, e um conjunto completo os faz durar mais. A arma é a Moonhowl Glaive.')],
    'bloodmaw': [(
        'The berserker. +3 damage below half health and every kill heals 2 HP. Bloodlust grants Strength II and 20% lifesteal for 6 seconds, but you take 20% more damage. A full set makes kills heal more. The weapon is the Ripper Cleaver.',
        'O berserker. +3 de dano abaixo da metade da vida e cada morte cura 2 de vida. Sede de Sangue concede Força II e 20% de roubo de vida por 6 segundos, mas você sofre 20% a mais de dano. Um conjunto completo faz as mortes curarem mais. A arma é a Ripper Cleaver.')],
    'thornhide': [(
        'The druid. You regenerate on grass and moss, your hits entangle and poison cannot hurt you. Bramble Snare roots every monster within 6 blocks for 3 seconds and heals you 4 HP. A full set strengthens the regeneration. The weapon is the Thornroot Staff.',
        'O druida. Você se regenera na grama e no musgo, seus golpes enredam e o veneno não o fere. Armadilha de Sarças prende todo monstro em 6 blocos por 3 segundos e cura 4 de vida. Um conjunto completo fortalece a regeneração. A arma é a Thornroot Staff.')],
    'dawn': [(
        'The knight of the sun. +3 damage against the undead and clan guards take 15% more from your blows. Sunbolt fires a ray for 7 damage that ignites and reveals. A full set cuts the damage you take from monsters. The weapon is the Sunlance.',
        'O cavaleiro do sol. +3 de dano contra mortos-vivos e os guardas de clã sofrem 15% a mais dos seus golpes. Raio Solar dispara um feixe de 7 de dano que incendeia e revela. Um conjunto completo reduz o dano que você sofre de monstros. A arma é a Sunlance.')],
    'gunwarden': [(
        'The marksman. Projectiles deal 30% more damage and crossbows reload faster. Silver Shot fires a silver ball for 12 damage, 18 against vampires and werewolves, and uses Silver Shot ammunition (two silver nuggets and gunpowder make eight). A full set speeds up firearms. The weapon is the Silver Flintlock.',
        'O atirador. Projéteis causam 30% a mais de dano e bestas recarregam mais rápido. Tiro de Prata dispara uma bala de prata com 12 de dano, 18 contra vampiros e lobisomens, e usa munição Bala de Prata (duas pepitas de prata e pólvora fazem oito). Um conjunto completo acelera as armas de fogo. A arma é a Silver Flintlock.')],
    'arcanum': [(
        'The hermetic caster. Focus returns twice as fast and area arts reach 2 blocks farther. Arcane Volley looses three seeking sigils at the nearest monsters for 6 damage each. A full set makes arts cost less. The weapon is the Sigil Tome.',
        'O conjurador hermético. O Foco volta duas vezes mais rápido e as artes em área alcançam 2 blocos a mais. Salva Arcana lança três sigilos teleguiados nos monstros mais próximos, 6 de dano cada. Um conjunto completo faz as artes custarem menos. A arma é a Sigil Tome.')],
    'nightblade': [(
        'The assassin. Hits from behind deal 50% more and you move 5% faster. Shadowstep puts you behind the creature you look at, and your next hit within 3 seconds deals double. A full set makes backstabs hit harder. The weapon is the Twin Kukris.',
        'O assassino. Golpes pelas costas causam 50% a mais e você é 5% mais rápido. Passo Sombrio coloca você atrás da criatura que você olha, e seu próximo golpe em até 3 segundos causa o dobro. Um conjunto completo faz as facadas nas costas baterem mais forte. A arma é o par Twin Kukris.')],
    'bjorn': [(
        'The Jarl of the hold, the only werewolf line with a bear form. +3 hearts, 25% knockback resistance, and you mend while nobody has struck you for 8 seconds; hits above 80% health land 2 harder. Shieldwall plants your feet: less damage for 5 seconds, a ward of 4 hearts and everything within 5 blocks hurled back. The weapon is the Skullsplitter Greataxe.',
        'O Jarl da fortaleza, a única linhagem de lobisomem com forma de urso. +3 corações, 25% de resistência à repulsão, e você se recupera enquanto ninguém o atinge por 8 segundos; golpes acima de 80% da vida causam 2 a mais. Muralha de Escudos finca seus pés: menos dano por 5 segundos, uma proteção de 4 corações e tudo em 5 blocos é arremessado para trás. A arma é a Skullsplitter Greataxe.')],
}
