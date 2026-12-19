"""The Minecraft comparative: every Noctis block face and item icon against its vanilla counterpart, measured, with a verdict and a sheet.

    python tools/compare.py [--kind blocks|items] [--family SUBSTRING] [--no-sheets] [--only REGEX]

What it does (owner's rule, 19/12/2026: "guarantee 1:1 with Minecraft, a real comparison, not speculation"):

1. ROLE.   tools/compare_roles.py maps each of our names to a role (sword, planks, ore, glass, potion ...).  A role has a vanilla POOL (the
           distribution the metrics are judged against) and a few REFERENCES (the counterpart drawn next to ours; the one nearest in mean colour).
2. MEASURE every face on 16x16 pixels: blocks  tones, ramp (tone steps), span, contrast, soft-step share, cluster size, hue shift (r - b spread);
           icons  tones, ramp, area, iso, coh, contrast, step, hue, light (lit top left), rim (outline darker than the inside).
3. BAND    vanilla's p10 to p90 per role and metric (min to max when the pool has fewer than 8 members).  A metric outside it is a failing metric.
4. VERDICT each failing metric adds its overshoot (distance outside the band in band widths, capped at 5) to a score.  PASS = score no worse than the
           90th percentile of vanilla's own scores for the role (at least 1.0: one band width in total), FAIL = worse.  So a PASS texture is as far from the
           vanilla band as nine in ten real vanilla textures are, never further.  "strict" counts the textures with no failing metric at all.
5. OUTPUT  docs/gallery/compare/<kind>-<family>-<page>.png (ours and the counterpart at 8x and 1:1, verdict in the header), index.html, report.csv,
           results.json (so a later run prints the change), and docs/COMPARE_REPORT.md (totals per family and the FAIL list, worst first).

The metrics cannot tell whether a material reads as the right material.  A PASS is only "1:1" when the sheet also looks right next to its counterpart.
"""
import argparse
import csv
import html
import io
import json
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_roles as R
import icon_metric as IM
import tex_metric as TM

ROOT = Path(__file__).resolve().parents[1]
TEX = ROOT / "src/main/resources/assets/noctis/textures"
OUT = ROOT / "docs/gallery/compare"
BGATE = ["tones", "ramp", "span", "contr", "step", "cl", "hue"]
IGATE = ["tones", "ramp", "area", "iso", "coh", "contr", "step", "hue", "light", "rim"]
GREY = (139, 139, 139)
PER_PAGE, COLS = 20, 2


# ----------------------------------------------------------------------------------------------------------------------------- loading
def lum(a):
    return a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114


def frame(im):
    """First 16x16 frame as RGBA uint8, or None when the sprite is not 16 wide."""
    im = im.convert("RGBA")
    if im.size[0] != 16 or im.size[1] < 16:
        return None
    return np.asarray(im.crop((0, 0, 16, 16))).copy()


def load_vanilla(kind):
    out = {}
    with zipfile.ZipFile(TM.vanilla_jar()) as z:
        pre = f"assets/minecraft/textures/{kind}/"
        for n in z.namelist():
            if n.startswith(pre) and n.endswith(".png") and "/" not in n[len(pre):]:
                f = frame(Image.open(io.BytesIO(z.read(n))))
                if f is not None:
                    out[Path(n).stem] = f
    return out


def load_ours(kind):
    out, skipped = {}, []
    for p in sorted((TEX / kind).glob("*.png")):
        if re.search(r"_(s|glow|glow_s)$", p.stem) or p.stem.endswith("_pane_top_s"):
            continue
        f = frame(Image.open(p))
        if f is None:
            skipped.append(p.stem)
        else:
            out[p.stem] = f
    return out, skipped


# ----------------------------------------------------------------------------------------------------------------------------- eye ledger
LEDGER = ROOT / "docs/EYE_LEDGER.csv"


def load_ledger():
    """{(kind, name): (eye, note, when)}: what a person saw next to the vanilla counterpart (OK / weak / bad).  The last row for a texture wins.
    A texture marked weak or bad stays FAIL even when the metric passes (owner's rule, 19/12/2026)."""
    out = {}
    if LEDGER.exists():
        for r in csv.DictReader(open(LEDGER, encoding="utf8")):
            out[(r["kind"], r["name"])] = (r["eye"], r["note"], r["when"])
    return out


