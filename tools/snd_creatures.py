"""Creature voices: one timbre model per kind of body, one trait row per creature.

A creature is (model, f0, tract, tags). The model decides how the sound is *made* (formant-filtered glottal
source for a humanoid, a low-rate pulse train for a growl, resonant bone clicks for a skeleton, wet bubbles
and smears for flesh, wingbeats and chirps for a bat, stick-slip grind for stone, ...) and the action
decides the attitude and envelope: ambient (idle), hurt (sharp onset, pitch jump), death (fall, collapse),
and for bosses warning and spawn. f0 and tract (vocal tract length ratio; below 1 is a bigger animal) give
each individual a place in the pitch/formant space, and the tags add the things that make that creature
itself: armour, thorns, ice, glass, a bow, gas, a censer, a bell.
"""
import numpy as np
from scipy import signal

from snd_core import *
import snd_core as C

# id: (model, f0 Hz, tract, tags)
FIEND = {
    'thorn_stalker': ('wolf', 92, .95, 'thorn'), 'mourner': ('wraith', 300, 1.05, 'sob'), 'blood_leech': ('flesh', 130, 1.0, 'suck'),
    'ivory_ghoul': ('ghoul', 108, .95, 'bone'), 'glass_wraith': ('wraith', 430, 1.1, 'glass'), 'cinder_imp': ('fire', 540, 1.2, 'imp'),
    'spire_gargoyle': ('stone', 140, .8, 'stone wing'), 'frost_wight': ('ghoul', 96, .95, 'ice'), 'ash_revenant': ('skel', 100, .9, 'ash hollow'),
    'dune_flagellant': ('human', 112, 1.0, 'whip chain moan'), 'feral_vampire': ('vamp', 215, 1.0, ''), 'wild_werewolf': ('wolf', 76, .88, ''),
    'ghoul': ('ghoul', 112, 1.0, ''), 'vampire_bat': ('bat', 0, 1, ''), 'zealot_hunter': ('human', 106, 1.0, 'armor'),
    'wendigo': ('ghoul', 56, .72, 'wind antler'), 'wailing_spirit': ('wraith', 370, 1.1, ''), 'plague_zombie': ('ghoul', 102, .98, 'wet cough'),
    'bloated_corpse': ('ghoul', 82, .85, 'gas wet'), 'grave_knight': ('skel', 86, .85, 'armor sword'), 'crypt_archer': ('skel', 120, 1.0, 'bow'),
    'briar_hound': ('hound', 190, 1.0, 'thorn'), 'rose_widow': ('vamp', 255, 1.12, 'whisper petal'), 'willow_wretch': ('stone', 70, .8, 'wood'),
    'tear_moth': ('moth', 0, 1, 'tear'), 'drowned_sailor': ('ghoul', 88, .9, 'water'), 'gore_manta': ('flesh', 160, 1.0, 'wing'),
    'ossuary_brute': ('brute', 50, .78, 'bone'), 'bone_chorister': ('monk', 190, 1.0, 'bone choir'), 'shard_dancer': ('wraith', 520, 1.2, 'glass fast'),
    'glass_heron': ('bird', 520, 1.0, 'glass heron'), 'ember_toad': ('fire', 90, .9, 'toad'), 'fen_wisp': ('fire', 600, 1.2, 'wisp'),
    'obsidian_sentinel': ('stone', 58, .68, 'obsidian'), 'spire_harpy': ('bird', 1000, 1.0, 'harpy'), 'rime_wraith': ('wraith', 335, 1.0, 'ice'),
    'winter_hound': ('hound', 150, 1.0, 'ice'), 'ice_ghoul': ('ghoul', 102, 1.0, 'ice crack'), 'frozen_knight': ('skel', 82, .85, 'armor ice'),
    'salt_husk': ('ghoul', 96, 1.0, 'dry salt'), 'crystal_scorpion': ('insect', 0, 1, 'crystal'), 'dune_scarab': ('insect', 0, 1, 'scarab'),
    'censer_monk': ('monk', 108, 1.0, 'censer'), 'charnel_crow': ('bird', 470, 1.0, 'crow'), 'pit_butcher': ('brute', 45, .75, 'cleaver wet'),
    'gore_crawler': ('flesh', 95, .9, 'crawl'), 'sinew_flayer': ('flesh', 230, 1.0, 'sinew hiss'), 'vein_spinner': ('insect', 0, 1, 'spider'),
    'clot_golem': ('flesh', 52, .7, 'golem'), 'lantern_angler': ('flesh', 120, 1.0, 'sonar'), 'echo_wretch': ('ghoul', 132, 1.1, 'echo'),
    'feral_scout': ('vamp', 245, 1.15, 'quick'), 'feral_brute': ('brute', 60, .8, ''), 'vampire_matriarch': ('vamp', 172, 1.05, 'regal'),
    'young_werewolf': ('wolf', 122, 1.05, 'young'), 'scarred_werewolf': ('wolf', 63, .85, 'rasp'), 'packlord_werewolf': ('wolf', 47, .75, 'howl'),
    'gravedigger': ('human', 92, .95, 'shovel'), 'swamp_ghoul': ('ghoul', 92, .95, 'bog wet'), 'plague_doctor': ('human', 132, 1.05, 'mask glass'),
    'plague_hulk': ('brute', 42, .72, 'wet'), 'zealot_marksman': ('human', 116, 1.0, 'breath'), 'zealot_pyrebearer': ('human', 96, .92, 'fire armor'),
    'crypt_arbalist': ('skel', 112, 1.0, 'crossbow'), 'pyre_archer': ('skel', 106, 1.0, 'fire bow'), 'grave_champion': ('skel', 70, .78, 'armor sword big'),
    'grave_herald': ('skel', 96, .9, 'horn armor'),
    'mirror_double': ('wraith', 430, 1.1, 'glass'), 'ferryman': ('ghoul', 88, .9, 'water'), 'mist_weaver': ('wraith', 300, 1.05, 'sob'),
    'lantern_moth': ('moth', 0, 1, 'lantern'), 'silver_stag': ('monk', 190, 1.0, 'bone choir'),
}


def has(sp, tag): return tag in sp['tags']


def spec(cid):
    m, f0, tr, tags = FIEND[cid]
    return dict(id=cid, model=m, f0=f0, tract=tr, tags=set(tags.split()))


def _pick(g, a, b): return g.uniform(a, b)


# ------------------------------------------------------------------ small shared pieces

def _huff(d, t0, dur, fc=900, level=1.0, bw=1.5):
    """A breath through the nose or mouth; the pitch of its band says how big the chest is."""
    out = zeros(d)
    x = vfilt(noise(dur), np.interp(tt(dur), [0, dur], [fc * 1.4, fc * .8]), 'band', bw) * env(dur, [(0, 0), (dur * .25, 1), (dur, 0)])
    place(out, nz(x), t0, level)
    return out


def _echo(x, taps=((.13, .35), (.27, .18)), shift=0):
    y = x.copy()
    for dt, g in taps:
        place(y, lp(x, 2500), dt, g)
    return y


def _body_fall(d, t0, size=1.0, armor=False, bone=False):
    out = zeros(d)
    place(out, C.thud(.6, 0, 95 / size, 36, .2 * size, 1.0), t0)
    if armor:
        place(out, C.tex_clank(.5, 7, 0, .22, (400, 1500), .08, 1.2), t0, .6)
    if bone:
        place(out, C.tex_bone(.5, 9, 0, .3, 1.0, (500, 2000)), t0, .5)
    return out


# ------------------------------------------------------------------ beasts: wolf, hound, brute

