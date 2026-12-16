"""Gehena census: what the generation setup of the Gehena dimension produces, measured without running the game.

    python tools/gehena_census.py                 # every section
    python tools/gehena_census.py a c             # only some sections
    python tools/gehena_census.py --json out.json # also write the numbers
    python tools/gehena_census.py --fast          # skip the slow scan of the structure templates (section b)

Sections
  a  biome distribution. The climate parameters (temperature, humidity, continentalness, erosion, weirdness)
     are sampled from a replica of the noise router in noctis:gehena (same noise definitions, octaves and
     scales as the data files; the permutation tables come from another random generator, so values differ
     from a real world but the statistics are the same). The biome of each sample is picked like
     Climate.ParameterList does (nearest box, squared distances). Prints the area share of every biome, how
     many different surface biomes a player meets within 3000 blocks of a point and the size of the regions.
  b  vanilla (minecraft:) blocks that Gehena can place: noise settings, surface rules, carvers, every feature
     of every Gehena biome (including features that biome modifiers add) and the templates of the structures.
  c  mob spawn lists of every Gehena biome: vanilla mobs, Noctis fiends, and which biome modifiers reach
     Gehena biomes (Overworld lists must not).
  d  structure sets that reach Gehena: spacing, separation, exclusion zones, and a simulation of the real
     placement algorithm (RandomSpreadStructurePlacement + exclusion zones) that counts how close two
     structures come to each other.

Exit status is 1 when a check fails (vanilla block outside the allowlist, vanilla mob in a Gehena spawner,
a biome that never wins, two structures closer than MIN_GAP chunks...), so it can run next to tools/check.py.
"""
import argparse
import json
import re
import sys
import zipfile
import zlib
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / 'src/main/resources'
D = RES / 'data/noctis'
W = D / 'worldgen'
JAR = ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.0.19-beta-merged.jar'

SURFACE = ['thornlands', 'weeping_grove', 'sanguine_sea', 'charnel_fields', 'ivory_wastes', 'mirror_lakes', 'ember_fen',
           'obsidian_spires', 'glacier_of_sorrow', 'salt_of_ashes', 'penitent_dunes']
CAVES = ['vein_caverns', 'flesh_maw', 'hollow_deeps', 'frozen_catacombs']
GEHENA = SURFACE + CAVES
# Vanilla blocks Gehena may place: the void floor, air, and lava or fire (lava becomes hellfire when a chunk is
# generated, see br.noctis.Hellfire; water becomes blood, see br.noctis.Blood).
ALLOW_BLOCKS = {'minecraft:air', 'minecraft:cave_air', 'minecraft:bedrock', 'minecraft:lava', 'minecraft:fire', 'minecraft:soul_fire'}
MIN_GAP = 12          # chunks between any two Gehena structures (check d)
RADIUS = 3000         # blocks, check a


def read(p):
    return json.loads(Path(p).read_text(encoding='utf8'))


class Jar:
    def __init__(self):
        self.z = zipfile.ZipFile(JAR) if JAR.exists() else None
        self.names = set(self.z.namelist()) if self.z else set()

    def json(self, path):
        return json.loads(self.z.read('data/minecraft/' + path).decode())

    def has(self, path):
        return 'data/minecraft/' + path in self.names


JARX = Jar()


def tag_values(kind, ident, seen=None):
    """Flatten a tag (biome, entity_type, block...) into a set of ids, following nested #tags."""
    seen = seen if seen is not None else set()
    ns, name = ident.split(':', 1)
    if (kind, ident) in seen:
        return set()
    seen.add((kind, ident))
    out = set()
    docs = []
    f = RES / 'data' / ns / 'tags' / kind / (name + '.json')
    if f.exists():
        docs.append(read(f))
    if ns == 'minecraft' and JARX.z and JARX.has(f'tags/{kind}/{name}.json'):
        docs.append(JARX.json(f'tags/{kind}/{name}.json'))
    for d in docs:
        for v in d.get('values', []):
            vid = v['id'] if isinstance(v, dict) else v
            if vid.startswith('#'):
                out |= tag_values(kind, vid[1:], seen)
            else:
                out.add(vid)
    return out


def resolve_biomes(sel):
    """A biome selector (id, #tag or list of them) as a set of ids."""
    if isinstance(sel, str):
        sel = [sel]
    out = set()
    for s in sel:
        s = s if isinstance(s, str) else s['id']
        out |= tag_values('worldgen/biome', s[1:]) if s.startswith('#') else {s}
    return out


GEHENA_IDS = {'noctis:' + b for b in GEHENA}


# ===================================================================================== a: climate replica
GRAD = np.array([[1, 1, 0], [-1, 1, 0], [1, -1, 0], [-1, -1, 0], [1, 0, 1], [-1, 0, 1], [1, 0, -1], [-1, 0, -1],
                 [0, 1, 1], [0, -1, 1], [0, 1, -1], [0, -1, -1], [1, 1, 0], [0, -1, 1], [-1, 1, 0], [0, -1, -1]], dtype=np.float64)