# ----------------------------------------------------------------------------------------------------------------------------- metrics
def extras(a, op):
    L = lum(a[..., :3].astype(float))
    pairs = []
    for dy, dx in ((0, 1), (1, 0)):
        o1 = op[:16 - dy, :16 - dx] & op[dy:, dx:]
        d = np.abs(L[:16 - dy, :16 - dx] - L[dy:, dx:])[o1]
        pairs.append(d)
    d = np.concatenate(pairs) if pairs else np.zeros(1)
    d = d if len(d) else np.zeros(1)
    cols = a[op][:, :3].astype(float)
    ls = sorted(set(round(float(v)) for v in np.unique(lum(cols))))
    ramp, last = 0, -99
    for v in ls:
        if v - last > 6:
            ramp += 1
            last = v
    return dict(contr=float(d.mean()), step=float(((d >= 1) & (d < 14)).mean()), ramp=ramp, hue=float((cols[:, 0] - cols[:, 2]).std()),
                span=float(np.percentile(L[op], 95) - np.percentile(L[op], 5)))


def bmeasure(a):
    op = a[..., 3] > 127
    if op.mean() < .08:
        return None
    rgb = a[..., :3].copy()
    if not op.all():
        rgb[~op] = rgb[op].mean(axis=0).astype(np.uint8)
    m = TM.measure(rgb)
    L = lum(rgb.astype(float))
    xs, ys = np.meshgrid(np.arange(16), np.arange(16))
    m["light"] = float(-np.corrcoef(L.ravel(), (xs + ys).ravel())[0, 1]) if L.std() > 1e-6 else 0.0
    m["area"] = int(op.sum())
    return m


def imeasure(a):
    m = IM.measure(a)
    if not m:
        return None
    op = a[..., 3] > 127
    m.update(extras(a, op))
    return m


def mean_colour(a):
    op = a[..., 3] > 127
    return a[op][:, :3].astype(float).mean(axis=0) if op.any() else np.zeros(3)


# ----------------------------------------------------------------------------------------------------------------------------- roles, bands
def role_of(name, table):
    for i, (label, ro, rv, refs) in enumerate(table):
        if re.search(ro, name):
            return i
    return len(table) - 1


def bands_for(table, vmetrics, gate):
    """role index -> (pool names, {metric: (lo, med, hi)})."""
    out = {}
    for i, (label, ro, rv, refs) in enumerate(table):
        if rv is None:
            out[i] = ([], {})
            continue
        r = re.compile(rv)
        pool = [n for n in vmetrics if r.search(n)]
        b = {}
        for k in gate:
            v = np.array([vmetrics[n][k] for n in pool], float)
            if len(v) == 0:
                continue
            if len(v) < 8:
                b[k] = (v.min(), float(np.median(v)), v.max())
            else:
                b[k] = (float(np.percentile(v, 10)), float(np.median(v)), float(np.percentile(v, 90)))
        out[i] = (pool, b)
    return out


def judge(m, band, gate):
    fails, score = [], 0.0
    for k in gate:
        if k not in band:
            continue
        lo, med, hi = band[k]
        w = max(hi - lo, .08 * abs(med), 1e-3 if k in ("iso", "coh", "step") else .5)
        if m[k] < lo - 1e-9:
            d, s = (lo - m[k]) / w, "-"
        elif m[k] > hi + 1e-9:
            d, s = (m[k] - hi) / w, "+"
        else:
            continue
        fails.append(k + s)
        score += min(d, 5.0)
    return fails, score


# ----------------------------------------------------------------------------------------------------------------------------- run
LEDGER_DATA = {}


