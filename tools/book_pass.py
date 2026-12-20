"""Book pass: the wall notices of a finished structure become a few labels and books on lecterns (docs/INTERIORS_STRUCTURES.md, phase 7).

    python tools/book_pass.py ember_bastion [plague_asylum ...] [--dry]

Owner feedback of 20/12/2026: "instead of polluting with thousands of signs for lore, you can use books". For every template of the structure (the single file, and for a
dungeon-engine building every tile and every variant of a tile under dungeons/<id>/ and dungeons/<id>/v/):

  1. every wall or standing sign whose first line is one of the structure's keys (`noctis.misc.<id>.sign.<sign id>.1`) is either KEPT (its id is in `book_lore.labels`: a room
     name, a door label, a warning; at most `cap` per file, one of each id, eight or more cells apart) or REMOVED (air, or the fluid a drowned nave is made of). Signs with other
     keys (the generic "A cold draught" warnings) are not touched;
  2. every lectern of an earlier run of this pass (page keys `<prefix>vol.`) is taken away, and the volumes of `book_lore.volumes` are placed on new lecterns: a volume goes to
     the unit (a tile and its variants; the whole file for a single template) with the most removed notices of its sets, and in that file to the free wall cell nearest to one of
     those notices, so a book about the pews stands in the nave. A lectern stands on a full block, with free head room, against a wall, never beside a door, a ladder or a chest,
     never where it would cut the walkable cells round it into two parts (the test of the story pass's bookshelves), in a cell the audit's reach flood reaches, six or more cells
     from another lectern. The old lecterns of the profile (its authored books) stay.

The cells of the removed notices are kept in tools/book_sites.json (up to eight spread cells per set and file), so a second run places the same lecterns: it is idempotent. A file
that still has pooled signs (a regeneration) refreshes its entry. Run after tools/regen_structure.sh (it is called there) and after tools/story_pass.py (which calls it).
"""
import json
import random
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_interiors as AI  # noqa: E402
import audit_structures as AS  # noqa: E402
import book_items as BI  # noqa: E402
import book_lore as BL  # noqa: E402
import gore_dressing as GD  # noqa: E402
import nbtlib as nb  # noqa: E402
import story_pass as SP  # noqa: E402
import structure_lint as L  # noqa: E402
from nbtlib import Compound, Int, List, String  # noqa: E402

STRUCT = HERE.parent / 'src/main/resources/data/noctis/structure'
SITES = HERE / 'book_sites.json'
TOTAL_SIGNS = 24                    # the whole signs budget of a building made of tiles; split between the tiles by how many labels each holds
SPACING = 6                         # lecterns are at least this many cells apart (Manhattan) on the same storey
LABEL_GAP = 8
BLOCKERS = re.compile(r'(door|ladder|trapdoor|gate|chest|barrel|furnace|lectern|bookshelf|anvil|bed$|_bed)')
BLOCK1 = re.compile(r'(door|ladder|trapdoor|gate|chest|barrel)')
BADFLOOR = re.compile(r'(slab|stairs|carpet|trapdoor|leaves|glass|pane|bars|lantern|candle|rug|plate|rail|bed$|_bed|coffin|chest|barrel)')


class FileScene:
    """The audit's Scene for one template file (tile or single): enough of it for audit_structures.reach_map."""

    def __init__(s, f, clear=()):
        sx, sy, sz = (int(v) for v in f['size'])
        names = [AI.name_of(p) for p in f['palette']]
        props = [{str(k): str(v) for k, v in (p['Properties'].items() if 'Properties' in p else [])} for p in f['palette']]
        grid = np.full((sx, sy, sz), -1, dtype=np.int32)
        for b in f['blocks']:
            x, y, z = (int(v) for v in b['pos'])
            if (x, y, z) in clear or not (0 <= x < sx and 0 <= y < sy and 0 <= z < sz):
                continue
            grid[x, y, z] = int(b['state'])
        s.grid, s.names, s.props = grid, list(names), props
        s.size = grid.shape
        s.start_origin = None
        s.single = True
        s.airish = np.array([n in AI.AIR for n in s.names] + [True])
        nonair = (s.grid >= 0) & ~s.airish[np.where(s.grid < 0, len(s.names), s.grid)]
        above = np.zeros_like(nonair)
        above[:, :-1, :] = np.logical_or.accumulate(nonair[:, ::-1, :], axis=1)[:, ::-1, :][:, 1:, :]
        s.rock = (s.grid < 0) & above
        s.names.append('stone')
        s.props.append({})
        s.grid[s.rock] = len(s.names) - 1
        s.airish = np.array([n in AI.AIR for n in s.names] + [True])
        s.g = np.where(s.grid < 0, len(s.names), s.grid)


