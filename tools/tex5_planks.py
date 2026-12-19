"""Planks drawn the way vanilla draws them (round five, 19/12/2026).

Read off vanilla's `dark_oak_planks` (seven tones, four boards of four rows): row 0 of a board is its lit top edge (mostly the lightest tone),
rows 1 and 2 are the body (three adjacent tones in runs of one to five pixels), row 3 is the dark gap (the three darkest tones), and the only
vertical structure is a short darker mark inside the body where a board ends.  Earlier rounds painted a flat body with noise; this module paints
each ROW with its own distribution and puts one end mark per board.

    tone index  0 darkest .. 6 lightest;  ramp(body) gives vanilla's ratios 0.52 0.60 0.72 0.79 0.93 1.00 1.07 with a cool shadow and a warm light
    row kinds   top (lit edge) / body / gap, sampled as a one-dimensional chain that prefers the same or the next tone (runs, no speckle)
    layouts     h  four boards of four rows           v  the same turned on its side (staves)       lap  boards of five rows (three and a bit)
                parquet  four 8 x 8 squares of two boards, alternately across and along

    python tools/tex5_planks.py [--out DIR] [name ...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
FACT = (0.52, 0.60, 0.72, 0.79, 0.93, 1.0, 1.07)


def ramp(body, cool=1.0, warm=1.0, k=1.0):
    out = []
    for f in (1 + (x - 1) * k for x in FACT):
        r, g, b = (body[0] * f, body[1] * f, body[2] * f)
        if f < 0.8:
            k = (0.8 - f) / 0.3
            r, b = r * (1 - 0.05 * k * cool), b * (1 + 0.14 * k * cool)
        elif f > 1.0:
            r, b = r * (1 + 0.03 * warm), b * (1 - 0.06 * warm)
        out.append(tuple(int(max(0, min(255, round(v)))) for v in (r, g, b)))
    return out


# tone weights per row kind (vanilla dark oak, counted): index 0..6
ROW = {
    "top": [0, 0, 0.06, 0.06, 0.14, 0.2, 0.54],
    "body": [0, 0, 0.06, 0.28, 0.32, 0.34, 0],
    "gap": [0.34, 0.36, 0.30, 0, 0, 0, 0],
}


def chain(rng, w, n, stay):
    """One row of tones: a first-order chain; `stay` is the chance to repeat the last tone (run length ~ 1 / (1 - stay))."""
    p = np.asarray(w, float)
    p = p / p.sum()
    out = [int(rng.choice(7, p=p))]
    while len(out) < n:
        if rng.random() < stay:
            out.append(out[-1])
            continue
        q = p.copy()
        # neighbours of the last tone are favoured, a jump of more than two is rare
        for t in range(7):
            q[t] *= 1.0 if abs(t - out[-1]) <= 2 else 0.25
        q[out[-1]] *= 0.3
        q = q / q.sum()
        out.append(int(rng.choice(7, p=q)))
    return out


def board(rng, height, width=16, stay=0.45, seams=1):
    """height rows x width columns of tone indices: one lit row, height-2 body rows, one gap row, and `seams` end marks."""
    rows = [chain(rng, ROW["top"], width, stay)]
    for _ in range(height - 2):
        rows.append(chain(rng, ROW["body"], width, stay))
    rows.append(chain(rng, ROW["gap"], width, stay - 0.1))
    a = np.array(rows)
    for _ in range(seams):
        x = int(rng.integers(1, width - 1))
        a[0, x] = min(a[0, x], 2)  # the lit edge breaks where the board ends
        for y in range(1, height - 1):
            a[y, x] = 2 if y == 1 else 3  # a dark mark of two or three pixels inside the body
        if height >= 4 and rng.random() < 0.6:
            a[height - 1, x] = 0
    return a


def layout(kind, rng, stay=0.36):
    if kind == "h":
        return np.vstack([board(rng, 4, stay=stay) for _ in range(4)])
    if kind == "v":
        return np.hstack([board(rng, 4, stay=stay).T for _ in range(4)])
    if kind == "lap":
        return np.vstack([board(rng, 5, stay=stay), board(rng, 5, stay=stay), board(rng, 6, stay=stay)])
    if kind == "parquet":
        t = np.zeros((16, 16), int)
        for qy in range(2):
            for qx in range(2):
                if (qx + qy) % 2 == 0:
                    q = np.vstack([board(rng, 4, 8, stay, 1), board(rng, 4, 8, stay, 1)])
                else:
                    q = np.hstack([board(rng, 4, 8, stay, 1).T, board(rng, 4, 8, stay, 1).T])
                t[qy * 8:qy * 8 + 8, qx * 8:qx * 8 + 8] = q
        return t
    if kind == "diag":  # the "h" pattern turned 45 degrees: (x + y) picks the board row, (x - y) the place along it
        h = np.vstack([board(rng, 4, stay=stay, seams=2) for _ in range(4)])
        yy, xx = np.mgrid[0:16, 0:16]
        return h[(xx + yy) % 16, (xx - yy) % 16]
    raise ValueError(kind)


def render(tones, rp):
    out = np.zeros((16, 16, 4), np.uint8)
    for t in range(7):
        out[tones == t] = rp[t] + (255,)
    return out


# name -> (layout, body colour (the tone vanilla calls A), seed, cool, warm)
SPEC = {
    "bjorn_hall_wood": ("h", (112, 72, 38), 11, 1.0, 1.0),
    "dawn_hall_wood": ("v", (170, 104, 56), 12, 0.7, 1.4),
    "frost_hall_wood": ("lap", (112, 88, 68), 13, 1.6, 0.5),
    "vesper_hall_wood": ("parquet", (118, 38, 48), 14, 1.0, 0.8),
    "ghostwood_planks": ("v", (150, 146, 166), 21, 1.3, 0.8),
    "mournwood_planks": ("h", (96, 78, 122), 22, 1.4, 0.6),
    "rimewood_planks": ("h", (126, 146, 166), 23, 1.0, 0.5),
    "bonewood_planks": ("h", (214, 198, 162), 24, 0.8, 1.2),
    "cinderwood_planks": ("h", (76, 66, 62), 26, 0.8, 1.0),
}
FLAT = {"bonewood_planks": 0.72}  # pale woods: vanilla birch spans less luminance than oak
# a few hand-placed accents, (x, y, colour): the ghostlight knot, the rime on a lit edge, the embers of the cinder boards
ACCENT = {
    "ghostwood_planks": [(10, 6, (90, 214, 200)), (10, 7, (60, 160, 160))],
    "rimewood_planks": [(3, 4, (204, 222, 238)), (12, 8, (190, 212, 230))],
    "cinderwood_planks": [(4, 3, (150, 62, 28)), (12, 7, (150, 62, 28)), (11, 11, (126, 48, 24))],
}


def build(name, seed=None):
    kind, body, sd, cool, warm = SPEC[name]
    rng = np.random.default_rng(sd if seed is None else seed)
    img = render(layout(kind, rng), ramp(body, cool, warm, FLAT.get(name, 1.0)))
    for x, y, c in ACCENT.get(name, []):
        img[y, x] = c + (255,)
    return img


def main():
    a = sys.argv[1:]
    out = BLOCK
    if "--out" in a:
        i = a.index("--out")
        out = Path(a[i + 1])
        del a[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    for n in a or list(SPEC) + [w + "_trapdoor" for w in WOODS_TD] + [f"{w}_door_{f}" for w in WOODS_TD for f in ("top", "bottom")]:
        if n.endswith("_trapdoor"):  # the windows are read from the texture that is there (alpha 0), so the run is repeatable
            src = np.asarray(Image.open(BLOCK / f"{n}.png").convert("RGBA"))
            Image.fromarray(trapdoor(n[:-9], src[..., 3] == 0)).save(out / f"{n}.png")
        elif "_door_" in n:
            w, _, f = n.partition("_door_")
            Image.fromarray(door(w, "door_" + f)).save(out / f"{n}.png")
        else:
            Image.fromarray(build(n)).save(out / f"{n}.png")
        print("wrote", n)



# ----------------------------------------------------------------------------------------------------------------------------- trapdoors
WOODS_TD = ["bonewood", "cinderwood", "dunecypress", "frostpine", "ghostwood", "glasswillow", "mournwood", "thornwood"]
TD_BODY = {"cinderwood": (96, 84, 78), "mournwood": (112, 92, 140), "dunecypress": (200, 168, 134), "frostpine": (86, 124, 150), "glasswillow": (146, 196, 198), "thornwood": (138, 64, 58)}


def trapdoor(wood, holes):
    """Vanilla's trapdoor: a two pixel frame (dark outer pixel, body inner pixel), planks inside, and every window edged with a shadow above and
    to the left of it and a lit lip below and to the right.  `holes` is the wood's own window shape (bool 16 x 16), kept as it was drawn."""
    key = wood + "_planks"
    body = TD_BODY[wood] if wood in TD_BODY else SPEC[key][1]
    cool, warm = (SPEC[key][3], SPEC[key][4]) if key in SPEC else (1.0, 1.0)
    rp = ramp(body, cool, warm, FLAT.get(key, 1.0))
    rng = np.random.default_rng(abs(hash(wood)) % 1000 + 700 if False else sum(map(ord, wood)))
    t = layout("h", rng, stay=0.36)
    yy, xx = np.mgrid[0:16, 0:16]
    edge = np.minimum(np.minimum(xx, 15 - xx), np.minimum(yy, 15 - yy))
    out = render(t, rp)
    for y in range(16):
        for x in range(16):
            if edge[y, x] == 0:
                out[y, x, :3] = rp[1 if (x + y) % 3 else 0]
            elif edge[y, x] == 1:
                out[y, x, :3] = rp[4 if (x * 3 + y * 5) % 4 else 5]
    for y in range(16):
        for x in range(16):
            if holes[y, x]:
                out[y, x] = (0, 0, 0, 0)
    h = holes

    def hole(x, y):
        return 0 <= x < 16 and 0 <= y < 16 and h[y, x]

    for y in range(16):
        for x in range(16):
            if h[y, x]:
                continue
            if hole(x, y + 1) or hole(x + 1, y):  # a window below or right of this pixel: this pixel is its upper / left wall, in shadow
                out[y, x, :3] = rp[1] if hole(x, y + 1) else rp[2]
            elif hole(x, y - 1) or hole(x - 1, y):  # a window above or left: the lit lip
                out[y, x, :3] = rp[6] if hole(x, y - 1) else rp[5]
    return out



