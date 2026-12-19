"""Round two of the woods (19/12/2026): palettes per face and bark grids, applied over wood_src_limiar / gehena / gehena2.

What the first round got wrong (owner review, 19/12/2026): planks 40 percent more contrasty than vanilla's, hue too saturated (thornwood
salmon, ghostwood lilac, dunecypress oak), log sides and stripped logs almost flat with sprinkled one-pixel specks.  So:

  * `ramp_planks` (also the doors and trapdoors): body tones 5 luminance apart, crevice at 0.6 of the body, like vanilla's boards
  * `ramp_log` / `ramp_stripped`: bark tones 7 apart, stripped tones 4 apart; key colours chosen per wood (shadow, body, light)
  * `log` and `stripped` are painted by tools/tex_bark.py (sampled lanes around hand-placed fissures and identity features);
    the seed of each face is written here so the art is reproducible.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wood_ramp import ramp3


def planks_lums(b):
    return [int(round(b * 0.6)), int(round(b * 0.76)), b - 10, b - 5, b, b + 5, b + 10, b + 16]


# wood: (planks body lum, planks keys, log body lum, log keys, stripped body lum, stripped keys)
PAL = {
    "ghostwood": (148, ("#4a4660", "#9693a6", "#d2d2de"), 112, ("#2c2a40", "#847f9a", "#c4c4d4"), 160, ("#6c6a84", "#b4b2c4", "#e0e0ea")),
    "thornwood": (84, ("#3a1012", "#8c3a34", "#bf5a4c"), 70, ("#240a0c", "#74302c", "#a8483c"), 96, ("#4a1818", "#a04540", "#c86a58")),
    "mournwood": (66, ("#140e20", "#443758", "#7d6ea6"), 52, ("#0a0612", "#382c4c", "#6c5e94"), 76, ("#241a34", "#54456e", "#8e7fb4")),
    "bonewood": (192, ("#6e5c44", "#cdbb92", "#f1e8cc"), 160, ("#5a4a34", "#bba980", "#e4d8b4"), 204, ("#8a7858", "#d8c9a0", "#f4ecd2")),
    "glasswillow": (172, ("#3c6a72", "#8ec6c6", "#d8f2ee"), 132, ("#2a5560", "#74b0b6", "#c4e8e6"), 184, ("#5c9096", "#a8d6d4", "#e2f6f2")),
    "cinderwood": (44, ("#0a0808", "#2e2826", "#5a423a"), 34, ("#060404", "#241e1c", "#4a3830"), 54, ("#1a1412", "#3a3230", "#665048")),
    "frostpine": (112, ("#1a3046", "#4d7896", "#a6cadf"), 86, ("#122638", "#3e6684", "#8ab4ce"), 126, ("#2a4c68", "#6a98b4", "#bcdcec")),
    "dunecypress": (172, ("#8a5232", "#c6b18a", "#ebdcb4"), 132, ("#6a361a", "#b89868", "#dcc590"), 184, ("#9a6a3a", "#d6bc8c", "#f0e2bc")),
}


def _end_grain(seed, rim=2.0, spacing=2.2, amp=1.1, base=4.0, cx=7.5, cy=7.5, hole=None):
    """Square growth rings: a dark bark rim, then rings that climb and fall with the distance from the heart, sampled around them."""
    import numpy as np
    import tex_paint as P
    tgt = np.zeros((16, 16))
    for y in range(16):
        for x in range(16):
            d = max(abs(x - cx), abs(y - cy))
            if d >= 6.6:
                tgt[y, x] = rim + (0.4 if d > 7.2 else 0)
            else:
                tgt[y, x] = base + amp * np.sin(d * 2 * np.pi / spacing / 2.0 + 0.6)
    fixed = dict(hole or {})
    return B.grid_text(P.paint(7, .55, .55, seed, temp=1.3, bias=P.target_bias(tgt, 2.2, 7), fixed=fixed))


EXTRA = {
    # RIMEWOOD (hunting lodges of the north): frost-bleached driftwood, hewn wide planks, deep split bark
    "rimewood": ("#2a3542", "#7890a4", "#c8d6e0", 118),
    # SABLE (the nightblade court): lacquered black wood with a plum sheen
    "sable": ("#0a060e", "#33243c", "#7a5c84", 52),
}


def extra_woods(SRC):
    ph = lambda lb: [int(lb * .55), int(lb * .72), lb - 14, lb - 7, lb, lb + 8, lb + 17, lb + 26]
    for w, (dk, mid, lt, lb) in EXTRA.items():
        s = SRC.setdefault(w, {})
        s["ramp"] = ramp3(ph(lb + 8), dk, mid, lt, sat=.8)
        s["ramp_log"] = ramp3(ph(lb - 18), dk, mid, lt, sat=.78)
        s["ramp_planks"] = ramp3(planks_lums(lb + 24), dk, mid, lt, sat=.85)
        s["acc"] = {}
    SRC["rimewood"]["planks"] = B.grid_text(B.planks(21, "h", (6, 5, 5), tops=(5, 4, 4, 3), joints=[(4, 0), (11, 1), (7, 2)], extra=_merge(_put(T(9, 1, "rdd"), 1), _put(T(2, 8, "rrd"), 1))))
    SRC["rimewood"]["log"] = _bark(22, [T(2, 0, "dddddddddddl"), T(6, 4, "ddddddd"), T(6, 14, "dd"), T(10, 0, "dddddddr"), T(10, 10, "ddddd"), T(14, 3, "dddddddddd")], _put(T(4, 0, "dddddd"), 6), lit=5, shade=1)
    SRC["rimewood"]["log_top"] = _end_grain(23, base=4.0, amp=1.2)
    SRC["sable"]["log"] = _bark(24, [T(1, 0, "dddddddd"), T(4, 3, "dddddddddd"), T(7, 0, "ddddd"), T(7, 8, "ddddddd"), T(10, 2, "dddddddd"), T(13, 0, "dddddd"), T(13, 8, "ddd")], {}, lit=5, shade=2, jh=.3, jv=1.1)
    SRC["sable"]["log_top"] = _end_grain(25, base=3.8, amp=1.3, spacing=2.6)


def apply(SRC):
    extra_woods(SRC)
    for w, (pb, pk, lb, lk, sb, sk) in PAL.items():  # the Gehena and Limiar woods
        s = SRC.get(w)
        if not s:
            continue
        s["ramp_planks"] = ramp3(planks_lums(pb), *pk, sat=.85)
        s["ramp_log"] = ramp3([int(lb * .55), int(lb * .72), lb - 14, lb - 7, lb, lb + 8, lb + 17, lb + 26], *lk, sat=.78)
        s["ramp_stripped"] = ramp3([int(sb * .72), sb - 26, sb - 17, sb - 9, sb, sb + 8, sb + 16, sb + 25], *sk, sat=.8)
        top = ramp3([int(pb * .52), int(pb * .68), pb - 14, pb - 6, pb + 2, pb + 10, pb + 19, pb + 30], *pk, sat=.85)  # end grain: the planks' keys, wider steps
        s["ramp_log_top"] = s["ramp_stripped_top"] = top
    paint_faces(SRC)


# ---------------------------------------------------------------------------------------------------------------- the painted faces
import tex_bark as B
from wood_ramp import stamp

T = B.trace
LOG_SHARES = [.05, .13, .2, .25, .19, .12, .06]
STRIP_SHARES = [.02, .1, .2, .26, .22, .14, .06]


def _bark(seed, fis, extra=None, shares=LOG_SHARES, **kw):
    kw.setdefault("lit", 4)
    kw.setdefault("shade", 1)
    return B.grid_text(B.bark(shares, seed, fissures=fis, extra=extra, **kw))


def _strip(seed, lanes, fis=(), extra=None, jh=.3, jv=.4, temp=1.7, w=2.0):
    """Stripped log: the lane tone of each column typed by hand (digit 4 = body, each step 0.55 of a level), the sampler fills the rest."""
    import numpy as np
    import tex_paint as P
    lane = "".join(lanes.split())
    tgt = np.array([[3.4 + (int(lane[x]) - 4) * 0.7 for x in range(16)] for _ in range(16)])
    fixed = {}
    for tr in fis:
        for x, y in tr:
            fixed[(x, y)] = 1
    if extra:
        fixed.update(extra)
    return B.grid_text(P.paint(7, jh, jv, seed, temp=temp, bias=P.target_bias(tgt, w, 7), fixed=fixed))


def _put(pts, v):
    return {p: v for p in pts}


def _merge(*ds):
    o = {}
    for d in ds:
        o.update(d)
    return o


def logs():
    out = {}
    # GHOSTWOOD: long fibre ridges, dashed fissures, one spirit knot (a dark ring round a pale eye with a teal pith)
    fis = [T(1, 1, "dddddlddd"), T(0, 12, "ddd"), T(5, 0, "dddd"), T(5, 6, "ddddrdd"), T(9, 2, "ddddddd"), T(10, 12, "ddd"), T(13, 0, "ddd"), T(13, 5, "ddddddldd")]
    knot = {(7, 9): 1, (8, 9): 1, (6, 10): 1, (9, 10): 1, (7, 10): 5, (8, 10): 5, (6, 11): 1, (9, 11): 1, (7, 11): 4, (8, 11): 4, (7, 12): 1, (8, 12): 1}
    out["ghostwood"] = dict(log=stamp(_bark(5, fis, knot), [(7, 10, "c")]))
    # THORNWOOD: slanting fissures and three thorn stubs
    fis = [T(2, 0, "dddldddddddldddd"), T(8, 1, "ddrdddddrdd"), T(13, 0, "dddrdddddrddd")]
    thorn = lambda x, y: {(x + 1, y): 6, (x, y + 1): 5, (x + 1, y + 1): 5, (x, y + 2): 1, (x + 1, y + 2): 1}
    out["thornwood"] = dict(log=_bark(3, fis, _merge(thorn(4, 2), thorn(10, 7), thorn(5, 11))))
    # MOURNWOOD: deep two pixel furrows and hanging strands
    fis = [T(2, 0, "ddddddddddddddd"), T(8, 0, "dddddddddd"), T(13, 6, "dddddddd")]
    furrow = {}
    for tr in fis:
        for x, y in tr:
            furrow[((x + 1) % 16, y)] = 1
    strands = _merge(_put(T(5, 0, "dddddd"), 5), _put(T(11, 4, "dddddddd"), 5), {(5, 6): 6, (11, 12): 6})
    out["mournwood"] = dict(log=_bark(11, fis, _merge(furrow, strands), lit=3, shade=2))
    # BONEWOOD: stacked vertebrae, a groove after every segment, pores
    out["bonewood"] = dict(log=None)
    # GLASSWILLOW: translucent strands, a specular band, three bubbles
    spec = _merge(*[_put(T(7, y, "dd"), 6) for y in (0, 4, 9, 13)], *[_put(T(8, y, "d"), 5) for y in (1, 6, 10, 14)])
    bub = lambda x, y: {(x, y): 6, (x + 1, y): 5, (x, y + 1): 5, (x + 1, y + 1): 2}
    out["glasswillow"] = dict(log=_bark(7, [T(3, 0, "dddddd"), T(11, 5, "dddddddd")], _merge(spec, bub(4, 3), bub(12, 11), bub(2, 12)), lit=5, shade=2, dark=2, jh=.2, jv=1.0))
    # CINDERWOOD: charred lanes, irregular long cracks, two horizontal ember cracks (glow pixels e, f)
    fis = [T(1, 0, "dddddddlddd"), T(6, 6, "dddrddddd"), T(10, 0, "ddddr"), T(11, 6, "dddd"), T(14, 2, "dddddddddd"), T(4, 12, "ddd")]
    cross = [T(6, 5, "RRRRR"), T(3, 10, "RRRR"), T(11, 12, "RR")]
    out["cinderwood"] = dict(log=stamp(_bark(9, fis + cross, None, lit=3, shade=1), [(8, 5, "e"), (7, 5, "f"), (5, 10, "f"), (4, 10, "e")]))
    # FROSTPINE: ridged bark with rime on the lit side of the fissures and a frost streak
    fis = [T(2, 0, "ddddddd"), T(2, 9, "dddd"), T(7, 2, "ddddddd"), T(7, 11, "ddd"), T(12, 0, "dddd"), T(12, 6, "dddddddd")]
    out["frostpine"] = dict(log=_bark(4, fis, _put(T(14, 2, "ddddddd"), 6), lit=5))
    # DUNECYPRESS: a slow spiral, three long splits slanting one column in four rows
    fis = [T(1, 0, "dddrdddrdddrddd"), T(7, 2, "dddrdddrdddrd"), T(12, 0, "dddldddldddldd")]
    out["dunecypress"] = dict(log=_bark(2, fis, lit=4, shade=2, jh=.3))
    return out


def stripped():
    out = {}
    out["ghostwood"] = _strip(2, "3444 5655 4434 4565", [], _put(T(4, 0, "dddddrddddldddd"), 5))
    out["thornwood"] = _strip(4, "4545 6444 3434 5545", [T(3, 1, "dddddlddd")], _put(T(10, 0, "dddddrddddd"), 5))
    out["mournwood"] = _strip(6, "3434 4565 4443 3454", [T(6, 2, "dddd"), T(12, 8, "ddddd")], {})
    out["bonewood"] = None
    out["glasswillow"] = _strip(8, "4565 5444 3444 4565", [], _merge(_put(T(5, 1, "ddddddd"), 6), _put(T(11, 6, "dddddddd"), 6)))
    out["cinderwood"] = _strip(10, "4334 4545 4334 5444", [T(4, 3, "ddd"), T(11, 9, "dddd")], {})
    out["frostpine"] = _strip(12, "4455 6544 3344 5654", [], _put(T(9, 0, "dddddddddd"), 6))
    out["dunecypress"] = _strip(14, "3445 5654 4334 4556", [], _merge(_put(T(3, 0, "dddrdddldddrdd"), 5), _put(T(11, 2, "ddldddrdddd"), 5)))
    return out


def _bone(seed, grooves, deep, amp, base=3.2, jh=1.0, jv=.45, temp=1.5, extra=None, chevron=True):
    """Vertebra segments: a groove row after every segment, body tone climbing from the groove to the middle of the segment."""
    import numpy as np
    import tex_paint as P
    rng = np.random.default_rng(seed + 5)
    tgt = np.zeros((16, 16))
    fixed = {}
    for y in range(16):
        for x in range(16):
            yy = y - int(round(abs(x - 7.5) * .16)) if chevron else y  # chevron rings: the groove climbs toward the sides
            d = min(min((yy - g) % 16, (g - yy) % 16) for g in grooves)
            tgt[y, x] = base + amp * min(d, 3) / 3.0
            if d == 0:
                fixed[(x, y)] = deep if rng.random() < .75 else deep + 1
    if extra:
        fixed.update(extra)
    return B.grid_text(P.paint(7, jh, jv, seed, temp=temp, bias=P.target_bias(tgt, 1.0, 7), fixed=fixed))


def plank_faces():
    out = {}
    P_ = B.planks
    # GHOSTWOOD: vertical staves, a teal pith in one knot
    k = P_(1, "v", (4, 4, 4, 4), joints=[(5, 0), (11, 1), (3, 2), (9, 3)], extra={(5, 9): 1, (6, 9): 1, (5, 11): 1, (6, 11): 1, (5, 10): 2, (6, 10): 3})
    out["ghostwood"] = stamp(B.grid_text(k), [(5, 10, "c")])
    # THORNWOOD: boards of 4, 3, 2, 3 body rows with a broken thorn scar
    k = P_(2, "h", (5, 4, 4, 3), tops=(5, 4, 4, 3), joints=[(9, 0), (3, 1), (12, 2), (6, 3)], extra={(4, 5): 1, (5, 6): 1, (6, 6): 1, (7, 7): 1, (8, 7): 1})
    out["thornwood"] = B.grid_text(k)
    # MOURNWOOD: horizontal boards, two pale drip streaks that cross a gap
    drip = {(3, y): 5 for y in range(1, 7)}
    drip.update({(11, y): 5 for y in range(8, 14)})
    drip.update({(3, 7): 6, (11, 14): 6})
    k = P_(3, "h", (4, 4, 4, 4), tops=(5, 4, 4, 3), joints=[(10, 0), (4, 1), (13, 2), (7, 3)], extra=drip)
    out["mournwood"] = B.grid_text(k)
    # BONEWOOD: long shafts, a swollen knuckle at each joint
    k = P_(4, "h", (4, 4, 4, 4), tops=(5, 5, 4, 3), joints=[(6, 0), (13, 1), (4, 2), (10, 3)], weight=1.0)
    out["bonewood"] = B.grid_text(k)
    # GLASSWILLOW: 45 degree slats of seven pixels with a bright leading edge
    k = P_(5, "d", (8,), tops=(6, 5, 5, 4, 4, 4, 3), jh=.7, jv=.7)
    out["glasswillow"] = B.grid_text(k)
    # CINDERWOOD: four charred boards cracked in short strokes
    k = P_(6, "h", (5, 3, 4, 4), tops=(4, 3, 3, 3), joints=[(8, 0), (2, 1), (11, 2), (5, 3)], extra=_merge(_put(T(3, 1, "rdd"), 1), _put(T(12, 6, "rd"), 1), _put(T(8, 13, "rdd"), 1)))
    out["cinderwood"] = B.grid_text(k)
    # FROSTPINE: five clapboards, the lap edge catches the light
    k = P_(7, "h", (3, 3, 4, 3, 3), tops=(6, 4, 3), joints=[(7, 0), (13, 1), (3, 2), (10, 3), (5, 4)])
    out["frostpine"] = B.grid_text(k)
    # DUNECYPRESS: boards whose grain ripples in S curves
    k = P_(8, "h", (4, 4, 4, 4), tops=(5, 4, 4, 3), joints=[(11, 0), (5, 1), (14, 2), (8, 3)], wave=(1.2, 9))
    out["dunecypress"] = B.grid_text(k)
    return out


def _bone2(seed):
    """Stacked long bones: a shaft shaded like a cylinder (lit from the left) and a knobbed end, two lobes with a notch, once per tile."""
    import numpy as np
    import tex_paint as P
    shaft = [2.4, 2.9, 3.5, 4.0, 4.5, 5.0, 5.0, 4.6, 4.2, 4.0, 3.6, 3.2, 3.0, 2.8, 2.6, 2.4]
    tgt = np.zeros((16, 16))
    fixed = {}
    for y in range(16):
        ky = (y - 12) % 16  # 0..5 are the knob rows (12..15 and 0..1)
        for x in range(16):
            if ky < 6:
                d = min(((x - 4.0) ** 2 + (ky - 2.5) ** 2 * 1.5) ** .5, ((x - 11.5) ** 2 + (ky - 2.5) ** 2 * 1.5) ** .5)
                tgt[y, x] = 5.4 - d * .62
                if d > 4.6 and ky < 5 or (ky == 5):
                    fixed[(x, y)] = 1 if ky == 5 else 1
            else:
                tgt[y, x] = shaft[x]
    return B.grid_text(P.paint(7, .55, .8, seed, temp=1.1, bias=P.target_bias(tgt, 2.0, 7), fixed=fixed))


def paint_faces(SRC):
    for w, g in plank_faces().items():
        SRC[w]["planks"] = g
    ring = lambda y, gaps: {(x, y): 1 for x in range(16) if x not in gaps}
    shade = lambda y, gaps: {(x, y + 1): 3 for x in range(16) if x not in gaps}
    knob = lambda x, y: {(x, y): 5, (x + 1, y): 6, (x + 2, y): 5, (x - 1, y + 1): 4, (x, y + 1): 5, (x + 1, y + 1): 6, (x + 2, y + 1): 5, (x + 3, y + 1): 3,
                         (x - 1, y + 2): 3, (x, y + 2): 4, (x + 1, y + 2): 4, (x + 2, y + 2): 3, (x + 3, y + 2): 2, (x, y + 3): 2, (x + 1, y + 3): 2, (x + 2, y + 3): 2}
    SRC["bonewood"]["log"] = _bark(3, [T(2, 0, "ddddddlddd"), T(8, 5, "dddddddd"), T(13, 0, "dddddd"), T(13, 9, "ddd")], _merge(knob(5, 2), knob(10, 9)), shares=[.01, .08, .2, .3, .26, .12, .03], lit=5, shade=2, dark=1, jh=.5, jv=1.1, temp=1.7)
    SRC["bonewood"]["stripped"] = _strip(4, "4455 5444 3454 4554", [T(6, 2, "ddd")], {})
    for w, d in logs().items():
        if d.get("log"):
            SRC[w]["log"] = d["log"]
    for w, g in stripped().items():
        if g:
            SRC[w]["stripped"] = g


# ---------------------------------------------------------------------------------------------------------------- door item icons
# Vanilla's door icon is a 10 x 14 door at x 3..12, y 2..15 (left edge dark, bottom edge darkest, a frame, two panels).  One grid per wood,
# ramp digits as in the planks, capitals are icon accents (ICON_ACC).  Drawn by hand, no resize of the block face.
ICON_ACC = {
    "ghostwood": {"A": "#9ccdd0", "B": "#5f93a6", "Q": "#4e4c69", "R": "#8b88ac"},
    "thornwood": {"A": "#24100f", "B": "#4a2220", "C": "#e0c0a8"},
    "mournwood": {"A": "#9aa0e6", "B": "#343a7c", "C": "#b8beee"},
    "bonewood": {"A": "#8a5a38", "B": "#b8885a", "C": "#f4ecd2"},
    "glasswillow": {"A": "#e2faf6", "B": "#7fc0c4"},
    "cinderwood": {"A": "#1a0806", "B": "#c4501a", "C": "#ff9a3a"},
    "frostpine": {"A": "#a8dcf4", "B": "#5a8eb4", "C": "#e4f2fa"},
    "dunecypress": {"A": "#f2c24a", "B": "#9a6a30", "C": "#fde89a"},
}
ICON = {
    # staves, four panes of spirit glass over a rail, two violet iron straps
    "ghostwood": """