def units(sid):
    """[(name, [paths])]: for a dungeon-engine building one unit per tile (the base file, then its variants; the centre tile also holds the start file `<id>.nbt`); one unit holding the
    single file otherwise."""
    root = STRUCT / (sid + '.nbt')
    dd = STRUCT / 'dungeons' / sid
    if not dd.is_dir():
        return [('single', [root])]
    tiles = {}
    for p in sorted(dd.glob('t*.nbt')):
        tiles.setdefault(p.stem, []).append(p)
    for p in sorted((dd / 'v').glob('t*_v*.nbt')) if (dd / 'v').is_dir() else []:
        tiles.setdefault(re.sub(r'_v\d+$', '', p.stem), []).append(p)
    centre = [k for k, v in tiles.items() if not any(not re.search(r'_v\d+$', p.stem) for p in v)]
    out = []
    for k in sorted(tiles):
        files = tiles[k]
        if k in centre:
            files = [root] + files
        out.append((k, files))
    if not centre:
        out.append(('centre', [root]))
    return out


def pal_index(f, name, props=None):
    """Index of a palette entry (added when missing)."""
    key = name + (('|' + ','.join(f'{k}={v}' for k, v in props.items())) if props else '')
    for i, c in enumerate(f['palette']):
        if GD.state_key(c) == key:
            return i
    f['palette'].append(GD.state_compound(key))
    return len(f['palette']) - 1


def sign_id(b, head):
    n = b.get('nbt')
    if n is None or 'front_text' not in n:
        return None
    ms = n['front_text']['messages']
    m0 = ms[0] if len(ms) else None
    k = str(m0.get('translate', '')) if hasattr(m0, 'get') else ''          # a plain string message is not one of ours
    if not k.startswith(head):
        return None
    return k[len(head):].rsplit('.', 1)[0]


def pal_names(f):
    return [str(c['Name']).split(':', 1)[1] for c in f['palette']]


def scan(f, src):
    """Signs of the structure in a loaded template: [(block, pos, id)]; lecterns of earlier runs: [(block, pos)]; the other lecterns: [pos]."""
    head = src.prefix + 'sign.'
    vol = src.prefix + 'vol.'
    names = pal_names(f)
    signs, mine, others = [], [], []
    for b in f['blocks']:
        nm = names[int(b['state'])]
        pos = tuple(int(v) for v in b['pos'])
        if nm.endswith('_sign') and not nm.endswith('hanging_sign') or nm.endswith('_hanging_sign'):
            i = sign_id(b, head)
            if i is not None:
                signs.append((b, pos, i))
        elif nm == 'lectern':
            if vol in repr(b.get('nbt', '')):
                mine.append((b, pos))
            else:
                others.append(pos)
    return signs, mine, others


def spread(cells, k):
    """Up to k cells chosen far apart (farthest-point sampling, deterministic)."""
    cells = sorted(cells)
    if len(cells) <= k:
        return cells
    out = [cells[0]]
    while len(out) < k:
        out.append(max(cells, key=lambda c: min(abs(c[0] - o[0]) + abs(c[2] - o[2]) + 4 * abs(c[1] - o[1]) for o in out)))
    return out


def grid_of(f, hide):
    """structure_lint.Grid of a loaded template without the cells in `hide` (the notices about to be removed)."""
    size = tuple(int(v) for v in f['size'])
    pal = [(str(c['Name']), dict(c['Properties']) if 'Properties' in c else {}) for c in f['palette']]
    blocks = {}
    for b in f['blocks']:
        pos = tuple(int(v) for v in b['pos'])
        if pos not in hide:
            blocks[pos] = int(b['state'])
    return size, pal, blocks


ROOM_FILTER = None      # set by apply() for a building with a recorded room list: (x, y, z) of the file -> inside a recorded room


