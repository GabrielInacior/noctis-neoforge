"""Builds the bloodline art props: about ninety small 3D rigs, seven per bloodline (docs/ART_FX.md).

    python tools/art_fx.py                      every prop of every bloodline
    python tools/art_fx.py vesper moonhowl      only those bloodlines
    python tools/art_fx.py --only vesper_rose   only one prop
    python tools/art_fx.py --sheet              also render docs/gallery/art-fx-<line>.png for each built bloodline
    python tools/art_fx.py --sheet --out DIR    write the sheets to DIR instead (review without touching the gallery)

The props live in tools/art_fx_<group>.py, registered with art_fx_lib.prop(); this file only imports them, builds them in
a fixed order (deterministic output) and prints their size in blocks. The Java table that animates them is ArtFx.DEFS.
"""
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import art_fx_lib as L  # noqa: E402

GROUPS = ['art_fx_blood', 'art_fx_beast', 'art_fx_wild', 'art_fx_hunt', 'art_fx_arcane', 'art_fx_pact_vamp', 'art_fx_pact_wolf', 'art_fx_pact_hunt',
          # the fix pass (docs/ART_FX.md): loaded last, so its builders replace the first-generation ones of the same key
          'art_fx_fix_bolts', 'art_fx_fix_guns', 'art_fx_fix_ground', 'art_fx_fix_pact']


def load():
    for g in GROUPS:
        if (HERE / f'{g}.py').exists():
            try:
                importlib.import_module(g)
            except Exception as e:  # a group still being written must not stop the others
                print(f'warning: {g} failed to import: {e!r}', file=sys.stderr)


def main(argv):
    load()
    lines = [a for a in argv if a in L.LINES]
    only = argv[argv.index('--only') + 1] if '--only' in argv else None
    out = Path(argv[argv.index('--out') + 1]) if '--out' in argv else HERE.parent / 'docs/gallery'
    built = {}
    for line in L.LINES:
        if lines and line not in lines:
            continue
        for key in [k for k, v in L.PROPS.items() if v[0] == line]:
            if only and key != only:
                continue
            r = L.build(key)
            r.save()
            built.setdefault(line, {})[key] = r
            w, h = L.measure(r)
            used = int((r.t.img[..., 3] > 0).sum())
            cubes = sum(len(p['boxes']) for p in r.parts.values())
            print(f'afx_{key}: {w:.2f} x {h:.2f} blocks, {cubes} cuboids, {used} texels, kind {r.kind}')
    if '--sheet' in argv:
        out.mkdir(parents=True, exist_ok=True)
        for line, rigs in built.items():
            print('sheet', line, L.sheet(out / f'art-fx-{line}.png', rigs, title=line))
    print('art props:', sum(len(v) for v in built.values()))


if __name__ == '__main__':
    main(sys.argv[1:])
