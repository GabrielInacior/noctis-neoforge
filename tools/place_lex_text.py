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
    'fort': K('A fort', 'Um forte', '', ('Fort %s', 'Forte %s'), ('%s Fort', 'Forte %s'), ('%s Redoubt', 'Reduto %s'), ('Fort %s', 'Forte de %s', 'p')),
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
    'warcamp': K('A war camp', 'Um acampamento de guerra', '', ('%s Warcamp', 'Acampamento de Guerra de %s'), ('Warcamp of %s', 'Acampamento de Guerra de %s'), ('%s Muster', 'Arregimento de %s')),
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
    'minecraft:jungle_temple': ('dead', 'temple'), 'minecraft:swamp_hut': ('wild', 'hut'),
    'minecraft:ruined_portal': ('dead', 'portal'), 'minecraft:ruined_portal_desert': ('dead', 'portal'),
    'minecraft:ruined_portal_jungle': ('dead', 'portal'), 'minecraft:ruined_portal_mountain': ('dead', 'portal'),
    'minecraft:ruined_portal_nether': ('dead', 'portal'), 'minecraft:ruined_portal_ocean': ('dead', 'portal'),
    'minecraft:ruined_portal_swamp': ('dead', 'portal'), 'minecraft:fortress': ('forge', 'fortress'),
    'minecraft:bastion_remnant': ('forge', 'bastion'), 'minecraft:end_city': ('dead', 'spire'),
}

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
}

# the colour of the title, by culture
HUE = {'house': 0xE0506A, 'pack': 0x8FD0F0, 'order': 0xF0C060, 'folk': 0xD8D0B8, 'dead': 0xB8A8D8, 'wild': 0x90C890, 'forge': 0xF08840}

