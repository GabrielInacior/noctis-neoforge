"""Ghostwood sapling (texture round three, 19/12/2026): a forked white trunk with three clusters of teal leaves instead of one teal puff on a stick.

Vanilla saplings (oak, spruce, birch, cherry) fill 12 to 14 px, show a branching trunk and leaves in three tones with dark gaps.  Leaf discs
are placed by hand (centre and radius), shaded by their own upper left, with a few gaps; the trunk is a path of one and two pixel runs with
pale bark and dark marks (ghostwood's bark is white with grey scars).
"""
import numpy as np

CLUSTERS = [(3.6, 5.2, 2.7), (11.6, 4.6, 3.0), (7.4, 1.8, 2.5), (4.4, 10.0, 1.6), (11.0, 10.4, 1.5)]
LEAF = ["1c4a52", "2e7078", "52a8a0", "8fd8cf", "c4f4ec"]
GAPS = [(5, 6), (13, 5), (8, 2), (2, 5), (10, 3), (9, 5), (4, 4), (12, 7), (6, 1), (3, 10), (11, 11), (7, 3), (13, 3)]
TRUNK = [(7, 15), (8, 15), (7, 14), (8, 14), (7, 13), (8, 13), (7, 12), (8, 12), (7, 11), (7, 10), (8, 10), (6, 9), (8, 9), (5, 8), (9, 8), (6, 8), (8, 8), (7, 8), (5, 7), (10, 7), (9, 7), (4, 6), (11, 6), (7, 7), (7, 6), (7, 5), (8, 6), (6, 7), (10, 6), (11, 5), (7, 4), (4, 5), (3, 5)]


def make():
    a = np.zeros((16, 16, 4), np.uint8)
    hexa = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    # leaves
    cover = {}
    for (cx, cy, r) in CLUSTERS:
        for y in range(16):
            for x in range(16):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5
                if d <= r:
                    t = (d / r) * .55 + (((x - cx) + (y - cy)) / (2 * r) + 1) * .22
                    cover[(x, y)] = min(cover.get((x, y), 9), t)
    for (x, y), t in cover.items():
        k = 3 if t < .28 else 2 if t < .62 else 1 if t < .92 else 0
        if (x + y) % 7 == 0 and k == 2:
            k = 3
        a[y, x, :3] = hexa(LEAF[k])
        a[y, x, 3] = 255
    for (x, y) in GAPS:
        if (x, y) in cover:
            a[y, x, 3] = 0
    for (x, y) in [(3, 4), (9, 2), (12, 4)]:
        if (x, y) in cover:
            a[y, x, :3] = hexa(LEAF[4])
    # trunk: pale bark with grey scars, in front of the leaves only below row 9
    bark = ["e8e8f0", "b0b0c0", "6a6a7c"]
    for (x, y) in TRUNK:
        k = 0 if x <= 7 else 1
        if (x + y) % 5 == 0:
            k = 2
        a[y, x, :3] = hexa(bark[k])
        a[y, x, 3] = 255
    return a


SPECS = {"ghostwood_sapling": lambda: make()}
