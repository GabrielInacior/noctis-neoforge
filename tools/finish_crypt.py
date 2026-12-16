"""Crypt furniture and hall textiles of the final block pass (the illustrative crypt props -- skull, wheel, ritual, urn, shelf, organ -- are kept).

crypt_gold / crypt_slab / crypt_velvet / crypt_column_break were blotchy; the hall bindings were plaid, the canvases barred lattices, the parchments
a grid of identical dash stamps and the rugs four 8 px medallions per tile. Each is a calm field with ONE structure at readable size.
"""
import numpy as np

from finish_cloth import carpet, cloth, field
from finish_lib import S, colour, despeckle, hexrgb, levels, mix, ramp, rng_for, to_u8
from finish_terrain import P

SPECS = {}


def gold(name):
    """Gilded plate: four bevelled 8 px sheets with a soft diagonal sheen, a dark joint between them."""
    rng = rng_for(name)
    pal = P("#e4b040", 0.1, (-2, -1, 0, 1, 2))
    u = mix(rng, [(0.3, 0, 0), (0.7, 1.6, 1.6)])
    img = colour(levels(u, (0.1, 0.25, 0.4, 0.25)) + 1, pal)
    for cy in (0, 8):
        for cx in (0, 8):
            img[cy, cx:cx + 8] = pal[4]
            img[cy:cy + 8, cx] = pal[4]
            img[cy + 7, cx:cx + 8] = pal[1]
            img[cy:cy + 8, cx + 7] = pal[1]
            img[cy + 7, cx + 7] = pal[0]
    for i in range(3):  # one bright diagonal glint per sheet
        for cy, cx in ((0, 8),):
            img[cy + 2 + i, cx + 2 + i] = pal[4] * 0.6 + 255 * 0.4
    return to_u8(img)


def slab(name):
    """Chiselled slab: one big stone sheet with a bevel, a hairline crack and two chips, not a mottled field."""
    rng = rng_for(name)
    pal = P("#625c68", 0.09, (-2, -1, 0, 1, 2))
    u = mix(rng, [(0.5, 0, 0), (0.5, 1.1, 1.1)])
    img = colour(despeckle(levels(u, (0.2, 0.4, 0.3, 0.1)) , 1, 0.5), pal)
    img[0, :] = pal[3]
    img[:, 0] = pal[3]
    img[S - 1, :] = pal[0]
    img[:, S - 1] = pal[0]
    for i, (x, y) in enumerate(((5, 3), (6, 4), (6, 5), (7, 6), (7, 7), (8, 8), (9, 9), (9, 10), (10, 11))):
        img[y, x] = pal[0]
    for (x, y) in ((11, 3), (12, 3), (3, 12)):
        img[y, x] = pal[3]
    return to_u8(img)


def velvet(name):
    """Velvet: smooth deep field, vertical drape folds 4 px apart (lit edge, dark gutter), gold braid on the top and bottom rows."""
    rng = rng_for(name)
    pal = P("#5a1a24", 0.07, (-2, -1, 0, 1, 2))
    u = mix(rng, [(0.3, 0, 0), (0.7, 0.8, 6.0)])
    img = colour(levels(u, (0.25, 0.5, 0.25)) + 1, pal)
    for x in range(S):
        ph = (x + 1) % 6
        img[:, x] = np.where(np.arange(S)[:, None] >= 0, [pal[3], pal[2], pal[2], pal[1], pal[0], pal[1]][ph], 0)[0] if False else img[:, x]
        t = [3, 2, 2, 1, 0, 1][ph]
        img[2:S - 2, x] = pal[t] * 0.85 + img[2:S - 2, x] * 0.15
    g = hexrgb("#c69a3c")
    for y, c in ((0, ramp(g, [-1], 0.1)[0]), (1, g), (S - 2, g), (S - 1, ramp(g, [-1], 0.1)[0])):
        img[y] = c
    return to_u8(img)


