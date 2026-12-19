"""Texture craft metrics against vanilla, per face and per family (epic 2, "one by one" pass).

The earlier gate (tools/clean_metric.py) rewarded CLEAN faces: few lone pixels, big same-tone clusters.  A smooth, low-contrast blob
passes that gate with ease and still reads as "16x15 with flat patches" next to vanilla.  These metrics ask the opposite question:
how much *worked* tonal structure does the face carry, and is it organised the way a vanilla face is?

    tones    distinct colours covering >= 3 px
    ramp     tone steps: tones merged when their luminance is within 6 of each other (how long the ramp really is)
    span     luminance p95 - p5 (how far the dark and light ends are apart)
    contr    mean |dL| between 4-neighbours (circular): local contrast
    edge     share of 4-neighbour pairs with |dL| >= 14 (hard edges: board gaps, furrows, outlines)
    step     share of pairs with 1 <= |dL| < 14 (soft steps: grain, ramps); vanilla lives on these
    flat     share of pixels whose 4 neighbours are all exactly the same colour (dead flat patches)
    cl       mean size of 4-connected same-colour clusters (pixels per cluster)
    aniso    |log2(horizontal contrast / vertical contrast)|: 0 = isotropic noise, large = a grain direction
    lowf     share of luminance variance that survives a 4x4 box blur (structure; 1 = all large blobs, 0 = all pixel noise)
    hue      std of the hue-shift channel (r-b): vanilla ramps shift hue between shadow and light
    score    craft shortfall against the vanilla band of the SAME family: how many of tones, ramp, span, contr, step, cl,
             lowf, aniso fall outside vanilla's p10 to p90 (0 = inside everywhere, 8 = nowhere)

    python tools/tex_metric.py                         distribution over all block faces (ours vs vanilla) + worst offenders
    python tools/tex_metric.py --family planks         one family
    python tools/tex_metric.py --src DIR --family wood-limiar-gehena --worst 20
    python tools/tex_metric.py --pair ghostwood_planks oak_planks      numbers for two faces

Vanilla = the textures of the dev jar (build/moddev/artifacts/minecraft-patched-*-merged.jar of the main checkout).
"""
import argparse
import io
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OURS = ROOT / "src/main/resources/assets/noctis/textures/block"
JAR_GLOBS = [ROOT / "build/moddev/artifacts", Path("C:/Project/Noctis/build/moddev/artifacts")]
KEYS = ("tones", "ramp", "span", "contr", "edge", "step", "flat", "cl", "aniso", "lowf", "hue")
SCORED = ("tones", "ramp", "span", "contr", "step", "cl", "lowf", "aniso")


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def measure(a):
    """a: 16x16x3+ uint8, opaque. Returns dict of KEYS."""
    rgb = a[..., :3].astype(float)
    L = lum(rgb)
    H, W = L.shape
    flat = rgb.reshape(-1, 3)
    cols, counts = np.unique(flat, axis=0, return_counts=True)
    big = [(lum(c), n) for c, n in zip(cols, counts) if n >= 3]
    tones = len(big)
    ls = sorted(l for l, _ in big)
    ramp = 0
    last = -99
    for l in ls:
        if l - last > 6:
            ramp += 1
            last = l
    span = float(np.percentile(L, 95) - np.percentile(L, 5))
    dh = np.abs(L - np.roll(L, 1, 1))
    dv = np.abs(L - np.roll(L, 1, 0))
    pairs = np.concatenate([dh.ravel(), dv.ravel()])
    contr = float(pairs.mean())
    edge = float((pairs >= 14).mean())
    step = float(((pairs >= 1) & (pairs < 14)).mean())
    # dead flat pixels
    same = np.ones((H, W), bool)
    key = (rgb[..., 0] * 65536 + rgb[..., 1] * 256 + rgb[..., 2])
    for ax in (0, 1):
        for s in (1, -1):
            same &= key == np.roll(key, s, ax)
    flatp = float(same.mean())
    # cluster sizes (4-connected same colour, no wrap)
    seen = np.zeros((H, W), bool)
    sizes = []
    for y in range(H):
        for x in range(W):
            if seen[y, x]:
                continue
            k = key[y, x]
            st = [(y, x)]
            seen[y, x] = True
            n = 0
            while st:
                cy, cx = st.pop()
                n += 1
                for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                    if 0 <= ny < H and 0 <= nx < W and not seen[ny, nx] and key[ny, nx] == k:
                        seen[ny, nx] = True
                        st.append((ny, nx))
            sizes.append(n)
    cl = float(np.mean(sizes))
    ah, av = dh.mean() + 1e-3, dv.mean() + 1e-3
    aniso = float(abs(np.log2(ah / av)))
    # low-frequency share: 4x4 box means upsampled
    m = L - L.mean()
    var = float((m ** 2).mean()) + 1e-6
    lo = m.reshape(4, 4, 4, 4).mean(axis=(1, 3))
    lowf = float((np.kron(lo, np.ones((4, 4))) ** 2).mean() / var)
    hue = float((rgb[..., 0] - rgb[..., 2]).std())
    return dict(tones=tones, ramp=ramp, span=span, contr=contr, edge=edge, step=step, flat=flatp, cl=cl, aniso=aniso, lowf=lowf, hue=hue)


