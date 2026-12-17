"""Synthetic instruments shared by the stingers (snd_world) and the music (snd_music).
Every instrument takes (frequency Hz, duration s, ...) and returns a mono array of that duration plus its release."""
import numpy as np
from scipy import signal

from snd_core import *
import snd_core as C


def pluck(f, d, bright=.55, damp=.997):
    """Karplus-Strong string: harp, lute or zither depending on brightness and damping."""
    N = max(2, int(round(SR / f - bright / 2)))
    a = np.zeros(N + 2); a[0] = 1; a[N] = -damp * (1 - bright / 2); a[N + 1] = -damp * bright / 2
    ex = np.zeros(n_(d)); k = min(N, len(ex))
    ex[:k] = lp(noise(N / SR + .001), 1200 + 7000 * bright)[:k]
    x = signal.lfilter([1.0], a, ex)
    return nz(x * env(d, [(0, 1), (d * .8, 1), (d, 0)]))


def strings(f, d, att=.6, rel=1.2, bright=1.0, players=4):
    """Bowed section: detuned band-limited saws with independent vibrato, bow noise, a body resonance."""
    D = d + rel; t = tt(D); x = np.zeros(len(t)); g = R()
    for _ in range(players):
        vib = 1 + .0045 * np.sin(2 * np.pi * g.uniform(4.7, 5.9) * t + g.uniform(0, 6)) * np.clip((t - .35) / .6, 0, 1)
        x += glottal(f * 2 ** (g.uniform(-7, 7) / 1200) * vib, D, min(6500, 1500 + 3500 * bright), 1.0, 40)
    x = lp(x, min(9000, max(500, f * 7 * bright)), 2)
    x = x + .35 * reson(x, 290, 3) + .2 * reson(x, 2400, 4)
    x = nz(x) + .025 * nz(bp(noise(D), min(8000, f * 6), 1.5))
    return x * env(D, [(0, 0), (att, 1), (max(att, d), .9), (D, 0)], 1.4)


def cello(f, d, att=.18, rel=.6):
    D = d + rel; t = tt(D)
    vib = 1 + .007 * np.sin(2 * np.pi * 5.3 * t) * np.clip((t - .3) / .5, 0, 1)
    x = glottal(f * vib, D, 4200, .95, 40)
    x = lp(x, min(5200, f * 9), 2)
    x = x + .6 * reson(x, 230, 4) + .35 * reson(x, 520, 4) + .2 * reson(x, 1700, 5)
    x = nz(x) + .03 * nz(bp(noise(D), 2600, 1.6)) * env(D, [(0, 1), (att * 2, .4), (D, .2)])
    return x * env(D, [(0, 0), (att, 1), (max(att, d), .82), (D, 0)], 1.3)


def organ_note(f, d, att=.25, rel=1.0, stops=((.5, .5), (1, 1), (2, .6), (3, .28), (4, .3), (6, .1), (8, .08))):
    """Pipe organ: drawbar partials, each pipe slightly out, with chiff at the attack and a slow tremulant."""
    D = d + rel; t = tt(D); x = np.zeros(len(t)); g = R()
    for k, a in stops:
        fk = f * k
        if fk < 9000: x += a * np.sin(2 * np.pi * fk * (1 + g.uniform(-.0009, .0009)) * t + g.uniform(0, 6.3))
    x = nz(x) * (1 + .05 * np.sin(2 * np.pi * 4.6 * t + g.uniform(0, 6)))
    x += .06 * nz(bp(noise(D), min(7000, f * 8), 1.2)) * decay(D, .07, .01)
    return x * env(D, [(0, 0), (att, 1), (max(att, d), 1), (D, 0)], 1.2)


def choir_note(f, d, vowel='a', att=.7, rel=1.4, voices=3, shift=None):
    D = d + rel; g = R(); x = np.zeros(n_(D))
    sh = shift if shift is not None else (1.0 if f < 220 else 1.15 if f < 440 else 1.25)
    for _ in range(voices):
        x += nz(voice(f * 2 ** (g.uniform(-9, 9) / 1200), D, vowel, vib=.009 * g.uniform(.7, 1.3), vrate=g.uniform(4.5, 5.8), breath=.06, shift=sh * g.uniform(.97, 1.03),
                      bws=1.4, maxf=min(6000, max(3000, f * 14)), tilt=1.15))
    return nz(x) * env(D, [(0, 0), (att, 1), (max(att, d), .9), (D, 0)], 1.3)


def brass(f, d, att=.14, rel=.6):
    D = d + rel
    x = S.horn(np.full(n_(D), float(f)), D, att, rel, .9, .004) + .6 * S.horn(np.full(n_(D), float(f)), D, att * 1.3, rel, .7, .004, 8)
    return nz(x)


def bell_note(f, d, ring=None):
    return nz(bell(f, d, ring or d))


def glass_note(f, d, att=.9, rel=1.8):
    """Glass harmonica: near-pure partials, slow bloom, a slow beat between two rims."""
    D = d + rel; t = tt(D)
    x = np.sin(2 * np.pi * f * t) + .55 * np.sin(2 * np.pi * f * 1.0023 * t + 1) + .16 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / (D * .3)) + .07 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / (D * .15))
    return nz(x) * env(D, [(0, 0), (att, 1), (max(att, d), .85), (D, 0)], 1.6)


def music_box(f, d, ring=1.6):
    return nz(chime(f, d, ring))


def taiko(f=72, d=1.6, hard=1.0):
    out = thump(f * 1.8, f, d, .42, .035) + .55 * lp(noise(d), 900) * decay(d, .06, .001) + .25 * modes([(f * 1.59, 1, .22), (f * 2.14, .6, .15), (f * 2.65, .4, .1)], d)
    return nz(np.tanh(out * (1 + hard)))


def frame_drum(f=110, d=.9, rim=False):
    if rim: return nz(modes([(f * 4.1, 1, .04), (f * 6.3, .6, .03)], .25) + .5 * fit(hp(noise(.05), 2500) * decay(.05, .008, .0004), .25))
    return nz(thump(f * 1.5, f, d, .22, .03) + .4 * bp(noise(d), 500, 2) * decay(d, .05, .001) + .3 * modes([(f * 1.59, 1, .12), (f * 2.3, .5, .08)], d))


def cymbal_swell(d):
    t = tt(d)
    return nz(hp(noise(d), 3500) * (t / d) ** 2.4)


def sub_drone(f, d, att=3.0, rel=3.0):
    D = d
    x = glottal(f * (1 + .003 * drift(D, .2)), D, 900, 1.1) + glottal(f * 1.004, D, 900, 1.1)
    x = vfilt(x, 280 * 2 ** (.9 * drift(D, .12)), 'low', block=2048)
    return nz(x) * env(D, [(0, 0), (min(att, D / 2), 1), (max(D / 2, D - rel), 1), (D, 0)])
