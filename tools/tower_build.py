"""Floors and stairs for the inside of a tower, written while the template is generated (the generator-level counterpart of hollow_dress.py).

`shell(t, x1, z1, x2, z2, levels, floor, stair_base)` takes the empty inside of a rectangular tower (columns x1..x2, z1..z2; air everywhere between the
levels) and builds in it:

  * `levels` = [y0, y1, ... yn]: y0 is the ground floor block, y1..yn the slabs above it (yn is the roof slab). Every storey is exactly as high as
    the tower is wide (x2 - x1 + 1) because one flight of stairs rises one storey over that many cells;
  * a slab over the whole inside at every level;
  * one straight flight per storey along a wall row: along the south row climbing east on even storeys, along the north row climbing west on odd ones,
    so the walker leaves one flight at the end where the next begins and crosses the room along the edge column in between. The slab is opened over the
    flight's head room and the opening is fenced;
  * the rows between the two flight rows are the room of the storey: the whole width of the tower is free there, so a door cut in any side wall opens
    into the room at every level.

It returns a Layout: the reserved cells of every level (stair rows, the crossing column, fences) and `rect()`, the room rectangle, ready to be listed in
tools/single_zones.py. No door is cut and no furniture is placed: the rooms are zones read from the finished shell like any other room.
"""
from dataclasses import dataclass, field


def st(name, **props):
    return name if not props else name + '|' + ','.join(f'{k}={str(v).lower()}' for k, v in props.items())


@dataclass
class Layout:
    x1: int
    z1: int
    x2: int
    z2: int
    levels: list
    hard: dict = field(default_factory=dict)   # level -> set of (x, z) a room must keep free

    def rect(self):
        """The whole inside: the stair rows are reserved cells (hard), so the room engine sees four walls and no false doorway."""
        return (self.x1, self.z1, self.x2, self.z2)

    def rooms(self, kinds, extra=None):
        """Zone entries (x1, z1, x2, z2, level, recipe, opts) for single_zones.ZONES: one room per level but the roof; extra[level] adds reserved cells."""
        out = []
        for lv, kind in zip(self.levels[:-1], kinds):
            if kind:
                hard = set(self.hard[lv]) | set((extra or {}).get(lv, ()))
                out.append((*self.rect(), lv, kind, {'hard': sorted(hard), 'h': 4}))
        return out


def shell(t, x1, z1, x2, z2, levels, floor, stair_base, rail='spruce_fence', flip=False, door_row=None):
    """flip=True mirrors the tower (the first flight climbs west along the north row) so the two gatehouse towers are mirror images."""
    S = x2 - x1 + 1
    door_row = (z1 + z2) // 2 if door_row is None else door_row
    lay = Layout(x1, z1, x2, z2, list(levels))
    for a, b in zip(levels, levels[1:]):
        assert b - a == S, f'storey {a}->{b} is not {S} high'
    nfl = len(levels) - 1
    flights = nfl - 1                       # the roof is not climbed to
    south = lambda i: (i % 2 == 0) != flip  # does flight i run along the south row?
    row = lambda i: z2 if south(i) else z1
    xf = lambda i, j: (x1 + j) if (i % 2 == 0) else (x2 - j)   # cell j of flight i (climbing east on even flights, west on odd ones)
    if flip:
        xf = lambda i, j: (x2 - j) if (i % 2 == 0) else (x1 + j)
    holes = {}
    for i in range(flights):
        holes[levels[i + 1]] = {(xf(i, j), row(i)) for j in range(S - 3, S - 1)}
    for lv in levels[1:]:
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                t.put(x, lv, z, floor)
        for (x, z) in holes.get(lv, ()):
            t.put(x, lv, z, 'air')
    for i in range(flights):
        climbing_east = xf(i, 1) > xf(i, 0)
        face = 'east' if climbing_east else 'west'      # a stair faces up the flight (its tall back is on the climbing side)
        for j in range(S):
            t.put(xf(i, j), levels[i] + 1 + j, row(i), st(stair_base + '_stairs', facing=face, half='bottom'))
    for idx, lv in enumerate(levels[:-1]):
        hard = set()
        if idx < flights:                       # the flight that leaves this level: its row and the cell in front of its first step
            r = row(idx)
            hard |= {(x, r) for x in range(x1, x2 + 1)}
            hard.add((xf(idx, 0), r + (-1 if r == z2 else 1)))
        if idx >= 1:                            # the flight that arrives here
            i = idx - 1
            r = row(i)
            inner = r + (-1 if r == z2 else 1)
            hard |= {(x, r) for x in range(x1, x2 + 1)}
            hard.add((xf(i, S - 1), inner))
            for j in range(S - 3, S - 1):
                t.put(xf(i, j), lv + 1, inner, rail)
                hard.add((xf(i, j), inner))
            t.put(xf(i, S - 4), lv + 1, r, rail)           # the slab cell before the opening
        # a walkway to every stair: the turn column (where one flight tops out and the next begins, or where the first begins) and the door row
        turn = xf(idx - 1, S - 1) if idx >= 1 else xf(0, 0)
        hard |= {(turn, z) for z in range(z1, z2 + 1)}
        hard |= {(x, door_row) for x in range(x1, x2 + 1)}
        lay.hard[lv] = hard
    return lay
