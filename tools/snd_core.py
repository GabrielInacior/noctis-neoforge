"""Shared building blocks for the Noctis sound generators (snd_creatures, snd_spells, snd_world, snd_music).

Everything here sits on top of the primitives in tools/sounds.py (filters, glottal source, formant
filters, modal bells, impulse responses). The random generator of the sound being rendered is always
read through R(): sounds.py reseeds it from the file name before each render, which is what keeps
every file deterministic and every variant different.
"""
import sys, zlib
import numpy as np
from scipy import signal

import sounds as S
from sounds import (SR, n_, tt, zeros, noise, pink, brown, lp, hp, bp, reson, vfilt, env, decay, gauss, drift, place, fit, shape,
                    fade, semis, hz, phase, sine, glottal, VOWELS, formant, morph, voice, bell, chime, metal, thump, bubble,
                    crack, glass, organ, fm, impulse, loopify, flanger, mix, modes, nz, _sos)


def R():
    """The random generator of the sound being rendered (never cache it)."""
    return S.rng


def seed_of(key):
    return np.random.default_rng(zlib.crc32(key.encode()))


def db(x): return 10 ** (x / 20)


def rms_db(x): return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-12)


def active_rms_db(x, floor=.03):
    pk = np.max(np.abs(x)) + 1e-12
    k = max(1, int(SR * .005))
    sm = np.convolve(np.abs(x), np.ones(k) / k, 'same')
    act = sm > pk * floor
    if act.sum() < 10: act[:] = True
    return 20 * np.log10(np.sqrt(np.mean(x[act] ** 2)) + 1e-12)


# ------------------------------------------------------------------ spaces

_IR = {}
SPACES = {  # name: (t60, brightness, predelay, seed)
    'booth': (.18, .35, .004, 1), 'room': (.45, .4, .008, 2), 'crypt': (1.1, .3, .015, 3), 'hall': (2.4, .45, .03, 4),
    'cave': (3.2, .3, .02, 5), 'void': (4.5, .55, .05, 6), 'glass': (1.6, .85, .01, 7), 'open': (.7, .25, .02, 8),
}


def ir(name):
    if name not in _IR:
        t60, br, pre, sd = SPACES[name]
        _IR[name] = impulse(t60, br, pre, seed=1000 + sd)
    return _IR[name]


def verb(x, name='room', wet=.2, hpf=120):
    """Convolution reverb from a synthetic impulse response; the wet part is high-passed so that rumble does not smear."""
    if wet <= 0: return x
    y = signal.fftconvolve(x, ir(name))
    y = hp(y, hpf, 1) if hpf else y
    x = np.pad(x, (0, len(y) - len(x)))
    return x + wet * y * (np.std(x) + 1e-12) / (np.std(y) + 1e-12)


def verb_st(L, Rr, name='hall', wet=.3):
    """Stereo convolution reverb with two decorrelated impulse responses."""
    t60, br, pre, sd = SPACES[name]
    out = []
    for ch, s in ((L, 11), (Rr, 12)):
        r = impulse(t60, br, pre, seed=2000 + sd * 7 + s)
        y = signal.fftconvolve(ch, r)[:len(ch)]
        out.append(ch + wet * y * (np.std(ch) + 1e-12) / (np.std(y) + 1e-12))
    return out[0], out[1]


# ------------------------------------------------------------------ voices beyond voice()

def pulse_times(rate, d, jitter):
    n = n_(d); rate = np.broadcast_to(np.asarray(rate, float), (n,))
    t = 0.0; idx = []
    g = R()
    while True:
        i = int(t * SR)
        if i >= n: break
        idx.append(i)
        t += 1.0 / max(rate[i], 4.0) * max(.3, 1 + jitter * g.standard_normal())
    return np.array(idx, int)


def pulses(rate, d, jitter=.08, shimmer=.25):
    x = zeros(d)
    idx = pulse_times(rate, d, jitter)
    x[idx] = np.maximum(.15, 1 + shimmer * R().standard_normal(len(idx)))
    return x


