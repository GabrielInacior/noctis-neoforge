"""Cuts the illustrations of the in-game Guide out of docs/gallery.

  python tools/guide_images.py          rebuild every picture listed in SHOTS
  python tools/guide_images.py --list   print the table (name, source, crop, size)

Every picture is a crop of a gallery sheet (or an in-game capture), scaled to at most 512 px wide and
palette-quantised, so each file stays well under 1 MB. They are written to
src/main/resources/assets/noctis/textures/gui/guide/<name>.png and used by `img:` lines of the guide
sources (tools/guide_src). A page that names a picture that does not exist shows an intentional
placeholder card, and tools/guide_build.py lists it in docs/GUIDE_SHOTS.md.
Needs Pillow only. Does not touch any generator or NBT."""
from pathlib import Path
import sys
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GALLERY = ROOT / 'docs' / 'gallery'
OUT = ROOT / 'src/main/resources/assets/noctis/textures/gui/guide'

# name: (gallery file, crop box (l, t, r, b) in source pixels or None, target width)
SHOTS = {
    'blood_web': ('showcase_web.png', None, 480),
    'web_trees': ('ui-web-0.3.png', None, 512),
    'hud_vampire': ('hud1.png', None, 480),
    'quick_wheel': ('wheel1.png', None, 480),
    'art_library': ('arts1.png', None, 480),
    'bloodline_screens': ('menus-ingame-0.3.png', None, 512),
    'bosses_sheet': ('bosses-0.3.png', None, 512),
    'fiends_sheet': ('fiends-0.3.png', (0, 0, 2496, 1561), 512),
    'limiar_fiends': ('limiar-fiends-0.3.png', None, 480),
    'limiar_surface': ('limiar-ingame-natural-0.3.png', None, 480),
    'limiar_sites': ('limiar-structures-0.3.png', None, 480),
    'tiers': ('tiers-0.3.png', None, 512),
    'ores': ('ores-0.3.png', (0, 0, 1450, 1454), 480),
    'alchemy': ('alchemy-0.3.png', (0, 0, 1068, 760), 480),
    'coffins': ('coffins-0.3.png', (0, 0, 1362, 1250), 400),
    'cathedral': ('cathedral.png', None, 480),
    'vesper_town': ('town1.png', None, 480),
    'castles': ('castles-rebuilt-ingame-0.3.png', None, 480),
    'streets_vesper': ('streets-vesper-ingame-0.3.png', None, 440),
    'interiors': ('interiors-ingame-0.3.png', None, 440),
    'gehena_views': ('gehena-ingame-0.3.png', None, 512),
    'gehena_cities': ('gehena-cities-0.3.png', None, 440),
    'gehena_gate': ('gehena-gate-0.3.png', (0, 0, 1118, 330), 512),
    'structures_overworld': ('structures-overworld-0.3.png', None, 512),
    'structures_gehena': ('structures-gehena-0.3.png', None, 512),
    'structures_nether_end': ('structures-nether-end-0.3.png', None, 512),
    'hall': ('hall2-heart.png', None, 480),
    'forms': ('forms-ingame-0.3.png', None, 400),
    'art_fx_vesper': ('artfx-ingame-vesper.png', (0, 0, 1440, 1100), 400),
    'art_fx_night': ('nightblade-0.3.png', None, 480),
    'allies': ('allies-0.3.png', None, 512),
    'gear': ('gear-ingame-0.3.png', None, 440),
    'armory': ('armory-0.3.png', None, 400),
    'curios': ('curios-0.3.png', None, 512),
    'estate': ('estate-0.3.png', None, 512),
    'decor': ('decor-0.3.png', (0, 0, 1200, 900), 420),
    'shields': ('shields-0.3.png', None, 480),
    'gehena_blocks': ('gehena-blocks-0.3.png', (0, 0, 1460, 1000), 480),
    'gehena_flora': ('gehena-flora-0.3.png', (0, 0, 1708, 1000), 480),
    'hud_icons': ('hud-icons-0.3.png', None, 512),
    'screens': ('screens-ingame-0.3.png', None, 512),
    'jei': ('jei-0.3.png', None, 480),
    'journey': ('journey.png', None, 480),
    'bjornheim': ('bjornheim-0.3.png', (0, 0, 2028, 1500), 400),
    'townsfolk': ('townsfolk-0.3.png', (0, 0, 1490, 1000), 440),
}


def build(name, spec):
    src, box, width = spec
    path = GALLERY / src
    if not path.exists():
        print('missing source', src)
        return None
    im = Image.open(path).convert('RGB')
    if box:
        im = im.crop(box)
    if im.width > width:
        im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
    q = im.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / (name + '.png')
    q.save(out, optimize=True)
    return out


def main():
    if '--list' in sys.argv:
        for n, s in SHOTS.items():
            print(n, s)
        return
    total = 0
    for n, s in SHOTS.items():
        out = build(n, s)
        if out:
            size = out.stat().st_size
            total += size
            im = Image.open(out)
            print('%-22s %4dx%-4d %5d KB' % (n, im.width, im.height, size // 1024))
            if size > 1000 * 1024:
                raise SystemExit('%s is over 1 MB' % n)
    print('total %.1f MB' % (total / 1e6))


if __name__ == '__main__':
    main()
