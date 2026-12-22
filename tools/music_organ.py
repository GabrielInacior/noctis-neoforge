"""The organ of the Hall of Oaths: a synthetic pipe organ, a cathedral around it, and the Hall's score (music_score.py).

    python tools/music_organ.py [--only ID,ID] [--review DIR] [--no-docs]

Writes assets/noctis/sounds/organ/*.ogg, their entries in sounds.json and copies to docs/audio/. Needs numpy, scipy,
pyloudnorm, soundfile and ffmpeg with libvorbis (matplotlib for --review). Deterministic: every rank and pipe is seeded
from its name, so a second run writes the same bytes. The loops are rendered on a circle (notes and reverb wrap round the
end onto the beginning), so the seam is as continuous as any other sample. `tools/sounds.py` leaves these ids alone.
"""
import argparse, json, shutil, subprocess, tempfile, zlib
from pathlib import Path

import numpy as np
from scipy import signal

import music_score as M

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'src/main/resources/assets/noctis'
DOCS = ROOT / 'docs/audio'
SR = 44100


def rng(key):
    return np.random.default_rng(zlib.crc32(key.encode()))


# ------------------------------------------------------------------------------------------------------- pipes
def _harm(n, fall):
    return [1 / k ** fall for k in range(1, n + 1)]


def _reed(f, formant, width, n):
    """A reed pipe: a rich spectrum shaped by the resonator's formant."""
    return [k ** -0.9 * (0.25 + np.exp(-((np.log2(k * f / formant)) / width) ** 2)) for k in range(1, n + 1)]


# name: (footage multiplier, partials or None for a reed, attack s, release s, chiff, level, cents of detune)
STOPS = {
    'principal8': (1, [1, .62, .46, .32, .23, .16, .11, .08, .055, .04], .055, .11, .05, 1.0, 0.8),
    'principal4': (2, [1, .52, .34, .22, .14, .09, .06, .04], .048, .10, .05, .62, 1.6),
    'fifteenth': (4, [1, .34, .16, .08, .04], .04, .09, .04, .36, -1.4),
    'mixture3': (6, [1, .22, .08], .035, .08, .02, .17, 2.2),
    'mixture4': (8, [1, .18], .035, .08, .02, .13, -2.0),
    'flute8': (1, [1, .14, .22, .04, .08, .01, .02], .07, .14, .09, 1.0, 0.0),
    'celeste': (1, [1, .12, .08, .03], .12, .2, .02, .75, 7.0),      # tuned sharp on purpose: it beats with the flute
    'flute4': (2, [1, .03, .09], .05, .11, .10, .55, -1.0),
    'gedeckt16': (.5, [1, .06, .16, .02, .03], .09, .16, .05, .65, 0.5),
    'sub16': (.5, [1, .42, .18, .09, .05, .02], .11, .18, .02, 1.0, -0.6),
    'bass8': (1, [1, .5, .28, .16, .09, .05, .03], .08, .14, .03, .7, 0.9),
    'oboe8': (1, ('reed', 1150, 1.1, 20), .05, .11, .02, .62, -0.8),
    'horn8': (1, ('reed', 620, 1.0, 16), .09, .16, .02, .75, 0.6),
    'trumpet8': (1, ('reed', 1500, 1.6, 26), .04, .10, .02, .52, 1.2),
    'posaune16': (.5, ('reed', 420, 1.6, 30), .07, .14, .01, .55, -1.0),
}
LIMIT = 9500.0   # no partial above this: far under Nyquist, so nothing folds back


