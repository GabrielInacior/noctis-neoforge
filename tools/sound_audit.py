"""Measure every Noctis sound event so a redesign can be compared with what it replaces.

    python tools/sound_audit.py --root DIR --out metrics.json [--md report.md]

DIR holds a `sounds/` folder and a `sounds.json` (the assets/noctis folder, or a snapshot of one).
Nothing here listens: it measures. Per file it computes duration, peak, active RMS, spectral centroid and
85 % roll-off, DC offset, clipping, head/tail edge level (a click when a sound is cut), leading and trailing
silence. Per event it computes a class (idle, hurt, death, cast, ...) and checks the duration against the
target range for that class. Per group it reports the loudness spread, and finally it finds pairs of events
of different creatures or spells whose spectral shape, envelope and length are all near-identical, the
"everything is the same noise burst with a different pitch" failure.
"""
import argparse, json, re, sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import soundfile as sf
from scipy import signal

NMEL = 40
_MEL = None


def mel_fb(sr, n_fft=2048):
    global _MEL
    if _MEL is None or _MEL[0] != sr:
        import librosa
        _MEL = (sr, librosa.filters.mel(sr=sr, n_fft=n_fft, n_mels=NMEL, fmin=60, fmax=min(12000, sr / 2 * .95)))
    return _MEL[1]


def klass(eid):
    p = eid.split('.')
    last = p[-1]
    if p[0] in ('ambient', 'region', 'music') or eid in ('gate.ambient', 'boss.seraph_choir', 'boss.drain', 'blood.underwater') or eid.startswith('status.heartbeat.') or last.endswith('_loop') or last in ('bed', 'loop'): return 'loop'
    if p[0] == 'ui': return 'ui'
    if last == 'hurt': return 'hurt'
    if last == 'death': return 'death'
    if last == 'ambient': return 'idle'
    if last in ('spawn',): return 'roar'
    if last == 'warning': return 'warning'
    if last in ('yes', 'no'): return 'reply'
    if last == 'step': return 'step'
    if p[0] == 'change' or eid.startswith('art.transform'): return 'transform'
    if p[0] in ('skill', 'innate', 'signature', 'art'): return 'cast'
    if eid in ('boss.roar', 'art.bear_roar', 'art.howl'): return 'roar'
    return 'misc'


TARGET = {'ui': (.05, .9), 'hurt': (.2, .6), 'death': (.8, 2.5), 'idle': (.6, 2.5), 'roar': (1.5, 5.5), 'warning': (.6, 2.0),
          'reply': (.3, .8), 'step': (.1, .5), 'transform': (1.5, 4.0), 'cast': (.4, 1.6)}


def load(p):
    x, sr = sf.read(p, dtype='float64')
    if x.ndim == 2: x = x.mean(1)
    return x, sr


