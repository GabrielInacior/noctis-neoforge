"""Ores of the two realms (20/12/2026, docs/ORES.md): the VANILLA ore, vein for vein, on the realm's own rock.

    python tools/tex_realm_ores2.py [--jar CLIENT.jar] [name ...]   write textures/block/<ore>.png (+ _s, + _glow, _glow_s for the glowing ones, + _on for redstone)
    python tools/tex_realm_ores2.py --sheet OUT.png [--jar CLIENT.jar]   comparison sheet: vanilla ore | ours | ours in a wall of the host rock | 3x3 of ours
    python tools/tex_realm_ores2.py --list

Owner order (20/12/2026, binding): "for the ores use the same texture of the ore, for example gold, just change the stone in the background".
So there is no drawing here.  Per ore the generator

  1. reads the vanilla ore face from the Minecraft client jar (`stone` family for the Limiar, `deepslate_` family for Gehena, whose rock is the
     dark one; the three Noctis pact minerals use the mod's own Overworld faces, which are the only twin they have),
  2. finds the ORE pixels: the vanilla ore faces carry their own repainted rock, so the rock cannot be got by subtraction; instead the ore is what
     is not rock-like (colour saturation above the rock's for gold, diamond, emerald, lapis, redstone, copper, iron and the pact minerals; for coal,
     which has no colour, the dark lumps, found on the stone face and reused on the deepslate one, where the vein is the same),
  3. keeps the exact vanilla colour of every ore pixel and darkens the rock pixels that touch the vein by the same ratio vanilla's own edge
     pixels have (the one-pixel shadow ring vanilla paints around a vein),
  4. puts them on the REAL texture of the realm's main underground rock, read from the block file (`abyssal_slate.png`, `gloamstone.png`),
     unrolled and untouched, so the ore tile is the rock beside it with a vein in it and there is no tile seam.

The glow layer (`<ore>_glow.png`, the second element of the model, drawn full bright) is the brightest 45 percent of the ore pixels for the 13 ores
whose block model has one (`GLOWS` in realm_ores.py).  The lit redstone faces (`_on`) are the same vein one step brighter, a red tint on the rock
around it and every ore pixel on the glow layer.  `TONE` changes the value of the ore pixels (shape and hue untouched) where the vein would vanish on
the dark rock (coal on Gehena slate).

Run after every generator that writes `abyssal_slate.png`, `gloamstone.png`, `bloodstone_ore.png`, `moonsteel_ore.png`, `sunstone_ore.png`
(generate.py runs it with the rest of the texture tail).  Deterministic: no random numbers.
"""
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
BLOCK = ROOT / 'src/main/resources/assets/noctis/textures/block'
HOSTS = {'gehena': 'abyssal_slate', 'limiar': 'gloamstone'}
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = N4 + ((1, 1), (-1, -1), (1, -1), (-1, 1))
GLOW_SHARE = .45
SAT_ORE = 9          # saturation (max - min of the channels) above the rock's: the stone faces have 0, the deepslate ones up to 8
COAL_LUM = 72        # coal lumps on the stone face are at most this bright (the stone rock is 104 or more, the dark ring 92)

# ore -> (realm, vanilla source: a client-jar block name or a mod face, kind)
SPEC = {
    'abyssal_coal_ore': ('gehena', 'coal'), 'abyssal_copper_ore': ('gehena', 'copper'), 'abyssal_iron_ore': ('gehena', 'iron'),
    'abyssal_gold_ore': ('gehena', 'gold'), 'abyssal_redstone_ore': ('gehena', 'redstone'), 'abyssal_lapis_ore': ('gehena', 'lapis'),
    'abyssal_diamond_ore': ('gehena', 'diamond'), 'abyssal_emerald_ore': ('gehena', 'emerald'),
    'gloam_coal_ore': ('limiar', 'coal'), 'gloam_copper_ore': ('limiar', 'copper'), 'spirit_iron_ore': ('limiar', 'iron'),
    'frostgold_ore': ('limiar', 'gold'), 'moonlit_redstone_ore': ('limiar', 'redstone'), 'silverroot_lapis_ore': ('limiar', 'lapis'),
    'silverroot_diamond_ore': ('limiar', 'diamond'), 'cliff_emerald_ore': ('limiar', 'emerald'),
    'gloam_bloodstone_ore': ('limiar', 'bloodstone'), 'gloam_moonsteel_ore': ('limiar', 'moonsteel'), 'gloam_sunstone_ore': ('limiar', 'sunstone'),
}
NAMES = list(SPEC)
MOD_KINDS = ('bloodstone', 'moonsteel', 'sunstone')     # no vanilla twin: the mod's own Overworld face is the vein
GLOWING = {'abyssal_coal_ore', 'abyssal_gold_ore', 'abyssal_redstone_ore', 'abyssal_lapis_ore', 'abyssal_diamond_ore', 'abyssal_emerald_ore',
           'spirit_iron_ore', 'moonlit_redstone_ore', 'silverroot_lapis_ore', 'silverroot_diamond_ore', 'cliff_emerald_ore',
           'gloam_moonsteel_ore', 'gloam_sunstone_ore'}