def m_beast(sp, act):
    g = R(); f = sp['f0']; tr = sp['tract']; tg = sp['tags']; kind = sp['model']
    big = kind == 'brute'
    if act == 'ambient':
        d = g.uniform(1.0, 1.8)
        pace = 3.0 if big else 4.5
        rate = glide(d, [(0, f * .42), (d * .35, f * .6), (d * .75, f * .5), (d, f * .38)]) * wob(d, pace, .06)
        keys = [(0, 'o'), (d * .3, 'aw'), (d * .65, 'a'), (d, 'u')]
        core = pulse_voice(rate, d, keys, tr * .95, 1.0, jitter=.14 if big else .1, shimmer=.4, glottal_lp=1800 if big else 2400, fry=.3)
        tone = voice(f * glide(d, [(0, .8), (d * .5, 1.0), (d, .75)]), d, [(0, 'o'), (d * .5, 'aw'), (d, 'u')], vib=.015, jitter=.03, breath=.2, shift=tr, sub=.9, rough=.5, rough_rate=30, tilt=.95)
        cl = lp(np.abs(core), 40); cl /= cl.max() + 1e-9
        turb = aspirate(d, [(0, 'o'), (d * .5, 'aw'), (d, 'u')], tr, 1.8) * (.25 + .75 * cl)
        gate = .55 + .45 * drift(d, 5)
        x = (nz(core) * .9 + nz(tone) * .5 + nz(turb) * .55) * gate
        x *= env(d, [(0, 0), (.14, 1), (d * .7, .8), (d, 0)])
        out = zeros(d); place(out, x, 0)
        place(out, _huff(d, 0, .14, 1600 * tr, .35), 0)           # a sniff before the growl
        place(out, _huff(d, d - .3, .28, 700 * tr, .35), 0)       # and the breath out after it
        if has(sp, 'howl') and g.random() < .6:                  # the packlord answers with a short howl
            hd = .9; hf = glide(hd, [(0, f * 4), (.25, f * 6.2), (hd * .8, f * 5.9), (hd, f * 4.2)]) * wob(hd, 5.2, .02)
            h = voice(hf, hd, [(0, 'u'), (.4, 'o'), (hd, 'u')], vib=.01, breath=.3, shift=.9 * tr) * env(hd, [(0, 0), (.15, 1), (hd * .8, .8), (hd, 0)])
            out2 = zeros(d + hd); out2[:len(out)] += out; place(out2, nz(h), d * .35, .6); out = out2
        if has(sp, 'thorn'): out = out + .5 * fit(nz(C.tex_bone(d, 8, .1, d - .2, 1.0, (900, 3200), (14, 28), (.002, .006), .8)), len(out) / SR) * .35
        if has(sp, 'rasp'): out = out + .35 * fit(nz(hp(am_noise(d, 11, .8, 3200, 1.5), 1500)), len(out) / SR) * env(len(out) / SR, [(0, 0), (.2, 1), (d, .5), (len(out) / SR, 0)])
        if has(sp, 'ice'): out = out + .25 * fit(nz(C.tex_ice(d, 0, d, 25, 4000, 9000)), len(out) / SR)
        if has(sp, 'bone'): out = out + .4 * fit(nz(C.tex_bone(d, 5, .2, d - .3, 1.0, (400, 1200))), len(out) / SR)
        if has(sp, 'wet'): out = out + .35 * fit(nz(lp(C.tex_wet(d, 12, 90, 400), 1500)), len(out) / SR)
        return out
    if act == 'hurt':
        d = g.uniform(.3, .45) * (1.15 if big else 1.0)
        k = 2.6 if kind == 'wolf' else (1.9 if big else 3.0)
        curve = glide(d, [(0, f * k * .8), (.035, f * k * 1.35), (.14, f * k), (d, f * k * .55)])
        cry = voice(curve, d, [(0, 'a'), (d * .4, 'e'), (d, 'o')], vib=.02, jitter=.03, breath=.6, shift=tr, rough=.35, rough_rate=34, tilt=.85)
        fry = pulse_voice(glide(d, [(0, f * .9), (d, f * .5)]), d, [(0, 'a'), (d, 'o')], tr, 1.0, jitter=.15)
        bark = vfilt(noise(d), 1700 * tr, 'band', 1.5) * decay(d, .035, .001)
        x = nz(cry) * .9 + nz(fry) * .45 + nz(bark) * .5
        x = shape(x, 1.8) * env(d, [(0, 0), (.006, 1), (d * .35, .75), (d, 0)], 1.2)
        out = zeros(d); place(out, x, 0)
        if has(sp, 'wet'): place(out, nz(lp(C.tex_wet(.3, 6, 150, 700), 1800)), .03, .4)
        if has(sp, 'bone'): place(out, nz(C.tex_bone(.3, 4, 0, .15, .8, (500, 1800))), 0, .35)
        if has(sp, 'cleaver'): place(out, nz(metal(rng_f(g, 700, 1100), .3, .1, 4)), 0, .35)
        return out
    # death
    d = g.uniform(1.4, 2.1) * (1.15 if big else 1.0)
    k = 2.2 if kind != 'brute' else 1.5
    curve = glide(d, [(0, f * k), (.25, f * k * 1.15), (d * .55, f * .95), (d, f * .38)])
    cry = voice(curve, d, [(0, 'a'), (d * .3, 'aw'), (d * .6, 'o'), (d, 'u')], vib=.03, vrate=3.4, jitter=.04, breath=.55, shift=tr, rough=.5, rough_rate=28, tilt=.9, sub=.5)
    fry = pulse_voice(glide(d, [(0, f * .6), (d, f * .25)]), d, [(0, 'a'), (d * .5, 'o'), (d, 'u')], tr, 1.0, jitter=.2, shimmer=.45)
    x = (nz(cry) * .8 + nz(fry) * .6) * env(d, [(0, 0), (.04, 1), (d * .55, .7), (d * .9, .25), (d, 0)])
    x = vfilt(x, glide(d, [(0, 5200), (d, 420)]), 'low', block=512)
    out = zeros(d + .5); out[:len(x)] += x
    place(out, _huff(d + .5, d * .55, d * .4, 600 * tr, .4), 0)
    place(out, _body_fall(d + .5, d * .82, 1.0 / tr), 0, .75)
    if has(sp, 'ice'): place(out, nz(C.tex_ice(.8, 0, .6, 30, 3000, 8000)), d * .8, .35)
    if has(sp, 'bone'): place(out, nz(C.tex_bone(.6, 10, 0, .4, 1.0, (400, 1500))), d * .75, .5)
    return out


def rng_f(g, a, b): return g.uniform(a, b)


def m_hound(sp, act):
    g = R(); f = sp['f0']; tr = sp['tract']; tg = sp['tags']
    if act == 'ambient':
        d = g.uniform(.9, 1.5)
        out = zeros(d)
        nb = int(g.integers(1, 3))
        tk = .05
        for _ in range(nb):
            bd = g.uniform(.12, .18)
            cur = glide(bd, [(0, f * 1.2), (.03, f * 1.7), (bd, f * .95)])
            b = voice(cur, bd, [(0, 'a'), (bd * .5, 'aw'), (bd, 'o')], vib=.01, jitter=.04, breath=.9, shift=tr, rough=.4, tilt=.8)
            b = shape(b + .6 * nz(vfilt(noise(bd), 1500 * tr, 'band', 1.4)) * decay(bd, .04, .001), 2) * env(bd, [(0, 0), (.004, 1), (bd * .6, .5), (bd, 0)])
            place(out, nz(b), tk, .9 * g.uniform(.8, 1))
            tk += bd + g.uniform(.1, .22)
        sn = pulse_voice(glide(d, [(0, 48), (d, 38)]), d, [(0, 'a'), (d, 'u')], tr, 1.2, jitter=.15) * env(d, [(0, 0), (.3, .5), (d - .1, 0)])
        out += .18 * nz(fit(sn, d)) * .6
        if has(sp, 'thorn'): out += .3 * nz(C.tex_bone(d, 6, 0, d - .1, 1.0, (1000, 3500), (10, 24), (.002, .005), .8)) * .5
        if has(sp, 'ice'): out += .22 * nz(C.tex_ice(d, 0, d, 20, 4000, 9500))
        return out
    if act == 'hurt':
        d = g.uniform(.25, .4)
        cur = glide(d, [(0, f * 3.2), (.03, f * 4.6), (.15, f * 3.4), (d, f * 2.4)]) * wob(d, 24, .03)
        x = voice(cur, d, [(0, 'a'), (d * .3, 'e'), (d, 'i')], vib=.02, jitter=.03, breath=.4, shift=1.05 * tr, rough=.15, maxf=7000, tilt=.7)
        x = shape(x, 1.6) * env(d, [(0, 0), (.005, 1), (d * .4, .8), (d, 0)], 1.2)
        return x
    d = g.uniform(1.0, 1.6)
    cur = glide(d, [(0, f * 3.4), (.2, f * 4.2), (d * .6, f * 3.0), (d, f * 1.3)]) * wob(d, 5.5, .04)
    x = voice(cur, d, [(0, 'a'), (d * .4, 'e'), (d, 'o')], vib=.04, jitter=.04, breath=.6, shift=1.05 * tr, rough=.2, tilt=.8)
    x *= env(d, [(0, 0), (.03, 1), (d * .5, .8), (d * .85, .25), (d, 0)])
    x = vfilt(x, glide(d, [(0, 6000), (d, 800)]), 'low', block=512)
    out = zeros(d + .4); out[:len(x)] += x
    place(out, _body_fall(d + .4, d * .85, .5), 0, .5)
    return out


# ------------------------------------------------------------------ the dead that moan