def sites(f, hide, sid, organic, flooded, relax=0, fscene=None):
    """Free wall cells where a lectern can stand: [(x, y, z, facing)]."""
    size, pal, blocks = grid_of(f, hide)
    g = L.Grid(size, pal, blocks)
    SP.FLOODED = flooded
    furn, cells = SP.analyse(g, *size, organic=organic)
    seen = None
    if relax < 2 and fscene is not None:
        try:
            _s, _r, seen = AS.reach_map(fscene)
            if int(seen.sum()) < 20:
                seen = None
        except Exception as e:  # noqa: BLE001
            print('  reach skipped:', type(e).__name__, e)
    out = []
    for x, y, z, fc in cells:
        if seen is not None and not bool(seen[x, y, z]):
            continue
        fl = (x, y - 1, z)
        fn = g.name(fl) or ''
        if not g.full(fl) or BADFLOOR.search(fn) or not g.structural(fl) and not SP.wallblock(g, fl):
            continue
        if g.name((x, y, z)) not in ('air', 'cave_air', 'void_air') and not (SP.FLOODED and g.name((x, y, z)) == 'blood'):
            continue
        near = [g.name((x + dx, y + dy, z + dz)) or '' for dx in (-1, 0, 1) for dz in (-1, 0, 1) for dy in (0, 1)]
        if any((BLOCKERS if relax == 0 else BLOCK1).search(n) for n in near):
            continue
        win = {(a, b) for a in range(x - 3, x + 4) for b in range(z - 3, z + 4) if SP.passable(g, (a, y, b)) and SP.passable(g, (a, y + 1, b))}
        ring = [c for c in win if max(abs(c[0] - x), abs(c[1] - z)) == 1 and c != (x, z)]
        rest = {c for c in win if c != (x, z)}
        if relax < 2 and (len(ring) < (3 if relax == 0 else 2) or not SP._connected(ring, rest)):
            continue
        out.append((x, y, z, fc, furn))
    res = [(x, y, z, fc) for x, y, z, fc, _ in out]
    if ROOM_FILTER is not None:                               # a lectern belongs in a room: the audit counts furniture outside the recorded rooms; a tile with no room site gets no lectern
        res = [c for c in res if ROOM_FILTER(c[0], c[1], c[2])]
    return res


def lectern_nbt(title, author, keys):
    """A lectern holding the written book of `keys` (pages) with a name and a byline that follow the client's language (tools/book_items.py); `author` is kept for the callers."""
    return Compound(id=String('minecraft:lectern'), Book=BI.stack(title, keys), Page=Int(0))


def relocalise(f):
    """Every lectern of the file that still holds a book of plain English title and author (the profile's own books, built by castle_kit or story_pass) is rewritten with the
    translatable name and byline of tools/book_items. Returns how many were rewritten."""
    n = 0
    for b in f['blocks']:
        nbt = b.get('nbt')
        if nbt is None or str(nbt.get('id')) != 'minecraft:lectern' or 'Book' not in nbt:
            continue
        comps = nbt['Book']['components']
        if 'minecraft:custom_name' in comps:
            continue
        c = comps['minecraft:written_book_content']
        keys = [str(p['raw']['translate']) for p in c['pages']]
        if not keys or not BI.PAGE_KEY.match(keys[0]):
            continue
        title = str(c['title']['raw'])
        nbt['Book'] = BI.stack(title, keys)
        n += 1
    return n


