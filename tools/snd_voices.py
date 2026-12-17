"""Registers and, for bosses and people, designs every creature voice event:
voice.* (67 creatures), lord.0-8.*, sovereign.1-6.*, sentry.*, npc.{vampire,wolf,hunter}.*, guard.*, fiend.* and vampire.feed.
The creature timbre models live in snd_creatures.py. lord.9.*, npc.norse.* and form.bear.* keep their designs in sounds.py.
"""
import numpy as np

import snd_creatures as K
from snd_core import *
import snd_core as C

REUSED = {'mirror_double', 'ferryman', 'mist_weaver', 'lantern_moth', 'silver_stag'}  # Limiar creatures borrow another call (Fiends.voice)
VARIANTS = {'ambient': 2, 'hurt': 3, 'death': 2}


def sp_(model, f0, tract, tags=''):
    return dict(id='_', model=model, f0=f0, tract=tract, tags=set(tags.split()))


# ------------------------------------------------------------------ signatures: what makes a boss that boss

def sig_choir(d, level=1.0):
    ch = lp(formant_pad([hz('D4'), hz('G#4'), hz('A4'), hz('D#5')], d, 'a', 2, 14, d * .3, d * .4, 1.25, 1.8, maxf=6500), 5200)
    out = nz(ch) + .35 * nz(C.tex_ice(d, 0, d, 14, 3500, 9000))
    return nz(out) * level


def sig_bell(d, level=1.0):
    out = zeros(d)
    place(out, nz(bell(hz('F4'), d, d)), 0, 1)
    place(out, nz(lp(C.tex_wet(d, 8, 120, 500, (.02, .06)), 1800)), 0, .3)
    return nz(out) * level


def sig_frost(d, level=1.0):
    w = vfilt(pink(d), glide(d, [(0, 700), (d * .5, 1900), (d, 900)]), 'band', 1.0) * env(d, [(0, 0), (d * .4, 1), (d, 0)])
    return nz(nz(w) + .8 * nz(C.tex_ice(d, 0, d, 28, 3000, 9000))) * level


def sig_brass(d, level=1.0):
    a = S.horn(np.full(n_(d), hz('D3')), d, min(.12, d * .2), d * .5, 1.0, .004)
    b = S.horn(np.full(n_(d), hz('A3')), d, min(.16, d * .25), d * .5, .8, .004, 6)
    out = nz(a) + .6 * nz(b)
    place(out, nz(C.tex_clank(min(d, .6), 5, 0, .3, (450, 1500), .1)), 0, .45)
    return nz(out) * level


def sig_gut(d, level=1.0):
    g = pulse_voice(glide(d, [(0, 34), (d * .4, 24), (d, 17)]), d, [(0, 'o'), (d * .5, 'u'), (d, 'o')], .6, 1.4, jitter=.3, shimmer=.5, glottal_lp=900)
    out = nz(g) * env(d, [(0, 0), (d * .15, 1), (d * .7, .7), (d, 0)]) + .8 * nz(lp(C.tex_wet(d, int(12 * d), 60, 280, (.03, .09), (.3, .9)), 1100))
    return nz(out) * level


def sig_rasp(d, level=1.0):
    x = hp(am_noise(d, 13, .9, 3400, 1.6), 1800) * env(d, [(0, 0), (d * .2, 1), (d, 0)])
    out = nz(x) + .6 * nz(C.tex_bone(d, max(4, int(6 * d)), 0, d * .8, 1.0, (1100, 3000), (10, 22), (.002, .006), .8))
    return nz(out) * level


def sig_pyre(d, level=1.0):
    fl = lp(noise(d), 900) * (.5 + .5 * np.abs(drift(d, 9)))
    out = nz(fl) + .9 * nz(C.tex_crackle(d, 90, 900, 6500)) + .4 * nz(C.tex_chain(d, 0, d * .8, max(6, int(10 * d))))
    return nz(out) * level


def sig_lava(d, level=1.0):
    r = lp(brown(d), 160) * env(d, [(0, .2), (d * .35, 1), (d, .1)])
    fl = vfilt(noise(d), glide(d, [(0, 500), (d * .5, 1400), (d, 450)]), 'low', block=512) * (.45 + .55 * np.abs(drift(d, 7)))
    out = nz(r) + .8 * nz(fl) + .5 * nz(C.tex_crackle(d, 55, 700, 4500)) + .35 * nz(C.tex_wet(d, int(8 * d), 70, 250, (.04, .1), (.3, .8)))
    return nz(out) * level


