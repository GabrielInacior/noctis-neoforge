"""Contact sheets of the spell captures (docs/POWERS.md, docs/TOOLS.md): labelled frames, 3 columns, quantised so each PNG stays small.

  python tools/spell_sheet.py SHOTS_DIR OUT.png "label=file" ["label=file" ...] [--cols 3] [--w 640]

Each "label=file" is the caption drawn on the frame and the screenshot (without .png) in SHOTS_DIR, for example
  python tools/spell_sheet.py run/screenshots docs/gallery/spells-arts-a.png "Blood Bolt=showcase_spells_art_blood_bolt" ...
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

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    cols = int(sys.argv[sys.argv.index('--cols') + 1]) if '--cols' in sys.argv else 3
    w = int(sys.argv[sys.argv.index('--w') + 1]) if '--w' in sys.argv else 640
    for flag in ('--cols', '--w'):
        if flag in sys.argv:
            args.remove(sys.argv[sys.argv.index(flag) + 1])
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
