"""Core of the Hall of Oaths: the compact plan. A rotunda thirty-one across with the Corona over the seal; the thirteen domains
open straight off it: six on its floor, six on the balcony level above them, one under the arrival. No galleries."""
import math

import hall_lib as L
from hall_lib import Room, h, pick, noise

R = 15                                  # half width of the rotunda floor
CUT = 26                                # its corners are cut where |x| + |z| passes this
UP = 8                                  # the balcony level and the upper domains
DEEP = -7                               # the den under the arrival
CX = {'north': (0, -1), 'east': (1, 0), 'south': (0, 1), 'west': (-1, 0)}
GLASS_OF = {'frost': 'light_blue', 'moonhowl': 'white', 'bjorn': 'blue', 'bloodmaw': 'orange', 'thornhide': 'green', 'dawn': 'yellow',
            'gunwarden': 'brown', 'arcanum': 'cyan', 'nightblade': 'gray', 'vesper': 'red', 'strigoi': 'lime', 'lilin': 'purple', 'draugr': 'black'}
# line: the side of the rotunda its door is on, how far along that side, its floor
DOORS = {'vesper': ('west', 9, 0), 'strigoi': ('west', -9, 0), 'lilin': ('west', 9, UP), 'draugr': ('west', -9, UP),
         'bjorn': ('north', -9, 0), 'thornhide': ('north', 9, 0), 'frost': ('north', -9, UP), 'moonhowl': ('north', 9, UP),
         'dawn': ('east', -9, 0), 'arcanum': ('east', 9, 0), 'gunwarden': ('east', -9, UP), 'nightblade': ('east', 9, UP),
         'bloodmaw': ('south', 0, DEEP)}
HEIGHT = {line: d[2] for line, d in DOORS.items()}
# Corona order, clockwise from the north: the sockets follow it
LINE_ORDER = ['frost', 'moonhowl', 'thornhide', 'gunwarden', 'dawn', 'arcanum', 'nightblade', 'bloodmaw', 'vesper', 'lilin', 'draugr', 'strigoi', 'bjorn']
CLOTH = {'west': ('red_wool', 'purple_wool'), 'north': ('light_blue_wool', 'white_wool'), 'east': ('yellow_wool', 'white_wool'), 'south': ('black_wool', 'red_wool')}


def room(w, line):
    side, lat, _ = DOORS[line]
    if side == 'south':
        return Room(w, 0, 16, (0, 1))
    x, z = {'west': (-16, lat), 'east': (16, lat), 'north': (lat, -16)}[side]
    return Room(w, x, z, CX[side])


def at(side, d, lat):
    """World (x, z) of the point {d} out from the centre toward a side, {lat} across (east on the north side, south on the others)."""
    dx, dz = CX[side]
    if side in ('west', 'east'):
        return dx * d, lat
    return lat, dz * d


class Domain:
    """What a domain builder writes besides blocks. Positions are (u, v, y) of its room."""

    def __init__(self, line, r):
        self.line, self.r, self.w = line, r, r.w
        self.lecterns, self.emitters, self.sounds, self.dwellers, self.approach, self.swear = [], [], [], [], [], []
        self.altar_at = None
        self.manifest_at = None
        self.depth = 16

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
        x0, z0 = r.xz(1, -8)
        x1, z1 = r.xz(self.depth, 8)
        yaw = round(math.degrees(math.atan2(r.f[0], -r.f[1])))
        return {'bounds': [min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1)], 'altar': r.pos(u, v, y), 'front': [-r.f[0], -r.f[1]],
                'manifest': r.pos(mu, mv, my), 'manifestYaw': yaw, 'door': r.pos(0, 0, 1), 'emitters': self.emitters, 'sounds': self.sounds,
                'dwellers': self.dwellers, 'approach': self.approach, 'swear': self.swear}


# --------------------------------------------------------------------------- the rotunda of the Corona

def in_floor(x, z):
    return abs(x) <= R and abs(z) <= R and abs(x) + abs(z) <= CUT


