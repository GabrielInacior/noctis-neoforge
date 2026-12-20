"""Tile-edge audit (20/12/2026). Owner feedback: vanilla blocks have no frame; placed side by side they join into one surface.

For every opaque 16x16 block texture it reports
  ring  - luminance of the outer pixel ring over the ring one pixel inside (vanilla p10/p50/p90 = 0.78 / 0.99 / 1.17)
  line  - share of one edge that is >=18 luminance away from the pixel inside it, same sign (vanilla p95 = 0.94, planks and bricks excepted)
  seam  - mean jump across the wrap (col 15 to col 0, row 15 to row 0) over the mean inner step (vanilla planks 1.8, bricks 2.5, stone 2.3)
A texture is FRAMED when ring is outside 0.80..1.25 or seam is above 3.2. Log ends and glass keep a deliberate ring and are listed as EXEMPT.

    python tools/tex_edges.py [--family NAME] [--worst N] [--sheet OUT.png [--k TILES] [--z ZOOM] name ...] [--before OLDDIR OUT.png name ...]    (v:stone = the vanilla texture from NOCTIS_VANILLA)
"""
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / "src/main/resources/assets/noctis/textures/block"
EXEMPT_SUFFIX = ("_log_top", "_glass", "_glass_off", "_pane", "gloomglass", "_door_top", "_door_bottom")
VANILLA = Path(__import__("os").environ.get("NOCTIS_VANILLA", "vanilla_blocks"))   # extracted assets/minecraft/textures/block; names with a v: prefix in --sheet
W = np.array([.299, .587, .114])


def lum(a):
    return a[:, :, :3].astype(float) @ W


def measure(path):
    im = Image.open(path).convert("RGBA")
    if im.size != (16, 16):
        return None
    a = np.array(im)
    if (a[:, :, 3] < 250).any():
        return None
    l = lum(a)
    ring = np.concatenate([l[0], l[15], l[1:15, 0], l[1:15, 15]]).mean()
    inner = np.concatenate([l[1, 1:15], l[14, 1:15], l[2:14, 1], l[2:14, 14]]).mean()
    sx, sy = np.abs(l[:, 15] - l[:, 0]).mean(), np.abs(l[15] - l[0]).mean()
    ax, ay = np.abs(np.diff(l, axis=1)).mean(), np.abs(np.diff(l, axis=0)).mean()
    line = 0.0
    for e, i in ((l[0], l[1]), (l[15], l[14]), (l[:, 0], l[:, 1]), (l[:, 15], l[:, 14])):
        d = e - i
        line = max(line, (d <= -18).mean(), (d >= 18).mean())
    return dict(ring=ring / max(inner, 1), seam=(sx + sy) / max(ax + ay, 1), line=line)


def framed(m):
    return m["ring"] < 0.80 or m["ring"] > 1.25 or m["seam"] > 3.2


def families():
    f = ROOT / "docs/gallery/compare/report.csv"
    if not f.exists():
        return {}
    return {r["name"]: r["family"] for r in csv.DictReader(open(f, encoding="utf-8")) if r["kind"] == "block"}


def rows(root=BLOCK):
    fam = families()
    out = []
    for p in sorted(Path(root).glob("*.png")):
        m = measure(p)
        if m:
            m.update(name=p.stem, family=fam.get(p.stem, "?"), exempt=p.stem.endswith(EXEMPT_SUFFIX))
            out.append(m)
    return out


def sheet(names, out, k=2, z=3, root=BLOCK):
    c = 16 * k * z
    cols = 5
    S = Image.new("RGB", (cols * (c + 8), ((len(names) + cols - 1) // cols) * (c + 18)), (28, 28, 34))
    d = ImageDraw.Draw(S)
    for i, n in enumerate(names):
        base = VANILLA if n.startswith("v:") else Path(root)
        im = Image.open(base / f"{n[2:] if n.startswith('v:') else n}.png").convert("RGBA")
        t = Image.new("RGBA", (16 * k, 16 * k))
        for a in range(k):
            for b in range(k):
                t.paste(im, (a * 16, b * 16))
        x, y = (i % cols) * (c + 8), (i // cols) * (c + 18)
        S.paste(t.resize((c, c), Image.NEAREST), (x, y + 14))
        d.text((x + 2, y + 2), n, fill=(255, 220, 120))
    S.save(out)


def tiled(path, k, z):
    im = Image.open(path).convert("RGBA")
    t = Image.new("RGBA", (16 * k, 16 * k))
    for a in range(k):
        for b in range(k):
            t.paste(im, (a * 16, b * 16))
    return t.resize((16 * k * z, 16 * k * z), Image.NEAREST)


def before_after(names, out, before, k=3, z=3, root=BLOCK, cols=2):
    """Pairs of before | now (each tiled k x k), `cols` pairs per row, so the grid effect is the thing you see."""
    c = 16 * k * z
    pw, ph = 2 * c + 24, c + 20
    rows = (len(names) + cols - 1) // cols
    S = Image.new("RGB", (cols * (pw + 10) + 4, rows * ph + 4), (28, 28, 34))
    d = ImageDraw.Draw(S)
    for i, n in enumerate(names):
        x, y = 4 + (i % cols) * (pw + 10), 4 + (i // cols) * ph
        d.text((x, y), f"{n}   before | now", fill=(255, 220, 120))
        S.paste(tiled(Path(before) / f"{n}.png", k, z), (x, y + 14))
        S.paste(tiled(Path(root) / f"{n}.png", k, z), (x + c + 12, y + 14))
    S.save(out)


def main():
    a = sys.argv[1:]
    if "--before" in a:       # --before OLDDIR OUT.png [--k N --z N] name ...
        i = a.index("--before")
        k = int(a[a.index("--k") + 1]) if "--k" in a else 3
        z = int(a[a.index("--z") + 1]) if "--z" in a else 3
        names = [x for j, x in enumerate(a[i + 3:], i + 3) if not x.startswith("--") and a[j - 1] not in ("--k", "--z", "--cols")]
        before_after(names, a[i + 2], a[i + 1], k=k, z=z, cols=int(a[a.index('--cols') + 1]) if '--cols' in a else 2)
        return
    if "--sheet" in a:
        i = a.index("--sheet")
        k = int(a[a.index("--k") + 1]) if "--k" in a else 2
        z = int(a[a.index("--z") + 1]) if "--z" in a else 3
        names = [x for j, x in enumerate(a[i + 2:], i + 2) if not x.startswith("--") and a[j - 1] not in ("--k", "--z")]
        sheet(names, a[i + 1], k=k, z=z)
        return
    fam = a[a.index("--family") + 1] if "--family" in a else None
    worst = int(a[a.index("--worst") + 1]) if "--worst" in a else 40
    r = [x for x in rows() if not x["exempt"] and (fam is None or x["family"] == fam)]
    bad = [x for x in r if framed(x)]
    print(f"{len(bad)} framed of {len(r)} opaque 16x16 block textures (exempt: log ends, glass, doors)")
    by = {}
    for x in bad:
        by.setdefault(x["family"], []).append(x)
    for f, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
        print(f"{f:34s} {len(v):3d}  " + " ".join(f"{x['name']}(r{x['ring']:.2f},s{x['seam']:.1f})" for x in sorted(v, key=lambda x: x['ring'])[:worst // 4]))


if __name__ == "__main__":
    main()
