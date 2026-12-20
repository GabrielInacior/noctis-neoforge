"""Limiar census: what the generation setup of the Limiar produces, measured without running the game (like tools/gehena_census.py).

    python tools/limiar_census.py                 # every section
    python tools/limiar_census.py a c             # only some sections

Sections
  a  biome distribution: the climate is sampled from a replica of the noise router in noctis:limiar (same noises and scales as the
     data files, other permutation tables) and the biome of each sample is picked like Climate.ParameterList does. Prints the area
     share of every biome, the size of its regions, which biomes touch which, and how many a player meets within 3000 / 1000 blocks.
  b  what the Limiar may not contain: the biome table and the biome tag hold only Limiar biomes (no Gehena, no Overworld, none of the
     retired ones), nothing in the Limiar biomes is in minecraft:is_overworld, and every block state of the noise settings, the surface
     rule, the carvers and the features of every Limiar biome (and of the features that biome modifiers add) is a Noctis block or one of
     the few allowed vanilla states (air, water, lava, bedrock and the ordinary ores in gloamstone).
  c  mob spawn lists: the biome lists are empty (no vanilla mob), and the modifiers that reach a Limiar biome add only Limiar spirits
     (Fiends kinds with a limiar: habitat) or the four reused wraith-kin; per biome, how many kinds can spawn.
  d  structures: tools/limiar_structs_census.py, with the real biome table applied (starts per 100 x 100 chunks, nearest neighbour).

Exit status 1 when a check fails, so it can run next to tools/check.py.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gehena_census as G  # noqa: E402
import limiar_structs_census as S  # noqa: E402

ROOT, RES, D, W = G.ROOT, G.RES, G.D, G.W
SURFACE = ['pale_heath', 'shrine_downs', 'silverwood', 'gloam_marsh', 'wraith_moors', 'glass_cliffs', 'spirit_fen', 'mirror_shallows',
           'moon_pinewood', 'fang_thicket', 'rootfall', 'mist_grove']
CAVES = ['gloam_caverns', 'silverroot_hollows', 'moonshaft_caverns', 'mirror_grotto', 'mist_halls', 'bone_warrens']
LIMIAR = SURFACE + CAVES
LIMIAR_IDS = {'noctis:' + b for b in LIMIAR}
VANILLA_OK = {'air', 'cave_air', 'water', 'lava', 'bedrock', 'coal_ore', 'iron_ore', 'copper_ore', 'gold_ore', 'redstone_ore', 'lapis_ore', 'diamond_ore'}
REUSED = {'wailing_spirit', 'grave_herald', 'crypt_archer', 'grave_knight', 'young_werewolf', 'wild_werewolf', 'scarred_werewolf', 'packlord_werewolf'}
RADIUS = 3000
read = G.read


def load():
    dim = read(D / 'dimension/limiar.json')
    settings = read(W / 'noise_settings/limiar.json')
    return dim, settings, G.parse_table(dim)


def section_a(out, seeds=3):
    dim, settings, ents = load()
    names = [e[0] for e in ents]
    uniq = sorted(set(names), key=lambda b: (LIMIAR.index(b) if b in LIMIAR else 99, b))
    print('== a. biome distribution (replica of the noise router, %d seeds)' % seeds)
    print('   table: %d entries, %d biomes' % (len(ents), len(uniq)))
    step, n = 128, 160
    gx, gz = np.meshgrid((np.arange(n) - n // 2) * step, (np.arange(n) - n // 2) * step, indexing='ij')
    x, z = gx.ravel().astype(np.float64), gz.ravel().astype(np.float64)
    share = Counter()
    sizes = defaultdict(list)
    near, near1k, windows = [], [], []
    touch = defaultdict(Counter)
    rad, rad1 = RADIUS // step, 1000 // step
    yy, xx = np.ogrid[-rad:rad + 1, -rad:rad + 1]
    disc = (yy * yy + xx * xx) <= rad * rad
    yy1, xx1 = np.ogrid[-rad1:rad1 + 1, -rad1:rad1 + 1]
    disc1 = (yy1 * yy1 + xx1 * xx1) <= rad1 * rad1
    for seed in range(seeds):
        r = G.Router(settings, 1000 + seed)
        c = r.climate(x, z)
        surf = np.array([names[i] for i in G.pick_biome(ents, c, 0.0)]).reshape(n, n)
        for b in uniq:
            share[b] += int((surf == b).sum())
        for px in range(rad, n - rad, 10):
            for pz in range(rad, n - rad, 10):
                near.append(len(set(surf[px - rad:px + rad + 1, pz - rad:pz + rad + 1][disc].tolist())))
                near1k.append(len(set(surf[px - rad1:px + rad1 + 1, pz - rad1:pz + rad1 + 1][disc1].tolist())))
        for b, v in G.components(surf).items():
            sizes[b] += v
        for da, db in ((1, 0), (0, 1)):
            a = surf[:n - da, :n - db].ravel()
            bb = surf[da:, db:].ravel()
            for p, q in zip(a.tolist(), bb.tolist()):
                if p != q:
                    touch[p][q] += 1
                    touch[q][p] += 1
        w = 6000 // step
        for px in range(0, n - w, 6):
            for pz in range(0, n - w, 6):
                win = surf[px:px + w, pz:pz + w]
                windows.append({b: float((win == b).mean()) for b in SURFACE})
    tot = sum(share.values())
    res = {}
    print('   %-18s %7s' % ('biome', 'share'))
    for b in SURFACE:
        s = share[b] / tot * 100
        sz = np.array(sizes.get(b, [0]), dtype=np.float64)
        weighted = (sz * sz).sum() / max(1.0, sz.sum()) * step * step
        res[b] = round(s, 2)
        print('   %-18s %6.2f%%  %-24s %4d regions; a point lies in a region of %5.2f km2 (about %4d blocks across)' % (
            b, s, '#' * int(s), len(sizes.get(b, [])), weighted / 1e6, int((weighted * 4 / np.pi) ** .5) if weighted else 0))
    missing = [b for b in SURFACE if share[b] == 0]
    print('   distinct biomes within %d blocks of a point: mean %.1f, min %d; within 1000 blocks: mean %.1f, min %d' % (
        RADIUS, np.mean(near), np.min(near), np.mean(near1k), np.min(near1k)))
    miss = {b: 100 * np.mean([w_[b] < 0.01 for w_ in windows]) for b in SURFACE}
    low = {b: 100 * np.quantile([w_[b] for w_ in windows], .05) for b in SURFACE}
    print('   6000 x 6000 windows (%d) where a biome is under 1%% (counts as missing in LimiarGenTest): ' % len(windows) + (
        ', '.join('%s %.0f%%' % (b, v) for b, v in miss.items() if v) or 'none'))
    print('   5th percentile of the share per biome: ' + ', '.join('%s %.1f%%' % (b, v) for b, v in sorted(low.items(), key=lambda t: t[1])))
    print('   neighbours (share of the border length):')
    for b in SURFACE:
        t = sum(touch[b].values()) or 1
        print('     %-16s ' % b + ', '.join('%s %d%%' % (k, 100 * v / t) for k, v in touch[b].most_common(4)))
    top = max(res.items(), key=lambda kv: kv[1])
    low_b = min(res.items(), key=lambda kv: kv[1])
    print('   biggest %s %.1f%%, smallest %s %.1f%%' % (top[0], top[1], low_b[0], low_b[1]))
    ug = Counter(np.array(names)[G.pick_biome(ents, G.Router(settings, 1000).climate(x, z), 0.6)].tolist())
    print('   underground (depth 0.6): ' + ', '.join('%s %.0f%%' % (b, ug[b] / x.size * 100) for b in CAVES))
    fails = ['biome never appears: ' + b for b in missing]
    fails += ['cave biome under 2%% of the underground: %s %.1f%%' % (b, ug[b] / x.size * 100) for b in CAVES if ug[b] / x.size < 0.02]
    fails += ['biome in under 1%% of every 6000 window: %s' % b for b, v in miss.items() if v > 25]
    if top[1] > 30:
        fails.append('one biome covers %.0f%%' % top[1])
    out['a'] = {'share': res, 'near_mean': float(np.mean(near))}
    return fails


# ======================================================================================= b: what may not be here
def states(node, into):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == 'debug_settings':
                continue
            if k == 'Name' and isinstance(v, str):
                into.add(v)
            elif k == 'blocks' and not isinstance(v, dict):
                into.update([v] if isinstance(v, str) else v)
            states(v, into)
    elif isinstance(node, list):
        for x in node:
            states(x, into)


def tag_blocks(node, into):
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ('replaceable', 'valid_blocks', 'tag') and isinstance(v, str):
                ident = v[1:] if v.startswith('#') else v
                if ident.startswith('noctis:'):
                    into.update(G.tag_values('block', ident))
            tag_blocks(v, into)
    elif isinstance(node, list):
        for x in node:
            tag_blocks(x, into)


def feature_json(ident):
    ns, p = ident.split(':')
    for kind in ('placed_feature',):
        f = W / kind / (p + '.json')
        if f.exists():
            return read(f)
    return None


def modifier_hits():
    """Biome modifiers that reach a Limiar biome: (file, document)."""
    out = []
    for f in sorted((D / 'neoforge/biome_modifier').glob('*.json')):
        m = read(f)
        if G.resolve_biomes(m['biomes']) & LIMIAR_IDS:
            out.append((f.stem, m))
    return out


def section_b(out):
    print('\n== b. what the Limiar may not contain')
    fails = []
    dim, settings, ents = load()
    table = {'noctis:' + e[0] for e in ents}
    tagged = G.resolve_biomes('#noctis:is_limiar')
    ow = G.resolve_biomes('#minecraft:is_overworld')
    print('   biomes in the table: %d; in noctis:is_limiar: %d; in minecraft:is_overworld: %d' % (len(table), len(tagged), len(table & ow)))
    if table != LIMIAR_IDS or tagged != LIMIAR_IDS:
        fails.append('biome table or tag is not exactly the nine Limiar biomes: %s' % sorted((table | tagged) ^ LIMIAR_IDS))
    if table & ow or tagged & ow:
        fails.append('a Limiar biome is in minecraft:is_overworld')
    old = sorted(table & {'noctis:' + b for b in ('bosque_rubro', 'vale_lunar', 'ashen_moor', 'gilded_hollow', 'vein_hollows', 'moon_grotto')})
    gehena = sorted(table & G.GEHENA_IDS)
    print('   retired or Gehena biomes in the table: %s' % (old + gehena or 'none'))
    fails += ['retired or Gehena biome: ' + x for x in old + gehena]
    if dim['generator']['settings'] != 'noctis:limiar':
        fails.append('dimension does not use noctis:limiar noise settings')
    # every block state reachable
    blocks = set()
    states(settings, blocks)
    tag_blocks(settings, blocks)
    for c in (W / 'configured_carver/limiar').glob('*.json'):
        cv = read(c)
        states(cv, blocks)
        tag_blocks(cv, blocks)
    seen_features = 0
    biomes = {b: read(W / 'biome' / (b + '.json')) for b in LIMIAR}
    for b, bj in biomes.items():
        for step in bj['features']:
            for f in step:
                pj = feature_json(f)
                if not pj:
                    fails.append('%s: missing placed feature %s' % (b, f))
                    continue
                seen_features += 1
                states(pj, blocks)
                tag_blocks(pj, blocks)
                cf = pj['feature']
                if cf.startswith('minecraft:'):
                    fails.append('%s: vanilla configured feature %s' % (b, cf))
                    continue
                cfj = W / 'configured_feature' / (cf.split(':')[1] + '.json')
                if cfj.exists():
                    states(read(cfj), blocks)
                    tag_blocks(read(cfj), blocks)
    # features that biome modifiers add
    extra = []
    for stem, m in modifier_hits():
        if m['type'] == 'neoforge:add_features':
            fs = m['features'] if isinstance(m['features'], list) else [m['features']]
            extra += [(stem, x) for x in fs]
    for stem, f in extra:
        pj = feature_json(f)
        if pj:
            states(pj, blocks)
        else:
            fails.append('modifier %s adds %s, which is not a Noctis placed feature' % (stem, f))
    vanilla = sorted({x[10:] for x in blocks if x.startswith('minecraft:')})
    bad = [x for x in vanilla if x not in VANILLA_OK]
    print('   block states and tags reachable from the noise settings, carvers and features of the Limiar biomes: %d blocks, %d placed features checked' % (len(blocks), seen_features))
    print('   vanilla blocks among them: %s; outside the allowance: %s' % (', '.join(vanilla), ', '.join(bad) or 'none'))
    fails += ['vanilla block in the Limiar: ' + x for x in bad]
    for stem, m in modifier_hits():
        print('   modifier reaching the Limiar: %-34s %s' % (stem, m['type']))
    adders = [stem for stem, m in modifier_hits() if m['type'] == 'neoforge:add_features' and not stem.startswith('limiar_')]
    if adders:
        print('   feature modifiers from other dimensions that reach the Limiar: ' + ', '.join(adders))
        fails += ['feature modifier reaches the Limiar: ' + x for x in adders]
    ground = set(G.tag_values('block', 'noctis:limiar_carver_replaceables'))
    print('   carvers replace only: %d Noctis blocks and ores' % len(ground))
    out['b'] = {'vanilla_blocks': vanilla}
    return fails


# ======================================================================================= c: mobs
def fiend_habitats():
    return {k: h for k, _, h in G.fiend_kinds()}


def section_c(out):
    print('\n== c. mob spawn lists')
    fails = []
    hab = fiend_habitats()
    own = {k for k, h in hab.items() if h.startswith('limiar:')}
    print('   Fiends kinds with a Limiar habitat: %d (%s); reused: %s' % (len(own), ', '.join(sorted(own)), ', '.join(sorted(REUSED))))
    reach = {b: [] for b in LIMIAR}
    leaks = []
    for stem, m in modifier_hits():
        if m['type'] not in ('neoforge:add_spawns', 'neoforge:remove_spawns'):
            continue
        sp = m.get('spawners', [])
        sp = sp if isinstance(sp, list) else [sp]
        for b in sorted(G.resolve_biomes(m['biomes']) & LIMIAR_IDS):
            reach[b[7:]] += [(s['type'], s.get('weight'), s.get('minCount'), s.get('maxCount')) for s in sp]
        for s in sp:
            t = s['type'].split(':')[-1]
            if not s['type'].startswith('noctis:') or (t not in own and t not in REUSED):
                leaks.append('%s adds %s' % (stem, s['type']))
    print('   %-17s %s' % ('biome', 'kinds that can spawn (weight, group)'))
    for b in LIMIAR:
        bj = read(W / 'biome' / (b + '.json'))
        listed = [(c, m['type']) for c, v in bj['spawners'].items() for m in v]
        if listed:
            fails.append('%s: its own spawner lists must be empty, found %s' % (b, listed))
        if bj.get('spawn_costs'):
            fails.append(b + ': spawn_costs must be empty')
        kinds = sorted({t[7:] for t, *_ in reach[b]})
        print('   %-17s %d: %s' % (b, len(kinds), ', '.join('%s(%s,%s-%s)' % (t[7:], w, lo, hi) for t, w, lo, hi in reach[b])))
        if len(kinds) < 3:
            fails.append('%s: only %d spirit kinds spawn' % (b, len(kinds)))
    print('   spawn modifiers that add anything but a Limiar spirit or the four reused: ' + ('; '.join(leaks) or 'none'))
    fails += leaks
    used = {t[7:] for v in reach.values() for t, *_ in v}
    unplaced = sorted(own - used)
    print('   Limiar kinds that never spawn: %s' % (', '.join(unplaced) or 'none'))
    fails += ['Limiar kind never spawns: ' + k for k in unplaced]
    # Limiar spirits must not be added to other dimensions
    outside = []
    for f in sorted((D / 'neoforge/biome_modifier').glob('*.json')):
        m = read(f)
        sp = m.get('spawners', [])
        for s in (sp if isinstance(sp, list) else [sp]):
            if s.get('type', '').split(':')[-1] in own and (G.resolve_biomes(m['biomes']) - LIMIAR_IDS):
                outside.append(f.stem)
    print('   Limiar spirits that a modifier adds to another dimension: ' + (', '.join(outside) or 'none'))
    fails += ['Limiar kind outside the Limiar: ' + x for x in outside]
    out['c'] = {b: sorted({t[7:] for t, *_ in v}) for b, v in reach.items()}
    return fails


# ======================================================================================= d: structures
def section_d(out):
    print('\n== d. structures')
    dim, settings, ents = load()
    names = [e[0] for e in ents]
    routers = {}

    def biome_fn(xs, zs, seed):
        r = routers.setdefault(seed, G.Router(settings, 1000 + seed))
        c = r.climate(xs, zs)
        return [names[i] for i in G.pick_biome(ents, c, 0.0)]

    bad = S.exclusive()
    print('   structures that are not Limiar structures but can start in a Limiar biome: ' + (str(len(bad)) if bad else 'none'))
    for b in bad:
        print('     ' + b)
    res = S.simulate(biome_fn)
    fails = list(bad)
    if res['nn_min'] < S.MIN_GAP:
        fails.append('two Limiar structures %d chunks apart (minimum wanted %d)' % (res['nn_min'], S.MIN_GAP))
    if res['per_100x100'] > 7.0:
        fails.append('%.2f structures per 100 x 100 chunks: the Limiar must stay sparse (Gehena has 4.4; the werewolf camps, shrines and dens raised the cap from 3 to 7 on 19/12/2026)' % res['per_100x100'])
    # every site must have a biome that exists
    for sid, mem in S.limiar_sets().items():
        for s, (w, hit) in mem.items():
            if not hit:
                fails.append(s + ' has no Limiar biome')
    out['d'] = res
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('sections', nargs='*', default=['a', 'b', 'c', 'd'])
    ap.add_argument('--json')
    a = ap.parse_args()
    out, fails = {}, []
    for s in a.sections:
        fails += {'a': section_a, 'b': section_b, 'c': section_c, 'd': section_d}[s](out)
    print('\n== result: ' + ('OK' if not fails else 'FAILED'))
    for f in fails:
        print('   ' + f)
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=2, default=str), encoding='utf8')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