def pipe(m, dur, stop, key):
    mult, partials, att, rel, chiff, level, cents = STOPS[stop]
    g = rng(f'{stop}/{m}')                       # one pipe: its voicing is the same every time it speaks
    f = M.__dict__['midi']('A4')
    f = 440 * 2 ** ((m - f) / 12) * mult * 2 ** ((cents + g.uniform(-.7, .7)) / 1200)
    if isinstance(partials, tuple):
        partials = _reed(f, partials[1], partials[2], partials[3])
    n = int((dur + rel * 2.5) * SR)
    t = np.arange(n) / SR
    wind = 1 + .0006 * np.sin(2 * np.pi * (4.1 + g.uniform(-.6, .6)) * t + g.uniform(0, 6.3))
    phase = 2 * np.pi * f * np.cumsum(wind) / SR
    y = np.zeros(n)
    norm = 0.0
    for k, a in enumerate(partials, 1):
        if f * k > LIMIT:
            break
        a *= g.uniform(.85, 1.15)
        ph = k * phase + g.uniform(0, 2 * np.pi)
        # upper partials speak a moment later than the fundamental
        late = np.clip(t / (att * (1 + .12 * (k - 1))), 0, 1)
        y += a * np.sin(ph) * (late * late * (3 - 2 * late))
        norm += a * a
    if norm == 0:
        return y
    y *= level / np.sqrt(norm)
    off = int(dur * SR)
    y[off:] *= np.exp(-np.arange(n - off) / (rel / 3 * SR))
    last = min(400, n)
    y[-last:] *= np.linspace(1, 0, last)
    y *= 1 + .012 * np.sin(2 * np.pi * g.uniform(.15, .5) * t + g.uniform(0, 6.3))
    if chiff:
        c = int(.05 * SR)
        lo, hi = min(f * 2.0, 5000), min(f * 5.0 + 400, 9000)
        noise = signal.sosfilt(signal.butter(2, [lo, hi], 'band', fs=SR, output='sos'), rng(key).standard_normal(c))
        y[:c] += noise * .5 * chiff * level * np.sin(np.pi * np.linspace(0, 1, c)) ** 2
    return y


# ------------------------------------------------------------------------------------------------- the church
def cathedral(seconds, seed):
    """Impulse response of a stone nave: a few early reflections, then a tail whose highs die first."""
    g = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    noise = g.standard_normal(n)
    out = np.zeros(n)
    edges = [(None, 350, 4.2), (350, 1400, 4.0), (1400, 4000, 3.1), (4000, None, 1.7)]
    for lo, hi, t60 in edges:
        if lo is None:
            sos = signal.butter(2, hi, 'low', fs=SR, output='sos')
        elif hi is None:
            sos = signal.butter(2, lo, 'high', fs=SR, output='sos')
        else:
            sos = signal.butter(2, [lo, hi], 'band', fs=SR, output='sos')
        out += signal.sosfilt(sos, noise) * 10 ** (-3 * t / t60)
    build = np.clip((t - .035) / .06, 0, 1)        # 35 ms before the walls answer
    out *= build
    out /= np.sqrt(np.sum(out ** 2))
    for k in range(10):
        at = int(g.uniform(.012, .085) * SR)
        out[at] += g.uniform(.08, .2) * (-1) ** k * (1 - at / (.1 * SR))
    fade = int(.6 * SR)
    out[-fade:] *= np.linspace(1, 0, fade) ** 2
    return out


def reverberate(x, wet, loop, seconds=4.8):
    """x: (n, 2). A loop is convolved on the circle; a one-shot keeps its tail."""
    irs = [cathedral(seconds, 7001 + c) for c in range(2)]
    if not loop:
        x = np.concatenate([x, np.zeros((len(irs[0]), 2))])
    n = len(x)
    size = n if loop else n + len(irs[0])
    f = np.fft.rfftfreq(size, 1 / SR)
    shape = (f / 30) ** 4 / (1 + (f / 30) ** 4) / np.sqrt(1 + (f / 11000) ** 6)    # no rumble, no fizz
    # the tilt of the listening place: less boom under 150 Hz, more air over 1.2 kHz
    shape *= (1 - .32 / (1 + (f / 150) ** 2)) * (1 + .9 * (f / 1200) ** 2 / (1 + (f / 1200) ** 2))
    out = np.zeros((n, 2))
    send = x.mean(1)
    for c in range(2):
        ir = np.fft.rfft(irs[c], size)
        dry = np.fft.rfft(x[:, c], size)
        mix = dry + wet * np.fft.rfft(.6 * x[:, c] + .4 * send, size) * ir
        out[:, c] = np.fft.irfft(mix * shape, size)[:n]
    return out


