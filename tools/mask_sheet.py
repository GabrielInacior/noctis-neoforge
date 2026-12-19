"""Silhouette test sheets, round ten: one pact's weapon and armour line as flat black masks side by side (tex10-masks-<pact>.png).

    python tools/mask_sheet.py [pact ...]       writes docs/gallery/tex10-masks-<pact>.png: five rows (blade, helmet, chestplate, leggings, boots) of the five
                                                 tiers, each cell a black silhouette on white at 6x, with the 1:1 colour icon above it.  Any two masks that
                                                 look alike are a failure of the silhouette family.
    python tools/mask_sheet.py --pairs          counts near-duplicate pairs (IoU >= 0.95) across all weapon and armour icons of the thirteen pacts
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "src/main/resources/assets/noctis/textures/item"
PACTS = "vesper strigoi lilin draugr frost moonhowl bloodmaw thornhide dawn gunwarden arcanum nightblade bjorn".split()
TIERS = ["initiate_", "", "ascendant_", "exalted_", "eternal_"]
SLOTS = ["blade", "helmet", "chestplate", "leggings", "boots"]


def icon(n):
    return Image.open(TEX / f"{n}.png").convert("RGBA")


def sheet(pact, sc=6):
    cell = 16 * sc + 4
    im = Image.new("RGB", (5 * cell, len(SLOTS) * (cell + 24)), (255, 255, 255))
    for r, slot in enumerate(SLOTS):
        for c, t in enumerate(TIERS):
            a = icon(f"{t}{pact}_{slot}")
            y = r * (cell + 24)
            col = Image.new("RGBA", (16, 16), (139, 139, 139, 255)); col.alpha_composite(a)
            im.paste(col.convert("RGB"), (c * cell + 2, y + 2))
            m = np.array(a)[:, :, 3] > 40
            blk = np.where(m[..., None], 0, 255).astype(np.uint8).repeat(3, 2)
            im.paste(Image.fromarray(blk).resize((16 * sc, 16 * sc), Image.NEAREST), (c * cell + 2, y + 20))
    return im


def pairs(thr=0.95):
    names = [f"{t}{p}_{s}" for p in PACTS for s in SLOTS for t in TIERS]
    ms = {n: np.array(icon(n))[:, :, 3] > 40 for n in names if (TEX / f"{n}.png").exists()}
    out = []
    ks = list(ms)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            if a.split("_")[-1] != b.split("_")[-1]:
                continue
            u = (ms[a] | ms[b]).sum()
            if u and (ms[a] & ms[b]).sum() / u >= thr:
                out.append((a, b))
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--pairs" in a:
        pr = pairs()
        print(len(pr), "near-duplicate pairs among", len(PACTS) * 25, "icons")
    else:
        for p in (a or PACTS):
            sheet(p).save(ROOT / f"docs/gallery/tex10-masks-{p}.png")
            print(p)
