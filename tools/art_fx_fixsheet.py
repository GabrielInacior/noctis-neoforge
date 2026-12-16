"""Before / after contact sheets of the art FX fix pass (docs/ART_FX.md, "Fix pass").

    python tools/art_fx_fixsheet.py bolts [--before DIR]   writes docs/gallery/art-fx-fix-bolts.png

DIR holds a snapshot of the old files (DIR/rigs/afx_*.json and DIR/tex/afx_*.png and *_glow.png). Without it only the "after"
columns are drawn. The "after" side is read from the rigs and textures that are in the repository, so the sheet shows exactly
what the game loads. Per prop: three views (three-quarter, side, from above) before and after, then a 1x row of the new props
beside a vanilla player (the size they have at 16 px a block), and a table of the real box sizes (the head width in px).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import forms as F  # noqa: E402

ROOT = HERE.parent
A = ROOT / 'src/main/resources/assets/noctis'

GROUPS = {
    'bolts': ['vesper_rapier', 'thornhide_thorn_dart', 'moonhowl_star_shard', 'bjorn_spear', 'bjorn_axe',
              'frost_ice_lance', 'dawn_light_lance', 'nightblade_dart', 'nightblade_dagger', 'lilin_blood_drop', 'bloodmaw_war_chain',
              'arcanum_flask', 'strigoi_plague_bat'],
    'guns': ['gunwarden_bullet', 'gunwarden_muzzle_flash', 'gunwarden_impact', 'gunwarden_blast', 'gunwarden_stave'],
    'fall': ['arcanum_star', 'frost_boulder', 'frost_rime_ring', 'gunwarden_caltrops', 'nightblade_shade_ring'],
    'rings': ['dawn_sun_circle', 'moonhowl_paw_glyph', 'moonhowl_moon_ring', 'bjorn_bear_paw', 'lilin_hex_glyph', 'vesper_blood_pool',
              'arcanum_glyph_circle'],
    'pillars': ['dawn_smite_pillar', 'dawn_embers'],
    'pact': ['pact_vampire_soul', 'pact_vampire_lance', 'pact_werewolf_root', 'pact_werewolf_hide',
             'pact_hunter_smoke', 'pact_hunter_jaw', 'pact_hunter_jaw_closed', 'pact_hunter_hook', 'pact_hunter_bolt',
             'pact_hunter_flask', 'pact_hunter_stake'],
    'pacttall': ['pact_vampire_mist', 'pact_werewolf_howl', 'pact_werewolf_bolt'],
    'pactrings': ['pact_vampire_nova', 'pact_vampire_bite', 'pact_werewolf_paw', 'pact_werewolf_quake', 'pact_werewolf_rime', 'pact_hunter_seal'],
}

S, SIZE, GROUND = 4, (76, 70), 56
TALL = {'pillars', 'pacttall'}   # props up to 8 blocks high: a taller canvas at a smaller scale
VIEWS = ((-32, 12), (90, 0), (24, 50))
BG = (116, 116, 124, 255)


def load(key, base):
    rid = f'afx_{key}'
    if base is None:
        rp, tp = A / 'rigs' / f'{rid}.json', A / 'textures/entity' / f'{rid}.png'
    else:
        rp, tp = base / 'rigs' / f'{rid}.json', base / 'tex' / f'{rid}.png'
    if not rp.exists() or not tp.exists():
        return None
    gp = tp.with_name(tp.stem + '_glow.png')
    return json.loads(rp.read_text()), Image.open(tp).convert('RGBA'), Image.open(gp).convert('RGBA') if gp.exists() else None


def views(asset, label=''):
    out = []
    for yaw, pitch in VIEWS:
        if asset is None:
            im = Image.new('RGBA', (SIZE[0] * S, SIZE[1] * S), (0, 0, 0, 0))
        else:
            rig, tex, glow = asset
            im = F.render(rig, tex, F.pose(rig, None, 0.), yaw=yaw, pitch=pitch, S=S, glow=glow, size=SIZE, ground=GROUND)
        bg = Image.new('RGBA', im.size, BG)
        bg.alpha_composite(im)
        out.append(bg)
    return out


def extent(asset):
    """Bounding box of all cuboids in px: (width x, height up, length z)."""
    rig = asset[0]
    pos = {'root': (0., 0., 0.)}
    lo, hi = [1e9] * 3, [-1e9] * 3
    for p in rig['parts']:
        pp = pos[p['parent']]
        o = tuple(pp[i] + p['pivot'][i] for i in range(3))
        pos[p['name']] = o
        for (u, v, x, y, z, w, h, d) in p['boxes']:
            for i, (a, b) in enumerate(((o[0] + x, o[0] + x + w), (-(o[1] + y + h), -(o[1] + y)), (o[2] + z, o[2] + z + d))):
                lo[i], hi[i] = min(lo[i], a), max(hi[i], b)
    return tuple(round(hi[i] - lo[i]) for i in range(3))


def main(argv):
    global S, SIZE, GROUND
    name = argv[0]
    if name in TALL:
        S, SIZE, GROUND = 3, (76, 134), 126
    before = Path(argv[argv.index('--before') + 1]) if '--before' in argv else None
    font = ImageFont.load_default(size=18)
    small = ImageFont.load_default(size=13)
    keys = [k for k in GROUPS[name] if load(k, None)]
    tw, th = SIZE[0] * S, SIZE[1] * S
    cols = 6 if before else 3
    W = cols * (tw + 4)
    rows = []
    strip = []
    for key in keys:
        new = load(key, None)
        old = load(key, before) if before else None
        tiles = (views(old) if before else []) + views(new)
        row = Image.new('RGBA', (W, th + 4), (24, 22, 28, 255))
        x = 0
        for t in tiles:
            row.paste(t, (x, 0))
            x += tw + 4
        d = ImageDraw.Draw(row)
        e = extent(new)
        d.text((8, 4), key, fill=(255, 255, 255, 255), font=font)
        d.text((8, 26), f'now {e[0]} x {e[1]} x {e[2]} px (w x h x length)', fill=(255, 230, 160, 255), font=small)
        if old:
            e0 = extent(old)
            d.text((8, 42), f'was {e0[0]} x {e0[1]} x {e0[2]} px', fill=(200, 200, 210, 255), font=small)
            d.text((tw * 3 + 20, 4), 'after', fill=(160, 255, 170, 255), font=font)
            d.text((8, th - 20), 'before', fill=(255, 160, 160, 255), font=small)
        rows.append(row)
        strip.append(new)
    steve = F.render(F.STEVE, F.STEVE_TEX, {}, yaw=-32, pitch=12, S=1, size=(44, 46), ground=40, k=.9375)
    cells = []
    c = Image.new('RGBA', (44, 46), (139, 139, 139, 255))
    c.alpha_composite(steve)
    cells.append(c)
    for new in strip:
        rig, tex, glow = new
        im = F.render(rig, tex, F.pose(rig, None, 0.), yaw=-32, pitch=12, S=1, glow=glow, size=(44, 46), ground=40)
        c = Image.new('RGBA', (44, 46), (139, 139, 139, 255))
        c.alpha_composite(im)
        cells.append(c)
    line = Image.new('RGBA', (sum(c.width + 4 for c in cells), 46), (139, 139, 139, 255))
    x = 0
    for c in cells:
        line.paste(c, (x, 0))
        x += c.width + 4
    big = line.resize((line.width * 3, line.height * 3), Image.NEAREST)
    out = Image.new('RGBA', (max(W, big.width + 12), sum(r.height for r in rows) + big.height + 14), (24, 22, 28, 255))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    out.paste(big, (6, y + 6))
    dst = ROOT / 'docs/gallery' / f'art-fx-fix-{name}.png'
    if '--out' in argv:
        dst = Path(argv[argv.index('--out') + 1])
    out.save(dst)
    print(dst, out.size)


if __name__ == '__main__':
    main(sys.argv[1:])
