"""Synthesise every Noctis sound event procedurally.

    python tools/sounds.py                 writes assets/noctis/sounds/<category>/<name>_<n>.ogg,
                                           assets/noctis/sounds.json and subtitles.noctis.* lang keys
    python tools/sounds.py --review DIR    also keeps the rendered WAVs and a stats table in DIR
    python tools/sounds.py --sheet PNG     also draws a spectrogram/waveform contact sheet
                                           (docs/gallery/sounds-0.3.png); needs matplotlib
    python tools/sounds.py --only art.howl renders a subset (comma separated ids) for auditioning

The contract is Sounds.IDS in src/main/java/br/noctis/Sounds.java: id "art.gunshot" is the sound
event noctis:art.gunshot, whose variants live in sounds/art/gunshot_<n>.ogg. Everything is built
from filtered noise, additive and FM tones, formant-filtered glottal sources, synthetic reverb
impulses and waveshaping; there are no samples. Positional sounds are mono OGG Vorbis (Minecraft
only attenuates mono); the music is stereo and streamed. Rendering is deterministic: each file is
seeded from its name. Needs numpy, scipy, soundfile and ffmpeg (libvorbis) on PATH.
"""
import argparse, json, re, shutil, subprocess, sys, tempfile, zlib
from pathlib import Path

import numpy as np
from scipy import signal
import soundfile as sf

sys.modules.setdefault('sounds', sys.modules[__name__])  # the snd_* modules import this file by name, also when it runs as a script
ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'src/main/resources/assets/noctis'
SR = 44100
rng = np.random.default_rng(0)

# ---------------------------------------------------------------- primitives


def n_(d): return max(1, int(round(d * SR)))
def tt(d): return np.arange(n_(d)) / SR
def zeros(d): return np.zeros(n_(d))
def noise(d): return rng.standard_normal(n_(d))


def nz(x, peak=1.0):
    m = np.max(np.abs(x)) if len(x) else 0
    return x * (peak / m) if m > 0 else x


def pink(d):
    n = n_(d)
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.arange(len(X), dtype=float); f[0] = 1
    x = np.fft.irfft(X / np.sqrt(f), n)
    return x / (np.std(x) + 1e-12)


def brown(d):
    x = hp(np.cumsum(rng.standard_normal(n_(d))), 18)
    return x / (np.std(x) + 1e-12)


def _sos(kind, f, order=2):
    ny = SR / 2
    if kind == 'band':
        lo, hi = max(f[0], 12), min(f[1], ny * .95)
        if hi <= lo * 1.01: hi = lo * 1.02
        return signal.butter(order, [lo / ny, hi / ny], 'band', output='sos')
    return signal.butter(order, min(max(f, 12), ny * .95) / ny, kind, output='sos')


def lp(x, f, o=2): return signal.sosfilt(_sos('low', f, o), x)
def hp(x, f, o=2): return signal.sosfilt(_sos('high', f, o), x)
def bp(x, fc, bw=1.0, o=2): return signal.sosfilt(_sos('band', (fc * 2 ** (-bw / 2), fc * 2 ** (bw / 2)), o), x)


def reson(x, f, q):
    """Two-pole resonator (unit peak gain), used for formants and modal bodies."""
    f = min(f, SR * .45)
    b, a = signal.iirpeak(f / (SR / 2), max(q, .5))
    return signal.lfilter(b, a, x)


def vfilt(x, fc, kind='band', bw=1.0, order=2, block=256):
    """Time-varying Butterworth filter, coefficients updated per block with carried state."""
    fc = np.broadcast_to(np.asarray(fc, float), (len(x),))
    out = np.empty_like(x); zi = None
    for i in range(0, len(x), block):
        f = float(fc[i:i + block].mean())
        sos = _sos(kind, (f * 2 ** (-bw / 2), f * 2 ** (bw / 2)) if kind == 'band' else f, order)
        if zi is None: zi = np.zeros((sos.shape[0], 2))
        out[i:i + block], zi = signal.sosfilt(sos, x[i:i + block], zi=zi)
    return out


def env(d, pts, power=1.0):
    t = tt(d)
    e = np.interp(t, [p[0] for p in pts], [p[1] for p in pts])
    return e ** power if power != 1 else e


def decay(d, tau, att=.002):
    t = tt(d)
    return np.minimum(t / max(att, 1e-5), 1) * np.exp(-t / tau)


def gauss(d, c, w):
    return np.exp(-.5 * ((tt(d) - c) / w) ** 2)


def drift(d, rate, smooth=True):
    """Slow random control signal in [-1, 1] with knots every 1/rate seconds (cosine interpolation)."""
    k = int(d * rate) + 3
    v = rng.uniform(-1, 1, k)
    x = tt(d) * rate
    i = np.floor(x).astype(int); f = x - i
    if smooth: f = (1 - np.cos(np.pi * f)) / 2
    return v[i] * (1 - f) + v[i + 1] * f


def place(buf, x, t, g=1.0, wrap=False):
    s = int(round(t * SR))
    if wrap:
        idx = (s + np.arange(len(x))) % len(buf)
        np.add.at(buf, idx, g * x)
        return buf
    if s >= len(buf): return buf
    if s < 0: x, s = x[-s:], 0
    e = min(len(buf), s + len(x))
    buf[s:e] += g * x[:e - s]
    return buf


def fit(x, d):
    n = n_(d)
    return x[:n] if len(x) >= n else np.pad(x, (0, n - len(x)))


def shape(x, k):
    """tanh waveshaper with input normalised to unit peak; k is the drive."""
    return np.tanh(k * nz(x)) / np.tanh(k)


def fade(x, a=.004, b=.02):
    x = x.copy()
    na, nb = min(len(x), n_(a)), min(len(x), n_(b))
    x[:na] *= np.sin(np.linspace(0, np.pi / 2, na)) ** 2
    x[len(x) - nb:] *= np.cos(np.linspace(0, np.pi / 2, nb)) ** 2
    return x


def semis(f, s): return f * 2 ** (s / 12)


NOTE = {n: i for i, n in enumerate('C C# D D# E F F# G G# A A# B'.split())}


def hz(name):
    m = re.fullmatch(r'([A-G]#?)(-?\d)', name)
    return 440 * 2 ** ((NOTE[m[1]] + 12 * (int(m[2]) + 1) - 69) / 12)

# ---------------------------------------------------------------- oscillators and voices


def phase(f, d):
    f = np.broadcast_to(np.asarray(f, float), (n_(d),))
    return 2 * np.pi * np.cumsum(f) / SR


def sine(f, d, ph0=0.0): return np.sin(phase(f, d) + ph0)


def glottal(f0, d, maxf=5000, tilt=1.2, kmax=48):
    """Band-limited harmonic source (sawtooth-like with spectral tilt), any pitch curve."""
    f0 = np.broadcast_to(np.asarray(f0, float), (n_(d),))
    ph = 2 * np.pi * np.cumsum(f0) / SR + rng.uniform(0, 6.3)
    K = int(max(1, min(kmax, maxf / max(f0.max(), 1))))
    out = np.zeros(len(ph))
    for k in range(1, K + 1):
        guard = np.clip((SR * .45 - k * f0) / 800, 0, 1)
        out += guard * np.sin(k * ph) / k ** tilt
    return out


VOWELS = {  # (formant Hz, linear gain, bandwidth Hz) for a low male voice
    'a': [(650, 1, 80), (1080, .5, 90), (2450, .28, 120), (2900, .18, 130), (3300, .08, 150)],
    'o': [(420, 1, 70), (780, .4, 80), (2400, .08, 100), (2600, .07, 120), (3200, .03, 140)],
    'u': [(320, 1, 60), (620, .18, 80), (2350, .03, 100), (2700, .03, 120), (3300, .02, 140)],
    'e': [(420, 1, 70), (1650, .3, 90), (2450, .3, 110), (2900, .2, 130), (3400, .08, 150)],
    'i': [(290, 1, 60), (1900, .12, 90), (2700, .22, 110), (3300, .14, 130), (3900, .05, 150)],
    'aw': [(560, 1, 90), (860, .55, 100), (2300, .15, 120), (2800, .1, 140), (3300, .05, 160)],
}


def formant(x, vowel, shift=1.0, bws=1.0):
    y = np.zeros_like(x)
    for f, g, bw in VOWELS[vowel]:
        y += g * reson(x, f * shift, f * shift / (bw * bws * shift))
    return y


def morph(x, keys, shift=1.0, bws=1.0):
    """Formant filter that crossfades between vowels at the given (time, vowel) keys."""
    if isinstance(keys, str): return formant(x, keys, shift, bws)
    t = np.arange(len(x)) / SR
    times = [k[0] for k in keys]; vs = [k[1] for k in keys]
    out = np.zeros_like(x)
    for v in dict.fromkeys(vs):
        w = np.interp(t, times, [1.0 if u == v else 0.0 for u in vs])
        if w.max() > 0: out += w * formant(x, v, shift, bws)
    return out


def voice(f0, d, vowel='a', vib=.012, vrate=5.2, jitter=.004, breath=.06, shift=1.0, bws=1.0,
          maxf=5000, tilt=1.1, sub=0.0, rough=0.0, rough_rate=30):
    n = n_(d); t = tt(d)
    f0 = np.broadcast_to(np.asarray(f0, float), (n,)).copy()
    j = lp(rng.standard_normal(n), 7); j /= np.std(j) + 1e-9
    f = f0 * (1 + vib * np.sin(2 * np.pi * vrate * t + rng.uniform(0, 6.3)) * np.minimum(t / .35, 1) + jitter * j)
    src = glottal(f, d, maxf, tilt)
    if sub: src += sub * glottal(f / 2, d, maxf * .6, tilt)
    if rough:
        r = bp(rng.standard_normal(n), rough_rate, 1.5); r /= np.std(r) + 1e-9
        src *= 1 + rough * np.clip(r, -1.5, 1.5)
    src = nz(src) + breath * nz(hp(rng.standard_normal(n), 400))
    return morph(src, vowel, shift, bws)


def choir(notes, d, vowel='a', per=3, det=9, shift=1.0, bws=1.3, vib=.01, breath=.05, glide=1.0,
          maxf=4500, att=.3, rel=.5):
    out = np.zeros(n_(d))
    for f in notes:
        for _ in range(per):
            c = rng.uniform(-det, det)
            out += rng.uniform(.7, 1) * nz(voice(f * 2 ** (c / 1200) * glide, d, vowel, vib=vib * rng.uniform(.6, 1.4),
                                                 vrate=rng.uniform(4.4, 5.9), breath=breath, shift=shift, bws=bws, maxf=maxf))
    return out * env(d, [(0, 0), (att, 1), (max(att, d - rel), 1), (d, 0)])


RISSET = [(.56, 0, 1, 1), (.56, 1, .67, .9), (.92, 0, 1, .65), (.92, 1.7, 1.8, .55), (1.19, 0, 2.67, .325),
          (1.7, 0, 1.67, .35), (2, 0, 1.46, .25), (2.74, 0, 1.33, .2), (3, 0, 1.33, .15), (3.76, 0, 1, .1), (4.07, 0, 1.33, .075)]


def bell(f, d, dur=None):
    """Risset's additive bell; f is the nominal (hum is .56 f)."""
    dur = dur or d; t = tt(d); out = np.zeros(len(t))
    for r, off, a, dk in RISSET:
        out += a * np.sin(2 * np.pi * (f * r + off) * t + rng.uniform(0, 6.3)) * np.exp(-4.6 * t / (dur * dk))
    out += .3 * hp(noise(d), 2000) * np.exp(-t / .002)
    return out * np.minimum(t / .001, 1)


def chime(f, d, tau=.8):
    """Free-free bar partials: crystalline, inharmonic."""
    t = tt(d); out = np.zeros(len(t))
    for r, a, k in [(1, 1, 1), (2.756, .45, .55), (5.404, .22, .3), (8.933, .1, .18)]:
        if f * r < SR * .45: out += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (tau * k))
    return out * np.minimum(t / .0008, 1)


def metal(f, d, tau=.3, n=8, spread=.04):
    t = tt(d); out = np.zeros(len(t))
    for i, r in enumerate([1, 1.47, 2.09, 2.56, 3.18, 3.9, 4.7, 5.6, 6.7, 7.9][:n]):
        r *= 1 + rng.uniform(-spread, spread)
        if f * r < SR * .45:
            out += np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6.3)) * np.exp(-t / (tau / r ** .5)) / r ** .6
    return out * np.minimum(t / .0005, 1)


def thump(f0, f1, d, tau=.15, ptau=.04):
    t = tt(d)
    f = f1 + (f0 - f1) * np.exp(-t / ptau)
    return sine(f, d) * np.exp(-t / tau) * np.minimum(t / .002, 1)


def bubble(f, tau, rise=.6):
    d = tau * 6; t = tt(d)
    return np.sin(phase(f * (1 + rise * t / (tau * 6)), d)) * np.exp(-t / tau) * np.minimum(t / .0015, 1)


def crack(d=.03, fc=2500, bw=2.0, tau=.004):
    x = bp(noise(d), fc, bw) * decay(d, tau, .0003)
    return nz(x)


def glass(f, tau):
    d = tau * 5; t = tt(d); out = np.zeros(len(t))
    for r, a in [(1, 1), (2.32, .6), (4.25, .4), (6.63, .25)]:
        r *= rng.uniform(.98, 1.02)
        if f * r < SR * .45: out += a * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6.3)) * np.exp(-t / (tau / r ** .4))
    return out * np.minimum(t / .0003, 1)


def organ(f, d, tremolo=.35):
    t = tt(d); out = np.zeros(len(t))
    for k, a in [(1, 1), (2, .55), (3, .3), (4, .22), (6, .09), (8, .05)]:
        if f * k < 6000:
            out += a * np.sin(2 * np.pi * f * k * (1 + rng.uniform(-.0006, .0006)) * t + rng.uniform(0, 6.3))
    return out * (1 + .08 * np.sin(2 * np.pi * tremolo * t + rng.uniform(0, 6.3)))


def fm(fc, d, ratio=2.0, index=2.5, itau=.25, tau=.6):
    t = tt(d)
    i = index * np.exp(-t / itau) + .3
    return np.sin(2 * np.pi * fc * t + i * np.sin(2 * np.pi * fc * ratio * t)) * decay(d, tau, .003)

# ---------------------------------------------------------------- space


def impulse(t60=1.5, bright=.5, predelay=.015, d=None, seed=None):
    g = np.random.default_rng(seed) if seed is not None else rng
    d = d or t60 * 1.05
    n = n_(d); t = np.arange(n) / SR
    w = g.standard_normal(n)
    lo = lp(w, 900) * np.exp(-6.9 * t / t60)
    hi = hp(w, 900) * np.exp(-6.9 * t / (t60 * (.25 + .5 * bright)))
    r = lo + bright * 1.3 * hi
    r *= np.minimum(t / .012, 1)  # diffuse build-up
    for _ in range(9):  # sparse early reflections
        k = int(g.uniform(.003, .06) * SR)
        if k < n: r[k] += g.uniform(-1, 1) * 6 * np.exp(-k / SR / .05)
    r = np.concatenate([np.zeros(n_(predelay)), r])
    return r / np.sqrt(np.sum(r ** 2))


def reverb(x, t60=1.5, wet=.3, bright=.5, predelay=.015):
    r = impulse(t60, bright, predelay)
    y = signal.fftconvolve(x, r)
    return np.pad(x, (0, len(y) - len(x))) + wet * y * np.std(x) / (np.std(y) + 1e-12) * 1.0


def creverb(x, t60=2.0, wet=.4, bright=.5, predelay=.02):
    """Circular reverb for loops: the tail wraps round to the start."""
    r = impulse(t60, bright, predelay)
    if len(r) > len(x): r = r[:len(x)]
    y = np.real(np.fft.ifft(np.fft.fft(x) * np.fft.fft(r, len(x))))
    return x + wet * y * np.std(x) / (np.std(y) + 1e-12)


def loopify(x, X):
    L = len(x) - X
    a = np.linspace(0, 1, X)
    y = x[:L].copy()
    y[:X] = x[:X] * np.sin(a * np.pi / 2) + x[L:L + X] * np.cos(a * np.pi / 2)
    return y


def flanger(x, lo=.0008, hi=.006, rate=.8):
    t = np.arange(len(x)) / SR
    dl = (lo + (hi - lo) * (.5 + .5 * np.sin(2 * np.pi * rate * t))) * SR
    return .6 * x + .6 * np.interp(np.arange(len(x)) - dl, np.arange(len(x)), x, left=0)


def mix(d, *layers):
    out = zeros(d)
    for x, g in layers: out += g * nz(fit(x, d))
    return out

# ================================================================ arts and weapons


def blood_cast(v):
    d = 1.3; t = tt(d)
    e = env(d, [(0, 0), (.28, 1), (.55, .55), (1.1, 0), (d, 0)], 1.5)
    fc = 280 * 2 ** (2.7 * np.interp(t, [0, .3, 1.1], [0, 1, .15]))
    whoosh = vfilt(pink(d), fc, 'band', 1.3) * e
    wet = zeros(d)
    for _ in range(34):
        place(wet, bubble(rng.uniform(300, 1500), rng.uniform(.006, .025), rng.uniform(.3, 1.2)),
              rng.uniform(.12, .8), rng.uniform(.2, 1))
    squelch = bp(noise(d), 480, 1.2) * (1 + .8 * np.sin(2 * np.pi * 9 * t)) * env(d, [(0, 0), (.25, 1), (.7, 0), (d, 0)])
    s = [0, -2, 3][v]
    ch = lp(choir([semis(hz('D3'), s), semis(hz('F3'), s), semis(hz('A3'), s)], d, 'o', per=2, att=.6, rel=.6), 1800)
    ch *= env(d, [(0, 0), (.3, .2), (.62, 1), (d, 0)])
    sub = thump(90, 45, d, .25, .1)
    x = mix(d, (whoosh, 1), (lp(wet, 3500), .45), (squelch, .3), (ch, .55), (sub, .3))
    return reverb(x, 1.5, .3, .35)


def blood_impact(v):
    d = .8; t = tt(d)
    th = thump(rng.uniform(85, 110), 38, d, .14, .03)
    splat = lp(noise(d), 2200) * decay(d, .045, .001)
    drops = zeros(d)
    for _ in range(40):
        place(drops, bubble(rng.uniform(400, 2200), rng.uniform(.004, .018), rng.uniform(.4, 1.5)),
              rng.exponential(.08) + .005, rng.uniform(.15, 1))
    sq = bp(noise(d), rng.uniform(350, 600), 1.0) * decay(d, .09, .003) * (1 + .6 * np.sin(2 * np.pi * 14 * t))
    x = mix(d, (th, 1), (splat, .7), (lp(drops, 4000), .5), (sq, .45))
    return reverb(shape(x, 1.8), .7, .18, .3)