def sig_void(d, level=1.0):
    sub = sine(glide(d, [(0, 62), (d, 41)]), d) * env(d, [(0, 0), (d * .3, 1), (d, 0)])
    out = .55 * sub + .8 * nz(C.tex_whisper(d, 0, d, 1.0, .9)) + .5 * nz(C.tex_whisper(d, 0, d, 1.0, 1.3))
    rev = lp(noise(d), 2200) * (tt(d) / d) ** 3
    return nz(out + .3 * nz(rev)) * level


def sig_sun(d, level=1.0):
    out = zeros(d)
    for i, nme in enumerate(['D5', 'F#5', 'A5', 'D6']): place(out, nz(chime(hz(nme), d, d * .35)), i * .07, .6)
    place(out, nz(sig_brass(d)), 0, .7)
    return nz(out) * level


def sig_toll(d, level=1.0):
    out = zeros(d)
    place(out, nz(bell(hz('A#3'), d, d * 1.1)), 0, 1)
    place(out, nz(C.tex_chain(d, 0, d * .6, 14, (1400, 3000))), 0, .35)
    return nz(out) * level


def sig_whisper(d, level=1.0):
    out = nz(C.tex_whisper(d, 0, d, 1.0, 1.15)) + .35 * nz(lp(formant_pad([hz('C3'), hz('F#3')], d, 'o', 2, 10, d * .3, d * .4), 1800))
    return nz(out) * level


def sig_pack(d, level=1.0):
    out = zeros(d)
    for i, (f, t0) in enumerate([(300, 0), (365, .12), (248, .22)]):
        hd = d - t0
        cur = glide(hd, [(0, f * .75), (hd * .25, f * 1.25), (hd * .8, f * 1.2), (hd, f * .8)]) * wob(hd, 5 + i * .6, .018)
        x = voice(cur, hd, [(0, 'u'), (hd * .4, 'o'), (hd, 'u')], vib=.012, breath=.35, shift=1.0, tilt=1.3, maxf=3500) * env(hd, [(0, 0), (hd * .2, 1), (hd * .75, .8), (hd, 0)])
        place(out, nz(x), t0, .8 - .15 * i)
    return nz(out) * level


#        index: (body spec, signature layer, roar formant scale, sub f0)
LORD = {
    0: (sp_('wraith', 340, 1.1, 'glass'), sig_choir, 1.15, 58),
    1: (sp_('vamp', 205, 1.06, 'regal'), sig_bell, 1.08, 52),
    2: (sp_('wolf', 50, .72, 'ice howl'), sig_frost, .66, 38),
    3: (sp_('human', 92, .9, 'armor'), sig_brass, .88, 46),
    4: (sp_('flesh', 58, .64, 'golem'), sig_gut, .58, 33),
    5: (sp_('wolf', 84, .9, 'rasp'), sig_rasp, .8, 47),
    6: (sp_('human', 108, .98, 'fire armor chain'), sig_pyre, .95, 50),
    7: (sp_('brute', 38, .6, ''), sig_lava, .55, 29),
    8: (sp_('wraith', 215, .95, ''), sig_void, .9, 36),
}
SOVEREIGN = {
    1: (sp_('vamp', 195, 1.1, 'regal'), sig_choir, 1.12, 55),
    2: (sp_('wolf', 56, .76, 'ice'), sig_pack, .7, 40),
    3: (sp_('human', 99, .94, 'armor'), sig_sun, .92, 48),
    4: (sp_('vamp', 148, .98, 'whisper'), sig_whisper, .95, 44),
    5: (sp_('wolf', 41, .65, 'bone howl'), sig_frost, .6, 32),
    6: (sp_('human', 80, .84, 'armor chain'), sig_toll, .8, 40),
}


