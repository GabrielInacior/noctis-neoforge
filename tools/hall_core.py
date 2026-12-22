"""Core of the Hall of Oaths: layout, the Domain record, the rotunda of the Corona, the processional nave, the three wings."""
import math

import hall_lib as L
from hall_lib import Room, h, pick, noise

# wing axis, then the domains: name -> (wing, distance of the slot along the wing, side)
WINGS = {'vampire': (-1, 0), 'wolf': (0, -1), 'hunter': (1, 0)}
SLOTS = {
    'vesper': ('vampire', 62, 1), 'strigoi': ('vampire', 62, -1), 'lilin': ('vampire', 94, 1), 'draugr': ('vampire', 94, -1),
    'frost': ('wolf', 62, -1), 'moonhowl': ('wolf', 62, 1), 'bloodmaw': ('wolf', 94, -1), 'thornhide': ('wolf', 94, 1),
    'dawn': ('hunter', 62, -1), 'gunwarden': ('hunter', 62, 1), 'arcanum': ('hunter', 94, -1), 'nightblade': ('hunter', 94, 1),
}
# how high each domain stands above the galleries (a stair in its threshold takes you there)
HEIGHT = {'vesper': 5, 'strigoi': -5, 'lilin': 7, 'draugr': -6, 'frost': 6, 'moonhowl': 2, 'bloodmaw': -4, 'thornhide': -3, 'bjorn': 5,
          'dawn': 7, 'gunwarden': 3, 'arcanum': 4, 'nightblade': -6}
# corners cut off each footprint (back, front), so no domain is a plain rectangle
CUTS = {'vesper': (7, 0), 'strigoi': (8, 5), 'lilin': (10, 8), 'draugr': (4, 0), 'frost': (7, 3), 'moonhowl': (4, 5), 'bloodmaw': (7, 4),
        'thornhide': (9, 4), 'bjorn': (6, 0), 'dawn': (4, 0), 'gunwarden': (6, 5), 'arcanum': (10, 9), 'nightblade': (5, 0)}
GAP = 8                                 # length of a threshold, from the gallery wall to the domain
SIDE = 7 + GAP                          # where a side domain begins, across its wing
WEND = 111                              # the last row of a gallery
# Corona order, clockwise from the north (angles in degrees): the sockets and the thrones follow it
LINE_ORDER = ['frost', 'moonhowl', 'bjorn', 'bloodmaw', 'thornhide', 'dawn', 'gunwarden', 'arcanum', 'nightblade', 'vesper', 'strigoi', 'lilin', 'draugr']


def room(w, line):
    if line == 'bjorn':
        return Room(w, 0, -(WEND + GAP), (0, -1))
    wing, d, side = SLOTS[line]
    ax, az = WINGS[wing]
    lx, lz = (-az, ax)
    return Room(w, ax * d + lx * side * SIDE, az * d + lz * side * SIDE, (lx * side, lz * side))


class Domain:
    """What a domain builder writes besides blocks. Positions are (u, v, y) of its room."""

    def __init__(self, line, r):
        self.line, self.r, self.w = line, r, r.w
        self.lecterns, self.emitters, self.sounds, self.dwellers, self.approach, self.swear = [], [], [], [], [], []
        self.altar_at = None
        self.manifest_at = None
        self.depth = 34 if line == 'bjorn' else 30

    def altar(self, u, v, y):
        self.r.set(u, v, y, f'{self.line}_oath_altar[facing=B]')
        self.altar_at = (u, v, y)

    def manifest(self, u, v, y):
        self.manifest_at = (u, v, y)

    def lectern(self, u, v, y, book):
        self.r.set(u, v, y, 'lectern[facing=B,has_book=true]')
        self.lecterns.append({'pos': self.r.pos(u, v, y), 'book': book, 'facing': self.r.dirs['B']})

    def dweller(self, u, v, y, rig, kind='stand', scale=1.0, radius=0.0, face='B'):
        c = None
        if kind.startswith('circle'):
            _, cu, cv, rad = kind.split(':')
            c, kind, radius = list(self.r.xz(int(cu), int(cv))), 'circle', float(rad)
        x, z = self.r.xz(u, v)
        dx, dz = {'B': (-self.r.f[0], -self.r.f[1]), 'F': self.r.f, 'R': self.r.r, 'L': (-self.r.r[0], -self.r.r[1])}[face]
        self.dwellers.append({'at': [x, y, z], 'rig': rig, 'kind': kind, 'scale': scale, 'r': radius, 'yaw': round(math.degrees(math.atan2(-dx, dz)))})
        if c:
            self.dwellers[-1]['c'] = c

    def _emit(self, u, v, y, p, n, spread, speed, every):
        return {'at': self.r.pos(u, v, y), 'p': p, 'n': n, 'd': self._spread(spread), 's': speed, 't': every}

    def _spread(self, d):
        du, dv, dy = d
        return [abs(self.r.f[0] * du + self.r.r[0] * dv), dy, abs(self.r.f[1] * du + self.r.r[1] * dv)]

    def emit(self, u, v, y, p, n=1, spread=(0, 0, 0), speed=0.0, every=5):
        """spread is (du, dv, dy); p is a particle id, or dust:rrggbb[:size]."""
        self.emitters.append(self._emit(u, v, y, p, n, spread, speed, every))

    def sound(self, u, v, y, sid, every, volume=0.6, pitch=1.0):
        self.sounds.append({'at': self.r.pos(u, v, y), 'id': sid, 't': every, 'v': volume, 'p': pitch})

    def react(self, phase, u, v, y, p=None, n=1, spread=(0, 0, 0), speed=0.0, sound=None, volume=1.0, pitch=1.0, delay=0):
        item = self._emit(u, v, y, p or '', n if p else 0, spread, speed, delay)
        if sound:
            item.update({'id': sound, 'v': volume, 'pi': pitch})
        getattr(self, phase).append(item)

    def plan(self):
        r = self.r
        u, v, y = self.altar_at
        mu, mv, my = self.manifest_at
        x0, z0 = r.xz(0, -15)
        x1, z1 = r.xz(self.depth, 15)
        yaw = round(math.degrees(math.atan2(r.f[0], -r.f[1])))
        return {'bounds': [min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1)], 'altar': r.pos(u, v, y), 'front': [-r.f[0], -r.f[1]],
                'manifest': r.pos(mu, mv, my), 'manifestYaw': yaw, 'door': r.pos(0, 0, 1), 'emitters': self.emitters, 'sounds': self.sounds,
                'dwellers': self.dwellers, 'approach': self.approach, 'swear': self.swear}


# --------------------------------------------------------------------------- the rotunda of the Corona

R = 24
CX = {'north': (0, -1), 'east': (1, 0), 'south': (0, 1), 'west': (-1, 0)}
GLASS_OF = {'frost': 'light_blue', 'moonhowl': 'white', 'bjorn': 'blue', 'bloodmaw': 'orange', 'thornhide': 'green', 'dawn': 'yellow',
            'gunwarden': 'brown', 'arcanum': 'cyan', 'nightblade': 'gray', 'vesper': 'red', 'strigoi': 'lime', 'lilin': 'purple', 'draugr': 'black'}
OPEN_HALF = {'south': 13, 'north': 7, 'west': 7, 'east': 7}