def bat_swarm(v):
    d = 1.8; out = zeros(d)
    for b in range(11):
        c, w = rng.uniform(.35, 1.35), rng.uniform(.18, .4)
        rate = rng.uniform(10, 17); tk = c - 2.5 * w
        fc = rng.uniform(500, 1300); g = rng.uniform(.4, 1)
        while tk < c + 2.5 * w:
            amp = np.exp(-.5 * ((tk - c) / w) ** 2)
            flap = bp(noise(.03), fc, 1.4) * decay(.03, .006, .002)
            flap += .4 * lp(noise(.03), 300) * decay(.03, .01)
            place(out, flap, tk, g * amp)
            tk += 1 / rate * rng.uniform(.85, 1.15)
    sq = zeros(d)
    for _ in range(9):
        sd = rng.uniform(.025, .06); tq = tt(sd)
        f = np.interp(tq, [0, sd], [rng.uniform(7000, 10000), rng.uniform(3800, 5500)])
        s = (np.sin(phase(f, sd)) + .3 * np.sin(2 * phase(f, sd))) * np.sin(np.pi * tq / sd) ** 2
        place(sq, s, rng.uniform(.15, 1.5), rng.uniform(.3, 1))
    x = mix(d, (out, 1), (sq, .22)) * env(d, [(0, 0), (.25, 1), (1.4, 1), (d, 0)])
    return reverb(x, .9, .2, .5)


def mist(v):
    d = 1.6
    seed = mix(.5, (hp(pink(.5), 1800) * decay(.5, .1, .005), 1), (chime(rng.uniform(900, 1300), .5, .3), .25))
    rev = signal.fftconvolve(seed, impulse(1.4, .6))[:n_(1.0)]
    swell = nz(rev[::-1]) * env(1.0, [(0, 0), (1.0, 1)], 2)
    hiss = hp(pink(.8), 1500) * env(.8, [(0, 1), (.15, .8), (.8, 0)], 1.6)
    hiss = vfilt(hiss, np.interp(tt(.8), [0, .8], [5000, 1800]), 'band', 2.2)
    out = zeros(d)
    place(out, swell, 0, 1); place(out, nz(hiss), .95 + .05 * v, .8)
    return reverb(out, 1.2, .25, .5)


def howl(v):
    d = 3.2; t = tt(d)
    base = [430, 380][v]
    f0 = np.interp(t, [0, .35, .9, 2.2, 2.75, 3.0], [base * .7, base * 1.28, base * 1.34, base * 1.3, base * 1.0, base * .82])
    f0 *= 1 + .015 * drift(d, 3)
    e = env(d, [(0, 0), (.2, .7), (.5, 1), (2.5, .9), (3.05, 0), (d, 0)])
    n = n_(d)
    vib = 1 + .02 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 1.2) / 1.2, 0, 1)
    ph = phase(f0 * vib, d)
    tone = np.sin(ph) + .28 * np.sin(2 * ph) + .1 * np.sin(3 * ph) + .04 * np.sin(4 * ph)
    shaped = .6 * tone + .5 * nz(morph(tone, [(0, 'u'), (.6, 'o'), (1.8, 'a'), (2.8, 'u')], shift=1.6, bws=2))
    breath = vfilt(noise(d), f0 * 2.2, 'band', 1.2) * .25 + .06 * hp(noise(d), 3000)
    x = (nz(shaped) + .35 * nz(breath)) * e
    if v == 1:  # a second, distant wolf answering
        ans = zeros(d)
        f2 = np.interp(tt(1.6), [0, .3, 1.2, 1.6], [300, 460, 450, 340])
        a = (np.sin(phase(f2, 1.6)) + .2 * np.sin(2 * phase(f2, 1.6))) * env(1.6, [(0, 0), (.3, 1), (1.3, .8), (1.6, 0)])
        place(ans, lp(a, 1500), 1.5, .22); x += ans
    return reverb(x, 2.6, .45, .4, .04)


def roots(v):
    d = 1.5; t = tt(d)
    # stick-slip creak through woody body modes
    imp = zeros(d); tk = .05
    while tk < 1.2:
        r = np.interp(tk, [0, .5, 1.2], [rng.uniform(25, 45), rng.uniform(70, 110), 30])
        imp[int(tk * SR)] += rng.uniform(.5, 1); tk += 1 / r * rng.uniform(.8, 1.2)
    creak = sum(g * reson(imp, f * rng.uniform(.9, 1.1), q) for f, g, q in [(190, 1, 18), (430, .8, 22), (880, .5, 25), (1700, .25, 30)])
    creak *= env(d, [(0, 0), (.08, 1), (1.1, .7), (1.3, 0), (d, 0)])
    earth = zeros(d)
    for _ in range(14):
        place(earth, crack(.05, rng.uniform(900, 3500), 2.5, rng.uniform(.003, .012)), rng.uniform(0, .7), rng.uniform(.3, 1))
    rumble = lp(brown(d), 140) * env(d, [(0, 0), (.05, 1), (.9, .4), (d, 0)])
    grains = hp(noise(d), 2500) * np.clip(lp(np.abs(noise(d)) ** 3, 40), 0, None) * env(d, [(0, 0), (.15, 1), (1.3, .3), (d, 0)])
    x = mix(d, (creak, .8), (earth, .55), (rumble, .7), (grains, .35), (thump(90, 40, d, .2), .45))
    return reverb(x, .8, .15, .3)


def holy_beam(v):
    d = 2.0
    notes = [['C4', 'G4', 'C5', 'E5'], ['D4', 'A4', 'D5', 'F#5']][v]
    ch = choir([hz(n) for n in notes], d, 'a', per=3, shift=1.25, bws=1.8, att=.07, rel=.9, maxf=7000, vib=.008)
    t = tt(d); sh = zeros(d)
    for n in notes[1:]:
        f = hz(n) * 4
        sh += np.sin(2 * np.pi * f * t) * (.5 + .5 * np.sin(2 * np.pi * rng.uniform(7, 11) * t))
    sh *= env(d, [(0, 0), (.15, 1), (1.2, .6), (d, 0)])
    sp = zeros(d)
    for _ in range(25): place(sp, chime(rng.uniform(3500, 8000), .3, .08), rng.uniform(.02, 1.3), rng.uniform(.2, 1))
    air = vfilt(hp(pink(d), 2000), np.interp(t, [0, .3, d], [2500, 9000, 6000]), 'band', 1.5) * env(d, [(0, 0), (.08, 1), (.6, .2), (d, 0)])
    x = mix(d, (ch, 1), (sh, .18), (sp, .2), (air, .3))
    return reverb(x, 2.6, .4, .85, .03)


def arcane(v):
    d = 1.3
    scale = [1318.5, 1568, 1760, 1975.5, 2349.3, 2637]
    out = zeros(d); tk = 0
    order = rng.permutation(len(scale)) if v else range(len(scale))
    for i in list(order)[:6]:
        place(out, chime(scale[i] * [1, 1, .89][v], .9, .35), tk, rng.uniform(.5, 1)); tk += rng.uniform(.035, .07)
    sp = zeros(d)
    for _ in range(30): place(sp, chime(rng.uniform(6000, 11000), .1, .02), rng.uniform(0, .8), rng.uniform(.2, 1))
    pad = fm(220 * [1, 1.12, .89][v], d, 1.5, 1.5, .5, .5) * env(d, [(0, 0), (.1, 1), (d, 0)])
    x = mix(d, (out, 1), (sp, .25), (pad, .25))
    return reverb(x, 1.8, .35, .9)


def shadowstep(v):
    d = .75; t = tt(d)
    c = [.15, .13, .18][v]
    e = gauss(d, c, .055)
    fc = 450 * 2 ** (3 * np.exp(-.5 * ((t - c) / .07) ** 2)) * np.where(t > c, .6, 1)
    wh = vfilt(pink(d), fc, 'band', 1.0) * e
    tp = c + .17
    suck = hp(noise(d), 1200) * np.clip((t - (tp - .12)) / .12, 0, 1) ** 3 * (t < tp)
    pop = zeros(d)
    place(pop, thump(rng.uniform(320, 420), 60, .15, .035, .012), tp)
    place(pop, crack(.01, 3000, 3, .001), tp, .5)
    x = mix(d, (wh, 1), (suck, .3), (pop, .9))
    return reverb(x, .7, .2, .2)


def scythe(v):
    d = .65; t = tt(d)
    c = rng.uniform(.14, .22); e = gauss(d, c, rng.uniform(.05, .075))
    fc = 700 * 2 ** (2 * np.exp(-.5 * ((t - c) / .06) ** 2))
    wh = vfilt(pink(d), fc, 'band', 1.2) * e
    fb = rng.uniform(1700, 2600)
    dop = 1 + .05 * np.tanh((c - t) / .04)
    ring = zeros(d)
    for r, a in [(1, 1), (1.34, .6), (1.93, .45), (2.57, .3), (3.4, .15)]:
        ring += a * np.sin(phase(fb * r * dop, d) + rng.uniform(0, 6.3))
    ring *= np.maximum(e ** 2, np.where(t > c, np.exp(-(t - c) / .12), 0) * .6)
    tear = hp(noise(d), 4000) * gauss(d, c, .03)
    x = mix(d, (wh, 1), (ring, .35), (tear, .25))
    return reverb(x, .6, .15, .6)


def gunshot(v, heavy=False):
    d = 1.7 if heavy else 1.1
    t0 = rng.uniform(.03, .045)
    out = zeros(d)
    place(out, crack(.01, 4000, 2, .0015), 0, .25)                       # flint strike
    place(out, hp(noise(t0), 2000) * env(t0, [(0, 0), (t0 * .3, 1), (t0, .6)]), .003, .18)  # pan flash
    for k in range(2 if heavy else 1):
        cr = hp(noise(.06), 1200) * decay(.06, .004, .0002)
        cr[0] += 6
        place(out, nz(cr), t0 + k * .003, 1)
    boom = lp(noise(.6), 700 if heavy else 900) * decay(.6, .11 if heavy else .06, .001)
    th = thump(rng.uniform(100, 120) if heavy else rng.uniform(130, 155), 35 if heavy else 45, .8, .22 if heavy else .12, .03)
    place(out, nz(boom), t0, .9); place(out, nz(th), t0, .9 if heavy else .7)
    if heavy:
        for _ in range(12): place(out, metal(rng.uniform(2500, 5000), .06, .015, 3), t0 + rng.uniform(.02, .2), .05)
    out = shape(out, 3.2 if heavy else 2.6)
    tail = lp(brown(d), 300) * np.where(tt(d) > t0, np.exp(-(tt(d) - t0) / (.45 if heavy else .22)), 0)
    out = out + .25 * nz(tail)
    return reverb(out, 1.6 if heavy else .9, .5 if heavy else .4, .25, .02)


def shotgun(v): return gunshot(v, True)


def click(f=None, tau=.004, body=.3):
    d = .06
    f = f or rng.uniform(2500, 5500)
    x = crack(d, f, 1.5, .0012)
    x = .5 * x + reson(x, f, 25) * .6 + reson(x, f * 1.63, 30) * .3
    x += body * bp(noise(d), 450, 1) * decay(d, .006, .0005)
    return nz(x * decay(d, tau * 3, .0002))


def ramrod(d, up=True):
    t = tt(d)
    slip = np.clip(lp(np.abs(noise(d)) ** 2, 300), 0, None)
    x = vfilt(noise(d), np.interp(t, [0, d], [1800, 3200] if up else [3200, 1800]), 'band', 1.0) * slip
    x += .5 * reson(noise(d) * slip, 3150, 60)
    return nz(x * env(d, [(0, 0), (.02, 1), (d - .03, .8), (d, 0)]))


def reload(v):
    d = 1.2; out = zeros(d)
    if v == 0:
        place(out, click(), 0); tk = .12
        for _ in range(6): place(out, click(rng.uniform(3500, 4500), .002), tk, .5); tk += .028
        place(out, ramrod(.22, True), .4, .55); place(out, ramrod(.2, False), .66, .5)
        place(out, click(2200, .01, .8), .95, 1)
    elif v == 1:
        place(out, ramrod(.25, True), 0, .55); place(out, ramrod(.22, False), .28, .5)
        tk = .6
        for _ in range(5): place(out, click(rng.uniform(3000, 4000), .002), tk, .5); tk += .032
        place(out, click(2000, .012, .9), .9, 1)
    else:
        place(out, click(2600, .006, .6), 0, .8); tk = .18
        for _ in range(8): place(out, click(rng.uniform(3800, 5000), .0015), tk, .45); tk += .022
        place(out, ramrod(.3, True), .45, .5)
        place(out, click(1800, .015, 1), .85, 1)
    return reverb(out, .4, .15, .5)


def trap(v):
    d = 1.0; out = zeros(d)
    tw = metal(rng.uniform(220, 280), .12, .05, 4) * np.exp(-tt(.12) / .03)
    place(out, nz(tw), 0, .4)
    fb = rng.uniform(380, 460)
    for k, g in [(.04, 1), (.047, .7)]:
        place(out, nz(metal(fb * rng.uniform(.97, 1.03), .8, .35)), k, g)
        place(out, crack(.02, 3500, 2, .002), k, .8)
    place(out, thump(130, 55, .3, .07), .04, .8)
    for i in range(5): place(out, nz(metal(rng.uniform(1800, 3200), .1, .03, 4)), .14 + i * rng.uniform(.06, .1), .3 * .8 ** i)
    return reverb(shape(out, 1.6), .7, .2, .4)


def shatter(d, n=50, lo=2000, hi=7000, span=.5, start=.02):
    out = zeros(d)
    for _ in range(n):
        place(out, glass(rng.uniform(lo, hi), rng.uniform(.015, .1)), start + rng.exponential(span / 3), rng.uniform(.2, 1))
    out += .5 * hp(noise(d), 3000) * decay(d, .05, .001)
    return out


def bomb(v):
    d = 2.6
    boom = lp(brown(d), 450) * decay(d, .4, .004)
    th = thump(80, 24, d, .45, .06)
    crunch = lp(noise(d), 2000) * decay(d, .05, .001)
    ex = shape(mix(d, (boom, 1), (th, 1), (crunch, .7)), 3.5)
    gl = shatter(d, 55, 2000, 7500, .6, .03)
    for _ in range(8): place(gl, glass(rng.uniform(2500, 6000), .05), rng.uniform(.5, 1.3), rng.uniform(.1, .4))
    return reverb(mix(d, (ex, 1), (gl, .35)), 1.6, .3, .3)


def bone_cracks(d, n, t0, t1, acc=.7):
    out = zeros(d)
    for i in range(n):
        tk = t0 + (t1 - t0) * (i / max(n - 1, 1)) ** acc + rng.uniform(-.03, .03)
        c = crack(.06, rng.uniform(1200, 3000), 1.5, rng.uniform(.002, .006))
        c += .6 * nz(reson(c, rng.uniform(600, 1400), 6))
        place(out, nz(c), tk, rng.uniform(.5, 1))
        if rng.random() < .5: place(out, nz(c), tk + rng.uniform(.006, .015), .5)
    return out


def transform_vampire(v):
    d = 3.0; t = tt(d)
    dr = sum(glottal(hz(n) * (1 + .004 * drift(d, 2)), d, 2500, 1.0) for n in ['D2', 'A2', 'D#3'])
    dr = vfilt(dr, 180 * 2 ** (3.8 * np.clip(t / 2.4, 0, 1) ** 2), 'low', order=2, block=512)
    dr *= env(d, [(0, 0), (.3, .3), (2.35, 1), (2.45, .2), (d, 0)])
    cr = bone_cracks(d, 11, .2, 1.9)
    hiss = (bp(noise(d), 5500, 1.2) + .5 * formant(noise(d), 'a', 1.2)) * env(d, [(0, 0), (1.2, 0), (2.1, 1), (2.4, .3), (d, 0)])
    hiss *= 1 + .3 * np.sin(2 * np.pi * 11 * t)
    ch = lp(choir([hz('D3'), hz('F3'), hz('A3')], 1.0, 'a', per=2, att=.05, rel=.8), 2500)
    end = zeros(d); place(end, ch, 2.3); place(end, thump(70, 30, .8, .3), 2.35, 1.2)
    x = mix(d, (dr, .7), (cr, .7), (hiss, .55), (end, .7))
    return reverb(x, 1.8, .3, .4)


def growl(f0, d, vowel, rough=.7, shift=.8):
    return voice(f0, d, vowel, vib=.02, vrate=4, jitter=.02, breath=.5, shift=shift, sub=.6, rough=rough, rough_rate=32, tilt=.9)


def transform_wolf(v):
    d = 3.2; t = tt(d)
    dr = sum(glottal(hz(n), d, 2000, 1.0) for n in ['A1', 'E2', 'A#2'])
    dr = vfilt(dr, 150 * 2 ** (3.5 * np.clip(t / 2.5, 0, 1) ** 2), 'low', block=512) * env(d, [(0, 0), (2.5, 1), (2.7, .2), (d, 0)])
    cr = bone_cracks(d, 13, .15, 2.0, .6)
    f0 = np.interp(t, [0, 1, 2.2, 2.6, d], [55, 65, 80, 120, 70])
    gr = shape(growl(f0, d, [(0, 'u'), (1.5, 'o'), (2.4, 'a'), (3.0, 'aw')]), 3) * env(d, [(0, 0), (.6, .3), (2.3, .8), (2.5, 1), (3.0, 0), (d, 0)])
    x = mix(d, (dr, .6), (cr, .7), (lp(gr, 5000), .9))
    return reverb(x, 1.6, .3, .35)


def transform_hunter(v):
    d = 2.8; t = tt(d)
    f = 280 * 2 ** (2 * np.clip(t / 2.0, 0, 1) ** 1.5)
    trem = .5 + .5 * np.sin(phase(np.interp(t, [0, 2], [5, 22]), d))
    whine = sum(a * np.sin(phase(f * r, d)) for r, a in [(1, 1), (2.01, .4), (2.97, .25), (4.1, .12)])
    whine *= (.6 + .4 * trem) * env(d, [(0, 0), (.3, .4), (2.0, 1), (2.05, 0), (d, 0)])
    rat = zeros(d); tk = .15
    while tk < 1.95:
        place(rat, click(rng.uniform(3000, 4200), .002), tk, .3 + .5 * tk / 2)
        tk += np.interp(tk, [0, 2], [.13, .025])
    riser = vfilt(noise(d), np.interp(t, [0, 2], [800, 7000]), 'band', 1.5) * env(d, [(0, 0), (2.0, 1), (2.03, 0), (d, 0)], 2)
    hit = zeros(d)
    place(hit, nz(metal(520, .8, .6)), 2.02, 1); place(hit, crack(.02, 3000), 2.02, .7)
    brass = sum(glottal(hz(n), .8, 6000, .75) for n in ['D3', 'A3', 'D4', 'F#4'])
    brass = vfilt(brass, np.interp(tt(.8), [0, .05, .8], [500, 4000, 1200]), 'low', block=256) * env(.8, [(0, 0), (.03, 1), (.8, 0)])
    place(hit, nz(brass), 2.02, .8); place(hit, nz(bell(hz('D5'), .8, 2)), 2.02, .5)
    place(hit, thump(110, 50, .4, .12), 2.02, .7)
    x = mix(d, (whine, .45), (rat, .5), (riser, .3), (hit, 1))
    return reverb(x, 2.0, .3, .55)

