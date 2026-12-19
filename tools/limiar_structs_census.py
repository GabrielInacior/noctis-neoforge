"""Structures of the Limiar, measured without running the game (the structure half of tools/limiar_census.py).

    python tools/limiar_structs_census.py            exclusivity check, set table and the placement simulation

`limiar_sets()`        {set id: {structure id: (weight, Limiar biomes that allow it)}} for every set that can start in a Limiar biome
`exclusive()`          problems: any structure that is not a Limiar structure and can start in a Limiar biome (empty list = clean)
`simulate(biome_fn)`   the real placement (RandomSpread + exclusion zones, as tools/gehena_census.py section d) over a square of chunks.
                       biome_fn(xs, zs, seed) -> list of biome names (without namespace) at block coordinates; None applies no biome test.
                       Prints starts per 100 x 100 chunks, the nearest-neighbour distance and the pairs closer than MIN_GAP chunks; returns a dict.

Exit status 1 when a non-Limiar structure can start in the Limiar or two Limiar structures are closer than MIN_GAP chunks.
"""
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gehena_census as G  # noqa: E402

W, D = G.W, G.D
LIMIAR_STRUCTURES = {'vigil_chapel', 'moon_circle', 'ferry_landing', 'mirror_shrine', 'wraith_ruin', 'sovereign_dais', 'pack_camp', 'moon_shrine', 'wolf_den',
                     'moonhowl_circle', 'thornhide_grove', 'ashen_warren', 'ashen_warcamp'}
OLD = {'bosque_rubro', 'vale_lunar', 'ashen_moor', 'gilded_hollow', 'vein_hollows', 'moon_grotto'}
MIN_GAP = 12


def limiar_biomes():
    """The Limiar biomes: the noctis:is_limiar tag plus the retired ones (a structure must not be left in those either)."""
    tag = D / 'tags/worldgen/biome/is_limiar.json'
    cur = G.resolve_biomes('#noctis:is_limiar') if tag.exists() else set()
    return cur | {'noctis:' + b for b in OLD}


def limiar_sets():
    lim = limiar_biomes()
    out = {}
    for f in sorted((W / 'structure_set').glob('*.json')):
        members = {}
        for s in G.read(f)['structures']:
            stf = W / 'structure' / (s['structure'].split(':')[1] + '.json')
            if not stf.exists():
                continue
            hit = G.resolve_biomes(G.read(stf)['biomes']) & lim
            if hit:
                members[s['structure']] = (s['weight'], hit)
        if members:
            out['noctis:' + f.stem] = members
    return out


def exclusive():
    bad = []
    for sid, mem in limiar_sets().items():
        for s in mem:
            if s.split(':')[1] not in LIMIAR_STRUCTURES:
                bad.append('%s (set %s) can start in %s' % (s, sid, ', '.join(sorted(b[7:] for b in mem[s][1]))))
    # structures that no set holds cannot generate; structure sets outside noctis (vanilla) never name noctis structures
    return bad


def simulate(biome_fn=None, seeds=3, half=300, verbose=True):
    gs = {k: v for k, v in limiar_sets().items()}
    total, area, near6 = 0, 0, 0
    per_set, per_struct, pairs, nn_all = Counter(), Counter(), Counter(), []
    for seed in range(seeds):
        S = G.Sets(seed * 7919 + 12345)
        starts = []
        for sid in gs:
            sp = S.sets[sid]['placement']['spacing']
            for gx in range(-half // sp - 1, half // sp + 1):
                for gz in range(-half // sp - 1, half // sp + 1):
                    x, z = S.potential(sid, gx * sp, gz * sp)
                    if -half <= x < half and -half <= z < half and S.is_chunk(sid, x, z):
                        starts.append((sid, x, z))
        if biome_fn and starts:
            xs = np.array([s[1] * 16 + 8 for s in starts], dtype=np.float64)
            zs = np.array([s[2] * 16 + 8 for s in starts], dtype=np.float64)
            names = biome_fn(xs, zs, seed)
        else:
            names = [None] * len(starts)
        placed = []
        for (sid, x, z), b in zip(starts, names):
            if b is None:
                placed.append((sid, x, z, None))
                continue
            ok = [s for s, (w, h) in gs[sid].items() if 'noctis:' + b in h]
            if ok:
                placed.append((sid, x, z, ok))
        total += len(placed)
        area += (2 * half) ** 2
        for p in placed:
            per_set[p[0][7:]] += 1
        for i, a in enumerate(placed):
            best = 10 ** 9
            for j, c in enumerate(placed):
                if i != j:
                    d = max(abs(a[1] - c[1]), abs(a[2] - c[2]))
                    best = min(best, d)
                    if j > i and d < MIN_GAP:
                        pairs[(a[0][7:], c[0][7:])] += 1
                    if j > i and d <= 6:
                        near6 += 1
            nn_all.append(best)
    nn = np.array(nn_all or [0])
    dens = total / max(1, area) * 10000
    if verbose:
        print('   set                      spc  sep  exclusions                         structures')
        for sid, mem in gs.items():
            p = G.read(W / 'structure_set' / (sid[7:] + '.json'))['placement']
            ez = ', '.join('%s:%d' % (z['other_set'][7:], z['chunk_count']) for z in G.Sets.zones(p)) or '-'
            print('   %-24s %4d %4d  %-34s %s' % (sid[7:], p['spacing'], p['separation'], ez, ', '.join('%s x%d' % (s[7:], w) for s, (w, h) in mem.items())))
        print('   simulation (%d seeds, %d x %d chunks each%s): %d starts, %.2f per 100 x 100 chunks (Gehena: 4.4)' % (
            seeds, 2 * half, 2 * half, ', Limiar biomes applied' if biome_fn else ', no biome test: an upper bound', total, dens))
        print('   nearest neighbour (chunks, Chebyshev): min %d, median %d; pairs closer than %d chunks: %d; within 6: %d' % (
            nn.min(), np.median(nn), MIN_GAP, sum(pairs.values()), near6))
        print('   starts per set: ' + ', '.join('%s %d' % kv for kv in per_set.most_common()))
    return {'per_100x100': dens, 'nn_min': int(nn.min()), 'pairs_below_gap': sum(pairs.values()), 'per_set': dict(per_set)}


def main():
    bad = exclusive()
    print('== Limiar structures')
    print('   structures that are not Limiar structures but can start in a Limiar biome: ' + (str(len(bad)) if bad else 'none'))
    for b in bad:
        print('     ' + b)
    res = simulate()
    fails = list(bad)
    if res['nn_min'] < MIN_GAP:
        fails.append('two Limiar structures %d chunks apart (minimum wanted %d)' % (res['nn_min'], MIN_GAP))
    print('   %s' % ('OK' if not fails else 'FAILED: ' + '; '.join(fails)))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
