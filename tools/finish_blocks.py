"""Final block pass (epic 2, 16/12/2026): the faces that were still the odd one out next to vanilla, redrawn the clean way.

    python tools/finish_blocks.py [--out DIR] [names...]     writes the faces (default: the block texture folder)
    python tools/finish_blocks.py --list                      prints the owned names

Terrain (finish_terrain.py), woods (finish_wood.py), stone and masonry (finish_stone.py) and glass, lamps and emissive blocks
(finish_glass.py) register builders in their SPECS. This script runs after tools/masonry.py and before tools/density.py
(generate.py does); the density pass skips every name listed here (density.recipe_for asks FINISHED). Deterministic.

A builder returns (rgb, emit). emit is a list of (x, y, (r, g, b), strength) that becomes the companion files of a glowing
face: `<name>_s.png` (the emission map), `<name>_glow.png` (the full-bright overlay) and `<name>_glow_s.png`.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"

SPECS = {}
for _m in ("finish_terrain", "finish_wood", "finish_stone", "finish_roof", "finish_cloth", "finish_crypt", "finish_lamps", "finish_glass", "finish_p5", "finish_p5b", "finish_p5c", "finish_p5d", "finish_limiar", "finish_p6", "finish_p6b", "finish_p6c", "finish_p7", "wood_art", "tex_stone_set", "tex_soil", "tex_leaves", "tex_organic", "tex_masonry", "tex_roof", "tex_trapdoor", "tex_ore", "tex_stone3", "tex_sapling", "tex_crystal", "tex_misc", "tex_glass", "tex_cloth", "tex6_flesh", "tex6_logs", "tex7_blocks", "tex_enrich"):
    try:
        _mod = __import__(_m)
    except ModuleNotFoundError as e:  # a family that is not written yet
        if e.name != _m:
            raise
        continue
    SPECS.update(_mod.SPECS)
FINISHED = frozenset(SPECS)


def companions(out, name, emit):
    """Emission map `<name>_s.png` always; the full-bright overlay `<name>_glow.png` and its map only where the block has one."""
    s = np.zeros((16, 16, 4), np.uint8)
    s[..., 0], s[..., 1] = 120, 10
    g = np.zeros((16, 16, 4), np.uint8)
    gs = np.zeros((16, 16, 4), np.uint8)
    for x, y, col, e in emit:
        s[y, x, 3] = e
        g[y, x] = (*[int(round(v)) for v in col], 255)
        gs[y, x] = (120, 10, 0, e)
    Image.fromarray(s).save(out / f"{name}_s.png")
    if (BLOCK / f"{name}_glow.png").exists():
        Image.fromarray(g).save(out / f"{name}_glow.png")
        Image.fromarray(gs).save(out / f"{name}_glow_s.png")


def write(out=None, names=None):
    out = Path(out) if out else BLOCK
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for name, fn in sorted(SPECS.items()):
        if names and name not in names:
            continue
        res = fn()
        rgb, emit = res if isinstance(res, tuple) else (res, [])
        arr = np.asarray(rgb, np.uint8)
        mode = "RGBA" if arr.ndim == 3 and arr.shape[2] == 4 else "RGB"  # wood_art doors and trapdoors keep their holes
        if emit is None:  # the builder leaves the old emission companions alone
            Image.fromarray(arr).convert(mode).save(out / f"{name}.png")
            n += 1
            continue
        Image.fromarray(arr).convert(mode).save(out / f"{name}.png")
        if emit:
            companions(out, name, emit)
        else:
            if (BLOCK / f"{name}_glow.png").exists():
                raise SystemExit(f"{name} has a glow overlay but its builder emits nothing")
            stale = out / f"{name}_s.png"
            if stale.exists() and out.resolve() == BLOCK.resolve() and np.asarray(Image.open(stale).convert('RGBA'))[..., 3].any():
                stale.unlink()  # a real emission map no longer matches the new art (an all-clear one is harmless and kept)
        n += 1
    return n


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--list" in args:
        print("\n".join(sorted(SPECS)))
        raise SystemExit
    out = None
    if "--out" in args:
        out = args[args.index("--out") + 1]
    names = {a for a in args if not a.startswith("--") and a != out}
    print(f"finish_blocks: {write(out, names or None)} faces written")
    if out is None and not names:
        import wood_art  # noqa: PLC0415  door item icons come from the same grids as the door faces
        print(f"finish_blocks: {wood_art.write_items()} door icons written")