def boss(spec_, act):
    sp, sig, shift, sub = spec_
    g = R(); f = sp['f0']
    body = K.MODELS[sp['model']]
    if act == 'ambient':
        x = body(sp, 'ambient'); d = len(x) / SR
        out = nz(x) + .3 * sig(d)
        out = out + .28 * sine(sub, d) * env(d, [(0, 0), (d * .4, 1), (d, 0)])
        return verb(out, 'crypt', .14, 90)
    if act == 'hurt':
        x = body(sp, 'hurt'); d = len(x) / SR
        out = zeros(d + .05); place(out, nz(x), 0, 1)
        place(out, C.thud(.3, 0, sub * 2.4, sub, .07, 1.0, .2), 0, .55)
        place(out, nz(sig(min(.3, d))), 0, .22)
        return verb(out, 'booth', .14, 100)
    if act == 'death':
        x = body(sp, 'death'); d = max(2.0, min(2.35, len(x) / SR + .3))
        out = zeros(d); place(out, nz(x), 0, 1)
        place(out, nz(sig(d * .7)), d * .3, .5)
        place(out, C.thud(1.2, 0, sub * 2.2, sub * .6, .32, 1.0, .1), d * .68, .85)
        out *= env(d, [(0, 1), (d * .82, .7), (d, 0)])
        return verb(out, 'crypt', .2, 90)
    if act == 'warning':
        d = g.uniform(1.05, 1.3); t = tt(d)
        r = S.roar(d, [(0, f * .55 + 25), (d * .6, f * .9 + 55), (d * .88, f * 1.2 + 85), (d, f + 60)], [(0, 'o'), (d * .6, 'a'), (d, 'aw')], shift=shift, rough=.8, drive=3.5)
        riser = vfilt(noise(d), glide(d, [(0, 450), (d, 6000)]), 'band', 1.2) * (t / d) ** 2
        out = nz(lp(r, 6000)) * env(d, [(0, 0), (d * .15, .35), (d * .88, 1), (d, 0)]) + .25 * nz(riser)
        sd = d * .55; place(out, nz(sig(sd)), d - sd, .55)
        out = out + .4 * nz(lp(brown(d), 110) * (t / d))
        return verb(out, 'room', .14, 90)
    d = 2.9
    out = zeros(d)
    place(out, nz(S.boom(1.8, sub * 1.25, sub * .42, .55, 3.5)), 0, .9)
    rd = 2.2
    r = S.roar(rd, [(0, f * .5 + 30), (.35, f + 75), (1.3, f * .85 + 60), (rd, f * .45 + 22)], [(0, 'u'), (.35, 'a'), (1.3, 'aw'), (rd, 'o')], shift=shift, rough=.85, drive=4.5)
    place(out, nz(lp(r, 6500)) * env(rd, [(0, 0), (.14, 1), (1.6, .8), (rd, 0)]), .28, 1)
    place(out, nz(sig(2.3)), .15, .6)
    return verb(out, 'hall', .22, 90)


# ------------------------------------------------------------------ the guards of the clans (sentry.* are their voices)

SENTRY = {
    (1, 0): (sp_('vamp', 142, .93, ''), 'armor'), (1, 1): (sp_('vamp', 192, 1.02, 'quick'), 'fire'), (1, 2): (sp_('vamp', 236, 1.1, 'whisper'), 'bell'),
    (2, 0): (sp_('wolf', 96, .9, ''), 'armor'), (2, 1): (sp_('wolf', 118, .98, 'rasp'), 'fire'), (2, 2): (sp_('wolf', 140, 1.06, 'bone'), 'bone'),
    (3, 0): (sp_('human', 96, .95, 'armor'), ''), (3, 1): (sp_('human', 114, 1.02, 'fire'), 'gun'), (3, 2): (sp_('human', 132, 1.08, 'chain'), 'whisper'),
}


def kit_layer(x, kit, act):
    if not kit: return x
    d = len(x) / SR; g = R()
    out = nz(x).copy()
    t0 = 0 if act == 'hurt' else d * (.55 if act == 'death' else .12)
    sd = max(.12, min(.55, d - t0))
    if kit == 'armor': place(out, nz(C.tex_clank(sd, 6 if act == 'death' else 3, 0, sd * .7, (480, 1700), .07)), t0, .4)
    elif kit == 'fire': place(out, nz(C.tex_crackle(sd, 70, 1100, 6200)), t0, .32)
    elif kit == 'bell': place(out, nz(chime(g.uniform(1500, 2100), sd, .16)), t0, .25)
    elif kit == 'bone': place(out, nz(C.tex_bone(sd, 5, 0, sd * .7, 1.0, (700, 2300))), t0, .4)
    elif kit == 'gun':
        for i, ti in enumerate([0, .07, .16]): place(out, nz(S.click(g.uniform(2600, 4200), .003, .5)), t0 + ti, .4)
    elif kit == 'whisper': place(out, nz(C.tex_whisper(sd, 0, sd)), t0, .3)
    return out


def sentry(key, act):
    sp, kit = SENTRY[key]
    x = kit_layer(K.MODELS[sp['model']](sp, act), kit, act)
    return verb(x, 'booth' if act == 'hurt' else 'room', .1, 140)