def vanilla_jar():
    for d in JAR_GLOBS:
        for j in sorted(d.glob("minecraft-patched-*-merged.jar")):
            if "26.1.2" in j.name:
                return j
    for d in JAR_GLOBS:
        js = sorted(d.glob("minecraft-patched-*-merged.jar"))
        if js:
            return js[-1]
    raise SystemExit("no minecraft-patched merged jar found")


def load_vanilla():
    out = {}
    with zipfile.ZipFile(vanilla_jar()) as z:
        for n in z.namelist():
            m = re.fullmatch(r"assets/minecraft/textures/block/([a-z0-9_]+)\.png", n)
            if m:
                t = face(Image.open(io.BytesIO(z.read(n))))
                if t is not None:
                    out[m.group(1)] = t
    return out


def face(im):
    """16x16 RGB of a block face, or None. Faces with up to 30% holes (trapdoors, panes) have the holes filled with the mean of
    the opaque pixels, so the metric is not thrown by the transparency."""
    im = im.convert("RGBA")
    if im.size != (16, 16):
        return None
    a = np.asarray(im).copy()
    op = a[..., 3] > 250
    if op.mean() < 0.7:
        return None
    if not op.all():
        a[~op, :3] = a[op, :3].mean(axis=0).astype(np.uint8)
    return a[..., :3]


def load_dir(d):
    out = {}
    for p in sorted(Path(d).glob("*.png")):
        t = face(Image.open(p))
        if t is not None:
            out[p.stem] = t
    return out


# family name -> (regex ours, regex vanilla)
WOODS = r"(ghostwood|mournwood|glasswillow|bonewood|cinderwood|dunecypress|frostpine|thornwood|rimewood)"
FAMILIES = {
    "planks": (rf"^{WOODS}_planks$|_hall_wood$", r"^(oak|spruce|birch|jungle|acacia|dark_oak|crimson|warped|mangrove|cherry|bamboo|pale_oak)_planks$"),
    "log-side": (rf"^{WOODS}_log$|^sable_log$", r"^(oak|spruce|birch|jungle|acacia|dark_oak|crimson|warped|mangrove|cherry|pale_oak)_(log|stem)$"),
    "log-top": (rf"^{WOODS}_log_top$|^sable_log_top$", r"^(oak|spruce|birch|jungle|acacia|dark_oak|crimson|warped|mangrove|cherry|pale_oak)_(log|stem)_top$"),
    "stripped": (rf"^stripped_{WOODS}_log(_top)?$", r"^stripped_(oak|spruce|birch|jungle|acacia|dark_oak|crimson|warped|mangrove|cherry|pale_oak)_(log|stem)(_top)?$"),
    "door": (rf"^{WOODS}_door_(top|bottom)$", r"^(oak|spruce|birch|jungle|acacia|dark_oak|crimson|warped|mangrove|cherry|bamboo|pale_oak)_door_(top|bottom)$"),
    "trapdoor": (rf"^{WOODS}_trapdoor$", r"^(oak|spruce|birch|jungle|acacia|dark_oak|crimson|warped|mangrove|cherry|bamboo|pale_oak)_trapdoor$"),
    "leaves": (rf"^{WOODS}_leaves$|_leaves$", r"^(oak|spruce|birch|jungle|acacia|dark_oak|mangrove|cherry|pale_oak|azalea|flowering_azalea)_leaves$"),
    "stone": (r"(stone|slate|basalt|deepslate|gloam|veinrock|cinderslate)(_top)?$", r"^(stone|cobblestone|andesite|diorite|granite|deepslate|cobbled_deepslate|tuff|basalt_side|blackstone|calcite|smooth_basalt|sandstone|red_sandstone)$"),
    "bricks": (r"_bricks?$|_ashlar$", r"^(stone_bricks|bricks|deepslate_bricks|nether_bricks|mud_bricks|polished_blackstone_bricks|tuff_bricks|red_nether_bricks|cracked_stone_bricks)$"),
    "soil": (r"(loam|soil|dirt|gravel|sand|snow|silt|mud|ash)$", r"^(dirt|coarse_dirt|gravel|sand|red_sand|snow|soul_sand|soul_soil|mud|clay|rooted_dirt|podzol_side|grass_block_side)$"),
    "ore": (r"_ore$", r"^[a-z_]*_ore$"),
    "glass": (r"glass(_pane_top)?$", r"^(glass|tinted_glass)$|_stained_glass$"),
    "all": (r".", r"."),
}


def pick(table, rx):
    r = re.compile(rx)
    return {k: v for k, v in table.items() if r.search(k)}


def stats(rows):
    arr = {k: np.array([r[k] for r in rows]) for k in KEYS}
    return arr


def band(rows):
    return {k: (np.percentile([r[k] for r in rows], 10), np.percentile([r[k] for r in rows], 50), np.percentile([r[k] for r in rows], 90)) for k in KEYS}


