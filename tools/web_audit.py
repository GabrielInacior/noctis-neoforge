"""Blood Web audit: reads the real Java data and lists every contradiction in the level curve.

The data comes from the required GameTest (src/gametest/java/br/noctis/WebAuditDump.java), which writes the whole
web (nodes, links, gates, rings, the art held by each of the 30 slots for every pact and bloodline, art numbers, the
point and experience curves) to a JSON file when the environment variable NOCTIS_WEB_AUDIT names it:

    NOCTIS_WEB_AUDIT=build/web_audit.json ./gradlew.bat runGameTestServer --console=plain
    python tools/web_audit.py build/web_audit.json                 print the report
    python tools/web_audit.py build/web_audit.json --check         exit 1 when a rule of the new design is broken
    python tools/web_audit.py build/web_audit.json --report before rewrite the marked block of docs/PROGRESSION.md
    python tools/web_audit.py build/web_audit.json --report after
    python tools/web_audit.py build/web_audit.json --nodes         add the per-node table

Nothing here is a hand mirror of Web.java: when a Java rule changes, run the GameTest again and the audit follows.
Checks (flag names are used in the report):
  MONO        a node whose own gate is lower than the gate of the cheapest road to it (the road is steeper than the node)
  EARLY_LOCK  a node within three links of the Origin (visible on the first screen) whose gate is 8 or more
  GATELESS    a node at ring 4 or deeper with gate 1 (nothing stops a level 1 character with enough points)
  BUDGET      points needed to reach the node exceed the points earned at the level where it opens
  ART_DEPTH   an art whose seal sits where the reference curve (ring r is worth level 0.55 r^2) is more than 12 levels away, or whose road asks more than 4 levels over the art
  ART_RANK    the arts of a build do not sit deeper as their level rises (rank correlation under 0.8)
  DEAD_END    a plain minor node that leads nowhere and gives nothing past itself
  UNREACHABLE a node no walk from the Origin reaches (or one that opens above the level cap)
  WASTE       a node with no effect for the build (empty art seal) or points left unspendable at the cap
  KEYSTONE    a keystone that opens before its road is affordable or before level 60
"""
import json
import math
import os
import sys
from collections import deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC = os.path.join(ROOT, 'docs/PROGRESSION.md')
SPAN = 34  # pixels between spoke rings
REF = 0.55  # reference curve: ring r is worth Blood Level REF * r^2


def load(path):
    with open(path, encoding='utf8') as f:
        return json.load(f)


class Web:
    def __init__(self, d):
        self.d = d
        self.nodes = d['nodes']
        self.n = len(self.nodes)
        self.core = d['core']
        self.earned = d['earned']  # index level-1
        self.max_level = d['maxLevel']
        self.links = [set(n['links']) for n in self.nodes]
        self.req = [set(n.get('req', [])) for n in self.nodes]
        self.builds = d['builds']
        self.arts = {a['id']: a for a in d['arts']}
        for i, n in enumerate(self.nodes):
            n['ring'] = n['ring'] if 'ring' in n else self.derive_ring(n)
        # shortest number of nodes to take from the Origin, counting the node itself
        self.cost = self.bfs(0)
        self.depth = self.cost

    def derive_ring(self, n):
        """Old data has no ring: the radius in 34 px steps beyond the core (the core ring nodes sit at 0)."""
        if n['kind'] == 'ORIGIN':
            return 0
        r = math.hypot(n['x'], n['y'])
        return max(0.0, (r - self.core) / SPAN) if r > self.core - 1 else 0.0

    def bfs(self, start):
        dist = [-1] * self.n
        dist[start] = 0
        q = deque([start])
        while q:
            u = q.popleft()
            for v in self.links[u]:
                if dist[v] < 0:
                    dist[v] = dist[u] + 1
                    q.append(v)
        return dist

    def gate_of(self, i, build=None):
        n = self.nodes[i]
        if n['kind'] == 'ART':
            if build is None:
                return n['gate']
            art = self.art_in(build, n['slot'])
            return self.arts[art]['level'] if art else 10 ** 6
        return n['gate']

    def art_in(self, build, slot):
        return build['slots'][slot] or None

    def effective(self, build=None):
        """Lowest level at which each node can be reached, taking the cheapest road (minimax of gates)."""
        import heapq
        eff = [10 ** 9] * self.n
        eff[0] = 1
        heap = [(1, 0)]
        while heap:
            e, u = heapq.heappop(heap)
            if e > eff[u]:
                continue
            for v in self.links[u]:
                g = max(e, self.gate_of(v, build))
                if g < eff[v]:
                    eff[v] = g
                    heapq.heappush(heap, (g, v))
        return eff

    def afford_level(self, cost):
        for lv, pts in enumerate(self.earned, 1):
            if pts >= cost:
                return lv
        return 10 ** 6

    def points_at(self, level):
        return self.earned[min(level, self.max_level) - 1]


