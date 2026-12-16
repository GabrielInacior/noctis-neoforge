"""Item icons, pass 6 (epic 3, 17/12/2026). Runs after icons_pass5 in generate.py.

    python tools/icons_pass6.py [family ...] [--out DIR] [--list]

Families: runes (tools/runes6.py), templates, seeds, gems (brews moved to icons_pass7.py), and the families
added further down. Each family keeps the vanilla footprint of the item it stands in for and has its own silhouette per member. Deterministic.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runes6  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
FAMILIES = {}


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def nb4(c):
    x, y = c
    return ((x, y - 1), (x - 1, y), (x, y + 1), (x + 1, y))


def shade(col, f):
    c = hexrgb(col) if isinstance(col, str) else np.array(col, float)
    if f < 1:
        c = c * f + np.array([-2.0, 0.0, 6.0]) * (1 - f) * 2
    else:
        c = c * (1 + (f - 1) * 0.55) + (255 - c) * (f - 1) * 0.32
    return tuple(int(v) for v in np.clip(c, 0, 255))


# ------------------------------------------------------------------------------------------------------------------ templates
# Vanilla smithing templates are a tall plaque (11 x 14) of one dark field with a pale bevelled frame and one emblem. Ours differ by
# silhouette (swallow-tail banner, shield, octagon, arch), frame metal and emblem: pact X (iron), ascendant flame (copper), exalted star
# (amethyst), eternal ring (gold).
def mask_rows(rows):
    return {(x, y) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch != "."}


TPL_MASKS = {
    "pact": mask_rows([
        "................", "................", "...###########..", "...###########..", "...###########..", "...###########..", "...###########..",
        "...###########..", "...###########..", "...###########..", "...###########..", "...####...####..", "...###.....###..", "...##.......##..",
        "...#.........#..", "................"]),
    "ascendant": mask_rows([
        "................", "...###########..", "...###########..", "...###########..", "...###########..", "...###########..", "...###########..",
        "...###########..", "...###########..", "....#########...", ".....#######....", "......#####.....", ".......###......", "................",
        "................", "................"]),
    "exalted": mask_rows([
        ".......##.......", "......####......", ".....######.....", "....########....", "...##########...", "..############..", "..############..",
        "..############..", "..############..", "...##########...", "....########....", ".....######.....", "......####......", ".......##.......",
        "................", "................"]),
    "eternal": mask_rows([
        "................", "......#####.....", "....#########...", "...###########..", "..#############.", "..#############.", "..#############.",
        "..#############.", "..#############.", "..#############.", "..#############.", "..#############.", "..#############.", "..#############.",
        "................", "................"]),
}
# emblem maps, centred on the field; 'a' main, 'b' lit, 'c' shade
TPL_EMBLEM = {
    "pact": (["a...a", ".a.a.", "..b..", ".a.a.", "a...a"], "#e0303a"),
    "ascendant": (["..b..", ".bab.", "babab", ".aaa.", "..c.."], "#ff9a24"),
    "exalted": (["..b..", ".bab.", "babab", ".aca.", "..c.."], "#b070ff"),
    "eternal": ([".bbb.", "b...c", "b...c", "b...c", ".ccc."], "#ffd84a"),
}
TPL_STYLE = {  # frame metal, field, emblem y centre
    "pact": ("#9aa2b0", "#2a1a22", 6),
    "ascendant": ("#e8862a", "#2e2018", 6),
    "exalted": ("#8a5ae0", "#20183a", 7),
    "eternal": ("#e8b83c", "#1c1c28", 8),
}


def template(kind):
    m = TPL_MASKS[kind]
    frame, field, ey = TPL_STYLE[kind]
    art, ecol = TPL_EMBLEM[kind]
    ring0 = {c for c in m if any(n not in m for n in nb4(c))}
    rest = m - ring0
    ring1 = {c for c in rest if any(n not in rest for n in nb4(c))}
    rest2 = rest - ring1
    ring2 = {c for c in rest2 if any(n not in rest2 for n in nb4(c))}
    out = np.zeros((16, 16, 4), np.uint8)
    xs = [x for x, _ in m]
    cx = (min(xs) + max(xs)) / 2
    for (x, y) in m:
        if (x, y) in ring0:
            col = shade(frame, 0.32)
        elif (x, y) in ring1:
            lit = (x - cx) + (y - 7.5) * 0.8
            col = shade(frame, 1.35 if lit < -3 else (1.0 if lit < 3 else 0.7))
        elif (x, y) in ring2:
            col = shade(field, 0.55)
        else:
            col = shade(field, 1.25 if (x + y) < 12 else 1.0)
        out[y, x] = (*col, 255)
    cxm = int(round(cx))
    for r, row in enumerate(art):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            x, y = cxm - 2 + c, ey - 2 + r
            if (x, y) in rest2:
                out[y, x] = (*shade(ecol, {"a": 1.0, "b": 1.35, "c": 0.65}[ch]), 255)
    return out


def fam_templates(out):
    for k in TPL_MASKS:
        Image.fromarray(template(k)).save(out / f"{k}_upgrade_template.png")
    return 4


def fam_runes(out):
    runes6.write(runes6.KINDS, out)
    return 132


FAMILIES.update(templates=fam_templates, runes=fam_runes)  # brews: see icons_pass7.py (vessels)


# ------------------------------------------------------------------------------------------------------------------ seeds
# Vanilla seeds are a handful of 2 to 4 pixel grains, no outline, three tones (lit upper left, base, shade lower right). The five herb
# seed packets were one plus shaped blob in five colours. Now each species has its own grain shape, size, count and scatter:
# bloodrose a thorn sliver, mandrake a curled bean, moonpetal a round bead heap, nightshade a plump berry pip, wolfsbane a hooked spindle.
GRAINS = {
    "bloodrose": (["lm.", ".md", "..d"], [(1, 1, 0), (8, 2, 1), (4, 6, 1), (10, 8, 0), (2, 11, 0), (7, 11, 1)], ("#ff6a6a", "#a02030", "#4a0c18")),
    "mandrake": (["lmmm", "mdmd", ".dd."], [(2, 2, 0), (9, 4, 1), (3, 8, 0), (9, 10, 0)], ("#d8a060", "#8a5a2c", "#3e2410")),
    "moonpetal": (["lm", "md"], [(7, 2, 0), (3, 4, 0), (11, 4, 0), (6, 7, 0), (9, 9, 0), (2, 10, 0), (12, 11, 0), (6, 12, 0)],
                  ("#e8f4ff", "#9ab0c8", "#52647c")),
    "nightshade": ([".lm", "mmd", ".dd"], [(2, 3, 0), (9, 2, 0), (5, 8, 0), (11, 8, 0), (3, 12, 0)], ("#9a6ae0", "#4a2a7a", "#1c0e34")),
    "wolfsbane": (["l.", "m.", "md", ".d"], [(2, 1, 0), (6, 3, 1), (10, 1, 0), (3, 8, 1), (8, 8, 0), (12, 6, 1), (6, 12, 0)], ("#b88ad8", "#6a3a8a", "#2a1238")),
}


def seeds(name):
    shape, spots, (lit, base, dark) = GRAINS[name]
    out = np.zeros((16, 16, 4), np.uint8)
    tone = {"l": shade(lit, 1.0), "m": shade(base, 1.0), "d": shade(dark, 1.0)}
    for x0, y0, flip in spots:
        h = len(shape)
        for r, row in enumerate(shape):
            for c, ch in enumerate(row):
                if ch == ".":
                    continue
                x = x0 + (len(row) - 1 - c if flip else c)
                y = y0 + r
                if 0 <= x < 16 and 0 <= y < 16:
                    out[y, x] = (*tone[ch], 255)
    return out


def fam_seeds(out):
    for k in GRAINS:
        Image.fromarray(seeds(k)).save(out / f"{k}_seeds.png")
    return len(GRAINS)


FAMILIES["seeds"] = fam_seeds


# ------------------------------------------------------------------------------------------------------------------ gems
# Cut stones in the vanilla way: a dark outline, a lit table in the middle, one tone per facet by how much it faces the upper left,
# a white glint on the top facet. Spiritstone is a tall hexagonal point, sunstone a wide flat hexagon with a rayed table.
def facet_gem(verts, base, glow=None, table=0.46, glints=((0, -1),)):
    f = poly_fn(verts)
    cs = {(x, y) for y in range(16) for x in range(16) if f(x + 0.5, y + 0.5)}
    cx = sum(v[0] for v in verts) / len(verts)
    cy = sum(v[1] for v in verts) / len(verts)
    inner = poly_fn([(cx + (vx - cx) * table, cy + (vy - cy) * table) for vx, vy in verts])
    edge = {c for c in cs if any(n not in cs for n in nb4(c))}
    out = np.zeros((16, 16, 4), np.uint8)
    n = len(verts)
    light = np.array([-0.62, -0.78])
    for (x, y) in cs:
        px, py = x + 0.5, y + 0.5
        if (x, y) in edge:
            col = shade(base, 0.3)
        elif inner(px, py):
            col = shade(base, 1.42)
        else:
            ang = np.arctan2(py - cy, px - cx)
            k = int(((ang + np.pi) / (2 * np.pi)) * n)
            a0 = (k + 0.5) / n * 2 * np.pi - np.pi
            nrm = np.array([np.cos(a0), np.sin(a0)])
            d = float(nrm @ light)
            col = shade(base, 1.22 if d > 0.5 else (1.0 if d > 0.0 else (0.78 if d > -0.5 else 0.58)))
        out[y, x] = (*col, 255)
    gx, gy = int(round(cx)) - 2, int(round(cy)) - 2
    for dx, dy in glints:
        x, y = gx + dx, gy + dy
        if (x, y) in cs and (x, y) not in edge:
            out[y, x] = (255, 255, 255, 255)
    return out


def poly_fn(pts):
    def f(x, y):
        inside = False
        j = len(pts) - 1
        for i in range(len(pts)):
            xi, yi = pts[i]
            xj, yj = pts[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
                inside = not inside
            j = i
        return inside
    return f


GEMS = {
    "spiritstone": ([(4, 2), (12, 2), (13.5, 6.5), (8, 14.5), (2.5, 6.5)], "#b8c8ee"),
    "sunstone": ([(4, 3), (11, 3), (14.5, 8), (11, 13), (4, 13), (1.5, 8)], "#f2b52a"),
}


def fam_gems(out):
    for k, (verts, col) in GEMS.items():
        Image.fromarray(facet_gem(verts, col)).save(out / f"{k}.png")
    return len(GEMS)


FAMILIES["gems"] = fam_gems


def main(argv):
    if "--list" in argv:
        print("\n".join(FAMILIES))
        return
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else ITEM
    out.mkdir(parents=True, exist_ok=True)
    names = [a for a in argv if a in FAMILIES] or list(FAMILIES)
    total = 0
    for n in names:
        total += FAMILIES[n](out)
    print(f"icons_pass6: {total} icons written ({', '.join(names)})")


if __name__ == "__main__":
    main(sys.argv[1:])
