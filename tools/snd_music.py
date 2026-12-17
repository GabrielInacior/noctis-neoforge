"""The Noctis score: eight composed stereo tracks, rendered from the synthetic instruments in snd_instruments.

A Song is a bar grid. Parts are written as chord progressions (scale degrees, voice-led automatically) and melodies
(lists of (scale degree, beats); None is a rest), placed on buses with a pan and a reverb send. Every track is mastered
to an integrated loudness with a lookahead limiter and ends on a long fade. Deterministic like the rest of sounds.py.
"""
import numpy as np
from scipy import signal
from scipy.ndimage import maximum_filter1d, uniform_filter1d

from snd_core import *
import sounds as S
import snd_instruments as I

SCALES = {'minor': [0, 2, 3, 5, 7, 8, 10], 'harmonic': [0, 2, 3, 5, 7, 8, 11], 'phrygian': [0, 1, 3, 5, 7, 8, 10],
          'phrygian_dom': [0, 1, 4, 5, 7, 8, 10], 'dorian': [0, 2, 3, 5, 7, 9, 10]}


def mf(m): return 440 * 2 ** ((m - 69) / 12)


class Song:
    def __init__(self, bpm, meter, bars, tonic, scale, space=(3.2, .38, .035), wet=.34, tail=6.0):
        self.beat = 60 / bpm; self.meter = meter; self.bars = bars; self.tonic = tonic; self.scale = SCALES[scale]
        self.n = n_(bars * meter * self.beat + tail)
        self.dry = np.zeros((self.n, 2)); self.send = np.zeros((self.n, 2)); self.space = space; self.wet = wet

    def t(self, bar, beat=0): return (bar * self.meter + beat) * self.beat

    def deg(self, d, octave=0):
        o, i = divmod(int(d), 7)
        return self.tonic + 12 * (o + octave) + self.scale[i]

    def put(self, x, at, gain=1.0, pan=0.0, send=.4):
        i = max(0, int(at * SR)); x = x[:self.n - i]
        if len(x) <= 0: return
        a = (pan + 1) * np.pi / 4
        for ch, g in ((0, np.cos(a)), (1, np.sin(a))):
            self.dry[i:i + len(x), ch] += x * gain * g
            self.send[i:i + len(x), ch] += x * gain * g * send

    def voicing(self, d, centre, size=3):
        """The chord on degree d, each tone moved to the octave closest to centre (this is the voice leading)."""
        out = []
        for k in range(size):
            m = self.deg(d + 2 * k)
            m += 12 * round((centre - m) / 12)
            out.append(m)
        return sorted(out)

    def pad(self, inst, prog, bar0, per, gain, centre, send=.55, width=.6, size=3, **kw):
        """prog: chord degrees, one every `per` bars."""
        for j, d in enumerate(prog):
            at = self.t(bar0 + j * per); dur = per * self.meter * self.beat
            notes = self.voicing(d, centre, size)
            for k, m in enumerate(notes):
                pan = width * (k / max(len(notes) - 1, 1) * 2 - 1)
                self.put(inst(mf(m), dur, **kw), at, gain / np.sqrt(len(notes)), pan, send)

    def bass(self, inst, prog, bar0, per, gain, octave=-2, send=.3, **kw):
        for j, d in enumerate(prog):
            self.put(inst(mf(self.deg(d % 7, octave)), per * self.meter * self.beat, **kw), self.t(bar0 + j * per), gain, 0, send)

    def melody(self, inst, notes, bar0, gain, octave=0, pan=0.0, send=.5, legato=.95, ring=None, **kw):
        b = 0.0; g = R()
        for d, beats in notes:
            if d is not None:
                dur = ring if ring else beats * self.beat * legato
                self.put(inst(mf(self.deg(d, octave)), dur, **kw), self.t(bar0, b) + g.uniform(0, .012), gain * g.uniform(.9, 1.05), pan, send)
            b += beats

    def arp(self, inst, prog, bar0, per, pattern, step, gain, centre, send=.6, ring=2.2, **kw):
        """pattern indexes the tones of the voiced chord (with its octave above); one note every `step` beats."""
        g = R()
        for j, d in enumerate(prog):
            notes = self.voicing(d, centre); notes += [m + 12 for m in notes]
            count = int(per * self.meter / step)
            for k in range(count):
                p = pattern[k % len(pattern)]
                if p is None: continue
                self.put(inst(mf(notes[p]), ring, **kw), self.t(bar0 + j * per, k * step) + g.uniform(0, .01), gain * g.uniform(.75, 1.05), g.uniform(-.55, .55), send)

    def ostinato(self, prog, bar0, per, pattern, step, gain, octave=-1, pan=0.0, send=.25):
        """Short bowed notes on the chord root: pattern holds scale-degree offsets from the root."""
        g = R()
        for j, d in enumerate(prog):
            for k in range(int(per * self.meter / step)):
                p = pattern[k % len(pattern)]
                if p is None: continue
                acc = 1.25 if (k * step) % 1 == 0 else .8
                x = I.cello(mf(self.deg(d % 7 + p, octave)), step * self.beat * .7, att=.015, rel=.12)
                self.put(x, self.t(bar0 + j * per, k * step) + g.uniform(0, .006), gain * acc, pan + g.uniform(-.15, .15), send)

    def drums(self, pattern, bar0, bars, gain, send=.3):
        """pattern: list of (beat, kind, level) for one bar. kind: taiko, low, drum, rim."""
        g = R(); kit = {}
        for k in range(3):
            kit[('taiko', k)] = I.taiko(56 + 3 * k, 1.5, 1.0); kit[('low', k)] = I.taiko(41 + 2 * k, 2.0, 1.3)
            kit[('drum', k)] = I.frame_drum(118 + 9 * k, .8); kit[('rim', k)] = I.frame_drum(150 + 12 * k, rim=True)
        for b in range(bars):
            for beat, kind, lv in pattern:
                pan = {'taiko': -.15, 'low': 0, 'drum': .28, 'rim': -.35}[kind]
                self.put(kit[(kind, int(g.integers(3)))], self.t(bar0 + b, beat) + g.uniform(0, .007), gain * lv * g.uniform(.88, 1.06), pan, send)

    def drone(self, m, bar0, bars, gain, send=.3):
        d = bars * self.meter * self.beat
        self.put(I.sub_drone(mf(m), d, att=min(5, d / 3), rel=min(6, d / 3)), self.t(bar0), gain, -.25, send)
        self.put(I.sub_drone(mf(m) * 1.003, d, att=min(5, d / 3), rel=min(6, d / 3)), self.t(bar0), gain, .25, send)

    def bell(self, d, bar, gain, octave=0, beat=0, ring=6.0, pan=0.0):
        self.put(I.bell_note(mf(self.deg(d, octave)), ring, ring), self.t(bar, beat), gain, pan, .8)

    def swell(self, bar, gain, bars=1):
        d = bars * self.meter * self.beat
        for pan in (-.5, .5):
            self.put(I.cymbal_swell(d), self.t(bar) - d, gain, pan, .7)

    def render(self, lufs=-15.0, fade_in=1.2, fade_out=7.0):
        t60, br, pre = self.space
        out = self.dry.copy()
        for ch in range(2):
            r = impulse(t60, br, pre, seed=4100 + ch)
            r = r / np.sqrt(np.sum(r ** 2))
            y = signal.fftconvolve(self.send[:, ch], r)[:self.n]
            out[:, ch] += self.wet * hp(y, 140, 1)
        out = signal.sosfilt(S._sos('high', 26, 2), out, axis=0)
        a, b = n_(fade_in), n_(fade_out)
        out[:a] *= (np.linspace(0, 1, a) ** 1.5)[:, None]
        out[-b:] *= (np.linspace(1, 0, b) ** 1.8)[:, None]
        import pyloudnorm as pyln
        meter = pyln.Meter(SR)
        out /= np.max(np.abs(out)) + 1e-12
        lim = 10 ** (-1.6 / 20)
        gain = 10 ** ((lufs - meter.integrated_loudness(out)) / 20)
        for _ in range(3):
            y = out * gain
            k = int(SR * .008) | 1
            e = maximum_filter1d(np.max(np.abs(y), axis=1), k)
            y = y * uniform_filter1d(np.minimum(1.0, lim / np.maximum(e, 1e-9)), k)[:, None]
            err = lufs - meter.integrated_loudness(y)
            if abs(err) < .3: break
            gain *= 10 ** (err / 20)
        return y