LIT = {'abyssal_redstone_ore', 'moonlit_redstone_ore'}
# value change of the ore pixels, only where the vein would be lost on the rock (shape and hue are the vanilla ones): (luminance split, multiplier
# below it, multiplier above it).  Coal on Gehena slate: vanilla's deepslate coal is almost as dark as the slate, so the lumps go darker and the
# few light pixels of the lumps a little lighter.
TONE = {'abyssal_coal_ore': (60, .5, 1.25)}

JARS = [os.environ.get('NOCTIS_CLIENT_JAR', ''),
        str(Path.home() / '.gradle/caches/neoformruntime/artifacts/minecraft_26.1.2_client.jar'),
        str(ROOT / 'build/moddev/artifacts/minecraft-patched-26.1.2.130-merged.jar'),
        str(Path.home() / '.gradle/caches/neoformruntime/artifacts/minecraft_26.1_client.jar'),
        str(Path.home() / 'AppData/Roaming/PrismLauncher/libraries/com/mojang/minecraft/26.1/minecraft-26.1-client.jar')]


def open_jar(arg=None):
    for j in ([arg] if arg else []) + JARS:
        if j and Path(j).is_file():
            return zipfile.ZipFile(j)
    return None


def vanilla(jar, name):
    import io
    return np.asarray(Image.open(io.BytesIO(jar.read(f'assets/minecraft/textures/block/{name}.png'))).convert('RGB')).astype(int)


def mod_face(name):
    return np.asarray(Image.open(BLOCK / f'{name}.png').convert('RGB')).astype(int)


def source(jar, kind, realm):
    """(stone face, the face the ore pixels' colours come from) of one ore kind: stone for the Limiar, deepslate_ for Gehena."""
    if kind in MOD_KINDS:
        return mod_face(f'{kind}_ore'), mod_face(f'{kind}_ore')
    st = vanilla(jar, f'{kind}_ore')
    return st, (vanilla(jar, f'deepslate_{kind}_ore') if realm == 'gehena' else st)


def lum(a):
    return a.mean(axis=-1)


def sat(a):
    return a.max(axis=-1) - a.min(axis=-1)


def ore_mask(kind, stone, face):
    """True on the vein pixels.  Coal has no colour: the lumps are the dark pixels of the STONE face (position reused on the deepslate face)."""
    if kind == 'coal':
        return lum(stone) <= COAL_LUM
    return sat(face) > SAT_ORE


def halo(mask, stone):
    """Rock pixels that touch the vein and that vanilla paints darker (its one-pixel shadow ring): position -> multiplier (0.70 to 0.92)."""
    rock = lum(stone)[~mask]
    med = float(np.median(rock))
    out = {}
    for y in range(16):
        for x in range(16):
            if mask[y, x]:
                continue
            if not any(0 <= y + dy < 16 and 0 <= x + dx < 16 and mask[y + dy, x + dx] for dx, dy in N8):
                continue
            r = lum(stone)[y, x] / med
            if r < .80:
                out[(x, y)] = min(.92, max(.70, r))
    return out


def host_of(realm):
    return np.asarray(Image.open(BLOCK / (HOSTS[realm] + '.png')).convert('RGB')).astype(float)


def render(name, jar, lit=False):
    realm, kind = SPEC[name]
    stone, face = source(jar, kind, realm)
    mask = ore_mask(kind, stone, face)
    host = host_of(realm)
    img = host.copy()
    for (x, y), f in halo(mask, stone).items():
        img[y, x] = host[y, x] * f
    ore = face.astype(float)
    if lit:   # one step brighter, as a lit ore is
        ore = np.clip(ore * 1.22 + np.array([34., 6., 6.]), 0, 255)
        tint = np.array([255., 58., 42.])
        for y in range(16):
            for x in range(16):
                if not mask[y, x] and any(0 <= y + dy < 16 and 0 <= x + dx < 16 and mask[y + dy, x + dx] for dx, dy in N8):
                    img[y, x] = img[y, x] * .66 + tint * .34
    if name in TONE:
        cut, lo, hi = TONE[name]
        ore = ore * np.where(lum(ore) > cut, hi, lo)[..., None]
    img[mask] = np.clip(ore[mask], 0, 255)
    rgb = np.clip(np.rint(img), 0, 255).astype(np.uint8)
    glow = np.zeros((16, 16, 4), np.uint8)
    if name in GLOWING:
        if lit:
            sel = mask
        else:
            L = lum(ore)
            cut = np.percentile(L[mask], 100 * (1 - GLOW_SHARE))
            sel = mask & (L >= cut)
        glow[sel, :3] = rgb[sel]
        glow[sel, 3] = 255
    return rgb, glow


