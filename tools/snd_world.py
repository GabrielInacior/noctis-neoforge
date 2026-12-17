"""World, interface and story sounds: the Crimson Gate, the Hall of Oaths, UI, level-up, and the events added by the sound
overhaul (quest stingers, dialogue, journal, Nemesis, raid horns, heartbeat loops, submerged blood, Gehena footsteps,
Gehena ambient one-shots and the Overworld night bed). New ids and where to play them: docs/SOUND_HOOKS.md."""
import numpy as np

import snd_creatures as K
from snd_core import *
import snd_core as C
import snd_instruments as I


def put(out, x, t, g=1.0):
    return place(out, nz(x), t, g)


# ------------------------------------------------------------------ the Crimson Gate: a rite, paid in blood

def gate_open(v):
    d = 5.6; T = 3.15; t = tt(d); out = zeros(d)
    tk = .02
    while tk < T - .3:                                                     # the heart under the stone, quickening
        put(out, S.heartbeat(1, 1), tk, .35 + .6 * tk / T); tk += np.interp(tk, [0, T], [.92, .34])
    for i, tk in enumerate([.0, 1.1, 2.05, 2.6]):                          # ritual frame drum
        put(out, I.taiko(58, 1.3, .8), tk, .3 + .1 * i)
    for nme, t0, vw in [('D2', .25, 'u'), ('A2', .8, 'o'), ('D3', 1.45, 'o'), ('D#3', 2.2, 'a')]:   # the chant stacks up to a phrygian second
        put(out, I.choir_note(hz(nme), T - t0 - .1, vw, att=.6, rel=.12, voices=3, shift=.95), t0, .42)
    pour = vfilt(pink(d), glide(d, [(0, 220), (T, 1500), (d, 500)]), 'band', 1.5) * env(d, [(0, 0), (T, 1), (T + .3, .3), (d, 0)], 1.6)
    put(out, pour, 0, .3)
    put(out, C.tex_wet(d, 70, 140, 700, (.012, .05), (.3, 1.0), .5, T + 1.2) * env(d, [(0, .1), (T, 1), (T + 1.2, .2), (d, 0)]), 0, .3)
    put(out, C.tex_whisper(T, 0, T), .1, .22)
    put(out, S.boom(2.3, 58, 16, 1.0, 4.5), T, 1.0)                        # the tear
    put(out, lp(noise(.9), 1700) * decay(.9, .18, .002), T, .55)
    put(out, I.bell_note(hz('D3'), 2.4), T + .03, .5)
    put(out, I.choir_note(hz('D3'), 1.1, 'a', att=.08, rel=1.0) + I.choir_note(hz('F3'), 1.1, 'a', att=.08, rel=1.0), T + .02, .4)
    return verb(out, 'hall', .26, 70)


def gate_heartbeat(v):
    d = 1.15; out = zeros(d)
    put(out, S.heartbeat(1, (1, .93, 1.05)[v]), .01, 1)
    put(out, lp(C.tex_wet(d, 9, 110, 420, (.015, .05), (.3, .8), .02, .7), 1300), 0, .22)
    put(out, sine((41, 38, 44)[v], d) * env(d, [(0, 0), (.08, 1), (.6, .3), (d, 0)]), 0, .25)
    return verb(out, 'crypt', .14, 60)


def gate_travel(v):
    d = 2.4; t = tt(d); out = zeros(d)
    wh = flanger(vfilt(pink(d), 240 * 2 ** (4 * np.sin(np.pi * np.clip(t / 1.35, 0, 1)) ** 2), 'band', 1.2), rate=(1.2, .8)[v]) * env(d, [(0, 0), (.4, .7), (.8, 1), (1.3, .3), (d, 0)])
    put(out, wh, 0, .85)
    put(out, I.choir_note(hz(('D3', 'C3')[v]), .95, 'o', att=.45, rel=.9), 0, .4)
    put(out, lp(noise(1.2), 1100) * decay(1.2, .28, .004), 1.08, .6)
    put(out, lp(C.tex_wet(1.3, 34, 140, 620), 2000), 1.05, .5)
    put(out, S.heartbeat(1, .9), 1.45, .55)
    put(out, S.boom(1.1, 56, 20, .4, 3), 1.08, .6)
    return verb(out, 'crypt', .22, 90)


# ------------------------------------------------------------------ the Hall of Oaths

