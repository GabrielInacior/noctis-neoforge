"""Cloth, round four (19/12/2026): woven grain on the faction cloths, rugs, awnings, canvas, silk and rope.

The comparative found the plain cloths at 3 to 6 colours in flat stripes (vanilla wool: 9 colours, a calm mottle whose clusters are 2 pixels wide, mean
tone step 0.2).  Each face keeps its design (stripes, borders, the rug's pattern: they are what tells the factions apart) and every flat region now
carries a woven grain: a Markov field of 5 luminance levels, runs along the weft (longer across than down), a different seed per face, strength
by the face's own contrast so a pale cloth does not get a dark mottle.  The old faces are kept in tools/cloth_src/ so the script is repeatable.
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_paint as P

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
SRC = Path(__file__).with_name("cloth_src")
PAT = re.compile(r"(^|_)(cloth|carpet|awning|rug_center|rug_corner|rug_edge|hall_canvas|hall_silk|hall_rug|hall_binding|tent_canvas|tent_fringe|tent_rope|velvet|rope|coffin_\w+_(pillow|lining)|decor_(hide|violet|teal|wax)|hunting_spoils_hide)$")
LEVELS = np.array([-.17, -.085, 0.0, .085, .17])


def names():
    found = {p.stem for d in (SRC, BLOCK) if d.exists() for p in d.glob("*.png")}
    return sorted(n for n in found if PAT.search(n) and not n.endswith(("_s", "_glow", "_glow_s")))


def old(name):
    if not (SRC / f"{name}.png").exists():
        SRC.mkdir(exist_ok=True)
        Image.open(BLOCK / f"{name}.png").save(SRC / f"{name}.png")
    return np.asarray(Image.open(SRC / f"{name}.png").convert("RGB")).astype(float)


def wood_grain(name):
    """Trapdoors: the frame and the panel get a vertical wood grain; the holes (alpha 0) stay holes."""
    im = np.asarray(Image.open(SRC / f"{name}.png").convert("RGBA")) if (SRC / f"{name}.png").exists() else None
    if im is None:
        SRC.mkdir(exist_ok=True)
        Image.open(BLOCK / f"{name}.png").convert("RGBA").save(SRC / f"{name}.png")
        im = np.asarray(Image.open(SRC / f"{name}.png").convert("RGBA"))
    a = im[..., :3].astype(float)
    seed = sum(map(ord, name)) * 5 + 1
    f = P.paint_fast(3, .5, .9, seed, temp=1.4)
    amt = np.array([-.16, 0.0, .12])[f]
    out = np.clip(a * (1 + amt[..., None]) + .5, 0, 255).astype(np.uint8)
    return np.dstack([out, im[..., 3]]), None


def grain(name):
    a = old(name)
    seed = sum(map(ord, name)) * 7 + 3
    field = P.paint_fast(5, .7, .4, seed, temp=1.6)
    amt = LEVELS[field]
    L = a.mean(axis=2, keepdims=True)
    # darker pixels get a gentler grain so a deep rule stays a rule, light ones may swing further
    k = np.clip(.55 + L / 255 * .6, .55, 1.1)
    out = a * (1 + amt[..., None] * k)
    return np.clip(out + .5, 0, 255).astype(np.uint8), None


SPECS = {n: (lambda n=n: grain(n)) for n in names()}
for _n in sorted({p.stem for d in (SRC, BLOCK) if d.exists() for p in d.glob("*_trapdoor.png")}):
    SPECS[_n] = (lambda n=_n: wood_grain(n))