# ================================================================ bosses


def boom(d, f0=55, f1=18, tau=.9, drive=4):
    b = lp(brown(d), 300) * decay(d, tau, .003)
    th = thump(f0, f1, d, tau * .9, .08)
    cr = lp(noise(d), 1500) * decay(d, .12, .001)
    return shape(mix(d, (b, 1), (th, 1.1), (cr, .6)), drive)


def boss_spawn(v):
    d = 5.5; t = tt(d)
    bm = zeros(d); place(bm, boom(2.5), .03)
    glide = 2 ** (np.clip((t - .8) / 3.6, 0, 1) / 12)
    ch = choir([hz(n) for n in ['D2', 'A2', 'D3', 'F3', 'A3']], d, [(0, 'u'), (2, 'o'), (4, 'a')], per=2, glide=glide, att=.5, rel=1)
    ch = vfilt(ch, np.interp(t, [0, 4.3], [500, 3500]), 'low', block=512) * env(d, [(0, 0), (.6, .1), (4.3, 1), (d, 0)], 1.4)
    drone = lp(glottal(hz('D1'), d, 800, 1), 300) * env(d, [(0, 0), (1, .6), (4.5, 1), (d, 0)])
    x = mix(d, (bm, 1), (ch, .7), (drone, .3))
    return reverb(x, 3.2, .4, .35, .03)


def boss_telegraph(v):
    d = 1.0; t = tt(d)
    f = 170 * 2 ** (2.4 * (t / d) ** 1.6)
    tone = sum(glottal(f * 2 ** (c / 1200), d, 4000, 1.1) for c in (-14, 0, 13))
    tone = vfilt(tone, f * 4, 'low', block=128)
    trem = .55 + .45 * np.sin(phase(np.interp(t, [0, d], [6, 26]), d))
    rumble = lp(brown(d), 120) * (t / d)
    riser = vfilt(noise(d), np.interp(t, [0, d], [1500, 8000]), 'band', 1.2) * (t / d) ** 2
    x = mix(d, (tone * trem * (.2 + .8 * (t / d) ** 1.3), 1), (rumble, .45), (riser, .25))
    return shape(x, 1.6)


def boss_slam(v):
    d = 1.9
    out = zeros(d)
    place(out, crack(.03, 2000, 3, .003), 0, .6)
    place(out, boom(1.5, rng.uniform(70, 85), 24, .4, 3.5), 0, 1)
    deb = zeros(d)
    for _ in range(70):
        tk = .04 + rng.exponential(.25)
        place(deb, nz(reson(noise(.03) * decay(.03, rng.uniform(.003, .01), .0005), rng.uniform(700, 4000), rng.uniform(3, 7))), tk,
              rng.uniform(.2, 1) * np.exp(-tk / .6))
    for _ in range(6): place(deb, thump(rng.uniform(180, 260), 90, .1, .03), .08 + rng.exponential(.2), .6)
    rum = lp(brown(d), 120) * decay(d, .7, .02)
    x = mix(d, (out, 1), (deb, .35), (rum, .4))
    return reverb(x, 1.3, .3, .25)


def roar(d, keys, vowels, shift=.72, rough=.85, drive=5):
    t = tt(d)
    f0 = np.interp(t, [k[0] for k in keys], [k[1] for k in keys]) * (1 + .04 * drift(d, 6))
    v1 = voice(f0, d, vowels, vib=.03, vrate=3.5, jitter=.03, breath=.8, shift=shift, sub=.8, rough=rough, rough_rate=28, tilt=.85)
    asp = morph(noise(d), vowels, shift * .9, 1.6)
    low = voice(f0 * .5, d, 'o', vib=.02, breath=.3, shift=.6, rough=rough, tilt=.9)
    return shape(mix(d, (v1, 1), (asp, .55), (low, .6)), drive)


def boss_roar(v):
    d = 2.5
    k = [[(0, 60), (.25, 105), (1.3, 95), (2.2, 55), (d, 50)], [(0, 70), (.3, 120), (.9, 100), (1.6, 110), (2.3, 60), (d, 55)]][v]
    r = lp(roar(d, k, [(0, 'u'), (.3, 'a'), (1.6, 'aw'), (2.3, 'o')]), 6500) * env(d, [(0, 0), (.15, 1), (1.8, .85), (2.35, 0), (d, 0)])
    return reverb(r, 1.5, .25, .3)


def boss_hurt(v):
    d = .55
    a = rng.uniform(105, 135)
    r = lp(roar(d, [(0, a), (.12, a * 1.1), (d, a * .65)], [(0, 'o'), (.2, 'u')], rough=.6, drive=3), 5000)
    return reverb(r * env(d, [(0, 0), (.03, 1), (.3, .6), (.5, 0), (d, 0)]), .6, .15, .3)


def boss_death(v):
    d = 6.5; t = tt(d)
    r = roar(3.8, [(0, 110), (.4, 120), (1.5, 85), (3.0, 40), (3.8, 32)], [(0, 'a'), (1.5, 'aw'), (3, 'o'), (3.8, 'u')], rough=1.0, drive=4)
    r = vfilt(r, np.interp(tt(3.8), [0, 3.8], [6000, 700]), 'low', block=512) * env(3.8, [(0, 0), (.2, 1), (3.6, .25), (3.8, 0)])
    ch = choir([hz(n) for n in ['D3', 'F#3', 'A3', 'D4', 'A4']], d, [(0, 'o'), (3.5, 'a'), (6, 'o')], per=2, att=.5, rel=2, shift=1.1)
    ch = lp(ch, 3500) * env(d, [(0, 0), (1.5, 0), (3.6, 1), (d, 0)], 1.5)
    out = zeros(d); place(out, nz(r), 0); place(out, nz(boom(2.5, 60, 20, .8, 3)), 2.9, .8)
    x = out + .7 * nz(ch)
    return reverb(x, 3.5, .45, .35)


def seraph_choir(v):
    L, X = 6.0, 1.5; d = L + X
    notes = [['A4', 'C5', 'E5', 'F5'], ['D5', 'F5', 'G#5', 'C6']][v]
    ch = choir([hz(n) for n in notes], d, [(0, 'u'), (2.5, 'o'), (4.5, 'a'), (7.5, 'u')], per=3, shift=1.3, bws=1.9, vib=.006,
               att=.01, rel=.01, maxf=7000)
    t = tt(d)
    whisper = bp(noise(d), 5000, 1.5) * (.5 + .5 * drift(d, 3))
    glassh = np.sin(phase(hz(notes[0]) * 4 * (1 + .003 * drift(d, 1)), d)) * (.5 + .5 * drift(d, .7))
    x = loopify(mix(d, (ch, 1), (whisper, .12), (glassh, .08)), n_(X))
    return creverb(x, 4, .7, .6)


def ward_break(v):
    d = 2.2; t = tt(d)
    ping = chime(rng.uniform(2000, 2400), 1.2, .5) + .6 * chime(rng.uniform(3200, 3600), 1.2, .3)
    gl = shatter(d, 80, 3000, 10000, .35, .01)
    f = 30 + 140 * np.exp(-t / .3)
    drop = shape(np.sin(phase(f, d)) * decay(d, .7, .01), 2)
    glass_part = reverb(mix(d, (ping, .6), (gl, 1)), 1.8, .4, .9)
    out = zeros(d + 2); place(out, nz(glass_part), 0, .8); place(out, nz(drop), .02, .9)
    return out


def boss_drain(v):
    L, X = 1.5, .4; d = L + X; t = tt(d)
    fc = 550 + 320 * np.sin(2 * np.pi * t * 2 / L)
    base = vfilt(noise(d), fc, 'band', .9)
    suck = hp(noise(d), 1500) * (.5 + .5 * np.sin(2 * np.pi * t * 2 / L + 1))
    gur = zeros(d)
    for _ in range(int(25 * d)): place(gur, bubble(rng.uniform(120, 500), rng.uniform(.01, .04), rng.uniform(.2, .8)), rng.uniform(0, d), rng.uniform(.3, 1))
    throb = np.sin(2 * np.pi * 52 * t) * (.5 + .5 * np.sin(2 * np.pi * t * 4 / L))
    x = loopify(mix(d, (base, 1), (suck, .3), (lp(gur, 1400), .6), (throb, .35)), n_(X))
    return creverb(x, .8, .2, .3)

# ================================================================ gate, rites, alchemy


def heartbeat(g=1.0, pitch=1.0):
    d = .55; out = zeros(d)
    lub = thump(65 * pitch, 36 * pitch, .3, .09, .03) + .5 * lp(noise(.3), 140) * decay(.3, .045, .004)
    dub = thump(78 * pitch, 44 * pitch, .3, .07, .025) + .4 * lp(noise(.3), 160) * decay(.3, .035, .004)
    place(out, nz(lub), .005, g); place(out, nz(dub), .3 if pitch >= 1 else .32, .7 * g)
    return out


def gate_open(v):
    d = 5.0; t = tt(d); T = 3.05
    hb = zeros(d); tk = .02; i = 0
    while tk < T - .35:
        place(hb, heartbeat(.4 + .6 * tk / T), tk); tk += np.interp(tk, [0, T], [.9, .34]); i += 1
    pulse = lp(np.abs(hb), 8)
    blood = vfilt(pink(d), np.interp(t, [0, T], [200, 1600]), 'band', 1.6) * (np.clip(t / T, 0, 1) ** 1.5) * (t < T) * (.5 + nz(pulse))
    glide = 2 ** (2 * np.clip((t - .6) / 2.4, 0, 1) / 12)
    ch = choir([hz(n) for n in ['D3', 'F3', 'A3', 'D4']], d, [(0, 'u'), (1.5, 'o'), (2.8, 'a')], per=2, glide=glide, att=.3, rel=.1)
    ch = vfilt(ch, np.interp(t, [0, T], [400, 4000]), 'low', block=512) * env(d, [(0, 0), (.6, 0), (T - .02, 1), (T, 0), (d, 0)], 1.4)
    sk = signal.fftconvolve(hp(noise(.2), 800) * decay(.2, .04), impulse(1.0, .7))[:n_(.45)][::-1]
    out = mix(d, (hb, 1), (blood, .4), (ch, .6))
    place(out, nz(sk) * .4, T - .45)
    det = boom(2.0, 60, 17, 1.0, 4.5)
    place(out, nz(det) * .75, T)
    return reverb(out, 2.8, .4, .3)


def gate_heartbeat(v):
    d = 1.0; out = zeros(d)
    place(out, heartbeat(1, [1, .93][v]), .01)
    return reverb(out, .6, .2, .15)


def whisper(d):
    x = noise(d); keys = []; tk = 0
    while tk < d:
        keys.append((tk, rng.choice(['a', 'e', 'i', 'o', 'u']))); tk += rng.uniform(.08, .16)
    w = morph(x, keys, rng.uniform(1.1, 1.3), 1.5) + .3 * bp(noise(d), 6000, 1) * (rng.random(n_(d)) < 1)
    syl = np.clip(drift(d, 6, True), 0, None) ** 1.5
    return bp(w, 1800, 3) * syl


def gate_ambient(v):
    L, X = 4.0, 1.0; d = L + X; t = tt(d)
    hum = sum(a * glottal(f, d, 600, 1.2) for f, a in [(55, 1), (55.25, .8), (82.4, .4)])
    hum = lp(hum, 380) * (.85 + .15 * np.sin(2 * np.pi * t / L * 2))
    wh = zeros(d)
    for _ in range(4): place(wh, whisper(rng.uniform(.6, 1.2)), rng.uniform(0, d - .6), rng.uniform(.4, 1))
    x = loopify(mix(d, (hum, 1), (wh, .22), (lp(brown(d), 90), .3)), n_(X))
    return creverb(x, 2.5, .5, .4)


def gate_travel(v):
    d = 2.2; t = tt(d)
    e = env(d, [(0, 0), (.4, .7), (.75, 1), (1.2, .3), (d, 0)])
    wh = flanger(vfilt(pink(d), 250 * 2 ** (4 * np.sin(np.pi * np.clip(t / 1.3, 0, 1)) ** 2), 'band', 1.2), rate=[1.2, .8][v]) * e
    f = np.interp(t, [0, 1.2], [420, 70]) * (1 + .03 * np.sin(2 * np.pi * 7 * t))
    tone = lp(glottal(f, d, 3000, 1.1) + glottal(f * 1.007, d, 3000, 1.1), 1500) * env(d, [(0, 0), (.2, 1), (1.2, .4), (1.5, 0), (d, 0)])
    wet = zeros(d)
    for _ in range(30): place(wet, bubble(rng.uniform(150, 600), rng.uniform(.01, .04), .5), 1.05 + rng.exponential(.2), rng.uniform(.2, 1))
    splash = lp(noise(d), 1100) * np.where(t > 1.05, np.exp(-(t - 1.05) / .3), 0)
    x = mix(d, (wh, 1), (tone, .4), (lp(wet, 2000), .5), (splash, .45))
    return reverb(x, 1.5, .35, .35)


def chant_line(d, notes, vowels, per=4):
    t = tt(d)
    ts = [n[0] for n in notes]
    f0 = np.zeros(len(t)); arti = np.ones(len(t))
    for i, (s, nm) in enumerate(notes):
        e = notes[i + 1][0] if i + 1 < len(notes) else d
        f0[(t >= s) & (t < e)] = hz(nm)
        arti *= 1 - .35 * np.exp(-.5 * ((t - s) / .03) ** 2) if i else 1
    f0 = lp(np.pad(f0, (2000, 0), mode='edge'), 12)[2000:]
    keys = [(s + .04, vw) for s, vw in zip(ts, vowels)]
    out = sum(nz(voice(f0 * 2 ** (rng.uniform(-8, 8) / 1200), d, keys, vib=.004, breath=.08, maxf=4500, tilt=1.2)) for _ in range(per))
    return out * arti


def rite_chant(v):
    d = 3.6
    mel = [[(0, 'D3'), (1.0, 'D3'), (1.5, 'F3'), (2.2, 'E3'), (2.7, 'D3')],
           [(0, 'D3'), (.7, 'C3'), (1.2, 'D3'), (1.8, 'F3'), (2.4, 'E3'), (2.9, 'D3')]][v]
    vw = [['o', 'a', 'e', 'u', 'o'], ['a', 'o', 'e', 'a', 'u', 'o']][v]
    line = chant_line(d, mel, vw)
    drone = voice(hz('D2'), d, 'o', vib=.003, breath=.05) + .6 * voice(hz('A2'), d, 'o', vib=.003, breath=.05)
    x = mix(d, (line, 1), (drone, .55)) * env(d, [(0, 0), (.25, 1), (3.1, 1), (3.5, 0), (d, 0)])
    return reverb(x, 3.6, .5, .3, .04)


def rite_complete(v):
    d = 3.4; t = tt(d)
    w = np.clip((t - .55) / .15, 0, 1)
    sus = choir([hz(n) for n in ['D3', 'G3', 'A3', 'D4']], d, 'a', per=2, att=.15, rel=1.5)
    res = choir([hz(n) for n in ['D3', 'F#3', 'A3', 'D4']], d, 'a', per=2, att=.15, rel=1.5)
    ch = lp(sus * (1 - w) + res * w, 4000) * env(d, [(0, 0), (.6, .8), (1.0, 1), (d, 0)])
    b = zeros(d); place(b, bell(hz('D5'), 2.8, 2.8), .6); place(b, bell(hz('D4'), 2.8, 3), .6, .6)
    return reverb(mix(d, (ch, .8), (b, .7)), 3.0, .45, .45)


def alchemy_brew(v):
    d = 1.8; out = zeros(d)
    for _ in range(40):
        place(out, bubble(rng.uniform(250, 1100), rng.uniform(.008, .035), rng.uniform(.3, 1)), rng.uniform(0, d - .1), rng.uniform(.2, 1))
    sim = lp(noise(d), 300) * (.6 + .4 * drift(d, 8))
    cl = zeros(d)
    for k in range(v + 1): place(cl, glass(rng.uniform(2600, 3800), .2), rng.uniform(.3, 1.2), 1 - .3 * k)
    x = mix(d, (lp(out, 3000), 1), (sim, .25), (cl, .4)) * env(d, [(0, 0), (.15, 1), (1.5, 1), (d, 0)])
    return reverb(x, .7, .2, .5)


def alchemy_bubble(v):
    d = .4; out = zeros(d)
    for _ in range(1 + v % 3):
        place(out, bubble(rng.uniform(300, 900), rng.uniform(.01, .04), rng.uniform(.4, 1.2)), rng.uniform(0, .2), rng.uniform(.5, 1))
    place(out, crack(.01, 2500, 2, .001), rng.uniform(.05, .25), .15)
    return reverb(lp(out, 4000), .4, .15, .5)


def basin_fill(v):
    d = 2.2; t = tt(d)
    turb = .6 + .4 * drift(d, 15)
    pour = vfilt(noise(d), np.interp(t, [0, d], [450, 1100]), 'low', block=256) * turb
    fr = np.interp(t, [0, d], [220, 600]) * [1, .85][v]
    res = vfilt(noise(d), fr, 'band', .25) * turb
    glug = zeros(d); tk = .1
    while tk < d - .2:
        place(glug, bubble(rng.uniform(90, 240), rng.uniform(.025, .05), .4), tk, rng.uniform(.4, 1)); tk += rng.uniform(.1, .25)
    x = mix(d, (pour, 1), (res, .5), (glug, .5)) * env(d, [(0, 0), (.12, 1), (1.85, 1), (d, 0)])
    return reverb(x, .6, .2, .3)


