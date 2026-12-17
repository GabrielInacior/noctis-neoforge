"""Spell and art casting cues: skill.* (180), innate.* (15), signature.* (12) and change.* (3).

Each cue is assembled from three independent choices:
  element  what it is made of (blood, plague, hex, grave, frost, moon, rage, thorn, sun, powder, arcane, shadow, rune, storm, fire):
           an impact, a sustained texture and a tonal voice
  shape    how it unfolds in time, following Spellcraft.cast: a NOVA pulses every 10 ticks (0.5 s), a BURST every 8 ticks
           (0.4 s), bolts and chain hops land on the cast tick, a BLINK has an out and an in
  school   who is casting: a short accent (a blade, a shield ring, a vial, a horn, a ratchet, ...)
and tuned by a key derived from the spell id, so two frost novas are relatives and not copies.
"""
import json
from pathlib import Path

import numpy as np

import snd_creatures as K
from snd_core import *
import snd_core as C

META = json.loads((Path(__file__).parent / 'sound_meta.json').read_text(encoding='utf8'))


def whoosh(d, c, w, f0, f1, bw=1.2):
    t = tt(d)
    fc = f0 * (f1 / f0) ** np.exp(-.5 * ((t - c) / (w * 1.4)) ** 2)
    return nz(vfilt(pink(d), fc, 'band', bw) * gauss(d, c, w))


def swell(d, peak=.35, power=1.3):
    return env(d, [(0, 0), (d * peak, 1), (d, 0)], power)


def pluck(f, d, damp=.994):
    return K.ks(f, d, damp, .6)


def sqz(x):
    return np.tanh(1.6 * nz(x)) / np.tanh(1.6)


# ------------------------------------------------------------------ elements: hit(d), air(d), tone(f, d)

def blood_hit(d):
    out = zeros(d)
    place(out, nz(lp(noise(.2), 2300) * decay(.2, .04, .001)), 0, .9)
    place(out, nz(thump(115, 42, .5, .11, .03)), 0, .9)
    place(out, nz(lp(C.tex_wet(d, 18, 300, 1900, (.005, .022), (.4, 1.4), .01, min(d - .08, .4)), 3800)), 0, .5)
    return out


def blood_air(d):
    return nz(vfilt(pink(d), glide(d, [(0, 900), (d * .4, 520), (d, 260)]), 'band', 1.4)) + .7 * nz(C.tex_wet(d, int(16 * d), 160, 800))


def blood_tone(f, d):
    return nz(lp(formant_pad([f, f * 1.19, f * 1.5], d, 'o', 2, 9, d * .25, d * .45), 1900))


def plague_hit(d):
    out = zeros(d)
    place(out, nz(hp(noise(.35), 3200) * decay(.35, .09, .002)), 0, .7)
    place(out, nz(bubble(330, .03, 1.2)), .01, .8)
    place(out, nz(thump(160, 70, .25, .06, .02)), 0, .5)
    return out


def plague_air(d):
    t = tt(d); x = zeros(d)
    for _ in range(5):
        f = R().uniform(165, 270) * (1 + .09 * drift(d, 6))
        x += glottal(f, d, 4200, .8) * (.5 + .5 * np.sin(2 * np.pi * R().uniform(5, 13) * t + R().uniform(0, 6)))
    return nz(bp(x, 900, 2.2)) + .45 * nz(C.tex_wet(d, int(9 * d), 120, 500, (.015, .05)))


def plague_tone(f, d):
    t = tt(d)
    return nz((np.sin(2 * np.pi * f * t + 1.8 * np.sin(2 * np.pi * f * 1.063 * t)) + .7 * np.sin(2 * np.pi * f * 1.059 * t)) * np.exp(-t / (d * .4)))


def hex_hit(d):
    out = zeros(d)
    place(out, nz(glass(2300, .12)), 0, .7)
    place(out, nz(thump(95, 36, .6, .16, .05)), 0, .8)
    place(out, nz(C.tex_whisper(min(d, .5), 0, min(d, .5))), .03, .4)
    return out


def hex_air(d):
    return nz(C.tex_whisper(d, 0, d, 1.0, 1.1)) + .7 * nz(C.tex_whisper(d, 0, d, 1.0, .85)) + .3 * nz(sine(glide(d, [(0, 71), (d, 58)]), d))


def hex_tone(f, d):
    return nz(fm(f, d, 1.414, 4.2, d * .3, d * .45)) + .5 * nz(fm(f * 1.5, d, 1.414, 2.5, d * .2, d * .35))


def grave_hit(d):
    out = zeros(d)
    place(out, C.thud(min(d, .9), 0, 105, 30, .22, 1.0, .2), 0, 1)
    place(out, nz(C.tex_bone(min(d, .5), 8, .01, .3, .8, (450, 1700))), 0, .65)
    place(out, nz(lp(brown(d), 260) * decay(d, .25, .004)), 0, .55)
    return out