def hall_enter(v):
    d = 3.8; out = zeros(d)
    for nme in ('D2', 'A2', 'D3'): put(out, I.organ_note(hz(nme), 2.4, att=1.0, rel=1.3), 0, .4)
    for i, nme in enumerate(['D4', 'F4', 'A4']): put(out, I.choir_note(hz(nme), 2.0 - .2 * i, 'o', att=.9, rel=1.4, voices=2), .3 + .2 * i, .3)
    put(out, I.bell_note(hz('D5'), 3.0), .4, .28)
    return verb(out, 'hall', .34, 90)


def hall_swear(v):
    d = 3.6; out = zeros(d)
    put(out, I.taiko(48, 1.8, 1.2), 0, .8)
    put(out, I.bell_note(hz('D3'), 3.5), 0, .75)
    put(out, I.bell_note(hz('A4'), 3.0), .14, .28)
    for nme in ('D2', 'A2'): put(out, I.organ_note(hz(nme), 2.2, att=.08, rel=1.3), 0, .35)
    for nme in ('D3', 'F#3', 'A3', 'D4'): put(out, I.choir_note(hz(nme), 2.0, 'a', att=.16, rel=1.4, voices=2), .04, .26)
    return verb(out, 'hall', .34, 80)


def hall_altar(v):
    d = 1.8; out = zeros(d); r = (hz('D3'), hz('E3'))[v]
    put(out, I.organ_note(r * .5, 1.0, att=.3, rel=.8), 0, .5)
    put(out, I.glass_note(r * 4, .7, att=.12, rel=1.0), .06, .38)
    put(out, I.choir_note(r, .8, 'u', att=.35, rel=.9, voices=2), .05, .3)
    return verb(out, 'hall', .26, 90)


def hall_return(v):
    d = 2.1; out = zeros(d)
    sw = vfilt(noise(1.55), glide(1.55, [(0, 280), (1.55, 3600)]), 'low', block=512) * env(1.55, [(0, 0), (1.45, 1), (1.55, 0)], 2.2)
    put(out, sw, 0, .5)
    put(out, I.choir_note(hz('A3'), 1.3, 'o', att=1.2, rel=.3, voices=2), 0, .3)
    put(out, thump(95, 36, .8, .2, .04), 1.48, .9)
    put(out, I.bell_note(hz('A4'), .6, .7), 1.48, .35)
    return verb(out, 'hall', .25, 80)


# ------------------------------------------------------------------ interface: short, dry, soft

def ui_take(v):
    d = .55; out = zeros(d)
    f = hz(('A5', 'B5')[v])
    put(out, chime(f, .5, .2), 0, .8); put(out, chime(f * 1.5, .4, .14), .065, .45)
    put(out, thump(190, 85, .14, .035, .015), 0, .4)
    put(out, lp(C.tex_wet(.3, 4, 300, 900, (.006, .02)), 2500), .02, .2)
    return out


def ui_equip(v):
    d = .38; out = zeros(d)
    put(out, S.click((3200, 2700)[v], .003, .4), 0, .8)
    put(out, modes([(1650 + 180 * v, 1, .07), (2720 + 210 * v, .5, .05), (4300, .25, .03)], .3), .008, .55)
    put(out, chime(hz(('C6', 'D6')[v]), .3, .1), .05, .28)
    return out


def ui_refuse(v):
    d = .32; out = zeros(d)
    put(out, thump(125, 58, .2, .05, .02), 0, .9)
    a = modes([(196 - 14 * v, 1, .09), (233 - 14 * v, .8, .08), (466, .25, .04)], .28)
    put(out, a, .012, .6)
    return lp(out, 2600)


def level_up(v):
    d = 3.2; out = zeros(d)
    notes = ['D4', 'F4', 'A4', 'C#5', 'D5']
    for i, nme in enumerate(notes): put(out, I.pluck(hz(nme), 1.6, .7), i * .11, .4 + .08 * i)
    top = len(notes) * .11
    put(out, I.bell_note(hz('D5'), 2.4), top, .5)
    for nme in ('D3', 'A3', 'F#4'): put(out, I.choir_note(hz(nme), 1.3, 'a', att=.3, rel=1.3, voices=2), top - .1, .22)
    put(out, I.organ_note(hz('D2'), 1.6, att=.4, rel=1.0), top - .2, .3)
    put(out, I.taiko(55, 1.2, .5), top, .3)
    return verb(out, 'hall', .24, 90)


# ------------------------------------------------------------------ quest stingers: the orchestra grows with the tier

