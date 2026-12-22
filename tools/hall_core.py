"""Core of the Hall of Oaths: layout, the Domain record, the rotunda of the Corona, the processional nave, the three wings."""
import math

import hall_lib as L
from hall_lib import Room, h, pick, noise

# wing axis, then the domains: name -> (wing, distance of the slot along the wing, side)
WINGS = {'vampire': (-1, 0), 'wolf': (0, -1), 'hunter': (1, 0)}
SLOTS = {
    'vesper': ('vampire', 56, 1), 'strigoi': ('vampire', 56, -1), 'lilin': ('vampire', 87, 1), 'draugr': ('vampire', 87, -1),
    'frost': ('wolf', 56, -1), 'moonhowl': ('wolf', 56, 1), 'bloodmaw': ('wolf', 87, -1), 'thornhide': ('wolf', 87, 1),
    'dawn': ('hunter', 56, -1), 'gunwarden': ('hunter', 56, 1), 'arcanum': ('hunter', 87, -1), 'nightblade': ('hunter', 87, 1),
}
# Corona order, clockwise from the north (angles in degrees): the sockets and the thrones follow it
LINE_ORDER = ['frost', 'moonhowl', 'bjorn', 'bloodmaw', 'thornhide', 'dawn', 'gunwarden', 'arcanum', 'nightblade', 'vesper', 'strigoi', 'lilin', 'draugr']


def room(w, line):
    if line == 'bjorn':
        return Room(w, 0, -103, (0, -1))
    wing, d, side = SLOTS[line]
    ax, az = WINGS[wing]
    lx, lz = (-az, ax)
    return Room(w, ax * d + lx * side * 7, az * d + lz * side * 7, (lx * side, lz * side))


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
OPEN_HALF = {'south': 8, 'north': 7, 'west': 7, 'east': 7}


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