def grave_air(d):
    m = voice(glide(d, [(0, 82), (d * .5, 97), (d, 66)]), d, [(0, 'u'), (d * .5, 'o'), (d, 'u')], vib=.03, breath=.6, shift=.82, rough=.4, sub=.4, maxf=2600)
    return nz(m) + .55 * nz(C.tex_bone(d, max(5, int(9 * d)), 0, d * .9, 1.0, (600, 2100)))


def grave_tone(f, d):
    return nz(lp(S.horn(np.full(n_(d), f * .5), d, d * .25, d * .45, 1.0, .004), 1600))


def frost_hit(d):
    out = zeros(d)
    place(out, nz(crack(.03, 4200, 2.2, .003)), 0, .8)
    place(out, nz(S.shatter(d, 45, 2600, 9500, min(.4, d * .5), .004)), 0, .8)
    place(out, nz(thump(130, 48, .4, .1, .03)), 0, .5)
    return out


def frost_air(d):
    w = vfilt(pink(d), glide(d, [(0, 1100), (d * .5, 2600), (d, 1400)]), 'band', 1.0) * (.6 + .4 * drift(d, 3))
    return nz(w) + .8 * nz(C.tex_ice(d, 0, d, 34, 3200, 10000))


def frost_tone(f, d):
    out = zeros(d)
    for i, r in enumerate([4, 6, 6.73, 8]): place(out, nz(glass(f * r, d * .17)), i * .03, .7)
    return nz(out)


def moon_hit(d):
    out = zeros(d)
    place(out, nz(chime(1320, min(d, 1.0), .5)), 0, .8)
    place(out, nz(chime(1980, min(d, .9), .3)), .015, .45)
    place(out, nz(thump(140, 55, .4, .1, .03)), 0, .55)
    return out


def moon_air(d):
    cur = glide(d, [(0, 330), (d * .35, 520), (d * .8, 500), (d, 360)]) * wob(d, 5.4, .018)
    h = voice(cur, d, [(0, 'u'), (d * .5, 'o'), (d, 'u')], vib=.01, breath=.45, shift=1.1, tilt=1.4, maxf=3600) * swell(d, .4)
    return nz(h) + .6 * nz(aspirate(d, [(0, 'u'), (d, 'o')], 1.1, 2.0, 500) * swell(d, .3))


def moon_tone(f, d):
    out = zeros(d)
    for i, r in enumerate([2, 3, 4, 6]): place(out, nz(chime(f * r, d, d * .32)), i * .065, .75 - .1 * i)
    return nz(out)


def rage_hit(d):
    out = zeros(d)
    place(out, nz(lp(noise(.12), 1500) * decay(.12, .025, .0008)), 0, 1)
    place(out, nz(thump(150, 40, .6, .14, .025)), 0, 1)
    place(out, nz(crack(.03, 1900, 2, .004)), 0, .5)
    return sqz(out)


def rage_air(d):
    f = R().uniform(58, 76)
    core = pulse_voice(glide(d, [(0, f * .55), (d * .3, f * .8), (d, f * .42)]), d, [(0, 'o'), (d * .3, 'a'), (d, 'aw')], .8, 1.0, jitter=.15, shimmer=.4, fry=.3)
    r = S.roar(d, [(0, f), (d * .3, f * 1.7), (d, f * .8)], [(0, 'o'), (d * .3, 'a'), (d, 'aw')], shift=.78, rough=.8, drive=3.5)
    return nz(core) * .7 + nz(lp(r, 5500))


def rage_tone(f, d):
    x = sum(glottal(f * r, d, 3000, .95) for r in (.5, .749, 1.0))
    return nz(shape(x, 4) * env(d, [(0, 0), (.02, 1), (d * .5, .55), (d, 0)]))


def thorn_hit(d):
    out = zeros(d)
    place(out, nz(crack(.05, 1500, 2.2, .006)), 0, .8)
    place(out, nz(reson(noise(.18) * decay(.18, .022, .0004), 410, 11)), 0, 1)
    place(out, nz(hp(noise(min(d, .5)), 2600) * np.clip(lp(np.abs(noise(min(d, .5))) ** 2, 35), 0, None) * decay(min(d, .5), .16, .004)), .02, .55)
    place(out, nz(thump(110, 45, .4, .1)), 0, .45)
    return out


def thorn_air(d):
    imp = zeros(d); tk = .02
    while tk < d * .9:
        imp[int(tk * SR)] += R().uniform(.4, 1); tk += 1 / np.interp(tk, [0, d * .5, d], [35, 95, 28]) * R().uniform(.8, 1.2)
    cr = sum(g * reson(imp, fq, q) for fq, g, q in [(210, 1, 17), (470, .8, 21), (930, .5, 25)])
    leaves = hp(noise(d), 3000) * np.clip(lp(np.abs(noise(d)) ** 3, 28), 0, None)
    return nz(cr) + .7 * nz(leaves)


def thorn_tone(f, d):
    out = zeros(d)
    for i, r in enumerate([1, 1.2, 1.5, 2]): place(out, nz(pluck(f * r, d * .8)), i * .055, .8 - .12 * i)
    return nz(out)