# ----------------------------------------------------------------------------------------------------------------------------- doors
def door(wood, face):
    """Keeps the door's own emblem, window and ironwork (every pixel that is not the flat body colour, read from tools/tex5_src/) and replaces the flat
    body with vanilla's technique: staves of the wood's ramp, a dark outer pixel on both sides, a lit inner pixel, and a rail across the top (door_top) or
    the foot (door_bottom)."""
    src = np.asarray(Image.open(ROOT / "tools/tex5_src" / f"{wood}_{face}.png").convert("RGBA")).copy()
    key = wood + "_planks"
    body = TD_BODY[wood] if wood in TD_BODY else SPEC[key][1]
    cool, warm = (SPEC[key][3], SPEC[key][4]) if key in SPEC else (1.0, 1.0)
    rp = ramp(body, cool, warm, {"glasswillow": 0.6, "frostpine": 0.7}.get(wood, FLAT.get(key, 1.0)))
    op = src[..., 3] > 0
    cols, cnt = np.unique(src[op][:, :3], axis=0, return_counts=True)
    mode = cols[int(cnt.argmax())].astype(int)
    near = np.abs(src[..., :3].astype(int) - mode).sum(axis=2) <= 36
    rng = np.random.default_rng(sum(map(ord, wood + face)))
    t = layout("v", rng, stay=0.36)
    out = render(t, rp)
    yy, xx = np.mgrid[0:16, 0:16]
    for y in range(16):
        for x in range(16):
            if x == 0 or x == 15:
                out[y, x, :3] = rp[1 if (y % 3) else 0]
            elif x == 1 or x == 14:
                out[y, x, :3] = rp[5 if (y * 7 + x) % 4 else 4]
            rail = (y == 0 and face == "door_top") or (y == 15 and face == "door_bottom")
            if rail:
                out[y, x, :3] = rp[1 if x % 3 else 2]
            elif (y == 1 and face == "door_top") or (y == 14 and face == "door_bottom"):
                out[y, x, :3] = rp[5 if (x * 5 + y) % 4 else 4]
    res = src.copy()
    res[near & op] = out[near & op]
    return res


if __name__ == "__main__":
    main()
