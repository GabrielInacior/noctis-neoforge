"""Descriptors, titles, subtitles and founding lines of the place-name generator, each with its Brazilian Portuguese
(docs/PLACE_NAMES.md). A pattern is (English, Portuguese[, flag]); %s is the proper noun, which is never translated.
Flags: none = the proper noun is a plain name; 'p' = the proper noun is a person's name; 'm' or 'f' = the proper noun is
a saint of that gender (so Portuguese can say Santo or Santa).
A kind with 't' may carry a title ("of the Ashen Court") after the name."""

D = 'de %s'


def K(noun_en, noun_pt, flags, *pats):
    return {'noun': [noun_en, noun_pt], 'flags': flags, 'pat': [list(p) for p in pats]}


def both(en_pre, pt_pre):
    """'X of %s' and '%s X' both read as pt_pre + de %s, the way a Brazilian map writes them."""
    return [(en_pre + ' of %s', pt_pre + ' ' + D), ('%s ' + en_pre, pt_pre + ' ' + D)]


def holy(en_pre, pt_pre):
    """A saint's house: Chapel of Saint %s with Santo or Santa."""
    return [(en_pre + ' of Saint %s', pt_pre + ' de Santo %s', 'm'), (en_pre + ' of Saint %s', pt_pre + ' de Santa %s', 'f'),
            ('Saint %s\'s ' + en_pre, pt_pre + ' de Santo %s', 'm'), ('Saint %s\'s ' + en_pre, pt_pre + ' de Santa %s', 'f')]