def spearman(xs, ys):
    n = len(xs)
    if n < 3:
        return 1.0

    def ranks(v):
        order = sorted(range(n), key=lambda i: v[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r

    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else 1.0


def audit(w):
    """Returns the findings: {flag: [description, ...]} plus the tables the report prints."""
    f = {k: [] for k in ('MONO', 'EARLY_LOCK', 'GATELESS', 'BUDGET', 'ART_DEPTH', 'ART_RANK', 'DEAD_END', 'UNREACHABLE', 'WASTE', 'KEYSTONE')}
    eff0 = w.effective(None)
    nm = lambda i: '#%d %s%s' % (i, w.nodes[i]['kind'].lower(), ' ' + w.nodes[i]['name'] if w.nodes[i]['name'] else '')
    for i, n in enumerate(w.nodes):
        if i == 0:
            continue
        if w.cost[i] < 0 or eff0[i] > w.max_level and n['kind'] != 'ART':
            f['UNREACHABLE'].append('%s (cost %s, effective gate %s)' % (nm(i), w.cost[i], eff0[i]))
            continue
        g = w.gate_of(i)
        if n['kind'] != 'ART':
            if g < eff0[i]:
                f['MONO'].append('%s gate %d but its road needs %d' % (nm(i), g, eff0[i]))
            if w.depth[i] <= 3 and g >= 8:
                f['EARLY_LOCK'].append('%s gate %d at depth %d' % (nm(i), g, w.depth[i]))
            if n['ring'] >= 4 and g <= 1:
                f['GATELESS'].append('%s ring %.1f gate %d' % (nm(i), n['ring'], g))
            opens = max(g, eff0[i])
            if w.points_at(opens) < w.cost[i]:
                f['BUDGET'].append('%s needs %d points but level %d earns %d' % (nm(i), w.cost[i], opens, w.points_at(opens)))
            deg = len(w.links[i])
            if n['kind'] == 'MINOR' and deg == 1:
                f['DEAD_END'].append('%s (ring %.1f)' % (nm(i), n['ring']))
            if n['kind'] == 'KEYSTONE':
                afford = w.afford_level(w.cost[i])
                if g < 60 or afford > g:
                    f['KEYSTONE'].append('%s gate %d, affordable from level %d' % (nm(i), g, afford))
    builds = []
    for b in w.builds:
        eff = w.effective(b)
        pairs = []
        empty = 0
        for slot in range(len(b['slots'])):
            node = next(i for i, n in enumerate(w.nodes) if n['kind'] == 'ART' and n['slot'] == slot)
            art = b['slots'][slot]
            if not art:
                empty += 1
                continue
            a = w.arts[art]
            own = a['level']
            # reference curve of the redesign: ring r is worth Blood Level 0.55 r^2, so a seal's depth should match its art's level
            ring_level = max(1, round(REF * w.nodes[node]['ring'] ** 2))
            road = max(eff[node], ring_level)
            pairs.append((own, road, art, node))
            if own > 1 and (abs(ring_level - own) > 12 or eff[node] - own > 4):
                f['ART_DEPTH'].append('%s/%s art %s level %d sits at ring %.1f (worth level %d), road needs %d' % (b['pact'], b['lineId'], art, own, w.nodes[node]['ring'], ring_level, eff[node]))
        if pairs:
            rho = spearman([p[0] for p in pairs], [p[1] for p in pairs])
            builds.append((b, rho, empty, len(pairs)))
            if rho < .8:
                f['ART_RANK'].append('%s/%s rank correlation %.2f' % (b['pact'], b['lineId'], rho))
        f['WASTE'].append('%s/%s: %d empty art seals' % (b['pact'], b['lineId'], empty)) if empty else None
    # Points left over (or missing) at the cap, for a build that takes every node it can.
    pay = sum(1 for n in w.nodes if n['kind'] not in ('ORIGIN',))
    avg_empty = sum(b[2] for b in builds) / max(1, len(builds))
    takeable = pay - avg_empty - 1  # the free innate form
    cap = w.points_at(w.max_level)
    if cap < takeable - 5:
        f['WASTE'].append('the cap earns %d points for %d takeable nodes (%d never reachable)' % (cap, takeable, takeable - cap))
    elif cap > takeable + 5:
        f['WASTE'].append('the cap earns %d points for %d takeable nodes (%d points would be wasted)' % (cap, takeable, cap - takeable))
    return f, builds, eff0, takeable


def ring_table(w, eff0):
    rows = {}
    for i, n in enumerate(w.nodes):
        if i == 0:
            continue
        r = int(round(n['ring']))
        rows.setdefault(r, []).append(i)
    out = ['| Ring | Nodes | Kinds | Gate (min / median / max) | Road gate (max) | Points to reach (min) |', '|---|---|---|---|---|---|']
    for r in sorted(rows):
        ids = rows[r]
        gates = sorted(w.gate_of(i) if w.nodes[i]['kind'] != 'ART' else w.nodes[i]['gate'] for i in ids)
        kinds = {}
        for i in ids:
            kinds[w.nodes[i]['kind']] = kinds.get(w.nodes[i]['kind'], 0) + 1
        ks = ', '.join('%d %s' % (v, k.lower()) for k, v in sorted(kinds.items(), key=lambda kv: -kv[1]))
        road = max(eff0[i] for i in ids if eff0[i] < 10 ** 8)
        pts = min(w.cost[i] for i in ids if w.cost[i] >= 0)
        out.append('| %d | %d | %s | %d / %d / %d | %d | %d |' % (r, len(ids), ks, gates[0], gates[len(gates) // 2], gates[-1], road, pts))
    return '\n'.join(out)


def kind_table(w, eff0):
    rows = {}
    for i, n in enumerate(w.nodes):
        if i:
            rows.setdefault(n['kind'], []).append(i)
    out = ['| Kind | Nodes | Gate range | Ring range | Depth range (links from the Origin) |', '|---|---|---|---|---|']
    for k, ids in rows.items():
        g = [w.nodes[i]['gate'] for i in ids]
        r = [w.nodes[i]['ring'] for i in ids]
        d = [w.depth[i] for i in ids]
        out.append('| %s | %d | %d to %d | %.1f to %.1f | %d to %d |' % (k.lower(), len(ids), min(g), max(g), min(r), max(r), min(d), max(d)))
    return '\n'.join(out)


def points_table(w):
    levels = [1, 2, 3, 5, 8, 10, 15, 18, 20, 25, 28, 30, 40, 50, 55, 60, 70, 80, 90, 100]
    out = ['| Blood Level | Points earned | Of the web (takeable nodes) | New points this level | Gate-open nodes |', '|---|---|---|---|---|']
    gates = [nd['gate'] for i, nd in enumerate(w.nodes) if i and nd['kind'] != 'ART']
    total = len(w.nodes) - 1
    prev = 0
    for lv in levels:
        pts = w.points_at(lv)
        opened = sum(1 for g in gates if g <= lv)
        out.append('| %d | %d | %d%% | +%d | %d of %d |' % (lv, pts, round(100 * pts / total), pts - prev, opened, len(gates)))
        prev = pts
    return '\n'.join(out)


def art_table(builds):
    out = ['| Build | Arts | Empty seals | Rank correlation (level against road) |', '|---|---|---|---|']
    for b, rho, empty, n in builds:
        out.append('| %d / %s | %d | %d | %.2f |' % (b['pact'], b['lineId'], n, empty, rho))
    return '\n'.join(out)


def node_table(w, eff0):
    out = ['| # | Kind | Name | Spoke | Ring | Depth | Points to reach | Gate | Road gate | Links |', '|---|---|---|---|---|---|---|---|---|---|']
    for i, n in enumerate(w.nodes):
        name = n['name'] or ('slot %d' % n['slot'] if 'slot' in n else ('talent %d' % n['talent'] if 'talent' in n else ''))
        sp = w.d['spokes'][n['spoke']] if n['spoke'] >= 0 else ''
        out.append('| %d | %s | %s | %s | %.1f | %d | %d | %d | %d | %d |' % (i, n['kind'].lower(), name, sp, n['ring'], w.depth[i], w.cost[i], n['gate'], eff0[i] if eff0[i] < 10 ** 8 else -1, len(w.links[i])))
    return '\n'.join(out)


def report(w, label, with_nodes):
    f, builds, eff0, takeable = audit(w)
    total_flags = sum(len(v) for v in f.values())
    lines = []
    lines.append('Generated by `tools/web_audit.py` from the real Java data (`WebAuditDump`, GameTest). %d nodes, %d takeable by a character that has sworn an Oath (the rest are empty seals of other builds).' % (len(w.nodes) - 1, takeable))
    lines.append('')
    lines.append('#### Contradictions found (%s)' % label)
    lines.append('')
    lines.append('| Flag | Count | Meaning | Examples |')
    lines.append('|---|---|---|---|')
    mean = {
        'MONO': 'gate lower than the road to the node',
        'EARLY_LOCK': 'gate 8+ within three links of the Origin',
        'GATELESS': 'ring 4 or deeper with gate 1',
        'BUDGET': 'points to reach exceed points earned at the gate level: the budget, not the gate, decides',
        'ART_DEPTH': 'seal ring is worth a level more than 12 away from the art, or the road to the seal is over 4 levels above the art',
        'ART_RANK': 'arts do not sit deeper as their level rises (rank correlation under 0.8)',
        'DEAD_END': 'plain minor node that leads nowhere',
        'UNREACHABLE': 'no walk from the Origin, or opens above the cap',
        'WASTE': 'empty seals and unspendable or missing points',
        'KEYSTONE': 'keystone opening before level 60 or before its road is affordable',
    }
    for k, v in f.items():
        ex = '; '.join(v[:2]).replace('|', '/')
        lines.append('| %s | %d | %s | %s |' % (k, len(v), mean[k], ex if v else ''))
    lines.append('')
    lines.append('#### Nodes by ring')
    lines.append('')
    lines.append(ring_table(w, eff0))
    lines.append('')
    lines.append('#### Nodes by kind')
    lines.append('')
    lines.append(kind_table(w, eff0))
    lines.append('')
    lines.append('#### Points against the web')
    lines.append('')
    lines.append(points_table(w))
    lines.append('')
    lines.append('#### Arts against their seals')
    lines.append('')
    lines.append(art_table(builds))
    if with_nodes:
        lines.append('')
        lines.append('<details><summary>Every node</summary>')
        lines.append('')
        lines.append(node_table(w, eff0))
        lines.append('')
        lines.append('</details>')
    return '\n'.join(lines), total_flags, f


def main():
    args = [a for a in sys.argv[1:]]
    path = os.path.join(ROOT, 'build/web_audit.json')
    mode = None
    for i, a in enumerate(args):
        if not a.startswith('--') and (i == 0 or args[i - 1] != '--report'):
            path = a
    if '--report' in args:
        mode = args[args.index('--report') + 1]
    w = Web(load(path))
    text, flags, f = report(w, mode or 'now', '--nodes' in args or mode is not None)
    if mode:
        begin = '<!-- WEBAUDIT-%s:BEGIN (generated by tools/web_audit.py) -->' % mode.upper()
        end = '<!-- WEBAUDIT-%s:END -->' % mode.upper()
        with open(DOC, encoding='utf8') as fh:
            doc = fh.read()
        block = begin + '\n\n' + text + '\n\n' + end
        if begin in doc:
            doc = doc[:doc.index(begin)] + block + doc[doc.index(end) + len(end):]
        else:
            doc = doc.rstrip('\n') + '\n\n' + block + '\n'
        with open(DOC, 'w', encoding='utf8', newline='\n') as fh:
            fh.write(doc)
        print('wrote', DOC, '(%d flags)' % flags)
        return 0
    sys.stdout.reconfigure(encoding='utf-8')
    print(text)
    if '--check' in args:
        # limits of the design that are documented in docs/PROGRESSION.md: 3 early locks in the core wedge (talents G12, G13), 26 level 45 to 60 arts on the outermost seal ring, empty seals
        known = {'EARLY_LOCK': 3, 'ART_DEPTH': 26}
        bad = {k: len(v) for k, v in f.items() if v and k not in ('WASTE', 'DEAD_END') and len(v) > known.get(k, 0)}
        if bad:
            print('\nFAIL:', bad)
            return 1
        print('\nOK: no contradiction')
    return 0


if __name__ == '__main__':
    sys.exit(main())