def sun_hit(d):
    out = zeros(d)
    place(out, nz(bell(1046, min(d, 1.3), min(d, 1.2))), 0, .7)
    place(out, nz(hp(pink(.3), 2500) * decay(.3, .06, .001)), 0, .55)
    place(out, nz(thump(125, 50, .5, .13, .03)), 0, .6)
    return out


def sun_air(d):
    ch = formant_pad([hz('D4'), hz('F#4'), hz('A4')], d, 'a', 2, 9, d * .2, d * .45, 1.2, 1.8, maxf=6500)
    return nz(lp(ch, 5500)) + .25 * nz(C.tex_ice(d, 0, d, 14, 4500, 10000))


def sun_tone(f, d):
    x = sum(S.horn(np.full(n_(d), f * r), d, min(.09, d * .2), d * .5, .6, .004) for r in (1, 1.26, 1.5))
    return nz(x) + .5 * nz(chime(f * 4, d, d * .3))


def powder_hit(d):
    out = zeros(d)
    cr = hp(noise(.06), 1200) * decay(.06, .004, .0002); cr[1] += 5
    place(out, nz(cr), 0, 1)
    place(out, nz(lp(noise(.6), 850) * decay(.6, .075, .001)), 0, .9)
    place(out, nz(thump(140, 40, .7, .14, .03)), 0, .8)
    return sqz(out)


def powder_air(d):
    fuse = hp(noise(d), 3800) * (.3 + .7 * np.abs(lp(noise(d), 40)) * 6)
    return nz(fuse) * .6 + .6 * nz(C.tex_crackle(d, 45, 1500, 6500)) + .5 * nz(lp(brown(d), 220) * decay(d, d * .35, .01))


def powder_tone(f, d):
    return nz(metal(f * 2.2, d, d * .25, 7))


def arcane_hit(d):
    out = zeros(d)
    place(out, nz(chime(1760, min(d, .9), .35)), 0, .7)
    place(out, nz(fm(330, min(d, .7), 3.5, 5, .12, .22)), 0, .6)
    place(out, nz(thump(170, 62, .35, .07, .02)), 0, .5)
    return out


def arcane_air(d):
    t = tt(d); f = R().uniform(190, 260)
    x = np.sin(2 * np.pi * f * t + (2 + 1.5 * drift(d, 2.5)) * np.sin(2 * np.pi * f * 2.005 * t)) + .5 * np.sin(2 * np.pi * f * 3.01 * t + 1.5 * np.sin(2 * np.pi * f * t))
    return nz(flanger(x, rate=R().uniform(.6, 1.8))) + .4 * nz(C.tex_ice(d, 0, d, 20, 5500, 11000))


def arcane_tone(f, d):
    out = zeros(d)
    for i, s in enumerate([0, 4, 7, 11, 14]): place(out, nz(fm(semis(f * 2, s), d, 3.5, 2.6, d * .12, d * .28)), i * .05, .7)
    return nz(out)


def shadow_hit(d):
    out = zeros(d)
    fb = R().uniform(2600, 3600)
    place(out, nz(modes([(fb, 1, .09), (fb * 1.37, .6, .07), (fb * 1.91, .4, .05)], .4)), 0, .55)
    place(out, nz(hp(noise(.1), 4500) * decay(.1, .02, .002)), 0, .5)
    place(out, nz(thump(90, 34, .6, .15, .06)), 0, .8)
    return out


def shadow_air(d):
    w = vfilt(brown(d), glide(d, [(0, 220), (d * .45, 900), (d, 180)]), 'low', block=512) * swell(d, .4)
    return nz(w) + .55 * nz(C.tex_whisper(d, 0, d, 1.0, .9))


def shadow_tone(f, d):
    x = lp(glottal(f * .5, d, 1200, 1.2) + glottal(f * .5 * 1.006, d, 1200, 1.2), 650)
    return nz(x * env(d, [(0, 0), (d * .7, 1), (d, 0)], 2.2))


def rune_hit(d):
    out = zeros(d)
    f = R().uniform(520, 700)
    place(out, nz(modes([(f, 1, .5), (f * 2.76, .5, .25), (f * 5.4, .25, .12)], min(d, 1.3))), 0, .7)
    place(out, nz(crack(.03, 2300, 2.5, .004)), 0, .7)
    place(out, nz(S.boom(min(d, 1.0), 78, 28, .25, 2.5)), 0, .7)
    return out


def rune_air(d):
    ch = formant_pad([hz('D2'), hz('A2')], d, 'o', 2, 8, d * .25, d * .4, .9, 1.4, maxf=2600)
    return nz(ch) + .7 * nz(lp(brown(d), 300) * (.55 + .45 * np.abs(drift(d, 8))))


def rune_tone(f, d):
    return nz(S.horn(glide(d, [(0, f), (d * .42, f), (d * .5, f * 1.5), (d, f * 1.5)]), d, d * .2, d * .35, 1.4, .004)) + .4 * nz(bell(f * 4, d, d * .8))


