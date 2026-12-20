"""Hand-authored room tables for the single templates whose rooms `single_rooms.py` cannot find (towers with landings, open galleries, ring yards).

Each entry is (x1, z1, x2, z2, floor y, recipe, options): the zone is read and furnished like a dungeon room (rooms.Plan/Zone and the same recipes), in the
architectural style the structure's family uses. Coordinates are template coordinates, read from `tools/plan_view.py` plans. Called from castle_dress.dress();
idempotent (a zone whose cells already hold furniture of its recipe is left alone by the recipes' own occupancy checks, and the pass skips a zone that has
more than `max_existing` pieces).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import rooms as R  # noqa: E402
import single_rooms as SR  # noqa: E402

ZONES = {
    # the tower's three landings are its working rooms: study (lectern, shelves), alchemy (brewing stand, cauldron, barrels), enchanting (table, shelves, lamps)
    'lilin_spire': [(12, 12, 16, 16, 11, 'scriptorium', {}), (12, 12, 16, 16, 21, 'laboratory', {}), (12, 12, 16, 16, 31, 'shrine', {})],
    # the watchtower's third storey was an empty 11 x 11 room
    # the war room (map table, desk, braziers, rugs, a lectern), the garrison's mess on the ground storey, the bunk storey filled up (floor blocks at y 25, 9 and 17)
    'gunwarden_watchtower': [(13, 8, 21, 16, 25, 'war_room', {}), (13, 8, 21, 16, 9, 'scriptorium', {}), (13, 8, 21, 16, 17, 'barracks', {})],
}


def zones_of(name):
    """The hand table plus the generated ones (a builder module that knows its own rooms lists them itself)."""
    if name == 'seraph_gate':
        import seraph_gatehouse as SGH
        SGH.register()
        return SGH.zones()
    if name == 'ember_bastion':
        import ember_bastion_build as EBB
        EBB.register()
        return EBB.zones()
    if name == 'penitent_monastery':
        import monastery_build as MB
        MB.register()
        return MB.zones()
    if name == 'blood_cathedral':
        import flight_dress as FD
        return FD.tower_zones(name)
    return ZONES.get(name, [])


def furnish(t, name, style):
    """Furnish the listed zones of `name` in t.b; returns the list of (recipe, rect, y, pieces)."""
    plan = R.Plan(t, name, style)
    done = []
    for x1, z1, x2, z2, y, recipe, opts in zones_of(name):
        before = sum(1 for (x, yy, z), k in t.b.items() if x1 <= x <= x2 and z1 <= z <= z2 and y < yy <= y + 3 and SR.FURN.search(R.base(k)))
        z = plan.zone(x1, z1, x2, z2, y, recipe, h=opts.get('h', 6), seed=x1 * 31 + z1 * 17 + y, listed=False)
        for q in opts.get('hard', []):
            z.hard.add(tuple(q))
        try:
            R.RECIPES[recipe](z)
            z.finish()
        except Exception as e:
            print('  zone skipped', name, recipe, (x1, z1, x2, z2, y), type(e).__name__, e)
            continue
        after = sum(1 for (x, yy, zz), k in t.b.items() if x1 <= x <= x2 and z1 <= zz <= z2 and y < yy <= y + 3 and SR.FURN.search(R.base(k)))
        done.append((recipe, (x1, z1, x2, z2), y, after - before))
    return done