def m_ghoul(sp, act):
    g = R(); f = sp['f0']; tr = sp['tract']; tg = sp['tags']
    wet = has(sp, 'wet') or has(sp, 'water') or has(sp, 'bog')
    if act == 'ambient':
        d = g.uniform(1.2, 2.1)
        cur = glide(d, [(0, f * .95), (d * .3, f * 1.1), (d * .65, f * .92), (d, f * .72)]) * wob(d, 3.1, .025) * (1 + .03 * drift(d, 4))
        vw = [(0, 'u'), (d * .3, 'o'), (d * .65, 'aw'), (d, 'u')]
        m = voice(cur, d, vw, vib=.04, vrate=3.3, jitter=.05, breath=.55, shift=.9 * tr, sub=.35, rough=.35, rough_rate=22, tilt=1.0, maxf=3600)
        fr = pulse_voice(cur * .22, d, vw, tr, 1.1, jitter=.2, shimmer=.45, glottal_lp=1500)
        ra = aspirate(d, vw, tr, 1.7) * (.35 + .65 * np.clip(.5 + .5 * np.sin(2 * np.pi * (5.5 + g.uniform(-1, 1)) * tt(d)), 0, 1))
        x = (nz(m) * .8 + nz(fr) * .4 + nz(ra) * .5) * env(d, [(0, 0), (d * .25, 1), (d * .7, .85), (d, 0)])
        x = lp(x, 2800)
        out = zeros(d); place(out, x, 0)
        if wet: place(out, nz(lp(C.tex_wet(d, 9, 90, 380, (.012, .05), (.4, 1.0), d * .25, d * .9), 1400)), 0, .5)
        if has(sp, 'cough') and g.random() < .6:
            place(out, _huff(.16, 0, .16, 1200, 1.0) * 1.2 + nz(pulse_voice(np.full(n_(.16), 70.0), .16, 'a', tr, 1.0)) * .4, d * .55, .6)
        if has(sp, 'gas'):
            bd = .35; b = pulse_voice(glide(bd, [(0, 38), (bd, 20)]), bd, 'u', tr * .8, 1.2, jitter=.2) * env(bd, [(0, 0), (.04, 1), (bd, 0)])
            place(out, nz(b) * .9 + .4 * nz(vfilt(noise(bd), 500, 'band', 1.2)) * env(bd, [(0, 0), (.1, 1), (bd, 0)]), d * .55, .8)
        if has(sp, 'ice'): place(out, nz(C.tex_ice(d, 0, d, 18, 3500, 8500)), 0, .3); out = hp(out, 80)
        if has(sp, 'dry') or has(sp, 'salt'): place(out, nz(hp(am_noise(d, 14, .9), 2500)) * env(d, [(0, 0), (.3, 1), (d, 0)]), 0, .25)
        if has(sp, 'echo'): out = _echo(out, ((.16, .38), (.34, .2)))
        if has(sp, 'wind'):
            w = vfilt(pink(d), glide(d, [(0, 500), (d * .5, 900), (d, 600)]), 'band', 1.2) * env(d, [(0, .2), (d * .5, 1), (d, .2)])
            out = out + .5 * nz(w)
        if has(sp, 'bone'): place(out, nz(C.tex_bone(d, 5, .1, d * .8, 1.0, (500, 1500))), 0, .22)
        return out
    if act == 'hurt':
        d = g.uniform(.3, .5)
        cur = glide(d, [(0, f * 1.15), (.05, f * 1.6), (d, f * .8)])
        x = voice(cur, d, [(0, 'a'), (d * .5, 'aw'), (d, 'o')], vib=.04, jitter=.06, breath=.5, shift=.95 * tr, rough=.4, tilt=.9)
        x = shape(x + .5 * nz(pulse_voice(cur * .3, d, 'a', tr, 1.0, jitter=.2)), 1.8) * env(d, [(0, 0), (.01, 1), (d * .4, .7), (d, 0)], 1.2)
        out = zeros(d); place(out, x, 0)
        if wet: place(out, nz(lp(C.tex_wet(.3, 6, 120, 600), 1500)), .02, .5)
        if has(sp, 'ice'): place(out, nz(C.tex_ice(.4, 0, .2, 40, 3000, 9000)), 0, .5); place(out, nz(crack(.02, 3800, 2, .003)), 0, .6)
        if has(sp, 'dry'): place(out, nz(hp(noise(.1), 3000) * decay(.1, .02, .001)), 0, .4)
        if has(sp, 'bone'): place(out, nz(C.tex_bone(.3, 3, 0, .1, 1.0, (500, 1500))), 0, .4)
        return out
    d = g.uniform(1.4, 2.2)
    cur = glide(d, [(0, f * 1.2), (d * .25, f * 1.0), (d * .7, f * .55), (d, f * .3)])
    x = voice(cur, d, [(0, 'a'), (d * .3, 'aw'), (d * .6, 'o'), (d, 'u')], vib=.05, jitter=.06, breath=.7, shift=.9 * tr, sub=.4, rough=.4, tilt=1.0)
    ra = aspirate(d, [(0, 'a'), (d, 'u')], tr, 1.6) * env(d, [(0, .2), (d * .5, 1), (d, 0)])
    x = (nz(x) * .8 + nz(ra) * .5) * env(d, [(0, 0), (.05, 1), (d * .5, .6), (d * .9, .2), (d, 0)])
    x = vfilt(x, glide(d, [(0, 3800), (d, 350)]), 'low', block=512)
    out = zeros(d + .5); out[:len(x)] += x
    if wet: place(out, nz(lp(C.tex_wet(d, 10, 80, 300, (.02, .07), (.3, .9), d * .3, d * .95), 1200)), 0, .6)
    place(out, _body_fall(d + .5, d * .8, 1.0 / tr, bone=has(sp, 'bone')), 0, .6)
    if has(sp, 'ice'): place(out, nz(C.tex_ice(.9, 0, .7, 40, 2500, 8000)), d * .78, .45)
    if has(sp, 'gas'): place(out, nz(vfilt(noise(1.2), glide(1.2, [(0, 1500), (1.2, 400)]), 'band', 1.2)) * env(1.2, [(0, 0), (.1, 1), (1.2, 0)]), d * .6, .35)
    return out


# ------------------------------------------------------------------ vampires, humans

def m_vamp(sp, act):
    g = R(); f = sp['f0']; tr = sp['tract']; tg = sp['tags']
    sib = lambda d, fc=5600: vfilt(noise(d), glide(d, [(0, fc * .85), (d * .5, fc), (d, fc * .8)]), 'band', 1.2)
    if act == 'ambient':
        d = g.uniform(1.0, 1.7)
        syl = np.clip(.5 + .5 * np.sin(2 * np.pi * g.uniform(4, 6.5) * tt(d) + g.uniform(0, 6)), 0, 1) ** .7
        h = sib(d) * (.45 + .55 * syl) + .5 * aspirate(d, [(0, 'a'), (d * .5, 'e'), (d, 'o')], tr, 1.6) * (.5 + .5 * syl)
        vo = voice(glide(d, [(0, f), (d * .4, f * 1.12), (d, f * .88)]), d, [(0, 'o'), (d * .5, 'e'), (d, 'o')], vib=.02, jitter=.025, breath=.5, shift=tr, rough=.15, tilt=1.3, maxf=3500)
        if has(sp, 'regal'):
            vo = vo + .7 * voice(glide(d, [(0, f * 1.5), (d, f * 1.33)]), d, 'o', vib=.012, breath=.2, shift=tr, tilt=1.4, maxf=3000)
        if has(sp, 'whisper'):
            out0 = zeros(d); place(out0, nz(C.tex_whisper(d, 0, d, 1.0, tr)), 0); h = h * .5 + 1.5 * out0
        x = (nz(h) * .9 + nz(vo) * (.55 if has(sp, 'regal') else .35) * np.clip(np.sin(np.pi * tt(d) / d), 0, 1) ** .8) * env(d, [(0, 0), (d * .2, 1), (d * .75, .85), (d, 0)])
        if has(sp, 'quick'): x = x * (1 + .6 * np.sin(2 * np.pi * 12 * tt(d))) / 1.6
        out = zeros(d); place(out, x, 0)
        if has(sp, 'hiss'): place(out, nz(S.sinew(d, 3, .05, d - .4)), 0, .35)
        if has(sp, 'petal'): place(out, nz(C.tex_ice(d, 0, d, 8, 3500, 7500)), 0, .12)
        return out
    if act == 'hurt':
        d = g.uniform(.3, .5)
        cur = glide(d, [(0, f * 2.0), (.04, f * 3.4), (.2, f * 2.6), (d, f * 1.7)]) * wob(d, 22, .02)
        x = voice(cur, d, [(0, 'a'), (d * .3, 'e'), (d, 'i')], vib=.02, jitter=.04, breath=.8, shift=1.05 * tr, rough=.5, rough_rate=40, maxf=7500, tilt=.75)
        x = (nz(x) * .85 + nz(sib(d, 6500)) * .55 * decay(d, .12, .002)) * env(d, [(0, 0), (.008, 1), (d * .45, .7), (d, 0)], 1.2)
        return shape(x, 1.7)
    d = g.uniform(1.4, 2.0)
    cur = glide(d, [(0, f * 2.2), (.3, f * 3.4), (d * .55, f * 2.2), (d, f * .8)]) * wob(d, 6.5, .035)
    x = voice(cur, d, [(0, 'a'), (d * .3, 'e'), (d * .6, 'i'), (d, 'o')], vib=.04, jitter=.05, breath=.75, shift=1.05 * tr, rough=.5, rough_rate=34, maxf=7000, tilt=.8)
    sb = sib(d, 5200) * env(d, [(0, .2), (d * .5, 1), (d, .1)])
    x = (nz(x) * .8 + nz(sb) * .5) * env(d, [(0, 0), (.05, 1), (d * .55, .8), (d * .9, .2), (d, 0)])
    x = vfilt(x, glide(d, [(0, 7500), (d, 700)]), 'low', block=512)
    out = zeros(d + .4); out[:len(x)] += x
    place(out, _body_fall(d + .4, d * .88, .55), 0, .4)
    if has(sp, 'regal'):
        ch = lp(formant_pad([hz('D3'), hz('A3')], d * .7, 'o', 2, 8, .1, .5), 2500)
        place(out, nz(ch), d * .3, .45)
    return out