choir_o = lambda f, d: I.choir_note(f, d, 'o', att=min(.9, d * .3), rel=1.6, voices=2)
choir_a = lambda f, d: I.choir_note(f, d, 'a', att=min(.6, d * .25), rel=1.5, voices=2)
choir_u = lambda f, d: I.choir_note(f, d, 'u', att=min(1.3, d * .35), rel=2.0, voices=2)
pad_str = lambda f, d: I.strings(f, d, att=min(1.0, d * .3), rel=1.6, bright=.75, players=3)
lead_str = lambda f, d: I.strings(f, d, att=.16, rel=.7, bright=1.1, players=4)
lead_cello = lambda f, d: I.cello(f, d, att=.16, rel=.8)
pad_organ = lambda f, d: I.organ_note(f, d, att=min(.7, d * .2), rel=1.4)
pad_glass = lambda f, d: I.glass_note(f, d, att=min(1.4, d * .35), rel=2.2)
lead_glass = lambda f, d: I.glass_note(f, d, att=.25, rel=1.4)
lead_brass = lambda f, d: I.brass(f, d, att=.12, rel=.5)
box = lambda f, d: I.music_box(f, d, 1.7)
harp = lambda f, d: I.pluck(f, d, .6, .997)


def gehena_deep(v):
    """Gehena I. D phrygian, 54 bpm: a floor drone, men's choir walking i-II-i-vii, a cello that answers."""
    s = Song(54, 4, 38, 50, 'phrygian', space=(4.2, .3, .05), wet=.42)
    A = [0, 1, 0, 6]; B = [3, 1, 5, 1]
    s.drone(26, 0, 38, .34)
    s.pad(choir_u, A, 2, 2, .42, 50)
    s.pad(pad_str, A, 10, 2, .3, 57); s.pad(choir_o, A, 10, 2, .42, 52)
    theme = [(4, 3), (5, 1), (4, 4), (3, 2), (2, 2), (1, 4), (0, 3), (1, 1), (2, 2), (4, 2), (1, 4), (0, 4)]
    s.melody(lead_cello, theme, 10, .4, -1, .15)
    s.pad(choir_a, B, 18, 2, .42, 57); s.pad(pad_organ, B, 18, 2, .2, 50); s.bass(pad_organ, B, 18, 2, .24, -2)
    s.melody(lead_str, [(7, 4), (8, 4), (7, 2), (6, 2), (5, 4), (4, 4), (5, 2), (3, 2), (1, 8)], 18, .26, 0, -.2)
    s.pad(choir_o, A, 26, 2, .38, 52)
    s.melody(lead_cello, theme, 26, .34, -1, -.1)
    s.pad(choir_u, [0, 0], 34, 2, .34, 50)
    for b, d in [(2, 0), (10, 0), (18, 3), (26, 0), (34, 0)]: s.bell(d, b, .16, 0, ring=7)
    s.drums([(0, 'low', 1)], 18, 8, .22, send=.6)
    return s.render(-16.0)