def pulse_voice(rate, d, keys, tract=1.0, bws=1.0, jitter=.08, shimmer=.25, glottal_lp=2200, fry=0):
    """A low-rate pulse train through the vocal tract (tract scales the formants: below 1 is a bigger body): the sound of a real growl, fry or croak, where
    every glottal pulse is heard and rings the formants. fry adds a second, weaker pulse between pulses."""
    p = pulses(rate, d, jitter, shimmer)
    if fry:
        p = p + fry * np.roll(p, int(SR * .5 / max(np.mean(rate), 5)))
    p = lp(p, glottal_lp, 2)
    p = np.concatenate([[0], np.diff(p)])
    p = p / (np.max(np.abs(p)) + 1e-9)
    return morph(p, keys, tract, bws)


def aspirate(d, keys, tract=1.0, bws=1.4, lo=0):
    """Breath turbulence through the formants."""
    x = noise(d)
    if lo: x = hp(x, lo)
    return morph(x, keys, tract, bws)


def sweep_env(d, pts, power=1.0):
    return env(d, pts, power)


def am_noise(d, rate, depth=.7, fc=None, bw=1.2):
    """Noise amplitude-modulated at a rate: rasp, purr, flutter."""
    t = tt(d)
    x = noise(d) if fc is None else bp(noise(d), fc, bw)
    return x * (1 - depth + depth * (.5 + .5 * np.sin(2 * np.pi * rate * t + R().uniform(0, 6.3))))


def glide(d, pts):
    """A pitch contour from (time, Hz) keys with smooth (monotone cubic) interpolation."""
    t = tt(d)
    xs = [p[0] for p in pts]; ys = [np.log(p[1]) for p in pts]
    f = signal.savgol_filter(np.interp(t, xs, ys), max(5, int(SR * .02) | 1), 2) if len(t) > 1000 else np.interp(t, xs, ys)
    return np.exp(f)


def wob(d, rate, depth, seed_phase=None):
    t = tt(d)
    return 1 + depth * np.sin(2 * np.pi * rate * t + (R().uniform(0, 6.3) if seed_phase is None else seed_phase))


# ------------------------------------------------------------------ textures

def tex_bone(d, n, t0=0, t1=None, acc=.8, fb=(700, 2400), q=(5, 12), tau=(.004, .012), tone=.6, level=(.35, 1)):
    """Bone and teeth: short clicks that ring a few resonances. Each click chooses its own bone modes, so a
    run of them sounds like many different pieces knocking and not like one sample repeated."""
    g = R(); t1 = d - .05 if t1 is None else t1
    out = zeros(d)
    for i in range(n):
        tk = t0 + (t1 - t0) * (i / max(n - 1, 1)) ** acc + g.uniform(-.012, .012)
        f1 = g.uniform(*fb)
        c = crack(.07, g.uniform(1800, 4200), 1.8, g.uniform(*tau))
        body = reson(c, f1, g.uniform(*q)) + .6 * reson(c, f1 * g.uniform(1.9, 2.8), g.uniform(*q) * 1.3)
        c = nz(c) * (1 - tone) + tone * nz(body)
        place(out, nz(c), max(0, tk), g.uniform(*level))
    return out


def tex_wet(d, n, lo=150, hi=900, tau=(.008, .04), rise=(.3, 1.2), t0=0, t1=None, level=(.2, 1)):
    g = R(); t1 = d - .08 if t1 is None else t1
    out = zeros(d)
    for _ in range(n):
        place(out, bubble(g.uniform(lo, hi), g.uniform(*tau), g.uniform(*rise)), g.uniform(t0, t1), g.uniform(*level))
    return out


def tex_squelch(d, t0, dur, fc=450, rate=11, depth=.8, level=1.0):
    """A wet smear: band noise whose centre slides while a fast tremolo chops it."""
    sd = dur; t = tt(sd)
    x = vfilt(noise(sd), np.interp(t, [0, sd], [fc * 1.6, fc * .6]), 'band', 1.4) * (1 + depth * np.sin(2 * np.pi * rate * t))
    x *= env(sd, [(0, 0), (sd * .12, 1), (sd * .6, .5), (sd, 0)])
    out = zeros(d); place(out, nz(x), t0, level)
    return out