def features(path):
    x, sr = load(path)
    n = len(x); dur = n / sr
    pk = float(np.max(np.abs(x))) + 1e-12
    env = np.abs(signal.hilbert(x)) if n < 400000 else np.abs(x)
    k = max(1, int(sr * .005))
    sm = np.convolve(env, np.ones(k) / k, 'same')
    act = sm > pk * .03                       # active region: within about -30 dB of the peak
    if act.sum() < 10: act[:] = True
    rms_act = float(np.sqrt(np.mean(x[act] ** 2)) + 1e-12)
    idx = np.nonzero(sm > pk * .003)[0]       # -50 dB
    lead = idx[0] / sr if len(idx) else 0.0
    tail = (n - 1 - idx[-1]) / sr if len(idx) else 0.0
    f, t, S = signal.stft(x, sr, nperseg=2048, noverlap=1536, boundary=None, padded=False)
    P = np.abs(S) ** 2 if S.size else np.zeros((1025, 1))
    fr = P.sum(0); keep = fr > fr.max() * 10 ** (-30 / 10) if fr.size else np.array([True])
    if keep.sum() == 0: keep = np.ones_like(keep, bool)
    spec = P[:, keep].mean(1)
    cen = float((f * spec).sum() / (spec.sum() + 1e-18))
    c = np.cumsum(spec); roll = float(f[min(len(f) - 1, np.searchsorted(c, .85 * c[-1]))])
    mel = mel_fb(sr) @ P[:, keep].mean(1) if P.shape[0] == 1025 else np.ones(NMEL)
    lm = 10 * np.log10(mel + 1e-12)
    xs = np.arange(NMEL); lm = lm - np.polyval(np.polyfit(xs, lm, 1), xs)   # remove the overall tilt: every voice falls with frequency, the structure on top is what differs
    # envelope on 16 points over the active span
    a0 = int(max(0, (idx[0] if len(idx) else 0))); a1 = int((idx[-1] + 1) if len(idx) else n)
    seg = sm[a0:a1] if a1 - a0 > 32 else sm
    eb = np.array([seg[int(i * len(seg) / 16):max(int(i * len(seg) / 16) + 1, int((i + 1) * len(seg) / 16))].mean() for i in range(16)])
    eb = eb / (eb.max() + 1e-12)
    ed = x[:max(2, int(sr * .0005))]
    return dict(dur=dur, sr=sr, peak=20 * np.log10(pk), rms=20 * np.log10(rms_act), centroid=cen, rolloff=roll,
                dc=float(abs(x.mean()) / (np.sqrt(np.mean(x ** 2)) + 1e-12)), clip=float(np.mean(np.abs(x) > .999)),
                head=float(np.abs(x[:2]).max() / pk), tailc=float(np.abs(x[-2:]).max() / pk), lead=lead, tail=tail,
                mel=lm.tolist(), env=eb.tolist(), stereo=bool(sf.info(path).channels == 2), size=Path(path).stat().st_size)