def storm_hit(d):
    out = zeros(d)
    cr = hp(noise(.05), 800) * decay(.05, .006, .0001); cr[1] += 6
    place(out, nz(cr), 0, 1)
    place(out, nz(C.tex_crackle(min(d, .25), 160, 1500, 7500)), .005, .6)
    place(out, nz(lp(brown(d), 420) * decay(d, min(.3, d * .3), .004)), .01, .65)
    return out


def storm_air(d):
    t = tt(d)
    zap = hp(noise(d), 3500) * (.5 + .5 * np.sign(np.sin(2 * np.pi * 105 * t))) * np.clip(drift(d, 9), 0, None)
    return nz(zap) + .9 * nz(lp(noise(d), 600) * (.4 + .6 * np.abs(drift(d, 10))))


def storm_tone(f, d):
    t = tt(d)
    return nz(glottal(f * (1 + .02 * drift(d, 25)), d, 6000, .7) * np.exp(-t / (d * .3)))


def fire_hit(d):
    out = zeros(d)
    wh = vfilt(noise(.55), glide(.55, [(0, 400), (.12, 2300), (.55, 500)]), 'low', block=256) * env(.55, [(0, 0), (.05, 1), (.55, 0)])
    place(out, nz(wh), 0, .9)
    place(out, nz(thump(120, 38, .6, .16, .04)), 0, .8)
    place(out, nz(C.tex_crackle(min(d, .6), 90, 1200, 7000)), .03, .6)
    return out


def fire_air(d):
    fl = lp(noise(d), 1300) * (.5 + .5 * np.abs(drift(d, 11)))
    return nz(fl) + .75 * nz(C.tex_crackle(d, 70, 900, 6500))


def fire_tone(f, d):
    t = tt(d)
    return nz(sum(np.sin(2 * np.pi * f * r * t * (1 + .12 * t / d)) / r for r in (1, 2, 3)) * np.exp(-t / (d * .35)))


EL = {n: (globals()[n + '_hit'], globals()[n + '_air'], globals()[n + '_tone']) for n in
      'blood plague hex grave frost moon rage thorn sun powder arcane shadow rune storm fire'.split()}
SPACE = {'blood': ('room', .16), 'plague': ('room', .12), 'hex': ('crypt', .22), 'grave': ('crypt', .2), 'frost': ('glass', .22), 'moon': ('hall', .18),
         'rage': ('open', .1), 'thorn': ('open', .1), 'sun': ('hall', .2), 'powder': ('open', .16), 'arcane': ('glass', .22), 'shadow': ('crypt', .18),
         'rune': ('hall', .16), 'storm': ('open', .18), 'fire': ('room', .12)}
LINE_EL = ['blood', 'plague', 'hex', 'grave', 'frost', 'moon', 'rage', 'thorn', 'sun', 'powder', 'arcane', 'shadow', 'rune']


# ------------------------------------------------------------------ schools: the caster's accent

def acc_blade(d):
    f = R().uniform(3200, 4600)
    return nz(modes([(f, 1, .11), (f * 1.29, .6, .09), (f * 1.83, .35, .06)], .4)) + .3 * nz(fit(hp(noise(.12), 5000) * decay(.12, .03, .006), .4))


def acc_shield(d):
    f = R().uniform(420, 620)
    return nz(modes([(f, 1, .28), (f * 1.58, .7, .2), (f * 2.41, .5, .14), (f * 3.7, .3, .09)], .8))


def acc_punch(d):
    return nz(voice(glide(.22, [(0, 125), (.04, 165), (.22, 95)]), .22, 'a', breath=.8, shift=.92, rough=.5) * env(.22, [(0, 0), (.01, 1), (.22, 0)]))


def acc_chime(d):
    out = zeros(.8)
    for i in range(3): place(out, nz(chime(R().uniform(2200, 4200), .6, .18)), i * .06, .7)
    return out


def acc_gun(d):
    out = zeros(.3)
    for i, t0 in enumerate([0, .06, .15]): place(out, nz(S.click(R().uniform(2400, 4400), .003, .5)), t0, 1 - .2 * i)
    return out


def acc_vial(d):
    out = zeros(.6)
    place(out, nz(S.shatter(.5, 16, 3000, 8500, .15, .002)), 0, 1)
    place(out, nz(hp(noise(.5), 4200) * decay(.5, .14, .02)), .03, .5)
    return out


def acc_ratchet(d):
    out = zeros(.5)
    for i in range(7): place(out, nz(S.click(1800 + 170 * i, .0025, .6)), i * .045, .8)
    return out


def acc_howl(d):
    sd = .7; f = R().uniform(360, 470)
    x = voice(glide(sd, [(0, f * .8), (.2, f * 1.25), (sd, f)]) * wob(sd, 5.5, .015), sd, [(0, 'u'), (.3, 'o'), (sd, 'u')], vib=.01, breath=.3, shift=1.05, tilt=1.4, maxf=3500)
    return nz(x * env(sd, [(0, 0), (.12, 1), (sd, 0)]))