def companions(glow):
    s = np.zeros((16, 16, 4), np.uint8)
    s[..., 0], s[..., 1] = 120, 10
    gs = np.zeros((16, 16, 4), np.uint8)
    em = glow[..., 3] > 0
    s[..., 3] = np.where(em, 255, 0)
    gs[em] = (120, 10, 0, 255)
    return s, gs


def save_set(stem, rgb, glow):
    Image.fromarray(rgb).convert('RGB').save(BLOCK / f'{stem}.png')
    s, gs = companions(glow)
    Image.fromarray(s).save(BLOCK / f'{stem}_s.png')
    gp = BLOCK / f'{stem}_glow.png'
    if glow[..., 3].any():
        Image.fromarray(glow).save(gp)
        Image.fromarray(gs).save(BLOCK / f'{stem}_glow_s.png')
    else:
        for p in (gp, BLOCK / f'{stem}_glow_s.png'):
            if p.exists():
                p.unlink()


def write(jar, names=None):
    n = 0
    for name in NAMES:
        if names and name not in names:
            continue
        rgb, glow = render(name, jar)
        save_set(name, rgb, glow)
        if name in LIT:
            rgb, glow = render(name, jar, lit=True)
            save_set(name + '_on', rgb, glow)
        n += 1
    return n


def wall(img, n=3):
    w = Image.new('RGB', (16 * n, 16 * n))
    for a in range(n):
        for b in range(n):
            w.paste(img, (a * 16, b * 16))
    return w


def sheet(out, jar, names=None, lit=False, cols=3):
    """One cell per ore: vanilla twin 6x | ours 6x | ours (centre) among 8 tiles of its host rock 3x | a 3x3 wall of ours 3x | glow pass 3x over the 1:1 strip."""
    names = [n for n in NAMES if not names or n in names]
    Z, ZW = 6, 3
    cell = 16 * Z + 4
    wcell = 48 * ZW + 4
    row_h = 16 + 48 * ZW + 8
    rows_ = (len(names) + cols - 1) // cols
    colw = 2 * cell + 2 * wcell + 16 * ZW + 14
    im = Image.new('RGB', (cols * colw, rows_ * row_h), (24, 24, 28))
    d = ImageDraw.Draw(im)
    for i, name in enumerate(names):
        col, row = divmod(i, rows_)
        ox, oy = col * colw, row * row_h
        realm, kind = SPEC[name]
        stone, face = source(jar, kind, realm)
        v = Image.fromarray(face.astype(np.uint8))
        rgb, glow = render(name, jar, lit)
        ours = Image.fromarray(rgb)
        host = Image.open(BLOCK / (HOSTS[realm] + '.png')).convert('RGB')
        twin = ('deepslate_' if realm == 'gehena' and kind not in MOD_KINDS else '') + kind + '_ore'
        d.text((ox, oy + 2), f'{name}  <-  {twin} on {HOSTS[realm]}' + ('  (lit)' if lit else ''), fill=(230, 230, 230))
        x = ox
        for t in (v, ours):
            im.paste(t.resize((16 * Z, 16 * Z), 0), (x, oy + 16))
            x += cell
        mix = Image.new('RGB', (48, 48))
        for a in range(3):
            for b in range(3):
                mix.paste(ours if (a, b) == (1, 1) else host, (a * 16, b * 16))
        im.paste(mix.resize((48 * ZW, 48 * ZW), 0), (x, oy + 16))
        x += wcell
        im.paste(wall(ours).resize((48 * ZW, 48 * ZW), 0), (x, oy + 16))
        x += wcell
        g = Image.new('RGB', (16, 16))
        g.paste(Image.fromarray(glow), (0, 0), Image.fromarray(glow))
        im.paste(g.resize((16 * ZW, 16 * ZW), 0), (x, oy + 16))
        strip = Image.new('RGB', (48, 16))
        for k in range(3):
            strip.paste(ours, (k * 16, 0))
        im.paste(strip, (x, oy + 16 + 16 * ZW + 6))
    im.save(out)
    return im.size


if __name__ == '__main__':
    args = sys.argv[1:]
    jar_arg = args[args.index('--jar') + 1] if '--jar' in args else None
    rest = [a for i, a in enumerate(args) if not a.startswith('-') and (i == 0 or args[i - 1] != '--jar')]
    if '--list' in args:
        print('\n'.join(NAMES))
        sys.exit(0)
    J = open_jar(jar_arg)
    if J is None:
        print('tex_realm_ores2: no Minecraft client jar found (set NOCTIS_CLIENT_JAR or pass --jar); ore faces left as committed')
        sys.exit(0)
    if '--sheet' in args:
        out = rest[0]
        print(sheet(out, J, rest[1:], '--lit' in args))
    else:
        print('tex_realm_ores2:', write(J, rest), 'faces written')
