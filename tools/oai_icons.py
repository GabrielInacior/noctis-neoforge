#!/usr/bin/env python3
"""Candidate icons from the OpenAI Images API, cleaned onto the 16x16 grid. The key is read from the environment only.

  OPENAI_API_KEY=... python tools/oai_icons.py gen   [--names a,b,c | --file list.json] [--kind item|block] [--budget 3.0] [--jobs 3]
  python tools/oai_icons.py post [--kind item|block]       rebuild candidates and review sheets from the raw sheets (free)
  python tools/oai_icons.py cost                          total spent
Raw sheets, candidates and review sheets go to --work (default: <temp>/noctis_oai), never into the repo.
Spend is logged in <work>/log.json and gen refuses to pass --budget. 6 icons per sheet, about US$0.055 per sheet (gpt-image-2, medium).
"""
import argparse, base64, io, json, os, re, sys, tempfile, threading, time, urllib.error, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
ITEMS = ROOT / 'src/main/resources/assets/noctis/textures/item'
BLOCKS = ROOT / 'src/main/resources/assets/noctis/textures/block'
LANG = ROOT / 'src/main/resources/assets/noctis/lang/en_us.json'
URL = 'https://api.openai.com/v1/images/generations'
PRICE_IN, PRICE_OUT = 5.0, 30.0            # gpt-image-2 US$ per 1M tokens

STYLE_ITEM = ("Each icon is drawn on an exact 16 by 16 pixel grid and displayed enlarged so that EVERY pixel is a clearly visible solid square block about 18 screen pixels wide; "
 "the whole icon fills about 13 by 13 blocks of its cell. Strict vanilla Minecraft item style: 1 block thick dark outline (dark brown or navy rather than pure black where it suits), hard blocky edges, "
 "no smooth curves, no anti-aliasing, no blur, no gradients, no dithering, only 6 to 9 flat colours per icon, 3 shades per material with light from the upper left, 2 or 3 pure white highlight blocks, "
 "a bold simple silhouette readable at 16x16, an original design with its own shape. KEEP IT SIMPLE like the vanilla Minecraft potion, ingot, apple and compass icons: large flat colour areas, NO texture noise, NO speckles, NO tiny details, NO ornament, a clean bright readable object with a lit upper-left edge, never dark or muddy, and at most 3 small accent details.")
STYLE_BLOCK = ("Each texture is a flat orthographic top-down view of a seamless tileable Minecraft block face, edge to edge, exactly 16 by 16 pixels, displayed enlarged so that every pixel is a clearly visible solid square block. "
 "Strict vanilla Minecraft block texture style: hard blocky pixels, no smooth curves, no anti-aliasing, no blur, no perspective, 5 to 10 colours, 3 to 4 tones per material, light from the upper left, "
 "left and right edges match and top and bottom edges match so it tiles seamlessly.")


def work_dir(a): 
    d = Path(a.work); d.mkdir(parents=True, exist_ok=True); return d


def lang():
    return json.loads(LANG.read_text(encoding='utf-8'))


def describe(name, kind, L):
    key = ('item.noctis.' if kind == 'item' else 'block.noctis.') + name
    shown = L.get(key) or name.replace('_', ' ')
    return f"{shown} ({name.replace('_', ' ')})"


def spent(w):
    p = w / 'log.json'
    return sum(c['usd'] for c in json.loads(p.read_text())) if p.exists() else 0.0


def log_call(w, entry):
    p = w / 'log.json'; lock.acquire()
    try:
        cur = json.loads(p.read_text()) if p.exists() else []
        cur.append(entry); p.write_text(json.dumps(cur, indent=1))
    finally:
        lock.release()
lock = threading.Lock()


def call(prompt, quality):
    body = {'model': 'gpt-image-2', 'prompt': prompt, 'size': '1024x1024', 'quality': quality, 'n': 1}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method='POST',
        headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ['OPENAI_API_KEY']})
    try:
        with urllib.request.urlopen(req, timeout=600) as r: data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'HTTP {e.code}: {e.read().decode(errors="replace")[:300]}') from None
    u = data.get('usage') or {}
    usd = u.get('input_tokens', 300) * PRICE_IN / 1e6 + u.get('output_tokens', 1800) * PRICE_OUT / 1e6
    return base64.b64decode(data['data'][0]['b64_json']), usd