def m_human(sp, act):
    g = R(); f = sp['f0']; tr = sp['tract']; tg = sp['tags']
    arm = has(sp, 'armor')
    if act == 'ambient':
        d = g.uniform(.9, 1.6)
        out = zeros(d)
        place(out, _huff(d, 0, .22, 1400, 1.0, 1.2), .02)                 # breath in through the teeth
        cur = glide(.5, [(0, f * 1.0), (.2, f * 1.18), (.5, f * .9)])
        mum = voice(cur, .5, [(0, 'u'), (.2, 'a'), (.5, 'o')], vib=.012, jitter=.03, breath=.4, shift=tr, rough=.2, tilt=1.1, maxf=3500) * env(.5, [(0, 0), (.06, 1), (.3, .8), (.5, 0)])
        place(out, nz(mum), d * .3, .8 if has(sp, 'moan') or has(sp, 'breath') is False else .6)
        if has(sp, 'moan'):
            m2 = voice(glide(.8, [(0, f * 1.4), (.3, f * 1.7), (.8, f * 1.0)]), .8, 'o', vib=.04, breath=.6, shift=tr, rough=.2) * env(.8, [(0, 0), (.15, 1), (.8, 0)])
            place(out, nz(m2), d * .4, .5)
        if arm: place(out, nz(C.tex_clank(.9, 5, 0, .7, (500, 1800), .05)), .1, .35); place(out, nz(C.tex_chain(.6, 0, .5, 7)), .3, .25)
        if has(sp, 'chain'): place(out, nz(C.tex_chain(1.0, 0, .9, 12, (1600, 3600))), .05, .4)
        if has(sp, 'shovel'): place(out, nz(metal(rng_f(g, 900, 1300), .4, .1, 3)), d * .6, .3)
        if has(sp, 'fire'): place(out, nz(C.tex_crackle(d, 40, 1000, 5000)), 0, .3)
        if has(sp, 'mask'): out = lp(out, 2400); place(out, nz(glass(rng_f(g, 3500, 5000), .08)), d * .5, .25)
        if has(sp, 'breath'): place(out, _huff(d, d * .55, .35, 900, 1.0), 0, .4)
        return out
    if act == 'hurt':
        d = g.uniform(.25, .42)
        cur = glide(d, [(0, f * 1.15), (.04, f * 1.6), (.12, f * 1.35), (d, f * .85)])
        x = voice(cur, d, [(0, 'a'), (d * .4, 'aw'), (d, 'o')], vib=.015, jitter=.035, breath=.55, shift=tr, rough=.25, tilt=.95, maxf=4500)
        x = nz(x) * env(d, [(0, 0), (.006, 1), (d * .35, .8), (d, 0)], 1.2)
        out = zeros(d); place(out, shape(x, 1.5), 0); place(out, _huff(d, 0, .06, 2500, 1.0), 0, .6)
        if arm: place(out, nz(C.tex_clank(.3, 3, 0, .1, (600, 1600), .06)), 0, .45)
        if has(sp, 'mask'): out = lp(out, 2800)
        if has(sp, 'fire'): place(out, nz(C.tex_crackle(.3, 60, 1500, 6000)), 0, .3)
        return out
    d = g.uniform(1.2, 1.9)
    cur = glide(d, [(0, f * 1.35), (d * .2, f * 1.2), (d * .6, f * .8), (d, f * .5)])
    x = voice(cur, d, [(0, 'a'), (d * .4, 'aw'), (d * .75, 'o'), (d, 'u')], vib=.04, jitter=.05, breath=.65, shift=tr, rough=.3, tilt=1.0, maxf=4000)
    x = nz(x) * env(d, [(0, 0), (.04, 1), (d * .5, .7), (d * .85, .2), (d, 0)])
    x = vfilt(x, glide(d, [(0, 4500), (d, 500)]), 'low', block=512)
    out = zeros(d + .8); out[:len(x)] += x
    place(out, _huff(d + .8, d * .6, .3, 800, 1.0), 0, .5)
    place(out, _body_fall(d + .8, d * .85, 1.0, armor=arm), 0, .8)
    if has(sp, 'chain'): place(out, nz(C.tex_chain(.8, 0, .6, 14)), d * .85, .4)
    if has(sp, 'mask'): out = lp(out, 2800); place(out, nz(glass(rng_f(g, 3000, 4500), .15)), d * .9, .3)
    if has(sp, 'fire'): place(out, nz(C.tex_crackle(1.4, 50, 900, 5000, t0=0)), d * .6, .3)
    return out


# ------------------------------------------------------------------ skeletons and armour

def m_skel(sp, act):
    g = R(); f = sp['f0']; tr = sp['tract']; tg = sp['tags']
    arm = has(sp, 'armor'); big = has(sp, 'big')
    sz = 1 / tr
    fb = (500 * tr ** .5, 2200 * tr ** .5)
    if act == 'ambient':
        d = g.uniform(.9, 1.7)
        cl = C.tex_bone(d, int(g.integers(5, 11)), .04, d - .15, g.uniform(.6, 1.0), fb, (5, 14), (.003, .011), .65)
        hollow = aspirate(d, [(0, 'o'), (d, 'u')], tr * .9, 2.0) * env(d, [(0, 0), (d * .35, 1), (d * .8, .5), (d, 0)])
        hollow = bp(hollow, 520 * tr, 1.4)
        tone = sine(glide(d, [(0, f * 1.7), (d, f * 1.55)]), d) * env(d, [(0, 0), (d * .3, 1), (d, 0)]) * .6
        x = nz(cl) * .85 + nz(hollow) * .5 + nz(tone) * .12
        out = zeros(d); place(out, x, 0)
        if arm: place(out, nz(C.tex_clank(d, int(g.integers(3, 6)), .1, d - .3, (420, 1500) if not big else (260, 900), .09)), 0, .45); place(out, nz(C.tex_chain(d, 0, d * .8, 6)), 0, .22)
        if has(sp, 'sword'): place(out, nz(metal(rng_f(g, 1900, 2400), .5, .2, 6)), d * .6, .22)
        if has(sp, 'ice'): place(out, nz(C.tex_ice(d, 0, d, 14, 3500, 8000)), 0, .3)
        if has(sp, 'fire'): place(out, nz(C.tex_crackle(d, 30, 900, 4500)), 0, .35)
        if has(sp, 'ash'): place(out, nz(hp(noise(d), 2500) * (.4 + .6 * np.abs(lp(noise(d), 12)))), 0, .15)
        if has(sp, 'bow') or has(sp, 'crossbow'):
            if has(sp, 'bow'):
                tw = ks(rng_f(g, 160, 240), .55, .995)
                place(out, nz(tw), d * .5, .4)
            else:
                for i in range(6): place(out, nz(crack(.012, 1800 + i * 220, 2, .002)), .1 + i * .06 + d * .3, .35)
        if has(sp, 'horn'):
            hn = S.horn(glide(1.0, [(0, hz('F2')), (1.0, hz('F2') * .97)]), 1.0, .2, .6, 1.0, .004)
            place(out, nz(hn), d * .2, .45); out = out + 0
        return out
    if act == 'hurt':
        d = g.uniform(.25, .4)
        out = zeros(d)
        place(out, nz(crack(.04, 3300, 2, .004)), 0, .8)
        place(out, nz(C.tex_bone(d, int(g.integers(5, 9)), .005, .22, .6, fb, (6, 16), (.003, .009), .7)), 0, .8)
        if arm: place(out, nz(C.tex_clank(d, 4, 0, .12, (450, 1600) if not big else (250, 800), .08)), 0, .7)
        place(out, nz(C.thud(.3, 0, 140 / sz, 70, .06, 1.0, 0)), 0, .35)
        if has(sp, 'ice'): place(out, nz(C.tex_ice(d, 0, .15, 50, 3000, 9000)), 0, .4)
        return out
    d = g.uniform(1.0, 1.6)
    out = zeros(d)
    n = int(g.integers(16, 26))
    t0, t1 = .02, d * .75
    cl = C.tex_bone(d, n, t0, t1, .45, fb, (5, 14), (.003, .011), .65, (.2, 1))     # each click closer than the last: the bounce of a falling heap
    place(out, nz(cl), 0, .9)
    place(out, nz(C.thud(.8, 0, 120 / sz, 45, .16 * sz, 1.0, .1)), d * .12, .85)
    place(out, nz(C.thud(.8, 0, 90 / sz, 40, .22 * sz, 1.0, .1)), d * .45, .5)
    if arm:
        place(out, nz(C.tex_clank(d, int(g.integers(8, 14)), .0, d * .7, (350, 1500) if not big else (200, 900), .1, .6)), 0, .85)
        place(out, nz(C.tex_chain(d, .05, d * .6, 12)), 0, .3)
    if has(sp, 'ice'): place(out, nz(C.tex_ice(d, 0, d * .8, 30, 3000, 9000)), .1, .4)
    if has(sp, 'fire'): place(out, nz(C.tex_crackle(d, 25, 900, 4500, t0=0, t1=d * .6)), 0, .3)
    hs = aspirate(d, [(0, 'a'), (d, 'o')], tr, 2) * env(d, [(0, 0), (d * .15, 1), (d * .7, .2), (d, 0)])
    place(out, nz(bp(hs, 450 * tr, 1.6)), 0, .3)
    return out