# ------------------------------------------------------------------ townsfolk and pillager-guard voices

PEOPLE = {  # f0, formant scale, breath, rough, vowels of an idle mutter, growl underlay
    'vampire': (128, 1.04, .55, .06, ('o', 'e', 'u'), 0),
    'wolf': (82, .87, .32, .5, ('a', 'aw', 'o'), .5),
    'hunter': (108, .98, .18, .16, ('e', 'a', 'o'), 0),
}


def _say(kind, curve, d, keys, k_breath=1.0, k_rough=1.0):
    f0, sh, br, ro, _, gr = PEOPLE[kind]
    x = nz(voice(curve, d, keys, vib=.012, jitter=.02, breath=br * k_breath, shift=sh, rough=ro * k_rough, rough_rate=27, tilt=1.25 if kind == 'vampire' else 1.0, maxf=4200))
    if gr: x = x + gr * nz(pulse_voice(curve * .48, d, keys, sh * .95, 1.0, jitter=.14, shimmer=.35))
    if kind == 'vampire': x = x + .2 * nz(vfilt(noise(d), 5200, 'band', 1.1))
    return x


def npc(kind, act, v):
    g = R(); f0, sh, br, ro, vw, gr = PEOPLE[kind]
    f = f0 * g.uniform(.94, 1.07)
    if act == 'ambient':
        d = g.uniform(.9, 1.5); out = zeros(d); tk = .04
        n = int(g.integers(2, 5))
        for i in range(n):
            sd = min(g.uniform(.16, .34), d - tk - .02)
            if sd < .08: break
            a = f * g.uniform(.88, 1.16)
            x = _say(kind, glide(sd, [(0, a), (sd * .4, a * g.uniform(.95, 1.14)), (sd, a * g.uniform(.8, 1.02))]), sd, [(0, g.choice(vw)), (sd, g.choice(vw))])
            place(out, x * env(sd, [(0, 0), (.035, 1), (sd * .7, .7), (sd, 0)]), tk, g.uniform(.6, 1))
            tk += sd + g.uniform(.02, .12)
        return verb(out, 'room', .1, 160)
    if act == 'hurt':
        d = g.uniform(.27, .4)
        x = _say(kind, glide(d, [(0, f * 1.2), (.04, f * 1.68), (.13, f * 1.4), (d, f * .88)]), d, [(0, 'a'), (d, 'o')], 1.2, 1.5)
        out = shape(x, 1.6) * env(d, [(0, 0), (.006, 1), (d * .35, .75), (d, 0)], 1.2)
        place(out, K._huff(d, 0, .06, 2300 * sh, 1.0), 0, .45)
        return verb(out, 'booth', .1, 160)
    if act == 'death':
        d = g.uniform(1.15, 1.65)
        x = _say(kind, glide(d, [(0, f * 1.3), (d * .22, f * 1.12), (d * .65, f * .75), (d, f * .48)]), d, [(0, 'a'), (d * .45, 'aw'), (d * .75, 'o'), (d, 'u')], 1.4, 1.5)
        x = x * env(d, [(0, 0), (.04, 1), (d * .55, .6), (d * .88, .15), (d, 0)])
        out = zeros(d + .5); out[:len(x)] += vfilt(x, glide(d, [(0, 4500), (d, 500)]), 'low', block=512)
        place(out, K._body_fall(d + .5, d * .84, 1 / sh, armor=kind == 'hunter'), 0, .7)
        return verb(out, 'room', .1, 140)
    yes = act == 'yes'
    d1, gap = (.2, .03) if yes else (.19, .07)
    d2 = .27
    d = d1 + gap + d2
    out = zeros(d)
    if yes:
        a = _say(kind, glide(d1, [(0, f * .98), (d1, f * 1.04)]), d1, 'u', .5, .6) * env(d1, [(0, 0), (.03, 1), (d1 * .8, .8), (d1, 0)])
        b = _say(kind, glide(d2, [(0, f * 1.16), (d2 * .5, f * 1.34), (d2, f * 1.3)]), d2, [(0, 'u'), (d2, 'a')], .7, .6) * env(d2, [(0, 0), (.025, 1), (d2 * .7, .8), (d2, 0)])
        a = lp(a, 1500)      # a closed-mouth "mm", then the open "hm!"
    else:
        a = _say(kind, glide(d1, [(0, f * 1.08), (d1, f * .98)]), d1, 'a', .8, 1.0) * env(d1, [(0, 0), (.012, 1), (d1 * .65, .8), (d1, 0)])
        b = _say(kind, glide(d2, [(0, f * .88), (d2, f * .7)]), d2, [(0, 'a'), (d2, 'o')], .9, 1.2) * env(d2, [(0, 0), (.012, 1), (d2 * .55, .7), (d2, 0)])
    place(out, a, 0, .85); place(out, b, d1 + gap, 1)
    return verb(out, 'room', .08, 160)