1555555551
14ABABAB41
14ABABAB41
1444444441
14ABABAB41
14ABABAB41
1455445541
1QQQQQQQQ1
1RRRRRRRR1
1445544541
1544455451
1445544541
1QQQQQQQQ1
0000000000""",
    # two lancet slits of smoked glass, a thorn at the handle, a Z brace below
    "thornwood": """
1555555551
1445445441
14A4454A41
14A4454A41
1B44454B41
1445445441
1455445451
1444445431
1445444C31
1445444331
1444544541
1445444431
1444544541
0000000000""",
    # a tall lancet window, a teardrop boss
    "mournwood": """
1555555551
1445AA5441
144ABBA441
144ABBA441
144ABBA441
144ABBA441
1445BB5441
1445445441
1455445451
1444CC4441
1445CC5441
1444C44441
1445444541
0000000000""",
    # bone slats with two leather lashings
    "bonewood": """
1666666661
1555555551
1BAAAAAAB1
1555555551
1555555551
1555555551
1BAAAAAAB1
1555555551
1555555551
1555555551
1555555551
1BAAAAAAB1
1555555551
0000000000""",
    # a leaded arch of glass over ripple panels
    "glasswillow": """
1666666661
1554AA4551
154AABA451
14AAABAA41
14ABAAAB41
14AAABAA41
1444444441
1455445541
1444544451
1455445541
1444544451
1455445541
1444544451
0000000000""",
    # burnt slats, a ragged burn-through with a dying ember
    "cinderwood": """
