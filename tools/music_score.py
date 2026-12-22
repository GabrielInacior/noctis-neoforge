"""The score of the Hall of Oaths (original composition) and the rules it is checked against.

A section is a list of bars; a bar is (soprano, chords):
  soprano  "D5:2 A4:1 Bb4:1"            notes with their length in beats ("r" rests)
  chords   "Dm/D3:2 Dm/F3:1 Gm/G3:1"    chord name / bass note : beats
The alto and tenor are not written by hand: `voice()` searches, over the whole piece, for the smoothest pair that keeps the
rules (no parallel fifths or octaves against any voice, no crossing, leading note not doubled, third always present).
`check()` then verifies the finished four voices at every instant, passing notes included.
"""
from dataclasses import dataclass

NAMES = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), 'dim': (0, 3, 6), '7': (0, 4, 7, 10), 'sus4': (0, 5, 7), 'm7b5': (0, 3, 6, 10),
        'dim7': (0, 3, 6, 9), '5': (0, 7)}


def midi(n):
    i = 1
    pc = NAMES[n[0]]
    while n[i] in '#b':
        pc += 1 if n[i] == '#' else -1
        i += 1
    return 12 * (int(n[i:]) + 1) + pc


def chord(name):
    i = 1
    pc = NAMES[name[0]]
    while i < len(name) and name[i] in '#b':
        pc += 1 if name[i] == '#' else -1
        i += 1
    q = name[i:]
    return pc % 12, [(pc + k) % 12 for k in QUAL[q]], q


@dataclass
class Note:
    t: float      # beats
    d: float      # beats
    m: int        # midi


@dataclass
class Ev:
    t: float
    d: float
    name: str
    bass: int


def parse(bars, meter=4):
    sop, evs = [], []
    for i, (s, c) in enumerate(bars):
        for txt, is_sop in ((s, True), (c, False)):
            t = i * meter
            for tok in txt.split():
                a, d = tok.rsplit(':', 1)
                d = float(d)
                if is_sop:
                    if a != 'r':
                        sop.append(Note(t, d, midi(a)))
                else:
                    name, bass = a.split('/')
                    evs.append(Ev(t, d, name, midi(bass)))
                t += d
            assert abs(t - (i + 1) * meter) < 1e-6, ('bar %d does not add up' % (i + 1), txt)
    return sop, evs


ALTO = (midi('F3'), midi('D5'))
TENOR = (midi('C3'), midi('G4'))


def perfect(a, b):
    """7 for a fifth, 0 for a unison or octave, None otherwise."""
    iv = abs(a - b) % 12
    return iv if iv in (0, 7) else None


def parallel(p, q):
    """Do two voices (p = previous pitches (hi, lo), q = next) move in parallel or consecutive fifths or octaves?"""
    if p[0] == q[0] or p[1] == q[1]:
        return False
    a, b = perfect(*p), perfect(*q)
    return a is not None and a == b