def process(path, src, vols, cap, anchors_in, force_sites, dry=False):
    """One template. Returns dict(kept, removed, placed, missing, anchors)."""
    f = nb.load(path)
    names = pal_names(f)
    signs, mine, others = scan(f, src)
    lab = set(BL.labels(src))
    setmap = BL.set_of(src)
    rel = str(path.relative_to(STRUCT)).replace('\\', '/')
    rng = random.Random(sum(map(ord, rel)) + 7)
    # a sign must have a full block behind it (a chain, a campfire or a lantern is not a wall): such a sign never stays and cannot take over a label
    size_, pal_, blocks_ = grid_of(f, set())
    g0 = L.Grid(size_, pal_, blocks_)
    pal_props = [dict(c['Properties']) if 'Properties' in c else {} for c in f['palette']]
    unbacked = set()
    for b, pos, i in signs:
        pr = pal_props[int(b['state'])]
        if 'facing' in pr:                                                  # a wall sign: the block behind it
            dx, dz = SP.DIRS.get(pr['facing'], (0, 0))
            back = (pos[0] - dx, pos[1], pos[2] - dz)
        elif 'rotation' in pr:                                              # a standing sign (a placard): the block under it
            back = (pos[0], pos[1] - 1, pos[2])
        else:
            continue
        if not g0.full(back) and (g0.name(back) or '') not in ('', 'None') and not SP.wallblock(g0, back):
            unbacked.add(pos)
    signs_all = signs
    signs = [x for x in signs if x[1] not in unbacked]
    # which signs stay: labels, one per id, spread, at most cap
    keep, order = [], list(range(len(signs)))
    rng.shuffle(order)
    used = set()
    for j in order:
        b, pos, i = signs[j]
        if i not in lab or i in used or len(keep) >= cap:
            continue
        if any(abs(pos[0] - q[0]) + abs(pos[2] - q[2]) < LABEL_GAP and abs(pos[1] - q[1]) <= 3 for _, q, _ in keep):
            continue
        keep.append(signs[j])
        used.add(i)
    # a single template's labels are themed notices (the shortest of each theme): any that is not on a wall yet takes over the sign of a removed notice of its theme,
    # so the building keeps about one label per room or door where the old notices already hung
    swapped = 0
    if cap >= len(lab) and any(i in src.theme_of for i in lab):
        spare = [x for x in signs if x[2] not in lab]
        setmap_all = BL.set_of(src)
        rng.shuffle(spare)
        for i in BL.labels(src):
            if i in used or i not in src.theme_of:
                continue
            theme = src.theme_of[i]
            pick = None
            for want in (theme, None):
                for x in spare:
                    if want is not None and setmap_all.get(x[2]) != want:
                        continue
                    if any(abs(x[1][0] - q[0]) + abs(x[1][2] - q[2]) < LABEL_GAP and abs(x[1][1] - q[1]) <= 3 for _, q, _ in keep):
                        continue
                    pick = x
                    break
                if pick:
                    break
            if pick is None:
                continue
            spare.remove(pick)
            b, pos, _ = pick
            keys = [f'{src.prefix}sign.{i}.{n}' for n in range(1, len(src.signs[i][0]) + 1)]
            if not dry:
                b['nbt']['front_text']['messages'] = SP.sign_nbt(keys)['front_text']['messages']
            keep.append((b, pos, i))
            used.add(i)
            swapped += 1
    kept_pos = {q for _, q, _ in keep}
    gone = [(b, pos, i) for b, pos, i in signs_all if pos not in kept_pos]
    anchors = {}
    for b, pos, i in gone:
        k = setmap.get(i)
        if k is not None:
            anchors.setdefault(k, []).append(pos)
    if anchors:
        anchors_out = {k: [list(c) for c in spread(v, 8)] for k, v in anchors.items()}
    else:
        anchors_out = anchors_in or {}
    res = dict(kept=len(keep), removed=len(gone), placed=[], missing=[], anchors=anchors_out, signs_before=len(signs_all), old_volumes=len(mine), n_sites=0, swapped=swapped)
    organic = bool((src.story or {}).get('organic'))
    flooded = bool((src.story or {}).get('flooded'))
    cand = []
    if vols or dry:
        hide = {pos for _, pos, _ in gone} | {pos for _, pos in mine}
        try:
            fscene = FileScene(f, hide)
        except Exception as e:  # noqa: BLE001
            print('  scene failed:', e)
            fscene = None
        cand = sites(f, hide, src.sid, organic, flooded, fscene=fscene)
        res['n_sites'] = len(cand)
        relaxed = {}
        if not dry and len(cand) < len(vols) * 3 + 2:                          # a small building: the later levels (looser neighbours, then no connectivity test) are used only where needed
            relaxed = {1: sites(f, hide, src.sid, organic, flooded, relax=1, fscene=fscene), 2: sites(f, hide, src.sid, organic, flooded, relax=2, fscene=fscene)}
    if dry:
        return res, f
    # remove the notices (the fluid a flooded nave is made of is kept)
    air = pal_index(f, 'minecraft:air')
    state_at = {tuple(int(v) for v in b['pos']): int(b['state']) for b in f['blocks']}
    fluid_i = next((i for i, nm in enumerate(names) if nm == 'blood'), None)
    for b, pos, i in gone:
        st = air
        if flooded and fluid_i is not None:
            below = state_at.get((pos[0], pos[1] - 1, pos[2]))
            if below is not None and names[below] == 'blood':
                st = below
        b['state'] = Int(st)
        if 'nbt' in b:
            del b['nbt']
    for b, pos in mine:                                           # earlier volume lecterns go back to air
        b['state'] = Int(air)
        if 'nbt' in b:
            del b['nbt']
    if vols:
        taken = [tuple(p) for p in others]
        cand = sorted(cand)
        random.Random(sum(map(ord, rel)) + 11).shuffle(cand)
        for v in vols:
            ancs = [tuple(c) for k in v['sets'] for c in anchors_out.get(k, [])]
            best, bs = None, None
            for level, gap in ((0, SPACING), (0, 3), (1, 3), (2, 2)):
                pool = cand if level == 0 else sorted(relaxed.get(level, []))
                if level and not relaxed:
                    continue
                if level:
                    random.Random(sum(map(ord, rel)) + 13 + level).shuffle(pool)
                for x, y, z, fc in pool:
                    if any(abs(x - a) + abs(z - c) < gap and abs(y - b) <= 3 for a, b, c in taken):
                        continue
                    d = min([abs(x - a) + abs(z - c) + 4 * abs(y - b) for a, b, c in ancs] or [0])
                    if bs is None or d < bs:
                        best, bs = (x, y, z, fc), d
                if best is not None:
                    break
            if best is None:
                res['missing'].append(v['id'])
                continue
            x, y, z, fc = best
            taken.append((x, y, z))
            res['placed'].append((v['id'], (x, y, z), bs))
            idx = pal_index(f, 'minecraft:lectern', {'facing': fc, 'has_book': 'true', 'powered': 'false'})
            blk = next((b for b in f['blocks'] if tuple(int(q) for q in b['pos']) == (x, y, z)), None)
            if blk is None:
                blk = Compound(pos=List[Int]([Int(x), Int(y), Int(z)]))
                f['blocks'].append(blk)
            blk['state'] = Int(idx)
            blk['nbt'] = lectern_nbt(v['title'], v['author'], BL.vol_keys(src, v))
    res['relocalised'] = relocalise(f)
    GD.save(f, path)
    return res, None