def opening(x, z):
    """The arch a wall cell of the rotunda belongs to, with its lateral offset, or None."""
    for name, (dx, dz) in CX.items():
        along = x * dx + z * dz
        lat = x * -dz + z * dx
        if along > 0 and abs(lat) <= OPEN_HALF[name]:
            return name, lat
    return None


def arch_top(lat, half, spring, rise):
    """Pointed arch: highest open y at lateral offset lat."""
    a = abs(lat) / (half + 1)
    return spring + int(round(rise * math.sqrt(max(0.0, 1 - a ** 1.5))))


PIT = 17.5                              # the sunken floor lies inside this radius
ISLE = 5.5                              # the island of the seal
DEEP = -7


def arch_of(name, lat):
    return arch_top(lat, OPEN_HALF[name], 12, 12) if name == 'south' else arch_top(lat, OPEN_HALF[name], 9, 8)


def rotunda(w, plan):
    for x in range(-27, 28):
        for z in range(-27, 28):
            r = math.hypot(x, z)
            if r > R + 2.4:
                continue
            ang = (math.degrees(math.atan2(x, -z)) + 360) % 360           # 0 = north, clockwise
            sector = int(((ang + 180 / 13) % 360) // (360 / 13))
            ray = abs(((ang - sector * 360 / 13 + 180) % 360) - 180) * math.pi / 180 * r
            colour = GLASS_OF[LINE_ORDER[sector]]
            if r <= ISLE:                                                 # the island and its seal
                f = ('crying_obsidian' if r < 1.6 else 'gold_block' if r < 2.6 else 'polished_blackstone' if r < 3.6
                     else 'gilded_blackstone' if r > 4.6 else 'chiseled_polished_blackstone')
                w.set(x, 0, z, f)
                for y in range(DEEP, 0):
                    w.set(x, y, z, 'gilded_blackstone' if y == -3 and r > 4.6 else 'polished_blackstone_bricks')
            elif r < PIT:                                                 # the sunken floor: thirteen rays of glass-coloured stone
                f = f'{colour}_concrete' if ray < .8 and r > 7 else 'gilded_blackstone' if 10.6 < r < 11.4 else 'polished_deepslate' if int(r) % 3 == 0 else 'deepslate_tiles'
                if ray < .8 and 12.5 < r < 13.5:
                    f = 'ochre_froglight'
                w.set(x, DEEP, z, f)
                w.set(x, DEEP - 1, z, 'deepslate')
            else:                                                         # the ambulatory
                f = ('chiseled_polished_blackstone' if r < PIT + 1 else 'polished_blackstone_bricks' if r > R - 1.5
                     else f'{colour}_concrete' if ray < .7 and 19.5 < r < 22 else 'gilded_blackstone' if 22 < r < 23 else 'polished_deepslate')
                w.set(x, 0, z, f)
                if r < PIT + 1.2:                                         # the wall of the pit, a niche to every oath
                    for y in range(DEEP, 0):
                        w.set(x, y, z, 'calcite' if ray > 3.2 else 'gilded_blackstone' if y == -1 else 'polished_blackstone' if ray > 1.6 else 'black_concrete')
                    if ray < .7:
                        w.set(x, -3, z, f'{colour}_stained_glass')
                        w.set(x, -4, z, 'pearlescent_froglight')
                    w.set(x, DEEP - 1, z, 'deepslate')
                    if abs(x) > 3 and abs(z) > 3 and not (7 <= abs(x) <= 10 and z > 0):
                        w.set(x, 1, z, 'polished_blackstone_brick_wall')
                        if int(ang) % 26 < 4:
                            w.set(x, 2, z, 'lantern[hanging=false]')
            # the drum wall
            if R - .4 < r <= R + 2.4:
                op = opening(x, z)
                tall = z > 0 and abs(x) <= 17
                for y in range(1, 28 if tall else 21):
                    if op and y <= arch_of(*op):
                        continue
                    b = 'polished_blackstone_bricks' if y in (1, 10, 20) else 'deepslate_bricks'
                    pier = (ang % (360 / 26)) * math.pi / 180 * r < 2.0
                    if op and y <= arch_of(*op) + 2:
                        b = 'gilded_blackstone' if y % 4 == 0 else 'calcite'
                    elif pier:
                        b = 'gilded_blackstone' if y in (10, 19) else 'polished_blackstone'
                    elif 11 < y < 19 and R + .4 < r and not tall:
                        b = ('pearlescent_froglight' if y == 15 else 'deepslate_bricks') if r > R + 1.4 else f'{colour}_stained_glass'
                    elif 11 < y < 19 and not tall:
                        continue
                    w.set(x, y, z, b)
                if pier_at(ang, r) and r > R + 1.4:
                    for y in range(21, 25):
                        w.set(x, y, z, 'polished_blackstone_brick_wall' if y > 22 else 'polished_blackstone_bricks')
    # four bridges over the deep, arched beneath
    for k in range(int(ISLE), int(PIT) + 2):
        for lat in range(-3, 4):
            for dx, dz in CX.values():
                x, z = dx * k - dz * lat, dz * k + dx * lat
                if not ISLE < math.hypot(x, z) < PIT + .3:
                    continue
                w.set(x, 0, z, 'gilded_blackstone' if abs(lat) == 3 else 'polished_blackstone_bricks' if lat else 'chiseled_polished_blackstone')
                sag = max(0, 3 - min(k - int(ISLE), int(PIT) - k))
                for y in range(-1 - sag, 0):
                    if abs(lat) >= 2:
                        w.set(x, y, z, 'polished_blackstone_bricks')
                if abs(lat) == 3:
                    w.set(x, 1, z, 'polished_blackstone_brick_wall')
                    if k % 4 == 1:
                        w.set(x, 2, z, 'lantern[hanging=false]')
    # two stairs down into the deep
    for sx in (-9, -8, 8, 9):
        for k in range(8):
            z, y = 15 - k, -k
            for yy in range(DEEP, y):
                w.set(sx, yy, z, 'polished_deepslate')
            if y > DEEP:
                w.set(sx, y, z, 'polished_blackstone_brick_stairs[facing=south]')
            for yy in range(y + 1, 3):
                w.set(sx, yy, z, 'air') if w.get(sx, yy, z) else None
    dome(w)
    balcony(w)
    thrones(w)
    corona(w)
    crystal(w)
    for side, lines in (('west', ('vesper', 'strigoi', 'lilin', 'draugr')), ('north', ('frost', 'moonhowl', 'bjorn', 'bloodmaw', 'thornhide')),
                        ('east', ('dawn', 'gunwarden', 'arcanum', 'nightblade'))):
        dx, dz = CX[side]
        step = 3 if len(lines) == 5 else 4
        for i, line in enumerate(lines):
            lat = (i - (len(lines) - 1) / 2) * step
            x, z = round(dx * (R - 1) - dz * lat), round(dz * (R - 1) + dx * lat)
            y = 17 if abs(lat) < 3 else 16
            inward = {'west': 'east', 'north': 'south', 'east': 'west'}[side]
            w.set(x, y, z, f'{line}_banner[facing={inward}]')
            w.set(x + dx, y, z + dz, 'polished_blackstone_bricks')
    # each great door: two colossi of the blood that keeps it, and its colour falling down the wall
    for side, kind, cloth in (('west', 'lord', ('red_wool', 'purple_wool')), ('north', 'wolf', ('light_blue_wool', 'white_wool')),
                              ('east', 'knight', ('yellow_wool', 'white_wool'))):
        dx, dz = CX[side]
        inward = (-dx, -dz)
        for s in (-1, 1):
            x, z = dx * 20 - dz * s * 11, dz * 20 + dx * s * 11
            statue(w, x, 1, z, inward, kind)
            for lat in (8, 9):
                for y in range(7, 20):
                    bx, bz = dx * (R - 1) - dz * s * lat, dz * (R - 1) + dx * s * lat
                    if y > 8 or lat == 9:
                        w.set(bx, y, bz, cloth[0] if lat == 9 else cloth[1] if y % 6 else 'gold_block')
                        w.set(bx + dx, y, bz + dz, 'polished_blackstone_bricks')
    plan['core'] = {
        'emitters': [{'at': [0, 23, 0], 'p': 'orbit:end_rod:10.6', 'n': 3, 'd': [0, 0, 0], 's': .02, 't': 4},
                     {'at': [0, 11, 0], 'p': 'orbit:dust:ff3050:1.3:3.6', 'n': 5, 'd': [0, 0, 0], 's': .09, 't': 3},
                     {'at': [0, 1, 0], 'p': 'orbit:dust:ffd860:1.0:2.4', 'n': 4, 'd': [0, 0, 0], 's': .12, 't': 4},
                     {'at': [0, -5, 0], 'p': 'soul', 'n': 6, 'd': [24, 1, 24], 's': .02, 't': 6},
                     {'at': [0, 12, 0], 'p': 'end_rod', 'n': 2, 'd': [10, 7, 10], 's': .004, 't': 8},
                     {'at': [0, 12, 36], 'p': 'white_ash', 'n': 10, 'd': [7, 6, 12], 's': 0, 't': 5}],
        'sounds': [{'at': [0, 9, 0], 'id': 'block.beacon.ambient', 't': 90, 'v': 1.2, 'p': .55},
                   {'at': [0, 8, 34], 'id': 'ambient.soul_sand_valley.mood', 't': 400, 'v': .8, 'p': .7}],
    }
    plan['sockets'] = {line: [round(11 * math.sin(math.radians(i * 360 / 13)), 2), 18.6, round(-11 * math.cos(math.radians(i * 360 / 13)), 2)]
                       for i, line in enumerate(LINE_ORDER)}


def crystal(w):
    """The heart of the Compact: a great drop of blood-glass hung in the eye of the Corona, over the seal."""
    for y in range(6, 17):
        rad = (0, 1.0, 2.0, 2.8, 3.3, 3.4, 2.8, 2.0, 1.4, .9, .4)[y - 6]
        for x in range(-4, 5):
            for z in range(-4, 5):
                m = math.hypot(x, z)
                if m <= rad + .25:
                    w.set(x, y, z, 'shroomlight' if m <= max(0, rad - 1.3) else 'red_stained_glass')
    hang(w, 0, 0, 17, 'gold_block')


def balcony(w):
    """The gallery of the Elders, carried on corbels between the four doors."""
    for x in range(-26, 27):
        for z in range(-26, 27):
            r = math.hypot(x, z)
            if not 20 < r <= R - .4:
                continue
            if any(x * dx + z * dz > 0 and abs(x * -dz + z * dx) <= OPEN_HALF[n] + 1 for n, (dx, dz) in CX.items()):
                continue
            w.set(x, 10, z, 'polished_blackstone_bricks' if r > 21 else 'gilded_blackstone')
            if r <= 21:
                w.set(x, 11, z, 'polished_blackstone_brick_wall')
                if (x + z) % 5 == 0:
                    w.set(x, 9, z, 'lantern[hanging=true]')
            if r > 22.4:
                w.set(x, 9, z, 'polished_blackstone_bricks')
                w.set(x, 8, z, 'deepslate_bricks') if r > 23 else None


def statue(w, x, y, z, front, kind):
    """A colossus some eleven blocks tall facing {@code front}: a caped lord, a howling wolf or a knight leaning on a sword."""
    fx, fz = front

    def put(lat, dep, hh, b):
        w.set(x + fx * dep - fz * lat, y + hh, z + fz * dep + fx * lat, b)

    stone, dark, accent, glow = {'lord': ('polished_blackstone', 'polished_blackstone_bricks', 'red_nether_bricks', 'redstone_block'),
                                 'wolf': ('andesite', 'stone', 'polished_andesite', 'pearlescent_froglight'),
                                 'knight': ('calcite', 'smooth_quartz', 'gold_block', 'gold_block')}[kind]
    for lat in range(-2, 3):
        for dep in range(-1, 2):
            put(lat, dep, 0, 'chiseled_polished_blackstone')
            put(lat, dep, 1, dark if abs(lat) == 2 or abs(dep) == 1 else stone)
    if kind == 'wolf':
        for lat in (-1, 0, 1):
            for dep in (-1, 0):
                for hh in (2, 3):
                    put(lat, dep, hh, stone)
            for hh in (4, 5, 6):
                put(lat, 0, hh, accent if lat == 0 else stone)
        for lat in (-1, 1):
            put(lat, 1, 2, stone); put(lat, 1, 3, stone); put(lat, 1, 4, dark)
            put(lat * 2, -1, 2, dark); put(lat * 2, -1, 3, dark)
        for hh in (7, 8):
            put(0, 0, hh, stone); put(-1, 0, hh, dark); put(1, 0, hh, dark); put(0, 1, hh, stone)
        for hh, dep in ((9, 0), (9, 1), (10, 1), (11, 1), (10, 2), (11, 2), (12, 2)):
            put(0, dep, hh, stone)
        put(-1, 0, 9, stone); put(1, 0, 9, stone); put(-1, 0, 10, dark); put(1, 0, 10, dark)
        put(-1, 1, 9, glow); put(1, 1, 9, glow)
        put(0, -1, 2, dark); put(0, -2, 2, dark); put(0, -2, 3, dark); put(0, -2, 4, stone)
    else:
        for hh in range(2, 9):
            half = 2 if hh < 4 else 1
            for lat in range(-half, half + 1):
                put(lat, 0, hh, accent if kind == 'lord' and lat == 0 else stone)
                put(lat, -1, hh, accent if kind == 'lord' else dark)
        for lat in range(-2, 3):
            put(lat, 0, 8, dark if kind == 'knight' else stone)
            put(lat, -1, 8, stone)
        put(0, 0, 9, stone)
        put(0, 1, 10, stone); put(0, 0, 10, stone)
        put(-1, 0, 10, dark); put(1, 0, 10, dark)
        put(0, 0, 11, accent if kind == 'knight' else dark)
        if kind == 'lord':
            for lat in (-2, 2):
                put(lat, -1, 9, accent); put(lat, -1, 10, accent); put(lat * 1, -1, 11, dark)
            put(-1, -1, 9, accent); put(1, -1, 9, accent); put(0, -1, 9, accent); put(0, -1, 10, dark)
            put(-1, 1, 7, stone); put(1, 1, 7, stone); put(0, 1, 7, glow)
        else:
            for hh in range(2, 8):
                put(0, 1, hh, 'iron_block' if hh < 7 else accent)
            put(-1, 1, 6, accent); put(1, 1, 6, accent); put(0, 1, 8, accent)
            put(-2, 0, 7, stone); put(2, 0, 7, stone); put(-1, 1, 7, stone); put(1, 1, 7, stone)
            put(0, 0, 12, accent)


def tower(w, x, z, rad, top, wall='deepslate_bricks', trim='polished_blackstone_bricks', roof='deepslate_tiles', glass='ochre_froglight', base=-3):
    """A round tower of the outer silhouette, with lit slits and a needle spire."""
    for dx in range(-rad - 1, rad + 2):
        for dz in range(-rad - 1, rad + 2):
            m = math.hypot(dx, dz)
            if rad - .8 < m <= rad + .4:
                for y in range(base, top + 1):
                    b = trim if y % 9 == 0 or y == top else wall
                    if (dx == 0 or dz == 0) and y % 9 in (4, 5, 6) and y > 6:
                        b = glass
                    if not w.has(x + dx, y, z + dz):
                        w.set(x + dx, y, z + dz, b)
            if rad + .4 < m <= rad + 1.4:
                w.set(x + dx, top, z + dz, trim)
                if (dx + dz) % 2 == 0:
                    w.set(x + dx, top + 1, z + dz, trim)
    for k in range(0, rad * 4 + 2):
        rr = max(0.0, rad + .4 - k * (rad + .4) / (rad * 4 + 1))
        for dx in range(-rad, rad + 1):
            for dz in range(-rad, rad + 1):
                if math.hypot(dx, dz) <= rr + .25 and math.hypot(dx, dz) > rr - 1.4:
                    w.set(x + dx, top + 1 + k, z + dz, roof)
    for y in range(top + rad * 4 + 2, top + rad * 4 + 6):
        w.set(x, y, z, 'polished_blackstone_wall' if y < top + rad * 4 + 5 else 'gold_block')


def pier_at(ang, r):
    return (ang % (360 / 26)) * math.pi / 180 * r < 1.2


def dome(w):
    rad = R + 2

    def top(r):
        return 20 + int(round(math.sqrt(max(0.0, rad * rad - r * r)) * .92))

    for x in range(-rad, rad + 1):
        for z in range(-rad, rad + 1):
            r = math.hypot(x, z)
            if r > rad or r < 4.2:
                continue
            ang = (math.degrees(math.atan2(x, -z)) + 360) % 360
            sector = int(((ang + 180 / 13) % 360) // (360 / 13))
            rib = abs(((ang - (sector + .5) * 360 / 13 + 180) % 360) - 180) * math.pi / 180 * r < .9
            y1 = top(r)
            y0 = min(y1, top(min(rad, r + 1.0)) + 1)
            for y in range(y0, y1 + 1):
                if rib and r <= rad - 1.6:
                    b = 'calcite' if y == y0 else 'polished_blackstone_bricks'
                elif r > rad - 1.6 or 17.2 < r < 18.6:
                    b = 'gilded_blackstone' if y == y0 else 'polished_blackstone_bricks'
                elif r < 5.6:
                    b = 'gilded_blackstone'
                elif r < 10:
                    b = 'tinted_glass'
                else:
                    b = f'{GLASS_OF[LINE_ORDER[sector]]}_stained_glass'
                w.set(x, y, z, b)
    for x in range(-5, 6):                                                # the lantern over the oculus
        for z in range(-5, 6):
            r = math.hypot(x, z)
            if 3.6 <= r <= 5.4:
                for y in range(top(5), top(0) + 5):
                    pier = (abs(x) == abs(z)) or x == 0 or z == 0
                    w.set(x, y, z, 'polished_blackstone_bricks' if pier else 'white_stained_glass')
            if r <= 5.4:
                w.set(x, top(0) + 5, z, 'deepslate_tiles')
            if r <= 3.2:
                w.set(x, top(0) + 6, z, 'deepslate_tiles')
            if r <= 1.5:
                for y in range(top(0) + 7, top(0) + 9):
                    w.set(x, y, z, 'polished_blackstone_bricks')
    for y in range(top(0) + 9, top(0) + 13):
        w.set(0, y, 0, 'iron_chain' if y < top(0) + 12 else 'gold_block')


def dome_under(x, z):
    """Lowest dome block of a column."""
    for y in range(20, 60):
        if _W.has(x, y, z):
            return y
    return 50


_W = None


def hang(w, x, z, y_item, item, y_max=60):
    """Chain from the first block above down to y_item, with the item at its end."""
    y = y_item + 1
    while y < y_max and not w.has(x, y, z):
        y += 1
    for yy in range(y_item + 1, y):
        w.set(x, yy, z, 'iron_chain')
    w.set(x, y_item, z, item)


def corona(w):
    """The broken ring of the Compact: the focal point of the whole Hall."""
    y = 21
    for x in range(-13, 14):
        for z in range(-13, 14):
            r = math.hypot(x, z)
            ang = (math.degrees(math.atan2(x, -z)) + 360) % 360
            broken = 112 < ang < 128 or 247 < ang < 256
            if 9.6 <= r <= 11.6:
                if broken:
                    continue
                w.set(x, y, z, 'gold_block' if r > 10.7 else 'gilded_blackstone')
                if r > 10.7:
                    w.set(x, y + 1, z, 'gold_block' if (int(ang / 7) % 2) else 'gilded_blackstone')
    for i in range(13):
        a = math.radians(i * 360 / 13)
        x, z = round(11.2 * math.sin(a)), round(-11.2 * math.cos(a))
        for k in range(1, 4 + (i % 2) * 2):
            w.set(x, y + 1 + k, z, 'gold_block' if k < 3 + (i % 2) * 2 else 'lightning_rod[facing=up]')
        lx, lz = round(10 * math.sin(a)), round(-10 * math.cos(a))
        w.set(lx, y - 1, lz, 'iron_chain')
        w.set(lx, y - 2, lz, 'lantern[hanging=true]')
    for i in range(8):
        a = math.radians(i * 45 + 20)
        x, z = round(10.6 * math.sin(a)), round(-10.6 * math.cos(a))
        yy = y + 1
        if not w.has(x, y, z):
            continue
        while not w.has(x, yy, z):
            yy += 1
        while yy < 50:                                                    # through the ring's own spikes up to the dome
            yy += 1
            if w.has(x, yy, z):
                break
        for k in range(y + 1, yy):
            if not w.has(x, k, z):
                w.set(x, k, z, 'iron_chain')
    # the shards of the broken ring hang below the gaps
    for ang, depth in ((118, 4), (123, 6), (251, 3)):
        a = math.radians(ang)
        x, z = round(10.6 * math.sin(a)), round(-10.6 * math.cos(a))
        hang(w, x, z, y - depth, 'gilded_blackstone')


def thrones(w):
    """Thirteen seats of the Elders between the arches, each under a banner of its oath."""
    angles = [29, 40, 51, 119, 130, 141, 152, 209, 220, 231, 299, 310, 321]
    order = ['frost', 'moonhowl', 'thornhide', 'dawn', 'gunwarden', 'arcanum', 'nightblade', 'draugr', 'lilin', 'strigoi', 'vesper', 'bloodmaw', 'bjorn']
    for ang, line in zip(angles, order):
        a = math.radians(ang)
        dx, dz = math.sin(a), -math.cos(a)
        x, z = round(21.2 * dx), round(21.2 * dz)
        bx, bz = round(22.6 * dx), round(22.6 * dz)
        face = 'north' if dz < -abs(dx) else 'south' if dz > abs(dx) else 'east' if dx > 0 else 'west'
        inward = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}[face]
        w.set(x, 11, z, f'polished_blackstone_stairs[facing={face}]')
        w.set(x, 10, z, 'gilded_blackstone')
        for k in range(1, 4):                                            # the corbel back to the pilaster
            w.set(round(x + (bx - x) * k / 3), 10, round(z + (bz - z) * k / 3), 'gilded_blackstone')
        w.set(x + (1 if bx > x else -1 if bx < x else 0), 10, z, 'gilded_blackstone')
        for y in range(1, 16):
            w.set(bx, y, bz, 'gilded_blackstone' if y == 15 else f'{GLASS_OF[line]}_concrete' if y > 9 else 'polished_blackstone')
        w.set(bx, 16, bz, 'candle[candles=3,lit=true]')
        step = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}[inward]
        w.set(bx + step[0], 14, bz + step[1], f'{line}_banner[facing={inward}]')