def voice(sop, evs, loop=True):
    """Alto and tenor for every chord event, by dynamic programming."""
    def at(t):
        return next((n.m for n in sop if n.t - 1e-6 <= t < n.t + n.d - 1e-6), None)

    cands, frame = [], []
    for e in evs:
        root, pcs, q = chord(e.name)
        s = at(e.t)
        assert s is not None, ('no soprano at beat', e.t)
        assert s % 12 in pcs, ('soprano note outside chord', e.name, e.t, s)
        # a pedal point on the tonic or the dominant may lie outside the harmony above it
        assert e.bass % 12 in pcs or e.bass % 12 in (2, 9), ('bass note outside chord', e.name, e.t)
        inside = [n.m for n in sop if n.t < e.t + e.d - 1e-6 and n.t + n.d > e.t + 1e-6]
        low = min(inside)
        leading = 1  # C#, the leading note of D minor
        out = []
        for a in range(ALTO[0], ALTO[1] + 1):
            if a % 12 not in pcs or a > min(s, low) or s - a > 16:
                continue
            for t in range(TENOR[0], TENOR[1] + 1):
                if t % 12 not in pcs or t > a or t < e.bass or a - t > 12:
                    continue
                have = [s % 12, a % 12, t % 12, e.bass % 12]
                third = pcs[1]
                if third not in have:
                    continue
                if len(pcs) == 4 and pcs[3] not in have:
                    continue
                if leading in pcs and have.count(leading) > 1:
                    continue
                cost = 0.0
                if len(set(pcs) - set(have)):
                    cost += 3
                if have.count(third) > 1:
                    cost += 1.5
                if a == s or t == a:
                    cost += 3
                if t == e.bass:
                    cost += 2
                cost += 0.12 * abs(a - 65) + 0.12 * abs(t - 57)
                out.append((a, t, cost))
        assert out, ('no voicing possible', e.name, e.t)
        cands.append(out)
        frame.append((s, e.bass))

    def step(i, u, j, v):
        """Cost of moving from voicing u of chord i to voicing v of chord j; None if forbidden."""
        # the soprano just before the change (a passing note may make the parallel)
        prev_s = at(evs[j].t - 1e-3) if evs[j].t > 0 else frame[i][0]
        x = (prev_s, u[0], u[1], frame[i][1])
        y = (frame[j][0], v[0], v[1], frame[j][1])
        for p in range(4):
            for r in range(p + 1, 4):
                if parallel((x[p], x[r]), (y[p], y[r])):
                    return None
        c = 0.0
        for k in (1, 2):
            d = abs(y[k] - x[k])
            c += d * 0.6 + (d > 5) * 2 + (d > 7) * 6 + (d == 3 and x[k] % 12 == 10 and y[k] % 12 == 1) * 8
        if x[1] > y[2] + 0 and y[1] < x[2]:
            c += 2
        if x[1] % 12 == 1 and y[1] != x[1] + 1:
            c += 1.5
        return c

    n = len(evs)
    best = [[c[2] for c in cands[0]]]
    back = []
    for i in range(1, n):
        row, ptr = [], []
        for v in cands[i]:
            opts = []
            for k, u in enumerate(cands[i - 1]):
                if best[-1][k] is None:
                    continue
                c = step(i - 1, u, i, v)
                if c is not None:
                    opts.append((best[-1][k] + c + v[2], k))
            m = min(opts) if opts else (None, -1)
            row.append(m[0])
            ptr.append(m[1])
        if all(x is None for x in row):
            raise AssertionError(('voice leading impossible into', evs[i].name, 'beat', evs[i].t,
                                  'bar', int(evs[i].t // 4) + 1, frame[i - 1], frame[i]))
        best.append(row)
        back.append(ptr)
    ends = [(best[-1][k], k) for k in range(len(cands[-1])) if best[-1][k] is not None]
    if loop:  # the last chord leads back into the first without a parallel
        wrap = []
        for c, k in ends:
            u = cands[-1][k]
            x = (sop[-1].m, u[0], u[1], evs[-1].bass)
            for v in cands[0]:
                y = (frame[0][0], v[0], v[1], frame[0][1])
                if not any(parallel((x[p], x[r]), (y[p], y[r])) for p in range(4) for r in range(p + 1, 4)):
                    wrap.append((c, k))
                    break
        ends = wrap or ends
    k = min(ends)[1]
    path = [k]
    for ptr in reversed(back):
        k = ptr[k]
        path.append(k)
    path.reverse()
    alto = [Note(e.t, e.d, cands[i][path[i]][0]) for i, e in enumerate(evs)]
    tenor = [Note(e.t, e.d, cands[i][path[i]][1]) for i, e in enumerate(evs)]
    bass = [Note(e.t, e.d, e.bass) for e in evs]
    return alto, tenor, bass


def tie(notes):
    """Held notes are tied, so that an unchanged inner voice is not struck again."""
    out = []
    for n in notes:
        if out and out[-1].m == n.m and abs(out[-1].t + out[-1].d - n.t) < 1e-6 and out[-1].d < 7.5:
            out[-1] = Note(out[-1].t, out[-1].d + n.d, n.m)
        else:
            out.append(Note(n.t, n.d, n.m))
    return out


def check(voices, loop=True):
    """Parallel fifths/octaves and voice crossing at every instant of the finished four voices (S, A, T, B)."""
    end = max(n.t + n.d for v in voices for n in v)
    times = sorted({round(n.t, 4) for v in voices for n in v})

    def at(v, t):
        return next((n.m for n in v if n.t - 1e-4 <= t < n.t + n.d - 1e-4), None)

    states = [(t, [at(v, t) for v in voices]) for t in times]
    par, cross = [], []
    pairs = states + ([states[0]] if loop else [])
    for (t0, x), (t1, y) in zip(pairs, pairs[1:]):
        for p in range(4):
            for r in range(p + 1, 4):
                if None not in (x[p], x[r], y[p], y[r]) and parallel((x[p], x[r]), (y[p], y[r])):
                    par.append(('SATB'[p] + 'SATB'[r], t1, x[p], x[r], y[p], y[r]))
    for t, x in states:
        have = [(i, m) for i, m in enumerate(x) if m is not None]
        for (i, a), (j, b) in zip(have, have[1:]):
            if a < b:
                cross.append(('SATB'[i] + 'SATB'[j], t, a, b))
    return {'parallels': par, 'crossings': cross, 'beats': end}


# ----------------------------------------------------------------------------------------------- the piece
# D minor, 4/4, 72 bpm, 64 bars. The head of the theme is D - A - B flat - A: "the oath".

INTRO = [
    ('D5:4', 'Dm/D3:4'),
    ('D5:4', 'Bb/D3:4'),
    ('Bb4:4', 'Gm/D3:2 Edim/G3:2'),
    ('A4:4', 'A/C#3:4'),
]


def theme(ending):
    return [
        ('D5:2 A4:1 Bb4:1', 'Dm/D3:2 Dm/F3:1 Gm/G3:1'),
        ('A4:3 D5:1', 'F/F3:2 Dm/D3:1 Bb/Bb2:1'),
        ('F5:2 E5:1 D5:1', 'Dm/D3:2 A/C#3:1 Dm/D3:1'),
        ('E5:2 C#5:2', 'Edim/G3:2 A/A2:2'),
        ('D5:1 E5:1 F5:1 G5:1', 'Bb/Bb2:2 F/A2:1 Gm/G2:1'),
        ('A5:2 G5:1 F5:1', 'F/F3:2 C/E3:1 Dm/D3:1'),
    ] + ending


THEME_A = theme([('E5:2 D5:1 C#5:1', 'Edim/G2:2 Asus4/A2:1 A/A2:1'), ('D5:4', 'Dm/D3:4')])
THEME_B = theme([('E5:2 D5:1 C#5:1', 'Edim/G2:2 Asus4/A2:1 A7/A2:1'), ('D5:4', 'Bb/Bb2:4')])

SONG = [  # the reed sings, F major
    ('C5:3 A4:1', 'F/F3:4'),
    ('D5:2 C5:1 Bb4:1', 'Bb/D3:2 F/A2:1 Gm/Bb2:1'),
    ('C5:2 F5:2', 'F/A2:2 Dm/D3:2'),
    ('E5:3 D5:1', 'C/C3:4'),
    ('F5:2 E5:1 D5:1', 'Bb/D3:2 C/C3:1 Gm/Bb2:1'),
    ('C5:2 A4:2', 'F/A2:2 Dm/F3:2'),
    ('Bb4:2 D5:2', 'Gm/G2:2 Bb/Bb2:2'),
    ('C#5:4', 'A/A2:4'),
]

SEQUENCE = [  # the head climbs: G minor, A minor, and home to the dominant
    ('G5:2 D5:1 Eb5:1', 'Gm/G3:2 Gm/Bb2:1 Cm/C3:1'),
    ('D5:3 G5:1', 'Bb/D3:2 Gm/G2:1 Eb/Eb3:1'),
    ('A5:2 E5:1 F5:1', 'Am/A2:2 Am/C3:1 Dm/D3:1'),
    ('E5:3 A5:1', 'C/E3:2 Am/C3:1 F/A2:1'),
    ('Bb5:2 A5:1 G5:1', 'Gm/G2:2 Dm/A2:1 Edim/Bb2:1'),
    ('A5:2 F5:2', 'F/C3:2 Dm/D3:2'),
    ('E5:2 D5:2', 'Edim/G3:2 Bb/Bb2:2'),
    ('C#5:4', 'A/A2:4'),
]

DEVELOPMENT = [  # pedal points on the tonic and the dominant, then the lament bass down to the climax
    ('D5:2 A4:1 Bb4:1', 'Dm/D2:3 Gm/D2:1'),
    ('E5:2 Bb4:1 C#5:1', 'Edim/D2:3 A/D2:1'),
    ('F5:2 C5:1 D5:1', 'Dm/D2:2 F/D2:1 Bb/D2:1'),
    ('G5:2 D5:1 Eb5:1', 'Gm/D2:3 Eb/D2:1'),
    ('E5:2 A4:1 Bb4:1', 'A/A2:3 Edim/A2:1'),
    ('F5:2 D5:1 E5:1', 'Dm/A2:3 A/A2:1'),
    ('G5:2 E5:1 F5:1', 'Edim/A2:2 A7/A2:1 Dm/A2:1'),
    ('A5:4', 'A/A2:4'),
    ('F5:2 E5:2', 'Dm/D3:2 A/C#3:2'),
    ('F5:2 D5:2', 'F/C3:2 G/B2:2'),
    ('D5:2 Bb4:2', 'Bb/Bb2:2 Gm/Bb2:2'),
    ('E5:2 C#5:2', 'A/A2:2 A7/A2:2'),
]

CLIMAX = theme([('E5:2 D5:1 C#5:1', 'Edim/G2:2 Asus4/A2:1 A/A2:1'), ('D5:4', 'D/D2:4')])

EPILOGUE = [  # the organ falls back to a single flute and leaves the question on the dominant
    ('F5:2 E5:1 D5:1', 'Bb/Bb2:2 C/C3:1 Gm/Bb2:1'),
    ('D5:2 Bb4:2', 'Gm/G2:4'),
    ('A4:2 D5:2', 'Dm/F3:2 Dm/D3:2'),
    ('Bb4:2 G4:2', 'Edim/G2:4'),
    ('A4:4', 'Dm/F3:2 A/A2:2'),
    ('D5:4', 'Bb/Bb2:2 Gm/G2:2'),
    ('D5:2 C#5:2', 'Dm/A2:2 A/A2:2'),
    ('C#5:4', 'A7/A2:4'),
]

SECTIONS = [('intro', INTRO), ('theme', THEME_A), ('theme2', THEME_B), ('song', SONG), ('sequence', SEQUENCE),
            ('development', DEVELOPMENT), ('climax', CLIMAX), ('epilogue', EPILOGUE)]
HALL = [b for _, s in SECTIONS for b in s]
BPM = 72

# the wings: the same head of the theme, turned into each pact's voice. All in D, so a crossfade never grates.
VAMPIRE = [  # a slow waltz of chromatic sighs, 3/4
    ('A4:2 Bb4:1', 'Dm/D3:3'), ('A4:2 G4:1', 'A7/G3:3'), ('F4:2 A4:1', 'Dm/A2:3'), ('G#4:2 A4:1', 'G#dim7/D3:2 Dm/D3:1'),
    ('D5:2 Eb5:1', 'Gm/Bb2:2 Eb/G2:1'), ('D5:2 Bb4:1', 'Bb/F3:3'), ('A4:2 G4:1', 'A7/G3:3'), ('E4:2 C#4:1', 'A/C#3:3'),
]
WEREWOLF = [  # a call over the old dorian mode, the raised sixth is the moon
    ('D4:1 A4:3', 'D5/D2:4'), ('B4:2 A4:2', 'G/D2:4'), ('C5:2 A4:1 G4:1', 'C/C3:2 Am/C3:1 C/E3:1'), ('A4:4', 'Dm/D3:4'),
    ('D4:1 A4:1 D5:2', 'Dm/D3:4'), ('E5:2 D5:1 B4:1', 'C/C3:2 G/D3:2'), ('C5:2 G4:2', 'Am/C3:2 C/E3:2'), ('A4:4', 'Am/C3:4'),
]
HUNTER = [  # a vigil march, upright and plain
    ('D4:1.5 A4:0.5 Bb4:1 A4:1', 'Dm/F3:2 Gm/Bb2:1 Dm/F3:1'), ('G4:2 F4:2', 'Gm/Bb2:2 Dm/D3:2'),
    ('F4:1.5 G4:0.5 A4:1 C5:1', 'F/A2:4'), ('Bb4:2 A4:2', 'Gm/G2:2 A/A2:2'),
    ('D5:1.5 C5:0.5 Bb4:1 A4:1', 'Bb/Bb2:2 Gm/G2:1 Dm/F3:1'), ('G4:2 Bb4:2', 'Gm/G2:4'),
    ('A4:2 G4:1 E4:1', 'Dm/F3:2 Edim/G3:2'), ('A4:4', 'A/A2:4'),
]

SWELL = [  # the oath is taken: Gm - A - D major, opening as it goes
    ('Bb4:4', 'Gm/G2:4'), ('A4:2 C#5:2', 'Asus4/A2:2 A/A2:2'), ('D5:4', 'D/D2:4'), ('D5:4', 'D/D2:4'),
]
ARRIVAL = [('A4:4', 'Dm/D2:4'), ('D5:4', 'Dm/D2:4')]