def quest(kind, tier):
    def f(v):
        root = hz('D4') * 2 ** ([0, 0, -2, -3, -5][tier - 1] / 12)
        phr = {'accepted': ([0, 3, 7], .14, 1.5), 'progress': ([0, 7], .12, .9), 'complete': ([0, 4, 7, 12], .15, 2.0), 'failed': ([7, 3, 1, 0], .26, 1.8)}[kind]
        steps, gap, tail = phr
        if kind == 'progress': tail = .65 + .07 * tier
        else: tail = tail + .18 * (tier - 1)
        end = gap * (len(steps) - 1)
        d = end + tail + .4; out = zeros(d)
        for i, s in enumerate(steps):
            fr = semis(root, s)
            put(out, I.pluck(fr, 1.2, .6 if kind != 'failed' else .25), i * gap, .55)
            if i == len(steps) - 1: put(out, I.bell_note(fr * (2 if kind != 'failed' else 1), tail + .3), i * gap, .34)
        fin = semis(root, steps[-1])
        if tier >= 2:
            put(out, I.glass_note(fin * 2, tail * .4, att=.1, rel=tail * .55), end, .2)
        if tier >= 3:
            third = 3 if kind == 'failed' else 4
            for s in (0, third, 7): put(out, I.strings(semis(root / 2, s), tail * .45, att=.18, rel=tail * .5, players=3), end * .5, .2)
        if tier >= 4:
            put(out, I.choir_note(root / 2, tail * .5, 'o' if kind == 'failed' else 'a', att=.25, rel=tail * .48, voices=3), end * .6, .26)
        if tier >= 5:
            put(out, I.taiko(48 if kind == 'failed' else 58, 1.6, 1.0), end, .55)
            put(out, I.brass(root / 2 * (1 if kind != 'failed' else .94), tail * .45, att=.1, rel=tail * .4), end, .25)
        if kind == 'failed': out = lp(out, 3200)
        return verb(out, 'hall', .2 + .03 * tier, 100)
    return f


# ------------------------------------------------------------------ dialogue and journal

def paper(d, t0, dur, out, level, fc=3200):
    x = vfilt(noise(dur), glide(dur, [(0, fc * .7), (dur * .4, fc * 1.5), (dur, fc * .9)]), 'band', 1.8) * np.clip(lp(np.abs(noise(dur)) ** 2, 55), 0, None) * env(dur, [(0, 0), (dur * .25, 1), (dur, 0)])
    return put(out, x, t0, level)


def dlg_open(v):
    d = .7; out = zeros(d)
    paper(d, 0, .26, out, .45)
    put(out, I.pluck(hz('D4'), .6, .4), .04, .5); put(out, I.pluck(hz('A4'), .55, .4), .13, .38)
    return verb(out, 'room', .16, 150)


def dlg_close(v):
    d = .55; out = zeros(d)
    put(out, I.pluck(hz('A4'), .45, .3), 0, .38); put(out, I.pluck(hz('D4'), .45, .3), .09, .45)
    paper(d, .08, .25, out, .32, 2400)
    return verb(out, 'room', .12, 150)


def dlg_hover(v):
    d = .12; f = (1500, 1650, 1400)[v]
    return nz(modes([(f, 1, .022), (f * 2.36, .3, .012)], d) + .25 * fit(hp(noise(.02), 4000) * decay(.02, .004, .0004), d))


def dlg_confirm(v):
    d = .3; out = zeros(d)
    f = (hz('D5'), hz('E5'))[v]
    put(out, S.click(2400, .0025, .7), 0, .5)
    put(out, I.pluck(f, .28, .65, .992), .008, .75)
    put(out, thump(210, 110, .1, .03, .012), 0, .35)
    return out


def dlg_defining(v):
    """The heavy low note under a choice that cannot be taken back."""
    d = 3.6; out = zeros(d)
    put(out, I.taiko(41, 2.2, 1.4), 0, .9)
    put(out, I.bell_note(hz('D2') * 1.78, 3.4), .01, .5)
    put(out, I.organ_note(hz('D1'), 1.8, att=.04, rel=1.6, stops=((1, 1), (2, .8), (3, .35), (4, .25))), 0, .5)
    put(out, I.cello(hz('D2'), 1.7, att=.12, rel=1.4), .02, .4)
    put(out, I.choir_note(hz('D2'), 1.5, 'u', att=.35, rel=1.5, voices=3, shift=.9), .08, .3)
    return verb(out, 'hall', .3, 45)