# --------------------------------------------------------------------------- the processional nave

NAVE_END = 52


def nave_half(z):
    return int(round(15 - (z - 24) * 6 / 28))


def nave_floor(z):
    return max(0, min(6, z - 38))


def nave(w, plan):
    """A nave that opens toward the Corona: the guest arrives on a high terrace, goes down a great stair and crosses to the drum."""
    for z in range(25, NAVE_END + 1):
        hw, fy = nave_half(z), nave_floor(z)
        stair = 39 <= z <= 44
        for x in range(-hw - 2, hw + 3):
            a = abs(x)
            if a <= hw:
                for y in range(-1, fy):
                    w.set(x, y, z, 'deepslate_bricks')
                f = 'polished_blackstone' if a in (4, hw) else 'polished_deepslate' if (a > 4) == (z % 4 < 2) else 'deepslate_tiles'
                if stair:
                    w.set(x, fy, z, 'polished_blackstone_brick_stairs[facing=south]' if a != 4 else 'gilded_blackstone')
                elif r_in_drum(x, z):
                    continue
                else:
                    w.set(x, fy, z, f)
                    if a <= 2 and z < NAVE_END - 1:
                        w.set(x, fy + 1, z, 'red_carpet' if a < 2 else 'black_carpet')
            apex = 9 + hw * .5
            if a <= hw + 1:
                top = 20 + int(round(apex * math.sqrt(max(0.0, 1 - (a / (hw + 1.5)) ** 1.6))))
                rib = z % 6 == 2
                if not r_in_drum(x, z):
                    w.set(x, top, z, 'calcite' if rib else 'deepslate_tiles')
                    w.set(x, top + 1, z, 'polished_blackstone_bricks' if rib else 'deepslate_tiles')
                    if rib:
                        w.set(x, top - 1, z, 'gilded_blackstone' if a % 5 == 0 else 'calcite')
                    elif z % 6 == 5 and a in (3, 4):
                        w.set(x, top, z, 'purple_stained_glass')
                        w.set(x, top + 1, z, 'purple_stained_glass')
        # the elevation: deep niches, a lit triforium, tall lancets
        for s in (-1, 1):
            if r_in_drum(s * (hw + 1), z):
                continue
            m = (z - 26) % 8
            for y in range(-1, 21):
                edge, back = s * (hw + 1), s * (hw + 3)
                niche = 2 <= m <= 6 and fy + 1 <= y <= fy + 13 and not (y == fy + 13 and m in (2, 6))
                if y in (15, 16):
                    b = 'polished_blackstone_bricks' if y == 15 and m % 2 else 'calcite' if m % 2 == 0 else 'purple_stained_glass'
                elif y >= 17:
                    b = 'polished_blackstone' if m < 2 else 'purple_stained_glass' if m in (3, 5) else 'red_stained_glass' if m == 4 else 'deepslate_bricks'
                else:
                    b = 'polished_blackstone' if m in (0, 1) else 'gilded_blackstone' if y == 14 else 'deepslate_bricks'
                if niche:
                    w.set(back, y, z, 'polished_blackstone' if y != fy + 13 else 'gilded_blackstone')
                    w.set(s * (hw + 2), fy, z, 'polished_blackstone_bricks')
                else:
                    w.set(edge, y, z, b)
                    w.set(s * (hw + 2), y, z, 'deepslate_bricks')
                if 'glass' in b and not niche:
                    w.set(s * (hw + 2), y, z, 'pearlescent_froglight' if (y + m) % 3 == 0 else 'deepslate_bricks')
            if m == 0:                                                    # a buttress outside, a clustered shaft inside
                for y in range(-1, 27):
                    w.set(s * (hw + 3), y, z, 'polished_blackstone_bricks')
                    if y < 18:
                        w.set(s * (hw + 4), y, z, 'polished_blackstone_bricks')
                w.set(s * (hw + 3), 27, z, 'polished_blackstone_brick_wall')
                for y in range(fy + 1, 20):
                    w.set(s * hw, y, z, 'polished_blackstone' if y % 7 else 'gilded_blackstone')
    # colossi and banners in the niches
    for i, z in enumerate((30, 46)):
        for s in (-1, 1):
            hw = nave_half(z)
            statue(w, s * (hw + 2), nave_floor(z) + 1, z, (-s, 0), ('lord', 'knight', 'wolf', 'lord')[i * 2 + (s > 0)])
    for i, line in enumerate(LINE_ORDER):
        s = -1 if i % 2 == 0 else 1
        z = 26 + (i // 2) * 4
        hw = nave_half(z)
        y = nave_floor(z) + 9
        w.set(s * (hw - 1) if (z - 26) % 8 == 0 else s * hw, y, z, f'{line}_banner[facing={"east" if s < 0 else "west"}]') if (z - 26) % 8 == 0 else None
    for z in (32, 40):
        for s in (-1, 1):
            hang(w, s * (nave_half(z) - 3), z, 13 if z == 32 else 16, ('vesper' if s < 0 else 'dawn') + '_grand_chandelier')
    # the terrace: balustrades at the head of the stair, braziers, the four books, the way home
    for x in range(-nave_half(44) + 1, nave_half(44)):
        if 6 <= abs(x):
            w.set(x, 7, 44, 'polished_blackstone_brick_wall')
            if abs(x) == 6:
                w.set(x, 8, 44, 'bloodfire_brazier[lit=true]' if x < 0 else 'hunter_brazier[lit=true]')
    for x, z, book in ((-5, 48, 'compact'), (5, 48, 'vampire'), (-7, 46, 'werewolf'), (7, 46, 'hunter')):
        y = nave_floor(z) + 1
        w.set(x, y, z, 'lectern[facing=south,has_book=true]')
        plan['lecterns'].append({'pos': [x, y, z], 'book': book, 'facing': 'south'})
        w.set(x + (1 if x < 0 else -1), y, z, 'gothic_candelabra[facing=south]')
    w.set(6, 7, 50, 'hall_return_stone')
    plan['return'] = [6, 7, 50]
    plan['spawn'] = [0, 7, 45]
    # the front: the rose window over the door of arrival, between two towers
    hw = nave_half(NAVE_END)
    z = NAVE_END + 1
    for x in range(-hw - 3, hw + 4):
        for y in range(-1, 34):
            top = 21 + int(round((9 + hw * .5) * math.sqrt(max(0.0, 1 - (min(abs(x), hw + 1) / (hw + 1.5)) ** 1.6))))
            if y > top + 1:
                continue
            m = math.hypot(x, y - 25) * 7.4 / 6.6                             # the rose rides above the organ
            ang = math.degrees(math.atan2(y - 25, x)) % 30
            b = 'polished_blackstone_bricks' if y in (6, 27) else 'deepslate_bricks'
            if m <= 7.4:
                b = ('gold_block' if m < 1.3 else 'calcite' if ang < 5 and m < 6.6 or 3.6 < m < 4.4 or m > 6.6
                     else 'red_stained_glass' if m < 3.6 else 'blue_stained_glass' if m < 5.5 else 'purple_stained_glass')
                w.set(x, y, z + 1, 'pearlescent_froglight' if (x % 3 == 0 and y % 3 == 0) else 'black_concrete')
            w.set(x, y, z, b)
    for s in (-1, 1):
        tower(w, s * (hw + 7), NAVE_END + 1, 3, 34)
    organ(w, plan)


# the height of the highest pipe at each distance from the middle of the case
PIPES = (17, 16, 15, 20, 21, 16, 17, 25, 27)


def organ(w, plan):
    """The great organ on its loft over the door of arrival: two tall towers, two lesser ones and the flats between."""
    front, back = NAVE_END - 3, NAVE_END
    hw = nave_half(front)
    for x in range(-hw, hw + 1):
        for z in range(front, back + 1):
            w.set(x, 11, z, 'gilded_blackstone' if z == front else 'dark_oak_planks')
        w.set(x, 10, back, 'polished_blackstone_bricks')
        if x % 4 == 0:                                                    # corbels under the loft
            w.set(x, 10, back - 1, 'polished_blackstone_bricks')
            w.set(x, 10, back - 2, 'polished_blackstone_brick_stairs[facing=south,half=top]')
            w.set(x, 9, back, 'gilded_blackstone')
        if abs(x) > 2:
            w.set(x, 12, front, 'polished_blackstone_brick_wall')
    for s in (-1, 1):
        for y in range(7, 11):
            w.set(s * (hw - 1), y, front, 'polished_blackstone_wall')
        w.set(s * (hw - 1), 10, front + 1, 'lantern[hanging=true]')
    for x in range(-8, 9):
        a, top = abs(x), PIPES[abs(x)]
        tower_ = a in (3, 4, 7, 8)
        z = back - 2 if tower_ else back - 1
        if not tower_:
            top -= (a + 1) % 2                                            # the flats step like a rank of pipes
        for y in range(12, back + 40):                                    # the dark case behind the pipes
            if y > top + 1:
                break
            w.set(x, y, back, 'dark_oak_planks' if y < top + 1 else 'gilded_blackstone')
        w.set(x, 12, z, 'dark_oak_planks')
        w.set(x, 13, z, 'hall_organ_mouth')
        for y in range(14, top + 1):
            w.set(x, y, z, 'hall_organ_pipe')
        if tower_:
            for zz in range(z, back):
                w.set(x, 12, zz, 'dark_oak_planks')
                w.set(x, top + 1, zz, 'gilded_blackstone')
        if a in (3, 8):
            w.set(x, top + 2, z, 'candle[candles=4,lit=true]')
    for x in (-9, 9, -5, 5, -2, 2):                                       # carved uprights between the ranks
        if abs(x) == 9:
            for y in range(12, 28):
                w.set(x, y, back - 1, 'stripped_dark_oak_log[axis=y]')
            w.set(x, 28, back - 1, 'gold_block')
    for x in (-1, 0, 1):                                                  # the console and its bench
        w.set(x, 12, front + 1, 'dark_oak_stairs[facing=south]')
    w.set(-2, 12, front + 1, 'gothic_candelabra[facing=north]')
    w.set(2, 12, front + 1, 'gothic_candelabra[facing=north]')
    plan['organ'] = [0, 15, back - 2]


def r_in_drum(x, z):
    return math.hypot(x, z) <= R + 2.4


# --------------------------------------------------------------------------- the wings

STYLE = {
    'vampire': dict(wall='deepslate_bricks', trim='polished_blackstone_bricks', floor='polished_blackstone_bricks', alt='red_nether_bricks',
                    carpet='red_carpet', roof='deepslate_tiles', post='polished_blackstone', accent='red_stained_glass', statue='lord',
                    banner='vesper_banner', chandelier='vesper_grand_chandelier'),
    'wolf': dict(wall='stone_bricks', trim='spruce_planks', floor='spruce_planks', alt='stripped_spruce_wood', carpet='light_gray_carpet',
                 roof='dark_oak_planks', post='stripped_spruce_log[axis=y]', accent='light_blue_stained_glass', statue='wolf',
                 banner='frost_banner', chandelier='antler_chandelier'),
    'hunter': dict(wall='calcite', trim='smooth_quartz', floor='smooth_stone', alt='cut_copper', carpet='blue_carpet', roof='waxed_oxidized_cut_copper',
                   post='quartz_pillar[axis=y]', accent='yellow_stained_glass', statue='knight', banner='dawn_banner',
                   chandelier='dawn_grand_chandelier'),
}


def wing(w, name):
    """A gallery: a hall of colossi, then the thresholds of the two pairs of domains with a gate between them, then its end."""
    s = STYLE[name]
    ax, az = WINGS[name]
    r = Room(w, 0, 0, (ax, az))                                           # u = distance from the centre, v = across
    for u in range(27, WEND + 1):
        hall = u < 46
        hw = 12 if 29 <= u <= 43 else 7
        for v in range(-hw, hw + 1):
            a = abs(v)
            f = s['floor'] if a < 4 else s['alt'] if a in (4, 6) else s['trim']
            if hall and (u - 36) ** 2 + v * v < 30:
                f = s['post'] if (u - 36) ** 2 + v * v > 18 else s['alt'] if (u + v) % 2 else s['trim']
            r.set(u, v, 0, f)
            r.set(u, v, -1, s['wall']) if a == hw else None
        if a <= 2:
            pass
        for v in (-1, 0, 1):
            if not (hall and (u - 36) ** 2 + v * v < 30):
                r.set(u, v, 1, s['carpet'])
        # the roof: each blood builds its own
        def roof_at(a, u=u, hw=hw, hall=hall):
            if name == 'vampire':
                return 13 + int(round((9 if hall else 5) * math.sqrt(max(0.0, 1 - (min(a, hw) / (hw + 1.0)) ** 1.4))))
            if name == 'wolf':
                return 14 + hw - min(a, hw)
            return 13 + int(round(math.sqrt(max(0, (hw + .5) ** 2 - min(a, hw) ** 2)) * (1.0 if hall else .7)))

        for v in range(-hw, hw + 1):
            a = abs(v)
            if name != 'wolf':                                            # the thickness that ties each course to the next
                for y in range(roof_at(a + 1) + 1 if a < hw else 13, roof_at(a)):
                    r.set(u, v, y, s['wall'] if a == hw else s['roof'])
            if name == 'vampire':
                top = roof_at(a)
                r.set(u, v, top, 'calcite' if u % 8 == 0 else s['roof'])
                r.set(u, v, top + 1, s['roof'])
                if u % 8 == 0:
                    r.set(u, v, top - 1, s['trim'])
                elif a < 2 and u % 8 in (3, 4, 5):
                    r.set(u, v, top, s['accent']); r.set(u, v, top + 1, s['accent'])
            elif name == 'wolf':
                top = 14 + (hw - a) // 1
                if u % 5 == 0:
                    r.set(u, v, top, 'stripped_dark_oak_log[axis=V]' if a % 2 else 'dark_oak_planks')
                    r.set(u, v, 14, 'stripped_spruce_log[axis=V]')
                elif a >= 4:
                    r.set(u, v, top, s['roof'])
                r.set(u, 0, 15 + hw, 'stripped_dark_oak_log[axis=U]')
            else:
                top = roof_at(a)
                open_ = a < 3 and u % 8 not in (0, 1)
                r.set(u, v, top, 'white_stained_glass' if open_ else 'gold_block' if u % 8 == 0 else s['roof'])
    # the hall of colossi
    for u in range(27, 47):
        hw = 12 if 29 <= u <= 43 else 7
        for side in (-1, 1):
            step = u in (29, 43)
            for v in (range(7, 13) if step else (hw,)):
                for y in range(1, 24 if step else 17):
                    if y > 16 and r.has(u, side * v, y):
                        continue
                    b = s['trim'] if y in (1, 9, 16) else s['post'] if step and v in (7, 12) else s['wall']
                    r.set(u, side * v, y, b)
    for side in (-1, 1):
        for v in range(-6, 7):                                            # one great lancet in each bay of the hall
            u = 36 + v
            for y in range(3, 14):
                if y <= 9 + int(round(4 * math.sqrt(max(0, 1 - (abs(v) / 7.0) ** 1.5)))):
                    frame = abs(v) == 6 or v % 3 == 0 or y == 8
                    r.set(u, side * 12, y, s['post'] if frame else s['accent'])
                    r.set(u, side * 13, y, s['wall'] if frame else 'pearlescent_froglight' if (v + y) % 3 == 0 else s['trim'])
        for u in (32, 40):
            x, z = r.xz(u, side * 8)
            fx, fz = r.xz(0, -side)
            statue(w, x, 1, z, (fx, fz), s['statue'])
            r.set(u + (3 if u == 32 else -3), side * 11, 7, f'{s["banner"]}[facing={"L" if side > 0 else "R"}]')
    for u in (36,):
        x, z = r.xz(u, 0)
        hang(w, x, z, 14, s['chandelier'] + ('[facing=north]' if 'antler' in s['chandelier'] else ''), 40)
    # the gates: before the first thresholds, between the pairs, and before the end
    for u in (46, 78, 110):
        for v in range(-7, 8):
            for y in range(1, 17):
                if y <= arch_top(v, 4, 7, 5) and abs(v) <= 4:
                    continue
                r.set(u, v, y, s['post'] if abs(v) in (5, 7) else s['accent'] if y in (13, 14) and abs(v) < 3 else s['trim'] if y in (1, 9, 16) or y <= arch_top(v, 5, 8, 6) else s['wall'])
        if u != 110:
            for side in (-6, 6):
                r.set(u - 1, side, 4, s['trim'])
                r.set(u - 1, side, 5, 'candle[candles=4,lit=true]')
    for u in (54, 70, 86, 102):
        x, z = r.xz(u, 0)
        hang(w, x, z, 11, s['chandelier'] + ('[facing=north]' if 'antler' in s['chandelier'] else ''), 40)
    for side in (-1, 1):
        x, z = r.xz(WEND + 3, side * 11)
        tower(w, x, z, 4, 30 if name != 'wolf' else 26, glass={'vampire': 'red_stained_glass', 'wolf': 'ochre_froglight', 'hunter': 'yellow_stained_glass'}[name])
    if name == 'wolf':
        return
    core_, mid, rim = (('gold_block', 'red_stained_glass', 'purple_stained_glass') if name == 'vampire'
                       else ('ochre_froglight', 'yellow_stained_glass', 'white_stained_glass'))
    for v in range(-7, 8):                                                # the great window that closes the wing
        for y in range(1, 20):
            rr = math.hypot(v, y - 9)
            ang = math.degrees(math.atan2(y - 9, v)) % 45
            if rr <= 6.5:
                b = core_ if rr < 1.5 else s['trim'] if ang < 7 or rr > 5.6 or 3 < rr < 3.8 else mid if rr < 3 else rim
                r.set(WEND + 1, v, y, b)
                r.set(WEND + 2, v, y, 'pearlescent_froglight' if (v + y) % 3 == 0 else s['trim'])
            else:
                r.set(WEND + 1, v, y, s['trim'] if abs(v) == 7 or y in (1, 16) else s['wall'])


# --------------------------------------------------------------------------- the thresholds

# line: floor, wall, post of its threshold; two things that live in its courts; open to the sky inside
THEME = {
    'vesper': ('polished_blackstone', 'dark_oak_planks', 'gilded_blackstone', ('gothic_candelabra[facing=north]', 'candle[candles=4,lit=true]'), False),
    'strigoi': ('gravemire', 'deepslate', 'bone_block[axis=y]', ('skull_pile', 'bone_pile'), False),
    'lilin': ('polished_blackstone', 'polished_blackstone_bricks', 'stripped_dark_oak_log[axis=y]', ('amethyst_cluster[facing=up]', 'purple_candle[candles=4,lit=true]'), False),
    'draugr': ('deepslate_tiles', 'deepslate_bricks', 'polished_deepslate', ('skull_candles', 'soul_campfire[lit=true]'), False),
    'frost': ('snow_block', 'packed_ice', 'stripped_spruce_log[axis=y]', ('rime_crystal[facing=up]', 'soul_lantern[hanging=false]'), True),
    'moonhowl': ('moss_block', 'mossy_cobblestone', 'calcite', ('howl_stone', 'fern'), True),
    'bloodmaw': ('red_sandstone', 'red_terracotta', 'bone_block[axis=y]', ('sharpened_stake', 'skull_pike'), True),
    'thornhide': ('moss_block', 'dark_oak_wood', 'mangrove_roots', ('flowering_azalea', 'fern'), True),
    'bjorn': ('spruce_planks', 'spruce_planks', 'stripped_dark_oak_log[axis=y]', ('barrel[facing=up]', 'campfire[lit=true]'), False),
    'dawn': ('cut_sandstone', 'smooth_sandstone', 'quartz_pillar[axis=y]', ('sunstone_lamp', 'candle[candles=3,lit=true]'), False),
    'gunwarden': ('coarse_dirt', 'spruce_log[axis=y]', 'stripped_spruce_log[axis=y]', ('barrel[facing=up]', 'hay_block[axis=y]'), True),
    'arcanum': ('dark_prismarine', 'dark_prismarine', 'waxed_cut_copper', ('end_rod[facing=up]', 'waxed_copper_block'), False),
    'nightblade': ('cobbled_deepslate', 'deepslate_bricks', 'polished_blackstone', ('barrel[facing=up]', 'soul_lantern[hanging=false]'), True),
}


def threshold(w, line, r):
    """Gallery wall with its portal and windows, a stair in the domain's own stuff up or down to it, courts either side, and the
    domain's open front. {@code r} is the domain's room on the finished world; u runs from -GAP (gallery wall) to 0 (domain)."""
    floor, wall, post, props, outside = THEME[line]
    top_h = HEIGHT[line]
    colour = GLASS_OF[line]
    name = 'wolf' if line == 'bjorn' else SLOTS[line][0]
    s = STYLE[name]
    level = lambda u: int(math.floor(top_h * (u + GAP) / GAP + .5))
    low = min(0, top_h)
    G = -GAP
    # the gallery wall
    wy0 = 2 if top_h <= 0 else min(7, top_h)
    for v in range(-15, 16):
        for y in range(low - 1, 18):
            a = abs(v)
            if a <= 3 and 1 <= y <= arch_top(v, 3, 6 + max(0, min(3, top_h)), 4):
                r.set(G, v, y, 'air')
                continue
            b = s['trim'] if y in (0, 17) else s['wall']
            if a <= 5 and 1 <= y <= arch_top(v, 5, 7 + max(0, min(3, top_h)), 5):
                b = f'{colour}_concrete' if a == 4 else post
            if 6 <= a <= 12 and y > 0:
                edge = arch_top(a - 9, 3, wy0 + 4, 3)
                if wy0 <= y <= edge:
                    b = post if a == 9 else 'air'
                elif y == wy0 - 1 or y == edge + 1:
                    b = post
            if a == 14:
                b = post
            r.set(G, v, y, b)
    r.set(G, 0, 15, f'{line}_crest[facing=B]')
    for v in (-5, 5):
        r.set(G - 1, v, 1, s['trim'])
        r.set(G - 1, v, 2, f'{line}_brazier[lit=true]')
    for v in (-13, 13):
        r.set(G - 1, v, 8, f'{line}_banner[facing=B]')
    # the domain's ground spills into the gallery
    for du in range(1, 6):
        for v in range(-6, 7):
            m = du * 1.3 + abs(v) + noise(du, v, 2, 33) * 3
            if m < 7.5:
                r.set(G - du, v, 0, floor if m < 6 else f'{colour}_concrete')
                if r.get(G - du, v, 1) and 'carpet' in r.get(G - du, v, 1):
                    r.set(G - du, v, 1, 'air')
    # the stair
    prev = 0
    for u in range(G + 1, 1):
        lv = level(u)
        for v in range(-4, 5):
            for y in range(low - 1, min(lv, prev)):
                r.set(u, v, y, wall)
            if abs(v) <= 3:
                if lv > prev:
                    r.set(u, v, lv, stairs_for(floor) + '[facing=F]')
                elif lv < prev:
                    r.set(u, v, prev, stairs_for(floor) + '[facing=B]')
                    r.set(u, v, lv, floor)
                else:
                    r.set(u, v, lv, floor)
                for y in range(max(lv, prev) + 1, max(lv, prev) + 6):
                    if u < 0:
                        r.set(u, v, y, 'air')
            elif u < 0:
                for y in range(min(lv, prev), max(lv, prev) + 2):
                    r.set(u, v, y, wall)
                r.set(u, v, max(lv, prev) + 2, post if u % 3 == 0 else wall)
                if u % 3 == 0:
                    for y in range(max(lv, prev) + 3, max(lv, prev) + 7):
                        r.set(u, v, y, post)
        if u < 0 and u % 3 == 0:
            for v in range(-4, 5):
                r.set(u, v, max(lv, prev) + 7, post if abs(v) < 4 else wall)
            r.set(u, 0, max(lv, prev) + 6, 'soul_lantern[hanging=true]' if line in ('draugr', 'strigoi', 'nightblade', 'frost', 'lilin') else 'lantern[hanging=true]')
        prev = lv
    # the courts either side: banks climbing to a high domain, a sunken yard before a low one
    for u in range(G + 1, 0):
        for v in list(range(-15, -4)) + list(range(5, 16)):
            lv = level(u) if top_h > 0 else top_h
            if abs(v) == 15:
                for y in range(low - 1, max(0, top_h) + 3):
                    r.set(u, v, y, wall)
                continue
            for y in range(low - 1, lv):
                r.set(u, v, y, wall)
            r.set(u, v, lv, floor if h(u, v, len(line)) < .8 else wall)
            k = h(u, v, 40 + len(line))
            if k < .09 and abs(v) > 5 and abs(v) < 14:
                r.set(u, v, lv + 1, props[int(k * 1000) % 2])
    # the domain's front: open to the sky, or a screen of three arches
    for v in range(-15, 16):
        a = abs(v)
        if r.get(0, v, 0) is None:
            r.set(0, v, top_h, floor) if False else None
        if not r.has(0, v, top_h):
            r.set(0, v, top_h, floor)
        for y in range(low - 1, top_h):
            if not r.has(0, v, y) and a > 3:
                r.set(0, v, y, wall)
        if a <= 3:
            continue
        if outside:
            tall = 7 if a in (4, 5, 14, 15) else 1
            for y in range(1, tall + 1):
                if not r.has(0, v, top_h + y):
                    r.set(0, v, top_h + y, post if tall > 1 else wall)
            if tall > 1:
                r.set(0, v, top_h + tall + 1, 'soul_lantern[hanging=false]') if a in (4, 14) else None
        else:
            for y in range(1, 15):
                if r.has(0, v, top_h + y):
                    continue
                if a <= 4 and y <= arch_top(v, 4, 6, 4):
                    continue
                if 6 <= a <= 12 and 2 <= y <= arch_top(a - 9, 3, 5, 3):
                    continue
                if y > 12 + (a % 2):
                    continue
                r.set(0, v, top_h + y, post if a in (5, 13) or y == 10 else wall)


def stairs_for(block):
    base_ = block.split('[')[0]
    return {'polished_blackstone': 'polished_blackstone_stairs', 'gravemire': 'cobbled_deepslate_stairs', 'deepslate_tiles': 'deepslate_tile_stairs',
            'snow_block': 'diorite_stairs', 'moss_block': 'mossy_cobblestone_stairs', 'red_sandstone': 'red_sandstone_stairs', 'spruce_planks': 'spruce_stairs',
            'cut_sandstone': 'sandstone_stairs', 'coarse_dirt': 'spruce_stairs', 'dark_prismarine': 'dark_prismarine_stairs', 'cobbled_deepslate': 'cobbled_deepslate_stairs'}[base_]


def core(w, plan):
    global _W
    _W = w
    rotunda(w, plan)
    nave(w, plan)
    for name in WINGS:
        wing(w, name)
    for x, z in ((-22, -22), (22, -22), (-22, 22), (22, 22)):
        tower(w, x, z, 4, 38 if z < 0 else 32, base=DEEP - 2)


# --------------------------------------------------------------------------- the floating rock beneath

def seal(w):
    """Everything with a floor gets rock under it, tapering to points: the Hall floats."""
    cols = {}
    for (x, y, z), s in w.b.items():
        if y <= 0:
            cols[(x, z)] = min(y, cols.get((x, z), 0))
    dist = {}
    frontier = [c for c in cols if any(n not in cols for n in ((c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)))]
    for c in frontier:
        dist[c] = 1
    while frontier:
        nxt = []
        for x, z in frontier:
            for c in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                if c in cols and c not in dist:
                    dist[c] = dist[(x, z)] + 1
                    nxt.append(c)
        frontier = nxt
    for (x, z), low in cols.items():
        depth = 1 + min(8, int(dist[(x, z)] * .55 + noise(x, z, 4, 7) * 3 - 1))
        for y in range(low - 1, -depth - 1, -1):
            w.set(x, y, z, 'deepslate' if h(x, y, z) > .25 else 'blackstone')
        if h(x, z, 91) < .008 and dist[(x, z)] > 3:
            for k in range(1, 5):
                w.set(x, -depth - k, z, 'blackstone' if k < 3 else 'blackstone_wall')