def sheet_prompt(names, kind, L):
    style = STYLE_ITEM if kind == 'item' else STYLE_BLOCK
    head = ("A sprite sheet with 3 columns by 2 rows of 6 separate " + ('item icons for a gothic vampire and werewolf Minecraft mod, one icon centred per equal cell, on a perfectly flat solid pure magenta (#FF00FF) background, no grid lines, no text. '
            if kind == 'item' else 'seamless block textures for a gothic vampire and werewolf Minecraft mod, edge to edge with no gaps or borders between cells, no text. '))
    items = "; ".join(f"{i + 1}) {describe(n, kind, L)}" for i, n in enumerate(names))
    return head + style + " Reading order: " + items + "."


def gen(a):
    w = work_dir(a); L = lang(); kind = a.kind
    names = [n for n in a.names.split(',')] if a.names else [e['name'] if isinstance(e, dict) else e for e in json.loads(Path(a.file).read_text())]
    batches = [names[i:i + 6] for i in range(0, len(names), 6)]
    (w / 'raw').mkdir(exist_ok=True)
    def one(b):
        out = w / 'raw' / f"{kind}_{b[0]}.png"
        if out.exists(): return
        if spent(w) + .06 > a.budget: print('budget reached, skipping', b[0]); return
        for attempt in range(2):
            try:
                png, usd = call(sheet_prompt(b, kind, L), a.quality); break
            except Exception as e:
                print('fail', b[0], e); time.sleep(5)
        else: return
        out.write_bytes(png); (w / 'raw' / f"{kind}_{b[0]}.json").write_text(json.dumps(b))
        log_call(w, {'sheet': b[0], 'usd': round(usd, 4)}); print('ok', b[0], round(usd, 3), 'total', round(spent(w), 3))
    with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(one, batches))


# ---- post-processing -------------------------------------------------------
def key_mask(a): return (a[:, :, 0] > 170) & (a[:, :, 1] < 120) & (a[:, :, 2] > 170)

def pool_mode(arr, bw, bh, nx, ny, x0, y0):
    out = np.zeros((ny, nx, 4), np.uint8)
    for j in range(ny):
        for i in range(nx):
            xa, xb = int(x0 + i * bw + bw * .25), int(x0 + (i + 1) * bw - bw * .25)
            ya, yb = int(y0 + j * bh + bh * .25), int(y0 + (j + 1) * bh - bh * .25)
            blk = arr[ya:max(yb, ya + 1), xa:max(xb, xa + 1)].reshape(-1, 4)
            v, c = np.unique(blk, axis=0, return_counts=True); out[j, i] = v[c.argmax()]
    return out

def blockiness(arr, bw, bh, nx, ny, x0, y0):
    e = 0.0
    for j in range(ny):
        for i in range(nx):
            blk = arr[int(y0 + j * bh):int(y0 + (j + 1) * bh), int(x0 + i * bw):int(x0 + (i + 1) * bw), :3].reshape(-1, 3).astype(float)
            if len(blk): e += blk.var(axis=0).sum()
    return e / (nx * ny)