KINDS = {
    'hamlet': K('A hamlet', 'Um povoado', '', ('%s Hamlet', 'Povoado de %s'), ('Hamlet of %s', 'Povoado de %s'), ('%s', '%s'), ('%s Green', 'Povoado de %s'), ('%s\'s Rest', 'Pouso de %s', 'p')),
    'village': K('A village', 'Uma vila', '', ('%s Village', 'Vila de %s'), ('Village of %s', 'Vila de %s'), ('%s', '%s'), ('%s Steading', 'Vila de %s')),
    'town': K('A town', 'Um burgo', 't', ('%s Town', 'Burgo de %s'), ('Town of %s', 'Burgo de %s'), ('%s', '%s'), ('%s Market', 'Burgo de %s')),
    'city': K('A city', 'Uma cidade', 't', ('City of %s', 'Cidade de %s'), ('%s City', 'Cidade de %s'), ('%s', '%s')),
    'castle': K('A castle', 'Um castelo', 't', ('Castle %s', 'Castelo %s'), ('%s Castle', 'Castelo %s'), ('Castle of %s', 'Castelo de %s')),
    'keep': K('A keep', 'Uma fortaleza', 't', ('%s Keep', 'Fortaleza de %s'), ('Keep of %s', 'Fortaleza de %s'), ('%s Donjon', 'Torre de %s'), ('%s\'s Keep', 'Fortaleza de %s', 'p')),
    'hold': K('A hold', 'Um reduto', 't', *both('Hold', 'Reduto')),
    'fort': K('A fort', 'Um forte', '', ('Fort %s', 'Forte %s'), ('%s Fort', 'Forte %s'), ('%s Redoubt', 'Reduto %s')),
    'fortress': K('A fortress', 'Uma fortaleza', 't', *both('Fortress', 'Fortaleza'), ('Fort %s', 'Forte %s')),
    'citadel': K('A citadel', 'Uma cidadela', 't', *both('Citadel', 'Cidadela')),
    'palace': K('A palace', 'Um palácio', 't', *both('Palace', 'Palácio'), ('%s Court', 'Corte de %s')),
    'manor': K('A manor', 'Uma mansão', 't', ('%s Manor', 'Mansão %s'), ('Manor %s', 'Mansão %s'), ('%s House', 'Casa %s'), ('%s\'s Manor', 'Mansão de %s', 'p'), ('House %s', 'Casa de %s', 'p')),
    'court': K('A court', 'Uma corte', 't', *both('Court', 'Corte')),
    'cathedral': K('A cathedral', 'Uma catedral', 't', ('%s Cathedral', 'Catedral de %s'), ('Cathedral of %s', 'Catedral de %s'), ('The %s Minster', 'Catedral de %s'), *holy('Cathedral', 'Catedral')),
    'chapel': K('A chapel', 'Uma capela', '', ('%s Chapel', 'Capela de %s'), ('Chapel of %s', 'Capela de %s'), ('The Weeping Chapel of %s', 'A Capela Chorosa de %s'), *holy('Chapel', 'Capela'), ('%s\'s Chapel', 'Capela de %s', 'p')),
    'abbey': K('An abbey', 'Uma abadia', 't', ('%s Abbey', 'Abadia de %s'), ('Abbey of %s', 'Abadia de %s'), *holy('Abbey', 'Abadia')),
    'monastery': K('A monastery', 'Um mosteiro', 't', ('%s Monastery', 'Mosteiro de %s'), ('Monastery of %s', 'Mosteiro de %s'), *holy('Monastery', 'Mosteiro')),
    'hospice': K('A hospice', 'Um abrigo', '', ('%s Hospice', 'Abrigo de %s'), ('Hospice of %s', 'Abrigo de %s'), *holy('Hospice', 'Abrigo'), ('%s\'s Hospice', 'Abrigo de %s', 'p')),
    'shrine': K('A shrine', 'Um santuário', '', ('%s Shrine', 'Santuário de %s'), ('Shrine of %s', 'Santuário de %s'), *holy('Shrine', 'Santuário'), ('%s\'s Shrine', 'Santuário de %s', 'p')),
    'bastion': K('A bastion', 'Um bastião', 't', ('%s Bastion', 'Bastião de %s'), ('Bastion of %s', 'Bastião de %s'), ('%s Bulwark', 'Baluarte de %s')),
    'watchtower': K('A watchtower', 'Uma torre de vigia', '', ('%s Watch', 'Vigia de %s'), ('%s Watchtower', 'Torre de Vigia de %s'), ('Watch of %s', 'Vigia de %s'), ('%s\'s Rest', 'Pouso de %s', 'p')),
    'gate': K('A gate', 'Um portão', 't', ('%s Gate', 'Portão de %s'), ('Gate of %s', 'Portão de %s'), ('%s Gatehouse', 'Guarita de %s')),
    'pyre': K('A pyre', 'Uma pira', '', *both('Pyre', 'Pira'), ('%s\'s Pyre', 'Pira de %s', 'p')),
    'hideout': K('A hideout', 'Um esconderijo', '', ('%s Hideout', 'Esconderijo de %s'), ('%s Lair', 'Covil de %s'), ('%s Cellar', 'Porão de %s'), ('%s\'s Hideout', 'Esconderijo de %s', 'p')),
    'spire': K('A spire', 'Uma torre', 't', ('%s Spire', 'Torre de %s'), ('Spire of %s', 'Torre de %s'), ('%s Needle', 'Agulha de %s')),
    'observatory': K('An observatory', 'Um observatório', '', ('%s Observatory', 'Observatório de %s'), ('Observatory of %s', 'Observatório de %s'), ('%s Orrery', 'Observatório de %s')),
    'belfry': K('A belfry', 'Um campanário', '', *both('Belfry', 'Campanário'), ('%s Bell', 'Sino de %s')),
    'font': K('A blood font', 'Uma fonte de sangue', '', ('%s Font', 'Fonte de %s'), ('Font of %s', 'Fonte de %s'), ('%s Well', 'Poço de %s')),
    'caravan': K('A caravan camp', 'Uma caravana', '', ('%s Caravan', 'Caravana de %s'), ('%s Convoy', 'Comboio de %s'), ('Caravan of %s', 'Caravana de %s')),
    'camp': K('A camp', 'Um acampamento', '', ('%s Camp', 'Acampamento de %s'), ('Camp of %s', 'Acampamento de %s'), ('%s Encampment', 'Acampamento %s'), ('%s\'s Camp', 'Acampamento de %s', 'p')),
    'warcamp': K('A war camp', 'Um acampamento de guerra', '', ('%s Warcamp', 'Acampamento de Guerra de %s'), ('Warcamp of %s', 'Acampamento de Guerra de %s'), ('%s Muster', 'Ponto de Reunião de %s')),
    'den': K('A den', 'Uma toca', '', ('%s Den', 'Toca de %s'), ('Den of %s', 'Toca de %s'), ('%s Lair', 'Covil de %s'), ('%s\'s Den', 'Toca de %s', 'p')),
    'warren': K('A warren', 'Uma galeria', '', ('%s Warren', 'Galeria de %s'), ('Warren of %s', 'Galeria de %s'), ('%s Burrows', 'Tocas de %s')),
    'grove': K('A grove', 'Um bosque', '', ('%s Grove', 'Bosque de %s'), ('Grove of %s', 'Bosque de %s'), ('%s Thicket', 'Matagal de %s'), ('%s\'s Grove', 'Bosque de %s', 'p')),
    'circle': K('A stone circle', 'Um círculo de pedras', '', ('%s Circle', 'Círculo de %s'), ('Circle of %s', 'Círculo de %s'), ('%s Stones', 'Pedras de %s'), ('The Standing Stones of %s', 'As Pedras Eretas de %s')),
    'moot': K('A moot', 'Uma assembleia', '', ('%s Moot', 'Assembleia de %s'), ('Moot of %s', 'Assembleia de %s'), ('%s Thingstead', 'Tribunal de %s')),
    'lodge': K('A lodge', 'Um alojamento', '', ('%s Lodge', 'Alojamento de %s'), ('Lodge of %s', 'Alojamento de %s'), ('%s Hunting Lodge', 'Pavilhão de Caça de %s'), ('%s\'s Lodge', 'Alojamento de %s', 'p')),
    'longhouse': K('A longhouse', 'Uma casa comprida', '', ('%s Longhouse', 'Casa Comprida de %s'), ('Longhouse of %s', 'Casa Comprida de %s'), ('%s Hall', 'Salão de %s')),
    'meadhall': K('A mead hall', 'Um salão de hidromel', '', ('%s Mead Hall', 'Salão de Hidromel de %s'), ('Mead Hall of %s', 'Salão de Hidromel de %s'), ('%s Hall', 'Salão de %s'), ('%s\'s Hall', 'Salão de %s', 'p')),
    'steading': K('A steading', 'Uma aldeia', 't', ('%s Steading', 'Aldeia de %s'), ('Steading of %s', 'Aldeia de %s'), ('%s Garth', 'Aldeia de %s'), ('%s', '%s')),
    'longship': K('A longship', 'Um drakkar', '', ('%s Longship', 'Drakkar de %s'), ('Longship of %s', 'Drakkar de %s'), ('Wake of %s', 'Esteira de %s')),
    'barrow': K('A barrow', 'Um túmulo', '', ('%s Barrow', 'Túmulo de %s'), ('Barrow of %s', 'Túmulo de %s'), ('The Barrow of %s', 'O Túmulo de %s', 'p'), ('%s\'s Barrow', 'Túmulo de %s', 'p')),
    'crypt': K('A crypt', 'Uma cripta', '', ('%s Crypt', 'Cripta de %s'), ('Crypt of %s', 'Cripta de %s'), ('The Crypt of %s', 'A Cripta de %s', 'p'), ('%s\'s Crypt', 'Cripta de %s', 'p')),
    'tomb': K('A tomb', 'Uma tumba', '', ('%s Tomb', 'Tumba de %s'), ('Tomb of %s', 'Tumba de %s'), ('The Tomb of %s', 'A Tumba de %s', 'p'), ('%s\'s Tomb', 'Tumba de %s', 'p')),
    'catacombs': K('Catacombs', 'Catacumbas', '', ('%s Catacombs', 'Catacumbas de %s'), ('Catacombs of %s', 'Catacumbas de %s'), ('The Catacombs of %s', 'As Catacumbas de %s', 'p')),
    'ossuary': K('An ossuary', 'Um ossuário', '', ('%s Ossuary', 'Ossuário de %s'), ('Ossuary of %s', 'Ossuário de %s'), ('The Ossuary of %s', 'O Ossuário de %s', 'p')),
    'necropolis': K('A necropolis', 'Uma necrópole', '', ('%s Necropolis', 'Necrópole de %s'), ('Necropolis of %s', 'Necrópole de %s'), ('%s Barrowfield', 'Campo de Túmulos de %s')),
    'graveyard': K('A graveyard', 'Um cemitério', '', ('%s Graveyard', 'Cemitério de %s'), ('%s Churchyard', 'Cemitério de %s'), ('Graveyard of %s', 'Cemitério de %s'), ('The Graveyard of %s', 'O Cemitério de %s', 'p')),
    'basilica': K('A basilica', 'Uma basílica', '', ('%s Basilica', 'Basílica de %s'), ('Basilica of %s', 'Basílica de %s'), ('The Bone Basilica of %s', 'A Basílica de Ossos de %s')),
    'colosseum': K('A colosseum', 'Um coliseu', '', ('%s Colosseum', 'Coliseu de %s'), ('Colosseum of %s', 'Coliseu de %s'), ('%s Arena', 'Arena de %s')),
    'prison': K('A prison', 'Uma prisão', '', ('%s Prison', 'Prisão de %s'), ('Prison of %s', 'Prisão de %s'), ('%s Gaol', 'Cárcere de %s')),
    'asylum': K('An asylum', 'Um asilo', '', ('%s Asylum', 'Asilo de %s'), ('Asylum of %s', 'Asilo de %s'), ('%s Infirmary', 'Enfermaria de %s'), ('%s\'s Infirmary', 'Enfermaria de %s', 'p')),
    'labyrinth': K('A labyrinth', 'Um labirinto', '', ('%s Labyrinth', 'Labirinto de %s'), ('Labyrinth of %s', 'Labirinto de %s'), ('%s Maze', 'Dédalo de %s')),
    'colossus': K('A colossus', 'Um colosso', '', ('%s Colossus', 'Colosso de %s'), ('Colossus of %s', 'Colosso de %s')),
    'sanctum': K('A sanctum', 'Um sacrário', '', ('%s Sanctum', 'Sacrário de %s'), ('Sanctum of %s', 'Sacrário de %s'), ('The Inner Sanctum of %s', 'O Sacrário Interior de %s')),
    'mine': K('A mine', 'Uma mina', '', ('%s Mine', 'Mina de %s'), ('Mine of %s', 'Mina de %s'), ('%s Delve', 'Escavação de %s'), ('%s\'s Mine', 'Mina de %s', 'p')),
    'forge': K('A forge', 'Uma forja', '', ('%s Forge', 'Forja de %s'), ('Forge of %s', 'Forja de %s'), ('%s Foundry', 'Fundição de %s')),
    'ruin': K('A ruin', 'Uma ruína', '', ('%s Ruin', 'Ruína de %s'), ('Ruins of %s', 'Ruínas de %s'), ('Remains of %s', 'Vestígios de %s'), ('The Fall of %s', 'A Queda de %s', 'p')),
    'landing': K('A ferry landing', 'Um embarcadouro', '', ('%s Landing', 'Embarcadouro de %s'), ('%s Ferry', 'Balsa de %s'), ('%s Crossing', 'Travessia de %s')),
    'dais': K('A dais', 'Um estrado', '', ('%s Dais', 'Estrado de %s'), ('Dais of %s', 'Estrado de %s'), ('The Throne of %s', 'O Trono de %s')),
    'hollow': K('A hollow', 'Uma gruta', '', ('%s Hollow', 'Gruta de %s'), ('Hollow of %s', 'Gruta de %s'), ('%s Cave', 'Caverna de %s'), ('%s\'s Hollow', 'Gruta de %s', 'p')),
    'outpost': K('An outpost', 'Um posto avançado', '', ('%s Outpost', 'Posto de %s'), ('Outpost of %s', 'Posto de %s'), ('%s Picket', 'Piquete de %s')),
    'monument': K('A drowned monument', 'Um monumento afogado', '', ('%s Monument', 'Monumento de %s'), ('The Deep of %s', 'As Profundezas de %s'), ('%s Deep', 'Abismo de %s')),
    'temple': K('A temple', 'Um templo', '', ('%s Temple', 'Templo de %s'), ('Temple of %s', 'Templo de %s'), ('The Lost Temple of %s', 'O Templo Perdido de %s')),
    'hut': K('A hut', 'Uma cabana', '', ('%s Hut', 'Cabana de %s'), ('%s\'s Hut', 'Cabana de %s', 'p'), ('%s Shack', 'Choupana de %s')),
    'stronghold': K('A stronghold', 'Uma fortaleza antiga', '', ('%s Stronghold', 'Fortaleza de %s'), ('Stronghold of %s', 'Fortaleza de %s'), ('%s Redoubt', 'Reduto de %s')),
    'vault': K('A vault', 'Uma câmara', '', ('%s Vault', 'Câmara de %s'), ('Vault of %s', 'Câmara de %s'), ('%s Chambers', 'Câmaras de %s')),
    'mansion': K('A mansion', 'Um solar', '', ('%s Mansion', 'Solar de %s'), ('%s Hall', 'Solar de %s'), ('%s Manse', 'Solar de %s'), ('%s\'s Folly', 'Solar de %s', 'p')),
    'undercity': K('A buried city', 'Uma cidade soterrada', '', ('%s Undercity', 'Cidade Soterrada de %s'), ('Undercity of %s', 'Cidade Soterrada de %s'), ('Buried %s', 'Cidade Soterrada de %s')),
    'stand': K('A last stand', 'Um reduto final', '', ('%s Last Stand', 'Último Reduto de %s'), ('Last Stand of %s', 'Último Reduto de %s'), ('%s Vigil', 'Vigília de %s')),
    'portal': K('A ruined portal', 'Um portal em ruínas', '', ('%s Gate', 'Portal de %s'), ('Broken Gate of %s', 'Portal Partido de %s'), ('%s Threshold', 'Limiar de %s')),
    'wreck': K('A shipwreck', 'Um naufrágio', '', ('The Wreck of the %s', 'O Naufrágio de %s'), ('The %s Wreck', 'O Naufrágio de %s'), ('The Wreck of %s', 'O Naufrágio de %s', 'p'), ('The Last Berth of %s', 'O Último Ancoradouro de %s', 'p')),
    'hoard': K('A buried hoard', 'Um tesouro enterrado', '', ('The %s Hoard', 'O Tesouro de %s'), ('The Hoard of the %s', 'O Tesouro de %s'), ('The Hoard of %s', 'O Tesouro de %s', 'p'), ('The Cache of %s', 'O Esconderijo de %s', 'p')),
    'drowned': K('A drowned ruin', 'Uma ruína submersa', '', ('Drowned %s', 'Ruínas Submersas de %s'), ('The Drowned Halls of %s', 'Os Salões Afogados de %s'), ('The Sunken Ruins of %s', 'As Ruínas Afundadas de %s'), ('The Drowned Tomb of %s', 'A Tumba Afogada de %s', 'p')),
    'diggings': K('Old mine workings', 'Antigas galerias de mina', '', ('%s Workings', 'Galerias de %s'), ('Old %s Diggings', 'Velhas Escavações de %s'), ('The Abandoned Diggings of %s', 'As Escavações Abandonadas de %s'), ('%s\'s Diggings', 'Escavações de %s', 'p')),
    'igloo': K('An igloo', 'Um iglu', '', ('%s Igloo', 'Iglu de %s'), ('Igloo of %s', 'Iglu de %s'), ('%s Snowhold', 'Refúgio de %s'), ('%s\'s Igloo', 'Iglu de %s', 'p')),
    'fossil': K('A fossil', 'Um fóssil', '', ('Bones of %s', 'Ossos de %s'), ('%s Bonefield', 'Campo de Ossos de %s'), ('The Remains of %s', 'Os Restos de %s'), ('The Bones of %s', 'Os Ossos de %s', 'p')),
    'buried': K('A buried ruin', 'Uma ruína soterrada', '', ('Buried Ruins of %s', 'Ruínas Soterradas de %s'), ('The Forgotten Road of %s', 'A Estrada Esquecida de %s'), ('%s Dig', 'Escavação de %s')),
}

