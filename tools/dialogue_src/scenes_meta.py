"""No scenes here: the documentation of the flags and ripples that the first fifteen scenes (scenes_core, scenes_pacts,
scenes_world) already use. tools/dialogue_check.py reads these dicts to write docs/DIALOGUE_FLAGS.md."""

SCENES = []

FLAGS = {
    'asked_nemesis': 'The player has asked a resident about a named Nemesis at least once.',
    'backed_elda': 'The player backed Elda, the merciless candidate, for an empty seat; succession_resolves reads it.',
    'backed_elda_rival': 'In a rivalry the player chose to strengthen Elda although the giver wanted her stopped.',
    'backed_marta': 'The player backed Marta, the enduring candidate, for an empty seat; succession_resolves reads it.',
    'backed_none': 'The player refused to back either candidate, or forced them to settle it quietly.',
    'betrayed_plotter': 'The player told Elda about the plot against her; the plotter is lost for good.',
    'broke_guest': 'At a pack moot the player had a guest broken; other packs do not forgive it.',
    'captured_nemesis': 'The player took a kneeling Nemesis alive.',
    'court_seat': 'The Prince promised the player a seat at the next court.',
    'court_servant': 'The player took service with the Prince through the Seneschal.',
    'defend_target_leader': 'In a defence the player promised to kill the raid leader personally.',
    'dominated_witness': 'The player erased a Masquerade witness\'s memory with Dominate.',
    'hunt_haggled': 'The player bargained a hunt purse upward; givers may refuse a second haggle.',
    'interrogated_nemesis': 'The player made a Nemesis talk before deciding its fate.',
    'kept_trophy': 'The player kept a Nemesis trophy instead of giving it to the faction.',
    'lied_witness': 'The player talked a Masquerade witness into doubting their own eyes.',
    'murdered_witness': 'The player killed a mortal witness to keep the Masquerade.',
    'oath_creed': 'The player swore the chapter oath by the creed.',
    'oath_mercy': 'The player swore the chapter oath by mercy where it is deserved.',
    'oath_results': 'The player swore the chapter oath by results.',
    'sabotaged_elda': 'In a rivalry the player agreed to make Elda\'s duel go badly.',
    'safe_passage': 'The Prince granted the player a season of safe passage through the city.',
    'sat_throne': 'The player sat on the Prince\'s throne in open court.',
    'spared_nemesis': 'The player spared a Nemesis on its knees; nemesis_returns is scheduled.',
    'told_truth': 'The player told a Masquerade witness the truth.',
    'vouched_stranger': 'At a pack moot the player vouched for the stranger and answers for his bite.',
}
