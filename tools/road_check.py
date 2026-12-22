#!/usr/bin/env python3
"""Proves the Road of Realms (docs/PROGRESSION_REALMS.md) can be walked in survival: every requirement of every step is obtainable by the
stage it is asked at, and each realm really is the only source of the thing that the road takes from it. Built on the solver of
progression_audit.py; run by tools/check.py.

  python tools/road_check.py
"""
import contextlib, io, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import progression_audit as A  # noqa: E402

# step -> (latest audit stage it may first be reachable at, items the step asks for; "a|b|c" = any one)
STEPS = [
    ('trial', 2, ['noctis:pact_altar', 'noctis:blood_vial', 'noctis:vampire_fang', 'noctis:grave_dust', 'noctis:beast_pelt', 'noctis:zealot_sigil']),
    ('nether', 3, ['minecraft:blaze_rod', 'noctis:cinnabar', 'noctis:vermilion_ingot']),
    ('sovereign', 3, ['noctis:espelho', 'minecraft:ender_eye', 'noctis:bloodstone|noctis:moonsteel|noctis:sunstone', 'noctis:pact_altar',
                      'noctis:vesper_heart|noctis:fang_crown|noctis:dawn_sigil', 'noctis:mirror_silver']),
    ('vharn', 4, ['noctis:pilgrim_key', 'noctis:ichor', 'minecraft:magma_cream', 'noctis:cinder_heart']),
    ('nyx', 4, ['minecraft:chorus_fruit', 'noctis:void_eye']),
    ('gate', 5, ['noctis:profane_obsidian', 'noctis:mirror_silver', 'noctis:hemolite|noctis:ichor']),
    ('crown', 6, ['noctis:royal_garnet', 'noctis:veil_silver', 'noctis:cinder_opal', 'noctis:thorn_diadem|noctis:hollow_eye|noctis:ashen_halo']),
    ('seraph', 6, ['noctis:eclipse_shard', 'noctis:gehenite_ingot', 'noctis:spirit_pearl', 'noctis:primordial_core']),
]
# (realm whose sources are removed, items that must then be out of reach)
EXCLUSIVE = [
    ('nether', ['noctis:cinnabar', 'noctis:vermilion_ingot', 'noctis:cinder_heart']),
    ('limiar', ['noctis:mirror_silver', 'noctis:spirit_quartz', 'noctis:raw_spirit_iron']),
    ('gehena', ['noctis:raw_gehenite', 'noctis:primordial_core']),
    ('end', ['noctis:void_eye']),
]


def realm(source):
    """The realm a source lies in, or '' when it is not tied to one."""
    kind, _, _, _, gates, label = source
    low = label.lower()
    for dim in ('nether', 'limiar', 'gehena'):
        if dim + ' worldgen' in low or dim + ' terrain' in low or dim + ' wonders' in low:
            return dim
    if kind == 'drop':
        if '(limiar)' in low:
            return 'limiar'
        if '(structure ' in low:
            dims = A.STRUCT_STAGE.get(low.split('(structure ')[1].split(')')[0], (0, ''))[1]
            return dims if dims in ('nether', 'limiar', 'gehena', 'end') else ''
    if kind == 'boss':
        text = ' '.join(gates)
        return 'nether' if '(Nether)' in text else 'end' if '(End)' in text else 'gehena' if 'Gehena' in text or 'King' in text or 'Seraph' in text else ''
    if kind == 'loot' and gates and gates[0].startswith('Structure: '):
        dims = A.STRUCT_STAGE.get(gates[0][11:], (0, ''))[1]
        return dims if dims in ('nether', 'limiar', 'gehena', 'end') else ''
    return ''


def main():
    with contextlib.redirect_stdout(io.StringIO()):
        A.build()
    errors = []
    full = dict(A.D)

    def stage(item):
        if item in full:
            return full[item][0]
        return A.vanilla_gate(item)[0] if item.startswith('minecraft:') else None

    for step, latest, needs in STEPS:
        for need in needs:
            found = [s for s in (stage(i) for i in need.split('|')) if s is not None]
            if not found:
                errors.append('%s: %s cannot be obtained' % (step, need))
            elif min(found) > latest:
                errors.append('%s: %s first reachable at stage %d, asked at %d' % (step, need, min(found), latest))
    everything = list(A.SOURCES)
    for dim, items in EXCLUSIVE:
        # "exclusive" means mined, hunted or looted: what a counter sells for coin is reported as a second route, not counted
        A.SOURCES[:] = [s for s in everything if realm(s) != dim and s[0] != 'trade']
        A.D.clear()
        A.solve()
        for item in items:
            if item in A.D:
                errors.append('without the %s, %s is still obtainable (%s)' % (dim, item, A.D[item][2]))
    A.SOURCES[:] = everything
    for dim, items in EXCLUSIVE:
        for item in items:
            shops = sorted({s[5][5:] for s in everything if s[0] == 'trade' and item in s[1]})
            if shops:
                print('note: %s is also sold at %s' % (item, ', '.join(shops)))
    for e in errors:
        print('ROAD:', e)
    print('road: %d steps, %d requirements, %d realm exclusivity checks, %d errors'
          % (len(STEPS), sum(len(s[2]) for s in STEPS), sum(len(e[1]) for e in EXCLUSIVE), len(errors)))
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