def icon16(cell):
    a = np.array(cell.convert('RGB')).astype(int); key = key_mask(a)
    rgba = np.dstack([a.astype(np.uint8), np.where(key, 0, 255).astype(np.uint8)])
    ys, xs = np.where(~key)
    if len(xs) < 30: return None
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; w, h = x1 - x0, y1 - y0
    best = None
    for n in range(10, 17):
        b = max(w, h) / n; nx, ny = max(1, round(w / b)), max(1, round(h / b))
        e = blockiness(rgba, w / nx, h / ny, nx, ny, x0, y0)
        if best is None or e < best[0] * .92: best = (e, nx, ny)
    _, nx, ny = best; px = pool_mode(rgba, w / nx, h / ny, nx, ny, x0, y0)
    nx, ny = min(nx, 16), min(ny, 16); px = px[:ny, :nx]
    out = Image.new('RGBA', (16, 16), (0, 0, 0, 0)); out.paste(Image.fromarray(px, 'RGBA'), ((16 - nx) // 2, (16 - ny) // 2))
    al = out.getchannel('A').point(lambda v: 255 if v > 128 else 0)
    r = out.convert('RGB').convert('RGBA'); r.putalpha(al); return r

def tile16(cell):
    arr = np.array(cell.resize((256, 256), Image.BILINEAR)).astype(float)
    p = arr.reshape(16, 16, 16, 16, 3).mean(axis=(1, 3))
    return Image.fromarray(p.astype(np.uint8), 'RGB').quantize(14, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB')

def vanilla_analogue(name, kind, roles):
    return roles.get(name)

def post(a):
    import tex_metric as TM
    w = work_dir(a); kind = a.kind; (w / 'cand').mkdir(exist_ok=True); (w / 'sheets').mkdir(exist_ok=True)
    zf = zipfile.ZipFile(TM.vanilla_jar())
    rep = {}
    rp = ROOT / 'docs/gallery/compare/report.csv'
    if rp.exists():
        import csv
        for r in csv.DictReader(open(rp, encoding='utf-8')): rep[r['name']] = r['counterpart']
    srcdir = ITEMS if kind == 'item' else BLOCKS
    for jf in sorted((w / 'raw').glob(f'{kind}_*.json')):
        names = json.loads(jf.read_text()); im = Image.open(jf.with_suffix('.png')).convert('RGB'); W, H = im.size
        cells = [im.crop((c * W // 3, r * H // 2, (c + 1) * W // 3, (r + 1) * H // 2)) for r in range(2) for c in range(3)]
        rows = []
        for n, cell in zip(names, cells):
            cand = icon16(cell) if kind == 'item' else tile16(cell)
            if cand is None: continue
            cand.save(w / 'cand' / f'{kind}_{n}.png')
            ours = Image.open(srcdir / f'{n}.png').convert('RGBA').crop((0, 0, 16, 16))
            vn = rep.get(n, 'stone' if kind == 'block' else 'paper')
            try: van = Image.open(io.BytesIO(zf.read(f'assets/minecraft/textures/{"item" if kind == "item" else "block"}/{vn}.png'))).convert('RGBA').crop((0, 0, 16, 16))
            except KeyError: van = Image.new('RGBA', (16, 16))
            rows.append((n, ours, cand.convert('RGBA'), van, vn))
        Z = 8; cw = 16 * Z + 10
        S = Image.new('RGB', (len(rows) * cw + 70, 3 * (16 * Z + 14) + 28), (58, 56, 64)); dr = ImageDraw.Draw(S)
        for i, (n, o, c, v, vn) in enumerate(rows):
            for r, img in enumerate((o, c, v)):
                big = img.resize((16 * Z, 16 * Z), Image.NEAREST); S.paste(big, (60 + i * cw, 22 + r * (16 * Z + 14)), big)
            dr.text((60 + i * cw, 6), n[:20], fill=(230, 230, 230)); dr.text((60 + i * cw, 22 + 2 * (16 * Z + 14) - 12), vn[:20], fill=(160, 160, 160))
        for r, l in enumerate(('ours', 'OpenAI', 'vanilla')): dr.text((4, 22 + r * (16 * Z + 14) + 60), l, fill=(255, 220, 120))
        S.save(w / 'sheets' / f'{jf.stem}.png')
    print('sheets in', w / 'sheets')


# ---- reference edits: the sheet of vanilla textures goes in, a themed redraw in the same pixel style comes out -------
def multipart(fields, files):
    b = '----noctisoai'; out = io.BytesIO()
    for k, v in fields.items():
        out.write(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k, (fn, data, mime) in files.items():
        out.write(f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{fn}"\r\nContent-Type: {mime}\r\n\r\n'.encode()); out.write(data); out.write(b'\r\n')
    out.write(f'--{b}--\r\n'.encode()); return out.getvalue(), b


def edit(a):
    import tex_metric as TM
    w = work_dir(a); pairs = json.loads(Path(a.pairs).read_text()); zf = zipfile.ZipFile(TM.vanilla_jar()); (w / 'raw').mkdir(exist_ok=True)
    def one(chunk):
        key = chunk[0]['name']; out = w / 'raw' / f'block_{key}.png'
        if out.exists(): return
        if spent(w) + .08 > a.budget: print('budget reached'); return
        ref = Image.new('RGB', (1008, 672), (255, 0, 255))
        for i, e in enumerate(chunk):
            t = Image.open(io.BytesIO(zf.read(f'assets/minecraft/textures/block/{e["ref"]}.png'))).convert('RGB').crop((0, 0, 16, 16)).resize((336, 336), Image.NEAREST)
            ref.paste(t, ((i % 3) * 336, (i // 3) * 336))
        buf = io.BytesIO(); ref.save(buf, 'PNG')
        desc = '; '.join(f"{i + 1}) {e['desc']}" for i, e in enumerate(chunk))
        prompt = ("The reference image is a 3 by 2 sheet of six real Minecraft block textures (16 by 16 pixels each, enlarged). Produce a NEW 3 by 2 sheet of six seamless tileable block textures, edge to edge, same grid positions. "
                  "Each new texture must keep the SAME rendering style as the reference tile in the same position: same pixel size (16 by 16 big blocks per tile), same economy of colours, same kind of pixel noise and shading, same light from the upper left, "
                  "hard blocky pixels, no smooth curves, no blur, no perspective, no outlines around the tile, and it must tile seamlessly; but each shows a different gothic vampire or werewolf mod material: " + desc + ". Do not copy the reference; only follow its style and level of detail.")
        data, b = multipart({'model': 'gpt-image-2', 'prompt': prompt, 'size': '1024x1024', 'quality': a.quality, 'n': '1'}, {'image': ('ref.png', buf.getvalue(), 'image/png')})
        req = urllib.request.Request('https://api.openai.com/v1/images/edits', data=data, method='POST',
            headers={'Content-Type': 'multipart/form-data; boundary=' + b, 'Authorization': 'Bearer ' + os.environ['OPENAI_API_KEY']})
        try:
            with urllib.request.urlopen(req, timeout=600) as r: d = json.loads(r.read())
        except urllib.error.HTTPError as e:
            print('fail', key, e.code, e.read().decode(errors='replace')[:300]); return
        u = d.get('usage') or {}; usd = u.get('input_tokens', 1500) * PRICE_IN / 1e6 + u.get('output_tokens', 1800) * PRICE_OUT / 1e6
        out.write_bytes(base64.b64decode(d['data'][0]['b64_json'])); (w / 'raw' / f'block_{key}.json').write_text(json.dumps([e['name'] for e in chunk]))
        log_call(w, {'sheet': key, 'usd': round(usd, 4)}); print('ok', key, round(usd, 3))
    chunks = [pairs[i:i + 6] for i in range(0, len(pairs), 6)]
    with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(one, chunks))


# ---- cleanup of a sampled icon: no stray specks, and no near-black outline (vanilla outlines are a dark shade of the material) -----------
def finish_item(img, floor=0.55):
    from scipy import ndimage
    a = np.array(img.convert('RGBA')).astype(np.int32)
    alpha = a[:, :, 3] > 0
    lab, k = ndimage.label(alpha, structure=np.ones((3, 3)))
    for i in range(1, k + 1):
        if (lab == i).sum() <= 3: a[lab == i] = 0
    alpha = a[:, :, 3] > 0
    h, w = alpha.shape
    pad = np.pad(alpha, 1)
    edge = alpha & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    lum = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    out = a.copy()
    for y in range(h):
        for x in range(w):
            if not edge[y, x] or lum(a[y, x]) > 80: continue
            inner = [a[yy, xx, :3] for yy in range(max(0, y - 1), min(h, y + 2)) for xx in range(max(0, x - 1), min(w, x + 2))
                     if (yy, xx) != (y, x) and alpha[yy, xx] and not edge[yy, xx]]
            if not inner: continue
            m = np.mean(inner, axis=0)
            out[y, x, :3] = np.clip(m * floor, 0, 255)
    return Image.fromarray(out.astype(np.uint8), 'RGBA')


def apply(a):
    w = work_dir(a); picks = json.loads(Path(a.picks).read_text()); n = 0
    for name in picks:
        src = w / 'cand' / f'item_{name}.png'
        if src.exists(): finish_item(Image.open(src)).save(ITEMS / f'{name}.png'); n += 1
    print('applied', n)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['gen', 'post', 'cost', 'edit', 'apply'])
    ap.add_argument('--names'); ap.add_argument('--picks'); ap.add_argument('--pairs'); ap.add_argument('--file'); ap.add_argument('--kind', default='item', choices=['item', 'block'])
    ap.add_argument('--budget', type=float, default=3.0); ap.add_argument('--jobs', type=int, default=3); ap.add_argument('--quality', default='medium')
    ap.add_argument('--work', default=str(Path(tempfile.gettempdir()) / 'noctis_oai'))
    a = ap.parse_args()
    if a.cmd == 'cost': print(round(spent(work_dir(a)), 3), 'USD'); return
    if a.cmd == 'apply': apply(a); return
    if a.cmd == 'edit':
        if 'OPENAI_API_KEY' not in os.environ: sys.exit('set OPENAI_API_KEY in the environment')
        edit(a)
    if a.cmd == 'gen':
        if 'OPENAI_API_KEY' not in os.environ: sys.exit('set OPENAI_API_KEY in the environment')
        gen(a)
    post(a) if a.cmd in ('post', 'edit') else None

if __name__ == '__main__': main()
