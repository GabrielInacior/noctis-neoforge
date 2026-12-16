"""Before and after plan images for the round 11 passes (town_access.py, spawn_rooms.py).

    python tools/round11_images.py <before-dir> <id> [<id> ...]

<before-dir> holds copies of the templates as they were before the pass, with the same layout as `src/main/resources/data/noctis/structure`
(`<id>.nbt` and `towns/<id>/<piece>.nbt`). For every template of <id> that differs, the bounding box of the changed blocks is drawn top-down on the
lowest and the highest changed storey, before on the left and after on the right, with `tools/plan_view.py`. One PNG per id:
`docs/gallery/interiors-<id>-round11.png`. Cells are 10 px; a caption names the piece, the storeys and the number of changed blocks.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_view as PV  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/gallery'
S = PV.S


def named(path):
    grid, names, props = PV.load(path)
    return grid, names, props


def changed(a, b):
    ga, na, pa = a
    gb, nb_, pb = b
    sx = min(ga.shape[0], gb.shape[0])
    sy = min(ga.shape[1], gb.shape[1])
    sz = min(ga.shape[2], gb.shape[2])
    ka = np.array([f'{n}{sorted(p.items())}' for n, p in zip(na, pa)] + ['air'])
    kb = np.array([f'{n}{sorted(p.items())}' for n, p in zip(nb_, pb)] + ['air'])
    A = ka[np.where(ga[:sx, :sy, :sz] < 0, len(na), ga[:sx, :sy, :sz])]
    B = kb[np.where(gb[:sx, :sy, :sz] < 0, len(nb_), gb[:sx, :sy, :sz])]
    return np.argwhere(A != B)


def panel(path, y, crop, title):
    tmp = ROOT / 'build' / 'r11_tmp.png'
    tmp.parent.mkdir(exist_ok=True)
    PV.render(path, y, tmp, crop)
    img = Image.open(tmp).convert('RGB')
    cap = Image.new('RGB', (img.width, 16), (30, 30, 36))
    ImageDraw.Draw(cap).text((3, 2), title, fill=(230, 230, 230))
    out = Image.new('RGB', (img.width, img.height + 16))
    out.paste(cap, (0, 0))
    out.paste(img, (0, 16))
    return out


def main():
    before = Path(sys.argv[1])
    ids = sys.argv[2:]
    for sid in ids:
        files = [Path(sid + '.nbt')] + [p.relative_to(S) for p in sorted((S / 'towns' / sid).glob('*.nbt'))]
        rows = []
        for rel in files:
            after_p, before_p = S / rel, before / rel
            if not after_p.exists() or not before_p.exists():
                continue
            if after_p.read_bytes() == before_p.read_bytes():
                continue
            diff = changed(named(before_p), named(after_p))
            if not len(diff):
                continue
            x1, y1, z1 = diff.min(axis=0)
            x2, y2, z2 = diff.max(axis=0)
            if x2 - x1 > 44 or z2 - z1 > 44:                                  # two or more separate fixes: keep the cluster round the first change
                keep = diff[(abs(diff[:, 0] - diff[0, 0]) < 22) & (abs(diff[:, 2] - diff[0, 2]) < 22)]
                x1, y1, z1 = keep.min(axis=0)
                x2, y2, z2 = keep.max(axis=0)
            crop = (max(0, x1 - 4), max(0, z1 - 4), x2 + 4, z2 + 4)
            ylo, yhi = max(0, int(y1) - 1), max(0, int(y2) - 2)
            levels = [ylo] if yhi - ylo < 2 else [ylo, yhi]
            tiles = []
            for lv in levels:
                tiles.append(panel(before_p, lv, crop, f'BEFORE {rel.stem} floor y{lv}'))
                tiles.append(panel(after_p, lv, crop, f'AFTER  {rel.stem} floor y{lv} ({len(diff)} blocks changed)'))
            w = sum(t.width for t in tiles[:2]) + 8
            h = max(t.height for t in tiles[:2])
            for i in range(0, len(tiles), 2):
                row = Image.new('RGB', (w, max(tiles[i].height, tiles[i + 1].height)), (10, 10, 12))
                row.paste(tiles[i], (0, 0))
                row.paste(tiles[i + 1], (tiles[i].width + 8, 0))
                rows.append(row)
        if not rows:
            print(sid, 'no change')
            continue
        W = max(r.width for r in rows)
        H = sum(r.height for r in rows) + 6 * len(rows)
        sheet = Image.new('RGB', (W, H), (10, 10, 12))
        y = 0
        for r in rows:
            sheet.paste(r, (0, y))
            y += r.height + 6
        if sheet.width > 2400:
            sheet = sheet.resize((2400, int(sheet.height * 2400 / sheet.width)), Image.NEAREST)
        OUT.mkdir(parents=True, exist_ok=True)
        p = OUT / f'interiors-{sid}-round11.png'
        sheet.save(p)
        print(p, sheet.size)


if __name__ == '__main__':
    main()
