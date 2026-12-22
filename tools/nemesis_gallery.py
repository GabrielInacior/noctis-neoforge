"""Puts the captures of -PnoctisShowcase=looks beside the description the game gave for each (docs/gallery/looks-*.png).

    python tools/nemesis_gallery.py build/client.log          (screenshots are read from run/screenshots)
"""
import io
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / 'run/screenshots'
OUT = ROOT / 'docs/gallery'
CW, CH, TH = 260, 320, 96  # a cell: the picture, then the words


def font(size):
    for f in ('C:/Windows/Fonts/segoeui.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def crop(name, box=(0.26, 0.0, 0.74, 1.0), size=(CW, CH)):
    im = Image.open(SHOTS / f'showcase_look_{name}.png').convert('RGB')
    w, h = im.size
    bw, bh = (box[2] - box[0]) * w, (box[3] - box[1]) * h
    want = size[0] / size[1]
    cx, cy = (box[0] + box[2]) / 2 * w, (box[1] + box[3]) / 2 * h
    if bw / bh > want:
        bh = bw / want
    else:
        bw = bh * want
    return im.crop((int(cx - bw / 2), int(cy - bh / 2), int(cx + bw / 2), int(cy + bh / 2))).resize(size, Image.LANCZOS)


def sheet(cells, cols, path):
    rows = (len(cells) + cols - 1) // cols
    im = Image.new('RGB', (cols * CW, rows * (CH + TH)), (24, 22, 26))
    d = ImageDraw.Draw(im)
    for i, (pic, lines) in enumerate(cells):
        x, y = i % cols * CW, i // cols * (CH + TH)
        im.paste(pic, (x, y))
        ty = y + CH + 2
        for n, line in enumerate(lines):
            for part in textwrap.wrap(line, 44):
                if ty < y + CH + TH - 11:
                    d.text((x + 5, ty), part, font=font(12), fill=(240, 224, 180) if n == 0 else (214, 210, 218))
                    ty += 13
    OUT.mkdir(parents=True, exist_ok=True)
    scale, colours = 1.0, 256
    while True:
        small = im if scale == 1 else im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        buf = io.BytesIO()
        small.quantize(colours, method=Image.MEDIANCUT, dither=Image.NONE).save(buf, 'PNG', optimize=True)
        if buf.tell() < 590_000:
            break
        if colours > 96:
            colours -= 40
        else:
            scale *= .93
    path.write_bytes(buf.getvalue())
    print(path.name, small.size, buf.tell())


# what the scripts say of each voice (tools/dialogue_src CAST), shortened to what a body can show
VOICES = {
    'wenna': 'keeps the last road lamps; brisk, dry, very tired', 'bellamy': 'blood merchant, honeyed salesman',
    'lucan': 'your sire; patient, witty and tired', 'calliope': 'dry, pedantic archivist with a ledger',
    'ottoline': 'seneschal, perfect courtesy', 'ulf': 'counts on notched sticks, trader',
    'sigrun': 'rough mentor who lost a litter to silver', 'aud': 'herbalist, hiding the moon madness',
    'brenna': 'stoic packleader, quotes the Law', 'anselm': 'nitpicking quartermaster with a ledger',
    'edric': 'gruff drill-master, lost two fingers', 'cecily': 'gentle apothecary, clinical and bright',
    'helena': 'inquisitor who pours her own tea', 'beatrix': 'captain, clipped orders',
    'isaure': 'bladewright, forges keys into thorn brooches', 'fenwick': 'gleeful hemomancer and alchemist',
    'verbena': 'noble; rose-rot is turning her to petals', 'thaddeus': 'quiet merchant, writes prices on glass',
    'isidor': 'bladewright losing his hands', 'orsolya': 'dowager, slow, old',
    'pell': 'nervous candle-seller', 'kethra': 'forgemistress, spits in the coals',
    'cormac': 'archivist who burns names into ashbooks', 'tallow': 'relic hawker with a sack and a cough',
    'hush': 'seer who never speaks, writes in frost', 'skarn': 'packleader who bangs a bone on the table',
    'roland': 'armorer who measures by weight', 'gideon': 'confessor with a locked book',
    'sabine': 'abbess, gentle and stubborn', 'eirik': 'jolly mead-brewer', 'gunnhild': 'skald',
    'ragnvald': 'booming jarl, swears by the axe of his father',
}


def main():
    told = {}
    for line in Path(sys.argv[1]).read_text(encoding='utf-8', errors='replace').splitlines():
        if 'NOCTIS LOOK ' in line:
            f = line.split('NOCTIS LOOK ', 1)[1].split('|')
            told[f[0]] = [f[1], 'Weapon: ' + f[2], 'Style: ' + f[3]] + (['Scars: ' + f[4]] if f[4] else []) + ([f[5].strip(', ')] if f[5] else [])
    for b, name in enumerate(('houses', 'packs', 'orders')):
        sheet([(crop(f'w{b}_{w}'), told[f'w{b}_{w}']) for w in range(10)], 5, OUT / f'looks-{name}.png')
    marks = []
    for b in range(3):
        marks += [(crop(f'all{b}'), told[f'all{b}']), (crop(f'back{b}'), told[f'back{b}'])]
    sheet(marks, 6, OUT / 'looks-marks.png')
    names = {}
    for line in Path(sys.argv[1]).read_text(encoding='utf-8', errors='replace').splitlines():
        if 'NOCTIS VOICE ' in line:
            slug, who = line.split('NOCTIS VOICE ', 1)[1].strip().split('|')
            names[slug] = who
    voices = [(crop(f'voice_{s}'), [names[s], VOICES.get(s, '')]) for s in names]
    half = (len(voices) + 1) // 2
    sheet(voices[:half], 8, OUT / 'looks-voices-1.png')
    sheet(voices[half:], 8, OUT / 'looks-voices-2.png')
    hits = [(crop(n, (0.25, 0.03, 0.75, 0.99)), [told[n][0], told[n][1], 'mid-blow']) for n in
            ('hit0_0', 'hit0_3', 'hit0_6', 'hit1_0', 'hit1_4', 'hit1_7', 'hit2_0', 'hit2_2')]
    sheet(hits, 4, OUT / 'looks-blows.png')


if __name__ == '__main__':
    main()