def rotunda(w, plan):
    for x in range(-27, 28):
        for z in range(-27, 28):
            r = math.hypot(x, z)
            if r > R + 2.4:
                continue
            ang = (math.degrees(math.atan2(x, -z)) + 360) % 360           # 0 = north, clockwise
            sector = int(((ang + 180 / 13) % 360) // (360 / 13))
            # floor: the seal of the Compact, thirteen rays, one to each oath
            ray = abs(((ang - sector * 360 / 13 + 180) % 360) - 180) * math.pi / 180 * r
            if r < 1.6:
                f = 'crying_obsidian'
            elif r < 2.6:
                f = 'gold_block'
            elif r < 3.6:
                f = 'polished_blackstone'
            elif 8.6 < r < 9.6 or 18.4 < r < 19.4:
                f = 'chiseled_polished_blackstone' if r > 12 else 'gilded_blackstone'
            elif 9.6 <= r < 18.4 and ray < .75:
                f = f'{GLASS_OF[LINE_ORDER[sector]]}_concrete'
            elif r < 8.6:
                f = 'polished_deepslate' if (int(r) % 2) else 'deepslate_tiles'
            elif r > R - 1.5:
                f = 'polished_blackstone_bricks'
            else:
                f = 'deepslate_tiles' if (x // 3 + z // 3) % 2 else 'polished_deepslate'
            if 12.6 < r < 13.6 and ray < .9:
                f = 'ochre_froglight'
            w.set(x, 0, z, f)
            # drum wall with four great arches and lancet windows between
            if R - .4 < r <= R + 2.4:
                op = opening(x, z)
                for y in range(1, 21):
                    if op and y <= arch_top(op[1], OPEN_HALF[op[0]], 9, 8):
                        continue
                    b = 'polished_blackstone_bricks' if y in (1, 10, 20) else 'deepslate_bricks'
                    pier = (ang % (360 / 26)) * math.pi / 180 * r < 2.0
                    if op and y <= arch_top(op[1], OPEN_HALF[op[0]], 9, 8) + 2:
                        b = 'chiseled_polished_blackstone'
                    elif pier:
                        b = 'gilded_blackstone' if y in (10, 19) else 'calcite'
                    elif 11 < y < 19 and R + .4 < r:
                        if r > R + 1.4:
                            b = 'pearlescent_froglight' if y == 15 else 'deepslate_bricks'
                        else:
                            b = f'{GLASS_OF[LINE_ORDER[sector]]}_stained_glass'
                    elif 11 < y < 19:
                        continue
                    w.set(x, y, z, b)
                if pier_at(ang, r) and r > R + 1.4:                       # buttress pinnacles outside the drum
                    for y in range(21, 25):
                        w.set(x, y, z, 'polished_blackstone_brick_wall' if y > 22 else 'polished_blackstone_bricks')
    dome(w)
    thrones(w)
    corona(w)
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
    for dx, dz in CX.values():                                            # candelabra flanking every arch
        lat = 9 if dz == 1 else 8.5
        for s in (-1, 1):
            x, z = round(dx * (R - 2.6) - dz * s * lat), round(dz * (R - 2.6) + dx * s * lat)
            w.set(x, 1, z, 'chiseled_polished_blackstone')
            w.set(x, 2, z, 'gothic_candelabra[facing=north]')
    for i in range(13):                                                    # a lantern under every rib, low enough to light the floor
        a = math.radians((i + .5) * 360 / 13)
        x, z = round(16.5 * math.sin(a)), round(-16.5 * math.cos(a))
        hang(w, x, z, 14 if i % 2 else 12, 'lantern[hanging=true]')
    plan['core'] = {
        'emitters': [{'at': [0, 23, 0], 'p': 'orbit:end_rod:10.6', 'n': 3, 'd': [0, 0, 0], 's': .02, 't': 4},
                     {'at': [0, 2, 0], 'p': 'orbit:dust:ffd860:1.0:2.4', 'n': 4, 'd': [0, 0, 0], 's': .12, 't': 4},
                     {'at': [0, 12, 0], 'p': 'end_rod', 'n': 2, 'd': [10, 7, 10], 's': .004, 't': 8},
                     {'at': [0, 8, 48], 'p': 'white_ash', 'n': 10, 'd': [7, 6, 18], 's': 0, 't': 5}],
        'sounds': [{'at': [0, 8, 0], 'id': 'block.beacon.ambient', 't': 90, 'v': 1.2, 'p': .55},
                   {'at': [0, 8, 45], 'id': 'ambient.soul_sand_valley.mood', 't': 400, 'v': .8, 'p': .7}],
    }
    plan['sockets'] = {line: [round(11 * math.sin(math.radians(i * 360 / 13)), 2), 18.6, round(-11 * math.cos(math.radians(i * 360 / 13)), 2)]
                       for i, line in enumerate(LINE_ORDER)}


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
        w.set(x, 1, z, f'polished_blackstone_stairs[facing={face}]')
        for y in range(1, 6):
            w.set(bx, y, bz, 'gilded_blackstone' if y == 5 else 'polished_blackstone')
        w.set(bx, 6, bz, 'candle[candles=3,lit=true]')
        step = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}[inward]
        w.set(bx + step[0], 4, bz + step[1], f'{line}_banner[facing={inward}]')


# --------------------------------------------------------------------------- the processional nave

def nave(w, plan):
    for z in range(26, 76):
        for x in range(-12, 13):
            a = abs(x)
            if a > 10:
                continue
            f = 'polished_deepslate' if a > 5 else 'deepslate_tiles'
            if a == 5:
                f = 'chiseled_polished_blackstone' if z % 6 == 0 else 'polished_blackstone'
            w.set(x, 0, z, f)
            if a <= 2 and z < 72:
                w.set(x, 1, z, 'purple_carpet' if a < 2 else 'black_carpet')
            top = 17 + int(round(9 * math.sqrt(max(0.0, 1 - (a / 11.0) ** 1.6))))
            if z <= 72:
                rib = z % 6 == 0
                w.set(x, top, z, ('calcite' if a % 5 else 'gilded_blackstone') if rib else 'deepslate_tiles')
                w.set(x, top + 1, z, 'deepslate_tiles') if not rib else w.set(x, top + 1, z, 'polished_blackstone_bricks')
                if rib:
                    w.set(x, top - 1, z, 'calcite' if a % 5 else 'gilded_blackstone')
                if x == 0:
                    w.set(x, top + 2, z, 'polished_blackstone_wall')
        for side in (-10, 10):
            for y in range(1, 18):
                m = z % 6
                b = 'polished_blackstone_bricks' if y in (1, 10, 17) else 'deepslate_bricks'
                if m == 0:
                    b = 'polished_blackstone'
                elif 2 <= m <= 4 and 11 <= y <= 15 and not (y == 15 and m != 3):
                    b = 'purple_stained_glass'
                w.set(side, y, z, b)
            out = side + (1 if side > 0 else -1)
            if z % 6 in (2, 3, 4):
                for y in range(11, 16):
                    w.set(out, y, z, 'pearlescent_froglight' if y == 13 and z % 6 == 3 else 'deepslate_bricks')
            if z % 6 == 0:
                for y in range(1, 20):
                    w.set(out, y, z, 'polished_blackstone_bricks')
                w.set(out + (1 if side > 0 else -1), 12, z, 'polished_blackstone_brick_stairs[facing=%s]' % ('west' if side > 0 else 'east'))
                for y in range(1, 12):
                    w.set(out + (1 if side > 0 else -1), y, z, 'polished_blackstone_bricks')
                w.set(out, 20, z, 'polished_blackstone_brick_wall')
    # arcades: two rows of clustered piers with pointed arches, side aisles behind them
    for z in range(30, 71, 8):
        for s in (-1, 1):
            x = 7 * s
            for y in range(1, 11):
                w.set(x, y, z, 'gilded_blackstone' if y == 10 else 'polished_blackstone' if y == 1 else 'calcite')
            w.set(x, 11, z, 'chiseled_polished_blackstone')
            w.set(x, 12, z, 'polished_blackstone_bricks')
            w.set(x - s, 8, z, f'soul_lantern[hanging=true]')
            w.set(x - s, 9, z, 'polished_blackstone_brick_slab[type=top]')
            if z + 8 <= 70:
                for k in range(1, 8):
                    yy = 10 + min(k, 8 - k)
                    w.set(x, yy, z + k, 'calcite')
                    w.set(x, yy + 1, z + k, 'polished_blackstone_bricks')
            for k in (2, 3):                                              # tie the arches to the outer wall
                w.set(x + s * (k - 1), 12, z, 'polished_blackstone_bricks')
                w.set(x + s * k, 12, z, 'polished_blackstone_bricks')
    for z in range(34, 68, 8):
        hang(w, 0, z, 13, 'vesper_grand_chandelier' if z % 16 else 'dawn_grand_chandelier')
        for s, banner in ((-1, 'vesper_banner'), (1, 'dawn_banner')):
            w.set(9 * s, 6, z, f'{banner}[facing={"east" if s < 0 else "west"}]')
            w.set(9 * s, 1, z, 'polished_blackstone_brick_wall')
            w.set(9 * s, 2, z, 'candle[candles=4,lit=true]')
    for i, line in enumerate(LINE_ORDER):                                  # the thirteen oaths march up the aisles
        s = -1 if i % 2 == 0 else 1
        z = 66 - (i // 2) * 6 - 2
        w.set(9 * s, 7, z, f'{line}_banner[facing={"east" if s < 0 else "west"}]')
        w.set(9 * s, 1, z, f'{line}_brazier[lit=true]')
    for z in range(29, 72, 6):
        for s in (-1, 1):
            hang(w, 9 * s, z + 2, 6, 'lantern[hanging=true]')
    # the rose window at the back, above the door of arrival
    for x in range(-10, 11):
        for y in range(1, 27):
            top = 17 + int(round(9 * math.sqrt(max(0.0, 1 - (abs(x) / 11.0) ** 1.6))))
            if y > top:
                continue
            r = math.hypot(x, y - 15)
            ang = math.degrees(math.atan2(y - 15, x)) % 30
            b = 'deepslate_bricks'
            if r <= 7.4:
                b = 'gold_block' if r < 1.3 else ('polished_blackstone' if ang < 5 and r < 6.6 or 3.6 < r < 4.4 or r > 6.6 else ('red_stained_glass' if r < 3.6 else 'blue_stained_glass' if r < 5.5 else 'purple_stained_glass'))
                w.set(x, y, 74, 'pearlescent_froglight' if (x % 3 == 0 and y % 3 == 0) else 'black_concrete')
                w.set(x, y, 73, b)
            else:
                w.set(x, y, 73, 'polished_blackstone_bricks' if y in (1, 10, 17) or abs(x) == 10 else b)
    # lore lecterns by the first piers, the way out beside the door of arrival
    for i, (x, z, book) in enumerate(((-5, 62, 'compact'), (5, 58, 'vampire'), (-5, 54, 'werewolf'), (5, 50, 'hunter'))):
        w.set(x, 1, z, 'lectern[facing=south,has_book=true]')
        plan['lecterns'].append({'pos': [x, 1, z], 'book': book, 'facing': 'south'})
        w.set(x + (1 if x < 0 else -1), 1, z, 'gothic_candelabra[facing=south]')
    w.set(5, 1, 69, 'hall_return_stone')
    w.set(4, 1, 70, 'bloodfire_brazier[lit=true]')
    w.set(6, 1, 70, 'hunter_brazier[lit=true]')
    plan['return'] = [5, 1, 69]
    plan['spawn'] = [0, 1, 68]


# --------------------------------------------------------------------------- the wings

STYLE = {
    'vampire': dict(wall='deepslate_bricks', trim='polished_blackstone_bricks', floor='polished_blackstone_bricks', alt='red_nether_bricks',
                    carpet='red_carpet', roof='deepslate_tiles', post='polished_blackstone', lamp='lantern[hanging=true]', glass='red_stained_glass',
                    banner='vesper_banner', chandelier='vesper_grand_chandelier'),
    'wolf': dict(wall='stone_bricks', trim='spruce_planks', floor='spruce_planks', alt='stripped_spruce_wood', carpet='light_gray_carpet',
                 roof='dark_oak_planks', post='stripped_spruce_log[axis=y]', lamp='soul_lantern[hanging=true]', glass='light_blue_stained_glass',
                 banner='frost_banner', chandelier='antler_chandelier'),
    'hunter': dict(wall='calcite', trim='smooth_quartz', floor='smooth_stone', alt='cut_copper', carpet='blue_carpet', roof='waxed_oxidized_cut_copper',
                   post='quartz_pillar[axis=y]', lamp='lantern[hanging=true]', glass='yellow_stained_glass', banner='dawn_banner',
                   chandelier='dawn_grand_chandelier'),
}


def wing(w, name):
    s = STYLE[name]
    ax, az = WINGS[name]
    r = Room(w, 0, 0, (ax, az))                                           # u = distance from the centre, v = across
    end = 102
    for u in range(27, end + 1):
        hw = 7
        for v in range(-hw, hw + 1):
            a = abs(v)
            f = s['floor'] if a < 5 else s['alt'] if a == 5 else s['trim']
            r.set(u, v, 0, f)
            if u < 42:
                top = 10 + int(round(5 * math.sqrt(max(0.0, 1 - (a / 8.0) ** 1.6))))
                r.set(u, v, top, s['trim'] if u % 4 == 0 else s['roof'])
                r.set(u, v, top + 1, s['roof'])
            else:
                top = 13 + (7 - a) // 2
                if u % 6 == 0:
                    r.set(u, v, top, s['post'] if name != 'wolf' else 'stripped_spruce_log[axis=V]')
                    r.set(u, v, top - 1, s['trim']) if a == 6 else None
                if a >= 4 or name != 'wolf':
                    glass = a <= 1 and u % 6 in (2, 3, 4)
                    r.set(u, v, top + 1, s['glass'] if glass else s['roof'])
                    if a in (2, 4, 6):
                        r.set(u, v, top, s['roof']) if u % 6 else None
        for side in (-7, 7):
            for y in range(1, 15):
                b = s['trim'] if y in (1, 9, 14) or u % 6 == 0 else s['wall']
                if u < 42 and y > 12:
                    continue
                r.set(u, side, y, b)
        r.set(u, 0, 1, s['carpet'])
        r.set(u, 1, 1, s['carpet'])
        r.set(u, -1, 1, s['carpet'])
        if u > 42 and u % 6 == 0:
            for side in (-6, 6):
                for y in range(1, 13):
                    r.set(u, side, y, s['post'])
                r.set(u, side + (1 if side < 0 else -1), 8, s['lamp'])
                r.set(u, side + (1 if side < 0 else -1), 9, s['trim'])
        if u in (48, 66, 78, 96):
            x, z = r.xz(u, 0)
            hang(w, x, z, 11, s['chandelier'] + ('[facing=north]' if 'antler' in s['chandelier'] else ''), 30)
        if u in (68, 74, 99):
            r.set(u, -6, 5, f'{s["banner"]}[facing=R]')
            r.set(u, 6, 5, f'{s["banner"]}[facing=L]')
            for side in (-6, 6):
                r.set(u, side, 1, s['trim'])
                r.set(u, side, 2, 'candle[candles=3,lit=true]')
    for u in range(29, 41):                                               # the vestibule: lancets of the pact between pale piers
        for side in (-7, 7):
            inner = side + (1 if side < 0 else -1)
            if (u - 29) % 5 == 0:
                for y in range(1, 11):
                    r.set(u, inner, y, 'calcite' if 1 < y < 10 else 'gilded_blackstone')
                r.set(u, inner + (1 if side < 0 else -1), 6, 'lantern[hanging=false]')
                r.set(u, inner + (1 if side < 0 else -1), 5, s['trim'])
            elif (u - 29) % 5 in (2, 3):
                for y in range(3, 10):
                    r.set(u, side, y, s['glass'])
                    r.set(u, side + (1 if side > 0 else -1), y, 'pearlescent_froglight' if y in (4, 8) else s['trim'])
    if name == 'wolf':
        return
    # the great window that closes the wing, seen from the crossing of the Hall
    core, mid, rim = (('gold_block', 'red_stained_glass', 'purple_stained_glass') if name == 'vampire'
                      else ('ochre_froglight', 'yellow_stained_glass', 'white_stained_glass'))
    for v in range(-7, 8):
        for y in range(1, 18):
            rr = math.hypot(v, y - 9)
            ang = math.degrees(math.atan2(y - 9, v)) % 45
            b = s['wall']
            if rr <= 6.5:
                b = core if rr < 1.5 else s['trim'] if ang < 7 or rr > 5.6 or 3 < rr < 3.8 else mid if rr < 3 else rim
                r.set(103, v, y, b)
                r.set(104, v, y, 'pearlescent_froglight' if (v + y) % 3 == 0 else s['trim'])
            elif y <= 14 + max(0, (7 - abs(v)) // 2):
                r.set(103, v, y, s['trim'] if abs(v) == 7 or y in (1, 14) else b)


def doorway(w, line, d):
    """The wall between a wing and a domain: a pale arch, the oath's colour in glass and floor, its banners and fires."""
    r = d.r
    name = SLOTS[line][0]
    s = STYLE[name]
    colour = GLASS_OF[line]
    for v in range(-15, 16):
        for y in range(0, 17):
            if y == 0:
                r.set(0, v, y, s['trim'])
                continue
            if abs(v) <= 4 and y <= arch_top(v, 4, 6, 4):
                r.set(0, v, y, 'air')
                continue
            frame = abs(v) <= 6 and y <= arch_top(v, 6, 7, 6)
            b = 'calcite' if frame and name != 'hunter' else 'gilded_blackstone' if frame else s['trim'] if y in (1, 9, 14) else s['wall']
            if frame and y <= arch_top(v, 5, 6, 5):
                b = f'{colour}_concrete'
            if 10 <= abs(v) <= 12 and 3 <= y <= arch_top(abs(v) - 11, 1, 7, 2):
                b = f'{colour}_stained_glass'
            if abs(v) in (8, 14) and y < 14:
                b = s['post']
            r.set(0, v, y, b)
    r.set(0, 0, 11, f'{line}_crest[facing=B]')
    for v in (-5, 5):
        r.set(-1, v, 1, s['trim'])
        r.set(-1, v, 2, f'{line}_brazier[lit=true]')
    for v in (-7, 7):
        r.set(-1, v, 7, f'{line}_banner[facing=B]')
    for v in (-6, -5, 5, 6):                                               # the porch: two piers and a hood out into the gallery
        for y in range(1, 9):
            r.set(-1, v, y, 'gilded_blackstone' if y == 8 else s['post'] if abs(v) == 6 else f'{colour}_concrete' if y > 1 else s['trim'])
    for v in range(-6, 7):
        y = arch_top(v, 6, 7, 6) + 2
        r.set(-1, v, y, 'calcite' if name != 'hunter' else 'gilded_blackstone')
        if abs(v) in (5, 6):
            for yy in range(9, y):
                r.set(-1, v, yy, f'{colour}_concrete')
    for v in (-7, 7):                                                      # the lamps of the porch
        r.set(-1, v, 4, s['trim'])
        r.set(-1, v, 3, 'lantern[hanging=true]')
    # a floor seal across the gallery, so the door is known from far off
    for du in range(-6, 0):
        for v in range(-5, 6):
            m = abs(du + 3) * 1.6 + abs(v)
            if 3.6 < m <= 5.2 or m < 1.2:
                r.set(du, v, 0, f'{colour}_concrete')
    for du in (-4, -3, -2):
        for v in (-1, 0, 1):
            if r.has(du, v, 1) and 'carpet' in r.get(du, v, 1):
                r.set(du, v, 1, 'air')


def core(w, plan):
    global _W
    _W = w
    rotunda(w, plan)
    nave(w, plan)
    for name in WINGS:
        wing(w, name)
    for line in SLOTS:
        doorway(w, line, Domain(line, room(w, line)))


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