# which structure is which: (culture, kind). Every file in data/noctis/worldgen/structure must be here (tools/place_names.py checks).
STRUCT = {
    'arcanum_observatory': ('order', 'observatory'), 'ashen_warcamp': ('pack', 'warcamp'), 'ashen_warren': ('pack', 'warren'),
    'astral_observatory': ('dead', 'observatory'), 'basalt_prison': ('dead', 'prison'), 'bjorn_longship': ('pack', 'longship'),
    'bjornheim_mead_hall': ('pack', 'meadhall'), 'bjornheim_steading': ('pack', 'steading'), 'black_cathedral': ('dead', 'cathedral'),
    'blood_cathedral': ('house', 'cathedral'), 'blood_citadel': ('house', 'citadel'), 'blood_font': ('house', 'font'),
    'blood_ossuary': ('dead', 'ossuary'), 'bloodmaw_camp': ('pack', 'camp'), 'bone_basilica': ('dead', 'basilica'),
    'bone_colosseum': ('dead', 'colosseum'), 'capela': ('order', 'chapel'), 'cinder_forge': ('forge', 'forge'),
    'cinder_forge_city': ('forge', 'city'), 'cinder_palace': ('forge', 'palace'), 'circulo': ('wild', 'circle'),
    'crimson_castle': ('house', 'castle'), 'dawn_bastion': ('order', 'bastion'), 'dawn_chapel': ('order', 'chapel'),
    'draugr_barrow': ('dead', 'barrow'), 'drowned_abbey': ('dead', 'abbey'), 'ember_bastion': ('order', 'bastion'),
    'end_ossuary': ('dead', 'ossuary'), 'fang_hold': ('pack', 'hold'), 'ferry_landing': ('folk', 'landing'),
    'flesh_labyrinth': ('dead', 'labyrinth'), 'frost_longhouse': ('pack', 'longhouse'), 'frostfang_lodge': ('pack', 'lodge'),
    'gallows_fort': ('dead', 'fort'), 'glacial_catacombs': ('dead', 'catacombs'), 'gunwarden_watchtower': ('order', 'watchtower'),
    'hunter_village': ('order', 'village'), 'hunters_last_stand': ('order', 'stand'), 'ivory_colossus': ('dead', 'colossus'),
    'ivory_keep': ('house', 'keep'), 'lantern_hospice': ('order', 'hospice'), 'lilin_spire': ('house', 'spire'),
    'mirror_shrine': ('wild', 'shrine'), 'moon_circle': ('wild', 'circle'), 'moon_shrine': ('pack', 'shrine'),
    'moonhowl_circle': ('pack', 'circle'), 'nightblade_hideout': ('order', 'hideout'), 'nyx_sanctum': ('dead', 'sanctum'),
    'pack_camp': ('pack', 'camp'), 'pale_necropolis': ('dead', 'necropolis'), 'penitent_fortress': ('order', 'fortress'),
    'penitent_monastery': ('order', 'monastery'), 'plague_asylum': ('dead', 'asylum'), 'scarlet_belfry': ('house', 'belfry'),
    'seraph_gate': ('order', 'gate'), 'silver_mine': ('folk', 'mine'), 'sovereign_dais': ('wild', 'dais'),
    'strigoi_crypt': ('dead', 'crypt'), 'sunken_catacombs': ('dead', 'catacombs'), 'sunken_cathedral': ('dead', 'cathedral'),
    'thorn_capital': ('house', 'city'), 'thorn_court': ('house', 'court'), 'thornhide_grove': ('pack', 'grove'),
    'velvet_caravan': ('house', 'caravan'), 'vesper_blood_shrine': ('house', 'shrine'), 'vesper_castle': ('house', 'castle'),
    'vesper_city': ('house', 'city'), 'vesper_manor': ('house', 'manor'), 'vesper_town': ('house', 'town'),
    'vharn_citadel': ('dead', 'citadel'), 'vigil_chapel': ('order', 'chapel'), 'void_cathedral': ('dead', 'cathedral'),
    'void_observatory': ('dead', 'observatory'), 'werewolf_den': ('pack', 'den'), 'vampire_graveyard': ('dead', 'graveyard'),
    'wolf_den': ('pack', 'den'), 'winter_lodge': ('pack', 'lodge'), 'winter_moot': ('pack', 'moot'),
    'witchfinder_pyre': ('order', 'pyre'), 'witchfinder_spire': ('order', 'spire'), 'wraith_ruin': ('dead', 'ruin'),
}
# the vanilla structures that are named too, by their full id
VANILLA = {
    'minecraft:village_plains': ('folk', 'village'), 'minecraft:village_desert': ('folk', 'village'),
    'minecraft:village_savanna': ('folk', 'village'), 'minecraft:village_snowy': ('folk', 'village'),
    'minecraft:village_taiga': ('folk', 'village'), 'minecraft:pillager_outpost': ('folk', 'outpost'),
    'minecraft:mansion': ('folk', 'mansion'), 'minecraft:monument': ('wild', 'monument'),
    'minecraft:ancient_city': ('dead', 'undercity'), 'minecraft:trial_chambers': ('dead', 'vault'),
    'minecraft:stronghold': ('dead', 'stronghold'), 'minecraft:desert_pyramid': ('dead', 'temple'),
    'minecraft:jungle_pyramid': ('dead', 'temple'), 'minecraft:swamp_hut': ('wild', 'hut'),
    'minecraft:ruined_portal': ('dead', 'portal'), 'minecraft:ruined_portal_desert': ('dead', 'portal'),
    'minecraft:ruined_portal_jungle': ('dead', 'portal'), 'minecraft:ruined_portal_mountain': ('dead', 'portal'),
    'minecraft:ruined_portal_nether': ('dead', 'portal'), 'minecraft:ruined_portal_ocean': ('dead', 'portal'),
    'minecraft:ruined_portal_swamp': ('dead', 'portal'), 'minecraft:fortress': ('forge', 'fortress'),
    'minecraft:bastion_remnant': ('forge', 'bastion'), 'minecraft:end_city': ('dead', 'spire'),
    'minecraft:shipwreck': ('sea', 'wreck'), 'minecraft:shipwreck_beached': ('sea', 'wreck'), 'minecraft:buried_treasure': ('sea', 'hoard'),
    'minecraft:ocean_ruin_cold': ('dead', 'drowned'), 'minecraft:ocean_ruin_warm': ('dead', 'drowned'),
    'minecraft:mineshaft': ('folk', 'diggings'), 'minecraft:mineshaft_mesa': ('folk', 'diggings'), 'minecraft:igloo': ('pack', 'igloo'),
    'minecraft:nether_fossil': ('dead', 'fossil'), 'minecraft:trail_ruins': ('dead', 'buried'),
}
# Every structure of the 26.1.2 client jar (data/minecraft/worldgen/structure). tools/place_names.py --check fails when one of them has no
# entry above, or when an entry names an id that is not here (the old 'jungle_temple' was not a structure and named nothing).
# The desert well and the fossils of the overworld are features, not structures: they have no start in a chunk and cannot be named this way.
VANILLA_IDS = '''ancient_city bastion_remnant buried_treasure desert_pyramid end_city fortress igloo jungle_pyramid mansion mineshaft mineshaft_mesa
  monument nether_fossil ocean_ruin_cold ocean_ruin_warm pillager_outpost ruined_portal ruined_portal_desert ruined_portal_jungle
  ruined_portal_mountain ruined_portal_nether ruined_portal_ocean ruined_portal_swamp shipwreck shipwreck_beached stronghold swamp_hut
  trail_ruins trial_chambers village_desert village_plains village_savanna village_snowy village_taiga'''.split()

