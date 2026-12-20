"""One template of a whole dungeon-engine building, for photographs in the flat world (capture only, never shipped).

    python tools/stitch_template.py <id> <out.nbt>

The preview scene `castlewalk` places a single template file in the flat world (NOCTIS_WALK_PLACE); a dungeon-engine building is a start piece plus tiles, so
its rooms cannot be photographed that way. This joins the start piece and every tile of `<id>` (stitched exactly as tools/audit_structures.py Scene does, from the
tree NOCTIS_STRUCT names, the working tree by default) into one structure file in the template frame, shifted so that its corner is (0, 0, 0): the coordinates of
tools/room_cams.py are then the coordinates of the file. Jigsaw blocks become their final state, block entities (lecterns, chests, signs) are kept, entities are not.
Copy the result to src/main/resources/data/noctis/structure/zz_<label>.nbt for the run and delete it afterwards: do not commit it.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_structures as AS  # noqa: E402


def main(sid, out):
    import nbtlib as nb
    import gore_dressing as GD
    sc = AS.Scene(sid)
    lo = sc.origin
    palette, index, blocks = [], {}, []
    version = None
    for o, path, size in sc.pieces:
        f = nb.load(path)
        version = version or f.get('DataVersion')
        pal = []
        for p in f['palette']:
            props = {str(k): str(v) for k, v in (p['Properties'].items() if 'Properties' in p else [])}
            pal.append((str(p['Name']), props))
        for b in f['blocks']:
            name, props = pal[int(b['state'])]
            nbt = b.get('nbt')
            if name == 'minecraft:jigsaw' and nbt is not None:
                fs = str(nbt['final_state'])
                base, _, pr = fs.partition('[')
                name = base
                props = dict(kv.split('=') for kv in pr.rstrip(']').split(',') if '=' in kv)
                nbt = None
            if name in ('minecraft:air', 'minecraft:cave_air', 'minecraft:void_air', 'minecraft:structure_void'):
                continue
            key = (name, tuple(sorted(props.items())))
            if key not in index:
                index[key] = len(palette)
                palette.append(key)
            pos = [int(b['pos'][i]) + o[i] - lo[i] for i in range(3)]
            e = nb.Compound(pos=nb.List[nb.Int]([nb.Int(v) for v in pos]), state=nb.Int(index[key]))
            if nbt is not None:
                e['nbt'] = nbt
            blocks.append(e)
    pal = nb.List[nb.Compound]()
    for name, props in palette:
        c = nb.Compound(Name=nb.String(name))
        if props:
            c['Properties'] = nb.Compound({k: nb.String(v) for k, v in props})
        pal.append(c)
    root = nb.File(nb.Compound(size=nb.List[nb.Int]([nb.Int(v) for v in sc.size]), palette=pal, blocks=nb.List[nb.Compound](blocks), entities=nb.List[nb.Compound](),
                               DataVersion=version if version is not None else nb.Int(4671)))
    GD.save(root, Path(out))
    print(sid, 'stitched', len(blocks), 'blocks', sc.size, '->', out, ' shift', lo)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