def level_up(v):
    d = 2.8; out = zeros(d)
    notes = ['A3', 'D4', 'F4', 'A4', 'C#5', 'D5']
    for i, n in enumerate(notes):
        tone = fm(hz(n), 1.2, 2.0, 2.8, .18, .45) + .3 * organ(hz(n), 1.2) * decay(1.2, .3, .004)
        place(out, nz(tone), i * .085, .55 + .08 * i)
    place(out, nz(bell(hz('D5'), 2.2, 2.2)), 5 * .085 + .02, .9)
    pad = lp(organ(hz('D3'), d) + organ(hz('A3'), d), 1200) * env(d, [(0, 0), (.5, 1), (d, 0)], 1.5)
    return reverb(mix(d, (out, 1), (pad, .25)), 2.0, .35, .5)

# ================================================================ ambience and music (loops)


AMB_L, AMB_X = 30.0, 3.0


def groan(d, f):
    t = tt(d)
    f0 = f * (1 + .25 * np.sin(np.pi * t / d + rng.uniform(-.5, .5))) * (1 + .02 * drift(d, 3))
    g = voice(f0, d, [(0, 'u'), (d * .5, 'o'), (d, 'u')], vib=.02, vrate=3, breath=.4, shift=.8, rough=.3)
    return lp(g, 900) * np.sin(np.pi * t / d) ** 2


def drone(freqs, d, cut=350, maxf=1200):
    x = sum(glottal(f * (1 + .003 * drift(d, .2)), d, maxf, 1.1) for f in freqs)
    return vfilt(x, cut * 2 ** (.8 * drift(d, .15)), 'low', block=1024)


def wind(d, center, var=1.0, bw=1.2):
    x = vfilt(pink(d), center * 2 ** (var * drift(d, .3)), 'band', bw, block=1024)
    return x * (.5 + .5 * (drift(d, .2) + 1) / 2) ** 1.5


def ambient(layers_fn, t60, wet):
    d = AMB_L + AMB_X
    x = loopify(layers_fn(d), n_(AMB_X))
    return creverb(x, t60, wet, .4, .03)


def amb_gehena(v):
    def f(d):
        ev = zeros(d)
        for _ in range(4): place(ev, groan(rng.uniform(2.5, 4.5), rng.uniform(55, 85)), rng.uniform(0, d - 4.5), rng.uniform(.5, 1))
        for _ in range(3): place(ev, lp(brown(3), 90) * gauss(3, 1.5, .6), rng.uniform(0, d - 3), .8)
        return mix(d, (drone([hz('A1'), hz('A1') * 1.004, hz('E2')], d), 1), (wind(d, 500, 1.0), .5), (ev, .45))
    return ambient(f, 4.0, .6)


def amb_blood_sea(v):
    def f(d):
        t = tt(d)
        swell = (.5 + .5 * np.sin(2 * np.pi * t / 7.5)) ** 2 * (.7 + .3 * drift(d, .1))
        surf = vfilt(brown(d), 200 + 500 * swell, 'low', block=1024) * (.3 + swell)
        lap = zeros(d)
        for _ in range(int(d * 6)): place(lap, bubble(rng.uniform(120, 500), rng.uniform(.015, .05), .4), rng.uniform(0, d), rng.uniform(.2, 1))
        ev = zeros(d)
        for _ in range(2): place(ev, groan(rng.uniform(3, 5), rng.uniform(45, 70)), rng.uniform(0, d - 5), .7)
        return mix(d, (surf, 1), (lp(lap, 1500), .3), (drone([hz('D1'), hz('A1'), hz('F2')], d, 260), .55), (ev, .35))
    return ambient(f, 3.5, .5)


def amb_frost(v):
    def f(d):
        w = wind(d, 900, 1.2, .5) + .7 * wind(d, 1500, 1.0, .25) + .8 * wind(d, 400, .8, 1.5)
        ev = zeros(d)
        for _ in range(10):
            tk = rng.uniform(0, d - 1)
            for j in range(rng.integers(2, 6)): place(ev, chime(rng.uniform(3000, 6500), .5, .12), tk + j * rng.uniform(.04, .15), rng.uniform(.2, .6))
        for _ in range(4):
            imp = zeros(.6); k = 0.0
            while k < .5: imp[int(k * SR)] = 1; k += rng.uniform(.006, .02)
            place(ev, nz(reson(imp, rng.uniform(1500, 2600), 15) + reson(imp, rng.uniform(3500, 5000), 20)) * np.hanning(len(imp)), rng.uniform(0, d - 1), .4)
        pad = lp(sum(np.sin(phase(hz(n) * (1 + .002 * drift(d, .2)), d)) for n in ['E5', 'B5']), 4000) * (.5 + .5 * drift(d, .1))
        return mix(d, (w, 1), (ev, .3), (pad, .07), (drone([hz('E2')], d, 250, 800), .3))
    return ambient(f, 3.0, .45)


def amb_ember(v):
    def f(d):
        roar = lp(noise(d), 450) * (.6 + .4 * np.abs(drift(d, 7)))
        cr = zeros(d)
        for _ in range(int(d * 14)):
            place(cr, crack(.02, rng.uniform(1200, 7000), 1.5, rng.uniform(.0005, .003)), rng.uniform(0, d), rng.uniform(.05, 1) ** 2)
        pops = zeros(d)
        for _ in range(int(d * .5)):
            place(pops, crack(.04, 900, 1, .006), rng.uniform(0, d), 1)
            place(pops, hp(noise(.5), 3000) * decay(.5, .12, .02), rng.uniform(0, d), .15)
        return mix(d, (roar, .7), (cr, .6), (pops, .5), (drone([hz('C2'), hz('G2')], d, 300), .45), (lp(brown(d), 80), .4))
    return ambient(f, 1.8, .3)


def amb_caverns(v):
    def f(d):
        dr = zeros(d)
        for _ in range(int(d * .8)):
            fr = rng.uniform(800, 2600)
            place(dr, bubble(fr, rng.uniform(.006, .015), rng.uniform(.8, 2)), rng.uniform(0, d), rng.uniform(.2, 1))
        set_ = zeros(d)
        for _ in range(3):
            tk = rng.uniform(0, d - 2)
            for _ in range(8): place(set_, lp(crack(.05, rng.uniform(400, 1500), 2, .01), 2000), tk + rng.exponential(.3), rng.uniform(.2, .8))
        return mix(d, (dr, .55), (set_, .3), (drone([hz('G1'), hz('D2')], d, 220, 900), .6), (wind(d, 300, .6), .3), (lp(brown(d), 60), .4))
    return ambient(f, 5.0, .7)


def music(v):
    L = [150.0, 165.0][v]
    root = ['D', 'C'][v]
    r = hz(root + '2')
    prog = [[(0, 3, 7), (-4, 0, 3), (-7, -4, 0), (-5, -1, 2), (0, 3, 7), (-2, 2, 5), (-9, -5, -2), (-5, -1, 2)],
            [(0, 3, 7), (5, 8, 12), (-4, 0, 3), (1, 5, 8), (0, 3, 7), (-2, 2, 5), (-5, -1, 2), (0, 3, 7)]][v]
    cd = [14.0, 18.0][v]
    scale = [0, 2, 3, 5, 7, 8, 10, 12, 14, 15]
    n = n_(L); Lt = np.zeros(n); Rt = np.zeros(n)

    def add(x, start, pan, g=1.0):
        s = int(start * SR); e = min(n, s + len(x)); x = x[:e - s]
        Lt[s:e] += g * np.cos(pan * np.pi / 2) * x; Rt[s:e] += g * np.sin(pan * np.pi / 2) * x

    i = 0; start = 0.0
    while start < L:
        ch = prog[i % len(prog)]; dur = min(cd + 4, L - start + .1)
        e = env(dur, [(0, 0), (4, 1), (max(4, dur - 4), 1), (dur, 0)], 1.2)
        for k, s in enumerate(ch):
            f = semis(r * 2, s)
            o = lp(organ(f, dur), 1800) * e
            add(o, start, .3 + .4 * k / 2, .5)
        add(lp(organ(semis(r / 2, ch[0] % 12 - (12 if ch[0] % 12 > 6 else 0)), dur), 400) * e, start, .5, .55)
        i += 1; start += cd
    t = 10.0
    while t < L - 12:
        f = semis(hz(root + '4'), int(rng.choice(scale)))
        add(bell(f, 6, 6), t, rng.uniform(.15, .85), .22 if v == 0 else .14)
        t += rng.uniform(6, 12) if v == 0 else rng.uniform(10, 18)
    c0, c1 = [45.0, 110.0], [30.0, 140.0]
    c0, c1 = (c0 if v == 0 else c1)
    cdur = c1 - c0; seg = 0.0
    while seg < cdur:
        ch = prog[int((c0 + seg) // cd) % len(prog)]
        sd = min(cd + 3, cdur - seg + 3)
        notes = [semis(r * 2, s) for s in ch] + [semis(r * 4, ch[0])]
        cx = lp(choir(notes, sd, 'u' if v == 0 else 'o', per=2, att=3, rel=3, maxf=2500, vib=.008), 1500)
        cx *= np.interp((c0 + seg + tt(sd)), [c0, c0 + 15, c1 - 15, c1], [0, 1, 1, 0])
        add(cx, c0 + seg, .25, .28 if v == 0 else .4)
        add(np.roll(cx, n_(.023)), c0 + seg, .75, .28 if v == 0 else .4)
        seg += cd
    air = lp(pink(L), 500) * (.5 + .5 * drift(L, .05))
    add(air, 0, .5, .08)
    out = []
    for ch, seed in [(Lt, 11), (Rt, 12)]:
        rr = impulse(5.0, .35, .05, seed=seed + v * 7)
        y = signal.fftconvolve(ch, rr)[:n]
        out.append(ch + .55 * y * np.std(ch) / (np.std(y) + 1e-12))
    st = np.stack(out, 1)
    st *= env(L, [(0, 0), (6, 1), (L - 10, 1), (L, 0)])[:, None]
    return st


# ================================================================ creatures, the Hall of Oaths and the interface
# Six voices cover every Gehena and Overworld creature: beast growl, undead moan, bone rattle,
# vampire hiss, ghost wail and bat screech. Each has an ambient call, a hurt cry and a death.

def _vb(f0, d, vowel, **k):
    return voice(f0, d, vowel, **k)


def growl_amb(v):
    d = [1.1, 1.4][v % 2]; t = tt(d)
    f0 = np.interp(t, [0, d * .5, d], [62 + 9 * v, 78, 52])
    g = growl(f0, d, [(0, 'o'), (d * .5, 'a'), (d, 'u')], rough=.8) * env(d, [(0, 0), (.2, 1), (d - .35, .7), (d, 0)])
    return reverb(lp(g, 3600), .5, .12, .3)


def growl_hurt(v):
    d = .5; t = tt(d)
    f0 = np.interp(t, [0, .08, d], [130 + 12 * v, 210, 90])
    g = shape(growl(f0, d, [(0, 'a'), (d, 'o')], rough=.6), 2.5) * env(d, [(0, 0), (.015, 1), (.2, .7), (d, 0)], 1.4)
    return lp(g, 4800)


def growl_death(v):
    d = 1.5; t = tt(d)
    f0 = np.interp(t, [0, .25, 1.0, d], [150, 175, 80, 34])
    g = growl(f0, d, [(0, 'a'), (.6, 'aw'), (d, 'u')], rough=.9)
    g = vfilt(g, np.interp(t, [0, d], [4500, 500]), 'low', block=512) * env(d, [(0, 0), (.04, 1), (1.1, .5), (d, 0)])
    return reverb(g, .7, .15, .3)


def moan_amb(v):
    d = [1.6, 2.0][v % 2]; t = tt(d)
    f0 = np.interp(t, [0, d * .6, d], [96 + 8 * v, 118, 84])
    m = _vb(f0, d, [(0, 'u'), (d * .5, 'o'), (d, 'u')], vib=.03, vrate=3.5, jitter=.03, breath=.55, shift=.85, sub=.3, rough=.25) * env(d, [(0, 0), (.4, 1), (d - .5, .8), (d, 0)])
    return reverb(lp(m, 2600), .8, .15, .3)


def moan_hurt(v):
    d = .6; t = tt(d)
    m = _vb(np.interp(t, [0, .1, d], [125, 170, 100]), d, [(0, 'a'), (d, 'o')], vib=.04, jitter=.04, breath=.4, shift=.9, rough=.3) * env(d, [(0, 0), (.02, 1), (.25, .6), (d, 0)])
    return lp(m, 3000)


def moan_death(v):
    d = 1.8; t = tt(d)
    m = _vb(np.interp(t, [0, .5, d], [120, 96, 50]), d, [(0, 'a'), (.9, 'o'), (d, 'u')], vib=.04, jitter=.04, breath=.6, shift=.85, sub=.3) * env(d, [(0, 0), (.1, 1), (1.2, .5), (d, 0)])
    gurgle = zeros(d); [place(gurgle, nz(bubble(rng.uniform(150, 320), rng.uniform(.04, .09))), rng.uniform(.5, 1.6), .5) for _ in range(5)]
    return reverb(mix(d, (lp(m, 2600), .8), (gurgle, .5)), 1.0, .2, .3)


def rattle_amb(v):
    d = 1.0 + .3 * (v % 2)
    return lp(mix(d, (bone_cracks(d, 6 + v, .05, d - .2, 1.0), .8), (lp(noise(d), 500) * env(d, [(0, 0), (.3, .12), (d, 0)]), .3)), 6000)


def rattle_hurt(v):
    d = .45
    x = bone_cracks(d, 5, .01, .3, .6)
    hit = zeros(d); place(hit, nz(crack(.03, 2200)), .0, 1); place(hit, nz(thump(160, 70, .15, .05)), .0, .5)
    return mix(d, (x, .9), (hit, .8))


def rattle_death(v):
    d = 1.3
    x = bone_cracks(d, 22, .02, 1.1, .5)
    low = zeros(d); place(low, nz(thump(110, 40, .6, .22)), .02, .8)
    return reverb(mix(d, (x, .9), (low, .6)), .8, .2, .4)


def hiss_amb(v):
    d = [1.2, 1.6][v % 2]; t = tt(d)
    h = (bp(noise(d), 5200, 1.4) + .6 * formant(noise(d), 'a', 1.15)) * env(d, [(0, 0), (.4, 1), (d - .4, .6), (d, 0)])
    h *= 1 + .25 * np.sin(2 * np.pi * (6 + 2 * v) * t)
    return reverb(h, .6, .15, .5)


def hiss_hurt(v):
    d = .5; t = tt(d)
    sc = _vb(np.interp(t, [0, .06, d], [300, 520, 260]), d, 'e', vib=.02, jitter=.03, breath=.6, shift=1.15, rough=.5)
    h = (sc + .6 * bp(noise(d), 6000, 1.2)) * env(d, [(0, 0), (.015, 1), (.2, .6), (d, 0)])
    return lp(h, 7000)


def hiss_death(v):
    d = 1.5; t = tt(d)
    sc = _vb(np.interp(t, [0, .3, d], [320, 420, 160]), d, [(0, 'e'), (.8, 'a'), (d, 'o')], vib=.03, jitter=.04, breath=.7, shift=1.1, rough=.5)
    h = (sc + .8 * vfilt(noise(d), np.interp(t, [0, d], [6500, 2000]), 'band', 1.2)) * env(d, [(0, 0), (.05, 1), (1.0, .5), (d, 0)])
    return reverb(lp(h, 6500), .8, .2, .5)


def wail_amb(v):
    d = [2.0, 2.6][v % 2]; t = tt(d)
    f0 = np.interp(t, [0, d * .5, d], [330 + 20 * v, 392, 310])
    w = _vb(f0, d, [(0, 'u'), (d * .5, 'o'), (d, 'u')], vib=.025, vrate=4.5, breath=.3, shift=1.1) * env(d, [(0, 0), (.6, 1), (d - .7, .7), (d, 0)])
    return reverb(lp(w, 3200), 2.2, .45, .4)


def wail_hurt(v):
    d = .8; t = tt(d)
    w = _vb(np.interp(t, [0, .15, d], [380, 620, 340]), d, [(0, 'a'), (d, 'o')], vib=.03, breath=.4, shift=1.12) * env(d, [(0, 0), (.03, 1), (.4, .6), (d, 0)])
    return reverb(lp(w, 4200), 1.4, .4, .4)


def wail_death(v):
    d = 2.4; t = tt(d)
    w = _vb(np.interp(t, [0, .4, d], [420, 560, 180]), d, [(0, 'a'), (1.0, 'o'), (d, 'u')], vib=.03, vrate=4.5, breath=.4, shift=1.1) * env(d, [(0, 0), (.1, 1), (1.5, .6), (d, 0)])
    return reverb(lp(w, 3600), 3.0, .55, .4)


def screech_chirp(f0, f1, d):
    t = tt(d)
    f = np.interp(t, [0, d], [f0, f1])
    x = glottal(f, d, 9000, .7) * env(d, [(0, 0), (.004, 1), (d * .6, .6), (d, 0)])
    return hp(x, 1200)


def screech_amb(v):
    d = 1.0; out = zeros(d); tk = .05
    while tk < d - .2:
        place(out, nz(screech_chirp(rng.uniform(2200, 3000), rng.uniform(3600, 5200), rng.uniform(.05, .09))), tk, rng.uniform(.5, 1))
        tk += rng.uniform(.12, .25)
    return out


def screech_hurt(v):
    d = .3
    return nz(screech_chirp(2400 + 200 * v, 4200, d)) * env(d, [(0, 0), (.01, 1), (d - .02, 0), (d, 0)])


def screech_death(v):
    d = 1.0; t = tt(d)
    x = fit(screech_chirp(4600, 900, 0.8), d) * env(d, [(0, 0), (.01, 1), (.7, .4), (d, 0)])
    return reverb(x, .8, .2, .6)


def hall_enter(v):
    d = 3.6
    ch = lp(choir([hz(n) for n in ['D3', 'A3', 'D4', 'F4']], d, [(0, 'o'), (2.0, 'a')], per=2, att=1.6, rel=1.4), 3200) * env(d, [(0, 0), (1.5, 1), (d, 0)], 1.4)
    out = zeros(d); place(out, nz(bell(hz('D5'), 3.0, 3.0)), .35, .5); place(out, nz(bell(hz('A4'), 3.0, 3.0)), .9, .3)
    sw = lp(noise(d), 1800) * env(d, [(0, 0), (1.2, .4), (2.2, 0), (d, 0)], 1.5)
    return reverb(mix(d, (ch, .7), (out, .6), (sw, .25)), 3.2, .5, .35)


def hall_swear(v):
    d = 3.4
    out = zeros(d); place(out, nz(bell(hz('D4'), 3.4, 3.2)), 0, .9); place(out, nz(bell(hz('A4'), 3.0, 2.8)), .12, .5)
    place(out, nz(thump(70, 28, .8, .3)), 0, .9)
    ch = lp(choir([hz(n) for n in ['D3', 'F#3', 'A3', 'D4']], d, 'a', per=2, att=.12, rel=1.4), 3400) * env(d, [(0, 0), (.15, 1), (d, 0)], 1.2)
    return reverb(mix(d, (out, .9), (ch, .6)), 3.0, .5, .4)


def hall_altar(v):
    d = 1.5; t = tt(d)
    hum = sum(a * np.sin(phase(hz(n) * (1 + .001 * drift(d, 2)), d)) for n, a in [('D2', 1), ('A2', .6), ('D3', .4)]) * env(d, [(0, 0), (.3, 1), (d - .5, .7), (d, 0)])
    out = zeros(d); place(out, nz(chime(hz('D5'), 1.2, .9)), .05, .5)
    return reverb(mix(d, (hum, .5), (out, .6)), 1.6, .3, .4)


def hall_return(v):
    d = 1.9; t = tt(d)
    sw = vfilt(noise(d), np.interp(t, [0, d], [300, 3600]), 'low', block=512) * env(d, [(0, 0), (1.4, 1), (1.5, .2), (d, 0)], 2)
    out = zeros(d); place(out, nz(thump(95, 40, .5, .18)), 1.45, .8); place(out, nz(chime(hz('A5'), .6, .4)), 1.46, .4)
    return reverb(mix(d, (sw, .5), (out, .8)), 1.4, .3, .4)


def ui_take(v):
    d = .7
    out = zeros(d); place(out, nz(chime(hz('A5'), .6, .5)), 0, .8); place(out, nz(chime(hz('E6'), .45, .3)), .07, .45); place(out, nz(thump(180, 80, .12, .04)), 0, .4)
    return out


def ui_equip(v):
    d = .45
    out = zeros(d); place(out, nz(click(3200, .003, .4)), 0, .8); place(out, nz(metal(1700, .25, .15)), .01, .5); place(out, nz(chime(hz('C6'), .3, .2)), .06, .3)
    return out


def ui_refuse(v):
    d = .4; t = tt(d)
    buzz = sum(np.sin(phase(f, d)) for f in (96, 97.5, 192)) * env(d, [(0, 0), (.01, 1), (.25, .6), (d, 0)])
    out = zeros(d); place(out, nz(thump(130, 55, .2, .06)), 0, .9)
    return mix(d, (buzz, .5), (out, .9))



# ---- the voices of people: three faction voices for the townsfolk (ambient murmur, hurt, death,
# a yes and a no) and three for the clan guards (a bark, a hurt shout, a death groan).
NPC = {  # name: (f0, vowels, rough, breath, shift, vib)
    'vampire': (118, ('o', 'e'), .08, .45, .96, .018),
    'wolf': (78, ('a', 'o'), .6, .3, .8, .025),
    'hunter': (104, ('a', 'e'), .12, .12, 1.0, .01),
}


def _npc(kind, f0m, d, vowels, rough_k=1.0, breath_k=1.0):
    f0, vw, rough, breath, shift, vib = NPC[kind]
    t = tt(d)
    return _vb(np.interp(t, [0, d * .35, d], [f0 * f0m, f0 * f0m * 1.12, f0 * f0m * .88]), d, vowels, vib=vib, jitter=.02, breath=breath * breath_k, shift=shift,
               rough=rough * rough_k, rough_rate=26, sub=.2 if kind == 'wolf' else 0)


def npc_amb(kind):
    def f(v):
        d = [.9, 1.2][v % 2]
        x = _npc(kind, 1 + .06 * v, d, [(0, NPC[kind][1][0]), (d * .5, NPC[kind][1][1]), (d, 'u')], .6, .8) * env(d, [(0, 0), (.15, 1), (d * .6, .6), (d * .8, .9), (d, 0)])
        return reverb(lp(x, 3800), .5, .1, .3)
    return f


def npc_hurt(kind):
    def f(v):
        d = .45
        x = shape(_npc(kind, 1.3 + .05 * v, d, [(0, 'a'), (d, 'o')], 1.2, .8), 2) * env(d, [(0, 0), (.015, 1), (.2, .55), (d, 0)])
        return lp(x, 4600)
    return f


def npc_death(kind):
    def f(v):
        d = 1.3; t = tt(d)
        x = _npc(kind, .9, d, [(0, 'a'), (.6, 'o'), (d, 'u')], 1.3, 1.2)
        x = vfilt(x, np.interp(t, [0, d], [4200, 600]), 'low', block=512) * env(d, [(0, 0), (.04, 1), (.8, .5), (d, 0)])
        return reverb(x, .7, .15, .3)
    return f


def npc_yes(kind):
    def f(v):
        d = .55; t = tt(d)
        a = _npc(kind, 1.0 + .03 * v, .22, 'a', .5, .8) * env(.22, [(0, 0), (.02, 1), (.2, 0)])
        b = _npc(kind, 1.18 + .03 * v, .26, 'e', .5, .8) * env(.26, [(0, 0), (.02, 1), (.22, 0)])
        out = zeros(d); place(out, a, 0, 1); place(out, b, .2, 1)
        return lp(out, 4200)
    return f


def npc_no(kind):
    def f(v):
        d = .6
        a = _npc(kind, .94 + .02 * v, .24, 'u', .8, 1.0) * env(.24, [(0, 0), (.02, 1), (.22, 0)])
        b = _npc(kind, .82 + .02 * v, .3, 'o', .8, 1.0) * env(.3, [(0, 0), (.02, 1), (.26, 0)])
        out = zeros(d); place(out, a, 0, 1); place(out, b, .26, 1)
        return lp(out, 3600)
    return f


def guard_amb(kind):
    def f(v):
        d = [.7, .9][v % 2]
        x = _npc(kind, 1.0 + .05 * v, d, [(0, 'a'), (d, 'o')], 1.5, .5) * env(d, [(0, 0), (.04, 1), (d * .6, .6), (d, 0)])
        if kind == 'hunter':
            x = x + .5 * fit(nz(metal(900, .2, .12)), d) * env(d, [(0, 0), (.02, 1), (.2, 0), (d, 0)])
        return reverb(lp(x, 4200), .5, .12, .3)
    return f


def guard_hurt(kind):
    def f(v):
        d = .5
        x = shape(_npc(kind, 1.45 + .05 * v, d, [(0, 'a'), (d, 'o')], 1.6, .7), 2.2) * env(d, [(0, 0), (.012, 1), (.2, .6), (d, 0)])
        return lp(x, 5000)
    return f


def guard_death(kind):
    def f(v):
        d = 1.4; t = tt(d)
        x = _npc(kind, 1.0, d, [(0, 'a'), (.5, 'o'), (d, 'u')], 1.6, 1.0)
        x = vfilt(x, np.interp(t, [0, d], [4600, 500]), 'low', block=512) * env(d, [(0, 0), (.03, 1), (.9, .5), (d, 0)])
        if kind == 'hunter':
            fall = zeros(d); place(fall, nz(metal(300, .5, .2)), .7, .7); place(fall, nz(thump(100, 45, .4, .15)), .75, .7)
            x = x + .7 * fall
        return reverb(x, .8, .18, .3)
    return f


# >>> BJORNHEIM BEGIN
# ================================================================ Bjornheim Hold: bears, axes, horns and runes
# The fifth werewolf bloodline: Norse shieldbearers, skalds and runecasters who turn into bears.
# Everything below is new; nothing above is touched, and each file is still seeded from its own
# name, so the older sounds render byte-identically whether or not this block exists.


def modes(parts, d, hit=.0004):
    """Struck-body modal synthesis: (freq, gain, tau) triples as decaying sines with random phase."""
    t = tt(d); out = np.zeros(len(t))
    for f, a, tau in parts:
        if f < SR * .45: out += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.3)) * np.exp(-t / tau)
    return out * np.minimum(t / hit, 1)