1444444441
1434344341
1443A43441
143AAA4341
1434B34341
1444444441
1434344341
1443443441
1434434341
1443443441
1434344341
1443443441
1434344341
0000000000""",
    # a four pane frosted window, icicle tips along the bottom
    "frostpine": """
1666666661
14AAB4AAB1
14ABB4ABB1
1444444441
14AAB4AAB1
14ABB4ABB1
1455445541
1544455451
1455445541
1544455451
1455445541
1C444C4C41
1C0C0C0C01
0000000000""",
    # a sun disc on a plain board door
    "dunecypress": """
1555555551
1445445441
1445AA5441
144AAAA441
144ACCA441
144AAAA441
1445AA5441
1445445441
1455445551
1445445441
1544455441
1445445441
1455445541
0000000000""",
}


def door_icon_grid(w):
    rows = ["".join(r.split()) for r in ICON[w].strip().splitlines()]
    assert len(rows) == 14 and all(len(r) == 10 for r in rows), (w, [len(r) for r in rows])
    return rows


def door_icon(w, SRC):
    import numpy as np
    from wood_art import hexrgb
    spec = SRC[w]
    ramp = [hexrgb(c) for c in spec["ramp_planks"]]
    acc = {k: hexrgb(v) for k, v in ICON_ACC[w].items()}
    img = np.zeros((16, 16, 4), np.uint8)
    for y, r in enumerate(door_icon_grid(w)):
        for x, c in enumerate(r):
            img[y + 2, x + 3, :3] = ramp[int(c)] if c.isdigit() else acc[c]
            img[y + 2, x + 3, 3] = 255
    return img