class Improved:
    """net.minecraft.world.level.levelgen.synth.ImprovedNoise (3D value from a random permutation table)."""

    def __init__(self, rng):
        self.o = rng.random(3) * 256.0
        self.p = rng.permutation(256)

    def noise(self, x, y, z):
        x = x + self.o[0]
        y = y + self.o[1]
        z = z + self.o[2]
        xi, yi, zi = np.floor(x), np.floor(y), np.floor(z)
        xf, yf, zf = x - xi, y - yi, z - zi
        xi, yi, zi = xi.astype(np.int64), yi.astype(np.int64), zi.astype(np.int64)
        p = self.p

        def P(i):
            return p[i & 255]

        x0, x1 = P(xi), P(xi + 1)
        a, b, c, d = P(x0 + yi), P(x0 + yi + 1), P(x1 + yi), P(x1 + yi + 1)

        def g(h, dx, dy, dz):
            gr = GRAD[h & 15]
            return gr[..., 0] * dx + gr[..., 1] * dy + gr[..., 2] * dz

        d000 = g(P(a + zi), xf, yf, zf)
        d100 = g(P(c + zi), xf - 1, yf, zf)
        d010 = g(P(b + zi), xf, yf - 1, zf)
        d110 = g(P(d + zi), xf - 1, yf - 1, zf)
        d001 = g(P(a + zi + 1), xf, yf, zf - 1)
        d101 = g(P(c + zi + 1), xf - 1, yf, zf - 1)
        d011 = g(P(b + zi + 1), xf, yf - 1, zf - 1)
        d111 = g(P(d + zi + 1), xf - 1, yf - 1, zf - 1)

        def s(t):
            return t * t * t * (t * (t * 6 - 15) + 10)

        u, v, w = s(xf), s(yf), s(zf)

        def lerp(t, p0, p1):
            return p0 + t * (p1 - p0)

        return lerp(w, lerp(v, lerp(u, d000, d100), lerp(u, d010, d110)), lerp(v, lerp(u, d001, d101), lerp(u, d011, d111)))


class Perlin:
    def __init__(self, rng, first, amps):
        self.first, self.amps = first, amps
        self.octaves = [Improved(rng) if a != 0 else None for a in amps]

    def value(self, x, y, z):
        n = len(self.amps)
        f = 2.0 ** self.first
        vf = 2.0 ** (n - 1) / (2.0 ** n - 1.0)
        out = 0.0
        for a, o in zip(self.amps, self.octaves):
            if o is not None:
                out = out + a * vf * o.noise(x * f, y * f, z * f)
            f *= 2
            vf /= 2
        return out


class Normal:
    def __init__(self, rng, first, amps):
        self.a, self.b = Perlin(rng, first, amps), Perlin(rng, first, amps)
        nz = [i for i, a in enumerate(amps) if a != 0]
        self.factor = (1 / 6) / (0.1 * (1 + 1 / (max(nz) - min(nz) + 1)))

    def value(self, x, y, z):
        k = 1.0181268882175227
        return (self.a.value(x, y, z) + self.b.value(x * k, y * k, z * k)) * self.factor


class Router:
    """Evaluates the climate entries of a noise router (flat_cache and friends are pass-through)."""

    def __init__(self, settings, seed):
        self.router = settings['noise_router']
        self.seed = seed
        self.noises = {}
        self.cache = {}

    def noise(self, name):
        if name not in self.noises:
            ns, n = name.split(':', 1)
            f = RES / 'data' / ns / 'worldgen/noise' / (n + '.json')
            d = read(f) if f.exists() else JARX.json(f'worldgen/noise/{n}.json')
            rng = np.random.default_rng([self.seed, zlib.crc32(name.encode())])
            self.noises[name] = Normal(rng, d['firstOctave'], d['amplitudes'])
        return self.noises[name]

    @staticmethod
    def df(ref):
        ns, n = ref.split(':', 1)
        f = RES / 'data' / ns / 'worldgen/density_function' / (n + '.json')
        return read(f) if f.exists() else JARX.json(f'worldgen/density_function/{n}.json')

    def ev(self, node, x, z):
        if isinstance(node, (int, float)):
            return np.full_like(x, float(node))
        if isinstance(node, str):
            if node not in self.cache:
                self.cache[node] = self.ev(self.df(node), x, z)
            return self.cache[node]
        t = node['type'].split(':')[-1]
        if t in ('flat_cache', 'cache_2d', 'interpolated', 'cache_once', 'cache_all_in_cell'):
            return self.ev(node['argument'], x, z)
        if t == 'add':
            return self.ev(node['argument1'], x, z) + self.ev(node['argument2'], x, z)
        if t == 'mul':
            return self.ev(node['argument1'], x, z) * self.ev(node['argument2'], x, z)
        if t == 'shift_a':
            return self.noise(node['argument']).value(x * 0.25, 0 * x, z * 0.25) * 4.0
        if t == 'shift_b':
            return self.noise(node['argument']).value(z * 0.25, x * 0.25, 0 * x) * 4.0
        if t == 'shifted_noise':
            sx = self.ev(node['shift_x'], x, z)
            sz = self.ev(node['shift_z'], x, z)
            return self.noise(node['noise']).value(x * node['xz_scale'] + sx, 0 * x, z * node['xz_scale'] + sz)
        raise ValueError('density function type not replicated: ' + t)

    def climate(self, x, z):
        self.cache = {}
        r = self.router
        return {'temperature': self.ev(r['temperature'], x, z), 'humidity': self.ev(r['vegetation'], x, z),
                'continentalness': self.ev(r['continents'], x, z), 'erosion': self.ev(r['erosion'], x, z),
                'weirdness': self.ev(r['ridges'], x, z)}