def tex_crackle(d, rate, lo=1200, hi=7000, tau=(.0005, .003), level=(.05, 1), power=2.0, t0=0, t1=None):
    g = R(); t1 = d if t1 is None else t1
    out = zeros(d)
    for _ in range(max(1, int((t1 - t0) * rate))):
        place(out, crack(.02, g.uniform(lo, hi), 1.5, g.uniform(*tau)), g.uniform(t0, t1), g.uniform(*level) ** power)
    return out


def tex_clank(d, n, t0, t1, f=(500, 1800), tau=.12, acc=1.0, level=(.3, 1)):
    """Plate and mail: inharmonic metal hits scattered in time."""
    g = R(); out = zeros(d)
    for i in range(n):
        tk = t0 + (t1 - t0) * (i / max(n - 1, 1)) ** acc + g.uniform(0, .02)
        place(out, nz(metal(g.uniform(*f), tau * 2, tau, 5)), tk, g.uniform(*level))
    return out


def tex_chain(d, t0, dur, n=14, fc=(2200, 4200)):
    g = R(); out = zeros(d)
    for _ in range(n):
        f = g.uniform(*fc)
        place(out, nz(modes([(f, 1, .012), (f * 2.7, .5, .008), (f * 4.9, .25, .005)], .06)), t0 + g.uniform(0, dur), g.uniform(.2, .8))
    return out


def tex_flap(d, t0, dur, rate=11, fc=450, level=1.0, wobble=.15):
    """Wingbeats: a soft low-passed noise thump every beat, with a downstroke accent."""
    g = R(); out = zeros(d); tk = t0
    while tk < t0 + dur:
        sd = .07
        w = lp(noise(sd), fc * g.uniform(.8, 1.3)) * decay(sd, .02, .006)
        w += .4 * bp(noise(sd), fc * 3.5, 1.5) * decay(sd, .012, .004)
        place(out, nz(w), tk, level * g.uniform(.6, 1))
        tk += 1 / rate * (1 + wobble * g.uniform(-1, 1))
    return out


def tex_chitter(d, t0, dur, rate=35, fc=(2800, 5200), level=1.0, tau=.004):
    g = R(); out = zeros(d); tk = t0
    while tk < t0 + dur:
        f = g.uniform(*fc)
        c = crack(.02, f, 1.2, tau)
        c = .5 * c + reson(c, f, 18)
        place(out, nz(c), tk, level * g.uniform(.5, 1))
        tk += 1 / rate * g.uniform(.6, 1.4)
    return out


def tex_grind(d, t0, dur, f=(70, 260), grit=2500, level=1.0):
    """Stone dragged over stone: stick-slip pulses through heavy body modes plus gritty noise."""
    g = R(); n = n_(dur); t = tt(dur)
    rate = np.interp(t, [0, dur * .5, dur], [g.uniform(25, 40), g.uniform(60, 120), g.uniform(20, 40)])
    imp = zeros(dur); idx = pulse_times(rate, dur, .35)
    imp[idx] = g.uniform(.3, 1, len(idx))
    body = sum(a * reson(imp, fq * g.uniform(.92, 1.08), q) for fq, a, q in [(f[0], 1, 9), (f[1], .8, 12), (f[1] * 2.3, .5, 18), (f[1] * 4.1, .3, 25)])
    gr = hp(noise(dur), grit * .5) * np.abs(lp(noise(dur), 30)) * 3
    x = nz(body) + .35 * nz(gr)
    x *= env(dur, [(0, 0), (dur * .15, 1), (dur * .8, .8), (dur, 0)])
    out = zeros(d); place(out, nz(x), t0, level)
    return out


