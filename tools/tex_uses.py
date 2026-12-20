"""Where each block texture is used (20/12/2026): for every texture, the largest block face it covers in the block models (full = a 16 x 16 face).

    python tools/tex_uses.py [name ...]      with names: one line per model; without: one line per texture (area of the biggest face, model count)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "src/main/resources/assets/noctis"
CUBES = ("minecraft:block/cube", "minecraft:block/orientable", "minecraft:block/cube_all", "minecraft:block/cube_column", "minecraft:block/cube_bottom_top",
         "minecraft:block/cube_top", "minecraft:block/cube_mirrored", "minecraft:block/cube_directional", "minecraft:block/column", "minecraft:block/cube_column_horizontal")


def face_area(el, side):
    f, t = el["from"], el["to"]
    ax = {"up": (0, 2), "down": (0, 2), "north": (0, 1), "south": (0, 1), "east": (2, 1), "west": (2, 1)}[side]
    return abs(t[ax[0]] - f[ax[0]]) * abs(t[ax[1]] - f[ax[1]])


def uses():
    out = {}
    for p in sorted((MOD / "models/block").glob("*.json")):
        j = json.loads(p.read_text(encoding="utf-8"))
        tex = j.get("textures", {})
        par = j.get("parent", "")
        if par in CUBES and "elements" not in j:
            for k, v in tex.items():
                if k != "particle" and isinstance(v, str) and v.startswith("noctis:block/"):
                    out.setdefault(v.split("/")[-1], []).append((p.stem, 256, "cube"))
            continue
        for el in j.get("elements", []):
            for side, f in el.get("faces", {}).items():
                v = f.get("texture", "")
                if v.startswith("#"):
                    v = tex.get(v[1:], "")
                if not v.startswith("noctis:block/"):
                    continue
                out.setdefault(v.split("/")[-1], []).append((p.stem, face_area(el, side), side))
    return out


if __name__ == "__main__":
    u = uses()
    a = sys.argv[1:]
    if a:
        for n in a:
            best = {}
            for m, ar, s in u.get(n, []):
                best[m] = max(best.get(m, 0), ar)
            print(n, "->", ", ".join(f"{m}:{int(v)}" for m, v in sorted(best.items(), key=lambda kv: -kv[1])[:12]) or "NO block model")
    else:
        for n, v in sorted(u.items()):
            print(f"{n:34s} {int(max(x[1] for x in v)):4d} {len({x[0] for x in v}):3d}")