def gehena_court(v):
    """Gehena II. A harmonic minor, 48 bpm: organ and high voices over a lament bass, i-iv-V-i then VI-iv-V-V."""
    s = Song(48, 4, 34, 57, 'harmonic', space=(4.6, .42, .06), wet=.45)
    A = [0, 3, 4, 0]; B = [5, 3, 4, 4]
    s.drone(33, 0, 34, .25)
    s.pad(pad_organ, A, 0, 2, .36, 55); s.bass(pad_organ, A, 0, 2, .3, -2)
    theme = [(4, 4), (5, 2), (4, 2), (3, 4), (2, 4), (1, 3), (-1, 1), (1, 4), (2, 2), (1, 2), (0, 4)]
    s.pad(pad_organ, A, 8, 2, .3, 55); s.bass(pad_organ, A, 8, 2, .28, -2)
    s.melody(lambda f, d: I.choir_note(f, d, 'a', att=.45, rel=1.5, voices=3), theme, 8, .42, 0, .1)
    s.pad(pad_str, B, 16, 2, .36, 60); s.pad(choir_u, B, 16, 2, .34, 52); s.bass(lead_cello, B, 16, 2, .28, -2)
    s.melody(lead_str, [(9, 6), (7, 2), (7, 4), (5, 4), (6, 4), (8, 4), (6, 8)], 16, .27, 0, -.25)
    s.pad(pad_organ, A, 24, 2, .34, 55); s.pad(choir_o, A, 24, 2, .32, 57); s.bass(pad_organ, A, 24, 2, .28, -2)
    s.melody(lead_cello, theme, 24, .36, -1, -.1)
    s.pad(pad_organ, [0], 32, 2, .32, 55)
    for b in (0, 8, 16, 24, 32): s.bell(0 if b != 16 else 5, b, .13, 0, ring=8, pan=.3)
    return s.render(-16.0)