def journal_page(v):
    d = .55; out = zeros(d)
    paper(d, 0, (.32, .4, .27)[v], out, 1, (3000, 2500, 3600)[v])
    paper(d, (.18, .22, .14)[v], .22, out, .55, 4200)
    put(out, lp(noise(.05), 900) * decay(.05, .012, .001), (.36, .42, .3)[v], .25)
    return out


def journal_ink(v):
    g = R(); d = .95; out = zeros(d); tk = .02
    for _ in range((4, 5, 3)[v]):
        sd = g.uniform(.07, .17)
        if tk + sd > d: break
        x = vfilt(noise(sd), glide(sd, [(0, g.uniform(3000, 4500)), (sd, g.uniform(4500, 7000))]), 'band', 1.3)
        x *= np.clip(lp(np.abs(noise(sd)) ** 2, 120), 0, None) * env(sd, [(0, 0), (sd * .2, 1), (sd * .8, .7), (sd, 0)])
        put(out, x, tk, g.uniform(.55, 1))
        put(out, S.click(g.uniform(3800, 5200), .0015, .1), tk, .18)
        tk += sd + g.uniform(.04, .1)
    return out


# ------------------------------------------------------------------ Nemesis

def nemesis_rank_up(v):
    d = 3.8; out = zeros(d)
    put(out, I.taiko(52, 1.6, 1.2), 0, .6); put(out, I.taiko(52, 1.6, 1.2), .38, .7); put(out, I.taiko(46, 2.0, 1.4), .76, 1)
    for t0, nme, dur in [(0, 'D3', .34), (.38, 'D#3', .34), (.76, 'F#3', 1.7)]:
        put(out, I.brass(hz(nme), dur, att=.07, rel=.5 if dur < 1 else 1.0), t0, .55)
    for nme in ('D2', 'A2', 'F#3', 'A3'): put(out, I.choir_note(hz(nme), 1.5, 'a', att=.2, rel=1.2, voices=2), .76, .22)
    put(out, I.bell_note(hz('D4'), 2.8), .78, .3)
    return verb(out, 'hall', .26, 60)


def nemesis_fall(v):
    d = 4.2; out = zeros(d)
    put(out, S.boom(1.8, 54, 17, .6, 3.5), 0, .8)
    for t0, nme, dur in [(.05, 'A3', .7), (.7, 'G3', .7), (1.35, 'F3', .7), (2.0, 'D3', 1.1)]:
        put(out, I.cello(hz(nme), dur, att=.15, rel=.8), t0, .5)
        put(out, I.choir_note(hz(nme) / 2, dur, 'o', att=.3, rel=.8, voices=2), t0, .25)
    put(out, I.bell_note(hz('D3'), 2.2), 2.05, .42)
    return verb(out, 'hall', .3, 60)


def taunt_vampire(v):
    g = R(); d = 2.3; out = zeros(d); tk = .05
    for _ in range(int(g.integers(3, 6))):
        sd = g.uniform(.25, .5)
        if tk + sd > d: break
        put(out, C.tex_whisper(sd, 0, sd, 1.0, 1.15), tk, g.uniform(.7, 1))
        f = g.uniform(150, 195)
        x = voice(glide(sd, [(0, f * 1.1), (sd, f * .82)]), sd, [(0, g.choice(['a', 'e', 'o'])), (sd, g.choice(['o', 'u']))], vib=.015, breath=.9, shift=1.07, tilt=1.5, maxf=3000) * env(sd, [(0, 0), (sd * .25, 1), (sd, 0)])
        put(out, x, tk, .28)
        tk += sd + g.uniform(.04, .16)
    return verb(out, 'crypt', .26, 160)


def taunt_wolf(v):
    g = R(); d = g.uniform(1.6, 2.1)
    f = g.uniform(72, 92)
    sp = dict(id='_', model='wolf', f0=f, tract=.84, tags={'rasp'})
    x = K.MODELS['wolf'](sp, 'ambient')
    out = zeros(max(d, len(x) / SR)); put(out, x, 0, .85)
    sd = .5
    snap = S.roar(sd, [(0, f * 1.3), (.12, f * 2.3), (sd, f * 1.1)], [(0, 'o'), (.15, 'a'), (sd, 'aw')], shift=.82, rough=.85, drive=4)
    put(out, lp(snap, 6000) * env(sd, [(0, 0), (.02, 1), (sd, 0)]), len(out) / SR * .42, 1)
    return verb(out, 'open', .14, 110)