def rotunda(w, plan):
    for x in range(-18, 19):
        for z in range(-18, 19):
            a, b = abs(x), abs(z)
            if a > 16 or b > 16:
                continue
            m = math.hypot(x, z)
            if in_floor(x, z):
                ang = math.degrees(math.atan2(x, -z)) % 360
                sector = int(((ang + 180 / 13) % 360) // (360 / 13))
                ray = abs(((ang - sector * 360 / 13 + 180) % 360) - 180) * math.pi / 180 * m
                if m <= 4.5:
                    f = ('crying_obsidian' if m < 1.6 else 'gold_block' if m < 2.6 else 'polished_blackstone' if m < 3.6 else 'gilded_blackstone')
                else:
                    f = (f'{GLASS_OF[LINE_ORDER[sector]]}_concrete' if ray < .7 and m < 12 else 'ochre_froglight' if ray < .7 and 12 <= m < 13
                         else 'gilded_blackstone' if 8.4 < m < 9.3 else 'polished_deepslate' if int(m) % 3 == 0 else 'deepslate_tiles')
                w.set(x, 0, z, f)
                w.set(x, -1, z, 'polished_blackstone_bricks')
                continue
            if abs(x) + abs(z) > CUT + 3 and a < 16 and b < 16:
                continue
            for y in range(-1, 20):                                       # drum wall and cut corners
                trim = y in (0, UP - 1, UP, 17, 19)
                pier = a in (0, 1, 15, 16) and b in (0, 1, 15, 16) or (a == 16 and b in (0, 16)) or (b == 16 and a in (0, 16))
                w.set(x, y, z, 'polished_blackstone_bricks' if trim else 'polished_blackstone' if pier else 'deepslate_bricks')
    doors(w)
    stairs(w)
    balcony(w)
    den_stair(w)
    for x, z, face, kind in ((-12, -12, (1, 1), 'wolf'), (12, -12, (-1, 1), 'knight'), (-12, 12, (1, -1), 'lord'), (12, 12, (-1, -1), 'knight')):
        statue(w, x, 1, z, (face[0], 0), kind)
    roof(w)
    crystal(w)
    plan['core'] = {
        'emitters': [{'at': [0, 17, 0], 'p': 'orbit:end_rod:7.6', 'n': 3, 'd': [0, 0, 0], 's': .02, 't': 4},
                     {'at': [0, 9, 0], 'p': 'orbit:dust:ff3050:1.3:3.0', 'n': 4, 'd': [0, 0, 0], 's': .09, 't': 3},
                     {'at': [0, 1, 0], 'p': 'orbit:dust:ffd860:1.0:2.4', 'n': 4, 'd': [0, 0, 0], 's': .12, 't': 4},
                     {'at': [0, 8, 0], 'p': 'end_rod', 'n': 2, 'd': [10, 6, 10], 's': .004, 't': 8}],
        'sounds': [{'at': [0, 8, 0], 'id': 'block.beacon.ambient', 't': 90, 'v': 1.0, 'p': .55},
                   {'at': [0, 4, 14], 'id': 'ambient.soul_sand_valley.mood', 't': 400, 'v': .6, 'p': .7}],
    }
    plan['sockets'] = {line: [round(7.6 * math.sin(math.radians(i * 360 / 13)), 2), 15.6, round(-7.6 * math.cos(math.radians(i * 360 / 13)), 2)]
                       for i, line in enumerate(LINE_ORDER)}


def doors(w):
    """Every domain has its own door: a pointed arch in its oath's colour, its crest over it, its banners beside it."""
    for line, (side, lat, floor) in DOORS.items():
        if side == 'south':
            continue
        inward = {'west': 'east', 'north': 'south', 'east': 'west'}[side]
        colour = GLASS_OF[line]
        for k in range(-4, 5):
            for y in range(floor + 1, floor + 8):
                x, z = at(side, 16, lat + k)
                top = floor + arch_top(k, 2, 3, 2)
                if abs(k) <= 2 and y <= top:
                    w.set(x, y, z, 'air')
                elif abs(k) <= 3 and y <= top + 1:
                    w.set(x, y, z, f'{colour}_concrete')
                elif abs(k) == 4 and y <= floor + 5:
                    w.set(x, y, z, 'gilded_blackstone' if y in (floor + 1, floor + 5) else 'polished_blackstone')
        x, z = at(side, 15, lat)
        w.set(x, floor + 7, z, f'{line}_crest[facing={inward}]')
        for k in (-4, 4):
            x, z = at(side, 15, lat + k)
            w.set(x, floor + 5, z, f'{line}_banner[facing={inward}]')
            w.set(x, floor + 2, z, f'{colour}_stained_glass') if floor else None


def stairs(w):
    """A flight on each of the three door sides, between its two doors, from the floor up to the balcony."""
    for side, facing in (('north', 'north'), ('east', 'east'), ('west', 'west')):
        for k in range(UP):
            for lat in range(-2, 3):
                x, z = at(side, 6 + k, lat)
                if abs(lat) == 2:                                         # a rail that climbs beside the treads
                    w.set(x, k + 1, z, 'polished_blackstone_bricks')
                    w.set(x, k + 2, z, 'polished_blackstone_brick_wall')
                    continue
                w.set(x, k + 1, z, f'polished_blackstone_brick_stairs[facing={facing}]')
                if k:
                    w.set(x, k, z, 'polished_blackstone_brick_slab[type=top]')
        cloth = CLOTH[side]
        for lat in (-2, 2):                                               # the colour of the side, at the foot of its stair
            x, z = at(side, 6, lat)
            w.set(x, 3, z, f'{cloth[0][:-5]}_stained_glass')
            w.set(x, 4, z, 'lantern[hanging=false]')


def balcony(w):
    for side in ('north', 'east', 'west'):
        for d in range(11, 16):
            for lat in range(-15, 16):
                x, z = at(side, d, lat)
                if not in_floor(x, z) or abs(lat) > d:
                    continue
                if d <= 12 and abs(lat) <= 2 and (d == 11 or abs(lat) <= 1):
                    continue                                              # the stair comes up through here
                if d == 11:
                    continue
                w.set(x, UP, z, 'gilded_blackstone' if d == 12 else 'polished_blackstone_bricks' if (d + lat) % 3 else 'polished_deepslate')
                if d == 12 and abs(lat) > 1:
                    w.set(x, UP + 1, z, 'polished_blackstone_brick_wall')
                    if abs(lat) % 5 == 4:
                        w.set(x, UP + 2, z, 'lantern[hanging=false]')
                if d == 15 and abs(lat) % 5 == 2:
                    w.set(x, UP - 1, z, 'lantern[hanging=true]')
    # the thirteenth door: under the balcony level on the south there is no balcony, the organ's arch is there


def den_stair(w):
    """Down from the floor, under the foot of the arrival stair, to the den of the Ravagers."""
    for k in range(1, 8):
        z = 5 + k
        for x in range(-1, 2):
            for y in range(DEEP, -k):
                w.set(x, y, z, 'red_terracotta')
            w.set(x, -k + 1, z, 'red_nether_brick_stairs[facing=north]') if False else w.set(x, -k, z, 'red_nether_brick_stairs[facing=north]')
    for z in range(6, 16):
        deep = max(DEEP, -(z - 5))
        for x in (-2, 2):
            for y in range(DEEP, 1):
                w.set(x, y, z, 'red_nether_bricks' if y % 3 else 'polished_blackstone_bricks')
        for x in range(-1, 2):
            if z >= 13:
                w.set(x, DEEP, z, 'red_nether_bricks')
            for y in range(deep + 1, 1 if z <= 10 else min(0, deep + 6)):
                w.set(x, y, z, 'air')
            if z >= 11:
                w.set(x, 0, z, 'polished_blackstone_bricks')
    for z in range(6, 11):
        for x in (-2, 2):
            w.set(x, 1, z, 'red_nether_brick_wall')
    for x in (-1, 0, 1):
        w.set(x, 1, 11, 'red_nether_brick_wall')
    for x in (-2, 2):
        w.set(x, 1, 11, 'red_nether_brick_wall')
        w.set(x, 2, 6, 'lantern[hanging=false]')
    w.set(-2, 2, 11, 'bloodmaw_banner[facing=north]') if False else None
    w.set(2, -3, 13, 'shroomlight')
    w.set(-2, -3, 13, 'shroomlight')


def den_door(w):
    """The mouth of the den, cut after the rooms are in: the passage under the arrival stair runs into it."""
    for x in range(-1, 2):
        for y in range(DEEP + 1, -1):
            w.set(x, y, 16, 'air')
        w.set(x, DEEP, 16, 'red_nether_bricks')


def roof(w):
    """A stepped vault with a lit eye, and the Corona hung under it."""
    for x in range(-16, 17):
        for z in range(-16, 17):
            m = max(abs(x), abs(z), (abs(x) + abs(z)) * 16 / CUT)
            if m > 16.6:
                continue
            y = 20 + max(0, min(6, int((16 - m) / 2)))
            rib = x == 0 or z == 0 or abs(x) == abs(z)
            eye = math.hypot(x, z) < 4.5
            w.set(x, y, z, 'purple_stained_glass' if eye else 'gilded_blackstone' if rib else 'deepslate_tiles')
            w.set(x, y + 1, z, 'pearlescent_froglight' if eye and (x + z) % 2 == 0 else 'deepslate_tiles')
            if not eye:
                for k in (1, 2):
                    w.set(x, y - k, z, 'deepslate_tiles') if (16 - m) % 2 < 1 and k == 1 and y > 20 else None
    for t in range(0, 360, 3):
        x, z = round(7.6 * math.cos(math.radians(t))), round(7.6 * math.sin(math.radians(t)))
        w.set(x, 17, z, 'gold_block')
        if t % 27 == 0 and t > 40:                                        # the ring is broken, as the Corona is
            w.set(x, 18, z, 'gold_block')
    for i in range(6):
        a = math.radians(i * 60 + 20)
        hang(w, round(7.6 * math.cos(a)), round(7.6 * math.sin(a)), 18, 'iron_chain', 27)


def crystal(w):
    """The heart of the Compact: a drop of blood-glass hung in the eye of the Corona, over the seal."""
    for y in range(10, 17):
        rad = (.3, 1.4, 2.4, 2.6, 1.8, 1.0, .4)[y - 10]
        for x in range(-3, 4):
            for z in range(-3, 4):
                m = math.hypot(x, z)
                if m <= rad + .25:
                    w.set(x, y, z, 'shroomlight' if m <= max(0, rad - 1.2) else 'red_stained_glass')
    hang(w, 0, 0, 17, 'iron_chain', 28)


# --------------------------------------------------------------------------- the arrival and the organ

BAY = 27                                # the back wall of the arrival


def arrival(w, plan):
    """A short terrace three steps above the rotunda floor: the guest sees the Corona and every door, and the organ stands behind."""
    for x in range(-8, 9):                                                # the great arch in the south wall
        for y in range(1, 17):
            if abs(x) <= 7 and y <= arch_top(x, 7, 9, 7):
                w.set(x, y, 16, 'air')
            elif y <= arch_top(x, 8, 10, 7) + 0:
                w.set(x, y, 16, 'gilded_blackstone' if y % 4 == 0 else 'polished_blackstone')
    for x in range(-8, 9):
        for z in range(13, BAY + 1):
            if abs(x) == 8:
                if z >= 16:
                    for y in range(0, 26):
                        w.set(x, y, z, 'polished_blackstone' if z % 4 == 0 else 'gilded_blackstone' if y in (3, 10) else 'deepslate_bricks')
                continue
            if z <= 15:
                if abs(x) > 6:
                    continue
                k = z - 12
                for y in range(1, k):
                    w.set(x, y, z, 'polished_blackstone_bricks')
                w.set(x, k, z, 'polished_blackstone_brick_stairs[facing=south]')
                continue
            for y in range(0, 3):
                if not w.has(x, y, z):
                    w.set(x, y, z, 'polished_blackstone_bricks')
            w.set(x, 3, z, 'polished_blackstone' if abs(x) in (3, 7) else 'polished_deepslate' if z % 4 < 2 else 'deepslate_tiles')
            if abs(x) <= 1 and z < BAY - 2:
                w.set(x, 4, z, 'red_carpet')
            top = 22 + int(round(5 * math.sqrt(max(0.0, 1 - (abs(x) / 9.0) ** 2))))
            w.set(x, top, z, 'calcite' if z % 5 == 0 else 'deepslate_tiles')
            w.set(x, top + 1, z, 'deepslate_tiles')
    for x in range(-8, 9):                                                # the back wall and its rose
        for y in range(0, 29):
            m = math.hypot(x, y - 21)
            ang = math.degrees(math.atan2(y - 21, x)) % 45
            b = 'polished_blackstone_bricks' if y in (3, 9, 26) else 'deepslate_bricks'
            if m <= 4.6:
                b = ('gold_block' if m < 1.1 else 'calcite' if ang < 8 or m > 3.9 else 'red_stained_glass' if m < 2.6 else 'blue_stained_glass')
                w.set(x, y, BAY + 2, 'pearlescent_froglight' if (x + y) % 2 == 0 else 'black_concrete')
            w.set(x, y, BAY + 1, b)
    for z in range(16, BAY + 1, 1):                                       # front gable over the arch
        pass
    for x in range(-8, 9):
        for y in range(17, 28):
            w.set(x, y, 16, 'deepslate_bricks')
    for x, z, book in ((-5, 19, 'compact'), (5, 19, 'vampire'), (-6, 22, 'werewolf'), (6, 22, 'hunter')):
        w.set(x, 4, z, 'lectern[facing=south,has_book=true]')
        plan['lecterns'].append({'pos': [x, 4, z], 'book': book, 'facing': 'south'})
        w.set(x + (1 if x < 0 else -1), 4, z, 'gothic_candelabra[facing=south]')
    for x, name in ((-6, 'bloodfire_brazier[lit=true]'), (6, 'hunter_brazier[lit=true]')):
        w.set(x, 4, 16, name)
    w.set(6, 4, 24, 'hall_return_stone')
    plan['return'] = [6, 4, 24]
    plan['spawn'] = [0, 4, 19]
    organ(w, plan)
    for s in (-1, 1):
        tower(w, s * 11, BAY + 1, 3, 30)


# the height of the highest pipe at each distance from the middle of the case
PIPES = (15, 14, 14, 18, 19, 15, 20)


def organ(w, plan):
    """The great organ on its loft at the back of the arrival, under the rose: two towers, two lesser ones and the flats between."""
    front = BAY - 2
    for x in range(-7, 8):
        for z in range(front, BAY + 1):
            w.set(x, 9, z, 'gilded_blackstone' if z == front else 'dark_oak_planks')
        if x % 4 == 0 or abs(x) == 7:
            w.set(x, 8, BAY, 'polished_blackstone_bricks')
            w.set(x, 8, BAY - 1, 'polished_blackstone_brick_stairs[facing=south,half=top]')
        if abs(x) > 2:
            w.set(x, 10, front, 'polished_blackstone_brick_wall')
    for s in (-1, 1):
        for y in range(4, 9):
            w.set(s * 7, y, front, 'polished_blackstone_wall')
    for x in range(-6, 7):
        a, top = abs(x), PIPES[abs(x)]
        jut = a in (3, 4, 6)
        z = BAY - 1 if jut else BAY
        if not jut:
            top -= (a + 1) % 2
        for y in range(10, top + 2):
            w.set(x, y, BAY + 1, 'dark_oak_planks' if y <= top else 'gilded_blackstone')
        w.set(x, 10, z, 'dark_oak_planks')
        w.set(x, 11, z, 'hall_organ_mouth')
        for y in range(12, top + 1):
            w.set(x, y, z, 'hall_organ_pipe')
        if jut:
            w.set(x, top + 1, z, 'gilded_blackstone')
    for x in (-7, 7):
        for y in range(10, 22):
            w.set(x, y, BAY, 'stripped_dark_oak_log[axis=y]')
        w.set(x, 22, BAY, 'gold_block')
    for x in (-1, 0, 1):
        w.set(x, 10, front, 'dark_oak_stairs[facing=south]')
    w.set(-2, 10, front, 'gothic_candelabra[facing=north]')
    w.set(2, 10, front, 'gothic_candelabra[facing=north]')
    plan['organ'] = [0, 13, BAY - 1]


def core(w, plan):
    rotunda(w, plan)
    arrival(w, plan)
    for x, z in ((-25, -25), (25, -25), (-25, 25), (25, 25)):
        tower(w, x, z, 4, 34, base=-9)
        sx, sz = (1 if x > 0 else -1), (1 if z > 0 else -1)
        for k in range(14, 25):                                           # a buttress under each tower, out from the drum
            for y in (-3, -2):
                w.set(sx * k, y, sz * k, 'polished_blackstone_bricks')
                w.set(sx * (k - 1), y, sz * k, 'polished_blackstone_bricks')
        for y in range(-3, 0):
            w.set(sx * 14, y, sz * 14, 'polished_blackstone_bricks')


def arch_top(lat, half, spring, rise):
    """Pointed arch: highest open y at lateral offset lat."""
    a = abs(lat) / (half + 1)
    return spring + int(round(rise * math.sqrt(max(0.0, 1 - a ** 1.5))))



def hang(w, x, z, y_item, item, y_max=60):
    """Chain from the first block above down to y_item, with the item at its end."""
    y = y_item + 1
    while y < y_max and not w.has(x, y, z):
        y += 1
    for yy in range(y_item + 1, y):
        w.set(x, yy, z, 'iron_chain')
    w.set(x, y_item, z, item)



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
