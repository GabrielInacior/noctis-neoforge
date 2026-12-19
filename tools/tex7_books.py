"""Books and tomes, round seven (19/12/2026): the grimorio, the sigil tome and the three codices in vanilla's book composition.

The old tomes were upright covers of 170 to 230 pixels, nearly twice vanilla's book (about 120 on a 16 by 16 tile), so beside a vanilla book in the inventory
they looked oversized.  Vanilla's book lies flat as a rotated slab: a lit cover face (a parallelogram), the page edge on the lower left and the shaded cover
thickness on the lower right, a dark outline of the leather's own shade.  The cover here is the same construction (corner points measured from vanilla, the
rest drawn), with a bevel on the cover, a clasp or trim in its own metal and a small emblem in the cover's centre, plus one or two pixels that leave the
silhouette (a crystal, a chain, rays) so that no two tomes share an outline.  Nothing is copied from a vanilla sprite.

    python tools/tex7_books.py [--out DIR] [names ...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D

ROOT = Path(__file__).resolve().parents[1]
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"
L_, T_, R_, B_ = (0.0, 5.2), (9.2, 0.6), (15.8, 5.4), (6.6, 10.0)  # the cover parallelogram
THICK = 4.8


def inside(px, py):
    """Barycentric test in the parallelogram L T R B (L to T and L to B span it)."""
    ax, ay = T_[0] - L_[0], T_[1] - L_[1]
    bx, by = B_[0] - L_[0], B_[1] - L_[1]
    dx, dy = px - L_[0], py - L_[1]
    det = ax * by - ay * bx
    u = (dx * by - dy * bx) / det
    v = (ax * dy - ay * dx) / det
    return (0 <= u <= 1 and 0 <= v <= 1), u, v


EMBLEMS = {  # round eight: seven by five, bold, so that the emblem still reads at 1:1
    "sun": ["..b.b..", ".baaab.", "baabaab", ".baaab.", "..b.b.."],
    "snow": ["b..a..b", ".b.a.b.", "aaabaaa", ".b.a.b.", "b..a..b"],
    "drop": ["...a...", "..aba..", ".aabaa.", ".aaaaa.", "..aaa.."],
    "moon": ["..aaa..", ".aa..b.", "aa.bbb.", ".aa..b.", "..aaa.."],
    "ring": ["..aaa..", ".a.b.a.", "abbbbba", ".a.b.a.", "..aaa.."],
}


def book(cover, page, trim, emblem, ecol, extra=(), spine_trim=True, wear=()):
    """cover: ramp of five tones; page: (light, shade); trim: (light, dark); emblem: key; ecol: (main, light); extra: [(x, y, colour)] outside or on the cover."""
    c = {}
    cells = {}
    for y in range(16):
        for x in range(16):
            ok, u, v = inside(x + .5, y + .5)
            if ok:
                cells[(x, y)] = ("cover", u, v)
                continue
            for d in (1, 2, 3):
                ok, u, v = inside(x + .5, y + .5 - d * THICK / 3)
                if ok:
                    cells[(x, y)] = ("pages" if d == 1 else "side", u, v)
                    break
    shape = set(cells)
    edge = D.outline_of(shape)
    for (x, y), (face, u, v) in cells.items():
        if (x, y) in edge:
            c[(x, y)] = D.shade(cover[1], .85)
            continue
        if face == "cover":
            t = u * .55 + v * .45  # 0 at the left and top, 1 at the right and bottom
            k = 2 if t < .25 else 1 if t < .62 else 0
            col = cover[k]
            if (x + y) % 7 == 0 and k == 1:  # leather grain: a darker flecked pixel every few cells
                col = D.shade(col, .9)
            c[(x, y)] = col
        elif face == "pages":
            c[(x, y)] = page[0] if (y + x // 2) % 3 else D.shade(page[0], .92)
        else:
            c[(x, y)] = D.shade(cover[1], 1.0 if (x + y) % 3 else .9)  # the shaded leather thickness
    # bevel: a lit row along the upper left edges of the cover, a shaded row along the lower right
    for (x, y), (face, u, v) in cells.items():
        if face != "cover" or (x, y) in edge:
            continue
        if (x - 1, y) in edge or (x, y - 1) in edge or (x - 1, y - 1) in edge:
            c[(x, y)] = cover[3]
        elif (x + 1, y) not in cells or (x, y + 1) not in cells or cells.get((x, y + 1), ("",))[0] != "cover":
            c[(x, y)] = D.shade(cover[0], .9)
    # trim: a thin line of metal on the spine side (the boundary between cover and the pages) and on the top corners
    if spine_trim:
        for (x, y), (face, u, v) in cells.items():
            if face == "cover" and (x, y + 1) in cells and cells[(x, y + 1)][0] != "cover" and (x, y) not in edge:
                c[(x, y)] = trim[1] if (x + y) % 4 else trim[0]  # the cover's lower edge: a seam of the trim metal, dark with a bright stud every fourth cell
    em = EMBLEMS[emblem]
    for j, row in enumerate(em):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            x, y = 4 + i, 3 + j
            if (x, y) in cells:
                if (x + 1, y + 1) in cells and cells[(x + 1, y + 1)][0] == "cover":
                    c[(x + 1, y + 1)] = D.shade(cover[0], .8)
                c[(x, y)] = ecol[0] if ch == "a" else ecol[1]
    for (x, y, col) in extra:
        c[(x, y)] = col
    for (x, y) in wear:
        if (x, y) in c:
            c[(x, y)] = D.shade(c[(x, y)], 1.18)
    return D.to_image(c)


def build():
    out = {}
    gold = ((240, 204, 90), (156, 110, 40))
    silv = ((226, 234, 246), (120, 132, 160))
    # codex dawn: cream-white vellum cover with a gold sun and rays leaving the corner
    out["codex_dawn"] = book(D.ramp("#d8c08a", 5, .5, 1.15), ((246, 236, 206), (200, 184, 150)), gold, "sun", ((214, 140, 30), (255, 224, 110)),
                             extra=[(9, 0, (255, 230, 120)), (10, 0, (255, 230, 120)), (12, 1, (255, 200, 90)), (7, 1, (255, 200, 90))])
    # codex frost: ice-blue cover, silver trim, a crystal standing on the top corner
    out["codex_frost"] = book(D.ramp("#7ab4dc", 5, .4, 1.3), ((236, 246, 255), (170, 196, 224)), silv, "snow", ((28, 66, 150), (240, 250, 255)),
                              extra=[(9, 0, (200, 240, 255)), (10, 0, (255, 255, 255)), (10, 1, (160, 216, 250)), (9, 1, (255, 255, 255))])
    # codex vesper: oxblood leather, a hanging chain and clasp, a blood drop
    out["codex_vesper"] = book(D.ramp("#9a2c3c", 5, .4, 1.3), ((232, 216, 196), (176, 150, 130)), ((196, 168, 112), (110, 80, 52)), "drop", ((250, 90, 90), (255, 190, 170)),
                               extra=[(14, 10, (150, 150, 160)), (14, 11, (110, 110, 124)), (13, 12, (150, 150, 160)), (13, 13, (110, 110, 124)), (12, 13, (196, 168, 112))])
    # grimorio: midnight purple, silver moon, ear-tipped corners
    out["grimorio"] = book(D.ramp("#4c3a8a", 5, .4, 1.4), ((230, 224, 240), (160, 150, 190)), silv, "moon", ((240, 240, 255), (180, 190, 255)),
                           extra=[(15, 5, (200, 210, 255)), (0, 5, (200, 210, 255))])
    # sigil tome: teal cover with an iron ring set into the spine
    out["sigil_tome"] = book(D.ramp("#2a8a8c", 5, .4, 1.4), ((236, 232, 214), (168, 160, 140)), ((120, 128, 140), (60, 66, 78)), "ring", ((150, 250, 240), (230, 255, 250)),
                             extra=[(7, 13, (150, 156, 168)), (8, 14, (110, 116, 128)), (6, 14, (110, 116, 128))])
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    outd = Path(a[a.index("--out") + 1]) if "--out" in a else ITEM
    outd.mkdir(parents=True, exist_ok=True)
    names = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--out")]
    imgs = build()
    for n, im in imgs.items():
        if not names or n in names:
            Image.fromarray(im, "RGBA").save(outd / f"{n}.png")
    import weapons  # sigil_tome carries three socket overlays: keep them on cells that are opaque
    weapons.write_sockets("sigil_tome", [Image.fromarray(imgs["sigil_tome"], "RGBA")], outd)