def taunt_hunter(v):
    g = R(); d = 3.0; out = zeros(d)
    lines = [['D3', 'D3', 'F3', 'D3'], ['D3', 'E3', 'F3', 'C3'], ['A2', 'D3', 'D#3', 'D3']][v]
    for i, nme in enumerate(lines):
        t0 = i * .55; dur = .48 if i < 3 else .85
        for k in range(3):
            put(out, I.choir_note(hz(nme) * 2 ** (g.uniform(-12, 12) / 1200), dur, ['o', 'a', 'e', 'o'][i], att=.06, rel=.25, voices=1, shift=.96), t0 + g.uniform(0, .035), .32)
        put(out, I.frame_drum(92), t0, .28)
    put(out, C.tex_chain(.8, 0, .7, 9, (1800, 3500)), 2.0, .16)
    return verb(out, 'crypt', .24, 130)


# ------------------------------------------------------------------ raid horns: intensity 1 omen, 2 assault, 3 the leader is here

def horn_vampire(level_):
    def f(v):
        strokes = [1, 3, 5][level_ - 1]; gap = [0, 1.15, .72][level_ - 1]
        d = 3.6 + gap * (strokes - 1); out = zeros(d)
        for i in range(strokes):
            put(out, I.bell_note(hz('C#3' if i % 2 == 0 else 'C3'), 3.5, 3.8), i * gap, .85)
            put(out, S.click(900, .012, .9), i * gap, .2)
        if level_ >= 2:
            for nme in ('C2', 'G2'): put(out, I.organ_note(hz(nme), d - 1.6, att=.8, rel=1.3), 0, .2)
        if level_ == 3:
            for nme in ('C3', 'C#3', 'G3'): put(out, I.choir_note(hz(nme), d - 2.0, 'a', att=1.0, rel=1.6, voices=3), .4, .24)
        return verb(out, 'open', .3, 70)
    return f


def horn_wolf(level_):
    def f(v):
        g = R(); n = [1, 3, 6][level_ - 1]; d = 3.6 + .35 * n; out = zeros(d)
        for i in range(n):
            t0 = 0 if i == 0 else g.uniform(.3, .3 + .28 * n)
            hd = g.uniform(2.1, 2.7); base = g.uniform(285, 470) * (1 if i else .9)
            cur = glide(hd, [(0, base * .7), (hd * .15, base * 1.22), (hd * .5, base * 1.3), (hd * .82, base * 1.2), (hd, base * .78)]) * wob(hd, g.uniform(4.8, 6), .018)
            x = voice(cur, hd, [(0, 'u'), (hd * .25, 'o'), (hd * .6, 'a'), (hd, 'u')], vib=.008, breath=.3, shift=1.1, tilt=1.45, maxf=3800) * env(hd, [(0, 0), (hd * .12, 1), (hd * .78, .85), (hd, 0)])
            put(out, x, t0, .9 if i == 0 else g.uniform(.3, .65))
        if level_ == 3:
            put(out, I.taiko(48, 2.0, 1.2), 0, .5); put(out, I.taiko(48, 2.0, 1.2), .6, .6)
        return verb(out, 'open', .42, 140)
    return f


def horn_hunter(level_):
    def f(v):
        calls = [[(0, 'D3', 1.9)], [(0, 'D3', .8), (.95, 'A3', 1.9)], [(0, 'D3', .6), (.7, 'D3', .6), (1.4, 'A3', 2.3)]][level_ - 1]
        d = calls[-1][0] + calls[-1][2] + 1.3; out = zeros(d)
        for t0, nme, dur in calls:
            put(out, I.brass(hz(nme), dur, att=.18, rel=.6), t0, .75)
            put(out, I.brass(hz(nme) / 2, dur, att=.24, rel=.6), t0, .38)
        if level_ >= 2:
            for t0, _, _ in calls: put(out, I.taiko(60, 1.3, .9), t0, .42)
        if level_ == 3:
            for k in range(14): put(out, I.frame_drum(150, .4), 1.4 + k * .11, .1 + .02 * k)
            put(out, I.bell_note(hz('D4'), 2.6), 1.42, .22)
        return verb(out, 'open', .34, 80)
    return f


# ------------------------------------------------------------------ body and blood loops

def heartbeat_loop(bpm, beats, dark):
    def f(v):
        period = 60 / bpm; d = period * beats; out = zeros(d)
        for i in range(beats):
            hb = S.heartbeat(1, 1 if not dark else 1.06)
            place(out, nz(hb), i * period + .02, .9 if i % 2 else 1, wrap=True)
        hum = lp(brown(d + 1), 90); hum = loopify(hum, n_(1.0))
        out = out + .08 * nz(fit(hum, d))
        return lp(out, 420 if not dark else 620)
    return f