def huff(d, fc=650, bw=1.6):
    """A breath burst through a big chest: the 'hhuh' before a roar, or a snort."""
    return vfilt(noise(d), np.interp(tt(d), [0, d], [fc * 1.5, fc * .8]), 'band', bw) * env(d, [(0, 0), (d * .22, 1), (d, 0)])


def bear_voice(d, keys, vowels, shift=.62, rough=.85, drive=4.0, breath=.9, chest=105, rough_rate=26, pulse=.45):
    """A bear's throat: chesty glottal buzz with a heavy subharmonic, formants of a very large tract
    (shift < 1), aspiration through the same formants, a chest-cavity resonance near 100 Hz and a
    throat rattle gated at the growl rate. keys is a list of (time, f0)."""
    t = tt(d)
    f0 = np.interp(t, [k[0] for k in keys], [k[1] for k in keys]) * (1 + .035 * drift(d, 7))
    main = voice(f0, d, vowels, vib=.02, vrate=3.2, jitter=.035, breath=breath, shift=shift, sub=.8, rough=rough,
                 rough_rate=rough_rate, tilt=.85)
    asp = morph(noise(d), vowels, shift * .9, 1.6)
    body = voice(f0 * .5, d, 'o', vib=.015, breath=.2, shift=shift * .8, rough=rough, rough_rate=rough_rate, tilt=.95)
    res = reson(lp(glottal(f0, d, 600, .8), 500), chest, 5)
    gate = np.clip(bp(noise(d), rough_rate, 1.5), 0, None); gate /= gate.max() + 1e-9
    rattle = bp(noise(d), 1500 * shift / .6, 1.2) * gate
    x = hp(shape(mix(d, (main, 1), (asp, .8), (body, .26), (res, .16), (rattle, .35)), drive), 55)
    return x * ((1 - pulse) + pulse * np.clip(gate * 1.5, 0, 1) ** .8)      # the growl's chaotic pulsing survives the saturation


def bear_roar_art(v):
    d = 1.4
    s = [1, .92, 1.08][v]
    r = bear_voice(d, [(0, 70 * s), (.12, 88 * s), (.34, 132 * s), (.85, 118 * s), (1.15, 90 * s), (d, 66 * s)],
                   [(0, 'o'), (.28, 'a'), (.75, 'aw'), (1.15, 'o')], shift=.72)
    r = lp(r, 6500) * env(d, [(0, 0), (.04, .3), (.22, 1), (.9, .9), (1.25, .25), (d, 0)])
    out = zeros(d)
    place(out, nz(huff(.26, 700)), 0, .6)
    place(out, nz(thump(125, 48, .4, .14)), .1, .3)
    place(out, nz(r), 0, 1)
    return reverb(out, .75, .2, .3)


def horn(fcurve, d, att=.3, rel=.5, scoop=1.6, vib=.004, detune=0):
    """A brass-like animal horn: harmonic-rich lip buzz whose brightness follows the level (the
    cut-off opens with the swell), a short upward lip scoop, bell and mouthpiece formants and a
    breathy edge during the attack."""
    t = tt(d)
    f = np.broadcast_to(np.asarray(fcurve, float), (len(t),)).copy()
    f = lp(np.pad(f, (3000, 0), mode='edge'), 14)[3000:]                       # portamento between notes
    f *= 2 ** (-scoop / 12 * np.exp(-t / .11)) * 2 ** (detune / 1200)
    f *= 1 + vib * np.sin(2 * np.pi * 5.2 * t + rng.uniform(0, 6.3)) * np.clip((t - .6) / .6, 0, 1)
    amp = env(d, [(0, 0), (att, 1), (max(att, d - rel), .92), (d, 0)], 1.3)
    src = glottal(f, d, 8000, .7, 60)
    x = vfilt(src, f * (2.2 + 13 * amp), 'low', order=2, block=256)
    x = x + .6 * reson(x, 560, 2.5) + .3 * reson(x, 1250, 3)
    lips = bp(noise(d), 2600, 1.8) * env(d, [(0, 0), (att * .4, 1), (att * 1.4, .12), (d, .05)])
    air = bp(noise(d), 900, 2) * env(d, [(0, .3), (att, .5), (d, .15)])
    return (nz(x) + .2 * nz(lips) + .08 * nz(air)) * amp


def war_horn(v):
    d = 2.0; t = tt(d)
    root = [hz('D3'), hz('C3'), hz('E3')][v]
    fc = np.interp(t, [0, .85, .98, d], [root, root, root * 1.5, root * 1.5])          # root, then the fifth
    arti = 1 - .35 * gauss(d, .88, .035)
    h1 = horn(fc, d, .3, .55, 1.6, .004)
    h2 = horn(fc * .5, d, .38, .55, 1.0, .003, 8)                                      # the lower horn, an octave down
    h3 = horn(fc, d, .33, .55, 1.4, .004, -9)                                          # a second horn, beating slightly
    x = mix(d, (h1, 1), (h2, .6), (h3, .55)) * arti
    return reverb(x, 2.4, .5, .3, .05)


def rune_cast(v):
    d = 1.9; t = tt(d)
    f = [hz('E5'), hz('D5'), hz('G5')][v]
    out = zeros(d)
    for k, g in [(0, 1), (.034, .8), (.07, .6)]:                                       # chisel ticks, the rune is cut
        place(out, nz(bp(noise(.04), rng.uniform(2800, 4200), 1.6) * decay(.04, .008, .0005)), k, .3 * g)
    place(out, nz(thump(110, 55, .3, .09, .025)), .05, .32)                             # the low thud
    ring = nz(bell(f, 1.45, 1.4)) + .5 * nz(fit(chime(f * 1.5, 1.7, .5), 1.45)) + .3 * nz(fit(glass(f * 2.8, .5), 1.45))
    place(out, fade(nz(ring), .002, .2), .05, 1)
    sh = zeros(d)
    for _ in range(20): place(sh, chime(rng.uniform(3200, 9000), .2, .06), rng.uniform(.04, .6), rng.uniform(.15, .6))
    for m in (4, 6):                                                                   # tremolo partials: the shimmer
        sh += .5 * np.sin(2 * np.pi * f * m * t) * (.5 + .5 * np.sin(2 * np.pi * rng.uniform(8, 12) * t)) * np.exp(-t / .35)
    place(out, nz(sh), .06, .4)
    swell = vfilt(noise(d), np.interp(t, [0, .3, d], [900, 6500, 3000]), 'band', 1.4) * env(d, [(0, 0), (.12, 1), (.5, 0), (d, 0)])
    place(out, nz(swell), 0, .22)
    return reverb(out, 1.3, .3, .85, .02)


def deep_cracks(d, n, t0, t1, acc=.7):
    """Bone and sinew: slower, heavier cracks than a wolf's, each with a low body resonance."""
    out = zeros(d)
    for i in range(n):
        tk = t0 + (t1 - t0) * (i / max(n - 1, 1)) ** acc + rng.uniform(-.03, .03)
        c = crack(.08, rng.uniform(500, 1700), 1.5, rng.uniform(.003, .008))
        c += .7 * nz(reson(c, rng.uniform(220, 600), 6))
        place(out, nz(c), tk, rng.uniform(.5, 1))
        if rng.random() < .35: place(out, nz(c), tk + rng.uniform(.008, .02), .45)
    return out


def sinew(d, n, t0, t1):
    """Leather and tendon stretching: stick-slip noise bursts through a nasal band."""
    out = zeros(d)
    for _ in range(n):
        sd = rng.uniform(.14, .3); tk = rng.uniform(t0, t1)
        x = vfilt(noise(sd), np.interp(tt(sd), [0, sd], [rng.uniform(350, 600), rng.uniform(700, 1300)]), 'band', 1.0)
        x *= (.55 + .45 * np.sin(2 * np.pi * rng.uniform(14, 24) * tt(sd))) * env(sd, [(0, 0), (sd * .3, 1), (sd, 0)])
        place(out, nz(x), tk, rng.uniform(.4, 1))
    return out


def transform_bear(v):
    d = 3.4; t = tt(d)
    cr = deep_cracks(d, 11, .15, 1.95, .65)
    sn = sinew(d, 6, .1, 1.7)
    gr = bear_voice(d, [(0, 150), (.8, 118), (1.8, 84), (2.2, 66), (d, 60)], [(0, 'u'), (.9, 'o'), (1.9, 'aw')], shift=.7, rough=.8, drive=3)
    gr = lp(gr, 4500) * env(d, [(0, 0), (.4, .25), (2.0, .75), (2.25, .1), (2.5, 0), (d, 0)])
    swell = vfilt(brown(d), np.interp(t, [0, 2.2, d], [90, 800, 300]), 'low', block=512) * env(d, [(0, 0), (2.2, 1), (2.45, .3), (d, 0)], 1.6)
    out = zeros(d)
    place(out, nz(bear_voice(.9, [(0, 70), (.2, 105), (.6, 92), (.9, 55)], [(0, 'a'), (.5, 'aw'), (.9, 'o')], shift=.6, drive=4.5)) *
          env(.9, [(0, 0), (.04, 1), (.6, .85), (.9, 0)]), 2.15, 1)
    place(out, nz(thump(100, 34, .9, .22)), 2.2, 1.1)
    x = mix(d, (cr, .75), (sn, .4), (gr, .85), (swell, .55), (out, 1))
    return reverb(x, 1.6, .3, .35)


def axe_swing(v):
    d = .75; t = tt(d)
    c = [.3, .27, .32][v]
    e = gauss(d, c, .075)
    fc = 260 * 2 ** (2.1 * np.exp(-.5 * ((t - c) / .085) ** 2))
    wh = vfilt(pink(d), fc, 'band', 1.4) * e
    mass = lp(brown(d), 240) * gauss(d, c + .02, .1)                                   # the weight of the head
    edge = hp(noise(d), 4800) * gauss(d, c + .03, .028)
    grip = zeros(d); place(grip, nz(bp(noise(.05), 520, 1.5) * decay(.05, .012, .001)), 0, 1)
    x = mix(d, (wh, 1), (mass, .6), (edge, .16), (grip, .22))
    return reverb(x, .5, .12, .4)


def axe_hit(v):
    d = 1.0
    out = zeros(d)
    f = rng.uniform(1750, 2300)
    place(out, crack(.03, 2600, 2.5, .003), 0, .5)                                     # the edge bites
    place(out, nz(hp(noise(.08), 5200) * decay(.08, .012, .0004)), 0, .3)              # steel snick
    place(out, nz(lp(noise(.2), 2600) * decay(.2, .05, .001)), .002, 1)              # flesh
    place(out, nz(reson(noise(.12) * decay(.12, .014, .0003), rng.uniform(430, 620), 14)), 0, 1)   # the wood answers
    place(out, nz(thump(rng.uniform(150, 190), 62, .4, .09, .02)), 0, .4)
    place(out, nz(metal(f, .8, .28, 6)), .004, .27)                                     # bright steel ring
    place(out, nz(chime(f * 1.5, .5, .25)), .004, .12)
    return reverb(shape(out, 1.5), .5, .15, .5)