def acc_drum(d):
    out = zeros(.7)
    for t0, g in [(0, 1), (.16, .7)]:
        place(out, nz(thump(R().uniform(95, 125), 58, .4, .12, .03) + .5 * lp(noise(.4), 700) * decay(.4, .03, .001)), t0, g)
    return out


def acc_bone(d):
    return nz(C.tex_bone(.5, 7, 0, .3, .8, (700, 2500)))


def acc_hiss(d):
    return nz(vfilt(noise(.55), glide(.55, [(0, 7000), (.55, 4200)]), 'band', 1.1) * env(.55, [(0, 0), (.05, 1), (.55, 0)]))


def acc_horn(d):
    sd = .75
    return nz(S.horn(np.full(n_(sd), R().uniform(140, 190)), sd, .09, .4, 1.2, .004))


def acc_wet(d):
    return nz(lp(C.tex_wet(.55, 14, 250, 1400, (.006, .03)), 3500))


def acc_bow(d):
    out = zeros(.55)
    place(out, nz(pluck(R().uniform(150, 230), .4, .99)), 0, 1)
    place(out, whoosh(.5, .2, .07, 900, 4200), .03, .7)
    return out


def acc_bells(d):
    out = zeros(.7)
    for i in range(5): place(out, nz(chime(R().uniform(4200, 7500), .3, .07)), R().uniform(0, .3), R().uniform(.4, 1))
    return out


ACC = {'Assassin': acc_blade, 'Duelist': acc_blade, 'Guardian': acc_shield, 'Shieldbearer': acc_shield, 'Templar': acc_shield, 'Paladin': acc_chime,
       'Warrior': acc_punch, 'Berserker': acc_punch, 'Magus': acc_chime, 'Witch': acc_bells, 'Moonseer': acc_chime, 'Runecaster': acc_chime,
       'Gunslinger': acc_gun, 'Marksman': acc_bow, 'Hunter': acc_bow, 'Alchemist': acc_vial, 'Engineer': acc_ratchet, 'Packmaster': acc_howl,
       'Savage': acc_drum, 'Shaman': acc_drum, 'Druid': acc_bells, 'Necromancer': acc_bone, 'Poisoner': acc_hiss, 'Plaguebringer': acc_hiss,
       'Warlord': acc_horn, 'Skald': acc_horn, 'Hemomancer': acc_wet, 'Aristocrat': acc_wet, 'Trickster': acc_bells, 'Stormcaller': acc_drum}


# ------------------------------------------------------------------ shapes: the timeline of a cue

def summon_call(kind, d):
    if kind == 'wolf': return acc_howl(d)
    if kind == 'bee': return nz(plague_air(.8) * swell(.8, .3))
    if kind == 'zombie': return nz(K.MODELS['ghoul'](dict(id='_', model='ghoul', f0=100, tract=.95, tags=set()), 'ambient'))
    if kind == 'skeleton': return nz(K.MODELS['skel'](dict(id='_', model='skel', f0=100, tract=.95, tags=set()), 'ambient'))
    if 'bat' in kind: return nz(K.MODELS['bat'](dict(id='_', model='bat', f0=0, tract=1, tags=set()), 'ambient'))
    return acc_horn(d)