def blood_underwater(v):
    L, X = 12.0, 2.0; d = L + X; g = R()
    body = lp(brown(d), 170) * (.65 + .35 * drift(d, .35))
    bub = zeros(d)
    for _ in range(95): place(bub, bubble(g.uniform(90, 380), g.uniform(.03, .09), g.uniform(.3, 1.0)), g.uniform(0, d - .7), g.uniform(.15, 1))
    hb = zeros(d)
    for i in range(int(d / 1.2)): place(hb, nz(S.heartbeat(1, .88)), i * 1.2 + .1, 1)
    x = nz(body) + .5 * nz(lp(bub, 620)) + .3 * nz(lp(hb, 260))
    return S.creverb(loopify(x, n_(X)), 1.8, .3, .1)


def blood_submerge(v):
    d = 1.5; out = zeros(d)
    put(out, lp(noise(.5), 1400) * decay(.5, .09, .002), 0, .8)
    put(out, thump(110, 38, .8, .22, .06), 0, .8)
    put(out, lp(C.tex_wet(d, 40, 110, 700, (.015, .06), (.4, 1.2), .02, 1.2), 1500), 0, .65)
    out = vfilt(out, glide(d, [(0, 4500), (.45, 520), (d, 280)]), 'low', block=256)
    return out


# ------------------------------------------------------------------ footsteps on Gehena

def step_flesh(v):
    g = R(); d = .34; out = zeros(d)
    put(out, lp(noise(.1), 1500) * decay(.1, .022, .002), 0, .7)
    put(out, thump(125, 58, .2, .05, .02), 0, .75)
    put(out, C.tex_squelch(.3, 0, .2, g.uniform(380, 640), g.uniform(12, 19), .8), .015, .55)
    put(out, lp(C.tex_wet(.3, 5, 300, 1100, (.006, .02)), 3000), .03, .35)
    return out


def step_bone(v):
    g = R(); d = .32; out = zeros(d)
    put(out, C.tex_bone(.3, int(g.integers(3, 6)), 0, .1, 1.0, (800, 2600), (6, 15), (.002, .007), .7), 0, 1)
    put(out, thump(170, 90, .12, .03, .01), 0, .35)
    return out


def step_ash(v):
    g = R(); d = .38; out = zeros(d); sd = .3
    x = vfilt(noise(sd), glide(sd, [(0, 2600), (sd, 1200)]), 'band', 2.0) * np.clip(lp(np.abs(noise(sd)) ** 2, 70), 0, None) * env(sd, [(0, 0), (.035, 1), (.12, .55), (sd, 0)])
    put(out, x, 0, .9)
    put(out, lp(noise(.14), 520) * decay(.14, .04, .006), 0, .55)
    put(out, C.tex_crackle(.25, g.uniform(15, 35), 2500, 7000, (.0004, .0015)), .01, .16)
    return out


def step_glass(v):
    g = R(); d = .4; out = zeros(d)
    put(out, crack(.02, g.uniform(3200, 4800), 2, .002), 0, .75)
    put(out, S.shatter(.36, int(g.integers(9, 16)), 3200, 9500, .1, .003), 0, .8)
    put(out, thump(190, 100, .1, .025, .01), 0, .25)
    return out


# ------------------------------------------------------------------ Gehena ambient one-shots (positional, played around the player)

def amb_choir(v):
    d = 6.5; out = zeros(d)
    chord = [['D3', 'F3', 'A3'], ['C3', 'D#3', 'G3'], ['D3', 'D#3', 'A#3']][v]
    for i, nme in enumerate(chord): put(out, I.choir_note(hz(nme), 3.0, ['u', 'o', 'a'][i], att=1.7, rel=2.4, voices=3), .25 * i, .5)
    return verb(lp(out, 2100), 'void', .75, 110)


def amb_creak(v):
    g = R(); d = 3.2; out = zeros(d)
    put(out, S.sinew(2.4, 7, 0, 2.0), 0, .8)
    put(out, lp(C.tex_wet(2.6, 26, 90, 420, (.03, .09), (.3, .8)), 1200), .2, .55)
    sd = 2.2; f = g.uniform(52, 74)
    gr = voice(glide(sd, [(0, f), (sd * .5, f * 1.25), (sd, f * .8)]), sd, [(0, 'u'), (sd * .5, 'o'), (sd, 'u')], vib=.03, breath=.5, shift=.7, rough=.5, maxf=1500) * env(sd, [(0, 0), (sd * .4, 1), (sd, 0)])
    put(out, lp(gr, 800), .4, .5)
    return verb(out, 'cave', .3, 100)