def shield_wall(v):
    d = 1.3
    out = zeros(d)
    base = [1, .93, 1.07][v]
    slam = modes([(190 * base, 1, .08), (292 * base, .8, .065), (480 * base, .7, .045), (760 * base, .5, .03), (1180 * base, .3, .02)], .7)
    place(out, nz(slam), 0, 1)
    place(out, nz(lp(noise(.05), 1400) * decay(.05, .012, .0004)), 0, .55)             # the wood bursts
    place(out, nz(thump(125, 55, .35, .09, .025)), 0, .35)
    place(out, nz(metal(rng.uniform(850, 1000), .3, .12, 4)), .004, .22)               # iron boss
    tk = .13
    for i in range(6):                                                                 # the rim clatters down
        kf = rng.uniform(280, 820)
        place(out, nz(modes([(kf, 1, .018), (kf * 2.3, .4, .01)], .1)), tk, .55 * .78 ** i)
        place(out, nz(hp(noise(.03), 3000) * decay(.03, .006, .0003)), tk, .15 * .78 ** i)
        tk += rng.uniform(.05, .13)
    return reverb(out, .7, .18, .3)


def thunder_strike(v):
    d = 1.5; t = tt(d)
    out = zeros(d)
    cr = hp(noise(.05), 800) * decay(.05, .006, .0001); cr[0] += 6
    place(out, nz(cr), 0, 1)                                                           # the crack
    for _ in range(36):                                                                # the tearing sky
        place(out, nz(crack(.03, rng.uniform(1500, 7000), 2, rng.uniform(.0008, .004))), rng.uniform(.004, .17) ** 1.15, rng.uniform(.25, .8))
    zap = hp(noise(.3), 5000) * (.5 + .5 * np.sin(2 * np.pi * 110 * tt(.3))) * decay(.3, .07, .001)
    place(out, nz(zap), 0, .5)
    place(out, nz(lp(brown(1.2), 420) * decay(1.2, .26, .004)), .01, .42)               # the boom rolling out
    roll = lp(noise(1.2), 650) * (.5 + .5 * np.abs(drift(1.2, 11))) * decay(1.2, .35, .05)
    place(out, nz(roll), .1, .5)
    place(out, nz(thump(84, 34, .7, .2, .05)), .005, .45)
    f = [hz('A5'), hz('G5'), hz('B5')][v]
    place(out, nz(metal(f * .66, 1.1, .5, 6)), .02, .3)                                # the rune rings
    place(out, nz(chime(f, 1.0, .7)), .02, .26)
    return reverb(shape(out, 1.6), 1.1, .25, .4)


def mead(v):
    d = 2.4; out = zeros(d)
    place(out, nz(modes([(780, 1, .03), (1650, .5, .02), (2900, .3, .015)], .15)), 0, .3)         # horn knocks the table
    place(out, nz(lp(noise(.3), 1100) * env(.3, [(0, 0), (.08, 1), (.3, 0)])), .12, .4)         # the pour and slosh
    for k, tk in enumerate([.38, .64, .92][:2 + v]):                                              # gulps
        place(out, nz(bubble(rng.uniform(140, 250), .035, .5)), tk, .55)
        place(out, nz(bp(noise(.12), 380, 1.2) * decay(.12, .04, .004)), tk, .45)
    ex = lp(_vb(np.interp(tt(.5), [0, .5], [118, 88]), .5, [(0, 'a'), (.5, 'o')], vib=.02, breath=.9, shift=.85, rough=.1), 1800) * env(.5, [(0, 0), (.08, 1), (.5, 0)])
    place(out, nz(ex), 1.1, .6)                                                                   # the satisfied 'ahh'
    ch = chime(hz('G5'), 1.1, .28) + .5 * fit(chime(hz('D6'), 1.0, .18), 1.1)
    place(out, nz(lp(ch, 5500)), 1.14, .6)                                                        # a warm chime
    return reverb(out, .7, .18, .4)


def bear_snuffle(sd, fc):
    s = vfilt(noise(sd), np.interp(tt(sd), [0, sd], [fc, fc * 1.8]), 'band', 1.3) * env(sd, [(0, 0), (sd * .3, 1), (sd, 0)])
    s += .5 * morph(noise(sd), 'o', .7, 1.5) * env(sd, [(0, 0), (sd * .5, 1), (sd, 0)])
    place(s, bubble(rng.uniform(500, 1200), .006, .8), rng.uniform(0, sd * .7), .25)
    return s


def bear_idle(v):
    d = [1.2, 1.5, 1.0][v]; out = zeros(d)
    tk = .05
    for i in range([3, 4, 2][v]):
        sd = rng.uniform(.14, .2)
        place(out, nz(bear_snuffle(sd, 1100)), tk, rng.uniform(.6, 1) * (.75 ** (i % 2)))
        tk += sd + rng.uniform(.08, .18)
    hum = lp(bear_voice(d, [(0, 56), (d * .5, 64), (d, 54)], [(0, 'o'), (d, 'u')], shift=.6, rough=.5, drive=2, breath=.6, pulse=.6), 900)
    hum *= env(d, [(0, 0), (.4, .6), (d - .3, .6), (d, 0)])
    return reverb(lp(mix(d, (out, 1), (hum, .6)), 4500), .5, .12, .3)


def bear_growl(v):
    d = [1.2, 1.5][v]
    g = bear_voice(d, [(0, 52), (d * .35, 68), (d, 47)], [(0, 'u'), (d * .4, 'o'), (d * .75, 'aw'), (d, 'u')], shift=.62, rough=.9, drive=3, pulse=.65)
    g = lp(g, 4200) * env(d, [(0, 0), (.2, 1), (d - .4, .8), (d, 0)])
    return reverb(g, .5, .12, .3)


def bear_hurt(v):
    d = .55
    s = [1, 1.1, .94][v]
    g = bear_voice(d, [(0, 130 * s), (.07, 235 * s), (.2, 200 * s), (d, 100 * s)], [(0, 'a'), (.25, 'aw'), (d, 'o')], shift=.7, rough=.5, drive=3, breath=.7)
    g = lp(g, 5000) * env(d, [(0, 0), (.012, 1), (.2, .7), (d, 0)], 1.3)
    out = zeros(d); place(out, nz(g), 0, 1); place(out, nz(thump(120, 60, .15, .05)), 0, .4)
    return out


def bear_death(v):
    d = [2.3, 2.0][v] + .35; t = tt(d)
    d0 = d - .35
    g = bear_voice(d, [(0, 145), (.3, 160), (1.0, 110), (1.7, 60), (d, 38)], [(0, 'a'), (.7, 'aw'), (1.4, 'o'), (d, 'u')], shift=.64, rough=.9, drive=3.4, breath=.8)
    g = vfilt(g, np.interp(t, [0, d0], [4800, 420]), 'low', block=512) * env(d, [(0, 0), (.05, 1), (d0 * .65, .6), (d0, 0), (d, 0)])
    sigh = vfilt(noise(d), np.interp(t, [0, d0], [900, 350]), 'band', 1.4) * env(d, [(0, 0), (d0 * .6, 0), (d0 * .82, 1), (d0 + .1, 0), (d, 0)])
    out = zeros(d)
    place(out, nz(thump(88, 33, .8, .15, .06)), d0 * .8, .7)                            # the great body settles
    x = mix(d, (g, 1), (sigh, .22), (out, .6))
    return reverb(x, 1.0, .2, .3)


def bear_step(v):
    d = .45
    out = zeros(d)
    f = [1, 1.08, .94, 1.14][v]
    place(out, nz(thump(95 * f, 44, .4, .1, .025)), 0, 1)                              # the weight of the paw
    place(out, nz(lp(noise(.1), 650) * decay(.1, .03, .004)), .002, .55)               # soft pad on the ground
    place(out, nz(hp(noise(.03), 3200) * decay(.03, .005, .0003)), 0, .09)             # claws touch first
    return reverb(out, .35, .1, .2)


def bear_roar_form(v):
    d = 1.6
    s = [.94, 1.04][v]
    r = bear_voice(d, [(0, 54 * s), (.16, 70 * s), (.5, 106 * s), (1.1, 95 * s), (1.5, 66 * s), (d, 48 * s)],
                   [(0, 'o'), (.35, 'a'), (1.0, 'aw'), (1.5, 'o'), (d, 'u')], shift=.66, rough=.9)
    r = lp(r, 5600) * env(d, [(0, 0), (.06, .35), (.3, 1), (1.1, .85), (1.4, .25), (d, 0)])
    out = zeros(d)
    place(out, nz(huff(.3, 580)), 0, .45)
    place(out, nz(thump(100, 40, .5, .18)), .14, .3)
    place(out, nz(r), 0, 1)
    return reverb(out, .9, .22, .28)


# ---- the Bjornheim people: a warm low voice. A rolling nasal hum with short open 'ha' syllables,
# slower and lower than the wolf folk.

def _hum(f0, d, depth=.25, rate=3.6):
    """The closed-mouth 'hmm': a low-passed buzz with a nasal resonance and a slow rolling swell."""
    t = tt(d)
    f = np.broadcast_to(np.asarray(f0, float), (len(t),))
    src = glottal(f * (1 + .01 * np.sin(2 * np.pi * 3.8 * t)), d, 3000, 1.0)
    x = lp(src, 1300) + .7 * reson(src, 270, 6) + .45 * reson(src, 980, 5) + .15 * reson(src, 2300, 5)      # nasal murmur formants
    return nz(x) * (1 + depth * np.sin(2 * np.pi * rate * t))


def _ha(f0, d, vowel='o', rough=.14, breath=.3):
    t = tt(d)
    return _vb(f0, d, vowel, vib=.02, vrate=3.8, jitter=.02, breath=breath, shift=.83, rough=rough, rough_rate=22, sub=.35)


def norse_amb(v):
    d = [1.0, 1.3][v]; t = tt(d)
    f = 66 * np.interp(t, [0, d * .35, d * .62, d], [1.0, 1.1, 1.04, .9]) * (1 + .05 * v * np.sin(np.pi * t / d))
    hm = _hum(f, d, .3, 3.4) * env(d, [(0, 0), (.15, 1), (d * .62, .8), (d * .7, 0), (d, 0)])
    ha = _ha(f * (1.1 if v else .96), d, [(0, 'o'), (d, 'u')]) * env(d, [(0, 0), (d * .6, 0), (d * .68, 1), (d * .85, .6), (d, 0)])
    x = mix(d, (hm, 1), (ha, .9 if v else .55))
    return reverb(lp(x, 3300), .5, .1, .3)


def norse_hurt(v):
    d = .45; t = tt(d)
    x = _ha(np.interp(t, [0, .07, d], [104 + 6 * v, 150 + 8 * v, 80]), d, [(0, 'a'), (d, 'o')], .25, .4)
    x = shape(x, 2) * env(d, [(0, 0), (.015, 1), (.2, .55), (d, 0)])
    return lp(x, 4300)


def norse_death(v):
    d = 1.3; t = tt(d)
    x = _ha(np.interp(t, [0, .5, d], [88, 76, 44]), d, [(0, 'a'), (.6, 'o'), (d, 'u')], .3, .55)
    x = vfilt(x, np.interp(t, [0, d], [3800, 500]), 'low', block=512) * env(d, [(0, 0), (.04, 1), (.8, .5), (d, 0)])
    return reverb(x, .7, .15, .3)


def norse_yes(v):
    d = .55
    a = _hum(66 * (1 + .03 * v), .24, .1, 8) * env(.24, [(0, 0), (.03, 1), (.2, .8), (.24, 0)])
    b = _ha(66 * (1.2 + .03 * v), .26, 'a', .1, .25) * env(.26, [(0, 0), (.02, 1), (.22, 0)])
    out = zeros(d); place(out, nz(a), 0, .8); place(out, nz(b), .22, 1)
    return lp(out, 3900)


def norse_no(v):
    d = .6
    a = _ha(66 * (.96 + .02 * v), .24, 'o', .12, .35) * env(.24, [(0, 0), (.025, 1), (.2, 0), (.24, 0)])
    b = _ha(66 * (.78 + .02 * v), .3, 'u', .15, .45) * env(.3, [(0, 0), (.025, 1), (.26, 0)])
    out = zeros(d); place(out, nz(a), 0, 1); place(out, nz(b), .26, 1)
    return lp(out, 3300)


# ---- Jarl Bjarnulf, Elder of Bjornheim: a bear-jarl bigger than any beast, announced by a war horn.

def lord9_spawn(v):
    d = 3.2; t = tt(d)
    fc = np.interp(t, [0, .85, 1.0, d], [hz('D2'), hz('D2'), hz('A2'), hz('A2')])
    arti = 1 - .3 * gauss(d, .9, .04)
    hn = mix(d, (horn(fc, d, .35, .7, 1.8, .004), 1), (horn(fc * 2, d, .4, .7, 1.2, .004, 7), .5)) * arti
    r = bear_voice(2.2, [(0, 46), (.3, 62), (.9, 96), (1.6, 78), (2.2, 44)], [(0, 'u'), (.4, 'o'), (.9, 'aw'), (1.8, 'o')], shift=.58, rough=.9, drive=4.5, chest=80)
    r = lp(r, 5200) * env(2.2, [(0, 0), (.1, .4), (.4, 1), (1.7, .85), (2.2, 0)])
    out = zeros(d)
    place(out, nz(boom(1.8, 52, 17, .5, 3.5)), 0, 1)
    place(out, nz(hn), 0, .8)
    place(out, nz(r), .72, 1)
    return reverb(out, 2.2, .45, .3, .03)


def lord9_ambient(v):
    d = 1.1
    g = bear_voice(d, [(0, 46), (d * .4, 60), (d, 42)], [(0, 'u'), (d * .45, 'o'), (d, 'u')], shift=.52, rough=.9, drive=3, chest=75, pulse=.65)
    g = lp(g, 2600) * env(d, [(0, 0), (.25, 1), (d - .4, .75), (d, 0)])
    return reverb(g, .4, .12, .3)


def lord9_hurt(v):
    d = .5
    g = bear_voice(d, [(0, 95), (.1, 138), (d, 68)], [(0, 'a'), (.25, 'aw'), (d, 'o')], shift=.55, rough=.7, drive=3.4, breath=.7, chest=80)
    g = lp(g, 4600) * env(d, [(0, 0), (.02, 1), (.3, .65), (d, 0)])
    out = zeros(d); place(out, nz(g), 0, 1); place(out, nz(thump(95, 42, .3, .09)), 0, .6)
    return reverb(out, .4, .12, .3)


def lord9_death(v):
    d = 2.2; D = 2.9; t = tt(d)
    g = bear_voice(d, [(0, 92), (.3, 108), (1.2, 70), (1.9, 42), (d, 34)], [(0, 'a'), (.6, 'aw'), (1.3, 'o'), (d, 'u')], shift=.52, rough=.95, drive=4, breath=.8, chest=75)
    g = vfilt(g, np.interp(t, [0, d], [5000, 380]), 'low', block=512) * env(d, [(0, 0), (.05, 1), (d * .7, .5), (d, 0)])
    mourn = horn(np.interp(t, [0, .6, d], [hz('A2'), hz('A2'), hz('D2')]), d, .5, 1.0, .5, .006) * env(d, [(0, 0), (.5, 0), (1.0, 1), (d, 0)])
    out = zeros(D)
    place(out, nz(boom(1.0, 55, 18, .28, 3)), 1.6, .8)
    x = mix(D, (g, 1), (mourn, .35), (out, .7))
    return reverb(x, 1.7, .33, .3)


def lord9_warning(v):
    d = .95; t = tt(d)
    g = bear_voice(d, [(0, 64), (.5, 118), (.75, 150), (d, 130)], [(0, 'o'), (.5, 'a'), (d, 'aw')], shift=.6, rough=.9, drive=3.6, chest=80)
    g = lp(g, 5000) * env(d, [(0, 0), (.2, .5), (.85, 1), (d - .05, .5), (d, 0)])
    root = hz('D3')
    stab = mix(.55, (horn(root, .55, .03, .25, .5, .004), 1), (horn(root * 1.5, .55, .03, .25, .4, .004), .8))
    riser = vfilt(noise(d), np.interp(t, [0, d], [500, 5500]), 'band', 1.3) * (t / d) ** 2 * env(d, [(0, 1), (d - .05, 1), (d, 0)])
    out = zeros(d)
    place(out, nz(stab), .42, .8)
    x = mix(d, (g, 1), (riser, .22), (out, .75), (lp(brown(d), 110) * (t / d), .35))
    return reverb(x, .6, .2, .35)
# <<< BJORNHEIM END

# ---- The three Elders of Gehena (kinds 10 to 12): Baba Rada's cellar, Mother Naamah's quill and Steinar's gavel.