def parse_table(dim):
    ents = []
    for e in dim['generator']['biome_source']['biomes']:
        pr = e['parameters']
        box = []
        for k in ('temperature', 'humidity', 'continentalness', 'erosion', 'depth', 'weirdness'):
            v = pr[k]
            box.append((v, v) if isinstance(v, (int, float)) else (v[0], v[1]))
        ents.append((e['biome'].split(':')[1], box, pr.get('offset', 0.0)))
    return ents


def pick_biome(ents, clim, depth):
    """Climate.ParameterList.findValue: the entry with the smallest squared distance to the sample."""
    n = len(clim['temperature'])
    best = np.full(n, np.inf)
    idx = np.zeros(n, dtype=np.int64)
    vals = [clim['temperature'], clim['humidity'], clim['continentalness'], clim['erosion'], np.full(n, depth), clim['weirdness']]
    for i, (_, box, off) in enumerate(ents):
        cost = np.full(n, off * off)
        for v, (lo, hi) in zip(vals, box):
            d = np.where(v > hi, v - hi, np.where(v < lo, lo - v, 0.0))
            cost += d * d
        m = cost < best
        best[m] = cost[m]
        idx[m] = i
    return idx


def components(surf):
    n = surf.shape[0]
    lab = np.zeros(surf.shape, dtype=np.int64)
    sizes = defaultdict(list)
    cur = 0
    for i in range(n):
        for j in range(n):
            if lab[i, j]:
                continue
            cur += 1
            b = surf[i, j]
            stack = [(i, j)]
            lab[i, j] = cur
            cnt = 0
            while stack:
                a, c2 = stack.pop()
                cnt += 1
                for da, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    u, v = a + da, c2 + dc
                    if 0 <= u < n and 0 <= v < n and not lab[u, v] and surf[u, v] == b:
                        lab[u, v] = cur
                        stack.append((u, v))
            sizes[b].append(cnt)
    return sizes


