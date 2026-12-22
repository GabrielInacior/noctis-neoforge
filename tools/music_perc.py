"""Synthetic percussion and voices for the wings of the Hall (music_organ.py): struck skins, bone, iron, a clock, throats.

Membranes and metal are modal: a handful of partials at the ratios of the real object, each with its own decay, plus the
noise of the blow. Every instrument has several takes (`n`), so that two strokes are never the same file. Deterministic.
"""
import zlib

import numpy as np
from scipy import signal

SR = 44100


def rng(key):
    return np.random.default_rng(zlib.crc32(key.encode()))


def _t(seconds):
    return np.arange(int(seconds * SR)) / SR


def _band(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, [lo, hi], 'band', fs=SR, output='sos'), x)


def _modes(g, f, modes, t, bend=0.0, bend_t=.04, spread=.008):
    """Sum of decaying partials; `bend` raises the pitch for the first instant of a hard stroke on a slack skin."""
    y = np.zeros(len(t))
    glide = 1 + bend * np.exp(-t / bend_t)
    base = 2 * np.pi * np.cumsum(f * glide) / SR
    for ratio, amp, decay in modes:
        r = ratio * (1 + g.uniform(-spread, spread))
        y += amp * g.uniform(.8, 1.2) * np.sin(base * r + g.uniform(0, .4)) * np.exp(-t / decay)
    return y


def _finish(y, level=1.0):
    k = min(len(y), int(.02 * SR))
    y[-k:] *= np.linspace(1, 0, k)
    y[:22] *= np.linspace(0, 1, 22)
    return y * level / (np.abs(y).max() + 1e-12)


# circular membrane: ratios of the Bessel zeros
def _skin(seconds, f, decay, bend, slap, slap_band, g, body=0.0):
    t = _t(seconds)
    y = _modes(g, f, [(1, 1, decay), (1.593, .55, decay * .62), (2.136, .32, decay * .45), (2.296, .22, decay * .4),
                      (2.653, .16, decay * .32), (2.918, .12, decay * .28), (3.5, .08, decay * .2)], t, bend)
    noise = g.standard_normal(len(t))
    y += slap * 3 * _band(noise, *slap_band) * np.exp(-t / .011)          # the hand or the stick on the hide
    y += .12 * _band(noise, f * 1.5, f * 6) * np.exp(-t / (decay * .25))  # the rough of the skin ringing
    if body:                                                              # the wooden shell answering
        y += body * np.sin(2 * np.pi * f * .72 * t) * np.exp(-t / (decay * 1.3)) * np.clip(t / .012, 0, 1)
    return np.tanh(1.3 * y)


def great_drum(n):
    g = rng(f'great{n}')
    return _finish(_skin(1.6, 52 + g.uniform(-1.5, 1.5), .42, .35, .35, (300, 2500), g, body=.5))


def frame_drum(n):
    g = rng(f'frame{n}')
    return _finish(_skin(.9, 98 + g.uniform(-3, 3), .2, .14, .7, (700, 4500), g, body=.2))


def frame_slap(n):
    g = rng(f'slap{n}')
    return _finish(_skin(.4, 155 + g.uniform(-6, 6), .065, .06, 1.6, (1200, 6500), g))


def low_tom(n, f=78):
    g = rng(f'tom{n}/{f}')
    return _finish(_skin(1.0, f + g.uniform(-2, 2), .24, .2, .45, (500, 3500), g, body=.25))


def rattle(n):
    """A gourd of seeds: many tiny knocks inside one shake."""
    g = rng(f'rattle{n}')
    y = np.zeros(int(.16 * SR))
    for _ in range(70):
        at = int(abs(g.normal(.035, .022)) * SR)
        k = int(.004 * SR)
        if at + k < len(y):
            y[at:at + k] += g.standard_normal(k) * np.exp(-np.arange(k) / (.0009 * SR)) * g.uniform(.2, 1)
    return _finish(_band(y, 2800, 9000))


def bone(n):
    g = rng(f'bone{n}')
    t = _t(.12)
    f = g.choice([1150, 1420, 1780]) * g.uniform(.97, 1.03)
    y = _modes(g, f, [(1, 1, .018), (2.41, .5, .009), (3.93, .25, .005)], t)
    y += .7 * _band(g.standard_normal(len(t)), 2000, 7000) * np.exp(-t / .002)
    return _finish(y)


def snare(n):
    """A field drum: the head, and the wires under it."""
    g = rng(f'snare{n}')
    t = _t(.3)
    head = _modes(g, 190 + g.uniform(-4, 4), [(1, 1, .06), (1.59, .5, .04), (2.14, .3, .03)], t, .1, .01)
    wires = _band(g.standard_normal(len(t)), 1600, 8500) * (np.exp(-t / .075) + .9 * np.exp(-t / .006))
    return _finish(head * .7 + wires * .85)