def analyse(kind):
    LEDGER_DATA.update(load_ledger())
    table = R.BLOCKS if kind == "block" else R.ITEMS
    gate = BGATE if kind == "block" else IGATE
    meas = bmeasure if kind == "block" else imeasure
    V = load_vanilla(kind)
    O, skipped = load_ours(kind)
    vm = {n: m for n, a in V.items() if (m := meas(a))}
    bands = bands_for(table, vm, gate)
    thr, selfv = {}, {}
    for ri, (label, ro, rv, refs) in enumerate(table):
        pool, band = bands[ri]
        sc = [judge(vm[n], band, gate) for n in pool]
        scores = [x[1] for x in sc]
        thr[ri] = max(float(np.percentile(scores, 90)), 1.0) if scores else 0.0
        selfv[label] = (len(pool), dict(PASS=sum(1 for f, x in sc if x <= thr[ri]), strict=sum(1 for f, x in sc if not f)))
    rows = []
    for name, a in O.items():
        ri = role_of(name, table)
        label, ro, rv, refs = table[ri]
        m = meas(a)
        if rv is None or m is None:
            rows.append(dict(kind=kind, family=label, name=name, ref="", verdict="NA", fails=[], score=0.0, m=m or {}, rm={}, strict=False))
            continue
        pool, band = bands[ri]
        fails, score = judge(m, band, gate)
        verdict = "PASS" if score <= thr[ri] else "FAIL"
        eye = LEDGER_DATA.get((kind, name))
        if eye and eye[0] in ("weak", "bad") and verdict == "PASS":
            verdict, fails = "FAIL", fails + ["eye"]
            score = max(score, 1.0)
        cands = [r for r in refs if r in V] or [n for n in pool[:6]]
        mc = mean_colour(a)
        ref = min(cands, key=lambda r: float(np.linalg.norm(mean_colour(V[r]) - mc))) if cands else ""
        rows.append(dict(kind=kind, family=label, name=name, ref=ref, verdict=verdict, fails=fails, score=score, m=m, rm=vm.get(ref, {}), strict=not fails))
    return rows, V, O, selfv, skipped


# ----------------------------------------------------------------------------------------------------------------------------- sheets
COL = {"PASS": (90, 200, 110), "FAIL": (230, 90, 80), "NA": (150, 150, 150)}