def limiar(v):
    """The Limiar. E dorian in three, 66 bpm: glass harmonica, bowed pads and a music box that never quite resolves."""
    s = Song(66, 3, 56, 52, 'dorian', space=(3.8, .8, .03), wet=.48)
    A = [0, 3, 0, 6]; B = [2, 3, 1, 4]
    s.pad(pad_glass, A, 0, 4, .3, 64)
    s.arp(box, A, 0, 4, [0, 2, 4, 5, 4, 2], 1, .13, 71, ring=2.0)
    theme = [(4, 3), (5, 2), (4, 1), (2, 3), (3, 3), (4, 2), (7, 1), (6, 3), (5, 3), (4, 3),
             (2, 3), (3, 2), (2, 1), (0, 3), (1, 3), (2, 2), (-1, 1), (0, 6)]
    s.pad(pad_str, A, 16, 4, .34, 59); s.bass(lead_cello, A, 16, 4, .2, -1)
    s.melody(lead_glass, theme, 16, .32, 1, -.15)
    s.pad(pad_str, B, 32, 4, .32, 59); s.pad(choir_u, B, 32, 4, .24, 55)
    s.arp(harp, B, 32, 4, [0, 1, 2, 3, 2, 1], 1, .17, 59, ring=2.4)
    s.melody(lead_cello, [(9, 6), (8, 3), (7, 3), (5, 6), (7, 6), (4, 6), (6, 3), (5, 3), (4, 12)], 32, .28, -1, .2)
    s.pad(pad_glass, [0, 3], 48, 4, .28, 64)
    s.arp(box, [0, 0], 48, 4, [0, None, 2, None, 4, None], 1, .12, 71, ring=2.6)
    return s.render(-16.5)


def hall(v):
    """The Hall of Oaths. D minor, 46 bpm: a slow organ chorale, voices enter on the second statement."""
    s = Song(46, 4, 32, 50, 'harmonic', space=(5.0, .42, .07), wet=.5)
    P = [0, 3, 6, 2, 5, 3, 4, 0]
    s.pad(pad_organ, P, 0, 2, .42, 53); s.bass(pad_organ, P, 0, 2, .34, -2)
    s.pad(pad_organ, P, 16, 2, .36, 53); s.bass(pad_organ, P, 16, 2, .34, -2)
    s.pad(choir_o, P, 16, 2, .36, 60)
    cantus = [(4, 4), (3, 4), (2, 4), (3, 4), (4, 4), (6, 4), (4, 8), (7, 4), (5, 4), (4, 4), (3, 4), (2, 4), (1, 4), (0, 8)]
    s.melody(lambda f, d: I.choir_note(f, d, 'a', att=.8, rel=2.0, voices=3), cantus, 16, .4, 0, 0)
    for b in (0, 8, 16, 24): s.bell(0, b, .14, 0, ring=9, pan=-.3)
    s.bell(4, 30, .1, 0, ring=9, pan=.3)
    return s.render(-16.5, fade_out=9)


def combat(v):
    """Combat. C minor, 128 bpm, tension in layers: drums, then ostinato, then strings, then brass."""
    s = Song(128, 4, 68, 48, 'harmonic', space=(1.9, .4, .02), wet=.24, tail=4)
    A = [0, 5, 3, 4]; B = [0, 1, 5, 4]
    base = [(0, 'low', 1), (.75, 'drum', .5), (1.5, 'taiko', .7), (2, 'low', .85), (2.75, 'drum', .5), (3, 'taiko', .75), (3.5, 'drum', .6)]
    drive = base + [(k * .5 + .25, 'rim', .32) for k in range(8)]
    s.drums(base, 0, 16, .5); s.drums(drive, 16, 48, .5); s.drums([(0, 'low', 1)], 64, 1, .7, send=.8)
    s.drone(24, 0, 66, .2)
    ost = [0, 0, 2, 0, 4, 0, 2, 1]
    s.ostinato(A, 8, 2, ost, .5, .2)
    s.ostinato(B, 16, 4, ost, .5, .22); s.ostinato(A, 32, 4, ost, .5, .25); s.ostinato(A, 48, 4, ost, .5, .28)
    s.pad(pad_str, A, 24, 2, .3, 60); s.pad(pad_str, B, 32, 4, .3, 60); s.pad(pad_str, A, 48, 4, .34, 62)
    call = [(4, 3), (5, 1), (4, 2), (2, 2), (3, 3), (2, 1), (1, 4), (2, 3), (3, 1), (4, 2), (7, 2), (6, 6), (None, 2)]
    s.melody(lead_brass, call, 32, .3, 0, -.1, send=.35)
    s.melody(lead_brass, call, 48, .32, 0, -.1, send=.35); s.melody(lead_str, call, 48, .24, 1, .25, send=.35)
    s.pad(choir_a, A, 48, 4, .3, 57)
    for b in (16, 32, 48): s.swell(b, .12)
    return s.render(-14.5, fade_in=.3, fade_out=5)