def tex_ice(d, t0, dur, density=30, lo=3000, hi=9000, level=1.0):
    g = R(); out = zeros(d)
    for _ in range(int(dur * density)):
        place(out, glass(g.uniform(lo, hi), g.uniform(.01, .05)), t0 + g.exponential(dur / 3) % dur, g.uniform(.1, 1) ** 2 * level)
    return out


def tex_whisper(d, t0, dur, level=1.0, bright=1.0):
    """Unvoiced speech: noise through quickly changing formants, with a syllable rhythm."""
    g = R(); sd = dur
    keys = []; tk = 0
    while tk < sd:
        keys.append((tk, g.choice(['a', 'e', 'i', 'o', 'u']))); tk += g.uniform(.07, .16)
    x = morph(noise(sd), keys, g.uniform(1.1, 1.4) * bright, 1.7)
    x = bp(x, 2200, 3) + .3 * hp(noise(sd), 5000) * .5
    syl = np.clip(drift(sd, 7), 0, None) ** 1.3
    x = x * syl * env(sd, [(0, 0), (sd * .12, 1), (sd * .8, .8), (sd, 0)])
    out = zeros(d); place(out, nz(x), t0, level)
    return out


def thud(d, t0, f0=95, f1=38, tau=.18, level=1.0, click=.25):
    """A body hitting the ground: pitched drop, dull noise, a trace of a click."""
    out = zeros(d)
    th = thump(f0, f1, tau * 5, tau, .03)
    th += .5 * lp(noise(tau * 5), 220) * decay(tau * 5, tau * .35, .004)
    place(out, nz(th), t0, level)
    if click: place(out, nz(lp(noise(.02), 1800) * decay(.02, .004, .0005)), t0, click * level)
    return out


def formant_pad(freqs, d, vowel='a', per=2, det=8, att=.3, rel=.4, shift=1.0, bws=1.5, vib=.008, breath=.04, maxf=4500):
    return S.choir(freqs, d, vowel, per=per, det=det, shift=shift, bws=bws, vib=vib, breath=breath, att=att, rel=rel, maxf=maxf)


# ------------------------------------------------------------------ levelling

CLASS_RMS = {  # target active RMS in dBFS per event class; the peak is held below -3 dBFS
    'hurt': -15.0, 'death': -16.0, 'idle': -19.5, 'roar': -14.5, 'warning': -15.5, 'reply': -17.0, 'cast': -16.0,
    'transform': -16.0, 'ui': -17.5, 'step': -19.0, 'misc': -17.0, 'stinger': -15.5, 'horn': -14.5, 'taunt': -16.0,
}


def level(x, cls, peak_db=-3.0, offset=0.0, max_reduction_db=12.0):
    """Bring the active part to the RMS of its class. When that would push peaks over peak_db a short lookahead
    limiter takes them down (at most max_reduction_db); beyond that the peak wins and the sound stays quieter."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    x = x - np.mean(x)
    target = CLASS_RMS.get(cls, -17) + offset
    lim = db(peak_db)
    g = db(target - active_rms_db(x))
    pk = np.max(np.abs(x))
    g = min(g, lim * db(max_reduction_db) / pk)
    for _ in range(12):
        y = x * g
        k = int(SR * .003) | 1
        e = maximum_filter1d(np.abs(y), k)
        gain = uniform_filter1d(np.minimum(1.0, lim / np.maximum(e, 1e-9)), k)
        y = y * gain
        err = target - active_rms_db(y)
        if abs(err) < .25: break
        ng = min(g * db(err * (1.6 if err > 0 else 1.0)), lim * db(max_reduction_db) / pk)
        if abs(ng / g - 1) < .001: break
        g = ng
    m = np.max(np.abs(y))
    if m > lim: y = y * (lim / m)
    return y


def edges(x, head=.002, tail=.02):
    return fade(x, head, tail)


def trim_tail(x, thr_db=-55):
    a = np.max(np.abs(x)); idx = np.nonzero(np.abs(x) > a * db(thr_db))[0]
    return x[:idx[-1] + 1] if len(idx) else x