def _elder(kind):
    """Five voices per Elder from one recipe each, so that the three never share a throat: Rada old, dry and rooted; Naamah high, breathy
    and ringed with glass; Steinar slow, hollow and chained."""
    if kind == 10:
        f_lo, f_hi, vow, rough, shift = 96, 150, ['o', 'u', 'o'], .55, .85
    elif kind == 11:
        f_lo, f_hi, vow, rough, shift = 260, 420, ['e', 'i', 'a'], .05, 1.15
    elif kind == 13:   # Oona: a clear, soft, unhurried voice with a little bell in every tail; she answers
        f_lo, f_hi, vow, rough, shift = 190, 300, ['a', 'e', 'o'], .02, 1.05
    elif kind == 14:   # Dagan: a lean, dry, hungry rasp, low and short of breath
        f_lo, f_hi, vow, rough, shift = 82, 130, ['o', 'a', 'o'], .7, .8
    elif kind == 15:   # Hesper: wide and slow as wood creaking, a voice with a long grain
        f_lo, f_hi, vow, rough, shift = 70, 112, ['u', 'o', 'u'], .45, .72
    elif kind == 16:   # Dorcas: dry and level, a low drawl with the dust still in it
        f_lo, f_hi, vow, rough, shift = 120, 175, ['o', 'a', 'o'], .5, .92
    elif kind == 17:   # Quell: precise and bright, every vowel placed, a faint ring of glass behind it
        f_lo, f_hi, vow, rough, shift = 210, 330, ['i', 'e', 'i'], .08, 1.1
    elif kind == 18:   # Lamb: ordinary, soft and close, a voice that does not carry and is not meant to
        f_lo, f_hi, vow, rough, shift = 150, 210, ['o', 'u', 'o'], .12, 1.0
    else:
        f_lo, f_hi, vow, rough, shift = 58, 92, ['a', 'o', 'u'], .35, .7

    def tail(out, d):
        if kind == 13:
            place(out, nz(chime(hz('A5'), 1.2, .8)), d * .2, .45)
        elif kind == 14:
            place(out, nz(bp(noise(.35), 1800, 3) * env(.35, [(0, 0), (.02, 1), (.35, 0)])), d * .3, .5)   # a jaw clicks
        elif kind == 15:
            place(out, nz(bp(noise(.9), 300, 2) * env(.9, [(0, 0), (.1, 1), (.9, 0)])), d * .25, .7)       # a bough groans
        elif kind == 16:
            place(out, nz(bp(noise(.18), 2600, 3) * env(.18, [(0, 0), (.01, 1), (.18, 0)])), d * .3, .6)   # a lever is worked
        elif kind == 17:
            place(out, nz(chime(hz('C6'), 1.2, .9)), d * .2, .4)
        elif kind == 18:
            place(out, nz(chime(hz('E7'), .6, .6)), d * .35, .35)   # a whistle, one note, very far
        elif kind == 10:
            place(out, nz(bp(noise(.5), 700, 3) * env(.5, [(0, 0), (.03, 1), (.5, 0)])), d * .3, .7)   # a board creaks
        elif kind == 11:
            place(out, nz(chime(hz('E6'), 1.4, .9)), d * .25, .5)
        else:
            place(out, nz(metal(520, .7, .35)), d * .25, .7)
        return out

    def spawn(v):
        d = 3.0
        g = voice(np.interp(tt(2.4), [0, .8, 2.4], [f_lo, f_hi, f_lo * .9]), 2.4, vow[0], rough=rough, shift=shift, breath=.25, sub=.5 if kind == 12 else 0)
        g = lp(g, 4200) * env(2.4, [(0, 0), (.3, 1), (1.7, .8), (2.4, 0)])
        out = zeros(d); place(out, nz(boom(1.6, 50 + kind, 18, .5, 3)), 0, .8); place(out, g, .5, 1)
        return reverb(tail(out, d), 1.8, .4, .3)

    def ambient(v):
        d = 1.2
        g = voice(np.interp(tt(d), [0, d * .5, d], [f_lo, f_lo * 1.1, f_lo * .95]), d, vow[1], rough=rough, shift=shift, breath=.35)
        g = lp(g, 2400) * env(d, [(0, 0), (.3, 1), (d - .4, .7), (d, 0)])
        return reverb(g, .5, .15, .3)

    def hurt(v):
        d = .5
        g = voice(np.interp(tt(d), [0, .12, d], [f_hi * 1.2, f_hi * 1.5, f_lo]), d, 'a', rough=rough + .2, shift=shift, breath=.4)
        g = lp(g, 4600) * env(d, [(0, 0), (.02, 1), (.3, .6), (d, 0)])
        return reverb(g, .4, .12, .3)

    def death(v):
        d = 2.4
        g = voice(np.interp(tt(d), [0, .4, 1.6, d], [f_hi, f_hi * 1.2, f_lo, f_lo * .6]), d, vow[2], rough=rough, shift=shift, breath=.5)
        g = vfilt(g, np.interp(tt(d), [0, d], [4800, 360]), 'low', block=512) * env(d, [(0, 0), (.05, 1), (d * .7, .5), (d, 0)])
        out = zeros(d + .4); place(out, nz(boom(1.2, 48, 16, .3, 3)), 1.4, .8)
        return reverb(tail(mix(d + .4, (g, 1), (out, .7)), d), 1.8, .35, .3)

    def warning(v):
        d = .9; t = tt(d)
        g = voice(np.interp(t, [0, .5, d], [f_lo, f_hi, f_hi * 1.1]), d, 'a', rough=rough, shift=shift, breath=.3)
        g = lp(g, 5000) * env(d, [(0, 0), (.2, .5), (.8, 1), (d, 0)])
        riser = vfilt(noise(d), np.interp(t, [0, d], [500, 5200]), 'band', 1.3) * (t / d) ** 2
        return reverb(mix(d, (g, 1), (riser, .22), (lp(brown(d), 110) * (t / d), .3)), .6, .2, .35)
    return spawn, ambient, hurt, death, warning


_L10, _L11, _L12 = _elder(10), _elder(11), _elder(12)
_L13, _L14, _L15 = _elder(13), _elder(14), _elder(15)
_L16, _L17, _L18 = _elder(16), _elder(17), _elder(18)



# ================================================================ table


# id: (function, variants, kind) ; kind: 'shot' one-shot, 'loop' seamless loop, 'music' stereo stream
SOUNDS = {
    'art.blood_cast': (blood_cast, 3, 'shot'), 'art.blood_impact': (blood_impact, 3, 'shot'),
    'art.bat_swarm': (bat_swarm, 2, 'shot'), 'art.mist': (mist, 2, 'shot'), 'art.howl': (howl, 2, 'shot'),
    'art.roots': (roots, 2, 'shot'), 'art.holy_beam': (holy_beam, 2, 'shot'), 'art.arcane': (arcane, 3, 'shot'),
    'art.shadowstep': (shadowstep, 3, 'shot'), 'art.scythe': (scythe, 4, 'shot'), 'art.gunshot': (gunshot, 4, 'shot'),
    'art.shotgun': (shotgun, 3, 'shot'), 'art.reload': (reload, 3, 'shot'), 'art.trap': (trap, 2, 'shot'),
    'art.bomb': (bomb, 2, 'shot'), 'art.transform_vampire': (transform_vampire, 1, 'shot'),
    'art.transform_wolf': (transform_wolf, 1, 'shot'), 'art.transform_hunter': (transform_hunter, 1, 'shot'),
    'boss.spawn': (boss_spawn, 1, 'shot'), 'boss.telegraph': (boss_telegraph, 1, 'shot'), 'boss.slam': (boss_slam, 3, 'shot'),
    'boss.roar': (boss_roar, 2, 'shot'), 'boss.hurt': (boss_hurt, 3, 'shot'), 'boss.death': (boss_death, 1, 'shot'),
    'boss.seraph_choir': (seraph_choir, 2, 'loop'), 'boss.ward_break': (ward_break, 2, 'shot'), 'boss.drain': (boss_drain, 1, 'loop'),
    'gate.open': (gate_open, 1, 'shot'), 'gate.heartbeat': (gate_heartbeat, 2, 'shot'), 'gate.ambient': (gate_ambient, 1, 'loop'),
    'gate.travel': (gate_travel, 2, 'shot'), 'rite.chant': (rite_chant, 2, 'shot'), 'rite.complete': (rite_complete, 1, 'shot'),
    'alchemy.brew': (alchemy_brew, 2, 'shot'), 'alchemy.bubble': (alchemy_bubble, 4, 'shot'), 'basin.fill': (basin_fill, 2, 'shot'),
    'level.up': (level_up, 1, 'shot'),
    'ambient.gehena': (amb_gehena, 1, 'ambient'), 'ambient.blood_sea': (amb_blood_sea, 1, 'ambient'),
    'ambient.frost': (amb_frost, 1, 'ambient'), 'ambient.ember': (amb_ember, 1, 'ambient'), 'ambient.caverns': (amb_caverns, 1, 'ambient'),
    'music.gehena': (music, 2, 'music'),
    'fiend.growl.ambient': (growl_amb, 2, 'shot'), 'fiend.growl.hurt': (growl_hurt, 3, 'shot'), 'fiend.growl.death': (growl_death, 2, 'shot'),
    'fiend.moan.ambient': (moan_amb, 2, 'shot'), 'fiend.moan.hurt': (moan_hurt, 3, 'shot'), 'fiend.moan.death': (moan_death, 2, 'shot'),
    'fiend.rattle.ambient': (rattle_amb, 3, 'shot'), 'fiend.rattle.hurt': (rattle_hurt, 3, 'shot'), 'fiend.rattle.death': (rattle_death, 2, 'shot'),
    'fiend.hiss.ambient': (hiss_amb, 2, 'shot'), 'fiend.hiss.hurt': (hiss_hurt, 3, 'shot'), 'fiend.hiss.death': (hiss_death, 2, 'shot'),
    'fiend.wail.ambient': (wail_amb, 2, 'shot'), 'fiend.wail.hurt': (wail_hurt, 2, 'shot'), 'fiend.wail.death': (wail_death, 1, 'shot'),
    'fiend.screech.ambient': (screech_amb, 3, 'shot'), 'fiend.screech.hurt': (screech_hurt, 3, 'shot'), 'fiend.screech.death': (screech_death, 2, 'shot'),
    'hall.enter': (hall_enter, 1, 'shot'), 'hall.swear': (hall_swear, 1, 'shot'), 'hall.altar': (hall_altar, 2, 'shot'), 'hall.return': (hall_return, 1, 'shot'),
    'ui.web_take': (ui_take, 2, 'shot'), 'ui.art_equip': (ui_equip, 2, 'shot'), 'ui.refuse': (ui_refuse, 2, 'shot'),
    'npc.vampire.ambient': (npc_amb('vampire'), 2, 'shot'),
    'npc.vampire.hurt': (npc_hurt('vampire'), 2, 'shot'),
    'npc.vampire.death': (npc_death('vampire'), 1, 'shot'),
    'npc.vampire.yes': (npc_yes('vampire'), 2, 'shot'),
    'npc.vampire.no': (npc_no('vampire'), 2, 'shot'),
    'guard.vampire.ambient': (guard_amb('vampire'), 2, 'shot'),
    'guard.vampire.hurt': (guard_hurt('vampire'), 3, 'shot'),
    'guard.vampire.death': (guard_death('vampire'), 2, 'shot'),
    'npc.wolf.ambient': (npc_amb('wolf'), 2, 'shot'),
    'npc.wolf.hurt': (npc_hurt('wolf'), 2, 'shot'),
    'npc.wolf.death': (npc_death('wolf'), 1, 'shot'),
    'npc.wolf.yes': (npc_yes('wolf'), 2, 'shot'),
    'npc.wolf.no': (npc_no('wolf'), 2, 'shot'),
    'guard.wolf.ambient': (guard_amb('wolf'), 2, 'shot'),
    'guard.wolf.hurt': (guard_hurt('wolf'), 3, 'shot'),
    'guard.wolf.death': (guard_death('wolf'), 2, 'shot'),
    'npc.hunter.ambient': (npc_amb('hunter'), 2, 'shot'),
    'npc.hunter.hurt': (npc_hurt('hunter'), 2, 'shot'),
    'npc.hunter.death': (npc_death('hunter'), 1, 'shot'),
    'npc.hunter.yes': (npc_yes('hunter'), 2, 'shot'),
    'npc.hunter.no': (npc_no('hunter'), 2, 'shot'),
    'guard.hunter.ambient': (guard_amb('hunter'), 2, 'shot'),
    'guard.hunter.hurt': (guard_hurt('hunter'), 3, 'shot'),
    'guard.hunter.death': (guard_death('hunter'), 2, 'shot'),
    # Bjornheim Hold (the fifth werewolf bloodline): bears, axes, horns, runes and the Norse folk
    'art.bear_roar': (bear_roar_art, 3, 'shot'), 'art.war_horn': (war_horn, 3, 'shot'), 'art.rune_cast': (rune_cast, 3, 'shot'),
    'art.transform_bear': (transform_bear, 1, 'shot'), 'art.axe_swing': (axe_swing, 3, 'shot'), 'art.axe_hit': (axe_hit, 3, 'shot'),
    'art.shield_wall': (shield_wall, 3, 'shot'), 'art.thunder_strike': (thunder_strike, 3, 'shot'), 'art.mead': (mead, 3, 'shot'),
    'form.bear.idle': (bear_idle, 3, 'shot'), 'form.bear.growl': (bear_growl, 2, 'shot'), 'form.bear.hurt': (bear_hurt, 3, 'shot'),
    'form.bear.death': (bear_death, 2, 'shot'), 'form.bear.step': (bear_step, 4, 'shot'), 'form.bear.roar': (bear_roar_form, 2, 'shot'),
    'npc.norse.ambient': (norse_amb, 2, 'shot'),
    'npc.norse.hurt': (norse_hurt, 2, 'shot'),
    'npc.norse.death': (norse_death, 1, 'shot'),
    'npc.norse.yes': (norse_yes, 2, 'shot'),
    'npc.norse.no': (norse_no, 2, 'shot'),
    'lord.9.spawn': (lord9_spawn, 1, 'shot'), 'lord.9.ambient': (lord9_ambient, 1, 'shot'), 'lord.9.hurt': (lord9_hurt, 1, 'shot'),
    'lord.9.death': (lord9_death, 1, 'shot'), 'lord.9.warning': (lord9_warning, 1, 'shot'),
}
for _k, _fns in ((10, _L10), (11, _L11), (12, _L12), (13, _L13), (14, _L14), (15, _L15), (16, _L16), (17, _L17), (18, _L18)):
    for _n, _f in zip(('spawn', 'ambient', 'hurt', 'death', 'warning'), _fns):
        SOUNDS['lord.%d.%s' % (_k, _n)] = (_f, 1, 'shot')

SUBTITLES = {
    'art.blood_cast': 'Blood magic surges', 'art.blood_impact': 'Blood splatters', 'art.bat_swarm': 'Bats swarm',
    'art.mist': 'Mist hisses', 'art.howl': 'Wolf howls', 'art.roots': 'Roots erupt', 'art.holy_beam': 'Holy light sears',
    'art.arcane': 'Arcane chimes ring', 'art.shadowstep': 'Shadow steps', 'art.scythe': 'Scythe swings',
    'art.gunshot': 'Pistol fires', 'art.shotgun': 'Blunderbuss fires', 'art.reload': 'Gun reloads', 'art.trap': 'Trap snaps shut',
    'art.bomb': 'Bomb explodes', 'art.transform_vampire': 'Vampire transforms', 'art.transform_wolf': 'Werewolf transforms',
    'art.transform_hunter': 'Hunter steels themself',
    'boss.spawn': 'Sovereign awakens', 'boss.telegraph': 'Sovereign gathers power', 'boss.slam': 'Sovereign slams',
    'boss.roar': 'Sovereign roars', 'boss.hurt': 'Sovereign hurts', 'boss.death': 'Sovereign falls',
    'boss.seraph_choir': 'Seraph choir sings', 'boss.ward_break': 'Ward shatters', 'boss.drain': 'Life drains',
    'gate.open': 'Gate tears open', 'gate.heartbeat': 'Gate throbs', 'gate.ambient': 'Gate hums', 'gate.travel': 'Gate swallows',
    'rite.chant': 'Monks chant', 'rite.complete': 'Rite completes', 'alchemy.brew': 'Potion brews', 'alchemy.bubble': 'Potion bubbles',
    'basin.fill': 'Basin fills', 'level.up': 'Renown rises',
    'ambient.gehena': 'Gehena groans', 'ambient.blood_sea': 'Blood sea churns', 'ambient.frost': 'Icy wind howls',
    'ambient.ember': 'Embers crackle', 'ambient.caverns': 'Water drips', 'music.gehena': 'Music plays',
    'fiend.growl.ambient': 'Beast growls', 'fiend.growl.hurt': 'Beast snarls', 'fiend.growl.death': 'Beast dies',
    'fiend.moan.ambient': 'Corpse moans', 'fiend.moan.hurt': 'Corpse groans', 'fiend.moan.death': 'Corpse collapses',
    'fiend.rattle.ambient': 'Bones rattle', 'fiend.rattle.hurt': 'Bones crack', 'fiend.rattle.death': 'Skeleton collapses',
    'fiend.hiss.ambient': 'Vampire hisses', 'fiend.hiss.hurt': 'Vampire shrieks', 'fiend.hiss.death': 'Vampire dies',
    'fiend.wail.ambient': 'Spirit wails', 'fiend.wail.hurt': 'Spirit cries', 'fiend.wail.death': 'Spirit fades',
    'fiend.screech.ambient': 'Bat screeches', 'fiend.screech.hurt': 'Bat shrieks', 'fiend.screech.death': 'Bat dies',
    'hall.enter': 'Hall of Oaths opens', 'hall.swear': 'Oath is sworn', 'hall.altar': 'Altar hums', 'hall.return': 'Stone carries you back',
    'ui.web_take': 'Node taken', 'ui.art_equip': 'Art equipped', 'ui.refuse': 'Refused',
    'npc.vampire.ambient': 'Vampire murmurs',
    'npc.vampire.hurt': 'Vampire grunts',
    'npc.vampire.death': 'Vampire falls',
    'npc.vampire.yes': 'Vampire agrees',
    'npc.vampire.no': 'Vampire refuses',
    'guard.vampire.ambient': 'Vampire guard barks',
    'guard.vampire.hurt': 'Vampire guard shouts',
    'guard.vampire.death': 'Vampire guard falls',
    'npc.wolf.ambient': 'Werewolf murmurs',
    'npc.wolf.hurt': 'Werewolf grunts',
    'npc.wolf.death': 'Werewolf falls',
    'npc.wolf.yes': 'Werewolf agrees',
    'npc.wolf.no': 'Werewolf refuses',
    'guard.wolf.ambient': 'Werewolf guard barks',
    'guard.wolf.hurt': 'Werewolf guard shouts',
    'guard.wolf.death': 'Werewolf guard falls',
    'npc.hunter.ambient': 'Hunter murmurs',
    'npc.hunter.hurt': 'Hunter grunts',
    'npc.hunter.death': 'Hunter falls',
    'npc.hunter.yes': 'Hunter agrees',
    'npc.hunter.no': 'Hunter refuses',
    'guard.hunter.ambient': 'Hunter guard barks',
    'guard.hunter.hurt': 'Hunter guard shouts',
    'guard.hunter.death': 'Hunter guard falls',
    # Bjornheim Hold
    'art.bear_roar': 'Bear roars', 'art.war_horn': 'War horn sounds', 'art.rune_cast': 'Rune rings', 'art.transform_bear': 'Warrior becomes a bear',
    'art.axe_swing': 'Axe swings', 'art.axe_hit': 'Axe strikes', 'art.shield_wall': 'Shield wall slams', 'art.thunder_strike': 'Thunder cracks',
    'art.mead': 'Mead is drunk',
    'form.bear.idle': 'Bear snuffles', 'form.bear.growl': 'Bear growls', 'form.bear.hurt': 'Bear roars in pain', 'form.bear.death': 'Bear dies',
    'form.bear.step': 'Bear steps', 'form.bear.roar': 'Bear roars',
    'npc.norse.ambient': 'Northman murmurs', 'npc.norse.hurt': 'Northman grunts', 'npc.norse.death': 'Northman falls',
    'npc.norse.yes': 'Northman agrees', 'npc.norse.no': 'Northman refuses',
    'lord.9.spawn': 'Jarl Bjarnulf, Elder of Bjornheim awakens', 'lord.9.ambient': 'Jarl Bjarnulf, Elder of Bjornheim calls',
    'lord.9.hurt': 'Jarl Bjarnulf, Elder of Bjornheim recoils', 'lord.9.death': 'Jarl Bjarnulf, Elder of Bjornheim falls',
    'lord.9.warning': 'Jarl Bjarnulf, Elder of Bjornheim prepares an attack',
}
for _k, _who in ((10, 'Baba Rada'), (11, 'Mother Naamah'), (12, 'Steinar Unpaid'), (13, 'Oona Who Answers'), (14, 'Dagan the Lean'), (15, 'Hesper Rootbound'), (16, 'Marshal Dorcas Reed'), (17, 'Magister Quell'), (18, 'Mister Lamb')):
    for _n, _t in (('spawn', 'wakes'), ('ambient', 'mutters'), ('hurt', 'recoils'), ('death', 'falls'), ('warning', 'prepares an attack')):
        SUBTITLES['lord.%d.%s' % (_k, _n)] = '%s %s' % (_who, _t)
