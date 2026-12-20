"""Blood Web layout: the shape of the web, its rings, its roads and its picture.

    python tools/web_layout.py            write src/main/resources/data/noctis/web/layout.json and docs/gallery/web_layout.png
    python tools/web_layout.py --check    only check (overlaps, links, rings); exit 1 on a fault

Web.java reads the JSON at start-up (kind, spoke, ring, position, links, theme stats, slot and talent numbers); the
level gate of every node is a function of its ring and kind computed in Java (Web.gateOf) and mirrored in
`gate_of` below so the picture can print it. Nothing about a level is a table of numbers.

Geometry (pixels, Origin at 0,0, y down):
  * six spokes at -90 + 60 s degrees, rings 0..11; ring r >= 1 lies at CORE + SPAN r, ring 0 (the hub) at HUB;
  * the pact core (the 8 pact talents and the 4 general talents) is one wedge between two spokes, drawn by depth:
    the farther a talent is from the Origin the higher its gate;
  * seals (the 30 art seals and the 4 innate powers with their upgrades) sit beside the spokes at the ring whose gate
    equals the level they open at, found by a search that keeps them clear of every other node;
  * forks (three nodes ending in a notable), boons (two per spoke on the rim) and bridges (two minor nodes joining
    neighbouring spokes at rings 3, 6 and 9) keep the places they had.
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'src/main/resources/data/noctis/web/layout.json')
PNG = os.path.join(ROOT, 'docs/gallery/web_layout.png')

CORE, SPAN, HUB = 130, 34, 98
REF = 0.55  # a ring r opens at Blood Level REF * r^2 (mirrored by Web.gateOf)

# base diameters at zoom 1 (WebLayout.diameter)
SIZE = {'MINOR': 12, 'NOTABLE': 16, 'BOON': 16, 'KEYSTONE': 22, 'ORIGIN': 20, 'TALENT': 16, 'ACTIVE': 26, 'ART': 26}

# Art seal depths: the level each depth opens at, and the arts it takes (by the art's own level).
SEAL_GATE = [3, 9, 18, 28, 41]
SEAL_BAND = [(1, 8), (9, 17), (18, 27), (28, 40), (41, 100)]
# The four innate powers: spoke, gate, and the gate of the upgrade that follows each.
POWERS = [(5, 3, 12), (3, 8, 18), (4, 14, 24), (1, 20, 30)]


def ring_of_gate(g):
    return round(math.sqrt(g / REF) + 0.004, 3)


def gate_of(kind, ring, bump=0):
    """Mirror of Web.gateOf for every kind that has a ring."""
    return max(1, math.floor(REF * ring * ring + .5)) + bump


def polar(deg, r):
    a = math.radians(deg)
    return math.cos(a) * r, math.sin(a) * r


class Layout:
    def __init__(self):
        self.nodes = []
        self.edges = []
        self.add('ORIGIN', -1, 0.0, 0.0, 0.0)
        self.path = [[None] * 12 for _ in range(6)]

    def add(self, kind, spoke, ring, x, y, **extra):
        n = dict(id=len(self.nodes), k=kind, s=spoke, r=round(ring, 3), x=round(x, 1), y=round(y, 1))
        n.update(extra)
        self.nodes.append(n)
        return n['id']

    def link(self, a, b):
        if a == b or [a, b] in self.edges or [b, a] in self.edges:
            return
        self.edges.append([a, b])

    def free(self, x, y, size, ignore=()):
        """Distance left to the nearest node (edge to edge, pixels) for a node of this diameter at x, y."""
        best = 1e9
        for n in self.nodes:
            if n['id'] in ignore:
                continue
            d = math.hypot(n['x'] - x, n['y'] - y) - (SIZE[n['k']] + size) / 2
            best = min(best, d)
        return best

    def seg_clear(self, a, b, ignore=(), pad=3):
        """True when the segment a-b keeps clear of every node except the ignored ones."""
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        ln = dx * dx + dy * dy
        for n in self.nodes:
            if n['id'] in ignore:
                continue
            t = max(0, min(1, ((n['x'] - ax) * dx + (n['y'] - ay) * dy) / ln)) if ln else 0
            if math.hypot(ax + t * dx - n['x'], ay + t * dy - n['y']) < SIZE[n['k']] / 2 + pad:
                return False
        return True

    def blocks_edge(self, x, y, size, ignore=(), pad=3):
        """True when a node at x, y would sit on an existing edge."""
        for a, b in self.edges:
            if a in ignore or b in ignore:
                continue
            A, B = self.nodes[a], self.nodes[b]
            dx, dy = B['x'] - A['x'], B['y'] - A['y']
            ln = dx * dx + dy * dy
            t = max(0, min(1, ((x - A['x']) * dx + (y - A['y']) * dy) / ln)) if ln else 0
            if math.hypot(A['x'] + t * dx - x, A['y'] + t * dy - y) < size / 2 + pad:
                return True
        return False

    def near(self, x, y, ring_max, avoid=('ART', 'ACTIVE', 'TALENT', 'ORIGIN'), limit=80):
        """The closest node on a road (not a seal) whose ring is at most ring_max: the link of a seal."""
        best, bd = None, 1e9
        for n in self.nodes:
            if n['k'] in avoid or n['r'] > ring_max:
                continue
            d = math.hypot(n['x'] - x, n['y'] - y)
            if d < bd:
                best, bd = n['id'], d
        return best, bd


def build():
    L = Layout()
    # ------------------------------------------------------------------ spokes
    theme = lambda s, i: i % 4
    for s in range(6):
        ang = -90 + 60 * s
        prev = 0
        for r in range(0, 12):
            rad = HUB if r == 0 else CORE + SPAN * r
            x, y = polar(ang, rad)
            if r == 11:
                nid = L.add('KEYSTONE', s, r, x, y)
            elif r in (4, 8):
                nid = L.add('NOTABLE', s, r, x, y, n=0 if r == 4 else 1, t=[0, 1])
            else:
                nid = L.add('MINOR', s, r, x, y, t=[r % 4])
            L.link(prev, nid)
            L.path[s][r] = nid
            prev = nid
    # ------------------------------------------------------------------ forks: three nodes ending in a notable
    for s in range(6):
        ang = -90 + 60 * s
        fork = 2
        for f in (2, 5, 7):
            side = -1 if f == 5 else 1
            parent = L.path[s][f]
            last = parent
            for k in (1, 2, 3):
                off = 8 + 11 * k if f == 2 else 10 * k if f == 5 else 1 + 8 * k
                rho = (1.25 if k == 2 else 2.09) if f == 2 else 5.25 - .38 * k if f == 5 else 7.05 + .3 * k
                x, y = polar(ang + side * off, CORE + SPAN * rho)
                ring = f + 0.2 * k
                if k == 3:
                    t = [(fork + 1) % 4, (fork + 3) % 4]
                    nid = L.add('NOTABLE', s, ring, x, y, n=fork, t=t)
                else:
                    nid = L.add('MINOR', s, ring, x, y, t=[(f + k) % 4])
                L.link(last, nid)
                last = nid
            fork += 1
    # ------------------------------------------------------------------ boons: two on the rim of every spoke
    for s in range(6):
        for side in (0, 1):
            x, y = polar(-90 + 60 * s + (11 if side else -11), CORE + SPAN * 10.4)
            nid = L.add('BOON', s, 10, x, y, b=side)
            L.link(L.path[s][9], nid)
    # ------------------------------------------------------------------ the pact core: a wedge of twelve talents
    core_wedge(L)
    # ------------------------------------------------------------------ bridges between neighbouring spokes
    bridges(L)
    # ------------------------------------------------------------------ seals
    seals(L)
    return L


# talent index -> (gate, local angle offset from the wedge centre, radius, parents)
TALENTS = {
    0: (1, -12, 52, []), 2: (1, 12, 52, []),
    1: (3, -15, 74, [0]), 3: (3, 15, 74, [2]), 6: (5, 0, 80, [0, 2]),
    4: (6, -17, 93, [1]), 5: (6, 17, 93, [3]), 7: (12, 0, 102, [4, 6]),
    12: (8, -8, 118, [1]), 13: (8, 8, 118, [3]),
    14: (12, -21, 123, [12]), 15: (12, 21, 123, [13]),
}
WEDGE = 60  # centre angle of the wedge that holds the pact core


def core_wedge(L):
    ids = {}
    for t, (g, off, rad, parents) in sorted(TALENTS.items(), key=lambda kv: (kv[1][0], kv[0])):
        x, y = polar(WEDGE + off, rad)
        ids[t] = L.add('TALENT', -1, ring_of_gate(g), x, y, talent=t, need=[ids[p] for p in parents])
        for p in parents:
            L.link(ids[p], ids[t])
        if not parents:
            L.link(0, ids[t])
    L.talent_ids = ids


def bridges(L):
    """Two minor nodes between ring r of spoke s and ring r of spoke s+1, at the angles with the most room."""
    for s in range(6):
        n = (s + 1) % 6
        for r in (3, 6, 9):
            a0 = -90 + 60 * s
            last = L.path[s][r]
            chain = []
            for k in (1, 2):
                best = None
                for da in [x * 0.5 for x in range(int(8 * 2), int(52 * 2))]:
                    # the k-th node lies in the first or the second half of the gap
                    if (k == 1) != (da < 30):
                        continue
                    x, y = polar(a0 + da, CORE + SPAN * r)
                    room = L.free(x, y, SIZE['MINOR'])
                    pull = abs(da - (20 if k == 1 else 40)) * 0.15
                    score = min(room, 14) - pull
                    if best is None or score > best[0]:
                        best = (score, x, y, da)
                _, x, y, da = best
                nid = L.add('MINOR', s if k == 1 else n, r, x, y, t=[r % 4 if k == 1 else (r + 1) % 4], bridge=1)
                L.link(last, nid)
                last = nid
            L.link(last, L.path[n][r])


def seals(L):
    """Innate powers and their upgrades, then the 30 art seals (5 depths x 6 spokes)."""
    powers = []
    for p, (s, gate, up) in enumerate(POWERS):
        # the old prerequisites still hold: the third power needs the first, the fourth the second
        extra = {'need': [powers[p - 2]]} if p >= 2 else {}
        pid = place_seal(L, s, ring_of_gate(gate), 'ACTIVE', talent=8 + p, **extra)
        powers.append(pid)
        place_seal(L, s, ring_of_gate(up), 'ACTIVE', talent=16 + p, parent=pid, need=[pid])
    slot = 0
    for d in range(5):
        for s in range(6):
            place_seal(L, s, ring_of_gate(SEAL_GATE[d]), 'ART', slot=s * 5 + d)


def place_seal(L, s, ring, kind, parent=None, **extra):
    base = -90 + 60 * s
    best = None
    for side in (-1, 1):
        for da in [x * 0.5 for x in range(14, 62)]:
            for dr in (0, -.25, .25, -.5, .5):
                x, y = polar(base + side * da, CORE + SPAN * (ring + dr))
                room = L.free(x, y, SIZE[kind])
                anchor = L.near(x, y, ring - 0.1)
                if anchor[0] is None or anchor[1] > 70:
                    continue
                ax = L.nodes[parent] if parent is not None else None
                if parent is not None and math.hypot(L.nodes[parent]['x'] - x, L.nodes[parent]['y'] - y) > 72:
                    continue
                src = parent if parent is not None else anchor[0]
                if L.blocks_edge(x, y, SIZE[kind]) or not L.seg_clear((L.nodes[src]['x'], L.nodes[src]['y']), (x, y), ignore=(src,)):
                    continue
                score = min(room, 10) * 3 - da * 0.12 - abs(dr) * 6 - anchor[1] * 0.05
                if best is None or score > best[0]:
                    best = (score, x, y, anchor[0])
    if best is None:
        raise SystemExit('no room for a seal on spoke %d at ring %.2f' % (s, ring))
    _, x, y, anchor = best
    nid = L.add(kind, s, ring, x, y, **extra)
    L.link(parent if parent is not None else anchor, nid)
    return nid


# ---------------------------------------------------------------------------------------------- checks and output
def check(L):
    faults = []
    n = L.nodes
    for i in range(len(n)):
        for j in range(i + 1, len(n)):
            a, b = n[i], n[j]
            gap = math.hypot(a['x'] - b['x'], a['y'] - b['y']) - (SIZE[a['k']] + SIZE[b['k']]) / 2
            if gap < 3:
                faults.append('overlap %d %s / %d %s: gap %.1f' % (i, a['k'], j, b['k'], gap))
    seen = {0}
    stack = [0]
    adj = {}
    for a, b in L.edges:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    while stack:
        for v in adj.get(stack.pop(), ()):
            if v not in seen:
                seen.add(v)
                stack.append(v)
    if len(seen) != len(n):
        faults.append('unreachable nodes: %s' % sorted(set(range(len(n))) - seen)[:10])
    # an edge passing through a third node
    for a, b in L.edges:
        A, B = n[a], n[b]
        for c in n:
            if c['id'] in (a, b):
                continue
            dx, dy = B['x'] - A['x'], B['y'] - A['y']
            ln = dx * dx + dy * dy
            t = max(0, min(1, ((c['x'] - A['x']) * dx + (c['y'] - A['y']) * dy) / ln)) if ln else 0
            d = math.hypot(A['x'] + t * dx - c['x'], A['y'] + t * dy - c['y'])
            if d < SIZE[c['k']] / 2 + 1:
                faults.append('edge %d-%d runs through node %d %s (%.1f px)' % (a, b, c['id'], c['k'], d))
    return faults


def write(L):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf8', newline='\n') as f:
        json.dump({'version': 1, 'core': CORE, 'span': SPAN, 'ref': REF, 'nodes': L.nodes, 'edges': L.edges}, f, separators=(',', ':'))
    return OUT


def draw(L, path=PNG, scale=1.6):
    from PIL import Image, ImageDraw, ImageFont
    R = 640
    W = int(2 * R * scale)
    im = Image.new('RGB', (W, W), (14, 9, 20))
    d = ImageDraw.Draw(im)
    c = W / 2
    P = lambda n: (c + n['x'] * scale, c + n['y'] * scale)
    for a, b in L.edges:
        d.line([P(L.nodes[a]), P(L.nodes[b])], fill=(120, 80, 96), width=1)
    hue = [(224, 53, 79), (255, 138, 30), (255, 216, 74), (167, 107, 255), (127, 168, 216), (88, 224, 160)]
    shape = {'MINOR': 'o', 'NOTABLE': 'd', 'BOON': 'd', 'KEYSTONE': 's', 'ORIGIN': 's', 'TALENT': 'o', 'ACTIVE': 'S', 'ART': 'S'}
    try:
        font = ImageFont.truetype('arial.ttf', 11)
    except OSError:
        font = None
    for n in L.nodes:
        x, y = P(n)
        r = SIZE[n['k']] / 2 * scale
        col = hue[n['s']] if n['s'] >= 0 else (227, 173, 102)
        if n['k'] == 'ACTIVE':
            col = (255, 255, 255)
        box = [x - r, y - r, x + r, y + r]
        if shape[n['k']] == 'o':
            d.ellipse(box, fill=(30, 20, 40), outline=col)
        elif shape[n['k']] == 'd':
            d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=(30, 20, 40), outline=col)
        else:
            d.rectangle(box, fill=(40, 28, 48), outline=col, width=2 if n['k'] in ('ART', 'ACTIVE') else 1)
        if font and n['k'] not in ('MINOR',):
            label = {'ART': 'a%d' % n.get('slot', 0), 'ACTIVE': 'P%d' % n.get('talent', 0), 'TALENT': 'T%d' % n.get('talent', 0)}.get(n['k'], '')
            if label:
                d.text((x - r * .8, y - 5), label, fill=(235, 220, 200), font=font)
        if font and n['k'] in ('MINOR', 'NOTABLE', 'KEYSTONE', 'BOON') and n['k'] != 'MINOR':
            d.text((x + r + 1, y - 5), str(gate_of(n['k'], n['r'], 2 if n['k'] == 'NOTABLE' else 0)), fill=(200, 200, 140), font=font)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)
    return path


def main():
    L = build()
    faults = check(L)
    print('%d nodes, %d edges, %d faults' % (len(L.nodes), len(L.edges), len(faults)))
    for f in faults[:40]:
        print('  ', f)
    if '--check' in sys.argv:
        return 1 if faults else 0
    print(write(L))
    try:
        print(draw(L))
    except ImportError:
        print('Pillow missing: no picture')
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