def shortfall(m, bnd):
    """Keys of SCORED where m sits outside vanilla's p10 to p90, with the direction."""
    out = []
    for k in SCORED:
        lo, _, hi = bnd[k]
        if m[k] < lo - 1e-9:
            out.append(k + "-")
        elif m[k] > hi + 1e-9:
            out.append(k + "+")
    return out


def at_rev(rev):
    """Block textures of git REV as {name: face}."""
    import subprocess
    rel = "src/main/resources/assets/noctis/textures/block"
    names = subprocess.run(["git", "ls-tree", "--name-only", rev, rel + "/"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    out = {}
    for n in names:
        if not n.endswith(".png"):
            continue
        r = subprocess.run(["git", "show", f"{rev}:{n}"], cwd=ROOT, capture_output=True)
        t = face(Image.open(io.BytesIO(r.stdout)))
        if t is not None:
            out[Path(n).stem] = t
    return out


def compare(a, van, ours):
    before = at_rev(a.compare)
    rx = re.compile(a.only)
    fams = ["planks", "log-side", "log-top", "stripped", "door", "trapdoor"] if a.family == "all" else [a.family]
    print(f"{'family':10s} {'set':8s} {'n':>3s} " + " ".join(f"{k:>6s}" for k in KEYS) + "   outside-vanilla-band (of 8, mean)")
    for f in fams:
        fo, fv = FAMILIES[f]
        v = pick(van, fv)
        vb = band([measure(x) for x in v.values()])
        vm = [measure(x) for x in v.values()]
        rows = [("vanilla", vm, None)]
        for lab, tab in (("before", before), ("after", ours)):
            sel = {k: x for k, x in pick(tab, fo).items() if rx.search(k)}
            rows.append((lab, [measure(x) for x in sel.values()], sel))
        for lab, ms, _ in rows:
            if not ms:
                continue
            med = {k: np.median([m[k] for m in ms]) for k in KEYS}
            sf = np.mean([len(shortfall(m, vb)) for m in ms]) if lab != "vanilla" else 0.0
            print(f"{f:10s} {lab:8s} {len(ms):3d} " + " ".join(f"{med[k]:6.1f}" for k in KEYS) + (f"   {sf:.1f}" if lab != "vanilla" else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(OURS))
    ap.add_argument("--family", default="all")
    ap.add_argument("--worst", type=int, default=15)
    ap.add_argument("--pair", nargs=2)
    ap.add_argument("--vsrc", help="directory of vanilla block pngs instead of the jar")
    ap.add_argument("--compare", metavar="REV", help="with --only: ours at git REV (before) next to the working tree (after) next to vanilla, per family")
    ap.add_argument("--only", help="regex on our face names (used with --compare)")
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    van = load_dir(a.vsrc) if a.vsrc else load_vanilla()
    ours = load_dir(a.src)
    if a.compare:
        compare(a, van, ours)
        return
    if a.pair:
        for n in a.pair:
            t = ours.get(n) if n in ours else van.get(n)
            m = measure(t)
            print(f"{n:28s}", "  ".join(f"{k} {m[k]:.2f}" for k in KEYS))
        return
    fam = FAMILIES.get(a.family, (a.family, a.family))
    o = pick(ours, fam[0])
    v = pick(van, fam[1])
    if a.names:
        o = {k: x for k, x in o.items() if k in a.names}
    if not o or not v:
        raise SystemExit(f"empty selection: ours {len(o)} vanilla {len(v)}")
    om = {k: measure(x) for k, x in o.items()}
    vm = {k: measure(x) for k, x in v.items()}
    b = band(list(vm.values()))
    print(f"family {a.family}: ours {len(om)} faces, vanilla {len(vm)} faces")
    print(f"{'':10s}" + "".join(f"{k:>16s}" for k in KEYS))
    for lab, rows in (("vanilla", list(vm.values())), ("ours", list(om.values()))):
        cells = []
        for k in KEYS:
            x = np.array([r[k] for r in rows])
            cells.append(f"{np.percentile(x, 25):5.1f}/{np.median(x):5.1f}/{np.percentile(x, 75):5.1f}".rjust(16))
        print(f"{lab:10s}" + "".join(cells))
    print("(p25 / median / p75)")
    inside = {k: np.mean([b[k][0] <= r[k] <= b[k][1 + 1] for r in om.values()]) for k in SCORED}
    print("ours inside vanilla p10-p90:", "  ".join(f"{k} {inside[k] * 100:.0f}%" for k in SCORED))
    sc = {n: shortfall(m, b) for n, m in om.items()}
    dist = np.bincount([len(s) for s in sc.values()], minlength=len(SCORED) + 1)
    print("faces by number of metrics outside vanilla band (0..8):", dist.tolist())
    rows = sorted(sc.items(), key=lambda kv: -len(kv[1]))[: a.worst]
    print("worst:")
    for n, s in rows:
        m = om[n]
        print(f"  {n:34s} {len(s)}  {' '.join(s):40s} tones {m['tones']} ramp {m['ramp']} span {m['span']:.0f} contr {m['contr']:.1f} cl {m['cl']:.1f} lowf {m['lowf']:.2f}")


if __name__ == "__main__":
    main()