# Per-event loudness ceilings (dB RMS) for events that must sit at the level of their nearest neighbours:
# master() normalises every shot to -3 dB peak, which would make steady voices louder than peaky ones.
LEVEL = {
    'form.bear.idle': -20, 'form.bear.growl': -18, 'form.bear.hurt': -16, 'form.bear.death': -17, 'form.bear.step': -18,
    'npc.norse.ambient': -18, 'npc.norse.hurt': -17, 'npc.norse.yes': -17, 'npc.norse.no': -18.5, 'npc.norse.death': -20,
    'lord.9.ambient': -18, 'lord.9.hurt': -16,
}
NO_SUBTITLE = {'music', 'ambient', 'ui'}  # looping beds would pin a subtitle on screen forever

# ---------------------------------------------------------------- mastering and output


def master(x, kind):
    if kind in ('loop', 'ambient'):  # filter circularly so the loop seam stays continuous
        x = signal.sosfilt(_sos('high', 22, 2), np.concatenate([x, x]), axis=0)[len(x):]
    else:
        x = signal.sosfilt(_sos('high', 22, 2), x, axis=0)
    if kind == 'shot':
        a = np.max(np.abs(x)); thr = a * 10 ** (-52 / 20)
        idx = np.nonzero(np.abs(x) > thr)[0]
        x = x[:idx[-1] + 1] if len(idx) else x
        x = fade(x, .003, min(.08, len(x) / SR * .1))
    peak = {'shot': -3, 'loop': -4, 'ambient': -6, 'music': -3}[kind]
    rms_cap = {'shot': -13, 'loop': -16, 'ambient': -20, 'music': -19}[kind]
    x = x * (10 ** (peak / 20) / np.max(np.abs(x)))
    rms = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
    if rms > rms_cap: x *= 10 ** ((rms_cap - rms) / 20)
    return x.astype(np.float32)


def java_ids():
    src = (ROOT / 'src/main/java/br/noctis/Sounds.java').read_text(encoding='utf8')
    block = re.search(r'IDS\s*=\s*\{(.*?)\};', src, re.S)[1]
    return re.findall(r'"([a-z0-9_.]+)"', block)


def encode(wav, ogg, stereo, q):
    ogg.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(wav), '-map_metadata', '-1', '-ac', '2' if stereo else '1',
                    '-ar', str(SR), '-c:a', 'libvorbis', '-q:a', str(q), '-fflags', '+bitexact', '-flags:a', '+bitexact', str(ogg)], check=True)  # bitexact: no random Ogg serial, so reruns are byte-identical


def update_lang(ids):
    for name in ('en_us.json', 'pt_br.json'):
        p = ASSETS / 'lang' / name
        raw = p.read_text(encoding='utf8')
        data = json.loads(raw)
        added = 0
        for i in ids:
            if i not in SUBTITLES: continue  # new events: tools/sound_lang.py writes their keys in all eight languages
            k = 'subtitles.noctis.' + i
            if k not in data: data[k] = SUBTITLES[i]; added += 1
        if added:
            text = json.dumps(data, indent=2, ensure_ascii=False)
            if '\r\n' in raw: text = text.replace('\n', '\r\n')
            if raw.endswith('\n'): text += '\r\n' if raw.endswith('\r\n') else '\n'
            p.write_bytes(text.encode('utf8'))
        print(f'{name}: +{added} subtitle keys')


def sheet(entries, png):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    cols = 6; rows = -(-len(entries) // cols)
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 3.6, rows * 2.0), facecolor='#0d0a10')
    for ax in axes.flat: ax.set_axis_off()
    for ax, (sid, files) in zip(axes.flat, entries):
        x, sr = sf.read(files[0], dtype='float32')
        if x.ndim == 2: x = x.mean(1)
        dur = len(x) / sr
        f, tm, S = signal.spectrogram(x, sr, nperseg=1024, noverlap=768)
        S = 10 * np.log10(S + 1e-11)
        keep = f <= 12000
        ax.imshow(S[keep], origin='lower', aspect='auto', extent=[0, dur, 0, 12], cmap='magma', vmin=S.max() - 80, vmax=S.max())
        hop = max(1, len(x) // 400)
        envl = np.abs(x[:len(x) // hop * hop]).reshape(-1, hop).max(1)
        ax.plot(np.linspace(0, dur, len(envl)), 6 + 5.8 * envl, color='#9ff', lw=.6)
        ax.plot(np.linspace(0, dur, len(envl)), 6 - 5.8 * envl, color='#9ff', lw=.6)
        ax.set_xlim(0, dur); ax.set_ylim(0, 12)
        ax.set_title(f'{sid}  {dur:.1f}s  x{len(files)}', color='#e8dccb', fontsize=8)
    fig.suptitle('Noctis 0.3 sound design: spectrogram 0-12 kHz with peak envelope (first variant of each event)',
                 color='#e8dccb', fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, .98))
    Path(png).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(png, dpi=90, facecolor=fig.get_facecolor())
    plt.close(fig)


# ---------------------------------------------------------------- extension modules and the render pipeline
# The legacy table above is joined by the snd_* modules (snd_voices, snd_spells, snd_world, snd_music): each exposes
# register(add) and may override a legacy id. Renders run in a process pool and are cached by content hash.
import hashlib, importlib, os

EXT_MODULES = ['snd_voices', 'snd_spells', 'snd_world', 'snd_music']
EXT = {}
FROZEN = ('ambient.', 'region.')  # loops the owner likes: rendered only when their file is missing (or with --force)


def add(eid, fn, n=1, kind='shot', sub=None, cls=None, style='path', sub_key=None):
    """Register a sound event. style 'path' writes sounds/<id with / for .>_<n>.ogg; sub is the English subtitle,
    sub_key lets several ids share one subtitle key (subtitles.noctis.<sub_key>)."""
    if cls is None and kind == 'shot': cls = klass(eid)
    EXT[eid] = dict(fn=fn, n=n, kind=kind, cls=cls, style=style, sub=sub, sub_key=sub_key)


def klass(eid):
    p = eid.split('.'); last = p[-1]
    if p[0] in ('ambient', 'region', 'music') or eid in ('gate.ambient', 'boss.seraph_choir', 'boss.drain'): return 'loop'
    if p[0] == 'ui': return 'ui'
    return {'hurt': 'hurt', 'death': 'death', 'ambient': 'idle', 'spawn': 'roar', 'warning': 'warning', 'yes': 'reply', 'no': 'reply', 'step': 'step'}.get(
        last, 'transform' if (p[0] == 'change' or eid.startswith('art.transform')) else 'cast' if p[0] in ('skill', 'innate', 'signature', 'art') else 'misc')


def build_table():
    table = {}
    for sid, (fn, n, kind) in SOUNDS.items():
        table[sid] = dict(fn=fn, n=n, kind=kind, cls=klass(sid) if kind == 'shot' else None, style='legacy', sub=SUBTITLES.get(sid), sub_key=None)
    EXT.clear()
    for m in EXT_MODULES:
        try: mod = importlib.import_module(m)
        except ModuleNotFoundError as e:
            if e.name == m: continue
            raise
        mod.register(add)
    table.update(EXT)
    return table


def rel_of(sid, v, ent):
    cat, name = sid.split('.', 1)
    return f'{cat}/{name}_{v + 1}' if ent['style'] == 'legacy' else f'{sid.replace(".", "/")}_{v + 1}'


def _hash_src(path, a=None, b=None):
    t = Path(path).read_text(encoding='utf8')
    if a: t = t[t.index(a):] if a in t else t
    if b and b in t: t = t[:t.index(b)]
    return hashlib.sha1(t.encode('utf8')).hexdigest()


def code_hash(fn_module):
    here = Path(__file__).parent
    prim = _hash_src(here / 'sounds.py', None, '# ================================================================ arts and weapons') + _hash_src(here / 'snd_core.py') \
        if (here / 'snd_core.py').exists() else _hash_src(here / 'sounds.py', None, '# ================================================================ arts and weapons')
    if fn_module in ('sounds', '__main__', '__mp_main__'):
        mod = _hash_src(here / 'sounds.py', '# ================================================================ arts and weapons', '# ================================================================ table')
    else:
        mod = _hash_src(here / (fn_module + '.py'))
        dep = {'snd_voices': ['snd_creatures'], 'snd_spells': ['snd_creatures'], 'snd_world': ['snd_instruments', 'snd_creatures'], 'snd_music': ['snd_instruments']}.get(fn_module, [])
        for d in dep:
            if (here / (d + '.py')).exists(): mod += _hash_src(here / (d + '.py'))
    return hashlib.sha1((prim + mod).encode()).hexdigest()


_TABLE = None


def table():
    global _TABLE
    if _TABLE is None: _TABLE = build_table()
    return _TABLE


def finish(x, ent, sid):
    x = np.nan_to_num(np.asarray(x, dtype=np.float64))
    assert np.max(np.abs(x)) > 1e-6, ('silent render', sid)
    if ent['style'] == 'legacy' and ent['fn'].__module__ == 'sounds' and ent['kind'] == 'shot' and ent['cls'] not in ('cast', 'transform', 'hurt', 'death', 'idle', 'roar', 'warning', 'reply', 'step'):
        return master(x, 'shot')  # untouched legacy events keep their original mastering
    if ent['kind'] == 'shot' and ent['cls'] and ent['cls'] != 'loop':
        import snd_core as C
        x = signal.sosfilt(_sos('high', 22, 2), x, axis=0)
        thr, tf = {'hurt': (-34, .07), 'death': (-38, .16), 'idle': (-40, .12), 'cast': (-35, .18), 'reply': (-38, .06), 'step': (-38, .05), 'ui': (-44, .06)}.get(ent['cls'], (-52, .09))
        a = np.max(np.abs(x)); idx = np.nonzero(np.abs(x) > a * 10 ** (thr / 20))[0]
        x = x[:idx[-1] + 1] if len(idx) else x
        x = fade(x, .0025, min(tf, len(x) / SR * .2))
        x = C.level(x, ent['cls'])
        x = fade(x, .004, .004)  # after levelling: the limiter and the DC removal must not leave a step at either edge
        return x.astype(np.float32)
    if ent['kind'] == 'music':
        x = x * min(1.0, 10 ** (-1.0 / 20) / (np.max(np.abs(x)) + 1e-12))  # the music module has already set loudness; just hold the true-peak margin
        return x.astype(np.float32)
    return master(x, ent['kind'])


def render_task(args):
    sid, v, force, key_cache, out_dir, tmp = args
    ent = table()[sid]
    rel = rel_of(sid, v, ent)
    ogg = Path(out_dir) / (rel + '.ogg')
    key = hashlib.sha1(f"{code_hash(getattr(ent['fn'], '__module__', 'sounds'))}|{sid}|{v}|{ent['kind']}|{ent['cls']}|{ent['n']}".encode()).hexdigest()[:16]
    if not force and ogg.exists() and key_cache.get(rel) == key:
        return rel, key, None, False
    global rng
    rng = np.random.default_rng(zlib.crc32(rel.encode()))
    x = finish(ent['fn'](v), ent, sid)
    if sid in LEVEL and ent['style'] == 'legacy':
        r0 = 20 * np.log10(np.sqrt(np.mean(x ** 2)))
        if r0 > LEVEL[sid]: x = (x * 10 ** ((LEVEL[sid] - r0) / 20)).astype(np.float32)
    wav = Path(tmp) / (rel.replace('/', '_') + '.wav')
    sf.write(wav, x, SR, subtype='FLOAT')
    q = 3 if ent['kind'] == 'music' else 4
    encode(wav, ogg, x.ndim == 2, 2.5 if ent['kind'] == 'music' else q)
    rms = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
    line = f'{rel:44s} {len(x) / SR:6.2f}s  peak {20 * np.log10(np.abs(x).max()):5.1f} dB  rms {rms:5.1f} dB  {ogg.stat().st_size / 1024:7.1f} KB'
    return rel, key, (line, str(wav)), True


def main():
    global rng
    ap = argparse.ArgumentParser()
    ap.add_argument('--review'); ap.add_argument('--sheet'); ap.add_argument('--only')
    ap.add_argument('--force', action='store_true', help='ignore the cache (and re-render the frozen loops)')
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 4) - 2))
    ap.add_argument('--prefix', help='render only ids starting with this')
    a = ap.parse_args()
    tbl = table()
    ids = list(tbl)
    jids = set(java_ids())
    sset = ROOT / 'src/main/java/br/noctis/SoundSet.java'
    if sset.exists(): jids |= set(re.findall(r'"([a-z0-9_.]+)"', sset.read_text(encoding='utf8')))
    if not (a.only or a.prefix):  # region.* loops are frozen files from the old oath_audio.py and live only in sounds.json
        import music_organ  # the Hall's organ music has its own synthesizer and writes its own entries
        lost = sorted(i for i in jids - set(ids) - set(music_organ.IDS) if not i.startswith('region.'))
        assert not lost, ('ids the Java code registers but no generator makes', lost)
    pending = [i for i in ids if i not in jids]
    assert shutil.which('ffmpeg'), 'ffmpeg not on PATH'
    only = set(a.only.split(',')) if a.only else None
    out_dir = ASSETS / 'sounds'
    review = Path(a.review) if a.review else None
    if review: review.mkdir(parents=True, exist_ok=True)
    cache_p = ROOT / 'build' / 'sound_cache.json'
    cache = json.loads(cache_p.read_text()) if cache_p.exists() else {}
    tasks = []
    for sid in ids:
        ent = tbl[sid]
        if only and sid not in only: continue
        if a.prefix and not sid.startswith(a.prefix): continue
        for v in range(ent['n']):
            rel = rel_of(sid, v, ent)
            frozen = sid.startswith(FROZEN) and (out_dir / (rel + '.ogg')).exists() and not a.force
            if frozen: continue
            tasks.append((sid, v))
    stats = []; fresh = 0
    import multiprocessing as mp
    with tempfile.TemporaryDirectory() as tmp:
        jobs = [(s, v, a.force, cache, str(out_dir), tmp) for s, v in tasks]
        if a.jobs > 1 and len(jobs) > 3:
            with mp.Pool(a.jobs) as pool:
                results = pool.imap_unordered(render_task, jobs, chunksize=2)
                for rel, key, st, did in results:
                    cache[rel] = key
                    if st:
                        stats.append(st[0]); fresh += 1
                        if review: shutil.copy(st[1], review / Path(st[1]).name)
        else:
            for j in jobs:
                rel, key, st, did = render_task(j)
                cache[rel] = key
                if st:
                    stats.append(st[0]); fresh += 1
                    if review: shutil.copy(st[1], review / Path(st[1]).name)
    for s in sorted(stats): print(s)
    cache_p.parent.mkdir(exist_ok=True); cache_p.write_text(json.dumps(cache, indent=0))
    print(f'rendered {fresh} of {sum(tbl[s]["n"] for s in ids)} files ({len(tasks) - fresh} cached)')
    # ---- sounds.json: merge, never replace (tools/oath_audio.py's region.* loops live there too)
    out = {}
    for sid in ids:
        ent = tbl[sid]; cat = sid.split('.')[0]
        refs = [rel_of(sid, v, ent) for v in range(ent['n'])]
        e = {}
        if cat not in NO_SUBTITLE and ent['sub'] is not False: e['subtitle'] = 'subtitles.noctis.' + (ent['sub_key'] or sid)
        stream = ent['kind'] in ('music', 'ambient')
        e['sounds'] = [{'name': 'noctis:' + r, 'stream': True} if stream else 'noctis:' + r for r in refs]
        out[sid] = e
    sj = ASSETS / 'sounds.json'
    merged = json.loads(sj.read_text(encoding='utf8')) if sj.is_file() else {}
    merged.update(out)
    if not only and not a.prefix:
        sj.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
        update_lang(ids)
    # ---- verification
    total = 0; used = set()
    for sid in ids:
        ent = tbl[sid]
        for s in out[sid]['sounds']:
            p = out_dir / ((s['name'] if isinstance(s, dict) else s).split(':')[1] + '.ogg'); used.add(p.resolve())
            if (only and sid not in only) or (a.prefix and not sid.startswith(a.prefix)): continue
            assert p.is_file(), p
            info = sf.info(p)
            assert info.format == 'OGG' and info.subtype == 'VORBIS', (p, info.format, info.subtype)
            assert info.channels == (2 if ent['kind'] == 'music' else 1), (p, info.channels)
            assert .1 < info.duration < (240 if ent['kind'] == 'music' else 40), (p, info.duration)
    for e in merged.values():  # region.* and anything else the table does not own
        for s in e['sounds']:
            p = out_dir / ((s['name'] if isinstance(s, dict) else s).split(':')[1] + '.ogg')
            used.add(p.resolve())
    if not only and not a.prefix:
        stale = [p for p in out_dir.rglob('*.ogg') if p.resolve() not in used]
        for p in stale: p.unlink()
        for d in sorted({p.parent for p in stale}, key=lambda q: -len(str(q))):
            try: d.rmdir()
            except OSError: pass
        print(f'removed {len(stale)} stale files')
    total = sum(p.stat().st_size for p in out_dir.rglob('*.ogg'))
    print(f'{len(ids)} sound events ({len(pending)} not yet registered in Java: see docs/SOUND_HOOKS.md), {len(used)} files, {total / 1e6:.2f} MB')
    assert total < 60e6
    if review and stats: (review / 'stats.txt').write_text('\n'.join(sorted(stats)) + '\n')
    if a.sheet:
        sel = [sid for sid in ids if (not only or sid in only) and (not a.prefix or sid.startswith(a.prefix))]
        sheet([(sid, [out_dir / ((s['name'] if isinstance(s, dict) else s).split(':')[1] + '.ogg') for s in out[sid]['sounds']]) for sid in sel], a.sheet)
        print('sheet ->', a.sheet)


if __name__ == '__main__':
    main()
