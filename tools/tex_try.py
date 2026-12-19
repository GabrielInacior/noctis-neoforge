"""Quick review strip for work in progress: arrays (or vanilla names) as a row of 4x4 walls at 3x, a 1x tile and an 8x tile.
    from tex_try import strip; strip(OUT, [("label", rgb_or_vanilla_name), ...])"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex_sheet as T


def _img(v):
    if isinstance(v, str):
        return T.vanilla(v) if not (T.M.OURS / f"{v}.png").exists() else T.after(v)
    a = np.asarray(v, np.uint8)
    return Image.fromarray(a).convert("RGBA")


def strip(out, items, wall=3, cols=None):
    cols = cols or len(items)
    rows = (len(items) + cols - 1) // cols
    cw, ch = 16 * 4 * wall + 8, 16 * 4 * wall + 14
    img = Image.new("RGB", (cols * cw, rows * ch), (40, 40, 44))
    d = ImageDraw.Draw(img)
    for i, (lab, v) in enumerate(items):
        im = _img(v)
        x, y = (i % cols) * cw, (i // cols) * ch
        d.text((x + 2, y + 1), str(lab)[:34], fill=(255, 255, 255))
        img.paste(T.flat(im, wall, 4), (x, y + 12))
    img.save(out)
