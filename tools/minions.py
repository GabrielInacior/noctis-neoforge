"""Summon rigs: the thirteen allies an art calls up (rigs/minion_<id>.json, textures/entity/minion_<id>.png and _glow.png).

    python tools/minions.py                  rebuild all thirteen
    python tools/minions.py frost_wolf ...   only those
    python tools/minions.py --sheet PATH     also render the preview sheet (8x, front, side, three-quarter, strike clip)

Six allies are authored from scratch in tools/minion_models.py with their own boxes, bones, UV layout, hand-painted
textures, glow maps and clips: frost_wolf (heavy winter wolf), spirit_wolf (ghost wolf), ravager_wolf (armoured war-wolf),
thorn_stag (a bark-and-briar stag), wasp_swarm (eleven wasps orbiting in rings) and homunculus (clay creature with a glass jar
head). The other seven keep the body of a fiend or form rig but are recoloured and carry new heads, weapons and
accessories added by minion_models.Patch, so none of them reads as the monster or player form it started from.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import minion_models as MM


def main(args):
    sheet = None
    if '--sheet' in args:
        k = args.index('--sheet')
        sheet = args[k + 1]
        args = args[:k] + args[k + 2:]
    MM.build_all(args or None)
    if sheet: MM.sheet(sheet)


if __name__ == '__main__':
    main(sys.argv[1:])