def cue(el, shape_, f, count=1, accent=None, summon='', stretch=1.0, second=None, cap=1.57):
    hit, air, tone = EL[el]
    g = R(); s = stretch
    L = lambda x: x * s
    sh = shape_
    if sh == 'TARGET':
        d = L(.95); out = zeros(d)
        place(out, whoosh(.14, .07, .04, 700, 3200), 0, .35)
        place(out, nz(hit(d - .03)), .03, 1)
        place(out, nz(tone(f, d - .06) ) * env(d - .06, [(0, 0), (.03, 1), (d - .06, 0)], 1.4), .06, .5)
        place(out, nz(air(d * .7)) * env(d * .7, [(0, 0), (.05, 1), (d * .7, 0)], 1.6), .08, .35)
    elif sh == 'BOLT':
        n = max(1, min(count, 6)); d = L(.85) + .045 * n; out = zeros(d)
        for i in range(n):
            t0 = i * g.uniform(.035, .055)
            sd = L(.55)
            place(out, whoosh(sd, .12 + .02 * (i % 2), .075, 600, g.uniform(3200, 5200)), t0, .75 / np.sqrt(n) + .25)
            place(out, nz(hit(.45)), t0, .75 if i == 0 else .35)
            place(out, nz(tone(f * 2 ** (g.choice([0, 3, 7, 12]) / 12) if i else f, sd)) * decay(sd, sd * .3, .004), t0 + .02, .4)
        place(out, nz(air(d * .7)) * env(d * .7, [(0, 0), (.08, 1), (d * .7, 0)], 1.5), .05, .28)
    elif sh == 'LANCE':
        d = L(1.1); out = zeros(d)
        place(out, whoosh(.3, .12, .055, 500, 6500, 1.0), 0, .85)
        place(out, nz(hit(d - .1)), .1, 1)
        place(out, nz(tone(f * 1.5, d - .12)) * env(d - .12, [(0, 0), (.02, 1), (d - .12, 0)], 1.2), .12, .55)
        place(out, nz(air(d * .6)) * swell(d * .6, .2), .12, .3)
    elif sh == 'CONE':
        d = L(1.05); out = zeros(d)
        place(out, nz(air(d)) * env(d, [(0, 0), (.16, 1), (d * .5, .45), (d, 0)]), 0, .85)
        place(out, whoosh(d * .7, .17, .11, 280, 2400, 1.6), 0, .65)
        place(out, nz(hit(d - .07)), .07, .85)
        place(out, nz(tone(f * .75, d * .7)) * swell(d * .7, .2), .1, .32)
    elif sh == 'NOVA':
        n = max(1, min(count, 4)); d = L(1.1) + .5 * (n - 1); out = zeros(d)
        for i in range(n):
            t0 = .5 * i; seg = min(d - t0, 1.05)
            place(out, nz(hit(seg)), t0, 1 - .12 * i)
            place(out, nz(thump(96, 30, seg, .28, .07)), t0, .7)
            ring = nz(air(seg)); ring = vfilt(ring, glide(seg, [(0, 500), (seg * .45, 6500), (seg, 1500)]), 'low', block=512) * env(seg, [(0, 0), (.09, 1), (seg, 0)], 1.5)
            place(out, ring, t0 + .02, .6)
            place(out, nz(tone(f * 2 ** (i * 2 / 12), seg)) * swell(seg, .15), t0 + .04, .38)
    elif sh == 'BURST':
        n = max(1, min(count, 5)); d = L(1.0) + .4 * (n - 1); out = zeros(d)
        for i in range(n):
            t0 = .4 * i; seg = min(d - t0, .9)
            fall = sine(glide(.12, [(0, f * 7), (.12, f * 2.5)]), .12) * env(.12, [(0, 0), (.09, 1), (.12, 0)])
            place(out, fall, t0, .18)
            place(out, nz(hit(seg - .1)), t0 + .1, 1 - .08 * i)
            place(out, nz(S.boom(seg - .1, 72, 26, .28, 2.6)), t0 + .1, .55)
            place(out, nz(air(seg - .14)) * env(seg - .14, [(0, 0), (.06, 1), (seg - .14, 0)], 1.8), t0 + .14, .35)
        place(out, nz(tone(f * .5, d * .6)) * swell(d * .6, .25), .15, .28)
    elif sh == 'CHAIN':
        n = max(3, min(count, 6)); d = L(.75) + .085 * n; out = zeros(d)
        for i in range(n):
            t0 = .085 * i
            place(out, nz(hit(.38)), t0, .9 * .86 ** i)
            place(out, nz(tone(f * 2 ** ([0, 3, 5, 7, 10, 12][i] / 12), .5)) * decay(.5, .13, .003), t0, .55)
        place(out, nz(air(d * .8)) * swell(d * .8, .3), 0, .3)
    elif sh == 'DASH':
        d = L(.9); out = zeros(d)
        place(out, whoosh(d, .2, .1, 320, 3800, 1.2), 0, 1)
        place(out, nz(air(d * .8)) * swell(d * .8, .3), .05, .55)
        place(out, nz(hit(d - .26)), .26, .75)
        place(out, nz(tone(f, d * .5)) * swell(d * .5, .35), .2, .28)
    elif sh == 'BLINK':
        d = L(.95); out = zeros(d)
        suck = hp(noise(.2), 900) * (tt(.2) / .2) ** 3
        place(out, nz(suck), 0, .5)
        place(out, nz(thump(420, 58, .2, .04, .014)), .2, .75)
        place(out, whoosh(.34, .14, .06, 500, 4200), .16, .55)
        place(out, nz(hit(d - .34)), .34, .85)
        place(out, nz(tone(f * 2, d - .36)) * env(d - .36, [(0, 0), (.02, 1), (d - .36, 0)], 1.3), .36, .4)
        place(out, nz(air(d * .5)) * swell(d * .5, .4), .3, .28)
    elif sh == 'SELF':
        d = L(1.3); out = zeros(d)
        place(out, nz(hit(.6)), .02, .5)
        for i, r in enumerate([1, 1.5, 2]):
            sd = d - .12 * i
            place(out, nz(tone(f * r, sd)) * env(sd, [(0, 0), (sd * .42, 1), (sd, 0)], 1.2), .12 * i, .7 - .15 * i)
        ris = nz(air(d)); ris = vfilt(ris, glide(d, [(0, 500), (d * .6, 5500), (d, 2500)]), 'low', block=512) * swell(d, .5)
        place(out, ris, 0, .6)
    elif sh == 'ZONE':
        d = L(1.55); t = tt(d); out = zeros(d)
        place(out, nz(hit(.9)), 0, .8)
        pul = nz(air(d)) * (.55 + .45 * np.sin(2 * np.pi * g.uniform(2.6, 4.4) * t)) * env(d, [(0, 0), (.25, 1), (d * .75, .7), (d, 0)])
        place(out, pul, 0, .75)
        place(out, nz(tone(f * .5, d)) * swell(d, .35), .08, .55)
        place(out, nz(sine(f * .25 if f * .25 > 38 else f * .5, d)) * swell(d, .3), 0, .3)
    elif sh == 'SUMMON':
        d = L(1.58); out = zeros(d)
        rev = nz(air(.5)) * (tt(.5) / .5) ** 2.4
        place(out, rev, 0, .65)
        place(out, nz(hit(d - .46)), .46, .95)
        place(out, nz(thump(88, 28, .9, .3, .08)), .46, .7)
        call = summon_call(summon, d); call = call[:n_(d - .5)]
        place(out, nz(call) * env(len(call) / SR, [(0, 0), (.05, 1), (len(call) / SR * .8, .8), (len(call) / SR, 0)]), .5, .6)
        place(out, nz(tone(f, d - .5)) * swell(d - .5, .2), .48, .3)
    elif sh == 'TRAP':
        d = L(.8); out = zeros(d)
        for i, t0 in enumerate([0, .11, .2]): place(out, nz(S.click(2100 + 500 * i, .004, .7)), t0, .75)
        place(out, nz(air(d - .2)) * env(d - .2, [(0, 0), (.04, 1), (d - .2, 0)], 2), .2, .5)
        place(out, nz(tone(f * 2, d - .28)) * env(d - .28, [(0, 0), (.01, 1), (d - .28, 0)], 1.6), .28, .5)
        place(out, nz(thump(150, 60, .25, .06, .02)), .2, .4)
    else:  # FORM
        d = L(1.62); t = tt(d); out = zeros(d); T = d * .68
        ris = nz(air(d)); ris = vfilt(ris, glide(d, [(0, 250), (T, 6000), (d, 1200)]), 'low', block=512) * env(d, [(0, 0), (T, 1), (d, 0)], 1.7)
        place(out, ris, 0, .75)
        place(out, nz(C.tex_bone(d, 9, .08, T - .06, .65, (500, 1900))), 0, .35)
        place(out, nz(hit(d - T)), T, 1)
        place(out, nz(S.boom(d - T, 66, 22, .3, 3)), T, .8)
        place(out, nz(tone(f * .5, d)) * env(d, [(0, 0), (T, 1), (d, 0)], 1.5), 0, .5)
    if accent is not None:
        a = accent(len(out) / SR)
        t0 = {'SUMMON': .08, 'FORM': len(out) / SR * .68, 'BLINK': .34, 'TRAP': .3, 'LANCE': .1}.get(sh, .02)
        place(out, nz(a), t0, .4)
    if second is not None:
        sec = EL[second][1](min(.7, len(out) / SR * .7))
        place(out, nz(sec) * swell(len(sec) / SR, .25), .06, .3)
    sn, wet = SPACE[el]
    out = verb(out, sn, wet, 130)
    if cap and not (sh in ('NOVA', 'BURST') and count > 1) and len(out) > n_(cap):  # only repeating waves may outlast a cast
        out = out[:n_(cap)].copy(); k = n_(.32); out[-k:] *= np.linspace(1, 0, k) ** 2
    return out


