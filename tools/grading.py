"""Writes Noctis colour grades: one post_effect chain per Gehena biome and for the Blood Moon."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / 'src/main/resources/assets/noctis/post_effect'
# lift, gain, shadow tint, highlight tint, contrast, saturation, vignette, bloom
GRADES = {
    'thornlands':        ((.04, .0, .02), (1.05, .92, .95), (.10, -.02, .03), (.06, .02, -.02), 1.10, 1.15, .45, .9),
    'weeping_grove':     ((.02, .01, .04), (.92, .94, 1.0), (.02, .0, .08), (.04, .05, .02), 1.12, .85, .6, .7),
    'sanguine_sea':      ((.06, .0, .01), (1.08, .88, .9), (.14, -.03, .0), (.08, .02, .0), 1.08, 1.2, .5, 1.0),
    'vein_caverns':      ((.05, .0, .0), (1.1, .9, .9), (.12, -.02, .02), (.1, .03, .0), 1.15, 1.25, .65, 1.4),
    'ivory_wastes':      ((.03, .03, .05), (1.02, 1.0, 1.06), (.02, .02, .07), (.06, .04, .0), 1.05, .8, .4, .8),
    'hollow_deeps':      ((.01, .02, .05), (.95, 1.0, 1.1), (-.02, .02, .1), (.02, .06, .1), 1.12, 1.05, .6, 1.6),
    'mirror_lakes':      ((.03, .04, .07), (1.0, 1.04, 1.12), (.0, .03, .1), (.05, .05, .08), 1.04, 1.0, .35, 1.2),
    'ember_fen':         ((.05, .02, .0), (1.12, .98, .85), (.08, .02, -.04), (.12, .06, -.03), 1.12, 1.2, .55, 1.3),
    'obsidian_spires':   ((.03, .0, .05), (1.0, .9, 1.08), (.06, -.02, .1), (.1, .04, .0), 1.18, 1.1, .6, 1.3),
    'glacier_of_sorrow': ((.03, .05, .08), (.98, 1.04, 1.12), (.0, .04, .12), (.04, .06, .08), 1.06, .85, .4, .9),
    'frozen_catacombs':  ((.02, .04, .07), (.92, 1.0, 1.12), (.0, .04, .12), (.02, .06, .1), 1.14, .8, .65, 1.1),
    'salt_of_ashes':     ((.04, .04, .04), (1.0, .98, .95), (.02, .02, .03), (.05, .04, .02), 1.08, .6, .5, .6),
    'penitent_dunes':    ((.05, .03, .0), (1.1, 1.02, .88), (.06, .02, -.02), (.1, .07, -.02), 1.06, 1.1, .45, 1.0),
    'charnel_fields':    ((.06, .01, .0), (1.08, .9, .86), (.12, -.02, -.02), (.08, .04, .0), 1.12, 1.05, .55, .8),
    'flesh_maw':         ((.07, .0, .01), (1.12, .86, .88), (.16, -.03, .01), (.1, .04, -.01), 1.16, 1.3, .7, 1.5),
    'blood_moon':        ((.07, .0, .0), (1.1, .8, .8), (.16, -.04, -.02), (.1, .0, -.02), 1.12, 1.1, .7, 1.0),
}

def chain(g):
    lift, gain, st, ht, con, sat, vig, bloom = g
    u = lambda n, t, v: dict(name=n, type=t, value=v)
    return {
        'targets': {'swap': {}},
        'passes': [
            {'vertex_shader': 'minecraft:core/screenquad', 'fragment_shader': 'noctis:post/grade',
             'inputs': [{'sampler_name': 'In', 'target': 'minecraft:main'}], 'output': 'swap',
             'uniforms': {'GradeConfig': [u('Lift', 'vec3', list(lift)), u('Gain', 'vec3', list(gain)),
                                          u('ShadowTint', 'vec3', list(st)), u('HighlightTint', 'vec3', list(ht)),
                                          u('Contrast', 'float', con), u('Saturation', 'float', sat),
                                          u('Vignette', 'float', vig), u('Bloom', 'float', bloom)]}},
            {'vertex_shader': 'minecraft:core/screenquad', 'fragment_shader': 'minecraft:post/blit',
             'inputs': [{'sampler_name': 'In', 'target': 'swap'}], 'output': 'minecraft:main',
             'uniforms': {'BlitConfig': [u('ColorModulate', 'vec4', [1.0, 1.0, 1.0, 1.0])]}},
        ]}

OUT.mkdir(parents=True, exist_ok=True)
for name, g in GRADES.items():
    (OUT / f'grade_{name}.json').write_text(json.dumps(chain(g), indent=2))
print(len(GRADES), 'grades')