def ks(f, d, damp=.996, bright=.5):
    """Karplus-Strong plucked string: a delay line with a two-point average in the feedback loop."""
    N = int(round(SR / f))
    a = np.zeros(N + 2); a[0] = 1; a[N] = -damp * (1 - bright / 2) ; a[N + 1] = -damp * bright / 2
    ex = np.zeros(n_(d)); burst = noise(N / SR); ex[:N] = lp(burst, 6000) if len(burst) <= len(ex) else 0
    return signal.lfilter([1.0], a, ex)


# ------------------------------------------------------------------ wraiths and spirits

def m_wraith(sp, act):
    g = R(); f = sp['f0']; tr = sp['tract']; tg = sp['tags']
    glassy = has(sp, 'glass'); icy = has(sp, 'ice'); sob = has(sp, 'sob')
    if act == 'ambient':
        d = g.uniform(1.4, 2.4)
        cur = glide(d, [(0, f * .96), (d * .45, f * 1.1), (d, f * .9)]) * wob(d, 4.6, .02) * (1 + .015 * drift(d, 3))
        vw = [(0, 'u'), (d * .4, 'o'), (d * .75, 'i'), (d, 'u')]
        if sob:
            parts = zeros(d); tk = .05
            for i in range(int(g.integers(2, 4))):
                sd = g.uniform(.28, .4)
                sc = glide(sd, [(0, f * 1.1), (.1, f * 1.3), (sd, f * .85)])
                s = voice(sc, sd, [(0, 'o'), (sd, 'a')], vib=.03, breath=.6, shift=1.05 * tr, rough=.15, tilt=1.1) * env(sd, [(0, 0), (.04, 1), (sd * .6, .6), (sd, 0)])
                place(parts, nz(s), tk, .8)
                place(parts, _huff(d, 0, .1, 2400, 1.0) * .5, tk + sd, 1)   # the catch of breath between sobs
                tk += sd + g.uniform(.12, .22)
            core = parts
        else:
            core = voice(cur, d, vw, vib=.025, vrate=4.6, jitter=.02, breath=.35, shift=1.05 * tr, tilt=1.2, maxf=4200)
            core = core + .5 * voice(cur * 1.004 * 2 ** (7 / 1200), d, vw, vib=.03, breath=.25, shift=1.1 * tr, tilt=1.4, maxf=4200)
        br = aspirate(d, vw, tr, 1.8, 300) * (.5 + .5 * drift(d, 2.5))
        sh = sum(np.sin(phase(cur * m * (1 + .002 * drift(d, 1.3)), d)) * (.5 + .5 * drift(d, 1.0 + k * .3)) for k, m in enumerate([3, 5]))
        x = (nz(core) * .8 + nz(br) * .55 + nz(sh) * .08) * env(d, [(0, 0), (d * .35, 1), (d * .75, .8), (d, 0)], 1.3)
        out = zeros(d); place(out, x, 0)
        if glassy:
            for _ in range(int(g.integers(3, 7))): place(out, nz(glass(f * g.choice([3, 4, 5.4, 6.6]) * g.uniform(.98, 1.02), .35)), g.uniform(0, d * .85), g.uniform(.15, .4))
        if icy: place(out, nz(C.tex_ice(d, 0, d, 14, 3500, 9500)), 0, .3); out = out * .8
        return verb(out, 'crypt', .4, 150)
    if act == 'hurt':
        d = g.uniform(.3, .55)
        cur = glide(d, [(0, f * 1.4), (.08, f * 2.6), (d, f * 1.6)]) * wob(d, 28, .015)
        x = voice(cur, d, [(0, 'a'), (d * .4, 'i'), (d, 'e')], vib=.02, jitter=.03, breath=.8, shift=1.1 * tr, rough=.15, maxf=7500, tilt=.8)
        x = nz(x) * env(d, [(0, 0), (.015, 1), (d * .4, .7), (d, 0)], 1.2)
        out = zeros(d); place(out, x, 0)
        if glassy: place(out, nz(C.tex_ice(.4, 0, .25, 60, 3500, 10000)), 0, .6); place(out, nz(glass(f * 4.7, .25)), 0, .3)
        if icy: place(out, nz(C.tex_ice(.4, 0, .25, 60, 3000, 9000)), 0, .5)
        return verb(out, 'booth', .25, 150)
    d = g.uniform(1.4, 2.2)
    cur = glide(d, [(0, f * 1.4), (d * .3, f * 1.7), (d * .65, f * .9), (d, f * .5)]) * wob(d, 5.3, .03)
    vw = [(0, 'a'), (d * .35, 'o'), (d * .7, 'u'), (d, 'u')]
    x = voice(cur, d, vw, vib=.04, jitter=.03, breath=.6, shift=1.05 * tr, tilt=1.1, maxf=5000)
    ra = aspirate(d, vw, tr, 1.8, 300)
    x = (nz(x) * .8 + nz(ra) * .55) * env(d, [(0, 0), (.06, 1), (d * .5, .7), (d * .9, .15), (d, 0)])
    x = vfilt(x, glide(d, [(0, 6000), (d, 500)]), 'low', block=512)
    out = zeros(d); place(out, x, 0)
    sp_ = C.tex_ice(d, 0, d, 40, 3500, 9500) if (icy or glassy) else zeros(d)
    if icy or glassy: place(out, nz(sp_) * env(d, [(0, 0), (d * .5, 1), (d, 0)]), 0, .45)
    else: place(out, nz(C.tex_whisper(d, 0, d * .8, 1.0, 1.0)), d * .2, .35)
    return verb(out, 'crypt', .45, 150)


# ------------------------------------------------------------------ flyers and crawlers

def chirp(f0, f1, d, curve=1.2, hard=0):
    t = tt(d)
    f = f1 + (f0 - f1) * (1 - t / d) ** curve
    x = np.sin(phase(f, d) + 1.5 * np.sin(phase(f * 1.5, d))) + .3 * np.sin(2 * phase(f, d))
    return x * np.sin(np.pi * np.clip(t / d, 0, 1)) ** .6


def m_bat(sp, act):
    g = R()
    if act == 'ambient':
        d = g.uniform(.9, 1.5)
        out = zeros(d)
        tk = .02
        while tk < d - .25:
            cd = g.uniform(.03, .07)
            f0 = g.uniform(6500, 9500); f1 = g.uniform(3600, 5200)
            place(out, nz(chirp(f0, f1, cd)), tk, g.uniform(.5, 1))
            tk += cd + g.uniform(.05, .18)
        place(out, nz(C.tex_flap(d, .05, d - .1, g.uniform(10, 15), 650, 1.0)), 0, .65)
        sq = voice(glide(.12, [(0, 3000), (.12, 3800)]), .12, 'i', vib=0, breath=.4, shift=2.4, tilt=.5, maxf=9000) * env(.12, [(0, 0), (.01, 1), (.12, 0)])
        place(out, nz(sq), d * g.uniform(.2, .6), .4)
        return out
    if act == 'hurt':
        d = g.uniform(.2, .32)
        f = glide(d, [(0, 2500), (.03, 4800), (d, 3000)]) * wob(d, 40, .04)
        x = voice(f, d, 'i', vib=0, jitter=.05, breath=.5, shift=2.2, rough=.4, maxf=10000, tilt=.55)
        x = shape(x, 1.6) * env(d, [(0, 0), (.004, 1), (d * .5, .6), (d, 0)])
        out = zeros(d); place(out, nz(x), 0); place(out, nz(chirp(8800, 5000, .04)), .0, .5)
        return out
    d = g.uniform(1.0, 1.5)
    out = zeros(d)
    tk = 0.02; cd = .06
    while tk < d * .7:
        place(out, nz(chirp(rng_f(g, 8000, 9500) * (1 - .45 * tk / d), 3500 * (1 - .4 * tk / d), cd)), tk, .8 * (1 - tk / d))
        tk += cd + .05 + tk * .35
    place(out, nz(C.tex_flap(d, 0, d * .6, 14 - 8 * 1, 600, 1)) * env(d, [(0, 1), (d * .6, .2), (d, 0)]), 0, .6)
    place(out, nz(C.thud(.3, 0, 600, 140, .02, 1.0, .5)), d * .72, .5)
    return out