def boss(v):
    """Boss. D phrygian dominant, 112 bpm: organ and choir over taiko, the theme climbs a third for the last statement."""
    s = Song(112, 4, 66, 50, 'phrygian_dom', space=(2.8, .4, .03), wet=.32, tail=5)
    A = [0, 1, 0, 6]; B = [3, 1, 6, 0]
    hits = [(0, 'low', 1), (1, 'taiko', .6), (1.5, 'taiko', .5), (2, 'low', .9), (2.5, 'drum', .5), (3, 'taiko', .8), (3.33, 'drum', .5), (3.66, 'drum', .65)]
    s.drums([(0, 'low', 1), (2, 'low', .7)], 0, 8, .55, send=.6)
    s.drums(hits, 8, 54, .52)
    s.drone(26, 0, 64, .25)
    s.pad(pad_organ, A, 0, 2, .32, 53); s.bass(pad_organ, A, 0, 2, .3, -2)
    s.ostinato(A, 8, 4, [0, None, 0, 0, 1, None, 0, -1], .5, .25)
    s.pad(choir_a, A, 8, 4, .36, 57)
    theme = [(0, 2), (1, 2), (2, 3), (1, 1), (0, 2), (4, 6), (5, 2), (4, 2), (3, 2), (2, 2), (1, 2), (2, 2), (1, 2), (0, 2)]
    s.melody(lead_brass, theme, 16, .32, 0, 0, send=.4)
    s.pad(pad_organ, A, 16, 2, .28, 53); s.ostinato(A, 16, 2, [0, 0, 1, 0, 2, 0, 1, 0], .5, .25)
    s.pad(choir_o, B, 24, 4, .42, 57); s.pad(pad_str, B, 24, 4, .3, 62); s.ostinato(B, 24, 4, [0, 0, 1, 0, 2, 0, 1, 0], .5, .26)
    s.melody(lead_cello, [(7, 8), (8, 8), (6, 8), (7, 8), (10, 8), (8, 8), (6, 8), (7, 8)], 24, .3, -1, -.2)
    top = [(d + 2 if d is not None else None, b) for d, b in theme]
    s.melody(lead_brass, top, 40, .34, 0, -.15, send=.4); s.melody(lead_str, top, 40, .25, 1, .25, send=.4)
    s.pad(choir_a, A, 40, 2, .38, 62); s.pad(pad_organ, A, 40, 2, .26, 53); s.ostinato(A, 40, 2, [0, 0, 1, 0, 2, 0, 1, 0], .5, .28)
    s.melody(lead_brass, theme, 48, .34, 0, 0, send=.4); s.pad(choir_a, A, 48, 4, .42, 62); s.ostinato(A, 48, 4, [0, 0, 1, 0, 2, 0, 1, 0], .5, .28)
    for b, d in [(0, 0), (16, 0), (24, 3), (40, 0), (48, 0), (62, 0)]: s.bell(d, b, .15, -1, ring=6)
    for b in (16, 24, 40): s.swell(b, .12)
    return s.render(-14.0, fade_in=.3, fade_out=6)