_ORIGINS = {}


def set_room_filter(sid, unit, path):
    """Room test for the cells of one file: the recorded rooms (tools/rooms_log) are in the frame of the stitched dungeon, a tile at key * tile size and the start file at the origin
    found by tools/audit_structures.Scene."""
    global ROOM_FILTER
    ROOM_FILTER = None
    rooms = AS.rooms_of(sid)
    dd = STRUCT / 'dungeons' / sid
    if not rooms or not dd.is_dir():
        return
    if sid not in _ORIGINS:
        sc = AS.Scene(sid)
        sizes = [tuple(int(v) for v in nb.load(q)['size']) for q in list(dd.glob('t*.nbt')) + [STRUCT / (sid + '.nbt')]]
        _ORIGINS[sid] = (sc.start_origin, tuple(max(z[i] for z in sizes) for i in range(3)))
    so, ts = _ORIGINS[sid]
    m = re.match(r't(-?\d+)_(-?\d+)_(-?\d+)', unit)
    if path.parent == STRUCT:
        o = so
    elif m:
        o = tuple(int(m.group(i + 1)) * ts[i] for i in range(3))
    else:
        o = so
    if o is None:
        return

    def test(x, y, z):
        wx, wy, wz = x + o[0], y + o[1], z + o[2]
        return any(r['x1'] <= wx <= r['x2'] and r['z1'] <= wz <= r['z2'] and r['y1'] - 1 <= wy <= r['y2'] for r in rooms['rooms'])
    ROOM_FILTER = test