def m_bird(sp, act):
    g = R(); f = sp['f0']; tg = sp['tags']
    crow = has(sp, 'crow'); harpy = has(sp, 'harpy'); heron = has(sp, 'heron')
    def caw(d, f0, amp=1.0):
        cur = glide(d, [(0, f0 * 1.08), (d * .3, f0 * 1.15), (d, f0 * .75)])
        src = pulse_voice(cur * 1.0, d, [(0, 'a'), (d * .5, 'aw'), (d, 'o')], .85, 1.0, jitter=.06, shimmer=.35, glottal_lp=4500)
        asp = aspirate(d, [(0, 'a'), (d, 'aw')], .85, 1.6) * .5
        return shape(nz(src) + .5 * nz(asp), 2) * env(d, [(0, 0), (.01, 1), (d * .6, .7), (d, 0)]) * amp
    if act == 'ambient':
        d = g.uniform(1.0, 1.6)
        out = zeros(d)
        if crow:
            tk = .05
            for _ in range(int(g.integers(2, 4))):
                cd = g.uniform(.22, .36); place(out, nz(caw(cd, f * g.uniform(.9, 1.1))), tk, g.uniform(.7, 1)); tk += cd + g.uniform(.12, .3)
            place(out, nz(C.tex_flap(d, .0, .4, 9, 400)), d * .6, .2)
        elif harpy:
            cur = glide(d, [(0, f * 1.1), (d * .3, f * 1.5), (d * .6, f * 1.3), (d, f * .9)]) * wob(d, 8, .04)
            x = voice(cur, d, [(0, 'a'), (d * .5, 'e'), (d, 'a')], vib=.04, jitter=.05, breath=.6, shift=1.1, rough=.45, rough_rate=45, maxf=8000, tilt=.75)
            place(out, nz(x) * env(d, [(0, 0), (.1, 1), (d * .7, .8), (d, 0)]), 0, 1)
            place(out, nz(C.tex_flap(d, .1, d * .8, 6, 350)), 0, .35)
        else:  # glass heron: a clear reedy call over a glass ring
            cd = .6; cur = glide(cd, [(0, f * 1.0), (.1, f * 1.25), (cd, f * .8)])
            x = voice(cur, cd, [(0, 'a'), (cd, 'e')], vib=.02, breath=.5, shift=1.2, rough=.3, maxf=7000, tilt=.8) * env(cd, [(0, 0), (.04, 1), (cd, 0)])
            place(out, nz(x), .05, .8)
            for k in (3.1, 5.7): place(out, nz(glass(f * k, .4)), .12, .22)
        return out
    if act == 'hurt':
        d = g.uniform(.2, .35)
        out = zeros(d)
        if crow: place(out, nz(caw(d, f * 1.3)), 0, 1)
        elif harpy: place(out, nz(voice(glide(d, [(0, f * 1.4), (.04, f * 2.2), (d, f * 1.3)]), d, 'e', vib=0, breath=.7, shift=1.15, rough=.5, maxf=9000, tilt=.7) * env(d, [(0, 0), (.006, 1), (d, 0)])), 0, 1)
        else:
            place(out, nz(voice(glide(d, [(0, f * 1.6), (d, f * 1.0)]), d, 'e', breath=.6, shift=1.25, rough=.3, maxf=9000) * env(d, [(0, 0), (.008, 1), (d, 0)])), 0)
            place(out, nz(C.tex_ice(.3, 0, .15, 60, 3000, 10000)), 0, .5)
        return out
    d = g.uniform(1.0, 1.5)
    out = zeros(d)
    cur = glide(d, [(0, f * 1.5), (d * .35, f * 1.7), (d, f * .5)]) * wob(d, 7, .04)
    if crow: x = caw(d * .6, f * 1.1); tail = pulse_voice(glide(d, [(0, f * .5), (d, f * .2)]), d, 'o', .9, 1) * env(d, [(0, 0), (.2, 1), (d, 0)])
    else:
        x = voice(cur, d, [(0, 'a'), (d * .5, 'e'), (d, 'o')], vib=.05, jitter=.05, breath=.6, shift=1.15, rough=.4, maxf=8000, tilt=.8) * env(d, [(0, 0), (.02, 1), (d * .5, .6), (d, 0)])
        tail = zeros(d)
    place(out, nz(x), 0, 1); place(out, nz(tail) * .3 if crow else tail, 0, 1)
    place(out, nz(C.tex_flap(d, d * .5, d * .4, 7, 380)), 0, .35)
    place(out, nz(C.thud(.3, 0, 250, 80, .04, 1, .2)), d * .85, .5)
    if heron: place(out, nz(C.tex_ice(.8, 0, .7, 60, 2500, 9000)), d * .75, .5)
    return out


def m_insect(sp, act):
    g = R(); tg = sp['tags']
    crys = has(sp, 'crystal'); scar = has(sp, 'scarab'); spid = has(sp, 'spider')
    if act == 'ambient':
        d = g.uniform(.9, 1.6); out = zeros(d)
        if scar:
            buzz = glottal(glide(d, [(0, 190), (d * .5, 240), (d, 200)]) * (1 + .15 * np.sin(2 * np.pi * 70 * tt(d))), d, 6000, .55) * (.6 + .4 * np.sin(2 * np.pi * 90 * tt(d)))
            place(out, nz(bp(buzz, 900, 2.2)) * env(d, [(0, 0), (.15, 1), (d * .7, .8), (d, 0)]), 0, .6)
            place(out, nz(C.tex_chitter(d, .05, d * .8, 30, (2500, 5500), 1.0, .003)), 0, .6)
        elif crys:
            place(out, nz(C.tex_chitter(d, .0, d * .9, 26, (3500, 7000), 1.0, .002)), 0, .7)
            for _ in range(int(g.integers(3, 6))): place(out, nz(glass(g.uniform(2800, 6500), .22)), g.uniform(0, d * .8), g.uniform(.15, .4))
            place(out, nz(C.tex_bone(d, 6, .05, d * .8, 1.0, (1500, 3000), (12, 28), (.002, .005), .8)), 0, .3)
        else:  # spinner
            place(out, nz(C.tex_chitter(d, .0, d * .7, 18, (1800, 3600), 1.0, .005)), 0, .6)
            for _ in range(int(g.integers(2, 4))): place(out, nz(ks(g.uniform(600, 1400), .5, .993, .7)), g.uniform(0, d * .7), g.uniform(.25, .5))
            place(out, nz(aspirate(d, [(0, 'i'), (d, 'e')], 1.3, 2) * env(d, [(0, 0), (d * .5, 1), (d, 0)])), 0, .15)
        return out
    if act == 'hurt':
        d = g.uniform(.2, .34); out = zeros(d)
        place(out, nz(bp(noise(d), 5200, 1.2) * decay(d, .06, .001)), 0, .7)
        place(out, nz(C.tex_chitter(d, 0, d * .8, 60, (2500, 6500), 1.0, .002)), 0, .8)
        if crys: place(out, nz(glass(g.uniform(2500, 4000), .25)), 0, .5); place(out, nz(C.tex_ice(.3, 0, .15, 50, 3000, 9000)), 0, .4)
        place(out, nz(crack(.02, 3000, 2, .002)), 0, .5)
        return out
    d = g.uniform(.9, 1.4); out = zeros(d)
    tk = 0.02; rate = 45.0
    while tk < d * .75:
        place(out, nz(crack(.02, g.uniform(2500, 5500), 1.2, .003)), tk, 1 - tk / d); tk += 1 / rate; rate *= .96
    place(out, nz(C.tex_bone(d, 7, 0, d * .5, 1.0, (1500, 3500), (8, 20), (.002, .006), .7)), d * .45, .5)
    place(out, nz(C.thud(.4, 0, 300, 90, .05, 1, .3)), d * .6, .5)
    if crys: place(out, nz(C.tex_ice(d, 0, d * .7, 50, 2500, 9000)), d * .1, .45)
    return out


def m_moth(sp, act):
    g = R()
    if act == 'ambient':
        d = g.uniform(1.0, 1.7); out = zeros(d)
        place(out, nz(C.tex_flap(d, 0, d, g.uniform(16, 24), 1500, 1.0, .3)), 0, .35)
        for _ in range(int(g.integers(3, 6))): place(out, nz(chime(g.uniform(3500, 6500) if not has(sp, 'tear') else g.uniform(2000, 3600), .5, .14)), g.uniform(.05, d * .8), g.uniform(.2, .5))
        place(out, nz(aspirate(d, [(0, 'i'), (d, 'u')], 1.4, 2.0, 2000) * env(d, [(0, 0), (d * .5, 1), (d, 0)])), 0, .2)
        return verb(out, 'room', .25)
    if act == 'hurt':
        d = g.uniform(.2, .35); out = zeros(d)
        place(out, nz(hp(noise(d), 3500) * decay(d, .05, .002)), 0, .6)
        place(out, nz(chirp(7000, 4500, .06)), 0, .7)
        place(out, nz(C.tex_flap(d, 0, d, 28, 1800)), 0, .4)
        return out
    d = g.uniform(1.0, 1.5); out = zeros(d)
    place(out, nz(C.tex_flap(d, 0, d * .8, 20, 1400, 1.0, .4)) * env(d, [(0, 1), (d * .8, .15), (d, 0)]), 0, .55)
    for i in range(5): place(out, nz(chime(4200 * .84 ** i, .8, .25)), i * .11, .45 * (1 - i * .12))
    place(out, nz(C.thud(.2, 0, 400, 180, .02, 1, .2)), d * .78, .3)
    return verb(out, 'room', .3)


# ------------------------------------------------------------------ constructs: stone, wood, obsidian

