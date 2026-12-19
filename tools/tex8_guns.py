"""Firearms, round eight (19/12/2026): the eight guns redrawn with a body at least three pixels thick, vanilla's lit/shade ramps and an outline added
OUTSIDE the body (round seven carved the outline out of a two pixel bar, so the barrels came out thin and dark).

The held models in tools/held.py are separate 3D builds, so the inventory icon is free to show the gun side-on and level (barrel right, grip down) like a gun,
instead of the diagonal a tool uses.  Sockets are regenerated from the new base icons by weapons.write_sockets.

    python tools/tex8_guns.py [--out DIR] [names ...]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex7_draw as D
import tex8_lib as L


def pal(**r):
    """r: letters -> base colour; each gives five keys (letters in order dark to light)."""
    p = {}
    for letters, (base, dark, light) in r.items():
        for ch, c in zip(letters, D.ramp(base, 5, dark, light)):
            p[ch] = c
    return p


BASE = dict(abcde=("#8a93a6", .4, 1.35), fghij=("#7a4c26", .42, 1.45), klmno=("#c89a3c", .42, 1.4), pqrst=("#d2dae6", .38, 1.1),
            uvwxy=("#4c3020", .45, 1.6), ABCDE=("#e8782a", .4, 1.3), FGHIJ=("#584478", .4, 1.6), KLMNO=("#8a3a2a", .42, 1.4))
EXTRA = {"W": (255, 255, 255), "Y": (255, 236, 160), "Z": (255, 170, 60), "V": (214, 190, 255), "U": (30, 22, 30), "T": (236, 230, 214)}

GUNS = {}
GUNS["flintlock_pistol"] = [
    "", "", "", "",
    "...dc",
    "...cceeeeeeeenn",
    "..klmcccccccclm",
    "..kkkbbbbbbbbkk",
    "..ghhhij",
    "..ghhhgcc",
    "..ghhfgc",
    "..ghhfg",
    "..gghff",
]
GUNS["silver_flintlock"] = [
    "", "", "", "",
    "...ts",
    "...qtrrrrrrrrrrn",
    "..lmkqqssqqssqqm",
    "..kkkpppppppppkk",
    "..vwwwxy",
    "..vwwlvp",
    "..vwwlv",
    "..vwwlv",
    "..sttsv",
]
GUNS["ember_pistol"] = [
    "", "", "", "",
    "...dc.......Z",
    "...cceeeeeeZYY",
    "..klmcZcZcZcZY",
    "..kkkbbbbbbbZZ",
    "..kkkbbbbbbZ",
    "..uvwwxy",
    "..uvwwvcc",
    "..uvwwv",
    "..uuvwv",
]
GUNS["pepperbox_revolver"] = [
    "", "", "", "",
    "...dc.ee",
    "...ccdeeeeeeee",
    "..klmcUdUdUdUc",
    "..kkkbUbUbUbUb",
    "..ghhhbbbbbbb",
    "..ghhhgcc",
    "..ghhfgc",
    "..ghhfg",
    "..gghff",
]
GUNS["blunderbuss"] = [
    "", "", "", "",
    ".............nm",
    "...dc.......lmUm",
    "..cceeeeeemlUUUm",
    "..klmccccckmlUUm",
    ".ghhhhhhhikkkkkm",
    ".ghhhhhhhgcc",
    ".ghhhhfgc",
    ".gghhff",
    "..ggff",
]
GUNS["double_barrel"] = [
    "", "", "", "",
    "..dc",
    "..cceeeeeeeeeee",
    "..klmcccccccccc",
    "..kkkddddddddde",
    ".ghhhhbbbbbbbbb",
    ".ghhhhhgcc",
    ".ghhhhfgc",
    ".gghhff",
    "..ggff",
]
GUNS["dragonmouth"] = [
    "", "", "",
    "..........k.k",
    "...dc....klkkn",
    "...ccllllkkmnTn",
    "..klmcmlmlmlTZZ",
    "..kkkbkkkkkkZYZ",
    "..uvwwxkkkkkTZZ",
    "..uvwwvc..knTn",
    "..uvwwv....kn",
    "..uuvwv",
]
GUNS["eclipse_handcannon"] = [
    "", "", "",
    "..........JJJJ",
    "...dc....JJVUUH",
    "...cceFFJVUUUUH",
    "..klmcFGGJVUUUUH",
    "..kkkbFGHIJVUUUH",
    "..uvwwFGGHJVUUUH",
    "..uvwwvFFHHJGGGH",
    "..uvwwv...HHHHH",
    "..uuvwv",
]


SHIFT = {}


def build():
    p = {**pal(**BASE), **EXTRA}
    out = {}
    for n, rows in GUNS.items():
        rows = L.pad(rows)
        while all(r[0] == "." for r in rows) and all(r[-1] == "." for r in rows[:0]) and SHIFT.get(n, 1) > 0 and min(len(r) - len(r.lstrip(".")) for r in rows if r.strip(".")) > 1:
            rows = [r[1:] + "." for r in rows]
        out[n] = L.outlined(rows, p, .5)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    out = L.out_dir(a)
    for n, arr in build().items():
        L.save_arr(n, arr, out)
    import weapons
    for n, arr in build().items():
        weapons.write_sockets(n, [Image.fromarray(arr, "RGBA")], out)
    if out == L.ITEM:  # vanilla's colour count: merge to 11 tones (the two silhouettes and the lit/shade ramps stay as drawn)
        import subprocess
        subprocess.run([sys.executable, str(Path(__file__).with_name("icon_quant.py")), "--limit", "11", "^(" + "|".join(GUNS) + ")$"], check=True)