def put(img, a, x, y, scale, tile=1):
    t = Image.new("RGBA", (16 * tile, 16 * tile), GREY + (255,))
    im = Image.fromarray(a)
    for j in range(tile):
        for i in range(tile):
            t.alpha_composite(im, (16 * i, 16 * j))
    t = t.resize((16 * tile * scale, 16 * tile * scale), Image.NEAREST).convert("RGB")
    img.paste(t, (x, y))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def sheets(rows, V, O, kind):
    OUT.mkdir(parents=True, exist_ok=True)
    fam = defaultdict(list)
    for r in rows:
        fam[r["family"]].append(r)
    files = {}
    cw, ch = 128 + 4 + 128 + 6 + 64 + 8, 128 + 18
    for label, rs in fam.items():
        rs.sort(key=lambda r: r["name"])
        pages = [rs[i:i + PER_PAGE] for i in range(0, len(rs), PER_PAGE)]
        files[label] = []
        for pi, page in enumerate(pages):
            nrows = (len(page) + COLS - 1) // COLS
            img = Image.new("RGB", (COLS * cw + 8, nrows * ch + 22), (36, 36, 40))
            d = ImageDraw.Draw(img)
            d.text((6, 4), f"{kind}: {label}  page {pi + 1}/{len(pages)}   left ours, right Minecraft counterpart, 8x and 1:1", fill=(255, 255, 255))
            for i, r in enumerate(page):
                x, y = 6 + (i % COLS) * cw, 22 + (i // COLS) * ch
                head = f"{r['name'][:30]}  {r['verdict']}  {' '.join(r['fails'][:5])}"
                d.text((x, y), head, fill=COL[r["verdict"]])
                put(img, O[r["name"]], x, y + 14, 8)
                if r["ref"]:
                    put(img, V[r["ref"]], x + 132, y + 14, 8)
                    d.text((x + 132, y + 14), r["ref"][:22], fill=(255, 255, 255))
                tile = 4 if kind == "block" else 1
                s = 1
                put(img, O[r["name"]], x + 266, y + 14, s, tile)
                if r["ref"]:
                    put(img, V[r["ref"]], x + 266, y + 14 + 16 * tile * s + 4, s, tile)
            fn = f"{kind}-{slug(label)}-{pi + 1}.png"
            img.save(OUT / fn, optimize=True)
            files[label].append(fn)
    return files


# ----------------------------------------------------------------------------------------------------------------------------- reports
def totals(rows):
    t = defaultdict(lambda: defaultdict(int))
    for r in rows:
        t[r["family"]][r["verdict"]] += 1
        t[r["family"]]["strict"] += 1 if r.get("strict") else 0
        t[r["family"]]["n"] += 1
    return t


def write_reports(all_rows, selfs, files, skipped, prev):
    OUT.mkdir(parents=True, exist_ok=True)
    keys = sorted({k for r in all_rows for k in r["m"]})
    with open(OUT / "report.csv", "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["kind", "family", "name", "counterpart", "verdict", "failing", "score"] + keys)
        for r in sorted(all_rows, key=lambda r: (r["kind"], r["family"], r["name"])):
            w.writerow([r["kind"], r["family"], r["name"], r["ref"], r["verdict"], " ".join(r["fails"]), f"{r['score']:.2f}"] +
                       [f"{r['m'].get(k, ''):.3f}" if isinstance(r["m"].get(k), float) else r["m"].get(k, "") for k in keys])
    (OUT / "results.json").write_text(json.dumps({f"{r['kind']}/{r['name']}": [r["verdict"], r["fails"], round(r["score"], 2)] for r in all_rows}, indent=0, sort_keys=True))
    L = ["# Minecraft comparative: totals and FAIL list", "",
         "Generated by `python tools/compare.py` (see its docstring for the rules). PASS = no further from vanilla's p10 to p90 band than 90% of vanilla's own textures of that role (see the `compare.py` docstring), FAIL = further. `strict` = no failing metric at all.",
         "`vanilla self` is the same rule applied to the vanilla pool itself: the ceiling. A PASS is only 1:1 when the sheet also looks right (the metrics cannot judge the material).", ""]
    grand = defaultdict(int)
    for kind in ("block", "item"):
        rs = [r for r in all_rows if r["kind"] == kind]
        t = totals(rs)
        L += [f"## {kind}s ({len(rs)})", "", "| family | n | PASS | FAIL | NA | pass rate | strict (all metrics inside) | vanilla self PASS / strict (pool) |", "|---|---|---|---|---|---|---|---|"]
        for label in sorted(t, key=lambda k: -t[k]["n"]):
            c = t[label]
            sv = selfs[kind].get(label, (0, {}))
            meas = c["n"] - c["NA"]
            L.append(f"| {label} | {c['n']} | {c['PASS']} | {c['FAIL']} | {c['NA']} | {100 * c['PASS'] / max(meas, 1):.0f}% | {c['strict']} | {sv[1].get('PASS', 0)} / {sv[1].get('strict', 0)} ({sv[0]}) |")
            for k in ("PASS", "FAIL", "NA", "strict"):
                grand[(kind, k)] += c[k]
        L.append("")
    L += ["## Totals", "", "| | PASS | FAIL | NA | strict |", "|---|---|---|---|---|"]
    for kind in ("block", "item"):
        L.append(f"| {kind}s | {grand[(kind, 'PASS')]} | {grand[(kind, 'FAIL')]} | {grand[(kind, 'NA')]} | {grand[(kind, 'strict')]} |")
    if skipped:
        L += ["", f"Not measured (not 16 pixels wide): {', '.join(sorted(skipped)[:40])}{' ...' if len(skipped) > 40 else ''}"]
    L += ["", "## FAIL list, worst first", "", "| kind | name | family | counterpart | failing metrics | score |", "|---|---|---|---|---|---|"]
    for r in sorted((r for r in all_rows if r["verdict"] == "FAIL"), key=lambda r: -r["score"]):
        L.append(f"| {r['kind']} | {r['name']} | {r['family']} | {r['ref']} | {' '.join(r['fails'])} | {r['score']:.1f} |")
    led = load_ledger()
    L += ["", "## Eye ledger (what a person looked at next to the vanilla counterpart; `docs/EYE_LEDGER.csv`)", "",
          "| | textures | looked at | OK | weak | bad | metric PASS but eye weak or bad (kept FAIL) | not looked at |", "|---|---|---|---|---|---|---|---|"]
    for kind in ("block", "item"):
        rs = [r for r in all_rows if r["kind"] == kind and r["verdict"] != "NA"]
        e = [led.get((kind, r["name"])) for r in rs]
        cnt = {k: sum(1 for x in e if x and x[0] == k) for k in ("OK", "weak", "bad")}
        kept = sum(1 for r in rs if "eye" in r["fails"])
        L.append(f"| {kind}s | {len(rs)} | {sum(cnt.values())} | {cnt['OK']} | {cnt['weak']} | {cnt['bad']} | {kept} | {len(rs) - sum(cnt.values())} |")
    notes = ROOT / "docs/COMPARE_NOTES.md"
    if notes.exists():
        L += ["", notes.read_text(encoding="utf8").rstrip()]
    (ROOT / "docs/COMPARE_REPORT.md").write_text("\n".join(L) + "\n", encoding="utf8")
    # html index
    H = ["<!doctype html><meta charset=utf-8><title>Noctis vs Minecraft comparative</title>",
         "<style>body{background:#24242a;color:#ddd;font:14px sans-serif;margin:20px}img{image-rendering:pixelated;max-width:100%;margin:4px 0}table{border-collapse:collapse}td,th{padding:2px 8px;border-bottom:1px solid #444;text-align:left}"
         ".PASS{color:#5ac86e}.NEAR{color:#e6c850}.FAIL{color:#e65a50}.NA{color:#999}details{margin:6px 0}</style>",
         "<h1>Noctis against Minecraft</h1><p>Ours left, counterpart right, 8x and 1:1. Rules and totals: <a href=../../COMPARE_REPORT.md>COMPARE_REPORT.md</a>, data: <a href=report.csv>report.csv</a>.</p>"]
    for kind in ("block", "item"):
        rs = [r for r in all_rows if r["kind"] == kind]
        t = totals(rs)
        H.append(f"<h2>{kind}s ({len(rs)})</h2>")
        for label in sorted(t, key=lambda k: -t[k]["n"]):
            c = t[label]
            H.append(f"<h3>{html.escape(label)}: {c['n']} (<span class=PASS>{c['PASS']} pass</span>, <span class=FAIL>{c['FAIL']} fail</span>, {c['NA']} n/a, {c['strict']} strict)</h3>")
            H.append("<details><summary>verdicts</summary><table><tr><th>name<th>verdict<th>counterpart<th>failing<th>score</tr>")
            for r in sorted((r for r in rs if r["family"] == label), key=lambda r: -r["score"]):
                H.append(f"<tr><td>{r['name']}<td class={r['verdict']}>{r['verdict']}<td>{r['ref']}<td>{' '.join(r['fails'])}<td>{r['score']:.1f}</tr>")
            H.append("</table></details>")
            for fn in files.get((kind, label), []):
                H.append(f"<img loading=lazy src={fn}><br>")
    (OUT / "index.html").write_text("\n".join(H), encoding="utf8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=["blocks", "items"])
    ap.add_argument("--family")
    ap.add_argument("--only")
    ap.add_argument("--no-sheets", action="store_true")
    ap.add_argument("--list", action="store_true", help="print one line per measured texture (verdict, failing metrics, score)")
    a = ap.parse_args()
    prev = {}
    if (OUT / "results.json").exists():
        prev = json.loads((OUT / "results.json").read_text())
    if not a.only and not a.family and not a.kind and OUT.exists() and not a.no_sheets:
        for f in OUT.glob("*.png"):
            f.unlink()
    all_rows, selfs, files, skipped = [], {}, {}, []
    for kind in ("block", "item"):
        if a.kind and a.kind != kind + "s":
            continue
        rows, V, O, sv, sk = analyse(kind)
        skipped += sk
        selfs[kind] = sv
        if a.only:
            rows = [r for r in rows if re.search(a.only, r["name"])]
        if a.family:
            rows = [r for r in rows if a.family.lower() in r["family"].lower()]
        all_rows += rows
        if not a.no_sheets:
            for lab, fl in sheets(rows, V, O, kind).items():
                files[(kind, lab)] = fl
    if not a.only and not a.family and not a.kind:
        write_reports(all_rows, selfs, files, skipped, prev)
    if a.list:
        for r in sorted(all_rows, key=lambda r: -r["score"]):
            print(f"{r['verdict']:5} {r['kind']}/{r['name']:34} {r['ref']:26} {' '.join(r['fails'])}  {r['score']:.1f}")
    t = defaultdict(int)
    for r in all_rows:
        t[(r["kind"], r["verdict"])] += 1
    for kind in ("block", "item"):
        print(f"{kind}s: " + "  ".join(f"{v} {t[(kind, v)]}" for v in ("PASS", "FAIL", "NA")) + f"  strict {sum(1 for r in all_rows if r['kind'] == kind and r.get('strict'))}")
    if prev:
        ch = [(k, prev[k][0], f"{r['kind']}/{r['name']}") for r in all_rows for k in [f"{r['kind']}/{r['name']}"] if k in prev and prev[k][0] != r["verdict"]]
        if ch:
            print(f"{len(ch)} verdicts changed since the last full run")


if __name__ == "__main__":
    main()
