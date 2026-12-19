"""Round eleven (4): the two oaths that still did not read as a document.

Round ten turned nine oaths into sealed documents; the nightblade oath stayed a red rod and the thornhide oath a green pod.

    oath_nightblade   a dark contract with a dagger driven through it (red grip, steel blade, a blood stain spreading round the wound)
    oath_thornhide    a sheet of birch bark with dark lenticel dashes, a thorn vine along the left edge and foot, one leaf and a red berry

    python tools/tex11_oaths.py [--out DIR]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tex8_lib as L
from tex11_lib import Grid

ICONS = {}


def icon(name, rows, pal, extra=None):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), (name, [len(r) for r in rows])
    g = Grid()
    g.g = [list(r) for r in rows]
    if extra:
        extra(g)
    ICONS[name] = (g, pal)


icon("oath_nightblade", [
    ".......HH.......",
    ".......hh.......",
    ".......hD.......",
    "....GGGGGGGG....",
    ".......Ss.......",
    ".......Ss.......",
    ".......Ss.......",
    "..EEEEEESsEEEE..",
    "..EPPPPPcCPPPE..",
    "..EtttPcCCtttE..",
    "..EPPPPPcCPPPE..",
    "..EtttttPcttPE..",
    "..EPPPttPPPPPE..",
    "..EEEEEEEEEEEE..",
    "................",
    "................"],
     {"E": "#8a7a5a", "P": "#d6c9a4", "t": "#5a4a6a", "c": "#c8283c", "C": "#8a1a2a", "S": "#e4e8f4", "s": "#8a90a8",
      "G": "#a8a4b4", "H": "#d8b050", "h": "#a8283c", "D": "#6a1420"})

icon("oath_thornhide", [
    "................",
    "...EEEEEEEEEE...",
    "..EPPPPPPPPPPE..",
    "..VPddPPPddPPE..",
    "..VPPPPPPPPPPE..",
    "..VPPdddPPPPPE..",
    "..vPPPPPPddPPE..",
    "..VPdPPPPPPPPE..",
    "..VPPPPddPPPPE..",
    "..vPPPPPPPPdPE..",
    "..VPddPPPPPPPE..",
    "..VPPPPPPPPPPE..",
    "..VVVVVVVVVVEe..",
    "...vvvvvvvvvv...",
    "................",
    "................"],
     {"E": "#7a6a4c", "e": "#5a4a34", "P": "#ecdfc0", "d": "#5a4a3a", "V": "#4a8a34", "v": "#2e5a22", "L": "#6ab040", "B": "#d82a3a", "T": "#d8c8a0"},
     extra=lambda g: (
         # thorns along the vine, one leaf at the top corner, a berry on the foot
         g.px(5, 3, "T"), g.px(5, 7, "T"), g.px(8, 12, "T"), g.px(11, 12, "T"),
         g.put(10, 0, [" LL", "LLL"]), g.px(2, 12, "B"), g.px(3, 12, "B"), g.px(3, 13, "B")))


def build(out):
    for n, (g, pal) in ICONS.items():
        L.save_arr(n, L.outlined(g.rows(), pal, .5, lit=1.5), out)
    return len(ICONS)


if __name__ == "__main__":
    out = L.out_dir(sys.argv[1:])
    print(build(out), "oath icons ->", out)