# ------------------------------------------------------------------ which spell gets what

WORDS = [('storm', ('lightning', 'stormcaller', 'thunder')), ('fire', ('fire', 'flame', 'burn', 'sunfire', 'witchfire', 'wildfire')),
         ('frost', ('frost', 'ice', 'icicle', 'winter', 'blizzard', 'avalanche', 'frozen', 'polar', 'rime', 'glacial')),
         ('plague', ('plague', 'poison', 'rot', 'contagion', 'wasp', 'swarm', 'venom')), ('blood', ('blood', 'sanguine', 'crimson', 'hemorrhage', 'exsang')),
         ('thorn', ('thorn', 'root', 'bark', 'leaves', 'bramble')), ('shadow', ('shadow', 'vanish', 'smoke', 'veil', 'night')),
         ('powder', ('powder', 'round', 'shot', 'keg', 'bomb', 'mine', 'turret')), ('moon', ('moon', 'lunar', 'star', 'howl')),
         ('sun', ('holy', 'dawn', 'smite', 'consecrate', 'seraph', 'angel', 'radiant', 'sanctuary')), ('grave', ('grave', 'bone', 'skull', 'death', 'catacomb', 'barrow')),
         ('arcane', ('arcane', 'glyph', 'sigil', 'time', 'transmute', 'elemental'))]


def keyed(sid):
    g = seed_of(sid)
    return 110 * 2 ** (int(g.integers(-4, 10)) / 12), float(g.uniform(.86, 1.14))


