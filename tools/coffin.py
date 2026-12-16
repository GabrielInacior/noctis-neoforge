"""Vampire coffins: five styles, each a lying and a standing block (br.noctis.Coffin).

    python tools/coffin.py                 write textures, models, blockstates, items, loot, recipes, names and tags
    python tools/coffin.py --review        also render docs/gallery/coffins-0.3.png (every state beside a vanilla bed)

Ids and states (the Java side is written by hand and must use exactly these):
    <style>_coffin            facing (north east south west), part (foot head), occupied (false true)
    <style>_standing_coffin   facing (north east south west), half (lower upper), occupied (false true)
    styles: pine vesper strigoi lilin draugr
A lying coffin is two blocks long like a bed: facing points from the foot block to the head block, the head is
where the sleeper lies, and the foot block is the one placed. The standing coffin is one block wide and two tall;
its door looks toward facing. occupied=true draws the lid or the door shut.

Models (all under assets/noctis/models/block):
    <id>_foot  <id>_head  <id>_foot_closed  <id>_head_closed       lying, lid propped open on its hinge or shut
    <id>_lower <id>_upper <id>_lower_closed <id>_upper_closed      standing, door ajar or shut
Items show the whole piece in one model. Loot: the lying coffin drops itself from the head part, the standing
one from the lower half, like the vanilla bed and door tables. Uses Pillow only; the review needs the vanilla jar.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import salon_kit as K  # noqa: E402
from salon_kit import A, D, M, split_tall, BLOCK  # noqa: E402
import salon  # noqa: E402
import coffin_tex as T  # noqa: E402
from coffin_tex import STYLES, NAME, SEG, STAND  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ROT = [('north', 0), ('east', 90), ('south', 180), ('west', 270)]
no = salon.no
put = salon.put

HINGE_X = 15.0          # the lid is hinged on the east rim of the lying coffin
LID_LEAN = -22.5        # and stands up leaning outward
LID_FACE_ROT = 90
DOOR_ANGLE = 45         # standing door swings out toward the front
LYING_GUI = {'gui': dict(rotation=[30, 225, 0], translation=[0, -0.8, 0], scale=[.43, .43, .43]),
             'fixed': dict(rotation=[0, 90, 0], translation=[0, -1, 0], scale=[.4, .4, .4]),
             'ground': dict(rotation=[0, 0, 0], translation=[0, 2, 0], scale=[.28, .28, .28]),
             'thirdperson_righthand': dict(rotation=[75, 45, 0], translation=[0, 3, 0], scale=[.3, .3, .3]),
             'firstperson_righthand': dict(rotation=[0, 45, 0], translation=[0, 1, 0], scale=[.4, .4, .4])}


# ------------------------------------------------------------------ geometry helpers
def faces(**kw):
    """Face texture map for dc.E: kw is face letter -> texture key; omitted faces are not drawn."""
    return {k: v for k, v in kw.items() if v}


def box(m, f, t, tex, rot=None, uv=None):
    """tex is a key for every face or a {letter: key} dict; omitted letters are skipped."""
    letters = ''.join(tex) if isinstance(tex, dict) else 'nsewud'
    m.b(f, t, tex, letters, uv, rot)


def uniform(key, letters='nsewud'):
    return {c: key for c in letters}


def clip(z1, z2, lo, hi):
    a, b = max(z1, lo), min(z2, hi)
    return (a - lo, b - lo) if b - a > 1e-6 else None


def add_lying(m, part, closed):
    """One block of the lying coffin, drawn facing north: the head block is z 0..16 of the coffin, the foot z 16..32."""
    base = 0 if part == 'head' else 16
    lid = 'lidh' if part == 'head' else 'lidf'
    last = SEG[-1][1]
    for z1, z2, x1, x2 in SEG:
        c = clip(z1, z2, base, base + 16)
        if not c:
            continue
        a, b = c
        first, final = z1 == 0, z2 == last
        # walls, the rim band that overlaps them and the plinth ring
        for lx1, lx2, out in ((x1, x1 + 2, 'w'), (x2 - 2, x2, 'e')):
            inn = 'e' if out == 'w' else 'w'
            tex = dict(n='side', s='side', d='trim')
            tex[out] = 'side'
            tex[inn] = 'lining'
            if not first:
                pass
            box(m, (lx1, 0, a), (lx2, 13, b), {k: v for k, v in tex.items() if v})
            rl1, rl2 = (lx1 - .4, lx2) if out == 'w' else (lx1, lx2 + .4)
            rt = dict(u='trim', n=None, s=None)
            rt[out] = 'trim'
            rt[inn] = 'trim'
            box(m, (rl1, 13, a), (rl2, 14, b), {k: v for k, v in rt.items() if v})
            pl1, pl2 = (lx1 - .4, lx2) if out == 'w' else (lx1, lx2 + .4)
            box(m, (pl1, 0, a), (pl2, 1.5, b), {k: v for k, v in dict(w='trim', e='trim', u=None, d='trim').items() if v})
        # the stepped faces where the width changes are closed by the walls themselves; add floor and padding
        fx1, fx2 = x1 + 2, x2 - 2
        if first:
            continue
        fa, fb = a, b
        if final:
            fb = min(b, 14) if base == 16 else b
        if fb > fa:
            box(m, (fx1, 0, fa), (fx2, 9, fb), dict(u='lining', n=None, s=None, e=None, w=None, d='side'))
    # end caps: the head end and the foot end
    if part == 'head':
        z1, z2, x1, x2 = SEG[0]
        box(m, (x1, 0, 0), (x2, 13, 2), dict(n='side', s='lining', e='side', w='side', u='trim', d='trim'))
        box(m, (x1 - .4, 13, 0), (x2 + .4, 14, 2), dict(n='trim', s='trim', e='trim', w='trim', u='trim'))
        box(m, (x1 - .4, 0, 0), (x2 + .4, 1.5, 2), dict(n='trim', e='trim', w='trim', d='trim'))
        # the pillow
        box(m, (3.4, 9, 2), (12.6, 10.6, 7.4), dict(u='pillow', n='lining', s='lining', e='lining', w='lining'))
        box(m, (4.2, 10.6, 2.6), (11.8, 11.3, 6.6), dict(u='pillow', n='pillow', s='pillow', e='pillow', w='pillow'))
    else:
        z1, z2, x1, x2 = SEG[-1]
        box(m, (x1, 0, 14), (x2, 13, 16), dict(s='side', n='lining', e='side', w='side', u='trim', d='trim'))
        box(m, (x1 - .4, 13, 14), (x2 + .4, 14, 16), dict(n='trim', s='trim', e='trim', w='trim', u='trim'))
        box(m, (x1 - .4, 0, 14), (x2 + .4, 1.5, 16), dict(s='trim', e='trim', w='trim', d='trim'))
    # the hinge knuckles on the east rim
    box(m, (14.6, 12.6, 6), (15.8, 14.6, 10), uniform('trim', 'nsewu'))
    if closed:
        # the lid seated on the rim
        for z1, z2, x1, x2 in SEG:
            c = clip(z1, z2, base, base + 16)
            if not c:
                continue
            a, b = c
            box(m, (x1, 14, a), (x2, 15, b), dict(u=lid, d='trim', e='trim', w='trim', n='trim' if (z1 == 0 and a == 0) else None,
                                                  s='trim' if (z2 == SEG[-1][1] and b == 16) else None))
        return m
    # open: the lid stands on its east edge, hinged on the rim, and leans outward; its padded underside faces the coffin
    rot = ('z', LID_LEAN, (HINGE_X, 14, 8))
    for z1, z2, x1, x2 in SEG:
        c = clip(z1, z2, base, base + 16)
        if not c:
            continue
        a, b = c
        W = x2 - x1
        box(m, (HINGE_X, 14, a), (HINGE_X + 1, 14 + W, b), dict(e=lid, w='lining', u='trim', n='trim' if (z1 == 0 and a == 0) else None,
                                                                 s='trim' if (z2 == SEG[-1][1] and b == 16) else None), rot,
            uv=dict(e=[x1, a, x2, b]))
        m.el[-1]['faces']['east']['rotation'] = LID_FACE_ROT
    return m


def lying_model(s, part, closed):
    m = M(None)
    m.tex(**{k: f'coffin_{s}_{k}' for k in ('side', 'trim', 'lining', 'pillow', 'lidh', 'lidf')}, wood=f'coffin_{s}_side')
    add_lying(m, part, closed)
    return m


# ------------------------------------------------------------------ standing coffin
def tall_box(m, f, t, tex_by_half, rot=None):
    """A box drawn over the 32 pixel column; cut at the seam so each half carries its own front texture."""
    (x1, y1, z1), (x2, y2, z2) = f, t
    cuts = [(y1, y2)] if y2 <= 16 or y1 >= 16 else [(y1, 16), (16, y2)]
    for a, b in cuts:
        half = 'hi' if a >= 16 else 'lo'
        tex = {k: (v[half] if isinstance(v, dict) else v) for k, v in tex_by_half.items() if v}
        faces_ = dict(tex)
        if a != y1 and 'd' in faces_:
            del faces_['d']
        if b != y2 and 'u' in faces_:
            del faces_['u']
        m.b((x1, a, z1), (x2, b, z2), faces_, ''.join(faces_), None, rot)


def add_standing(m, closed):
    rot = None if closed else ('y', DOOR_ANGLE, (1.0, 0, 2.25))
    front = dict(lo='door_lo', hi='door_hi')
    # plinth, floor and crown
    tall_box(m, (3, 0, 2), (13, 2, 14), dict(n='trim', s='trim', e='trim', w='trim', u='trim', d='trim'))
    tall_box(m, (2.2, 0, 1.2), (13.8, .8, 14.8), dict(n='trim', s='trim', e='trim', w='trim', d='trim'))
    tall_box(m, (4, 2, 3), (12, 3, 11.5), dict(u='lining', e='plank', w='plank'))
    tall_box(m, (2, 29, 1.6), (14, 30.4, 14.4), uniform('trim'))
    tall_box(m, (3.2, 30.4, 2.6), (12.8, 32, 13.4), uniform('trim'))
    tall_box(m, (3, 28, 3), (13, 29, 11.5), dict(d='plank', n='trim'))
    # the body: a hollow stepped hexagon padded inside
    for y1, y2, x1, x2 in STAND:
        top = y2 == STAND[-1][1]
        for lx1, lx2, out in ((x1, x1 + 1.5, 'w'), (x2 - 1.5, x2, 'e')):
            inn = 'e' if out == 'w' else 'w'
            tex = dict(n='trim', s='plank')
            tex[out] = 'plank'
            tex[inn] = 'lining'
            tex['u'] = 'plank'
            tex['d'] = 'plank'
            tall_box(m, (lx1, y1, 3), (lx2, y2, 13), tex)
        tall_box(m, (x1 + 1.5, y1, 11.5), (x2 - 1.5, y2, 13), dict(n='lining', s='plank'))
    # the door leaf: same outline, one texture per block, hinged on the west side
    for y1, y2, x1, x2 in STAND:
        tex = dict(n=front, s='trim', e='trim', w='trim', u='trim', d='trim')
        tall_box(m, (x1, y1, 1.5), (x2, y2, 3), tex, rot)
    # latch and hinges
    tall_box(m, (1.2, 12, 1.0), (2.2, 14.5, 3.4), uniform('trim', 'nsew'), rot)
    tall_box(m, (1.2, 22, 1.0), (2.2, 24.5, 3.4), uniform('trim', 'nsew'), rot)
    return m


def standing_model(s, closed):
    m = M(None)
    m.tex(**{k: f'coffin_{s}_{k}' for k in ('plank', 'trim', 'lining', 'door_lo', 'door_hi')}, wood=f'coffin_{s}_plank')
    add_standing(m, closed)
    return m


# ------------------------------------------------------------------ write
def model_pair(m):
    lo, hi = split_tall(m.el)
    return salon.model_json(m, lo), salon.model_json(m, hi)


def write_style(s):
    lid = f'{s}_coffin'
    sid = f'{s}_standing_coffin'
    out = {}
    for part in ('foot', 'head'):
        for closed in (False, True):
            m = lying_model(s, part, closed)
            put(A / 'models/block' / f'{lid}_{part}{"_closed" if closed else ""}.json', salon.model_json(m, [dict(e) for e in m.el]))
    # one item model for the whole lying coffin: head block north, foot block south, both shut
    h, f = lying_model(s, 'head', True), lying_model(s, 'foot', True)
    els = []
    for e in h.el:
        e = json.loads(json.dumps(e))
        e['from'][2] -= 8
        e['to'][2] -= 8
        if 'rotation' in e:
            e['rotation']['origin'][2] -= 8
        els.append(e)
    for e in f.el:
        e = json.loads(json.dumps(e))
        e['from'][2] += 8
        e['to'][2] += 8
        if 'rotation' in e:
            e['rotation']['origin'][2] += 8
        els.append(e)
    m = M(None)
    m.tex(**h.t)
    m.t.update(f.t)
    item = salon.model_json(m, els)
    item['display'] = LYING_GUI
    put(A / 'models/item' / f'{lid}.json', item)
    put(A / 'items' / f'{lid}.json', dict(model=dict(type='minecraft:model', model=no('item/' + lid))))
    for closed in (False, True):
        m = standing_model(s, closed)
        lo, hi = model_pair(m)
        sfx = '_closed' if closed else ''
        put(A / 'models/block' / f'{sid}_lower{sfx}.json', lo)
        put(A / 'models/block' / f'{sid}_upper{sfx}.json', hi)
        if closed:
            full = salon.model_json(m, m.el)
            full['display'] = salon.GUI_TALL
            put(A / 'models/item' / f'{sid}.json', full)
    put(A / 'items' / f'{sid}.json', dict(model=dict(type='minecraft:model', model=no('item/' + sid))))
    # blockstates
    v = {}
    for f_, y in ROT:
        for part in ('foot', 'head'):
            for occ in (False, True):
                v[f'facing={f_},occupied={str(occ).lower()},part={part}'] = dict(
                    model=no(f'block/{lid}_{part}' + ('_closed' if occ else '')), **({'y': y} if y else {}))
    put(A / 'blockstates' / f'{lid}.json', dict(variants=v))
    v = {}
    for f_, y in ROT:
        for half in ('lower', 'upper'):
            for occ in (False, True):
                v[f'facing={f_},half={half},occupied={str(occ).lower()}'] = dict(
                    model=no(f'block/{sid}_{half}' + ('_closed' if occ else '')), **({'y': y} if y else {}))
    put(A / 'blockstates' / f'{sid}.json', dict(variants=v))
    # loot, written like the vanilla bed (head part) and door (lower half) tables
    for id_, prop, val in ((lid, 'part', 'head'), (sid, 'half', 'lower')):
        put(D / 'loot_table/blocks' / f'{id_}.json', dict(
            type='minecraft:block', random_sequence=no('blocks/' + id_),
            pools=[dict(rolls=1.0, bonus_rolls=0.0, conditions=[dict(condition='minecraft:survives_explosion')],
                        entries=[dict(type='minecraft:item', name=no(id_),
                                      conditions=[dict(condition='minecraft:block_state_property', block=no(id_), properties={prop: val})])])]))
    return {f'block.noctis.{lid}': f'{NAME[s]} Coffin', f'block.noctis.{sid}': f'Standing {NAME[s]} Coffin'}


UPGRADE = dict(
    vesper=['minecraft:red_dye', 'minecraft:gold_nugget', 'minecraft:gold_nugget'],
    strigoi=['minecraft:vine', 'minecraft:vine', 'minecraft:copper_ingot'],
    lilin=['minecraft:amethyst_shard', 'minecraft:purple_dye'],
    draugr=['minecraft:bone_block', 'minecraft:iron_chain'])


def recipes():
    R = D / 'recipe/coffin'
    r = dict(type='minecraft:crafting_shaped', category='decorations', pattern=['PPP', 'PWB', ' PP'],
             key=dict(P='minecraft:spruce_planks', W='minecraft:black_wool', B='minecraft:bone'), result=dict(id=no('pine_coffin'), count=1))
    put(R / 'pine_coffin.json', r)
    for s in STYLES[1:]:
        put(R / f'{s}_coffin.json', dict(type='minecraft:crafting_shapeless', category='decorations',
                                          ingredients=[no('pine_coffin')] + UPGRADE[s], result=dict(id=no(f'{s}_coffin'), count=1)))
    for s in STYLES:
        put(R / f'{s}_standing_coffin.json', dict(type='minecraft:crafting_shapeless', category='decorations',
                                                   ingredients=[no(f'{s}_coffin')], result=dict(id=no(f'{s}_standing_coffin'), count=1)))
        put(R / f'{s}_coffin_from_standing.json', dict(type='minecraft:crafting_shapeless', category='decorations',
                                                        ingredients=[no(f'{s}_standing_coffin')], result=dict(id=no(f'{s}_coffin'), count=1)))


def ids():
    return [f'{s}_coffin' for s in STYLES] + [f'{s}_standing_coffin' for s in STYLES]


def write():
    T.write_all()
    lang = {}
    for s in STYLES:
        lang.update(write_style(s))
    recipes()
    p = A / 'lang/en_us.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    d.update(lang)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding='utf-8')
    salon.merge_tag('mineable/axe', ids())
    return len(ids())


# ------------------------------------------------------------------ review
def vanilla_bed():
    """A stand-in for the vanilla bed, built from vanilla textures at the real size (16 wide, 32 long, 9 high), for scale."""
    P = K.dc.Part
    tx = {'wood': 'minecraft:block/oak_planks', 'red': 'minecraft:block/red_wool', 'white': 'minecraft:block/white_wool'}
    els = []
    for x in (0, 13):
        for z in (0, 29):
            els.append(K.dc.E((x, 0, z), (x + 3, 3, z + 3), 'wood'))
    els.append(K.dc.E((0, 3, 0), (16, 6, 32), 'wood'))
    els.append(K.dc.E((0, 6, 11), (16, 9, 32), 'red'))
    els.append(K.dc.E((1, 6, 1), (15, 9, 9), 'white'))
    p = P.__new__(P)
    p.elements, p.textures, p.x, p.y, p.offset = els, tx, 0, 0, (0, 0, 0)
    return p


def lying_parts(s, closed):
    P = K.dc.Part
    sfx = '_closed' if closed else ''
    return [P(no(f'block/{s}_coffin_head{sfx}')), P(no(f'block/{s}_coffin_foot{sfx}'), offset=(0, 0, 16))]


def standing_parts(s, closed):
    P = K.dc.Part
    sfx = '_closed' if closed else ''
    return [P(no(f'block/{s}_standing_coffin_lower{sfx}')), P(no(f'block/{s}_standing_coffin_upper{sfx}'), offset=(0, 16, 0))]


def recentre(parts, dx, dy, dz):
    for p in parts:
        p.offset = (p.offset[0] + dx, p.offset[1] + dy, p.offset[2] + dz)
    return parts


def render_job(job):
    kind, s = job
    dc = K.dc
    from PIL import Image
    if kind == 'lo':
        return dc.render(recentre(lying_parts(s, False), 0, -2, -8), size=300, zoom=.62)
    if kind == 'lc':
        return dc.render(recentre(lying_parts(s, True), 0, -2, -8), size=300, zoom=.62)
    if kind == 'so':
        parts = standing_parts(s, False)
        for p in parts:
            p.y = 300
        return dc.render(recentre(parts, 0, -8, 0), size=300, zoom=.62)
    if kind == 'sc':
        return dc.render(recentre(standing_parts(s, True), 0, -8, 0), size=300, zoom=.62)
    if kind == 'il':
        p = dc.Part(no(f'item/{s}_coffin'))
        p.offset = (0, -0.8, 0)
        return dc.render([p], size=16, zoom=1.17 * .43 / .625).resize((64, 64), Image.NEAREST)
    if kind == 'is':
        p = dc.Part(no(f'item/{s}_standing_coffin'))
        p.offset = (0, -5, 0)
        return dc.render([p], size=16, zoom=1.17 * .34 / .625).resize((64, 64), Image.NEAREST)
    if kind == 'bed':
        return dc.render(recentre([vanilla_bed()], 0, -2, -8), size=300, zoom=.62)
    if kind == 'ref':
        return dc.render(recentre(standing_scene(), 0, -8, 0), size=300, zoom=.62)


def standing_scene():
    return standing_parts('pine', True)


def gallery(out):
    from multiprocessing import Pool
    from PIL import Image, ImageDraw, ImageFont
    jobs = [(k, s) for s in STYLES for k in ('lo', 'lc', 'so', 'sc', 'il', 'is')] + [('bed', 'x')]
    with Pool(12) as pool:
        res = pool.map(render_job, jobs, chunksize=1)
    R = dict(zip(jobs, res))
    try:
        font = ImageFont.truetype('arial.ttf', 14)
        small = ImageFont.truetype('arial.ttf', 11)
        title = ImageFont.truetype('arial.ttf', 20)
    except Exception:
        font = small = title = ImageFont.load_default()
    cw, ch = 300, 300
    cols = 4
    W, H = cols * cw + 150 + 12, 70 + len(STYLES) * (ch + 22) + ch + 40
    sheet = Image.new('RGB', (W, H), (30, 27, 34))
    d = ImageDraw.Draw(sheet)
    d.text((12, 10), 'Noctis 0.3 vampire coffins: lying open, lying shut, standing ajar, standing shut, inventory icons (16x16 at 4x)', fill=(255, 210, 140), font=title)
    d.text((12, 38), 'every state of every style; the same camera and scale for all, the vanilla bed at the bottom shows the size', fill=(190, 180, 170), font=font)
    heads = ['lying, lid propped open (occupied=false)', 'lying, lid shut (occupied=true)', 'standing, door ajar', 'standing, door shut (occupied=true)']
    for i, h in enumerate(heads):
        d.text((6 + i * cw, 60), h, fill=(190, 180, 170), font=small)
    for r, s in enumerate(STYLES):
        y0 = 76 + r * (ch + 22)
        for c, k in enumerate(('lo', 'lc', 'so', 'sc')):
            d.rectangle([6 + c * cw, y0, 6 + c * cw + cw - 4, y0 + ch - 4], fill=(139, 139, 139))
            im = R[(k, s)]
            sheet.paste(im, (6 + c * cw, y0 - 2), im)
        for j, k in enumerate(('il', 'is')):
            x = 6 + cols * cw + 4
            d.rectangle([x, y0 + j * 80, x + 71, y0 + j * 80 + 71], fill=(139, 139, 139))
            im = R[(k, s)]
            sheet.paste(im, (x, y0 + j * 80), im)
        d.text((6 + cols * cw + 4, y0 + 164), f'{s}_coffin', fill=(240, 228, 208), font=font)
        d.text((6 + cols * cw + 4, y0 + 182), f'{s}_standing_coffin', fill=(150, 142, 130), font=small)
        d.text((6, y0 + ch - 2), f'{NAME[s]} coffin', fill=(240, 228, 208), font=font)
    y0 = 76 + len(STYLES) * (ch + 22)
    d.rectangle([6, y0, 6 + cw - 4, y0 + ch - 4], fill=(139, 139, 139))
    sheet.paste(R[('bed', 'x')], (6, y0 - 2), R[('bed', 'x')])
    d.text((6, y0 + ch - 2), 'vanilla bed (16 x 32 x 9, drawn from vanilla textures) at the same scale', fill=(240, 228, 208), font=font)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print('wrote', out, sheet.size)


def main():
    n = write()
    print(f'coffin ok: {n} blocks')
    if '--review' in sys.argv:
        gallery(ROOT / 'docs/gallery/coffins-0.3.png')


if __name__ == '__main__':
    main()
