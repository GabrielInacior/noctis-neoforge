"""Nuggets, round eight (19/12/2026).  Round seven left two flat discs; vanilla's iron, gold and copper nuggets are small lopsided chunks with a notched
silhouette (33 to 37 px), a white-hot core at the upper left, a darker lit edge, a cool shade towards the lower right and an outline that is the dark
step of the metal.  Each of ours has its own silhouette and its own mark, drawn as pixels.

    python tools/tex8_nuggets.py [--out DIR]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex8_lib as L

SILVER = [
    "................",
    "................",
    "................",
    "................",
    "......00........",
    ".....0ww0.......",
    "....04443300....",
    "...0444333210...",
    "...0443322110...",
    "....02221100....",
    ".....0000.......",
    "................",
    "................",
    "................",
    "................",
    "................",
]

MOON = [
    "................",
    "................",
    "................",
    "................",
    "......00........",
    ".....0ww0.......",
    "....0w44300.....",
    "....04c32210....",
    "....04c32110....",
    ".....0c21100....",
    "......01100.....",
    ".......00.......",
    "................",
    "................",
    "................",
    "................",
]


def build():
    s = L.ramp_pal("#cdd6e4", .36, 1.1, spec="#ffffff")
    m = L.ramp_pal("#5484c0", .38, 1.3, spec="#eaf6ff")
    m["c"] = (150, 196, 244)
    return {"silver_nugget": (SILVER, s), "moonsteel_nugget": (MOON, m)}


if __name__ == "__main__":
    out = L.out_dir(sys.argv[1:])
    for n, (rows, pal) in build().items():
        L.save(n, L.pad(rows), pal, out)
    print("nuggets written to", out)
