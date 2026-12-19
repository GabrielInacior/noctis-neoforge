"""Hand-authored wood faces of the Limiar and Gehena (epic 2, "one by one" pass, 19/12/2026).

Why this exists.  Every earlier wood pass (finish_p5.planks5 / bark5, finish_wood, finish_limiar, density.py) drew ALL woods with
one procedural builder and a one-colour ramp: a board is one flat tone with three grain runs, a log is a rank-normalised noise
field cut into five levels.  The output passes the histogram gates and still reads as flat patches in the wrong layout (boards
cut by dark butt joints look like stone bricks), and doors and trapdoors were the planks rotated and multiplied by 0.6.  Vanilla
planks are not like that: four boards, one dark gap row each, bodies worked pixel by pixel in four adjacent tones with 1 to 5
pixel horizontal runs, no vertical joints at all.

So here every face is a character grid written by hand, wood by wood, and nothing is derived from another face.

    grid chars   0..7   the wood's ramp, 0 darkest to 7 lightest (hue shifts along the ramp: cool shadow, warm or pale light)
                 a..z   accents named in the wood's `acc` table (veins, knots, rime, marrow, embers, glass of a window)
                 .      transparent (trapdoor panes, door window)
                 spaces are ignored, so a row can be written in groups of four

    SRC (tools/wood_src_limiar.py, tools/wood_src_gehena.py)  wood -> dict(ramp=[8 hex], acc={char: hex}, glow={char: strength},
                 planks, log, log_top, stripped, stripped_top, door_top, door_bottom, trapdoor = grid text)

`glow` chars are the pixels of the full-bright overlay: finish_blocks writes `<face>_s.png`, `<face>_glow.png` and
`<face>_glow_s.png` from them (cinderwood).  finish_blocks.py loads this module last, so the grids override every older builder.

    python tools/wood_art.py [--out DIR] [wood ...]        writes the faces of the named woods (default: all)
    python tools/wood_art.py --check                        grid validation only
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"

SRC = {}
for _m in ("wood_src_limiar", "wood_src_gehena", "wood_src_gehena2"):
    try:
        SRC.update(__import__(_m).SRC)
    except ModuleNotFoundError as e:
        if e.name != _m:
            raise

try:  # round two (19/12/2026): palettes per face and the bark grids, applied over the round-one grids
    import wood_src_r2
    wood_src_r2.apply(SRC)
except ModuleNotFoundError as e:
    if e.name != "wood_src_r2":
        raise

FACES = {  # grid key -> texture name
    "planks": "{w}_planks", "log": "{w}_log", "log_top": "{w}_log_top",
    "stripped": "stripped_{w}_log", "stripped_top": "stripped_{w}_log_top",
    "door_top": "{w}_door_top", "door_bottom": "{w}_door_bottom", "trapdoor": "{w}_trapdoor",
}
HOLES_OK = {"door_top", "door_bottom", "trapdoor"}
RAMP_OF = {"door_top": "planks", "door_bottom": "planks", "trapdoor": "planks"}  # a wood may carry its own `ramp_<face>`; doors follow the planks


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def parse(wood, key, text):
    spec = SRC[wood]
    rows = ["".join(r.split()) for r in text.strip().splitlines() if r.strip()]
    cols = bool(rows) and rows[0] == "cols"
    if cols:
        rows = ["".join(r[y] for r in rows[1:]) for y in range(len(rows[1]))] if len(rows) > 1 else rows
    if len(rows) != 16 or any(len(r) != 16 for r in rows):
        raise ValueError(f"{wood}.{key}: grid must be 16x16, got {len(rows)} rows of {sorted({len(r) for r in rows})}")
    ramp = [hexrgb(c) for c in spec.get("ramp_" + RAMP_OF.get(key, key), spec["ramp"])]
    acc = {k: hexrgb(v) for k, v in spec.get("acc", {}).items()}
    out = np.zeros((16, 16, 4), np.uint8)
    glow = []
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c == ".":
                if key not in HOLES_OK:
                    raise ValueError(f"{wood}.{key}: a hole at {x},{y}")
                continue
            if c.isdigit() and int(c) < len(ramp):
                out[y, x, :3] = ramp[int(c)]
            elif c in acc:
                out[y, x, :3] = acc[c]
                if c in spec.get("glow", {}):
                    glow.append((x, y, acc[c], spec["glow"][c]))
            else:
                raise ValueError(f"{wood}.{key}: unknown char {c!r} at {x},{y}")
            out[y, x, 3] = 255
    return out, glow


def builder(wood, key):
    def make():
        arr, glow = parse(wood, key, SRC[wood][key])
        return (arr if key in HOLES_OK else arr[..., :3]), (glow if key in ("log", "log_top") else [])  # only the two faces that have a glow overlay emit
    return make


SPECS = {}
for _w, _s in SRC.items():
    for _k, _n in FACES.items():
        if _k in _s:
            SPECS[_n.format(w=_w)] = builder(_w, _k)


ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"


def door_icon(top, bottom):
    """The door item icon: the 16x32 door squeezed to vanilla's icon footprint (columns 4..11), a dark outline down both sides.  Same
    footprint and squeeze as survival.py; only the source faces changed.  A hand-drawn icon per door is the item-icon epic."""
    from PIL import Image
    tall = Image.new("RGBA", (16, 32))
    tall.paste(Image.fromarray(top), (0, 0))
    tall.paste(Image.fromarray(bottom), (0, 16))
    small = tall.resize((8, 16), Image.NEAREST)
    icon = Image.new("RGBA", (16, 16))
    icon.paste(small, (4, 0))
    px = icon.load()
    for y in range(16):
        for x in (4, 11):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = (int(r * .6), int(g * .6), int(b * .6), a)
    return icon


def write_items(out=None):
    """Door item icons of every wood here (the faces come from the grids, not from the files, so the order of the passes does not matter)."""
    out = Path(out) if out else ITEM
    out.mkdir(parents=True, exist_ok=True)
    try:
        import tex11_doors                    # round eleven: the eight door icons are drawn by hand there, not squeezed from the faces
        return tex11_doors.build(out)
    except ImportError:
        pass
    n = 0
    for w, s in SRC.items():
        if "door_top" in s and "door_bottom" in s:
            try:
                import wood_src_r2
                from PIL import Image
                Image.fromarray(wood_src_r2.door_icon(w, SRC)).save(out / f"{w}_door.png")  # round two: hand-drawn icon grids
            except (ImportError, KeyError):
                door_icon(parse(w, "door_top", s["door_top"])[0], parse(w, "door_bottom", s["door_bottom"])[0]).save(out / f"{w}_door.png")
            n += 1
    return n


def main():
    from PIL import Image
    args = sys.argv[1:]
    out = BLOCK
    if "--out" in args:
        i = args.index("--out")
        out = Path(args[i + 1])
        del args[i:i + 2]
    check = "--check" in args
    names = [a for a in args if not a.startswith("--")]
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for w, s in SRC.items():
        if names and w not in names:
            continue
        for k, tn in FACES.items():
            if k not in s:
                continue
            arr, glow = parse(w, k, s[k])
            n += 1
            if check:
                continue
            Image.fromarray(arr).save(out / (tn.format(w=w) + ".png"))
    if not check and out == BLOCK:
        n_i = write_items()
        print(f"{n_i} door icons written")
    print(f"{n} faces {'checked' if check else 'written'}")


if __name__ == "__main__":
    main()