def m_stone(sp, act):
    g = R(); f = sp['f0']; tr = sp['tract']; tg = sp['tags']
    wood = has(sp, 'wood'); obs = has(sp, 'obsidian')
    sz = 1 / tr
    if act == 'ambient':
        d = g.uniform(1.1, 2.0); out = zeros(d)
        if wood:
            imp = zeros(d); tk = .05
            while tk < d - .2:
                r = np.interp(tk, [0, d * .5, d], [g.uniform(25, 45), g.uniform(70, 110), 30]); imp[int(tk * SR)] += g.uniform(.5, 1); tk += 1 / r * g.uniform(.8, 1.2)
            cr = sum(gn * reson(imp, fq * g.uniform(.9, 1.1) * tr ** -.3, q) for fq, gn, q in [(190, 1, 18), (430, .8, 22), (880, .5, 25), (1700, .25, 30)])
            place(out, nz(cr) * env(d, [(0, 0), (d * .2, 1), (d * .8, .7), (d, 0)]), 0, .85)
            sg = voice(glide(d, [(0, f), (d * .5, f * 1.15), (d, f * .85)]), d, [(0, 'u'), (d * .5, 'o'), (d, 'u')], vib=.03, breath=.7, shift=.8, rough=.4, tilt=1.1) * env(d, [(0, 0), (d * .4, 1), (d, 0)])
            place(out, nz(lp(sg, 1400)), 0, .5)
        else:
            place(out, nz(C.tex_grind(d, 0, d, (60 * tr ** .5, 220 * tr ** .5), 2500 if not obs else 4200)), 0, .8)
            gr = pulse_voice(glide(d, [(0, 17), (d, 14)]), d, [(0, 'u'), (d, 'o')], tr * .6, 1.2, jitter=.2, glottal_lp=900) * env(d, [(0, 0), (d * .3, 1), (d, 0)])
            place(out, nz(gr), 0, .6)
            if obs:
                for _ in range(int(g.integers(2, 4))): place(out, nz(modes([(g.uniform(900, 2400), 1, .5), (g.uniform(2600, 5000), .5, .3)], .8)), g.uniform(0, d * .7), .2)
            if has(sp, 'wing'): place(out, nz(C.tex_flap(d, .1, d * .7, 5, 220)), 0, .4)
        return out
    if act == 'hurt':
        d = g.uniform(.3, .5); out = zeros(d)
        if wood:
            place(out, nz(crack(.04, 1800, 2.5, .004)), 0, .7)
            place(out, nz(reson(noise(.2) * decay(.2, .03, .0005), 360 * tr ** .3, 12)), 0, 1)
            place(out, nz(S.sinew(d, 2, 0, .15)), 0, .4)
        else:
            place(out, nz(crack(.03, 2500 if not obs else 4200, 2, .003)), 0, .6)
            place(out, nz(C.thud(.4, 0, 160 / sz, 60, .05 * sz, 1.0, 0)), 0, .8)
            for _ in range(10): place(out, nz(reson(noise(.03) * decay(.03, g.uniform(.003, .01), .0005), g.uniform(700, 4000), g.uniform(3, 7))), g.uniform(.01, .25), g.uniform(.2, .7))
            if obs: place(out, nz(modes([(g.uniform(1000, 2200), 1, .25), (g.uniform(2800, 4400), .5, .15)], .4)), 0, .4)
        place(out, nz(lp(voice(glide(d, [(0, f * 1.3), (d, f * .8)]), d, 'o', breath=.7, shift=.8, rough=.5), 1500)) * env(d, [(0, 0), (.02, 1), (d, 0)]), 0, .5)
        return out
    d = g.uniform(1.3, 2.0); out = zeros(d + .6)
    place(out, nz(lp(brown(d), 150 * tr ** .5) * env(d, [(0, .3), (d * .4, 1), (d, 0)])), 0, .6)
    place(out, nz(C.tex_grind(d, 0, d * .7, (50 * tr ** .5, 200 * tr ** .5), 2500)), 0, .6)
    for _ in range(18): place(out, nz(reson(noise(.03) * decay(.03, g.uniform(.003, .01), .0005), g.uniform(500, 3500), g.uniform(3, 7))), g.uniform(.0, d * .9) ** 1.0, g.uniform(.2, .6))
    place(out, nz(C.thud(.8, 0, 90 / sz, 28, .3 * sz, 1.0, .1)), d * .55, 1.0)
    if wood: place(out, nz(S.sinew(d, 5, 0, d * .5)), 0, .4)
    if obs: place(out, nz(modes([(g.uniform(900, 1800), 1, 1.0), (g.uniform(2400, 3600), .6, .6), (g.uniform(4200, 6400), .3, .4)], 1.6)), d * .55, .4)
    return out


# ------------------------------------------------------------------ flesh and gore

def m_flesh(sp, act):
    g = R(); f = sp['f0']; tr = sp['tract']; tg = sp['tags']
    golem = has(sp, 'golem'); sz = 1 / tr
    if act == 'ambient':
        d = g.uniform(1.0, 1.8); out = zeros(d)
        gur = pulse_voice(glide(d, [(0, f * .22), (d * .5, f * .3), (d, f * .2)]), d, [(0, 'u'), (d * .5, 'o'), (d, 'u')], tr * .9, 1.4, jitter=.25, shimmer=.5, glottal_lp=1200)
        place(out, nz(gur) * env(d, [(0, 0), (d * .3, 1), (d, 0)]), 0, .6)
        place(out, nz(lp(C.tex_wet(d, int(d * 14), f * .8, f * 5, (.01, .045), (.3, 1.1), 0, d - .1), 3500)), 0, .75)
        for k in range(int(g.integers(2, 4))): place(out, tex_squelch_(d, g.uniform(0, d - .5), g.uniform(.25, .5), g.uniform(300, 700)), 0, .5)
        if has(sp, 'suck'):
            sd = .5; su = vfilt(noise(sd), glide(sd, [(0, 400), (sd, 2600)]), 'band', 1.5) * env(sd, [(0, 0), (sd * .8, 1), (sd, 0)], 1.5)
            place(out, nz(su), d * .4, .6); place(out, nz(bubble(900, .01, 1.5)), d * .4 + sd, .6)
        if has(sp, 'wing'): place(out, nz(C.tex_flap(d, .05, d * .8, 4.5, 260, 1.0, .2)), 0, .55)
        if has(sp, 'hiss'): place(out, nz(vfilt(noise(d), 5200, 'band', 1.2) * env(d, [(0, 0), (d * .4, 1), (d, 0)])), 0, .35); place(out, nz(S.sinew(d, 4, .05, d - .4)), 0, .5)
        if has(sp, 'crawl'): place(out, nz(C.tex_wet(d, 8, 90, 260, (.03, .07), (.2, .6), 0, d)), 0, .4); place(out, nz(C.tex_bone(d, 5, .1, d * .8, 1.0, (600, 1600), (6, 12), (.003, .008), .5)), 0, .3)
        if has(sp, 'sonar'):
            for k in range(2): place(out, nz(sine(glide(.35, [(0, 1700), (.35, 1100)]), .35) * decay(.35, .12, .003)), .1 + k * .55, .3)
        if golem: place(out, nz(C.tex_grind(d, 0, d, (45, 150), 900)), 0, .35)
        return out
    if act == 'hurt':
        d = g.uniform(.25, .45); out = zeros(d)
        place(out, nz(lp(noise(.15), 2400) * decay(.15, .03, .001)), 0, .8)
        place(out, nz(lp(C.tex_wet(.3, 12, f * 1.0, f * 6, (.008, .03), (.4, 1.4), 0, .2), 4000)), 0, .7)
        sq = voice(glide(d, [(0, f * 2.0), (.04, f * 3.0), (d, f * 1.6)]), d, [(0, 'a'), (d, 'e')], breath=.7, shift=tr, rough=.5, maxf=5000) * env(d, [(0, 0), (.008, 1), (d * .5, .6), (d, 0)])
        place(out, nz(sq), 0, .6)
        place(out, C.thud(d, 0, 110 / sz, 50, .05, 1, 0), 0, .4)
        return out
    d = g.uniform(1.0, 1.7); out = zeros(d + .4)
    x = voice(glide(d, [(0, f * 2.0), (d * .3, f * 1.7), (d, f * .5)]), d, [(0, 'a'), (d * .5, 'o'), (d, 'u')], vib=.04, jitter=.06, breath=.7, shift=tr, rough=.5, tilt=1.0)
    x = nz(x) * env(d, [(0, 0), (.04, 1), (d * .6, .6), (d, 0)])
    out[:n_(d)] += vfilt(x, glide(d, [(0, 4500), (d, 400)]), 'low', block=512)
    place(out, nz(C.tex_wet(d + .4, int(14 + d * 12), 80, 500, (.02, .08), (.3, .9), d * .3, d + .3)), 0, .7)
    place(out, nz(lp(noise(.6), 1500) * decay(.6, .1, .003)), d * .6, .55)
    place(out, nz(C.thud(.6, 0, 80 / sz, 30, .2 * sz, 1, 0)), d * .62, .8)
    return out


def tex_squelch_(d, t0, dur, fc):
    return C.tex_squelch(d, t0, dur, fc, g_rate(), .8, 1.0)


def g_rate(): return R().uniform(7, 15)


# ------------------------------------------------------------------ fire things

