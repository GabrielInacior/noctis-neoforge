"""Spawn egg textures only (pass 7, 17/12/2026): the drawing half of tools/eggs.py, without touching lang, models or item definitions.

tools/eggs.py collects the creatures, paints each portrait egg (egg_portraits.paint) and also rewrites lang/en_us.json. This script collects
the same creatures with the same patterns, paints the same portraits, then gives the flat areas the pixel life vanilla's eggs have (vanilla
egg iso 0.28 against 0.17 of ours): on a pixel that has at least three equal neighbours (a flat patch of the creature's colour, never the
outline, never a one pixel detail) the luminance moves by one small step following a fine noise field, cells of 1 to 3 pixels, about 45 percent of the
third of the flat pixels in total. Deterministic (CRC32 of the item name). Writes only textures/item/<id>_spawn_egg.png.

    python tools/eggs_art.py [--out DIR] [--flat]     (--flat: no mottle, the plain eggs.py portraits)
"""
import re
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from egg_portraits import BOSSES, FOLK, SPEC, paint  # noqa: E402
from finish_lib import fnoise  # noqa: E402  (periodic noise helper: any seed works on a 16 px field)

ROOT = Path(__file__).resolve().parents[1]
JAVA = ROOT / "src/main/java/br/noctis"
ITEM = ROOT / "src/main/resources/assets/noctis/textures/item"


def collect():
    """[(item id, egg id, kind)] exactly as eggs.py reads Fiends, Dread (bosses) and Denizens (folk)."""
    out = []
    fiends = re.findall(r'new Kind\("([a-z_]+)", "([^"]+)", "([^"]*)", [^,]+, [^,]+, [^,]+, [^,]+, (?:true|false), 0x([0-9a-fA-F]+)', (JAVA / "Fiends.java").read_text(encoding="utf-8"))
    for fid, *_ in fiends:
        out.append((fid + "_spawn_egg", fid, "fiend"))
    bosses = re.findall(r'new Kind\((?:T\.n\()?"([^"]+)"\)?, "(boss_[a-z]+)", [^)]*?, 0x([0-9a-fA-F]+), BossEvent', (JAVA / "Dread.java").read_text(encoding="utf-8"))
    eggs_java = (JAVA / "Eggs.java").read_text(encoding="utf-8")
    boss_ids = re.findall(r'"([a-z_]+)"', re.search(r"bossIds = \{([^}]*)\}", eggs_java).group(1))
    for _, bid in zip(bosses, boss_ids):
        out.append((bid + "_spawn_egg", bid, "boss"))
    for fid, _ in re.findall(r'new Faction\("([a-z]+)", (?:T\.n\()?"([^"]+)"', (JAVA / "Denizens.java").read_text(encoding="utf-8")):
        out.append((fid + "_folk_spawn_egg", fid, "folk"))
    return out


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def mottle(im, item, amp=11.0):
    a = np.array(im.convert("RGBA")).astype(float)
    rng = np.random.default_rng(zlib.crc32(item.encode()))
    u = fnoise(rng, 0.7, 0.7)
    out = a.copy()
    for y in range(16):
        for x in range(16):
            if a[y, x, 3] < 255:
                continue
            if lum(a[y, x]) < 55:  # the outline and the dark details stay
                continue
            same = sum(1 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + dx < 16 and 0 <= y + dy < 16 and np.array_equal(a[y + dy, x + dx, :3], a[y, x, :3]))
            if same < 3:
                continue
            d = -1 if u[y, x] < 0.23 else (1 if u[y, x] > 0.77 else 0)
            if d:
                out[y, x, :3] = np.clip(a[y, x, :3] * (1 + d * amp / max(lum(a[y, x]), 30)), 0, 255)
    return Image.fromarray(out.astype(np.uint8))


def main(argv):
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else ITEM
    flat = "--flat" in argv
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    missing = []
    for item, eid, kind in collect():
        spec = (FOLK if kind == "folk" else SPEC).get(eid)
        if spec is None:  # a creature added after egg_portraits.py was written: its egg stays as it is
            missing.append(item)
            continue
        im = paint(spec, item, big=eid in BOSSES)
        if not flat:
            im = mottle(im, item)
        im.save(out / f"{item}.png")
        n += 1
    print(f"eggs_art: {n} egg textures written to {out}" + (f"; no portrait spec for {len(missing)}: {chr(32).join(missing)}" if missing else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