# founding lines: %1$s the name, %2$s who raised it, %3$s the year of the Compact. No adjective or participle agrees with %1$s.
FOUNDING = {
    'house': [
        ('%2$s raised %1$s in the year %3$s of the Compact, on ground that had never once been warm.', '%2$s ergueu %1$s no ano %3$s do Pacto, em terra que nunca esteve quente.'),
        ('The ledgers say %2$s won %1$s at cards in the year %3$s. The ledgers were written by the loser.', 'Os livros dizem que %2$s ganhou %1$s no jogo, no ano %3$s. Os livros foram escritos pelo perdedor.'),
        ('When the sun grew careless in the year %3$s, %2$s paid the masons to forget the windows of %1$s.', 'Quando o sol se descuidou, no ano %3$s, %2$s pagou aos pedreiros para esquecerem as janelas de %1$s.'),
        ('%2$s kept a quiet table at %1$s from the year %3$s. Nobody remembers the guests, only the bills.', '%2$s manteve uma mesa discreta em %1$s a partir do ano %3$s. Ninguém lembra dos convidados, só das contas.'),
        ('It is said %2$s dreamed of %1$s and woke in the year %3$s to find the first stone already laid.', 'Dizem que %2$s sonhou com %1$s e acordou no ano %3$s com a primeira pedra já assentada.'),
        ('%2$s sealed the cellars of %1$s in the year %3$s and never explained what was inside.', '%2$s selou os porões de %1$s no ano %3$s e nunca explicou o que havia dentro.'),
    ],
    'pack': [
        ('%2$s led the pack to %1$s in the winter of the year %3$s and howled until the snow agreed to stay.', '%2$s guiou a matilha até %1$s no inverno do ano %3$s e uivou até a neve concordar em ficar.'),
        ('The oldest song of the pack says %2$s first lit the fire at %1$s in the year %3$s and never let it die.', 'A canção mais antiga da matilha diz que %2$s acendeu o primeiro fogo em %1$s no ano %3$s e nunca o deixou morrer.'),
        ('%2$s buried three brothers at %1$s in the year %3$s and named the place for the quiet that followed.', '%2$s enterrou três irmãos em %1$s no ano %3$s e deu ao lugar o nome do silêncio que se seguiu.'),
        ('In the year %3$s, %2$s drove the last stag from %1$s and swore the pack would keep the hunt there.', 'No ano %3$s, %2$s expulsou o último cervo de %1$s e jurou que a matilha manteria a caça ali.'),
        ('%2$s claimed %1$s with a spear thrown from the ridge in the year %3$s. The spear is still where it fell.', '%2$s tomou %1$s com uma lança arremessada do cume no ano %3$s. A lança continua onde caiu.'),
        ('Before the year %3$s the pack wandered. Then %2$s stopped at %1$s, and nobody had the heart to ask why.', 'Antes do ano %3$s a matilha vagava. Então %2$s parou em %1$s, e ninguém teve coragem de perguntar por quê.'),
    ],
    'order': [
        ('%2$s hung the first lantern at %1$s in the year %3$s and swore it would never go out while one hunter lived.', '%2$s pendurou a primeira lanterna em %1$s no ano %3$s e jurou que nunca se apagaria enquanto vivesse um caçador.'),
        ('The Order\'s rolls record that %2$s took the oath at %1$s in the year %3$s, with silver in one hand and salt in the other.', 'Os registros da Ordem dizem que %2$s fez o juramento em %1$s no ano %3$s, com prata numa mão e sal na outra.'),
        ('%2$s raised the walls of %1$s in the year %3$s from the stones of a house that had stopped answering its door.', '%2$s ergueu as muralhas de %1$s no ano %3$s com as pedras de uma casa que parou de atender à porta.'),
        ('In the year %3$s, %2$s rang the bell at %1$s for the first time. It has been rung for the dead ever since.', 'No ano %3$s, %2$s tocou o sino de %1$s pela primeira vez. Desde então ele só toca pelos mortos.'),
        ('%2$s found %1$s empty in the year %3$s and filled it with the work of a hundred patient hands.', '%2$s encontrou %1$s vazio no ano %3$s e o encheu com o trabalho de cem mãos pacientes.'),
        ('%2$s kept vigil at %1$s through the whole winter of the year %3$s. The thaw found the vigil still going.', '%2$s fez vigília em %1$s durante todo o inverno do ano %3$s. O degelo encontrou a vigília ainda de pé.'),
    ],
    'folk': [
        ('%2$s drove a stake into the mud at %1$s in the year %3$s and said, plainly, that this would do.', '%2$s cravou uma estaca na lama de %1$s no ano %3$s e disse, simplesmente, que ali serviria.'),
        ('The first barn of %1$s was raised by %2$s in the year %3$s and the second by everyone else, after the first burned.', 'O primeiro celeiro de %1$s foi erguido por %2$s no ano %3$s, e o segundo por todos os outros, depois que o primeiro queimou.'),
        ('Folk say %2$s found good water at %1$s in the year %3$s after three dry wells and one rude word.', 'O povo diz que %2$s achou boa água em %1$s no ano %3$s, depois de três poços secos e um palavrão.'),
        ('%2$s kept the ford at %1$s from the year %3$s and charged a copper, or a story, whichever was heavier.', '%2$s guardou o vau de %1$s a partir do ano %3$s e cobrava um cobre, ou uma história, o que pesasse mais.'),
        ('%2$s came to %1$s in the year %3$s with a cart, two goats and an argument that has not ended.', '%2$s chegou a %1$s no ano %3$s com uma carroça, duas cabras e uma discussão que não acabou.'),
        ('When the fields failed in the year %3$s, %2$s planted %1$s a second time, out of spite.', 'Quando os campos falharam no ano %3$s, %2$s plantou %1$s uma segunda vez, por teimosia.'),
    ],
    'dead': [
        ('No one remembers who laid %1$s down. The oldest stone carries the name %2$s, struck out and cut again in the year %3$s.', 'Ninguém lembra quem assentou %1$s. A pedra mais antiga traz o nome %2$s, riscado e gravado de novo no ano %3$s.'),
        ('%2$s was buried at %1$s in the year %3$s. The records stop there, and so, some say, did the burying.', '%2$s foi sepultado em %1$s no ano %3$s. Os registros param aí, e, dizem alguns, o sepultamento também.'),
        ('The last living hand to touch %1$s belonged to %2$s, in the year %3$s. It closed the door and forgot the key.', 'A última mão viva a tocar %1$s foi a de %2$s, no ano %3$s. Fechou a porta e esqueceu a chave.'),
        ('%1$s was sealed by %2$s in the year %3$s for a reason the seal does not give, and the seal is thorough.', '%2$s selou %1$s no ano %3$s por uma razão que o selo não diz, e o selo é minucioso.'),
        ('A scribe set down the name %2$s beside %1$s in the year %3$s and wrote nothing else, which says enough.', 'Um escriba anotou o nome %2$s ao lado de %1$s no ano %3$s e não escreveu mais nada, o que já diz o bastante.'),
        ('What stands at %1$s was a house of %2$s before the year %3$s. What lies under it was not.', 'O que se ergue em %1$s era uma casa de %2$s antes do ano %3$s. O que jaz sob ela não era.'),
    ],
    'wild': [
        ('%2$s slept at %1$s in the year %3$s and woke to find the place had grown a name around them.', '%2$s dormiu em %1$s no ano %3$s e acordou com o lugar tendo crescido um nome em volta.'),
        ('The old trackers say %2$s lost a path at %1$s in the year %3$s and found something that would not give it back.', 'Os rastreadores antigos dizem que %2$s perdeu uma trilha em %1$s no ano %3$s e achou algo que não quis devolvê-la.'),
        ('%1$s was never built. %2$s only noticed it in the year %3$s, and it noticed back.', 'Ninguém construiu %1$s. %2$s só reparou nele no ano %3$s, e ele reparou de volta.'),
        ('Moss took %1$s the year %2$s left it, which was the year %3$s. The moss has opinions about visitors.', 'O musgo tomou %1$s no ano em que %2$s o deixou, que foi o ano %3$s. O musgo tem opiniões sobre visitantes.'),
        ('Wolves, they say, showed %2$s the way to %1$s in the year %3$s and have regretted it quietly since.', 'Dizem que lobos mostraram a %2$s o caminho até %1$s no ano %3$s e se arrependeram em silêncio desde então.'),
        ('%2$s carved a mark at %1$s in the year %3$s. Nobody has dared read it twice.', '%2$s entalhou uma marca em %1$s no ano %3$s. Ninguém ousou lê-la duas vezes.'),
    ],
    'forge': [
        ('%2$s struck the first fire at %1$s in the year %3$s and has been quarrelling with the smoke ever since.', '%2$s acendeu o primeiro fogo em %1$s no ano %3$s e vem brigando com a fumaça desde então.'),
        ('The first ingot of %1$s was poured by %2$s in the year %3$s. It was too heavy to carry out, so they built around it.', 'O primeiro lingote de %1$s foi vazado por %2$s no ano %3$s. Era pesado demais para tirar dali, então construíram em volta.'),
        ('%2$s bought the coal rights to %1$s in the year %3$s and the right to be disagreed with, which came free.', '%2$s comprou os direitos do carvão de %1$s no ano %3$s e o direito de ser contrariado, que veio de graça.'),
        ('In the year %3$s the furnace at %1$s burned for forty nights. %2$s swore it was the metal singing.', 'No ano %3$s a fornalha de %1$s ardeu por quarenta noites. %2$s jurou que era o metal cantando.'),
        ('%2$s hung a hammer over the door of %1$s in the year %3$s. Whoever can lift it may open a ledger.', '%2$s pendurou um martelo sobre a porta de %1$s no ano %3$s. Quem conseguir erguê-lo pode abrir um livro-caixa.'),
        ('%2$s found ore under %1$s in the year %3$s and kept it secret for exactly one afternoon.', '%2$s achou minério sob %1$s no ano %3$s e guardou segredo por exatamente uma tarde.'),
    ],
}