# ----------------------------------------------------------------------------------------------------- playing
class Organ:
    def __init__(self, beats, bpm, meter, loop=True, slow=None, tail=0.0):
        """slow: {bar: factor} stretches a bar (a breath at the end of a phrase)."""
        bars = int(round(beats / meter))
        spans = [meter * 60 / bpm * (slow or {}).get(b, 1.0) for b in range(bars)]
        self.starts = np.concatenate([[0], np.cumsum(spans)])
        self.meter = meter
        self.loop = loop
        self.n = int(round((self.starts[-1] + tail) * SR))
        self.buf = np.zeros((self.n, 2))
        self.count = 0

    def time(self, beat):
        b = min(int(beat // self.meter), len(self.starts) - 2)
        return self.starts[b] + (beat - b * self.meter) / self.meter * (self.starts[b + 1] - self.starts[b])

    def add(self, y, at, gain, pan):
        i = int(round(at * SR))
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        if self.loop:
            i %= self.n
        while len(y):
            k = min(len(y), self.n - i)
            self.buf[i:i + k, 0] += y[:k] * gain * l
            self.buf[i:i + k, 1] += y[:k] * gain * r
            if not self.loop:
                break
            y, i = y[k:], 0

    def note(self, note, stops, gain, pedal=False, gap=.035):
        t0, t1 = self.time(note.t), self.time(note.t + note.d)
        dur = max(.08, t1 - t0 - gap)
        for stop, level in stops:
            self.count += 1
            y = pipe(note.m, dur, stop, f'{stop}/{self.count}')
            # as in a real case, the pipes stand in turn on the C side and the C sharp side
            pan = 0.0 if pedal else (.34 if note.m % 2 else -.34) * (1.25 if STOPS[stop][0] >= 4 else 1.0)
            jitter = rng(f'j{self.count}').uniform(0, .008)
            self.add(y, t0 + jitter, gain * level, pan)


def section_of(bar):
    at = 0
    for name, bars in M.SECTIONS:
        if bar < at + len(bars):
            return name, bar - at, len(bars)
        at += len(bars)
    raise IndexError(bar)


def score(bars, meter, loop):
    sop, evs = M.parse(bars, meter)
    alto, tenor, bass = M.voice(sop, evs, loop)
    parts = [sop, M.tie(alto), M.tie(tenor), bass]
    report = M.check(parts, loop)
    assert not report['parallels'] and not report['crossings'], report
    return parts, evs


def figure(organ, evs, alto, bars, stops, gain, meter=4, step=.5, lift=12):
    """Broken chords in running notes above the middle voices."""
    order = [0, 1, 2, 1, 3, 2, 1, 2]
    for bar in bars:
        for k in range(int(meter / step)):
            beat = bar * meter + k * step
            e = next(e for e in evs if e.t - 1e-6 <= beat < e.t + e.d - 1e-6)
            _, pcs, _ = M.chord(e.name)
            base = next(n.m for n in alto if n.t - 1e-6 <= beat < n.t + n.d - 1e-6)
            tones = [m for m in range(base, base + 30) if m % 12 in pcs]
            m = tones[order[k % len(order)]] + lift
            organ.note(M.Note(beat, step, min(m, 93)), stops, gain, gap=.012)


# The registration of each section: (soprano, alto and tenor, pedal), and the swell box (gain at its first and last bar).
SOFT_PEDAL = [('sub16', .55), ('gedeckt16', .3), ('bass8', .3)]
REG = {
    'intro':   ([('flute8', 1), ('celeste', .8)], [('flute8', .6), ('celeste', .6)], SOFT_PEDAL, (.55, .68)),
    'theme':   ([('flute8', 1.1), ('principal4', .5), ('celeste', .3)], [('flute8', .65), ('flute4', .2)], SOFT_PEDAL, (.72, .8)),
    'theme2':  ([('principal8', 1), ('principal4', .5)], [('principal8', .5), ('flute8', .4)], [('sub16', .9), ('bass8', .5)], (.82, .9)),
    'song':    ([('oboe8', 1.25), ('flute8', .5)], [('flute8', .55), ('celeste', .45)], SOFT_PEDAL, (.78, .84)),
    'sequence': ([('principal8', 1), ('principal4', .65), ('fifteenth', .3)], [('principal8', .55), ('flute4', .35)],
                 [('sub16', 1), ('bass8', .7)], (.74, 1.0)),
    'development': ([('principal8', .9), ('flute8', .6)], [('flute8', .6), ('celeste', .4)], [('sub16', .95), ('gedeckt16', .4)], (.6, 1.0)),
    'climax':  ([('principal8', 1), ('principal4', .8), ('fifteenth', .55), ('mixture3', .8), ('mixture4', .7), ('trumpet8', .85)],
                [('principal8', .7), ('principal4', .45), ('fifteenth', .25), ('gedeckt16', .25)],
                [('sub16', 1.1), ('bass8', .9), ('posaune16', .8), ('principal4', .2)], (1.12, 1.2)),
    'epilogue': ([('flute8', 1.05), ('celeste', .55)], [('flute8', .55), ('celeste', .5)], SOFT_PEDAL, (.8, .52)),
}


def hall():
    bars = M.HALL
    parts, evs = score(bars, 4, True)
    ends = np.cumsum([len(s) for _, s in M.SECTIONS]) - 1
    slow = {int(b): 1.07 for b in ends}
    slow.update({11: 1.05, 19: 1.1, 27: 1.08, 47: 1.22, 54: 1.06, 55: 1.3, 62: 1.08, 63: 1.12})
    o = Organ(len(bars) * 4, M.BPM, 4, True, slow)
    for v, part in enumerate(parts):
        for n in part:
            bar = int(n.t // 4)
            name, i, size = section_of(bar)
            s, inner, ped, (g0, g1) = REG[name]
            gain = g0 + (g1 - g0) * ((n.t / 4 - (bar - i)) / size)
            stops = s if v == 0 else ped if v == 3 else inner
            if name == 'development':          # the box opens in three steps to the dominant
                if i >= 4 and v < 3:
                    stops = stops + [('principal4', .45)]
                if i >= 8:
                    stops = stops + ([('fifteenth', .35), ('oboe8', .5)] if v == 0 else [('principal8', .5)])
            o.note(n, stops, gain * (.72 if v in (1, 2) else 1.15 if v == 0 else .9), pedal=v == 3)
            if name == 'climax' and v == 0:    # the melody rings an octave up as well
                o.note(M.Note(n.t, n.d, n.m + 12), [('principal8', .28)], gain)
    at = {}
    pos = 0
    for name, s in M.SECTIONS:
        at[name] = range(pos, pos + len(s))
        pos += len(s)
    figure(o, evs, parts[1], at['sequence'][4:], [('flute4', 1)], .26)
    figure(o, evs, parts[1], at['development'][:4], [('flute4', 1)], .2)
    figure(o, evs, parts[1], at['development'][4:8], [('flute4', 1), ('flute8', .5)], .27)
    figure(o, evs, parts[1], at['development'][8:], [('principal4', .7), ('flute4', .6)], .3)
    figure(o, evs, parts[1], at['climax'][:7], [('principal4', .7), ('fifteenth', .5)], .27)
    # one long low fifth under the climax's last chord and the first breath of the epilogue
    return reverberate(o.buf, .62, True)


def plain(bars, meter, bpm, regs, wet, slow=None, loop=True, tail=0.0, gains=None):
    """A short piece: regs is a list of (soprano, inner, pedal) registrations, the piece is played once through each."""
    parts, evs = score(bars, meter, loop)
    one = len(bars) * meter
    o = Organ(one * len(regs), bpm, meter, loop, {b + r * len(bars): f for r in range(len(regs)) for b, f in (slow or {}).items()}, tail)
    for r, (s, inner, ped) in enumerate(regs):
        for v, part in enumerate(parts):
            for n in part:
                gain = (gains[int(n.t // meter)] if gains else 1.0) * (.8 if v in (1, 2) else 1.0)
                o.note(M.Note(n.t + r * one, n.d, n.m), s if v == 0 else ped if v == 3 else inner, gain, pedal=v == 3)
    return reverberate(o.buf, wet, loop)


def hush():
    soft = ([('flute8', 1), ('celeste', .9)], [('flute8', .5), ('celeste', .55)], [('gedeckt16', .8)])
    return plain(M.INTRO + M.THEME_A, 4, 54, [soft], .95, {3: 1.1, 11: 1.2})


def vampire():
    a = ([('oboe8', 1), ('celeste', .5)], [('flute8', .6), ('celeste', .6)], SOFT_PEDAL)
    b = ([('flute8', 1), ('celeste', .9), ('flute4', .3)], [('flute8', .55), ('celeste', .55)], SOFT_PEDAL)
    return plain(M.VAMPIRE, 3, 66, [a, b], .8, {7: 1.15})


def werewolf():
    a = ([('horn8', 1.3), ('flute8', .4)], [('flute8', .6), ('gedeckt16', .2)], [('sub16', 1), ('bass8', .35)])
    b = ([('horn8', 1), ('principal8', .5), ('principal4', .25)], [('principal8', .45), ('flute8', .4)], [('sub16', 1), ('bass8', .5)])
    return plain(M.WEREWOLF, 4, 63, [a, b], .85, {3: 1.1, 7: 1.15})


def hunter():
    a = ([('principal8', 1), ('flute8', .4)], [('principal8', .45), ('flute8', .3)], [('sub16', .8), ('bass8', .7)])
    b = ([('principal8', .9), ('principal4', .6), ('oboe8', .5)], [('principal8', .55)], [('sub16', .9), ('bass8', .8)])
    return plain(M.HUNTER, 4, 76, [a, b], .65, {3: 1.08, 7: 1.15})


def swell():
    full = ([('principal8', 1), ('principal4', .75), ('fifteenth', .5), ('mixture3', .7), ('trumpet8', .7)],
            [('principal8', .75), ('principal4', .45)], [('sub16', 1.1), ('bass8', .9), ('posaune16', .7)])
    return plain(M.SWELL, 4, 92, [full], .7, {3: 1.15}, loop=False, gains=[.38, .65, 1.0, 1.0])


def arrival():
    reg = ([('principal8', 1), ('principal4', .5), ('fifteenth', .2)], [('principal8', .65), ('flute8', .5)], [('sub16', 1), ('gedeckt16', .5)])
    return plain(M.ARRIVAL, 4, 80, [reg], .9, {1: 1.1}, loop=False, gains=[.75, 1.0])


# id: (render, stereo, kind, loudness LUFS, vorbis quality, subtitle)
TRACKS = {
    'music.hall': (hall, True, 'loop', -18.0, 3.0, None),
    'music.hall_hush': (hush, False, 'loop', -24.0, 2.0, None),
    'music.hall_vampire': (vampire, False, 'loop', -21.0, 2.0, None),
    'music.hall_wolf': (werewolf, False, 'loop', -21.0, 2.0, None),
    'music.hall_hunter': (hunter, False, 'loop', -21.0, 2.0, None),
    'hall.organ_swell': (swell, False, 'shot', -15.0, 2.0, 'The great organ swells'),
    'hall.organ_arrival': (arrival, False, 'shot', -18.0, 2.0, 'An organ chord sounds'),
}
IDS = list(TRACKS)


def file_of(sid):
    return 'organ/' + sid.split('.', 1)[1].replace('organ_', '')


def master(x, stereo, kind, lufs):
    import pyloudnorm as pyln
    if not stereo:
        x = x.mean(1)
    if kind == 'shot':      # cut the silent end of the tail, then fade it
        env = np.abs(x)
        last = np.nonzero(env > env.max() * 10 ** (-48 / 20))[0][-1]
        x = x[:last + 1].copy()
        k = int(1.2 * SR)
        x[-k:] *= np.linspace(1, 0, k) ** 1.5
        x[:220] *= np.linspace(0, 1, 220)
    gain = 10 ** ((lufs - pyln.Meter(SR).integrated_loudness(x)) / 20)
    x = x * gain
    ceiling = 10 ** (-2.0 / 20)
    peak = np.abs(x).max()
    if peak > ceiling:       # no limiter: the whole track comes down, the dynamics stay as played
        x *= ceiling / peak
    return x.astype(np.float32)


def encode(x, ogg, q):
    import soundfile as sf
    ogg.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / 'a.wav'
        sf.write(wav, x, SR, subtype='FLOAT')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(wav), '-map_metadata', '-1', '-c:a', 'libvorbis', '-q:a', str(q),
                        '-fflags', '+bitexact', '-flags:a', '+bitexact', str(ogg)], check=True)


def write_events():
    path = ASSETS / 'sounds.json'
    raw = path.read_bytes().decode('utf8')
    data = json.loads(raw)
    for sid, (_, _, kind, _, _, sub) in TRACKS.items():
        ref = {'name': 'noctis:' + file_of(sid)}
        e = {}
        if kind == 'loop':
            ref['stream'] = True
        else:
            e['subtitle'] = 'subtitles.noctis.' + sid
            ref['attenuation_distance'] = 64
        e['sounds'] = [ref]
        data[sid] = e
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if '\r\n' in raw:
        text = text.replace('\n', '\r\n')
    path.write_bytes((text + ('\r\n' if raw.endswith('\r\n') else '\n' if raw.endswith('\n') else '')).encode('utf8'))


# ------------------------------------------------------------------------------------------------- measuring
def measure(sid, ogg, kind, review):
    """What can be checked without ears: level, clipping, spectrum, the loop seam, and a picture."""
    import soundfile as sf
    import pyloudnorm as pyln
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    y, sr = sf.read(ogg)
    mono = y if y.ndim == 1 else y.mean(1)
    spec = np.abs(np.fft.rfft(mono)) ** 2
    f = np.fft.rfftfreq(len(mono), 1 / sr)
    total = spec.sum()
    bands = [(0, 60), (60, 250), (250, 1000), (1000, 4000), (4000, 10000), (10000, 22051)]
    line = (f'{sid:22s} {len(mono) / sr:7.2f}s ch{1 if y.ndim == 1 else 2} peak {20 * np.log10(np.abs(y).max()):6.2f} dBFS  '
            f'rms {20 * np.log10(np.sqrt(np.mean(y ** 2))):6.1f} dB  {pyln.Meter(sr).integrated_loudness(y):6.1f} LUFS  '
            f'clipped {int((np.abs(y) >= .999).sum())}  dc {abs(mono.mean()):.1e}  '
            + ' '.join(f'{lo}-{hi}:{100 * spec[(f >= lo) & (f < hi)].sum() / total:.1f}%' for lo, hi in bands)
            + f'  {ogg.stat().st_size / 1024:.0f} KB')
    # a click is a sample-to-sample step that stands out from the steps around it
    step = np.abs(np.diff(mono))
    k = int(sr * .05)
    local = np.sqrt(np.convolve(step ** 2, np.ones(k) / k, 'same')) + 1e-4
    line += f'  worst step/local {np.max(step / local):.1f}'
    if kind == 'loop':
        seam = np.abs(mono[0] - mono[-1])
        a, b = mono[-int(.3 * sr):], mono[:int(.3 * sr)]
        line += (f'\n{"":22s} seam: jump {seam:.5f} (99.9th percentile step {np.percentile(step, 99.9):.5f}), '
                 f'rms before {20 * np.log10(np.sqrt(np.mean(a ** 2)) + 1e-9):.1f} dB after {20 * np.log10(np.sqrt(np.mean(b ** 2)) + 1e-9):.1f} dB')
    fig, ax = plt.subplots(3 if kind == 'loop' else 2, 1, figsize=(16, 9 if kind == 'loop' else 6))
    t = np.arange(len(mono)) / sr
    hop = max(1, len(mono) // 3000)
    env = mono[:len(mono) // hop * hop].reshape(-1, hop)
    ax[0].fill_between(t[:len(env) * hop:hop], env.min(1), env.max(1), color='#5a2a5a')
    ax[0].set_xlim(0, t[-1])
    ax[0].set_ylim(-1, 1)
    ax[0].set_title(f'{sid}: waveform')
    ax[1].specgram(mono, NFFT=4096, Fs=sr, noverlap=2048, cmap='magma', vmin=-130)
    ax[1].set_yscale('symlog', linthresh=200)
    ax[1].set_ylim(20, 16000)
    if kind == 'loop':
        w = int(1.5 * sr)
        joined = np.concatenate([mono[-w:], mono[:w]])
        ax[2].specgram(joined, NFFT=1024, Fs=sr, noverlap=896, cmap='magma', vmin=-130)
        ax[2].axvline(1.5, color='#8ff', lw=.6, ls=':')
        ax[2].set_ylim(0, 6000)
        ax[2].set_title('the seam: last 1.5 s joined to the first 1.5 s')
    fig.tight_layout()
    fig.savefig(review / (sid.replace('.', '_') + '.png'), dpi=80)
    plt.close(fig)
    return line


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only')
    ap.add_argument('--review', help='folder for metrics.txt and the waveform and spectrogram pictures')
    ap.add_argument('--no-docs', action='store_true')
    a = ap.parse_args()
    lines = []
    for sid, (fn, stereo, kind, lufs, q, _) in TRACKS.items():
        if a.only and sid not in a.only.split(','):
            continue
        ogg = ASSETS / 'sounds' / (file_of(sid) + '.ogg')
        encode(master(fn(), stereo, kind, lufs), ogg, q)
        print(f'{sid}: {ogg.stat().st_size / 1024:.0f} KB', flush=True)
        if not a.no_docs:
            DOCS.mkdir(parents=True, exist_ok=True)
            shutil.copy(ogg, DOCS / (sid.replace('.', '_') + '.ogg'))
        if a.review:
            Path(a.review).mkdir(parents=True, exist_ok=True)
            lines.append(measure(sid, ogg, kind, Path(a.review)))
    write_events()
    if lines:
        print('\n'.join(lines))
        (Path(a.review) / 'metrics.txt').write_text('\n'.join(lines) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