# Kinds that are many, small and often unseen. At most MINOR_MAX of the 4096 places of a world are minor, so a world full of shipwrecks and
# mineshafts never leaves a castle with no name. HIDDEN kinds are found only by being near them in all three dimensions (a hoard under
# the sand, a mineshaft under a hill), so a name never gives away what the player has not found.
MINOR = ['portal', 'wreck', 'hoard', 'drowned', 'diggings', 'igloo', 'fossil', 'buried']
HIDDEN = ['hoard', 'diggings', 'buried']

TITLES = {
    'house': [('of the Ashen Court', 'da Corte Cinzenta'), ('of the Crimson Table', 'da Mesa Carmesim'), ('of the Long Night', 'da Noite Longa'),
              ('of the Pale Candle', 'da Vela Pálida'), ('of the Seventh Chair', 'da Sétima Cadeira'), ('of the Velvet Hand', 'da Mão de Veludo'),
              ('of the Bell and Thorn', 'do Sino e do Espinho'), ('of the Gilded Fast', 'do Jejum Dourado'), ('of the Hollow Crown', 'da Coroa Oca'),
              ('of the Last Toast', 'do Último Brinde'), ('of the Waning Rose', 'da Rosa Murcha'), ('of the Quiet Vein', 'da Veia Quieta'),
              ('of the Midnight Ledger', 'do Livro da Meia-Noite'), ('of the Black Veil', 'do Véu Negro')],
    'pack': [('of the Grey Muzzle', 'do Focinho Cinzento'), ('of the Hollow Moon', 'da Lua Oca'), ('of the Long Howl', 'do Longo Uivo'),
             ('of the Broken Spear', 'da Lança Partida'), ('of the First Snow', 'da Primeira Neve'), ('of the Pale Pelt', 'da Pele Pálida'),
             ('of the Ninth Winter', 'do Nono Inverno'), ('of the Iron Collar', 'da Coleira de Ferro'), ('of the Bone Horn', 'da Trompa de Osso'),
             ('of the Blood Tide', 'da Maré de Sangue'), ('of the Last Hunt', 'da Última Caçada'), ('of the Sleeping Sire', 'do Pai Adormecido')],
    'order': [('of the Seventh Bell', 'do Sétimo Sino'), ('of the Unbroken Vigil', 'da Vigília Ininterrupta'), ('of the Silver Oath', 'do Juramento de Prata'),
              ('of the Lantern Road', 'da Estrada das Lanternas'), ('of the Morning Psalm', 'do Salmo da Manhã'), ('of the Closed Door', 'da Porta Fechada'),
              ('of the Pale Standard', 'do Estandarte Pálido'), ('of the Open Hand', 'da Mão Aberta'), ('of the Last Candle', 'da Última Vela'),
              ('of the Iron Rule', 'da Regra de Ferro'), ('of the Dawn Wall', 'do Muro da Aurora'), ('of the Penitent Watch', 'da Vigília Penitente')],
    'forge': [('of the Cinder Throne', 'do Trono de Cinzas'), ('of the Red Bellows', 'do Fole Rubro'), ('of the Hammer Oath', 'do Juramento do Martelo'),
              ('of the Ninth Furnace', 'da Nona Fornalha'), ('of the Quenched Crown', 'da Coroa Temperada'), ('of the Black Anvil', 'da Bigorna Negra'),
              ('of the Slag Tithe', 'do Dízimo de Escória'), ('of the Deep Coal', 'do Carvão Profundo'), ('of the Bright Ingot', 'do Lingote Reluzente')],
}

SUBTITLE = {
    'house': ('%s of the night courts', '%s das cortes da noite'),
    'pack': ('%s of the moon packs', '%s das matilhas da lua'),
    'order': ('%s of the Hunter Order', '%s da Ordem dos Caçadores'),
    'folk': ('%s of the common folk', '%s do povo comum'),
    'dead': ('%s of the forgotten dead', '%s dos mortos esquecidos'),
    'wild': ('%s of the wild places', '%s dos lugares selvagens'),
    'forge': ('%s of the cinder forges', '%s das forjas de cinzas'),
    'sea': ('%s of the drowned coasts', '%s das costas afogadas'),
}