def audit(root, out, md=None):
    root = Path(root)
    sj = json.loads((root / 'sounds.json').read_text(encoding='utf8'))
    files = {}
    for eid, e in sj.items():
        for s in e['sounds']:
            name = s['name'] if isinstance(s, dict) else s
            p = root / 'sounds' / (name.split(':')[1] + '.ogg')
            if p.is_file(): files.setdefault(eid, []).append(str(p))
    flat = [(e, p) for e, ps in files.items() for p in ps]
    with ProcessPoolExecutor(max_workers=12) as ex:
        res = list(ex.map(features, [p for _, p in flat], chunksize=16))
    ev = {}
    for (e, p), r in zip(flat, res):
        ev.setdefault(e, []).append(r)
    rows = {}
    for e, rs in ev.items():
        k = klass(e)
        m = {key: float(np.mean([r[key] for r in rs])) for key in ('dur', 'peak', 'rms', 'centroid', 'rolloff', 'dc', 'clip', 'head', 'tailc', 'lead', 'tail')}
        m.update(cls=k, variants=len(rs), mel=rs[0]['mel'], env=rs[0]['env'], stereo=rs[0]['stereo'], size=sum(r['size'] for r in rs), sr=rs[0]['sr'],
                 head_max=max(r['head'] for r in rs), tail_max=max(r['tailc'] for r in rs))
        lo, hi = TARGET.get(k, (0, 1e9))
        m['dur_ok'] = bool(lo <= m['dur'] <= hi)
        rows[e] = m
    # ---- near duplicates: events of the same class from different creatures / spells
    def owner(e):
        p = e.split('.')
        if p[0] in ('voice', 'sentry', 'sovereign', 'lord', 'npc', 'guard', 'fiend'): return '.'.join(p[:-1])
        return e
    keys = [e for e in rows if rows[e]['cls'] not in ('loop', 'misc', 'ui')]
    M = np.array([rows[e]['mel'] for e in keys]); M /= np.linalg.norm(M, axis=1, keepdims=True) + 1e-12
    E = np.array([rows[e]['env'] for e in keys]); Ec = E - E.mean(1, keepdims=True); Ec /= np.linalg.norm(Ec, axis=1, keepdims=True) + 1e-12
    D = np.array([rows[e]['dur'] for e in keys]); CEN = np.array([rows[e]['centroid'] for e in keys])
    cl = np.array([rows[e]['cls'] for e in keys]); ow = [owner(e) for e in keys]
    S = M @ M.T; Ev = Ec @ Ec.T; Dr = np.abs(np.log(D[:, None] / D[None, :])); Cr = np.abs(np.log(CEN[:, None] / CEN[None, :]))
    pairs = {'strict': [], 'loose': []}
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            if cl[i] != cl[j] or ow[i] == ow[j]: continue
            if S[i, j] >= .93 and Ev[i, j] >= .85 and Dr[i, j] < .2 and Cr[i, j] < .3: pairs['strict'].append((keys[i], keys[j], float(S[i, j]), float(Ev[i, j])))
            if S[i, j] >= .88 and Ev[i, j] >= .75 and Dr[i, j] < .3 and Cr[i, j] < .5: pairs['loose'].append((keys[i], keys[j], float(S[i, j]), float(Ev[i, j])))
    # ---- loudness spread per group
    groups = {}
    for e, m in rows.items():
        if m['cls'] in ('loop',): continue
        g = (e.split('.')[0] if m['cls'] in ('cast', 'misc', 'ui') else e.split('.')[0] + '/' + m['cls'])
        groups.setdefault(g, []).append(m['rms'])
    spread = {g: dict(n=len(v), p5=float(np.percentile(v, 5)), p95=float(np.percentile(v, 95)), std=float(np.std(v)), span=float(np.percentile(v, 95) - np.percentile(v, 5)),
                      median=float(np.median(v))) for g, v in groups.items() if len(v) > 2}
    summary = dict(events=len(rows), files=len(flat), size_mb=sum(m['size'] for m in rows.values()) / 1e6,
                   dur_bad=sum(1 for m in rows.values() if not m['dur_ok'] and m['cls'] in TARGET),
                   edge_click_head=sum(1 for m in rows.values() if m['head_max'] > .02 and m['cls'] != 'loop'),
                   edge_click_tail=sum(1 for m in rows.values() if m['tail_max'] > .02 and m['cls'] != 'loop'),
                   clipped=sum(1 for m in rows.values() if m['clip'] > 0),
                   dc_bad=sum(1 for m in rows.values() if m['dc'] > .02),
                   few_variants=sum(1 for e, m in rows.items() if m['variants'] < 3 and m['cls'] in ('hurt', 'idle', 'cast', 'step')),
                   dup_strict=len(pairs['strict']), dup_loose=len(pairs['loose']),
                   span_mean=float(np.mean([s['span'] for s in spread.values()])))
    dump = dict(summary=summary, events={e: {k: v for k, v in m.items() if k not in ('mel', 'env')} for e, m in rows.items()},
                spread=spread, pairs={k: v[:400] for k, v in pairs.items()})
    Path(out).write_text(json.dumps(dump, indent=1), encoding='utf8')
    print(json.dumps(summary, indent=1))
    if md: write_md(dump, rows, md)
    return dump


def write_md(d, rows, md):
    L = ['# Sound audit', '', '```', json.dumps(d['summary'], indent=1), '```', '', '## Loudness spread per group (active RMS dBFS, p5..p95)', '',
         '| group | n | median | span |', '|---|---|---|---|']
    for g, s in sorted(d['spread'].items(), key=lambda kv: -kv[1]['span'])[:40]:
        L.append(f'| {g} | {s["n"]} | {s["median"]:.1f} | {s["span"]:.1f} |')
    L += ['', '## Duration outside the target range (worst 40)', '', '| event | class | dur | target |', '|---|---|---|---|']
    bad = [(e, m) for e, m in rows.items() if not m['dur_ok'] and m['cls'] in TARGET]
    for e, m in sorted(bad, key=lambda kv: -abs(np.log(kv[1]['dur'] / np.mean(TARGET[kv[1]['cls']]))))[:40]:
        L.append(f'| {e} | {m["cls"]} | {m["dur"]:.2f} | {TARGET[m["cls"]]} |')
    Path(md).write_text('\n'.join(L) + '\n', encoding='utf8')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True); ap.add_argument('--out', required=True); ap.add_argument('--md')
    a = ap.parse_args()
    audit(a.root, a.out, a.md)