def broken_column(name):
    """Column with a clean fracture: a lit upper drum and a lower one offset by 2 px, a jagged crack row between, flutes 3 px wide."""
    rng = rng_for(name)
    pal = P("#8c867c", 0.08, (-2, -1, 0, 1, 2))
    img = np.zeros((S, S, 3))
    for x in range(S):
        t = [3, 2, 2, 1, 1, 0][x % 6]
        img[:, x] = pal[t]
    crack = [7, 7, 8, 8, 7, 9, 9, 8, 8, 7, 7, 8, 9, 9, 8, 7]
    for x in range(S):
        c = crack[x]
        img[c, x] = pal[0] * 0.7
        img[c + 1, x] = pal[0]
        if x % 3 == 0:
            img[c + 2, x] = pal[1]
        img[min(c + 3, S - 1):, x] = img[min(c + 3, S - 1):, x] * 0.8
    return to_u8(img)


def leather(name, base, band, stitch):
    """Book binding: smooth leather with two raised bands (lit edge, dark foot) 5 px from each end and a stitched border."""
    rng = rng_for(name)
    img, pal = field(rng, base, 0.07, (0.3, 0.45, 0.25), 0.9)
    bd = hexrgb(band)
    st = hexrgb(stitch)
    for y0 in (3, 11):
        img[y0] = ramp(bd, [1], 0.1)[0]
        img[y0 + 1] = bd
        img[y0 + 2] = ramp(bd, [-2], 0.1)[0]
    for i in range(0, S, 2):
        img[0, i] = st
        img[S - 1, i + 1 if i + 1 < S else i] = st
    return to_u8(img)


def parchment(name, base, ink):
    """Parchment: warm field, a dark left margin rule and three ruled lines of 'text' whose words are 3 to 6 px long at irregular gaps."""
    rng = rng_for(name)
    img, pal = field(rng, base, 0.045, (0.3, 0.45, 0.25), 1.4)
    ik = hexrgb(ink)
    soft = ramp(ik, [1], 0.3)[0] * 0.55 + pal[1] * 0.45
    img[:, 1] = soft
    img[:, 14] = pal[0]
    for y in (3, 7, 11):
        x = 3
        while x < 13:
            w = int(rng.integers(2, 5))
            for i in range(w):
                if x + i < 13:
                    img[y, x + i] = ik * 0.8 + pal[0] * 0.2
            x += w + 1
    return to_u8(img)


def reg(name, fn):
    SPECS[name] = fn


reg("crypt_gold", lambda: gold("crypt_gold"))
reg("crypt_slab", lambda: slab("crypt_slab"))
reg("crypt_velvet", lambda: velvet("crypt_velvet"))
reg("crypt_column_break", lambda: broken_column("crypt_column_break"))

HALL = {  # faction: (binding leather, band, stitch, canvas base, canvas thread, parchment, ink, rug base, rug thread)
    "dawn": ("#6a4a2c", "#b08040", "#d9bc84", "#c8a468", "#946124", "#ccb081", "#6c452b", "#a47a3c", "#e6cd91"),
    "vesper": ("#5a2430", "#a8683a", "#be854b", "#a8423a", "#e1a657", "#c0a080", "#4c1d28", "#7a2a30", "#cd954f"),
    "frost": ("#4e4846", "#8a7a68", "#cab99f", "#93a29e", "#3a647b", "#c3ac82", "#5a4133", "#667a82", "#d8caaf"),
    "bjorn": ("#41362e", "#9a7a44", "#ae8d55", "#7e827e", "#224e8d", "#bda97f", "#3f2c1e", "#3a4c64", "#be9b5d"),
}
for _f, (_b, _bd, _st, _cb, _ct, _pb, _pi, _rb, _rt) in HALL.items():
    reg(f"{_f}_hall_binding", (lambda n=f"{_f}_hall_binding", b=_b, bd=_bd, st=_st: leather(n, b, bd, st)))
    reg(f"{_f}_hall_canvas", (lambda n=f"{_f}_hall_canvas", b=_cb, t=_ct: cloth(n, b, t, "vbands", 0.05)))
    reg(f"{_f}_hall_parchment", (lambda n=f"{_f}_hall_parchment", b=_pb, i=_pi: parchment(n, b, i)))
    reg(f"{_f}_hall_rug", (lambda n=f"{_f}_hall_rug", b=_rb, t=_rt: carpet(n, b, t, "lozenge")))