# The article of each descriptor in Portuguese, by its first word, so that running text can say "do Castelo Vharndale" and "na Capela de
# Santa Orsa": o, a, os, as. A pattern that starts with an article already (A Capela Chorosa de %s) keeps it, in lower case.
HEAD = {
    'Abadia': 'a', 'Abismo': 'o', 'Abrigo': 'o', 'Acampamento': 'o', 'Agulha': 'a', 'Aldeia': 'a', 'Alojamento': 'o', 'Arena': 'a', 'Asilo': 'o',
    'Assembleia': 'a', 'Balsa': 'a', 'Baluarte': 'o', 'Bastião': 'o', 'Basílica': 'a', 'Bosque': 'o', 'Burgo': 'o', 'Cabana': 'a', 'Campanário': 'o',
    'Campo': 'o', 'Capela': 'a', 'Caravana': 'a', 'Casa': 'a', 'Castelo': 'o', 'Catacumbas': 'as', 'Catedral': 'a', 'Caverna': 'a', 'Cemitério': 'o',
    'Choupana': 'a', 'Cidade': 'a', 'Cidadela': 'a', 'Coliseu': 'o', 'Colosso': 'o', 'Comboio': 'o', 'Corte': 'a', 'Covil': 'o', 'Cripta': 'a',
    'Cárcere': 'o', 'Câmara': 'a', 'Câmaras': 'as', 'Círculo': 'o', 'Drakkar': 'o', 'Dédalo': 'o', 'Embarcadouro': 'o', 'Enfermaria': 'a',
    'Escavação': 'a', 'Esconderijo': 'o', 'Esteira': 'a', 'Estrado': 'o', 'Fonte': 'a', 'Forja': 'a', 'Fortaleza': 'a', 'Forte': 'o', 'Fundição': 'a',
    'Galeria': 'a', 'Gruta': 'a', 'Guarita': 'a', 'Labirinto': 'o', 'Limiar': 'o', 'Mansão': 'a', 'Matagal': 'o', 'Mina': 'a', 'Monumento': 'o',
    'Mosteiro': 'o', 'Necrópole': 'a', 'Observatório': 'o', 'Ossuário': 'o', 'Palácio': 'o', 'Pavilhão': 'o', 'Pedras': 'as', 'Piquete': 'o',
    'Pira': 'a', 'Ponto': 'o', 'Portal': 'o', 'Portão': 'o', 'Porão': 'o', 'Posto': 'o', 'Pouso': 'o', 'Povoado': 'o', 'Poço': 'o', 'Prisão': 'a',
    'Reduto': 'o', 'Ruína': 'a', 'Ruínas': 'as', 'Sacrário': 'o', 'Salão': 'o', 'Santuário': 'o', 'Sino': 'o', 'Solar': 'o', 'Templo': 'o',
    'Toca': 'a', 'Tocas': 'as', 'Torre': 'a', 'Travessia': 'a', 'Tribunal': 'o', 'Tumba': 'a', 'Túmulo': 'o', 'Vestígios': 'os', 'Vigia': 'a',
    'Vigília': 'a', 'Vila': 'a', 'Último': 'o',
    'Galerias': 'as', 'Velhas': 'as', 'Escavações': 'as', 'Escavação': 'a', 'Iglu': 'o', 'Refúgio': 'o', 'Ossos': 'os', 'Hospício': 'o', 'Última': 'a',
    'Capital': 'a', 'Cidade-Forja': 'a', 'Herdade': 'a', 'Naufrágio': 'o',
}
LEADING = {'A': 'a', 'O': 'o', 'As': 'as', 'Os': 'os'}


def article(pt):
    """The article a Portuguese descriptor takes in a sentence: o, a, os, as, or '' for a bare proper noun."""
    if pt == '%s':
        return ''
    first = pt.split()[0]
    return LEADING.get(first) or HEAD[first]


# What each preposition makes of the article, for the wrappers PlaceNames.in() puts round a place name ("perto do Castelo Vharndale"):
# the template says "perto %s" and the wrapper brings "do". 'art' is only the article (for com, até, contra, sobre), 'start' the same
# with a capital (a sentence that begins with the place).
IN = {
    'de': {'o': 'do', 'a': 'da', 'os': 'dos', 'as': 'das', '': 'de'},
    'em': {'o': 'no', 'a': 'na', 'os': 'nos', 'as': 'nas', '': 'em'},
    'a': {'o': 'ao', 'a': 'à', 'os': 'aos', 'as': 'às', '': 'a'},
    'por': {'o': 'pelo', 'a': 'pela', 'os': 'pelos', 'as': 'pelas', '': 'por'},
    'art': {'o': 'o', 'a': 'a', 'os': 'os', 'as': 'as', '': ''},
    'start': {'o': 'O', 'a': 'A', 'os': 'Os', 'as': 'As', '': ''},
}


def text_form(en, pt):
    """The pattern as it reads inside a sentence: ('Castle %s', 'Castelo %s') -> ('Castle %s', 'o Castelo %s'); a descriptor that is
    only the proper noun stays bare, and a leading English 'The' loses its capital."""
    first = pt.split()[0]
    if pt == '%s':
        p = pt
    elif first in LEADING:
        p = LEADING[first] + pt[len(first):]
    else:
        p = HEAD[first] + ' ' + pt
    return ('the ' + en[4:] if en.startswith('The ') else en), p

# the colour of the title, by culture
HUE = {'house': 0xE0506A, 'pack': 0x8FD0F0, 'order': 0xF0C060, 'folk': 0xD8D0B8, 'dead': 0xB8A8D8, 'wild': 0x90C890, 'forge': 0xF08840, 'sea': 0x58C0D0}