def elements_for(s):
    primary = LINE_EL[s['line']]
    text = (s['id'] + ' ' + s['name']).lower()
    second = None
    for el, words in WORDS:
        if any(w in text for w in words):
            if el == 'storm': return 'storm', primary if primary != 'storm' else None
            if el == 'fire': return 'fire', primary
            if el != primary: second = el
            break
    if second is None and 'burn' in s['effects']: second = 'fire'
    if second is None and 'bleed' in s['effects'] and primary != 'blood': second = 'blood'
    return primary, second


ART_SHAPE = {'ATTACK': 'BURST', 'FORM': 'FORM', 'BUFF': 'SELF', 'CONTROL': 'ZONE', 'SUMMON': 'SUMMON', 'TRAP': 'TRAP'}
ART_EL = {1: 'blood', 2: 'rage', 3: 'sun'}
ART_HINT = {'hemorrhage_lance': ('blood', 'LANCE'), 'crimson_nova': ('blood', 'NOVA'), 'bat_form': ('shadow', 'FORM'), 'mist_form': ('shadow', 'FORM'),
            'nightwing_form': ('blood', 'FORM'), 'direwolf_form': ('rage', 'FORM'), 'warden_form': ('sun', 'FORM')}


def make_skill(sid, s):
    f, st = keyed(sid)
    el, second = elements_for(s)
    count = int(float(s['nums'][2])) if len(s['nums']) > 2 else 1
    acc = ACC.get(s['school'])
    return lambda v: cue(el, s['shape'], f * (1, 1.06, .94)[v % 3], count, acc, s['summon'], st * (1, 1.04, .96)[v % 3], second)


def make_art(sid, a):
    f, st = keyed(sid)
    text = (a['id'] + ' ' + a['name']).lower()
    if a['id'] in ART_HINT: el, sh = ART_HINT[a['id']]
    else:
        el = ART_EL[a['pact']]
        for e, words in WORDS:
            if any(w in text for w in words): el = e; break
        sh = ART_SHAPE[a['kind']]
        d = a['desc'].lower()
        if a['kind'] == 'ATTACK':
            sh = 'LANCE' if ' line' in d or 'bolt' in d or 'shot' in d else 'DASH' if ('dash' in d or 'leap' in d) else 'CONE' if 'ahead' in d else 'NOVA' if ('around' in d or 'nearby' in d) else 'BURST'
    summon = 'wolf' if 'wolf' in text or 'pack' in text else 'bat' if 'bat' in text else ''
    return lambda v: cue(el, sh, f * (1, 1.06, .94)[v % 3], 1, None, summon, st * (1, 1.04, .96)[v % 3], None)


INNATE_SHAPES = ['NOVA', 'DASH', 'ZONE', 'SELF', 'BURST']
INNATE_EL = {1: ['blood', 'shadow', 'hex', 'blood', 'grave'], 2: ['rage', 'moon', 'frost', 'thorn', 'rune'], 3: ['sun', 'storm', 'arcane', 'sun', 'fire']}
SIG = [('CONE', 1, acc_blade), ('BURST', 2, acc_hiss), ('BOLT', 1, acc_wet), ('CONE', 1, acc_bone), ('DASH', 1, acc_punch), ('SUMMON', 1, acc_howl),
       ('SELF', 1, acc_drum), ('BURST', 1, acc_bells), ('BOLT', 1, acc_chime), ('LANCE', 1, acc_gun), ('BOLT', 4, acc_bells), ('BLINK', 1, acc_blade)]


def register(add):
    by_id = {s['id']: s for s in META['spells']}
    arts = {a['id']: a for a in META['arts']}
    ids = json.loads((Path(__file__).parent / 'sound_ids.json').read_text(encoding='utf8'))['skill']
    for sid in ids:
        if sid in by_id: fn = make_skill(sid, by_id[sid])
        else: fn = make_art(sid, arts[sid])
        add('skill.' + sid, fn, 2, 'shot', cls='cast')
    for p, els in INNATE_EL.items():
        for i, el in enumerate(els):
            f, st = keyed(f'innate.{p}.{i}')
            add(f'innate.{p}.{i}', (lambda v, el=el, i=i, f=f, st=st: cue(el, INNATE_SHAPES[i], f * (1, 1.06)[v], 1, None, '', st, None)), 2, 'shot', cls='cast')
    for i, (sh, n, acc) in enumerate(SIG):
        f, st = keyed(f'signature.{i}')
        add(f'signature.{i}', (lambda v, el=LINE_EL[i], sh=sh, n=n, acc=acc, f=f, st=st: cue(el, sh, f * (1, 1.06)[v], n, acc, 'wolf' if sh == 'SUMMON' else '', st, None)), 2, 'shot', cls='cast')
    for p, el, acc in [(1, 'shadow', None), (2, 'rage', acc_howl), (3, 'sun', acc_shield)]:
        add(f'change.{p}', (lambda v, el=el, acc=acc: cue(el, 'FORM', 130, 1, acc, '', 1.3, {'shadow': 'blood', 'rage': 'grave', 'sun': 'powder'}[el], cap=0)), 1, 'shot', cls='transform')
