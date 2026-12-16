"""Kit of the art FX fix pass (docs/ART_FX.md, "Fix pass"): fat, readable projectiles and ground props.

The first generation of projectiles was a 3 px blade or a sprite plate, hard to see in flight. The pieces here are built from
real cuboids with a head at least 6 to 8 px across, a tail of separate, shrinking and dimming segments (the "stagger of fading
props" of a comet) and a bright core. A projectile keeps the `fly` convention of art_fx_lib: the tip toward -z, the axis on
`up` = 6, so the game's pitch tilts it along the flight; the tail is on +z and streaks behind (vertically when it falls).
"""
import math

from art_fx_lib import ARig, FACE_LV, Mat, Mk, Spr, blot, clampi, erode, hsh, line_px, ramp, spin, sway  # noqa: F401

AX = 6          # the axis of a flying prop, px above the feet
NOFACE = {f: 0 for f in FACE_LV}


def B(r, bone, cx, cy, z, w, h, d, rp, mid=2, glow=0., detail=None, flat=False, bevel=True, face=FACE_LV, glow_fn=None):
    """A shaded cuboid centred on x = cx and on the height cy, its front (the -z side) at z, w wide, h tall, d long."""
    m = Mat(rp, mid=mid, glow=glow, detail=detail, flat=flat, bevel=bevel, face=face, glow_fn=glow_fn)
    r.box(bone, cx - w / 2, cy - h / 2, z, w, h, d, m)


def G(r, bone, cx, cy, z, w, h, d, rp, mid=4, g=1.):
    """A self-lit cuboid (no face shading, all glow): cores, flashes, eyes."""
    B(r, bone, cx, cy, z, w, h, d, rp, mid=mid, glow=g, bevel=False, face=NOFACE)


def taper(r, bone, z, steps, rp, cy=AX, mid=3, glow=0., cx=0):
    """Boxes laid end to end from z toward +z: steps are (w, h, d) or (w, h, d, mid). Returns the z after the last one."""
    for s in steps:
        w, h, d = s[:3]
        m = s[3] if len(s) > 3 else mid
        B(r, bone, cx, cy, z, w, h, d, rp, mid=m, glow=glow)
        z += d
    return z


def comet_tail(r, bone, z, rp, segs, cy=AX, glow=.9, gap=1, cx=0, jitter=0, bright=4):
    """The trail: separate segments (w, h, d), each dimmer, thinner and less glowing than the one before, with a gap between.
    The first is the brightest. Returns the z after the last segment."""
    n = len(segs)
    for k, (w, h, d) in enumerate(segs):
        f = k / max(1, n - 1)
        mid = max(1, int(round(bright - f * (bright - 1))))
        off = ((k % 2) * 2 - 1) * jitter * (k > 0)
        G(r, bone, cx + off, cy, z, w, h, d, rp, mid=mid, g=glow * (1 - .72 * f)) if glow > 0 else B(r, bone, cx + off, cy, z, w, h, d, rp, mid=mid)
        z += d + gap
    return z


def fins(r, bone, z, d, span, th, rp, cy=AX, mid=3, n=4, glow=0., taper_to=1):
    """Fletching: n flat vanes (1 or 2 px thick) sticking out of the axis at 90 degrees, span px from tip to tip."""
    if n >= 2:
        B(r, bone, 0, cy, z, span, th, d, rp, mid=mid, glow=glow)          # the horizontal vane
        B(r, bone, 0, cy, z, th, span, d, rp, mid=mid, glow=glow)          # the vertical vane


def ring_boxes(r, bone, cx, cy, z, w, h, d, wall, rp, mid=3, glow=0.):
    """A hollow rectangular link (a frame of four boxes) w x h seen from the front, d long."""
    B(r, bone, cx, cy - h / 2 + wall / 2, z, w, wall, d, rp, mid=mid, glow=glow)
    B(r, bone, cx, cy + h / 2 - wall / 2, z, w, wall, d, rp, mid=mid, glow=glow)
    B(r, bone, cx - w / 2 + wall / 2, cy, z, wall, h - 2 * wall, d, rp, mid=mid, glow=glow)
    B(r, bone, cx + w / 2 - wall / 2, cy, z, wall, h - 2 * wall, d, rp, mid=mid, glow=glow)


def spin_bone(r, parent, name, cy=AX, turns=1, dur=.7, axis=0, sign=1):
    """A bone at the axis of the projectile that turns about it (the head spins, the tail does not)."""
    b = r.bone(name, parent, (0, cy, 0))
    from art_fx_lib import spin as _spin
    r.motion(b, dur, _spin(axis, turns, sign))
    return b


def flick(r, bone, amp=6, dur=.5, ax=2, phase=0., base=(0, 0, 0)):
    r.motion(bone, dur, sway(amp, ax, phase), base)


def post(r, bone, x, z, h, w, rp, mid=3, glow=0., up=0, detail=None):
    """A standing post: a box on the ground (or up) at x, z, h tall, w wide."""
    m = Mat(rp, mid=mid, glow=glow, detail=detail)
    r.box(bone, x - w / 2, up, z - w / 2, w, h, w, m)


def ring_of(n, rad, ph=0.):
    return [(math.cos(ph + math.tau * i / n) * rad, math.sin(ph + math.tau * i / n) * rad, ph + math.tau * i / n) for i in range(n)]