def menu(v):
    """Main theme. G minor, 72 bpm: stated by a music box, taken up by a cello, then by the full ensemble, then the box alone."""
    s = Song(72, 3, 58, 55, 'harmonic', space=(3.6, .5, .045), wet=.4)
    P = [0, 5, 3, 4]; Q = [0, 2, 3, 4]
    theme = [(0, 2), (2, 1), (4, 3), (5, 2), (4, 1), (2, 3), (3, 2), (5, 1), (7, 3), (6, 2), (5, 1), (4, 3),
             (0, 2), (2, 1), (4, 3), (7, 2), (6, 1), (5, 3), (3, 2), (2, 1), (1, 2), (-1, 1), (0, 6)]
    s.melody(box, theme, 2, .24, 1, .1, ring=2.2)
    s.pad(pad_glass, P, 2, 4, .16, 62)
    s.pad(pad_str, P, 18, 4, .32, 58); s.bass(lead_cello, P, 18, 4, .14, -2)
    s.melody(lead_cello, theme, 18, .38, -1, -.1)
    s.arp(harp, P, 18, 4, [0, 2, 3, 4, 3, 2], 1, .1, 58)
    s.pad(pad_str, Q, 34, 4, .36, 62); s.pad(choir_a, Q, 34, 4, .34, 57); s.bass(pad_organ, Q, 34, 4, .24, -2)
    s.melody(lead_str, theme, 34, .3, 1, .1); s.melody(lead_brass, theme, 34, .16, 0, -.3)
    s.drums([(0, 'low', 1), (2, 'drum', .25)], 34, 16, .24, send=.6)
    s.swell(34, .1, 2)
    s.melody(box, theme[:12], 50, .22, 1, -.1, ring=2.6)
    s.pad(pad_glass, [0, 0], 50, 4, .16, 62)
    s.bell(0, 2, .09, 0, ring=7); s.bell(0, 34, .15, -1, ring=8); s.bell(0, 56, .09, 0, ring=7)
    return s.render(-15.5)


def hunters(v):
    """The hunters' chapter. F dorian march, 88 bpm: low strings, frame drums, a horn hymn that the strings answer."""
    s = Song(88, 4, 48, 53, 'dorian', space=(2.6, .38, .03), wet=.34, tail=5)
    A = [0, 3, 6, 0]; B = [2, 6, 3, 4]
    march = [(0, 'low', .8), (1, 'drum', .55), (1.75, 'rim', .4), (2, 'taiko', .65), (3, 'drum', .55), (3.5, 'rim', .4), (3.75, 'rim', .5)]
    s.drums(march, 4, 40, .4)
    s.ostinato(A, 0, 4, [0, None, 4, None, 0, None, 4, 4], .5, .22)
    hymn = [(0, 3), (1, 1), (2, 2), (4, 2), (3, 3), (2, 1), (1, 4), (2, 3), (3, 1), (4, 2), (6, 2), (4, 8)]
    s.melody(lead_brass, hymn, 8, .32, 0, -.15, send=.45)
    s.pad(pad_str, A, 8, 2, .28, 58); s.ostinato(A, 8, 2, [0, None, 4, None, 0, None, 4, 4], .5, .22)
    s.pad(pad_str, B, 16, 4, .32, 60); s.ostinato(B, 16, 4, [0, None, 4, None, 0, 2, 4, 2], .5, .23)
    s.melody(lead_str, [(9, 6), (8, 2), (6, 8), (7, 6), (6, 2), (4, 8), (7, 6), (9, 2), (10, 8), (8, 6), (6, 2), (4, 8)], 16, .28, 0, .2)
    s.melody(lead_brass, hymn, 32, .36, 0, -.15, send=.45)
    s.pad(choir_a, A, 32, 2, .3, 58); s.pad(pad_str, A, 32, 2, .28, 63); s.ostinato(A, 32, 2, [0, None, 4, None, 0, 2, 4, 2], .5, .24)
    s.melody(lead_cello, hymn, 40, .34, -1, .1)
    s.pad(pad_str, A, 40, 2, .26, 58)
    s.bell(0, 8, .11, 0, ring=6); s.bell(0, 32, .13, 0, ring=6)
    s.swell(32, .1)
    return s.render(-15.0, fade_in=.6, fade_out=6)


def register(add):
    both = [gehena_deep, gehena_court]
    add('music.gehena', lambda v: both[v](v), 2, kind='music', style='legacy', sub=False)
    for name, fn in [('limiar', limiar), ('hall', hall), ('combat', combat), ('boss', boss), ('menu', menu), ('hunters', hunters)]:
        add('music.' + name, fn, 1, kind='music', sub=False)