def m_fire(sp, act):
    g = R(); f = sp['f0']; tr = sp['tract']; tg = sp['tags']
    imp = has(sp, 'imp'); toad = has(sp, 'toad'); wisp = has(sp, 'wisp')
    if act == 'ambient':
        d = g.uniform(1.0, 1.6); out = zeros(d)
        if imp:
            tk = .05
            for _ in range(int(g.integers(3, 6))):
                sd = g.uniform(.07, .12); sc = glide(sd, [(0, f * 1.0), (sd, f * .8)]) * g.uniform(.95, 1.25)
                x = voice(sc, sd, 'i', vib=0, jitter=.04, breath=.4, shift=1.2, rough=.2, maxf=6000, tilt=.8) * env(sd, [(0, 0), (.01, 1), (sd, 0)])
                place(out, nz(x), tk, g.uniform(.6, 1)); tk += sd + g.uniform(.03, .08)
        elif toad:
            tk = .1
            for _ in range(int(g.integers(2, 4))):
                sd = .28
                x = pulse_voice(glide(sd, [(0, f * .9), (sd, f * 1.5)]), sd, [(0, 'o'), (sd, 'u')], tr, 1.0, jitter=.1, glottal_lp=1300, fry=.7) * env(sd, [(0, 0), (.04, 1), (sd, 0)])
                x = x + .6 * reson(x, 520, 9)
                place(out, nz(x), tk, .9); tk += sd + g.uniform(.1, .2)
            place(out, nz(bubble(300, .02, .5)), d * .5, .4)
        else:
            fl = lp(noise(d), 1800) * (.5 + .5 * np.abs(drift(d, 14)))
            place(out, nz(fl), 0, .5)
            place(out, nz(voice(glide(d, [(0, f * .9), (d * .5, f * 1.1), (d, f)]) * wob(d, 7, .04), d, 'a', breath=.8, shift=1.2, tilt=1.3, maxf=4000) * env(d, [(0, 0), (d * .5, .6), (d, 0)])), 0, .35)
            for _ in range(int(g.integers(3, 6))): place(out, nz(chime(g.uniform(3200, 6000), .35, .1)), g.uniform(0, d - .3), .25)
        place(out, nz(C.tex_crackle(d, 40 if not wisp else 18, 1500, 7000)), 0, .5 if not wisp else .3)
        return out
    if act == 'hurt':
        d = g.uniform(.2, .38); out = zeros(d)
        if toad:
            x = pulse_voice(glide(d, [(0, f * 2.2), (d, f * 1.2)]), d, [(0, 'a'), (d, 'o')], tr, 1.0, jitter=.1, glottal_lp=1800) * env(d, [(0, 0), (.01, 1), (d, 0)])
            place(out, nz(x), 0, 1)
        else:
            x = voice(glide(d, [(0, f * 1.3), (.03, f * 2.0), (d, f * 1.2)]), d, [(0, 'a'), (d, 'i')], breath=.5, shift=1.2, rough=.3, maxf=7000, tilt=.75) * env(d, [(0, 0), (.006, 1), (d, 0)])
            place(out, nz(x), 0, .9 if not wisp else .6)
        place(out, nz(C.tex_crackle(d, 140, 1200, 7000)), 0, .7)
        place(out, nz(hp(noise(.12), 2500) * decay(.12, .025, .001)), 0, .5)
        return out
    d = g.uniform(1.0, 1.6); out = zeros(d + .3)
    x = voice(glide(d, [(0, f * 1.4), (d * .3, f * 1.2), (d, f * .4)]), d, [(0, 'a'), (d * .5, 'o'), (d, 'u')], vib=.04, breath=.6, shift=1.1 * tr, rough=.4, maxf=6000) * env(d, [(0, 0), (.03, 1), (d * .6, .5), (d, 0)])
    out[:n_(d)] += vfilt(x, glide(d, [(0, 5500), (d, 500)]), 'low', block=512) * (1 if not wisp else .5)
    place(out, nz(C.tex_crackle(d + .3, 70, 900, 6000, t0=0, t1=d * .8) * env(d + .3, [(0, 1), (d * .8, .3), (d + .3, 0)])), 0, .7)
    place(out, nz(hp(noise(.5), 2500) * decay(.5, .1, .01)), d * .2, .35)
    if wisp:
        for i in range(5): place(out, nz(chime(3600 * .88 ** i, .5, .15)), .05 * i + d * .4, .3)
    return out


# ------------------------------------------------------------------ chanting dead

def m_monk(sp, act):
    g = R(); f = sp['f0']; tr = sp['tract']; tg = sp['tags']
    cen = has(sp, 'censer')
    if act == 'ambient':
        d = g.uniform(1.4, 2.3); out = zeros(d)
        step = [0, 0, 2, 0, -2][:int(g.integers(3, 5))]
        sd = d / len(step); tk = 0
        for s in step:
            fn = f * 2 ** (s / 12)
            x = voice(glide(sd, [(0, fn * .98), (sd * .3, fn), (sd, fn * 1.01)]), sd, [(0, g.choice(['o', 'u', 'a'])), (sd, g.choice(['o', 'u']))], vib=.012, jitter=.015, breath=.45 if cen else .15, shift=tr, tilt=1.2 if cen else 1.0, maxf=3500 if cen else 7000, bws=1.0 if cen else .7)
            if not cen:
                x = x + .7 * voice(glide(sd, [(0, fn * 1.5), (sd, fn * 1.5)]), sd, 'o', breath=.1, shift=1.1, tilt=1.0, maxf=8000, bws=.6)
            place(out, nz(x) * env(sd, [(0, 0), (sd * .15, 1), (sd * .8, .8), (sd, 0)]), tk, 1)
            tk += sd * .95
        if cen:
            place(out, nz(C.tex_chain(d, .0, d, 10, (1800, 3400))), 0, .35)
            place(out, nz(bell(hz('A5'), 1.2, 1.0)), d * .1, .2)
        else:
            place(out, nz(C.tex_bone(d, int(g.integers(4, 8)), .1, d - .2, 1.0, (900, 2600), (10, 24), (.003, .008), .8)), 0, .3)
            for _ in range(2): place(out, nz(glass(f * g.choice([6, 8.4, 11.2]), .5)), g.uniform(0, d * .8), .2)
        return verb(out, 'room', .3)
    if act == 'hurt':
        d = g.uniform(.25, .4)
        cur = glide(d, [(0, f * 1.3), (.05, f * 2.0), (d, f * 1.2)])
        x = voice(cur, d, [(0, 'a'), (d, 'o')], vib=.02, breath=.6 if cen else .3, shift=tr, rough=.2, maxf=5000) * env(d, [(0, 0), (.008, 1), (d * .4, .7), (d, 0)])
        out = zeros(d); place(out, nz(x), 0)
        if cen: place(out, nz(C.tex_chain(d, 0, .15, 7)), 0, .5)
        else: place(out, nz(C.tex_bone(d, 4, 0, .12, 1.0, (700, 2200))), 0, .6); place(out, nz(glass(f * 6, .3)), 0, .3)
        return out
    d = g.uniform(1.5, 2.2); out = zeros(d + .3)
    x = voice(glide(d, [(0, f * 1.4), (d * .4, f * 1.1), (d, f * .5)]), d, [(0, 'a'), (d * .5, 'o'), (d, 'u')], vib=.04, breath=.5, shift=tr, tilt=1.1, maxf=4500)
    x = nz(x) * env(d, [(0, 0), (.06, 1), (d * .6, .6), (d, 0)])
    out[:n_(d)] += vfilt(x, glide(d, [(0, 5000), (d, 500)]), 'low', block=512)
    if cen: place(out, nz(C.tex_chain(d + .3, 0, .6, 16)), d * .6, .45); place(out, nz(bell(hz('A4'), 1.6, 1.4)), d * .65, .35)
    else: place(out, nz(C.tex_bone(d + .3, 14, 0, d * .5, .5, (600, 2200))), d * .4, .6); place(out, nz(glass(f * 6, 1.0)), d * .6, .35)
    place(out, nz(C.thud(.5, 0, 90, 40, .15, 1, .1)), d * .85, .5)
    return verb(out, 'room', .35)


MODELS = {'wolf': m_beast, 'brute': m_beast, 'hound': m_hound, 'ghoul': m_ghoul, 'vamp': m_vamp, 'human': m_human, 'skel': m_skel,
          'wraith': m_wraith, 'bat': m_bat, 'bird': m_bird, 'insect': m_insect, 'moth': m_moth, 'stone': m_stone, 'flesh': m_flesh,
          'fire': m_fire, 'monk': m_monk}


# the room each body sounds in, wet amount, and the high-pass that keeps the rumble clean
SPACE = {'wolf': ('open', .08), 'brute': ('open', .1), 'hound': ('open', .08), 'ghoul': ('crypt', .12), 'vamp': ('room', .1), 'human': ('room', .08),
         'skel': ('crypt', .12), 'wraith': (None, 0), 'bat': ('room', .1), 'bird': ('open', .1), 'insect': ('room', .06), 'moth': (None, 0),
         'stone': ('room', .12), 'flesh': ('room', .1), 'fire': ('room', .08), 'monk': (None, 0)}


def render_fiend(cid, act):
    sp = spec(cid)
    x = MODELS[sp['model']](sp, act)
    sn, w = SPACE[sp['model']]
    if act == 'hurt': sn, w = 'booth', .12
    if sn and w: x = verb(x, sn, w, 150)
    x = np.nan_to_num(x)
    return x