# founding lines: %1$s the name with its article in Portuguese ("o Castelo Vharndale"), %2$s who raised it, %3$s the year of the Compact,
# %4$s the proper noun alone. Portuguese puts %1$s only after a verb or a preposition that does not contract (com, até, para, sob);
# after de, em, a and por it uses %4$s, which is grammatical with any descriptor. No adjective or participle agrees with %1$s and no
# line starts with %1$s (the article of a descriptor is lower case).
FOUNDING = {
    'house': [
        ('%2$s raised %1$s in the year %3$s of the Compact, on ground that had never once been warm.', '%2$s ergueu %1$s no ano %3$s do Pacto, em terra que nunca esteve quente.'),
        ('The ledgers say %2$s won %1$s at cards in the year %3$s. The ledgers were written by the loser.', 'Os livros dizem que %2$s ganhou %1$s no jogo, no ano %3$s. Os livros foram escritos pelo perdedor.'),
        ('When the sun grew careless in the year %3$s, %2$s paid the masons to forget the windows of %1$s.', 'Quando o sol se descuidou, no ano %3$s, %2$s pagou aos pedreiros para esquecerem as janelas de %4$s.'),
        ('%2$s kept a quiet table at %1$s from the year %3$s. Nobody remembers the guests, only the bills.', '%2$s manteve uma mesa discreta em %4$s a partir do ano %3$s. Ninguém lembra dos convidados, só das contas.'),
        ('It is said %2$s dreamed of %1$s and woke in the year %3$s to find the first stone already laid.', 'Dizem que %2$s sonhou com %1$s e acordou no ano %3$s com a primeira pedra já assentada.'),
        ('%2$s sealed the cellars of %1$s in the year %3$s and never explained what was inside.', '%2$s selou os porões de %4$s no ano %3$s e nunca explicou o que havia dentro.'),
        ('The first stone of %1$s was laid by %2$s in the year %3$s, at night, to spare the masons the trouble of sunlight.', 'A primeira pedra de %4$s foi assentada por %2$s no ano %3$s, à noite, para poupar os pedreiros do incômodo da luz do sol.'),
        ('%2$s inherited %1$s in the year %3$s along with a debt, a portrait and a cousin nobody would name.', '%2$s herdou %1$s no ano %3$s junto com uma dívida, um retrato e um primo que ninguém queria nomear.'),
        ('In the year %3$s %2$s hung every mirror of %1$s facing the wall, and the household has never asked why.', 'No ano %3$s, %2$s pendurou todos os espelhos de %4$s virados para a parede, e a criadagem nunca perguntou por quê.'),
        ('%2$s signed the deed of %1$s in the year %3$s with a steady hand and a pen that was not filled with ink.', '%2$s assinou a escritura de %4$s no ano %3$s com mão firme e uma pena que não estava cheia de tinta.'),
        ('A feast was held at %1$s in the year %3$s for %2$s. The guests are said to be still at table.', 'Deram um banquete em %4$s no ano %3$s para %2$s. Dizem que os convidados ainda estão à mesa.'),
        ('%2$s bricked up the east wing of %1$s in the year %3$s and moved the family to the west, quietly.', '%2$s emparedou a ala leste de %4$s no ano %3$s e mudou a família para a ala oeste, sem alarde.'),
        ('The roof of %1$s was lead and the bell was silver, and %2$s, who paid for both in the year %3$s, never saw either.', 'O telhado de %4$s era de chumbo e o sino era de prata, e %2$s, que pagou por ambos no ano %3$s, nunca viu nenhum dos dois.'),
        ('%2$s took %1$s from a rival in the year %3$s without drawing a single blade. The rival is said to be grateful.', '%2$s tomou %1$s de um rival no ano %3$s sem desembainhar uma só lâmina. Dizem que o rival é grato.'),
    ],
    'pack': [
        ('%2$s led the pack to %1$s in the winter of the year %3$s and howled until the snow agreed to stay.', '%2$s guiou a matilha até %1$s no inverno do ano %3$s e uivou até a neve concordar em ficar.'),
        ('The oldest song of the pack says %2$s first lit the fire at %1$s in the year %3$s and never let it die.', 'A canção mais antiga da matilha diz que %2$s acendeu o primeiro fogo em %4$s no ano %3$s e nunca o deixou morrer.'),
        ('%2$s buried three brothers at %1$s in the year %3$s and named the place for the quiet that followed.', '%2$s enterrou três irmãos em %4$s no ano %3$s e deu ao lugar o nome do silêncio que se seguiu.'),
        ('In the year %3$s, %2$s drove the last stag from %1$s and swore the pack would keep the hunt there.', 'No ano %3$s, %2$s expulsou o último cervo de %4$s e jurou que a matilha manteria a caça ali.'),
        ('%2$s claimed %1$s with a spear thrown from the ridge in the year %3$s. The spear is still where it fell.', '%2$s tomou %1$s com uma lança arremessada do cume no ano %3$s. A lança continua onde caiu.'),
        ('Before the year %3$s the pack wandered. Then %2$s stopped at %1$s, and nobody had the heart to ask why.', 'Antes do ano %3$s a matilha vagava. Então %2$s parou em %4$s, e ninguém teve coragem de perguntar por quê.'),
        ('The wolves of %1$s were counted in the year %3$s by %2$s, who stopped at forty and told no one why.', 'Os lobos de %4$s foram contados no ano %3$s por %2$s, que parou em quarenta e não disse a ninguém por quê.'),
        ('%2$s carved the mark of the pack over the door of %1$s in the year %3$s. The door has been replaced twice. The mark has not.', '%2$s entalhou a marca da matilha sobre a porta de %4$s no ano %3$s. A porta foi trocada duas vezes. A marca, não.'),
        ('When the river froze in the year %3$s, %2$s walked the pack across it to %1$s and the ice closed behind them.', 'Quando o rio congelou no ano %3$s, %2$s levou a matilha por cima dele até %1$s, e o gelo se fechou atrás deles.'),
        ('Nobody agrees whether %1$s took its name from %2$s or the other way round. The year was %3$s, and the quarrel is older than the walls.', 'Ninguém concorda se %1$s tomou o nome de %2$s ou o contrário. Foi no ano %3$s, e a discussão é mais velha que as paredes.'),
        ('%2$s set the first watch fire at %1$s in the year %3$s and fed it with the bones of a bad winter.', '%2$s acendeu a primeira fogueira de vigia em %4$s no ano %3$s e a alimentou com os ossos de um inverno ruim.'),
        ('The pups of the year %3$s were born under the roof of %1$s, and %2$s named each of them for a different kind of silence.', 'Os filhotes do ano %3$s nasceram sob o teto de %4$s, e %2$s deu a cada um o nome de um tipo diferente de silêncio.'),
        ('%2$s sang the borders of %1$s into the night in the year %3$s. Strangers who cross them say their teeth ache.', '%2$s cantou as fronteiras de %4$s na noite do ano %3$s. Os forasteiros que as cruzam dizem que os dentes doem.'),
        ('A stranger asked %2$s for shelter at %1$s in the year %3$s. The pack still argues over who it was and how long it stayed.', 'Uma pessoa desconhecida pediu abrigo a %2$s em %4$s no ano %3$s. A matilha ainda discute quem era e quanto tempo ficou.'),
    ],
    'order': [
        ('%2$s hung the first lantern at %1$s in the year %3$s and swore it would never go out while one hunter lived.', '%2$s pendurou a primeira lanterna em %4$s no ano %3$s e jurou que nunca se apagaria enquanto vivesse um caçador.'),
        ('The Order\'s rolls record that %2$s took the oath at %1$s in the year %3$s, with silver in one hand and salt in the other.', 'Os registros da Ordem dizem que %2$s fez o juramento em %4$s no ano %3$s, com prata numa mão e sal na outra.'),
        ('%2$s raised the walls of %1$s in the year %3$s from the stones of a house that had stopped answering its door.', '%2$s ergueu as muralhas de %4$s no ano %3$s com as pedras de uma casa que parou de atender à porta.'),
        ('In the year %3$s, %2$s rang the bell at %1$s for the first time. It has been rung for the dead ever since.', 'No ano %3$s, %2$s tocou o sino de %4$s pela primeira vez. Desde então ele só toca pelos mortos.'),
        ('In the year %3$s, %2$s came to %1$s and found nobody there. By the time %2$s left, a hundred patient hands were at work.', 'No ano %3$s, %2$s chegou a %4$s e não encontrou ninguém. Quando %2$s partiu, cem mãos pacientes já trabalhavam ali.'),
        ('%2$s kept vigil at %1$s through the whole winter of the year %3$s. The thaw found the vigil still going.', '%2$s fez vigília em %4$s durante todo o inverno do ano %3$s. O degelo encontrou a vigília ainda de pé.'),
        ('%2$s taught the first novices of %1$s to read in the year %3$s, from a book with three pages missing.', '%2$s ensinou os primeiros noviços de %4$s a ler no ano %3$s, com um livro que perdera três páginas.'),
        ('The Order paid for %1$s in the year %3$s with the silver of a heresy. %2$s kept the receipt.', 'A Ordem pagou por %4$s no ano %3$s com a prata de uma heresia. %2$s guardou o recibo.'),
        ('%2$s drew the plan of %1$s in the year %3$s on the back of a confession.', '%2$s traçou a planta de %4$s no ano %3$s no verso de uma confissão.'),
        ('Under oath, %2$s kept the keys of %1$s from the year %3$s and gave them to nobody, living or dead.', 'Sob juramento, %2$s guardou as chaves de %4$s a partir do ano %3$s e não as entregou a ninguém, vivo ou morto.'),
        ('%2$s consecrated %1$s in the year %3$s with water from three wells, because the first two had disagreed.', '%2$s consagrou %1$s no ano %3$s com água de três poços, porque os dois primeiros discordaram.'),
        ('In the year %3$s the roof of %1$s fell in, and %2$s rebuilt it with one more window than the plans allowed.', 'No ano %3$s o telhado de %4$s desabou, e %2$s o reconstruiu com uma janela a mais do que a planta permitia.'),
        ('%2$s was the last to leave %1$s before the winter of the year %3$s, and the first to come back when the snow went.', '%2$s foi o último a deixar %1$s antes do inverno do ano %3$s e o primeiro a voltar quando a neve se foi.'),
        ('The register of %1$s opens in the year %3$s with the name %2$s and a line that has been scratched out.', 'O registro de %4$s abre no ano %3$s com o nome %2$s e uma linha riscada.'),
    ],
    'folk': [
        ('%2$s drove a stake into the mud at %1$s in the year %3$s and said, plainly, that this would do.', '%2$s cravou uma estaca na lama de %4$s no ano %3$s e disse, simplesmente, que ali serviria.'),
        ('The first barn of %1$s was raised by %2$s in the year %3$s and the second by everyone else, after the first burned.', 'O primeiro celeiro de %4$s foi erguido por %2$s no ano %3$s, e o segundo por todos os outros, depois que o primeiro queimou.'),
        ('Folk say %2$s found good water at %1$s in the year %3$s after three dry wells and one rude word.', 'O povo diz que %2$s achou boa água em %4$s no ano %3$s, depois de três poços secos e um palavrão.'),
        ('%2$s kept the ford at %1$s from the year %3$s and charged a copper, or a story, whichever was heavier.', '%2$s guardou o vau de %4$s a partir do ano %3$s e cobrava um cobre, ou uma história, o que pesasse mais.'),
        ('%2$s came to %1$s in the year %3$s with a cart, two goats and an argument that has not ended.', '%2$s chegou a %4$s no ano %3$s com uma carroça, duas cabras e uma discussão que não acabou.'),
        ('When the fields failed in the year %3$s, %2$s planted %1$s a second time, out of spite.', 'Quando os campos falharam no ano %3$s, %2$s plantou tudo de novo em %4$s, por teimosia.'),
        ('%2$s opened the first alehouse of %1$s in the year %3$s and closed it, once, for a funeral.', '%2$s abriu a primeira taverna de %4$s no ano %3$s e a fechou uma vez só, para um funeral.'),
        ('The old bridge at %1$s was built by %2$s in the year %3$s out of a quarrel and nine cartloads of stone.', 'A ponte velha de %4$s foi construída por %2$s no ano %3$s a partir de uma discussão e nove carroças de pedra.'),
        ('%2$s rang the first bell of %1$s in the year %3$s. It was a cowbell. The cow has a statue.', '%2$s tocou o primeiro sino de %4$s no ano %3$s. Era um chocalho de vaca. A vaca tem estátua.'),
        ('Three families came to %1$s in the year %3$s and %2$s was the only one who stayed. The others say they were only passing.', 'Três famílias vieram a %4$s no ano %3$s, e %2$s foi a única que ficou. As outras dizem que só estavam de passagem.'),
        ('%2$s marked the boundary of %1$s in the year %3$s by walking it once after the harvest feast, and nobody has dared correct the route.', '%2$s demarcou os limites de %4$s no ano %3$s percorrendo-os uma vez depois da festa da colheita, e ninguém ousou corrigir o trajeto.'),
        ('The mill of %1$s turned for the first time in the year %3$s, thanks to %2$s and a very patient ox.', 'O moinho de %4$s girou pela primeira vez no ano %3$s, graças a %2$s e a um boi muito paciente.'),
        ('%2$s carved the name of %1$s on a gatepost in the year %3$s and spelled it wrong. The spelling stuck.', '%2$s entalhou o nome de %4$s num mourão no ano %3$s e errou a grafia. A grafia pegou.'),
        ('Fire took half of %1$s in the year %3$s. %2$s rebuilt everything with the timber of the other half and a speech.', 'O fogo levou metade de %4$s no ano %3$s. %2$s reconstruiu tudo com a madeira da outra metade e um discurso.'),
    ],
    'dead': [
        ('No one remembers who laid %1$s down. The oldest stone carries the name %2$s, struck out and cut again in the year %3$s.', 'Ninguém lembra quem assentou %1$s. A pedra mais antiga traz o nome %2$s, riscado e gravado de novo no ano %3$s.'),
        ('The body of %2$s was carried to %1$s in the year %3$s. The records stop there, and so, some say, did the burying.', 'O corpo de %2$s foi levado a %4$s no ano %3$s. Os registros param aí, e, dizem alguns, os enterros também.'),
        ('The last living hand to touch %1$s belonged to %2$s, in the year %3$s. It closed the door and forgot the key.', 'A última mão viva a tocar %1$s foi a de %2$s, no ano %3$s. Fechou a porta e esqueceu a chave.'),
        ('%2$s sealed %1$s in the year %3$s for a reason the seal does not give, and the seal is thorough.', '%2$s selou %1$s no ano %3$s por uma razão que o selo não diz, e o selo é minucioso.'),
        ('A scribe set down the name %2$s beside %1$s in the year %3$s and wrote nothing else, which says enough.', 'Um escriba anotou o nome %2$s ao lado de %4$s no ano %3$s e não escreveu mais nada, o que já diz o bastante.'),
        ('What stands at %1$s was a house of %2$s before the year %3$s. What lies under it was not.', 'O que se ergue em %4$s era uma casa de %2$s antes do ano %3$s. O que jaz sob ela não era.'),
        ('The oldest door of %1$s has no handle. In the year %3$s, %2$s said nobody would need one.', 'A porta mais antiga de %4$s não tem maçaneta. No ano %3$s, %2$s disse que ninguém ia precisar de uma.'),
        ('Under %1$s, a tally was scratched in the year %3$s by %2$s, counting something that is no longer there.', 'Sob %1$s, uma contagem foi riscada no ano %3$s por %2$s, somando algo que já não está lá.'),
        ('%2$s wrote the last page of the history of %1$s in the year %3$s. The first pages have been taken.', '%2$s escreveu a última página da história de %4$s no ano %3$s. As primeiras foram levadas.'),
        ('Nothing has grown around %1$s since the year %3$s, when %2$s refused a gift that was offered three times.', 'Nada cresce ao redor de %4$s desde o ano %3$s, quando %2$s recusou um presente oferecido três vezes.'),
        ('A lamp was lit for %2$s at %1$s in the year %3$s. It burns still, and nobody has found the hand that trims it.', 'Acenderam uma lamparina para %2$s em %4$s no ano %3$s. Continua acesa, e ninguém achou a mão que a apara.'),
        ('The mason of %1$s signed the stones in the year %3$s with the name %2$s. It was not his name.', 'O pedreiro de %4$s assinou as pedras no ano %3$s com o nome %2$s. Não era o nome dele.'),
        ('%2$s was last seen walking into %1$s in the year %3$s. The footprints go in. That is all the footprints do.', 'Viram %2$s pela última vez entrando em %4$s no ano %3$s. As pegadas entram. É só o que as pegadas fazem.'),
        ('A bell was cast for %1$s in the year %3$s from the metal of the last belongings of %2$s. It has never been rung, and it hums.', 'Fundiram um sino para %1$s no ano %3$s com o metal dos últimos bens de %2$s. Nunca foi tocado, e zumbe.'),
    ],
    'wild': [
        ('%2$s slept at %1$s in the year %3$s and woke to find the place had grown a name around them.', '%2$s dormiu em %4$s no ano %3$s e acordou com o lugar tendo crescido um nome em volta.'),
        ('The old trackers say %2$s lost a path at %1$s in the year %3$s and found something that would not give it back.', 'Os rastreadores antigos dizem que %2$s perdeu uma trilha em %4$s no ano %3$s e achou algo que não quis devolvê-la.'),
        ('Nobody built %1$s. %2$s only noticed the place in the year %3$s, and the place noticed back.', 'Ninguém construiu %1$s. %2$s só reparou no lugar no ano %3$s, e o lugar reparou de volta.'),
        ('Moss took %1$s the year %2$s went away, which was the year %3$s. The moss has opinions about visitors.', 'O musgo tomou %1$s no ano em que %2$s foi embora, que foi o ano %3$s. O musgo tem opiniões sobre visitantes.'),
        ('Wolves, they say, showed %2$s the way to %1$s in the year %3$s and have regretted it quietly since.', 'Dizem que lobos mostraram a %2$s o caminho até %1$s no ano %3$s e se arrependeram em silêncio desde então.'),
        ('%2$s carved a mark at %1$s in the year %3$s. Nobody has dared read it twice.', '%2$s entalhou uma marca em %4$s no ano %3$s. Ninguém ousou lê-la duas vezes.'),
        ('%2$s planted a ring of stones at %1$s in the year %3$s. By morning there was one more than anyone had planted.', '%2$s plantou um anel de pedras em %4$s no ano %3$s. De manhã havia uma a mais do que qualquer um tinha plantado.'),
        ('The hunters who came to %1$s in the year %3$s with %2$s left their dogs outside. The dogs have not gone home.', 'Os caçadores que vieram a %4$s no ano %3$s com %2$s deixaram os cães do lado de fora. Os cães não voltaram para casa.'),
        ('It rained at %1$s for forty days in the year %3$s. %2$s called it a blessing. The moss called it a lease.', 'Choveu em %4$s por quarenta dias no ano %3$s. %2$s chamou de bênção. O musgo chamou de contrato de aluguel.'),
        ('%2$s drank from the spring of %1$s in the year %3$s and heard, for a whole season, the water speaking the names of the dead.', '%2$s bebeu da nascente de %4$s no ano %3$s e ouviu, por uma estação inteira, a água dizendo os nomes dos mortos.'),
        ('A path to %1$s appeared in the year %3$s. %2$s followed it in, and the path, they say, closed up behind.', 'Uma trilha até %1$s apareceu no ano %3$s. %2$s a seguiu para dentro, e a trilha, dizem, se fechou atrás.'),
        ('Owls have roosted at %1$s since the year %3$s, when %2$s left a lantern burning and did not come back for it.', 'Corujas dormem em %4$s desde o ano %3$s, quando %2$s deixou uma lanterna acesa e não voltou para buscá-la.'),
        ('%2$s measured %1$s in the year %3$s and wrote down three different sizes. All were correct, depending on the hour.', '%2$s mediu %1$s no ano %3$s e anotou três tamanhos diferentes. Todos estavam certos, conforme a hora.'),
        ('The deer of %1$s will not cross a line %2$s drew in the dirt in the year %3$s. The line is gone. The deer remember.', 'Os cervos de %4$s não cruzam uma linha que %2$s riscou na terra no ano %3$s. A linha sumiu. Os cervos lembram.'),
    ],
    'forge': [
        ('%2$s struck the first fire at %1$s in the year %3$s and has been quarrelling with the smoke ever since.', '%2$s acendeu o primeiro fogo em %4$s no ano %3$s e vem brigando com a fumaça desde então.'),
        ('The first ingot of %1$s was poured by %2$s in the year %3$s. It was too heavy to carry out, so they built around it.', 'O primeiro lingote de %4$s foi vazado por %2$s no ano %3$s. Era pesado demais para tirar dali, então construíram em volta.'),
        ('%2$s bought the coal rights to %1$s in the year %3$s and the right to be disagreed with, which came free.', '%2$s comprou os direitos do carvão de %4$s no ano %3$s e o direito de ser contrariado, que veio de graça.'),
        ('In the year %3$s the furnace at %1$s burned for forty nights. %2$s swore it was the metal singing.', 'No ano %3$s a fornalha de %4$s ardeu por quarenta noites. %2$s jurou que era o metal cantando.'),
        ('%2$s hung a hammer over the door of %1$s in the year %3$s. Whoever can lift it may open a ledger.', '%2$s pendurou um martelo sobre a porta de %4$s no ano %3$s. Quem conseguir erguê-lo pode abrir um livro-caixa.'),
        ('%2$s found ore under %1$s in the year %3$s and kept it secret for exactly one afternoon.', '%2$s achou minério sob %1$s no ano %3$s e guardou segredo por exatamente uma tarde.'),
        ('%2$s forged the first gate of %1$s in the year %3$s and hung it backwards, to keep it honest.', '%2$s forjou o primeiro portão de %4$s no ano %3$s e o pendurou ao contrário, para mantê-lo honesto.'),
        ('The bellows of %1$s were sewn by %2$s in the year %3$s from a hide that nobody will name.', 'O fole de %4$s foi costurado por %2$s no ano %3$s com um couro que ninguém quer nomear.'),
        ('In the year %3$s %2$s quenched a blade at %1$s in water from the cistern, and the cistern has been warm ever since.', 'No ano %3$s, %2$s temperou uma lâmina em %4$s com água da cisterna, e a cisterna está morna desde então.'),
        ('%2$s struck an anvil at %1$s in the year %3$s and the note carried nine miles. The neighbours petitioned for a quieter anvil.', '%2$s bateu numa bigorna em %4$s no ano %3$s, e a nota viajou nove milhas. A vizinhança pediu uma bigorna mais silenciosa.'),
        ('%2$s signed the first contract of %1$s in the year %3$s in soot, because the ink had gone into the furnace.', '%2$s assinou o primeiro contrato de %4$s no ano %3$s com fuligem, porque a tinta tinha ido parar na fornalha.'),
        ('A slag heap rose at %1$s from the year %3$s. %2$s called it a hill, and now it is one.', 'Um monte de escória cresceu em %4$s a partir do ano %3$s. %2$s o chamou de colina, e hoje é uma.'),
        ('%2$s tallied the ingots of %1$s in the year %3$s and found one too many. The extra is kept in a locked drawer.', '%2$s contou os lingotes de %4$s no ano %3$s e achou um a mais. O excedente fica numa gaveta trancada.'),
        ('The smiths of %1$s elected %2$s master in the year %3$s by hammer count. Nobody has asked for a recount.', 'Os ferreiros de %4$s elegeram %2$s mestre no ano %3$s por contagem de marteladas. Ninguém pediu recontagem.'),
    ],    'sea': [
        ('The tide took %2$s in the year %3$s and left %1$s as its receipt.', 'A maré levou %2$s no ano %3$s e deixou %1$s como recibo.'),
        ('In the year %3$s, %2$s swore the sea would give back %1$s. The sea has not answered yet.', 'No ano %3$s, %2$s jurou que o mar devolveria %1$s. O mar ainda não respondeu.'),
        ('Gulls have kept %1$s since the year %3$s, when %2$s stopped paying them to look away.', 'As gaivotas guardam %1$s desde o ano %3$s, quando %2$s parou de pagar para elas olharem para o outro lado.'),
        ('A lantern still hangs over %1$s. %2$s hung it in the year %3$s, and the lamplighter was never found.', 'Uma lanterna ainda pende sobre %1$s. %2$s a pendurou no ano %3$s, e o acendedor nunca foi achado.'),
        ('In the year %3$s, %2$s drew a map to %1$s, burned it, and drew it again from memory.', 'No ano %3$s, %2$s desenhou um mapa até %1$s, queimou-o e o desenhou de novo de memória.'),
        ('Before the year %3$s there was nothing here but water. Then %2$s arrived, and the water began to keep %1$s.', 'Antes do ano %3$s só havia água aqui. Então %2$s chegou, e a água passou a guardar %1$s.'),
        ('In the year %3$s, %2$s walked round %1$s at low tide, counting everything twice and trusting nothing.', 'No ano %3$s, %2$s contornou %1$s na maré baixa, contando tudo duas vezes e sem confiar em nada.'),
        ('Whoever dives down to %1$s comes back with a story, never with a coin. %2$s tried in the year %3$s and told three.', 'Quem mergulha até %1$s volta com uma história, nunca com uma moeda. %2$s tentou no ano %3$s e contou três.'),
        ('A bell can be heard under %1$s on still nights. It was %2$s who cast it, in the year %3$s, from somebody else\'s silver.', 'Em noites calmas ouve-se um sino sob %1$s. Foi %2$s quem o fundiu, no ano %3$s, com a prata de outra pessoa.'),
        ('%2$s left %1$s to the fish in the year %3$s and dropped out of sight, which suits the fish.', '%2$s deixou %1$s para os peixes no ano %3$s e sumiu de vista, o que agrada aos peixes.'),
        ('In the year %3$s the sea was kind to %2$s and cruel to everyone else. What it kept for itself is %1$s.', 'No ano %3$s o mar foi gentil com %2$s e cruel com todos os outros. O que guardou para si é %1$s.'),
        ('In the year %3$s, %2$s swore on three bibles that %1$s was only a story, and went back at night with a shovel.', 'No ano %3$s, %2$s jurou sobre três bíblias que %1$s era só uma história e voltou à noite com uma pá.'),
        ('%2$s was paid in the year %3$s to forget %1$s. The money is gone. The memory is not.', '%2$s recebeu um pagamento no ano %3$s para esquecer %1$s. O dinheiro acabou. A lembrança, não.'),
        ('The harbour book of the year %3$s has one line about %1$s, in the hand of %2$s, and the line has been cut out with a knife.', 'O livro do porto do ano %3$s tem uma única linha sobre %1$s, na letra de %2$s, e a linha foi cortada a faca.'),
    ],
}