GUARD = {'vampire': (sp_('vamp', 158, .95, ''), 'armor'), 'wolf': (sp_('wolf', 104, .93, ''), 'bone'), 'hunter': (sp_('human', 101, .97, 'armor'), 'gun')}


def guard(kind, act):
    sp, kit = GUARD[kind]
    x = kit_layer(K.MODELS[sp['model']](sp, act), kit, act)
    return verb(x, 'booth' if act == 'hurt' else 'room', .09, 140)


# ------------------------------------------------------------------ the six legacy family ids, and feeding

FAMILY = {'growl': sp_('wolf', 80, .88), 'moan': sp_('ghoul', 106, .97), 'rattle': sp_('skel', 100, .95), 'hiss': sp_('vamp', 220, 1.04),
          'wail': sp_('wraith', 360, 1.08), 'screech': sp_('bat', 0, 1)}


def family(name, act):
    sp = FAMILY[name]
    x = K.MODELS[sp['model']](sp, act)
    sn, w = K.SPACE[sp['model']]
    if act == 'hurt': sn, w = 'booth', .12
    return verb(x, sn, w, 150) if sn and w else x


def feed(v):
    """The bite, then three swallows over a slowing pulse."""
    g = R(); d = 1.35; out = zeros(d)
    place(out, nz(crack(.03, 2400, 2.2, .004)), 0, .55)
    place(out, nz(lp(noise(.18), 1900) * decay(.18, .035, .001)), .005, .7)
    place(out, C.tex_squelch(d, .03, .3, 520, 13, .8), 0, .5)
    for i, tk in enumerate([.3, .58, .9]):
        sd = .2
        gulp = nz(fit(bubble(g.uniform(150, 230), .045, .7), sd)) + .6 * nz(vfilt(noise(sd), glide(sd, [(0, 300), (sd, 900)]), 'band', 1.3) * env(sd, [(0, 0), (sd * .7, 1), (sd, 0)]))
        place(out, nz(gulp), tk, .9 - .12 * i)
        place(out, nz(S.heartbeat(1, .95 - .05 * i)), tk - .06, .3)
    place(out, nz(lp(C.tex_wet(d, 14, 200, 900), 2500)), 0, .25)
    return verb(out, 'booth', .12, 120)


def register(add):
    for cid in K.FIEND:
        if cid in REUSED: continue
        for act, n in VARIANTS.items():
            add(f'voice.{cid}.{act}', (lambda v, c=cid, a=act: K.render_fiend(c, a)), n, 'shot')
    bn = {'ambient': 2, 'hurt': 3, 'death': 1, 'warning': 2, 'spawn': 1}
    for i, sp in LORD.items():
        for act, n in bn.items():
            add(f'lord.{i}.{act}', (lambda v, s=sp, a=act: boss(s, a)), n, 'shot')
    for i, sp in SOVEREIGN.items():
        for act, n in bn.items():
            add(f'sovereign.{i}.{act}', (lambda v, s=sp, a=act: boss(s, a)), n, 'shot')
    for (p, r) in SENTRY:
        for act, n in VARIANTS.items():
            add(f'sentry.{p}.{r}.{act}', (lambda v, k=(p, r), a=act: sentry(k, a)), n, 'shot')
    for kind in PEOPLE:
        for act, n in {'ambient': 3, 'hurt': 3, 'death': 2, 'yes': 2, 'no': 2}.items():
            add(f'npc.{kind}.{act}', (lambda v, k=kind, a=act: npc(k, a, v)), n, 'shot')
        for act, n in VARIANTS.items():
            add(f'guard.{kind}.{act}', (lambda v, k=kind, a=act: guard(k, a)), n, 'shot')
    for name in FAMILY:
        for act, n in VARIANTS.items():
            add(f'fiend.{name}.{act}', (lambda v, k=name, a=act: family(k, a)), n, 'shot')
    add('vampire.feed', feed, 3, 'shot', cls='misc')