def section_a(out, seeds=3):
    dim = read(D / 'dimension/gehena.json')
    settings = read(W / 'noise_settings/gehena.json')
    ents = parse_table(dim)
    names = [e[0] for e in ents]
    uniq = sorted(set(names), key=lambda b: (GEHENA.index(b) if b in GEHENA else 99, b))
    print('== a. biome distribution (replica of the noise router, %d seeds)' % seeds)
    print('   table: %d entries, %d biomes' % (len(ents), len(uniq)))
    step, n = 128, 160                               # 160 x 160 samples, 128 blocks apart: 20480 x 20480 blocks
    gx, gz = np.meshgrid((np.arange(n) - n // 2) * step, (np.arange(n) - n // 2) * step, indexing='ij')
    share = Counter()
    near, near1k, windows = [], [], []
    sizes = defaultdict(list)
    clim_stats = defaultdict(list)
    x, z = gx.ravel().astype(np.float64), gz.ravel().astype(np.float64)
    rad = RADIUS // step
    yy, xx = np.ogrid[-rad:rad + 1, -rad:rad + 1]
    disc = (yy * yy + xx * xx) <= rad * rad
    rad1 = 1000 // step
    yy1, xx1 = np.ogrid[-rad1:rad1 + 1, -rad1:rad1 + 1]
    disc1 = (yy1 * yy1 + xx1 * xx1) <= rad1 * rad1
    for seed in range(seeds):
        r = Router(settings, 1000 + seed)
        c = r.climate(x, z)
        for k, v in c.items():
            clim_stats[k].append(v)
        surf = np.array([names[i] for i in pick_biome(ents, c, 0.0)]).reshape(n, n)
        for b in uniq:
            share[b] += int((surf == b).sum())
        for px in range(rad, n - rad, 10):
            for pz in range(rad, n - rad, 10):
                near.append(len(set(surf[px - rad:px + rad + 1, pz - rad:pz + rad + 1][disc].tolist())))
                near1k.append(len(set(surf[px - rad1:px + rad1 + 1, pz - rad1:pz + rad1 + 1][disc1].tolist())))
        for b, v in components(surf).items():
            sizes[b] += v
        w = 6000 // step                              # every 6000 x 6000 window (what GehenaGenTest samples in game)
        for px in range(0, n - w, 6):
            for pz in range(0, n - w, 6):
                win = surf[px:px + w, pz:pz + w]
                windows.append({b: float((win == b).mean()) for b in uniq if b not in CAVES})
    tot = sum(share.values())
    print('   climate over the sample (mean, std): ' + ', '.join(
        '%s %+.2f %.2f' % (k[:4], np.mean(np.concatenate(v)), np.std(np.concatenate(v))) for k, v in clim_stats.items()))
    for k, v in clim_stats.items():
        q = np.quantile(np.concatenate(v), [.05, .2, .4, .6, .8, .95])
        print('   quantiles 5/20/40/60/80/95%% of %-15s %s' % (k, ' '.join('%+.2f' % t for t in q)))
    print('   %-20s %7s' % ('biome', 'share'))
    res = {}
    for b in uniq:
        s = share[b] / tot * 100
        sz = np.array(sizes.get(b, [0]), dtype=np.float64)
        # the region a random point of this biome lies in (area weighted), as an equivalent diameter in blocks
        weighted = (sz * sz).sum() / max(1.0, sz.sum()) * step * step
        res[b] = round(s, 2)
        print('   %-20s %6.2f%%  %-24s %5d regions; a point lies in a region of %5.2f km2 (about %4d blocks across)%s' % (
            b, s, '#' * int(s / 1.0), len(sizes.get(b, [])), weighted / 1e6, int((weighted * 4 / np.pi) ** .5) if weighted else 0,
            '   (cave biome, underground only)' if b in CAVES else ''))
        res[b + '_region_km2'] = round(weighted / 1e6, 2)
    missing = [b for b in SURFACE if share[b] == 0]
    near = np.array(near)
    near1k = np.array(near1k)
    print('   distinct biomes within %d blocks of a point: mean %.1f, min %d, max %d; points that see >= 6: %.0f%%' % (
        RADIUS, near.mean(), near.min(), near.max(), (near >= 6).mean() * 100))
    miss = {b: 100 * np.mean([w[b] < 0.01 for w in windows]) for b in windows[0]}
    low = {b: 100 * np.quantile([w[b] for w in windows], .05) for b in windows[0]}
    print('   6000 x 6000 windows (%d): share under 1%% (counts as missing) per biome: ' % len(windows) + ', '.join('%s %.0f%%' % (b, v) for b, v in sorted(miss.items(), key=lambda t: -t[1]) if v) + ('' if any(miss.values()) else 'none'))
    print('   6000 x 6000 windows: 5th percentile of the share per biome: ' + ', '.join('%s %.1f%%' % (b, v) for b, v in sorted(low.items(), key=lambda t: t[1])))
    print('   distinct biomes within 1000 blocks of a point: mean %.1f, min %d, max %d' % (near1k.mean(), near1k.min(), near1k.max()))
    surf_share = {b: share[b] / max(1, sum(share[s] for s in SURFACE)) * 100 for b in SURFACE}
    top = sorted(surf_share.items(), key=lambda kv: -kv[1])
    fam = {'cold (glacier, ivory, mirror lakes)': ('glacier_of_sorrow', 'ivory_wastes', 'mirror_lakes'),
           'mild (thornlands, weeping grove, sanguine sea)': ('thornlands', 'weeping_grove', 'sanguine_sea'),
           'hot (charnel fields, ember fen, spires, salt, dunes)': ('charnel_fields', 'ember_fen', 'obsidian_spires', 'salt_of_ashes', 'penitent_dunes')}
    print('   among surface biomes: biggest %s %.0f%%, smallest %s %.1f%%; by temperature family: ' % (top[0][0], top[0][1], top[-1][0], top[-1][1]) + '; '.join(
        '%s %.0f%%' % (k, sum(surf_share[b] for b in v)) for k, v in fam.items()))
    ug = Counter(np.array(names)[pick_biome(ents, Router(settings, 1000).climate(x, z), 0.6)].tolist())
    print('   underground (depth 0.6): ' + ', '.join('%s %.0f%%' % (b, ug[b] / x.size * 100) for b in CAVES))
    out['a'] = {'share': res, 'near_mean': float(near.mean()), 'near1k_mean': float(near1k.mean()), 'near_min': int(near.min()), 'near_ge6': float((near >= 6).mean()),
                'underground': {b: ug[b] / x.size for b in CAVES}, 'biggest': top[0], 'smallest': top[-1]}
    return ['surface biome never appears: ' + b for b in missing]


# ===================================================================================== b: vanilla blocks
def states(node, into):
    """Collect block states (dicts with a Name)."""
    if isinstance(node, dict):
        if isinstance(node.get('Name'), str):
            into[node['Name']] += 1
        for k, v in node.items():
            if k != 'debug_settings':      # carver debug blocks (glass, candle, buttons) only show in a debug world
                states(v, into)
    elif isinstance(node, list):
        for v in node:
            states(v, into)


def feature_files(ident):
    ns, n = ident.split(':', 1)
    for kind in ('placed_feature', 'configured_feature'):
        p = RES / 'data' / ns / 'worldgen' / kind / (n + '.json')
        if p.exists():
            yield read(p)
        elif ns == 'minecraft' and JARX.z and JARX.has(f'worldgen/{kind}/{n}.json'):
            yield JARX.json(f'worldgen/{kind}/{n}.json')


def refs(node):
    """Feature ids referenced inside a (placed or configured) feature."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ('feature', 'default') and isinstance(v, str):
                yield v
            elif k == 'features':
                for f in (v if isinstance(v, list) else [v]):
                    if isinstance(f, str):
                        yield f
                    else:
                        yield from refs(f)
            else:
                yield from refs(v)
    elif isinstance(node, list):
        for v in node:
            yield from refs(v)


def load_biomes():
    return {b: read(W / 'biome' / (b + '.json')) for b in GEHENA}


def modifier_features():
    """Features that biome modifiers add to each Gehena biome."""
    out = defaultdict(list)
    for f in sorted((D / 'neoforge/biome_modifier').glob('*.json')):
        m = read(f)
        if m['type'] != 'neoforge:add_features':
            continue
        feats = m['features'] if isinstance(m['features'], list) else [m['features']]
        for b in resolve_biomes(m['biomes']) & GEHENA_IDS:
            out[b[7:]] += [(x, f.stem) for x in feats]
    return out


TERRAIN_VANILLA = {'dirt', 'grass_block', 'coarse_dirt', 'podzol', 'mycelium', 'rooted_dirt', 'stone', 'cobblestone', 'mossy_cobblestone',
                   'deepslate', 'cobbled_deepslate', 'sand', 'red_sand', 'gravel', 'sandstone', 'clay', 'netherrack', 'granite', 'diorite',
                   'andesite', 'tuff', 'snow_block', 'ice', 'packed_ice', 'blue_ice', 'water', 'oak_log', 'oak_leaves', 'spruce_log',
                   'spruce_leaves', 'dark_oak_log', 'dark_oak_leaves', 'moss_block', 'mud', 'terracotta', 'soul_sand', 'soul_soil', 'end_stone',
                   'obsidian', 'basalt', 'blackstone', 'smooth_basalt', 'calcite', 'dripstone_block', 'magma_block', 'bone_block'}


def structure_blocks():
    import nbtlib
    cache = {}
    van = Counter()
    templates = set()
    nstruct = 0
    for f in sorted((W / 'structure').glob('*.json')):
        sj = read(f)
        if not (resolve_biomes(sj['biomes']) & GEHENA_IDS):
            continue
        nstruct += 1
        pools, seen = [sj['start_pool']], set()
        while pools:
            pid = pools.pop()
            if pid in seen:
                continue
            seen.add(pid)
            p = W / 'template_pool' / (pid.split(':')[1] + '.json')
            if not p.exists():
                continue
            pj = read(p)
            if pj.get('fallback') and pj['fallback'] != 'minecraft:empty':
                pools.append(pj['fallback'])
            for el in pj['elements']:
                loc = el['element'].get('location')
                if not loc:
                    continue
                templates.add(loc)
                if loc not in cache:
                    nf = D / 'structure' / (loc.split(':')[1] + '.nbt')
                    cnt, tgt = Counter(), set()
                    if nf.exists():
                        n = nbtlib.load(nf)
                        pal = [str(s['Name']) for s in n['palette']]
                        for blk in n['blocks']:
                            cnt[pal[int(blk['state'])]] += 1
                            nb = blk.get('nbt')
                            if nb is not None and 'pool' in nb:
                                tgt.add(str(nb['pool']))
                    cache[loc] = (cnt, tgt)
                cnt, tgt = cache[loc]
                for k, v in cnt.items():
                    if k.startswith('minecraft:') and k not in ALLOW_BLOCKS and k not in ('minecraft:jigsaw', 'minecraft:structure_void', 'minecraft:structure_block'):
                        van[k] += v
                pools += [t for t in tgt if t != 'minecraft:empty']
    return {'structures': nstruct, 'templates': len(templates), 'vanilla': van}


def section_b(out, structures=True):
    print('\n== b. vanilla blocks in Gehena generation')
    where = defaultdict(set)
    settings = read(W / 'noise_settings/gehena.json')

    def collect(label, node):
        f = Counter()
        states(node, f)
        for b in f:
            where[b].add(label)

    collect('default_block', settings['default_block'])
    collect('default_fluid', settings['default_fluid'])
    collect('surface_rule', settings['surface_rule'])
    biomes = load_biomes()
    mod_feats = modifier_features()
    seen_feats, vanilla_features, vanilla_carvers, fails = set(), set(), set(), []
    for b, bj in biomes.items():
        for c in bj['carvers']:
            ns, n = c.split(':', 1)
            if ns == 'minecraft':
                vanilla_carvers.add(c)
            p = RES / 'data' / ns / 'worldgen/configured_carver' / (n + '.json')
            if p.exists():
                cj = read(p)
                collect('carver ' + c, cj)
                if 'lava_level' in cj['config']:
                    where['minecraft:lava'].add('carver lava_level')
        stack = [f for step in bj['features'] for f in step] + [x for x, _ in mod_feats.get(b, [])]
        while stack:
            fid = stack.pop()
            if fid in seen_feats:
                continue
            seen_feats.add(fid)
            if fid.startswith('minecraft:'):
                vanilla_features.add(fid)
            got = False
            for fj in feature_files(fid):
                got = True
                collect('feature ' + fid, fj)
                stack += list(refs(fj))
            if not got and fid.startswith('noctis:'):
                fails.append(f'{b}: feature {fid} has no file')
    ids = sorted(where)
    van = [i for i in ids if i.startswith('minecraft:')]
    bad = [i for i in van if i not in ALLOW_BLOCKS]
    print('   block states placed: %d distinct ids, %d of them minecraft: %s' % (len(ids), len(van), van))
    for i in bad:
        print('   VANILLA %-28s in %s' % (i, ', '.join(sorted(where[i]))[:200]))
    print('   allowlist: ' + ', '.join(sorted(ALLOW_BLOCKS)) + '  (lava -> hellfire and water -> blood at chunk load; bedrock stays as the void floor)')
    if vanilla_features:
        print('   VANILLA features reached by Gehena biomes: ' + ', '.join(sorted(vanilla_features)))
    if vanilla_carvers:
        print('   VANILLA carvers: ' + ', '.join(sorted(vanilla_carvers)))
    mods = defaultdict(set)
    for b, lst in mod_feats.items():
        for fid, mod in lst:
            mods[mod].add(b)
    print('   biome modifiers that add features to Gehena: ' + (', '.join('%s (%d biomes)' % (k, len(v)) for k, v in sorted(mods.items())) or 'none'))
    van_tags = {}
    for f in sorted((D / 'tags/block').glob('gehena_*.json')):
        vs = [v['id'] if isinstance(v, dict) else v for v in read(f)['values']]
        vt = [v for v in vs if v.lstrip('#').startswith('minecraft:')]
        if vt:
            van_tags[f.stem] = vt
    print('   noctis:gehena_* block tags with vanilla entries: ' + (json.dumps(van_tags) if van_tags else 'none'))
    fails += ['vanilla block %s in %s' % (i, ', '.join(sorted(where[i]))[:90]) for i in bad]
    fails += ['vanilla feature ' + f for f in sorted(vanilla_features)]
    fails += ['vanilla carver ' + c for c in sorted(vanilla_carvers)]
    fails += ['vanilla ids in tag ' + k for k in van_tags]
    if not structures:
        out['b'] = {'vanilla_ids': van, 'bad': bad}
        return fails
    stats = structure_blocks()
    print('   structure templates reachable from Gehena structures: %d structures, %d templates, %d distinct vanilla block ids (%d blocks)' % (
        stats['structures'], stats['templates'], len(stats['vanilla']), sum(stats['vanilla'].values())))
    terrain = {k: v for k, v in stats['vanilla'].items() if k[10:] in TERRAIN_VANILLA}
    print('   vanilla TERRAIN or building-stone blocks in those templates: ' + (', '.join('%s %d' % (k[10:], v) for k, v in sorted(terrain.items(), key=lambda kv: -kv[1])) or 'none'))
    print('   other vanilla ids (functional/furnishing, kept on purpose): ' + ', '.join('%s %d' % (k[10:], v) for k, v in stats['vanilla'].most_common(40) if k[10:] not in TERRAIN_VANILLA))
    out['b'] = {'vanilla_ids': van, 'bad': bad, 'structure_vanilla_terrain': terrain, 'structure_vanilla_total': sum(stats['vanilla'].values())}
    return fails


# ===================================================================================== c: spawners
CATS = ['monster', 'creature', 'ambient', 'axolotls', 'water_creature', 'water_ambient', 'underground_water_creature', 'misc']


def house_of(b):
    m = re.search(r'Map\.entry\("%s", (\d)\)' % b, (ROOT / 'src/main/java/br/noctis/Gehena.java').read_text(encoding='utf8'))
    return m.group(1) if m else '?'


def fiend_kinds():
    return re.findall(r'new Kind\("([a-z_]+)", "[^"]*", "[^"]*", [^,]+, [^,]+, [^,]+, [^,]+, (?:true|false), [^,]+, Trick\.(\w+), "([^"]*)"',
                      (ROOT / 'src/main/java/br/noctis/Fiends.java').read_text(encoding='utf8'))


def section_c(out):
    print('\n== c. mob spawn lists')
    fails = []
    biomes = load_biomes()
    kinds = fiend_kinds()
    kind_hab = {k: h for k, _, h in kinds}
    natives = [k for k, h in kind_hab.items() if not h.startswith(('overworld:', 'limiar:'))]  # limiar: the Threshold's own spirits (docs/LIMIAR.md)
    print('   Fiends kinds in Fiends.java: %d (%d with Gehena habitats, %d Overworld)' % (len(kinds), len(natives), len(kinds) - len(natives)))
    reach = {b: [] for b in GEHENA}
    leaks = []
    for f in sorted((D / 'neoforge/biome_modifier').glob('*.json')):
        m = read(f)
        if m['type'] not in ('neoforge:add_spawns', 'neoforge:remove_spawns'):
            continue
        hit = sorted(b[7:] for b in resolve_biomes(m['biomes']) & GEHENA_IDS)
        sp = m.get('spawners', [])
        sp = sp if isinstance(sp, list) else [sp]
        if hit:
            leaks.append('%s -> %s' % (f.stem, ','.join(hit)))
        for b in hit:
            reach[b] += [(s['type'], s.get('weight'), s.get('minCount'), s.get('maxCount')) for s in sp]
    used = defaultdict(set)
    print('   %-18s house  Noctis mob kinds (weight, group size)' % 'biome')
    for b in GEHENA:
        sp = biomes[b]['spawners']
        van = [(c, m['type'][10:], m['weight']) for c in CATS for m in sp.get(c, []) if m['type'].startswith('minecraft:')]
        nat = [(m['type'][7:], m['weight'], m['minCount'], m['maxCount']) for c in CATS for m in sp.get(c, []) if m['type'].startswith('noctis:')]
        nat += [(t[7:], w, lo, hi) for t, w, lo, hi in reach[b] if t.startswith('noctis:')]
        used[b] = {n[0] for n in nat}
        print('   %-18s %-5s  %d: %s' % (b, house_of(b), len(used[b]), ', '.join('%s(%s,%s-%s)' % n for n in nat)))
        if van:
            print('       VANILLA mobs: ' + ', '.join('%s:%s(%s)' % v for v in van))
        if len(used[b]) < 3:
            fails.append(f'{b}: only {len(used[b])} Noctis mob kinds')
        fails += [f'{b}: vanilla mob {c}:{m}' for c, m, w in van]
    print('   biome modifiers that reach Gehena biomes: ' + (', '.join(leaks) or 'none'))
    nat_in_ow = []
    for f in sorted((D / 'neoforge/biome_modifier').glob('*.json')):
        m = read(f)
        sp = m.get('spawners', [])
        for s in (sp if isinstance(sp, list) else [sp]):
            if s.get('type', '').split(':')[-1] in natives and (resolve_biomes(m['biomes']) - GEHENA_IDS):
                nat_in_ow.append(f.stem)
    print('   Gehena natives that a modifier adds to other dimensions: ' + (', '.join(nat_in_ow) or 'none'))
    fails += ['Gehena native outside Gehena: ' + x for x in nat_in_ow]
    where = defaultdict(list)
    for b in GEHENA:
        for k in used[b]:
            where[k].append(b)
    unplaced = [k for k in natives if k not in where]
    ow_in_g = [k for k, _, h in kinds if h.startswith('overworld:') and k in where]
    print('   natives with no Gehena spawn: %s; Overworld kinds that also haunt Gehena: %d (%s)' % (unplaced or 'none', len(ow_in_g), ', '.join(ow_in_g)))
    fails += ['native kind never spawns in Gehena: ' + k for k in unplaced]
    out['c'] = {b: sorted(used[b]) for b in GEHENA}
    out['c_kinds_in_gehena'] = len(where)
    return fails


# ===================================================================================== d: structures
M48 = (1 << 48) - 1


class JRandom:
    """java.util.Random as LegacyRandomSource uses it."""

    def __init__(self, seed):
        self.s = (seed ^ 0x5DEECE66D) & M48

    def next(self, bits):
        self.s = (self.s * 0x5DEECE66D + 0xB) & M48
        return self.s >> (48 - bits)

    def next_int(self, bound):
        if bound & (bound - 1) == 0:
            return (bound * self.next(31)) >> 31
        while True:
            bits = self.next(31)
            val = bits % bound
            if bits - val + (bound - 1) < (1 << 31):
                return val

    def next_float(self):
        return self.next(24) / float(1 << 24)


def large_feature(seed, x, z, salt):
    s = x * 341873128712 + z * 132897987541 + seed + salt
    return JRandom((s + (1 << 63)) % (1 << 64) - (1 << 63))


class Sets:
    """Structure sets with the placement of vanilla RandomSpread, the exclusion zone and the `exclusions` list of br.noctis.Spread."""

    def __init__(self, seed):
        self.seed = seed
        self.sets = {'noctis:' + f.stem: read(f) for f in sorted((W / 'structure_set').glob('*.json'))}
        self.memo = {}

    def potential(self, sid, x, z):
        p = self.sets[sid]['placement']
        sp, se = p['spacing'], p['separation']
        gx, gz = x // sp, z // sp
        r = large_feature(self.seed, gx, gz, p['salt'])
        lim = sp - se
        return gx * sp + r.next_int(lim), gz * sp + r.next_int(lim)

    @staticmethod
    def zones(p):
        z = list(p.get('exclusions', []))
        if 'exclusion_zone' in p:
            z.append(p['exclusion_zone'])
        return z

    def is_chunk(self, sid, x, z):
        key = (sid, x, z)
        if key in self.memo:
            return self.memo[key]
        p = self.sets[sid]['placement']
        ok = self.potential(sid, x, z) == (x, z)
        if ok and p.get('frequency', 1.0) < 1.0:
            ok = large_feature(self.seed, x, z, p['salt']).next_float() < p['frequency']
        if ok:
            for zn in self.zones(p):
                if self.has_in_range(zn['other_set'], x, z, zn['chunk_count']):
                    ok = False
                    break
        self.memo[key] = ok
        return ok

    def has_in_range(self, sid, x, z, rng):
        sp = self.sets[sid]['placement']['spacing']
        for gx in range((x - rng) // sp, (x + rng) // sp + 1):
            for gz in range((z - rng) // sp, (z + rng) // sp + 1):
                px, pz = self.potential(sid, gx * sp, gz * sp)
                if abs(px - x) <= rng and abs(pz - z) <= rng and self.is_chunk(sid, px, pz):
                    return True
        return False


def gehena_sets():
    """{set id: {structure id: (weight, Gehena biomes allowing it)}} for every set holding a Gehena structure."""
    out = {}
    for f in sorted((W / 'structure_set').glob('*.json')):
        members = {}
        for s in read(f)['structures']:
            stf = W / 'structure' / (s['structure'].split(':')[1] + '.json')
            if not stf.exists():
                continue
            hit = resolve_biomes(read(stf)['biomes']) & GEHENA_IDS
            if hit:
                members[s['structure']] = (s['weight'], hit)
        if members:
            out['noctis:' + f.stem] = members
    return out


def section_d(out, seeds=2, half=260):
    print('\n== d. structure sets in Gehena')
    fails = []
    gs = gehena_sets()
    print('   %-26s %4s %4s %5s  %-44s structures (* = a few Gehena biomes only)' % ('set', 'spc', 'sep', 'freq', 'exclusion zones'))
    table = {}
    for sid, mem in gs.items():
        sj = read(W / 'structure_set' / (sid.split(':')[1] + '.json'))
        p = sj['placement']
        zs = Sets.zones(p)
        ez = ', '.join('%s:%d' % (z['other_set'][7:], z['chunk_count']) for z in zs) or '-'
        table[sid[7:]] = {'spacing': p['spacing'], 'separation': p['separation'], 'frequency': p.get('frequency', 1.0), 'zones': [(z['other_set'][7:], z['chunk_count']) for z in zs]}
        print('   %-26s %4d %4d %5.2f  %-44s %s' % (sid[7:], p['spacing'], p['separation'], p.get('frequency', 1.0), ez,
                                                     ', '.join('%s%s' % (s[7:], '*' if len(h) <= 3 else '') for s, (w, h) in mem.items())))
        if len(sj['structures']) != len(mem):
            print('       (also holds structures of other dimensions: %s)' % ', '.join(s['structure'][7:] for s in sj['structures'] if s['structure'] not in mem))
    settings = read(W / 'noise_settings/gehena.json')
    ents = parse_table(read(D / 'dimension/gehena.json'))
    names = [e[0] for e in ents]
    nn_all, per_set, pairs = [], Counter(), Counter()
    total, area, near6 = 0, 0, 0
    for seed in range(seeds):
        S = Sets(seed * 7919 + 12345)
        r = Router(settings, 1000 + seed)
        starts = []
        for sid in gs:
            sp = S.sets[sid]['placement']['spacing']
            for gx in range(-half // sp - 1, half // sp + 1):
                for gz in range(-half // sp - 1, half // sp + 1):
                    x, z = S.potential(sid, gx * sp, gz * sp)
                    if -half <= x < half and -half <= z < half and S.is_chunk(sid, x, z):
                        starts.append((sid, x, z))
        xs = np.array([s[1] * 16 + 8 for s in starts], dtype=np.float64)
        zs = np.array([s[2] * 16 + 8 for s in starts], dtype=np.float64)
        bi = [names[i] for i in pick_biome(ents, r.climate(xs, zs), 0.0)]
        placed = [(sid, x, z, b) for (sid, x, z), b in zip(starts, bi) if any('noctis:' + b in h for w, h in gs[sid].values())]
        total += len(placed)
        area += (2 * half) ** 2
        for p in placed:
            per_set[p[0]] += 1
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
    print('   simulation (%d seeds, %d x %d chunks each, structure biomes applied): %d structure starts, %.1f per 100 x 100 chunks' % (
        seeds, 2 * half, 2 * half, total, total / max(1, area) * 10000))
    print('   distance to the nearest other structure (chunks, Chebyshev): min %d, 5%% %d, median %d, mean %.0f; starts with a neighbour closer than %d chunks: %.0f%%; pairs within 6 chunks: %d' % (
        nn.min(), np.quantile(nn, .05), np.median(nn), nn.mean(), MIN_GAP, (nn < MIN_GAP).mean() * 100, near6))
    if pairs:
        print('   pairs closer than %d chunks, by sets: ' % MIN_GAP + ', '.join('%s + %s x%d' % (a, b, c) for (a, b), c in pairs.most_common(10)))
    print('   starts per set: ' + ', '.join('%s %d' % (s[7:], c) for s, c in per_set.most_common()))
    out['d'] = {'starts_per_100x100_chunks': total / max(1, area) * 10000, 'nn_min': int(nn.min()), 'nn_median': float(np.median(nn)),
                'frac_below_gap': float((nn < MIN_GAP).mean()), 'pairs_within_6': near6, 'sets': table}
    if nn.min() < MIN_GAP:
        fails.append('two Gehena structures %d chunks apart (minimum wanted %d)' % (nn.min(), MIN_GAP))
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('sections', nargs='*', default=['a', 'b', 'c', 'd'])
    ap.add_argument('--json')
    ap.add_argument('--seeds', type=int, default=3)
    ap.add_argument('--fast', action='store_true', help='skip the structure template scan of section b')
    a = ap.parse_args()
    if not JARX.z:
        sys.exit('Minecraft jar not found at %s (run a Gradle build once)' % JAR)
    out, fails = {}, []
    if 'a' in a.sections:
        fails += section_a(out, a.seeds)
    if 'b' in a.sections:
        fails += section_b(out, not a.fast)
    if 'c' in a.sections:
        fails += section_c(out)
    if 'd' in a.sections:
        fails += section_d(out)
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1), encoding='utf8')
    print('\n== result: %d problem(s)' % len(fails))
    for f in fails:
        print('   FAIL', f)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