def timpani(n, m):
    g = rng(f'timp{n}/{m}')
    f = 440 * 2 ** ((m - 69) / 12)
    t = _t(2.6)
    y = _modes(g, f, [(1, 1, .85), (1.504, .6, .6), (1.98, .4, .45), (2.44, .25, .33), (2.91, .16, .24), (3.36, .1, .18)], t, .025, .06, .002)
    y += .6 * _band(g.standard_normal(len(t)), 150, 1800) * np.exp(-t / .018)
    return _finish(y)


def iron_bell(n, m=62):
    """Hum, prime, tierce (the minor third that makes a bell mournful), quint, nominal and above."""
    g = rng(f'bell{n}/{m}')
    f = 440 * 2 ** ((m - 69) / 12)
    t = _t(6.0)
    y = _modes(g, f, [(.5, .55, 2.6), (1, .8, 1.9), (1.19, .7, 1.5), (1.5, .35, 1.1), (2.0, .9, 1.0), (2.51, .35, .7),
                      (3.01, .3, .5), (4.17, .2, .3), (5.43, .12, .18)], t, spread=.002)
    y *= 1 + .12 * np.sin(2 * np.pi * 1.7 * t)                     # the two halves of the lip beat
    y += .5 * _band(g.standard_normal(len(t)), 800, 5000) * np.exp(-t / .008)
    return _finish(y)


def anvil(n):
    g = rng(f'anvil{n}')
    t = _t(1.1)
    y = _modes(g, 890 + g.uniform(-4, 4), [(1, 1, .28), (1.012, .6, .25), (2.76, .7, .16), (4.11, .3, .09), (5.40, .35, .07), (8.93, .15, .03)], t, spread=.002)
    y += 1.2 * _band(g.standard_normal(len(t)), 2500, 9000) * np.exp(-t / .004)
    y += .35 * np.sin(2 * np.pi * 130 * t) * np.exp(-t / .05)       # the block under it
    return _finish(y)


def tick(n, tock=False):
    """The escapement of a great clock: a catch and, a moment later, the tooth falling on it."""
    g = rng(f'tick{n}/{tock}')
    t = _t(.14)
    f = 1500 if tock else 2300
    y = np.zeros(len(t))
    for at, a in ((0.0, .6), (.017, 1.0)):
        i = int(at * SR)
        u = t[:len(t) - i]
        y[i:] += a * (_modes(g, f, [(1, 1, .012), (1.73, .5, .007), (.31, .6, .02)], u) + .8 * _band(g.standard_normal(len(u)), 3000, 8000) * np.exp(-u / .0015))
    return _finish(y)


def _formants(freq, table):
    return sum(a * np.exp(-((freq - f) / w) ** 2) for f, w, a in table)


def throat(f0, seconds, key, vowel=((420, 110, 1.0), (760, 130, .6), (2500, 250, .07)), singers=5, attack=.7, release=.9):
    """Low men holding an "o": each singer's harmonics are weighed by the vowel as the pitch drifts."""
    g = rng(key)
    t = _t(seconds + release)
    y = np.zeros(len(t))
    for _ in range(singers):
        rate, depth = g.uniform(4.3, 5.4), g.uniform(.004, .009)
        drift = np.interp(t, np.linspace(0, t[-1], 8), g.uniform(-.004, .004, 8))
        f = f0 * (1 + g.uniform(-.006, .006) + drift + depth * np.sin(2 * np.pi * rate * t + g.uniform(0, 6.3)) * np.clip(t / 1.2, 0, 1))
        ph = 2 * np.pi * np.cumsum(f) / SR
        for k in range(1, int(3200 / f0) + 1):
            a = (.03 + _formants(k * f0, vowel)) / k ** .8
            y += a * np.sin(k * ph + g.uniform(0, 6.3))
    env = np.clip(t / attack, 0, 1) * np.clip((t[-1] - t) / release, 0, 1)
    return _finish(y * env)


def howl(n, top=440.0):
    """A wolf-like voice far off: it climbs, holds, breaks a little and falls away."""
    g = rng(f'howl{n}')
    seconds = g.uniform(3.0, 3.8)
    t = _t(seconds)
    f = np.interp(t, [0, .35, .8, seconds * .65, seconds * .72, seconds],
                  [top * .62, top * .9, top, top * .985, top * .93, top * .7])
    f = signal.sosfiltfilt(signal.butter(1, 6, 'low', fs=SR, output='sos'), f)
    f *= 1 + .008 * np.sin(2 * np.pi * 5.1 * t + g.uniform(0, 6.3)) * np.clip((t - .8) / .8, 0, 1)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = sum(a * np.sin(k * ph) for k, a in ((1, 1.0), (2, .32), (3, .13), (4, .05), (5, .025)))
    y += .05 * _band(g.standard_normal(len(t)), 500, 1600)
    env = np.clip(t / .5, 0, 1) ** 1.5 * np.clip((seconds - t) / 1.2, 0, 1) ** 1.3
    return _finish(signal.sosfilt(signal.butter(2, 1700, 'low', fs=SR, output='sos'), y * env))
