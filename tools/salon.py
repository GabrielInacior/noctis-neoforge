"""Salons, libraries, street furniture and carpets for every faction city (br.noctis.Salon).

    python tools/salon.py                      write textures, models, blockstates, items, loot, recipes, names,
                                               mineable tags and src/main/java/br/noctis/SalonPieces.java
    python tools/salon.py --review [ids]       also render the contact sheet docs/gallery/salon-0.3.png
                                               (every block in 3D beside its icon and a vanilla comparison)

The catalogue lives in salon_models*.py: one decorated builder per block, drawn with 16x16 pixel
textures (real city textures such as the planks of each wood, plus generated carpets, rugs, books,
glass, awnings and signs from salon_kit.py). Lang and tag files are read, merged and written back so
other generators keep their keys. Uses Pillow only; the review needs the vanilla jar built by Gradle.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import salon_kit as K  # noqa: E402
from salon_kit import A, D, BLOCK, SPEC, STY, M, split_tall, tx, GEN  # noqa: E402
import salon_models  # noqa: E402,F401
import salon_models2  # noqa: E402,F401
import salon_models3  # noqa: E402,F401
import salon_models4  # noqa: E402,F401

ROOT = Path(__file__).resolve().parents[1]
MC = K.RES / 'data/minecraft/tags/block'
ROT = [('north', 0), ('east', 90), ('south', 180), ('west', 270)]
GUI_TALL = {'gui': dict(rotation=[30, 225, 0], translation=[0, -5, 0], scale=[.34, .34, .34]),
            'fixed': dict(rotation=[0, 0, 0], translation=[0, -4, 0], scale=[.34, .34, .34]),
            'ground': dict(rotation=[0, 0, 0], translation=[0, 2, 0], scale=[.18, .18, .18]),
            'thirdperson_righthand': dict(rotation=[75, 45, 0], translation=[0, 2.5, 0], scale=[.18, .18, .18]),
            'firstperson_righthand': dict(rotation=[0, 45, 0], translation=[0, 0, 0], scale=[.3, .3, .3])}


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2), encoding='utf-8')


def no(x):
    return 'noctis:' + x


def lit_of(spec):
    return spec['kind'] in ('LIT', 'TALL_LIT')


def tall_of(spec):
    return spec['kind'] in ('TALL', 'TALL_LIT')


def build(spec, lit=True):
    m = M(spec['style'], lit)
    spec['fn'](m)
    for e in m.el:
        for f in ('from', 'to'):
            e[f] = [round(v, 3) for v in e[f]]
    return m


def fit_uv(els):
    """Every face gets an explicit UV inside the 16x16 sprite. Upper halves of tall pieces and flames above y=16 would
    otherwise produce UVs outside the texture, and the game refuses to bake the model."""
    import copy
    out = copy.deepcopy(els)
    for e in out:
        (x1, y1, z1), (x2, y2, z2) = e['from'], e['to']
        auto = {'down': (x1, 16 - z2, x2, 16 - z1), 'up': (x1, z1, x2, z2), 'north': (16 - x2, 16 - y2, 16 - x1, 16 - y1),
                'south': (x1, 16 - y2, x2, 16 - y1), 'west': (z1, 16 - y2, z2, 16 - y1), 'east': (16 - z2, 16 - y2, 16 - z1, 16 - y1)}
        for name, f in e['faces'].items():
            u = list(f.get('uv') or auto[name])
            for i in (0, 1):
                lo, hi = min(u[i], u[i + 2]), max(u[i], u[i + 2])
                k = (lo // 16) * 16
                a, b = u[i] - k, u[i + 2] - k
                u[i], u[i + 2] = max(0.0, min(16.0, a)), max(0.0, min(16.0, b))
            f['uv'] = [round(v, 3) for v in u]
    return out


def model_json(m, els):
    els = fit_uv(els)
    used = {f['texture'][1:] for e in els for f in e['faces'].values()}
    missing = used - set(m.t)
    assert not missing, (m.k, missing)
    t = {k: tx(m.t[k]) for k in sorted(used)}
    t['particle'] = t.get('wood') or t.get('stone') or t.get('pale') or t[sorted(used)[0]]
    for ref in t.values():
        if ref.startswith('noctis:'):
            assert (K.TEX / (ref[7:] + '.png')).exists() or ref[7:].replace('block/', '') in GEN, ref
    return dict(parent='minecraft:block/block', render_type='minecraft:cutout', textures=t, elements=els)


def facing_variants(fn):
    v = {}
    for f, y in ROT:
        v.update({k: dict(model=no('block/' + mod), **({'y': y} if y else {})) for k, mod in fn(f).items()})
    return v


def write_piece(spec):
    id = spec['id']
    lits = (True, False) if lit_of(spec) else (True,)
    tall = tall_of(spec)
    names = {}
    for lit in lits:
        m = build(spec, lit)
        sfx = ('_on' if lit else '_off') if lit_of(spec) else ''
        if tall:
            lo, hi = split_tall(m.el)
            put(A / 'models/block' / f'{id}_lower{sfx}.json', model_json(m, lo))
            put(A / 'models/block' / f'{id}_upper{sfx}.json', model_json(m, hi))
            if lit:
                full = model_json(m, m.el)
                full['display'] = GUI_TALL
                put(A / 'models/item' / f'{id}.json', full)
        else:
            put(A / 'models/block' / f'{id}{sfx}.json', model_json(m, m.el))
    # blockstate: every property combination the Java class declares
    variants = {}
    for f, y in ROT:
        for half in (('lower', 'upper') if tall else (None,)):
            for lit in (lits if lit_of(spec) else (None,)):
                key = f'facing={f}' + (f',half={half}' if half else '') + (f',lit={str(lit).lower()}' if lit is not None else '')
                sfx = ('_on' if lit else '_off') if lit is not None else ''
                name = f'{id}_{half}{sfx}' if half else f'{id}{sfx}'
                variants[key] = dict(model=no('block/' + name), **({'y': y} if y else {}))
    put(A / 'blockstates' / (id + '.json'), dict(variants=variants))
    # inventory icon
    if spec['flat']:
        put(A / 'models/item' / (id + '.json'), dict(parent='minecraft:item/generated', textures=dict(layer0=no('block/' + spec['flat']))))
        item = 'item/' + id
    elif tall:
        item = 'item/' + id
    else:
        item = 'block/' + id + ('_on' if lit_of(spec) else '')
    put(A / 'items' / (id + '.json'), dict(model=dict(type='minecraft:model', model=no(item))))
    # loot
    pool = dict(rolls=1.0, bonus_rolls=0.0, entries=[dict(type='minecraft:item', name=no(id))], conditions=[dict(condition='minecraft:survives_explosion')])
    if tall:
        pool['conditions'].append(dict(condition='minecraft:block_state_property', block=no(id), properties=dict(half='lower')))
    put(D / 'loot_table/blocks' / (id + '.json'), dict(type='minecraft:block', pools=[pool], random_sequence=no('blocks/' + id)))
    # recipe
    r = spec['recipe']
    assert r, id
    pattern, key, n = r
    if pattern:
        rec = dict(type='minecraft:crafting_shaped', category='decorations', pattern=pattern, key=key, result=dict(id=no(id), count=n))
    else:
        rec = dict(type='minecraft:crafting_shapeless', category='decorations', ingredients=key, result=dict(id=no(id), count=n))
    put(D / 'recipe/salon' / (id + '.json'), rec)


def write_textures():
    for name, fn in GEN.items():
        im = fn()
        im.save(BLOCK / (name + '.png'))


def java():
    rows = []
    for s in SPEC.values():
        b = s['box']
        ib = [int(v // 1) if i < 3 else int(-(-v // 1)) for i, v in enumerate(b)]
        rows.append(f'    Salon.add("{s["id"]}", Salon.Kind.{s["kind"]}, {s["light"]}, {s["seat"]}, Salon.{s["fx"]}, {", ".join(map(str, ib))});')
    (ROOT / 'src/main/java/br/noctis/SalonPieces.java').write_text(
        'package br.noctis;\n\n// Generated by tools/salon.py. Models, shapes and registrations share one source.\nfinal class SalonPieces {\n  static void register() {\n'
        + '\n'.join(rows) + '\n  }\n}\n', encoding='utf-8')


def merge_tag(path, ids):
    p = MC / (path + '.json')
    v = json.loads(p.read_text(encoding='utf-8')) if p.exists() else dict(replace=False, values=[])
    v['values'] = list(dict.fromkeys(v['values'] + [no(i) for i in ids]))
    put(p, v)


def write():
    write_textures()
    lang = {}
    for s in SPEC.values():
        write_piece(s)
        lang['block.noctis.' + s['id']] = s['name']
    p = A / 'lang/en_us.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    d.update(lang)
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding='utf-8')
    merge_tag('mineable/axe', [i for i, s in SPEC.items() if s['tool'] == 'axe'])
    merge_tag('mineable/pickaxe', [i for i, s in SPEC.items() if s['tool'] == 'pickaxe'])
    java()
    return len(SPEC)


# ------------------------------------------------------------------ review
def parts_for(spec, lit=True):
    P = K.dc.Part
    id = spec['id']
    sfx = ('_on' if lit else '_off') if lit_of(spec) else ''
    if tall_of(spec):
        return [P(no(f'block/{id}_lower{sfx}')), P(no(f'block/{id}_upper{sfx}'), offset=(0, 16, 0))]
    return [P(no(f'block/{id}{sfx}'))]


def cell(id):
    """Renders for one block: 3D view, inventory icon, dark view for lit pieces, vanilla comparison."""
    from PIL import Image
    spec = SPEC[id]
    dc = K.dc
    tall = tall_of(spec)
    zoom = .66 if tall else 1.0
    parts = parts_for(spec)
    if tall:
        for p in parts:
            p.offset = (p.offset[0], p.offset[1] - 8, p.offset[2])
    big = dc.render(parts, size=176, zoom=zoom)
    if spec['flat']:
        t = Image.open(BLOCK / (spec['flat'] + '.png')).convert('RGBA').crop((0, 0, 16, 16))
        icon = t.resize((64, 64), Image.NEAREST)
    else:
        parts = parts_for(spec)
        z = 1.17 * (.34 if tall else spec['scale'] or .625) / .625
        for p in parts:
            p.offset = (p.offset[0], p.offset[1] + (-5 if tall else spec['lift']), p.offset[2])
        icon = dc.render(parts, size=16, zoom=z).resize((64, 64), Image.NEAREST)
    dark = None
    if lit_of(spec):
        parts = parts_for(spec, False)
        if tall:
            for p in parts:
                p.offset = (p.offset[0], p.offset[1] - 8, p.offset[2])
        dark = dc.render(parts, size=72, zoom=zoom)
    ref = None
    if spec['ref']:
        ref = dc.render([dc.Part(spec['ref'])], size=96, zoom=1.0)
    return spec['id'], big, icon, dark, ref


def gallery(ids, out):
    from multiprocessing import Pool
    from PIL import Image, ImageDraw, ImageFont
    specs = [SPEC[i] for i in ids]
    with Pool(14) as pool:
        cells = pool.map(cell, ids, chunksize=1)
    try:
        font = ImageFont.truetype('arial.ttf', 12)
        small = ImageFont.truetype('arial.ttf', 10)
        title = ImageFont.truetype('arial.ttf', 18)
    except Exception:
        font = small = title = ImageFont.load_default()
    cols = 7
    cw, ch = 372, 236
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * cw + 12, rows * ch + 60), (30, 27, 34))
    d = ImageDraw.Draw(sheet)
    d.text((12, 10), 'Noctis 0.3 salons: 3D view from the front-left, 4x inventory icon, unlit view of lit pieces, vanilla comparison', fill=(255, 210, 140), font=title)
    d.text((12, 34), 'grey tile = inventory slot colour; right column = nearest vanilla block at the same scale', fill=(190, 180, 170), font=font)
    for i, (id, big, icon, dark, ref) in enumerate(cells):
        x0, y0 = 6 + (i % cols) * cw, 56 + (i // cols) * ch
        d.rectangle([x0, y0, x0 + 175, y0 + 175], fill=(139, 139, 139))
        sheet.paste(big, (x0, y0), big)
        d.rectangle([x0 + 180, y0, x0 + 180 + 71, y0 + 71], fill=(139, 139, 139))
        sheet.paste(icon, (x0 + 184, y0 + 4), icon)
        if dark:
            d.rectangle([x0 + 180, y0 + 76, x0 + 180 + 71, y0 + 147], fill=(30, 30, 40))
            sheet.paste(dark, (x0 + 180, y0 + 76), dark)
            d.text((x0 + 180, y0 + 150), 'unlit', fill=(150, 150, 160), font=small)
        if ref:
            r = ref.resize((72, 72), Image.NEAREST) if False else ref.resize((86, 86), Image.NEAREST)
            d.rectangle([x0 + 256, y0, x0 + 256 + 91, y0 + 91], fill=(139, 139, 139))
            sheet.paste(r, (x0 + 259, y0 + 3), r)
            d.text((x0 + 258, y0 + 94), 'vanilla: ' + SPEC[id]['ref'].split('/')[-1], fill=(190, 180, 170), font=small)
        d.text((x0, y0 + 182), SPEC[id]['name'], fill=(240, 228, 208), font=font)
        d.text((x0, y0 + 200), id, fill=(150, 142, 130), font=small)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print('wrote', out, sheet.size)


def main():
    n = write()
    print(f'salon ok: {n} blocks')
    args = sys.argv[1:]
    if '--review' in args:
        rest = [a for a in args if not a.startswith('--')]
        out = ROOT / 'docs/gallery/salon-0.3.png'
        if '--out' in args:
            out = args[args.index('--out') + 1]
            rest = [a for a in rest if a != out]
        ids = []
        for a in rest:
            ids += [i for i in SPEC if a in i] if a not in SPEC else [a]
        gallery(ids or list(SPEC), out)


if __name__ == '__main__':
    main()