def amb_whisper(v):
    g = R(); d = 4.2; out = zeros(d)
    for _ in range(5):
        sd = g.uniform(.7, 1.5)
        put(out, C.tex_whisper(sd, 0, sd, 1.0, g.uniform(.9, 1.3)), g.uniform(0, d - sd), g.uniform(.35, 1))
    return verb(out, 'void', .65, 250)


def amb_drip(v):
    g = R(); d = 3.4; out = zeros(d); tk = g.uniform(.05, .3)
    for _ in range(int(g.integers(4, 8))):
        if tk > d - .5: break
        place(out, bubble(g.uniform(520, 1250), g.uniform(.012, .03), g.uniform(1.0, 2.2)), tk, g.uniform(.45, 1))
        tk += g.uniform(.22, .7)
    return verb(out, 'cave', .7, 250)


def amb_ash(v):
    g = R(); d = 4.0; out = zeros(d)
    x = vfilt(pink(d), glide(d, [(0, 900), (d * .45, 2300), (d, 700)]), 'band', 1.7) * env(d, [(0, 0), (d * .4, 1), (d, 0)], 1.5) * (.6 + .4 * drift(d, 3))
    put(out, x, 0, .75)
    put(out, C.tex_crackle(d, 14, 1500, 6500, t0=.5, t1=d - .5), 0, .25)
    return verb(out, 'open', .25, 250)


def amb_glass(v):
    g = R(); d = 5.0; out = zeros(d)
    base = (hz('D5'), hz('C5'), hz('E5'))[v]
    for s in g.choice([0, 3, 5, 7, 10, 12], 3, replace=False):
        put(out, I.glass_note(semis(base, int(s)), 1.4, att=.8, rel=2.0), g.uniform(0, 1.3), g.uniform(.3, .6))
    return verb(out, 'glass', .55, 250)


def amb_ice(v):
    g = R(); d = 3.8; out = zeros(d); sd = 1.9
    f = g.uniform(95, 150)
    gr = sine(glide(sd, [(0, f * 2.6), (sd * .35, f), (sd, f * 1.5)]), sd) * env(sd, [(0, 0), (.08, 1), (sd, 0)], 1.6)
    put(out, gr + .5 * fit(reson(noise(sd) * env(sd, [(0, 0), (.1, 1), (sd, 0)], 2), f * 5, 35), sd), .1, .7)
    put(out, crack(.04, 2600, 2, .006), .08, .7)
    put(out, C.tex_ice(2.4, 0, 1.8, 18, 3200, 9000), .2, .4)
    return verb(out, 'cave', .45, 100)


def amb_bones(v):
    g = R(); d = 3.0; out = zeros(d)
    put(out, C.tex_bone(d, int(g.integers(10, 18)), .05, 2.0, .55, (500, 2100), (6, 15), (.003, .011), .7), 0, 1)
    put(out, C.thud(.8, 0, 120, 48, .16, 1.0, .1), g.uniform(.2, .6), .4)
    return verb(out, 'crypt', .4, 140)


# ------------------------------------------------------------------ the Overworld night bed

def night_bed(v):
    L, X = 30.0, 3.0; d = L + X; g = R(); t = tt(d)
    wind_ = vfilt(pink(d), 420 * 2 ** (.9 * drift(d, .22)), 'band', 1.5, block=1024) * (.45 + .55 * (drift(d, .16) + 1) / 2) ** 1.5
    cri = zeros(d)
    for k in range(3):                                                    # three crickets, each with its own pitch and patience
        f = g.uniform(3900, 4900); tk = g.uniform(0, 2); amp = g.uniform(.35, 1)
        while tk < d - .5:
            for p in range(int(g.integers(3, 6))):
                sd = .022
                place(cri, sine(f, sd) * np.hanning(n_(sd)), tk + p * .038, amp)
            tk += g.uniform(.55, 1.5) if g.random() < .85 else g.uniform(3, 6)
    owl = zeros(d)
    for t0 in (6.5, 21.0):
        f = g.uniform(340, 400)
        for j, (off, ln) in enumerate([(0, .38), (.55, .22), (.85, .7)]):
            x = (sine(glide(ln, [(0, f * .97), (ln * .3, f), (ln, f * .9)]), ln) + .15 * sine(f * 2, ln)) * env(ln, [(0, 0), (.06, 1), (ln * .7, .7), (ln, 0)])
            place(owl, x, t0 + off, 1)
    far = zeros(d)
    hd = 3.4; base = 410
    x = voice(glide(hd, [(0, base * .7), (hd * .2, base * 1.2), (hd * .75, base * 1.18), (hd, base * .75)]) * wob(hd, 5.3, .016), hd, [(0, 'u'), (hd * .5, 'o'), (hd, 'u')], vib=.01, breath=.3, shift=1.1, tilt=1.6, maxf=1800)
    place(far, lp(nz(x) * env(hd, [(0, 0), (.5, 1), (hd * .75, .8), (hd, 0)]), 1100), 14.0, 1)
    out = nz(wind_) + .10 * nz(cri) + .16 * nz(verb(owl, 'open', .6, 200)[:len(t)]) + .10 * nz(verb(far, 'hall', .9, 200)[:len(t)])
    return S.creverb(loopify(out, n_(X)), 2.2, .18, .3)


