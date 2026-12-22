"""Contact sheets of the spell captures (docs/POWERS.md, docs/TOOLS.md): labelled frames, 3 columns, quantised so each PNG stays small.

  python tools/spell_sheet.py SHOTS_DIR OUT.png "label=file" ["label=file" ...] [--cols 3] [--w 640]
  python tools/spell_sheet.py SHOTS_DIR OUT.png --strip [--frames 2,4,7,11,16,24] [--crop x0,y0,x1,y1] [--w 300] "label=prefix" ...

Each "label=file" is the caption drawn on the frame and the screenshot (without .png) in SHOTS_DIR, for example
  python tools/spell_sheet.py run/screenshots docs/gallery/spells-arts-a.png "Blood Bolt=showcase_spells_art_blood_bolt" ...
Strip mode: one row a spell, one cell a frame (a still cannot show a trail). "label=prefix" reads SHOTS_DIR/showcase_<prefix>_f<tick>.png for every
tick of --frames (the sequence of SpellShowcase) and crops each to --crop (fractions of the frame: the middle where the spell is, default
0.18,0.10,0.82,0.86); the tick is written in the corner of each cell. Missing frames are left dark.
The shots come from  ./gradlew.bat runClient -PnoctisPreview -PnoctisShowcase=spells  (src/preview/java/br/noctis/SpellShowcase.java).
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def font(size):
    for n in ('arialbd.ttf', 'DejaVuSans-Bold.ttf', 'arial.ttf'):
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()

def strip(src, out, items, frames, crop, w):
    """One row a spell, one cell a frame, cropped to where the spell is."""
    cells = []
    f = font(max(12, w // 16))
    for label, prefix in (it.split('=', 1) for it in items):
        row = []
        for t in frames:
            path = src / ('showcase_%s_f%d.png' % (prefix, t))
            if not path.exists():
                row.append(None)
                continue
            im = Image.open(path).convert('RGB')
            x0, y0, x1, y1 = (int(c * d) for c, d in zip(crop, (im.width, im.height, im.width, im.height)))
            im = im.crop((x0, y0, x1, y1))
            row.append(im.resize((w, round(im.height * w / im.width)), Image.LANCZOS))
        cells.append((label, row))
    h = max((im.height for _, row in cells for im in row if im), default=w)
    sheet = Image.new('RGB', (len(frames) * w, len(cells) * h), (8, 8, 12))
    d = ImageDraw.Draw(sheet)
    for r, (label, row) in enumerate(cells):
        for c, im in enumerate(row):
            x, y = c * w, r * h
            if im:
                sheet.paste(im, (x, y))
            d.rectangle([x, y, x + w - 1, y + h - 1], outline=(30, 30, 40))
            d.text((x + w - 6 - d.textlength('t+%d' % frames[c], font=f), y + h - 6 - f.size), 't+%d' % frames[c], fill=(150, 150, 170), font=f)
        tw = d.textlength(label, font=f)
        d.rectangle([4, r * h + 4, 16 + tw, r * h + 10 + f.size], fill=(0, 0, 0))
        d.text((10, r * h + 6), label, fill=(240, 220, 160), font=f)
    q = sheet.quantize(colors=96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q.save(out, optimize=True)
    print('%s: %d spells x %d frames, %d KB' % (out, len(cells), len(frames), out.stat().st_size // 1024))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    cols = int(sys.argv[sys.argv.index('--cols') + 1]) if '--cols' in sys.argv else 3
    w = int(sys.argv[sys.argv.index('--w') + 1]) if '--w' in sys.argv else (300 if '--strip' in sys.argv else 640)
    frames = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')] if '--frames' in sys.argv else [2, 4, 7, 11, 16, 24]
    crop = [float(x) for x in sys.argv[sys.argv.index('--crop') + 1].split(',')] if '--crop' in sys.argv else [.18, .10, .82, .86]
    for flag in ('--cols', '--w', '--frames', '--crop'):
        if flag in sys.argv:
            args.remove(sys.argv[sys.argv.index(flag) + 1])
    if '--strip' in sys.argv:
        strip(Path(args[0]), Path(args[1]), args[2:], frames, crop, w)
        return
    src, out, items = Path(args[0]), Path(args[1]), args[2:]
    frames = []
    for it in items:
        label, name = it.split('=', 1)
        im = Image.open(src / (name + '.png')).convert('RGB')
        h = round(im.height * w / im.width)
        frames.append((label, im.resize((w, h), Image.LANCZOS)))
    h = frames[0][1].height
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * w, rows * h), (8, 8, 12))
    f = font(max(14, w // 30))
    for i, (label, im) in enumerate(frames):
        x, y = (i % cols) * w, (i // cols) * h
        sheet.paste(im, (x, y))
        d = ImageDraw.Draw(sheet)
        tw = d.textlength(label, font=f)
        d.rectangle([x + 6, y + 6, x + 18 + tw, y + 12 + f.size + 4], fill=(0, 0, 0))
        d.text((x + 12, y + 8), label, fill=(240, 220, 160), font=f)
        d.rectangle([x, y, x + w - 1, y + h - 1], outline=(30, 30, 40))
    q = sheet.quantize(colors=96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q.save(out, optimize=True)
    print('%s: %d frames, %d KB' % (out, len(frames), out.stat().st_size // 1024))

if __name__ == '__main__':
    main()