def apply(sid, dry=False, quiet=False):
    src = BL.Src(sid)
    vols = BL.volumes(src)
    us = units(sid)
    sites_all = json.loads(SITES.read_text(encoding='utf-8')) if SITES.exists() else {}
    total_labels = {}
    pooled_anchor = {}
    # pass 1: how many labels and which anchors each unit has (from its first file), and how many lectern sites
    infos = {}
    for name, files in us:
        p = files[0]
        set_room_filter(sid, name, p)
        res, _ = process(p, src, [], 10 ** 6, sites_all.get(str(p.relative_to(STRUCT)).replace('\\', '/')), None, dry=True)
        infos[name] = res
        total_labels[name] = max(1, res['kept'])
    tiled = len(us) > 1
    tot = sum(total_labels.values())
    cap = {n: (max(1, round(TOTAL_SIGNS * total_labels[n] / tot)) if tiled else 10 ** 6) for n in total_labels}
    # assignment of volumes to units
    assigned = {n: [] for n, _ in us}
    limit = max(2, -(-3 * len(vols) // (2 * len(us)))) if tiled else len(vols)
    order = sorted(vols, key=lambda v: sum(len(infos[n]['anchors'].get(k, [])) for n, _ in us for k in v['sets']))
    for v in order:
        scored = []
        for n, _ in us:
            a = sum(len(infos[n]['anchors'].get(k, [])) for k in v['sets'])
            if infos[n]['n_sites'] < 3 + 2 * len(assigned[n]):                # a tile with no room for another lectern
                a -= 5000
            scored.append((-(a if len(assigned[n]) < limit else a - 1000), len(assigned[n]), n))
        scored.sort()
        assigned[scored[0][2]].append(v)
    log = []
    for name, files in us:
        for p in files:
            rel = str(p.relative_to(STRUCT)).replace('\\', '/')
            set_room_filter(sid, name, p)
            res, _ = process(p, src, assigned[name], cap[name], sites_all.get(rel), None, dry=dry)
            if res['anchors'] and not dry:
                sites_all[rel] = res['anchors']
            log.append((rel, res))
    if not dry:
        SITES.write_text(json.dumps(sites_all, indent=0, sort_keys=True) + '\n', encoding='utf-8')
    if not quiet:
        nfiles = len(log)
        before = sum(r['signs_before'] for _, r in log)
        kept = sum(r['kept'] for _, r in log)
        missing = sum(len(r['missing']) for _, r in log)
        placed = sum(len(r['placed']) for _, r in log)
        base = [r for rel, r in log if '/v/' not in rel]
        print(f'{sid:22s} {len(vols)} volumes in {len(us)} unit(s), {nfiles} files: signs {before} -> {kept} kept, {placed} lecterns placed, {missing} volume placements missing')
        print(f'{"":22s} per placement (one file per tile): signs {sum(r["signs_before"] for r in base)} -> {sum(r["kept"] for r in base)}')
        for rel, r in log:
            if r['missing']:
                print('   missing', rel, r['missing'])
    return log


HINT = 'A cold draught'
SHELF = re.compile(r'(bookshelf|bookcase)')


def drop_hints(sid, dry=False):
    """The functional sign beside a false wall (tools/dungeons.py secret_hint) is kept, except where six or more bookcases stand within five cells: there it only repeated a text
    and sat among shelves. Every file of the structure (tiles and variants) is checked. Returns the number of signs removed."""
    removed = 0
    dd = STRUCT / 'dungeons' / sid
    files = ([STRUCT / (sid + '.nbt')] + sorted(dd.glob('t*.nbt')) + (sorted((dd / 'v').glob('t*_v*.nbt')) if (dd / 'v').is_dir() else [])) if dd.is_dir() else [STRUCT / (sid + '.nbt')]
    for p in files:
        f = nb.load(p)
        names = pal_names(f)
        shelves = [tuple(int(v) for v in b['pos']) for b in f['blocks'] if SHELF.search(names[int(b['state'])])]
        if not shelves:
            continue
        drop = []
        for k, b in enumerate(f['blocks']):
            n = b.get('nbt')
            if n is None or 'front_text' not in n or not names[int(b['state'])].endswith('_sign'):
                continue
            ms = n['front_text']['messages']
            if not len(ms) or hasattr(ms[0], 'get') or not str(ms[0]).startswith(HINT):
                continue
            x, y, z = (int(v) for v in b['pos'])
            if sum(1 for a, c, d in shelves if abs(a - x) <= 5 and abs(d - z) <= 5 and 0 <= c - y <= 2) >= 6:
                drop.append(k)
        if drop and not dry:
            air = pal_index(f, 'minecraft:air')
            for k in drop:
                f['blocks'][k]['state'] = type(f['blocks'][k]['state'])(air)
                if 'nbt' in f['blocks'][k]:
                    del f['blocks'][k]['nbt']
            GD.save(f, p)
        removed += len(drop)
    return removed


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    for sid in args:
        if '--hints' in sys.argv:
            print(sid, 'secret-wall hints removed among bookcases:', drop_hints(sid, dry='--dry' in sys.argv))
            continue
        apply(sid, dry='--dry' in sys.argv)


if __name__ == '__main__':
    main()