def register(add):
    add('gate.open', gate_open, 1, style='legacy', cls='misc')
    add('gate.heartbeat', gate_heartbeat, 3, style='legacy', cls='misc')
    add('gate.travel', gate_travel, 2, style='legacy', cls='misc')
    add('hall.enter', hall_enter, 1, style='legacy', cls='misc')
    add('hall.swear', hall_swear, 1, style='legacy', cls='misc')
    add('hall.altar', hall_altar, 2, style='legacy', cls='misc')
    add('hall.return', hall_return, 1, style='legacy', cls='misc')
    add('ui.web_take', ui_take, 2, style='legacy', cls='ui')
    add('ui.art_equip', ui_equip, 2, style='legacy', cls='ui')
    add('ui.refuse', ui_refuse, 2, style='legacy', cls='ui')
    add('level.up', level_up, 1, style='legacy', cls='misc')
    # ---- new events (registered in Java later: docs/SOUND_HOOKS.md)
    for kind in ('accepted', 'progress', 'complete', 'failed'):
        for tier in range(1, 6):
            add(f'quest.{kind}.t{tier}', quest(kind, tier), 1, cls='stinger', sub_key=f'quest.{kind}')
    add('dialogue.open', dlg_open, 1, cls='ui')
    add('dialogue.close', dlg_close, 1, cls='ui')
    add('dialogue.choice_hover', dlg_hover, 3, cls='ui', sub=False)
    add('dialogue.choice_confirm', dlg_confirm, 2, cls='ui', sub=False)
    add('dialogue.choice_defining', dlg_defining, 1, cls='stinger')
    add('journal.page', journal_page, 3, cls='ui')
    add('journal.ink', journal_ink, 3, cls='ui')
    add('nemesis.rank_up', nemesis_rank_up, 1, cls='stinger')
    add('nemesis.fall', nemesis_fall, 1, cls='stinger')
    add('nemesis.taunt.vampire', taunt_vampire, 3, cls='taunt')
    add('nemesis.taunt.wolf', taunt_wolf, 3, cls='taunt')
    add('nemesis.taunt.hunter', taunt_hunter, 3, cls='taunt')
    for lv in (1, 2, 3):
        add(f'raid.horn.vampire.i{lv}', horn_vampire(lv), 1, cls='horn', sub_key='raid.horn.vampire')
        add(f'raid.horn.wolf.i{lv}', horn_wolf(lv), 2, cls='horn', sub_key='raid.horn.wolf')
        add(f'raid.horn.hunter.i{lv}', horn_hunter(lv), 1, cls='horn', sub_key='raid.horn.hunter')
    add('status.heartbeat.low', heartbeat_loop(66, 4, False), 1, kind='loop', sub=False)
    add('status.heartbeat.critical', heartbeat_loop(104, 6, True), 1, kind='loop', sub=False)
    add('blood.underwater', blood_underwater, 1, kind='loop', sub=False)
    add('blood.submerge', blood_submerge, 2, cls='misc')
    for name, fn in [('flesh', step_flesh), ('bone', step_bone), ('ash', step_ash), ('glass', step_glass)]:
        add(f'footstep.{name}', fn, 5, cls='step')
    for name, fn in [('choir', amb_choir), ('creak', amb_creak), ('whisper', amb_whisper), ('drip', amb_drip),
                     ('ash', amb_ash), ('glass', amb_glass), ('ice', amb_ice), ('bones', amb_bones)]:
        add(f'gehena.{name}', fn, 3, cls='idle')
    add('ambient.overworld_night', night_bed, 1, kind='ambient', sub=False)
